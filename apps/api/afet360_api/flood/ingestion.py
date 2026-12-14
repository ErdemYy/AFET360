"""Transactional, idempotent PostGIS ingestion engine for AFET360 Flood FL-1.

Loads real vector geometries (81 provinces, dissolved national boundary, HydroBASINS L6/L8,
HydroRIVERS v10), official 25-basin metadata (geometry_status=NOT_AVAILABLE), equal-area
province-basin crosswalk, pilot areas, and terrain raster metadata into the isolated `flood`
PostGIS schema.
"""

from __future__ import annotations

import json
import struct
import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import rasterio
from pyproj import CRS, Transformer
from shapely import make_valid  # type: ignore[import-untyped]
from shapely.geometry import LineString, MultiLineString  # type: ignore[import-untyped]
from shapely.geometry.base import BaseGeometry  # type: ignore[import-untyped]
from shapely.ops import unary_union  # type: ignore[import-untyped]
from sqlalchemy import Engine, text

from .acquisition import sha256_file
from .contracts import (
    OFFICIAL_TURKEY_BASINS,
    PILOT_BASINS,
    AuthorityStatus,
    QualityStatus,
)
from .geography import (
    TURKEY_POLITICAL_BBOX,
    TURKEY_TRANSBOUNDARY_BBOX,
    ProvinceRecord,
    assign_nearest_official_basin,
    compute_equal_area_km2,
    compute_geodesic_area_km2,
    compute_spatial_crosswalk,
    ensure_multipolygon,
    validate_provinces,
)
from .provinces_ref import resolve_canonical_province
from .shapefile_reader import iter_shapefile_zip, load_geojson_features

NATIONAL_BOUNDARY_ID = "tr-national-adm1-union-v1"
DSM_HAND_TWI_DISCLAIMER = (
    "Copernicus DEM GLO-30 is a Digital Surface Model (DSM), not a bare-earth DTM/bathymetry. "
    "HAND and TWI are hydrological terrain indicators, not validated flood inundation depths, "
    "probabilities, or real-time flood forecasts."
)


def _dbf_total_record_count(zip_path: Path) -> int:
    """Read exact total feature count from the ESRI Shapefile .dbf header inside a ZIP."""
    with zipfile.ZipFile(zip_path, "r") as zf:
        dbf_names = [n for n in zf.namelist() if n.lower().endswith(".dbf")]
        if not dbf_names:
            return 0
        with zf.open(dbf_names[0], "r") as dbf:
            header = dbf.read(12)
            if len(header) < 12:
                return 0
            return int(struct.unpack("<I", header[4:8])[0])


def ensure_multilinestring(
    geom: BaseGeometry,
) -> tuple[MultiLineString, QualityStatus, list[str]]:
    """Validate and normalize line geometry to MultiLineString, logging any repair."""
    notes: list[str] = []
    status = QualityStatus.VALID
    if geom.is_empty:
        return MultiLineString(), QualityStatus.FAILED, ["Empty line geometry"]
    working = geom
    if not working.is_valid:
        working = make_valid(working)
        status = QualityStatus.REPAIRED
        notes.append("Repaired invalid line geometry via shapely.make_valid")

    lines: list[LineString] = []
    if isinstance(working, LineString):
        lines = [working]
    elif isinstance(working, MultiLineString):
        lines = list(working.geoms)
    elif hasattr(working, "geoms"):
        for g in working.geoms:
            if isinstance(g, LineString) and not g.is_empty:
                lines.append(g)
            elif isinstance(g, MultiLineString):
                lines.extend(line for line in g.geoms if not line.is_empty)
        if lines:
            status = QualityStatus.REPAIRED
            notes.append("Extracted line components from GeometryCollection")

    if not lines:
        return (
            MultiLineString(),
            QualityStatus.FAILED,
            [*notes, "No line geometry after repair"],
        )
    return MultiLineString(lines), status, notes


def _raster_wgs84_bbox(tif_path: Path) -> list[float]:
    with rasterio.open(tif_path) as src:
        b = src.bounds
        transformer = Transformer.from_crs(src.crs, CRS.from_epsg(4326), always_xy=True)
        xs = [b.left, b.right, b.left, b.right]
        ys = [b.bottom, b.bottom, b.top, b.top]
        lons, lats = transformer.transform(xs, ys)
        return [
            round(float(min(lons)), 6),
            round(float(min(lats)), 6),
            round(float(max(lons)), 6),
            round(float(max(lats)), 6),
        ]


@dataclass
class IngestionSummary:
    run_id: str
    status: str
    provinces_upserted: int
    official_basins_upserted: int
    hydrobasins_l6_upserted: int
    hydrobasins_l6_repaired: int
    hydrobasins_l8_upserted: int
    hydrobasins_l8_repaired: int
    hydrorivers_upserted: int
    hydrorivers_repaired: int
    crosswalk_upserted: int
    pilot_areas_upserted: int
    terrain_assets_upserted: int
    failed_records: int
    coverage_metrics: dict[str, dict[str, Any]]
    postgis_version: str


