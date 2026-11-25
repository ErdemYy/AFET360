"""Isolated PostgreSQL/PostGIS, worker, scheduler, and API tests for NASA FIRMS VIIRS."""

import asyncio
from datetime import UTC, datetime
import os
import sys
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, ProgrammingError

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.operational.contracts import (
    FirmsPayload,
    JobRequest,
    JobState,
    JobType,
)
from afet360_api.operational.firms_catalog import (
    MAX_CSV_BYTES,
    PILOT_BBOXES,
    SCHEDULE_SECONDS,
)
from afet360_api.operational.firms_storage import publish_firms_batch
from afet360_api.operational.nasa_firms import (
    FirmsRetrieval,
    NasaFirmsAdapter,
    firms_area_url,
    parse_firms_csv,
    redact_firms_url,
)
from afet360_api.operational.provider_http import HttpDocument, ProviderHttpClient
from afet360_api.operational.queue import JobQueue
from afet360_api.operational.runtime import create_worker_engine, execute
from scripts.operations_test_db import isolated_database

pytestmark = pytest.mark.skipif(
    os.environ.get("AFET360_RUN_SCIENCE_DB_TESTS") != "1",
    reason="Requires local PostGIS database with AFET360_RUN_SCIENCE_DB_TESTS=1",
)

FIXTURE_KEY = "fixture_" + "0123456789" + "abcdef01"
HEADER = (
    "latitude,longitude,bright_ti4,scan,track,acq_date,acq_time,"
    "satellite,instrument,confidence,version,bright_ti5,frp,daynight"
)
N20_CSV = (
    f"{HEADER}\n"
    "37.21600,28.36500,335.2,0.42,0.38,2026-11-24,0035,N20,VIIRS,h,2.0NRT,292.1,15.4,N\n"
    "36.85600,28.27100,321.0,0.45,0.40,2026-11-24,1130,N20,VIIRS,l,2.0NRT,296.0,3.2,D\n"
).encode("utf-8")
N21_CSV = (
    f"{HEADER}\n"
    "37.21605,28.36505,337.1,0.40,0.37,2026-11-24,0040,N21,VIIRS,n,2.0NRT,293.0,14.8,N\n"
).encode("utf-8")
SNPP_SP_CSV = (
    f"{HEADER},type\n"
    "37.21600,28.36500,335.2,0.42,0.38,2026-08-15,1130,N,VIIRS,h,2,292.1,18.0,D,0\n"
).encode("utf-8")
EMPTY_CSV = f"{HEADER}\n".encode("utf-8")


async def public_resolver(_host: str) -> list[str]:
    return ["1.1.1.1"]


def _app_settings(app_url: str, **overrides: object) -> Settings:
    return Settings(
        _env_file=None,
        env="development",
        database_url=app_url,
        AFET360_NASA_FIRMS_MAP_KEY=FIXTURE_KEY,
        **overrides,  # type: ignore[arg-type]
    )


def _run_firms_job(
    queue: JobQueue,
    cfg: Settings,
    payload: FirmsPayload,
    csv_body: bytes,
    *,
    key: str,
) -> None:
    worker_id = uuid4()
    queue.register(worker_id, "WORKER")
    job_id = queue.enqueue(
        JobRequest(
            kind=JobType.NASA_FIRMS_INGESTION,
            payload=payload,
            key=key,
            timeout_seconds=30,
            max_attempts=1,
        )
    )
    claim = queue.claim(worker_id, {JobType.NASA_FIRMS_INGESTION})
    assert claim is not None and claim.context.job_id == job_id

    def handler(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={"Content-Type": "text/csv"},
            stream=httpx.ByteStream(csv_body),
        )

    async def run() -> None:
        async with ProviderHttpClient(
            resolver=public_resolver,
            transport=httpx.MockTransport(handler),
            max_attempts=1,
            max_bytes=MAX_CSV_BYTES,
        ) as client:
            adapter = NasaFirmsAdapter(client, cfg)
            await execute(queue, claim, {}, lambda: False, firms=adapter)

    asyncio.run(run())
    queue.heartbeat(worker_id, stopped=True)


