"""EQ-4 Catalogue Completeness, Gutenberg-Richter MLE, and Seismicity Analytics tests."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
import os
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import text

from afet360_api.earthquake.seismicity import (
    AnalysisEvent,
    build_analysis_cohort,
    build_magnitude_type_inventory,
    compute_depth_distribution,
    compute_inter_event_times,
    compute_mfd,
    compute_seismicity_rate,
    compute_spatial_completeness_grid,
    estimate_gutenberg_richter,
    estimate_mc_gft,
    estimate_mc_maxc,
    estimate_mc_mbs,
    generate_synthetic_gr_catalogue,
    get_seismicity_readiness,
    infer_rounding_increment,
    normalize_magnitude_family,
    run_completeness_analysis,
)
from afet360_api.earthquake.storage import persist_completeness_run


def test_seismicity_readiness_and_blocked_sources() -> None:
    r = get_seismicity_readiness()
    assert r.automatic_collection_enabled is False
    assert r.official_warning is False
    assert r.official_early_warning is False
    assert r.as_of_eligible is False
    assert any("afad:BLOCKED" in s for s in r.blocked_sources)
    assert any("mta:BLOCKED" in s for s in r.blocked_sources)


def test_magnitude_type_separation_and_inventory() -> None:
    assert normalize_magnitude_family("Mw") == "MW_FAMILY"
    assert normalize_magnitude_family("mww") == "MW_FAMILY"
    assert normalize_magnitude_family("ML") == "ML_FAMILY"
    assert normalize_magnitude_family("mb") == "MB_FAMILY"
    assert normalize_magnitude_family(None) == "UNKNOWN"

    t0 = datetime(2020, 1, 1, tzinfo=UTC)
    evs = [
        AnalysisEvent(event_id=f"ml-{i}", provider="emsc", origin_time=t0 + timedelta(hours=i), latitude=37.0, longitude=28.0, magnitude=3.0 + (i % 10) * 0.1, magnitude_type="ML")
        for i in range(60)
    ] + [
        AnalysisEvent(event_id="mw-1", provider="usgs", origin_time=t0, latitude=37.0, longitude=28.0, magnitude=5.5, magnitude_type="mww"),
        AnalysisEvent(event_id="nomag-1", provider="isc", origin_time=t0, latitude=37.0, longitude=28.0, magnitude=None, magnitude_type=None),
    ]
    inv, missing = build_magnitude_type_inventory(evs, min_sample=50)
    assert missing == 1
    by_raw = {item.raw_magnitude_type: item for item in inv}
    assert by_raw["ML"].sample_sufficiency == "SUFFICIENT"
    assert by_raw["mww"].sample_sufficiency == "INSUFFICIENT_SAMPLE"

    # Cohort builder strictly separates ML_FAMILY from MW_FAMILY
    cohort, eligible = build_analysis_cohort(
        evs,
        snapshot_label="test-snap",
        aoi_code="eq-aoi-mugla-offshore-v1",
        start_time=datetime(2019, 1, 1, tzinfo=UTC),
        end_time=datetime(2021, 1, 1, tzinfo=UTC),
        acquisition_magnitude_floor=2.0,
        magnitude_type_group="ML_FAMILY",
    )
    assert cohort.eligible_records == 60
    assert len(eligible) == 60
    assert all(e.magnitude_type == "ML" for e in eligible)


def test_synthetic_known_b_and_mc_recovery_and_bootstrap_determinism() -> None:
    # Pre-defined synthetic experiment: true_b=1.0, true_mc=3.0, bin_width=0.1, N=2500 + 600 incomplete roll-off
    syn = generate_synthetic_gr_catalogue(
        n_events=2500,
        true_b=1.0,
        true_mc=3.0,
        bin_width=0.1,
        seed=12345,
        below_mc_rolloff_count=600,
    )
    mags = [float(e.magnitude) for e in syn if e.magnitude is not None]
    assert infer_rounding_increment(mags) == 0.1

    maxc = estimate_mc_maxc(mags, acquisition_floor=1.0, bin_width=0.1)
    gft90 = estimate_mc_gft(mags, acquisition_floor=1.0, confidence_level=90, bin_width=0.1)
    mbs = estimate_mc_mbs(mags, acquisition_floor=1.0, bin_width=0.1)

    assert maxc.censoring_status == "UNCENSORED"
    assert maxc.estimated_mc is not None and abs(maxc.estimated_mc - 3.0) <= 0.2
    assert gft90.estimated_mc is not None and abs(gft90.estimated_mc - 3.0) <= 0.2
    assert mbs.estimated_mc is not None and abs(mbs.estimated_mc - 3.0) <= 0.3

    gr1 = estimate_gutenberg_richter(
        syn,
        magnitude_type_group="ML_FAMILY",
        acquisition_floor=1.0,
        mc_threshold=3.0,
        observation_years=10.0,
        bin_width=0.1,
        bootstrap_replicates=150,
        bootstrap_seed=999,
    )
    gr2 = estimate_gutenberg_richter(
        syn,
        magnitude_type_group="ML_FAMILY",
        acquisition_floor=1.0,
        mc_threshold=3.0,
        observation_years=10.0,
        bin_width=0.1,
        bootstrap_replicates=150,
        bootstrap_seed=999,
    )
    assert gr1.scientific_status == "VALID"
    assert gr1.b_value is not None and abs(gr1.b_value - 1.0) <= 0.08
    assert gr1.uncertainty is not None and gr2.uncertainty is not None
    # Deterministic bootstrap produces identical CIs
    assert gr1.uncertainty.ci95_lower == gr2.uncertainty.ci95_lower
    assert gr1.uncertainty.ci95_upper == gr2.uncertainty.ci95_upper
    assert gr1.uncertainty.ci95_lower <= 1.0 <= gr1.uncertainty.ci95_upper  # type: ignore[operator]
    assert gr1.a_value_cumulative is not None and gr1.a_value_annualized is not None
    assert gr1.a_value_cumulative > gr1.a_value_annualized  # 10-year cumulative > 1-year annualized


def test_acquisition_censoring_guard_and_degenerate_inputs() -> None:
    # Catalogue censored right at acquisition_floor=3.5 (no events below 3.5)
    syn_cens = generate_synthetic_gr_catalogue(
        n_events=600,
        true_b=1.0,
        true_mc=3.5,
        bin_width=0.1,
        seed=77,
        acquisition_floor=3.5,
    )
    mags = [float(e.magnitude) for e in syn_cens if e.magnitude is not None]
    maxc = estimate_mc_maxc(mags, acquisition_floor=3.5, bin_width=0.1)
    assert maxc.censoring_status in {"LEFT_CENSORED", "LOWER_BOUND_LIMITED"}
    assert maxc.method_validity == "CENSORED_BOUND_ONLY"

    # Constant magnitude -> DEGENERATE_VARIANCE (never fabricates b-value)
    t0 = datetime(2020, 1, 1, tzinfo=UTC)
    const_evs = [
        AnalysisEvent(event_id=f"c-{i}", provider="usgs", origin_time=t0 + timedelta(days=i), latitude=37.0, longitude=28.0, magnitude=4.0, magnitude_type="mb")
        for i in range(80)
    ]
    gr_const = estimate_gutenberg_richter(
        const_evs,
        magnitude_type_group="MB_FAMILY",
        acquisition_floor=3.5,
        mc_threshold=4.0,
        observation_years=1.0,
        bin_width=0.1,
    )
    assert gr_const.scientific_status == "DEGENERATE_VARIANCE"
    assert gr_const.b_value is None

    # Small sample -> INSUFFICIENT_SAMPLE
    gr_small = estimate_gutenberg_richter(
        const_evs[:10],
        magnitude_type_group="MB_FAMILY",
        acquisition_floor=3.5,
        mc_threshold=3.5,
        observation_years=1.0,
    )
    assert gr_small.scientific_status == "INSUFFICIENT_SAMPLE"
    assert gr_small.b_value is None


def test_depth_semantics_partial_year_rate_and_inter_event_time() -> None:
    evs = [
        AnalysisEvent(event_id="d1", provider="isc", origin_time=datetime(2025, 6, 1, tzinfo=UTC), latitude=37.0, longitude=28.0, depth_km=12.0, depth_fixed=False, magnitude=3.5, magnitude_type="ML"),
        AnalysisEvent(event_id="d2", provider="isc", origin_time=datetime(2025, 6, 1, 0, 0, 0, 200000, tzinfo=UTC), latitude=37.0, longitude=28.0, depth_km=10.0, depth_fixed=True, magnitude=3.6, magnitude_type="ML"),
        AnalysisEvent(event_id="d3", provider="usgs", origin_time=datetime(2026, 2, 1, tzinfo=UTC), latitude=37.0, longitude=28.0, depth_km=None, depth_fixed=None, magnitude=3.8, magnitude_type="ML"),
        AnalysisEvent(event_id="d4", provider="emsc", origin_time=datetime(2026, 3, 1, tzinfo=UTC), latitude=37.0, longitude=28.0, depth_km=-1.5, depth_fixed=False, magnitude=3.9, magnitude_type="ML"),
    ]
    dd = compute_depth_distribution(evs)
    assert dd.total_events == 4
    assert dd.null_depth_count == 1
    assert dd.fixed_depth_count == 1
    assert dd.negative_depth_count == 1  # Preserved, NOT clipped to 0!
    assert dd.measured_depth_count == 2  # d1 (12.0) and d4 (-1.5)

    # Partial 2026 year MUST be explicitly flagged is_partial_period=True
    rate = compute_seismicity_rate(
        evs,
        snapshot_label="test",
        aoi_code="eq-aoi-mugla-offshore-v1",
        start_time=datetime(2025, 1, 1, tzinfo=UTC),
        end_time=datetime(2026, 11, 27, 16, 0, tzinfo=UTC),
        magnitude_threshold=3.5,
        magnitude_type_group="ML_FAMILY",
    )
    by_label = {p.period_label: p for p in rate.annual_series}
    assert by_label["2025"].is_partial_period is False
    assert by_label["2026_partial"].is_partial_period is True

    iet = compute_inter_event_times(evs, magnitude_threshold=3.5)
    assert iet.interval_count == 3
    assert iet.zero_or_subsecond_intervals == 1  # 0.2s between d1 and d2 preserved
    assert "NOT an earthquake countdown" in iet.disclaimer


def test_mfd_and_spatial_grid_no_fake_interpolation() -> None:
    syn = generate_synthetic_gr_catalogue(n_events=120, true_b=1.0, true_mc=2.5, seed=11)
    mfd = compute_mfd(
        [float(e.magnitude) for e in syn if e.magnitude is not None],
        snapshot_label="syn",
        magnitude_type_group="ML_FAMILY",
        acquisition_floor=2.0,
        observation_years=10.0,
        bin_width=0.2,
    )
    assert mfd.bin_width == 0.2
    assert mfd.bins[0].cumulative_count == 120

    cells = compute_spatial_completeness_grid(
        syn,
        aoi_code="eq-aoi-mugla-offshore-v1",
        acquisition_floor=2.0,
        magnitude_type_group="ML_FAMILY",
        observation_years=10.0,
        cell_deg=1.0,
        min_sample=50,
    )
    # Empty cells MUST remain INSUFFICIENT_SAMPLE with None mc/b (never interpolated!)
    empty_cells = [c for c in cells if c.sample_count < 50]
    assert len(empty_cells) > 0
    assert all(c.mc_estimate is None and c.b_value is None and c.mc_status == "INSUFFICIENT_SAMPLE" for c in empty_cells)
    assert all(c.land_offshore_class == "UNCLASSIFIED_NO_VERIFIED_COASTLINE" for c in cells)


@pytest.mark.skipif(
    os.environ.get("AFET360_RUN_SCIENCE_DB_TESTS") != "1",
    reason="Requires isolated PostGIS",
)
def test_eq4_isolated_postgis_persistence_immutability_and_11_apis() -> None:
    from afet360_api.main import create_app
    from afet360_api.config import Settings
    from scripts.operations_test_db import isolated_database

    syn = generate_synthetic_gr_catalogue(
        n_events=300, true_b=1.0, true_mc=2.5, seed=7, below_mc_rolloff_count=60
    )
    run = run_completeness_analysis(
        syn,
        snapshot_label="eq4-synthetic-test-v1",
        aoi_code="eq-aoi-mugla-offshore-v1",
        start_time=datetime(2015, 1, 1, tzinfo=UTC),
        end_time=datetime(2025, 1, 1, tzinfo=UTC),
        acquisition_magnitude_floor=1.5,
        magnitude_type_group="ML_FAMILY",
        bootstrap_replicates=60,
        bootstrap_seed=42,
        created_at=datetime(2026, 11, 27, 16, 0, tzinfo=UTC),
    )
    cells = compute_spatial_completeness_grid(
        syn,
        aoi_code="eq-aoi-mugla-offshore-v1",
        acquisition_floor=1.5,
        magnitude_type_group="ML_FAMILY",
        observation_years=10.0,
        cell_deg=1.0,
        min_sample=50,
    )

    with isolated_database() as (_name, owner, app_engine):
        with owner.begin() as conn:
            p1 = persist_completeness_run(conn, run, cells)
            assert p1["replayed"] is False
            assert p1["spatial_cells_inserted"] == len(cells)
            p2 = persist_completeness_run(conn, run, cells)
            assert p2["replayed"] is True

        # Immutability trigger blocks UPDATE
        with pytest.raises(Exception):
            with owner.begin() as conn:
                conn.execute(text("UPDATE science.earthquake_analysis_runs SET snapshot_label = 'tampered'"))

        settings = Settings(
            _env_file=None,
            env="development",
            database_url=app_engine.url.render_as_string(hide_password=False),
        )

        async def check_api() -> None:
            app = create_app(settings)
            async with (
                app.router.lifespan_context(app),
                httpx.AsyncClient(
                    base_url="http://127.0.0.1",
                    transport=httpx.ASGITransport(app=app),
                ) as client,
            ):
                for path in (
                    "/api/v1/earthquakes/analytics/readiness",
                    "/api/v1/earthquakes/analytics/runs",
                    "/api/v1/earthquakes/analytics/cohorts",
                    f"/api/v1/earthquakes/analytics/magnitude-frequency?run_id={run.run_id}",
                    f"/api/v1/earthquakes/analytics/completeness?run_id={run.run_id}",
                    "/api/v1/earthquakes/analytics/completeness/temporal",
                    f"/api/v1/earthquakes/analytics/completeness/spatial?run_id={run.run_id}",
                    f"/api/v1/earthquakes/analytics/gutenberg-richter?run_id={run.run_id}",
                    f"/api/v1/earthquakes/analytics/seismicity-rate?run_id={run.run_id}",
                    f"/api/v1/earthquakes/analytics/depth-distribution?run_id={run.run_id}",
                    f"/api/v1/earthquakes/analytics/inter-event-time?run_id={run.run_id}",
                ):
                    resp = await client.get(path)
                    assert resp.status_code == 200, f"Failed {path}: {resp.text}"
                    body = resp.json()
                    assert body["official_warning"] is False
                    assert body["official_early_warning"] is False
                    assert body["as_of_eligible"] is False

                assert (
                    await client.get(f"/api/v1/earthquakes/analytics/gutenberg-richter?run_id={uuid4()}")
                ).status_code == 404

        asyncio.run(check_api())
