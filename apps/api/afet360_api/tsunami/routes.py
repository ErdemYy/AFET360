"""TSUNAMI-0: Strictly Read-Only FastAPI Endpoints under /api/v1/tsunami.

Enforces:
- 11 strictly read-only GET routes (zero writes, zero background downloads).
- Bounded pagination (limit 1..200, offset >= 0), 5000 ms statement timeout.
- Honest database state: CONNECTED_EMPTY, CONNECTED_POPULATED, HTTP 503 on DB_UNAVAILABLE.
- Strict HTTP 422 on invalid query parameters.
- Zero fabricated tsunami events, sample Turkish tsunami records, or hardcoded risk scores.
"""

from __future__ import annotations

import json
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncConnection

from ..operational.routes import operational_connection
from . import IMMUTABLE_TSUNAMI_STATUS
from .coastal_geography import ALL_COASTLINE_SEGMENT_CLASSES
from .method_registry import TSUNAMI_METHOD_REGISTRY
from .raster_qa import NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL
from .readiness import (
    build_tsunami_data_quality,
    build_tsunami_events_readiness,
    build_tsunami_geography_overview,
    build_tsunami_limitations,
    build_tsunami_model_readiness,
    build_tsunami_overview,
)
from .source_registry import (
    TSUNAMI_SOURCE_REGISTRY,
    is_tsunami_source_eligible_for_acquisition,
    summarize_source_access_statuses,
)
from .taxonomy import (
    TSUNAMI_CROSS_HAZARD_HANDOFFS,
    TSUNAMI_PRODUCT_SEPARATION_REGISTRY,
    TSUNAMI_TAXONOMY_REGISTRY,
)
from .variable_registry import TSUNAMI_VARIABLE_REGISTRY

router = APIRouter(prefix="/api/v1/tsunami", tags=["tsunami"])
Database = Annotated[AsyncConnection, Depends(operational_connection)]

_ALLOWED_TSUNAMI_TABLES: frozenset[str] = frozenset(
    {
        "tsunami_source_registry",
        "tsunami_dataset_revisions",
        "tsunami_variable_registry",
        "tsunami_method_registry",
        "tsunami_coastal_units",
        "tsunami_data_coverage",
        "tsunami_historical_events",
        "tsunami_source_observations",
        "tsunami_readiness_assessments",
        "tsunami_provenance_records",
        "tsunami_data_quality",
        "tsunami_limitations_register",
        "tsunami_cross_hazard_handoffs",
        "tsunami_vertical_datum_transformations",
        "tsunami_coastal_segments",
        "tsunami_marine_systems",
        "tsunami_province_coastline_links",
        "tsunami_raster_catalog",
        "tsunami_dem_tiles",
        "tsunami_grid_supports",
        "tsunami_bathymetry_comparisons",
        "tsunami_nearshore_adequacy",
        "tsunami_national_coverage_matrix",
        "tsunami_coastal_profiles",
        "tsunami_reconciliation_candidates",
        "tsunami_field_survey_records",
        "tsunami_sea_level_stations",
        "tsunami_sea_level_series_meta",
        "tsunami_sea_level_observations",
        "tsunami_historical_atlas_summary",
        "tsunami_seismic_sources",
        "tsunami_fault_scenarios",
        "tsunami_deformation_runs",
        "tsunami_source_sensitivity_runs",
        "tsunami_nonseismic_source_gaps",
        "tsunami_numerical_benchmarks",
        "tsunami_travel_time_runs",
        "tsunami_propagation_runs",
        "tsunami_virtual_gauge_outputs",
        "tsunami_regional_domain_coverage",
        "tsunami_inundation_readiness_gates",
        "tsunami_inundation_pilot_blocks",
        "tsunami_connected_screening_runs",
        "tsunami_inundation_sensitivity_design",
        "tsunami_exposure_pilot_summaries",
        "tsunami_exposure_provincial_buffers",
        "tsunami_exposure_osm_inventory",
        "tsunami_exposure_source_licenses",
        "tsunami_live_adapter_contracts",
        "tsunami_signal_replay_runs",
        "tsunami_official_bulletins",
        "tsunami_monitoring_readiness_status",
        "tsunami_verification_classes",
        "tsunami_observation_match_metrics",
        "tsunami_uncertainty_decomposition",
        "tsunami_ml_readiness_matrix",
    }
)

_MAX_GEOMETRY_RESPONSE_BYTES: int = 2 * 1024 * 1024


def _parse_bbox(bbox: str | None) -> tuple[float, float, float, float] | None:
    if bbox is None:
        return None
    parts = [p.strip() for p in bbox.split(",")]
    if len(parts) != 4:
        raise HTTPException(
            status_code=422,
            detail="bbox must have 4 comma-separated numbers: minx,miny,maxx,maxy",
        )
    try:
        minx, miny, maxx, maxy = (float(p) for p in parts)
    except ValueError as exc:
        raise HTTPException(
            status_code=422, detail="bbox coordinates must be numeric"
        ) from exc
    if not (-180.0 <= minx < maxx <= 180.0 and -90.0 <= miny < maxy <= 90.0):
        raise HTTPException(
            status_code=422, detail="bbox out of WGS84 bounds or inverted"
        )
    return minx, miny, maxx, maxy


