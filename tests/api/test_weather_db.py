"""Isolated DB integration of the weather worker and read routes."""

import asyncio
from datetime import UTC, datetime, timedelta
from hashlib import sha256
import json
import os
import sys
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import create_engine, event, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.operational.contracts import (
    JobRequest,
    JobState,
    JobType,
    SyntheticPayload,
    WeatherPayload,
)
from afet360_api.operational.open_meteo import OpenMeteoAdapter
from afet360_api.operational.queue import JobQueue
from afet360_api.operational.runtime import execute, invoke
from afet360_api.science.repository import ScientificRepository
from scripts.operations_test_db import isolated_database
from test_weather import fixture_weather, mocked_client, response


pytestmark = pytest.mark.skipif(
    os.environ.get("AFET360_RUN_OPERATIONS_DB_TESTS") != "1",
    reason="Explicit opt-in for isolated PostgreSQL integration",
)
KIND = JobType.OPEN_METEO_FORECAST
LOCATION = "mugla-central"


@pytest.fixture(scope="module")
def databases():
    with isolated_database() as (_, owner, app):
        worker = create_engine(owner.url, hide_parameters=True)

        @event.listens_for(worker, "connect")
        def assume_role(connection, _record):
            with connection.cursor() as cursor:
                cursor.execute("SET ROLE afet360_ops_worker")
                cursor.execute("SET timezone TO 'UTC'")
            connection.commit()

        try:
            yield owner, app, JobQueue(worker)
        finally:
            worker.dispose()


def request(*, retain_raw=False, attempts=1):
    return JobRequest(
        kind=KIND,
        key=uuid4().hex,
        payload=WeatherPayload(location_id=LOCATION, retain_raw=retain_raw),
        max_attempts=attempts,
        timeout_seconds=20,
    )


def counts(connection):
    return tuple(
        connection.execute(
            text("""
        SELECT (SELECT count(*) FROM science.source_revisions),
               (SELECT count(*) FROM science.provenance_records),
               (SELECT count(*) FROM science.forecast_runs),
               (SELECT count(*) FROM science.weather_forecasts),
               (SELECT count(*) FROM operational.weather_ingestions)
    """)
        ).one()
    )


def test_worker_atomic_acceptance_and_read_api(databases):
    owner, app_db, queue = databases
    worker_id = uuid4()
    queue.register(worker_id, "WORKER")
    queue.enqueue(
        JobRequest(key="synthetic-for-weather-isolation", payload=SyntheticPayload())
    )
    cfg = Settings(
        _env_file=None,
        env="test",
        database_url=app_db.url.render_as_string(hide_password=False),
    )

    async def run():
        app = create_app(cfg)
        async with (
            app.router.lifespan_context(app),
            httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app),
                base_url="http://127.0.0.1",
            ) as reader,
        ):
            base = "/api/v1/weather"
            status = (await reader.get(f"{base}/status")).json()
            assert {item["state"] for item in status["points"]} == {"MISSING"}
            assert (
                not status["pilot_enabled"]
                and not status["automatic_collection_enabled"]
            )
            assert (
                await reader.get(
                    f"{base}/forecasts/latest", params={"location": LOCATION}
                )
            ).status_code == 404

            now = datetime.now(UTC)
            body = fixture_weather(now)
            body["hourly"]["temperature_2m"][50] = None
            data = json.dumps(body).encode()
            with owner.connect() as connection:
                initial = counts(connection)
            payload = request(retain_raw=True)
            first_id = queue.enqueue(payload)
            assert queue.enqueue(payload) == first_id
            assert queue.claim(worker_id, ()) is None
            async with mocked_client(lambda _: response(data)) as http:
                adapter = OpenMeteoAdapter(http)
                claim = queue.claim(worker_id, {KIND})
                assert claim is not None
                publish = await invoke(claim, {}, adapter)
                assert callable(publish)

                def fail_after_publish(connection):
                    publish(connection)
                    raise RuntimeError("rollback fixture")

                with pytest.raises(RuntimeError, match="rollback fixture"):
                    queue.complete(claim.context, publish=fail_after_publish)
                with owner.connect() as connection:
                    assert counts(connection) == initial
                assert (
                    queue.complete(claim.context, publish=publish) == JobState.SUCCEEDED
                )

            with owner.connect() as connection:
                after_first = counts(connection)
                assert tuple(
                    x - y for x, y in zip(after_first, initial, strict=True)
                ) == (1, 1, 1, 437, 1)
                row = connection.execute(
                    text("""
                    SELECT source_revision_id, forecast_run_id, response_sha256, retrieved_at, raw_body,
                           ST_SRID(requested_location), ST_SRID(returned_location)
                    FROM operational.weather_ingestions WHERE job_id=:job
                """),
                    {"job": first_id},
                ).one()
                assert row.response_sha256 == sha256(data).hexdigest()
                assert bytes(row.raw_body) == data
                assert row[-2:] == (4326, 4326)
                with Session(connection) as session:
                    revision = connection.execute(
                        text("""
                        SELECT dataset_id, external_id FROM science.source_revisions WHERE id=:rev
                    """),
                        {"rev": row.source_revision_id},
                    ).one()
                    assert (
                        ScientificRepository(session).revision_as_of(
                            revision.dataset_id,
                            revision.external_id,
                            datetime.now(UTC) + timedelta(days=1),
                        )
                        is None
                    )

            async with mocked_client(lambda _: response(data)) as http:
                replay_id = queue.enqueue(request())
                replay = queue.claim(worker_id, {KIND})
                assert replay is not None
                await execute(queue, replay, {}, lambda: False, OpenMeteoAdapter(http))
            with owner.connect() as connection:
                assert counts(connection) == (*after_first[:-1], after_first[-1] + 1)
                assert connection.execute(
                    text("""
                    SELECT forecast_run_id, raw_body FROM operational.weather_ingestions WHERE job_id=:job
                """),
                    {"job": replay_id},
                ).one() == (row.forecast_run_id, None)
            with app_db.connect() as connection, pytest.raises(DBAPIError) as error:
                connection.execute(
                    text("SELECT raw_body FROM operational.weather_ingestions")
                )
            assert error.value.orig.sqlstate == "42501"

            body["hourly"]["temperature_2m"][50] = 17.5
            new_data = json.dumps(body).encode()
            queue.enqueue(request())
            async with mocked_client(lambda _: response(new_data)) as http:
                updated = queue.claim(worker_id, {KIND})
                assert updated is not None
                await execute(queue, updated, {}, lambda: False, OpenMeteoAdapter(http))

            latest = (
                await reader.get(
                    f"{base}/forecasts/latest", params={"location": LOCATION}
                )
            ).json()
            assert latest["forecast"]["forecast_run_id"] != str(row.forecast_run_id)
            assert latest["forecast"]["forecast_initialized_at"] is None
            assert (
                latest["forecast"]["published_at"] is None
                and not latest["forecast"]["as_of_eligible"]
            )
            assert (
                latest["forecast"]["origin"] == "FORECAST"
                and not latest["forecast"]["synthetic"]
            )
            assert latest["forecast"]["reported_model"] is None
            assert latest["forecast"]["uncertainty"] == "UNKNOWN"
            assert "raw_body" not in latest["forecast"]
            assert (
                latest["coverage"][0]["state"] == "AVAILABLE"
                and latest["freshness"] == "FRESH"
            )

            history = (
                await reader.get(
                    f"{base}/forecasts", params={"location": LOCATION, "limit": 1}
                )
            ).json()
            assert history["next_offset"] == 1 and len(history["items"]) == 1
            older = (
                await reader.get(
                    f"{base}/forecasts",
                    params={"location": LOCATION, "limit": 1, "offset": 1},
                )
            ).json()
            assert older["items"][0]["forecast_run_id"] == str(row.forecast_run_id)
            assert (
                older["items"][0]["missing_value_count"] == 1
                and older["items"][0]["quality"] == "PARTIAL"
            )

            hourly = f"{base}/forecasts/{row.forecast_run_id}/hourly"
            result = (
                await reader.get(hourly, params={"location": LOCATION, "limit": 2})
            ).json()
            assert len(result["items"]) == 2 and result["next_offset"] == 2
            assert "PRIVATE" not in json.dumps(result)
            assert (
                await reader.get(hourly, params={"location": "unknown"})
            ).status_code == 422
            assert (
                await reader.get(hourly, params={"location": "mugla-coast"})
            ).status_code == 404
            assert (
                await reader.get(hourly, params={"location": LOCATION, "limit": 101})
            ).status_code == 422
            assert (
                await reader.get(
                    hourly,
                    params={"location": LOCATION, "start": "2026-11-24T00:00:00"},
                )
            ).status_code == 422

    loop_factory = asyncio.SelectorEventLoop if sys.platform == "win32" else None
    asyncio.run(run(), loop_factory=loop_factory)


