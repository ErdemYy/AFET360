"""Generate or verify the approved Muğla research grid and point associations offline."""

import argparse
import json
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from time import perf_counter
from typing import Any
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import TypeAdapter, ValidationError
from sqlalchemy import Connection, text

from afet360_api.science.geospatial_queries import (
    ASSIGNMENT_STATUS,
    ASSOCIATION_VERSION,
    POINT_ASSIGNMENT,
)
from afet360_api.science.spatial import Footprint, grid_cell_id
from scripts.science_db import database_engine

REFERENCE_HASH = "5db83beccb27d3b9a368a432ff847c501de94133d833cae4af6a3aa063adc693"
ROOT_NAMESPACE = uuid5(NAMESPACE_URL, "afet360:science:geospatial")
REGION_KEY = "mugla-research"
REGION_VERSION = "1"
GRID_VERSION = "1"
SRID = 32635
MAX_REFERENCE_BYTES = 1_048_576
AREA_TOLERANCE_M2 = 0.1
SOURCE_URL = "https://www.openstreetmap.org/relation/223136"
LICENSE_URL = "https://opendatacommons.org/licenses/odbl/1-0/"
ATTRIBUTION = "© OpenStreetMap contributors"
RETRIEVED = datetime.fromisoformat("2026-11-25T07:17:53+00:00")
SOURCE_VERSION_TIME = "2026-11-24T22:18:22Z"
FOOTPRINT: TypeAdapter[Footprint] = TypeAdapter(Footprint)  # type: ignore[arg-type]

CELLS = """
WITH region AS (
    SELECT ST_Transform(geometry, :srid) AS geom FROM science.spatial_regions WHERE id=:region
), intersections AS (
    SELECT tile.i AS col, tile.j AS row,
           ST_Multi(ST_CollectionExtract(ST_Intersection(tile.geom, region.geom), 3)) AS clipped
    FROM region CROSS JOIN LATERAL ST_SquareGrid(:size, region.geom) tile
    WHERE ST_Intersects(tile.geom, region.geom)
), measured AS (
    SELECT col, row, clipped, ST_Area(clipped) AS area FROM intersections
    WHERE NOT ST_IsEmpty(clipped)
)
SELECT col, row, area, ST_AsHEXEWKB(clipped, 'NDR') AS metric,
       ST_AsHEXEWKB(ST_Transform(clipped, 4326), 'NDR') AS display,
       ST_AsHEXEWKB(ST_Normalize(clipped), 'NDR') AS canonical
FROM measured WHERE area > 0 ORDER BY row, col
"""

VERIFY_GRID = """
WITH parts AS (
    SELECT c.id, c."row", c."column", c.geometry, m.clipped, m.clipped_area_m2 AS area,
           m.fraction, m.parent_cell_id
    FROM science.spatial_cells c
    JOIN science.grid_cell_metrics m ON m.cell_id=c.id WHERE c.grid_id=:grid
), unioned AS (
    SELECT ST_UnaryUnion(ST_Collect(clipped)) AS geom, sum(area) AS area FROM parts
), region AS (
    SELECT ST_Transform(geometry, :srid) AS geom FROM science.spatial_regions WHERE id=:region
)
SELECT count(*) AS count, count(DISTINCT ST_AsEWKB(ST_Normalize(clipped))) AS unique_geometry,
       count(*) FILTER (WHERE NOT ST_IsValid(clipped) OR NOT ST_IsValid(parts.geometry)
          OR ST_SRID(clipped)<>:srid OR ST_SRID(parts.geometry)<>4326
          OR area<=0 OR fraction<=0 OR fraction>1
          OR abs(area - ST_Area(clipped)) > :epsilon
          OR NOT ST_Covers(clipped, ST_PointOnSurface(clipped))) AS invalid,
       (SELECT ST_Area(ST_Difference(r.geom,u.geom)) FROM unioned u CROSS JOIN region r) AS gap_m2,
       (SELECT ST_Area(ST_Difference(u.geom,r.geom)) FROM unioned u CROSS JOIN region r) AS outside_m2,
       (SELECT greatest(0,u.area-ST_Area(u.geom)) FROM unioned u) AS overlap_m2,
       count(*) FILTER (WHERE fraction < 1-1e-12) AS partial
FROM parts
"""

