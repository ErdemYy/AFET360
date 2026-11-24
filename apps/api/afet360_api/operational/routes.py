from collections.abc import AsyncIterator
from datetime import datetime
import logging
from time import monotonic
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncConnection

from .contracts import Contract, ErrorClass, JobState, JobType
from .queue import HEALTH_AFTER_SECONDS
from .readiness import ProviderReadiness, provider_readiness
from .source_catalog import SOURCES


router = APIRouter(
    prefix="/api/v1/operations", tags=["Operations"],
    responses={503: {"description": "Operational data unavailable"}},
)
logger = logging.getLogger("afet360.operational")
Health = Literal["AVAILABLE", "STALE", "STOPPED", "NOT_RUNNING"]
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0, le=10_000)]


class ProcessStatus(Contract):
    id: UUID
    kind: Literal["WORKER", "SCHEDULER"]
    started_at: datetime
    heartbeat_at: datetime
    stopped_at: datetime | None
    health: Health


class OperationSummary(Contract):
    workers: Health
    scheduler: Health
    jobs: dict[JobState, int]
    last_job_at: datetime | None


class JobSummary(Contract):
    id: UUID
    kind: JobType
    state: JobState
    created_at: datetime
    available_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
    priority: int
    attempt_count: int
    max_attempts: int
    timeout_seconds: int
    correlation_id: UUID
    cancel_requested_at: datetime | None
    error_class: ErrorClass | None


class AttemptSummary(Contract):
    job_id: UUID
    number: int
    started_at: datetime
    finished_at: datetime | None
    outcome: str
    error_class: ErrorClass | None


class JobDetail(JobSummary):
    attempts: list[AttemptSummary]


class JobPage(Contract):
    items: list[JobSummary]
    next_offset: int | None


class ProviderStatus(Contract):
    id: str
    kind: Literal["SYNTHETIC", "EXTERNAL"]
    adapter_version: str | None
    status: str
    health: str
    checked_at: datetime | None
    error_class: ErrorClass | None


async def operational_connection(request: Request) -> AsyncIterator[AsyncConnection]:
    try:
        async with request.app.state.engine.connect() as connection:
            yield connection
    except SQLAlchemyError:
        raise HTTPException(status_code=503, detail="Operational data unavailable") from None


Database = Annotated[AsyncConnection, Depends(operational_connection)]


async def process_states(connection: AsyncConnection, limit: int, offset: int) -> list[ProcessStatus]:
    rows = await connection.execute(text("""
        SELECT *, CASE
            WHEN stopped_at IS NOT NULL THEN 'STOPPED'
            WHEN heartbeat_at < statement_timestamp() - make_interval(secs => :stale) THEN 'STALE'
            ELSE 'AVAILABLE' END AS health
        FROM operational.worker_status
        ORDER BY heartbeat_at DESC, id DESC LIMIT :limit OFFSET :offset
    """), {"stale": HEALTH_AFTER_SECONDS, "limit": limit, "offset": offset})
    return [ProcessStatus.model_validate(row) for row in rows.mappings()]


@router.get("", response_model=OperationSummary)
async def summary(connection: Database) -> OperationSummary:
    rows = await connection.execute(text(
        "SELECT state, count(*) AS count, max(created_at) AS latest "
        "FROM operational.job_status GROUP BY state"
    ))
    counts = {state: 0 for state in JobState}
    recent = []
    for state, count, latest in rows:
        counts[JobState(state)] = count
        recent.append(latest)
    roles = await connection.execute(text("""
        SELECT kind, CASE
            WHEN bool_or(stopped_at IS NULL AND
                heartbeat_at >= statement_timestamp() - make_interval(secs => :stale))
                THEN 'AVAILABLE'
            WHEN bool_or(stopped_at IS NULL) THEN 'STALE'
            ELSE 'STOPPED' END AS health
        FROM operational.worker_status GROUP BY kind
    """), {"stale": HEALTH_AFTER_SECONDS})
    health = dict(roles.tuples().all())
    return OperationSummary(
        workers=health.get("WORKER", "NOT_RUNNING"), scheduler=health.get("SCHEDULER", "NOT_RUNNING"),
        jobs=counts, last_job_at=max(recent, default=None),
    )


@router.get("/processes", response_model=list[ProcessStatus])
async def processes(connection: Database, limit: Limit = 20, offset: Offset = 0) -> list[ProcessStatus]:
    return await process_states(connection, limit, offset)


@router.get("/jobs", response_model=JobPage)
async def job_list(
    connection: Database, limit: Limit = 20, offset: Offset = 0, state: JobState | None = None,
) -> JobPage:
    clause = "WHERE state=:state" if state is not None else ""
    rows = await connection.execute(text(
        "SELECT * FROM operational.job_status " + clause
        + " ORDER BY created_at DESC,id DESC LIMIT :limit OFFSET :offset"
    ), {"state": state, "limit": limit + 1, "offset": offset})
    items = [JobSummary.model_validate(row) for row in rows.mappings()]
    return JobPage(
        items=items[:limit],
        next_offset=offset + limit if len(items) > limit and offset + limit <= 10_000 else None,
    )


@router.get("/jobs/{job_id}", response_model=JobDetail)
async def job_detail(connection: Database, job_id: UUID) -> JobDetail:
    began = monotonic()
    async with connection.begin():
        await connection.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"))
        results = await connection.execute(
            text("SELECT * FROM operational.job_status WHERE id=:job"), {"job": job_id},
        )
        row = results.mappings().first()
        if row is None:
            raise HTTPException(status_code=404, detail="Job not found")
        attempt_rows = await connection.execute(text(
            "SELECT * FROM operational.attempt_status WHERE job_id=:job ORDER BY number"
        ), {"job": job_id})
        logger.info("job_status_read", extra={"operational": {
            "component": "api", "correlation_id": str(row["correlation_id"]), "job_id": str(job_id),
            "worker_id": None, "provider_id": None, "attempt": None,
            "duration_ms": round((monotonic() - began) * 1000), "error_class": None,
            "message": "job_status_read",
        }})
        return JobDetail.model_validate({
            **row, "attempts": [AttemptSummary.model_validate(a) for a in attempt_rows.mappings()],
        })


@router.get("/providers", response_model=list[ProviderStatus])
async def provider_list(connection: Database) -> list[ProviderStatus]:
    rows = await connection.execute(text("SELECT id,kind,adapter_version,status,health,checked_at,error_class FROM operational.provider_status ORDER BY id LIMIT 100"))
    return [ProviderStatus.model_validate(row) for row in rows.mappings()]


@router.get("/providers/readiness", response_model=list[ProviderReadiness])
async def readiness_list(request: Request, connection: Database) -> list[ProviderReadiness]:
    return await provider_readiness(connection, request.app.state.settings)


@router.get("/providers/readiness/{source_id}", response_model=ProviderReadiness)
async def readiness_detail(
    request: Request, connection: Database, source_id: Annotated[str, Path(max_length=32)],
) -> ProviderReadiness:
    if source_id not in SOURCES:
        raise HTTPException(status_code=404, detail="Provider not found")
    return (await provider_readiness(connection, request.app.state.settings, source_id=source_id))[0]
