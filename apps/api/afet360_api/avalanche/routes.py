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
from .dynamic_triggers_engine import (
    AV5_LITERATURE_REGISTRY,
    AV5_METHOD_SPECS,
    AV5_METHOD_VERSION,
    IMMUTABLE_AV5_STATUS,
)
from .exposure_engine import (
    AV7_CROSS_HAZARD_HANDOFFS,
    AV7_LITERATURE_REGISTRY,
    AV7_METHOD_VERSION,
    AV7_SOURCE_FEASIBILITY_REGISTRY,
    IMMUTABLE_AV7_STATUS,
)
from .method_registry import AVALANCHE_METHOD_REGISTRY
from .pra_engine import (
    PRA_LITERATURE_REGISTRY,
    PRA_METHOD_VERSION,
    PRA_SCENARIO_REGISTRY,
    SLOPE_PARAMETER_SETS,
)
from .readiness import (
    build_avalanche_data_quality,
    build_avalanche_events_readiness,
    build_avalanche_geography_overview,
    build_avalanche_limitations,
    build_avalanche_model_readiness,
    build_avalanche_overview,
)
from .runout_engine import (
    AV6_LITERATURE_REGISTRY,
    AV6_METHOD_REGISTRY,
    AV6_METHOD_VERSION,
    AV6_SCENARIO_REGISTRY,
    IMMUTABLE_AV6_STATUS,
    LEGACY_SCENARIO_ID_MAP,
    build_dynamic_solver_feasibility_assessment,
    resolve_scenario_id,
)
from .source_registry import (
    AVALANCHE_SOURCE_REGISTRY,
    is_avalanche_source_eligible_for_acquisition,
)
from .taxonomy import AVALANCHE_CROSS_HAZARD_HANDOFFS, AVALANCHE_TAXONOMY_REGISTRY
from .variable_registry import AVALANCHE_VARIABLE_REGISTRY
from .verification_engine import (
    AV8_BASELINE_REGISTRY,
    AV8_CALIBRATION_READINESS_REGISTRY,
    AV8_LITERATURE_REGISTRY,
    AV8_METHOD_VERSION,
    AV8_PROSPECTIVE_CAPTURE_PLAN,
    IMMUTABLE_AV8_STATUS,
    build_model_readiness_matrix_12_dimensions,
)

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
        "avalanche_event_source_records",
        "avalanche_event_evidence",
        "avalanche_event_reconciliation",
        "avalanche_event_revisions",
        "avalanche_event_uncertainty",
        "avalanche_event_terrain_matches",
        "avalanche_event_impacts",
        "avalanche_event_aggregate_statistics",
        "avalanche_event_coverage_summaries",
        "avalanche_event_label_readiness",
        "avalanche_snow_source_products",
        "avalanche_snow_satellite_scenes",
        "avalanche_snow_observation_assets",
        "avalanche_snow_cover_summaries",
        "avalanche_snow_climatology",
        "avalanche_snow_swe_summaries",
        "avalanche_snow_elevation_bands",
        "avalanche_snowline_estimates",
        "avalanche_wet_snow_feasibility",
        "avalanche_snow_source_comparisons",
        "avalanche_snow_data_quality",
        "avalanche_snow_historical_matches",
        "avalanche_pra_method_registry",
        "avalanche_pra_parameter_sets",
        "avalanche_pra_terrain_features",
        "avalanche_pra_scenarios",
        "avalanche_pra_input_coverage",
        "avalanche_pra_release_candidates",
        "avalanche_pra_susceptibility_summaries",
        "avalanche_pra_province_summaries",
        "avalanche_pra_sensitivity_analysis",
        "avalanche_pra_scientific_validation",
        "avalanche_pra_artifacts",
        "avalanche_pra_limitations",
        "avalanche_trigger_source_revisions",
        "avalanche_trigger_hourly_observations",
        "avalanche_trigger_snowfall_windows",
        "avalanche_trigger_temperature_transitions",
        "avalanche_trigger_wind_observations",
        "avalanche_trigger_wind_snow_indicators",
        "avalanche_trigger_rain_on_snow_episodes",
        "avalanche_trigger_dynamic_indicators",
        "avalanche_trigger_pra_weather_crosswalk",
        "avalanche_trigger_historical_matches",
        "avalanche_trigger_temporal_provenance",
        "avalanche_trigger_data_quality",
        "avalanche_runout_methods",
        "avalanche_runout_scenarios",
        "avalanche_runout_tracks",
        "avalanche_runout_envelopes",
        "avalanche_runout_terrain_profiles",
        "avalanche_runout_pilot_summaries",
        "avalanche_runout_provincial_summaries",
        "avalanche_runout_boundary_censoring",
        "avalanche_runout_dynamic_solver_readiness",
        "avalanche_runout_validation_readiness",
        "avalanche_runout_data_quality",
        "avalanche_runout_artifacts",
        "avalanche_exposure_source_revisions",
        "avalanche_exposure_buildings",
        "avalanche_exposure_settlements",
        "avalanche_exposure_roads",
        "avalanche_exposure_infrastructure",
        "avalanche_exposure_population_estimates",
        "avalanche_exposure_scenario_comparisons",
        "avalanche_exposure_pilot_summaries",
        "avalanche_exposure_provincial_summaries",
        "avalanche_exposure_historical_overlays",
        "avalanche_exposure_data_quality",
        "avalanche_exposure_artifacts",
        "avalanche_verification_definitions",
        "avalanche_validation_datasets",
        "avalanche_eligible_event_labels",
        "avalanche_negative_label_evidence",
        "avalanche_baseline_methods",
        "avalanche_temporal_splits",
        "avalanche_spatial_splits",
        "avalanche_verification_results",
        "avalanche_verification_uncertainty",
        "avalanche_calibration_readiness",
        "avalanche_model_readiness_matrix",
        "avalanche_prospective_capture_contracts",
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
async def get_avalanche_terrain_coverage(
    connection: Database,
    source_revision: str | None = Query(None),
) -> dict[str, object]:
    return await get_avalanche_geography_coverage(
        connection, source_revision=source_revision
    )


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
        {
            "layer_id": "avalanche_snow_pilot_ndsi_geotiff",
            "layer_kind": "RASTER_METADATA_ONLY_NO_TILE_SERVER",
            "renderable_now": False,
            "tile_url": None,
            "data_status": "METADATA_ONLY_RASTER_TILER_NOT_BUILT",
            "observed_snow_cover_is_avalanche_probability": False,
            "official_avalanche_warning": False,
        },
        {
            "layer_id": "avalanche_pra_release_candidates_vector",
            "layer_kind": "VECTOR_CANDIDATE_POLYGONS_GEOJSON",
            "renderable_now": False,
            "endpoint": "/api/v1/avalanche/susceptibility/release-candidates/{candidate_id}/geometry",
            "product_category": "POTENTIAL_RELEASE_AREA_CANDIDATE",
            "is_calibrated_probability": False,
            "official_avalanche_warning": False,
        },
        {
            "layer_id": "avalanche_static_susceptibility_geotiff",
            "layer_kind": "RASTER_METADATA_ONLY_NO_TILE_SERVER",
            "renderable_now": False,
            "tile_url": None,
            "data_status": "METADATA_ONLY_RASTER_TILER_NOT_BUILT",
            "product_category": "STATIC_AVALANCHE_SUSCEPTIBILITY",
            "is_eaws_danger_scale": False,
            "is_calibrated_probability": False,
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


# ============================================================================
# AV-2 Historical Avalanche Inventory Endpoints (14 GET routes — 39 total)
# Static /events/* paths MUST be registered BEFORE /events/{event_id}
# ============================================================================


@router.get("/events")
async def get_avalanche_events(
    connection: Database,
    date_precision: str | None = Query(None),
    bbox: str | None = Query(None),
    source_revision: str | None = Query(None),
    evidence_status: str | None = Query(None),
    province_code: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    parsed_bbox = _parse_bbox(bbox)
    persisted_cnt = await _count_avalanche_table(
        connection, "avalanche_historical_events"
    )
    if persisted_cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "synthetic_excluded": not include_synthetic,
            "official_avalanche_warning": False,
            **_paginate([], limit, offset),
        }
    clauses: list[str] = []
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    if date_precision:
        clauses.append("event_time_precision = :dp")
        params["dp"] = date_precision
    if source_revision:
        clauses.append("source_revision = :rev")
        params["rev"] = source_revision
    if evidence_status:
        clauses.append("evidence_status = :es")
        params["es"] = evidence_status
    if province_code:
        clauses.append("province_code = :pc")
        params["pc"] = province_code
    if parsed_bbox is not None:
        min_lon, min_lat, max_lon, max_lat = parsed_bbox
        clauses.append(
            "longitude_deg IS NOT NULL AND latitude_deg IS NOT NULL "
            "AND longitude_deg BETWEEN :min_lon AND :max_lon "
            "AND latitude_deg BETWEEN :min_lat AND :max_lat"
        )
        params.update(
            {
                "min_lon": min_lon,
                "min_lat": min_lat,
                "max_lon": max_lon,
                "max_lat": max_lat,
            }
        )
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = await _fetch_rows(
        connection,
        f"SELECT event_id, source_id, source_record_id, source_revision, event_time_utc, "
        f"event_time_precision, event_year, event_month, event_season_label, geometry_type, "
        f"latitude_deg, longitude_deg, location_uncertainty_m, location_uncertainty_band, "
        f"avalanche_type, trigger_type, evidence_status, province_code, "
        f"training_label_eligible, is_synthetic "
        f"FROM avalanche.avalanche_historical_events {where_sql} "
        f"ORDER BY event_year DESC NULLS LAST, event_id LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": persisted_cnt,
        "synthetic_excluded": not include_synthetic,
        "official_avalanche_warning": False,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < persisted_cnt else None,
        "items": rows,
    }


@router.get("/events/sources")
async def get_avalanche_event_sources(
    connection: Database,
    province_code: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(
        connection, "avalanche_event_source_records"
    )
    if persisted_cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "synthetic_excluded": not include_synthetic,
            **_paginate([], limit, offset),
        }
    clauses: list[str] = []
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    if province_code:
        clauses.append("province_code = :pc")
        params["pc"] = province_code
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = await _fetch_rows(
        connection,
        f"SELECT source_record_id, source_id, source_key, source_revision, doi_or_url, "
        f"source_sha256, citation_chain, province_code, province_name, locality_name, "
        f"reported_date_text, event_time_precision, event_series_class, geometry_type, "
        f"evidence_status, full_text_verified, is_synthetic "
        f"FROM avalanche.avalanche_event_source_records {where_sql} "
        f"ORDER BY source_record_id LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": persisted_cnt,
        "synthetic_excluded": not include_synthetic,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < persisted_cnt else None,
        "items": rows,
    }


@router.get("/events/statistics")
async def get_avalanche_event_statistics(connection: Database) -> dict[str, object]:
    persisted_events = await _count_avalanche_table(
        connection, "avalanche_historical_events"
    )
    persisted_aggs = await _count_avalanche_table(
        connection, "avalanche_event_aggregate_statistics"
    )
    if persisted_events == 0 and persisted_aggs == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_event_count": 0,
            "persisted_aggregate_count": 0,
            "inventory_is_complete_national_frequency": False,
            "reporting_density_change_is_climate_trend": False,
            "official_avalanche_warning": False,
            "event_statistics": None,
            "aggregate_archive_statistics": [],
        }
    by_evidence = await _fetch_rows(
        connection,
        "SELECT evidence_status, COUNT(*)::int AS count "
        "FROM avalanche.avalanche_historical_events WHERE is_synthetic = FALSE "
        "GROUP BY evidence_status ORDER BY count DESC",
    )
    by_type = await _fetch_rows(
        connection,
        "SELECT avalanche_type, COUNT(*)::int AS count "
        "FROM avalanche.avalanche_historical_events WHERE is_synthetic = FALSE "
        "GROUP BY avalanche_type ORDER BY count DESC",
    )
    by_geom = await _fetch_rows(
        connection,
        "SELECT geometry_type, COUNT(*)::int AS count "
        "FROM avalanche.avalanche_historical_events WHERE is_synthetic = FALSE "
        "GROUP BY geometry_type ORDER BY count DESC",
    )
    aggs = await _fetch_rows(
        connection,
        "SELECT aggregate_id, source_id, scope_label, period_start_year, period_end_year, "
        "recorded_event_count, total_fatalities, total_injuries, completeness_warning "
        "FROM avalanche.avalanche_event_aggregate_statistics ORDER BY period_start_year",
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_event_count": persisted_events,
        "persisted_aggregate_count": persisted_aggs,
        "inventory_is_complete_national_frequency": False,
        "reporting_density_change_is_climate_trend": False,
        "official_avalanche_warning": False,
        "event_statistics": {
            "by_evidence_status": by_evidence,
            "by_avalanche_type": by_type,
            "by_geometry_type": by_geom,
        },
        "aggregate_archive_statistics": aggs,
    }


@router.get("/events/coverage")
async def get_avalanche_event_coverage(connection: Database) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(
        connection, "avalanche_event_coverage_summaries"
    )
    if persisted_cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "inventory_is_complete_national_frequency": False,
            "items": [],
        }
    rows = await _fetch_rows(
        connection,
        "SELECT coverage_id, scope_level, scope_id, source_record_count, "
        "canonical_event_count, provinces_with_events_count, earliest_year, latest_year, "
        "dem_matched_event_count, outside_dem_coverage_count, "
        "inventory_is_complete_frequency, reporting_density_is_climate_trend, limitations_note "
        "FROM avalanche.avalanche_event_coverage_summaries ORDER BY coverage_id",
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": persisted_cnt,
        "inventory_is_complete_national_frequency": False,
        "items": rows,
    }


@router.get("/events/temporal-distribution")
async def get_avalanche_event_temporal_distribution(
    connection: Database,
) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(
        connection, "avalanche_historical_events"
    )
    if persisted_cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "reporting_density_change_is_climate_trend": False,
            "by_precision": [],
            "by_year": [],
            "by_month": [],
        }
    by_prec = await _fetch_rows(
        connection,
        "SELECT event_time_precision, COUNT(*)::int AS count "
        "FROM avalanche.avalanche_historical_events WHERE is_synthetic = FALSE "
        "GROUP BY event_time_precision ORDER BY count DESC",
    )
    by_year = await _fetch_rows(
        connection,
        "SELECT event_year, COUNT(*)::int AS count "
        "FROM avalanche.avalanche_historical_events "
        "WHERE is_synthetic = FALSE AND event_year IS NOT NULL "
        "GROUP BY event_year ORDER BY event_year",
    )
    by_month = await _fetch_rows(
        connection,
        "SELECT event_month, COUNT(*)::int AS count "
        "FROM avalanche.avalanche_historical_events "
        "WHERE is_synthetic = FALSE AND event_month IS NOT NULL "
        "GROUP BY event_month ORDER BY event_month",
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": persisted_cnt,
        "reporting_density_change_is_climate_trend": False,
        "by_precision": by_prec,
        "by_year": by_year,
        "by_month": by_month,
    }


