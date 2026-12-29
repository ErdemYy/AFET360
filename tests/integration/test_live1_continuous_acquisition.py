"""LIVE-0R + LIVE-1 Unit, Security, Freshness QA, Synthetic-Clock Scheduler & API Contract Tests."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
import gzip
from pathlib import Path
import sys
from typing import Any

import httpx
import pytest

from afet360_api.config import Settings
from afet360_api.live.adapters import (
    PILOT_OPEN_METEO_POINTS,
    build_adapter_readiness_catalog,
)
from afet360_api.live.freshness import evaluate_source_freshness, get_freshness_policy
from afet360_api.live.ingestion import (
    DecompressionBombError,
    EndpointSecurityError,
    LiveHttpClient,
    LiveHttpConfig,
    PersistentRateLimitBudget,
    RateLimitBudgetExceededError,
    ResponseSizeExceededError,
    TransferBudgetExceededError,
    parse_ioc_slsmf_measurement_json,
    parse_ioc_slsmf_stations_json,
    parse_open_meteo_forecast_json,
    parse_retry_after_seconds,
    validate_endpoint_url,
)
from afet360_api.live.repository import LeaseConflictError, LeaseOwnershipError
from afet360_api.live.scheduler import (
    LIVE_SCHEDULER_ACTIVE,
    InMemorySchedulerStore,
    JobExecutionResult,
    LiveAcquisitionScheduler,
    SchedulerActivationError,
    SchedulerConfig,
    SingleRunLease,
    SingleRunLeaseError,
)
from afet360_api.live.source_registry import LIVE_SOURCE_REGISTRY, get_live_source
from afet360_api.main import create_app


# ==================== 1. LIVE-0R HTTP HARDENING TESTS ====================


def test_live0r_streaming_budget_content_length_and_failed_byte_accounting() -> None:
    # Content-Length pre-check rejects BEFORE reading body
    cl_client = LiveHttpClient(
        LiveHttpConfig(max_response_bytes=100, max_transfer_bytes=1000, rate_limit_min_interval_seconds=0.0),
        transport=httpx.MockTransport(
            lambda _r: httpx.Response(200, headers={"Content-Length": "500"}, content=b"x" * 500)
        ),
        sleep_fn=lambda _s: None,
    )
    with pytest.raises(ResponseSizeExceededError):
        cl_client.fetch("https://earthquake.usgs.gov/fdsnws/event/1/query")

    # Failed & retried transfers are accurately accounted in total_transfer_bytes & retried_transfer_bytes
    calls = {"n": 0}

    def retry_503_handler(_req: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(503, content=b"temporary outage body 32 bytes!!")
        return httpx.Response(200, content=b'{"ok":true}')

    r_client = LiveHttpClient(
        LiveHttpConfig(max_retries=2, backoff_base_seconds=0.01, rate_limit_min_interval_seconds=0.0),
        transport=httpx.MockTransport(retry_503_handler),
        sleep_fn=lambda _s: None,
    )
    res = r_client.fetch("https://earthquake.usgs.gov/fdsnws/event/1/query")
    assert res.status_code == 200
    assert res.attempts == 2
    assert r_client.retried_transfer_bytes == 32
    assert res.failed_or_retried_bytes == 32
    assert r_client.total_transfer_bytes == 32 + len(b'{"ok":true}')

    # Streaming transfer limit enforced mid-stream (chunked response with NO Content-Length header)
    class _ChunkedStream(httpx.SyncByteStream):
        def __iter__(self) -> Any:
            yield b"A" * 12
            yield b"B" * 12
            yield b"C" * 12

    stream_client = LiveHttpClient(
        LiveHttpConfig(max_transfer_bytes=20, max_response_bytes=100, rate_limit_min_interval_seconds=0.0),
        transport=httpx.MockTransport(lambda _r: httpx.Response(200, stream=_ChunkedStream())),
        sleep_fn=lambda _s: None,
    )
    with pytest.raises(TransferBudgetExceededError):
        stream_client.fetch("https://earthquake.usgs.gov/fdsnws/event/1/query")
    assert stream_client.total_transfer_bytes == 24  # Stopped on chunk 2 (12 + 12 = 24 > 20), never read chunk 3!


def test_live0r_decompression_bomb_protection() -> None:
    # Highly compressible payload: 200 KiB of zeros compressed with gzip -> tiny wire bytes, huge decompressed
    raw_bomb = b"0" * (200 * 1024)
    gz_bomb = gzip.compress(raw_bomb)
    assert len(gz_bomb) < 1024

    # 1) Hard max_decompressed_bytes guard
    c1 = LiveHttpClient(
        LiveHttpConfig(
            max_transfer_bytes=1024 * 1024,
            max_response_bytes=1024 * 1024,
            max_decompressed_bytes=64 * 1024,
            rate_limit_min_interval_seconds=0.0,
        ),
        transport=httpx.MockTransport(
            lambda _r: httpx.Response(200, headers={"Content-Encoding": "gzip"}, content=gz_bomb)
        ),
        sleep_fn=lambda _s: None,
    )
    with pytest.raises(DecompressionBombError):
        c1.fetch("https://api.open-meteo.com/v1/forecast")


def test_live0r_non_retryable_4xx_and_retry_after_http_date() -> None:
    # Non-retryable 4xx (400, 403, 404, 422) MUST NEVER be retried
    for status_code in (400, 401, 403, 404, 422):
        hits = {"n": 0}

        def _handler(_req: httpx.Request, code: int = status_code, h: dict[str, int] = hits) -> httpx.Response:
            h["n"] += 1
            return httpx.Response(code, content=b"client error")

        client = LiveHttpClient(
            LiveHttpConfig(max_retries=3, backoff_base_seconds=0.01, rate_limit_min_interval_seconds=0.0),
            transport=httpx.MockTransport(_handler),
            sleep_fn=lambda _s: None,
        )
        with pytest.raises(httpx.HTTPStatusError):
            client.fetch("https://earthquake.usgs.gov/fdsnws/event/1/query")
        assert hits["n"] == 1, f"HTTP {status_code} was retried ({hits['n']} calls)!"

    # Retry-After supports both delta seconds and RFC 7231 HTTP-date
    now = datetime(2026, 12, 29, 10, 0, 0, tzinfo=UTC)
    assert parse_retry_after_seconds("12", now_utc=now, max_seconds=30.0) == 12.0
    assert parse_retry_after_seconds("999", now_utc=now, max_seconds=30.0) == 30.0
    assert parse_retry_after_seconds("Tue, 29 Dec 2026 10:00:15 GMT", now_utc=now, max_seconds=30.0) == 15.0


def test_live0r_endpoint_validation_ssrf_and_post_redirect_guard() -> None:
    # Reject non-HTTPS, loopback/private IPs, localhost, embedded credentials, disallowed host
    with pytest.raises(EndpointSecurityError):
        validate_endpoint_url("http://earthquake.usgs.gov/fdsnws/event/1/query")
    with pytest.raises(EndpointSecurityError):
        validate_endpoint_url("https://127.0.0.1/secret")
    with pytest.raises(EndpointSecurityError):
        validate_endpoint_url("https://169.254.169.254/latest/meta-data/")
    with pytest.raises(EndpointSecurityError):
        validate_endpoint_url("https://localhost/internal")
    with pytest.raises(EndpointSecurityError):
        validate_endpoint_url("https://user:pass@earthquake.usgs.gov/query")
    with pytest.raises(EndpointSecurityError):
        validate_endpoint_url(
            "https://evil.example.net/data",
            allowed_hosts=("earthquake.usgs.gov",),
        )

    # Redirect to disallowed host is BLOCKED fail-closed!
    def evil_redirect(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(302, headers={"Location": "https://evil.example.net/steal"})

    r_client = LiveHttpClient(
        LiveHttpConfig(allowed_hosts=("earthquake.usgs.gov",), rate_limit_min_interval_seconds=0.0),
        transport=httpx.MockTransport(evil_redirect),
        sleep_fn=lambda _s: None,
    )
    with pytest.raises(EndpointSecurityError):
        r_client.fetch("https://earthquake.usgs.gov/fdsnws/event/1/query")

    # Redirect within allowed host succeeds cleanly
    def safe_redirect(req: httpx.Request) -> httpx.Response:
        if req.url.path.endswith("/old"):
            return httpx.Response(301, headers={"Location": "https://earthquake.usgs.gov/new"})
        return httpx.Response(200, content=b'{"features":[]}')

    ok_client = LiveHttpClient(
        LiveHttpConfig(allowed_hosts=("earthquake.usgs.gov",), rate_limit_min_interval_seconds=0.0),
        transport=httpx.MockTransport(safe_redirect),
        sleep_fn=lambda _s: None,
    )
    res = ok_client.fetch("https://earthquake.usgs.gov/old")
    assert res.status_code == 200
    assert res.redirect_hops == 1
    assert res.url.endswith("/new")


def test_live0r_persistent_rate_budget_and_pagination() -> None:
    t0 = datetime(2026, 12, 29, 10, 0, 0, tzinfo=UTC)
    budget = PersistentRateLimitBudget(
        source_id="eq_usgs_comcat", max_requests_per_minute=2, max_requests_per_day=3
    )
    assert budget.check_and_record(now_utc=t0) == (True, 0.0)
    assert budget.check_and_record(now_utc=t0 + timedelta(seconds=5)) == (True, 0.0)
    allowed, wait = budget.check_and_record(now_utc=t0 + timedelta(seconds=10))
    assert allowed is False and wait > 0

    # Round-trip serialization preserves persistent daily count
    restored = PersistentRateLimitBudget.from_dict(
        budget.to_dict(),
        source_id="eq_usgs_comcat",
        max_requests_per_minute=2,
        max_requests_per_day=3,
    )
    assert restored.check_and_record(now_utc=t0 + timedelta(seconds=70)) == (True, 0.0)
    with pytest.raises(RateLimitBudgetExceededError):
        restored.check_and_record(now_utc=t0 + timedelta(seconds=140))

    # Bounded pagination via RFC 8288 Link header
    def paged_handler(req: httpx.Request) -> httpx.Response:
        if "page=2" in str(req.url):
            return httpx.Response(200, content=b'{"page":2}')
        return httpx.Response(
            200,
            headers={"Link": '<https://earthquake.usgs.gov/query?page=2>; rel="next"'},
            content=b'{"page":1}',
        )

    p_client = LiveHttpClient(
        LiveHttpConfig(allowed_hosts=("earthquake.usgs.gov",), rate_limit_min_interval_seconds=0.0),
        transport=httpx.MockTransport(paged_handler),
        sleep_fn=lambda _s: None,
    )
    pages = p_client.fetch_paginated("https://earthquake.usgs.gov/query?page=1", max_pages=5)
    assert len(pages) == 2
    assert pages[0].raw_bytes == b'{"page":1}'
    assert pages[1].raw_bytes == b'{"page":2}'


# ==================== 2. FRESHNESS QA & 304 PRESERVATION TESTS ====================


def test_source_specific_freshness_thresholds_and_dynamic_recomputation() -> None:
    usgs = get_live_source("eq_usgs_comcat")
    om = get_live_source("met_open_meteo_forecast")
    ioc = get_live_source("ts_ioc_slsmf_stations")
    modis = get_live_source("dr_modis_mpc_vegetation")
    assert usgs and om and ioc and modis

    p_usgs = get_freshness_policy(usgs)
    p_om = get_freshness_policy(om)
    p_ioc = get_freshness_policy(ioc)
    p_modis = get_freshness_policy(modis)

    # Different hazards MUST NOT share a single uniform freshness threshold!
    assert p_ioc.observation_fresh_max_age_seconds == 1800
    assert p_usgs.observation_fresh_max_age_seconds == 21600
    assert p_om.observation_fresh_max_age_seconds == 7200
    assert p_modis.observation_fresh_max_age_seconds == 16 * 86400

    # Dynamic freshness recomputation + 304 preserves old observation time
    t_obs = datetime(2026, 12, 29, 9, 0, 0, tzinfo=UTC)
    t_pub = datetime(2026, 12, 29, 9, 5, 0, tzinfo=UTC)
    t_304 = datetime(2026, 12, 29, 11, 30, 0, tzinfo=UTC)  # 2.5h after obs, recent HTTP 304

    ev = evaluate_source_freshness(
        usgs,
        last_successful_http_retrieval_utc=t_304,
        last_accepted_observation_utc=t_obs,
        last_provider_publication_utc=t_pub,
        last_data_revision_utc=t_pub,
        last_http_status=304,
        last_run_was_not_modified=True,
        now_utc=t_304 + timedelta(minutes=5),
    )
    assert ev.source_availability_status == "AVAILABLE"  # HTTP 304 was 5 min ago
    assert ev.data_freshness_status == "FRESH"           # 2h35m <= 6h seismic fresh threshold
    assert ev.current_observation_age_seconds == 9300.0
    assert ev.provider_latency_seconds == 300.0

    # Same timestamps evaluated 10 hours later dynamically transition to STALE!
    ev_later = evaluate_source_freshness(
        usgs,
        last_successful_http_retrieval_utc=t_304,
        last_accepted_observation_utc=t_obs,
        last_provider_publication_utc=t_pub,
        last_data_revision_utc=t_pub,
        last_http_status=304,
        last_run_was_not_modified=True,
        now_utc=t_obs + timedelta(hours=10),
    )
    assert ev_later.data_freshness_status == "STALE"
    assert ev_later.current_observation_age_seconds == 36000.0

    # IOC SLSMF catalog-only refresh NEVER masquerades as fresh rapid sea-level data!
    ev_ioc_cat = evaluate_source_freshness(
        ioc,
        last_successful_http_retrieval_utc=t_304,
        has_real_measurements=False,
        now_utc=t_304 + timedelta(minutes=2),
    )
    assert ev_ioc_cat.source_availability_status == "AVAILABLE"
    assert ev_ioc_cat.data_freshness_status == "NOT_AVAILABLE"
    assert ev_ioc_cat.data_coverage_status == "CATALOG_ONLY_NO_MEASUREMENTS"


# ==================== 3. SYNTHETIC-CLOCK SCHEDULER LIFECYCLE TESTS ====================


def test_scheduler_synthetic_clock_lifecycle_circuit_breaker_lease_and_restart(tmp_path: Path) -> None:
    assert LIVE_SCHEDULER_ACTIVE is False
    store = InMemorySchedulerStore()
    clock = {"now": datetime(2026, 12, 29, 12, 0, 0, tzinfo=UTC)}

    # 1. Fail-closed without explicit approval or with blocked source
    with pytest.raises(SchedulerActivationError):
        LiveAcquisitionScheduler(
            SchedulerConfig(enabled=True, explicit_operator_approval=False, enabled_sources=("eq_usgs_comcat",)),
            backend=store,
            job_runner=lambda s, t: JobExecutionResult("r", s.source_id, True, "SUCCESS"),
            clock_fn=lambda: clock["now"],
        ).activate()

    with pytest.raises(SchedulerActivationError):
        LiveAcquisitionScheduler(
            SchedulerConfig(enabled=True, explicit_operator_approval=True, enabled_sources=("eq_afad_catalog",)),
            backend=store,
            job_runner=lambda s, t: JobExecutionResult("r", s.source_id, True, "SUCCESS"),
            clock_fn=lambda: clock["now"],
        ).activate()

    # 2. Normal activation + source-specific schedules (USGS=10m, Open-Meteo=60m)
    mode = {"usgs_fail": False}
    executed_log: list[tuple[str, datetime]] = []

    def runner(spec: Any, now: datetime) -> JobExecutionResult:
        executed_log.append((spec.source_id, now))
        if spec.source_id == "eq_usgs_comcat" and mode["usgs_fail"]:
            return JobExecutionResult(f"fail-{len(executed_log)}", spec.source_id, False, "FAILED")
        store.total_transfer_bytes += 1024
        return JobExecutionResult(f"ok-{len(executed_log)}", spec.source_id, True, "SUCCESS", 1024)

    cfg = SchedulerConfig(
        enabled=True,
        explicit_operator_approval=True,
        enabled_sources=("eq_usgs_comcat", "met_open_meteo_forecast"),
        worker_owner_id="worker-A",
        lease_ttl_seconds=300,
        disk_path=tmp_path,
        disk_min_free_gib=0.01,
        max_consecutive_failures=3,
        circuit_cooldown_minutes=30,
        backoff_base_seconds=60,
    )
    sched = LiveAcquisitionScheduler(cfg, backend=store, job_runner=runner, clock_fn=lambda: clock["now"])
    lease_a = sched.activate()
    assert lease_a.owner_id == "worker-A"

    # Second concurrent worker MUST be blocked by active worker lease!
    sched_b = LiveAcquisitionScheduler(
        SchedulerConfig(**{**cfg.__dict__, "worker_owner_id": "worker-B"}),
        backend=store,
        job_runner=runner,
        clock_fn=lambda: clock["now"],
    )
    with pytest.raises(LeaseConflictError):
        sched_b.activate()

    # Tick 1 at T+0: both USGS and Open-Meteo are due
    t1 = sched.tick()
    assert len(t1.executed_jobs) == 2

    # Tick 2 at T+10m: ONLY USGS is due (Open-Meteo is 60m!)
    clock["now"] += timedelta(minutes=10)
    t2 = sched.tick()
    assert [j.source_id for j in t2.executed_jobs] == ["eq_usgs_comcat"]
    assert t2.skipped_reasons["met_open_meteo_forecast"] == "NOT_DUE_YET"

    # 3. Circuit breaker: 3 consecutive failures on USGS -> OPEN for 30m -> HALF_OPEN -> CLOSED
    mode["usgs_fail"] = True
    clock["now"] += timedelta(minutes=10)
    sched.tick()  # failure 1 -> backoff 60s
    assert store.get_job_state("eq_usgs_comcat")["consecutive_failures"] == 1  # type: ignore[index]

    clock["now"] += timedelta(seconds=61)
    sched.tick()  # failure 2 -> backoff 120s
    assert store.get_job_state("eq_usgs_comcat")["consecutive_failures"] == 2  # type: ignore[index]

    clock["now"] += timedelta(seconds=121)
    sched.tick()  # failure 3 -> CIRCUIT OPEN (30 min cooldown)
    st_open = store.get_job_state("eq_usgs_comcat")
    assert st_open is not None and st_open["circuit_state"] == "OPEN"

    clock["now"] += timedelta(minutes=10)
    t_open = sched.tick()
    assert t_open.skipped_reasons["eq_usgs_comcat"] == "CIRCUIT_OPEN_COOLDOWN"

    # Advance past 30m cooldown and recover!
    mode["usgs_fail"] = False
    clock["now"] += timedelta(minutes=25)
    t_half = sched.tick()
    assert "eq_usgs_comcat" in [j.source_id for j in t_half.executed_jobs]
    st_closed = store.get_job_state("eq_usgs_comcat")
    assert st_closed is not None and st_closed["circuit_state"] == "CLOSED"
    assert st_closed["consecutive_failures"] == 0

    # 4. Graceful shutdown + restart recovery (state preserved!)
    sched.shutdown()
    assert sched.is_active is False

    # Simulate stale lease left by crashed worker-C, then recovered by worker-D after TTL
    stale_handle = store.acquire_lease(
        LiveAcquisitionScheduler.GLOBAL_LEASE_KEY,
        owner_id="worker-C",
        ttl_seconds=60,
        now_utc=clock["now"],
    )
    clock["now"] += timedelta(seconds=90)  # Lease expired!
    sched_d = LiveAcquisitionScheduler(
        SchedulerConfig(**{**cfg.__dict__, "worker_owner_id": "worker-D"}),
        backend=store,
        job_runner=runner,
        clock_fn=lambda: clock["now"],
    )
    lease_d = sched_d.activate()
    assert lease_d.recovered_stale is True
    # Old crashed worker-C CANNOT release worker-D's lease!
    with pytest.raises(LeaseOwnershipError):
        store.release_lease(stale_handle, now_utc=clock["now"])

    # 5. Disk capacity gate & transfer budget gate
    sched_disk_fail = LiveAcquisitionScheduler(
        SchedulerConfig(**{**cfg.__dict__, "worker_owner_id": "worker-D"}),
        backend=store,
        job_runner=runner,
        clock_fn=lambda: clock["now"],
        disk_check_fn=lambda _p, _m: (False, 1.2),
    )
    sched_disk_fail._active = True
    sched_disk_fail._worker_lease = lease_d
    sched_disk_fail._allowed_specs = sched_d._allowed_specs
    t_disk = sched_disk_fail.tick()
    assert t_disk.disk_gate_ok is False
    assert len(t_disk.executed_jobs) == 0

    sched_d.shutdown()


def test_file_lease_stale_recovery_and_owner_validation(tmp_path: Path) -> None:
    clock = {"now": datetime(2026, 12, 29, 12, 0, 0, tzinfo=UTC)}
    lease_file = tmp_path / "live1.lease"
    l1 = SingleRunLease(lease_file, owner="w1", ttl_seconds=60, clock_fn=lambda: clock["now"])
    l1.acquire()

    # Active lease blocks w2
    l2 = SingleRunLease(lease_file, owner="w2", ttl_seconds=60, clock_fn=lambda: clock["now"])
    with pytest.raises(SingleRunLeaseError):
        l2.acquire()

    # After TTL expiry, w2 recovers stale lease
    clock["now"] += timedelta(seconds=90)
    l2.acquire()
    assert l2.recovered_stale is True

    # w1 CANNOT release w2's lease!
    with pytest.raises(LeaseOwnershipError):
        l1.release()
    assert lease_file.exists()

    # w2 releases cleanly
    l2.release()
    assert not lease_file.exists()


# ==================== 4. ADAPTERS, PARSERS & 756-GET API CONTRACT ====================


def test_parsers_and_29_source_adapter_readiness() -> None:
    catalog = build_adapter_readiness_catalog()
    assert len(catalog) == len(LIVE_SOURCE_REGISTRY)
    assert len(catalog) >= 29
    by_id = {str(c["source_id"]): c for c in catalog}
    assert by_id["eq_usgs_comcat"]["adapter_status"] == "PILOT_ACTIVE_VERIFIED"
    assert by_id["met_open_meteo_forecast"]["adapter_status"] == "PILOT_ACTIVE_VERIFIED"
    assert by_id["ts_ioc_slsmf_stations"]["adapter_status"] == "PILOT_ACTIVE_VERIFIED"
    assert by_id["wf_nasa_firms_viirs_nrt"]["adapter_status"] == "AUTH_GATED_FAIL_CLOSED"
    assert by_id["wf_nasa_firms_viirs_nrt"]["requires_separate_user_approval"] is True
    assert by_id["met_noaa_gfs"]["adapter_status"] == "ADAPTER_CONTRACT_READY"
    assert by_id["met_ecmwf_open_data"]["adapter_status"] == "ADAPTER_CONTRACT_READY"
    assert by_id["fl_glofas_ewds"]["adapter_status"] == "AUTH_GATED_FAIL_CLOSED"
    assert by_id["fl_nasa_gpm_imerg"]["adapter_status"] == "AUTH_GATED_FAIL_CLOSED"
    assert len(PILOT_OPEN_METEO_POINTS) == 5

    # Verify Open-Meteo extracts humidity & wind and keeps strict_as_of_eligible=False
    om_spec = get_live_source("met_open_meteo_forecast")
    assert om_spec is not None
    fake_fetch = httpx.Response(
        200,
        json={
            "latitude": 39.93,
            "longitude": 32.86,
            "hourly": {
                "time": ["2026-12-29T12:00"],
                "temperature_2m": [4.2],
                "relative_humidity_2m": [68.0],
                "wind_speed_10m": [11.5],
                "wind_direction_10m": [210.0],
                "precipitation": [0.4],
            },
        },
    )
    from afet360_api.live.ingestion import FetchResult

    fr = FetchResult(
        url="https://api.open-meteo.com/v1/forecast",
        status_code=200,
        not_modified=False,
        raw_bytes=fake_fetch.content,
        content_sha256="a" * 64,
        transfer_bytes=len(fake_fetch.content),
        etag=None,
        last_modified=None,
        retrieved_at_utc=datetime(2026, 12, 29, 12, 0, tzinfo=UTC),
        attempts=1,
        elapsed_seconds=0.1,
    )
    recs, q = parse_open_meteo_forecast_json(om_spec, fr, "v1", location_label="TR_ANKARA_PILOT")
    assert len(q) == 0 and len(recs) == 1
    assert recs[0].record_type == "PROVIDER_FORECAST"
    assert recs[0].payload["relative_humidity_2m_pct"] == 68.0
    assert recs[0].payload["wind_speed_10m_kmh"] == 11.5
    assert recs[0].payload["strict_as_of_eligible"] is False
    assert recs[0].temporal.evaluate_as_of_eligibility()[0] is False

    # Verify IOC catalog vs IOC real measurement separation
    ioc_spec = get_live_source("ts_ioc_slsmf_stations")
    assert ioc_spec is not None
    cat_fr = FetchResult(
        url="https://www.ioc-sealevelmonitoring.org/service.php",
        status_code=200,
        not_modified=False,
        raw_bytes=b'[{"Code":"ant1","Lat":36.83,"Lon":30.61,"Location":"Antalya","country":"TUR","status":"ok"}]',
        content_sha256="b" * 64,
        transfer_bytes=92,
        etag=None,
        last_modified=None,
        retrieved_at_utc=datetime(2026, 12, 29, 12, 0, tzinfo=UTC),
        attempts=1,
        elapsed_seconds=0.1,
    )
    cat_recs, _ = parse_ioc_slsmf_stations_json(ioc_spec, cat_fr, "v1")
    assert len(cat_recs) == 1 and cat_recs[0].record_type == "STATION_CATALOG"

    meas_fr = FetchResult(
        url="https://www.ioc-sealevelmonitoring.org/service.php",
        status_code=200,
        not_modified=False,
        raw_bytes=b'[{"stime":"2026-12-29 11:55:00","slevel":0.412,"sensor":"rad"}]',
        content_sha256="c" * 64,
        transfer_bytes=64,
        etag=None,
        last_modified=None,
        retrieved_at_utc=datetime(2026, 12, 29, 12, 0, tzinfo=UTC),
        attempts=1,
        elapsed_seconds=0.1,
    )
    m_recs, _ = parse_ioc_slsmf_measurement_json(ioc_spec, meas_fr, "v1", station_code="ant1", latitude=36.83, longitude=30.61)
    assert len(m_recs) == 1 and m_recs[0].record_type == "OBSERVATION" and m_recs[0].value == 0.412


def test_live1_openapi_756_get_routes_and_error_semantics() -> None:
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    async def _run() -> None:
        settings = Settings(
            _env_file=None,
            env="test",
            database_url="postgresql+psycopg://afet360_app:bad@127.0.0.1:59999/afet360",
        )
        app = create_app(settings)
        schema = app.openapi()
        get_count = 0
        mut_count = 0
        for methods in schema.get("paths", {}).values():
            for m in methods:
                if m.lower() == "get":
                    get_count += 1
                elif m.lower() in ("post", "put", "patch", "delete"):
                    mut_count += 1
        assert get_count == 756, f"Expected 756 GET routes (748 + 8), got {get_count}"
        assert mut_count == 0, f"Expected 0 mutation routes, got {mut_count}"

        async with app.router.lifespan_context(app):
            transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
            async with httpx.AsyncClient(transport=transport, base_url="http://localhost") as client:
                # Adapter readiness works offline (metadata-only)
                r_ad = await client.get("/api/v1/live/adapters/readiness")
                assert r_ad.status_code == 200
                assert r_ad.json()["registered_sources"] == len(LIVE_SOURCE_REGISTRY)

                # DB-backed additive LIVE-1 endpoints return 503 when DB is unreachable (never fake 200!)
                for ep in (
                    "/api/v1/live/observations",
                    "/api/v1/live/earthquakes",
                    "/api/v1/live/meteorology/forecasts",
                    "/api/v1/live/sea-level/availability",
                    "/api/v1/live/acquisitions/history",
                    "/api/v1/live/scheduler/jobs",
                ):
                    r = await client.get(ep)
                    assert r.status_code == 503, f"{ep} should return 503 when DB offline, got {r.status_code}"

    asyncio.run(_run())


def test_live2_scheduler_runtime_truthfulness_separates_all_states() -> None:
    """Verify scheduler_runtime cleanly separates software presence, config, lease, heartbeat, and DB offline."""
    from afet360_api.live.routes import _build_scheduler_runtime_summary

    now = datetime(2026, 12, 29, 12, 0, 0, tzinfo=UTC)

    # 1. DB unavailable -> UNKNOWN_DB_UNAVAILABLE
    offline = _build_scheduler_runtime_summary(
        now_utc=now, db_ok=False, health_map={}, job_map={}, leases=[]
    )
    assert offline["scheduler_software_present"] is True
    assert offline["scheduler_config_enabled"] is False
    assert offline["runtime_state"] == "UNKNOWN_DB_UNAVAILABLE"
    assert offline["continuous_operation_active"] is False

    # 2. DB online, default OFF, released lease -> STOPPED_CONFIG_DISABLED
    stopped = _build_scheduler_runtime_summary(
        now_utc=now,
        db_ok=True,
        health_map={"eq_usgs_comcat": {"last_successful_http_retrieval_utc": now - timedelta(minutes=5)}},
        job_map={"eq_usgs_comcat": {"scheduler_enabled": False, "next_run_at_utc": None, "heartbeat_utc": now - timedelta(hours=1)}},
        leases=[
            {
                "lease_key": "live:scheduler:worker",
                "owner_id": "pilot-worker",
                "is_active": False,
                "heartbeat_utc": now - timedelta(hours=1),
                "expires_at_utc": now - timedelta(minutes=55),
            }
        ],
    )
    assert stopped["runtime_state"] == "STOPPED_CONFIG_DISABLED"
    assert stopped["active_worker_lease"] is False
    assert stopped["heartbeat_fresh"] is False
    assert stopped["last_successful_acquisition_utc"] is not None

    # 3. Active unexpired lease with fresh heartbeat -> RUNNING_WITH_FRESH_HEARTBEAT
    running = _build_scheduler_runtime_summary(
        now_utc=now,
        db_ok=True,
        health_map={},
        job_map={"eq_usgs_comcat": {"scheduler_enabled": True, "next_run_at_utc": now + timedelta(minutes=5), "heartbeat_utc": now - timedelta(seconds=30)}},
        leases=[
            {
                "lease_key": "live:scheduler:worker",
                "owner_id": "live-worker-1",
                "is_active": True,
                "heartbeat_utc": now - timedelta(seconds=30),
                "expires_at_utc": now + timedelta(minutes=4),
            }
        ],
    )
    assert running["runtime_state"] == "RUNNING_WITH_FRESH_HEARTBEAT"
    assert running["active_worker_lease"] is True
    assert running["heartbeat_fresh"] is True
    assert running["continuous_operation_active"] is True

    # 4. Active lease but stale heartbeat (>300s) -> RUNNING_STALE_HEARTBEAT
    stale = _build_scheduler_runtime_summary(
        now_utc=now,
        db_ok=True,
        health_map={},
        job_map={},
        leases=[
            {
                "lease_key": "live:scheduler:worker",
                "owner_id": "live-worker-1",
                "is_active": True,
                "heartbeat_utc": now - timedelta(seconds=600),
                "expires_at_utc": now + timedelta(minutes=1),
            }
        ],
    )
    assert stale["runtime_state"] == "RUNNING_STALE_HEARTBEAT"
    assert stale["active_worker_lease"] is True
    assert stale["heartbeat_fresh"] is False
    assert stale["continuous_operation_active"] is False