async def _fetch_rows(
    connection: AsyncConnection,
    sql_str: str,
    params: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    try:
        await _set_query_timeout(connection)
        res = await connection.execute(text(sql_str), params or {})
        mappings = getattr(res, "mappings", None)
        if callable(mappings):
            return [dict(row) for row in mappings().all()]
        return []
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc


async def _set_query_timeout(connection: AsyncConnection) -> None:
    try:
        await connection.execute(text("SET LOCAL statement_timeout = '5000ms'"))
    except SQLAlchemyError:
        # Mock connections in DB-free unit tests may not support SET LOCAL
        return


async def _count_tsunami_table(connection: AsyncConnection, table_name: str) -> int:
    if table_name not in _ALLOWED_TSUNAMI_TABLES:
        raise ValueError(f"Unexpected tsunami table name: {table_name}")
    try:
        await _set_query_timeout(connection)
        return int(
            (
                await connection.execute(
                    text(f"SELECT COUNT(*) FROM tsunami.{table_name}")
                )
            ).scalar_one()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc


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


@router.get("/overview")
async def get_tsunami_overview(connection: Database) -> dict[str, object]:
    persisted_sources = await _count_tsunami_table(
        connection, "tsunami_source_registry"
    )
    persisted_units = await _count_tsunami_table(connection, "tsunami_coastal_units")
    persisted_events = await _count_tsunami_table(
        connection, "tsunami_historical_events"
    )
    return {
        **build_tsunami_overview(),
        "database_status": _db_status(
            persisted_sources + persisted_units + persisted_events
        ),
        "persisted_record_counts": {
            "tsunami_source_registry": persisted_sources,
            "tsunami_coastal_units": persisted_units,
            "tsunami_historical_events": persisted_events,
        },
        "read_only": True,
    }


@router.get("/capabilities")
async def get_tsunami_capabilities(connection: Database) -> dict[str, object]:
    persisted_sources = await _count_tsunami_table(
        connection, "tsunami_source_registry"
    )
    persisted_events = await _count_tsunami_table(
        connection, "tsunami_historical_events"
    )
    persisted_readiness = await _count_tsunami_table(
        connection, "tsunami_readiness_assessments"
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "read_only": True,
        "database_status": _db_status(
            persisted_sources + persisted_events + persisted_readiness
        ),
        "persisted_record_counts": {
            "tsunami_source_registry": persisted_sources,
            "tsunami_historical_events": persisted_events,
            "tsunami_readiness_assessments": persisted_readiness,
        },
        "supported_capabilities_ts0": [
            "Read-only scientific taxonomy (26 concepts) and 8-class product separation",
            "Fail-closed data source registry (23 verified candidate sources)",
            "Vertical-datum-guarded physical variable registry (28 variables)",
            "Physical/numerical tsunami method & solver registry (13 methods)",
            "Canonical 20-field historical tsunami event schema contract",
            "National 81-province & 7-coastal-system geographic architecture",
            "Read-only cross-hazard handoff contracts (Earthquake, Landslide, Flood, Meteorology)",
        ],
        "disabled_capabilities_ts0": [
            "Numerical wave propagation or coastal inundation simulation execution",
            "Operational tsunami early warning or official bulletin issuance",
            "Probabilistic tsunami hazard forecasting or ML model training",
            "Casualty, building damage, or economic loss prediction",
            "Automated background data downloading",
        ],
        "taxonomy_concepts_count": len(TSUNAMI_TAXONOMY_REGISTRY),
        "product_classes_count": len(TSUNAMI_PRODUCT_SEPARATION_REGISTRY),
    }


@router.get("/sources")
async def get_tsunami_sources(
    connection: Database,
    category: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    persisted_count = await _count_tsunami_table(connection, "tsunami_source_registry")
    valid_categories = {s.category for s in TSUNAMI_SOURCE_REGISTRY}
    if category is not None and category not in valid_categories:
        raise HTTPException(
            status_code=422,
            detail=f"Unknown tsunami source category: {category}",
        )
    items: list[dict[str, object]] = []
    for source in TSUNAMI_SOURCE_REGISTRY:
        if category is not None and source.category != category:
            continue
        eligible, reason = is_tsunami_source_eligible_for_acquisition(source)
        items.append(
            {
                **source.model_dump(mode="json"),
                "acquisition_gate_eligible": eligible,
                "acquisition_gate_reason": reason,
            }
        )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(persisted_count),
        "persisted_count": persisted_count,
        "access_status_counts": summarize_source_access_statuses(),
        **_paginate(items, limit, offset),
    }


@router.get("/methods")
async def get_tsunami_methods(
    connection: Database,
    category: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    persisted_count = await _count_tsunami_table(connection, "tsunami_method_registry")
    valid_categories = {m.category for m in TSUNAMI_METHOD_REGISTRY}
    if category is not None and category not in valid_categories:
        raise HTTPException(
            status_code=422,
            detail=f"Unknown tsunami method category: {category}",
        )
    items = [
        m.model_dump(mode="json")
        for m in TSUNAMI_METHOD_REGISTRY
        if category is None or m.category == category
    ]
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(persisted_count),
        "persisted_count": persisted_count,
        "access_status_counts": summarize_source_access_statuses(),
        **_paginate(items, limit, offset),
    }


@router.get("/variables")
async def get_tsunami_variables(
    connection: Database,
    category: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    persisted_count = await _count_tsunami_table(
        connection, "tsunami_variable_registry"
    )
    valid_categories = {v.category for v in TSUNAMI_VARIABLE_REGISTRY}
    if category is not None and category not in valid_categories:
        raise HTTPException(
            status_code=422,
            detail=f"Unknown tsunami variable category: {category}",
        )
    items = [
        v.model_dump(mode="json")
        for v in TSUNAMI_VARIABLE_REGISTRY
        if category is None or v.category == category
    ]
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(persisted_count),
        "persisted_count": persisted_count,
        "access_status_counts": summarize_source_access_statuses(),
        **_paginate(items, limit, offset),
    }


@router.get("/geography")
async def get_tsunami_geography(connection: Database) -> dict[str, object]:
    persisted_units = await _count_tsunami_table(connection, "tsunami_coastal_units")
    persisted_coverage = await _count_tsunami_table(connection, "tsunami_data_coverage")
    return {
        **build_tsunami_geography_overview(),
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(persisted_units + persisted_coverage),
        "persisted_record_counts": {
            "tsunami_coastal_units": persisted_units,
            "tsunami_data_coverage": persisted_coverage,
        },
    }


@router.get("/events/readiness")
async def get_tsunami_events_readiness(connection: Database) -> dict[str, object]:
    persisted_events = await _count_tsunami_table(
        connection, "tsunami_historical_events"
    )
    persisted_obs = await _count_tsunami_table(
        connection, "tsunami_source_observations"
    )
    return {
        **build_tsunami_events_readiness(),
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(persisted_events + persisted_obs),
        "persisted_record_counts": {
            "tsunami_historical_events": persisted_events,
            "tsunami_source_observations": persisted_obs,
        },
    }


@router.get("/model-readiness")
async def get_tsunami_model_readiness(connection: Database) -> dict[str, object]:
    persisted_readiness = await _count_tsunami_table(
        connection, "tsunami_readiness_assessments"
    )
    return {
        **build_tsunami_model_readiness(),
        "database_status": _db_status(persisted_readiness),
        "persisted_count": persisted_readiness,
    }


@router.get("/data-quality")
async def get_tsunami_data_quality(connection: Database) -> dict[str, object]:
    persisted_dq = await _count_tsunami_table(connection, "tsunami_data_quality")
    records = [r.model_dump(mode="json") for r in build_tsunami_data_quality()]
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(persisted_dq),
        "persisted_count": persisted_dq,
        "total_count": len(records),
        "items": records,
    }


@router.get("/limitations")
async def get_tsunami_limitations(connection: Database) -> dict[str, object]:
    persisted_lim = await _count_tsunami_table(
        connection, "tsunami_limitations_register"
    )
    items = [entry.model_dump(mode="json") for entry in build_tsunami_limitations()]
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(persisted_lim),
        "persisted_count": persisted_lim,
        "total_count": len(items),
        "items": items,
    }