SOURCES = """
SELECT 'WEATHER' AS record_type, w.forecast_run_id AS record_id, w.source_revision_id, w.provenance_id,
       'open_meteo' AS provider, 'LIVE' AS mode, w.returned_location AS location,
       w.requested_location, 'PROVIDER_RETURNED' AS evidence,
       w.first_valid_at AS valid_from, w.last_valid_at AS valid_to,
       jsonb_build_object('location_id',w.location_id,'forecast_run_id',w.forecast_run_id,
           'retrieved_at',w.retrieved_at) AS details
FROM operational.weather_ingestions w
UNION ALL
SELECT 'WEATHER_ARCHIVE', h.id, h.source_revision_id, h.provenance_id, 'open_meteo', 'HISTORICAL',
       ST_SetSRID(ST_MakePoint(
           (h.manifest #>> '{spatial_scope,returned_coordinates,0}')::float8,
           (h.manifest #>> '{spatial_scope,returned_coordinates,1}')::float8),4326),
       ST_SetSRID(ST_MakePoint(
           (h.manifest #>> '{spatial_scope,coordinates,0}')::float8,
           (h.manifest #>> '{spatial_scope,coordinates,1}')::float8),4326),
       'PROVIDER_RETURNED', (h.manifest->>'valid_from')::timestamptz,
       (h.manifest->>'valid_to')::timestamptz,
       jsonb_build_object('plan_id',h.plan_id,'product',h.manifest->>'product','retrieved_at',h.retrieved_at)
FROM operational.historical_acquisitions h
WHERE h.provider='open_meteo' AND h.quality_status IN ('ACCEPTED','PARTIAL')
  AND h.manifest #> '{spatial_scope,returned_coordinates}' IS NOT NULL
UNION ALL
SELECT 'FIRMS', o.id, o.source_revision_id, o.provenance_id, 'nasa_firms',
       CASE WHEN f.requested_date IS NULL THEN 'LIVE' ELSE 'HISTORICAL' END,
       o.location, NULL, 'ORIGINAL_POINT', o.observed_at, o.observed_at,
       jsonb_build_object('source_id',a.source_id,'product',a.product_family,
           'satellite',a.satellite,'product_version',a.product_version)
FROM operational.firms_observation_attributes a
JOIN operational.firms_ingestions f ON f.job_id=a.ingestion_job_id
JOIN science.observations o ON o.id=a.observation_id AND o.origin='OBSERVED'
UNION ALL
SELECT 'EARTHQUAKE', e.revision_id, o.source_revision_id, o.provenance_id, e.provider,
       'HISTORICAL', o.location, NULL, 'ORIGINAL_POINT', o.observed_at, o.observed_at,
       jsonb_build_object('event_id',e.event_id,'observation_id',o.id,'updated_at',e.updated_at)
FROM operational.earthquake_revisions e
JOIN science.observations o ON o.id=e.observation_id AND o.origin='OBSERVED'
WHERE e.provider='usgs'
"""

ASSOCIATIONS = f"""
SELECT g.id AS grid_id,p.record_type,p.record_id,:algorithm AS algorithm_version,
       p.source_revision_id,p.provenance_id,assigned.id AS cell_id,p.provider,p.mode,
       {ASSIGNMENT_STATUS} AS status,p.evidence,p.location,p.requested_location,
       ST_Distance(location.projected, ST_Transform(p.requested_location,g.projected_srid)) AS distance_m,
       p.valid_from,p.valid_to,p.details
FROM science.grid_manifests manifest
JOIN science.grid_definitions g ON g.id=manifest.grid_id
JOIN science.spatial_regions r ON r.id=g.region_id
CROSS JOIN ({SOURCES}) p
{POINT_ASSIGNMENT}
WHERE g.region_id=:region AND g.version=:version
"""


def canonical_hash(value: Any) -> str:
    return sha256(
        json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode()
    ).hexdigest()


def validate_geometry(body: bytes) -> Footprint:
    if len(body) > MAX_REFERENCE_BYTES:
        raise ValueError("Reference geometry exceeds its size limit.")
    try:
        return FOOTPRINT.validate_json(body)
    except ValidationError:
        raise ValueError("Invalid two-dimensional WGS84 polygon geometry.") from None


