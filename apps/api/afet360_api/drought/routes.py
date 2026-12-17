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
from .contracts import (
    FLASH_DROUGHT_DEFINITION_FAMILY,
    SPEI_CANDIDATE_WINDOWS_MONTHS,
    SPI_CANDIDATE_WINDOWS_MONTHS,
)
from .indicator_registry import (
    DROUGHT_INDICATOR_MAP,
    DROUGHT_INDICATOR_REGISTRY,
    DROUGHT_SEVERITY_SCHEMES,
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
from .source_registry import (
    DROUGHT_SOURCE_REGISTRY,
    is_source_eligible_for_acquisition,
)
from .taxonomy import (
    DROUGHT_CROSS_HAZARD_HANDOFFS,
    DROUGHT_TAXONOMY_REGISTRY,
)
from .variable_registry import DROUGHT_VARIABLE_REGISTRY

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
    where = "WHERE (:bst IS NULL OR basin_source_type = :bst)"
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
    where = "WHERE (:tg IS NULL OR target_group = :tg) AND (:tlt IS NULL OR target_level_tag = :tlt)"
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
    where = "WHERE (:et IS NULL OR entity_type = :et)"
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
    where = "WHERE (:st IS NULL OR state = :st)"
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
    where = "WHERE (:sid IS NULL OR source_id = :sid)"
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
    where = "WHERE (:sid IS NULL OR source_id = :sid)"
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
