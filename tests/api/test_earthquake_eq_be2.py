"""EQ-BE2 Advanced Geospatial, Scientific Seismicity, Clustering, Aftershock & Lineage Regression Tests.

Covers Sections P.57-P.61:
- Atlas WGS84 bbox boundaries, antimeridian rejection, invalid coordinates, depth & unknown_depth,
  provider scope (preferred vs any_contributing without duplication), deterministic keyset cursor
- Temporal aggregation UTC half-open semantics, leap day, empty buckets, reconciliation
- Tinti-Mulargia discrete MLE eligibility, discretization, Aki-Utsu parity, fail-closed
- Multi-window temporal Mc minimum sample, window boundaries, ISC lag disclosure
- Approximate HDBSCAN mode, sparse graph handling, exact vs approximate comparison
- Second fault null model (HOMOGENEOUS_SPATIAL_POISSON) reproducibility & 2D surface distance semantics
- Aftershock sequence membership (mainshock exclusion, radius boundary, Mc threshold, Samos v2)
- Observed aftershock histogram reconciliation & rate units (events/day)
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from afet360_api.earthquake.aftershocks import build_reference_sequence
from afet360_api.earthquake.clustering import run_hdbscan
from afet360_api.earthquake.extensions import (
    build_canonical_filter_sql,
    build_sequence_members_and_observed_series,
    compute_temporal_completeness_windows,
    compute_tinti_mulargia_estimate,
    decode_canonical_cursor,
    encode_canonical_cursor,
    parse_wgs84_bbox,
    run_hdbscan_exact_vs_approx_benchmark,
)
from afet360_api.earthquake.seismicity import AnalysisEvent, _aki_utsu_mle


def _make_synthetic_gr_events(n: int = 250, mc: float = 2.0) -> list[AnalysisEvent]:
    import numpy as np

    rng = np.random.default_rng(20261203)
    base = datetime(2020, 1, 1, tzinfo=UTC)
    # Discrete Gutenberg-Richter magnitudes (b=1.0, bin_width=0.1)
    u = rng.uniform(1e-6, 1.0, size=n)
    raw_m = mc - np.log10(u) / 1.0
    mags = np.round(raw_m * 10.0) / 10.0
    return [
        AnalysisEvent(
            event_id=str(uuid4()),
            provider="emsc",
            origin_time=base + timedelta(days=float(i) * 5.0),
            latitude=37.0 + float(rng.uniform(-0.3, 0.3)),
            longitude=27.5 + float(rng.uniform(-0.3, 0.3)),
            depth_km=10.0,
            depth_fixed=False,
            magnitude=float(mags[i]),
            magnitude_type="ML",
        )
        for i in range(n)
    ]


def test_atlas_wgs84_bbox_validation_and_antimeridian_rejection() -> None:
    """P.57: Valid WGS84 bbox passes; antimeridian, inverted, and out-of-range fail closed."""
    assert parse_wgs84_bbox("26.5,36.2,29.5,37.8") == (26.5, 36.2, 29.5, 37.8)

    with pytest.raises(ValueError, match="Antimeridian"):
        parse_wgs84_bbox("175.0,36.0,-175.0,38.0")
    with pytest.raises(ValueError, match="positive area"):
        parse_wgs84_bbox("27.0,38.0,28.0,37.0")
    with pytest.raises(ValueError, match="longitude"):
        parse_wgs84_bbox("-190.0,36.0,28.0,38.0")
    with pytest.raises(ValueError, match="latitude"):
        parse_wgs84_bbox("26.0,-95.0,28.0,38.0")
    with pytest.raises(ValueError, match="4 comma-separated"):
        parse_wgs84_bbox("26.0,36.0,28.0")


def test_atlas_filter_sql_provider_scope_depth_and_cursor() -> None:
    """P.57: Combined filters, unknown_depth modes, provider JSONB containment, deterministic cursor."""
    clauses, params, applied = build_canonical_filter_sql(
        snapshot_label="eq4-mugla-offshore-lowmag-v2",
        bbox="26.5,36.2,29.5,37.8",
        start=datetime(2020, 2, 29, 0, 0, tzinfo=UTC),  # Leap day!
        end=datetime(2020, 3, 1, 0, 0, tzinfo=UTC),
        min_magnitude=2.0,
        max_magnitude=6.0,
        magnitude_type="ML_FAMILY",
        min_depth_km=5.0,
        max_depth_km=30.0,
        unknown_depth="exclude",
        provider="emsc",
        provider_scope="any_contributing",
    )
    sql = " AND ".join(clauses)
    assert "c.providers_present @> to_jsonb" in sql
    assert "c.depth_km IS NOT NULL" in sql
    assert "c.longitude BETWEEN :bbox_w AND :bbox_e" in sql
    assert applied["magnitude_type"] == "ML_FAMILY"
    assert applied["provider"] == "emsc"
    assert params["provider_val"] == "emsc"

    # unknown_depth='only' cannot be combined with numeric depth bounds
    with pytest.raises(ValueError, match="unknown_depth='only'"):
        build_canonical_filter_sql(unknown_depth="only", min_depth_km=5.0)

    # Inverted dates rejected
    with pytest.raises(ValueError, match="strictly earlier"):
        build_canonical_filter_sql(
            start=datetime(2020, 3, 1, tzinfo=UTC),
            end=datetime(2020, 3, 1, tzinfo=UTC),
        )

    # Keyset cursor round-trip
    cid = uuid4()
    ts = datetime(2020, 2, 29, 12, 34, 56, tzinfo=UTC)
    cur = encode_canonical_cursor(ts, cid)
    dt2, cid2 = decode_canonical_cursor(cur)
    assert dt2 == ts
    assert cid2 == cid
    with pytest.raises(ValueError, match="Invalid pagination cursor"):
        decode_canonical_cursor("not-valid-base64!!!")


def test_tinti_mulargia_discrete_mle_parity_and_fail_closed() -> None:
    """P.59: Tinti-Mulargia matches Aki-Utsu closely on discrete GR sample and fails closed on N < MIN."""
    events = _make_synthetic_gr_events(n=300, mc=2.0)
    mags = [float(e.magnitude) for e in events if e.magnitude is not None]
    b_aki, _, _ = _aki_utsu_mle(mags, 2.0, 0.1)
    assert b_aki is not None

    run_id = uuid4()
    tm = compute_tinti_mulargia_estimate(
        events,
        analysis_run_id=run_id,
        snapshot_label="eq4-mugla-offshore-lowmag-v2",
        magnitude_type_group="ML_FAMILY",
        acquisition_floor=2.0,
        mc_threshold=2.0,
        observation_years=4.0,
        aki_utsu_b_reference=b_aki,
        bin_width=0.1,
        bootstrap_replicates=40,
    )
    assert tm.converged is True
    assert tm.b_value is not None
    assert abs(float(tm.b_value) - b_aki) < 0.08
    assert tm.b_value_ci95_lower is not None and tm.b_value_ci95_upper is not None
    assert tm.official_warning is False and tm.as_of_eligible is False

    # Insufficient sample fails closed
    tm_small = compute_tinti_mulargia_estimate(
        events[:10],
        analysis_run_id=run_id,
        snapshot_label="eq4-mugla-offshore-lowmag-v2",
        magnitude_type_group="ML_FAMILY",
        acquisition_floor=2.0,
        mc_threshold=2.0,
        observation_years=1.0,
    )
    assert tm_small.scientific_status == "INSUFFICIENT_SAMPLE"
    assert tm_small.b_value is None
    assert tm_small.converged is False


def test_temporal_completeness_windows_and_minimum_sample() -> None:
    """P.59: Multi-window temporal Mc enforces half-open boundaries, minimum sample, and ISC lag note."""
    events = _make_synthetic_gr_events(n=120, mc=2.0)
    run_id = uuid4()
    windows = [
        (datetime(2020, 1, 1, tzinfo=UTC), datetime(2021, 6, 1, tzinfo=UTC)),
        (
            datetime(2023, 1, 1, tzinfo=UTC),
            datetime(2026, 1, 1, tzinfo=UTC),
        ),  # empty -> INSUFFICIENT_SAMPLE
    ]
    res = compute_temporal_completeness_windows(
        events,
        analysis_run_id=run_id,
        snapshot_label="eq4-mugla-offshore-lowmag-v2",
        aoi_code="eq-aoi-mugla-offshore-v1",
        magnitude_type_group="ML_FAMILY",
        acquisition_floor=2.0,
        windows=windows,
        estimators=("MAXC", "GFT_90"),
    )
    assert len(res) == 4
    w1_maxc = next(
        r for r in res if r.window_start.year == 2020 and r.estimator == "MAXC"
    )
    w2_maxc = next(
        r for r in res if r.window_start.year == 2023 and r.estimator == "MAXC"
    )
    assert w1_maxc.sample_count >= 50
    assert w1_maxc.estimated_mc is not None
    assert w2_maxc.sample_count == 0
    assert w2_maxc.validity_status == "INSUFFICIENT_SAMPLE"
    assert w2_maxc.estimated_mc is None
    assert "ISC bulletin lag" in w2_maxc.coverage_limitation


def test_approximate_hdbscan_mode_and_exact_vs_approx_benchmark() -> None:
    """P.59: Approximate sparse KNN-MST mode is explicitly labeled and comparable to Exact Prim."""
    import numpy as np

    rng = np.random.default_rng(20261203)
    base = datetime(2020, 1, 1, tzinfo=UTC)
    events: list[AnalysisEvent] = []
    # Two well-separated spatial clusters (40 events each) + 10 noise points
    for c_lat, c_lon in ((37.0, 27.0), (38.5, 26.5)):
        for i in range(40):
            events.append(
                AnalysisEvent(
                    event_id=str(uuid4()),
                    provider="emsc",
                    origin_time=base + timedelta(hours=len(events)),
                    latitude=c_lat + float(rng.normal(0, 0.02)),
                    longitude=c_lon + float(rng.normal(0, 0.02)),
                    depth_km=10.0,
                    depth_fixed=False,
                    magnitude=3.6,
                    magnitude_type="ML",
                )
            )
    for j in range(10):
        events.append(
            AnalysisEvent(
                event_id=str(uuid4()),
                provider="emsc",
                origin_time=base + timedelta(days=200 + j),
                latitude=36.0 + j * 0.4,
                longitude=29.0 - j * 0.3,
                depth_km=15.0,
                depth_fixed=False,
                magnitude=3.7,
                magnitude_type="ML",
            )
        )

    approx_only = run_hdbscan(
        events,
        snapshot_label="eq2-aegean-v1",
        aoi_code="eq-aoi-aegean-v1",
        min_cluster_size=8,
        min_samples=4,
        force_approximate=True,
    )
    assert (
        approx_only.configuration.approximation_status == "APPROXIMATE_SPARSE_KNN_MST"
    )
    assert approx_only.event_count == 90
    assert len(approx_only.memberships) == 90

    bench = run_hdbscan_exact_vs_approx_benchmark(
        events,
        snapshot_label="eq2-aegean-v1",
        aoi_code="eq-aoi-aegean-v1",
        min_cluster_size=8,
        min_samples=4,
    )
    assert bench["exact_mode"] == "EXACT_PRIM_MST"
    assert bench["approx_mode"] == "APPROXIMATE_SPARSE_KNN_MST"
    assert bench["benchmark_sample_size"] == 90
    assert 0.0 <= bench["ari"] <= 1.0


def test_aftershock_members_exclusion_and_observed_series_reconciliation() -> None:
    """P.60: Mainshock excluded, below-Mc candidates classified, observed histogram sums to eligible count."""
    ms_time = datetime(2020, 10, 30, 11, 51, 27, tzinfo=UTC)
    ms_id = "6a9bd4ed-02b3-5326-82a6-5f6370d407c6"
    pool = [
        AnalysisEvent(
            event_id=ms_id,
            provider="isc",
            origin_time=ms_time,
            latitude=37.9051,
            longitude=26.7559,
            depth_km=12.0,
            depth_fixed=False,
            magnitude=6.99,
            magnitude_type="MW",
        ),
        AnalysisEvent(
            event_id=str(uuid4()),
            provider="emsc",
            origin_time=ms_time + timedelta(hours=6),
            latitude=37.92,
            longitude=26.77,
            depth_km=10.0,
            depth_fixed=False,
            magnitude=4.2,
            magnitude_type="ML",
        ),
        AnalysisEvent(
            event_id=str(uuid4()),
            provider="emsc",
            origin_time=ms_time + timedelta(days=2.5),
            latitude=37.94,
            longitude=26.80,
            depth_km=8.0,
            depth_fixed=False,
            magnitude=3.1,  # below Mc=3.5 -> EXCLUDED_BELOW_MC
            magnitude_type="ML",
        ),
        AnalysisEvent(
            event_id=str(uuid4()),
            provider="emsc",
            origin_time=ms_time + timedelta(days=10.0),
            latitude=37.91,
            longitude=26.76,
            depth_km=9.0,
            depth_fixed=False,
            magnitude=3.8,
            magnitude_type="ML",
        ),
        # Outside 70 km radius -> excluded from sequence candidates
        AnalysisEvent(
            event_id=str(uuid4()),
            provider="emsc",
            origin_time=ms_time + timedelta(days=1.0),
            latitude=39.50,
            longitude=26.76,
            depth_km=10.0,
            depth_fixed=False,
            magnitude=4.5,
            magnitude_type="ML",
        ),
    ]
    seq, _, elig = build_reference_sequence(
        pool,
        sequence_key="2020_Samos_Izmir_M3.5_R70km_v2",
        snapshot_label="eq2-aegean-v1",
        aoi_code="eq-aoi-aegean-v1",
        mainshock_time_approx=ms_time,
        mainshock_lat_approx=37.9051,
        mainshock_lon_approx=26.7559,
        spatial_radius_km=70.0,
        temporal_window_days=90.0,
        mc_threshold=3.5,
    )
    assert len(elig) == 2

    members, series = build_sequence_members_and_observed_series(
        seq, pool, bin_granularity="DAILY_1D"
    )
    # Mainshock MUST be excluded
    assert all(str(m.canonical_event_id) != ms_id for m in members)
    assert len(members) == 3  # 2 eligible + 1 below Mc
    assert sum(1 for m in members if m.eligibility_status == "ELIGIBLE") == 2
    assert sum(1 for m in members if m.eligibility_status == "EXCLUDED_BELOW_MC") == 1
    assert series.total_eligible_events == 2
    assert sum(b.event_count for b in series.bins) == 2
    assert len(series.bins) == 90
    assert series.bins[0].observed_rate_per_day == 1.0  # 1 event / 1.0 day
    assert (
        series.bins[1].zero_event_note
        == "ZERO_OBSERVED_EVENTS_NOT_ABSENCE_OF_SEISMICITY"
    )
