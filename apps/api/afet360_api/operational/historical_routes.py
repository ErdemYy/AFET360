"""Read-only acquisition, quality, and readiness metadata."""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import text

from .contracts import HistoricalPlan
from .historical import PLANS
from .routes import Database

router = APIRouter(prefix="/api/v1/data", tags=["Historical Acquisition"])
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0, le=10000)]
SELECT = "SELECT id, job_id, manifest FROM operational.historical_acquisitions"


@router.get("/manifests")
@router.get("/acquisitions")
async def page(
    connection: Database,
    plan: HistoricalPlan | None = None,
    limit: Limit = 30,
    offset: Offset = 0,
) -> dict[str, Any]:
    query = SELECT
    params: dict[str, Any] = {"limit": limit + 1, "offset": offset}
    if plan is not None:
        query += " WHERE plan_id=:plan"
        params["plan"] = plan
    rows = (
        (
            await connection.execute(
                text(
                    query
                    + """
        ORDER BY retrieved_at DESC, id DESC LIMIT :limit OFFSET :offset
    """
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    return {
        "items": [dict(row) for row in rows[:limit]],
        "next_offset": offset + limit
        if len(rows) > limit and offset + limit <= 10000
        else None,
    }


@router.get("/manifests/{manifest_id}")
async def detail(manifest_id: UUID, connection: Database) -> dict[str, Any]:
    row = (
        (await connection.execute(text(SELECT + " WHERE id=:id"), {"id": manifest_id}))
        .mappings()
        .first()
    )
    if row is None:
        raise HTTPException(404, "Manifest not found")
    return dict(row)


@router.get("/quality")
async def quality(connection: Database) -> dict[str, Any]:
    rows = (
        (
            await connection.execute(
                text("""
        SELECT provider, quality_status, count(*) AS acquisitions
        FROM operational.historical_acquisitions GROUP BY provider, quality_status
        ORDER BY provider, quality_status
    """)
            )
        )
        .mappings()
        .all()
    )
    catalog = (
        (
            await connection.execute(
                text("""
        SELECT 'open_meteo' AS provider, count(*) AS acquisitions,
            coalesce(sum(record_count), 0) AS accepted, coalesce(sum(missing_value_count), 0) AS missing
        FROM operational.weather_ingestions
        UNION ALL
        SELECT 'nasa_firms', count(*), coalesce(sum(accepted_row_count), 0), NULL
        FROM operational.firms_ingestions WHERE requested_date IS NULL
        UNION ALL
        SELECT 'usgs', count(*), coalesce(sum(record_count), 0), NULL
        FROM operational.earthquake_ingestions
    """)
            )
        )
        .mappings()
        .all()
    )
    return {
        "items": [dict(row) for row in rows],
        "provider_receipts": [dict(row) for row in catalog],
        "afad_policy": "METADATA_PROBE_ONLY",
        "coverage": "UNKNOWN",
        "as_of_eligible": False,
    }


@router.get("/readiness")
async def readiness(connection: Database) -> dict[str, Any]:
    rows = (
        (
            await connection.execute(
                text("""
        SELECT DISTINCT ON (plan_id) plan_id, quality_status, retrieved_at
        FROM operational.historical_acquisitions ORDER BY plan_id, retrieved_at DESC, id DESC
    """)
            )
        )
        .mappings()
        .all()
    )
    latest = {row["plan_id"]: dict(row) for row in rows}
    return {
        "automatic_collection_enabled": False,
        "training_ready": False,
        "as_of_eligible": False,
        "plans": [
            {
                "plan_id": id,
                "provider": plan.provider,
                "product": plan.product,
                "last_acquisition": latest.get(id),
            }
            for id, plan in PLANS.items()
        ],
    }