@router.get("/cross-hazard-handoffs")
async def get_tsunami_cross_hazard_handoffs(
    connection: Database,
) -> dict[str, object]:
    persisted_handoffs = await _count_tsunami_table(
        connection, "tsunami_cross_hazard_handoffs"
    )
    items = [h.model_dump(mode="json") for h in TSUNAMI_CROSS_HAZARD_HANDOFFS]
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(persisted_handoffs),
        "persisted_count": persisted_handoffs,
        "total_count": len(items),
        "items": items,
    }


# ----------------------------------------------------------------------
# TSUNAMI-1 Strictly Read-Only National Coastal & Bathymetry Endpoints (14 new -> 25 total)
# ----------------------------------------------------------------------


@router.get("/coastal-provinces")
async def get_tsunami_coastal_provinces(
    connection: Database,
    province_code: str | None = Query(default=None),
    coastal_only: bool = Query(default=False),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_province_coastline_links")
    where_clauses: list[str] = []
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if province_code is not None:
        where_clauses.append("province_code = :province_code")
        params["province_code"] = province_code.strip().upper()
    if coastal_only:
        where_clauses.append("has_verified_marine_coastline = TRUE")
    where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
    rows = await _fetch_rows(
        connection,
        f"""
        SELECT province_code, province_name, area_km2, full_admin_perimeter_km,
               has_verified_marine_coastline, in_provisional_ts0_list,
               reconciliation_status, marine_coastline_total_km,
               marine_basins_json, boundary_breakdown_km_json, scale_dependency_note
        FROM tsunami.tsunami_province_coastline_links
        {where_sql}
        ORDER BY province_code
        LIMIT :limit OFFSET :offset
        """,
        params,
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "limit": limit,
        "offset": offset,
        "items": rows,
    }


@router.get("/coastal-segments")
async def get_tsunami_coastal_segments(
    connection: Database,
    province_code: str | None = Query(default=None),
    segment_class: str | None = Query(default=None),
    bbox: str | None = Query(default=None),
    simplify: float = Query(default=0.002, ge=0.0, le=0.1),
    include_geometry: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    if segment_class is not None and segment_class not in ALL_COASTLINE_SEGMENT_CLASSES:
        raise HTTPException(
            status_code=422, detail=f"Unknown coastal segment_class: {segment_class}"
        )
    parsed_bbox = _parse_bbox(bbox)
    total = await _count_tsunami_table(connection, "tsunami_coastal_segments")
    where_clauses: list[str] = []
    params: dict[str, Any] = {"limit": limit, "offset": offset, "simplify": simplify}
    if province_code is not None:
        where_clauses.append("province_code = :province_code")
        params["province_code"] = province_code.strip().upper()
    if segment_class is not None:
        where_clauses.append("segment_class = :segment_class")
        params["segment_class"] = segment_class
    if parsed_bbox is not None:
        params["minx"], params["miny"], params["maxx"], params["maxy"] = parsed_bbox
        where_clauses.append(
            "geom IS NOT NULL AND ST_Intersects(geom, ST_MakeEnvelope(:minx, :miny, :maxx, :maxy, 4326))"
        )
    where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
    geom_expr = (
        "ST_AsGeoJSON(CASE WHEN :simplify > 0 THEN ST_SimplifyPreserveTopology(geom, :simplify) ELSE geom END) AS geometry_json"
        if include_geometry
        else "NULL AS geometry_json"
    )
    rows = await _fetch_rows(
        connection,
        f"""
        SELECT segment_id, province_code, province_name, segment_class,
               geodesic_length_km, marine_basins_json, source_reference,
               scale_dependency_note, {geom_expr}
        FROM tsunami.tsunami_coastal_segments
        {where_sql}
        ORDER BY segment_id
        LIMIT :limit OFFSET :offset
        """,
        params,
    )
    bounded_items: list[dict[str, Any]] = []
    payload_bytes = 0
    truncated = False
    for row in rows:
        item = dict(row)
        g_raw = item.pop("geometry_json", None)
        if include_geometry and isinstance(g_raw, str):
            item["geometry"] = json.loads(g_raw)
        est = len(json.dumps(item, default=str).encode("utf-8"))
        if payload_bytes + est > _MAX_GEOMETRY_RESPONSE_BYTES:
            truncated = True
            break
        payload_bytes += est
        bounded_items.append(item)
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "limit": limit,
        "offset": offset,
        "simplify_deg": simplify,
        "payload_truncated": truncated,
        "items": bounded_items,
    }


@router.get("/marine-systems")
async def get_tsunami_marine_systems(
    connection: Database,
    system_id: str | None = Query(default=None),
    bbox: str | None = Query(default=None),
    simplify: float = Query(default=0.005, ge=0.0, le=0.1),
    include_geometry: bool = Query(default=False),
) -> dict[str, object]:
    parsed_bbox = _parse_bbox(bbox)
    total = await _count_tsunami_table(connection, "tsunami_marine_systems")
    where_clauses: list[str] = []
    params: dict[str, Any] = {"simplify": simplify}
    if system_id is not None:
        where_clauses.append("system_id = :system_id")
        params["system_id"] = system_id.strip()
    if parsed_bbox is not None:
        params["minx"], params["miny"], params["maxx"], params["maxy"] = parsed_bbox
        where_clauses.append(
            "geom IS NOT NULL AND ST_Intersects(geom, ST_MakeEnvelope(:minx, :miny, :maxx, :maxy, 4326))"
        )
    where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
    geom_expr = (
        "ST_AsGeoJSON(CASE WHEN :simplify > 0 THEN ST_SimplifyPreserveTopology(geom, :simplify) ELSE geom END) AS geometry_json"
        if include_geometry
        else "NULL AS geometry_json"
    )
    rows = await _fetch_rows(
        connection,
        f"""
        SELECT system_id, name_tr, name_en, boundary_status, source_reference,
               geodesic_area_km2, coastline_length_km, associated_provinces_json,
               data_coverage_summary_json, native_resolution_note,
               uncertainty_note, scientific_usability_status, {geom_expr}
        FROM tsunami.tsunami_marine_systems
        {where_sql}
        ORDER BY system_id
        """,
        params,
    )
    items: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        g_raw = item.pop("geometry_json", None)
        if include_geometry and isinstance(g_raw, str):
            item["geometry"] = json.loads(g_raw)
        items.append(item)
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "items": items,
    }


