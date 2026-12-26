"""AVALANCHE-0: Read-Only FastAPI Foundation Endpoints under /api/v1/avalanche.

Enforces:
- Strictly read-only GET routes (zero writes, zero background downloads).
- Bounded pagination (limit 1..200, offset >= 0) and 5000ms statement timeout.
- Empty DB honesty: database_status='CONNECTED_EMPTY' (metadata separated from persisted DB rows).
- DB unavailable honesty: HTTP 503.
- Immutable scientific boundary flags: REVIEW_REQUIRED_WITH_LIMITATIONS, MODEL_NOT_TRAINED,
  NOT_MODEL_READY, NOT_CALIBRATED, official_avalanche_warning=false,
  operational_avalanche_forecast=false, forecast_active=false.
"""

from __future__ import annotations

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


async def _set_query_timeout(connection: AsyncConnection) -> None:
    await connection.execute(text("SET LOCAL statement_timeout = '5000ms'"))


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
    }
)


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
async def get_avalanche_overview(connection: Database) -> dict[str, object]:
    persisted_sources = await _count_avalanche_table(
        connection, "avalanche_source_registry"
    )
    persisted_runs = await _count_avalanche_table(connection, "avalanche_research_runs")
    return {
        **build_avalanche_overview(),
        "database_status": _db_status(persisted_sources + persisted_runs),
        "persisted_record_counts": {
            "avalanche_source_registry": persisted_sources,
            "avalanche_research_runs": persisted_runs,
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
    return {
        "module": "avalanche",
        **IMMUTABLE_AVALANCHE_STATUS,
        "read_only": True,
        "database_status": _db_status(
            persisted_sources + persisted_events + persisted_runs
        ),
        "persisted_record_counts": {
            "avalanche_source_registry": persisted_sources,
            "avalanche_historical_events": persisted_events,
            "avalanche_research_runs": persisted_runs,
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
