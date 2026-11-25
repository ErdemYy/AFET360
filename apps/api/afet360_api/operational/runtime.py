import asyncio
from collections.abc import Callable
from functools import partial
import logging
from pathlib import Path
import signal
from time import monotonic
from uuid import UUID, uuid4

from pydantic import ValidationError
from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError

from afet360_api.config import Settings

from .contracts import (
    ERROR_SUMMARIES, EarthquakePayload, ErrorClass, FirmsPayload, HistoricalPayload, JobError, JobExecutionContext, JobType,
    SyntheticPayload, WeatherPayload,
)
from .earthquake import fetch_earthquakes
from .earthquake_storage import publish_earthquakes
from .firms_catalog import MAX_CSV_BYTES, PROVIDER as FIRMS_PROVIDER
from .firms_storage import publish_firms_batch
from .historical import fetch_historical
from .historical_storage import publish_historical
from .nasa_firms import NasaFirmsAdapter
from .providers import (
    Handler, ProviderConfiguration, ProviderMetadata, SYNTHETIC_PROVIDER, SyntheticAdapter, handlers,
)
from .open_meteo import OpenMeteoAdapter
from .provider_http import ProviderHttpClient
from .queue import Claim, HEARTBEAT_SECONDS, JobQueue, POLL_SECONDS, ProcessKind, Publish
from .weather_catalog import PROVIDER
from .weather_storage import publish_forecast


logger = logging.getLogger("afet360.operational")
ROOT = Path(__file__).resolve().parents[4]
WORKER_ROLE = "afet360_ops_worker"
WORKER_SECRET = ROOT / ".local" / "secrets" / "ops-worker"
SHUTDOWN_SECONDS = 5.0


def create_worker_engine(settings: Settings) -> Engine:
    password = WORKER_SECRET.read_text(encoding="ascii").strip()
    if len(password) != 64 or any(char not in "0123456789abcdef" for char in password):
        raise ValueError("Invalid worker credential format")
    url = make_url(settings.database_url.get_secret_value()).set(username=WORKER_ROLE, password=password)
    return create_engine(
        url, pool_size=1, max_overflow=0, pool_timeout=2, pool_pre_ping=True, hide_parameters=True,
        connect_args={"connect_timeout": 2, "options": "-c statement_timeout=2000 -c timezone=UTC"},
    )


def event(
    name: str, *, kind: ProcessKind, worker: UUID, context: JobExecutionContext | None = None,
    job: UUID | None = None, correlation: UUID | None = None, duration: int | None = None,
    classification: ErrorClass | None = None, provider_id: str | None = None,
) -> None:
    logger.log(logging.WARNING if classification else logging.INFO, name, extra={"operational": {
        "component": kind.lower(), "worker_id": str(worker),
        "job_id": str(context.job_id) if context else str(job) if job else None,
        "correlation_id": str(context.correlation_id) if context else str(correlation) if correlation else None,
        "provider_id": provider_id or (SYNTHETIC_PROVIDER if context else None),
        "attempt": context.attempt if context else None,
        "message": ERROR_SUMMARIES[classification] if classification else name,
        "duration_ms": duration, "error_class": classification,
    }})


