"""Execute the single fixed USGS pilot through the leased operational queue."""

import asyncio
import json
from uuid import uuid4

from sqlalchemy import select

from afet360_api.config import get_settings
from afet360_api.logging_setup import configure_logging
from afet360_api.operational.contracts import (
    EarthquakePayload,
    JobRequest,
    JobState,
    JobType,
)
from afet360_api.operational.earthquake import MAX_BYTES
from afet360_api.operational.models import jobs
from afet360_api.operational.provider_http import ProviderHttpClient
from afet360_api.operational.queue import JobQueue
from afet360_api.operational.runtime import create_worker_engine, execute


async def run() -> int:
    settings = get_settings()
    if settings.env != "development":
        raise SystemExit("The provider pilot requires a local development environment.")
    configure_logging(settings.log_level)
    engine = create_worker_engine(settings)
    queue = JobQueue(engine)
    worker = uuid4()
    try:
        job = queue.enqueue(
            JobRequest(
                kind=JobType.EARTHQUAKE_PILOT,
                payload=EarthquakePayload(catalog="usgs"),
                key="phase-2d:usgs:kos-bodrum:v1",
                max_attempts=1,
                timeout_seconds=20,
            )
        )
        queue.register(worker, "WORKER")
        try:
            claim = queue.claim(worker, {JobType.EARTHQUAKE_PILOT}, job_id=job)
            if claim is not None:
                async with ProviderHttpClient(
                    max_attempts=1, max_bytes=MAX_BYTES
                ) as client:
                    await execute(
                        queue, claim, {}, lambda: False, catalog_client=client
                    )
        finally:
            queue.heartbeat(worker, stopped=True)
        with engine.connect() as connection:
            state, error = connection.execute(
                select(jobs.c.state, jobs.c.error_class).where(
                    jobs.c.id == job,
                )
            ).one()
        print(
            json.dumps(
                {
                    "job_id": str(job),
                    "state": state,
                    "error": error,
                    "attempted": claim is not None,
                }
            )
        )
        return int(state != JobState.SUCCEEDED)
    finally:
        engine.dispose()


if __name__ == "__main__":
    raise SystemExit(asyncio.run(run()))
