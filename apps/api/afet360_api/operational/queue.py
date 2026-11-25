from collections.abc import Callable, Collection
from dataclasses import dataclass
from datetime import datetime, timedelta
from hashlib import sha256
from random import random
from typing import Literal, cast
from uuid import UUID, uuid4

from sqlalchemy import Connection, Engine, RowMapping, func, select, update
from sqlalchemy.dialects.postgresql import insert

from .contracts import (
    ERROR_SUMMARIES, RETRYABLE, ErrorClass, FirmsPayload, IdempotencyConflict, JobExecutionContext,
    JobRequest, JobState, JobType, SyntheticPayload, WeatherPayload, retry_delay,
)
from .models import attempts, jobs, providers, schedules, workers
from .providers import ProviderHealth, ProviderMetadata, SYNTHETIC_PROVIDER


LEASE_SECONDS = 10
HEARTBEAT_SECONDS = 1.0
POLL_SECONDS = 0.5
HEALTH_AFTER_SECONDS = 6
ProcessKind = Literal["WORKER", "SCHEDULER"]
LeaseStatus = Literal["ACTIVE", "CANCEL", "LOST"]


@dataclass(frozen=True)
class Claim:
    context: JobExecutionContext
    kind: str
    payload: object
    payload_version: int


def db_time(connection: Connection) -> datetime:
    return cast(datetime, connection.execute(select(func.clock_timestamp())).scalar_one())


