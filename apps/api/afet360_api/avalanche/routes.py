"""AVALANCHE-1: Read-Only FastAPI Foundation & National Terrain Endpoints under /api/v1/avalanche.

Enforces:
- Strictly read-only GET routes (25 total: 11 AV-0 + 14 AV-1; zero writes, zero background downloads).
- Bounded pagination (limit 1..200, offset >= 0), bbox validation, 2 MiB geometry cap, 5000ms statement timeout.
- Honest database state: CONNECTED_EMPTY, CONNECTED_POPULATED, HTTP 503 on DB_UNAVAILABLE.
- Strict separation of synthetic records (is_synthetic = FALSE), NULL vs NOT_AVAILABLE,
  and raster metadata vs renderable layers (zero fake raster URLs).
"""

from __future__ import annotations

import json
import math
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncConnection

from ..operational.routes import operational_connection
from . import IMMUTABLE_AVALANCHE_STATUS
from .method_registry import AVALANCHE_METHOD_REGISTRY
from .readiness import (
    build_avalanche_data_quality,
    build_avalanche_events_readiness,
    build_avalanche_geography_overview,
    build_avalanche_limitations,
    build_avalanche_model_readiness,
    build_avalanche_overview,
)
from .source_registry import (
    AVALANCHE_SOURCE_REGISTRY,
    is_avalanche_source_eligible_for_acquisition,
)
from .taxonomy import AVALANCHE_CROSS_HAZARD_HANDOFFS, AVALANCHE_TAXONOMY_REGISTRY
from .variable_registry import AVALANCHE_VARIABLE_REGISTRY

router = APIRouter(prefix="/api/v1/avalanche", tags=["avalanche"])
Database = Annotated[AsyncConnection, Depends(operational_connection)]

MAX_GEOMETRY_RESPONSE_BYTES: int = 2 * 1024 * 1024

_ALLOWED_AVALANCHE_TABLES: frozenset[str] = frozenset(
    {
        "avalanche_source_registry",
        "avalanche_dataset_revisions",
        "avalanche_variable_registry",
        "avalanche_method_registry",
        "avalanche_spatial_domains",
        "avalanche_historical_events",
        "avalanche_research_runs",
        "avalanche_data_quality",
        "avalanche_acquisition_manifests",
        "avalanche_observation_asset_metadata",
        "avalanche_readiness_assessments",
        "avalanche_cross_hazard_handoffs",
        "avalanche_provinces",
        "avalanche_mountain_domains",
        "avalanche_terrain_tiles",
        "avalanche_province_tile_crosswalk",
        "avalanche_terrain_derivatives",
        "avalanche_land_cover_summaries",
        "avalanche_province_terrain_summaries",
        "avalanche_artifact_provenance",
        "avalanche_coverage_assessments",
        "avalanche_terrain_qa_runs",
    }
)


async def _set_query_timeout(connection: AsyncConnection) -> None:
    await connection.execute(text("SET LOCAL statement_timeout = '5000ms'"))


