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
    EnsembleCaseMetadata,
    ForecastStationPair,
    Met9TransferBudgetTracker,
    PersistenceReferenceRecord,
    classify_height_comparability,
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
    validate_pair_batch_integrity,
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

    # Deterministic metrics analytical parity (4 distinct initialization days)
    pairs = []
    for idx, (f, o) in enumerate(
        [(10.0, 9.0), (12.0, 12.0), (14.0, 11.0), (8.0, 10.0)]
    ):
        day_init = init_t + timedelta(days=idx)
        day_valid = day_init + timedelta(hours=24)
        pairs.append(
            ForecastStationPair(
                match_id=f"m_{idx}",
                station_id="17050099999",
                observation_source_id="noaa_isd",
                source_revision="v1",
                forecast_run_id=f"gfs_{day_init.strftime('%Y%m%d')}_00z",
                model_id="noaa_gfs_0p25",
                model_version="v16",
                variable_id="temperature_2m",
                unit="degC",
                forecast_lead_hours=24,
                initialization_time_utc=day_init,
                valid_time_utc=day_valid,
                observation_time_utc=day_valid,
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
        member_id_sets=[["c00", "p01"], ["c00", "p01"]],
        expected_member_ids=["c00", "p01"],
    )
    assert crps_res.roster_scope == "FULL_ROSTER"
    assert crps_res.roster_identity_verified is True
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


def _make_valid_pair(**overrides: Any) -> ForecastStationPair:
    init_t = datetime(2024, 1, 15, 0, 0, tzinfo=timezone.utc)
    valid_t = init_t + timedelta(hours=24)
    base: dict[str, Any] = {
        "match_id": "m_valid_1",
        "station_id": "17050099999",
        "observation_source_id": "noaa_isd",
        "source_revision": "isd_v2024",
        "forecast_run_id": "gfs_20240115_00z",
        "model_id": "noaa_gfs_0p25",
        "model_version": "v16",
        "variable_id": "temperature_2m",
        "unit": "degC",
        "forecast_lead_hours": 24,
        "initialization_time_utc": init_t,
        "valid_time_utc": valid_t,
        "observation_time_utc": valid_t,
        "temporal_diff_seconds": 0.0,
        "spatial_sampling_method": "NEAREST_GRID_CELL",
        "native_grid_id": "gfs_0p25",
        "grid_lat": 41.75,
        "grid_lon": 26.5,
        "station_lat": 41.667,
        "station_lon": 26.567,
        "forecast_height_m": 2.0,
        "observation_height_m": 2.0,
        "forecast_value": 10.0,
        "observation_value": 9.5,
        "source_asset_hash": "sha256_abc123",
    }
    base.update(overrides)
    return ForecastStationPair(**base)


def test_met9r_pair_scientific_comparability_hardening() -> None:
    # 1. Valid pair with non-UTC tzinfo normalized to UTC
    tz_plus3 = timezone(timedelta(hours=3))
    init_tr = datetime(2024, 1, 15, 3, 0, tzinfo=tz_plus3)
    valid_tr = datetime(2024, 1, 16, 3, 0, tzinfo=tz_plus3)
    obs_tr = valid_tr + timedelta(minutes=15)
    p_ok = _make_valid_pair(
        initialization_time_utc=init_tr,
        valid_time_utc=valid_tr,
        observation_time_utc=obs_tr,
        temporal_diff_seconds=900.0,
    )
    assert validate_pair_scientific_comparability(p_ok) == (True, None)

    # 2. Naive timestamp rejected
    p_naive = _make_valid_pair(
        initialization_time_utc=datetime(2024, 1, 15, 0, 0),
    )
    assert validate_pair_scientific_comparability(p_naive) == (False, "NAIVE_TIMESTAMP")

    # 3. Negative forecast lead rejected
    p_neg = _make_valid_pair(
        forecast_lead_hours=-6,
        valid_time_utc=datetime(2024, 1, 14, 18, 0, tzinfo=timezone.utc),
        observation_time_utc=datetime(2024, 1, 14, 18, 0, tzinfo=timezone.utc),
    )
    assert validate_pair_scientific_comparability(p_neg) == (
        False,
        "NEGATIVE_FORECAST_LEAD",
    )

    # 4. Inconsistent temporal_diff_seconds vs actual obs-valid diff
    p_bad_diff = _make_valid_pair(
        observation_time_utc=datetime(2024, 1, 16, 0, 20, tzinfo=timezone.utc),
        temporal_diff_seconds=0.0,  # claims 0s but actual is 1200s
    )
    assert validate_pair_scientific_comparability(p_bad_diff) == (
        False,
        "TEMPORAL_DIFF_INCONSISTENT",
    )

    # 5. Exceeding +/- 30 min tolerance rejected even if match_eligible=True
    p_late = _make_valid_pair(
        observation_time_utc=datetime(2024, 1, 16, 0, 45, tzinfo=timezone.utc),
        temporal_diff_seconds=2700.0,
        match_eligible=True,
    )
    assert validate_pair_scientific_comparability(p_late) == (
        False,
        "TEMPORAL_TOLERANCE_EXCEEDED",
    )

    # 6. Variable, unit, height mismatch & unknown height separation
    p_var = _make_valid_pair(observation_variable_id="dewpoint_2m")
    assert validate_pair_scientific_comparability(p_var) == (False, "VARIABLE_MISMATCH")

    p_unit = _make_valid_pair(observation_unit="K")
    assert validate_pair_scientific_comparability(p_unit) == (False, "UNIT_MISMATCH")

    p_height_mismatch = _make_valid_pair(
        forecast_height_m=10.0, observation_height_m=2.0
    )
    assert classify_height_comparability(p_height_mismatch) == "MISMATCHED"
    assert validate_pair_scientific_comparability(p_height_mismatch) == (
        False,
        "MEASUREMENT_HEIGHT_MISMATCH",
    )

    p_height_unknown = _make_valid_pair(
        forecast_height_m=None, observation_height_m=None, measurement_height_m=None
    )
    assert classify_height_comparability(p_height_unknown) == "UNKNOWN_BOTH_HEIGHTS"
    assert validate_pair_scientific_comparability(
        p_height_unknown, require_known_height=True
    ) == (False, "UNKNOWN_MEASUREMENT_HEIGHT")

    # 7. Coordinates out of range & missing revision rejected
    p_bad_lat = _make_valid_pair(station_lat=95.0)
    assert validate_pair_scientific_comparability(p_bad_lat) == (
        False,
        "INVALID_LATITUDE",
    )
    p_bad_lon = _make_valid_pair(grid_lon=200.0)
    assert validate_pair_scientific_comparability(p_bad_lon) == (
        False,
        "INVALID_LONGITUDE",
    )
    p_no_rev = _make_valid_pair(source_revision="   ")
    assert validate_pair_scientific_comparability(p_no_rev) == (
        False,
        "MISSING_PROVENANCE_OR_IDENTITY",
    )

    # 8. Duplicate match_id and duplicate composite station-forecast key rejected
    p1 = _make_valid_pair(match_id="m1")
    p2_dup_id = _make_valid_pair(match_id="m1")
    p3_dup_key = _make_valid_pair(match_id="m2")
    eligible, rejected = validate_pair_batch_integrity([p1, p2_dup_id, p3_dup_key])
    assert len(eligible) == 1
    assert [r[1] for r in rejected] == [
        "DUPLICATE_MATCH_ID",
        "DUPLICATE_STATION_FORECAST_KEY",
    ]


def test_met9r_persistence_leakage_and_strict_as_of_separation() -> None:
    # Default call without PersistenceReferenceRecord MUST NOT claim leakage-free skill
    unverified = compute_baseline_skill(
        baseline_type="PERSISTENCE",
        model_forecasts=[10.0, 12.0],
        baseline_forecasts=[9.0, 11.0],
        observations=[10.5, 11.5],
    )
    assert unverified.baseline_eligible is False
    assert unverified.cutoff_accounting_verified is False
    assert unverified.strict_as_of_eligible is False
    assert unverified.mse_skill_score is None

    init_t = datetime(2024, 1, 15, 0, 0, tzinfo=timezone.utc)
    # Post-initialization observation is leakage!
    bad_ref = PersistenceReferenceRecord(
        source_record_id="isd_17050_20240115_06z",
        baseline_observation_time_utc=init_t + timedelta(hours=6),
        forecast_initialization_time_utc=init_t,
        decision_cutoff_time_utc=init_t,
    )
    with pytest.raises(ValueError, match="leakage"):
        compute_baseline_skill(
            baseline_type="PERSISTENCE",
            model_forecasts=[10.0],
            baseline_forecasts=[9.0],
            observations=[10.5],
            persistence_references=[bad_ref],
        )

    # Valid archive persistence (obs <= init) WITHOUT strict-as-of availability proof
    archive_ref = PersistenceReferenceRecord(
        source_record_id="isd_17050_20240115_00z",
        baseline_observation_time_utc=init_t,
        forecast_initialization_time_utc=init_t,
        decision_cutoff_time_utc=init_t,
        availability_time_utc=None,
        strict_as_of_availability_proven=False,
    )
    res_archive = compute_baseline_skill(
        baseline_type="PERSISTENCE",
        model_forecasts=[10.0],
        baseline_forecasts=[8.0],
        observations=[10.5],
        persistence_references=[archive_ref],
    )
    assert res_archive.baseline_eligible is True
    assert res_archive.cutoff_accounting_verified is True
    assert res_archive.strict_as_of_eligible is False


def test_met9r_ensemble_integrity_roster_and_metadata() -> None:
    # 1. Equal member count WITHOUT roster IDs cannot claim FULL_ROSTER
    unverified = compute_ensemble_crps(
        [[1.0, 2.0], [2.0, 3.0]],
        [1.5, 2.5],
        variable_id="temperature_2m",
        unit="degC",
        expected_member_count=2,
    )
    assert unverified.roster_scope == "UNVERIFIED_EQUAL_SIZE"
    assert unverified.roster_identity_verified is False

    # 2. Variable-size case exceeding expected_member_count must fail
    with pytest.raises(ValueError, match="exceeds expected_member_count"):
        compute_ensemble_crps(
            [[1.0, 2.0], [1.0, 2.0, 3.0, 4.0]],
            [1.5, 2.5],
            variable_id="temperature_2m",
            unit="degC",
            expected_member_count=3,
        )

    # 3. Duplicate member IDs rejected
    with pytest.raises(ValueError, match="Duplicate ensemble member ID"):
        compute_ensemble_crps(
            [[1.0, 2.0]],
            [1.5],
            variable_id="temperature_2m",
            unit="degC",
            expected_member_count=2,
            member_id_sets=[["p01", "p01"]],
        )

    # 4. Equal count but differing roster composition downgraded to EXPLORATORY_VARIABLE_SIZE
    shifting = compute_ensemble_crps(
        [[1.0, 2.0], [2.0, 3.0]],
        [1.5, 2.5],
        variable_id="temperature_2m",
        unit="degC",
        expected_member_count=3,
        member_id_sets=[["c00", "p01"], ["c00", "p02"]],
        expected_member_ids=["c00", "p01", "p02"],
    )
    assert shifting.roster_scope == "EXPLORATORY_VARIABLE_SIZE"
    assert shifting.roster_identity_verified is False

    # 5. Preselected consistent subset verified
    subset = compute_ensemble_crps(
        [[1.0, 2.0], [2.0, 3.0]],
        [1.5, 2.5],
        variable_id="temperature_2m",
        unit="degC",
        expected_member_count=3,
        member_id_sets=[["c00", "p01"], ["c00", "p01"]],
        expected_member_ids=["c00", "p01", "p02"],
        preselected_subset_member_ids=["c00", "p01"],
    )
    assert subset.roster_scope == "CONSISTENT_SUBSET"
    assert subset.roster_identity_verified is True

    # 6. Mixed model/lead/grid/revision metadata rejected
    meta1 = EnsembleCaseMetadata(
        case_id="c1",
        model_id="noaa_gefs_0p50",
        forecast_lead_hours=24,
        native_grid_id="gefs_0p50",
        source_revision="v12",
        member_ids=("c00", "p01"),
    )
    meta2 = EnsembleCaseMetadata(
        case_id="c2",
        model_id="noaa_gefs_0p50",
        forecast_lead_hours=48,  # mismatched lead!
        native_grid_id="gefs_0p50",
        source_revision="v12",
        member_ids=("c00", "p01"),
    )
    with pytest.raises(ValueError, match="Heterogeneous ensemble case metadata"):
        compute_ensemble_crps(
            [[1.0, 2.0], [2.0, 3.0]],
            [1.5, 2.5],
            variable_id="temperature_2m",
            unit="degC",
            expected_member_count=2,
            case_metadata=[meta1, meta2],
        )

    # 7. Non-finite values rejected in rank histogram, spread-skill, reliability
    with pytest.raises(ValueError, match="finite"):
        compute_rank_histogram([[1.0, math.nan]], [1.0])
    with pytest.raises(ValueError, match="finite"):
        compute_spread_skill([[1.0, math.inf]], [1.0])
    with pytest.raises(ValueError, match="out of"):
        compute_reliability_diagram([math.nan, 0.5], [0, 1])


def test_met9r_chronological_split_and_bootstrap_hardening() -> None:
    # 1. Naive timestamp rejected
    with pytest.raises(ValueError, match="Naive timestamp"):
        validate_chronological_splits(
            [datetime(2023, 1, 1)],
            [datetime(2023, 2, 1, tzinfo=timezone.utc)],
            [datetime(2023, 3, 1, tzinfo=timezone.utc)],
        )

    # 2. Negative/nonfinite embargo rejected
    t0 = datetime(2023, 1, 1, tzinfo=timezone.utc)
    with pytest.raises(ValueError, match="min_embargo_hours"):
        validate_chronological_splits(
            [t0],
            [t0 + timedelta(days=10)],
            [t0 + timedelta(days=20)],
            min_embargo_hours=-1.0,
        )
    with pytest.raises(ValueError, match="min_embargo_hours"):
        validate_chronological_splits(
            [t0],
            [t0 + timedelta(days=10)],
            [t0 + timedelta(days=20)],
            min_embargo_hours=math.nan,
        )

    # 3. Duplicate timestamps rejected
    dup = validate_chronological_splits(
        [t0, t0],
        [t0 + timedelta(days=10)],
        [t0 + timedelta(days=20)],
    )
    assert dup.is_valid is False and dup.leakage_detected is True

    # 4. Target valid-time overlap rejected
    overlap = validate_chronological_splits(
        [t0],
        [t0 + timedelta(days=5)],
        [t0 + timedelta(days=15)],
        min_embargo_hours=24.0,
        train_valid_times=[t0 + timedelta(days=6)],  # valid after val init!
    )
    assert overlap.is_valid is False and overlap.leakage_detected is True

    # 5. Bootstrap resamples validation, nonfinite metric rejection, small cluster flag
    with pytest.raises(ValueError, match="resamples"):
        compute_init_day_block_bootstrap_ci(
            {"20240101": [(1.0, 1.0)], "20240102": [(2.0, 2.0)]},
            lambda ps: 0.0,
            metric_name="mae",
            resamples=0,
        )
    with pytest.raises(ValueError, match="Non-finite"):
        compute_init_day_block_bootstrap_ci(
            {"20240101": [(1.0, 1.0)], "20240102": [(2.0, 2.0)]},
            lambda ps: math.nan,
            metric_name="mae",
            resamples=10,
        )
    small_ci = compute_init_day_block_bootstrap_ci(
        {"20240101": [(1.0, 0.0)], "20240102": [(2.0, 1.0)], "20240103": [(3.0, 2.0)]},
        lambda ps: sum(abs(f - o) for f, o in ps) / len(ps),
        metric_name="mae",
        resamples=50,
    )
    assert small_ci.ci_reliability_status == "LOW_CLUSTER_COUNT_EXPLORATORY"
