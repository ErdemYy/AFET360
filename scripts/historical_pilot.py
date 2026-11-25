"""Run one registered historical pilot; repeating a plan does not make another request."""

import argparse
import asyncio
import json
from uuid import uuid4

from sqlalchemy import select

from afet360_api.config import get_settings
from afet360_api.logging_setup import configure_logging
from afet360_api.operational.contracts import (
    HistoricalPayload,
    HistoricalPlan,
    JobRequest,
    JobState,
    JobType,
)
from afet360_api.operational.historical import PLANS
from afet360_api.operational.models import jobs
from afet360_api.operational.provider_http import ProviderHttpClient
from afet360_api.operational.queue import JobQueue
from afet360_api.operational.runtime import create_worker_engine, execute


async def run(plan_id: HistoricalPlan) -> int:
    settings = get_settings()
    if settings.env != "development" or (
        PLANS[plan_id].provider == "nasa_firms"
        and not settings.firms_map_key_configured()
    ):
        raise SystemExit(
            "Historical pilot requires local configuration for the requested provider."
        )
    configure_logging(settings.log_level)
    engine = create_worker_engine(settings)
    queue = JobQueue(engine)
    worker = uuid4()
    try:
        job = queue.enqueue(
            JobRequest(
                kind=JobType.HISTORICAL_PILOT,
                payload=HistoricalPayload(plan_id=plan_id),
                key=f"phase-2e:{plan_id}:v1",
                max_attempts=1,
                timeout_seconds=25,
            )
        )
        queue.register(worker, "WORKER")
        try:
            claim = queue.claim(worker, {JobType.HISTORICAL_PILOT}, job_id=job)
            if claim is not None:
                async with ProviderHttpClient(
                    max_attempts=1,
                    max_bytes=PLANS[plan_id].max_bytes,
                    total_seconds=21,
                ) as client:
                    await execute(
                        queue,
                        claim,
                        {},
                        lambda: False,
                        catalog_client=client,
                        historical_settings=settings,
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
                    "plan_id": plan_id,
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


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", choices=tuple(PLANS))
    raise SystemExit(asyncio.run(run(parser.parse_args().plan)))


if __name__ == "__main__":
    main()