def load_reference(path: Path) -> Footprint:
    with path.open("rb") as stream:
        body = stream.read(MAX_REFERENCE_BYTES + 1)
    if sha256(body).hexdigest() != REFERENCE_HASH:
        raise ValueError("Reference checksum differs from the accepted Muğla revision.")
    return validate_geometry(body)


def create_aoi(connection: Connection, geometry: Footprint, write: bool) -> UUID:
    source = uuid5(ROOT_NAMESPACE, "osm")
    dataset = uuid5(source, "admin-boundary")
    revision = uuid5(dataset, f"223136:78:{REFERENCE_HASH}")
    provenance = uuid5(revision, "identity-no-buffer:v1")
    region = uuid5(revision, f"{REGION_KEY}:{REGION_VERSION}")
    shape = connection.execute(
        text("""
        WITH source AS (SELECT ST_Multi(ST_GeomFromGeoJSON(:geometry)) AS geom)
        SELECT ST_AsHEXEWKB(geom,'NDR') AS ewkb, ST_AsHEXEWKB(ST_Normalize(geom),'NDR') AS canonical,
               ST_Area(ST_Transform(geom,:srid)) AS area_m2,
               ARRAY[ST_XMin(geom),ST_YMin(geom),ST_XMax(geom),ST_YMax(geom)] AS bounds,
               ST_SRID(geom)=4326 AND ST_IsValid(geom) AND NOT ST_IsEmpty(geom) AS valid
        FROM source
    """),
        {"geometry": geometry.model_dump_json(), "srid": SRID},
    ).one()
    if (
        not shape.valid
        or not shape.area_m2 > 0
        or not (
            24 <= shape.bounds[0] < shape.bounds[2] <= 30
            and 35 <= shape.bounds[1] < shape.bounds[3] <= 40
        )
    ):
        raise ValueError(
            "Reference geometry is invalid or outside the accepted working region."
        )
    reference_details = {
        "relation": 223136,
        "version": 78,
        "iso": "TR-48",
        "admin_level": 4,
        "source_url": SOURCE_URL,
        "source_version_at": SOURCE_VERSION_TIME,
        "retrieved_at": RETRIEVED.isoformat(),
        "source_checksum": REFERENCE_HASH,
        "recorded_upstream_checksum": "b4705b0a8b90e5e729636dd12b9c27b1ca9e557928e126650844d193a96430c2",
        "geometry_checksum": sha256(bytes.fromhex(shape.canonical)).hexdigest(),
        "bounds": shape.bounds,
        "srid": 4326,
        "license": "ODbL 1.0",
        "license_url": LICENSE_URL,
        "attribution": ATTRIBUTION,
        "nominatim_threshold_degrees": 0.001,
        "quality": "ACADEMIC_PILOT_APPROVED",
        "semantics": "PILOT_REFERENCE_BOUNDARY",
    }
    aoi_details = {
        **reference_details,
        "semantics": "RESEARCH_AOI",
        "method": "IDENTITY_NO_BUFFER",
        "parameters": {"buffer_m": 0},
        "working_srid": SRID,
        "area_m2": shape.area_m2,
        "coverage_status": "UNKNOWN",
        "land_mask": "UNAVAILABLE",
        "intended_use": "POINT_ASSOCIATION_AND_GEOMETRIC_GRID",
        "limitations": [
            "SIMPLIFIED_OSM_SOURCE",
            "NO_LEGAL_BOUNDARY_STATUS",
            "NO_LAND_WATER_MASK",
        ],
    }
    params = dict(
        source=source,
        dataset=dataset,
        revision=revision,
        provenance=provenance,
        region=region,
        key=REGION_KEY,
        version=REGION_VERSION,
        geometry=shape.ewkb,
        url=SOURCE_URL,
        license=LICENSE_URL,
        attribution=ATTRIBUTION,
        digest=REFERENCE_HASH,
        retrieved=RETRIEVED,
        config=canonical_hash(aoi_details["parameters"]),
        reference=json.dumps(reference_details),
        aoi=json.dumps(aoi_details),
    )
    if write:
        for statement in (
            """INSERT INTO science.data_sources
               (id,key,name,provider,documentation_url,retrieval_method,status,verification)
               VALUES (:source,'osm_pilot_boundary','OpenStreetMap pilot boundary','openstreetmap',
               :url,'LOCAL_APPROVED_GEOJSON','AVAILABLE','VERIFIED') ON CONFLICT (id) DO NOTHING""",
            """INSERT INTO science.source_datasets (id,source_id,identifier,version,product_type,license_ref,attribution)
               VALUES (:dataset,:source,'osm-admin-boundary','1','ACADEMIC_REFERENCE',:license,:attribution)
               ON CONFLICT (id) DO NOTHING""",
            """INSERT INTO science.source_revisions
               (id,dataset_id,external_id,revision,origin,checksum,ingested_at,availability,evidence)
               VALUES (:revision,:dataset,'223136',78,'DERIVED',:digest,:retrieved,'AVAILABLE','UNKNOWN')
               ON CONFLICT (id) DO NOTHING""",
            """INSERT INTO science.provenance_records
               (id,source_revision_id,processing_step,software_version,config_hash,input_checksum,created_at,parent_ids)
               VALUES (:provenance,:revision,'research-aoi-identity','phase-3a-v1',:config,:digest,now(),ARRAY[]::uuid[])
               ON CONFLICT (id) DO NOTHING""",
            """INSERT INTO science.reference_boundaries (revision_id,geometry,details)
               VALUES (:revision,ST_GeomFromEWKB(decode(:geometry,'hex')),CAST(:reference AS jsonb))
               ON CONFLICT (revision_id) DO NOTHING""",
            """INSERT INTO science.spatial_regions (id,key,version,name,boundary_revision_id,geometry)
               VALUES (:region,:key,:version,'Muğla Research AOI',:revision,ST_GeomFromEWKB(decode(:geometry,'hex')))
               ON CONFLICT (id) DO NOTHING""",
            """INSERT INTO science.aoi_manifests (region_id,boundary_revision_id,provenance_id,details)
               VALUES (:region,:revision,:provenance,CAST(:aoi AS jsonb)) ON CONFLICT (region_id) DO NOTHING""",
        ):
            connection.execute(text(statement), params)
    if not connection.scalar(
        text("""
        SELECT EXISTS (
          SELECT 1 FROM science.aoi_manifests a
          JOIN science.spatial_regions r ON r.id=a.region_id
          JOIN science.reference_boundaries b ON b.revision_id=a.boundary_revision_id
          JOIN science.source_revisions s ON s.id=b.revision_id
          JOIN science.provenance_records p ON p.id=a.provenance_id
          WHERE r.id=:region AND r.boundary_revision_id=:revision AND a.boundary_revision_id=:revision
          AND p.id=:provenance AND p.input_checksum=:digest AND s.checksum=:digest
          AND a.details=CAST(:aoi AS jsonb) AND b.details=CAST(:reference AS jsonb)
          AND ST_AsHEXEWKB(b.geometry,'NDR')=:geometry AND ST_AsHEXEWKB(r.geometry,'NDR')=:geometry
        )
    """),
        params,
    ):
        raise RuntimeError(
            "Stored AOI or reference metadata differs from approved input."
        )
    return region