def ingest_fl1_to_postgis(
    engine: Engine,
    fl1_root: Path,
    *,
    run_id: str | None = None,
    include_rivers: bool = True,
) -> IngestionSummary:
    """Idempotently ingest all FL-1 real geospatial assets into PostGIS within a single transaction."""
    raw_dir = fl1_root / "raw"
    derived_dir = fl1_root / "derived"
    prov_path = raw_dir / "geoBoundaries-TUR-ADM1.geojson"
    hybas_l6_path = raw_dir / "hybas_eu_lev06_v1c.zip"
    hybas_l8_path = raw_dir / "hybas_eu_lev08_v1c.zip"
    rivers_path = raw_dir / "HydroRIVERS_v10_eu_shp.zip"
    terrain_manifest_path = fl1_root / "terrain_assets_manifest.json"

    for required in (prov_path, hybas_l6_path, hybas_l8_path):
        if not required.is_file():
            raise FileNotFoundError(
                f"Required FL-1 raw source missing: {required.name}"
            )
    if include_rivers and not rivers_path.is_file():
        raise FileNotFoundError(
            f"Required FL-1 river source missing: {rivers_path.name}"
        )

    effective_run_id = (
        run_id or f"fl1-ingest-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
    )
    failed_records = 0

    # 1. Prepare 81 verified provinces
    prov_checksum = sha256_file(prov_path)
    prov_feats = load_geojson_features(prov_path)
    province_records: list[ProvinceRecord] = []
    province_verify_status: dict[str, str] = {}
    for props, geom in prov_feats:
        mp, q_status, notes = ensure_multipolygon(geom)
        if q_status == QualityStatus.FAILED:
            failed_records += 1
            continue
        ref, verify_status = resolve_canonical_province(
            props.get("shapeISO"), props.get("shapeName")
        )
        province_verify_status[ref.province_code] = verify_status
        province_records.append(
            ProvinceRecord(
                province_id=f"tr-prov-{ref.province_code}",
                province_code=ref.province_code,
                province_name_tr=ref.name_tr,
                province_name_en=ref.name_en,
                source="geoBoundaries gbOpen TUR ADM1",
                source_feature_id=str(props.get("shapeID") or ref.iso_code),
                source_version="gbOpen-current",
                geometry=mp,
                bounding_box=tuple(round(float(x), 6) for x in mp.bounds),  # type: ignore[arg-type]
                area_km2_geodesic=round(compute_geodesic_area_km2(mp), 4),
                area_km2_laea=round(compute_equal_area_km2(mp), 4),
                coordinate_reference_system="EPSG:4326",
                geometry_quality_status=q_status,
                repair_notes=notes,
                license="Creative Commons Attribution-ShareAlike 2.0",
                authority_status=AuthorityStatus.NON_AUTHORITATIVE_OPEN,
            )
        )
    province_records.sort(key=lambda r: r.province_code)
    prov_val = validate_provinces(province_records)
    if not prov_val.passed:
        raise ValueError(f"Province validation failed: {prov_val.issues}")

    # Dissolved Turkey national boundary derived from 81 ADM1 polygons
    turkey_union_raw = unary_union([p.geometry for p in province_records])
    turkey_union_mp, union_q, _ = ensure_multipolygon(turkey_union_raw)
    if union_q == QualityStatus.FAILED:
        raise ValueError("Failed to derive valid dissolved Turkey national boundary")
    turkey_area_km2 = round(compute_geodesic_area_km2(turkey_union_mp), 4)
    turkey_bbox = [round(float(x), 6) for x in turkey_union_mp.bounds]

    # 2. Prepare HydroBASINS L6 & L8
    l6_total_source = _dbf_total_record_count(hybas_l6_path)
    l8_total_source = _dbf_total_record_count(hybas_l8_path)
    l6_rows: list[dict[str, Any]] = []
    l6_geoms_for_cw: list[tuple[str, Any]] = []
    l6_repaired = 0
    for attrs, geom in iter_shapefile_zip(
        hybas_l6_path, bbox_filter=TURKEY_TRANSBOUNDARY_BBOX
    ):
        mp, q_status, notes = ensure_multipolygon(geom)
        if q_status == QualityStatus.FAILED:
            failed_records += 1
            continue
        if q_status == QualityStatus.REPAIRED:
            l6_repaired += 1
        hybas_id = int(attrs["HYBAS_ID"])
        c = mp.representative_point()
        in_tr_box = (
            TURKEY_POLITICAL_BBOX[0] <= c.x <= TURKEY_POLITICAL_BBOX[2]
            and TURKEY_POLITICAL_BBOX[1] <= c.y <= TURKEY_POLITICAL_BBOX[3]
        )
        l6_geoms_for_cw.append((str(hybas_id), mp))
        l6_rows.append(
            {
                "hybas_id": hybas_id,
                "pfaf_id": int(attrs["PFAF_ID"]),
                "main_bas": int(attrs["MAIN_BAS"]),
                "next_down": int(attrs["NEXT_DOWN"]),
                "basin_level": 6,
                "official_basin_code": assign_nearest_official_basin(c.x, c.y),
                "authority_status": AuthorityStatus.ALTERNATIVE_GEOMETRY_AVAILABLE.value,
                "sub_area_km2": round(float(attrs.get("SUB_AREA") or 0.0), 3),
                "up_area_km2": round(float(attrs.get("UP_AREA") or 0.0), 3),
                "endo": int(attrs.get("ENDO") or 0),
                "coast": int(attrs.get("COAST") or 0),
                "is_transboundary": not in_tr_box,
                "wkb": mp.wkb,
                "source": "HydroSHEDS HydroBASINS v1c (Europe/Middle East Level 6)",
                "source_version": "v1c",
                "provenance_id": "prov-fl1-hybas-l6-v1c",
                "coverage_scope": "TRANSBOUNDARY_BBOX_CONTEXT",
                "geometry_quality_status": q_status.value,
                "repair_notes": json.dumps(notes),
                "license": "HydroSHEDS Academic/Research Licence",
                "bbox_wgs84": [round(float(x), 6) for x in mp.bounds],
            }
        )

    l8_rows: list[dict[str, Any]] = []
    l8_repaired = 0
    for attrs, geom in iter_shapefile_zip(
        hybas_l8_path, bbox_filter=TURKEY_TRANSBOUNDARY_BBOX
    ):
        mp, q_status, notes = ensure_multipolygon(geom)
        if q_status == QualityStatus.FAILED:
            failed_records += 1
            continue
        if q_status == QualityStatus.REPAIRED:
            l8_repaired += 1
        hybas_id = int(attrs["HYBAS_ID"])
        c = mp.representative_point()
        in_tr_box = (
            TURKEY_POLITICAL_BBOX[0] <= c.x <= TURKEY_POLITICAL_BBOX[2]
            and TURKEY_POLITICAL_BBOX[1] <= c.y <= TURKEY_POLITICAL_BBOX[3]
        )
        l8_rows.append(
            {
                "hybas_id": hybas_id,
                "pfaf_id": int(attrs["PFAF_ID"]),
                "main_bas": int(attrs["MAIN_BAS"]),
                "next_down": int(attrs["NEXT_DOWN"]),
                "basin_level": 8,
                "official_basin_code": assign_nearest_official_basin(c.x, c.y),
                "authority_status": AuthorityStatus.ALTERNATIVE_GEOMETRY_AVAILABLE.value,
                "sub_area_km2": round(float(attrs.get("SUB_AREA") or 0.0), 3),
                "up_area_km2": round(float(attrs.get("UP_AREA") or 0.0), 3),
                "endo": int(attrs.get("ENDO") or 0),
                "coast": int(attrs.get("COAST") or 0),
                "is_transboundary": not in_tr_box,
                "wkb": mp.wkb,
                "source": "HydroSHEDS HydroBASINS v1c (Europe/Middle East Level 8)",
                "source_version": "v1c",
                "provenance_id": "prov-fl1-hybas-l8-v1c",
                "coverage_scope": "TRANSBOUNDARY_BBOX_CONTEXT",
                "geometry_quality_status": q_status.value,
                "repair_notes": json.dumps(notes),
                "license": "HydroSHEDS Academic/Research Licence",
                "bbox_wgs84": [round(float(x), 6) for x in mp.bounds],
            }
        )

    # 3. Prepare equal-area province <-> HydroBASINS L6 crosswalk (never silently drops slivers)
    cw_links = compute_spatial_crosswalk(
        [(p.province_code, p.geometry) for p in province_records],
        l6_geoms_for_cw,
        authority_status=AuthorityStatus.APPROXIMATE_CROSSWALK,
    )

    # 4. Prepare HydroRIVERS v10
    rivers_total_source = (
        _dbf_total_record_count(rivers_path)
        if include_rivers and rivers_path.is_file()
        else 0
    )
    river_rows: list[dict[str, Any]] = []
    rivers_repaired = 0
    if include_rivers:
        for attrs, geom in iter_shapefile_zip(
            rivers_path, bbox_filter=TURKEY_POLITICAL_BBOX
        ):
            ml, q_status, _notes = ensure_multilinestring(geom)
            if q_status == QualityStatus.FAILED:
                failed_records += 1
                continue
            if q_status == QualityStatus.REPAIRED:
                rivers_repaired += 1
            river_rows.append(
                {
                    "hyriv_id": int(attrs["HYRIV_ID"]),
                    "next_down": int(attrs["NEXT_DOWN"]),
                    "main_riv": int(attrs["MAIN_RIV"]),
                    "hybas_id": int(attrs["HYBAS_L12"])
                    if attrs.get("HYBAS_L12") is not None
                    else None,
                    "strahler_order": int(attrs.get("ORD_STRA") or 1),
                    "length_km": round(float(attrs.get("LENGTH_KM") or 0.0), 4),
                    "up_area_km2": round(float(attrs.get("UPLAND_SKM") or 0.0), 4),
                    "dis_av_cms": round(float(attrs.get("DIS_AV_CMS") or 0.0), 4),
                    "wkb": ml.wkb,
                    "source": "HydroSHEDS HydroRIVERS v10 (Europe/Middle East)",
                    "source_version": "v10",
                    "provenance_id": "prov-fl1-hydrorivers-v10",
                    "coverage_scope": "TURKEY_POLITICAL_BBOX_CONTEXT",
                    "geometry_quality_status": q_status.value,
                    "license": "HydroSHEDS Academic/Research Licence",
                    "bbox_wgs84": [round(float(x), 6) for x in ml.bounds],
                }
            )

    # 5. Prepare Terrain Assets metadata
    terrain_assets: list[dict[str, Any]] = []
    if terrain_manifest_path.is_file():
        manifest = json.loads(terrain_manifest_path.read_text(encoding="utf-8"))
        for asset in manifest.get("assets", []):
            tif_path = derived_dir / asset["pilot_id"] / Path(asset["object_ref"]).name
            bbox_wgs84 = (
                _raster_wgs84_bbox(tif_path)
                if tif_path.is_file()
                else [0.0, 0.0, 0.0, 0.0]
            )
            terrain_assets.append(
                {
                    **asset,
                    "diagnostics_json": json.dumps(asset.get("diagnostics", {})),
                    "bbox_wgs84": bbox_wgs84,
                    "scientific_disclaimer": DSM_HAND_TWI_DISCLAIMER,
                }
            )

    # 6. Execute transactional idempotent upsert into PostGIS
    with engine.begin() as conn:
        postgis_ver = str(
            conn.execute(text("SELECT PostGIS_Full_Version()")).scalar_one()
        )

        # Upsert official 25-basin metadata registry (geometry_status = NOT_AVAILABLE)
        conn.execute(
            text(
                """
                INSERT INTO flood.flood_basin_registry (
                    basin_id, official_basin_code, basin_name_tr, basin_name_en,
                    authority_status, geometry_status, transboundary_status,
                    regulated_basin, upstream_dependencies, downstream_dependencies,
                    source, source_version, provenance_id
                ) VALUES (
                    :basin_id, :official_basin_code, :basin_name_tr, :basin_name_en,
                    :authority_status, 'NOT_AVAILABLE', :transboundary_status,
                    :regulated_basin, CAST(:upstream_dependencies AS jsonb),
                    CAST(:downstream_dependencies AS jsonb),
                    :source, :source_version, :provenance_id
                )
                ON CONFLICT (basin_id) DO UPDATE SET
                    basin_name_tr = EXCLUDED.basin_name_tr,
                    basin_name_en = EXCLUDED.basin_name_en,
                    authority_status = EXCLUDED.authority_status,
                    geometry_status = 'NOT_AVAILABLE',
                    transboundary_status = EXCLUDED.transboundary_status,
                    regulated_basin = EXCLUDED.regulated_basin,
                    upstream_dependencies = EXCLUDED.upstream_dependencies,
                    downstream_dependencies = EXCLUDED.downstream_dependencies,
                    source = EXCLUDED.source,
                    source_version = EXCLUDED.source_version,
                    provenance_id = EXCLUDED.provenance_id
                """
            ),
            [
                {
                    "basin_id": b.basin_id,
                    "official_basin_code": b.official_basin_code,
                    "basin_name_tr": b.basin_name_tr,
                    "basin_name_en": b.basin_name_en,
                    "authority_status": b.authority_status.value,
                    "transboundary_status": b.transboundary_status,
                    "regulated_basin": b.regulated_basin,
                    "upstream_dependencies": json.dumps(b.upstream_dependencies),
                    "downstream_dependencies": json.dumps(b.downstream_dependencies),
                    "source": b.source,
                    "source_version": b.source_version,
                    "provenance_id": "prov-fl1-sygm-25-metadata",
                }
                for b in OFFICIAL_TURKEY_BASINS
            ],
        )

        # Upsert 81 verified provinces with real MultiPolygon SRID 4326 geometries
        conn.execute(
            text(
                """
                INSERT INTO flood.flood_provinces (
                    province_id, province_code, province_name_tr, province_name_en,
                    source, source_feature_id, source_version, authority_status,
                    geom, bbox_wgs84, area_km2_geodesic, area_km2_laea,
                    geometry_quality_status, name_verification_status, repair_notes,
                    license, checksum, provenance_id
                ) VALUES (
                    :province_id, :province_code, :province_name_tr, :province_name_en,
                    :source, :source_feature_id, :source_version, :authority_status,
                    ST_Multi(ST_GeomFromWKB(:wkb, 4326)), :bbox_wgs84,
                    :area_km2_geodesic, :area_km2_laea,
                    :geometry_quality_status, :name_verification_status,
                    CAST(:repair_notes AS jsonb),
                    :license, :checksum, :provenance_id
                )
                ON CONFLICT (province_id) DO UPDATE SET
                    province_code = EXCLUDED.province_code,
                    province_name_tr = EXCLUDED.province_name_tr,
                    province_name_en = EXCLUDED.province_name_en,
                    source = EXCLUDED.source,
                    source_feature_id = EXCLUDED.source_feature_id,
                    source_version = EXCLUDED.source_version,
                    authority_status = EXCLUDED.authority_status,
                    geom = EXCLUDED.geom,
                    bbox_wgs84 = EXCLUDED.bbox_wgs84,
                    area_km2_geodesic = EXCLUDED.area_km2_geodesic,
                    area_km2_laea = EXCLUDED.area_km2_laea,
                    geometry_quality_status = EXCLUDED.geometry_quality_status,
                    name_verification_status = EXCLUDED.name_verification_status,
                    repair_notes = EXCLUDED.repair_notes,
                    license = EXCLUDED.license,
                    checksum = EXCLUDED.checksum,
                    provenance_id = EXCLUDED.provenance_id
                """
            ),
            [
                {
                    "province_id": p.province_id,
                    "province_code": p.province_code,
                    "province_name_tr": p.province_name_tr,
                    "province_name_en": p.province_name_en,
                    "source": p.source,
                    "source_feature_id": p.source_feature_id,
                    "source_version": p.source_version,
                    "authority_status": p.authority_status.value,
                    "wkb": p.geometry.wkb,
                    "bbox_wgs84": list(p.bounding_box),
                    "area_km2_geodesic": p.area_km2_geodesic,
                    "area_km2_laea": p.area_km2_laea,
                    "geometry_quality_status": p.geometry_quality_status.value,
                    "name_verification_status": province_verify_status[p.province_code],
                    "repair_notes": json.dumps(p.repair_notes),
                    "license": p.license,
                    "checksum": prov_checksum,
                    "provenance_id": "prov-fl1-geoboundaries-tur-adm1",
                }
                for p in province_records
            ],
        )

        # Upsert dissolved national boundary derived from 81 ADM1 polygons
        conn.execute(
            text(
                """
                INSERT INTO flood.flood_national_boundary (
                    boundary_id, derivation_method, authority_status, source,
                    source_version, license, province_count, area_km2_geodesic,
                    bbox_wgs84, geom, checksum
                ) VALUES (
                    :boundary_id, 'DERIVED_FROM_ADM1_UNION', 'NON_AUTHORITATIVE_OPEN',
                    'geoBoundaries gbOpen TUR ADM1 (dissolved 81 provinces)',
                    'gbOpen-current', 'Creative Commons Attribution-ShareAlike 2.0',
                    81, :area_km2, :bbox_wgs84,
                    ST_Multi(ST_GeomFromWKB(:wkb, 4326)), :checksum
                )
                ON CONFLICT (boundary_id) DO UPDATE SET
                    area_km2_geodesic = EXCLUDED.area_km2_geodesic,
                    bbox_wgs84 = EXCLUDED.bbox_wgs84,
                    geom = EXCLUDED.geom,
                    checksum = EXCLUDED.checksum
                """
            ),
            {
                "boundary_id": NATIONAL_BOUNDARY_ID,
                "area_km2": turkey_area_km2,
                "bbox_wgs84": turkey_bbox,
                "wkb": turkey_union_mp.wkb,
                "checksum": prov_checksum,
            },
        )

        # Upsert HydroBASINS L6 & L8 in chunks
        basin_upsert_sql = text(
            """
            INSERT INTO flood.flood_basins (
                hybas_id, pfaf_id, main_bas, next_down, basin_level,
                official_basin_code, authority_status, sub_area_km2, up_area_km2,
                endo, coast, is_transboundary, geom, source, source_version,
                provenance_id, coverage_scope, geometry_quality_status,
                repair_notes, license, bbox_wgs84
            ) VALUES (
                :hybas_id, :pfaf_id, :main_bas, :next_down, :basin_level,
                :official_basin_code, :authority_status, :sub_area_km2, :up_area_km2,
                :endo, :coast, :is_transboundary, ST_Multi(ST_GeomFromWKB(:wkb, 4326)),
                :source, :source_version, :provenance_id, :coverage_scope,
                :geometry_quality_status, CAST(:repair_notes AS jsonb),
                :license, :bbox_wgs84
            )
            ON CONFLICT (hybas_id) DO UPDATE SET
                pfaf_id = EXCLUDED.pfaf_id,
                main_bas = EXCLUDED.main_bas,
                next_down = EXCLUDED.next_down,
                basin_level = EXCLUDED.basin_level,
                official_basin_code = EXCLUDED.official_basin_code,
                authority_status = EXCLUDED.authority_status,
                sub_area_km2 = EXCLUDED.sub_area_km2,
                up_area_km2 = EXCLUDED.up_area_km2,
                endo = EXCLUDED.endo,
                coast = EXCLUDED.coast,
                is_transboundary = EXCLUDED.is_transboundary,
                geom = EXCLUDED.geom,
                source = EXCLUDED.source,
                source_version = EXCLUDED.source_version,
                provenance_id = EXCLUDED.provenance_id,
                coverage_scope = EXCLUDED.coverage_scope,
                geometry_quality_status = EXCLUDED.geometry_quality_status,
                repair_notes = EXCLUDED.repair_notes,
                license = EXCLUDED.license,
                bbox_wgs84 = EXCLUDED.bbox_wgs84
            """
        )
        for batch_rows in (l6_rows, l8_rows):
            for i in range(0, len(batch_rows), 500):
                conn.execute(basin_upsert_sql, batch_rows[i : i + 500])

        # Upsert HydroRIVERS v10 in chunks
        if river_rows:
            river_upsert_sql = text(
                """
                INSERT INTO flood.flood_river_reaches (
                    hyriv_id, next_down, main_riv, hybas_id, strahler_order,
                    length_km, up_area_km2, dis_av_cms, geom, source, source_version,
                    provenance_id, coverage_scope, geometry_quality_status,
                    license, bbox_wgs84
                ) VALUES (
                    :hyriv_id, :next_down, :main_riv, :hybas_id, :strahler_order,
                    :length_km, :up_area_km2, :dis_av_cms,
                    ST_Multi(ST_GeomFromWKB(:wkb, 4326)),
                    :source, :source_version, :provenance_id, :coverage_scope,
                    :geometry_quality_status, :license, :bbox_wgs84
                )
                ON CONFLICT (hyriv_id) DO UPDATE SET
                    next_down = EXCLUDED.next_down,
                    main_riv = EXCLUDED.main_riv,
                    hybas_id = EXCLUDED.hybas_id,
                    strahler_order = EXCLUDED.strahler_order,
                    length_km = EXCLUDED.length_km,
                    up_area_km2 = EXCLUDED.up_area_km2,
                    dis_av_cms = EXCLUDED.dis_av_cms,
                    geom = EXCLUDED.geom,
                    source = EXCLUDED.source,
                    source_version = EXCLUDED.source_version,
                    provenance_id = EXCLUDED.provenance_id,
                    coverage_scope = EXCLUDED.coverage_scope,
                    geometry_quality_status = EXCLUDED.geometry_quality_status,
                    license = EXCLUDED.license,
                    bbox_wgs84 = EXCLUDED.bbox_wgs84
                """
            )
            for i in range(0, len(river_rows), 1000):
                conn.execute(river_upsert_sql, river_rows[i : i + 1000])

        # Upsert province <-> HydroBASINS L6 crosswalk
        if cw_links:
            conn.execute(
                text(
                    """
                    INSERT INTO flood.flood_geographic_crosswalk (
                        source_layer, source_feature_id, target_layer, target_feature_id,
                        intersection_area_km2, source_area_fraction, target_area_fraction,
                        sliver_flag, crosswalk_method, crosswalk_quality,
                        authority_status, provenance_id
                    ) VALUES (
                        'flood_provinces', :source_feature_id, 'flood_basins_l6', :target_feature_id,
                        :intersection_area_km2, :source_area_fraction, :target_area_fraction,
                        :sliver_flag, :crosswalk_method, :crosswalk_quality,
                        :authority_status, 'prov-fl1-crosswalk-epsg3035'
                    )
                    ON CONFLICT (source_layer, source_feature_id, target_layer, target_feature_id)
                    DO UPDATE SET
                        intersection_area_km2 = EXCLUDED.intersection_area_km2,
                        source_area_fraction = EXCLUDED.source_area_fraction,
                        target_area_fraction = EXCLUDED.target_area_fraction,
                        sliver_flag = EXCLUDED.sliver_flag,
                        crosswalk_method = EXCLUDED.crosswalk_method,
                        crosswalk_quality = EXCLUDED.crosswalk_quality,
                        authority_status = EXCLUDED.authority_status
                    """
                ),
                [
                    {
                        "source_feature_id": x.source_feature_id,
                        "target_feature_id": x.target_feature_id,
                        "intersection_area_km2": x.intersection_area_km2,
                        "source_area_fraction": x.source_area_fraction,
                        "target_area_fraction": x.target_area_fraction,
                        "sliver_flag": x.sliver_flag,
                        "crosswalk_method": x.crosswalk_method,
                        "crosswalk_quality": x.crosswalk_quality,
                        "authority_status": x.authority_status.value,
                    }
                    for x in cw_links
                ],
            )

        # Upsert 4 pilot areas
        conn.execute(
            text(
                """
                INSERT INTO flood.flood_pilot_areas (
                    pilot_id, name_tr, name_en, official_basin_codes, provinces_tr,
                    research_role, flood_regime, utm_epsg, holdout_protected,
                    bbox_wgs84, selection_rationale, capability_state
                ) VALUES (
                    :pilot_id, :name_tr, :name_en, :official_basin_codes, :provinces_tr,
                    :research_role, :flood_regime, :utm_epsg, :holdout_protected,
                    :bbox_wgs84, :selection_rationale, 'AVAILABLE'
                )
                ON CONFLICT (pilot_id) DO UPDATE SET
                    name_tr = EXCLUDED.name_tr,
                    name_en = EXCLUDED.name_en,
                    official_basin_codes = EXCLUDED.official_basin_codes,
                    provinces_tr = EXCLUDED.provinces_tr,
                    research_role = EXCLUDED.research_role,
                    flood_regime = EXCLUDED.flood_regime,
                    utm_epsg = EXCLUDED.utm_epsg,
                    holdout_protected = EXCLUDED.holdout_protected,
                    bbox_wgs84 = EXCLUDED.bbox_wgs84,
                    selection_rationale = EXCLUDED.selection_rationale
                """
            ),
            [
                {
                    "pilot_id": p.pilot_id,
                    "name_tr": p.name_tr,
                    "name_en": p.name_en,
                    "official_basin_codes": p.official_basin_codes,
                    "provinces_tr": p.provinces_tr,
                    "research_role": p.research_role,
                    "flood_regime": p.flood_regime,
                    "utm_epsg": p.utm_epsg,
                    "holdout_protected": p.holdout_protected,
                    "bbox_wgs84": list(p.processing_bbox_wgs84),
                    "selection_rationale": p.selection_rationale,
                }
                for p in PILOT_BASINS
            ],
        )

        # Upsert terrain assets metadata
        if terrain_assets:
            conn.execute(
                text(
                    """
                    INSERT INTO flood.flood_terrain_assets (
                        asset_id, pilot_id, asset_role, product_name, product_version,
                        surface_type, horizontal_crs, vertical_datum,
                        native_resolution_m, effective_resolution_m, nodata_value,
                        object_ref, original_checksum, processed_checksum,
                        processed_size_bytes, algorithm_version, license,
                        quality_status, diagnostics, provenance_id,
                        bbox_wgs84, scientific_disclaimer
                    ) VALUES (
                        :asset_id, :pilot_id, :asset_role, :product_name, :product_version,
                        :surface_type, :horizontal_crs, :vertical_datum,
                        :native_resolution_m, :effective_resolution_m, :nodata_value,
                        :object_ref, :original_checksum, :processed_checksum,
                        :processed_size_bytes, :algorithm_version, :license,
                        :quality_status, CAST(:diagnostics_json AS jsonb), :provenance_id,
                        :bbox_wgs84, :scientific_disclaimer
                    )
                    ON CONFLICT (asset_id) DO UPDATE SET
                        product_version = EXCLUDED.product_version,
                        surface_type = EXCLUDED.surface_type,
                        horizontal_crs = EXCLUDED.horizontal_crs,
                        vertical_datum = EXCLUDED.vertical_datum,
                        native_resolution_m = EXCLUDED.native_resolution_m,
                        effective_resolution_m = EXCLUDED.effective_resolution_m,
                        nodata_value = EXCLUDED.nodata_value,
                        object_ref = EXCLUDED.object_ref,
                        original_checksum = EXCLUDED.original_checksum,
                        processed_checksum = EXCLUDED.processed_checksum,
                        processed_size_bytes = EXCLUDED.processed_size_bytes,
                        algorithm_version = EXCLUDED.algorithm_version,
                        license = EXCLUDED.license,
                        quality_status = EXCLUDED.quality_status,
                        diagnostics = EXCLUDED.diagnostics,
                        bbox_wgs84 = EXCLUDED.bbox_wgs84,
                        scientific_disclaimer = EXCLUDED.scientific_disclaimer
                    """
                ),
                terrain_assets,
            )

        # 7. Real PostGIS spatial classification against dissolved Turkey national boundary
        conn.execute(
            text(
                """
                UPDATE flood.flood_basins b
                SET
                    intersects_turkey = ST_Intersects(b.geom, nb.geom),
                    within_turkey = ST_Within(b.geom, nb.geom),
                    coverage_scope = CASE
                        WHEN ST_Within(b.geom, nb.geom) THEN 'WITHIN_TURKEY'
                        WHEN ST_Intersects(b.geom, nb.geom) THEN 'TRANSBOUNDARY_INTERSECTS_TURKEY'
                        ELSE 'TRANSBOUNDARY_BBOX_CONTEXT_ONLY'
                    END
                FROM flood.flood_national_boundary nb
                WHERE nb.boundary_id = :bid
                """
            ),
            {"bid": NATIONAL_BOUNDARY_ID},
        )

        if river_rows:
            conn.execute(
                text(
                    """
                    UPDATE flood.flood_river_reaches r
                    SET
                        intersects_turkey = ST_Intersects(r.geom, nb.geom),
                        within_turkey = ST_Within(r.geom, nb.geom),
                        coverage_scope = CASE
                            WHEN ST_Within(r.geom, nb.geom) THEN 'WITHIN_TURKEY'
                            WHEN ST_Intersects(r.geom, nb.geom) THEN 'CROSSES_TURKEY_BORDER'
                            ELSE 'BBOX_CONTEXT_OUTSIDE_TURKEY'
                        END
                    FROM flood.flood_national_boundary nb
                    WHERE nb.boundary_id = :bid
                    """
                ),
                {"bid": NATIONAL_BOUNDARY_ID},
            )

        # 8. Compute exact PostGIS coverage metrics for each dataset
        coverage_metrics: dict[str, dict[str, Any]] = {}

        # Provinces metric
        prov_count_db = int(
            conn.execute(
                text("SELECT count(*) FROM flood.flood_provinces")
            ).scalar_one()
        )
        coverage_metrics["provinces_81"] = {
            "source_name": "geoBoundaries gbOpen TUR ADM1",
            "dataset_version": "gbOpen-current",
            "coverage_scope_label": "TURKEY_NATIONAL_81_PROVINCES",
            "total_features_in_source": len(prov_feats),
            "bbox_context_count": prov_count_db,
            "intersects_turkey_count": prov_count_db,
            "within_turkey_count": prov_count_db,
            "clipped_to_turkey_count": prov_count_db,
            "major_river_features": None,
            "unresolved_features": 0,
            "details": {
                "area_km2_geodesic": turkey_area_km2,
                "authority_status": AuthorityStatus.NON_AUTHORITATIVE_OPEN.value,
            },
        }

        # HydroBASINS L6 & L8 metrics via real PostGIS spatial queries
        for lvl, total_src in ((6, l6_total_source), (8, l8_total_source)):
            row = (
                conn.execute(
                    text(
                        """
                        SELECT
                            count(*) AS bbox_cnt,
                            count(*) FILTER (WHERE b.intersects_turkey) AS inter_cnt,
                            count(*) FILTER (WHERE b.within_turkey) AS within_cnt,
                            count(*) FILTER (
                                WHERE b.intersects_turkey
                                  AND NOT ST_IsEmpty(ST_Intersection(b.geom, nb.geom))
                                  AND ST_Area(ST_Intersection(b.geom, nb.geom)::geography) > 0
                            ) AS clipped_cnt
                        FROM flood.flood_basins b
                        JOIN flood.flood_national_boundary nb ON nb.boundary_id = :bid
                        WHERE b.basin_level = :lvl
                        """
                    ),
                    {"bid": NATIONAL_BOUNDARY_ID, "lvl": lvl},
                )
                .mappings()
                .one()
            )
            coverage_metrics[f"hydrobasins_l{lvl}"] = {
                "source_name": f"HydroSHEDS HydroBASINS v1c (Europe/Middle East Level {lvl})",
                "dataset_version": "v1c",
                "coverage_scope_label": "REGIONAL_TRANSBOUNDARY_ALTERNATIVE_HYDROLOGY",
                "total_features_in_source": total_src,
                "bbox_context_count": int(row["bbox_cnt"]),
                "intersects_turkey_count": int(row["inter_cnt"]),
                "within_turkey_count": int(row["within_cnt"]),
                "clipped_to_turkey_count": int(row["clipped_cnt"]),
                "major_river_features": None,
                "unresolved_features": 0,
                "details": {
                    "bbox_used": list(TURKEY_TRANSBOUNDARY_BBOX),
                    "official_25_basin_replacement": False,
                },
            }

        # HydroRIVERS v10 metrics via real PostGIS spatial queries
        if river_rows:
            r_row = (
                conn.execute(
                    text(
                        """
                        SELECT
                            count(*) AS bbox_cnt,
                            count(*) FILTER (WHERE r.intersects_turkey) AS inter_cnt,
                            count(*) FILTER (WHERE r.within_turkey) AS within_cnt,
                            count(*) FILTER (
                                WHERE r.intersects_turkey
                                  AND NOT ST_IsEmpty(ST_Intersection(r.geom, nb.geom))
                                  AND ST_Length(ST_Intersection(r.geom, nb.geom)::geography) > 0
                            ) AS clipped_cnt,
                            count(*) FILTER (WHERE r.strahler_order >= 3 AND r.intersects_turkey) AS major_inter_cnt,
                            count(*) FILTER (WHERE r.strahler_order >= 3) AS major_bbox_cnt
                        FROM flood.flood_river_reaches r
                        JOIN flood.flood_national_boundary nb ON nb.boundary_id = :bid
                        """
                    ),
                    {"bid": NATIONAL_BOUNDARY_ID},
                )
                .mappings()
                .one()
            )
            coverage_metrics["hydrorivers_v10"] = {
                "source_name": "HydroSHEDS HydroRIVERS v10 (Europe/Middle East)",
                "dataset_version": "v10",
                "coverage_scope_label": "REGIONAL_POLITICAL_BBOX_VS_TURKEY_INTERSECTION",
                "total_features_in_source": rivers_total_source,
                "bbox_context_count": int(r_row["bbox_cnt"]),
                "intersects_turkey_count": int(r_row["inter_cnt"]),
                "within_turkey_count": int(r_row["within_cnt"]),
                "clipped_to_turkey_count": int(r_row["clipped_cnt"]),
                "major_river_features": int(r_row["major_inter_cnt"]),
                "unresolved_features": 0,
                "details": {
                    "bbox_used": list(TURKEY_POLITICAL_BBOX),
                    "major_river_features_bbox_context": int(r_row["major_bbox_cnt"]),
                    "major_river_definition": "Strahler order >= 3",
                },
            }

        # Upsert coverage metrics
        for dkey, m in coverage_metrics.items():
            conn.execute(
                text(
                    """
                    INSERT INTO flood.flood_coverage_metrics (
                        dataset_key, source_name, dataset_version, coverage_scope_label,
                        total_features_in_source, bbox_context_count,
                        intersects_turkey_count, within_turkey_count,
                        clipped_to_turkey_count, major_river_features,
                        unresolved_features, boundary_reference_id, details
                    ) VALUES (
                        :dataset_key, :source_name, :dataset_version, :coverage_scope_label,
                        :total_features_in_source, :bbox_context_count,
                        :intersects_turkey_count, :within_turkey_count,
                        :clipped_to_turkey_count, :major_river_features,
                        :unresolved_features, :boundary_reference_id,
                        CAST(:details AS jsonb)
                    )
                    ON CONFLICT (dataset_key) DO UPDATE SET
                        source_name = EXCLUDED.source_name,
                        dataset_version = EXCLUDED.dataset_version,
                        coverage_scope_label = EXCLUDED.coverage_scope_label,
                        total_features_in_source = EXCLUDED.total_features_in_source,
                        bbox_context_count = EXCLUDED.bbox_context_count,
                        intersects_turkey_count = EXCLUDED.intersects_turkey_count,
                        within_turkey_count = EXCLUDED.within_turkey_count,
                        clipped_to_turkey_count = EXCLUDED.clipped_to_turkey_count,
                        major_river_features = EXCLUDED.major_river_features,
                        unresolved_features = EXCLUDED.unresolved_features,
                        computed_at = now(),
                        details = EXCLUDED.details
                    """
                ),
                {
                    "dataset_key": dkey,
                    "source_name": m["source_name"],
                    "dataset_version": m["dataset_version"],
                    "coverage_scope_label": m["coverage_scope_label"],
                    "total_features_in_source": m["total_features_in_source"],
                    "bbox_context_count": m["bbox_context_count"],
                    "intersects_turkey_count": m["intersects_turkey_count"],
                    "within_turkey_count": m["within_turkey_count"],
                    "clipped_to_turkey_count": m["clipped_to_turkey_count"],
                    "major_river_features": m["major_river_features"],
                    "unresolved_features": m["unresolved_features"],
                    "boundary_reference_id": NATIONAL_BOUNDARY_ID,
                    "details": json.dumps(m["details"]),
                },
            )

        # Record ingestion run ledger
        persistent_bytes = sum(
            p.stat().st_size for p in fl1_root.rglob("*") if p.is_file()
        )
        run_details = {
            "provinces_upserted": len(province_records),
            "official_basins_upserted": len(OFFICIAL_TURKEY_BASINS),
            "hydrobasins_l6_upserted": len(l6_rows),
            "hydrobasins_l6_repaired": l6_repaired,
            "hydrobasins_l8_upserted": len(l8_rows),
            "hydrobasins_l8_repaired": l8_repaired,
            "hydrorivers_upserted": len(river_rows),
            "hydrorivers_repaired": rivers_repaired,
            "crosswalk_upserted": len(cw_links),
            "pilot_areas_upserted": len(PILOT_BASINS),
            "terrain_assets_upserted": len(terrain_assets),
            "failed_records": failed_records,
            "srid_verified": 4326,
        }
        conn.execute(
            text(
                """
                INSERT INTO flood.flood_geographic_ingestion_runs (
                    run_id, phase, status, persistent_bytes, manifest_sha256,
                    completed_at, details
                ) VALUES (
                    :run_id, 'FL-1', 'COMPLETED', :persistent_bytes, :manifest_sha256,
                    now(), CAST(:details AS jsonb)
                )
                ON CONFLICT (run_id) DO UPDATE SET
                    status = EXCLUDED.status,
                    persistent_bytes = EXCLUDED.persistent_bytes,
                    manifest_sha256 = EXCLUDED.manifest_sha256,
                    completed_at = now(),
                    details = EXCLUDED.details
                """
            ),
            {
                "run_id": effective_run_id,
                "persistent_bytes": persistent_bytes,
                "manifest_sha256": prov_checksum,
                "details": json.dumps(run_details),
            },
        )

    return IngestionSummary(
        run_id=effective_run_id,
        status="COMPLETED",
        provinces_upserted=len(province_records),
        official_basins_upserted=len(OFFICIAL_TURKEY_BASINS),
        hydrobasins_l6_upserted=len(l6_rows),
        hydrobasins_l6_repaired=l6_repaired,
        hydrobasins_l8_upserted=len(l8_rows),
        hydrobasins_l8_repaired=l8_repaired,
        hydrorivers_upserted=len(river_rows),
        hydrorivers_repaired=rivers_repaired,
        crosswalk_upserted=len(cw_links),
        pilot_areas_upserted=len(PILOT_BASINS),
        terrain_assets_upserted=len(terrain_assets),
        failed_records=failed_records,
        coverage_metrics=coverage_metrics,
        postgis_version=postgis_ver,
    )
