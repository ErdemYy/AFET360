"""LIVE-0 National Live Data Foundation Unit, Fail-Closed & API Contract Tests."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from pathlib import Path
import sys

import httpx
import pytest

from afet360_api.config import Settings
from afet360_api.live.ingestion import (
    LiveCheckpointStore,
    LiveHttpClient,
    LiveHttpConfig,
    SourcePermissionError,
    TransferBudgetExceededError,
    normalize_unit,
    parse_open_meteo_forecast_json,
    parse_usgs_comcat_geojson,
    run_live_source_pilot,
)
from afet360_api.live.scheduler import (
    LIVE_SCHEDULER_ACTIVE,
    SingleRunLease,
    SingleRunLeaseError,
    build_live1_schedule_policies,
    check_scheduler_disk_gate,
)
from afet360_api.live.source_registry import (
    LIVE_SOURCE_REGISTRY,
    get_live_source,
)
from afet360_api.live.temporal import TemporalScientificEnvelope
from afet360_api.main import create_app


def test_temporal_scientific_contract_and_anti_leakage() -> None:
    now = datetime(2026, 12, 29, 9, 0, tzinfo=UTC)
    obs = now - timedelta(hours=2)
    pub = now - timedelta(hours=1)
    cutoff = now - timedelta(minutes=30)

    valid_env = TemporalScientificEnvelope(
        data_role="LIVE_EVENT_DETECTION",
        retrieval_time=now,
        observation_time=obs,
        publication_time=pub,
        available_at_time=pub,
        information_cutoff=cutoff,
    )
    ok, reasons = valid_env.evaluate_as_of_eligibility()
    assert ok is True
    assert reasons == ()
    assert valid_env.freshness_seconds(now) == 7200.0

    # Missing provenance availability proof -> as_of_eligible = False (never substitute retrieval_time!)
    no_proof = TemporalScientificEnvelope(
        data_role="OPERATIONAL_FORECAST",
        retrieval_time=now,
        valid_time=now + timedelta(hours=6),
    )
    ok2, reasons2 = no_proof.evaluate_as_of_eligibility()
    assert ok2 is False
    assert "MISSING_PROVENANCE_AVAILABILITY_PROOF" in reasons2

    # Revision available AFTER cutoff -> leakage detected!
    leaked = TemporalScientificEnvelope(
        data_role="LIVE_OBSERVATION",
        retrieval_time=now,
        observation_time=obs,
        publication_time=pub,
        available_at_time=pub,
        information_cutoff=cutoff,
        revision_available_at=now,
    )
    ok3, reasons3 = leaked.evaluate_as_of_eligibility()
    assert ok3 is False
    assert "REVISION_LEAKAGE_AFTER_CUTOFF" in reasons3

    # Reanalysis claimed as operational future forecast -> hard ValueError!
    with pytest.raises(ValueError, match="operational future forecast"):
        TemporalScientificEnvelope(
            data_role="REANALYSIS_HISTORICAL",
            retrieval_time=now,
            claimed_as_operational_forecast=True,
        )

    # Naive datetime rejected
    with pytest.raises(ValueError, match="timezone-aware UTC"):
        TemporalScientificEnvelope(
            data_role="LIVE_OBSERVATION",
            retrieval_time=datetime(2026, 12, 29, 9, 0),
        )


def test_live_source_registry_all_8_hazards_and_fail_closed_permissions() -> None:
    hazards = {s.hazard_module for s in LIVE_SOURCE_REGISTRY}
    assert hazards == {
        "earthquake",
        "meteorology",
        "flood",
        "landslide",
        "drought",
        "avalanche",
        "tsunami",
        "wildfire",
    }

    # Restricted / institutional / auth-gated / official-warning sources MUST be fail-closed
    for blocked_id in (
        "eq_afad_catalog",
        "eq_koeri_kandilli",
        "met_mgm_official",
        "fl_glofas_ewds",
        "fl_nasa_gpm_imerg",
        "fl_dsi_hydrometry",
        "dr_era5_land_monthly",
        "av_mgm_high_altitude_aws",
        "ts_koeri_neamtws_bulletins",
        "wf_nasa_firms_viirs_nrt",
        "wf_modis_active_fire",
    ):
        src = get_live_source(blocked_id)
        assert src is not None, f"Missing expected source {blocked_id}"
        assert src.ingestion_permitted is False, f"{blocked_id} must be fail-closed!"

    # Open verified pilot sources are permitted
    usgs = get_live_source("eq_usgs_comcat")
    om = get_live_source("met_open_meteo_forecast")
    assert usgs is not None and usgs.ingestion_permitted is True
    assert om is not None and om.ingestion_permitted is True


def test_http_client_tls_timeout_rate_limit_etag_and_budget() -> None:
    # TLS cannot be disabled
    with pytest.raises(ValueError, match="TLS verification"):
        LiveHttpConfig(verify_tls=False)

    # 1. Retry on 429 rate-limit then succeed + ETag 304 on second call
    call_count = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        call_count["n"] += 1
        if call_count["n"] == 1:
            return httpx.Response(429, headers={"Retry-After": "0"})
        if request.headers.get("If-None-Match") == '"v1-etag"':
            return httpx.Response(304, headers={"ETag": '"v1-etag"'})
        return httpx.Response(200, json={"ok": True}, headers={"ETag": '"v1-etag"'})

    client = LiveHttpClient(
        LiveHttpConfig(max_retries=2, backoff_base_seconds=0.01, rate_limit_min_interval_seconds=0.0),
        transport=httpx.MockTransport(handler),
        sleep_fn=lambda _s: None,
    )
    r1 = client.fetch("https://example.org/data")
    assert r1.status_code == 200
    assert r1.attempts == 2
    assert r1.etag == '"v1-etag"'

    r2 = client.fetch("https://example.org/data", etag=r1.etag)
    assert r2.status_code == 304
    assert r2.not_modified is True
    assert r2.transfer_bytes == 0

    # 2. Timeout fail-closed after retries exhausted
    def timeout_handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("simulated timeout")

    tclient = LiveHttpClient(
        LiveHttpConfig(max_retries=1, backoff_base_seconds=0.01, rate_limit_min_interval_seconds=0.0),
        transport=httpx.MockTransport(timeout_handler),
        sleep_fn=lambda _s: None,
    )
    with pytest.raises(httpx.ReadTimeout):
        tclient.fetch("https://example.org/slow")

    # 3. Transfer budget exceeded fail-closed
    bclient = LiveHttpClient(
        LiveHttpConfig(max_transfer_bytes=16, rate_limit_min_interval_seconds=0.0),
        transport=httpx.MockTransport(lambda _r: httpx.Response(200, content=b"x" * 64)),
        sleep_fn=lambda _s: None,
    )
    with pytest.raises(TransferBudgetExceededError):
        bclient.fetch("https://example.org/big")


def test_pilot_duplicate_protection_malformed_quarantine_and_permission_block(
    tmp_path: Path,
) -> None:
    store = LiveCheckpointStore(tmp_path / "state")

    # Blocked source fails closed
    afad = get_live_source("eq_afad_catalog")
    assert afad is not None
    dummy_client = LiveHttpClient(
        LiveHttpConfig(rate_limit_min_interval_seconds=0.0),
        transport=httpx.MockTransport(lambda _r: httpx.Response(200, json={})),
        sleep_fn=lambda _s: None,
    )
    with pytest.raises(SourcePermissionError):
        run_live_source_pilot(
            afad,
            client=dummy_client,
            store=store,
            run_id="r-block",
            params={},
            parser_fn=parse_usgs_comcat_geojson,
            dataset_revision="v1",
        )

    # USGS valid + malformed feature -> duplicate protection on Pass 2
    usgs = get_live_source("eq_usgs_comcat")
    assert usgs is not None
    payload = {
        "type": "FeatureCollection",
        "features": [
            {
                "id": "us7000test1",
                "properties": {"mag": 3.4, "magType": "ml", "time": 1735400000000, "updated": 1735400600000, "place": "Muğla, Türkiye", "status": "reviewed"},
                "geometry": {"type": "Point", "coordinates": [28.36, 37.21, 10.0]},
            },
            {
                "id": "us7000badcoord",
                "properties": {"mag": 2.1, "time": 1735400000000},
                "geometry": {"type": "Point", "coordinates": [999.0, 999.0, 5.0]},
            },
        ],
    }
    client = LiveHttpClient(
        LiveHttpConfig(rate_limit_min_interval_seconds=0.0),
        transport=httpx.MockTransport(lambda _r: httpx.Response(200, json=payload)),
        sleep_fn=lambda _s: None,
    )
    m1, acc1, q1 = run_live_source_pilot(
        usgs,
        client=client,
        store=store,
        run_id="r-pass1",
        params={"format": "geojson"},
        parser_fn=parse_usgs_comcat_geojson,
        dataset_revision="live0-v1",
    )
    assert m1.records_read == 2
    assert m1.records_accepted == 1
    assert m1.records_quarantined == 1
    assert m1.records_duplicate_skipped == 0
    assert len(acc1) == 1 and len(q1) == 1

    # Pass 2: duplicate skipped!
    m2, acc2, _q2 = run_live_source_pilot(
        usgs,
        client=client,
        store=store,
        run_id="r-pass2",
        params={"format": "geojson"},
        parser_fn=parse_usgs_comcat_geojson,
        dataset_revision="live0-v1",
    )
    assert m2.records_accepted == 0
    assert m2.records_duplicate_skipped == 1
    assert len(acc2) == 0

    # Malformed Open-Meteo JSON quarantined cleanly
    om = get_live_source("met_open_meteo_forecast")
    assert om is not None
    bad_client = LiveHttpClient(
        LiveHttpConfig(rate_limit_min_interval_seconds=0.0),
        transport=httpx.MockTransport(lambda _r: httpx.Response(200, content=b"{bad json")),
        sleep_fn=lambda _s: None,
    )
    m_bad, acc_bad, q_bad = run_live_source_pilot(
        om,
        client=bad_client,
        store=store,
        run_id="r-badjson",
        params={},
        parser_fn=parse_open_meteo_forecast_json,
        dataset_revision="live0-v1",
    )
    assert m_bad.records_accepted == 0
    assert m_bad.records_quarantined == 1
    assert m_bad.health_status == "DEGRADED"
    assert len(acc_bad) == 0 and len(q_bad) == 1


def test_unit_normalization_and_scheduler_safety(tmp_path: Path) -> None:
    assert abs(normalize_unit(273.15, "K", "degC") - 0.0) < 1e-9
    assert abs(normalize_unit(36.0, "km/h", "m/s") - 10.0) < 1e-9
    assert abs(normalize_unit(0.012, "m", "mm") - 12.0) < 1e-9
    with pytest.raises(ValueError):
        normalize_unit(float("nan"), "m", "mm")
    with pytest.raises(ValueError):
        normalize_unit(1.0, "furlong", "m")

    assert LIVE_SCHEDULER_ACTIVE is False
    policies = build_live1_schedule_policies()
    assert len(policies) == len(LIVE_SOURCE_REGISTRY)
    assert all(p["scheduler_enabled"] is False for p in policies)

    ok_disk, free_gib = check_scheduler_disk_gate(tmp_path, min_free_gib=0.01)
    assert ok_disk is True and free_gib > 0

    lease_file = tmp_path / "live0.lease"
    with SingleRunLease(lease_file):
        with pytest.raises(SingleRunLeaseError):
            SingleRunLease(lease_file).acquire()
    assert not lease_file.exists()


def test_live0_readonly_api_endpoints_and_honesty() -> None:
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    async def _run() -> None:
        settings = Settings(
            _env_file=None,
            env="test",
            database_url="postgresql+psycopg://afet360_app:bad@127.0.0.1:59999/afet360",
        )
        app = create_app(settings)
        async with app.router.lifespan_context(app):
            transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
            async with httpx.AsyncClient(transport=transport, base_url="http://localhost") as client:
                r_st = await client.get("/api/v1/live/status")
                assert r_st.status_code == 200
                body = r_st.json()
                assert body["phase"] == "LIVE-0"
                assert body["live_scheduler_active"] is False
                assert body["forecast_active"] is False
                assert body["official_warning"] is False
                assert body["wildfire_historical_pipeline_isolated"] is True

                for ep in (
                    "/api/v1/live/sources/health",
                    "/api/v1/live/retrievals/latest",
                    "/api/v1/live/freshness",
                    "/api/v1/live/coverage",
                    "/api/v1/live/audit",
                ):
                    r = await client.get(ep)
                    assert r.status_code == 200, f"{ep} failed: {r.status_code}"

    asyncio.run(_run())