async def invoke(
    claim: Claim,
    registry: dict[JobType, Handler],
    weather: OpenMeteoAdapter | None = None,
    firms: NasaFirmsAdapter | None = None,
    catalog_client: ProviderHttpClient | None = None,
    historical_settings: Settings | None = None,
) -> ProviderMetadata | Publish:
    try:
        kind = JobType(claim.kind)
        if claim.payload_version != 1:
            raise ValueError("Unsupported payload version")
    except (ValidationError, ValueError):
        raise JobError(ErrorClass.VALIDATION_ERROR) from None
    if kind == JobType.OPEN_METEO_FORECAST:
        if weather is None:
            raise JobError(ErrorClass.CONFIGURATION_ERROR)
        try:
            forecast_payload = WeatherPayload.model_validate(claim.payload)
        except ValidationError:
            raise JobError(ErrorClass.VALIDATION_ERROR) from None
        async with asyncio.timeout(claim.context.timeout_seconds):
            forecast = await weather.fetch(forecast_payload)
        return partial(publish_forecast, payload=forecast_payload, context=claim.context, fetched=forecast)
    if kind == JobType.NASA_FIRMS_INGESTION:
        if firms is None:
            raise JobError(ErrorClass.CONFIGURATION_ERROR)
        try:
            firms_payload = FirmsPayload.model_validate(claim.payload)
        except ValidationError:
            raise JobError(ErrorClass.VALIDATION_ERROR) from None
        async with asyncio.timeout(claim.context.timeout_seconds):
            batch = await firms.fetch(firms_payload)
        return partial(publish_firms_batch, payload=firms_payload, context=claim.context, fetched=batch)
    if kind == JobType.EARTHQUAKE_PILOT:
        if catalog_client is None:
            raise JobError(ErrorClass.CONFIGURATION_ERROR)
        try:
            catalog_payload = EarthquakePayload.model_validate(claim.payload)
        except ValidationError:
            raise JobError(ErrorClass.VALIDATION_ERROR) from None
        async with asyncio.timeout(claim.context.timeout_seconds):
            catalog = await fetch_earthquakes(catalog_client, catalog_payload)
        return partial(publish_earthquakes, context=claim.context, fetched=catalog)
    if kind == JobType.HISTORICAL_PILOT:
        if catalog_client is None or historical_settings is None:
            raise JobError(ErrorClass.CONFIGURATION_ERROR)
        try:
            archive = HistoricalPayload.model_validate(claim.payload)
        except ValidationError:
            raise JobError(ErrorClass.VALIDATION_ERROR) from None
        async with asyncio.timeout(claim.context.timeout_seconds):
            fetched = await fetch_historical(catalog_client, historical_settings, archive.plan_id)
        return partial(publish_historical, context=claim.context, plan_id=archive.plan_id, fetched=fetched)
    try:
        payload = SyntheticPayload.model_validate(claim.payload)
    except ValidationError:
        raise JobError(ErrorClass.VALIDATION_ERROR) from None
    handler = registry.get(kind)
    if handler is None:
        raise JobError(ErrorClass.CONFIGURATION_ERROR)
    async with asyncio.timeout(claim.context.timeout_seconds):
        result = await handler(payload, claim.context)
    if result.origin != "SYNTHETIC" or result.provider_id != SYNTHETIC_PROVIDER:
        raise JobError(ErrorClass.VALIDATION_ERROR)
    return result


async def execute(
    queue: JobQueue, claim: Claim, registry: dict[JobType, Handler], stopping: Callable[[], bool],
    weather: OpenMeteoAdapter | None = None, firms: NasaFirmsAdapter | None = None,
    catalog_client: ProviderHttpClient | None = None,
    historical_settings: Settings | None = None,
) -> None:
    context = claim.context
    worker_id = context.worker_id
    began = monotonic()
    stop_deadline: float | None = None
    result = None
    error = None
    retry_after = 0
    interrupted = False
    provider = (
        PROVIDER
        if claim.kind == JobType.OPEN_METEO_FORECAST
        else FIRMS_PROVIDER
        if claim.kind == JobType.NASA_FIRMS_INGESTION
        else "usgs" if claim.kind == JobType.EARTHQUAKE_PILOT
        else SYNTHETIC_PROVIDER
    )
    if claim.kind == JobType.HISTORICAL_PILOT:
        provider = "historical"
    event("job_claimed", kind="WORKER", worker=worker_id, context=context, provider_id=provider)
    task = asyncio.create_task(invoke(claim, registry, weather, firms, catalog_client, historical_settings))
    try:
        while not task.done():
            await asyncio.wait({task}, timeout=POLL_SECONDS)
            if task.done():
                break
            if stopping():
                if stop_deadline is None:
                    stop_deadline = monotonic() + SHUTDOWN_SECONDS
                if monotonic() >= stop_deadline:
                    interrupted, error = True, ErrorClass.TRANSIENT
                    break
            queue.heartbeat(worker_id)
            lease = queue.renew(context)
            if lease == "LOST":
                event("lease_lost", kind="WORKER", worker=worker_id, context=context, provider_id=provider)
                return
            if lease == "CANCEL":
                error = ErrorClass.CANCELLED
                break
        if error is None:
            try:
                result = task.result()
            except JobError as exc:
                error, retry_after = exc.category, exc.retry_after
            except TimeoutError:
                error = ErrorClass.TIMEOUT
            except Exception:
                error = ErrorClass.UNKNOWN
        try:
            state = queue.complete(
                context, result=result if isinstance(result, ProviderMetadata) else None, error=error,
                retry_after=retry_after, interrupted=interrupted, publish=result if callable(result) else None,
            )
        except SQLAlchemyError:
            if not callable(result):
                raise
            error = ErrorClass.TRANSIENT
            state = queue.complete(context, error=error)
        event(
            f"job_{state.value.lower()}" if state else "lease_lost", kind="WORKER", worker=worker_id,
            context=context, duration=round((monotonic() - began) * 1000), classification=error, provider_id=provider,
        )
    finally:
        if not task.done():
            task.cancel()
        await asyncio.gather(task, return_exceptions=True)


