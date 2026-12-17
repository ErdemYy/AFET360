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