def test_firms_persistence_replay_multi_satellite_and_api() -> None:
    with isolated_database() as (_name, _owner, app_engine):
        cfg = _app_settings(app_engine.url.render_as_string(hide_password=False))
        worker_engine = create_worker_engine(cfg)
        try:
            queue = JobQueue(worker_engine)

            # 1. Ingest NOAA-20 NRT (2 hotspots)
            p_n20 = FirmsPayload(source_id="VIIRS_NOAA20_NRT", day_range=1, retain_raw=True)
            _run_firms_job(queue, cfg, p_n20, N20_CSV, key="firms:n20:1")

            # 2. Offline replay of identical payload -> 0 duplicate observations/revisions
            _run_firms_job(queue, cfg, p_n20, N20_CSV, key="firms:n20:2")

            # 3. Ingest NOAA-21 NRT near same coordinates -> kept separately (not merged!)
            p_n21 = FirmsPayload(source_id="VIIRS_NOAA21_NRT", day_range=1)
            _run_firms_job(queue, cfg, p_n21, N21_CSV, key="firms:n21:1")

            # 4. Ingest Suomi-NPP Standard (SP) -> separate NRT/STANDARD dataset
            p_sp = FirmsPayload(source_id="VIIRS_SNPP_SP", day_range=1)
            _run_firms_job(queue, cfg, p_sp, SNPP_SP_CSV, key="firms:snpp-sp:1")

            # 5. Ingest valid empty (header-only) CSV for Suomi-NPP NRT -> 0 obs, 0 coverage rows
            p_empty = FirmsPayload(source_id="VIIRS_SNPP_NRT", day_range=1)
            _run_firms_job(queue, cfg, p_empty, EMPTY_CSV, key="firms:snpp-nrt:empty")
            p_invalid = FirmsPayload(source_id="VIIRS_NOAA21_SP", day_range=1)
            _run_firms_job(queue, cfg, p_invalid, N20_CSV, key="firms:n21-sp:invalid")

            # 6. Verify DB invariants & least-privilege
            with app_engine.connect() as conn:
                assert conn.execute(text("SELECT count(*) FROM science.observations")).scalar_one() == 4
                assert conn.execute(text("SELECT count(*) FROM science.source_revisions")).scalar_one() == 5
                assert conn.execute(text("SELECT count(*) FROM science.observation_coverage")).scalar_one() == 0
                assert conn.execute(text("SELECT count(*) FROM operational.firms_ingestions")).scalar_one() == 6
                # SRID 4326 check
                srids = set(conn.execute(text("SELECT DISTINCT ST_SRID(location) FROM science.observations")).scalars())
                assert srids == {4326}
                # App role must NOT read raw_body
                with pytest.raises(ProgrammingError):
                    conn.execute(text("SELECT raw_body FROM operational.firms_ingestions LIMIT 1")).fetchall()
                conn.rollback()

            # 7. Scheduler budget constraint enforces interval >= 3600 and retain_raw=false
            scheduled_payload = FirmsPayload(source_id="VIIRS_NOAA20_NRT", day_range=1)
            with pytest.raises(IntegrityError, match="ck_firms_schedule_budget"):
                queue.create_schedule(p_n20, SCHEDULE_SECONDS)
            with pytest.raises(IntegrityError, match="ck_firms_schedule_budget"):
                queue.create_schedule(scheduled_payload, 3599)
            sid = queue.create_schedule(scheduled_payload, SCHEDULE_SECONDS)
            assert queue.schedule_due({JobType.OPEN_METEO_FORECAST}) == []
            [(scheduled_job, _correlation)] = queue.schedule_due({JobType.NASA_FIRMS_INGESTION})
            assert queue.schedule_due({JobType.NASA_FIRMS_INGESTION}) == []
            assert queue.disable_schedule(sid)
            assert queue.cancel(scheduled_job) == JobState.CANCELLED

            # 8. Wildfire Observation API verification
            async def check_api() -> None:
                app = create_app(cfg)
                async with app.router.lifespan_context(app), httpx.AsyncClient(
                    transport=httpx.ASGITransport(app=app),
                    base_url="http://127.0.0.1:8000",
                ) as client:
                    status_resp = await client.get("/api/v1/wildfire/observations/status")
                    assert status_resp.status_code == 200
                    sdata = status_resp.json()
                    assert sdata["credential_configured"] is True
                    assert sdata["pilot_enabled"] is False
                    assert sdata["automatic_collection_enabled"] is False
                    assert sdata["total_stored_observations"] == 4
                    assert sdata["coverage_status"] == "UNKNOWN"
                    assert sdata["negative_labels_generated"] is False
                    assert sdata["as_of_eligible"] is False
                    assert sdata["official_warning"] is False
                    assert FIXTURE_KEY not in status_resp.text
                    by_src = {s["source_id"]: s for s in sdata["sources"]}
                    assert by_src["VIIRS_NOAA20_NRT"]["state"] == "AVAILABLE"
                    assert by_src["VIIRS_NOAA20_NRT"]["stored_observation_count"] == 2
                    assert by_src["VIIRS_SNPP_NRT"]["state"] == "EMPTY_VALID"
                    assert by_src["VIIRS_SNPP_NRT"]["stored_observation_count"] == 0
                    assert by_src["VIIRS_NOAA20_SP"]["state"] == "MISSING"
                    assert by_src["VIIRS_NOAA21_SP"]["state"] == "INVALID_ROWS"
                    assert by_src["VIIRS_NOAA21_SP"]["latest_ingestion"]["rejected_row_count"] == 2

                    readiness = await client.get("/api/v1/operations/providers/readiness/nasa_firms")
                    assert readiness.status_code == 200
                    assert readiness.json()["adapter_status"] == "IMPLEMENTED"
                    assert readiness.json()["collection_status"] == "DISABLED"

                    src_resp = await client.get("/api/v1/wildfire/observations/sources")
                    assert src_resp.status_code == 200 and len(src_resp.json()) == 6
                    assert {source["source_id"] for source in src_resp.json() if source["pilot_default"]} == {
                        "VIIRS_NOAA20_NRT", "VIIRS_NOAA21_NRT",
                    }

                    list_resp = await client.get("/api/v1/wildfire/observations?limit=2&offset=0")
                    assert list_resp.status_code == 200
                    ldata = list_resp.json()
                    assert ldata["total_returned"] == 2 and ldata["next_offset"] == 2
                    assert ldata["coverage_status"] == "UNKNOWN"
                    assert FIXTURE_KEY not in list_resp.text

                    conf_resp = await client.get("/api/v1/wildfire/observations?confidence=LOW")
                    assert conf_resp.status_code == 200 and conf_resp.json()["total_returned"] == 1

                    src_filter = await client.get("/api/v1/wildfire/observations?source=VIIRS_SNPP_SP")
                    assert src_filter.status_code == 200 and src_filter.json()["total_returned"] == 1

                    bbox_filter = await client.get("/api/v1/wildfire/observations?bbox=28.3,37.1,28.4,37.3")
                    assert bbox_filter.status_code == 200 and bbox_filter.json()["total_returned"] == 3
                    selected = await client.get(
                        "/api/v1/wildfire/observations?satellite=N20"
                        "&start=2026-11-24T00:00:00Z&end=2026-11-24T01:00:00Z"
                    )
                    assert selected.status_code == 200
                    assert selected.json()["total_returned"] == 1
                    assert selected.json()["items"][0]["quality"]["source_verification"] == "UNVERIFIED"

                    geo_resp = await client.get("/api/v1/wildfire/observations?format=geojson&limit=10")
                    assert geo_resp.status_code == 200
                    gdata = geo_resp.json()
                    assert gdata["type"] == "FeatureCollection" and len(gdata["features"]) == 4
                    assert [28.365, 37.216] in [
                        f["geometry"]["coordinates"] for f in gdata["features"]
                    ]

                    first_id = ldata["items"][0]["observation_id"]
                    det_resp = await client.get(f"/api/v1/wildfire/observations/{first_id}")
                    assert det_resp.status_code == 200
                    assert "[REDACTED]" in det_resp.json()["ingestion"]["request_url_redacted"]
                    assert FIXTURE_KEY not in det_resp.text

                    assert (await client.get(f"/api/v1/wildfire/observations/{uuid4()}")).status_code == 404
                    assert (await client.get("/api/v1/wildfire/observations?bbox=29.7,36.3,27.2,37.6")).status_code == 422
                    assert (await client.get("/api/v1/wildfire/observations?start=2026-11-24T00:00:00Z")).status_code == 422

            loop_factory = asyncio.SelectorEventLoop if sys.platform == "win32" else None
            asyncio.run(check_api(), loop_factory=loop_factory)

            # A changed response preserves its own revision, including overlapping rows.
            subset_csv = b"\n".join(N20_CSV.splitlines()[:2]) + b"\n"
            _run_firms_job(queue, cfg, p_n20, subset_csv, key="firms:n20:subset")
            with app_engine.connect() as conn:
                assert conn.execute(text("""
                    SELECT count(DISTINCT source_revision_id)
                    FROM science.observations
                    GROUP BY external_id
                    HAVING count(*) > 1
                """)).scalar_one() == 2
        finally:
            worker_engine.dispose()


