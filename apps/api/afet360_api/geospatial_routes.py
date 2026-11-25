"""Bounded, read-only research geospatial catalog."""

from datetime import timedelta
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ValidationError
from sqlalchemy import text

from .operational.routes import Database
from .operational.firms_catalog import (
    ATTRIBUTION as FIRMS_ATTRIBUTION,
    LICENSE as FIRMS_LICENSE,
)
from .science.common import UtcTime
from .science.geospatial_queries import (
    ASSIGNMENT_STATUS,
    ASSOCIATION_VERSION,
    FULL_SQUARE,
    POINT_ASSIGNMENT,
    geojson,
)
from .science.spatial import BoundingBox

router = APIRouter(prefix="/api/v1/geospatial", tags=["geospatial"])
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0, le=10_000)]
Longitude = Annotated[float, Query(ge=-180, le=180, allow_inf_nan=False)]
Latitude = Annotated[float, Query(ge=-90, le=90, allow_inf_nan=False)]
Bbox = Annotated[str | None, Query(max_length=100)]
Radius = Annotated[float, Query(gt=0, le=50_000, allow_inf_nan=False)]
MAX_RESPONSE_BYTES = 1_048_576

REGIONS = """
FROM science.aoi_manifests a JOIN science.spatial_regions r ON r.id=a.region_id
"""
GRIDS = """
FROM science.grid_manifests m JOIN science.grid_definitions g ON g.id=m.grid_id
"""
GRID_CELLS = """
FROM science.grid_definitions g JOIN science.grid_manifests gm ON gm.grid_id=g.id
JOIN science.spatial_cells c ON c.grid_id=g.id
JOIN science.grid_cell_metrics m ON m.cell_id=c.id
"""


class FeatureCollection(BaseModel):
    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[dict[str, Any]]
    metadata: dict[str, Any]


async def bounded(connection: Database) -> None:
    await connection.execute(text("SET LOCAL statement_timeout='1500ms'"))


def parse_bbox(value: str | None) -> dict[str, float] | None:
    if value is None:
        return None
    try:
        west, south, east, north = (float(item) for item in value.split(","))
        box = BoundingBox(west=west, south=south, east=east, north=north)
        if (box.east - box.west) * (box.north - box.south) > 25 or max(
            box.east - box.west, box.north - box.south
        ) > 10:
            raise ValueError
    except (ValueError, ValidationError):
        raise HTTPException(422, "Invalid or oversized bbox") from None
    return box.model_dump()


def feature(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "Feature",
        "id": row["id"],
        "geometry": row["geometry"],
        "properties": {
            key: value for key, value in row.items() if key not in {"id", "geometry"}
        },
    }


def response(content: dict[str, Any], *, spatial: bool = False) -> JSONResponse:
    result = JSONResponse(
        jsonable_encoder(content),
        media_type="application/geo+json" if spatial else "application/json",
    )
    if len(result.body) > MAX_RESPONSE_BYTES:
        raise HTTPException(
            413, "Response exceeds the size limit. Reduce the query extent or limit."
        )
    return result


def collection(rows: list[dict[str, Any]], **metadata: Any) -> JSONResponse:
    return response(
        FeatureCollection(
            features=[feature(row) for row in rows],
            metadata=metadata,
        ).model_dump(),
        spatial=True,
    )


