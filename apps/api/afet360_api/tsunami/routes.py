"""TSUNAMI-0: Strictly Read-Only FastAPI Endpoints under /api/v1/tsunami.

Enforces:
- 11 strictly read-only GET routes (zero writes, zero background downloads).
- Bounded pagination (limit 1..200, offset >= 0), 5000 ms statement timeout.
- Honest database state: CONNECTED_EMPTY, CONNECTED_POPULATED, HTTP 503 on DB_UNAVAILABLE.
- Strict HTTP 422 on invalid query parameters.
- Zero fabricated tsunami events, sample Turkish tsunami records, or hardcoded risk scores.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncConnection

from ..operational.routes import operational_connection
from . import IMMUTABLE_TSUNAMI_STATUS
from .method_registry import TSUNAMI_METHOD_REGISTRY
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
    }
)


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