def create_grid(
    connection: Connection,
    region: UUID,
    size: int,
    parent: UUID | None,
    write: bool,
    timings: dict[str, float],
) -> dict[str, Any]:
    started = perf_counter()
    grid = uuid5(region, f"{GRID_VERSION}:{SRID}:0:0:{size}:projected-square-v1")
    params = dict(
        region=region,
        version=GRID_VERSION,
        srid=SRID,
        size=size,
        grid=grid,
        parent=parent,
        epsilon=AREA_TOLERANCE_M2,
    )
    candidates = connection.execute(text(CELLS), params).all()
    if not candidates:
        raise RuntimeError("AOI yielded no positive-area cells.")
    cell_rows = [
        {
            "id": grid_cell_id(grid, c.row, c.col),
            "grid": grid,
            "row": c.row,
            "col": c.col,
            "display": c.display,
            "metric": c.metric,
            "area": c.area,
            "fraction": min(1.0, c.area / size**2),
            "parent": grid_cell_id(parent, c.row // 2, c.col // 2) if parent else None,
        }
        for c in candidates
    ]
    if any(c.area > size**2 + AREA_TOLERANCE_M2 for c in candidates):
        raise RuntimeError("A clipped cell exceeds nominal square area.")
    details = {
        "grid_id": str(grid),
        "aoi_id": str(region),
        "version": GRID_VERSION,
        "parent_grid_id": str(parent) if parent else None,
        "srid": SRID,
        "origin_m": [0, 0],
        "resolution_m": size,
        "algorithm": "PROJECTED_SQUARE_V1",
        "role": "PRIMARY" if size == 10000 else "SENSITIVITY",
        "clipping": "POSITIVE_AREA_KEEP_SLIVERS",
        "cell_count": len(candidates),
        "geometry_checksum": canonical_hash(
            [
                [str(row["id"]), c.canonical]
                for row, c in zip(cell_rows, candidates, strict=True)
            ]
        ),
        "index_extent": [
            min(c.col for c in candidates),
            min(c.row for c in candidates),
            max(c.col for c in candidates),
            max(c.row for c in candidates),
        ],
        "license": "ODbL 1.0",
        "license_url": LICENSE_URL,
        "attribution": ATTRIBUTION,
    }
    params.update(details=json.dumps(details), checksum=canonical_hash(details))
    timings[f"grid_{size}_prepare"] = perf_counter() - started
    if write:
        started = perf_counter()
        connection.execute(
            text("""
            INSERT INTO science.grid_definitions
              (id,region_id,version,projected_srid,cell_size_m,origin_x_m,origin_y_m,clipping,algorithm)
            VALUES (:grid,:region,:version,:srid,:size,0,0,'CLIP_TO_REGION','PROJECTED_SQUARE_V1')
            ON CONFLICT (id) DO NOTHING
        """),
            params,
        )
        connection.execute(
            text("""
            INSERT INTO science.grid_manifests (grid_id,parent_grid_id,details,checksum)
            VALUES (:grid,:parent,CAST(:details AS jsonb),:checksum) ON CONFLICT (grid_id) DO NOTHING
        """),
            params,
        )
        connection.execute(
            text("""
            INSERT INTO science.spatial_cells (id,grid_id,"row","column",geometry)
            VALUES (:id,:grid,:row,:col,ST_GeomFromEWKB(decode(:display,'hex'))) ON CONFLICT (id) DO NOTHING
        """),
            cell_rows,
        )
        connection.execute(
            text("""
            INSERT INTO science.grid_cell_metrics (cell_id,parent_cell_id,clipped,clipped_area_m2,fraction)
            VALUES (:id,:parent,ST_GeomFromEWKB(decode(:metric,'hex')),:area,:fraction)
            ON CONFLICT (cell_id) DO NOTHING
        """),
            cell_rows,
        )
        timings[f"grid_{size}_persist"] = perf_counter() - started
    stored = connection.execute(
        text("""
        SELECT c.id,c."row" AS row,c."column" AS col,m.parent_cell_id AS parent,
               ST_AsHEXEWKB(ST_Normalize(m.clipped),'NDR') AS canonical,
               ST_AsHEXEWKB(c.geometry,'NDR') AS display, m.fraction
        FROM science.spatial_cells c JOIN science.grid_cell_metrics m ON m.cell_id=c.id
        WHERE c.grid_id=:grid ORDER BY c."row",c."column"
    """),
        params,
    ).all()
    manifest_ok = connection.scalar(
        text("""
        SELECT EXISTS (SELECT 1 FROM science.grid_manifests m
        JOIN science.grid_definitions g ON g.id=m.grid_id WHERE g.id=:grid AND g.region_id=:region
        AND g.version=:version AND g.projected_srid=:srid AND g.cell_size_m=:size
        AND g.origin_x_m=0 AND g.origin_y_m=0 AND g.clipping='CLIP_TO_REGION'
        AND g.algorithm='PROJECTED_SQUARE_V1'
        AND m.details=CAST(:details AS jsonb) AND m.checksum=:checksum
        AND m.parent_grid_id IS NOT DISTINCT FROM CAST(:parent AS uuid))
    """),
        params,
    )
    if (
        not manifest_ok
        or len(stored) != len(candidates)
        or any(
            (r.id, r.row, r.col, r.parent, r.canonical, r.display, r.fraction)
            != (
                v["id"],
                c.row,
                c.col,
                v["parent"],
                c.canonical,
                c.display,
                v["fraction"],
            )
            for r, c, v in zip(stored, candidates, cell_rows, strict=True)
        )
    ):
        raise RuntimeError("Stored grid differs from offline regeneration.")
    metrics = dict(connection.execute(text(VERIFY_GRID), params).mappings().one())
    if (
        metrics["invalid"]
        or metrics["count"] != metrics["unique_geometry"]
        or any(
            metrics[name] > AREA_TOLERANCE_M2
            for name in ("gap_m2", "outside_m2", "overlap_m2")
        )
    ):
        raise RuntimeError("Grid violates its geometric acceptance tolerances.")
    return {
        "manifest": details,
        "checksum": params["checksum"],
        "verification": metrics,
    }


def associate(
    connection: Connection, region: UUID, write: bool
) -> list[dict[str, Any]]:
    params = {
        "region": region,
        "version": GRID_VERSION,
        "algorithm": ASSOCIATION_VERSION,
    }
    fields = (
        "grid_id,record_type,record_id,algorithm_version,source_revision_id,provenance_id,"
        "cell_id,provider,mode,status,coordinate_evidence,location,requested_location,"
        "distance_m,valid_from,valid_to,details"
    )
    if write:
        connection.execute(
            text(f"""
            INSERT INTO science.spatial_associations ({fields})
            {ASSOCIATIONS}
            ON CONFLICT (grid_id,record_type,record_id,algorithm_version) DO NOTHING
        """),
            params,
        )
    if connection.scalar(
        text(f"""
        WITH expected AS ({ASSOCIATIONS}), actual AS (
            SELECT {fields} FROM science.spatial_associations
            WHERE grid_id IN (SELECT id FROM science.grid_definitions WHERE region_id=:region AND version=:version)
            AND algorithm_version=:algorithm
        )
        SELECT EXISTS ((SELECT * FROM expected EXCEPT SELECT * FROM actual)
                       UNION ALL (SELECT * FROM actual EXCEPT SELECT * FROM expected))
    """),
        params,
    ):
        raise RuntimeError(
            "Stored point associations differ from offline recomputation."
        )
    return [
        dict(row)
        for row in connection.execute(
            text("""
        SELECT g.cell_size_m AS resolution_m,a.record_type,a.mode,a.status,count(*) AS count
        FROM science.spatial_associations a JOIN science.grid_definitions g ON g.id=a.grid_id
        WHERE g.region_id=:region AND g.version=:version AND a.algorithm_version=:algorithm
        GROUP BY 1,2,3,4 ORDER BY 1,2,3,4
    """),
            params,
        ).mappings()
    ]


def run(
    connection: Connection,
    geometry: Footprint,
    *,
    write: bool,
    timings: dict[str, float] | None = None,
) -> dict[str, Any]:
    timings = {} if timings is None else timings
    if write:
        connection.execute(text("SELECT pg_advisory_xact_lock(360, 30)"))
    started = perf_counter()
    region = create_aoi(connection, geometry, write)
    timings["aoi"] = perf_counter() - started
    primary = create_grid(connection, region, 10000, None, write, timings)
    sensitivity = create_grid(
        connection, region, 5000, UUID(primary["manifest"]["grid_id"]), write, timings
    )
    started = perf_counter()
    associations = associate(connection, region, write)
    timings["associate"] = perf_counter() - started
    return {
        "aoi_id": str(region),
        "grids": [primary, sensitivity],
        "associations": associations,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("validate", "generate", "verify"))
    parser.add_argument("--reference", required=True, type=Path)
    args = parser.parse_args()
    geometry = load_reference(args.reference)
    if args.action == "validate":
        print(
            json.dumps(
                {
                    "reference_sha256": REFERENCE_HASH,
                    "type": geometry.type,
                    "srid": 4326,
                }
            )
        )
        return
    write = args.action == "generate"
    engine = database_engine(owner=write)
    try:
        with engine.begin() as connection:
            if not write:
                connection.execute(
                    text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
                )
            connection.execute(text("SET LOCAL statement_timeout='60s'"))
            timings: dict[str, float] = {}
            result = run(connection, geometry, write=write, timings=timings)
        print(json.dumps({**result, "timing_seconds": timings}, indent=2))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