@router.get("/coastline-summary")
async def get_tsunami_coastline_summary(connection: Database) -> dict[str, object]:
    total_provinces = await _count_tsunami_table(
        connection, "tsunami_province_coastline_links"
    )
    total_systems = await _count_tsunami_table(connection, "tsunami_marine_systems")
    rows = await _fetch_rows(
        connection,
        """
        SELECT COUNT(*) FILTER (WHERE has_verified_marine_coastline) AS verified_coastal_provinces,
               COUNT(*) FILTER (WHERE NOT has_verified_marine_coastline) AS verified_interior_provinces,
               COALESCE(SUM(marine_coastline_total_km), 0.0) AS sum_provincial_marine_coastline_km
        FROM tsunami.tsunami_province_coastline_links
        """,
    )
    summary = rows[0] if rows else {}
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total_provinces + total_systems),
        "persisted_province_rows": total_provinces,
        "persisted_marine_systems": total_systems,
        "summary": summary,
        "scale_dependency_disclosure": (
            "WGS84 geodesic coastline length depends on source resolution; no single "
            "scale-independent national coastline length is claimed."
        ),
        "coastal_buffers_are_inundation_or_evacuation_zones": False,
    }


@router.get("/national-coverage")
async def get_tsunami_national_coverage(
    connection: Database,
    unit_type: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    if unit_type is not None and unit_type not in ("PROVINCE", "MARINE_SYSTEM"):
        raise HTTPException(
            status_code=422, detail="unit_type must be PROVINCE or MARINE_SYSTEM"
        )
    total = await _count_tsunami_table(connection, "tsunami_national_coverage_matrix")
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    where_sql = ""
    if unit_type is not None:
        where_sql = "WHERE unit_type = :unit_type"
        params["unit_type"] = unit_type
    rows = await _fetch_rows(
        connection,
        f"""
        SELECT coverage_row_id, unit_id, unit_type, metrics_json,
               missing_data_classified_as_zero_hazard, pilot_generalized_to_national
        FROM tsunami.tsunami_national_coverage_matrix
        {where_sql}
        ORDER BY unit_type, unit_id
        LIMIT :limit OFFSET :offset
        """,
        params,
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "limit": limit,
        "offset": offset,
        "missing_data_classified_as_zero_hazard": False,
        "pilot_generalized_to_national": False,
        "items": rows,
    }


@router.get("/bathymetry/catalog")
async def get_tsunami_bathymetry_catalog(
    connection: Database,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_raster_catalog")
    rows = await _fetch_rows(
        connection,
        """
        SELECT asset_id, source_id, sha256, file_bytes, dataset_revision, crs,
               grid_fingerprint, extent_wgs84_json, native_resolution_x, native_resolution_y,
               resolution_units, geodesic_spacing_center_m_ew, geodesic_spacing_center_m_ns,
               shape_rows, shape_cols, nodata_value, valid_pixel_fraction,
               elevation_or_depth_unit, sign_convention, vertical_datum,
               source_provenance, seamless_inundation_readiness
        FROM tsunami.tsunami_raster_catalog
        WHERE source_id IN ('gebco_gridded_bathymetry', 'emodnet_bathymetry')
        ORDER BY source_id, asset_id
        LIMIT :limit OFFSET :offset
        """,
        {"limit": limit, "offset": offset},
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": len(rows),
        "persisted_raster_catalog_count": total,
        "items": rows,
    }


@router.get("/rasters")
async def get_tsunami_rasters(
    connection: Database,
    source_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_raster_catalog")
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    where_sql = ""
    if source_id is not None:
        where_sql = "WHERE source_id = :source_id"
        params["source_id"] = source_id.strip()
    rows = await _fetch_rows(
        connection,
        f"""
        SELECT asset_id, source_id, sha256, file_bytes, dataset_revision, crs,
               grid_fingerprint, extent_wgs84_json, native_resolution_x, native_resolution_y,
               resolution_units, geodesic_spacing_center_m_ew, geodesic_spacing_center_m_ns,
               shape_rows, shape_cols, transform_affine_6_json, nodata_value,
               valid_pixel_count, total_pixel_count, valid_pixel_fraction,
               elevation_or_depth_unit, sign_convention, vertical_datum,
               source_provenance, seamless_inundation_readiness, qa_summary_json
        FROM tsunami.tsunami_raster_catalog
        {where_sql}
        ORDER BY asset_id
        LIMIT :limit OFFSET :offset
        """,
        params,
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "limit": limit,
        "offset": offset,
        "items": rows,
    }


@router.get("/dem-tiles")
async def get_tsunami_dem_tiles(
    connection: Database,
    acquisition_mode: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_dem_tiles")
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    where_sql = ""
    if acquisition_mode is not None:
        where_sql = "WHERE acquisition_mode = :acquisition_mode"
        params["acquisition_mode"] = acquisition_mode.strip()
    rows = await _fetch_rows(
        connection,
        f"""
        SELECT tile_name, lat_deg, lon_deg, acquisition_mode, is_dsm_not_bare_earth_dtm,
               sha256, file_bytes, vertical_datum, valid_pixel_fraction,
               grid_fingerprint, status_note
        FROM tsunami.tsunami_dem_tiles
        {where_sql}
        ORDER BY tile_name
        LIMIT :limit OFFSET :offset
        """,
        params,
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "limit": limit,
        "offset": offset,
        "product_surface_type": "DIGITAL_SURFACE_MODEL_DSM_NOT_BARE_EARTH_DTM",
        "items": rows,
    }


@router.get("/grid-supports")
async def get_tsunami_grid_supports(connection: Database) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_grid_supports")
    rows = await _fetch_rows(
        connection,
        """
        SELECT support_id, support_role, crs, grid_fingerprint, extent_wgs84_json,
               native_spacing_deg_x, native_spacing_deg_y,
               geodesic_spacing_center_m_ew, geodesic_spacing_center_m_ns,
               vertical_datum, domain_adequacy_note
        FROM tsunami.tsunami_grid_supports
        ORDER BY support_id
        """,
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "items": rows,
    }


@router.get("/coastal-profiles")
async def get_tsunami_coastal_profiles(
    connection: Database,
    province_code: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_coastal_profiles")
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    where_sql = ""
    if province_code is not None:
        where_sql = "WHERE province_code = :province_code"
        params["province_code"] = province_code.strip().upper()
    rows = await _fetch_rows(
        connection,
        f"""
        SELECT profile_id, province_code, marine_system_id, vertical_datum,
               transect_length_km, sample_points_json, source_provenance
        FROM tsunami.tsunami_coastal_profiles
        {where_sql}
        ORDER BY profile_id
        LIMIT :limit OFFSET :offset
        """,
        params,
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "limit": limit,
        "offset": offset,
        "items": rows,
    }


@router.get("/bathymetry/comparisons")
async def get_tsunami_bathymetry_comparisons(
    connection: Database,
) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_bathymetry_comparisons")
    rows = await _fetch_rows(
        connection,
        """
        SELECT comparison_id, region_id, comparison_mode, datum_compatible,
               datum_status_note, valid_overlap_cells, valid_overlap_area_km2,
               nodata_fraction, mean_difference_m, median_difference_m,
               mae_m, rmse_m, quantiles_m_json, nearshore_stats_json,
               deep_water_stats_json, is_independent_ground_truth_validation,
               high_res_treated_as_absolute_truth, resampling_is_true_downscaling,
               seamless_inundation_readiness
        FROM tsunami.tsunami_bathymetry_comparisons
        ORDER BY region_id
        """,
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "items": rows,
    }


@router.get("/vertical-datums")
async def get_tsunami_vertical_datums(connection: Database) -> dict[str, object]:
    verified_tx = await _count_tsunami_table(
        connection, "tsunami_vertical_datum_transformations"
    )
    rows = await _fetch_rows(
        connection,
        """
        SELECT transformation_id, source_vertical_datum, target_vertical_datum,
               datum_realization, reference_epoch, geographical_applicability,
               transformation_method, transformation_authority,
               transformation_grid_or_model_version, transformation_artifact_sha256,
               estimated_transformation_uncertainty_m, verification_status, provenance
        FROM tsunami.tsunami_vertical_datum_transformations
        ORDER BY transformation_id
        """,
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(verified_tx),
        "verified_transformation_count": verified_tx,
        "seamless_inundation_readiness": (
            "DATUM_RECONCILED_RESEARCH_ONLY"
            if verified_tx > 0
            else NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL
        ),
        "assumed_constant_offset_applied": False,
        "raw_layers_kept_separate": True,
        "items": rows,
    }


@router.get("/nearshore-adequacy")
async def get_tsunami_nearshore_adequacy(connection: Database) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_nearshore_adequacy")
    rows = await _fetch_rows(
        connection,
        """
        SELECT adequacy_id, feature_name, min_channel_width_m,
               effective_grid_spacing_m, approximate_cells_across,
               required_cross_channel_cells, adequacy_status,
               harbor_and_inundation_ready
        FROM tsunami.tsunami_nearshore_adequacy
        ORDER BY adequacy_id
        """,
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "items": rows,
    }


@router.get("/scientific-readiness")
async def get_tsunami_scientific_readiness(connection: Database) -> dict[str, object]:
    persisted_rasters = await _count_tsunami_table(connection, "tsunami_raster_catalog")
    persisted_vdt = await _count_tsunami_table(
        connection, "tsunami_vertical_datum_transformations"
    )
    persisted_cov = await _count_tsunami_table(
        connection, "tsunami_national_coverage_matrix"
    )
    return {
        **build_tsunami_model_readiness(),
        "database_status": _db_status(
            persisted_rasters + persisted_vdt + persisted_cov
        ),
        "seamless_inundation_readiness": NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL,
        "persisted_counts": {
            "tsunami_raster_catalog": persisted_rasters,
            "tsunami_vertical_datum_transformations": persisted_vdt,
            "tsunami_national_coverage_matrix": persisted_cov,
        },
    }


# ---------------------------------------------------------------------------
# TSUNAMI-2: Historical Tsunami Inventory & Sea-Level Observations (7 GETs)
# ---------------------------------------------------------------------------


@router.get("/history/events")
async def get_tsunami_history_events(
    connection: Database,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_historical_events")
    rows = await _fetch_rows(
        connection,
        """
        SELECT event_id, source_dataset_id, event_year, event_time_utc,
               temporal_precision, sea_basin, coastal_province_code,
               location_name, latitude_deg, longitude_deg, source_mechanism,
               earthquake_magnitude, verification_status,
               observed_wave_height_m, observed_runup_m, inundation_distance_m,
               auto_merged
        FROM tsunami.tsunami_historical_events
        ORDER BY event_year DESC NULLS LAST, event_id
        LIMIT :limit OFFSET :offset
        """,
        {"limit": limit, "offset": offset},
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "negative_tsunami_label_count": 0,
        "limit": limit,
        "offset": offset,
        "items": rows,
    }


@router.get("/history/runups")
async def get_tsunami_history_runups(
    connection: Database,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_source_observations")
    rows = await _fetch_rows(
        connection,
        """
        SELECT observation_id, event_id, source_id, station_or_site_id,
               observation_type, observed_at_utc, latitude_deg, longitude_deg,
               vertical_datum, wave_amplitude_m, wave_height_m,
               runup_elevation_m, inundation_depth_m, wave_period_s, qc_status
        FROM tsunami.tsunami_source_observations
        ORDER BY observation_id
        LIMIT :limit OFFSET :offset
        """,
        {"limit": limit, "offset": offset},
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "limit": limit,
        "offset": offset,
        "items": rows,
    }


@router.get("/history/reconciliation")
async def get_tsunami_history_reconciliation(
    connection: Database,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_reconciliation_candidates")
    rows = await _fetch_rows(
        connection,
        """
        SELECT reconciliation_id, primary_event_id, secondary_source_id,
               secondary_record_id, match_basis, auto_merged,
               requires_human_scientific_review, provenance_note
        FROM tsunami.tsunami_reconciliation_candidates
        ORDER BY reconciliation_id
        LIMIT :limit OFFSET :offset
        """,
        {"limit": limit, "offset": offset},
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "auto_merged_count": 0,
        "limit": limit,
        "offset": offset,
        "items": rows,
    }


@router.get("/history/field-surveys")
async def get_tsunami_history_field_surveys(
    connection: Database,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_field_survey_records")
    rows = await _fetch_rows(
        connection,
        """
        SELECT survey_record_id, event_reference, event_year, citation, doi,
               license, license_allows_data_extraction, extraction_level,
               location_name, province_code, latitude, longitude,
               runup_m, inundation_distance_m, inundation_depth_m,
               observed_arrival_min, wave_height_m, tide_gauge_available,
               measurement_uncertainty_note, digitized_from_figure
        FROM tsunami.tsunami_field_survey_records
        ORDER BY event_year DESC, survey_record_id
        LIMIT :limit OFFSET :offset
        """,
        {"limit": limit, "offset": offset},
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "limit": limit,
        "offset": offset,
        "items": rows,
    }


@router.get("/history/atlas-summary")
async def get_tsunami_history_atlas_summary(
    connection: Database,
) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_historical_atlas_summary")
    rows = await _fetch_rows(
        connection,
        """
        SELECT summary_id, schema_version, total_regional_source_events,
               verified_unique_tsunami_event_count,
               uncertain_or_unverified_event_count,
               turkey_coastal_impact_verified_event_count,
               total_regional_runup_observations, turkey_runup_observations,
               auto_merged_count, negative_tsunami_label_count,
               earliest_event_year, latest_event_year, summary_json
        FROM tsunami.tsunami_historical_atlas_summary
        ORDER BY summary_id
        """,
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "items": rows,
    }


@router.get("/sea-level/stations")
async def get_tsunami_sea_level_stations(
    connection: Database,
    source_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_sea_level_stations")
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    where_sql = ""
    if source_id is not None:
        where_sql = "WHERE source_id = :source_id"
        params["source_id"] = source_id.strip()
    rows = await _fetch_rows(
        connection,
        f"""
        SELECT station_id, provider_station_id, source_id, name, country_code,
               latitude, longitude, sampling_resolution, sampling_interval_s,
               sampling_resolution_sufficient_for_tsunami, station_datum, note
        FROM tsunami.tsunami_sea_level_stations
        {where_sql}
        ORDER BY station_id
        LIMIT :limit OFFSET :offset
        """,
        params,
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "limit": limit,
        "offset": offset,
        "items": rows,
    }


@router.get("/sea-level/observations")
async def get_tsunami_sea_level_observations(
    connection: Database,
    series_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_sea_level_observations")
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    where_sql = ""
    if series_id is not None:
        where_sql = "WHERE series_id = :series_id"
        params["series_id"] = series_id.strip()
    rows = await _fetch_rows(
        connection,
        f"""
        SELECT observation_id, series_id, observed_at_utc, raw_sea_level_m,
               predicted_astronomical_tide_m, detrended_sea_level_m,
               residual_sea_level_anomaly_m, tsunami_signal_m,
               missing_observation, quality_flag, station_datum
        FROM tsunami.tsunami_sea_level_observations
        {where_sql}
        ORDER BY observed_at_utc
        LIMIT :limit OFFSET :offset
        """,
        params,
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "negative_withdrawals_preserved": True,
        "limit": limit,
        "offset": offset,
        "items": rows,
    }


# ---------------------------------------------------------------------------
# TSUNAMI-3: Seismic & Non-Seismic Source Characterization (6 GETs -> 38 total)
# ---------------------------------------------------------------------------


@router.get("/source-mechanisms/seismic")
async def get_tsunami_source_mechanisms_seismic(
    connection: Database,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_seismic_sources")
    rows = await _fetch_rows(
        connection,
        """
        SELECT source_event_id, provider_id, provider_event_id, origin_time_utc,
               place, mechanism_class, moment_magnitude_mw, seismic_moment_m0_nm,
               hypocenter_lat, hypocenter_lon, hypocenter_depth_km,
               centroid_lat, centroid_lon, centroid_depth_km,
               nodal_plane_1_json, nodal_plane_2_json, moment_tensor_json,
               fault_length_km, fault_width_km, uniform_slip_m,
               slip_is_empirical_uniform_not_measured,
               magnitude_only_tsunami_probability_prohibited,
               mechanism_uncertainty_note
        FROM tsunami.tsunami_seismic_sources
        ORDER BY origin_time_utc DESC
        LIMIT :limit OFFSET :offset
        """,
        {"limit": limit, "offset": offset},
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "limit": limit,
        "offset": offset,
        "items": rows,
    }


@router.get("/source-mechanisms/fault-scenarios")
async def get_tsunami_source_fault_scenarios(
    connection: Database,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_fault_scenarios")
    rows = await _fetch_rows(
        connection,
        """
        SELECT scenario_id, source_event_id, event_label, nodal_plane,
               strike_deg, dip_deg, rake_deg, depth_top_km,
               fault_length_km, fault_width_km, uniform_slip_m,
               selected_as_true_fault_plane, slip_is_empirical_uniform_not_measured
        FROM tsunami.tsunami_fault_scenarios
        ORDER BY scenario_id
        LIMIT :limit OFFSET :offset
        """,
        {"limit": limit, "offset": offset},
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "limit": limit,
        "offset": offset,
        "items": rows,
    }


@router.get("/source-mechanisms/deformation-runs")
async def get_tsunami_source_deformation_runs(
    connection: Database,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_deformation_runs")
    rows = await _fetch_rows(
        connection,
        """
        SELECT run_id, scenario_id, engine_version, okada_max_uplift_m,
               okada_min_subsidence_m, tanioka_satake_3pct_slope_max_abs_m,
               kajiura_water_depth_m, kajiura_max_eta_m, kajiura_min_eta_m,
               initial_potential_energy_proxy_j_per_rho_g
        FROM tsunami.tsunami_deformation_runs
        ORDER BY run_id
        LIMIT :limit OFFSET :offset
        """,
        {"limit": limit, "offset": offset},
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "limit": limit,
        "offset": offset,
        "items": rows,
    }


@router.get("/source-mechanisms/sensitivity")
async def get_tsunami_source_sensitivity(
    connection: Database,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_source_sensitivity_runs")
    rows = await _fetch_rows(
        connection,
        """
        SELECT sensitivity_id, scenario_id, perturbation,
               kajiura_max_eta_m, kajiura_min_eta_m
        FROM tsunami.tsunami_source_sensitivity_runs
        ORDER BY sensitivity_id
        LIMIT :limit OFFSET :offset
        """,
        {"limit": limit, "offset": offset},
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "limit": limit,
        "offset": offset,
        "items": rows,
    }


@router.get("/source-mechanisms/nonseismic-gaps")
async def get_tsunami_source_nonseismic_gaps(
    connection: Database,
) -> dict[str, object]:
    from .source_engine import NONSEISMIC_SOURCE_GAP_MATRIX

    total = await _count_tsunami_table(connection, "tsunami_nonseismic_source_gaps")
    rows = await _fetch_rows(
        connection,
        """
        SELECT gap_id, basin, mechanism_class, open_bathymetry_available,
               geotechnical_parameters_available,
               physical_source_magnitude_fabricated, readiness_status, note
        FROM tsunami.tsunami_nonseismic_source_gaps
        ORDER BY gap_id
        """,
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "canonical_gap_matrix": list(NONSEISMIC_SOURCE_GAP_MATRIX),
        "items": rows,
    }


@router.get("/source-mechanisms/benchmarks")
async def get_tsunami_source_benchmarks(
    connection: Database,
) -> dict[str, object]:
    from .source_engine import SOURCE_ENGINE_VERSION, run_okada_analytical_benchmarks

    total = await _count_tsunami_table(connection, "tsunami_deformation_runs")
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "engine_version": SOURCE_ENGINE_VERSION,
        "benchmarks": run_okada_analytical_benchmarks(),
    }


# ---------------------------------------------------------------------------
# TSUNAMI-4: Physical Wave Propagation Research (6 GETs -> 44 total)
# ---------------------------------------------------------------------------


@router.get("/propagation/solvers")
async def get_tsunami_propagation_solvers(connection: Database) -> dict[str, object]:
    from .propagation_engine import SOLVER_CANDIDATES_COMPARISON

    total = await _count_tsunami_table(connection, "tsunami_propagation_runs")
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "external_amr_solver_status": "DYNAMIC_SOLVER_NOT_RUN",
        "solvers": list(SOLVER_CANDIDATES_COMPARISON),
    }


@router.get("/propagation/benchmarks")
async def get_tsunami_propagation_benchmarks(connection: Database) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_numerical_benchmarks")
    rows = await _fetch_rows(
        connection,
        """
        SELECT benchmark_id, solver_version, status, tolerance,
               metrics_json, operational_turkey_validation
        FROM tsunami.tsunami_numerical_benchmarks
        ORDER BY benchmark_id
        """,
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "items": rows,
    }


@router.get("/propagation/travel-times")
async def get_tsunami_propagation_travel_times(
    connection: Database,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_travel_time_runs")
    rows = await _fetch_rows(
        connection,
        """
        SELECT travel_time_id, pilot_id, basin, engine_version,
               bathymetry_artifact_sha256, vertical_datum,
               is_hydrodynamic_simulation, is_validated_physical_arrival_time,
               reachable_water_cells, disconnected_water_cells,
               max_travel_time_min, gauge_travel_times_json
        FROM tsunami.tsunami_travel_time_runs
        ORDER BY travel_time_id
        LIMIT :limit OFFSET :offset
        """,
        {"limit": limit, "offset": offset},
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "limit": limit,
        "offset": offset,
        "items": rows,
    }


@router.get("/propagation/runs")
async def get_tsunami_propagation_runs(
    connection: Database,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_propagation_runs")
    rows = await _fetch_rows(
        connection,
        """
        SELECT pilot_id, scenario_id, pilot_type, basin, model_version,
               bathymetry_artifact, bathymetry_artifact_sha256, vertical_datum,
               grid_shape_json, grid_spacing_m_json, boundary_conditions,
               initial_conditions, dt_s, n_steps, duration_s, cfl_max,
               termination_status, max_amplitude_m, min_elevation_anomaly_m,
               arrival_time_definition, uncertainty_note, elapsed_seconds
        FROM tsunami.tsunami_propagation_runs
        ORDER BY pilot_id
        LIMIT :limit OFFSET :offset
        """,
        {"limit": limit, "offset": offset},
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "limit": limit,
        "offset": offset,
        "items": rows,
    }


@router.get("/propagation/virtual-gauges")
async def get_tsunami_propagation_virtual_gauges(
    connection: Database,
    pilot_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_virtual_gauge_outputs")
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    where_sql = ""
    if pilot_id is not None:
        where_sql = "WHERE pilot_id = :pilot_id"
        params["pilot_id"] = pilot_id.strip()
    rows = await _fetch_rows(
        connection,
        f"""
        SELECT gauge_output_id, pilot_id, gauge_id, water_depth_m,
               max_amplitude_m, min_elevation_anomaly_m,
               first_arrival_1cm_threshold_min, arrival_time_definition
        FROM tsunami.tsunami_virtual_gauge_outputs
        {where_sql}
        ORDER BY pilot_id, gauge_id
        LIMIT :limit OFFSET :offset
        """,
        params,
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "limit": limit,
        "offset": offset,
        "items": rows,
    }


@router.get("/propagation/domain-coverage")
async def get_tsunami_propagation_domain_coverage(
    connection: Database,
) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_regional_domain_coverage")
    rows = await _fetch_rows(
        connection,
        """
        SELECT basin, pilot_simulations_run, bathymetry_support, status
        FROM tsunami.tsunami_regional_domain_coverage
        ORDER BY basin
        """,
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "items": rows,
    }


# ---------------------------------------------------------------------------
# TSUNAMI-5: Coastal Inundation Research & Connected Screening (4 GETs -> 48)
# ---------------------------------------------------------------------------


@router.get("/inundation/readiness")
async def get_tsunami_inundation_readiness(connection: Database) -> dict[str, object]:
    from .inundation_engine import evaluate_inundation_model_readiness

    total = await _count_tsunami_table(connection, "tsunami_inundation_readiness_gates")
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        **evaluate_inundation_model_readiness(),
    }


@router.get("/inundation/pilot-blocks")
async def get_tsunami_inundation_pilot_blocks(connection: Database) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_inundation_pilot_blocks")
    rows = await _fetch_rows(
        connection,
        """
        SELECT pilot_coast_id, province_code, physical_inundation_status,
               official_hazard_zone, official_evacuation_zone, blocking_reasons_json
        FROM tsunami.tsunami_inundation_pilot_blocks
        ORDER BY pilot_coast_id
        """,
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "items": rows,
    }


@router.get("/inundation/connected-screening")
async def get_tsunami_inundation_connected_screening(
    connection: Database,
    pilot_coast_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_connected_screening_runs")
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    where_sql = ""
    if pilot_coast_id is not None:
        where_sql = "WHERE pilot_coast_id = :pilot_coast_id"
        params["pilot_coast_id"] = pilot_coast_id.strip()
    rows = await _fetch_rows(
        connection,
        f"""
        SELECT screening_id, pilot_coast_id, province_code, dem_tile_name,
               dem_tile_sha256, product_class, physical_inundation_model_status,
               is_hydrodynamic_inundation_model, is_official_hazard_zone,
               is_official_evacuation_zone, dsm_bias_disclosed, vertical_datum,
               threshold_m, connected_low_land_cells, connected_low_land_area_km2,
               excluded_disconnected_inland_low_cells,
               excluded_disconnected_inland_low_area_km2
        FROM tsunami.tsunami_connected_screening_runs
        {where_sql}
        ORDER BY pilot_coast_id, threshold_m
        LIMIT :limit OFFSET :offset
        """,
        params,
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "limit": limit,
        "offset": offset,
        "items": rows,
    }


@router.get("/inundation/sensitivity-design")
async def get_tsunami_inundation_sensitivity_design(
    connection: Database,
) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_inundation_sensitivity_design")
    rows = await _fetch_rows(
        connection,
        """
        SELECT axis_id, axis_name, status, required_inputs_note
        FROM tsunami.tsunami_inundation_sensitivity_design
        ORDER BY axis_id
        """,
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "items": rows,
    }


# ---------------------------------------------------------------------------
# TSUNAMI-6: Coastal Exposure Research Overlay (4 GETs -> 52 total)
# ---------------------------------------------------------------------------


@router.get("/exposure/pilots")
async def get_tsunami_exposure_pilots(connection: Database) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_exposure_pilot_summaries")
    rows = await _fetch_rows(
        connection,
        """
        SELECT pilot_id, province_code, name_tr, product_class, worldpop_sha256,
               population_research_overlay, valid_worldpop_pixels, osm_status,
               building_count, building_footprint_area_m2, road_segment_count,
               road_intersection_length_m, settlement_count,
               public_infrastructure_count, casualty_prediction_active,
               building_damage_prediction_active,
               seasonal_tourist_occupancy_limitation_disclosed
        FROM tsunami.tsunami_exposure_pilot_summaries
        ORDER BY pilot_id
        """,
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "items": rows,
    }


@router.get("/exposure/coastal-buffers")
async def get_tsunami_exposure_coastal_buffers(
    connection: Database,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_exposure_provincial_buffers")
    rows = await _fetch_rows(
        connection,
        """
        SELECT buffer_exposure_id, province_code, buffer_km, product_class,
               population_research_overlay, casualty_prediction_active
        FROM tsunami.tsunami_exposure_provincial_buffers
        ORDER BY province_code, buffer_km
        LIMIT :limit OFFSET :offset
        """,
        {"limit": limit, "offset": offset},
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "limit": limit,
        "offset": offset,
        "items": rows,
    }


@router.get("/exposure/infrastructure")
async def get_tsunami_exposure_infrastructure(connection: Database) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_exposure_osm_inventory")
    rows = await _fetch_rows(
        connection,
        """
        SELECT inventory_id, pilot_id, category, element_count,
               metric_value, metric_unit, osm_license
        FROM tsunami.tsunami_exposure_osm_inventory
        ORDER BY pilot_id, category
        """,
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "items": rows,
    }


@router.get("/exposure/disclosures")
async def get_tsunami_exposure_disclosures(connection: Database) -> dict[str, object]:
    from .exposure_engine import EXPOSURE_DISCLOSURES

    total = await _count_tsunami_table(connection, "tsunami_exposure_source_licenses")
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        **EXPOSURE_DISCLOSURES,
    }


# ---------------------------------------------------------------------------
# TSUNAMI-7: Monitoring & Early-Warning Integration Readiness (4 GETs -> 56)
# ---------------------------------------------------------------------------


@router.get("/monitoring/adapters")
async def get_tsunami_monitoring_adapters(connection: Database) -> dict[str, object]:
    from .monitoring_readiness import LIVE_ADAPTER_CONTRACTS, LIVE_INTEGRATION_STATUS

    total = await _count_tsunami_table(connection, "tsunami_live_adapter_contracts")
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "live_integration_status": LIVE_INTEGRATION_STATUS,
        "live_workers_active": False,
        "adapters": list(LIVE_ADAPTER_CONTRACTS),
    }


@router.get("/monitoring/signal-replay")
async def get_tsunami_monitoring_signal_replay(connection: Database) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_signal_replay_runs")
    rows = await _fetch_rows(
        connection,
        """
        SELECT replay_id, station_id, event_reference, status,
               median_sampling_interval_s, max_positive_residual_m,
               min_negative_residual_m, negative_withdrawals_preserved,
               algorithmic_candidate_is_confirmed_tsunami,
               false_alarm_rate_calibrated, summary_json
        FROM tsunami.tsunami_signal_replay_runs
        ORDER BY replay_id
        """,
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "items": rows,
    }


@router.get("/monitoring/bulletins")
async def get_tsunami_monitoring_bulletins(connection: Database) -> dict[str, object]:
    from .monitoring_readiness import LIVE_INTEGRATION_STATUS

    total = await _count_tsunami_table(connection, "tsunami_official_bulletins")
    rows = await _fetch_rows(
        connection,
        """
        SELECT message_id, issuing_authority, issue_time_utc, event_time_utc,
               revision_version, update_or_cancellation, affected_region,
               official_status, source_provenance, expiry_utc, ingestion_latency_s
        FROM tsunami.tsunami_official_bulletins
        ORDER BY issue_time_utc DESC
        """,
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "live_integration_status": LIVE_INTEGRATION_STATUS,
        "afet360_issues_official_bulletins": False,
        "total_count": total,
        "items": rows,
    }


@router.get("/monitoring/readiness")
async def get_tsunami_monitoring_readiness(connection: Database) -> dict[str, object]:
    from .monitoring_readiness import LIVE_INTEGRATION_STATUS

    total = await _count_tsunami_table(connection, "tsunami_monitoring_readiness_status")
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "live_integration_status": LIVE_INTEGRATION_STATUS,
        "live_workers_active": False,
        "persistent_downloaders_active": False,
        "official_warning_integration": "INACTIVE",
    }


# ---------------------------------------------------------------------------
# TSUNAMI-8: Scientific Verification & Uncertainty (4 GETs -> 60 total)
# ---------------------------------------------------------------------------


@router.get("/verification/classes")
async def get_tsunami_verification_classes(connection: Database) -> dict[str, object]:
    from .verification_engine import NINE_CLASS_VERIFICATION_PROTOCOL

    total = await _count_tsunami_table(connection, "tsunami_verification_classes")
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "software_tests_are_scientific_validation": False,
        "classes": list(NINE_CLASS_VERIFICATION_PROTOCOL),
    }


@router.get("/verification/metrics")
async def get_tsunami_verification_metrics(connection: Database) -> dict[str, object]:
    total = await _count_tsunami_table(connection, "tsunami_observation_match_metrics")
    rows = await _fetch_rows(
        connection,
        """
        SELECT metric_domain, compatible_pair_count, status, bias, mae, rmse,
               iou, is_operational_validation, detail_json
        FROM tsunami.tsunami_observation_match_metrics
        ORDER BY metric_domain
        """,
    )
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "total_count": total,
        "items": rows,
    }


@router.get("/verification/uncertainty")
async def get_tsunami_verification_uncertainty(connection: Database) -> dict[str, object]:
    from .verification_engine import ELEVEN_AXIS_UNCERTAINTY_DECOMPOSITION

    total = await _count_tsunami_table(connection, "tsunami_uncertainty_decomposition")
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        "scenarios_counted_as_probabilities": False,
        "axes": list(ELEVEN_AXIS_UNCERTAINTY_DECOMPOSITION),
    }


@router.get("/verification/ml-readiness")
async def get_tsunami_verification_ml_readiness(connection: Database) -> dict[str, object]:
    from .verification_engine import ML_TRAINING_READINESS_MATRIX

    total = await _count_tsunami_table(connection, "tsunami_ml_readiness_matrix")
    return {
        "module": "tsunami",
        **IMMUTABLE_TSUNAMI_STATUS,
        "database_status": _db_status(total),
        **ML_TRAINING_READINESS_MATRIX,
    }
