"""Earthquake access, license, revision, and leased persistence regression tests."""

import asyncio
import json
import os
import sys
from datetime import UTC, datetime
from functools import partial
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import text

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.operational.contracts import (
    EarthquakePayload,
    ErrorClass,
    JobError,
    JobRequest,
    JobState,
    JobType,
)
from afet360_api.operational.earthquake import (
    CatalogRetrieval,
    may_persist,
    parse_catalog,
)
from afet360_api.operational.earthquake_storage import publish_earthquakes
from afet360_api.operational.probe_targets import InvalidDocument
from afet360_api.operational.provider_http import HttpDocument, ProviderHttpClient
from afet360_api.operational.queue import JobQueue
from afet360_api.operational.runtime import create_worker_engine, execute
from scripts.operations_test_db import isolated_database

STAMP = datetime(2017, 7, 20, 22, 31, tzinfo=UTC)
ACQUIRED = datetime(2026, 11, 25, tzinfo=UTC)
PAYLOAD = EarthquakePayload(catalog="usgs")


class Stream(httpx.AsyncByteStream):
    def __init__(self, value: bytes):
        self.value = value

    async def __aiter__(self):
        yield self.value


async def resolver(_name):
    return ["1.1.1.1"]


def fixture(mag=6.6, net="us", status="reviewed"):
    epoch = int(STAMP.timestamp() * 1000)
    return json.dumps(
        {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "id": "usfixture",
                    "geometry": {"type": "Point", "coordinates": [27.4, 36.9, -0.25]},
                    "properties": {
                        "time": epoch,
                        "updated": epoch + 2000,
                        "mag": mag,
                        "magType": "mww",
                        "net": net,
                        "status": status,
                        "type": "earthquake",
                    },
                }
            ],
        }
    ).encode()


def test_catalog_provider_rights_and_times():
    (event,) = parse_catalog(fixture(), "usgs")
    assert event.occurred_at == STAMP and event.updated_at > STAMP
    assert event.location.coordinates == (27.4, 36.9) and event.depth_km == -0.25
    assert event.magnitude_type == "mww" and may_persist(event)
    assert not may_persist(parse_catalog(fixture(net="other"), "usgs")[0])
    (afad,) = parse_catalog(
        b'[{"eventID":"usfixture","date":"2017-07-21T01:31:00+03:00","longitude":"27.4","latitude":"36.9","depth":"5","magnitude":"5.6","type":"ML"}]',
        "afad",
    )
    assert afad.occurred_at == STAMP and afad.updated_at is None
    assert afad.external_id == event.external_id and afad.checksum != event.checksum
    assert afad.magnitude_type == "ML" and not may_persist(afad)
    assert parse_catalog(b'{"type":"FeatureCollection","features":[]}', "usgs") == ()
    with pytest.raises(InvalidDocument):
        parse_catalog(b'{"error":"invalid"}', "usgs")
    with pytest.raises(InvalidDocument):
        parse_catalog(b'[{"eventID":"missing"}]', "afad")


@pytest.mark.skipif(
    os.environ.get("AFET360_RUN_SCIENCE_DB_TESTS") != "1",
    reason="Requires isolated PostGIS",
)
def test_catalog_persistence_rollback_api_and_replay():
    with isolated_database() as (_, owner, app_engine):
        cfg = Settings(
            _env_file=None,
            env="development",
            database_url=app_engine.url.render_as_string(hide_password=False),
        )
        worker_engine = create_worker_engine(cfg)
        queue = JobQueue(worker_engine)
        worker = uuid4()
        queue.register(worker, "WORKER")

        def claim(key):
            jid = queue.enqueue(
                JobRequest(
                    kind=JobType.EARTHQUAKE_PILOT,
                    payload=PAYLOAD,
                    key=key,
                    max_attempts=1,
                )
            )
            task = queue.claim(worker, {JobType.EARTHQUAKE_PILOT}, job_id=jid)
            assert task is not None
            return task

        async def fetch_job(key, body):
            task = claim(key)

            def serve(request):
                assert request.url.params["catalog"] == "us"
                assert request.url.params["limit"] == "5"
                return httpx.Response(
                    200,
                    headers={"Content-Type": "application/json"},
                    stream=Stream(body),
                )

            async with ProviderHttpClient(
                resolver=resolver, transport=httpx.MockTransport(serve), max_attempts=1
            ) as client:
                await execute(queue, task, {}, lambda: False, catalog_client=client)
            with owner.connect() as conn:
                assert (
                    conn.execute(
                        text("SELECT state FROM operational.jobs WHERE id=:id"),
                        {"id": task.context.job_id},
                    ).scalar_one()
                    == "SUCCEEDED"
                )

        async def check():
            await fetch_job("catalog:v1", fixture())
            await fetch_job("catalog:replay", fixture())
            await fetch_job("catalog:v2", fixture(6.8, status="automatic"))
            task = claim("catalog:rollback")
            body = fixture(7.1)
            fetched = CatalogRetrieval(
                HttpDocument(body, "application/json", 1, ACQUIRED, 1),
                parse_catalog(body, "usgs"),
                "0" * 64,
            )
            with worker_engine.connect() as conn:
                transaction = conn.begin()
                publish_earthquakes(conn, task.context, fetched)
                transaction.rollback()
            assert (
                queue.complete(task.context, error=ErrorClass.PERMANENT)
                == JobState.FAILED
            )
            task = claim("catalog:rights")
            forbidden = CatalogRetrieval(
                fetched.document,
                parse_catalog(fixture(net="other"), "usgs"),
                fetched.request_checksum,
            )
            with pytest.raises(JobError):
                queue.complete(
                    task.context,
                    publish=partial(
                        publish_earthquakes, context=task.context, fetched=forbidden
                    ),
                )
            assert (
                queue.complete(task.context, error=ErrorClass.CONFIGURATION_ERROR)
                == JobState.FAILED
            )
            app = create_app(cfg)
            async with (
                app.router.lifespan_context(app),
                httpx.AsyncClient(
                    base_url="http://127.0.0.1",
                    transport=httpx.ASGITransport(app=app),
                ) as client,
            ):
                result = (await client.get("/api/v1/earthquakes/status")).json()
                assert (
                    result["events"] == 1
                    and result["revisions"] == 2
                    and result["ingestions"] == 3
                )
                assert not result["automatic_collection_enabled"]
                result = await client.get(
                    "/api/v1/earthquakes/events?bbox=27.2,36.3,29.7,37.6&magnitude_type=mww"
                )
                assert result.status_code == 200
                (event,) = result.json()["items"]
                assert (
                    event["magnitude"] == 6.8
                    and event["published_at"] is None
                    and not event["as_of_eligible"]
                )
                assert (
                    await client.get("/api/v1/earthquakes/events?provider=afad")
                ).json()["items"] == []
                history = await client.get(
                    f"/api/v1/earthquakes/events/{event['event_id']}/revisions?limit=1"
                )
                assert history.json()["next_offset"] == 1
                assert (
                    await client.get(f"/api/v1/earthquakes/events/{uuid4()}")
                ).status_code == 404
                assert (
                    await client.get("/api/v1/earthquakes/events?limit=101")
                ).status_code == 422

        try:
            asyncio.run(
                check(),
                loop_factory=asyncio.SelectorEventLoop
                if sys.platform == "win32"
                else None,
            )
        finally:
            worker_engine.dispose()