def test_firms_publish_rollback_leaves_clean_db() -> None:
    with isolated_database() as (_name, _owner, app_engine):
        cfg = _app_settings(app_engine.url.render_as_string(hide_password=False))
        worker_engine = create_worker_engine(cfg)
        try:
            queue = JobQueue(worker_engine)
            worker_id = uuid4()
            queue.register(worker_id, "WORKER")
            p = FirmsPayload(source_id="VIIRS_NOAA20_NRT", day_range=1)
            queue.enqueue(JobRequest(kind=JobType.NASA_FIRMS_INGESTION, payload=p, key="firms:rb:1"))
            claim = queue.claim(worker_id, {JobType.NASA_FIRMS_INGESTION})
            assert claim is not None
            batch = parse_firms_csv(
                N20_CSV,
                source_id="VIIRS_NOAA20_NRT",
                bbox=PILOT_BBOXES["mugla-pilot-bbox"],
                retrieved_at=datetime(2026, 11, 24, 18, 0, tzinfo=UTC),
            )
            url = firms_area_url(p, FIXTURE_KEY)
            fetched = FirmsRetrieval(
                redact_firms_url(url),
                HttpDocument(N20_CSV, "text/csv", batch.accepted_count, datetime.now(UTC), 1),
                batch,
            )
            with worker_engine.connect() as conn:
                tx = conn.begin()
                publish_firms_batch(conn, p, claim.context, fetched)
                tx.rollback()
            with app_engine.connect() as conn:
                for table in (
                    "science.source_revisions", "science.provenance_records", "science.observations",
                    "operational.firms_observation_attributes", "operational.firms_ingestions",
                ):
                    assert conn.execute(text(f"SELECT count(*) FROM {table}")).scalar_one() == 0
            # Cancel job cleanly
            assert queue.cancel(claim.context.job_id) == JobState.RUNNING
            queue.heartbeat(worker_id, stopped=True)
        finally:
            worker_engine.dispose()
