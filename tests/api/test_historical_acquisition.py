"""Validate historical manifests, bounded transport, quality, and persistence."""

import asyncio
import json
import os
import sys
from datetime import timedelta
from uuid import uuid4

import httpx
import pytest
from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.operational.contracts import HistoricalPayload, JobRequest, JobType
from afet360_api.operational.historical import (
    PLANS,
    UNITS,
    DataManifest,
    fetch_historical,
    parse_archive,
)
from afet360_api.operational.historical_storage import manifest_identity
from afet360_api.operational.probe_targets import InvalidDocument
from afet360_api.operational.provider_http import ProviderHttpClient
from afet360_api.operational.queue import JobQueue
from afet360_api.operational.runtime import create_worker_engine, execute
from afet360_api.science.common import DataOrigin
from afet360_api.science.sources import forecast_time_eligible
from scripts.operations_test_db import isolated_database

FORECAST = "mugla-historical-forecast"
REANALYSIS = "mugla-era5-reanalysis"


class Stream(httpx.AsyncByteStream):
    def __init__(self, value):
        self.value = value

    async def __aiter__(self):
        yield self.value


async def resolver(_name):
    return ["1.1.1.1"]


def weather_body(missing=False):
    start, _ = PLANS[FORECAST].window
    data = {
        "longitude": 28.365,
        "latitude": 37.216,
        "timezone": "GMT",
        "utc_offset_seconds": 0,
        "hourly_units": {"time": "iso8601", **UNITS},
        "hourly": {
            "time": [
                (start + timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M")
                for h in range(24)
            ],
            "temperature_2m": [None if missing else 17.0] + [18.0] * 23,
            "precipitation": [0.0] * 24,
        },
    }
    return json.dumps(data).encode()


def test_archive_distinguishes_origin_missing_and_bounds():
    archive = parse_archive(weather_body(True), PLANS[FORECAST])
    assert archive.number_of_values == 47 and archive.missing["temperature_2m"] == 1
    analysis = parse_archive(weather_body(True), PLANS[REANALYSIS])
    assert analysis.checksum != archive.checksum
    assert PLANS[FORECAST].origin == DataOrigin.FORECAST
    assert PLANS[REANALYSIS].origin == DataOrigin.REANALYSIS
    with pytest.raises(ValidationError):
        HistoricalPayload.model_validate(
            {"plan_id": FORECAST, "start_date": "2000-01-01"}
        )
    with pytest.raises(InvalidDocument):
        parse_archive(
            weather_body().replace(b"2025-06-22T00:00", b"2026-06-22T00:00"),
            PLANS[FORECAST],
        )
    with pytest.raises(InvalidDocument):
        parse_archive(weather_body().replace(b'"mm"', b'"kg"'), PLANS[FORECAST])

    async def budget():
        async with ProviderHttpClient(
            resolver=resolver, max_attempts=2, max_bytes=16384
        ) as client:
            with pytest.raises(ValueError, match="budget"):
                await fetch_historical(client, None, FORECAST)

    asyncio.run(budget())


@pytest.mark.skipif(
    os.environ.get("AFET360_RUN_SCIENCE_DB_TESTS") != "1",
    reason="Requires isolated PostGIS",
)
def test_archive_manifest_replay_quarantine_and_api():
    with isolated_database() as (_, owner, app_engine):
        cfg = Settings(
            _env_file=None,
            env="development",
            database_url=app_engine.url.render_as_string(hide_password=False),
        )
        engine = create_worker_engine(cfg)
        queue = JobQueue(engine)
        worker = uuid4()
        queue.register(worker, "WORKER")

        async def run(plan, key, body):
            job = queue.enqueue(
                JobRequest(
                    kind=JobType.HISTORICAL_PILOT,
                    payload=HistoricalPayload(plan_id=plan),
                    key=key,
                )
            )
            claim = queue.claim(worker, {JobType.HISTORICAL_PILOT}, job_id=job)
            assert claim is not None

            def reply(request):
                assert request.headers["host"] == (
                    "archive-api.open-meteo.com"
                    if plan == REANALYSIS
                    else "historical-forecast-api.open-meteo.com"
                )
                return httpx.Response(
                    200,
                    headers={"content-type": "application/json"},
                    stream=Stream(body),
                )

            async with ProviderHttpClient(
                resolver=resolver, transport=httpx.MockTransport(reply), max_attempts=1
            ) as client:
                await execute(
                    queue,
                    claim,
                    {},
                    lambda: False,
                    catalog_client=client,
                    historical_settings=cfg,
                )
            with owner.connect() as conn:
                assert (
                    conn.scalar(
                        text("SELECT state FROM operational.jobs WHERE id=:id"),
                        {"id": job},
                    )
                    == "SUCCEEDED"
                )

        async def check():
            body = weather_body(True)
            await run(FORECAST, "archive:forecast", body)
            await run(FORECAST, "archive:replay", body + b"\n")
            await run(REANALYSIS, "archive:reanalysis", weather_body())
            await run(
                FORECAST,
                "archive:quarantine",
                b'{"error":true,"reason":"masked-fixture"}',
            )
            with owner.connect() as conn:
                assert (
                    conn.scalar(text("SELECT count(*) FROM science.source_revisions"))
                    == 2
                )
                assert (
                    conn.scalar(text("SELECT count(*) FROM science.provenance_records"))
                    == 2
                )
                rows = (
                    conn.execute(
                        text(
                            "SELECT id, manifest, raw_body FROM operational.historical_acquisitions"
                        )
                    )
                    .mappings()
                    .all()
                )
                assert len(rows) == 3
                for row in rows:
                    manifest = DataManifest.model_validate(row["manifest"])
                    assert manifest_identity(manifest) == row["id"]
                    assert not forecast_time_eligible(
                        manifest.availability, manifest.origin, manifest.retrieved_at
                    )
                    if manifest.quality_status == "QUARANTINED":
                        assert (
                            row["raw_body"] is None
                            and manifest.revision_id is None
                            and manifest.quarantine
                        )
                    else:
                        assert (
                            row["raw_body"]
                            and manifest.revision_id
                            and manifest.provenance_id
                        )
            with app_engine.connect() as conn, pytest.raises(ProgrammingError):
                conn.execute(
                    text("SELECT raw_body FROM operational.historical_acquisitions")
                )
            app = create_app(cfg)
            async with (
                app.router.lifespan_context(app),
                httpx.AsyncClient(
                    base_url="http://127.0.0.1", transport=httpx.ASGITransport(app=app)
                ) as client,
            ):
                data = await client.get("/api/v1/data/manifests?limit=1")
                assert data.status_code == 200 and data.json()["next_offset"] == 1
                identifier = data.json()["items"][0]["id"]
                detail = await client.get(f"/api/v1/data/manifests/{identifier}")
                assert (
                    detail.status_code == 200
                    and "raw_body" not in detail.text
                    and "masked-fixture" not in detail.text
                )
                assert (
                    await client.get("/api/v1/data/manifests?limit=101")
                ).status_code == 422
                assert not (await client.get("/api/v1/data/readiness")).json()[
                    "training_ready"
                ]
                summary = (await client.get("/api/v1/data/quality")).json()
                assert len(summary["items"]) == 3
                assert {row["provider"] for row in summary["provider_receipts"]} == {
                    "nasa_firms",
                    "open_meteo",
                    "usgs",
                }
                assert summary["afad_policy"] == "METADATA_PROBE_ONLY"

        try:
            asyncio.run(
                check(),
                loop_factory=asyncio.SelectorEventLoop
                if sys.platform == "win32"
                else None,
            )
        finally:
            engine.dispose()