async def _count_avalanche_table(connection: AsyncConnection, table_name: str) -> int:
    if table_name not in _ALLOWED_AVALANCHE_TABLES:
        raise ValueError(f"Unallowlisted avalanche table: {table_name!r}")
    try:
        await _set_query_timeout(connection)
        return int(
            (
                await connection.execute(
                    text(f"SELECT COUNT(*) FROM avalanche.{table_name}")
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc


async def _fetch_rows(
    connection: AsyncConnection, sql_query: str, params: dict[str, object] | None = None
) -> list[dict[str, object]]:
    try:
        await _set_query_timeout(connection)
        res = await connection.execute(text(sql_query), params or {})
        mappings = res.mappings()
        return [dict(r) for r in mappings.all()]
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc


def _parse_bbox(bbox: str | None) -> tuple[float, float, float, float] | None:
    if bbox is None:
        return None
    parts = [p.strip() for p in bbox.split(",")]
    if len(parts) != 4:
        raise HTTPException(
            status_code=422, detail="bbox must be min_lon,min_lat,max_lon,max_lat"
        )
    try:
        min_lon, min_lat, max_lon, max_lat = (float(x) for x in parts)
    except ValueError as exc:
        raise HTTPException(
            status_code=422, detail="bbox values must be numeric"
        ) from exc
    if not all(math.isfinite(v) for v in (min_lon, min_lat, max_lon, max_lat)):
        raise HTTPException(status_code=422, detail="bbox values must be finite")
    if not (
        -180.0 <= min_lon < max_lon <= 180.0 and -90.0 <= min_lat < max_lat <= 90.0
    ):
        raise HTTPException(
            status_code=422, detail="Invalid bbox bounds ordering or geographic range"
        )
    return min_lon, min_lat, max_lon, max_lat


def _db_status(count: int) -> str:
    return "CONNECTED_POPULATED" if count > 0 else "CONNECTED_EMPTY"


def _paginate(
    items: list[dict[str, object]], limit: int, offset: int
) -> dict[str, object]:
    total = len(items)
    sliced = items[offset : offset + limit]
    next_offset = (offset + limit) if (offset + limit) < total else None
    return {
        "total_count": total,
        "limit": limit,
        "offset": offset,
        "next_offset": next_offset,
        "items": sliced,
    }


# ============================================================================
# AV-0 Foundation Endpoints (11 GET routes — preserved)
# ============================================================================


@router.get("/overview")
async def get_avalanche_overview(connection: Database) -> dict[str, object]:
    persisted_sources = await _count_avalanche_table(
        connection, "avalanche_source_registry"
    )
    persisted_runs = await _count_avalanche_table(connection, "avalanche_research_runs")
    persisted_provinces = await _count_avalanche_table(
        connection, "avalanche_provinces"
    )
    return {
        **build_avalanche_overview(),
        "database_status": _db_status(
            persisted_sources + persisted_runs + persisted_provinces
        ),
        "persisted_record_counts": {
            "avalanche_source_registry": persisted_sources,
            "avalanche_research_runs": persisted_runs,
            "avalanche_provinces": persisted_provinces,
        },
        "read_only": True,
    }


@router.get("/capabilities")
async def get_avalanche_capabilities(connection: Database) -> dict[str, object]:
    persisted_sources = await _count_avalanche_table(
        connection, "avalanche_source_registry"
    )
    persisted_events = await _count_avalanche_table(
        connection, "avalanche_historical_events"
    )
    persisted_runs = await _count_avalanche_table(connection, "avalanche_research_runs")
    persisted_tiles = await _count_avalanche_table(
        connection, "avalanche_terrain_tiles"
    )
    return {
        "module": "avalanche",
        **IMMUTABLE_AVALANCHE_STATUS,
        "read_only": True,
        "database_status": _db_status(
            persisted_sources + persisted_events + persisted_runs + persisted_tiles
        ),
        "persisted_record_counts": {
            "avalanche_source_registry": persisted_sources,
            "avalanche_historical_events": persisted_events,
            "avalanche_research_runs": persisted_runs,
            "avalanche_terrain_tiles": persisted_tiles,
        },
        "registry_metadata_counts": {
            "scientific_concepts": len(AVALANCHE_TAXONOMY_REGISTRY),
            "sources": len(AVALANCHE_SOURCE_REGISTRY),
            "variables": len(AVALANCHE_VARIABLE_REGISTRY),
            "methods": len(AVALANCHE_METHOD_REGISTRY),
            "cross_hazard_handoffs": len(AVALANCHE_CROSS_HAZARD_HANDOFFS),
        },
        "capabilities_enabled": [
            "read_only_scientific_metadata_registries",
            "fail_closed_source_license_and_redistribution_governance",
            "canonical_10_field_historical_event_contract",
            "81_province_and_alpine_domain_geographic_framework",
            "national_terrain_dem_derivatives_and_land_cover_summaries",
            "cross_hazard_readonly_reuse_registry",
        ],
        "capabilities_disabled": [
            "live_avalanche_forecasting",
            "official_avalanche_warnings",
            "ml_model_training_and_inference",
            "automated_background_data_acquisition",
        ],
    }


@router.get("/sources")
async def get_avalanche_sources(
    connection: Database,
    category: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(
        connection, "avalanche_source_registry"
    )
    filtered = [
        s
        for s in AVALANCHE_SOURCE_REGISTRY
        if category is None or s.category.upper() == category.upper()
    ]
    items: list[dict[str, object]] = []
    for s in filtered:
        eligible, gate_reason = is_avalanche_source_eligible_for_acquisition(s)
        row = s.model_dump(mode="json")
        row["fail_closed_acquisition_eligible"] = eligible
        row["fail_closed_gate_reason"] = gate_reason
        items.append(row)
    page = _paginate(items, limit, offset)
    return {
        "database_status": _db_status(persisted_cnt),
        "persisted_record_count": persisted_cnt,
        "metadata_source": "STATIC_FAIL_CLOSED_REGISTRY",
        "official_avalanche_warning": False,
        **page,
    }


@router.get("/methods")
async def get_avalanche_methods(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(
        connection, "avalanche_method_registry"
    )
    items = [m.model_dump(mode="json") for m in AVALANCHE_METHOD_REGISTRY]
    page = _paginate(items, limit, offset)
    return {
        "database_status": _db_status(persisted_cnt),
        "persisted_record_count": persisted_cnt,
        "metadata_source": "STATIC_SCIENTIFIC_METHOD_REGISTRY",
        "foreign_threshold_validated_for_turkiye": False,
        "official_avalanche_warning": False,
        **page,
    }


@router.get("/variables")
async def get_avalanche_variables(
    connection: Database,
    category: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(
        connection, "avalanche_variable_registry"
    )
    filtered = [
        v
        for v in AVALANCHE_VARIABLE_REGISTRY
        if category is None or v.category.upper() == category.upper()
    ]
    items = [v.model_dump(mode="json") for v in filtered]
    page = _paginate(items, limit, offset)
    return {
        "database_status": _db_status(persisted_cnt),
        "persisted_record_count": persisted_cnt,
        "metadata_source": "STATIC_VARIABLE_REGISTRY",
        "monthly_swe_valid_as_daily_stability": False,
        **page,
    }


@router.get("/geography")
async def get_avalanche_geography(connection: Database) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(
        connection, "avalanche_spatial_domains"
    )
    return {
        "database_status": _db_status(persisted_cnt),
        "persisted_record_count": persisted_cnt,
        "metadata_source": "STATIC_GEOGRAPHY_FRAMEWORK",
        **build_avalanche_geography_overview(),
    }


@router.get("/events/readiness")
async def get_avalanche_events_readiness(connection: Database) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(
        connection, "avalanche_historical_events"
    )
    return {
        "database_status": _db_status(persisted_cnt),
        "persisted_record_count": persisted_cnt,
        **build_avalanche_events_readiness(),
    }


@router.get("/model-readiness")
async def get_avalanche_model_readiness(connection: Database) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(
        connection, "avalanche_readiness_assessments"
    )
    return {
        "database_status": _db_status(persisted_cnt),
        "persisted_record_count": persisted_cnt,
        **build_avalanche_model_readiness(),
    }


@router.get("/data-quality")
async def get_avalanche_data_quality(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(connection, "avalanche_data_quality")
    items = [d.model_dump(mode="json") for d in build_avalanche_data_quality()]
    page = _paginate(items, limit, offset)
    return {
        "database_status": _db_status(persisted_cnt),
        "persisted_record_count": persisted_cnt,
        "metadata_source": "STATIC_DATA_QUALITY_REGISTER",
        **page,
    }


@router.get("/limitations")
async def get_avalanche_limitations(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(
        connection, "avalanche_readiness_assessments"
    )
    items = [lim.model_dump(mode="json") for lim in build_avalanche_limitations()]
    page = _paginate(items, limit, offset)
    return {
        "database_status": _db_status(persisted_cnt),
        "persisted_record_count": persisted_cnt,
        "metadata_source": "STATIC_LIMITATIONS_REGISTER",
        "review_status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
        **page,
    }


@router.get("/cross-hazard-handoffs")
async def get_avalanche_cross_hazard_handoffs(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(
        connection, "avalanche_cross_hazard_handoffs"
    )
    items = [h.model_dump(mode="json") for h in AVALANCHE_CROSS_HAZARD_HANDOFFS]
    page = _paginate(items, limit, offset)
    return {
        "database_status": _db_status(persisted_cnt),
        "persisted_record_count": persisted_cnt,
        "metadata_source": "STATIC_CROSS_HAZARD_HANDOFF_REGISTRY",
        "other_modules_runtime_changes": 0,
        **page,
    }


# ============================================================================
# AV-1 National Geography & Terrain Endpoints (+14 GET routes -> 25 total)
# ============================================================================


@router.get("/geography/provinces")
async def get_avalanche_geography_provinces(
    connection: Database,
    bbox: str | None = Query(None),
    source_revision: str | None = Query(None),
    limit: int = Query(81, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    parsed_bbox = _parse_bbox(bbox)
    persisted_cnt = await _count_avalanche_table(connection, "avalanche_provinces")
    if persisted_cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "data_status": "NOT_AVAILABLE",
            **_paginate([], limit, offset),
        }
    clauses = ["1=1"]
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if source_revision:
        clauses.append("source_revision = :source_revision")
        params["source_revision"] = source_revision
    if parsed_bbox:
        min_lon, min_lat, max_lon, max_lat = parsed_bbox
        clauses.append(
            "bbox_max_lon >= :min_lon AND bbox_min_lon <= :max_lon "
            "AND bbox_max_lat >= :min_lat AND bbox_min_lat <= :max_lat"
        )
        params.update(
            min_lon=min_lon, min_lat=min_lat, max_lon=max_lon, max_lat=max_lat
        )
    where_sql = " AND ".join(clauses)
    rows = await _fetch_rows(
        connection,
        f"SELECT province_id, province_code, province_name, region_tr, region_en, "
        f"native_crs, geodesic_area_km2, geometry_valid, geometry_sha256, "
        f"bbox_min_lon, bbox_min_lat, bbox_max_lon, bbox_max_lat, source_revision "
        f"FROM avalanche.avalanche_provinces WHERE {where_sql} "
        f"ORDER BY province_name LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": persisted_cnt,
        "total_count": persisted_cnt,
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < persisted_cnt else None,
        "items": rows,
    }


@router.get("/geography/provinces/{province_id}")
async def get_avalanche_geography_province_detail(
    province_id: str,
    connection: Database,
) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(connection, "avalanche_provinces")
    if persisted_cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "province_id": province_id,
            "data_status": "NOT_AVAILABLE",
            "item": None,
        }
    rows = await _fetch_rows(
        connection,
        "SELECT p.province_id, p.province_code, p.province_name, p.region_tr, p.region_en, "
        "p.geodesic_area_km2, p.geometry_valid, p.geometry_sha256, p.source_revision, "
        "s.dem_covered_area_km2, s.valid_dem_area_km2, s.unassessed_area_km2, "
        "s.land_cover_covered_area_km2, s.candidate_terrain_area_km2, s.coverage_fraction, "
        "s.assessment_status, s.candidate_label "
        "FROM avalanche.avalanche_provinces p "
        "LEFT JOIN avalanche.avalanche_province_terrain_summaries s ON s.province_id = p.province_id "
        "WHERE p.province_id = :pid",
        {"pid": province_id},
    )
    if not rows:
        raise HTTPException(
            status_code=404, detail=f"Province not found: {province_id}"
        )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": persisted_cnt,
        "item": rows[0],
    }


@router.get("/geography/provinces/{province_id}/geometry")
async def get_avalanche_geography_province_geometry(
    province_id: str,
    connection: Database,
) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(connection, "avalanche_provinces")
    if persisted_cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "province_id": province_id,
            "data_status": "NOT_AVAILABLE",
            "geometry": None,
        }
    rows = await _fetch_rows(
        connection,
        "SELECT province_id, province_name, native_crs, geometry_sha256, "
        "ST_AsGeoJSON(geom) AS geojson_text "
        "FROM avalanche.avalanche_provinces WHERE province_id = :pid",
        {"pid": province_id},
    )
    if not rows:
        raise HTTPException(
            status_code=404, detail=f"Province not found: {province_id}"
        )
    geojson_text = str(rows[0]["geojson_text"])
    if len(geojson_text.encode("utf-8")) > MAX_GEOMETRY_RESPONSE_BYTES:
        raise HTTPException(
            status_code=413, detail="Geometry payload exceeds 2 MiB safety limit"
        )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": persisted_cnt,
        "province_id": rows[0]["province_id"],
        "province_name": rows[0]["province_name"],
        "native_crs": rows[0]["native_crs"],
        "geometry_sha256": rows[0]["geometry_sha256"],
        "geometry": json.loads(geojson_text),
    }


@router.get("/geography/mountain-domains")
async def get_avalanche_mountain_domains(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(
        connection, "avalanche_mountain_domains"
    )
    if persisted_cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "data_status": "NOT_AVAILABLE",
            **_paginate([], limit, offset),
        }
    rows = await _fetch_rows(
        connection,
        "SELECT domain_id, name_tr, name_en, research_priority, "
        "representative_provinces_json, total_domain_provinces_area_km2, "
        "dem_covered_area_km2, valid_dem_area_km2, candidate_terrain_area_km2, "
        "coverage_fraction, scientific_rationale, snow_climatology_context, source_revision "
        "FROM avalanche.avalanche_mountain_domains ORDER BY domain_id LIMIT :limit OFFSET :offset",
        {"limit": limit, "offset": offset},
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": persisted_cnt,
        "total_count": persisted_cnt,
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < persisted_cnt else None,
        "items": rows,
    }


@router.get("/geography/coverage")
async def get_avalanche_geography_coverage(
    connection: Database,
    source_revision: str | None = Query(None),
) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(
        connection, "avalanche_coverage_assessments"
    )
    if persisted_cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "data_status": "NOT_AVAILABLE",
            "items": [],
        }
    params: dict[str, object] = {}
    where_sql = "WHERE source_revision = :rev" if source_revision else ""
    if source_revision:
        params["rev"] = source_revision
    rows = await _fetch_rows(
        connection,
        f"SELECT assessment_id, scope_level, scope_id, total_area_km2, "
        f"dem_covered_area_km2, valid_dem_area_km2, unassessed_area_km2, "
        f"worldcover_covered_area_km2, acquired_tile_count, reused_tile_count, "
        f"missing_tile_count, coverage_fraction, source_revision, limitations_note "
        f"FROM avalanche.avalanche_coverage_assessments {where_sql} ORDER BY assessment_id",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": persisted_cnt,
        "items": rows,
    }


@router.get("/terrain/tiles")
async def get_avalanche_terrain_tiles(
    connection: Database,
    bbox: str | None = Query(None),
    source_revision: str | None = Query(None),
    acquisition_origin: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    parsed_bbox = _parse_bbox(bbox)
    persisted_cnt = await _count_avalanche_table(connection, "avalanche_terrain_tiles")
    if persisted_cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "synthetic_excluded": True,
            **_paginate([], limit, offset),
        }
    clauses = ["is_synthetic = FALSE"]
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if source_revision:
        clauses.append("source_revision = :rev")
        params["rev"] = source_revision
    if acquisition_origin:
        clauses.append("acquisition_origin = :origin")
        params["origin"] = acquisition_origin
    if parsed_bbox:
        min_lon, min_lat, max_lon, max_lat = parsed_bbox
        clauses.append(
            "(lon_sw + 1) >= :min_lon AND lon_sw <= :max_lon "
            "AND (lat_sw + 1) >= :min_lat AND lat_sw <= :max_lat"
        )
        params.update(
            min_lon=min_lon, min_lat=min_lat, max_lon=max_lon, max_lat=max_lat
        )
    rows = await _fetch_rows(
        connection,
        f"SELECT tile_id, source_id, source_revision, acquisition_origin, lat_sw, lon_sw, "
        f"turkey_intersection_km2, file_bytes, new_transfer_bytes, file_sha256, native_crs, "
        f"vertical_datum, valid_pixel_fraction, min_elevation_m, max_elevation_m, "
        f"mean_elevation_m, qc_status FROM avalanche.avalanche_terrain_tiles "
        f"WHERE {' AND '.join(clauses)} ORDER BY tile_id LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": persisted_cnt,
        "synthetic_excluded": True,
        "total_count": persisted_cnt,
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < persisted_cnt else None,
        "items": rows,
    }


@router.get("/terrain/coverage")
async def get_avalanche_terrain_coverage(connection: Database) -> dict[str, object]:
    return await get_avalanche_geography_coverage(connection)


@router.get("/terrain/derivatives")
async def get_avalanche_terrain_derivatives(
    connection: Database,
    tile_id: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(
        connection, "avalanche_terrain_derivatives"
    )
    if persisted_cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "synthetic_excluded": True,
            "candidate_label": "TERRAIN_RESEARCH_CANDIDATE_ONLY",
            **_paginate([], limit, offset),
        }
    clauses = ["is_synthetic = FALSE"]
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if tile_id:
        clauses.append("tile_id = :tile_id")
        params["tile_id"] = tile_id
    rows = await _fetch_rows(
        connection,
        f"SELECT derivative_id, tile_id, method_version, neighborhood_support, "
        f"valid_interior_pixels, flat_aspect_null_pixels, slope_mean_deg, slope_p90_deg, "
        f"slope_max_deg, tri_mean_m, tri_p90_m, relief_mean_m, profile_curv_p10, "
        f"profile_curv_p90, plan_curv_p10, plan_curv_p90, candidate_28_55_area_km2, "
        f"candidate_25_60_area_km2, candidate_30_50_area_km2, candidate_label "
        f"FROM avalanche.avalanche_terrain_derivatives WHERE {' AND '.join(clauses)} "
        f"ORDER BY tile_id LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": persisted_cnt,
        "synthetic_excluded": True,
        "candidate_label": "TERRAIN_RESEARCH_CANDIDATE_ONLY",
        "total_count": persisted_cnt,
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < persisted_cnt else None,
        "items": rows,
    }


@router.get("/terrain/province-summaries")
async def get_avalanche_terrain_province_summaries(
    connection: Database,
    assessment_status: str | None = Query(None),
    source_revision: str | None = Query(None),
    limit: int = Query(81, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(
        connection, "avalanche_province_terrain_summaries"
    )
    if persisted_cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "synthetic_excluded": True,
            **_paginate([], limit, offset),
        }
    clauses = ["is_synthetic = FALSE"]
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if assessment_status:
        clauses.append("assessment_status = :st")
        params["st"] = assessment_status
    if source_revision:
        clauses.append("source_revision = :rev")
        params["rev"] = source_revision
    rows = await _fetch_rows(
        connection,
        f"SELECT summary_id, province_id, total_target_area_km2, dem_covered_area_km2, "
        f"valid_dem_area_km2, unassessed_area_km2, land_cover_covered_area_km2, "
        f"candidate_terrain_area_km2, candidate_broad_25_60_km2, candidate_core_30_50_km2, "
        f"candidate_fraction_of_total_area, candidate_fraction_of_valid_area, "
        f"coverage_fraction, mean_elevation_m, max_elevation_m, mean_slope_deg, "
        f"tree_cover_fraction_in_valid, source_revision, assessment_status, candidate_label "
        f"FROM avalanche.avalanche_province_terrain_summaries WHERE {' AND '.join(clauses)} "
        f"ORDER BY province_id LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": persisted_cnt,
        "synthetic_excluded": True,
        "total_count": persisted_cnt,
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < persisted_cnt else None,
        "items": rows,
    }


@router.get("/terrain/candidates")
async def get_avalanche_terrain_candidates(
    connection: Database,
    limit: int = Query(81, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(
        connection, "avalanche_province_terrain_summaries"
    )
    if persisted_cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "candidate_label": "TERRAIN_RESEARCH_CANDIDATE_ONLY",
            "official_avalanche_warning": False,
            "active_avalanche_hazard": False,
            **_paginate([], limit, offset),
        }
    rows = await _fetch_rows(
        connection,
        "SELECT province_id, total_target_area_km2, valid_dem_area_km2, "
        "candidate_terrain_area_km2, candidate_broad_25_60_km2, candidate_core_30_50_km2, "
        "candidate_fraction_of_total_area, candidate_fraction_of_valid_area, "
        "assessment_status, candidate_label "
        "FROM avalanche.avalanche_province_terrain_summaries "
        "WHERE is_synthetic = FALSE AND candidate_terrain_area_km2 > 0 "
        "ORDER BY candidate_terrain_area_km2 DESC LIMIT :limit OFFSET :offset",
        {"limit": limit, "offset": offset},
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": persisted_cnt,
        "candidate_label": "TERRAIN_RESEARCH_CANDIDATE_ONLY",
        "official_avalanche_warning": False,
        "active_avalanche_hazard": False,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": None,
        "items": rows,
    }


@router.get("/terrain/land-cover")
async def get_avalanche_terrain_land_cover(
    connection: Database,
    limit: int = Query(81, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(
        connection, "avalanche_land_cover_summaries"
    )
    if persisted_cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "synthetic_excluded": True,
            "is_live_forest_state": False,
            "forest_proves_avalanche_protection": False,
            **_paginate([], limit, offset),
        }
    rows = await _fetch_rows(
        connection,
        "SELECT summary_id, entity_type, entity_id, source_revision, covered_area_km2, "
        "valid_pixel_count, tree_cover_fraction, shrubland_fraction, grassland_fraction, "
        "bare_sparse_fraction, snow_ice_fraction, water_fraction, other_classes_fraction, "
        "categorical_interpolation_used, forest_proves_avalanche_protection, is_live_forest_state "
        "FROM avalanche.avalanche_land_cover_summaries WHERE is_synthetic = FALSE "
        "ORDER BY entity_id LIMIT :limit OFFSET :offset",
        {"limit": limit, "offset": offset},
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": persisted_cnt,
        "synthetic_excluded": True,
        "is_live_forest_state": False,
        "forest_proves_avalanche_protection": False,
        "total_count": persisted_cnt,
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < persisted_cnt else None,
        "items": rows,
    }


@router.get("/terrain/artifacts")
async def get_avalanche_terrain_artifacts(
    connection: Database,
    source_revision: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(
        connection, "avalanche_artifact_provenance"
    )
    if persisted_cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "synthetic_excluded": True,
            **_paginate([], limit, offset),
        }
    clauses = ["is_synthetic = FALSE"]
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if source_revision:
        clauses.append("source_revision = :rev")
        params["rev"] = source_revision
    rows = await _fetch_rows(
        connection,
        f"SELECT artifact_id, source_id, source_revision, parent_artifact_ids_json, "
        f"input_manifest_sha256, processing_method_version, output_sha256, "
        f"file_bytes, native_crs, native_resolution, valid_coverage, "
        f"scientific_limitations, created_at_utc "
        f"FROM avalanche.avalanche_artifact_provenance WHERE {' AND '.join(clauses)} "
        f"ORDER BY artifact_id LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": persisted_cnt,
        "synthetic_excluded": True,
        "total_count": persisted_cnt,
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < persisted_cnt else None,
        "items": rows,
    }


@router.get("/terrain/data-quality")
async def get_avalanche_terrain_data_quality(connection: Database) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(
        connection, "avalanche_terrain_qa_runs"
    )
    if persisted_cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "data_status": "NOT_AVAILABLE",
            "items": [],
        }
    rows = await _fetch_rows(
        connection,
        "SELECT qa_run_id, phase_code, method_version, analytical_tests_passed, "
        "external_gdal_comparison_status, seam_pairs_checked, seam_max_abs_diff_m, "
        "peak_os_rss_mib, total_new_transfer_bytes, retry_and_failed_bytes, "
        "within_all_budgets, created_at_utc "
        "FROM avalanche.avalanche_terrain_qa_runs ORDER BY created_at_utc DESC LIMIT 20",
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": persisted_cnt,
        "items": rows,
    }


@router.get("/map/layers")
async def get_avalanche_map_layers(connection: Database) -> dict[str, object]:
    """Honest map layer catalog strictly separating raster metadata from renderable tile URLs."""
    persisted_tiles = await _count_avalanche_table(
        connection, "avalanche_terrain_tiles"
    )
    persisted_provs = await _count_avalanche_table(connection, "avalanche_provinces")
    layers = [
        {
            "layer_id": "avalanche_provinces_adm1",
            "layer_kind": "VECTOR_BOUNDARY_GEOJSON",
            "renderable_now": persisted_provs > 0,
            "endpoint": "/api/v1/avalanche/geography/provinces/{province_id}/geometry"
            if persisted_provs > 0
            else None,
            "data_status": "AVAILABLE" if persisted_provs > 0 else "NOT_AVAILABLE",
            "official_avalanche_warning": False,
        },
        {
            "layer_id": "avalanche_terrain_candidates_28_55",
            "layer_kind": "RASTER_METADATA_ONLY_NO_TILE_SERVER",
            "renderable_now": False,
            "tile_url": None,
            "data_status": "METADATA_ONLY_RASTER_TILER_NOT_BUILT",
            "candidate_label": "TERRAIN_RESEARCH_CANDIDATE_ONLY",
            "official_avalanche_warning": False,
        },
    ]
    return {
        "database_status": _db_status(persisted_tiles + persisted_provs),
        "persisted_record_counts": {
            "avalanche_provinces": persisted_provs,
            "avalanche_terrain_tiles": persisted_tiles,
        },
        "fake_raster_urls_emitted": False,
        "official_avalanche_warning": False,
        "layers": layers,
    }