@router.get("/events/province-summaries")
async def get_avalanche_event_province_summaries(
    connection: Database,
    limit: int = Query(81, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(
        connection, "avalanche_historical_events"
    )
    if persisted_cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "absence_of_record_is_negative_sample": False,
            **_paginate([], limit, offset),
        }
    rows = await _fetch_rows(
        connection,
        "SELECT province_code, COUNT(*)::int AS canonical_event_count, "
        "MIN(event_year) AS earliest_year, MAX(event_year) AS latest_year "
        "FROM avalanche.avalanche_historical_events "
        "WHERE is_synthetic = FALSE GROUP BY province_code "
        "ORDER BY canonical_event_count DESC, province_code LIMIT :limit OFFSET :offset",
        {"limit": limit, "offset": offset},
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": persisted_cnt,
        "absence_of_record_is_negative_sample": False,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": None,
        "items": rows,
    }


@router.get("/events/terrain-matches")
async def get_avalanche_event_terrain_matches(
    connection: Database,
    coverage_status: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(
        connection, "avalanche_event_terrain_matches"
    )
    if persisted_cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            **_paginate([], limit, offset),
        }
    clauses: list[str] = []
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if coverage_status:
        clauses.append("coverage_status = :cs")
        params["cs"] = coverage_status
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = await _fetch_rows(
        connection,
        f"SELECT match_id, event_id, coverage_status, dem_tile_id, "
        f"release_terrain_eligible, site_elevation_m, release_slope_deg, "
        f"release_aspect_deg, site_local_slope_deg, site_local_tri_m, "
        f"land_cover_class_code, land_cover_class_name, spatial_support_note, method_version "
        f"FROM avalanche.avalanche_event_terrain_matches {where_sql} "
        f"ORDER BY event_id LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": persisted_cnt,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < persisted_cnt else None,
        "items": rows,
    }


@router.get("/events/impacts")
async def get_avalanche_event_impacts(
    connection: Database,
    impact_scope: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(connection, "avalanche_event_impacts")
    if persisted_cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "unreported_impact_equals_zero": False,
            **_paginate([], limit, offset),
        }
    clauses = ["is_synthetic = FALSE"]
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if impact_scope:
        clauses.append("impact_scope = :sc")
        params["sc"] = impact_scope
    rows = await _fetch_rows(
        connection,
        f"SELECT impact_id, event_id, impact_scope, fatalities_count, injuries_count, "
        f"buried_count, rescued_count, damaged_buildings_count, destroyed_buildings_count, "
        f"road_closure_hours, affected_infrastructure_json, economic_loss_documented_currency, "
        f"economic_loss_documented_amount, impact_verified, impact_notes "
        f"FROM avalanche.avalanche_event_impacts WHERE {' AND '.join(clauses)} "
        f"ORDER BY impact_id LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": persisted_cnt,
        "unreported_impact_equals_zero": False,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < persisted_cnt else None,
        "items": rows,
    }


@router.get("/events/reconciliation")
async def get_avalanche_event_reconciliation(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(
        connection, "avalanche_event_reconciliation"
    )
    if persisted_cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "ambiguous_candidates_auto_merged": False,
            **_paginate([], limit, offset),
        }
    rows = await _fetch_rows(
        connection,
        "SELECT reconciliation_id, source_record_id_a, source_record_id_b, decision, "
        "auto_merged, canonical_event_id_resulting, reconciliation_evidence, reviewer_required "
        "FROM avalanche.avalanche_event_reconciliation ORDER BY reconciliation_id "
        "LIMIT :limit OFFSET :offset",
        {"limit": limit, "offset": offset},
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": persisted_cnt,
        "ambiguous_candidates_auto_merged": False,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < persisted_cnt else None,
        "items": rows,
    }


@router.get("/events/label-readiness")
async def get_avalanche_event_label_readiness(
    connection: Database,
) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(
        connection, "avalanche_event_label_readiness"
    )
    if persisted_cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "negative_label_count": 0,
            "absence_of_record_is_negative_sample": False,
            "model_status": "MODEL_NOT_TRAINED",
            "readiness_status": "NOT_MODEL_READY",
            "items": [],
        }
    rows = await _fetch_rows(
        connection,
        "SELECT readiness_id, target_problem, total_canonical_events, "
        "eligible_positive_candidate_count, excluded_event_count, negative_label_count, "
        "absence_of_record_is_negative, model_training_started, exclusion_reasons_summary_json "
        "FROM avalanche.avalanche_event_label_readiness ORDER BY target_problem",
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": persisted_cnt,
        "negative_label_count": 0,
        "absence_of_record_is_negative_sample": False,
        "model_status": "MODEL_NOT_TRAINED",
        "readiness_status": "NOT_MODEL_READY",
        "items": rows,
    }


@router.get("/events/data-quality")
async def get_avalanche_event_data_quality(
    connection: Database,
) -> dict[str, object]:
    persisted_events = await _count_avalanche_table(
        connection, "avalanche_historical_events"
    )
    persisted_src = await _count_avalanche_table(
        connection, "avalanche_event_source_records"
    )
    persisted_recon = await _count_avalanche_table(
        connection, "avalanche_event_reconciliation"
    )
    persisted_tm = await _count_avalanche_table(
        connection, "avalanche_event_terrain_matches"
    )
    if persisted_events == 0 and persisted_src == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_counts": {
                "source_records": 0,
                "canonical_events": 0,
                "reconciliation_candidates": 0,
                "terrain_matches": 0,
            },
            "data_status": "NOT_AVAILABLE",
            "official_avalanche_warning": False,
        }
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_counts": {
            "source_records": persisted_src,
            "canonical_events": persisted_events,
            "reconciliation_candidates": persisted_recon,
            "terrain_matches": persisted_tm,
        },
        "inventory_is_complete_national_frequency": False,
        "reporting_density_change_is_climate_trend": False,
        "negative_label_count": 0,
        "official_avalanche_warning": False,
    }


@router.get("/events/{event_id}")
async def get_avalanche_event_detail(
    event_id: str,
    connection: Database,
) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(
        connection, "avalanche_historical_events"
    )
    if persisted_cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "event": None,
        }
    rows = await _fetch_rows(
        connection,
        "SELECT event_id, source_id, source_record_id, source_revision, event_time_utc, "
        "event_time_precision, event_year, event_month, event_season_label, geometry_type, "
        "latitude_deg, longitude_deg, location_uncertainty_m, location_uncertainty_band, "
        "location_uncertainty_basis, avalanche_type, trigger_type, documented_impacts_json, "
        "evidence_status, province_code, training_label_eligible, is_synthetic "
        "FROM avalanche.avalanche_historical_events WHERE event_id = :eid AND is_synthetic = FALSE",
        {"eid": event_id},
    )
    if not rows:
        raise HTTPException(status_code=404, detail=f"Event not found: {event_id}")
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": persisted_cnt,
        "event": rows[0],
    }


@router.get("/events/{event_id}/evidence")
async def get_avalanche_event_evidence(
    event_id: str,
    connection: Database,
) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(connection, "avalanche_event_evidence")
    if persisted_cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "event_id": event_id,
            "items": [],
        }
    rows = await _fetch_rows(
        connection,
        "SELECT e.evidence_id, e.event_id, e.source_record_id, e.evidence_role, "
        "e.license_status, e.source_sha256, e.extraction_notes, "
        "s.doi_or_url, s.citation_chain, s.full_text_verified "
        "FROM avalanche.avalanche_event_evidence e "
        "JOIN avalanche.avalanche_event_source_records s ON s.source_record_id = e.source_record_id "
        "WHERE e.event_id = :eid AND e.is_synthetic = FALSE ORDER BY e.evidence_id",
        {"eid": event_id},
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": persisted_cnt,
        "event_id": event_id,
        "items": rows,
    }


@router.get("/events/{event_id}/geometry")
async def get_avalanche_event_geometry(
    event_id: str,
    connection: Database,
) -> dict[str, object]:
    persisted_cnt = await _count_avalanche_table(
        connection, "avalanche_historical_events"
    )
    if persisted_cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "event_id": event_id,
            "geometry": None,
        }
    rows = await _fetch_rows(
        connection,
        "SELECT event_id, geometry_type, latitude_deg, longitude_deg, "
        "has_verified_polygon_geometry, geometry_sha256, location_uncertainty_m, "
        "location_uncertainty_band, location_uncertainty_basis "
        "FROM avalanche.avalanche_historical_events WHERE event_id = :eid AND is_synthetic = FALSE",
        {"eid": event_id},
    )
    if not rows:
        raise HTTPException(status_code=404, detail=f"Event not found: {event_id}")
    r = rows[0]
    geom: dict[str, object] | None = None
    if r["latitude_deg"] is not None and r["longitude_deg"] is not None:
        geom = {
            "type": "Point",
            "coordinates": [r["longitude_deg"], r["latitude_deg"]],
        }
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": persisted_cnt,
        "event_id": event_id,
        "geometry_type": r["geometry_type"],
        "has_verified_polygon_geometry": r["has_verified_polygon_geometry"],
        "geometry_sha256": r["geometry_sha256"],
        "location_uncertainty_m": r["location_uncertainty_m"],
        "location_uncertainty_band": r["location_uncertainty_band"],
        "location_uncertainty_basis": r["location_uncertainty_basis"],
        "geometry": geom,
    }


# ============================================================================
# AV-3 National Snow Cover, Climatology & Satellite Endpoints (+19 GET -> 58 total)
# ============================================================================


@router.get("/snow/overview")
async def get_avalanche_snow_overview(connection: Database) -> dict[str, object]:
    scenes = await _count_avalanche_table(connection, "avalanche_snow_satellite_scenes")
    clim = await _count_avalanche_table(connection, "avalanche_snow_climatology")
    assets = await _count_avalanche_table(connection, "avalanche_snow_observation_assets")
    return {
        "module": "avalanche",
        **IMMUTABLE_AVALANCHE_STATUS,
        "database_status": _db_status(scenes + clim + assets),
        "persisted_record_counts": {
            "satellite_scenes": scenes,
            "snow_climatology_rows": clim,
            "snow_observation_assets": assets,
        },
        "read_only": True,
    }


@router.get("/snow/sources")
async def get_avalanche_snow_sources(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_snow_source_products")
    if cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "synthetic_excluded": not include_synthetic,
            **_paginate([], limit, offset),
        }
    where = "" if include_synthetic else "WHERE is_synthetic = FALSE"
    rows = await _fetch_rows(
        connection,
        f"SELECT product_record_id, source_id, provider, exact_product_id, collection_id, "
        f"product_version, native_resolution, acquisition_permission, redistribution_permission, "
        f"authentication_status, license, terms_acceptance, acquisition_status, is_synthetic "
        f"FROM avalanche.avalanche_snow_source_products {where} "
        f"ORDER BY product_record_id LIMIT :limit OFFSET :offset",
        {"limit": limit, "offset": offset},
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": cnt,
        "synthetic_excluded": not include_synthetic,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < cnt else None,
        "items": rows,
    }