async def records(
    connection: Database,
    statement: str,
    parameters: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    return [
        dict(row)
        for row in (
            await connection.execute(text(statement), parameters or {})
        ).mappings()
    ]


async def find_grid(connection: Database, grid_id: UUID) -> dict[str, Any]:
    rows = await records(
        connection,
        f"""
        SELECT m.details,m.checksum,m.created_at {GRIDS} WHERE g.id=:grid
    """,
        {"grid": grid_id},
    )
    if not rows:
        raise HTTPException(404, "Grid version not found")
    return rows[0]


@router.get("/status")
async def status(connection: Database) -> dict[str, Any]:
    await bounded(connection)
    counts = (
        await records(
            connection,
            """
        SELECT (SELECT count(*) FROM science.aoi_manifests) AS aois,
               (SELECT count(*) FROM science.grid_manifests) AS grids,
               (SELECT count(*) FROM science.spatial_associations WHERE algorithm_version=:algorithm) AS associations
    """,
            {"algorithm": ASSOCIATION_VERSION},
        )
    )[0]
    return {
        **counts,
        "status": "GRID_AVAILABLE" if counts["grids"] else "NOT_GENERATED",
        "observation_coverage": "UNKNOWN",
        "association_version": ASSOCIATION_VERSION,
        "as_of_eligible": False,
        "purpose": "RESEARCH_GEOMETRY",
    }


@router.get("/reference-boundaries", response_model=FeatureCollection)
async def references(
    connection: Database, limit: Limit = 20, offset: Offset = 0
) -> JSONResponse:
    await bounded(connection)
    rows = await records(
        connection,
        f"""
        SELECT revision_id AS id, details, {geojson("geometry")} AS geometry
        FROM science.reference_boundaries ORDER BY revision_id LIMIT :limit OFFSET :offset
    """,
        {"limit": limit, "offset": offset},
    )
    return collection(
        rows, limit=limit, offset=offset, semantics="PILOT_REFERENCE_BOUNDARY"
    )


@router.get("/aois", response_model=FeatureCollection)
async def aois(
    connection: Database, limit: Limit = 20, offset: Offset = 0
) -> JSONResponse:
    await bounded(connection)
    rows = await records(
        connection,
        f"""
        SELECT r.id,r.key,r.version,r.name,a.boundary_revision_id,a.provenance_id,a.created_at,
               a.details,{geojson("r.geometry")} AS geometry
        {REGIONS} ORDER BY r.key,r.version LIMIT :limit OFFSET :offset
    """,
        {"limit": limit, "offset": offset},
    )
    return collection(rows, limit=limit, offset=offset, semantics="RESEARCH_AOI")


@router.get("/aois/{aoi_id}")
async def aoi(connection: Database, aoi_id: UUID) -> JSONResponse:
    await bounded(connection)
    rows = await records(
        connection,
        f"""
        SELECT r.id,r.key,r.version,r.name,a.boundary_revision_id,a.provenance_id,a.created_at,
               a.details,{geojson("r.geometry")} AS geometry
        {REGIONS} WHERE r.id=:aoi
    """,
        {"aoi": aoi_id},
    )
    if not rows:
        raise HTTPException(404, "Research AOI not found")
    return response(feature(rows[0]), spatial=True)


@router.get("/grids")
async def grids(
    connection: Database,
    resolution: Literal["5000", "10000"] | None = None,
    aoi_id: UUID | None = None,
    limit: Limit = 20,
    offset: Offset = 0,
) -> dict[str, Any]:
    await bounded(connection)
    items = await records(
        connection,
        f"""
        SELECT m.details,m.checksum,m.created_at {GRIDS}
        WHERE (CAST(:size AS integer) IS NULL OR g.cell_size_m=:size)
        AND (CAST(:aoi AS uuid) IS NULL OR g.region_id=:aoi)
        ORDER BY g.region_id,g.version,g.cell_size_m DESC LIMIT :limit OFFSET :offset
    """,
        {
            "size": int(resolution) if resolution else None,
            "aoi": aoi_id,
            "limit": limit,
            "offset": offset,
        },
    )
    return {"items": items, "limit": limit, "offset": offset}


@router.get("/grids/{grid_id}")
async def grid(connection: Database, grid_id: UUID) -> dict[str, Any]:
    await bounded(connection)
    return await find_grid(connection, grid_id)


@router.get("/grids/{grid_id}/cells", response_model=FeatureCollection)
async def cells(
    connection: Database,
    grid_id: UUID,
    bbox: Bbox = None,
    limit: Limit = 50,
    offset: Offset = 0,
) -> JSONResponse:
    bounds = parse_bbox(bbox)
    await bounded(connection)
    metadata = await find_grid(connection, grid_id)
    predicate = (
        "AND ST_Intersects(c.geometry, ST_MakeEnvelope(:west,:south,:east,:north,4326))"
        if bounds
        else ""
    )
    rows = await records(
        connection,
        f"""
        SELECT c.id,c."row",c."column",g.cell_size_m AS resolution_m,
               m.fraction AS aoi_fraction,m.parent_cell_id,{geojson("c.geometry")} AS geometry
        {GRID_CELLS} WHERE g.id=:grid {predicate}
        ORDER BY c."row",c."column" LIMIT :limit OFFSET :offset
    """,
        {"grid": grid_id, "limit": limit, "offset": offset, **(bounds or {})},
    )
    return collection(
        rows, **metadata, limit=limit, offset=offset, geometry_role="AOI_CLIPPED"
    )


@router.get("/grids/{grid_id}/cells/{cell_id}")
async def cell(connection: Database, grid_id: UUID, cell_id: UUID) -> JSONResponse:
    await bounded(connection)
    rows = await records(
        connection,
        f"""
        SELECT c.id,c."row",c."column",g.cell_size_m AS resolution_m,
               g.cell_size_m::bigint*g.cell_size_m AS full_area_m2, m.clipped_area_m2,
               m.fraction AS aoi_fraction,m.parent_cell_id,gm.details AS grid,
               {geojson("c.geometry")} AS geometry,
               {geojson(f"ST_Transform({FULL_SQUARE},4326)")} AS full_square,
               {geojson(f"ST_Transform(ST_Centroid({FULL_SQUARE}),4326)")} AS centroid,
               {geojson("ST_Transform(ST_PointOnSurface(m.clipped),4326)")} AS representative_point
        {GRID_CELLS} WHERE g.id=:grid AND c.id=:cell
    """,
        {"grid": grid_id, "cell": cell_id},
    )
    if not rows:
        raise HTTPException(404, "Grid cell not found")
    return response(feature(rows[0]), spatial=True)


@router.get("/lookup")
async def lookup(
    connection: Database,
    grid_id: UUID,
    longitude: Longitude,
    latitude: Latitude,
) -> dict[str, Any]:
    await bounded(connection)
    rows = await records(
        connection,
        f"""
        SELECT g.id AS grid_id,r.id AS aoi_id,g.cell_size_m AS resolution_m,
               {ASSIGNMENT_STATUS} AS status,assigned.id AS cell_id,location.inside AS inside_aoi
        {GRIDS} JOIN science.spatial_regions r ON r.id=g.region_id
        CROSS JOIN (SELECT ST_SetSRID(ST_MakePoint(:longitude,:latitude),4326) AS location) p
        {POINT_ASSIGNMENT} WHERE g.id=:grid
    """,
        {"grid": grid_id, "longitude": longitude, "latitude": latitude},
    )
    if not rows:
        raise HTTPException(404, "Grid version not found")
    return {**rows[0], "assignment_algorithm": "PROJECTED_HALF_OPEN_V1"}


@router.get("/grids/{grid_id}/cells/{cell_id}/summary")
async def summary(connection: Database, grid_id: UUID, cell_id: UUID) -> dict[str, Any]:
    await bounded(connection)
    rows = await records(
        connection,
        f"""
        SELECT c.id AS cell_id,m.fraction AS aoi_fraction,
           count(*) FILTER (WHERE a.record_type='FIRMS') AS firms_detections,
           count(*) FILTER (WHERE a.record_type='FIRMS' AND a.mode='HISTORICAL') AS historical_detections,
           count(*) FILTER (WHERE a.record_type='FIRMS' AND a.mode='LIVE') AS live_detections,
           count(DISTINCT a.details->>'location_id') FILTER (WHERE a.record_type='WEATHER') AS sampled_locations,
           count(*) FILTER (WHERE a.record_type='WEATHER') AS forecast_runs,
           count(*) FILTER (WHERE a.record_type='WEATHER_ARCHIVE') AS weather_archive_acquisitions,
           count(DISTINCT a.details->>'event_id') FILTER (WHERE a.record_type='EARTHQUAKE') AS earthquakes,
           count(*) FILTER (WHERE a.record_type='EARTHQUAKE') AS earthquake_revisions,
           min(a.valid_from) AS valid_from,max(a.valid_to) AS valid_to,
           max(a.computed_at) AS latest_association_at
        {GRID_CELLS} LEFT JOIN science.spatial_associations a ON a.cell_id=c.id AND a.algorithm_version=:algorithm
        WHERE g.id=:grid AND c.id=:cell GROUP BY c.id,m.fraction
    """,
        {"grid": grid_id, "cell": cell_id, "algorithm": ASSOCIATION_VERSION},
    )
    if not rows:
        raise HTTPException(404, "Grid cell not found")
    row = rows[0]
    return {
        **row,
        "observation_coverage": "UNKNOWN",
        "as_of_eligible": False,
        "weather_sampling": "SAMPLED" if row["forecast_runs"] else "NOT_SAMPLED",
        "weather_archive_sampling": "SAMPLED"
        if row["weather_archive_acquisitions"]
        else "NOT_SAMPLED",
    }


LayerID = Literal[
    "weather-live", "weather-historical", "firms-historical", "firms-live", "usgs"
]
SOURCE_LAYERS: dict[LayerID, tuple[str, str, str, str, str, str]] = {
    "weather-live": (
        "WEATHER",
        "LIVE",
        "open_meteo",
        "Provider-returned forecast sample",
        "https://creativecommons.org/licenses/by/4.0/",
        "Open-Meteo",
    ),
    "weather-historical": (
        "WEATHER_ARCHIVE",
        "HISTORICAL",
        "open_meteo",
        "Provider-returned archive sample",
        "https://creativecommons.org/licenses/by/4.0/",
        "Open-Meteo",
    ),
    "firms-historical": (
        "FIRMS",
        "HISTORICAL",
        "nasa_firms",
        "Historical VIIRS thermal detection",
        FIRMS_LICENSE,
        FIRMS_ATTRIBUTION,
    ),
    "firms-live": (
        "FIRMS",
        "LIVE",
        "nasa_firms",
        "Live VIIRS thermal detection",
        FIRMS_LICENSE,
        FIRMS_ATTRIBUTION,
    ),
    "usgs": (
        "EARTHQUAKE",
        "HISTORICAL",
        "usgs",
        "USGS epicenter revision",
        "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits",
        "U.S. Geological Survey",
    ),
}


@router.get("/layers")
async def layers(connection: Database, grid_id: UUID) -> dict[str, Any]:
    await bounded(connection)
    grid_metadata = await find_grid(connection, grid_id)
    counts = await records(
        connection,
        """
        SELECT record_type,provider,mode,d.license_ref,count(*) AS feature_count,max(valid_to) AS latest_valid_at,
               max(computed_at) AS latest_association_at
        FROM science.spatial_associations a
        JOIN science.source_revisions s ON s.id=a.source_revision_id
        JOIN science.source_datasets d ON d.id=s.dataset_id
        WHERE grid_id=:grid AND algorithm_version=:algorithm GROUP BY 1,2,3,4
    """,
        {"grid": grid_id, "algorithm": ASSOCIATION_VERSION},
    )
    index = {
        (
            r.pop("record_type"),
            r.pop("mode"),
            r.pop("provider"),
            r.pop("license_ref"),
        ): r
        for r in counts
    }
    source_layers = [
        {
            "id": key,
            "geometry_type": "Point",
            "source": provider,
            "mode": mode,
            "semantics": semantics,
            "license_ref": license_ref,
            "attribution": attribution,
            "endpoint": f"/api/v1/geospatial/layers/{key}/features",
            "filters": [
                "grid_id",
                "start",
                "end",
                "bbox",
                "limit",
                "offset",
                "longitude",
                "latitude",
                "radius_m",
            ],
            "coverage_status": "UNKNOWN",
            "limitations": ["POINT_EVIDENCE_ONLY", "AS_OF_UNVERIFIED"],
            "feature_count": 0,
            "latest_valid_at": None,
            "latest_association_at": None,
            **index.get((kind, mode, provider, license_ref), {}),
        }
        for key, (
            kind,
            mode,
            provider,
            semantics,
            license_ref,
            attribution,
        ) in SOURCE_LAYERS.items()
    ]
    grid_details = grid_metadata["details"]
    available_grids = await records(
        connection,
        f"""
        SELECT g.id,g.cell_size_m,m.details,m.created_at {GRIDS}
        WHERE g.region_id=:aoi AND (g.id=:grid OR m.parent_grid_id=:grid OR g.id=:parent)
        ORDER BY g.cell_size_m DESC
    """,
        {
            "aoi": UUID(grid_details["aoi_id"]),
            "grid": grid_id,
            "parent": UUID(grid_details["parent_grid_id"])
            if grid_details["parent_grid_id"]
            else None,
        },
    )
    osm = {
        "source": "openstreetmap",
        "license_ref": grid_details["license_url"],
        "attribution": grid_details["attribution"],
        "mode": "STATIC",
        "geometry_type": "MultiPolygon",
        "coverage_status": "UNKNOWN",
        "limitations": ["SIMPLIFIED_OSM_SOURCE", "NO_LAND_WATER_MASK"],
        "latest_association_at": None,
        "latest_valid_at": None,
    }
    geometry_layers = [
        {
            **osm,
            "id": "pilot-reference",
            "semantics": "ACADEMIC_REFERENCE_BOUNDARY",
            "endpoint": "/api/v1/geospatial/reference-boundaries",
            "feature_count": 1,
            "filters": ["limit", "offset"],
        },
        {
            **osm,
            "id": "research-aoi",
            "semantics": "RESEARCH_AOI",
            "endpoint": f"/api/v1/geospatial/aois/{grid_details['aoi_id']}",
            "feature_count": 1,
            "filters": [],
        },
    ]
    geometry_layers.extend(
        {
            **osm,
            "id": f"grid-{item['cell_size_m']}",
            "semantics": item["details"]["role"],
            "endpoint": f"/api/v1/geospatial/grids/{item['id']}/cells",
            "feature_count": item["details"]["cell_count"],
            "published_in_catalog_at": item["created_at"],
            "filters": ["bbox", "limit", "offset"],
        }
        for item in available_grids
    )
    return {
        "grid_id": grid_id,
        "items": geometry_layers + source_layers,
        "data_availability": "PER_CELL_SUMMARY",
        "observation_coverage": "UNKNOWN",
        "context_layers": [
            {
                "id": "data-availability",
                "geometry_type": None,
                "status": "PER_CELL_SUMMARY",
                "endpoint_template": f"/api/v1/geospatial/grids/{grid_id}/cells/{{cell_id}}/summary",
            },
            {
                "id": "observation-coverage",
                "geometry_type": None,
                "status": "UNKNOWN",
                "limitations": ["SWATH_AND_CLOUD_EVIDENCE_UNAVAILABLE"],
            },
        ],
        "as_of_eligible": False,
    }


@router.get("/layers/{layer_id}/features", response_model=FeatureCollection)
async def layer_features(
    connection: Database,
    layer_id: LayerID,
    grid_id: UUID,
    start: UtcTime,
    end: UtcTime,
    bbox: Bbox = None,
    longitude: Longitude | None = None,
    latitude: Latitude | None = None,
    radius_m: Radius | None = None,
    limit: Limit = 50,
    offset: Offset = 0,
) -> JSONResponse:
    bounds = parse_bbox(bbox)
    if not timedelta(0) < end - start <= timedelta(days=366):
        raise HTTPException(422, "Invalid or oversized time window")
    near = all(value is not None for value in (longitude, latitude, radius_m))
    if any(value is not None for value in (longitude, latitude, radius_m)) and not near:
        raise HTTPException(
            422, "Distance filter requires longitude, latitude and radius"
        )
    if near and (
        longitude is None
        or latitude is None
        or not (24 <= longitude <= 30 and 35 <= latitude <= 40)
    ):
        raise HTTPException(422, "Distance filter outside pilot query region")
    await bounded(connection)
    metadata = await find_grid(connection, grid_id)
    kind, mode, provider, semantics, license_ref, attribution = SOURCE_LAYERS[layer_id]
    predicate = (
        "AND ST_Intersects(a.location,ST_MakeEnvelope(:west,:south,:east,:north,4326))"
        if bounds
        else ""
    )
    point = "ST_SetSRID(ST_MakePoint(:longitude,:latitude),4326)"
    distance = (
        f"ST_Distance(a.location::geography, {point}::geography)" if near else "NULL"
    )
    proximity = (
        f"AND a.location && ST_Expand({point},1) "
        f"AND ST_DWithin(a.location::geography,{point}::geography,:radius)"
        if near
        else ""
    )
    rows = await records(
        connection,
        f"""
        SELECT a.record_id AS id,a.source_revision_id,a.provenance_id,a.cell_id,a.status,
               a.coordinate_evidence,a.distance_m AS requested_to_returned_m,a.details,
               a.algorithm_version,a.computed_at,a.valid_from,a.valid_to,a.mode,a.provider,
               d.license_ref,d.attribution,a.record_type,{distance} AS query_distance_m,
               {geojson("a.location")} AS geometry,
               {geojson("a.requested_location")} AS requested_location
        FROM science.spatial_associations a
        JOIN science.source_revisions s ON s.id=a.source_revision_id
        JOIN science.source_datasets d ON d.id=s.dataset_id
        WHERE a.grid_id=:grid AND a.provider=:provider AND a.mode=:mode
          AND a.record_type=:kind AND a.algorithm_version=:algorithm AND d.license_ref=:license
          AND a.valid_from<:end AND a.valid_to>=:start {predicate} {proximity}
        ORDER BY query_distance_m,a.valid_from,a.record_id LIMIT :limit OFFSET :offset
    """,
        {
            "grid": grid_id,
            "provider": provider,
            "mode": mode,
            "kind": kind,
            "algorithm": ASSOCIATION_VERSION,
            "license": license_ref,
            "start": start,
            "end": end,
            "longitude": longitude,
            "latitude": latitude,
            "radius": radius_m,
            "limit": limit,
            "offset": offset,
            **(bounds or {}),
        },
    )
    return collection(
        rows,
        grid=metadata["details"],
        layer=layer_id,
        semantics=semantics,
        mode=mode,
        license_ref=license_ref,
        attribution=attribution,
        coverage_status="UNKNOWN",
        as_of_eligible=False,
        limit=limit,
        offset=offset,
    )
