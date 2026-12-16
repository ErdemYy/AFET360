"""MET-9: Historical Meteorological Forecast Verification, Ensemble Skill & Calibration Readiness Tests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import math
from typing import Any

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.exc import OperationalError

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.operational.routes import operational_connection
from afet360_api.meteorology.verification_engine import (
    MET9_VERIFICATION_CONCEPT_REGISTRY,
    ForecastStationPair,
    Met9TransferBudgetTracker,
    compute_baseline_skill,
    compute_brier_and_bss,
    compute_categorical_metrics,
    compute_deterministic_metrics,
    compute_ensemble_crps,
    compute_fractions_skill_score,
    compute_init_day_block_bootstrap_ci,
    compute_rank_histogram,
    compute_reliability_diagram,
    compute_spread_skill,
    crps_single_case,
    evaluate_calibration_readiness,
    validate_chronological_splits,
    validate_pair_scientific_comparability,
)


class _EmptyResult:
    def scalar_one(self) -> int:
        return 0

    def mappings(self) -> _EmptyResult:
        return self

    def __iter__(self) -> Any:
        return iter([])

    def first(self) -> None:
        return None


class _EmptyDbConn:
    async def execute(self, *_args: Any, **_kwargs: Any) -> _EmptyResult:
        return _EmptyResult()


class _BrokenDbConn:
    async def execute(self, *_args: Any, **_kwargs: Any) -> Any:
        raise OperationalError("SELECT 1", {}, Exception("simulated DB down"))


def test_met9_taxonomy_budget_collocation_and_deterministic_metrics() -> None:
    assert len(MET9_VERIFICATION_CONCEPT_REGISTRY) == 17

    # Budget tracker: 50 MiB smoke gate enforced before gate pass, 2 GiB cap after
    b = Met9TransferBudgetTracker()
    assert b.separate_from_met3_era5_ledger is True
    with pytest.raises(ValueError, match="smoke gate"):
        b.record_transfer(51 * 1024 * 1024, "gfs")
    b = b.record_transfer(10 * 1024 * 1024, "gfs")
    b = b.model_copy(update={"smoke_gate_passed": True})
    with pytest.raises(ValueError, match="2 GiB"):
        b.record_transfer(2 * 1024 * 1024 * 1024, "gefs")

    # Pair comparability guards: 6h vs 24h precip mismatch & gust vs sustained mismatch
    init_t = datetime(2024, 1, 15, 0, 0, tzinfo=timezone.utc)
    valid_t = init_t + timedelta(hours=24)
    bad_precip = ForecastStationPair(
        match_id="m_bad_precip",
        station_id="17050099999",
        observation_source_id="noaa_isd",
        source_revision="v1",
        forecast_run_id="gfs_20240115_00z",
        model_id="noaa_gfs_0p25",
        model_version="v16",
        variable_id="precipitation_amount",
        unit="mm",
        forecast_lead_hours=24,
        initialization_time_utc=init_t,
        valid_time_utc=valid_t,
        observation_time_utc=valid_t,
        temporal_diff_seconds=0.0,
        spatial_sampling_method="NEAREST_GRID_CELL",
        native_grid_id="gfs_0p25",
        grid_lat=41.75,
        grid_lon=26.5,
        station_lat=41.667,
        station_lon=26.567,
        forecast_stat_type="ACCUMULATION",
        observation_stat_type="ACCUMULATION",
        accumulation_hours_forecast=6.0,
        accumulation_hours_observation=24.0,
        forecast_value=5.0,
        observation_value=12.0,
        source_asset_hash="abc123",
    )
    ok, reason = validate_pair_scientific_comparability(bad_precip)
    assert ok is False
    assert reason == "ACCUMULATION_INTERVAL_MISMATCH"

    # Deterministic metrics analytical parity
    pairs = []
    for idx, (f, o) in enumerate(
        [(10.0, 9.0), (12.0, 12.0), (14.0, 11.0), (8.0, 10.0)]
    ):
        pairs.append(
            ForecastStationPair(
                match_id=f"m_{idx}",
                station_id="17050099999",
                observation_source_id="noaa_isd",
                source_revision="v1",
                forecast_run_id="gfs_20240115_00z",
                model_id="noaa_gfs_0p25",
                model_version="v16",
                variable_id="temperature_2m",
                unit="degC",
                forecast_lead_hours=24,
                initialization_time_utc=init_t,
                valid_time_utc=valid_t,
                observation_time_utc=valid_t,
                temporal_diff_seconds=0.0,
                spatial_sampling_method="NEAREST_GRID_CELL",
                native_grid_id="gfs_0p25",
                grid_lat=41.75,
                grid_lon=26.5,
                station_lat=41.667,
                station_lon=26.567,
                forecast_value=f,
                observation_value=o,
                source_asset_hash="abc123",
            )
        )
    det = compute_deterministic_metrics(
        pairs,
        variable_id="temperature_2m",
        unit="degC",
        model_id="noaa_gfs_0p25",
        lead_hours=24,
        station_scope="single_station",
        evaluation_period="synthetic",
        verification_scope="SYNTHETIC_METHOD_VALIDATION",
    )
    # errors = [+1, 0, +3, -2] -> sum=2 -> bias=0.5; abs=[1,0,3,2] -> mae=1.5; sq=[1,0,9,4]=14 -> rmse=sqrt(3.5)
    assert det.eligible_sample_count == 4
    assert math.isclose(det.bias or 0.0, 0.5, rel_tol=1e-9)
    assert math.isclose(det.mae or 0.0, 1.5, rel_tol=1e-9)
    assert math.isclose(det.rmse or 0.0, math.sqrt(3.5), rel_tol=1e-9)
    assert det.strict_as_of_eligible is False

    # Empty sample -> NULL
    det_empty = compute_deterministic_metrics(
        [],
        variable_id="temperature_2m",
        unit="degC",
        model_id="noaa_gfs_0p25",
        lead_hours=24,
        station_scope="none",
        evaluation_period="empty",
    )
    assert (
        det_empty.bias is None
        and det_empty.rmse is None
        and det_empty.pearson_r is None
    )


def test_met9_baselines_categorical_crps_brier_rank_spread_fss_bootstrap_and_leakage() -> (
    None
):
    # Unfrozen climatology baseline must withhold skill score
    clim = compute_baseline_skill(
        baseline_type="STATION_CLIMATOLOGY",
        model_forecasts=[10.0, 12.0],
        baseline_forecasts=[11.0, 11.0],
        observations=[10.5, 11.5],
        baseline_frozen=False,
    )
    assert clim.baseline_eligible is False
    assert clim.mse_skill_score is None

    # Persistence leakage guard
    with pytest.raises(ValueError, match="leakage"):
        compute_baseline_skill(
            baseline_type="PERSISTENCE",
            model_forecasts=[10.0],
            baseline_forecasts=[10.0],
            observations=[10.0],
            baseline_cutoff_valid=False,
        )

    # Categorical verification + zero-denominator NULL guard
    cat = compute_categorical_metrics(
        [1.0, -1.0, 2.0, -2.0],
        [0.5, -0.5, -0.5, 1.0],
        variable_id="temperature_2m",
        unit="degC",
        threshold_value=0.0,
        operator="<",
    )
    assert (cat.hits, cat.misses, cat.false_alarms, cat.correct_negatives) == (
        1,
        1,
        1,
        1,
    )
    assert cat.pod == 0.5 and cat.far == 0.5 and math.isclose(cat.csi or 0.0, 1.0 / 3.0)
    assert cat.domain_negative_label_count == 0

    cat_no_events = compute_categorical_metrics(
        [5.0, 6.0],
        [7.0, 8.0],
        variable_id="temperature_2m",
        unit="degC",
        threshold_value=0.0,
        operator="<",
    )
    assert (
        cat_no_events.pod is None
        and cat_no_events.far is None
        and cat_no_events.csi is None
    )

    # Exact CRPS analytical parity: members=[0, 2], obs=1
    # term1 = (|0-1| + |2-1|)/2 = 1.0; pair_sum = |0-2| + |2-0| = 4.0
    # emp_crps = 1.0 - 4/(2*4) = 0.5; fair_crps = 1.0 - 4/(2*2*1) = 0.0
    emp, fair = crps_single_case([0.0, 2.0], 1.0)
    assert math.isclose(emp, 0.5, abs_tol=1e-12)
    assert fair is not None and math.isclose(fair, 0.0, abs_tol=1e-12)

    crps_res = compute_ensemble_crps(
        [[0.0, 2.0], [1.0, 3.0]],
        [1.0, 2.0],
        variable_id="temperature_2m",
        unit="degC",
        expected_member_count=2,
    )
    assert crps_res.roster_scope == "FULL_ROSTER"
    assert math.isclose(crps_res.mean_empirical_crps or 0.0, 0.5, abs_tol=1e-12)

    # Brier & BSS
    br = compute_brier_and_bss(
        [0.8, 0.2],
        [1, 0],
        variable_id="temperature_2m",
        threshold_value=0.0,
        operator="<",
        member_denominator=31,
        reference_probability=0.5,
        reference_source_note="Synthetic independent reference.",
    )
    assert math.isclose(br.brier_score or 0.0, 0.04, abs_tol=1e-12)
    assert math.isclose(br.reference_brier_score or 0.0, 0.25, abs_tol=1e-12)
    assert math.isclose(br.brier_skill_score or 0.0, 0.84, abs_tol=1e-12)
    assert br.calibration_status == "NOT_CALIBRATED"

    # Reliability diagram
    rel = compute_reliability_diagram([0.1, 0.9], [0, 1], num_bins=5)
    assert rel.decomposition_method == "BINNED_APPROXIMATION"
    assert rel.calibration_claim_allowed is False

    # Rank histogram with tie splitting
    rh = compute_rank_histogram([[1.0, 2.0, 3.0], [1.0, 2.0, 3.0]], [0.5, 2.0])
    assert rh.num_rank_bins == 4
    assert math.isclose(sum(rh.bin_counts), 2.0, abs_tol=1e-12)

    # Spread-skill
    ss = compute_spread_skill([[0.0, 2.0], [2.0, 4.0]], [1.0, 3.0])
    assert ss.rmse_of_ensemble_mean is not None and math.isclose(
        ss.rmse_of_ensemble_mean, 0.0, abs_tol=1e-12
    )
    assert ss.rms_ensemble_spread is not None and ss.rms_ensemble_spread > 0.0

    # FSS: point data -> NOT_AVAILABLE; identical synthetic grids -> FSS = 1.0
    fss_pt = compute_fractions_skill_score(None, None, threshold_value=10.0)
    assert fss_pt.status == "NOT_AVAILABLE_INSUFFICIENT_SPATIAL_REFERENCE"
    grid = [[0.0, 12.0, 0.0], [15.0, 20.0, 0.0], [0.0, 0.0, 0.0]]
    fss_syn = compute_fractions_skill_score(
        grid, grid, threshold_value=10.0, neighborhood_size_cells=3
    )
    assert fss_syn.status == "COMPUTED" and math.isclose(
        fss_syn.fss or 0.0, 1.0, abs_tol=1e-12
    )

    # Block bootstrap deterministic reproducibility
    clusters = {
        "20240115": [(1.0, 0.0), (2.0, 1.0)],
        "20240415": [(5.0, 5.0), (6.0, 4.0)],
        "20240715": [(20.0, 21.0), (22.0, 20.0)],
    }
    b1 = compute_init_day_block_bootstrap_ci(
        clusters,
        lambda ps: sum(abs(f - o) for f, o in ps) / len(ps),
        metric_name="mae",
        resamples=100,
        seed=7,
    )
    b2 = compute_init_day_block_bootstrap_ci(
        clusters,
        lambda ps: sum(abs(f - o) for f, o in ps) / len(ps),
        metric_name="mae",
        resamples=100,
        seed=7,
    )
    assert b1.ci_lower_95 == b2.ci_lower_95 and b1.ci_upper_95 == b2.ci_upper_95

    # Chronological split leakage guard
    t0 = datetime(2023, 1, 1, tzinfo=timezone.utc)
    leak = validate_chronological_splits(
        [t0, t0 + timedelta(days=10)],
        [t0 + timedelta(days=11)],  # only 24h embargo < 72h
        [t0 + timedelta(days=20)],
    )
    assert leak.leakage_detected is True
    clean = validate_chronological_splits(
        [t0, t0 + timedelta(days=10)],
        [t0 + timedelta(days=20)],
        [t0 + timedelta(days=30)],
    )
    assert clean.is_valid is True and clean.leakage_detected is False

    # Calibration readiness honesty
    cal = evaluate_calibration_readiness(
        matched_deterministic_days=16,
        matched_full_ensemble_days=8,
        strict_as_of_verified_days=0,
    )
    assert cal.model_status == "MODEL_NOT_TRAINED"
    assert cal.readiness_status == "NOT_MODEL_READY"
    assert cal.calibration_status == "NOT_CALIBRATED"
    assert cal.negative_label_count == 0


def test_met9_17_readonly_api_endpoints_empty_db_and_503_honesty() -> None:
    app = create_app(
        Settings(
            database_url="postgresql+psycopg://afet360_app:test_only@127.0.0.1:5432/afet360"
        )
    )

    async def _empty_dep() -> Any:
        yield _EmptyDbConn()

    app.dependency_overrides[operational_connection] = _empty_dep
    client = TestClient(app, base_url="http://127.0.0.1")

    list_paths = [
        "/api/v1/meteorology/verification/overview",
        "/api/v1/meteorology/verification/studies",
        "/api/v1/meteorology/verification/pairs",
        "/api/v1/meteorology/verification/deterministic",
        "/api/v1/meteorology/verification/categorical",
        "/api/v1/meteorology/verification/ensemble",
        "/api/v1/meteorology/verification/crps",
        "/api/v1/meteorology/verification/brier",
        "/api/v1/meteorology/verification/reliability",
        "/api/v1/meteorology/verification/rank-histogram",
        "/api/v1/meteorology/verification/spread-skill",
        "/api/v1/meteorology/verification/baselines",
        "/api/v1/meteorology/verification/calibration-readiness",
        "/api/v1/meteorology/verification/coverage",
        "/api/v1/meteorology/verification/quality",
        "/api/v1/meteorology/verification/limitations",
    ]
    for path in list_paths:
        resp = client.get(path)
        assert resp.status_code == 200, f"{path} failed: {resp.text}"
        body = resp.json()
        assert body["database_status"] == "CONNECTED_EMPTY"

    # Detail endpoint 404 when study absent
    r404 = client.get("/api/v1/meteorology/verification/studies/nonexistent_study")
    assert r404.status_code == 404

    # Overview scientific boundary flags
    ov = client.get("/api/v1/meteorology/verification/overview").json()
    assert ov["model_status"] == "MODEL_NOT_TRAINED"
    assert ov["readiness_status"] == "NOT_MODEL_READY"
    assert ov["calibration_status"] == "NOT_CALIBRATED"
    assert ov["baseline_frozen"] is False
    assert ov["forecast_active"] is False
    assert ov["official_warning"] is False
    assert ov["negative_label_count"] == 0

    # Broken DB -> 503 honesty
    async def _broken_dep() -> Any:
        yield _BrokenDbConn()

    app.dependency_overrides[operational_connection] = _broken_dep
    r503 = client.get("/api/v1/meteorology/verification/overview")
    assert r503.status_code == 503