@router.get("/snow/products")
async def get_avalanche_snow_products(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    return await get_avalanche_snow_sources(
        connection, include_synthetic=include_synthetic, limit=limit, offset=offset
    )


@router.get("/snow/scenes")
async def get_avalanche_snow_scenes(
    connection: Database,
    pilot_id: str | None = Query(None),
    sensor: str | None = Query(None),
    start_date: str | None = Query(None),
    end_date: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_snow_satellite_scenes")
    if cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "synthetic_excluded": not include_synthetic,
            **_paginate([], limit, offset),
        }
    clauses: list[str] = []
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    if pilot_id:
        clauses.append("pilot_id = :pid")
        params["pid"] = pilot_id
    if sensor:
        clauses.append("sensor = :sensor")
        params["sensor"] = sensor
    if start_date:
        clauses.append("observation_date >= CAST(:sd AS DATE)")
        params["sd"] = start_date
    if end_date:
        clauses.append("observation_date <= CAST(:ed AS DATE)")
        params["ed"] = end_date
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = await _fetch_rows(
        connection,
        f"SELECT scene_id, pilot_id, season_tag, sensor, platform, collection_id, "
        f"acquisition_time_utc, observation_date, native_resolution_text, "
        f"processing_resolution_m, processing_baseline, cloud_cover_metadata_pct, license "
        f"FROM avalanche.avalanche_snow_satellite_scenes {where_sql} "
        f"ORDER BY observation_date DESC, scene_id LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": cnt,
        "synthetic_excluded": not include_synthetic,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < cnt else None,
        "items": rows,
    }


@router.get("/snow/coverage")
async def get_avalanche_snow_coverage(
    connection: Database,
    pilot_id: str | None = Query(None),
    sensor: str | None = Query(None),
    valid_only: bool = Query(False),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_snow_cover_summaries")
    if cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "synthetic_excluded": not include_synthetic,
            "observed_snow_cover_is_avalanche_probability": False,
            **_paginate([], limit, offset),
        }
    clauses: list[str] = []
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    if pilot_id:
        clauses.append("pilot_id = :pid")
        params["pid"] = pilot_id
    if sensor:
        clauses.append("sensor = :sensor")
        params["sensor"] = sensor
    if valid_only:
        clauses.append("valid_observation_area_km2 > 0")
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = await _fetch_rows(
        connection,
        f"SELECT summary_id, pilot_id, season_tag, sensor, scene_id, observation_date, "
        f"total_target_area_km2, source_footprint_area_km2, valid_observation_area_km2, "
        f"classified_area_km2, snow_covered_area_km2, snow_free_area_km2, "
        f"cloud_obscured_area_km2, water_excluded_area_km2, invalid_area_km2, "
        f"unobserved_area_km2, snow_fraction_of_target_area, "
        f"snow_fraction_of_valid_observed_area, mean_ndsi_valid, area_accounting_method "
        f"FROM avalanche.avalanche_snow_cover_summaries {where_sql} "
        f"ORDER BY observation_date DESC, summary_id LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": cnt,
        "synthetic_excluded": not include_synthetic,
        "observed_snow_cover_is_avalanche_probability": False,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < cnt else None,
        "items": rows,
    }


@router.get("/snow/observations")
async def get_avalanche_snow_observations(
    connection: Database,
    pilot_id: str | None = Query(None),
    sensor: str | None = Query(None),
    valid_only: bool = Query(False),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    return await get_avalanche_snow_coverage(
        connection,
        pilot_id=pilot_id,
        sensor=sensor,
        valid_only=valid_only,
        include_synthetic=include_synthetic,
        limit=limit,
        offset=offset,
    )


@router.get("/snow/cover")
async def get_avalanche_snow_cover(
    connection: Database,
    pilot_id: str | None = Query(None),
    sensor: str | None = Query(None),
    valid_only: bool = Query(False),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    return await get_avalanche_snow_coverage(
        connection,
        pilot_id=pilot_id,
        sensor=sensor,
        valid_only=valid_only,
        include_synthetic=include_synthetic,
        limit=limit,
        offset=offset,
    )


@router.get("/snow/climatology")
async def get_avalanche_snow_climatology(
    connection: Database,
    source_revision: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_snow_climatology")
    if cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "monthly_swe_valid_as_daily_stability": False,
            **_paginate([], limit, offset),
        }
    clauses: list[str] = []
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    if source_revision:
        clauses.append("source_revision = :rev")
        params["rev"] = source_revision
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = await _fetch_rows(
        connection,
        f"SELECT climatology_id, scope_level, scope_id, month_number, "
        f"ref_1991_2020_swe_mm_mean, eval_2021_2025_swe_mm_mean, swe_anomaly_2021_2025_mm, "
        f"swe_anomaly_pct, ref_1991_2020_sde_m_mean, eval_2021_2025_sde_m_mean, "
        f"ref_1991_2020_rsn_kg_m3_mean, ref_1991_2020_snowfall_mm_day, "
        f"ref_1991_2020_snowmelt_mm_day, ref_1991_2020_snow_presence_frac, "
        f"eval_2021_2025_snow_presence_frac, source_revision "
        f"FROM avalanche.avalanche_snow_climatology {where_sql} "
        f"ORDER BY month_number LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": cnt,
        "monthly_swe_valid_as_daily_stability": False,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < cnt else None,
        "items": rows,
    }


@router.get("/snow/depth")
async def get_avalanche_snow_depth(
    connection: Database,
    source_revision: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_snow_swe_summaries")
    if cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "physical_quantity": "sde_physical_snow_depth_m_not_swe",
            "constant_density_assumed": False,
            **_paginate([], limit, offset),
        }
    clauses = ["is_synthetic = FALSE"]
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if source_revision:
        clauses.append("source_revision = :rev")
        params["rev"] = source_revision
    rows = await _fetch_rows(
        connection,
        f"SELECT swe_summary_id, scope_level, scope_id, feb_2024_sde_m, "
        f"constant_density_assumed, monthly_context_is_daily_stability, source_revision "
        f"FROM avalanche.avalanche_snow_swe_summaries WHERE {' AND '.join(clauses)} "
        f"ORDER BY swe_summary_id LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": cnt,
        "physical_quantity": "sde_physical_snow_depth_m_not_swe",
        "constant_density_assumed": False,
        "silent_revision_fallback": False,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < cnt else None,
        "items": rows,
    }


@router.get("/snow/swe")
async def get_avalanche_snow_swe(
    connection: Database,
    source_revision: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_snow_swe_summaries")
    if cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "physical_quantity": "sd_snow_water_equivalent_mm_not_physical_depth",
            "monthly_context_is_daily_stability": False,
            **_paginate([], limit, offset),
        }
    clauses = ["is_synthetic = FALSE"]
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if source_revision:
        clauses.append("source_revision = :rev")
        params["rev"] = source_revision
    rows = await _fetch_rows(
        connection,
        f"SELECT swe_summary_id, scope_level, scope_id, ref_1991_2020_jfm_swe_mm, "
        f"eval_2021_2025_jfm_swe_mm, jfm_swe_anomaly_pct, feb_2024_swe_mm, "
        f"feb_2024_sde_m, feb_2024_rsn_kg_m3, constant_density_assumed, "
        f"monthly_context_is_daily_stability, source_revision "
        f"FROM avalanche.avalanche_snow_swe_summaries WHERE {' AND '.join(clauses)} "
        f"ORDER BY swe_summary_id LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": cnt,
        "physical_quantity": "sd_snow_water_equivalent_mm_not_physical_depth",
        "monthly_context_is_daily_stability": False,
        "silent_revision_fallback": False,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < cnt else None,
        "items": rows,
    }


@router.get("/snow/density")
async def get_avalanche_snow_density(
    connection: Database,
    source_revision: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_snow_swe_summaries")
    if cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "physical_quantity": "rsn_reanalysis_bulk_snow_density_kg_m3",
            "constant_density_assumed": False,
            **_paginate([], limit, offset),
        }
    clauses = ["is_synthetic = FALSE"]
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if source_revision:
        clauses.append("source_revision = :rev")
        params["rev"] = source_revision
    rows = await _fetch_rows(
        connection,
        f"SELECT swe_summary_id, scope_level, scope_id, feb_2024_rsn_kg_m3, "
        f"constant_density_assumed, source_revision "
        f"FROM avalanche.avalanche_snow_swe_summaries WHERE {' AND '.join(clauses)} "
        f"ORDER BY swe_summary_id LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": cnt,
        "physical_quantity": "rsn_reanalysis_bulk_snow_density_kg_m3",
        "constant_density_assumed": False,
        "silent_revision_fallback": False,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < cnt else None,
        "items": rows,
    }


@router.get("/snow/anomalies")
async def get_avalanche_snow_anomalies(
    connection: Database,
    source_revision: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_snow_climatology")
    if cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "baseline_period": "1991-2020",
            "evaluation_period": "2021-2025",
            **_paginate([], limit, offset),
        }
    clauses = ["is_synthetic = FALSE"]
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if source_revision:
        clauses.append("source_revision = :rev")
        params["rev"] = source_revision
    rows = await _fetch_rows(
        connection,
        f"SELECT climatology_id, scope_level, scope_id, month_number, "
        f"ref_1991_2020_swe_mm_mean, eval_2021_2025_swe_mm_mean, "
        f"swe_anomaly_2021_2025_mm, swe_anomaly_pct, source_revision "
        f"FROM avalanche.avalanche_snow_climatology WHERE {' AND '.join(clauses)} "
        f"ORDER BY month_number LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": cnt,
        "baseline_period": "1991-2020",
        "evaluation_period": "2021-2025",
        "silent_revision_fallback": False,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < cnt else None,
        "items": rows,
    }


@router.get("/snow/elevation-bands")
async def get_avalanche_snow_elevation_bands(
    connection: Database,
    pilot_id: str | None = Query(None),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_snow_elevation_bands")
    if cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            **_paginate([], limit, offset),
        }
    clauses = ["is_synthetic = FALSE"]
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if pilot_id:
        clauses.append("pilot_id = :pid")
        params["pid"] = pilot_id
    rows = await _fetch_rows(
        connection,
        f"SELECT band_id, snowline_id, pilot_id, observation_date, sensor, "
        f"elev_min_m, elev_max_m, total_pixels, valid_pixels, snow_pixels, "
        f"snow_fraction_of_valid, sufficient_support "
        f"FROM avalanche.avalanche_snow_elevation_bands WHERE {' AND '.join(clauses)} "
        f"ORDER BY pilot_id, observation_date, elev_min_m LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": cnt,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < cnt else None,
        "items": rows,
    }


@router.get("/snow/snowline")
async def get_avalanche_snowline(
    connection: Database,
    pilot_id: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_snowline_estimates")
    if cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "lowest_snow_pixel_is_snowline": False,
            **_paginate([], limit, offset),
        }
    clauses = ["is_synthetic = FALSE"]
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if pilot_id:
        clauses.append("pilot_id = :pid")
        params["pid"] = pilot_id
    rows = await _fetch_rows(
        connection,
        f"SELECT snowline_id, pilot_id, season_tag, sensor, scene_id, observation_date, "
        f"dem_tile_id, support_status, snowline_elevation_m, transition_band_low_m, "
        f"transition_band_high_m, lowest_snow_pixel_is_snowline, reason "
        f"FROM avalanche.avalanche_snowline_estimates WHERE {' AND '.join(clauses)} "
        f"ORDER BY observation_date DESC, snowline_id LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": cnt,
        "lowest_snow_pixel_is_snowline": False,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < cnt else None,
        "items": rows,
    }


@router.get("/snow/wet-snow")
async def get_avalanche_wet_snow(
    connection: Database,
    pilot_id: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_wet_snow_feasibility")
    if cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "wet_snow_map_generated": False,
            "sar_proves_avalanche_debris": False,
            **_paginate([], limit, offset),
        }
    clauses = ["is_synthetic = FALSE"]
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if pilot_id:
        clauses.append("pilot_id = :pid")
        params["pid"] = pilot_id
    rows = await _fetch_rows(
        connection,
        f"SELECT feasibility_id, pilot_id, winter_scene_id, reference_scene_id, "
        f"has_compatible_reference, same_orbit_geometry_verified, "
        f"polarization_parity_verified, radiometric_calibration_ready, "
        f"terrain_correction_ready, layover_mask_ready, radar_shadow_mask_ready, "
        f"feasibility_status, missing_requirements_json, wet_snow_map_generated, "
        f"sar_proves_avalanche_debris "
        f"FROM avalanche.avalanche_wet_snow_feasibility WHERE {' AND '.join(clauses)} "
        f"ORDER BY pilot_id LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": cnt,
        "wet_snow_map_generated": False,
        "sar_proves_avalanche_debris": False,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < cnt else None,
        "items": rows,
    }


@router.get("/snow/source-comparisons")
async def get_avalanche_snow_source_comparisons(
    connection: Database,
    pilot_id: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_snow_source_comparisons")
    if cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "is_ground_truth_accuracy": False,
            **_paginate([], limit, offset),
        }
    clauses = ["is_synthetic = FALSE"]
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if pilot_id:
        clauses.append("pilot_id = :pid")
        params["pid"] = pilot_id
    rows = await _fetch_rows(
        connection,
        f"SELECT comparison_id, pilot_id, season_tag, source_a, source_b, "
        f"observation_date, common_valid_count, bias, mae, categorical_agreement, "
        f"physical_equivalence_note, is_ground_truth_accuracy "
        f"FROM avalanche.avalanche_snow_source_comparisons WHERE {' AND '.join(clauses)} "
        f"ORDER BY observation_date DESC, comparison_id LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": cnt,
        "is_ground_truth_accuracy": False,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < cnt else None,
        "items": rows,
    }


@router.get("/snow/historical-matches")
async def get_avalanche_snow_historical_matches(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_snow_historical_matches")
    if cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "settlement_context_is_release_snow": False,
            **_paginate([], limit, offset),
        }
    rows = await _fetch_rows(
        connection,
        "SELECT match_id, event_id, event_date_local, event_year, event_time_precision, "
        "geometry_type, dem_tile_id, modis_terra_archive_era, modis_aqua_archive_era, "
        "sentinel2_archive_era, sentinel1_archive_era, era5_land_monthly_archive_era, "
        "satellite_observation_date, observation_time_diff_days, snow_match_status, "
        "settlement_context_is_release_snow, reason "
        "FROM avalanche.avalanche_snow_historical_matches WHERE is_synthetic = FALSE "
        "ORDER BY event_year DESC NULLS LAST, match_id LIMIT :limit OFFSET :offset",
        {"limit": limit, "offset": offset},
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": cnt,
        "settlement_context_is_release_snow": False,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < cnt else None,
        "items": rows,
    }


@router.get("/snow/artifacts")
async def get_avalanche_snow_artifacts(
    connection: Database,
    source_id: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_snow_observation_assets")
    if cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "fake_raster_urls_emitted": False,
            **_paginate([], limit, offset),
        }
    clauses = ["is_synthetic = FALSE"]
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if source_id:
        clauses.append("source_id = :sid")
        params["sid"] = source_id
    rows = await _fetch_rows(
        connection,
        f"SELECT artifact_id, source_id, stac_item_id, product_id, acquisition_time_utc, "
        f"retrieval_time_utc, native_resolution, processing_resolution, crs, shape_json, "
        f"processing_method_version, parent_artifact_hashes_json, output_sha256, "
        f"output_bytes, license, scientific_limitations "
        f"FROM avalanche.avalanche_snow_observation_assets WHERE {' AND '.join(clauses)} "
        f"ORDER BY artifact_id LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": cnt,
        "fake_raster_urls_emitted": False,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < cnt else None,
        "items": rows,
    }


@router.get("/snow/data-quality")
async def get_avalanche_snow_data_quality(
    connection: Database,
    province_code: str | None = Query(None),
    limit: int = Query(81, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_snow_data_quality")
    if cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "snowpack_stability_validated": False,
            "weak_layer_observed": False,
            **_paginate([], limit, offset),
        }
    clauses = ["is_synthetic = FALSE"]
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if province_code:
        clauses.append("province_code = :pc")
        params["pc"] = province_code
    rows = await _fetch_rows(
        connection,
        f"SELECT quality_id, province_id, province_code, province_name, "
        f"administrative_group_label, era5_land_monthly_status, av1r_dem_footprint_km2, "
        f"valid_terrain_derivative_status, modis_pilot_status, sentinel2_pilot_status, "
        f"sentinel1_pilot_status, high_altitude_station_status, snowpack_stratigraphy_status "
        f"FROM avalanche.avalanche_snow_data_quality WHERE {' AND '.join(clauses)} "
        f"ORDER BY province_name LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": cnt,
        "snowpack_stability_validated": False,
        "weak_layer_observed": False,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < cnt else None,
        "items": rows,
    }


# ============================================================================
# AV-4 Physically Informed PRA & Static Susceptibility Endpoints
# (+15 GET routes -> 73 total Avalanche GET routes)
# ============================================================================


@router.get("/susceptibility/overview")
async def get_avalanche_susceptibility_overview(
    connection: Database,
) -> dict[str, object]:
    scen_cnt = await _count_avalanche_table(connection, "avalanche_pra_scenarios")
    cand_cnt = await _count_avalanche_table(
        connection, "avalanche_pra_release_candidates"
    )
    prov_cnt = await _count_avalanche_table(
        connection, "avalanche_pra_province_summaries"
    )
    art_cnt = await _count_avalanche_table(connection, "avalanche_pra_artifacts")
    return {
        "database_status": _db_status(scen_cnt + cand_cnt + prov_cnt + art_cnt),
        "method_version": PRA_METHOD_VERSION,
        "product_categories": [
            "TERRAIN_ONLY_RELEASE_CANDIDATE",
            "POTENTIAL_RELEASE_AREA_CANDIDATE",
            "STATIC_AVALANCHE_SUSCEPTIBILITY",
            "INSUFFICIENT_DATA_UNASSESSED",
        ],
        "persisted_counts": {
            "scenarios": scen_cnt,
            "release_candidates": cand_cnt,
            "province_summaries": prov_cnt,
            "artifacts": art_cnt,
        },
        "pra_is_research_candidate_only": True,
        "static_susceptibility_is_not_event_probability": True,
        "is_eaws_danger_scale": False,
        "is_calibrated_probability": False,
        "official_avalanche_warning": False,
        "operational_avalanche_forecast": False,
        "forecast_active": False,
        "model_status": "MODEL_NOT_TRAINED",
        "readiness_status": "NOT_MODEL_READY",
        "calibration_status": "NOT_CALIBRATED",
        "review_status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
    }


@router.get("/susceptibility/methods")
async def get_avalanche_susceptibility_methods(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_pra_method_registry")
    items = [r.model_dump(mode="json") for r in PRA_LITERATURE_REGISTRY]
    page = _paginate(items, limit, offset)
    return {
        "database_status": _db_status(cnt),
        "persisted_record_count": cnt,
        "metadata_source": "STATIC_VERIFIED_PRA_LITERATURE_REGISTRY",
        "foreign_threshold_validated_for_turkiye": False,
        **page,
    }


@router.get("/susceptibility/parameters")
async def get_avalanche_susceptibility_parameters(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_pra_parameter_sets")
    items = [p.model_dump(mode="json") for p in SLOPE_PARAMETER_SETS.values()]
    page = _paginate(items, limit, offset)
    return {
        "database_status": _db_status(cnt),
        "persisted_record_count": cnt,
        "calibration_status": "RESEARCH_PARAMETER_SET_NOT_CALIBRATED",
        "is_calibrated_probability": False,
        **page,
    }


@router.get("/susceptibility/scenarios")
async def get_avalanche_susceptibility_scenarios(
    connection: Database,
    scenario_code: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_pra_scenarios")
    items = [
        s.model_dump(mode="json")
        for s in PRA_SCENARIO_REGISTRY
        if scenario_code is None or s.scenario_code.upper() == scenario_code.upper()
    ]
    page = _paginate(items, limit, offset)
    return {
        "database_status": _db_status(cnt),
        "persisted_record_count": cnt,
        "missingness_policy": "STRICT_NO_SILENT_WEIGHT_REDISTRIBUTION",
        "calibration_status": "RESEARCH_PARAMETER_SET_NOT_CALIBRATED",
        **page,
    }


@router.get("/susceptibility/coverage")
async def get_avalanche_susceptibility_coverage(
    connection: Database,
    tile_id: str | None = Query(None),
    method_version: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_pra_input_coverage")
    if cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            **_paginate([], limit, offset),
        }
    clauses: list[str] = []
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    if tile_id:
        clauses.append("tile_id = :tid")
        params["tid"] = tile_id
    if method_version:
        clauses.append("method_version = :mv")
        params["mv"] = method_version
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = await _fetch_rows(
        connection,
        f"SELECT coverage_id, tile_id, av1r_persistence_class, dem_valid_area_km2, "
        f"worldcover_supported_area_km2, snow_context_supported_area_km2, "
        f"full_input_supported_area_km2, unassessed_area_km2, av4_rasters_persisted, method_version "
        f"FROM avalanche.avalanche_pra_input_coverage {where_sql} "
        f"ORDER BY tile_id LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": cnt,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < cnt else None,
        "items": rows,
    }


@router.get("/susceptibility/provinces")
async def get_avalanche_susceptibility_provinces(
    connection: Database,
    province_code: str | None = Query(None),
    method_version: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(81, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_pra_province_summaries")
    if cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "administrative_group_label": "ADMINISTRATIVE_MOUNTAIN_RESEARCH_GROUP",
            **_paginate([], limit, offset),
        }
    clauses = ["scope_level = 'PROVINCE'"]
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    if province_code:
        clauses.append("province_code = :pc")
        params["pc"] = province_code
    if method_version:
        clauses.append("method_version = :mv")
        params["mv"] = method_version
    rows = await _fetch_rows(
        connection,
        f"SELECT province_summary_id, province_id, province_code, province_name, "
        f"administrative_group_label, target_area_km2, dem_covered_area_km2, "
        f"valid_derivative_area_km2, terrain_candidate_area_km2, "
        f"worldcover_supported_area_km2, snow_context_supported_area_km2, "
        f"full_input_supported_area_km2, pra_candidate_area_km2, unassessed_area_km2, "
        f"pra_pct_of_province_total, pra_pct_of_valid_dem, pra_pct_of_full_support, method_version "
        f"FROM avalanche.avalanche_pra_province_summaries WHERE {' AND '.join(clauses)} "
        f"ORDER BY province_name LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": cnt,
        "administrative_group_label": "ADMINISTRATIVE_MOUNTAIN_RESEARCH_GROUP",
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < cnt else None,
        "items": rows,
    }


@router.get("/susceptibility/domains")
async def get_avalanche_susceptibility_domains(
    connection: Database,
    scenario_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    cnt = await _count_avalanche_table(
        connection, "avalanche_pra_susceptibility_summaries"
    )
    if cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "is_eaws_danger_scale": False,
            **_paginate([], limit, offset),
        }
    clauses: list[str] = []
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    if scenario_id:
        clauses.append("scenario_id = :sid")
        params["sid"] = scenario_id
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = await _fetch_rows(
        connection,
        f"SELECT summary_id, scope_level, scope_id, scenario_id, method_version, "
        f"evaluated_area_km2, pra_candidate_area_km2, very_low_area_km2, low_area_km2, "
        f"moderate_area_km2, high_area_km2, very_high_area_km2, unassessed_area_km2, "
        f"mean_research_score, is_eaws_danger_scale, is_calibrated_probability "
        f"FROM avalanche.avalanche_pra_susceptibility_summaries {where_sql} "
        f"ORDER BY scope_level, scope_id, scenario_id LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": cnt,
        "is_eaws_danger_scale": False,
        "is_calibrated_probability": False,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < cnt else None,
        "items": rows,
    }


@router.get("/susceptibility/terrain-features")
async def get_avalanche_susceptibility_terrain_features(
    connection: Database,
    tile_id: str | None = Query(None),
    feature_name: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_pra_terrain_features")
    if cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            **_paginate([], limit, offset),
        }
    clauses: list[str] = []
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    if tile_id:
        clauses.append("tile_id = :tid")
        params["tid"] = tile_id
    if feature_name:
        clauses.append("feature_name = :fn")
        params["fn"] = feature_name
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = await _fetch_rows(
        connection,
        f"SELECT feature_assessment_id, tile_id, feature_name, method_version, units, "
        f"native_resolution_m, neighborhood_support, valid_pixel_count, mean_value, "
        f"p50_value, p95_value, max_value, processing_status, is_current_wind_loading "
        f"FROM avalanche.avalanche_pra_terrain_features {where_sql} "
        f"ORDER BY tile_id, feature_name LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": cnt,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < cnt else None,
        "items": rows,
    }


@router.get("/susceptibility/release-candidates")
async def get_avalanche_susceptibility_release_candidates(
    connection: Database,
    scenario_id: str | None = Query(None),
    tile_id: str | None = Query(None),
    bbox: str | None = Query(None),
    method_version: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    parsed_bbox = _parse_bbox(bbox)
    cnt = await _count_avalanche_table(connection, "avalanche_pra_release_candidates")
    if cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "record_type": "POTENTIAL_RELEASE_AREA_CANDIDATE",
            "is_calibrated_probability": False,
            **_paginate([], limit, offset),
        }
    clauses: list[str] = []
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    if scenario_id:
        clauses.append("scenario_id = :sid")
        params["sid"] = scenario_id
    if tile_id:
        clauses.append("tile_id = :tid")
        params["tid"] = tile_id
    if method_version:
        clauses.append("method_version = :mv")
        params["mv"] = method_version
    if parsed_bbox:
        min_lon, min_lat, max_lon, max_lat = parsed_bbox
        clauses.append(
            "centroid_lon BETWEEN :min_lon AND :max_lon AND centroid_lat BETWEEN :min_lat AND :max_lat"
        )
        params.update(
            {
                "min_lon": min_lon,
                "max_lon": max_lon,
                "min_lat": min_lat,
                "max_lat": max_lat,
            }
        )
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = await _fetch_rows(
        connection,
        f"SELECT candidate_id, record_type, tile_id, province_code, mountain_domain, "
        f"scenario_id, method_version, source_raster_revision, connectivity, min_patch_area_m2, "
        f"pixel_count, planimetric_area_m2, surface_area_m2, mean_susceptibility_score, "
        f"max_susceptibility_score, mean_slope_deg, mean_elevation_m, max_elevation_m, "
        f"centroid_lon, centroid_lat, touches_tile_boundary, geometry_valid, geometry_sha256, "
        f"is_historical_release_polygon, is_calibrated_probability "
        f"FROM avalanche.avalanche_pra_release_candidates {where_sql} "
        f"ORDER BY planimetric_area_m2 DESC, candidate_id LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": cnt,
        "record_type": "POTENTIAL_RELEASE_AREA_CANDIDATE",
        "is_calibrated_probability": False,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < cnt else None,
        "items": rows,
    }


@router.get("/susceptibility/release-candidates/{candidate_id}")
async def get_avalanche_susceptibility_release_candidate_detail(
    candidate_id: str,
    connection: Database,
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_pra_release_candidates")
    if cnt == 0:
        raise HTTPException(
            status_code=404,
            detail="Release candidate not found (avalanche_pra_release_candidates is empty).",
        )
    rows = await _fetch_rows(
        connection,
        "SELECT candidate_id, record_type, tile_id, province_code, mountain_domain, "
        "scenario_id, method_version, source_raster_revision, connectivity, min_patch_area_m2, "
        "pixel_count, planimetric_area_m2, surface_area_m2, mean_susceptibility_score, "
        "max_susceptibility_score, mean_slope_deg, mean_elevation_m, max_elevation_m, "
        "centroid_lon, centroid_lat, touches_tile_boundary, geometry_valid, geometry_sha256, "
        "is_historical_release_polygon, is_calibrated_probability "
        "FROM avalanche.avalanche_pra_release_candidates "
        "WHERE candidate_id = :cid AND is_synthetic = FALSE LIMIT 1",
        {"cid": candidate_id},
    )
    if not rows:
        raise HTTPException(status_code=404, detail=f"Release candidate {candidate_id!r} not found.")
    return {
        "database_status": "CONNECTED_POPULATED",
        "pra_is_research_candidate_only": True,
        "item": rows[0],
    }


@router.get("/susceptibility/release-candidates/{candidate_id}/geometry")
async def get_avalanche_susceptibility_release_candidate_geometry(
    candidate_id: str,
    connection: Database,
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_pra_release_candidates")
    if cnt == 0:
        raise HTTPException(
            status_code=404,
            detail="Release candidate geometry not found (table is empty).",
        )
    rows = await _fetch_rows(
        connection,
        "SELECT candidate_id, record_type, tile_id, scenario_id, geometry_sha256, geometry_geojson "
        "FROM avalanche.avalanche_pra_release_candidates "
        "WHERE candidate_id = :cid AND is_synthetic = FALSE LIMIT 1",
        {"cid": candidate_id},
    )
    if not rows:
        raise HTTPException(status_code=404, detail=f"Release candidate {candidate_id!r} not found.")
    geom = rows[0]["geometry_geojson"]
    payload_bytes = len(json.dumps(geom).encode("utf-8"))
    if payload_bytes > MAX_GEOMETRY_RESPONSE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Geometry payload ({payload_bytes} B) exceeds 2 MiB safety cap.",
        )
    return {
        "type": "Feature",
        "id": rows[0]["candidate_id"],
        "properties": {
            "record_type": rows[0]["record_type"],
            "tile_id": rows[0]["tile_id"],
            "scenario_id": rows[0]["scenario_id"],
            "geometry_sha256": rows[0]["geometry_sha256"],
            "pra_is_research_candidate_only": True,
            "is_calibrated_probability": False,
        },
        "geometry": geom,
    }


@router.get("/susceptibility/sensitivity")
async def get_avalanche_susceptibility_sensitivity(
    connection: Database,
    dimension: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_pra_sensitivity_analysis")
    if cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            **_paginate([], limit, offset),
        }
    clauses: list[str] = []
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    if dimension:
        clauses.append("dimension = :dim")
        params["dim"] = dimension
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = await _fetch_rows(
        connection,
        f"SELECT sensitivity_id, dimension, variant_label, baseline_label, scope_id, "
        f"variant_candidate_area_km2, baseline_candidate_area_km2, area_delta_km2, "
        f"area_delta_pct, spatial_agreement_iou, method_version "
        f"FROM avalanche.avalanche_pra_sensitivity_analysis {where_sql} "
        f"ORDER BY dimension, sensitivity_id LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": cnt,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < cnt else None,
        "items": rows,
    }


@router.get("/susceptibility/validation")
async def get_avalanche_susceptibility_validation(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    cnt = await _count_avalanche_table(
        connection, "avalanche_pra_scientific_validation"
    )
    if cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "empirical_validation_status": "RELEASE_AREA_EMPIRICAL_VALIDATION_NOT_AVAILABLE",
            "settlement_coords_used_as_release": False,
            **_paginate([], limit, offset),
        }
    clauses = ["is_synthetic = FALSE"] if not include_synthetic else ["1=1"]
    rows = await _fetch_rows(
        connection,
        f"SELECT validation_id, validation_type, validation_status, "
        f"verified_release_polygon_count, total_events_evaluated, roc_auc, accuracy, f1_score, "
        f"settlement_coords_used_as_release, details_json, reason, method_version "
        f"FROM avalanche.avalanche_pra_scientific_validation WHERE {' AND '.join(clauses)} "
        f"ORDER BY validation_id LIMIT :limit OFFSET :offset",
        {"limit": limit, "offset": offset},
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": cnt,
        "settlement_coords_used_as_release": False,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < cnt else None,
        "items": rows,
    }


@router.get("/susceptibility/artifacts")
async def get_avalanche_susceptibility_artifacts(
    connection: Database,
    tile_id: str | None = Query(None),
    artifact_type: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_pra_artifacts")
    if cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "fake_raster_urls_emitted": False,
            **_paginate([], limit, offset),
        }
    clauses: list[str] = []
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    if tile_id:
        clauses.append("tile_id = :tid")
        params["tid"] = tile_id
    if artifact_type:
        clauses.append("artifact_type = :at")
        params["at"] = artifact_type
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = await _fetch_rows(
        connection,
        f"SELECT artifact_id, tile_id, artifact_type, scenario_id, source_revision, "
        f"method_version, grid_fingerprint, parent_hashes_json, output_sha256, "
        f"output_bytes, native_support, valid_coverage_fraction, scientific_limitations "
        f"FROM avalanche.avalanche_pra_artifacts {where_sql} "
        f"ORDER BY artifact_id LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": cnt,
        "fake_raster_urls_emitted": False,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < cnt else None,
        "items": rows,
    }


@router.get("/susceptibility/data-quality")
async def get_avalanche_susceptibility_data_quality(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_pra_limitations")
    if cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "calibration_status": "NOT_CALIBRATED",
            "pra_is_research_candidate_only": True,
            **_paginate([], limit, offset),
        }
    clauses = ["is_synthetic = FALSE"] if not include_synthetic else ["1=1"]
    rows = await _fetch_rows(
        connection,
        f"SELECT limitation_id, category, severity, title, description, method_version "
        f"FROM avalanche.avalanche_pra_limitations WHERE {' AND '.join(clauses)} "
        f"ORDER BY limitation_id LIMIT :limit OFFSET :offset",
        {"limit": limit, "offset": offset},
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": cnt,
        "calibration_status": "NOT_CALIBRATED",
        "pra_is_research_candidate_only": True,
        "static_susceptibility_is_not_event_probability": True,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < cnt else None,
        "items": rows,
    }


# ============================================================================
# AV-5 Dynamic Meteorological Triggers Research Endpoints (+20 GET -> 93 total)
# ============================================================================


async def _query_av5_table(
    connection: Database,
    table_name: str,
    select_cols: str,
    order_by: str,
    *,
    pilot_id: str | None = None,
    episode_id: str | None = None,
    source_revision_id: str | None = None,
    include_synthetic: bool = False,
    limit: int = 50,
    offset: int = 0,
    extra_clauses: list[str] | None = None,
    extra_params: dict[str, object] | None = None,
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, table_name)
    if cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "synthetic_excluded": not include_synthetic,
            "method_version": AV5_METHOD_VERSION,
            **_paginate([], limit, offset),
        }
    clauses: list[str] = [] if include_synthetic else ["is_synthetic = FALSE"]
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if pilot_id is not None:
        clauses.append("pilot_id = :pilot_id")
        params["pilot_id"] = pilot_id
    if episode_id is not None:
        clauses.append("episode_id = :episode_id")
        params["episode_id"] = episode_id
    if source_revision_id is not None:
        clauses.append("source_revision_id = :source_revision_id")
        params["source_revision_id"] = source_revision_id
    if extra_clauses:
        clauses.extend(extra_clauses)
    if extra_params:
        params.update(extra_params)
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = await _fetch_rows(
        connection,
        f"SELECT {select_cols} FROM avalanche.{table_name} {where_sql} "
        f"ORDER BY {order_by} LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": cnt,
        "synthetic_excluded": not include_synthetic,
        "method_version": AV5_METHOD_VERSION,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < cnt else None,
        "items": rows,
    }


@router.get("/triggers/overview")
async def get_avalanche_triggers_overview(connection: Database) -> dict[str, object]:
    src_cnt = await _count_avalanche_table(connection, "avalanche_trigger_source_revisions")
    obs_cnt = await _count_avalanche_table(connection, "avalanche_trigger_hourly_observations")
    ind_cnt = await _count_avalanche_table(connection, "avalanche_trigger_dynamic_indicators")
    cw_cnt = await _count_avalanche_table(connection, "avalanche_trigger_pra_weather_crosswalk")
    return {
        "module": "avalanche",
        "phase": "AVALANCHE-5",
        "method_version": AV5_METHOD_VERSION,
        **IMMUTABLE_AV5_STATUS,
        "database_status": _db_status(src_cnt + obs_cnt + ind_cnt + cw_cnt),
        "persisted_record_counts": {
            "source_revisions": src_cnt,
            "hourly_observations": obs_cnt,
            "dynamic_indicators": ind_cnt,
            "pra_weather_crosswalk": cw_cnt,
        },
        "read_only": True,
    }


@router.get("/triggers/sources")
async def get_avalanche_triggers_sources(
    connection: Database,
    source_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    extra_c = ["source_id = :source_id"] if source_id else None
    extra_p: dict[str, object] | None = {"source_id": source_id} if source_id else None
    return await _query_av5_table(
        connection,
        "avalanche_trigger_source_revisions",
        "source_revision_id, source_id, source_class, dataset_name, doi, provider_request_id, "
        "acquisition_status, downloaded_bytes, artifact_sha256, grid_fingerprint, "
        "temporal_start_utc, temporal_end_utc, retrieved_at_utc, method_version, scientific_limitations",
        "source_revision_id",
        include_synthetic=include_synthetic,
        limit=limit,
        offset=offset,
        extra_clauses=extra_c,
        extra_params=extra_p,
    )


@router.get("/triggers/methods")
async def get_avalanche_triggers_methods(connection: Database) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_trigger_source_revisions")
    return {
        "database_status": _db_status(cnt),
        "method_version": AV5_METHOD_VERSION,
        "calibration_status": "NOT_CALIBRATED",
        "dynamic_trigger_indicator_is_event_probability": False,
        "literature_references": [r.model_dump(mode="json") for r in AV5_LITERATURE_REGISTRY],
        "method_specs": [m.model_dump(mode="json") for m in AV5_METHOD_SPECS],
    }


@router.get("/triggers/coverage")
async def get_avalanche_triggers_coverage(
    connection: Database,
    province_code: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(81, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    extra_c = ["province_code = :province_code"] if province_code else None
    extra_p: dict[str, object] | None = {"province_code": province_code} if province_code else None
    return await _query_av5_table(
        connection,
        "avalanche_trigger_data_quality",
        "quality_id, scope_level, scope_id, province_code, province_name, dem_coverage_pct, "
        "pra_coverage_pct, monthly_snow_context_available, hourly_t2m_available, "
        "hourly_sf_we_available, hourly_wind_available, rain_on_snow_support_available, "
        "direct_high_elevation_obs_available, snowpack_stratigraphy_available, dynamic_trigger_eligibility",
        "quality_id",
        include_synthetic=include_synthetic,
        limit=limit,
        offset=offset,
        extra_clauses=extra_c,
        extra_params=extra_p,
    )


@router.get("/triggers/observations")
async def get_avalanche_triggers_observations(
    connection: Database,
    pilot_id: str | None = Query(None),
    episode_id: str | None = Query(None),
    source_revision_id: str | None = Query(None),
    time_start_utc: str | None = Query(None),
    time_end_utc: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec: list[str] = []
    ep: dict[str, object] = {}
    if time_start_utc:
        ec.append("valid_time_utc >= CAST(:t0 AS timestamptz)")
        ep["t0"] = time_start_utc
    if time_end_utc:
        ec.append("valid_time_utc <= CAST(:t1 AS timestamptz)")
        ep["t1"] = time_end_utc
    return await _query_av5_table(
        connection,
        "avalanche_trigger_hourly_observations",
        "observation_id, pilot_id, episode_id, source_revision_id, valid_time_utc, grid_cell_id, "
        "t2m_c, d2m_c, u10_ms, v10_ms, tp_hourly_mm, sf_we_hourly_mm, swe_mm, snow_depth_cm, "
        "snow_density_kg_m3, smlt_hourly_mm, snow_cover_pct, surface_pressure_pa, "
        "deaccumulation_status, is_downscaling_model, native_resolution_preserved",
        "valid_time_utc, observation_id",
        pilot_id=pilot_id,
        episode_id=episode_id,
        source_revision_id=source_revision_id,
        include_synthetic=include_synthetic,
        limit=limit,
        offset=offset,
        extra_clauses=ec or None,
        extra_params=ep or None,
    )


@router.get("/triggers/snowfall")
async def get_avalanche_triggers_snowfall(
    connection: Database,
    pilot_id: str | None = Query(None),
    episode_id: str | None = Query(None),
    source_revision_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    return await _query_av5_table(
        connection,
        "avalanche_trigger_snowfall_windows",
        "window_record_id, pilot_id, episode_id, source_revision_id, window_end_utc, "
        "sf_we_6h_mm, sf_we_12h_mm, sf_we_24h_mm, sf_we_48h_mm, sf_we_72h_mm, "
        "hn_24h_cm, hn_readiness_status, fixed_slr_used, completeness_status, method_version",
        "window_end_utc, window_record_id",
        pilot_id=pilot_id,
        episode_id=episode_id,
        source_revision_id=source_revision_id,
        include_synthetic=include_synthetic,
        limit=limit,
        offset=offset,
    )


@router.get("/triggers/snow-storage")
async def get_avalanche_triggers_snow_storage(
    connection: Database,
    pilot_id: str | None = Query(None),
    episode_id: str | None = Query(None),
    source_revision_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    return await _query_av5_table(
        connection,
        "avalanche_trigger_hourly_observations",
        "observation_id, pilot_id, episode_id, source_revision_id, valid_time_utc, "
        "swe_mm, snow_depth_cm, snow_density_kg_m3, sf_we_hourly_mm, smlt_hourly_mm, snow_cover_pct",
        "valid_time_utc, observation_id",
        pilot_id=pilot_id,
        episode_id=episode_id,
        source_revision_id=source_revision_id,
        include_synthetic=include_synthetic,
        limit=limit,
        offset=offset,
    )


@router.get("/triggers/wind")
async def get_avalanche_triggers_wind(
    connection: Database,
    pilot_id: str | None = Query(None),
    episode_id: str | None = Query(None),
    source_revision_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    return await _query_av5_table(
        connection,
        "avalanche_trigger_wind_observations",
        "wind_summary_id, pilot_id, episode_id, source_revision_id, valid_hour_count, "
        "calm_hour_count, mean_wind_speed_ms, max_hourly_wind_speed_ms, "
        "hours_ge_high_wind_threshold, max_sustained_high_wind_hours, "
        "circular_mean_wind_from_deg, circular_direction_variability, grid_wind_is_not_local_slope_wind",
        "wind_summary_id",
        pilot_id=pilot_id,
        episode_id=episode_id,
        source_revision_id=source_revision_id,
        include_synthetic=include_synthetic,
        limit=limit,
        offset=offset,
    )


@router.get("/triggers/wind-snow-transport")
async def get_avalanche_triggers_wind_snow_transport(
    connection: Database,
    pilot_id: str | None = Query(None),
    episode_id: str | None = Query(None),
    source_revision_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    return await _query_av5_table(
        connection,
        "avalanche_trigger_wind_snow_indicators",
        "wind_snow_id, pilot_id, episode_id, source_revision_id, indicator_status, "
        "indicator_score_0_1, matched_sx_azimuth_key, azimuth_mismatch_deg, sx_mean_deg, "
        "actual_wind_loading_status, actual_wind_loading_validated",
        "wind_snow_id",
        pilot_id=pilot_id,
        episode_id=episode_id,
        source_revision_id=source_revision_id,
        include_synthetic=include_synthetic,
        limit=limit,
        offset=offset,
    )


@router.get("/triggers/warming")
async def get_avalanche_triggers_warming(
    connection: Database,
    pilot_id: str | None = Query(None),
    episode_id: str | None = Query(None),
    source_revision_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    return await _query_av5_table(
        connection,
        "avalanche_trigger_temperature_transitions",
        "transition_id, pilot_id, episode_id, source_revision_id, t2m_min_c, t2m_max_c, "
        "max_dt_6h_c, max_dt_12h_c, max_dt_24h_c, rapid_warming_24h_hours, "
        "max_warm_spell_hours, t2m_is_not_snow_surface_temp",
        "transition_id",
        pilot_id=pilot_id,
        episode_id=episode_id,
        source_revision_id=source_revision_id,
        include_synthetic=include_synthetic,
        limit=limit,
        offset=offset,
    )


@router.get("/triggers/freeze-thaw")
async def get_avalanche_triggers_freeze_thaw(
    connection: Database,
    pilot_id: str | None = Query(None),
    episode_id: str | None = Query(None),
    source_revision_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    return await _query_av5_table(
        connection,
        "avalanche_trigger_temperature_transitions",
        "transition_id, pilot_id, episode_id, source_revision_id, zero_c_crossing_count, "
        "freeze_thaw_transition_count, positive_degree_hours_c_h, negative_degree_hours_c_h, "
        "max_warm_spell_hours, max_sustained_subzero_hours, t2m_is_not_snow_surface_temp",
        "transition_id",
        pilot_id=pilot_id,
        episode_id=episode_id,
        source_revision_id=source_revision_id,
        include_synthetic=include_synthetic,
        limit=limit,
        offset=offset,
    )


@router.get("/triggers/rain-on-snow")
async def get_avalanche_triggers_rain_on_snow(
    connection: Database,
    pilot_id: str | None = Query(None),
    episode_id: str | None = Query(None),
    source_revision_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    return await _query_av5_table(
        connection,
        "avalanche_trigger_rain_on_snow_episodes",
        "ros_id, pilot_id, episode_id, source_revision_id, ros_status, ros_episode_hours, "
        "max_hourly_rain_proxy_mm, total_rain_proxy_mm, pre_interval_swe_mm, "
        "physical_inconsistency_count, ros_is_not_avalanche_proof",
        "ros_id",
        pilot_id=pilot_id,
        episode_id=episode_id,
        source_revision_id=source_revision_id,
        include_synthetic=include_synthetic,
        limit=limit,
        offset=offset,
    )


@router.get("/triggers/snowmelt")
async def get_avalanche_triggers_snowmelt(
    connection: Database,
    pilot_id: str | None = Query(None),
    episode_id: str | None = Query(None),
    source_revision_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    return await _query_av5_table(
        connection,
        "avalanche_trigger_hourly_observations",
        "observation_id, pilot_id, episode_id, source_revision_id, valid_time_utc, "
        "smlt_hourly_mm, swe_mm, t2m_c, deaccumulation_status",
        "valid_time_utc, observation_id",
        pilot_id=pilot_id,
        episode_id=episode_id,
        source_revision_id=source_revision_id,
        include_synthetic=include_synthetic,
        limit=limit,
        offset=offset,
    )


@router.get("/triggers/compound")
async def get_avalanche_triggers_compound(
    connection: Database,
    pilot_id: str | None = Query(None),
    episode_id: str | None = Query(None),
    source_revision_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    return await _query_av5_table(
        connection,
        "avalanche_trigger_dynamic_indicators",
        "indicator_id, pilot_id, episode_id, source_revision_id, new_snow_loading_score, "
        "wind_snow_transport_score, rapid_warming_score, freeze_thaw_score, rain_on_snow_score, "
        "snowmelt_score, compound_status, compound_research_score_0_1, missing_components_json, "
        "silent_weight_redistribution, calibration_status, is_event_probability",
        "indicator_id",
        pilot_id=pilot_id,
        episode_id=episode_id,
        source_revision_id=source_revision_id,
        include_synthetic=include_synthetic,
        limit=limit,
        offset=offset,
    )


@router.get("/triggers/episodes")
async def get_avalanche_triggers_episodes(
    connection: Database,
    pilot_id: str | None = Query(None),
    episode_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    return await _query_av5_table(
        connection,
        "avalanche_trigger_dynamic_indicators",
        "indicator_id, pilot_id, episode_id, source_revision_id, compound_status, "
        "compound_research_score_0_1, calibration_status, is_event_probability, method_version",
        "episode_id, pilot_id",
        pilot_id=pilot_id,
        episode_id=episode_id,
        include_synthetic=include_synthetic,
        limit=limit,
        offset=offset,
    )


@router.get("/triggers/pra-matches")
async def get_avalanche_triggers_pra_matches(
    connection: Database,
    pilot_id: str | None = Query(None),
    pra_candidate_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec = ["pra_candidate_id = :pcid"] if pra_candidate_id else None
    ep: dict[str, object] | None = {"pcid": pra_candidate_id} if pra_candidate_id else None
    return await _query_av5_table(
        connection,
        "avalanche_trigger_pra_weather_crosswalk",
        "crosswalk_id, pra_candidate_id, pilot_id, meteo_grid_id, intersecting_area_m2, "
        "native_meteo_resolution_deg, source_timestamp_utc, static_pra_revision, "
        "dynamic_trigger_revision, is_downscaling_model, native_resolution_preserved",
        "crosswalk_id",
        pilot_id=pilot_id,
        include_synthetic=include_synthetic,
        limit=limit,
        offset=offset,
        extra_clauses=ec,
        extra_params=ep,
    )


@router.get("/triggers/historical-matches")
async def get_avalanche_triggers_historical_matches(
    connection: Database,
    province_code: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec = ["province_code = :pcode"] if province_code else None
    ep: dict[str, object] | None = {"pcode": province_code} if province_code else None
    return await _query_av5_table(
        connection,
        "avalanche_trigger_historical_matches",
        "match_id, canonical_event_id, event_name, province_code, geometry_type, "
        "temporal_precision, event_time_start_utc, matched_episode_id, pre_event_only_enforced, "
        "post_event_leakage_used, validation_support_status, strict_as_of_eligible, "
        "negative_label_count, reason",
        "match_id",
        include_synthetic=include_synthetic,
        limit=limit,
        offset=offset,
        extra_clauses=ec,
        extra_params=ep,
    )


@router.get("/triggers/temporal-readiness")
async def get_avalanche_triggers_temporal_readiness(
    connection: Database,
    source_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec = ["source_id = :source_id"] if source_id else None
    ep: dict[str, object] | None = {"source_id": source_id} if source_id else None
    return await _query_av5_table(
        connection,
        "avalanche_trigger_temporal_provenance",
        "provenance_id, source_id, source_class, observation_time_utc, valid_start_utc, "
        "valid_end_utc, publication_time_utc, revision_available_time_utc, retrieval_time_utc, "
        "information_cutoff_utc, data_vintage_id, temporal_leakage_detected, "
        "strict_as_of_eligible, eligibility_reason",
        "provenance_id",
        include_synthetic=include_synthetic,
        limit=limit,
        offset=offset,
        extra_clauses=ec,
        extra_params=ep,
    )


@router.get("/triggers/data-quality")
async def get_avalanche_triggers_data_quality(
    connection: Database,
    scope_level: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec = ["scope_level = :scope_level"] if scope_level else None
    ep: dict[str, object] | None = {"scope_level": scope_level} if scope_level else None
    return await _query_av5_table(
        connection,
        "avalanche_trigger_data_quality",
        "quality_id, scope_level, scope_id, province_code, province_name, dem_coverage_pct, "
        "pra_coverage_pct, monthly_snow_context_available, hourly_t2m_available, "
        "hourly_sf_we_available, hourly_wind_available, rain_on_snow_support_available, "
        "direct_high_elevation_obs_available, snowpack_stratigraphy_available, "
        "dynamic_trigger_eligibility, qa_details_json, method_version",
        "quality_id",
        include_synthetic=include_synthetic,
        limit=limit,
        offset=offset,
        extra_clauses=ec,
        extra_params=ep,
    )


@router.get("/triggers/artifacts")
async def get_avalanche_triggers_artifacts(
    connection: Database,
    source_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec = ["source_id = :source_id"] if source_id else None
    ep: dict[str, object] | None = {"source_id": source_id} if source_id else None
    return await _query_av5_table(
        connection,
        "avalanche_trigger_source_revisions",
        "source_revision_id, source_id, dataset_name, provider_request_id, acquisition_status, "
        "downloaded_bytes, artifact_sha256, grid_fingerprint, temporal_start_utc, "
        "temporal_end_utc, retrieved_at_utc, scientific_limitations",
        "source_revision_id",
        include_synthetic=include_synthetic,
        limit=limit,
        offset=offset,
        extra_clauses=ec,
        extra_params=ep,
    )


# ---------------------------------------------------------------------------
# AVALANCHE-6: Read-Only Avalanche Runout Modeling Endpoints (14 GET -> 107 total)
# ---------------------------------------------------------------------------


def _parse_bounded_bbox(bbox: str | None) -> tuple[float, float, float, float] | None:
    if not bbox:
        return None
    parts = [p.strip() for p in bbox.split(",")]
    if len(parts) != 4:
        raise HTTPException(
            status_code=422,
            detail="bbox must have 4 comma-separated values: min_lon,min_lat,max_lon,max_lat",
        )
    try:
        min_lon, min_lat, max_lon, max_lat = (float(x) for x in parts)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="bbox values must be finite numbers") from exc
    if not (
        -180.0 <= min_lon < max_lon <= 180.0
        and -90.0 <= min_lat < max_lat <= 90.0
        and (max_lon - min_lon) <= 20.0
        and (max_lat - min_lat) <= 15.0
    ):
        raise HTTPException(status_code=422, detail="bbox out of allowed bounds (max span 20x15 deg)")
    return min_lon, min_lat, max_lon, max_lat


async def _query_av6_table(
    connection: Database,
    table_name: str,
    columns_sql: str,
    order_col: str,
    *,
    include_synthetic: bool = False,
    include_superseded: bool = False,
    limit: int = 50,
    offset: int = 0,
    extra_clauses: list[str] | None = None,
    extra_params: dict[str, object] | None = None,
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, table_name)
    if cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "synthetic_excluded": not include_synthetic,
            "superseded_excluded": not include_superseded,
            "method_version": AV6_METHOD_VERSION,
            "immutable_statuses": IMMUTABLE_AV6_STATUS,
            **_paginate([], limit, offset),
        }
    clauses: list[str] = []
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    if not include_superseded:
        clauses.append("is_superseded = FALSE")
    if extra_clauses:
        clauses.extend(extra_clauses)
    if extra_params:
        params.update(extra_params)
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = await _fetch_rows(
        connection,
        f"SELECT {columns_sql} FROM avalanche.{table_name} {where_sql} "
        f"ORDER BY {order_col} LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": cnt,
        "synthetic_excluded": not include_synthetic,
        "superseded_excluded": not include_superseded,
        "method_version": AV6_METHOD_VERSION,
        "immutable_statuses": IMMUTABLE_AV6_STATUS,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < cnt else None,
        "items": rows,
    }


@router.get("/runout/overview")
async def get_avalanche_runout_overview(connection: Database) -> dict[str, object]:
    track_cnt = await _count_avalanche_table(connection, "avalanche_runout_tracks")
    env_cnt = await _count_avalanche_table(connection, "avalanche_runout_envelopes")
    pilot_cnt = await _count_avalanche_table(connection, "avalanche_runout_pilot_summaries")
    return {
        "database_status": "CONNECTED_POPULATED" if track_cnt > 0 else "CONNECTED_EMPTY",
        "phase": "AVALANCHE-6",
        "method_version": AV6_METHOD_VERSION,
        "persisted_track_count": track_cnt,
        "persisted_envelope_count": env_cnt,
        "persisted_pilot_summary_count": pilot_cnt,
        "method_count": len(AV6_METHOD_REGISTRY),
        "scenario_count": len(AV6_SCENARIO_REGISTRY),
        "literature_reference_count": len(AV6_LITERATURE_REGISTRY),
        "immutable_statuses": IMMUTABLE_AV6_STATUS,
    }


@router.get("/runout/methods")
async def get_avalanche_runout_methods(connection: Database) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_runout_methods")
    return {
        "database_status": "CONNECTED_POPULATED" if cnt > 0 else "CONNECTED_EMPTY",
        "method_version": AV6_METHOD_VERSION,
        "immutable_statuses": IMMUTABLE_AV6_STATUS,
        "methods": [m.model_dump(mode="json") for m in AV6_METHOD_REGISTRY],
        "literature_references": [r.model_dump(mode="json") for r in AV6_LITERATURE_REGISTRY],
    }


@router.get("/runout/scenarios")
async def get_avalanche_runout_scenarios(connection: Database) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_runout_scenarios")
    return {
        "database_status": "CONNECTED_POPULATED" if cnt > 0 else "CONNECTED_EMPTY",
        "method_version": AV6_METHOD_VERSION,
        "immutable_statuses": IMMUTABLE_AV6_STATUS,
        "legacy_scenario_id_map": LEGACY_SCENARIO_ID_MAP,
        "scenarios": [s.model_dump(mode="json") for s in AV6_SCENARIO_REGISTRY],
    }


@router.get("/runout/tracks")
async def get_avalanche_runout_tracks(
    connection: Database,
    pilot_id: str | None = Query(None),
    starting_zone_group: str | None = Query(None),
    bbox: str | None = Query(None),
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec: list[str] = []
    ep: dict[str, object] = {}
    if pilot_id:
        ec.append("pilot_id = :pilot_id")
        ep["pilot_id"] = pilot_id
    if starting_zone_group:
        ec.append("starting_zone_group = :szg")
        ep["szg"] = starting_zone_group
    parsed_bbox = _parse_bounded_bbox(bbox)
    if parsed_bbox is not None:
        ec.append("ST_Intersects(geometry_wgs84, ST_MakeEnvelope(:b0, :b1, :b2, :b3, 4326))")
        ep.update({"b0": parsed_bbox[0], "b1": parsed_bbox[1], "b2": parsed_bbox[2], "b3": parsed_bbox[3]})
    return await _query_av6_table(
        connection,
        "avalanche_runout_tracks",
        "track_id, pra_candidate_id, pilot_id, province_code, tile_id, starting_zone_group, "
        "routing_algorithm, termination_status, boundary_censored, start_elevation_m, "
        "end_elevation_m, track_length_m, vertical_drop_m, final_travel_angle_deg, "
        "beta_point_found, beta_angle_deg, norway_reference_alpha_deg, method_version",
        "track_id",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
        extra_clauses=ec or None,
        extra_params=ep or None,
    )


@router.get("/runout/envelopes")
async def get_avalanche_runout_envelopes(
    connection: Database,
    pilot_id: str | None = Query(None),
    scenario_id: str | None = Query(None),
    bbox: str | None = Query(None),
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec: list[str] = []
    ep: dict[str, object] = {}
    if pilot_id:
        ec.append("pilot_id = :pilot_id")
        ep["pilot_id"] = pilot_id
    if scenario_id:
        canonical_sid = resolve_scenario_id(scenario_id)
        ec.append("(scenario_id = :scenario_id OR scenario_code = :scenario_id OR scenario_id = :canonical_sid OR scenario_code = :canonical_sid)")
        ep["scenario_id"] = scenario_id
        ep["canonical_sid"] = canonical_sid
    parsed_bbox = _parse_bounded_bbox(bbox)
    if parsed_bbox is not None:
        ec.append("ST_Intersects(geometry_wgs84, ST_MakeEnvelope(:b0, :b1, :b2, :b3, 4326))")
        ep.update({"b0": parsed_bbox[0], "b1": parsed_bbox[1], "b2": parsed_bbox[2], "b3": parsed_bbox[3]})
    return await _query_av6_table(
        connection,
        "avalanche_runout_envelopes",
        "envelope_id, track_id, pra_candidate_id, pilot_id, province_code, starting_zone_group, "
        "scenario_id, scenario_code, alpha_angle_deg, status, boundary_censored, runout_length_m, "
        "vertical_drop_m, achieved_travel_angle_deg, envelope_area_m2, deposition_scenario_length_m, "
        "calibration_status, method_version",
        "envelope_id",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
        extra_clauses=ec or None,
        extra_params=ep or None,
    )


@router.get("/runout/terrain-profiles")
async def get_avalanche_runout_terrain_profiles(
    connection: Database,
    pilot_id: str | None = Query(None),
    track_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(25, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec: list[str] = []
    ep: dict[str, object] = {}
    if pilot_id:
        ec.append("pilot_id = :pilot_id")
        ep["pilot_id"] = pilot_id
    if track_id:
        ec.append("track_id = :track_id")
        ep["track_id"] = track_id
    return await _query_av6_table(
        connection,
        "avalanche_runout_terrain_profiles",
        "profile_id, track_id, pilot_id, sample_count, beta_step, profile_samples_json, method_version",
        "profile_id",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
        extra_clauses=ec or None,
        extra_params=ep or None,
    )


@router.get("/runout/pilot-summaries")
async def get_avalanche_runout_pilot_summaries(
    connection: Database,
    pilot_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec = ["pilot_id = :pilot_id"] if pilot_id else None
    ep: dict[str, object] | None = {"pilot_id": pilot_id} if pilot_id else None
    return await _query_av6_table(
        connection,
        "avalanche_runout_pilot_summaries",
        "pilot_summary_id, pilot_id, province_code, tile_id, total_pra_count, "
        "complete_interior_pra_count, boundary_censored_pra_count, track_count, "
        "track_boundary_censored_count, beta_point_found_count, median_track_length_m, "
        "max_track_length_m, median_vertical_drop_m, scenario_aggregations_json, "
        "double_counting_prevented, method_version",
        "pilot_summary_id",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
        extra_clauses=ec,
        extra_params=ep,
    )


@router.get("/runout/provincial-summaries")
async def get_avalanche_runout_provincial_summaries(
    connection: Database,
    province_code: str | None = Query(None),
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec = ["province_code = :pcode"] if province_code else None
    ep: dict[str, object] | None = {"pcode": province_code} if province_code else None
    return await _query_av6_table(
        connection,
        "avalanche_runout_provincial_summaries",
        "provincial_summary_id, province_id, province_code, province_name, target_area_km2, "
        "av4r_full_physical_support_km2, unassessed_area_km2, runout_assessment_status, "
        "pilot_id, routed_track_count, s2_alpha24_interior_union_km2, s2_alpha24_all_union_km2, "
        "double_counting_prevented, method_version",
        "province_code",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
        extra_clauses=ec,
        extra_params=ep,
    )


@router.get("/runout/boundary-censoring")
async def get_avalanche_runout_boundary_censoring(
    connection: Database,
    pilot_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec = ["pilot_id = :pilot_id"] if pilot_id else None
    ep: dict[str, object] | None = {"pilot_id": pilot_id} if pilot_id else None
    return await _query_av6_table(
        connection,
        "avalanche_runout_boundary_censoring",
        "censoring_id, pra_candidate_id, pilot_id, tile_id, touches_pilot_aoi_boundary, "
        "touches_dem_tile_boundary, track_boundary_censored, starting_zone_eligibility, method_version",
        "censoring_id",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
        extra_clauses=ec,
        extra_params=ep,
    )


@router.get("/runout/dynamic-solver-readiness")
async def get_avalanche_runout_dynamic_solver_readiness(connection: Database) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_runout_dynamic_solver_readiness")
    return {
        "database_status": "CONNECTED_POPULATED" if cnt > 0 else "CONNECTED_EMPTY",
        "method_version": AV6_METHOD_VERSION,
        "immutable_statuses": IMMUTABLE_AV6_STATUS,
        "feasibility": build_dynamic_solver_feasibility_assessment(),
    }


@router.get("/runout/validation-readiness")
async def get_avalanche_runout_validation_readiness(
    connection: Database,
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    return await _query_av6_table(
        connection,
        "avalanche_runout_validation_readiness",
        "validation_id, validation_status, canonical_historical_event_count, "
        "observed_avalanche_footprint_count, iou_computed, success_rate_pct_computed, "
        "model_calibrated, historical_hindcast_claimed, sar_optical_feasibility_json, scientific_rationale",
        "validation_id",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
    )


@router.get("/runout/data-quality")
async def get_avalanche_runout_data_quality(
    connection: Database,
    scope_level: str | None = Query(None),
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec = ["scope_level = :scope_level"] if scope_level else None
    ep: dict[str, object] | None = {"scope_level": scope_level} if scope_level else None
    return await _query_av6_table(
        connection,
        "avalanche_runout_data_quality",
        "quality_id, scope_level, scope_id, assessed_terrain_support_pct, unassessed_area_pct, "
        "geometry_validity_pass, double_counting_prevented, official_avalanche_hazard_zone, "
        "validated_runout_prediction, qa_details_json, method_version",
        "quality_id",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
        extra_clauses=ec,
        extra_params=ep,
    )


@router.get("/runout/map-layers")
async def get_avalanche_runout_map_layers(connection: Database) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_runout_artifacts")
    return {
        "database_status": "CONNECTED_POPULATED" if cnt > 0 else "CONNECTED_EMPTY",
        "method_version": AV6_METHOD_VERSION,
        "immutable_statuses": IMMUTABLE_AV6_STATUS,
        "layers": [
            {
                "layer_id": "av6_potential_avalanche_tracks",
                "product_type": "POTENTIAL_AVALANCHE_TRACK",
                "geometry_type": "LineString",
                "crs": "EPSG:4326",
                "endpoint": "/api/v1/avalanche/runout/tracks",
                "is_official_hazard_zone": False,
            },
            {
                "layer_id": "av6_potential_runout_envelopes",
                "product_type": "POTENTIAL_RUNOUT_ENVELOPE",
                "geometry_type": "MultiPolygon",
                "crs": "EPSG:4326",
                "endpoint": "/api/v1/avalanche/runout/envelopes",
                "is_official_hazard_zone": False,
            },
        ],
    }


@router.get("/runout/artifacts")
async def get_avalanche_runout_artifacts(
    connection: Database,
    pilot_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec = ["pilot_id = :pilot_id"] if pilot_id else None
    ep: dict[str, object] | None = {"pilot_id": pilot_id} if pilot_id else None
    return await _query_av6_table(
        connection,
        "avalanche_runout_artifacts",
        "artifact_id, pilot_id, artifact_type, artifact_sha256, artifact_bytes, "
        "feature_count, parent_dem_sha256, parent_av4r_sha256, method_version",
        "artifact_id",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
        extra_clauses=ec,
        extra_params=ep,
    )


# ---------------------------------------------------------------------------
# AVALANCHE-7: Read-Only Exposure & Potential Impact Research Endpoints (+15 GET -> 122 total)
# ---------------------------------------------------------------------------


async def _query_av7_table(
    connection: Database,
    table_name: str,
    columns_sql: str,
    order_col: str,
    *,
    include_synthetic: bool = False,
    include_superseded: bool = False,
    limit: int = 50,
    offset: int = 0,
    extra_clauses: list[str] | None = None,
    extra_params: dict[str, object] | None = None,
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, table_name)
    if cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "synthetic_excluded": not include_synthetic,
            "superseded_excluded": not include_superseded,
            "method_version": AV7_METHOD_VERSION,
            "immutable_statuses": IMMUTABLE_AV7_STATUS,
            **_paginate([], limit, offset),
        }
    clauses: list[str] = []
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    if not include_superseded:
        clauses.append("is_superseded = FALSE")
    if extra_clauses:
        clauses.extend(extra_clauses)
    if extra_params:
        params.update(extra_params)
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = await _fetch_rows(
        connection,
        f"SELECT {columns_sql} FROM avalanche.{table_name} {where_sql} "
        f"ORDER BY {order_col} LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": cnt,
        "synthetic_excluded": not include_synthetic,
        "superseded_excluded": not include_superseded,
        "method_version": AV7_METHOD_VERSION,
        "immutable_statuses": IMMUTABLE_AV7_STATUS,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < cnt else None,
        "items": rows,
    }


@router.get("/exposure/overview")
async def get_avalanche_exposure_overview(connection: Database) -> dict[str, object]:
    b_cnt = await _count_avalanche_table(connection, "avalanche_exposure_buildings")
    r_cnt = await _count_avalanche_table(connection, "avalanche_exposure_roads")
    p_cnt = await _count_avalanche_table(connection, "avalanche_exposure_pilot_summaries")
    return {
        "database_status": "CONNECTED_POPULATED" if (b_cnt + r_cnt + p_cnt) > 0 else "CONNECTED_EMPTY",
        "phase": "AVALANCHE-7",
        "method_version": AV7_METHOD_VERSION,
        "persisted_building_exposure_count": b_cnt,
        "persisted_road_exposure_count": r_cnt,
        "persisted_pilot_summary_count": p_cnt,
        "source_count": len(AV7_SOURCE_FEASIBILITY_REGISTRY),
        "literature_reference_count": len(AV7_LITERATURE_REGISTRY),
        "cross_hazard_handoff_count": len(AV7_CROSS_HAZARD_HANDOFFS),
        "immutable_statuses": IMMUTABLE_AV7_STATUS,
    }


@router.get("/exposure/sources")
async def get_avalanche_exposure_sources(connection: Database) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_exposure_source_revisions")
    return {
        "database_status": "CONNECTED_POPULATED" if cnt > 0 else "CONNECTED_EMPTY",
        "persisted_source_revision_count": cnt,
        "method_version": AV7_METHOD_VERSION,
        "immutable_statuses": IMMUTABLE_AV7_STATUS,
        "source_feasibility_registry": [s.model_dump(mode="json") for s in AV7_SOURCE_FEASIBILITY_REGISTRY],
    }


@router.get("/exposure/coverage")
async def get_avalanche_exposure_coverage(
    connection: Database,
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    return await _query_av7_table(
        connection,
        "avalanche_exposure_data_quality",
        "quality_id, scope_level, scope_id, av4r_terrain_support_pct, av6r_runout_support_pct, "
        "av7_inventory_support_pct, quarantined_invalid_geometry_count, building_parts_excluded_count, "
        "relation_member_ways_deduped_count, analysis_run_id, method_version",
        "quality_id",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
    )


@router.get("/exposure/buildings")
async def get_avalanche_exposure_buildings(
    connection: Database,
    pilot_id: str | None = Query(None),
    scenario_id: str | None = Query(None),
    building_category: str | None = Query(None),
    bbox: str | None = Query(None),
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec: list[str] = []
    ep: dict[str, object] = {}
    if pilot_id:
        ec.append("pilot_id = :pilot_id")
        ep["pilot_id"] = pilot_id
    if scenario_id:
        ec.append("scenario_id = :scenario_id")
        ep["scenario_id"] = resolve_scenario_id(scenario_id)
    if building_category:
        ec.append("building_category = :bcat")
        ep["bcat"] = building_category
    parsed_bbox = _parse_bounded_bbox(bbox)
    if parsed_bbox is not None:
        ec.append("ST_Intersects(geometry_wgs84, ST_MakeEnvelope(:b0, :b1, :b2, :b3, 4326))")
        ep.update({"b0": parsed_bbox[0], "b1": parsed_bbox[1], "b2": parsed_bbox[2], "b3": parsed_bbox[3]})
    return await _query_av7_table(
        connection,
        "avalanche_exposure_buildings",
        "exposure_record_id, asset_id, osm_type, osm_id, source_revision_id, pilot_id, province_code, "
        "scenario_id, geometry_revision, building_category, geometry_representation, intersection_type, "
        "footprint_area_m2, intersection_area_m2, coverage_status, boundary_censored, analysis_run_id, method_version",
        "exposure_record_id",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
        extra_clauses=ec or None,
        extra_params=ep or None,
    )


@router.get("/exposure/settlements")
async def get_avalanche_exposure_settlements(
    connection: Database,
    pilot_id: str | None = Query(None),
    scenario_id: str | None = Query(None),
    bbox: str | None = Query(None),
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec: list[str] = []
    ep: dict[str, object] = {}
    if pilot_id:
        ec.append("pilot_id = :pilot_id")
        ep["pilot_id"] = pilot_id
    if scenario_id:
        ec.append("scenario_id = :scenario_id")
        ep["scenario_id"] = resolve_scenario_id(scenario_id)
    parsed_bbox = _parse_bounded_bbox(bbox)
    if parsed_bbox is not None:
        ec.append("ST_Intersects(geometry_wgs84, ST_MakeEnvelope(:b0, :b1, :b2, :b3, 4326))")
        ep.update({"b0": parsed_bbox[0], "b1": parsed_bbox[1], "b2": parsed_bbox[2], "b3": parsed_bbox[3]})
    return await _query_av7_table(
        connection,
        "avalanche_exposure_settlements",
        "exposure_record_id, asset_id, osm_type, osm_id, source_revision_id, pilot_id, province_code, "
        "scenario_id, geometry_revision, settlement_name, settlement_representation, intersection_type, "
        "intersection_area_m2, coverage_status, boundary_censored, analysis_run_id, method_version",
        "exposure_record_id",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
        extra_clauses=ec or None,
        extra_params=ep or None,
    )


@router.get("/exposure/roads")
async def get_avalanche_exposure_roads(
    connection: Database,
    pilot_id: str | None = Query(None),
    scenario_id: str | None = Query(None),
    transport_category: str | None = Query(None),
    bbox: str | None = Query(None),
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec: list[str] = []
    ep: dict[str, object] = {}
    if pilot_id:
        ec.append("pilot_id = :pilot_id")
        ep["pilot_id"] = pilot_id
    if scenario_id:
        ec.append("scenario_id = :scenario_id")
        ep["scenario_id"] = resolve_scenario_id(scenario_id)
    if transport_category:
        ec.append("transport_category = :tcat")
        ep["tcat"] = transport_category
    parsed_bbox = _parse_bounded_bbox(bbox)
    if parsed_bbox is not None:
        ec.append("ST_Intersects(geometry_wgs84, ST_MakeEnvelope(:b0, :b1, :b2, :b3, 4326))")
        ep.update({"b0": parsed_bbox[0], "b1": parsed_bbox[1], "b2": parsed_bbox[2], "b3": parsed_bbox[3]})
    return await _query_av7_table(
        connection,
        "avalanche_exposure_roads",
        "exposure_record_id, asset_id, osm_type, osm_id, source_revision_id, pilot_id, province_code, "
        "scenario_id, geometry_revision, road_name, transport_category, is_bridge, is_tunnel_underground, "
        "intersection_type, total_length_m, intersection_length_m, coverage_status, boundary_censored, "
        "analysis_run_id, method_version",
        "exposure_record_id",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
        extra_clauses=ec or None,
        extra_params=ep or None,
    )


@router.get("/exposure/infrastructure")
async def get_avalanche_exposure_infrastructure(
    connection: Database,
    pilot_id: str | None = Query(None),
    scenario_id: str | None = Query(None),
    infra_category: str | None = Query(None),
    bbox: str | None = Query(None),
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec: list[str] = []
    ep: dict[str, object] = {}
    if pilot_id:
        ec.append("pilot_id = :pilot_id")
        ep["pilot_id"] = pilot_id
    if scenario_id:
        ec.append("scenario_id = :scenario_id")
        ep["scenario_id"] = resolve_scenario_id(scenario_id)
    if infra_category:
        ec.append("infra_category = :icat")
        ep["icat"] = infra_category
    parsed_bbox = _parse_bounded_bbox(bbox)
    if parsed_bbox is not None:
        ec.append("ST_Intersects(geometry_wgs84, ST_MakeEnvelope(:b0, :b1, :b2, :b3, 4326))")
        ep.update({"b0": parsed_bbox[0], "b1": parsed_bbox[1], "b2": parsed_bbox[2], "b3": parsed_bbox[3]})
    return await _query_av7_table(
        connection,
        "avalanche_exposure_infrastructure",
        "exposure_record_id, asset_id, osm_type, osm_id, source_revision_id, pilot_id, province_code, "
        "scenario_id, geometry_revision, infra_category, intersection_type, intersection_area_m2, "
        "intersection_length_m, coverage_status, boundary_censored, analysis_run_id, method_version",
        "exposure_record_id",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
        extra_clauses=ec or None,
        extra_params=ep or None,
    )


@router.get("/exposure/population")
async def get_avalanche_exposure_population(
    connection: Database,
    pilot_id: str | None = Query(None),
    scenario_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec: list[str] = []
    ep: dict[str, object] = {}
    if pilot_id:
        ec.append("pilot_id = :pilot_id")
        ep["pilot_id"] = pilot_id
    if scenario_id:
        ec.append("scenario_id = :scenario_id")
        ep["scenario_id"] = resolve_scenario_id(scenario_id)
    return await _query_av7_table(
        connection,
        "avalanche_exposure_population_estimates",
        "population_estimate_id, pilot_id, scenario_id, starting_zone_group, source_revision_id, "
        "product_id, reference_year, population_status, estimated_resident_population, "
        "intersecting_positive_cells, unit_label, mass_conserving_method, is_real_time_occupancy, "
        "analysis_run_id, method_version",
        "population_estimate_id",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
        extra_clauses=ec or None,
        extra_params=ep or None,
    )


@router.get("/exposure/scenarios")
async def get_avalanche_exposure_scenarios(connection: Database) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_exposure_scenario_comparisons")
    return {
        "database_status": "CONNECTED_POPULATED" if cnt > 0 else "CONNECTED_EMPTY",
        "method_version": AV7_METHOD_VERSION,
        "immutable_statuses": IMMUTABLE_AV7_STATUS,
        "scenarios": [s.model_dump(mode="json") for s in AV6_SCENARIO_REGISTRY],
        "scenarios_summed_together": False,
    }


@router.get("/exposure/scenario-comparison")
async def get_avalanche_exposure_scenario_comparison(
    connection: Database,
    starting_zone_group: str | None = Query(None),
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec = ["starting_zone_group = :szg"] if starting_zone_group else None
    ep: dict[str, object] | None = {"szg": starting_zone_group} if starting_zone_group else None
    return await _query_av7_table(
        connection,
        "avalanche_exposure_scenario_comparisons",
        "comparison_id, scenario_id, starting_zone_group, scenario_area_km2, unique_exposed_buildings, "
        "exposed_building_footprint_area_m2, unique_exposed_settlements, unique_exposed_roads, "
        "exposed_road_surface_length_m, exposed_road_tunnel_length_m, unique_exposed_infrastructure, "
        "estimated_resident_population, population_status, analysis_run_id, method_version",
        "comparison_id",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
        extra_clauses=ec,
        extra_params=ep,
    )


@router.get("/exposure/pilot-summaries")
async def get_avalanche_exposure_pilot_summaries(
    connection: Database,
    pilot_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec = ["pilot_id = :pilot_id"] if pilot_id else None
    ep: dict[str, object] | None = {"pilot_id": pilot_id} if pilot_id else None
    return await _query_av7_table(
        connection,
        "avalanche_exposure_pilot_summaries",
        "pilot_summary_id, pilot_id, assigned_province_code, pilot_aoi_area_km2, osm_query_bbox_area_km2, "
        "inventory_counts_json, scenario_results_json, analysis_run_id, method_version",
        "pilot_summary_id",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
        extra_clauses=ec,
        extra_params=ep,
    )


@router.get("/exposure/province-summaries")
async def get_avalanche_exposure_province_summaries(
    connection: Database,
    province_code: str | None = Query(None),
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec = ["province_code = :pcode"] if province_code else None
    ep: dict[str, object] | None = {"pcode": province_code} if province_code else None
    return await _query_av7_table(
        connection,
        "avalanche_exposure_provincial_summaries",
        "provincial_summary_id, province_code, province_name, assigned_pilot_id, exposure_status, "
        "av6r_24deg_all_area_km2, exposed_unique_buildings_24deg, exposed_road_length_m_24deg, "
        "exposed_unique_infrastructure_24deg, details_json, analysis_run_id, method_version",
        "province_code",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
        extra_clauses=ec,
        extra_params=ep,
    )


@router.get("/exposure/data-quality")
async def get_avalanche_exposure_data_quality(
    connection: Database,
    scope_level: str | None = Query(None),
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec = ["scope_level = :scope_level"] if scope_level else None
    ep: dict[str, object] | None = {"scope_level": scope_level} if scope_level else None
    return await _query_av7_table(
        connection,
        "avalanche_exposure_data_quality",
        "quality_id, scope_level, scope_id, av4r_terrain_support_pct, av6r_runout_support_pct, "
        "av7_inventory_support_pct, quarantined_invalid_geometry_count, building_parts_excluded_count, "
        "relation_member_ways_deduped_count, qa_details_json, analysis_run_id, method_version",
        "quality_id",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
        extra_clauses=ec,
        extra_params=ep,
    )


@router.get("/exposure/limitations")
async def get_avalanche_exposure_limitations(connection: Database) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_exposure_artifacts")
    return {
        "database_status": "CONNECTED_POPULATED" if cnt > 0 else "CONNECTED_EMPTY",
        "method_version": AV7_METHOD_VERSION,
        "immutable_statuses": IMMUTABLE_AV7_STATUS,
        "limitations": [
            "EXPOSURE_RESEARCH_OVERLAY_ONLY: No casualty, injury, structural damage, or economic loss estimation.",
            "Pilot-bounded OSM infrastructure inventory (6 pilots); 72/81 provinces unassessed (INSUFFICIENT_TERRAIN_SUPPORT), NEVER reported as zero exposure.",
            "OpenStreetMap rural/mountain building completeness varies regionally (Herfort et al., 2023) and carries ODbL 1.0 attribution/share-alike obligations.",
            "WorldPop 2020 100m constrained raster estimates resident population only under intra-cell homogeneity; NOT real-time occupancy or winter tourist headcount.",
            "AV-2R historical overlays are strictly RETROSPECTIVE_PRESENT_DAY_EXPOSURE_OVERLAY; modern OSM is not historical building stock.",
        ],
    }


@router.get("/exposure/map-layers")
async def get_avalanche_exposure_map_layers(connection: Database) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_exposure_artifacts")
    return {
        "database_status": "CONNECTED_POPULATED" if cnt > 0 else "CONNECTED_EMPTY",
        "method_version": AV7_METHOD_VERSION,
        "immutable_statuses": IMMUTABLE_AV7_STATUS,
        "layers": [
            {
                "layer_id": "av7_exposed_buildings",
                "product_type": "SPATIAL_EXPOSURE_OVERLAY",
                "geometry_type": "Polygon|Point",
                "crs": "EPSG:4326",
                "endpoint": "/api/v1/avalanche/exposure/buildings",
                "is_official_evacuation_zone": False,
            },
            {
                "layer_id": "av7_exposed_settlements",
                "product_type": "SPATIAL_EXPOSURE_OVERLAY",
                "geometry_type": "Polygon|Point",
                "crs": "EPSG:4326",
                "endpoint": "/api/v1/avalanche/exposure/settlements",
                "is_official_evacuation_zone": False,
            },
            {
                "layer_id": "av7_exposed_roads",
                "product_type": "SPATIAL_EXPOSURE_OVERLAY",
                "geometry_type": "LineString",
                "crs": "EPSG:4326",
                "endpoint": "/api/v1/avalanche/exposure/roads",
                "is_official_evacuation_zone": False,
            },
            {
                "layer_id": "av7_exposed_infrastructure",
                "product_type": "SPATIAL_EXPOSURE_OVERLAY",
                "geometry_type": "Geometry",
                "crs": "EPSG:4326",
                "endpoint": "/api/v1/avalanche/exposure/infrastructure",
                "is_official_evacuation_zone": False,
            },
        ],
    }


# ============================================================================
# AV-8 Model Verification, Data Adequacy, Uncertainty & Calibration Readiness
# (+16 Read-Only GET Endpoints -> 138 Total Avalanche GET Endpoints)
# ============================================================================


async def _query_av8_table(
    connection: Database,
    table_name: str,
    columns: str,
    order_col: str,
    *,
    include_synthetic: bool = False,
    include_superseded: bool = False,
    limit: int = 50,
    offset: int = 0,
    extra_clauses: list[str] | None = None,
    extra_params: dict[str, object] | None = None,
) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, table_name)
    if cnt == 0:
        return {
            "database_status": "CONNECTED_EMPTY",
            "persisted_record_count": 0,
            "synthetic_excluded": not include_synthetic,
            "superseded_excluded": not include_superseded,
            "method_version": AV8_METHOD_VERSION,
            "immutable_statuses": IMMUTABLE_AV8_STATUS,
            **_paginate([], limit, offset),
        }
    clauses: list[str] = []
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    if not include_superseded:
        clauses.append("is_superseded = FALSE")
    if extra_clauses:
        clauses.extend(extra_clauses)
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params: dict[str, object] = {"limit": limit, "offset": offset}
    if extra_params:
        params.update(extra_params)
    rows = await _fetch_rows(
        connection,
        f"SELECT {columns} FROM avalanche.{table_name} {where_sql} "
        f"ORDER BY {order_col} LIMIT :limit OFFSET :offset",
        params,
    )
    return {
        "database_status": "CONNECTED_POPULATED",
        "persisted_record_count": cnt,
        "synthetic_excluded": not include_synthetic,
        "superseded_excluded": not include_superseded,
        "method_version": AV8_METHOD_VERSION,
        "immutable_statuses": IMMUTABLE_AV8_STATUS,
        "total_count": len(rows),
        "limit": limit,
        "offset": offset,
        "next_offset": (offset + limit) if (offset + limit) < cnt else None,
        "items": rows,
    }


@router.get("/verification/overview")
async def get_avalanche_verification_overview(connection: Database) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_model_readiness_matrix")
    return {
        "database_status": "CONNECTED_POPULATED" if cnt > 0 else "CONNECTED_EMPTY",
        "persisted_record_count": cnt,
        "method_version": AV8_METHOD_VERSION,
        "immutable_statuses": IMMUTABLE_AV8_STATUS,
        "literature_reference_count": len(AV8_LITERATURE_REGISTRY),
        "model_readiness_matrix": build_model_readiness_matrix_12_dimensions(),
    }


@router.get("/verification/protocols")
async def get_avalanche_verification_protocols(
    connection: Database,
    product_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec = ["product_id = :pid"] if product_id else None
    ep: dict[str, object] | None = {"pid": product_id} if product_id else None
    return await _query_av8_table(
        connection,
        "avalanche_verification_definitions",
        "protocol_id, product_id, verification_target, required_label_type, "
        "applicable_metrics_json, software_test_equals_scientific_validation, method_version",
        "protocol_id",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
        extra_clauses=ec,
        extra_params=ep,
    )


@router.get("/verification/datasets")
async def get_avalanche_verification_datasets(
    connection: Database,
    product_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec = ["product_id = :pid"] if product_id else None
    ep: dict[str, object] | None = {"pid": product_id} if product_id else None
    return await _query_av8_table(
        connection,
        "avalanche_validation_datasets",
        "dataset_id, product_id, source_manifest_sha256, strict_as_of_status, "
        "independent_sample_count, verified_negative_count, adequacy_status, "
        "metadata_json, analysis_run_id, method_version",
        "dataset_id",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
        extra_clauses=ec,
        extra_params=ep,
    )


@router.get("/verification/label-readiness")
async def get_avalanche_verification_label_readiness(
    connection: Database,
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    res = await _query_av8_table(
        connection,
        "avalanche_eligible_event_labels",
        "label_audit_id, canonical_event_id, event_year, province_code, geometry_type, "
        "event_time_precision, assigned_label_types_json, spatial_validation_eligible, "
        "temporal_validation_eligible, meteorological_matching_eligible, "
        "runout_validation_eligible, impact_validation_eligible, analysis_run_id, method_version",
        "label_audit_id",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
    )
    neg_cnt = await _count_avalanche_table(connection, "avalanche_negative_label_evidence")
    res["verified_negative_label_status"] = (
        "INSUFFICIENT_VERIFIED_NEGATIVE_LABELS" if neg_cnt < 30 else "VERIFIED_NEGATIVE_LABELS_PRESENT"
    )
    res["verified_negative_record_count"] = neg_cnt
    return res


@router.get("/verification/spatial-validation")
async def get_avalanche_verification_spatial_validation(
    connection: Database,
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    return await _query_av8_table(
        connection,
        "avalanche_spatial_splits",
        "spatial_split_id, dataset_id, group_key, split_status, group_count, "
        "folds_json, spatial_leakage_detected, analysis_run_id, method_version",
        "spatial_split_id",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
    )


@router.get("/verification/temporal-validation")
async def get_avalanche_verification_temporal_validation(
    connection: Database,
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    return await _query_av8_table(
        connection,
        "avalanche_temporal_splits",
        "temporal_split_id, dataset_id, split_status, embargo_days, train_seasons_json, "
        "val_seasons_json, test_seasons_json, event_group_leakage_detected, "
        "rolling_window_overlap_detected, analysis_run_id, method_version",
        "temporal_split_id",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
    )


@router.get("/verification/baselines")
async def get_avalanche_verification_baselines(connection: Database) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_baseline_methods")
    return {
        "database_status": "CONNECTED_POPULATED" if cnt > 0 else "CONNECTED_EMPTY",
        "persisted_record_count": cnt,
        "method_version": AV8_METHOD_VERSION,
        "immutable_statuses": IMMUTABLE_AV8_STATUS,
        "baselines": list(AV8_BASELINE_REGISTRY),
    }


@router.get("/verification/deterministic-metrics")
async def get_avalanche_verification_deterministic_metrics(
    connection: Database,
    product_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec = ["metric_family = 'DETERMINISTIC'"]
    ep: dict[str, object] = {}
    if product_id:
        ec.append("product_id = :pid")
        ep["pid"] = product_id
    return await _query_av8_table(
        connection,
        "avalanche_verification_results",
        "result_id, product_id, metric_family, verification_status, sample_count, "
        "metrics_json, strict_as_of_eligible, analysis_run_id, method_version",
        "result_id",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
        extra_clauses=ec,
        extra_params=ep,
    )


@router.get("/verification/categorical-metrics")
async def get_avalanche_verification_categorical_metrics(
    connection: Database,
    product_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec = ["metric_family = 'CATEGORICAL'"]
    ep: dict[str, object] = {}
    if product_id:
        ec.append("product_id = :pid")
        ep["pid"] = product_id
    return await _query_av8_table(
        connection,
        "avalanche_verification_results",
        "result_id, product_id, metric_family, verification_status, sample_count, "
        "metrics_json, strict_as_of_eligible, analysis_run_id, method_version",
        "result_id",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
        extra_clauses=ec,
        extra_params=ep,
    )


@router.get("/verification/probabilistic-metrics")
async def get_avalanche_verification_probabilistic_metrics(
    connection: Database,
    product_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec = ["metric_family = 'PROBABILISTIC'"]
    ep: dict[str, object] = {}
    if product_id:
        ec.append("product_id = :pid")
        ep["pid"] = product_id
    res = await _query_av8_table(
        connection,
        "avalanche_verification_results",
        "result_id, product_id, metric_family, verification_status, sample_count, "
        "metrics_json, strict_as_of_eligible, analysis_run_id, method_version",
        "result_id",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
        extra_clauses=ec,
        extra_params=ep,
    )
    if res["persisted_record_count"] == 0:
        res["verification_status"] = "PROBABILISTIC_VERIFICATION_NOT_AVAILABLE"
    return res


@router.get("/verification/runout-verification")
async def get_avalanche_verification_runout(
    connection: Database,
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec = ["metric_family = 'RUNOUT'"]
    res = await _query_av8_table(
        connection,
        "avalanche_verification_results",
        "result_id, product_id, metric_family, verification_status, sample_count, "
        "metrics_json, strict_as_of_eligible, analysis_run_id, method_version",
        "result_id",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
        extra_clauses=ec,
    )
    res["preserved_runout_limitations"] = [
        "NOT_VALIDATED_NO_OBSERVED_FOOTPRINTS",
        "DYNAMIC_SOLVER_NOT_RUN",
        "FOREIGN_REFERENCE_NOT_CALIBRATED_FOR_TURKIYE",
    ]
    return res


@router.get("/verification/uncertainty")
async def get_avalanche_verification_uncertainty(
    connection: Database,
    product_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    include_superseded: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    ec = ["product_id = :pid"] if product_id else None
    ep: dict[str, object] | None = {"pid": product_id} if product_id else None
    return await _query_av8_table(
        connection,
        "avalanche_verification_uncertainty",
        "uncertainty_id, product_id, bootstrap_scheme, adequacy_status, independent_group_count, "
        "point_estimate, ci_95_lower, ci_95_upper, pixel_count_inflation_prohibited, "
        "analysis_run_id, method_version",
        "uncertainty_id",
        include_synthetic=include_synthetic,
        include_superseded=include_superseded,
        limit=limit,
        offset=offset,
        extra_clauses=ec,
        extra_params=ep,
    )


@router.get("/verification/calibration-readiness")
async def get_avalanche_verification_calibration_readiness(connection: Database) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_calibration_readiness")
    return {
        "database_status": "CONNECTED_POPULATED" if cnt > 0 else "CONNECTED_EMPTY",
        "persisted_record_count": cnt,
        "overall_calibration_status": "NOT_CALIBRATED",
        "method_version": AV8_METHOD_VERSION,
        "immutable_statuses": IMMUTABLE_AV8_STATUS,
        "methods": list(AV8_CALIBRATION_READINESS_REGISTRY),
    }


@router.get("/verification/prospective-capture-readiness")
async def get_avalanche_verification_prospective_capture(connection: Database) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_prospective_capture_contracts")
    return {
        "database_status": "CONNECTED_POPULATED" if cnt > 0 else "CONNECTED_EMPTY",
        "persisted_record_count": cnt,
        "live_downloader_active": False,
        "live_forecast_service_active": False,
        "method_version": AV8_METHOD_VERSION,
        "immutable_statuses": IMMUTABLE_AV8_STATUS,
        "streams": list(AV8_PROSPECTIVE_CAPTURE_PLAN),
    }


@router.get("/verification/data-quality")
async def get_avalanche_verification_data_quality(connection: Database) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_validation_datasets")
    return {
        "database_status": "CONNECTED_POPULATED" if cnt > 0 else "CONNECTED_EMPTY",
        "persisted_record_count": cnt,
        "method_version": AV8_METHOD_VERSION,
        "immutable_statuses": IMMUTABLE_AV8_STATUS,
        "software_test_equals_scientific_validation": False,
        "synthetic_metric_pass_equals_real_validation": False,
        "verified_negative_label_status": "INSUFFICIENT_VERIFIED_NEGATIVE_LABELS",
        "strict_as_of_reanalysis_status": "RETROSPECTIVE_RESEARCH_ONLY",
    }


@router.get("/verification/limitations")
async def get_avalanche_verification_limitations(connection: Database) -> dict[str, object]:
    cnt = await _count_avalanche_table(connection, "avalanche_verification_definitions")
    return {
        "database_status": "CONNECTED_POPULATED" if cnt > 0 else "CONNECTED_EMPTY",
        "method_version": AV8_METHOD_VERSION,
        "immutable_statuses": IMMUTABLE_AV8_STATUS,
        "limitations": [
            "MODEL_NOT_TRAINED / NOT_MODEL_READY / NOT_CALIBRATED: No ML training or operational avalanche forecasting is active.",
            "AV-2R contains 11 canonical historical events (0 observed release polygons, 0 observed runout footprints, 0 verified negative labels).",
            "No report != no event; missing label != negative label; unassessed terrain != safe terrain.",
            "ERA5 and ERA5-Land retrospective reanalysis are strictly RETROSPECTIVE_RESEARCH_ONLY (strict_as_of_eligible=false).",
            "AV-5R hourly meteorological support covers 6/26 linked ERA5-Land cells (379/643 PRAs) without high-altitude MGM stations or snowpack stratigraphy.",
            "European Alpine thresholds and Norwegian Bakkehoi et al. (1983) alpha-beta regression are NOT calibrated for Turkiye.",
        ],
    }