def next_schedule_slot(due: datetime, now: datetime, interval_seconds: int) -> tuple[datetime, datetime]:
    if now < due:
        raise ValueError("Schedule is not due")
    interval = timedelta(seconds=interval_seconds)
    slot = due + ((now - due) // interval) * interval
    return slot, slot + interval


Publish = Callable[[Connection], ProviderMetadata]


class JobQueue:
    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def enqueue(self, request: JobRequest, correlation_id: UUID | None = None) -> UUID:
        with self.engine.begin() as connection:
            return self._enqueue(connection, request, correlation_id or uuid4())

    def _enqueue(self, connection: Connection, request: JobRequest, correlation_id: UUID) -> UUID:
        digest = request.digest()
        key = sha256(request.key.encode()).hexdigest()
        job = insert(jobs).values(
            id=uuid4(), kind=request.kind, payload=request.payload.model_dump(mode="json"),
            payload_version=request.payload_version, request_digest=digest, state=JobState.PENDING,
            available_at=request.available_at or func.statement_timestamp(),
            priority=request.priority, max_attempts=request.max_attempts,
            timeout_seconds=request.timeout_seconds, idempotency_key=key, correlation_id=correlation_id,
        ).on_conflict_do_nothing(index_elements=[jobs.c.idempotency_key]).returning(jobs.c.id)
        created = connection.scalar(job)
        if created is not None:
            return cast(UUID, created)
        prior_id, prior_digest = connection.execute(
            select(jobs.c.id, jobs.c.request_digest).where(jobs.c.idempotency_key == key)
        ).one()
        if prior_digest != digest:
            raise IdempotencyConflict("Idempotency key already used with a different job")
        return cast(UUID, prior_id)

    def register(self, worker_id: UUID, kind: ProcessKind) -> None:
        with self.engine.begin() as connection:
            connection.execute(insert(workers).values(id=worker_id, kind=kind).on_conflict_do_nothing())

    def heartbeat(self, worker_id: UUID, *, stopped: bool = False) -> None:
        with self.engine.begin() as connection:
            statement = update(workers).where(workers.c.id == worker_id, workers.c.stopped_at.is_(None))
            connection.execute(statement.values(
                heartbeat_at=func.clock_timestamp(),
                stopped_at=func.clock_timestamp() if stopped else None,
            ))

    def provider_health(self, health: ProviderHealth | None) -> None:
        with self.engine.begin() as connection:
            connection.execute(update(providers).where(providers.c.id == SYNTHETIC_PROVIDER).values(
                status="DEVELOPMENT_ONLY" if health else "DISABLED",
                health=health.status if health else "NOT_CHECKED",
                checked_at=health.checked_at if health else None,
                error_class=health.error_class if health else None,
            ))

    def claim(
        self, worker_id: UUID, kinds: Collection[JobType] | None = None, *,
        job_id: UUID | None = None,
    ) -> Claim | None:
        with self.engine.begin() as connection:
            row = connection.execute(
                select(jobs).where(
                    jobs.c.state.in_((JobState.PENDING, JobState.RETRY_WAIT)),
                    jobs.c.available_at <= func.statement_timestamp(),
                    *([jobs.c.kind.in_(kinds)] if kinds is not None else []),
                    *([jobs.c.id == job_id] if job_id is not None else []),
                ).order_by(jobs.c.priority.desc(), jobs.c.available_at, jobs.c.id)
                .limit(1).with_for_update(skip_locked=True)
            ).mappings().first()
            if row is None:
                return None
            now = db_time(connection)
            token, number = uuid4(), row["attempt_count"] + 1
            connection.execute(update(jobs).where(jobs.c.id == row["id"]).values(
                state=JobState.RUNNING, attempt_count=number, worker_id=worker_id,
                started_at=row["started_at"] or now, lease_token=token,
                lease_expires_at=now + timedelta(seconds=LEASE_SECONDS),
                error_class=None, error_summary=None,
            ))
            connection.execute(insert(attempts).values(
                job_id=row["id"], number=number, worker_id=worker_id, lease_token=token,
                outcome=JobState.RUNNING, started_at=now,
            ))
            context = JobExecutionContext(
                row["id"], worker_id, token, row["correlation_id"], number, now, row["timeout_seconds"],
            )
            return Claim(context, row["kind"], row["payload"], row["payload_version"])

    def _owned(self, connection: Connection, context: JobExecutionContext) -> tuple[RowMapping | None, datetime]:
        row = connection.execute(
            select(jobs).where(
                jobs.c.id == context.job_id, jobs.c.state == JobState.RUNNING,
                jobs.c.worker_id == context.worker_id, jobs.c.lease_token == context.lease_token,
            ).with_for_update()
        ).mappings().first()
        now = db_time(connection)
        if row is None or row["lease_expires_at"] <= now:
            return None, now
        return row, now

    def renew(self, context: JobExecutionContext) -> LeaseStatus:
        with self.engine.begin() as connection:
            row, now = self._owned(connection, context)
            if row is None:
                return "LOST"
            if row["cancel_requested_at"] is not None:
                return "CANCEL"
            connection.execute(update(jobs).where(jobs.c.id == context.job_id).values(
                lease_expires_at=now + timedelta(seconds=LEASE_SECONDS),
            ))
            return "ACTIVE"

    def complete(
        self, context: JobExecutionContext, *, result: ProviderMetadata | None = None,
        error: ErrorClass | None = None, retry_after: int = 0, interrupted: bool = False,
        publish: Publish | None = None,
    ) -> JobState | None:
        if sum(value is not None for value in (result, error, publish)) != 1:
            raise ValueError("Exactly one job completion result is required")
        with self.engine.begin() as connection:
            row, now = self._owned(connection, context)
            if row is None:
                return None
            if publish is not None and row["cancel_requested_at"] is None:
                result = publish(connection)
                now = db_time(connection)
            return self._close(connection, row, now, result, error, retry_after, interrupted=interrupted)

    def _close(
        self, connection: Connection, row: RowMapping, now: datetime, result: ProviderMetadata | None,
        error: ErrorClass | None, retry_after: int = 0, *, expired: bool = False, interrupted: bool = False,
    ) -> JobState:
        if row["cancel_requested_at"] is not None:
            state, error, result = JobState.CANCELLED, ErrorClass.CANCELLED, None
        elif result is not None:
            state = JobState.SUCCEEDED
        elif error in RETRYABLE and row["attempt_count"] < row["max_attempts"]:
            state = JobState.RETRY_WAIT
        else:
            state = JobState.FAILED
        retrying = state == JobState.RETRY_WAIT
        delay = retry_delay(row["attempt_count"], random(), retry_after)
        if row["kind"] in {JobType.OPEN_METEO_FORECAST, JobType.NASA_FIRMS_INGESTION}:
            delay = max(delay, retry_after)
        available = now + timedelta(seconds=delay)
        attempt_outcome = state.value
        if state != JobState.CANCELLED:
            if expired:
                attempt_outcome = "LEASE_EXPIRED"
            elif interrupted:
                attempt_outcome = "INTERRUPTED"
        connection.execute(update(attempts).where(
            attempts.c.job_id == row["id"], attempts.c.number == row["attempt_count"],
        ).values(finished_at=now, outcome=attempt_outcome, error_class=error))
        connection.execute(update(jobs).where(jobs.c.id == row["id"]).values(
            state=state, finished_at=None if retrying else now, worker_id=None, lease_token=None,
            lease_expires_at=None, error_class=error, error_summary=ERROR_SUMMARIES.get(error) if error else None,
            available_at=available if retrying else row["available_at"],
            result=result.model_dump(mode="json") if result else None,
        ))
        return state

    def recover(self, limit: int = 20) -> int:
        with self.engine.begin() as connection:
            expired = connection.execute(select(jobs).where(
                jobs.c.state == JobState.RUNNING, jobs.c.lease_expires_at <= func.statement_timestamp(),
            ).order_by(jobs.c.lease_expires_at, jobs.c.id).limit(limit).with_for_update(skip_locked=True)
            ).mappings().all()
            for row in expired:
                self._close(connection, row, db_time(connection), None, ErrorClass.TRANSIENT, expired=True)
            return len(expired)

    def cancel(self, job_id: UUID) -> JobState | None:
        with self.engine.begin() as connection:
            state = connection.scalar(select(jobs.c.state).where(jobs.c.id == job_id).with_for_update())
            if state is None:
                return None
            current = JobState(state)
            now = db_time(connection)
            if current == JobState.RUNNING:
                connection.execute(update(jobs).where(
                    jobs.c.id == job_id, jobs.c.cancel_requested_at.is_(None),
                ).values(cancel_requested_at=now))
            elif current in (JobState.PENDING, JobState.RETRY_WAIT):
                connection.execute(update(jobs).where(jobs.c.id == job_id).values(
                    state=JobState.CANCELLED, cancel_requested_at=now, finished_at=now,
                    error_class=ErrorClass.CANCELLED, error_summary=ERROR_SUMMARIES[ErrorClass.CANCELLED],
                ))
                return JobState.CANCELLED
            return current

    def create_schedule(
        self, payload: SyntheticPayload | WeatherPayload | FirmsPayload, interval_seconds: int
    ) -> UUID:
        schedule_id = uuid4()
        kind = (
            JobType.OPEN_METEO_FORECAST
            if isinstance(payload, WeatherPayload)
            else JobType.NASA_FIRMS_INGESTION
            if isinstance(payload, FirmsPayload)
            else JobType.SYNTHETIC_PROBE
        )
        with self.engine.begin() as connection:
            connection.execute(insert(schedules).values(
                id=schedule_id,
                kind=kind,
                payload=payload.model_dump(mode="json"),
                interval_seconds=interval_seconds,
            ))
        return schedule_id

    def disable_schedule(self, schedule_id: UUID) -> bool:
        with self.engine.begin() as connection:
            return connection.scalar(update(schedules).where(schedules.c.id == schedule_id).values(
                enabled=False, updated_at=func.clock_timestamp(),
            ).returning(schedules.c.id)) is not None

    def schedule_due(self, kinds: Collection[JobType] | None = None) -> list[tuple[UUID, UUID]]:
        with self.engine.begin() as connection:
            due = connection.execute(select(schedules).where(
                schedules.c.enabled, schedules.c.next_run_at <= func.statement_timestamp(),
                *([schedules.c.kind.in_(kinds)] if kinds is not None else []),
            ).order_by(schedules.c.next_run_at, schedules.c.id).limit(10)
                .with_for_update(skip_locked=True)).mappings().all()
            now = db_time(connection)
            runnable = []
            for row in due:
                if row["next_run_at"] > now:
                    continue
                slot, following = next_schedule_slot(row["next_run_at"], now, row["interval_seconds"])
                correlation = uuid4()
                kind = JobType(row["kind"])
                payload: SyntheticPayload | WeatherPayload | FirmsPayload
                if kind == JobType.OPEN_METEO_FORECAST:
                    payload = WeatherPayload.model_validate(row["payload"])
                    timeout = 20
                elif kind == JobType.NASA_FIRMS_INGESTION:
                    payload = FirmsPayload.model_validate(row["payload"])
                    timeout = 30
                else:
                    payload = SyntheticPayload.model_validate(row["payload"])
                    timeout = 10
                job = self._enqueue(connection, JobRequest(
                    kind=kind, payload=payload, timeout_seconds=timeout,
                    key=f"schedule:{row['id']}:{int(slot.timestamp())}", available_at=slot,
                ), correlation)
                connection.execute(update(schedules).where(schedules.c.id == row["id"]).values(
                    last_scheduled_at=slot, next_run_at=following, updated_at=now,
                ))
                runnable.append((job, correlation))
            return runnable
