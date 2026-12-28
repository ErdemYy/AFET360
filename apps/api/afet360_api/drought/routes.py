"""DROUGHT-0: Read-Only FastAPI Foundation Endpoints under /api/v1/drought.

Enforces:
- Strictly read-only GET routes (zero writes, zero background downloads).
- Bounded pagination (limit 1..200, offset >= 0) and 5000ms statement timeout.
- Empty DB honesty: database_status='CONNECTED_EMPTY' (metadata separated from persisted DB records).
- DB unavailable honesty: HTTP 503.
- Scientific boundary flags: MODEL_NOT_TRAINED, NOT_MODEL_READY, baseline_frozen=false,
  operational_drought_declaration=false, official_drought_declaration=false, forecast_active=false.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncConnection

from ..operational.routes import operational_connection
from . import DROUGHT_MODULE_VERSION
from .compound_drought import (
    CROSS_HAZARD_DR7_HANDOFFS,
    DROUGHT7_METHOD_VERSION,
    DROUGHT7_SCHEMA_REVISION,
    EDDI_SESR_READINESS_CONTRACTS,
    IMMUTABLE_DR7_STATUS,
    MULTI_INDICATOR_REGISTRY,
    compute_dr7_method_fingerprint,
)
from .contracts import (
    FLASH_DROUGHT_DEFINITION_FAMILY,
    SPEI_CANDIDATE_WINDOWS_MONTHS,
    SPI_CANDIDATE_WINDOWS_MONTHS,
)
from .evapotranspiration_spei import (
    ET0_METHOD_FAO56_MONTHLY_APPROX,
    ET0_METHOD_REGISTRY,
    PET_METHOD_ERA5L_PEV,
    SPEI_BASELINE_FAO56_APPROX_ID,
    SPEI_METHOD_LOGLOGISTIC_PWM,
    SPEI_WINDOWS_MONTHS,
)
from .forecast_verification import (
    CALIBRATION_READINESS_CATALOG,
    DROUGHT9_METHOD_VERSION,
    DROUGHT9_SCHEMA_REVISION,
    IMMUTABLE_DR9_STATUS,
    PROSPECTIVE_CAPTURE_PROTOCOL,
    READINESS_CONTRACTS_DR9,
    SEASONAL_FORECAST_SOURCE_REGISTRY,
    compute_dr9_method_fingerprint,
)
from .historical_drought_impacts import (
    DROUGHT8_METHOD_VERSION,
    DROUGHT8_SCHEMA_REVISION,
    FOUR_CONCEPT_SEPARATION,
    IMMUTABLE_DR8_STATUS,
    TURKIYE_CROP_REGISTRY,
    TURKIYE_REGIONAL_CROP_CALENDARS,
    compute_dr8_method_fingerprint,
)
from .indicator_registry import (
    DROUGHT_INDICATOR_MAP,
    DROUGHT_INDICATOR_REGISTRY,
    DROUGHT_SEVERITY_SCHEMES,
)
from .meteorological_drought import (
    EPISODE_METHOD_VERSION,
    ERA5L_PRCP_BASELINE_ID,
    ERA5L_PRCP_BASELINE_V2_ID,
    GRINGORTEN_METHOD_VERSION,
    SPI_METHOD_V2_VERSION,
    SPI_METHOD_VERSION,
    SPI_WINDOWS_MONTHS,
    TAIL_CLIP_EPS,
)
from .source_issues import (
    ERA5_LAND_KNOWN_ACCUMULATION_ISSUE,
    PROVIDER_KNOWN_ISSUES_REGISTRY,
)
from .national_data import (
    CORINE_2018_PRIORITY_CLASSES,
    TURKIYE_OFFICIAL_25_BASINS,
)
from .readiness import (
    build_drought_data_quality_assessments,
    build_drought_geography_overview,
    build_drought_readiness,
)
from .soil_moisture import (
    AGRICULTURAL_DROUGHT_READINESS_REGISTER,
    CROSS_HAZARD_SOIL_MOISTURE_HANDOFFS,
    ROOT_ZONE_METHOD_THICKNESS_WEIGHTED,
    SOIL_MOISTURE_LAYER_REGISTRY,
    SSMI_BASELINE_ROOT_ZONE_ID,
    SSMI_METHOD_EMPIRICAL_GRINGORTEN,
    SSMI_WINDOWS_MONTHS,
)
from .source_registry import (
    DROUGHT_SOURCE_REGISTRY,
    is_source_eligible_for_acquisition,
)
from .taxonomy import (
    DROUGHT_CROSS_HAZARD_HANDOFFS,
    DROUGHT_TAXONOMY_REGISTRY,
)
from .hydrological_drought import (
    CROSS_HAZARD_HYDROLOGICAL_HANDOFFS,
    DROUGHT6_PHASE_ID,
    HYDROLOGICAL_CONCEPT_TAXONOMY,
    HYDROLOGICAL_SOURCE_REGISTRY,
    IMMUTABLE_HYDROLOGICAL_STATUS,
    SRI_BASELINE_EMPIRICAL_ID,
    SRI_BASELINE_GAMMA_ID,
    SRI_WINDOWS_MONTHS,
    compute_dr6_method_fingerprint,
)
from .variable_registry import DROUGHT_VARIABLE_REGISTRY
from .vegetation_stress import (
    CROSS_HAZARD_HANDOFF_CONTRACTS,
    DROUGHT5_BASELINE_ID,
    DROUGHT5_METHOD_VERSION,
    IMMUTABLE_SCIENTIFIC_STATUS as DROUGHT5_IMMUTABLE_STATUS,
    SATELLITE_PRODUCT_REGISTRY,
    compute_method_artifact_fingerprint as compute_dr5_method_fingerprint,
)

router = APIRouter(prefix="/api/v1/drought", tags=["drought"])
Database = Annotated[AsyncConnection, Depends(operational_connection)]


async def _set_query_timeout(connection: AsyncConnection) -> None:
    await connection.execute(text("SET LOCAL statement_timeout = '5000ms'"))


async def _count_drought_table(connection: AsyncConnection, table_name: str) -> int:
    try:
        await _set_query_timeout(connection)
        return int(
            (
                await connection.execute(
                    text(f"SELECT COUNT(*) FROM drought.{table_name}")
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


@router.get("/capabilities")
async def get_drought_capabilities(connection: Database) -> dict[str, object]:
    persisted_sources = await _count_drought_table(
        connection, "drought_source_registry"
    )
    persisted_runs = await _count_drought_table(connection, "drought_research_runs")
    return {
        "module": "drought",
        "phase": "DROUGHT-0",
        "module_version": DROUGHT_MODULE_VERSION,
        "database_status": _db_status(persisted_sources + persisted_runs),
        "persisted_record_counts": {
            "drought_source_registry": persisted_sources,
            "drought_research_runs": persisted_runs,
        },
        "registry_metadata_counts": {
            "taxonomy_concepts": len(DROUGHT_TAXONOMY_REGISTRY),
            "sources": len(DROUGHT_SOURCE_REGISTRY),
            "variables": len(DROUGHT_VARIABLE_REGISTRY),
            "indicators": len(DROUGHT_INDICATOR_REGISTRY),
            "flash_drought_definitions": len(FLASH_DROUGHT_DEFINITION_FAMILY),
            "cross_hazard_handoffs": len(DROUGHT_CROSS_HAZARD_HANDOFFS),
        },
        "read_only": True,
        "auto_acquisition_enabled": False,
        "model_status": "MODEL_NOT_TRAINED",
        "readiness_status": "NOT_MODEL_READY",
        "baseline_frozen": False,
        "operational_drought_declaration": False,
        "official_drought_declaration": False,
        "forecast_active": False,
        "spi_candidate_windows_months": list(SPI_CANDIDATE_WINDOWS_MONTHS),
        "spei_candidate_windows_months": list(SPEI_CANDIDATE_WINDOWS_MONTHS),
    }


@router.get("/taxonomy")
async def get_drought_taxonomy(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    persisted_cnt = await _count_drought_table(
        connection, "drought_indicator_definitions"
    )
    items = [c.model_dump(mode="json") for c in DROUGHT_TAXONOMY_REGISTRY]
    page = _paginate(items, limit, offset)
    return {
        "database_status": _db_status(persisted_cnt),
        "persisted_record_count": persisted_cnt,
        "metadata_source": "STATIC_SCIENTIFIC_REGISTRY",
        "official_drought_declaration": False,
        **page,
    }


@router.get("/sources")
async def get_drought_sources(
    connection: Database,
    category: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    persisted_cnt = await _count_drought_table(connection, "drought_source_registry")
    filtered = [
        s
        for s in DROUGHT_SOURCE_REGISTRY
        if category is None or s.category.upper() == category.upper()
    ]
    items: list[dict[str, object]] = []
    for s in filtered:
        eligible, gate_reason = is_source_eligible_for_acquisition(s)
        row = s.model_dump(mode="json")
        row["fail_closed_acquisition_eligible"] = eligible
        row["fail_closed_gate_reason"] = gate_reason
        items.append(row)
    page = _paginate(items, limit, offset)
    return {
        "database_status": _db_status(persisted_cnt),
        "persisted_record_count": persisted_cnt,
        "metadata_source": "STATIC_FAIL_CLOSED_REGISTRY",
        **page,
    }


@router.get("/variables")
async def get_drought_variables(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    persisted_cnt = await _count_drought_table(connection, "drought_variable_registry")
    items = [v.model_dump(mode="json") for v in DROUGHT_VARIABLE_REGISTRY]
    page = _paginate(items, limit, offset)
    return {
        "database_status": _db_status(persisted_cnt),
        "persisted_record_count": persisted_cnt,
        "metadata_source": "STATIC_VARIABLE_REGISTRY",
        "nan_inf_policy": "REJECTED_NULL_ONLY",
        **page,
    }


@router.get("/indicators")
async def get_drought_indicators(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    persisted_cnt = await _count_drought_table(
        connection, "drought_indicator_definitions"
    )
    items = [ind.model_dump(mode="json") for ind in DROUGHT_INDICATOR_REGISTRY]
    page = _paginate(items, limit, offset)
    return {
        "database_status": _db_status(persisted_cnt),
        "persisted_record_count": persisted_cnt,
        "metadata_source": "STATIC_INDICATOR_REGISTRY",
        "baseline_frozen": False,
        "official_drought_declaration": False,
        **page,
    }


@router.get("/indicators/{indicator_id}")
async def get_drought_indicator_detail(
    indicator_id: str,
    connection: Database,
) -> dict[str, object]:
    persisted_cnt = await _count_drought_table(
        connection, "drought_indicator_definitions"
    )
    ind = DROUGHT_INDICATOR_MAP.get(indicator_id)
    if ind is None:
        raise HTTPException(status_code=404, detail="Drought indicator not found")
    return {
        "database_status": _db_status(persisted_cnt),
        "persisted_record_count": persisted_cnt,
        "metadata_source": "STATIC_INDICATOR_REGISTRY",
        "indicator": ind.model_dump(mode="json"),
        "severity_schemes": [
            s.model_dump(mode="json")
            for s in DROUGHT_SEVERITY_SCHEMES
            if s.indicator_id == indicator_id
        ],
        "baseline_frozen": False,
        "official_drought_declaration": False,
    }


@router.get("/baseline-definitions")
async def get_drought_baseline_definitions(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    persisted_cnt = await _count_drought_table(
        connection, "drought_baseline_references"
    )
    items: list[dict[str, object]] = [
        {
            "baseline_id": "turkiye_era5_1991_2020_national_candidate",
            "reference_period": "1991-01-01..2020-12-31",
            "required_min_years": 30,
            "calendar_month_completeness_required": True,
            "fitting_vs_evaluation_separation_required": True,
            "baseline_frozen": False,
            "era5_smoke_status": "2/3",
            "era5_national_packages_completed": "0/105",
            "note": "SPI/SPEI national computation remains CLOSED until 1991-2020 baseline is frozen.",
        },
        {
            "baseline_id": "turkiye_ghcn_59_station_prcp_audit",
            "reference_period": "1991-01-01..2020-12-31",
            "required_min_years": 30,
            "ghcn_strict_wmo_prcp_eligible": "0/59",
            "baseline_frozen": False,
            "note": "MET-3R finding preserved: 0/59 GHCN-Daily stations meet strict WMO PRCP baseline criteria.",
        },
    ]
    page = _paginate(items, limit, offset)
    return {
        "database_status": _db_status(persisted_cnt),
        "persisted_record_count": persisted_cnt,
        "baseline_frozen": False,
        **page,
    }


@router.get("/geography/overview")
async def get_drought_geography_overview(connection: Database) -> dict[str, object]:
    persisted_cnt = await _count_drought_table(connection, "drought_spatial_references")
    return {
        "database_status": _db_status(persisted_cnt),
        "persisted_record_count": persisted_cnt,
        "metadata_source": "STATIC_GEOGRAPHY_FEASIBILITY",
        "geography": build_drought_geography_overview(),
    }


@router.get("/methodologies")
async def get_drought_methodologies(connection: Database) -> dict[str, object]:
    persisted_cnt = await _count_drought_table(
        connection, "drought_indicator_definitions"
    )
    return {
        "database_status": _db_status(persisted_cnt),
        "persisted_record_count": persisted_cnt,
        "spi_candidate_windows_months": list(SPI_CANDIDATE_WINDOWS_MONTHS),
        "spei_candidate_windows_months": list(SPEI_CANDIDATE_WINDOWS_MONTHS),
        "flash_drought_definition_family": [
            f.model_dump(mode="json") for f in FLASH_DROUGHT_DEFINITION_FAMILY
        ],
        "severity_classification_schemes": [
            s.model_dump(mode="json") for s in DROUGHT_SEVERITY_SCHEMES
        ],
        "single_universal_flash_drought_definition_exists": False,
        "official_drought_declaration": False,
        "baseline_frozen": False,
    }


@router.get("/scientific-readiness")
async def get_drought_scientific_readiness(connection: Database) -> dict[str, object]:
    persisted_cnt = await _count_drought_table(
        connection, "drought_readiness_assessments"
    )
    readiness = build_drought_readiness()
    return {
        "database_status": _db_status(persisted_cnt),
        "persisted_record_count": persisted_cnt,
        "readiness": readiness.model_dump(mode="json"),
    }


@router.get("/data-quality")
async def get_drought_data_quality(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    persisted_cnt = await _count_drought_table(connection, "drought_data_quality")
    items = [
        q.model_dump(mode="json") for q in build_drought_data_quality_assessments()
    ]
    page = _paginate(items, limit, offset)
    return {
        "database_status": _db_status(persisted_cnt),
        "persisted_record_count": persisted_cnt,
        "metadata_source": "VERIFIED_METEOROLOGY_REUSE_QUALITY_REGISTER",
        **page,
    }


@router.get("/cross-hazard-handoffs")
async def get_drought_cross_hazard_handoffs(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    persisted_cnt = await _count_drought_table(
        connection, "drought_cross_hazard_handoffs"
    )
    items = [h.model_dump(mode="json") for h in DROUGHT_CROSS_HAZARD_HANDOFFS]
    page = _paginate(items, limit, offset)
    return {
        "database_status": _db_status(persisted_cnt),
        "persisted_record_count": persisted_cnt,
        "metadata_source": "STATIC_HANDOFF_CONTRACTS",
        **page,
    }


@router.get("/model-status")
async def get_drought_model_status(connection: Database) -> dict[str, object]:
    persisted_runs = await _count_drought_table(connection, "drought_research_runs")
    return {
        "database_status": _db_status(persisted_runs),
        "persisted_research_runs": persisted_runs,
        "model_status": "MODEL_NOT_TRAINED",
        "readiness_status": "NOT_MODEL_READY",
        "baseline_frozen": False,
        "operational_drought_declaration": False,
        "official_drought_declaration": False,
        "forecast_active": False,
        "training_started": False,
        "method_version": DROUGHT_MODULE_VERSION,
    }


# ---------------------------------------------------------------------------
# DROUGHT-1 Read-Only National Geography, Grids, Land Cover, Acquisition & QA APIs
# ---------------------------------------------------------------------------


def _parse_bbox(bbox: str | None) -> tuple[float, float, float, float] | None:
    if bbox is None:
        return None
    parts = [p.strip() for p in bbox.split(",")]
    if len(parts) != 4:
        raise HTTPException(
            status_code=422,
            detail="Invalid bbox; expected min_lon,min_lat,max_lon,max_lat",
        )
    try:
        min_lon, min_lat, max_lon, max_lat = (float(x) for x in parts)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Invalid numeric bbox") from exc
    if not (
        -180.0 <= min_lon < max_lon <= 180.0 and -90.0 <= min_lat < max_lat <= 90.0
    ):
        raise HTTPException(status_code=422, detail="Out-of-range or inverted bbox")
    return min_lon, min_lat, max_lon, max_lat


async def _fetch_paginated_rows(
    connection: AsyncConnection,
    count_sql: str,
    rows_sql: str,
    params: dict[str, object],
    limit: int,
    offset: int,
) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        total = int((await connection.execute(text(count_sql), params)).scalar_one())
        if total == 0:
            return {
                "database_status": "CONNECTED_EMPTY",
                "total_count": 0,
                "limit": limit,
                "offset": offset,
                "next_offset": None,
                "items": [],
            }
        res = await connection.execute(
            text(rows_sql), {**params, "limit": limit, "offset": offset}
        )
        items = [dict(r) for r in res.mappings()]
        next_offset = (offset + limit) if (offset + limit) < total else None
        return {
            "database_status": "CONNECTED_POPULATED",
            "total_count": total,
            "limit": limit,
            "offset": offset,
            "next_offset": next_offset,
            "items": items,
        }
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc


@router.get("/geography/provinces")
async def get_drought_provinces(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    page = await _fetch_paginated_rows(
        connection,
        "SELECT COUNT(*) FROM drought.drought_spatial_references WHERE spatial_support = 'PROVINCE_ADMIN_81'",
        "SELECT spatial_ref_id, entity_code, entity_name, native_crs, area_km2, source_reference, is_provisional "
        "FROM drought.drought_spatial_references WHERE spatial_support = 'PROVINCE_ADMIN_81' "
        "ORDER BY entity_code LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {
        "reuse_source": "geoBoundaries ADM1 TUR (read-only reuse from Meteorology)",
        "official_drought_declaration": False,
        **page,
    }


@router.get("/geography/basins")
async def get_drought_basins(
    connection: Database,
    basin_source_type: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE (CAST(:bst AS TEXT) IS NULL OR basin_source_type = CAST(:bst AS TEXT))"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_basin_geometries {where}",
        f"SELECT basin_id, basin_source_type, basin_name, hybas_id, parent_basin_id, hydrobasins_level, "
        f"next_down_id, is_endorheic, is_transboundary, full_area_km2, turkiye_area_km2, "
        f"turkiye_coverage_fraction, native_crs, was_repaired, source_revision "
        f"FROM drought.drought_basin_geometries {where} ORDER BY basin_id LIMIT :limit OFFSET :offset",
        {"bst": basin_source_type},
        limit,
        offset,
    )
    return {
        "official_25_turkiye_basins_catalog_count": len(TURKIYE_OFFICIAL_25_BASINS),
        "hydrobasins_is_not_official_25_sygm": True,
        **page,
    }


@router.get("/geography/basins/{basin_id}")
async def get_drought_basin_detail(
    basin_id: str,
    connection: Database,
) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        row = (
            (
                await connection.execute(
                    text(
                        "SELECT basin_id, basin_source_type, basin_name, hybas_id, parent_basin_id, "
                        "hydrobasins_level, next_down_id, is_endorheic, is_transboundary, full_area_km2, "
                        "turkiye_area_km2, turkiye_coverage_fraction, native_crs, original_geom_sha256, "
                        "repaired_geom_sha256, was_repaired, source_revision "
                        "FROM drought.drought_basin_geometries WHERE basin_id = :bid"
                    ),
                    {"bid": basin_id},
                )
            )
            .mappings()
            .first()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    if row is None:
        raise HTTPException(status_code=404, detail="Drought basin not found")
    return {"database_status": "CONNECTED_POPULATED", "basin": dict(row)}


@router.get("/geography/basins/{basin_id}/geometry")
async def get_drought_basin_geometry(
    basin_id: str,
    connection: Database,
) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        row = (
            (
                await connection.execute(
                    text(
                        "SELECT basin_id, basin_source_type, ST_AsGeoJSON(geom) AS geojson, "
                        "octet_length(ST_AsGeoJSON(geom)) AS geojson_bytes "
                        "FROM drought.drought_basin_geometries WHERE basin_id = :bid"
                    ),
                    {"bid": basin_id},
                )
            )
            .mappings()
            .first()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    if row is None:
        raise HTTPException(status_code=404, detail="Drought basin geometry not found")
    max_geom_bytes = 2 * 1024 * 1024
    if row["geojson_bytes"] is not None and int(row["geojson_bytes"]) > max_geom_bytes:
        raise HTTPException(
            status_code=413, detail="Basin geometry payload exceeds 2 MiB safety limit"
        )
    return {
        "database_status": "CONNECTED_POPULATED",
        "basin_id": row["basin_id"],
        "basin_source_type": row["basin_source_type"],
        "geojson": row["geojson"],
    }


@router.get("/geography/coverage")
async def get_drought_geography_coverage(connection: Database) -> dict[str, object]:
    basins_cnt = await _count_drought_table(connection, "drought_basin_geometries")
    refs_cnt = await _count_drought_table(connection, "drought_spatial_references")
    return {
        "database_status": _db_status(basins_cnt + refs_cnt),
        "persisted_basin_geometries": basins_cnt,
        "persisted_spatial_references": refs_cnt,
        "official_sygm_geometries_publicly_available": False,
        "synthetic_basin_polygons_fabricated": False,
    }


@router.get("/grids")
async def get_drought_grids(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    page = await _fetch_paginated_rows(
        connection,
        "SELECT COUNT(*) FROM drought.drought_native_grids",
        "SELECT grid_id, source_id, grid_name, native_crs, resolution_label, is_provisional, "
        "cell_count_turkiye, land_cell_count, source_revision "
        "FROM drought.drought_native_grids ORDER BY grid_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {"resampling_increases_true_resolution": False, **page}


@router.get("/grids/{grid_id}/cells")
async def get_drought_grid_cells(
    grid_id: str,
    connection: Database,
    bbox: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    parsed_bbox = _parse_bbox(bbox)
    params: dict[str, object] = {"gid": grid_id}
    where = "WHERE grid_id = :gid"
    if parsed_bbox is not None:
        min_lon, min_lat, max_lon, max_lat = parsed_bbox
        where += " AND centroid_lon BETWEEN :min_lon AND :max_lon AND centroid_lat BETWEEN :min_lat AND :max_lat"
        params.update(
            {
                "min_lon": min_lon,
                "max_lon": max_lon,
                "min_lat": min_lat,
                "max_lat": max_lat,
            }
        )
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_native_grid_cells {where}",
        f"SELECT cell_id, grid_id, row_idx, col_idx, centroid_lat, centroid_lon, cell_area_km2, "
        f"land_valid, turkiye_overlap_area_km2, turkiye_overlap_fraction "
        f"FROM drought.drought_native_grid_cells {where} ORDER BY cell_id LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"grid_id": grid_id, **page}


@router.get("/grids/crosswalk")
async def get_drought_grids_crosswalk(
    connection: Database,
    target_group: str | None = Query(None),
    target_level_tag: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = (
        "WHERE (CAST(:tg AS TEXT) IS NULL OR target_group = CAST(:tg AS TEXT)) "
        "AND (CAST(:tlt AS TEXT) IS NULL OR target_level_tag = CAST(:tlt AS TEXT))"
    )
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_spatial_crosswalk {where}",
        f"SELECT source_group, source_id, target_group, target_id, target_level_tag, "
        f"overlap_area_km2, target_weight, source_overlap_fraction "
        f"FROM drought.drought_spatial_crosswalk {where} ORDER BY crosswalk_id LIMIT :limit OFFSET :offset",
        {"tg": target_group, "tlt": target_level_tag},
        limit,
        offset,
    )
    return {"nested_level_double_counting_prohibited": True, **page}


@router.get("/land-cover/classes")
async def get_drought_land_cover_classes(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    persisted = await _count_drought_table(connection, "drought_land_cover_classes")
    items = [dict(c) for c in CORINE_2018_PRIORITY_CLASSES]
    page = _paginate(items, limit, offset)
    return {
        "database_status": _db_status(persisted),
        "persisted_record_count": persisted,
        "reference_year": 2018,
        "categorical_only_no_bilinear_interpolation": True,
        "represents_actual_irrigation_volume": False,
        **page,
    }


@router.get("/land-cover/coverage")
async def get_drought_land_cover_coverage(connection: Database) -> dict[str, object]:
    cnt = await _count_drought_table(connection, "drought_land_cover_summaries")
    return {
        "database_status": _db_status(cnt),
        "persisted_summaries": cnt,
        "reference_year": 2018,
        "synthetic_agricultural_mask_fabricated": False,
    }


@router.get("/land-cover/summaries")
async def get_drought_land_cover_summaries(
    connection: Database,
    entity_type: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE (CAST(:et AS TEXT) IS NULL OR entity_type = CAST(:et AS TEXT))"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_land_cover_summaries {where}",
        f"SELECT summary_id, entity_type, entity_id, reference_year, total_area_km2, valid_coverage_km2, "
        f"clc_211_area_km2, clc_212_area_km2, clc_213_area_km2, other_ag_area_km2, forest_area_km2, "
        f"pasture_area_km2, wetland_area_km2, nodata_area_km2, acquisition_status "
        f"FROM drought.drought_land_cover_summaries {where} ORDER BY summary_id LIMIT :limit OFFSET :offset",
        {"et": entity_type},
        limit,
        offset,
    )
    return {"reference_year": 2018, **page}


@router.get("/acquisition/status")
async def get_drought_acquisition_status(connection: Database) -> dict[str, object]:
    pkg_cnt = await _count_drought_table(connection, "drought_acquisition_packages")
    man_cnt = await _count_drought_table(connection, "drought_acquisition_manifests")
    return {
        "database_status": _db_status(pkg_cnt + man_cnt),
        "persisted_packages": pkg_cnt,
        "persisted_manifests": man_cnt,
        "max_total_budget_bytes": 524_288_000,
        "smoke_gate_bytes": 52_428_800,
        "separate_from_met3_ledger": True,
        "auto_acquisition_enabled": False,
    }


@router.get("/acquisition/packages")
async def get_drought_acquisition_packages(
    connection: Database,
    state: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE (CAST(:st AS TEXT) IS NULL OR state = CAST(:st AS TEXT))"
    return await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_acquisition_packages {where}",
        f"SELECT package_id, source_id, category, state, provider_request_id, time_range, "
        f"expected_bytes, actual_bytes, retry_failed_bytes, sha256, qc_passed, qc_note "
        f"FROM drought.drought_acquisition_packages {where} ORDER BY package_id LIMIT :limit OFFSET :offset",
        {"st": state},
        limit,
        offset,
    )


@router.get("/assets")
async def get_drought_assets(
    connection: Database,
    source_id: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE (CAST(:sid AS TEXT) IS NULL OR source_id = CAST(:sid AS TEXT))"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_observation_asset_metadata {where}",
        f"SELECT asset_id, source_id, revision_id, variable_id, temporal_resolution, "
        f"valid_start_utc, valid_end_utc, file_bytes, sha256, qc_status, is_synthetic "
        f"FROM drought.drought_observation_asset_metadata {where} ORDER BY asset_id LIMIT :limit OFFSET :offset",
        {"sid": source_id},
        limit,
        offset,
    )
    return {"is_display_raster_tile_endpoint": False, **page}


@router.get("/assets/{asset_id}")
async def get_drought_asset_detail(
    asset_id: str,
    connection: Database,
) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        row = (
            (
                await connection.execute(
                    text(
                        "SELECT asset_id, source_id, revision_id, variable_id, spatial_ref_id, "
                        "temporal_resolution, valid_start_utc, valid_end_utc, availability_time_utc, "
                        "storage_uri, file_bytes, sha256, qc_status, is_synthetic "
                        "FROM drought.drought_observation_asset_metadata WHERE asset_id = :aid"
                    ),
                    {"aid": asset_id},
                )
            )
            .mappings()
            .first()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    if row is None:
        raise HTTPException(status_code=404, detail="Drought asset metadata not found")
    return {
        "database_status": "CONNECTED_POPULATED",
        "is_display_raster_tile_endpoint": False,
        "asset": dict(row),
    }


@router.get("/observations/coverage")
async def get_drought_observations_coverage(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    return await _fetch_paginated_rows(
        connection,
        "SELECT COUNT(*) FROM drought.drought_monthly_coverage",
        "SELECT coverage_id, source_id, variable_id, entity_type, entity_id, expected_months, "
        "acquired_months, valid_months, missing_months, qc_rejected_months, zero_fraction, "
        "complete_calendar_years, warmup_months_acquired, reference_months_acquired, evaluation_months_acquired "
        "FROM drought.drought_monthly_coverage ORDER BY coverage_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )


@router.get("/observations/monthly-availability")
async def get_drought_monthly_availability(
    connection: Database,
    source_id: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE (CAST(:sid AS TEXT) IS NULL OR source_id = CAST(:sid AS TEXT))"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_monthly_coverage {where}",
        f"SELECT coverage_id, source_id, variable_id, warmup_months_acquired, reference_months_acquired, "
        f"evaluation_months_acquired, missing_months, complete_calendar_years "
        f"FROM drought.drought_monthly_coverage {where} ORDER BY coverage_id LIMIT :limit OFFSET :offset",
        {"sid": source_id},
        limit,
        offset,
    )
    return {
        "expected_warmup_months_1989_1990": 24,
        "expected_reference_months_1991_2020": 360,
        "expected_evaluation_months_2021_2025": 60,
        "missing_months_zero_filled": False,
        **page,
    }


@router.get("/baselines/readiness")
async def get_drought_baselines_readiness(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    page = await _fetch_paginated_rows(
        connection,
        "SELECT COUNT(*) FROM drought.drought_baseline_adequacy",
        "SELECT adequacy_id, source_id, variable_id, indicator_family, window_months, "
        "min_calendar_month_samples, required_years, candidate_status, baseline_frozen, note "
        "FROM drought.drought_baseline_adequacy ORDER BY adequacy_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {
        "global_baseline_frozen": False,
        "met3_daily_era5_equals_drought_monthly_era5_land": False,
        **page,
    }


@router.get("/quality/station-grid-comparison")
async def get_drought_station_grid_comparison(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    page = await _fetch_paginated_rows(
        connection,
        "SELECT COUNT(*) FROM drought.drought_station_grid_comparisons",
        "SELECT comparison_id, station_id, grid_cell_id, variable_id, strict_complete_month_pairs, "
        "bias, mae, rmse, pearson_r, station_elevation_m, grid_orography_m, comparison_status, note "
        "FROM drought.drought_station_grid_comparisons ORDER BY comparison_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {
        "is_independent_operational_forecast_verification": False,
        "strict_complete_station_months_only": True,
        **page,
    }


@router.get("/map/layers")
async def get_drought_map_layers(connection: Database) -> dict[str, object]:
    basins_cnt = await _count_drought_table(connection, "drought_basin_geometries")
    grids_cnt = await _count_drought_table(connection, "drought_native_grids")
    return {
        "database_status": _db_status(basins_cnt + grids_cnt),
        "persisted_basins": basins_cnt,
        "persisted_grids": grids_cnt,
        "layers": [
            {
                "layer_id": "drought_provinces_81",
                "endpoint": "/api/v1/drought/geography/provinces",
                "type": "VECTOR_ADMIN_REUSE",
                "is_tile_endpoint": False,
            },
            {
                "layer_id": "drought_hydrobasins_l6",
                "endpoint": "/api/v1/drought/geography/basins",
                "type": "VECTOR_HYDROLOGICAL_RESEARCH",
                "is_tile_endpoint": False,
            },
            {
                "layer_id": "drought_era5_land_native_0p10",
                "endpoint": "/api/v1/drought/grids",
                "type": "GRID_METADATA_0P10",
                "is_tile_endpoint": False,
            },
        ],
        "official_drought_declaration": False,
    }


# ---------------------------------------------------------------------------
# DROUGHT-2: 20 Read-Only Meteorological Drought Endpoints (/meteorological/*)
# ---------------------------------------------------------------------------


@router.get("/meteorological/overview")
async def get_drought_meteorological_overview(
    connection: Database,
) -> dict[str, object]:
    baselines = await _count_drought_table(connection, "drought_scientific_baselines")
    episodes = await _count_drought_table(connection, "drought_meteorological_episodes")
    assets = await _count_drought_table(connection, "drought_spi_grid_assets")
    return {
        "database_status": _db_status(baselines + episodes + assets),
        "persisted_baselines": baselines,
        "persisted_episodes": episodes,
        "persisted_spi_assets": assets,
        "supported_spi_windows_months": list(SPI_WINDOWS_MONTHS),
        "primary_method_version": SPI_METHOD_V2_VERSION,
        "previous_method_version": SPI_METHOD_VERSION,
        "non_parametric_cross_check_version": GRINGORTEN_METHOD_VERSION,
        "active_baseline_revision": ERA5L_PRCP_BASELINE_V2_ID,
        "superseded_baseline_revision": ERA5L_PRCP_BASELINE_ID,
        "source_issue_id": ERA5_LAND_KNOWN_ACCUMULATION_ISSUE.issue_id,
        "source_issue_status": "REPAIRED_AND_REVALIDATED",
        "affected_time_window": f"{ERA5_LAND_KNOWN_ACCUMULATION_ISSUE.affected_period_start}..{ERA5_LAND_KNOWN_ACCUMULATION_ISSUE.affected_period_end}",
        "scientific_qa_status": "REVALIDATED_WITH_LIMITATIONS",
        "tail_clipping_split_tracked": True,
        "model_status": "MODEL_NOT_TRAINED",
        "readiness": "NOT_MODEL_READY",
        "global_baseline_frozen": False,
        "official_drought_declaration": False,
        "forecast_active": False,
    }


@router.get("/meteorological/definitions")
async def get_drought_meteorological_definitions(
    connection: Database,
) -> dict[str, object]:
    rev_cnt = await _count_drought_table(connection, "drought_methodology_revisions")
    return {
        "database_status": _db_status(rev_cnt),
        "persisted_revisions": rev_cnt,
        "spi_windows_months": list(SPI_WINDOWS_MONTHS),
        "primary_method_version": SPI_METHOD_VERSION,
        "non_parametric_method_version": GRINGORTEN_METHOD_VERSION,
        "episode_method_version": EPISODE_METHOD_VERSION,
        "tail_clip_eps": TAIL_CLIP_EPS,
        "no_arbitrary_minus3_plus3_clamp": True,
        "null_is_not_no_drought": True,
        "official_drought_declaration": False,
    }


def _apply_dr2_revision_filters(
    clauses: list[str],
    params: dict[str, object],
    *,
    baseline_id: str | None,
    include_synthetic: bool = False,
    aggregation_approach: str | None = None,
) -> str:
    """Enforce active V2 baseline isolation and real-vs-synthetic separation by default.

    Never falls back silently to superseded V1 when V2 is absent; V1 is only returned
    when explicitly requested via baseline_id.
    """
    effective_bid = (
        baseline_id if baseline_id is not None else ERA5L_PRCP_BASELINE_V2_ID
    )
    clauses.append("baseline_id = :bid")
    params["bid"] = effective_bid
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    if aggregation_approach is not None:
        clauses.append("aggregation_approach = :agg")
        params["agg"] = aggregation_approach
    return effective_bid


@router.get("/meteorological/spi")
async def get_drought_meteorological_spi(
    connection: Database,
    window_months: int | None = Query(None, ge=1, le=24),
    entity_type: str | None = Query(None),
    entity_id: str | None = Query(None),
    baseline_id: str | None = Query(None),
    aggregation_approach: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses: list[str] = []
    params: dict[str, object] = {}
    if window_months is not None:
        clauses.append("window_months = :wm")
        params["wm"] = window_months
    if entity_type is not None:
        clauses.append("entity_type = :et")
        params["et"] = entity_type
    if entity_id is not None:
        clauses.append("entity_id = :eid")
        params["eid"] = entity_id
    eff_bid = _apply_dr2_revision_filters(
        clauses,
        params,
        baseline_id=baseline_id,
        include_synthetic=include_synthetic,
        aggregation_approach=aggregation_approach,
    )
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_spatial_aggregate_summaries {where}",
        f"SELECT summary_id, baseline_id, entity_type, entity_id, ym, window_months, "
        f"aggregation_approach, total_target_area_km2, valid_data_area_km2, spi_value, is_synthetic "
        f"FROM drought.drought_spatial_aggregate_summaries {where} "
        f"ORDER BY ym, window_months, entity_id LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "effective_baseline_id": eff_bid,
        "is_superseded_revision": eff_bid == ERA5L_PRCP_BASELINE_ID,
        "cell_spi_vs_aggregated_precip_spi_separated": True,
        "official_drought_declaration": False,
        **page,
    }


@router.get("/meteorological/spi/timeseries")
async def get_drought_meteorological_spi_timeseries(
    connection: Database,
    entity_id: str | None = Query(None),
    window_months: int | None = Query(None, ge=1, le=24),
    start_ym: str | None = Query(None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
    end_ym: str | None = Query(None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
    baseline_id: str | None = Query(None),
    aggregation_approach: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses: list[str] = []
    params: dict[str, object] = {}
    if entity_id is not None:
        clauses.append("entity_id = :eid")
        params["eid"] = entity_id
    if window_months is not None:
        clauses.append("window_months = :wm")
        params["wm"] = window_months
    if start_ym is not None:
        clauses.append("ym >= :sym")
        params["sym"] = start_ym
    if end_ym is not None:
        clauses.append("ym <= :eym")
        params["eym"] = end_ym
    eff_bid = _apply_dr2_revision_filters(
        clauses,
        params,
        baseline_id=baseline_id,
        include_synthetic=include_synthetic,
        aggregation_approach=aggregation_approach,
    )
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_spatial_aggregate_summaries {where}",
        f"SELECT summary_id, baseline_id, entity_type, entity_id, ym, window_months, aggregation_approach, "
        f"spi_value, valid_data_area_km2, total_target_area_km2, is_synthetic "
        f"FROM drought.drought_spatial_aggregate_summaries {where} "
        f"ORDER BY ym ASC LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "effective_baseline_id": eff_bid,
        "is_superseded_revision": eff_bid == ERA5L_PRCP_BASELINE_ID,
        "missing_months_zero_filled": False,
        **page,
    }


@router.get("/meteorological/spi/assets")
async def get_drought_meteorological_spi_assets(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    page = await _fetch_paginated_rows(
        connection,
        "SELECT COUNT(*) FROM drought.drought_spi_grid_assets",
        "SELECT asset_id, baseline_id, method_version, storage_uri, sha256_hex, file_bytes, "
        "format_name, windows_covered_csv, is_synthetic, created_at_utc "
        "FROM drought.drought_spi_grid_assets ORDER BY asset_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {
        "metadata_only_not_tile_endpoint": True,
        "native_resolution_preserved": True,
        "bytea_raster_storage": False,
        **page,
    }


@router.get("/meteorological/spi/coverage")
async def get_drought_meteorological_spi_coverage(
    connection: Database,
    window_months: int | None = Query(None, ge=1, le=24),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE window_months = :wm" if window_months is not None else ""
    params: dict[str, object] = (
        {"wm": window_months} if window_months is not None else {}
    )
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_indicator_availability {where}",
        f"SELECT availability_id, baseline_id, window_months, candidate_cells, eligible_cells, "
        f"excluded_cells, successful_fits, failed_fits, valid_reference_values, "
        f"valid_evaluation_values, clipped_probabilities, is_synthetic "
        f"FROM drought.drought_indicator_availability {where} ORDER BY window_months LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"geometric_coverage_equals_valid_coverage": False, **page}


@router.get("/meteorological/anomalies")
async def get_drought_meteorological_anomalies(
    connection: Database,
    entity_id: str | None = Query(None),
    window_months: int | None = Query(None, ge=1, le=24),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses: list[str] = []
    params: dict[str, object] = {}
    if entity_id is not None:
        clauses.append("entity_id = :eid")
        params["eid"] = entity_id
    if window_months is not None:
        clauses.append("window_months = :wm")
        params["wm"] = window_months
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_precipitation_anomalies {where}",
        f"SELECT anomaly_id, baseline_id, entity_type, entity_id, ym, window_months, "
        f"observed_mm, reference_mean_mm, reference_median_mm, absolute_anomaly_mm, percent_of_normal, is_synthetic "
        f"FROM drought.drought_precipitation_anomalies {where} ORDER BY ym, entity_id LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"zero_ref_mean_percent_null": True, **page}


@router.get("/meteorological/percentiles")
async def get_drought_meteorological_percentiles(
    connection: Database,
    entity_id: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE entity_id = :eid" if entity_id is not None else ""
    params: dict[str, object] = {"eid": entity_id} if entity_id is not None else {}
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_precipitation_anomalies {where}",
        f"SELECT anomaly_id, entity_type, entity_id, ym, window_months, observed_mm, percent_of_normal "
        f"FROM drought.drought_precipitation_anomalies {where} ORDER BY ym, entity_id LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"reference_period": "1991-01..2020-12", **page}


@router.get("/meteorological/deficits")
async def get_drought_meteorological_deficits(
    connection: Database,
    entity_id: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE entity_id = :eid" if entity_id is not None else ""
    params: dict[str, object] = {"eid": entity_id} if entity_id is not None else {}
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_precipitation_anomalies {where}",
        f"SELECT anomaly_id, entity_type, entity_id, ym, window_months, deficit_mm, cumulative_deficit_mm "
        f"FROM drought.drought_precipitation_anomalies {where} ORDER BY ym, entity_id LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"deficit_sign_convention": "NON_NEGATIVE_SHORTFALL_BELOW_REF_MEAN", **page}


@router.get("/meteorological/episodes")
async def get_drought_meteorological_episodes(
    connection: Database,
    window_months: int | None = Query(None, ge=1, le=24),
    entity_type: str | None = Query(None),
    severity: str | None = Query(None),
    baseline_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses: list[str] = []
    params: dict[str, object] = {}
    if window_months is not None:
        clauses.append("window_months = :wm")
        params["wm"] = window_months
    if entity_type is not None:
        clauses.append("entity_type = :et")
        params["et"] = entity_type
    if severity is not None:
        clauses.append("peak_severity = :sev")
        params["sev"] = severity
    eff_bid = _apply_dr2_revision_filters(
        clauses,
        params,
        baseline_id=baseline_id,
        include_synthetic=include_synthetic,
    )
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_meteorological_episodes {where}",
        f"SELECT episode_id, baseline_id, method_version, episode_category, entity_type, entity_id, "
        f"window_months, start_ym, end_ym, duration_months, min_spi, peak_severity, "
        f"cumulative_magnitude, left_censored, right_censored, missing_data_interrupted, recovery_confirmed, is_synthetic "
        f"FROM drought.drought_meteorological_episodes {where} ORDER BY start_ym, episode_id LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "effective_baseline_id": eff_bid,
        "is_superseded_revision": eff_bid == ERA5L_PRCP_BASELINE_ID,
        "episode_category": "RESEARCH_INDICATOR_EPISODE",
        "verified_disaster_loss_inventory": False,
        **page,
    }


@router.get("/meteorological/episodes/{episode_id}")
async def get_drought_meteorological_episode_detail(
    episode_id: str,
    connection: Database,
) -> dict[str, object]:
    try:
        await _set_query_timeout(connection)
        row = (
            (
                await connection.execute(
                    text(
                        "SELECT episode_id, baseline_id, method_version, episode_category, "
                        "entity_type, entity_id, window_months, start_ym, end_ym, duration_months, "
                        "min_spi, peak_severity, cumulative_magnitude, left_censored, right_censored, "
                        "missing_data_interrupted, recovery_confirmed, is_synthetic "
                        "FROM drought.drought_meteorological_episodes WHERE episode_id = :eid"
                    ),
                    {"eid": episode_id},
                )
            )
            .mappings()
            .first()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    if row is None:
        raise HTTPException(
            status_code=404, detail="Meteorological drought episode not found"
        )
    return {"database_status": "CONNECTED_POPULATED", "episode": dict(row)}


@router.get("/meteorological/provinces")
async def get_drought_meteorological_provinces(
    connection: Database,
    window_months: int | None = Query(None, ge=1, le=24),
    baseline_id: str | None = Query(None),
    aggregation_approach: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["entity_type = 'PROVINCE'"]
    params: dict[str, object] = {}
    if window_months is not None:
        clauses.append("window_months = :wm")
        params["wm"] = window_months
    eff_bid = _apply_dr2_revision_filters(
        clauses,
        params,
        baseline_id=baseline_id,
        include_synthetic=include_synthetic,
        aggregation_approach=aggregation_approach,
    )
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_spatial_aggregate_summaries {where}",
        f"SELECT summary_id, baseline_id, entity_id, ym, window_months, aggregation_approach, "
        f"total_target_area_km2, valid_data_area_km2, spi_value, is_synthetic "
        f"FROM drought.drought_spatial_aggregate_summaries {where} ORDER BY entity_id, ym LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "effective_baseline_id": eff_bid,
        "administrative_layer": "81_PROVINCES_REUSED",
        **page,
    }


@router.get("/meteorological/basins")
async def get_drought_meteorological_basins(
    connection: Database,
    window_months: int | None = Query(None, ge=1, le=24),
    baseline_id: str | None = Query(None),
    aggregation_approach: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["entity_type = 'HYDROBASIN_L6'"]
    params: dict[str, object] = {}
    if window_months is not None:
        clauses.append("window_months = :wm")
        params["wm"] = window_months
    eff_bid = _apply_dr2_revision_filters(
        clauses,
        params,
        baseline_id=baseline_id,
        include_synthetic=include_synthetic,
        aggregation_approach=aggregation_approach,
    )
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_spatial_aggregate_summaries {where}",
        f"SELECT summary_id, baseline_id, entity_id, ym, window_months, aggregation_approach, "
        f"total_target_area_km2, valid_data_area_km2, spi_value, is_synthetic "
        f"FROM drought.drought_spatial_aggregate_summaries {where} ORDER BY entity_id, ym LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "effective_baseline_id": eff_bid,
        "basin_layer": "HYDROBASINS_EU_L6_RESEARCH_SUBBASINS",
        "not_official_25_sygm_basins": True,
        **page,
    }


@router.get("/meteorological/severity")
async def get_drought_meteorological_severity(
    connection: Database,
    window_months: int | None = Query(None, ge=1, le=24),
    ym: str | None = Query(None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses: list[str] = []
    params: dict[str, object] = {}
    if window_months is not None:
        clauses.append("window_months = :wm")
        params["wm"] = window_months
    if ym is not None:
        clauses.append("ym = :ym")
        params["ym"] = ym
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_severity_area_summaries {where}",
        f"SELECT sev_summary_id, baseline_id, ym, window_months, severity_class, area_km2, "
        f"pct_of_total_target_area, pct_of_valid_data_area "
        f"FROM drought.drought_severity_area_summaries {where} ORDER BY ym, window_months, severity_class LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "dual_denominators_reported": True,
        "official_drought_declaration": False,
        **page,
    }


@router.get("/meteorological/area-summary")
async def get_drought_meteorological_area_summary(
    connection: Database,
    window_months: int | None = Query(None, ge=1, le=24),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE window_months = :wm" if window_months is not None else ""
    params: dict[str, object] = (
        {"wm": window_months} if window_months is not None else {}
    )
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_severity_area_summaries {where}",
        f"SELECT sev_summary_id, ym, window_months, severity_class, area_km2, "
        f"pct_of_total_target_area, pct_of_valid_data_area "
        f"FROM drought.drought_severity_area_summaries {where} ORDER BY ym, window_months LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"dual_denominators_reported": True, **page}


@router.get("/meteorological/baselines")
async def get_drought_meteorological_baselines(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    page = await _fetch_paginated_rows(
        connection,
        "SELECT COUNT(*) FROM drought.drought_scientific_baselines",
        "SELECT baseline_id, source_id, source_revision, grid_fingerprint, parameter_artifact_sha256, "
        "warmup_start_date, warmup_end_date, reference_start_date, reference_end_date, "
        "evaluation_start_date, evaluation_end_date, eligible_cells_count, excluded_cells_count, "
        "baseline_frozen, global_system_baseline_frozen, met3_daily_era5_merged, freeze_timestamp_utc "
        "FROM drought.drought_scientific_baselines ORDER BY baseline_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {
        "target_research_baseline_id": ERA5L_PRCP_BASELINE_V2_ID,
        "superseded_baseline_id": ERA5L_PRCP_BASELINE_ID,
        "superseded_baseline_status": "SUPERSEDED_BY_DATA_REPAIR",
        "source_issue_id": ERA5_LAND_KNOWN_ACCUMULATION_ISSUE.issue_id,
        "global_system_baseline_frozen": False,
        "met3_daily_era5_merged": False,
        **page,
    }


@router.get("/meteorological/fit-quality")
async def get_drought_meteorological_fit_quality(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    page = await _fetch_paginated_rows(
        connection,
        "SELECT COUNT(*) FROM drought.drought_spi_distribution_qc",
        "SELECT qc_id, fit_param_id, qa_status, ks_max_deviation, cdf_rmse, "
        "lower_tail_max_deviation, parameter_estimation_affects_ks_pvalue, evaluated_at_utc "
        "FROM drought.drought_spi_distribution_qc ORDER BY qc_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {"parameter_estimation_affects_ks_pvalue": True, **page}


@router.get("/meteorological/comparisons")
async def get_drought_meteorological_comparisons(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    page = await _fetch_paginated_rows(
        connection,
        "SELECT COUNT(*) FROM drought.drought_cross_source_comparisons",
        "SELECT comparison_id, primary_source_id, comparison_source_id, basin_context, "
        "common_matched_months, bias_mm, mae_mm, rmse_mm, pearson_r, spearman_r, "
        "comparison_status, common_station_input_limitation, is_synthetic "
        "FROM drought.drought_cross_source_comparisons ORDER BY comparison_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {"independent_ground_truth_claimed": False, **page}


@router.get("/meteorological/limitations")
async def get_drought_meteorological_limitations(
    connection: Database,
) -> dict[str, object]:
    basins_cnt = await _count_drought_table(connection, "drought_scientific_baselines")
    return {
        "database_status": _db_status(basins_cnt),
        "provider_known_issues": [
            {
                "issue_id": iss.issue_id,
                "dataset_id": iss.dataset_id,
                "affected_product_type": iss.affected_product_type,
                "affected_period": f"{iss.affected_period_start}..{iss.affected_period_end}",
                "replacement_product": iss.replacement_product,
                "replacement_time_utc": iss.replacement_time_utc,
            }
            for iss in PROVIDER_KNOWN_ISSUES_REGISTRY
        ],
        "limitations": [
            "Official 25 SYGM basin polygons unavailable; 115 HydroBASINS EU L6 sub-basins used as research layer.",
            "30-year 1991-2020 reference sample introduces tail-quantile uncertainty for extreme SPI <= -2.0.",
            "2021-2025 OUT_OF_REFERENCE_APPLICATION is climatological parameter application, NOT forecast validation.",
            "CELL_SPI_AREA_WEIGHTED_SUMMARY and AGGREGATED_PRECIPITATION_SPI are distinct scientific quantities.",
            "CHIRPS, GPCC, and GHCN share station inputs and are not claimed as fully independent truth.",
            "official_drought_declaration=false, MODEL_NOT_TRAINED, NOT_MODEL_READY.",
        ],
    }


@router.get("/meteorological/map/layers")
async def get_drought_meteorological_map_layers(
    connection: Database,
) -> dict[str, object]:
    assets_cnt = await _count_drought_table(connection, "drought_spi_grid_assets")
    return {
        "database_status": _db_status(assets_cnt),
        "persisted_spi_assets": assets_cnt,
        "layers": [
            {
                "layer_id": "drought_met_spi_assets_0p10",
                "endpoint": "/api/v1/drought/meteorological/spi/assets",
                "type": "SCIENTIFIC_ARRAY_METADATA",
                "is_tile_endpoint": False,
                "native_resolution_deg": 0.1,
            },
            {
                "layer_id": "drought_met_province_spi",
                "endpoint": "/api/v1/drought/meteorological/provinces",
                "type": "PROVINCE_SUMMARY",
                "is_tile_endpoint": False,
            },
            {
                "layer_id": "drought_met_basin_spi",
                "endpoint": "/api/v1/drought/meteorological/basins",
                "type": "HYDROBASIN_L6_SUMMARY",
                "is_tile_endpoint": False,
            },
        ],
        "official_drought_declaration": False,
    }


# ---------------------------------------------------------------------------
# DROUGHT-3: 18 Read-Only Evapotranspiration, Water Balance & SPEI Endpoints
# ---------------------------------------------------------------------------


@router.get("/evapotranspiration/methods")
async def get_drought_et_methods(connection: Database) -> dict[str, object]:
    cnt = await _count_drought_table(connection, "drought_et_method_registry")
    return {
        "database_status": _db_status(cnt),
        "persisted_methods": cnt,
        "methods": list(ET0_METHOD_REGISTRY),
        "pev_equals_fao56_et0": False,
        "official_drought_declaration": False,
    }


@router.get("/evapotranspiration/readiness")
async def get_drought_et_readiness(
    connection: Database,
    method_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses: list[str] = []
    params: dict[str, object] = {}
    if method_id is not None:
        clauses.append("method_id = :mid")
        params["mid"] = method_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_et_input_readiness {where}",
        f"SELECT readiness_id, method_id, variable_id, source_id, valid_months_count, "
        f"valid_cells_count, readiness_status, units, sign_convention, is_synthetic "
        f"FROM drought.drought_et_input_readiness {where} ORDER BY readiness_id LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"missing_inputs_never_claimed_complete": True, **page}


@router.get("/evapotranspiration/summary")
async def get_drought_et_summary(
    connection: Database,
    method_id: str = Query(ET0_METHOD_FAO56_MONTHLY_APPROX),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["method_id = :mid", "entity_type = 'NATIONAL'"]
    params: dict[str, object] = {"mid": method_id}
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_evapotranspiration_results {where}",
        f"SELECT et_result_id, method_id, entity_type, entity_id, ym, et_mm_month, vpd_kpa, units, is_synthetic "
        f"FROM drought.drought_evapotranspiration_results {where} ORDER BY ym LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"method_id": method_id, "official_drought_declaration": False, **page}


@router.get("/evapotranspiration/timeseries")
async def get_drought_et_timeseries(
    connection: Database,
    entity_id: str | None = Query(None),
    method_id: str = Query(ET0_METHOD_FAO56_MONTHLY_APPROX),
    start_ym: str | None = Query(None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
    end_ym: str | None = Query(None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["method_id = :mid"]
    params: dict[str, object] = {"mid": method_id}
    if entity_id is not None:
        clauses.append("entity_id = :eid")
        params["eid"] = entity_id
    if start_ym is not None:
        clauses.append("ym >= :sym")
        params["sym"] = start_ym
    if end_ym is not None:
        clauses.append("ym <= :eym")
        params["eym"] = end_ym
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_evapotranspiration_results {where}",
        f"SELECT et_result_id, method_id, entity_type, entity_id, ym, et_mm_month, vpd_kpa, units "
        f"FROM drought.drought_evapotranspiration_results {where} ORDER BY ym ASC LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"method_id": method_id, **page}


@router.get("/evapotranspiration/provider-pev")
async def get_drought_provider_pev(
    connection: Database,
    entity_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["method_id = :mid"]
    params: dict[str, object] = {"mid": PET_METHOD_ERA5L_PEV}
    if entity_id is not None:
        clauses.append("entity_id = :eid")
        params["eid"] = entity_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_evapotranspiration_results {where}",
        f"SELECT et_result_id, method_id, entity_type, entity_id, ym, et_mm_month, units "
        f"FROM drought.drought_evapotranspiration_results {where} ORDER BY ym ASC LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "method_id": PET_METHOD_ERA5L_PEV,
        "is_fao56_reference_et0": False,
        "provider_definition": "ERA5-Land open-water/pan potential evaporation (parameter 228251, sign inverted to positive upward depth)",
        **page,
    }


@router.get("/water-balance")
async def get_drought_water_balance(
    connection: Database,
    et_method_id: str = Query(ET0_METHOD_FAO56_MONTHLY_APPROX),
    entity_type: str | None = Query(None),
    entity_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["et_method_id = :mid", "precip_baseline_id = :pbid"]
    params: dict[str, object] = {
        "mid": et_method_id,
        "pbid": ERA5L_PRCP_BASELINE_V2_ID,
    }
    if entity_type is not None:
        clauses.append("entity_type = :et")
        params["et"] = entity_type
    if entity_id is not None:
        clauses.append("entity_id = :eid")
        params["eid"] = entity_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_climatic_water_balance {where}",
        f"SELECT wb_id, et_method_id, precip_baseline_id, entity_type, entity_id, ym, "
        f"precip_mm, et_mm, water_balance_d_mm, is_synthetic "
        f"FROM drought.drought_climatic_water_balance {where} ORDER BY ym, entity_id LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "equation": "D = P - ET0",
        "negative_water_balance_preserved": True,
        **page,
    }


@router.get("/water-balance/anomalies")
async def get_drought_water_balance_anomalies(
    connection: Database,
    et_method_id: str = Query(ET0_METHOD_FAO56_MONTHLY_APPROX),
    entity_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["et_method_id = :mid"]
    params: dict[str, object] = {"mid": et_method_id}
    if entity_id is not None:
        clauses.append("entity_id = :eid")
        params["eid"] = entity_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_climatic_water_balance {where}",
        f"SELECT wb_id, et_method_id, entity_type, entity_id, ym, water_balance_d_mm, "
        f"reference_mean_d_mm, anomaly_d_mm, cumulative_deficit_d_mm "
        f"FROM drought.drought_climatic_water_balance {where} ORDER BY ym, entity_id LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"misleading_zero_mean_percent_anomaly_omitted": True, **page}


@router.get("/spei/baselines")
async def get_drought_spei_baselines(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE is_synthetic = FALSE" if not include_synthetic else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_spei_baselines {where}",
        f"SELECT spei_baseline_id, et_method_id, precip_baseline_id, distribution_family, "
        f"grid_fingerprint, reference_input_manifest_sha256, fitted_parameter_artifact_sha256, "
        f"evaluation_input_manifest_sha256, evaluation_result_artifact_sha256, "
        f"eligible_cells_count, excluded_cells_count, baseline_frozen, global_system_baseline_frozen, is_exploratory "
        f"FROM drought.drought_spei_baselines {where} ORDER BY spei_baseline_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {
        "active_spei_baseline_id": SPEI_BASELINE_FAO56_APPROX_ID,
        "distribution_method": SPEI_METHOD_LOGLOGISTIC_PWM,
        "global_system_baseline_frozen": False,
        **page,
    }


@router.get("/spei/timeseries")
async def get_drought_spei_timeseries(
    connection: Database,
    spei_baseline_id: str = Query(SPEI_BASELINE_FAO56_APPROX_ID),
    entity_id: str | None = Query(None),
    window_months: int | None = Query(None, ge=1, le=24),
    start_ym: str | None = Query(None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
    end_ym: str | None = Query(None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["spei_baseline_id = :bid"]
    params: dict[str, object] = {"bid": spei_baseline_id}
    if entity_id is not None:
        clauses.append("entity_id = :eid")
        params["eid"] = entity_id
    if window_months is not None:
        clauses.append("window_months = :wm")
        params["wm"] = window_months
    if start_ym is not None:
        clauses.append("ym >= :sym")
        params["sym"] = start_ym
    if end_ym is not None:
        clauses.append("ym <= :eym")
        params["eym"] = end_ym
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_spei_spatial_summaries {where}",
        f"SELECT summary_id, spei_baseline_id, entity_type, entity_id, ym, window_months, "
        f"aggregation_approach, total_target_area_km2, valid_data_area_km2, spei_value "
        f"FROM drought.drought_spei_spatial_summaries {where} ORDER BY ym ASC LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "spei_baseline_id": spei_baseline_id,
        "supported_windows": list(SPEI_WINDOWS_MONTHS),
        **page,
    }


@router.get("/spei/spatial-summaries")
async def get_drought_spei_spatial_summaries(
    connection: Database,
    spei_baseline_id: str = Query(SPEI_BASELINE_FAO56_APPROX_ID),
    window_months: int | None = Query(None, ge=1, le=24),
    aggregation_approach: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["spei_baseline_id = :bid"]
    params: dict[str, object] = {"bid": spei_baseline_id}
    if window_months is not None:
        clauses.append("window_months = :wm")
        params["wm"] = window_months
    if aggregation_approach is not None:
        clauses.append("aggregation_approach = :agg")
        params["agg"] = aggregation_approach
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_spei_spatial_summaries {where}",
        f"SELECT summary_id, spei_baseline_id, entity_type, entity_id, ym, window_months, "
        f"aggregation_approach, total_target_area_km2, valid_data_area_km2, spei_value "
        f"FROM drought.drought_spei_spatial_summaries {where} ORDER BY ym, entity_id LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"dual_denominators_reported": True, **page}


@router.get("/spei/provinces")
async def get_drought_spei_provinces(
    connection: Database,
    spei_baseline_id: str = Query(SPEI_BASELINE_FAO56_APPROX_ID),
    window_months: int | None = Query(None, ge=1, le=24),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["entity_type = 'PROVINCE'", "spei_baseline_id = :bid"]
    params: dict[str, object] = {"bid": spei_baseline_id}
    if window_months is not None:
        clauses.append("window_months = :wm")
        params["wm"] = window_months
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_spei_spatial_summaries {where}",
        f"SELECT summary_id, spei_baseline_id, entity_id, ym, window_months, aggregation_approach, "
        f"total_target_area_km2, valid_data_area_km2, spei_value "
        f"FROM drought.drought_spei_spatial_summaries {where} ORDER BY entity_id, ym LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"administrative_layer": "81_PROVINCES_REUSED", **page}


@router.get("/spei/basins")
async def get_drought_spei_basins(
    connection: Database,
    spei_baseline_id: str = Query(SPEI_BASELINE_FAO56_APPROX_ID),
    window_months: int | None = Query(None, ge=1, le=24),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["entity_type = 'HYDROBASIN_L6'", "spei_baseline_id = :bid"]
    params: dict[str, object] = {"bid": spei_baseline_id}
    if window_months is not None:
        clauses.append("window_months = :wm")
        params["wm"] = window_months
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_spei_spatial_summaries {where}",
        f"SELECT summary_id, spei_baseline_id, entity_id, ym, window_months, aggregation_approach, "
        f"total_target_area_km2, valid_data_area_km2, spei_value "
        f"FROM drought.drought_spei_spatial_summaries {where} ORDER BY entity_id, ym LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "basin_layer": "HYDROBASINS_EU_L6_RESEARCH_SUBBASINS",
        "not_official_25_sygm_basins": True,
        **page,
    }


@router.get("/spei/episodes")
async def get_drought_spei_episodes(
    connection: Database,
    spei_baseline_id: str = Query(SPEI_BASELINE_FAO56_APPROX_ID),
    window_months: int | None = Query(None, ge=1, le=24),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["spei_baseline_id = :bid"]
    params: dict[str, object] = {"bid": spei_baseline_id}
    if window_months is not None:
        clauses.append("window_months = :wm")
        params["wm"] = window_months
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_spei_episodes {where}",
        f"SELECT episode_id, spei_baseline_id, episode_category, entity_type, entity_id, "
        f"window_months, start_ym, end_ym, duration_months, min_spei, peak_severity, "
        f"cumulative_magnitude, left_censored, right_censored, missing_data_interrupted, recovery_confirmed "
        f"FROM drought.drought_spei_episodes {where} ORDER BY start_ym, episode_id LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "episode_category": "RESEARCH_INDICATOR_EPISODE",
        "official_drought_declaration": False,
        **page,
    }


@router.get("/spei/spi-comparison")
async def get_drought_spi_spei_comparison(
    connection: Database,
    window_months: int | None = Query(None, ge=1, le=24),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses: list[str] = []
    params: dict[str, object] = {}
    if window_months is not None:
        clauses.append("window_months = :wm")
        params["wm"] = window_months
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_spi_spei_comparisons {where}",
        f"SELECT comparison_id, spi_baseline_id, spei_baseline_id, window_months, period_tag, "
        f"common_samples, pearson_r, spearman_r, mean_spei_minus_spi, dry_threshold_agreement_fraction "
        f"FROM drought.drought_spi_spei_comparisons {where} ORDER BY window_months, period_tag LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"attribution_claim": False, **page}


@router.get("/spei/validation")
async def get_drought_spei_validation(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    page = await _fetch_paginated_rows(
        connection,
        "SELECT COUNT(*) FROM drought.drought_spei_validation_results",
        "SELECT validation_id, validation_scope, reference_software, max_abs_diff, verdict, notes, validated_at_utc "
        "FROM drought.drought_spei_validation_results ORDER BY validation_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {**page}


@router.get("/spei/data-quality")
async def get_drought_spei_data_quality(
    connection: Database,
    spei_baseline_id: str = Query(SPEI_BASELINE_FAO56_APPROX_ID),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["spei_baseline_id = :bid"]
    params: dict[str, object] = {"bid": spei_baseline_id}
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_spei_results {where}",
        f"SELECT spei_result_id, spei_baseline_id, window_months, eligible_cells, excluded_cells, "
        f"successful_fits, failed_fits, valid_reference_values, valid_evaluation_values, "
        f"lower_tail_clipped, upper_tail_clipped, out_of_support_count "
        f"FROM drought.drought_spei_results {where} ORDER BY window_months LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"out_of_support_explicitly_withheld": True, **page}


@router.get("/spei/map/layers")
async def get_drought_spei_map_layers(connection: Database) -> dict[str, object]:
    cnt = await _count_drought_table(connection, "drought_spei_parameter_artifacts")
    return {
        "database_status": _db_status(cnt),
        "persisted_spei_artifacts": cnt,
        "layers": [
            {
                "layer_id": "drought_spei_provinces_81",
                "endpoint": "/api/v1/drought/spei/provinces",
                "type": "PROVINCE_SPEI_SUMMARY",
                "is_tile_endpoint": False,
            },
            {
                "layer_id": "drought_spei_basins_115",
                "endpoint": "/api/v1/drought/spei/basins",
                "type": "HYDROBASIN_L6_SPEI_SUMMARY",
                "is_tile_endpoint": False,
            },
        ],
        "official_drought_declaration": False,
    }


@router.get("/spei/limitations")
async def get_drought_spei_limitations(connection: Database) -> dict[str, object]:
    cnt = await _count_drought_table(connection, "drought_spei_baselines")
    return {
        "database_status": _db_status(cnt),
        "limitations": [
            "Monthly ERA5-Land FAO-56 ET0 is tagged APPROXIMATE_METHOD (uses monthly mean T2m, d2m, and vector wind norm rather than daily Tmax/Tmin and scalar wind speed).",
            "ERA5-Land potential_evaporation (pev) is open-water/pan equivalent, NOT FAO-56 reference grass crop ET0.",
            "Thornthwaite (1948) PET is EXPLORATORY temperature-only PET and uses its own separate SPEI baseline.",
            "Hargreaves-Samani and Daily FAO-56 are INSUFFICIENT_INPUTS nationally (MET-3 daily ERA5 is 0/105).",
            "SPEI out-of-support observations (x <= gamma) are withheld as NULL rather than silently coerced.",
            "official_drought_declaration=false, MODEL_NOT_TRAINED, NOT_MODEL_READY, global_system_baseline_frozen=false.",
        ],
    }


# ---------------------------------------------------------------------------
# DROUGHT-4: 19 Read-Only Soil Moisture & Agricultural Drought Endpoints
# ---------------------------------------------------------------------------


@router.get("/soil-moisture/layers")
async def get_drought_soil_moisture_layers(connection: Database) -> dict[str, object]:
    cnt = await _count_drought_table(connection, "drought_soil_moisture_layers")
    return {
        "database_status": _db_status(cnt),
        "persisted_layers": cnt,
        "layers": list(SOIL_MOISTURE_LAYER_REGISTRY),
        "is_in_situ_observation": False,
        "official_agricultural_drought_declaration": False,
    }


@router.get("/soil-moisture/coverage")
async def get_drought_soil_moisture_coverage(
    connection: Database,
    layer_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses: list[str] = []
    params: dict[str, object] = {}
    if layer_id is not None:
        clauses.append("layer_id = :lid")
        params["lid"] = layer_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_ssmi_baselines {where}",
        f"SELECT ssmi_baseline_id, layer_id, grid_fingerprint, eligible_cells_count, "
        f"excluded_cells_count, global_system_baseline_frozen "
        f"FROM drought.drought_ssmi_baselines {where} ORDER BY ssmi_baseline_id LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"geometric_vs_valid_data_separated": True, **page}


@router.get("/soil-moisture/timeseries")
async def get_drought_soil_moisture_timeseries(
    connection: Database,
    layer_id: str = Query("swvl1"),
    entity_id: str | None = Query(None),
    start_ym: str | None = Query(None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
    end_ym: str | None = Query(None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["layer_id = :lid"]
    params: dict[str, object] = {"lid": layer_id}
    if entity_id is not None:
        clauses.append("entity_id = :eid")
        params["eid"] = entity_id
    if start_ym is not None:
        clauses.append("ym >= :sym")
        params["sym"] = start_ym
    if end_ym is not None:
        clauses.append("ym <= :eym")
        params["eym"] = end_ym
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_soil_moisture_monthly {where}",
        f"SELECT sm_monthly_id, layer_id, source_revision, entity_type, entity_id, ym, "
        f"volumetric_m3_m3, qc_status, frozen_soil_context, snow_cover_context "
        f"FROM drought.drought_soil_moisture_monthly {where} ORDER BY ym ASC LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"layer_id": layer_id, "native_unit": "m3/m3", **page}


@router.get("/soil-moisture/root-zone")
async def get_drought_soil_moisture_root_zone(
    connection: Database,
    entity_id: str | None = Query(None),
    start_ym: str | None = Query(None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
    end_ym: str | None = Query(None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses: list[str] = []
    params: dict[str, object] = {}
    if entity_id is not None:
        clauses.append("entity_id = :eid")
        params["eid"] = entity_id
    if start_ym is not None:
        clauses.append("ym >= :sym")
        params["sym"] = start_ym
    if end_ym is not None:
        clauses.append("ym <= :eym")
        params["eym"] = end_ym
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_root_zone_moisture {where}",
        f"SELECT rz_id, method_id, entity_type, entity_id, ym, root_zone_m3_m3, "
        f"total_water_depth_mm, is_plant_available_water, l4_excluded "
        f"FROM drought.drought_root_zone_moisture {where} ORDER BY ym ASC LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "method_id": ROOT_ZONE_METHOD_THICKNESS_WEIGHTED,
        "weights": {"swvl1": 0.07, "swvl2": 0.21, "swvl3": 0.72},
        "is_plant_available_water": False,
        "l4_excluded": True,
        **page,
    }


@router.get("/soil-moisture/climatology")
async def get_drought_soil_moisture_climatology(
    connection: Database,
    layer_id: str = Query("root_zone_0_100cm"),
    entity_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["layer_id = :lid"]
    params: dict[str, object] = {"lid": layer_id}
    if entity_id is not None:
        clauses.append("entity_id = :eid")
        params["eid"] = entity_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_soil_moisture_climatology {where}",
        f"SELECT clim_id, layer_id, reference_period, calendar_month, entity_id, "
        f"mean_m3_m3, median_m3_m3, std_m3_m3, p10_m3_m3, p20_m3_m3, p50_m3_m3, p90_m3_m3, "
        f"sample_count, missingness FROM drought.drought_soil_moisture_climatology {where} "
        f"ORDER BY calendar_month LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"reference_period": "1991-2020", "evaluation_excluded": True, **page}


@router.get("/soil-moisture/anomalies")
async def get_drought_soil_moisture_anomalies(
    connection: Database,
    layer_id: str = Query("root_zone_0_100cm"),
    entity_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["layer_id = :lid"]
    params: dict[str, object] = {"lid": layer_id}
    if entity_id is not None:
        clauses.append("entity_id = :eid")
        params["eid"] = entity_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_soil_moisture_spatial_summaries {where}",
        f"SELECT summary_id, layer_id, entity_type, entity_id, ym, window_months, "
        f"aggregation_approach, anomaly_m3_m3 FROM drought.drought_soil_moisture_spatial_summaries {where} "
        f"ORDER BY ym, entity_id LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"drought_direction": "negative_anomaly_indicates_drier_soil", **page}


@router.get("/soil-moisture/percentiles")
async def get_drought_soil_moisture_percentiles(
    connection: Database,
    layer_id: str = Query("root_zone_0_100cm"),
    entity_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["layer_id = :lid"]
    params: dict[str, object] = {"lid": layer_id}
    if entity_id is not None:
        clauses.append("entity_id = :eid")
        params["eid"] = entity_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_soil_moisture_spatial_summaries {where}",
        f"SELECT summary_id, layer_id, entity_type, entity_id, ym, window_months, "
        f"aggregation_approach, percentile_value FROM drought.drought_soil_moisture_spatial_summaries {where} "
        f"ORDER BY ym, entity_id LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"thresholds_not_official_mgm": True, **page}


@router.get("/soil-moisture/ssmi/baselines")
async def get_drought_ssmi_baselines(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE is_synthetic = FALSE" if not include_synthetic else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_ssmi_baselines {where}",
        f"SELECT ssmi_baseline_id, layer_id, method_id, grid_fingerprint, "
        f"reference_input_manifest_sha256, method_artifact_sha256, fitted_parameter_artifact_sha256, "
        f"evaluation_input_manifest_sha256, evaluation_result_artifact_sha256, "
        f"eligible_cells_count, excluded_cells_count, baseline_frozen, global_system_baseline_frozen "
        f"FROM drought.drought_ssmi_baselines {where} ORDER BY ssmi_baseline_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {
        "active_root_zone_baseline_id": SSMI_BASELINE_ROOT_ZONE_ID,
        "method_id": SSMI_METHOD_EMPIRICAL_GRINGORTEN,
        "supported_windows": list(SSMI_WINDOWS_MONTHS),
        "global_system_baseline_frozen": False,
        **page,
    }


@router.get("/soil-moisture/ssmi/timeseries")
async def get_drought_ssmi_timeseries(
    connection: Database,
    ssmi_baseline_id: str = Query(SSMI_BASELINE_ROOT_ZONE_ID),
    entity_id: str | None = Query(None),
    window_months: int | None = Query(None, ge=1, le=12),
    aggregation_approach: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["ssmi_baseline_id = :bid"]
    params: dict[str, object] = {"bid": ssmi_baseline_id}
    if entity_id is not None:
        clauses.append("entity_id = :eid")
        params["eid"] = entity_id
    if window_months is not None:
        clauses.append("window_months = :wm")
        params["wm"] = window_months
    if aggregation_approach is not None:
        clauses.append("aggregation_approach = :agg")
        params["agg"] = aggregation_approach
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_soil_moisture_spatial_summaries {where}",
        f"SELECT summary_id, ssmi_baseline_id, layer_id, entity_type, entity_id, ym, "
        f"window_months, aggregation_approach, ssmi_value, percentile_value "
        f"FROM drought.drought_soil_moisture_spatial_summaries {where} ORDER BY ym ASC LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"ssmi_baseline_id": ssmi_baseline_id, **page}


@router.get("/soil-moisture/provinces")
async def get_drought_soil_moisture_provinces(
    connection: Database,
    ssmi_baseline_id: str = Query(SSMI_BASELINE_ROOT_ZONE_ID),
    window_months: int | None = Query(None, ge=1, le=12),
    aggregation_approach: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["entity_type = 'PROVINCE'", "ssmi_baseline_id = :bid"]
    params: dict[str, object] = {"bid": ssmi_baseline_id}
    if window_months is not None:
        clauses.append("window_months = :wm")
        params["wm"] = window_months
    if aggregation_approach is not None:
        clauses.append("aggregation_approach = :agg")
        params["agg"] = aggregation_approach
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_soil_moisture_spatial_summaries {where}",
        f"SELECT summary_id, entity_id, ym, window_months, aggregation_approach, "
        f"total_target_area_km2, valid_data_area_km2, ssmi_value, percentile_value "
        f"FROM drought.drought_soil_moisture_spatial_summaries {where} ORDER BY entity_id, ym LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"administrative_layer": "81_PROVINCES_REUSED", **page}


@router.get("/soil-moisture/basins")
async def get_drought_soil_moisture_basins(
    connection: Database,
    ssmi_baseline_id: str = Query(SSMI_BASELINE_ROOT_ZONE_ID),
    window_months: int | None = Query(None, ge=1, le=12),
    aggregation_approach: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["entity_type = 'HYDROBASIN_L6'", "ssmi_baseline_id = :bid"]
    params: dict[str, object] = {"bid": ssmi_baseline_id}
    if window_months is not None:
        clauses.append("window_months = :wm")
        params["wm"] = window_months
    if aggregation_approach is not None:
        clauses.append("aggregation_approach = :agg")
        params["agg"] = aggregation_approach
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_soil_moisture_spatial_summaries {where}",
        f"SELECT summary_id, entity_id, ym, window_months, aggregation_approach, "
        f"total_target_area_km2, valid_data_area_km2, ssmi_value, percentile_value "
        f"FROM drought.drought_soil_moisture_spatial_summaries {where} ORDER BY entity_id, ym LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "basin_layer": "HYDROBASINS_EU_L6_RESEARCH_SUBBASINS",
        "not_official_25_sygm_basins": True,
        **page,
    }


@router.get("/soil-moisture/spatial-summaries")
async def get_drought_soil_moisture_spatial_summaries(
    connection: Database,
    ssmi_baseline_id: str = Query(SSMI_BASELINE_ROOT_ZONE_ID),
    aggregation_approach: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["ssmi_baseline_id = :bid"]
    params: dict[str, object] = {"bid": ssmi_baseline_id}
    if aggregation_approach is not None:
        clauses.append("aggregation_approach = :agg")
        params["agg"] = aggregation_approach
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_soil_moisture_spatial_summaries {where}",
        f"SELECT summary_id, layer_id, entity_type, entity_id, ym, window_months, "
        f"aggregation_approach, total_target_area_km2, valid_data_area_km2, ssmi_value "
        f"FROM drought.drought_soil_moisture_spatial_summaries {where} ORDER BY ym, entity_id LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"dual_denominators_reported": True, **page}


@router.get("/soil-moisture/episodes")
async def get_drought_soil_moisture_episodes(
    connection: Database,
    ssmi_baseline_id: str = Query(SSMI_BASELINE_ROOT_ZONE_ID),
    layer_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["ssmi_baseline_id = :bid"]
    params: dict[str, object] = {"bid": ssmi_baseline_id}
    if layer_id is not None:
        clauses.append("layer_id = :lid")
        params["lid"] = layer_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_soil_moisture_episodes {where}",
        f"SELECT episode_id, ssmi_baseline_id, layer_id, entity_type, entity_id, window_months, "
        f"start_ym, end_ym, duration_months, min_ssmi, peak_severity, cumulative_magnitude, "
        f"left_censored, right_censored, missing_data_interrupted, recovery_confirmed "
        f"FROM drought.drought_soil_moisture_episodes {where} ORDER BY start_ym LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "episode_category": "RESEARCH_INDICATOR_EPISODE",
        "official_agricultural_drought_declaration": False,
        **page,
    }


@router.get("/soil-moisture/cross-source-comparison")
async def get_drought_soil_moisture_cross_source(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE is_synthetic = FALSE" if not include_synthetic else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_soil_moisture_cross_source {where}",
        f"SELECT comparison_id, primary_source_id, comparison_source_id, comparison_scope, "
        f"acquisition_status, common_samples, bias_m3_m3, rmse_m3_m3, ubrmse_m3_m3, "
        f"pearson_r, spearman_r, shared_forcing_or_rescaling_limitation "
        f"FROM drought.drought_soil_moisture_cross_source {where} ORDER BY comparison_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {"smap_l4_is_assimilation_not_direct_deep_retrieval": True, **page}


@router.get("/soil-moisture/spi-spei-ssmi-comparison")
async def get_drought_spi_spei_ssmi_comparison(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["comparison_scope = 'SPI_SPEI_SSMI_LAG'"]
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_soil_moisture_cross_source {where}",
        f"SELECT comparison_id, primary_source_id, comparison_source_id, common_samples, "
        f"pearson_r, spearman_r, shared_forcing_or_rescaling_limitation "
        f"FROM drought.drought_soil_moisture_cross_source {where} ORDER BY comparison_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {
        "attribution_claim": False,
        "shared_ecmwf_forcing_not_independent_validation": True,
        **page,
    }


@router.get("/agricultural-drought/readiness")
async def get_drought_agricultural_readiness(connection: Database) -> dict[str, object]:
    cnt = await _count_drought_table(connection, "drought_agricultural_readiness")
    return {
        "database_status": _db_status(cnt),
        "persisted_records": cnt,
        "readiness_register": list(AGRICULTURAL_DROUGHT_READINESS_REGISTER),
        "cross_hazard_handoffs": list(CROSS_HAZARD_SOIL_MOISTURE_HANDOFFS),
        "crop_yield_prediction_active": False,
        "crop_loss_estimation_active": False,
        "official_agricultural_drought_declaration": False,
        "MODEL_NOT_TRAINED": True,
        "NOT_MODEL_READY": True,
    }


@router.get("/agricultural-drought/land-cover")
async def get_drought_agricultural_land_cover(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE is_synthetic = FALSE" if not include_synthetic else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_land_cover_readiness {where}",
        f"SELECT land_cover_id, source_id, reference_year, cropland_mask_status, "
        f"irrigation_mask_status, total_cropland_area_km2, valid_cropland_data_area_km2, notes "
        f"FROM drought.drought_land_cover_readiness {where} ORDER BY land_cover_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {
        "corine_2018_status": "FEASIBILITY_ONLY_NOT_ACQUIRED",
        "irrigation_mask_status": "NOT_AVAILABLE",
        **page,
    }


@router.get("/soil-moisture/data-quality")
async def get_drought_soil_moisture_data_quality(
    connection: Database,
    ssmi_baseline_id: str = Query(SSMI_BASELINE_ROOT_ZONE_ID),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["ssmi_baseline_id = :bid"]
    params: dict[str, object] = {"bid": ssmi_baseline_id}
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_ssmi_results {where}",
        f"SELECT ssmi_result_id, ssmi_baseline_id, window_months, eligible_cells, excluded_cells, "
        f"successful_fits, failed_fits, valid_reference_values, valid_evaluation_values, "
        f"below_ref_min_eval_count, above_ref_max_eval_count "
        f"FROM drought.drought_ssmi_results {where} ORDER BY window_months LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"genuine_low_moisture_extremes_preserved": True, **page}


@router.get("/soil-moisture/map/layers")
async def get_drought_soil_moisture_map_layers(
    connection: Database,
) -> dict[str, object]:
    cnt = await _count_drought_table(connection, "drought_ssmi_baselines")
    return {
        "database_status": _db_status(cnt),
        "persisted_ssmi_baselines": cnt,
        "layers": [
            {
                "layer_id": "drought_sm_provinces_81",
                "endpoint": "/api/v1/drought/soil-moisture/provinces",
                "type": "PROVINCE_SSMI_SUMMARY",
                "is_tile_endpoint": False,
            },
            {
                "layer_id": "drought_sm_basins_115",
                "endpoint": "/api/v1/drought/soil-moisture/basins",
                "type": "HYDROBASIN_L6_SSMI_SUMMARY",
                "is_tile_endpoint": False,
            },
        ],
        "official_agricultural_drought_declaration": False,
    }


# ---------------------------------------------------------------------------
# DROUGHT-5: 14 Read-Only Satellite Vegetation Stress Endpoints (Total: 104)
# ---------------------------------------------------------------------------


@router.get("/vegetation/products")
async def get_drought_vegetation_products(connection: Database) -> dict[str, object]:
    cnt = await _count_drought_table(connection, "drought_satellite_products")
    return {
        "database_status": _db_status(cnt),
        "persisted_products": cnt,
        "products": list(SATELLITE_PRODUCT_REGISTRY),
        "earthdata_auth_status": "AUTH_REQUIRED",
        "method_fingerprint": compute_dr5_method_fingerprint(),
        **DROUGHT5_IMMUTABLE_STATUS,
    }


@router.get("/vegetation/coverage")
async def get_drought_vegetation_coverage(
    connection: Database,
    include_synthetic: bool = Query(False),
) -> dict[str, object]:
    where = "WHERE is_synthetic = FALSE" if not include_synthetic else ""
    vi_cnt = int(
        (
            await connection.execute(
                text(
                    f"SELECT COUNT(*) FROM drought.drought_satellite_vi_observations {where}"
                )
            )
        ).scalar_one()
    )
    lst_cnt = int(
        (
            await connection.execute(
                text(
                    f"SELECT COUNT(*) FROM drought.drought_satellite_lst_observations {where}"
                )
            )
        ).scalar_one()
    )
    return {
        "database_status": _db_status(vi_cnt + lst_cnt),
        "persisted_vi_observations": vi_cnt,
        "persisted_lst_observations": lst_cnt,
        "satellite_coverage_scope": "PILOT_5_TURKIYE_AGROCLIMATIC_REGIONS_REAL_MODIS_C61",
        "national_wall_to_wall_modis_cmg_status": "AUTH_REQUIRED_NOT_ACQUIRED",
        "era5_land_evaporative_fraction_scope": "NATIONAL_TURKIYE_8258_CELLS_EXPLORATORY",
        "satellite_reference_period": "2001-2020",
        "climate_reference_period_separate": "1991-2020",
        **DROUGHT5_IMMUTABLE_STATUS,
    }


@router.get("/vegetation/vi-observations")
async def get_drought_vegetation_vi_observations(
    connection: Database,
    region_id: str | None = Query(None),
    obs_year: int | None = Query(None, ge=2000, le=2100),
    obs_month: int | None = Query(None, ge=1, le=12),
    revision_tag: str = Query("V1"),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["revision_tag = :rev", "is_active = TRUE"]
    params: dict[str, object] = {"rev": revision_tag}
    if region_id is not None:
        clauses.append("region_id = :rid")
        params["rid"] = region_id
    if obs_year is not None:
        clauses.append("obs_year = :yr")
        params["yr"] = obs_year
    if obs_month is not None:
        clauses.append("obs_month = :mo")
        params["mo"] = obs_month
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_satellite_vi_observations {where}",
        f"SELECT id, region_id, product_id, obs_year, obs_month, stac_item_id, ndvi_mean, "
        f"evi_mean, valid_pixel_fraction, cloudy_pixel_fraction, snow_ice_pixel_fraction, "
        f"negative_valid_ndvi_count, qa_status, artifact_sha256, revision_tag "
        f"FROM drought.drought_satellite_vi_observations {where} "
        f"ORDER BY region_id, obs_year, obs_month LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"overview_interpolation_prohibited": True, **page}


@router.get("/vegetation/lst-observations")
async def get_drought_vegetation_lst_observations(
    connection: Database,
    region_id: str | None = Query(None),
    obs_year: int | None = Query(None, ge=2000, le=2100),
    obs_month: int | None = Query(None, ge=1, le=12),
    revision_tag: str = Query("V1"),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["revision_tag = :rev", "is_active = TRUE"]
    params: dict[str, object] = {"rev": revision_tag}
    if region_id is not None:
        clauses.append("region_id = :rid")
        params["rid"] = region_id
    if obs_year is not None:
        clauses.append("obs_year = :yr")
        params["yr"] = obs_year
    if obs_month is not None:
        clauses.append("obs_month = :mo")
        params["mo"] = obs_month
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_satellite_lst_observations {where}",
        f"SELECT id, region_id, product_id, obs_year, obs_month, stac_item_id, "
        f"lst_day_c_mean, lst_night_c_mean, day_valid_fraction, night_valid_fraction, "
        f"cloud_not_produced_fraction, not_equivalent_to_t2m, qa_status, artifact_sha256 "
        f"FROM drought.drought_satellite_lst_observations {where} "
        f"ORDER BY region_id, obs_year, obs_month LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "day_and_night_strictly_separate": True,
        "not_equivalent_to_era5_t2m": True,
        **page,
    }


@router.get("/vegetation/climatology")
async def get_drought_vegetation_climatology(
    connection: Database,
    baseline_id: str = Query(DROUGHT5_BASELINE_ID),
    region_id: str | None = Query(None),
    variable_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["baseline_id = :bid", "is_active = TRUE"]
    params: dict[str, object] = {"bid": baseline_id}
    if region_id is not None:
        clauses.append("region_id = :rid")
        params["rid"] = region_id
    if variable_id is not None:
        clauses.append("variable_id = :vid")
        params["vid"] = variable_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_vegetation_climatology {where}",
        f"SELECT id, baseline_id, region_id, variable_id, calendar_month, ref_start_year, "
        f"ref_end_year, sample_count, mean_value, median_value, std_value, min_value, "
        f"max_value, p10_value, p50_value, p90_value, status, canonical_param_sha256 "
        f"FROM drought.drought_vegetation_climatology {where} "
        f"ORDER BY region_id, variable_id, calendar_month LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "satellite_reference_period": "2001-2020",
        "evaluation_2021_2025_excluded": True,
        "separate_from_1991_2020_climate_baseline": True,
        **page,
    }


@router.get("/vegetation/indices")
async def get_drought_vegetation_indices(
    connection: Database,
    baseline_id: str = Query(DROUGHT5_BASELINE_ID),
    region_id: str | None = Query(None),
    period_role: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["baseline_id = :bid", "is_active = TRUE"]
    params: dict[str, object] = {"bid": baseline_id}
    if region_id is not None:
        clauses.append("region_id = :rid")
        params["rid"] = region_id
    if period_role is not None:
        clauses.append("period_role = :pr")
        params["pr"] = period_role
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_vegetation_stress_indices {where}",
        f"SELECT id, baseline_id, region_id, obs_year, obs_month, period_role, "
        f"vci_raw, vci_bounded, vci_status, tci_day_raw, tci_day_bounded, tci_day_status, "
        f"tci_night_raw, tci_night_bounded, tci_night_status, vhi_day_bounded, vhi_alpha, "
        f"vhi_severity_class, energy_limited_caveat, ndvi_anomaly, ndvi_percentile "
        f"FROM drought.drought_vegetation_stress_indices {where} "
        f"ORDER BY region_id, obs_year, obs_month LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "method_version": DROUGHT5_METHOD_VERSION,
        "vhi_exploratory_alpha": 0.5,
        **DROUGHT5_IMMUTABLE_STATUS,
        **page,
    }


@router.get("/vegetation/vci")
async def get_drought_vegetation_vci(
    connection: Database,
    baseline_id: str = Query(DROUGHT5_BASELINE_ID),
    region_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["baseline_id = :bid", "is_active = TRUE"]
    params: dict[str, object] = {"bid": baseline_id}
    if region_id is not None:
        clauses.append("region_id = :rid")
        params["rid"] = region_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_vegetation_stress_indices {where}",
        f"SELECT id, region_id, obs_year, obs_month, period_role, vci_raw, vci_bounded, vci_status "
        f"FROM drought.drought_vegetation_stress_indices {where} "
        f"ORDER BY region_id, obs_year, obs_month LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"raw_and_bounded_separated": True, **page}


@router.get("/vegetation/tci")
async def get_drought_vegetation_tci(
    connection: Database,
    baseline_id: str = Query(DROUGHT5_BASELINE_ID),
    region_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["baseline_id = :bid", "is_active = TRUE"]
    params: dict[str, object] = {"bid": baseline_id}
    if region_id is not None:
        clauses.append("region_id = :rid")
        params["rid"] = region_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_vegetation_stress_indices {where}",
        f"SELECT id, region_id, obs_year, obs_month, period_role, tci_day_raw, tci_day_bounded, "
        f"tci_day_status, tci_night_raw, tci_night_bounded, tci_night_status "
        f"FROM drought.drought_vegetation_stress_indices {where} "
        f"ORDER BY region_id, obs_year, obs_month LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"day_and_night_tci_separate": True, **page}


@router.get("/vegetation/vhi")
async def get_drought_vegetation_vhi(
    connection: Database,
    baseline_id: str = Query(DROUGHT5_BASELINE_ID),
    region_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["baseline_id = :bid", "is_active = TRUE"]
    params: dict[str, object] = {"bid": baseline_id}
    if region_id is not None:
        clauses.append("region_id = :rid")
        params["rid"] = region_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_vegetation_stress_indices {where}",
        f"SELECT id, region_id, obs_year, obs_month, period_role, vhi_day_bounded, vhi_alpha, "
        f"vhi_severity_class, energy_limited_caveat "
        f"FROM drought.drought_vegetation_stress_indices {where} "
        f"ORDER BY region_id, obs_year, obs_month LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "vhi_exploratory_alpha": 0.5,
        "missing_component_returns_null": True,
        **DROUGHT5_IMMUTABLE_STATUS,
        **page,
    }


@router.get("/vegetation/land-cover")
async def get_drought_vegetation_land_cover(
    connection: Database,
    region_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses: list[str] = []
    params: dict[str, object] = {}
    if region_id is not None:
        clauses.append("region_id = :rid")
        params["rid"] = region_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_land_cover_fractions {where}",
        f"SELECT id, region_id, source_product_id, epoch_year, cropland_fraction, "
        f"forest_fraction, grassland_fraction, shrubland_fraction, urban_fraction, "
        f"water_fraction, bare_fraction, unknown_fraction, irrigation_distinction_status, "
        f"artifact_sha256 "
        f"FROM drought.drought_land_cover_fractions {where} "
        f"ORDER BY region_id LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "source_license": "CC-BY-4.0",
        "irrigation_distinction_status": "NOT_AVAILABLE_IN_ESA_WORLDCOVER",
        "corine_2018_status": "FEASIBILITY_ONLY_NOT_ACQUIRED",
        **page,
    }


@router.get("/vegetation/evaporative-stress")
async def get_drought_vegetation_evaporative_stress(
    connection: Database,
    spatial_entity_type: str | None = Query(None),
    spatial_entity_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["is_active = TRUE"]
    params: dict[str, object] = {}
    if spatial_entity_type is not None:
        clauses.append("spatial_entity_type = :setype")
        params["setype"] = spatial_entity_type
    if spatial_entity_id is not None:
        clauses.append("spatial_entity_id = :seid")
        params["seid"] = spatial_entity_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_evaporative_stress_exploratory {where}",
        f"SELECT id, spatial_entity_type, spatial_entity_id, obs_year, obs_month, "
        f"evap_fraction_mean, evap_fraction_anomaly, valid_area_km2, not_standard_alexi_esi "
        f"FROM drought.drought_evaporative_stress_exploratory {where} "
        f"ORDER BY spatial_entity_type, spatial_entity_id, obs_year, obs_month "
        f"LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "indicator_id": "ERA5_LAND_EVAPORATIVE_FRACTION_EXPLORATORY",
        "not_standard_nasa_usda_alexi_esi": True,
        "nasa_usda_alexi_esi_status": "FEASIBILITY_ONLY_AUTH_OR_EXTERNAL_PORTAL_REQUIRED",
        **page,
    }


@router.get("/vegetation/episodes")
async def get_drought_vegetation_episodes(
    connection: Database,
    region_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["is_active = TRUE"]
    params: dict[str, object] = {}
    if region_id is not None:
        clauses.append("region_id = :rid")
        params["rid"] = region_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_vegetation_stress_episodes {where}",
        f"SELECT id, region_id, indicator_id, start_year, start_month, end_year, end_month, "
        f"min_index_value, censoring_status, severity_class "
        f"FROM drought.drought_vegetation_stress_episodes {where} "
        f"ORDER BY region_id, start_year, start_month LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "episode_category": "RESEARCH_VEGETATION_STRESS_EPISODE",
        **DROUGHT5_IMMUTABLE_STATUS,
        **page,
    }


@router.get("/vegetation/cross-indicator")
async def get_drought_vegetation_cross_indicator(
    connection: Database,
    region_id: str | None = Query(None),
    driver_indicator: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["is_active = TRUE"]
    params: dict[str, object] = {}
    if region_id is not None:
        clauses.append("region_id = :rid")
        params["rid"] = region_id
    if driver_indicator is not None:
        clauses.append("driver_indicator = :drv")
        params["drv"] = driver_indicator
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_vegetation_cross_indicator {where}",
        f"SELECT id, region_id, calendar_month, driver_indicator, target_indicator, "
        f"ref_selected_lag_months, ref_pearson_r, eval_pearson_r_at_fixed_lag, "
        f"ref_sample_count, eval_sample_count, exploratory_only "
        f"FROM drought.drought_vegetation_cross_indicator {where} "
        f"ORDER BY region_id, calendar_month, driver_indicator LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"exploratory_only": True, "fixed_reference_lag_enforced": True, **page}


@router.get("/vegetation/limitations")
async def get_drought_vegetation_limitations(connection: Database) -> dict[str, object]:
    cnt = await _count_drought_table(connection, "drought_vegetation_climatology")
    return {
        "database_status": _db_status(cnt),
        "cross_hazard_handoff_contracts": list(CROSS_HAZARD_HANDOFF_CONTRACTS),
        "limitations": [
            "NASA Earthdata Login is absent (AUTH_REQUIRED); MOD13C2/MOD11C3 0.05 deg national monthly CMGs and NASA/USDA ALEXI ESI are NOT acquired.",
            "Real NASA Terra MODIS C6.1 (MOD13A1 500m VI + MOD11A2 1km LST) and ESA WorldCover 2021 10m were acquired via Microsoft Planetary Computer open SAS COGs for 5 representative Türkiye agro-climatic pilot regions, NOT wall-to-wall 81 provinces.",
            "COG overviews on Planetary Computer MODIS assets corrupt categorical QA bitmasks and valid-range bounds; native-resolution reads only are enforced.",
            "Satellite reference period is 2001-2020 (N<=20), strictly separate from 1991-2020 ERA5-Land climate baselines (N=30).",
            "VHI uses exploratory alpha=0.5 weighting and is explicitly caveated in cold/energy-limited regimes (winter, high elevation, humid Black Sea).",
            "MODIS LST Day/Night is radiometric skin temperature and is NOT equivalent to ERA5-Land 2m air temperature (t2m).",
            "ESA WorldCover 2021 (CC-BY-4.0) does NOT separate irrigated vs rainfed cropland (irrigation_distinction_status=NOT_AVAILABLE_IN_ESA_WORLDCOVER).",
            "ERA5_LAND_EVAPORATIVE_FRACTION_EXPLORATORY (E/ET0) is NOT standard satellite NASA/USDA ALEXI ESI.",
            "No crop yield prediction, crop loss estimation, ML model training, or official/operational drought declarations.",
        ],
        **DROUGHT5_IMMUTABLE_STATUS,
    }


# ---------------------------------------------------------------------------
# DROUGHT-6: 22 Read-Only Hydrological Drought, Snow & Groundwater Endpoints
# Total Drought Read-Only GET Routes: 104 + 22 = 126
# ---------------------------------------------------------------------------


@router.get("/hydrological/sources")
async def get_drought_hydrological_sources(connection: Database) -> dict[str, object]:
    cnt = await _count_drought_table(connection, "drought_hydrological_sources")
    return {
        "database_status": _db_status(cnt),
        "persisted_sources": cnt,
        "taxonomy_concepts": list(HYDROLOGICAL_CONCEPT_TAXONOMY),
        "sources": list(HYDROLOGICAL_SOURCE_REGISTRY),
        "method_fingerprint": compute_dr6_method_fingerprint(),
        **IMMUTABLE_HYDROLOGICAL_STATUS,
    }


@router.get("/hydrological/coverage")
async def get_drought_hydrological_coverage(
    connection: Database,
    include_synthetic: bool = Query(False),
) -> dict[str, object]:
    where = "WHERE is_synthetic = FALSE" if not include_synthetic else ""
    ro_cnt = int(
        (
            await connection.execute(
                text(
                    f"SELECT COUNT(*) FROM drought.drought_runoff_observations {where}"
                )
            )
        ).scalar_one()
    )
    sw_cnt = int(
        (
            await connection.execute(
                text(
                    f"SELECT COUNT(*) FROM drought.drought_surface_water_observations {where}"
                )
            )
        ).scalar_one()
    )
    return {
        "database_status": _db_status(ro_cnt + sw_cnt),
        "persisted_runoff_observations": ro_cnt,
        "persisted_surface_water_observations": sw_cnt,
        "official_25_sygm_basin_geometry": "OFFICIAL_BASIN_GEOMETRY_NOT_ACQUIRED",
        "research_subbasins": "115_HYDROBASINS_EU_L6_SEPARATE_FROM_OFFICIAL_25",
        "transboundary_scope_note": "TURKIYE_CLIPPED_PORTION_NOT_FULL_TRANSBOUNDARY_CATCHMENT",
        **IMMUTABLE_HYDROLOGICAL_STATUS,
    }


@router.get("/hydrological/runoff/timeseries")
async def get_drought_hydrological_runoff_timeseries(
    connection: Database,
    entity_type: str | None = Query(None),
    entity_id: str | None = Query(None),
    revision_tag: str = Query("V1"),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["revision_tag = :rev", "is_active = TRUE"]
    params: dict[str, object] = {"rev": revision_tag}
    if entity_type is not None:
        clauses.append("entity_type = :et")
        params["et"] = entity_type
    if entity_id is not None:
        clauses.append("entity_id = :eid")
        params["eid"] = entity_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_runoff_observations {where}",
        f"SELECT id, source_id, entity_type, entity_id, obs_year, obs_month, ro_mm, "
        f"sro_mm, ssro_mm, runoff_volume_m3, partition_residual_mm, "
        f"is_routed_outlet_discharge, qc_status "
        f"FROM drought.drought_runoff_observations {where} "
        f"ORDER BY entity_id, obs_year, obs_month LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"runoff_is_not_routed_river_discharge": True, **page}


@router.get("/hydrological/runoff/climatology")
async def get_drought_hydrological_runoff_climatology(
    connection: Database,
    baseline_id: str = Query(SRI_BASELINE_EMPIRICAL_ID),
    entity_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["baseline_id = :bid", "is_active = TRUE"]
    params: dict[str, object] = {"bid": baseline_id}
    if entity_id is not None:
        clauses.append("entity_id = :eid")
        params["eid"] = entity_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_runoff_climatology {where}",
        f"SELECT id, baseline_id, entity_type, entity_id, calendar_month, ref_start_year, "
        f"ref_end_year, sample_count, mean_ro_mm, median_ro_mm, std_ro_mm, zero_fraction, "
        f"canonical_param_sha256 FROM drought.drought_runoff_climatology {where} "
        f"ORDER BY entity_id, calendar_month LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"reference_period": "1991-2020", "evaluation_excluded": True, **page}


@router.get("/hydrological/runoff/anomalies")
async def get_drought_hydrological_runoff_anomalies(
    connection: Database,
    entity_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["is_active = TRUE"]
    params: dict[str, object] = {}
    if entity_id is not None:
        clauses.append("entity_id = :eid")
        params["eid"] = entity_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_runoff_observations {where}",
        f"SELECT id, entity_type, entity_id, obs_year, obs_month, ro_mm, runoff_volume_m3, "
        f"qc_status FROM drought.drought_runoff_observations {where} "
        f"ORDER BY entity_id, obs_year, obs_month LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"negative_runoff_not_auto_zeroed": True, **page}


@router.get("/hydrological/sri/baselines")
async def get_drought_hydrological_sri_baselines(
    connection: Database,
) -> dict[str, object]:
    cnt = await _count_drought_table(connection, "drought_runoff_climatology")
    return {
        "database_status": _db_status(cnt),
        "persisted_climatology_rows": cnt,
        "empirical_baseline_id": SRI_BASELINE_EMPIRICAL_ID,
        "gamma_baseline_id": SRI_BASELINE_GAMMA_ID,
        "supported_windows": list(SRI_WINDOWS_MONTHS),
        **IMMUTABLE_HYDROLOGICAL_STATUS,
    }


@router.get("/hydrological/sri/timeseries")
async def get_drought_hydrological_sri_timeseries(
    connection: Database,
    baseline_id: str = Query(SRI_BASELINE_EMPIRICAL_ID),
    entity_id: str | None = Query(None),
    window_months: int | None = Query(None, ge=1, le=24),
    aggregation_approach: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["baseline_id = :bid", "is_active = TRUE"]
    params: dict[str, object] = {"bid": baseline_id}
    if entity_id is not None:
        clauses.append("entity_id = :eid")
        params["eid"] = entity_id
    if window_months is not None:
        clauses.append("window_months = :wm")
        params["wm"] = window_months
    if aggregation_approach is not None:
        clauses.append("aggregation_approach = :agg")
        params["agg"] = aggregation_approach
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_sri_results {where}",
        f"SELECT id, baseline_id, method_version, aggregation_approach, entity_type, "
        f"entity_id, window_months, obs_year, obs_month, sri_value, tail_status, "
        f"valid_area_km2 FROM drought.drought_sri_results {where} "
        f"ORDER BY entity_id, obs_year, obs_month LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"sri_is_not_streamflow_ssi": True, **page}


@router.get("/hydrological/streamflow/points")
async def get_drought_hydrological_streamflow_points(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE is_synthetic = FALSE" if not include_synthetic else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_river_network_points {where}",
        f"SELECT point_id, river_name, basin_name, source_id, lat, lon, "
        f"upstream_area_km2, turkiye_internal_area_km2, is_transboundary, access_status "
        f"FROM drought.drought_river_network_points {where} "
        f"ORDER BY point_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {
        "glofas_status": "CATALOGUE_VERIFIED_EWDS_SEPARATE_AUTH_OR_TERMS_REQUIRED",
        "dsi_gauge_status": "NOT_ACQUIRED_LICENSE_REVIEW_REQUIRED",
        **page,
    }


@router.get("/hydrological/streamflow/timeseries")
async def get_drought_hydrological_streamflow_timeseries(
    connection: Database,
    point_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["is_active = TRUE"]
    params: dict[str, object] = {}
    if point_id is not None:
        clauses.append("point_id = :pid")
        params["pid"] = point_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_streamflow_observations {where}",
        f"SELECT id, point_id, obs_year, obs_month, mean_discharge_m3_s, "
        f"monthly_volume_mcm, daily_completeness, is_in_situ_dsi_gauge "
        f"FROM drought.drought_streamflow_observations {where} "
        f"ORDER BY point_id, obs_year, obs_month LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"units": "m3/s", "never_averaged_over_province_area": True, **page}


@router.get("/hydrological/ssi")
async def get_drought_hydrological_ssi(
    connection: Database,
    point_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["is_active = TRUE"]
    params: dict[str, object] = {}
    if point_id is not None:
        clauses.append("point_id = :pid")
        params["pid"] = point_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_ssi_results {where}",
        f"SELECT id, point_id, window_months, obs_year, obs_month, ssi_value, "
        f"low_flow_percentile, readiness_status FROM drought.drought_ssi_results {where} "
        f"ORDER BY point_id, obs_year, obs_month LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"ssi_requires_verified_long_streamflow_record": True, **page}


@router.get("/hydrological/snow/swe")
async def get_drought_hydrological_snow_swe(
    connection: Database,
    entity_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["is_active = TRUE"]
    params: dict[str, object] = {}
    if entity_id is not None:
        clauses.append("entity_id = :eid")
        params["eid"] = entity_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_snow_storage_research {where}",
        f"SELECT id, entity_type, entity_id, obs_year, obs_month, swe_mm_we, "
        f"physical_snow_depth_m, snowfall_mm_we, snowmelt_mm_we "
        f"FROM drought.drought_snow_storage_research {where} "
        f"ORDER BY entity_id, obs_year, obs_month LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "swe_is_state_not_flux": True,
        "swe_distinct_from_physical_depth": True,
        **page,
    }


@router.get("/hydrological/snow/cover")
async def get_drought_hydrological_snow_cover(
    connection: Database,
    entity_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["is_active = TRUE"]
    params: dict[str, object] = {}
    if entity_id is not None:
        clauses.append("entity_id = :eid")
        params["eid"] = entity_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_snow_storage_research {where}",
        f"SELECT id, entity_type, entity_id, obs_year, obs_month, snow_cover_fraction "
        f"FROM drought.drought_snow_storage_research {where} "
        f"ORDER BY entity_id, obs_year, obs_month LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"snow_cover_unit": "fraction_0_to_1", **page}


@router.get("/hydrological/snow/drought")
async def get_drought_hydrological_snow_drought(
    connection: Database,
    entity_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["is_active = TRUE"]
    params: dict[str, object] = {}
    if entity_id is not None:
        clauses.append("entity_id = :eid")
        params["eid"] = entity_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_snow_storage_research {where}",
        f"SELECT id, entity_type, entity_id, obs_year, obs_month, swe_mm_we, "
        f"snow_drought_mechanism FROM drought.drought_snow_storage_research {where} "
        f"ORDER BY entity_id, obs_year, obs_month LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"warm_vs_dry_snow_drought_separated": True, **page}


@router.get("/hydrological/surface-water")
async def get_drought_hydrological_surface_water(
    connection: Database,
    roi_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses: list[str] = []
    params: dict[str, object] = {}
    if roi_id is not None:
        clauses.append("roi_id = :rid")
        params["rid"] = roi_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_surface_water_observations {where}",
        f"SELECT id, roi_id, roi_name, source_id, total_roi_area_km2, "
        f"valid_observation_area_km2, water_classified_area_km2, permanent_water_area_km2, "
        f"seasonal_water_area_km2, no_observation_area_km2, reservoir_storage_volume_status, "
        f"artifact_sha256 FROM drought.drought_surface_water_observations {where} "
        f"ORDER BY roi_id LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "reservoir_storage_volume_status": "INSUFFICIENT_INPUTS",
        **IMMUTABLE_HYDROLOGICAL_STATUS,
        **page,
    }


@router.get("/hydrological/tws")
async def get_drought_hydrological_tws(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE is_synthetic = FALSE" if not include_synthetic else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_tws_research_records {where}",
        f"SELECT id, source_id, obs_year, obs_month, tws_anomaly_cm_we, uncertainty_cm_we, "
        f"not_direct_groundwater, access_status "
        f"FROM drought.drought_tws_research_records {where} "
        f"ORDER BY obs_year, obs_month LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {
        "grace_access_status": "AUTH_REQUIRED",
        "tws_is_not_direct_groundwater": True,
        "never_downscaled_to_81_provinces": True,
        **page,
    }


@router.get("/hydrological/groundwater/readiness")
async def get_drought_hydrological_groundwater_readiness(
    connection: Database,
) -> dict[str, object]:
    cnt = await _count_drought_table(connection, "drought_groundwater_readiness")
    return {
        "database_status": _db_status(cnt),
        "persisted_readiness_rows": cnt,
        "groundwater_storage_derivation": "INSUFFICIENT_INPUTS_GRACE_AUTH_REQUIRED",
        "dsi_groundwater_wells": "NOT_ACQUIRED_LICENSE_REVIEW_REQUIRED",
        "subsurface_runoff_is_not_groundwater_recharge": True,
        **IMMUTABLE_HYDROLOGICAL_STATUS,
    }


@router.get("/hydrological/episodes")
async def get_drought_hydrological_episodes(
    connection: Database,
    entity_id: str | None = Query(None),
    indicator_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["is_active = TRUE"]
    params: dict[str, object] = {}
    if entity_id is not None:
        clauses.append("entity_id = :eid")
        params["eid"] = entity_id
    if indicator_id is not None:
        clauses.append("indicator_id = :iid")
        params["iid"] = indicator_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_hydrological_episodes {where}",
        f"SELECT id, entity_type, entity_id, indicator_id, baseline_id, start_year, "
        f"start_month, end_year, end_month, duration_months, min_index_value, "
        f"cumulative_severity, left_censored, right_censored, recovery_confirmed "
        f"FROM drought.drought_hydrological_episodes {where} "
        f"ORDER BY start_year, start_month LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {**IMMUTABLE_HYDROLOGICAL_STATUS, **page}


@router.get("/hydrological/provinces")
async def get_drought_hydrological_provinces(
    connection: Database,
    entity_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["entity_type = 'PROVINCE'", "is_active = TRUE"]
    params: dict[str, object] = {}
    if entity_id is not None:
        clauses.append("entity_id = :eid")
        params["eid"] = entity_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_hydrological_spatial_summaries {where}",
        f"SELECT id, entity_id, obs_year, obs_month, total_target_area_km2, "
        f"valid_data_area_km2, ro_mm, runoff_volume_mcm, sri_12_cell_weighted, "
        f"sri_12_aggregated_runoff, swe_mm_we "
        f"FROM drought.drought_hydrological_spatial_summaries {where} "
        f"ORDER BY entity_id, obs_year, obs_month LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"administrative_layer": "81_PROVINCES_REUSED", **page}


@router.get("/hydrological/basins")
async def get_drought_hydrological_basins(
    connection: Database,
    entity_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["entity_type = 'HYDROBASIN_L6'", "is_active = TRUE"]
    params: dict[str, object] = {}
    if entity_id is not None:
        clauses.append("entity_id = :eid")
        params["eid"] = entity_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_hydrological_spatial_summaries {where}",
        f"SELECT id, entity_id, obs_year, obs_month, total_target_area_km2, "
        f"valid_data_area_km2, ro_mm, runoff_volume_mcm, sri_12_cell_weighted, "
        f"sri_12_aggregated_runoff, swe_mm_we "
        f"FROM drought.drought_hydrological_spatial_summaries {where} "
        f"ORDER BY entity_id, obs_year, obs_month LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "basin_layer": "HYDROBASINS_EU_L6_RESEARCH_SUBBASINS",
        "not_official_25_sygm_basins": True,
        **page,
    }


@router.get("/hydrological/propagation")
async def get_drought_hydrological_propagation(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["is_active = TRUE"]
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_hydrological_propagation {where}",
        f"SELECT id, driver_indicator, target_indicator, ref_selected_lag_months, "
        f"ref_pearson_r, eval_pearson_r_at_fixed_lag, ref_sample_count, "
        f"eval_sample_count, exploratory_only "
        f"FROM drought.drought_hydrological_propagation {where} "
        f"ORDER BY driver_indicator, target_indicator LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {"exploratory_only": True, "causal_claim": False, **page}


@router.get("/hydrological/data-quality")
async def get_drought_hydrological_data_quality(
    connection: Database,
) -> dict[str, object]:
    cnt = await _count_drought_table(connection, "drought_sri_results")
    return {
        "database_status": _db_status(cnt),
        "persisted_sri_results": cnt,
        "ecmwf_known_issue_202209_202402_repaired_00utc": True,
        "cross_hazard_handoffs": list(CROSS_HAZARD_HYDROLOGICAL_HANDOFFS),
        "phase": DROUGHT6_PHASE_ID,
        **IMMUTABLE_HYDROLOGICAL_STATUS,
    }


@router.get("/hydrological/map/layers")
async def get_drought_hydrological_map_layers(
    connection: Database,
) -> dict[str, object]:
    cnt = await _count_drought_table(
        connection, "drought_hydrological_spatial_summaries"
    )
    return {
        "database_status": _db_status(cnt),
        "persisted_spatial_summaries": cnt,
        "layers": [
            {
                "layer_id": "drought_hydro_provinces_81",
                "endpoint": "/api/v1/drought/hydrological/provinces",
                "type": "PROVINCE_SRI_SWE_SUMMARY",
                "is_tile_endpoint": False,
            },
            {
                "layer_id": "drought_hydro_basins_115",
                "endpoint": "/api/v1/drought/hydrological/basins",
                "type": "HYDROBASIN_L6_SRI_RUNOFF_VOLUME_SUMMARY",
                "is_tile_endpoint": False,
            },
            {
                "layer_id": "drought_hydro_surface_water_5_rois",
                "endpoint": "/api/v1/drought/hydrological/surface-water",
                "type": "JRC_GSW_30M_PILOT_EXTENT",
                "is_tile_endpoint": False,
            },
        ],
        **IMMUTABLE_HYDROLOGICAL_STATUS,
    }


# ============================================================================
# DROUGHT-7: National Compound Drought, Flash Drought & Multi-Indicator (20 GET)
# ============================================================================


@router.get("/compound/indicators")
async def get_drought_compound_indicators(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE is_synthetic = FALSE" if not include_synthetic else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_compound_indicator_registry {where}",
        f"SELECT indicator_id, domain, source_phase, baseline_period, evaluation_period, "
        f"sign_convention, drought_threshold, spatial_coverage, shared_input_group, artifact_sha256 "
        f"FROM drought.drought_compound_indicator_registry {where} "
        f"ORDER BY indicator_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {
        "registry_catalog": list(MULTI_INDICATOR_REGISTRY),
        "modis_baseline_separate_2001_2020": True,
        **IMMUTABLE_DR7_STATUS,
        **page,
    }


@router.get("/compound/state")
async def get_drought_compound_state(
    connection: Database,
    entity_type: str = Query("NATIONAL"),
    entity_id: str | None = Query(None),
    window_months: int = Query(3, ge=1, le=24),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["entity_type = :et", "window_months = :wm"]
    params: dict[str, object] = {"et": entity_type, "wm": window_months}
    if entity_id is not None:
        clauses.append("entity_id = :eid")
        params["eid"] = entity_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_compound_state_series {where}",
        f"SELECT record_id, entity_type, entity_id, ym, period_role, window_months, "
        f"spi_value, spei_value, ssmi_value, sri_value, t2m_anomaly_c, compound_state, "
        f"completeness_status, active_domain_count, hot_stress_flag, spi_spei_disagreement, "
        f"exploratory_domain_balanced_stress_score, silent_reweighting_applied "
        f"FROM drought.drought_compound_state_series {where} "
        f"ORDER BY ym DESC LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"silent_reweighting_prohibited": True, **IMMUTABLE_DR7_STATUS, **page}


@router.get("/compound/timeseries")
async def get_drought_compound_timeseries(
    connection: Database,
    entity_type: str = Query("NATIONAL"),
    entity_id: str = Query("TURKIYE"),
    window_months: int = Query(3, ge=1, le=24),
    period_role: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["entity_type = :et", "entity_id = :eid", "window_months = :wm"]
    params: dict[str, object] = {
        "et": entity_type,
        "eid": entity_id,
        "wm": window_months,
    }
    if period_role is not None:
        clauses.append("period_role = :pr")
        params["pr"] = period_role
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_compound_state_series {where}",
        f"SELECT ym, period_role, spi_value, spei_value, ssmi_value, sri_value, "
        f"t2m_anomaly_c, compound_state, active_domain_count, hot_stress_flag, "
        f"exploratory_domain_balanced_stress_score "
        f"FROM drought.drought_compound_state_series {where} "
        f"ORDER BY ym ASC LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"entity_id": entity_id, **IMMUTABLE_DR7_STATUS, **page}


@router.get("/compound/agreement")
async def get_drought_compound_agreement(
    connection: Database,
    window_months: int = Query(3, ge=1, le=24),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["window_months = :wm", "active_domain_count >= 2"]
    params: dict[str, object] = {"wm": window_months}
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_compound_state_series {where}",
        f"SELECT entity_type, entity_id, ym, period_role, compound_state, "
        f"active_domain_count, spi_value, spei_value, ssmi_value, sri_value "
        f"FROM drought.drought_compound_state_series {where} "
        f"ORDER BY ym DESC LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "correlated_spi_spei_double_counting_guarded": True,
        **IMMUTABLE_DR7_STATUS,
        **page,
    }


@router.get("/compound/disagreement")
async def get_drought_compound_disagreement(
    connection: Database,
    window_months: int = Query(3, ge=1, le=24),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["window_months = :wm", "spi_spei_disagreement = TRUE"]
    params: dict[str, object] = {"wm": window_months}
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_compound_state_series {where}",
        f"SELECT entity_type, entity_id, ym, period_role, spi_value, spei_value, "
        f"ssmi_value, sri_value, t2m_anomaly_c, compound_state "
        f"FROM drought.drought_compound_state_series {where} "
        f"ORDER BY ym DESC LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"focus": "SPI_VS_SPEI_EVAPORATIVE_DEMAND_DISAGREEMENT", **page}


@router.get("/compound/sensitivity")
async def get_drought_compound_sensitivity(
    connection: Database,
    window_months: int | None = Query(None, ge=1, le=24),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses: list[str] = []
    params: dict[str, object] = {}
    if window_months is not None:
        clauses.append("window_months = :wm")
        params["wm"] = window_months
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_compound_sensitivity_runs {where}",
        f"SELECT run_id, entity_type, entity_id, window_months, period_role, valid_samples, "
        f"mean_abs_diff_equal4_vs_domain3, max_abs_diff_equal4_vs_domain3, "
        f"corr_equal4_vs_domain3, pct_ge_1_equal4, pct_ge_1_domain3, "
        f"pct_ge_1_no_spi, pct_ge_1_no_spei, method_artifact_sha256 "
        f"FROM drought.drought_compound_sensitivity_runs {where} "
        f"ORDER BY run_id LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"exploratory_composite_only": True, **IMMUTABLE_DR7_STATUS, **page}


@router.get("/compound/provinces")
async def get_drought_compound_provinces(
    connection: Database,
    window_months: int = Query(3, ge=1, le=24),
    period_role: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["entity_type = 'PROVINCE'", "window_months = :wm"]
    params: dict[str, object] = {"wm": window_months}
    if period_role is not None:
        clauses.append("period_role = :pr")
        params["pr"] = period_role
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_compound_spatial_summaries {where}",
        f"SELECT entity_id, entity_name, period_role, window_months, valid_data_area_km2, "
        f"triple_drought_month_pct, dual_drought_month_pct, hot_dry_month_pct, "
        f"spi_spei_disagreement_pct, dec_2025_compound_state "
        f"FROM drought.drought_compound_spatial_summaries {where} "
        f"ORDER BY entity_id LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"administrative_layer": "81_PROVINCES_CONSERVATIVE_AREA", **page}


@router.get("/compound/basins")
async def get_drought_compound_basins(
    connection: Database,
    window_months: int = Query(3, ge=1, le=24),
    period_role: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(150, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["entity_type = 'HYDROBASIN_L6'", "window_months = :wm"]
    params: dict[str, object] = {"wm": window_months}
    if period_role is not None:
        clauses.append("period_role = :pr")
        params["pr"] = period_role
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_compound_spatial_summaries {where}",
        f"SELECT entity_id, entity_name, period_role, window_months, valid_data_area_km2, "
        f"triple_drought_month_pct, dual_drought_month_pct, hot_dry_month_pct, "
        f"spi_spei_disagreement_pct, dec_2025_compound_state "
        f"FROM drought.drought_compound_spatial_summaries {where} "
        f"ORDER BY entity_id LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "basin_layer": "HYDROBASINS_EU_L6_RESEARCH_SUBBASINS",
        "not_official_25_sygm_basins": True,
        **page,
    }


@router.get("/compound/episodes")
async def get_drought_compound_episodes(
    connection: Database,
    entity_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses: list[str] = []
    params: dict[str, object] = {}
    if entity_id is not None:
        clauses.append("entity_id = :eid")
        params["eid"] = entity_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_compound_episodes {where}",
        f"SELECT episode_id, entity_type, entity_id, window_months, start_ym, end_ym, "
        f"duration_months, peak_active_domains, peak_exploratory_stress, "
        f"censoring_status, recovery_confirmed "
        f"FROM drought.drought_compound_episodes {where} "
        f"ORDER BY start_ym DESC LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {**IMMUTABLE_DR7_STATUS, **page}


@router.get("/compound/heat-drought")
async def get_drought_compound_heat_drought(
    connection: Database,
    entity_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses: list[str] = []
    params: dict[str, object] = {}
    if entity_id is not None:
        clauses.append("entity_id = :eid")
        params["eid"] = entity_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_compound_heat_drought_records {where}",
        f"SELECT record_id, entity_type, entity_id, ym, period_role, t2m_anomaly_c, "
        f"spei_3, ssmi_1, hot_dry_compound_flag, met4r_context_aligned, attribution_claim "
        f"FROM drought.drought_compound_heat_drought_records {where} "
        f"ORDER BY ym DESC LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"attribution_claim": False, **page}


@router.get("/compound/modis-overlap")
async def get_drought_compound_modis_overlap(
    connection: Database,
    pilot_region_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses: list[str] = []
    params: dict[str, object] = {}
    if pilot_region_id is not None:
        clauses.append("pilot_region_id = :pid")
        params["pid"] = pilot_region_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_compound_modis_overlap {where}",
        f"SELECT record_id, pilot_region_id, ym, modis_baseline_period, vhi_value, "
        f"spi_3, spei_3, ssmi_1, sri_3, temporal_support_label, is_national_wall_to_wall "
        f"FROM drought.drought_compound_modis_overlap {where} "
        f"ORDER BY ym DESC LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "is_national_wall_to_wall": False,
        "modis_baseline_period": "2001-2020",
        **page,
    }


@router.get("/compound/flash/pilot-regions")
async def get_drought_flash_pilot_regions(
    connection: Database,
) -> dict[str, object]:
    cnt = await _count_drought_table(connection, "drought_flash_pentad_percentiles")
    return {
        "database_status": _db_status(cnt),
        "persisted_pentad_rows": cnt,
        "pilot_regions": [
            {
                "pilot_region_id": "KONYA_OVASI_DAILY_PILOT",
                "bbox_nwse": [38.0, 32.5, 37.5, 33.0],
                "dataset": "derived-era5-land-daily-statistics",
                "temporal_resolution": "DAILY_AGGREGATED_TO_73_CALENDAR_PENTADS",
                "depth_methods": [
                    "FORD_LABOSIER_2017_SURFACE_0_7CM",
                    "FORD_LABOSIER_2017_ROOTZONE_0_100CM",
                ],
                "is_national_wall_to_wall": False,
            }
        ],
        **IMMUTABLE_DR7_STATUS,
    }


@router.get("/compound/flash/pentad-percentiles")
async def get_drought_flash_pentad_percentiles(
    connection: Database,
    pilot_region_id: str = Query("KONYA_OVASI_DAILY_PILOT"),
    depth_method_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["pilot_region_id = :pid"]
    params: dict[str, object] = {"pid": pilot_region_id}
    if depth_method_id is not None:
        clauses.append("depth_method_id = :dm")
        params["dm"] = depth_method_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_flash_pentad_percentiles {where}",
        f"SELECT pilot_region_id, depth_method_id, year, pentad, period_role, "
        f"soil_moisture_m3_m3, percentile, day_count, leap_year_policy, "
        f"gap_interpolation_applied "
        f"FROM drought.drought_flash_pentad_percentiles {where} "
        f"ORDER BY year DESC, pentad DESC LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"monthly_substitution_allowed": False, **IMMUTABLE_DR7_STATUS, **page}


@router.get("/compound/flash/events")
async def get_drought_flash_events(
    connection: Database,
    pilot_region_id: str = Query("KONYA_OVASI_DAILY_PILOT"),
    depth_method_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["pilot_region_id = :pid"]
    params: dict[str, object] = {"pid": pilot_region_id}
    if depth_method_id is not None:
        clauses.append("depth_method_id = :dm")
        params["dm"] = depth_method_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_flash_drought_events {where}",
        f"SELECT event_id, pilot_region_id, depth_method_id, pre_onset_year, "
        f"pre_onset_pentad, pre_onset_pct, drought_onset_year, drought_onset_pentad, "
        f"onset_speed_pentads, end_year, end_pentad, sustained_pentads, min_percentile, "
        f"censoring_status, recovery_confirmed, is_official_flash_drought_warning "
        f"FROM drought.drought_flash_drought_events {where} "
        f"ORDER BY drought_onset_year DESC, drought_onset_pentad DESC "
        f"LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "official_flash_drought_warning": False,
        "is_national_wall_to_wall": False,
        **page,
    }


@router.get("/compound/flash/eddi-sesr-readiness")
async def get_drought_flash_eddi_sesr_readiness(
    connection: Database,
) -> dict[str, object]:
    cnt = await _count_drought_table(connection, "drought_flash_eddi_sesr_readiness")
    return {
        "database_status": _db_status(cnt),
        "persisted_rows": cnt,
        "contracts": dict(EDDI_SESR_READINESS_CONTRACTS),
        **IMMUTABLE_DR7_STATUS,
    }


@router.get("/compound/cross-hazard-handoffs")
async def get_drought_compound_cross_hazard_handoffs(
    connection: Database,
) -> dict[str, object]:
    cnt = await _count_drought_table(
        connection, "drought_compound_cross_hazard_handoffs"
    )
    return {
        "database_status": _db_status(cnt),
        "persisted_rows": cnt,
        "runtime_coupling_active": False,
        "handoffs": list(CROSS_HAZARD_DR7_HANDOFFS),
        **IMMUTABLE_DR7_STATUS,
    }


@router.get("/compound/data-quality")
async def get_drought_compound_data_quality(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    page = await _fetch_paginated_rows(
        connection,
        "SELECT COUNT(*) FROM drought.drought_compound_data_quality_audit",
        "SELECT audit_id, phase, check_name, status, measured_value, notes, "
        "method_artifact_sha256 FROM drought.drought_compound_data_quality_audit "
        "ORDER BY audit_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {**IMMUTABLE_DR7_STATUS, **page}


@router.get("/compound/method-fingerprint")
async def get_drought_compound_method_fingerprint(
    connection: Database,
) -> dict[str, object]:
    cnt = await _count_drought_table(connection, "drought_compound_state_series")
    return {
        "database_status": _db_status(cnt),
        "schema_revision": DROUGHT7_SCHEMA_REVISION,
        "method_version": DROUGHT7_METHOD_VERSION,
        "fingerprint": compute_dr7_method_fingerprint(),
        **IMMUTABLE_DR7_STATUS,
    }


@router.get("/compound/map/layers")
async def get_drought_compound_map_layers(
    connection: Database,
) -> dict[str, object]:
    cnt = await _count_drought_table(connection, "drought_compound_spatial_summaries")
    return {
        "database_status": _db_status(cnt),
        "persisted_spatial_summaries": cnt,
        "layers": [
            {
                "layer_id": "drought_compound_provinces_81",
                "endpoint": "/api/v1/drought/compound/provinces",
                "type": "PROVINCE_COMPOUND_STATE_SUMMARY",
                "is_tile_endpoint": False,
            },
            {
                "layer_id": "drought_compound_basins_115",
                "endpoint": "/api/v1/drought/compound/basins",
                "type": "HYDROBASIN_L6_COMPOUND_STATE_SUMMARY",
                "is_tile_endpoint": False,
            },
            {
                "layer_id": "drought_flash_konya_pilot",
                "endpoint": "/api/v1/drought/compound/flash/events",
                "type": "PILOT_PENTAD_FLASH_DROUGHT_NOT_NATIONAL",
                "is_tile_endpoint": False,
            },
        ],
        **IMMUTABLE_DR7_STATUS,
    }


@router.get("/compound/status")
async def get_drought_compound_status(
    connection: Database,
) -> dict[str, object]:
    cnt = await _count_drought_table(connection, "drought_compound_state_series")
    return {
        "database_status": _db_status(cnt),
        "persisted_state_rows": cnt,
        "schema_revision": DROUGHT7_SCHEMA_REVISION,
        "method_version": DROUGHT7_METHOD_VERSION,
        **IMMUTABLE_DR7_STATUS,
    }


# ============================================================================
# DROUGHT-8: Historical Drought Inventory, Agricultural & Economic Impacts (20)
# ============================================================================


@router.get("/impacts/sources")
async def get_drought_impact_sources(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE is_synthetic = FALSE" if not include_synthetic else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_source_documents {where}",
        f"SELECT document_id, provider, title, data_license, access_terms, "
        f"acquisition_permission, redistribution_permission, expected_coverage, "
        f"actual_coverage, acquisition_status, source_url, retrieval_timestamp "
        f"FROM drought.drought_source_documents {where} "
        f"ORDER BY document_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {
        "four_concept_separation": list(FOUR_CONCEPT_SEPARATION),
        **IMMUTABLE_DR8_STATUS,
        **page,
    }


@router.get("/impacts/events")
async def get_drought_impact_events(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE is_synthetic = FALSE" if not include_synthetic else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_canonical_events {where}",
        f"SELECT canonical_event_id, canonical_episode_key, title, start_year, end_year, "
        f"date_precision, spatial_scope, status, source_record_count, "
        f"highest_evidence_tier, is_official_declaration "
        f"FROM drought.drought_canonical_events {where} "
        f"ORDER BY start_year DESC LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {**IMMUTABLE_DR8_STATUS, **page}


@router.get("/impacts/events/{event_id}")
async def get_drought_impact_event_detail(
    event_id: str,
    connection: Database,
    include_synthetic: bool = Query(False),
) -> dict[str, object]:
    clauses = ["canonical_event_id = :eid"]
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_canonical_events {where}",
        f"SELECT canonical_event_id, canonical_episode_key, title, start_year, end_year, "
        f"date_precision, spatial_scope, status, source_record_count, "
        f"highest_evidence_tier, is_official_declaration "
        f"FROM drought.drought_canonical_events {where} LIMIT :limit OFFSET :offset",
        {"eid": event_id},
        1,
        0,
    )
    return {"event_id": event_id, **IMMUTABLE_DR8_STATUS, **page}


@router.get("/impacts/observations")
async def get_drought_impact_observations(
    connection: Database,
    impact_domain: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses: list[str] = []
    params: dict[str, object] = {}
    if impact_domain is not None:
        clauses.append("impact_domain = :dom")
        params["dom"] = impact_domain
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_impact_observations {where}",
        f"SELECT observation_id, canonical_event_id, document_id, impact_domain, "
        f"entity_type, entity_id, observation_year, date_precision, evidence_tier, "
        f"causal_attribution_verified, summary "
        f"FROM drought.drought_impact_observations {where} "
        f"ORDER BY observation_year DESC LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {**IMMUTABLE_DR8_STATUS, **page}


@router.get("/impacts/reconciliation")
async def get_drought_impact_reconciliation(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE is_synthetic = FALSE" if not include_synthetic else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_event_reconciliations {where}",
        f"SELECT reconciliation_id, canonical_event_id, source_record_id, "
        f"reconciliation_status, reconciliation_evidence "
        f"FROM drought.drought_event_reconciliations {where} "
        f"ORDER BY reconciliation_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {"duplicate_source_collapsing_enforced": True, **page}


@router.get("/impacts/coverage")
async def get_drought_impact_coverage(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    page = await _fetch_paginated_rows(
        connection,
        "SELECT COUNT(*) FROM drought.drought_impact_coverage",
        "SELECT coverage_id, domain, entity_type, target_entities_count, "
        "observed_entities_count, coverage_status, notes "
        "FROM drought.drought_impact_coverage "
        "ORDER BY coverage_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {"national_vs_81_provinces_separated": True, **page}


@router.get("/impacts/agriculture/crops")
async def get_drought_impact_agriculture_crops(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    page = await _fetch_paginated_rows(
        connection,
        "SELECT COUNT(*) FROM drought.drought_crop_registry",
        "SELECT crop_id, name_tr, season_type, tuik_group "
        "FROM drought.drought_crop_registry "
        "ORDER BY crop_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {"crop_catalog": list(TURKIYE_CROP_REGISTRY), **page}


@router.get("/impacts/agriculture/calendars")
async def get_drought_impact_agriculture_calendars(
    connection: Database,
    crop_id: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses: list[str] = []
    params: dict[str, object] = {}
    if crop_id is not None:
        clauses.append("crop_id = :cid")
        params["cid"] = crop_id
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_crop_calendars {where}",
        f"SELECT calendar_id, crop_id, agroclimatic_region, season_type, "
        f"sowing_months_json, flowering_months_json, harvest_months_json, "
        f"critical_drought_windows_json, irrigation_context "
        f"FROM drought.drought_crop_calendars {where} "
        f"ORDER BY crop_id, agroclimatic_region LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "regional_calendar_catalog": list(TURKIYE_REGIONAL_CROP_CALENDARS),
        "uniform_national_calendar_prohibited": True,
        **page,
    }


@router.get("/impacts/agriculture/production")
async def get_drought_impact_agriculture_production(
    connection: Database,
    crop_id: str | None = Query(None),
    entity_type: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses: list[str] = []
    params: dict[str, object] = {}
    if crop_id is not None:
        clauses.append("crop_id = :cid")
        params["cid"] = crop_id
    if entity_type is not None:
        clauses.append("entity_type = :et")
        params["et"] = entity_type
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_agricultural_statistics {where}",
        f"SELECT stat_id, entity_type, entity_id, crop_id, observation_year, "
        f"production_tonnes, planted_area_hectares, harvested_area_hectares, "
        f"yield_kg_per_hectare, original_unit, record_status, identity_qa_status "
        f"FROM drought.drought_agricultural_statistics {where} "
        f"ORDER BY observation_year DESC LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"preliminary_vs_final_separated": True, **page}


@router.get("/impacts/agriculture/yield")
async def get_drought_impact_agriculture_yield(
    connection: Database,
    crop_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses: list[str] = []
    params: dict[str, object] = {}
    if crop_id is not None:
        clauses.append("crop_id = :cid")
        params["cid"] = crop_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_agricultural_statistics {where}",
        f"SELECT stat_id, entity_type, entity_id, crop_id, observation_year, "
        f"yield_kg_per_hectare, harvested_area_hectares, record_status, identity_qa_status "
        f"FROM drought.drought_agricultural_statistics {where} "
        f"ORDER BY observation_year DESC LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"crop_yield_prediction_active": False, **page}


@router.get("/impacts/agriculture/anomalies")
async def get_drought_impact_agriculture_anomalies(
    connection: Database,
    crop_id: str | None = Query(None),
    period_role: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses: list[str] = []
    params: dict[str, object] = {}
    if crop_id is not None:
        clauses.append("crop_id = :cid")
        params["cid"] = crop_id
    if period_role is not None:
        clauses.append("period_role = :pr")
        params["pr"] = period_role
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_yield_anomaly_records {where}",
        f"SELECT anomaly_id, entity_type, entity_id, crop_id, observation_year, "
        f"period_role, baseline_id, yield_kg_per_hectare, pct_anom_vs_ref_mean, "
        f"detrended_pct_anom, detrended_z_score, is_yield_forecast "
        f"FROM drought.drought_yield_anomaly_records {where} "
        f"ORDER BY observation_year DESC LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"trend_fitted_strictly_on_reference_period": True, **page}


@router.get("/impacts/agriculture/correlations")
async def get_drought_impact_agriculture_correlations(
    connection: Database,
    crop_id: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses: list[str] = []
    params: dict[str, object] = {}
    if crop_id is not None:
        clauses.append("crop_id = :cid")
        params["cid"] = crop_id
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_impact_indicator_links {where}",
        f"SELECT link_id, entity_type, entity_id, crop_id, indicator_id, period_role, "
        f"sample_count, pearson_r, spearman_rho, bootstrap_ci95_low, "
        f"bootstrap_ci95_high, irrigation_status, correlation_is_not_causation "
        f"FROM drought.drought_impact_indicator_links {where} "
        f"ORDER BY link_id LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {"correlation_is_not_causation": True, **page}


@router.get("/impacts/water-resources")
async def get_drought_impact_water_resources(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE is_synthetic = FALSE" if not include_synthetic else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_water_resource_impacts {where}",
        f"SELECT water_impact_id, document_id, impact_category, entity_type, entity_id, "
        f"observation_year, date_precision, quantitative_value, unit, evidence_tier, "
        f"drought_causation_documented, summary "
        f"FROM drought.drought_water_resource_impacts {where} "
        f"ORDER BY observation_year DESC LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {"era5l_runoff_not_reservoir_or_groundwater": True, **page}


@router.get("/impacts/economic")
async def get_drought_impact_economic(
    connection: Database,
    economic_class: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses: list[str] = []
    params: dict[str, object] = {}
    if economic_class is not None:
        clauses.append("economic_class = :ec")
        params["ec"] = economic_class
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_economic_impact_records {where}",
        f"SELECT economic_record_id, document_id, economic_class, original_amount, "
        f"currency, price_year, nominal_or_real, real_deflated_amount, deflator_formula, "
        f"economic_sector, spatial_scope_level, reporting_period, evidence_tier "
        f"FROM drought.drought_economic_impact_records {where} "
        f"ORDER BY economic_record_id LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "insurance_payout_not_total_economic_loss": True,
        "production_times_price_prohibited_as_verified_loss": True,
        **IMMUTABLE_DR8_STATUS,
        **page,
    }


@router.get("/impacts/provinces")
async def get_drought_impact_provinces(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["entity_type = 'PROVINCE'"]
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_impact_observations {where}",
        f"SELECT observation_id, entity_id, impact_domain, observation_year, "
        f"date_precision, evidence_tier, summary "
        f"FROM drought.drought_impact_observations {where} "
        f"ORDER BY entity_id, observation_year DESC LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {
        "province_infrastructure_count": 81,
        "no_fake_point_coordinates_from_province_records": True,
        **page,
    }


@router.get("/impacts/basins")
async def get_drought_impact_basins(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(150, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["entity_type = 'HYDROBASIN_L6'"]
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_impact_observations {where}",
        f"SELECT observation_id, entity_id, impact_domain, observation_year, "
        f"date_precision, evidence_tier, summary "
        f"FROM drought.drought_impact_observations {where} "
        f"ORDER BY entity_id, observation_year DESC LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {"not_official_25_sygm_basins": True, **page}


@router.get("/impacts/map/layers")
async def get_drought_impact_map_layers(
    connection: Database,
) -> dict[str, object]:
    cnt = await _count_drought_table(connection, "drought_impact_observations")
    return {
        "database_status": _db_status(cnt),
        "persisted_impact_observations": cnt,
        "layers": [
            {
                "layer_id": "historical_drought_periods",
                "endpoint": "/api/v1/drought/impacts/events",
            },
            {
                "layer_id": "province_indicator_coverage_81",
                "endpoint": "/api/v1/drought/impacts/coverage",
            },
            {
                "layer_id": "agricultural_production_anomalies",
                "endpoint": "/api/v1/drought/impacts/agriculture/production",
            },
            {
                "layer_id": "agricultural_yield_anomalies",
                "endpoint": "/api/v1/drought/impacts/agriculture/anomalies",
            },
            {
                "layer_id": "water_resource_impacts",
                "endpoint": "/api/v1/drought/impacts/water-resources",
            },
            {
                "layer_id": "economic_impacts",
                "endpoint": "/api/v1/drought/impacts/economic",
            },
            {
                "layer_id": "evidence_tier_and_missing_coverage",
                "endpoint": "/api/v1/drought/impacts/sources",
            },
        ],
        **IMMUTABLE_DR8_STATUS,
    }


@router.get("/impacts/data-quality")
async def get_drought_impact_data_quality(
    connection: Database,
) -> dict[str, object]:
    cnt = await _count_drought_table(connection, "drought_source_documents")
    return {
        "database_status": _db_status(cnt),
        "persisted_source_documents": cnt,
        "schema_revision": DROUGHT8_SCHEMA_REVISION,
        "method_version": DROUGHT8_METHOD_VERSION,
        "fingerprint": compute_dr8_method_fingerprint(),
        **IMMUTABLE_DR8_STATUS,
    }


@router.get("/impacts/label-readiness")
async def get_drought_impact_label_readiness(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE is_synthetic = FALSE" if not include_synthetic else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_label_readiness {where}",
        f"SELECT label_id, entity_type, entity_id, event_year, label_domain, "
        f"label_state, publication_year, is_negative_example, as_of_eligible, reason "
        f"FROM drought.drought_label_readiness {where} "
        f"ORDER BY event_year DESC LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {
        "missing_or_unobserved_never_negative": True,
        "strict_as_of_publication_enforced": True,
        **IMMUTABLE_DR8_STATUS,
        **page,
    }


@router.get("/impacts/model-readiness")
async def get_drought_impact_model_readiness(
    connection: Database,
) -> dict[str, object]:
    cnt = await _count_drought_table(connection, "drought_label_readiness")
    return {
        "database_status": _db_status(cnt),
        "persisted_labels": cnt,
        "drought_9_status": "PLANNED_NOT_STARTED",
        "schema_revision": DROUGHT8_SCHEMA_REVISION,
        **IMMUTABLE_DR8_STATUS,
    }


# ============================================================================
# DROUGHT-9: Seasonal Drought Forecast Verification & Calibration (24 GET)
# ============================================================================


@router.get("/forecasts/sources")
async def get_drought_forecast_sources(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE is_synthetic = FALSE" if not include_synthetic else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.seasonal_forecast_sources {where}",
        f"SELECT source_id, provider, dataset_id, model, system_version, forecast_edition, "
        f"hindcast_period, ensemble_roster, native_resolution_deg, data_license, acquisition_status "
        f"FROM drought.seasonal_forecast_sources {where} ORDER BY source_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {
        "source_catalog": list(SEASONAL_FORECAST_SOURCE_REGISTRY),
        **IMMUTABLE_DR9_STATUS,
        **page,
    }


@router.get("/forecasts/systems")
async def get_drought_forecast_systems(connection: Database) -> dict[str, object]:
    cnt = await _count_drought_table(connection, "seasonal_forecast_sources")
    return {
        "database_status": _db_status(cnt),
        "seas5_and_seas51_merge_prohibited": True,
        "systems": list(SEASONAL_FORECAST_SOURCE_REGISTRY),
        **IMMUTABLE_DR9_STATUS,
    }


@router.get("/forecasts/runs")
async def get_drought_forecast_runs(
    connection: Database,
    data_class: str | None = Query(None),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses: list[str] = []
    params: dict[str, object] = {}
    if data_class is not None:
        clauses.append("data_class = :dc")
        params["dc"] = data_class
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.seasonal_forecast_runs {where}",
        f"SELECT run_id, source_id, data_class, forecast_reference_time, publication_time, "
        f"model_system_version, lead_month, valid_period_start, valid_period_end, forecast_revision "
        f"FROM drought.seasonal_forecast_runs {where} ORDER BY forecast_reference_time DESC LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {**IMMUTABLE_DR9_STATUS, **page}


@router.get("/forecasts/runs/{run_id}")
async def get_drought_forecast_run_detail(
    run_id: str,
    connection: Database,
    include_synthetic: bool = Query(False),
) -> dict[str, object]:
    clauses = ["run_id = :rid"]
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.seasonal_forecast_runs {where}",
        f"SELECT run_id, source_id, data_class, forecast_reference_time, publication_time, "
        f"model_system_version, lead_month, valid_period_start, valid_period_end, raw_file_sha256 "
        f"FROM drought.seasonal_forecast_runs {where} LIMIT :limit OFFSET :offset",
        {"rid": run_id},
        1,
        0,
    )
    return {"run_id": run_id, **IMMUTABLE_DR9_STATUS, **page}


@router.get("/forecasts/ensemble")
async def get_drought_forecast_ensemble(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE is_synthetic = FALSE" if not include_synthetic else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_forecast_ensemble_statistics {where}",
        f"SELECT stat_id, run_id, entity_id, variable_id, expected_member_count, "
        f"qc_valid_member_count, roster_scope, ensemble_mean, ensemble_median, ensemble_std, "
        f"raw_exceedance_fraction, calibrated_probability "
        f"FROM drought.drought_forecast_ensemble_statistics {where} ORDER BY stat_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {
        "raw_exceedance_not_calibrated_probability": True,
        **IMMUTABLE_DR9_STATUS,
        **page,
    }


@router.get("/forecasts/coverage")
async def get_drought_forecast_coverage(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    page = await _fetch_paginated_rows(
        connection,
        "SELECT COUNT(*) FROM drought.seasonal_forecast_coverage",
        "SELECT coverage_id, source_id, data_class, init_months_count, lead_months_json, "
        "expected_member_count, completeness_fraction, roster_scope "
        "FROM drought.seasonal_forecast_coverage ORDER BY coverage_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {**IMMUTABLE_DR9_STATUS, **page}


@router.get("/forecasts/grid")
async def get_drought_forecast_grid(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    page = await _fetch_paginated_rows(
        connection,
        "SELECT COUNT(*) FROM drought.seasonal_forecast_grid_crosswalk",
        "SELECT crosswalk_id, source_id, forecast_cell_id, target_entity_type, "
        "target_entity_id, intersection_area_km2, weight_fraction, is_downscaling_model "
        "FROM drought.seasonal_forecast_grid_crosswalk ORDER BY crosswalk_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {"is_downscaling_model": False, "native_resolution_preserved": True, **page}


@router.get("/forecasts/climatologies")
async def get_drought_forecast_climatologies(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE is_synthetic = FALSE" if not include_synthetic else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.seasonal_model_climatologies {where}",
        f"SELECT clim_id, source_id, system_version, init_month, lead_month, valid_month, "
        f"entity_id, variable_id, held_out_year, training_year_count, clim_mean, clim_std "
        f"FROM drought.seasonal_model_climatologies {where} ORDER BY clim_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {"held_out_year_excluded": True, **page}


@router.get("/forecasts/indicators")
async def get_drought_forecast_indicators(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE is_synthetic = FALSE" if not include_synthetic else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_forecast_indicators {where}",
        f"SELECT indicator_record_id, data_class, indicator_id, window_months, entity_id, "
        f"target_ym, observed_data_cutoff, observation_month_count, forecast_month_count, "
        f"ensemble_mean_value, raw_exceedance_prob_m1, calibrated_probability, calibration_status "
        f"FROM drought.drought_forecast_indicators {where} ORDER BY indicator_record_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {**IMMUTABLE_DR9_STATUS, **page}


@router.get("/forecasts/spi")
async def get_drought_forecast_spi(
    connection: Database,
    window_months: int | None = Query(None, ge=1, le=12),
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    clauses = ["indicator_id = 'SPI'"]
    params: dict[str, object] = {}
    if window_months is not None:
        clauses.append("window_months = :wm")
        params["wm"] = window_months
    if not include_synthetic:
        clauses.append("is_synthetic = FALSE")
    where = f"WHERE {' AND '.join(clauses)}"
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_forecast_indicators {where}",
        f"SELECT indicator_record_id, window_months, entity_id, target_ym, observed_data_cutoff, "
        f"observation_month_count, forecast_month_count, fitted_baseline_id, ensemble_mean_value, "
        f"raw_exceedance_prob_m1, calibrated_probability "
        f"FROM drought.drought_forecast_indicators {where} ORDER BY target_ym DESC LIMIT :limit OFFSET :offset",
        params,
        limit,
        offset,
    )
    return {
        "future_observations_after_cutoff_prohibited": True,
        **IMMUTABLE_DR9_STATUS,
        **page,
    }


@router.get("/forecasts/spei-readiness")
async def get_drought_forecast_spei_readiness(
    connection: Database,
) -> dict[str, object]:
    cnt = await _count_drought_table(connection, "drought_forecast_indicators")
    return {
        "database_status": _db_status(cnt),
        "readiness_contracts": dict(READINESS_CONTRACTS_DR9),
        **IMMUTABLE_DR9_STATUS,
    }


@router.get("/forecasts/onset-recovery")
async def get_drought_forecast_onset_recovery(
    connection: Database,
) -> dict[str, object]:
    cnt = await _count_drought_table(connection, "drought_verification_pairs")
    return {
        "database_status": _db_status(cnt),
        "exact_daily_onset_from_monthly_prohibited": True,
        "left_and_right_censoring_tracked": True,
        **IMMUTABLE_DR9_STATUS,
    }


@router.get("/forecasts/verification/pairs")
async def get_drought_verification_pairs(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE is_synthetic = FALSE" if not include_synthetic else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_verification_pairs {where}",
        f"SELECT pair_id, data_class, baseline_or_model_id, indicator_id, window_months, "
        f"lead_month, entity_id, init_ym, valid_ym, split_role, forecast_value, observed_value "
        f"FROM drought.drought_verification_pairs {where} ORDER BY pair_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {**IMMUTABLE_DR9_STATUS, **page}


@router.get("/forecasts/verification/deterministic")
async def get_drought_verification_deterministic(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE is_synthetic = FALSE" if not include_synthetic else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_deterministic_metrics {where}",
        f"SELECT metric_id, baseline_or_model_id, data_class, indicator_id, window_months, "
        f"lead_month, split_role, entity_id, sample_count, unique_init_years, mae, rmse, "
        f"bias, medae, pearson_r, spearman_rho, msess, mae_ci95_low, mae_ci95_high "
        f"FROM drought.drought_deterministic_metrics {where} ORDER BY metric_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {**IMMUTABLE_DR9_STATUS, **page}


@router.get("/forecasts/verification/categorical")
async def get_drought_verification_categorical(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE is_synthetic = FALSE" if not include_synthetic else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_categorical_metrics {where}",
        f"SELECT metric_id, baseline_or_model_id, indicator_id, window_months, lead_month, "
        f"split_role, threshold, hits, misses, false_alarms, correct_negatives, pod, far, csi, ets "
        f"FROM drought.drought_categorical_metrics {where} ORDER BY metric_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {"physical_indicator_label_not_economic_impact": True, **page}


@router.get("/forecasts/verification/probabilistic")
async def get_drought_verification_probabilistic(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE is_synthetic = FALSE" if not include_synthetic else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_probabilistic_metrics {where}",
        f"SELECT metric_id, baseline_or_model_id, indicator_id, window_months, lead_month, "
        f"split_role, threshold, member_count, sample_count, empirical_crps, fair_crps, "
        f"brier_score, brier_skill_score, spread_skill_ratio, calibrated_probability "
        f"FROM drought.drought_probabilistic_metrics {where} ORDER BY metric_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {**IMMUTABLE_DR9_STATUS, **page}


@router.get("/forecasts/verification/baselines")
async def get_drought_verification_baselines(
    connection: Database,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    page = await _fetch_paginated_rows(
        connection,
        "SELECT COUNT(*) FROM drought.drought_reference_baselines",
        "SELECT baseline_procedure_id, description, verification_label, cutoff_enforced, "
        "is_trained_ml_model FROM drought.drought_reference_baselines ORDER BY baseline_procedure_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {"verification_label": "RETROSPECTIVE_BASELINE_VERIFICATION", **page}


@router.get("/forecasts/verification/reliability")
async def get_drought_verification_reliability(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE is_synthetic = FALSE" if not include_synthetic else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_probabilistic_metrics {where}",
        f"SELECT metric_id, baseline_or_model_id, window_months, lead_month, reliability_bins_json, "
        f"rank_histogram_json FROM drought.drought_probabilistic_metrics {where} ORDER BY metric_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {**IMMUTABLE_DR9_STATUS, **page}


@router.get("/forecasts/verification/spread-skill")
async def get_drought_verification_spread_skill(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE is_synthetic = FALSE" if not include_synthetic else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_probabilistic_metrics {where}",
        f"SELECT metric_id, baseline_or_model_id, window_months, lead_month, member_count, "
        f"spread_skill_ratio FROM drought.drought_probabilistic_metrics {where} ORDER BY metric_id LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {**IMMUTABLE_DR9_STATUS, **page}


@router.get("/forecasts/calibration-readiness")
async def get_drought_calibration_readiness(connection: Database) -> dict[str, object]:
    cnt = await _count_drought_table(connection, "drought_calibration_readiness")
    return {
        "database_status": _db_status(cnt),
        "methods": list(CALIBRATION_READINESS_CATALOG),
        **IMMUTABLE_DR9_STATUS,
    }


@router.get("/forecasts/strict-as-of")
async def get_drought_forecasts_strict_as_of(connection: Database) -> dict[str, object]:
    cnt = await _count_drought_table(connection, "drought_prospective_capture")
    return {
        "database_status": _db_status(cnt),
        "hindcast_is_not_operational_strict_as_of": True,
        "retrospective_baseline_label": "RETROSPECTIVE_BASELINE_VERIFICATION",
        **IMMUTABLE_DR9_STATUS,
    }


@router.get("/forecasts/data-quality")
async def get_drought_forecasts_data_quality(connection: Database) -> dict[str, object]:
    cnt = await _count_drought_table(connection, "seasonal_forecast_runs")
    return {
        "database_status": _db_status(cnt),
        "schema_revision": DROUGHT9_SCHEMA_REVISION,
        "method_version": DROUGHT9_METHOD_VERSION,
        "fingerprint": compute_dr9_method_fingerprint(),
        **IMMUTABLE_DR9_STATUS,
    }


@router.get("/forecasts/map/layers")
async def get_drought_forecasts_map_layers(connection: Database) -> dict[str, object]:
    cnt = await _count_drought_table(connection, "seasonal_forecast_grid_crosswalk")
    return {
        "database_status": _db_status(cnt),
        "layers": [
            {
                "layer_id": "seasonal_forecast_grid_crosswalk",
                "endpoint": "/api/v1/drought/forecasts/grid",
            },
            {
                "layer_id": "seasonal_spi_research_indicators",
                "endpoint": "/api/v1/drought/forecasts/spi",
            },
            {
                "layer_id": "seasonal_verification_deterministic",
                "endpoint": "/api/v1/drought/forecasts/verification/deterministic",
            },
        ],
        **IMMUTABLE_DR9_STATUS,
    }


@router.get("/forecasts/prospective-capture")
async def get_drought_forecasts_prospective_capture(
    connection: Database,
    include_synthetic: bool = Query(False),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    where = "WHERE is_synthetic = FALSE" if not include_synthetic else ""
    page = await _fetch_paginated_rows(
        connection,
        f"SELECT COUNT(*) FROM drought.drought_prospective_capture {where}",
        f"SELECT snapshot_id, provider, model_system_version, issue_time_utc, publication_time_utc, "
        f"ingestion_time_utc, raw_file_sha256, provider_revision, forecast_cutoff_utc, data_vintage_id "
        f"FROM drought.drought_prospective_capture {where} ORDER BY issue_time_utc DESC LIMIT :limit OFFSET :offset",
        {},
        limit,
        offset,
    )
    return {
        "protocol": dict(PROSPECTIVE_CAPTURE_PROTOCOL),
        **IMMUTABLE_DR9_STATUS,
        **page,
    }