def test_cancellation_expired_lease_and_schedule_gates(databases, monkeypatch):
    monkeypatch.setattr("afet360_api.operational.queue.retry_delay", lambda *_: 0)
    owner, _, queue = databases
    worker = uuid4()
    queue.register(worker, "WORKER")
    job = queue.enqueue(request(attempts=2))
    initial = queue.claim(worker, {KIND})
    assert initial is not None and initial.context.job_id == job
    with owner.begin() as connection:
        connection.execute(
            text("""
            UPDATE operational.jobs SET lease_expires_at=clock_timestamp()-interval '1 second' WHERE id=:id
        """),
            {"id": job},
        )
    assert (
        queue.complete(
            initial.context, publish=lambda _: pytest.fail("Expired lease published")
        )
        is None
    )
    assert queue.recover() == 1
    claimed = queue.claim(worker, {KIND})
    assert claimed is not None and claimed.context.attempt == 2
    assert claimed.context.job_id == job

    async def finish_retry():
        data = json.dumps(fixture_weather()).encode()
        async with mocked_client(lambda _: response(data)) as http:
            await execute(queue, claimed, {}, lambda: False, OpenMeteoAdapter(http))

    asyncio.run(finish_retry())
    with owner.connect() as connection:
        assert connection.execute(
            text("""
                SELECT j.state, count(i.job_id) FROM operational.jobs j
                LEFT JOIN operational.weather_ingestions i ON i.job_id=j.id
                WHERE j.id=:id GROUP BY j.id
            """),
            {"id": job},
        ).one() == ("SUCCEEDED", 1)

    cancelled_job = queue.enqueue(request())
    cancelled = queue.claim(worker, {KIND})
    assert cancelled is not None and cancelled.context.job_id == cancelled_job
    assert queue.cancel(cancelled_job) == JobState.RUNNING
    assert (
        queue.complete(
            cancelled.context, publish=lambda _: pytest.fail("Cancelled job published")
        )
        == JobState.CANCELLED
    )

    payload = WeatherPayload(location_id=LOCATION)
    with pytest.raises(DBAPIError):
        queue.create_schedule(payload, 60)
    schedule = queue.create_schedule(payload, 21600)
    assert queue.schedule_due({JobType.SYNTHETIC_PROBE}) == []
    assert len(queue.schedule_due({KIND})) == 1
    assert queue.schedule_due({KIND}) == []
    assert queue.disable_schedule(schedule)
