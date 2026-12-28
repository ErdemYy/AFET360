"""Read-only Multi-Hazard Integration API endpoints (/api/v1/integration/*)."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncConnection

from .cross_hazard import list_cross_hazard_contracts
from .geography import get_national_geography_registry

router = APIRouter(prefix="/api/v1/integration", tags=["integration"])


async def _db_connection(request: Request) -> AsyncIterator[AsyncConnection]:
    try:
        async with request.app.state.engine.connect() as connection:
            yield connection
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc


Database = Annotated[AsyncConnection, Depends(_db_connection)]

MODEL_READINESS_MATRIX: tuple[dict[str, object], ...] = (
    {
        "hazard": "earthquake",
        "backend_status": "CONSOLIDATED_FROZEN_PR7",
        "model_readiness": "LOCAL_RESEARCH_READY",
        "calibration_status": "NOT_CALIBRATED",
        "forecast_active": False,
        "official_warning": False,
        "review_status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
    },
    {
        "hazard": "flood",
        "backend_status": "CONSOLIDATED_PR12",
        "model_readiness": "MODEL_NOT_TRAINED",
        "calibration_status": "NOT_CALIBRATED",
        "forecast_active": False,
        "official_warning": False,
        "review_status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
    },
    {
        "hazard": "landslide",
        "backend_status": "CONSOLIDATED_PR18",
        "model_readiness": "MODEL_NOT_TRAINED",
        "calibration_status": "NOT_CALIBRATED",
        "forecast_active": False,
        "official_warning": False,
        "review_status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
    },
    {
        "hazard": "meteorology",
        "backend_status": "CONSOLIDATED_PR29",
        "model_readiness": "NOT_MODEL_READY",
        "calibration_status": "NOT_CALIBRATED",
        "forecast_active": False,
        "official_warning": False,
        "review_status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
    },
    {
        "hazard": "drought",
        "backend_status": "CONSOLIDATED_PR42",
        "model_readiness": "NOT_MODEL_READY",
        "calibration_status": "NOT_CALIBRATED",
        "forecast_active": False,
        "official_warning": False,
        "review_status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
    },
    {
        "hazard": "avalanche",
        "backend_status": "CONSOLIDATED_PR53",
        "model_readiness": "MODEL_NOT_TRAINED",
        "calibration_status": "NOT_CALIBRATED",
        "forecast_active": False,
        "official_warning": False,
        "review_status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
    },
    {
        "hazard": "tsunami",
        "backend_status": "CONSOLIDATED_PR64",
        "model_readiness": "NOT_MODEL_READY",
        "calibration_status": "NOT_CALIBRATED",
        "forecast_active": False,
        "official_warning": False,
        "review_status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
    },
    {
        "hazard": "wildfire",
        "backend_status": "ISOLATED_SEPARATE_KAGGLE_PIPELINE",
        "model_readiness": "NOT_MODEL_READY",
        "calibration_status": "NOT_CALIBRATED",
        "forecast_active": False,
        "official_warning": False,
        "review_status": "IN_PROGRESS_WAITING_FOR_VIIRS",
    },
)


@router.get("/status")
async def get_integration_status(connection: Database) -> dict[str, object]:
    try:
        rows = (
            await connection.execute(
                text(
                    """
                    SELECT schemaname, count(*)::int AS table_count
                    FROM pg_tables
                    WHERE schemaname IN (
                        'science', 'operational', 'integration',
                        'flood', 'landslide', 'meteorology',
                        'drought', 'avalanche', 'tsunami'
                    )
                    GROUP BY schemaname
                    ORDER BY schemaname
                    """
                )
            )
        ).all()
        audit_count = await connection.scalar(
            text("SELECT count(*)::int FROM integration.import_audit_journal")
        )
        quarantine_count = await connection.scalar(
            text("SELECT count(*)::int FROM integration.import_quarantine")
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc

    schema_counts = {str(r[0]): int(r[1]) for r in rows}
    total_tables = sum(schema_counts.values())
    return {
        "phase": "INTEGRATION-01",
        "status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
        "database_status": "CONNECTED_POPULATED"
        if (audit_count or 0) > 0
        else "CONNECTED_EMPTY",
        "expected_migration_head": "int_0002_permissions_and_audit",
        "total_tables": total_tables,
        "schema_table_counts": schema_counts,
        "import_audit_rows": int(audit_count or 0),
        "import_quarantine_rows": int(quarantine_count or 0),
        "wildfire_isolation_preserved": True,
        "forecast_active": False,
        "official_warning": False,
    }


@router.get("/cross-hazard/contracts")
async def get_cross_hazard_contracts(
    source_hazard: str | None = Query(None),
    target_hazard: str | None = Query(None),
) -> dict[str, object]:
    items = list_cross_hazard_contracts(
        source_hazard=source_hazard, target_hazard=target_hazard
    )
    return {
        "data_status": "METADATA_ONLY",
        "causal_claim_prohibited": True,
        "count": len(items),
        "items": items,
    }


@router.get("/geography/registry")
async def get_geography_registry() -> dict[str, object]:
    return {
        "data_status": "METADATA_ONLY",
        **get_national_geography_registry(),
    }


@router.get("/model-readiness")
async def get_model_readiness() -> dict[str, object]:
    return {
        "data_status": "METADATA_ONLY",
        "overall_status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
        "forecast_active": False,
        "official_warning": False,
        "hazards": list(MODEL_READINESS_MATRIX),
    }


@router.get("/import-audit")
async def get_import_audit(
    connection: Database,
    hazard_module: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    try:
        total = await connection.scalar(
            text(
                """
                SELECT count(*)::int FROM integration.import_audit_journal
                WHERE (CAST(:hm AS TEXT) IS NULL OR hazard_module = CAST(:hm AS TEXT))
                """
            ),
            {"hm": hazard_module},
        )
        rows = (
            (
                await connection.execute(
                    text(
                        """
                    SELECT run_id, hazard_module, dataset_id, revision_tag,
                           artifact_sha256, license_id, license_status,
                           is_synthetic, is_superseded, execution_mode, outcome_status,
                           rows_read, rows_inserted, rows_skipped_duplicate,
                           started_at_utc, finished_at_utc
                    FROM integration.import_audit_journal
                    WHERE (CAST(:hm AS TEXT) IS NULL OR hazard_module = CAST(:hm AS TEXT))
                    ORDER BY id DESC
                    LIMIT :limit OFFSET :offset
                    """
                    ),
                    {"hm": hazard_module, "limit": limit, "offset": offset},
                )
            )
            .mappings()
            .all()
        )
        q_rows = (
            (
                await connection.execute(
                    text(
                        """
                    SELECT quarantine_key, hazard_module, dataset_id, revision_tag,
                           reason_code, reason_detail, quarantined_at_utc
                    FROM integration.import_quarantine
                    WHERE (CAST(:hm AS TEXT) IS NULL OR hazard_module = CAST(:hm AS TEXT))
                    ORDER BY id DESC
                    LIMIT 50
                    """
                    ),
                    {"hm": hazard_module},
                )
            )
            .mappings()
            .all()
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc

    total_int = int(total or 0)
    return {
        "database_status": "CONNECTED_POPULATED"
        if total_int > 0
        else "CONNECTED_EMPTY",
        "total_audit_records": total_int,
        "limit": limit,
        "offset": offset,
        "items": [dict(r) for r in rows],
        "quarantined_items": [dict(r) for r in q_rows],
    }