async def serve(
    queue: JobQueue, kind: ProcessKind, environment: str, synthetic_enabled: bool,
    stopping: Callable[[], bool], settings: Settings | None = None,
) -> None:
    worker_id = uuid4()
    registry = handlers(environment, synthetic_enabled)
    pilot = settings is not None and environment == "development" and settings.open_meteo_pilot_enabled
    firms_pilot = settings is not None and environment == "development" and settings.nasa_firms_pilot_enabled
    client = ProviderHttpClient(max_attempts=1) if pilot and kind == "WORKER" else None
    firms_client = (
        ProviderHttpClient(max_attempts=1, total_seconds=25, max_bytes=MAX_CSV_BYTES)
        if firms_pilot and kind == "WORKER"
        else None
    )
    weather = OpenMeteoAdapter(client) if client is not None else None
    firms = (
        NasaFirmsAdapter(firms_client, settings)
        if firms_client is not None and settings is not None
        else None
    )
    active_kinds = set(registry)
    if weather is not None or (pilot and settings is not None and settings.open_meteo_schedule_enabled):
        active_kinds.add(JobType.OPEN_METEO_FORECAST)
    if firms is not None or (firms_pilot and settings is not None and settings.nasa_firms_schedule_enabled):
        active_kinds.add(JobType.NASA_FIRMS_INGESTION)
    registered = False
    last_heartbeat = 0.0
    backoff = POLL_SECONDS
    try:
        while not stopping():
            try:
                if not registered:
                    queue.register(worker_id, kind)
                    if kind == "WORKER" and registry:
                        health = await SyntheticAdapter().health(ProviderConfiguration())
                        queue.provider_health(health)
                    registered = True
                    event("process_started", kind=kind, worker=worker_id)
                now = monotonic()
                if now - last_heartbeat >= HEARTBEAT_SECONDS:
                    queue.heartbeat(worker_id)
                    last_heartbeat = now
                if active_kinds and not stopping():
                    if kind == "WORKER":
                        recovered = queue.recover()
                        if recovered:
                            event("expired_jobs_recovered", kind=kind, worker=worker_id)
                        if not stopping():
                            claim = queue.claim(worker_id, active_kinds)
                            if claim:
                                await execute(queue, claim, registry, stopping, weather, firms)
                                backoff = POLL_SECONDS
                                continue
                    else:
                        for job, correlation in queue.schedule_due(active_kinds):
                            event("job_scheduled", kind=kind, worker=worker_id, job=job, correlation=correlation)
                backoff = POLL_SECONDS
            except SQLAlchemyError:
                if backoff == POLL_SECONDS:
                    event("database_unavailable", kind=kind, worker=worker_id,
                          classification=ErrorClass.TRANSIENT)
                backoff = min(4.0, backoff * 2)
            if not stopping():
                await asyncio.sleep(backoff)
    finally:
        if client is not None:
            await client.transport.aclose()
        if firms_client is not None:
            await firms_client.transport.aclose()
        if registered:
            try:
                queue.heartbeat(worker_id, stopped=True)
            except SQLAlchemyError:
                event("stop_heartbeat_unavailable", kind=kind, worker=worker_id,
                      classification=ErrorClass.TRANSIENT)
        event("process_stopped", kind=kind, worker=worker_id)


def run_process(
    queue: JobQueue, kind: ProcessKind, environment: str, synthetic_enabled: bool,
    stop_file: Path | None, settings: Settings | None = None,
) -> None:
    received_signal = False

    def request_stop(_signum: int, _frame: object) -> None:
        nonlocal received_signal
        received_signal = True

    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, request_stop)
    asyncio.run(serve(
        queue, kind, environment, synthetic_enabled,
        lambda: received_signal or (stop_file is not None and stop_file.exists()), settings,
    ))
