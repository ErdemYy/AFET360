"""Offline unit, reconciliation, checkpoint, and isolated PostGIS DB tests for EQ-2."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
import json
import os
from pathlib import Path
import sys

import httpx
import pytest
from sqlalchemy import text

from afet360_api.config import Settings
from afet360_api.earthquake.client import EarthquakeHttpClient
from afet360_api.earthquake.contracts import (
    EMSC_LICENSE_URL,
    ISC_LICENSE_URL,
    USGS_LICENSE_URL,
    EarthquakeProvider,
    EarthquakeProviderRecord,
    ReviewStatus,
    RightsStatus,
)
from afet360_api.earthquake.historical import (
    DEFAULT_CUTOFF_AT,
    HistoricalCheckpointStore,
    build_catalogue_quality_report,
    parse_isc_text,
    plan_yearly_batches,
    run_historical_acquisition,
)
from afet360_api.earthquake.reconciliation import (
    MatchDecision,
    reconcile_catalog,
)
from afet360_api.earthquake.storage import persist_reconciliation_result
from afet360_api.main import create_app
from scripts.operations_test_db import isolated_database

BASE_TIME = datetime(2017, 7, 20, 22, 31, 11, tzinfo=UTC)
RETRIEVED = datetime(2026, 11, 27, 16, 0, tzinfo=UTC)


async def _public_resolver(_host: str) -> list[str]:
    return ["93.184.216.34"]


class _BytesStream(httpx.AsyncByteStream):
    def __init__(self, payload: bytes) -> None:
        self._payload = payload

    async def __aiter__(self):  # type: ignore[no-untyped-def]
        yield self._payload


def _rec(
    provider: EarthquakeProvider,
    event_id: str,
    *,
    dt_offset_s: float = 0.0,
    lat: float = 36.93,
    lon: float = 27.41,
    depth_km: float | None = 10.0,
    depth_fixed: bool | None = None,
    mag: float | None = 6.6,
    mag_type: str | None = "mww",
    review: ReviewStatus = ReviewStatus.REVIEWED,
    hor_unc: float | None = None,
) -> EarthquakeProviderRecord:
    lic = (
        USGS_LICENSE_URL
        if provider == "usgs"
        else EMSC_LICENSE_URL
        if provider == "emsc"
        else ISC_LICENSE_URL
    )
    rights = (
        RightsStatus.PUBLIC_DOMAIN_USGS_AUTHORED
        if provider == "usgs"
        else RightsStatus.OPEN_CC_BY_4_0
        if provider == "emsc"
        else RightsStatus.ACADEMIC_CITATION_REQUIRED
    )
    return EarthquakeProviderRecord(
        provider=provider,
        product_id=f"{provider}-test-v1",
        provider_event_id=event_id,
        origin_time=BASE_TIME + timedelta(seconds=dt_offset_s),
        latitude=lat,
        longitude=lon,
        depth_km=depth_km,
        depth_fixed=depth_fixed,
        magnitude=mag,
        magnitude_type=mag_type,
        horizontal_uncertainty_km=hor_unc,
        review_status=review,
        source_agency=provider.upper(),
        retrieved_at=RETRIEVED,
        license_ref=lic,
        attribution=provider.upper(),
        rights_status=rights,
    )


def test_isc_text_parser_preserves_missing_quality_as_none() -> None:
    sample = (
        b"#EventID|Time|Latitude|Longitude|Depth/km|Author|Catalog|Contributor|"
        b"ContributorID|MagType|Magnitude|MagAuthor|EventLocationName|EventType\n"
        b"610790782|2017-07-20T22:31:11.642|36.9674|27.4232|10.2|ISC|ISC|ISC|"
        b"613382275|MW|6.64|GCMT|Dodecanese Islands|earthquake\n"
        b"610790783|2017-07-20T22:35:00.000|36.95|27.42||ISC|ISC|ISC|123|||"
        b"ISC|Dodecanese Islands|earthquake\n"
    )
    parsed = parse_isc_text(sample, retrieved_at=RETRIEVED)
    assert parsed.raw_count == 2 and parsed.invalid_count == 0
    first, second = parsed.records
    assert first.provider_event_id == "610790782" and first.magnitude_type == "MW"
    assert first.depth_fixed is None and first.horizontal_uncertainty_km is None
    assert first.station_count is None and first.rms_residual_s is None
    assert second.depth_km is None and second.magnitude is None


def test_reconciliation_confirmed_match_no_averaging_and_idempotency() -> None:
    r_usgs = _rec(
        "usgs",
        "us20009ynd",
        dt_offset_s=0.0,
        lat=36.9293,
        lon=27.4139,
        depth_km=7.0,
        mag=6.6,
        mag_type="mww",
        hor_unc=3.0,
    )
    r_emsc = _rec(
        "emsc",
        "20170720_0000091",
        dt_offset_s=0.3,
        lat=36.96,
        lon=27.43,
        depth_km=2.0,
        mag=6.6,
        mag_type="mw",
        review=ReviewStatus.UNKNOWN,
    )
    r_isc = _rec(
        "isc",
        "610790782",
        dt_offset_s=0.64,
        lat=36.9674,
        lon=27.4232,
        depth_km=10.2,
        mag=6.64,
        mag_type="MW",
        hor_unc=2.5,
    )

    res1 = reconcile_catalog(
        [r_usgs, r_emsc, r_isc], snapshot_label="ref", created_at=RETRIEVED
    )
    res2 = reconcile_catalog(
        [r_isc, r_emsc, r_usgs], snapshot_label="ref", created_at=RETRIEVED
    )

    assert res1.summary.canonical_event_count == 1
    assert res1.summary.multi_source_canonical_count == 1
    assert res1.summary.output_checksum == res2.summary.output_checksum
    canon = res1.canonical_events[0]
    # Preferred is ISC (REVIEWED + highest authority), NEVER averaged coordinates!
    assert canon.preferred_provider == "isc"
    assert (
        canon.latitude == 36.9674
        and canon.longitude == 27.4232
        and canon.depth_km == 10.2
    )
    assert canon.provider_count == 3
    assert set(canon.magnitude_types_present) == {"MW", "mw", "mww"}
    assert canon.depth_range_km == pytest.approx(8.2)
    assert all(not ev.compatibility_score_is_probability for ev in res1.evidence)


def test_doublet_and_same_provider_protection() -> None:
    # Two distinct events from the same provider 2 seconds apart MUST NEVER merge.
    a1 = _rec("usgs", "us_doublet_1", dt_offset_s=0.0, mag=4.5, mag_type="mb")
    a2 = _rec("usgs", "us_doublet_2", dt_offset_s=2.0, mag=4.6, mag_type="mb")
    # One EMSC event sitting between both -> competing candidates -> AMBIGUOUS, not auto-merged!
    b1 = _rec("emsc", "emsc_mid", dt_offset_s=1.0, mag=4.5, mag_type="ml")

    res = reconcile_catalog(
        [a1, a2, b1], snapshot_label="doublet", created_at=RETRIEVED
    )
    assert res.summary.canonical_event_count == 3  # None merged!
    assert res.summary.ambiguous_pair_count == 2
    assert len(res.ambiguous_queue) == 2
    assert all(item.decision_status == "PENDING_REVIEW" for item in res.ambiguous_queue)


def test_transitive_merge_protection() -> None:
    # A (t=0, lat=36.90) ~ B (t=4, lat=37.05, ~16.7 km) and B ~ C (t=8, lat=37.20, ~16.7 km),
    # but A vs C has dt=8s (>6s confirmed) and ~33.4 km (>25 km confirmed) -> clique check blocks chaining!
    a = _rec(
        "usgs", "us_a", dt_offset_s=0.0, lat=36.90, lon=27.40, mag=4.5, mag_type="mb"
    )
    b = _rec(
        "emsc", "emsc_b", dt_offset_s=4.0, lat=37.05, lon=27.40, mag=4.5, mag_type="mb"
    )
    c = _rec(
        "isc", "isc_c", dt_offset_s=8.0, lat=37.20, lon=27.40, mag=4.5, mag_type="mb"
    )

    res = reconcile_catalog(
        [a, b, c], snapshot_label="transitive", created_at=RETRIEVED
    )
    # Cannot merge all 3 into 1 canonical event!
    assert res.summary.canonical_event_count >= 2
    assert res.summary.ambiguous_pair_count >= 1


def test_probable_match_and_missing_magnitude_fail_closed() -> None:
    # 9s apart -> PROBABLE_MATCH -> fail-closed (not auto-merged).
    a = _rec("usgs", "us_p1", dt_offset_s=0.0, mag=4.2, mag_type="mb")
    b = _rec("emsc", "emsc_p1", dt_offset_s=9.0, mag=4.3, mag_type="ml")
    res = reconcile_catalog([a, b], snapshot_label="probable", created_at=RETRIEVED)
    assert res.summary.probable_match_pairs == 1
    assert res.summary.canonical_event_count == 2

    # Missing magnitude outside tight 3s/15km window -> INSUFFICIENT_EVIDENCE (not merged).
    c = _rec("usgs", "us_m1", dt_offset_s=0.0, mag=None, mag_type=None)
    d = _rec("emsc", "emsc_m1", dt_offset_s=5.0, mag=4.1, mag_type="ml")
    res_m = reconcile_catalog(
        [c, d], snapshot_label="missing-mag", created_at=RETRIEVED
    )
    assert res_m.summary.canonical_event_count == 2
    assert any(
        e.decision == MatchDecision.INSUFFICIENT_EVIDENCE for e in res_m.evidence
    )


def test_historical_checkpoint_cutoff_budget_and_partial_failure(
    tmp_path: Path,
) -> None:
    store = HistoricalCheckpointStore(tmp_path, "test-snap")
    batches = plan_yearly_batches(
        provider="usgs",
        aoi_code="eq-aoi-aegean-v1",
        start_year=2017,
        end_year=2018,
        min_magnitude=4.0,
        cutoff_at=DEFAULT_CUTOFF_AT,
        chunk_years=1,
    )
    assert len(batches) == 2

    usgs_ok = json.dumps(
        {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "id": "us20009ynd",
                    "geometry": {"type": "Point", "coordinates": [27.41, 36.93, 7.0]},
                    "properties": {
                        "time": 1500589871390,
                        "updated": 1500599871390,
                        "mag": 6.6,
                        "magType": "mww",
                        "net": "us",
                        "status": "reviewed",
                        "type": "earthquake",
                    },
                },
                {
                    "type": "Feature",
                    "id": "koeri_blocked_1",
                    "geometry": {"type": "Point", "coordinates": [27.42, 36.94, 8.0]},
                    "properties": {
                        "time": 1500589971390,
                        "updated": 1500599971390,
                        "mag": 4.2,
                        "magType": "ml",
                        "net": "koeri",
                        "status": "reviewed",
                        "type": "earthquake",
                    },
                },
            ],
        }
    ).encode("utf-8")

    calls = {"n": 0}

    def serve(req: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if "2018-01-01" in str(req.url):
            return httpx.Response(503)  # Simulate partial batch failure
        return httpx.Response(
            200,
            headers={"Content-Type": "application/json"},
            stream=_BytesStream(usgs_ok),
        )

    async def run_flow() -> None:
        async with EarthquakeHttpClient(
            min_interval_s=0.0,
            max_attempts=1,
            resolver=_public_resolver,
            transport=httpx.MockTransport(serve),
        ) as client:
            # 1st run: 2017 completes (1 authorized, 1 rights-filtered), 2018 fails -> NOT marked complete!
            r1 = await run_historical_acquisition(
                client, store, batches, cutoff_at=DEFAULT_CUTOFF_AT
            )
            assert r1["completed_batches"] == 1 and r1["failed_batches"] == 1
            state = store.load()
            b2017 = next(iter(state["completed_batches"].values()))
            assert b2017["persisted_count"] == 1 and b2017["rejected_rights_count"] == 1

            # Cutoff mismatch on resume MUST raise ValueError (prevents silent snapshot drift).
            with pytest.raises(ValueError, match="Cutoff mismatch"):
                await run_historical_acquisition(
                    client,
                    store,
                    batches,
                    cutoff_at=DEFAULT_CUTOFF_AT + timedelta(hours=1),
                )

            # Dry-run sees 1 completed and 1 pending.
            dry = await run_historical_acquisition(
                client, store, batches, cutoff_at=DEFAULT_CUTOFF_AT, dry_run=True
            )
            assert dry["already_completed"] == 1 and len(dry["pending_batches"]) == 1

            # Network budget guard stops before downloading when budget exhausted.
            stopped = await run_historical_acquisition(
                client,
                store,
                batches,
                cutoff_at=DEFAULT_CUTOFF_AT,
                max_network_bytes=1,
            )
            assert stopped["stopped_reason"] == "NETWORK_BUDGET_REACHED"

    asyncio.run(run_flow())

    recs = store.load_all_records()
    rec_res = reconcile_catalog(recs, snapshot_label="test-snap", created_at=RETRIEVED)
    qrep = build_catalogue_quality_report(recs, rec_res, rights_filtered_total=1)
    assert qrep["total_provider_records"] == 1 and qrep["rights_filtered_records"] == 1


@pytest.mark.skipif(
    os.environ.get("AFET360_RUN_SCIENCE_DB_TESTS") != "1",
    reason="Requires isolated PostGIS",
)
def test_eq2_isolated_db_reconciliation_persistence_and_readonly_api() -> None:
    with isolated_database() as (_, owner, app_engine):
        cfg = Settings(
            _env_file=None,
            env="development",
            database_url=app_engine.url.render_as_string(hide_password=False),
        )
        r_usgs = _rec("usgs", "us20009ynd", dt_offset_s=0.0, mag=6.6, mag_type="mww")
        r_emsc = _rec(
            "emsc", "20170720_0000091", dt_offset_s=0.4, mag=6.6, mag_type="mw"
        )
        # Add doublet pair to populate ambiguous queue as well.
        d1 = _rec("usgs", "us_d1", dt_offset_s=100.0, mag=4.2, mag_type="mb")
        d2 = _rec("usgs", "us_d2", dt_offset_s=102.0, mag=4.3, mag_type="mb")
        dm = _rec("emsc", "emsc_dm", dt_offset_s=101.0, mag=4.2, mag_type="ml")

        res = reconcile_catalog(
            [r_usgs, r_emsc, d1, d2, dm],
            snapshot_label="eq2-db-test",
            created_at=RETRIEVED,
        )

        with owner.begin() as conn:
            p1 = persist_reconciliation_result(conn, res)
            p2 = persist_reconciliation_result(conn, res)
            assert p1["replayed"] is False and p2["replayed"] is True

        # Immutable trigger rejects UPDATE on canonical_earthquake_events.
        with pytest.raises(Exception):
            with owner.begin() as conn:
                conn.execute(
                    text(
                        "UPDATE science.canonical_earthquake_events SET magnitude = 9.5"
                    )
                )

        async def check_api() -> None:
            app = create_app(cfg)
            async with (
                app.router.lifespan_context(app),
                httpx.AsyncClient(
                    base_url="http://127.0.0.1",
                    transport=httpx.ASGITransport(app=app),
                ) as api,
            ):
                # Existing EQ-1 & Phase 2D routes preserved.
                assert (await api.get("/api/v1/earthquakes/status")).status_code == 200
                assert (await api.get("/api/v1/earthquakes/aois")).status_code == 200

                # New EQ-2 read-only routes.
                hr = await api.get("/api/v1/earthquakes/historical/readiness")
                assert hr.status_code == 200
                hdata = hr.json()
                assert (
                    hdata["official_warning"] is False
                    and hdata["as_of_eligible"] is False
                )
                assert (
                    hdata["reconciliation_runs"] == 1
                    and hdata["pending_ambiguous_reviews"] == 2
                )

                snaps = await api.get("/api/v1/earthquakes/historical/snapshots")
                assert snaps.status_code == 200

                runs = await api.get("/api/v1/earthquakes/reconciliation/runs")
                assert runs.status_code == 200 and len(runs.json()["items"]) == 1

                ce = await api.get(
                    "/api/v1/earthquakes/canonical-events?aoi=eq-aoi-mugla-offshore-v1"
                )
                assert ce.status_code == 200 and len(ce.json()["items"]) == 4
                cid = ce.json()["items"][0]["canonical_event_id"]

                detail = await api.get(f"/api/v1/earthquakes/canonical-events/{cid}")
                assert detail.status_code == 200

                provs = await api.get(
                    f"/api/v1/earthquakes/canonical-events/{cid}/providers"
                )
                assert provs.status_code == 200

                amb = await api.get(
                    "/api/v1/earthquakes/reconciliation/ambiguous-queue"
                )
                assert amb.status_code == 200 and len(amb.json()["items"]) == 2

                ev = await api.get(
                    "/api/v1/earthquakes/reconciliation/evidence?decision=CONFIRMED_MATCH"
                )
                assert (
                    ev.status_code == 200
                    and ev.json()["compatibility_score_is_probability"] is False
                )

        asyncio.run(
            check_api(),
            loop_factory=asyncio.SelectorEventLoop if sys.platform == "win32" else None,
        )
