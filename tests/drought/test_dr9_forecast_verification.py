"""DROUGHT-9 Comprehensive Seasonal Forecast Verification, Calibration & API Test Suite."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
import numpy as np
import pytest
from sqlalchemy.exc import OperationalError

from afet360_api.drought.forecast_verification import (
    DROUGHT9_SCHEMA_REVISION,
    IMMUTABLE_DR9_STATUS,
    READINESS_CONTRACTS_DR9,
    build_rolling_spi_forecast_inputs,
    classify_forecast_acquisition_status,
    classify_onset_recovery_transition,
    compute_categorical_drought_metrics,
    compute_deterministic_metrics,
    compute_dr9_method_fingerprint,
    compute_held_out_model_climatology,
    compute_init_year_bootstrap_ci,
    compute_probabilistic_metrics,
    convert_seasonal_precip_rate_to_monthly_mm,
    evaluate_forecast_leakage_envelope,
    map_lead_month_to_valid_ym,
    validate_chronological_split_and_embargo,
    validate_ensemble_roster,
    verify_onset_recovery_transition,
)
from afet360_api.drought.routes import router as drought_router
from afet360_api.operational.routes import operational_connection


def test_lead_month_mapping_units_and_ensemble_roster_qa() -> None:
    lm = map_lead_month_to_valid_ym(2024, 1, 2)
    assert lm["valid_ym"] == "2024-02"
    assert lm["calendar_days"] == 29 and lm["is_leap_year"] is True

    # 1e-6 m/s (= 1e-3 mm/s) over 30-day month = 2592.0 mm/month
    mm = convert_seasonal_precip_rate_to_monthly_mm(
        1e-6, valid_year=2024, valid_month=4
    )
    assert float(mm) == pytest.approx(2592.0, abs=1e-4)

    # Duplicate members rejected; n=1 std -> None; calibrated_probability -> None
    with pytest.raises(ValueError, match="Duplicate"):
        validate_ensemble_roster(
            [0, 0], np.array([-1.0, -1.2]), expected_member_count=25
        )
    n1 = validate_ensemble_roster([0], np.array([-1.2]), expected_member_count=25)
    assert n1["ensemble_std"] is None
    assert n1["roster_scope"] == "PARTIAL_OR_INCOMPLETE_ROSTER"
    assert n1["calibrated_probability"] is None


def test_rolling_spi_leakage_heldout_climatology_and_chronological_split() -> None:
    # Future observation after observed_data_cutoff MUST raise ValueError!
    with pytest.raises(ValueError, match="Future observation leakage"):
        build_rolling_spi_forecast_inputs(
            {"2024-04": 40.0, "2024-05": 35.0},
            {"2024-06": 20.0},
            observed_data_cutoff_ym="2024-04",
            window_months=3,
            target_ym="2024-06",
            fitted_baseline_id="ERA5L_V2",
        )
    ok_in = build_rolling_spi_forecast_inputs(
        {"2024-04": 40.0},
        {"2024-05": 30.0, "2024-06": 20.0},
        observed_data_cutoff_ym="2024-04",
        window_months=3,
        target_ym="2024-06",
        fitted_baseline_id="ERA5L_V2",
    )
    assert ok_in["observation_month_count"] == 1
    assert ok_in["forecast_month_count"] == 2
    assert ok_in["rolling_total_mm"] == pytest.approx(90.0)

    # Held-out year excluded from climatology fit
    yrs = np.arange(1993, 2017, dtype=np.int32)
    vals = np.full(yrs.size, 50.0)
    vals[0] = 9999.0  # 1993 extreme outlier
    clim = compute_held_out_model_climatology(
        yrs,
        vals,
        held_out_year=1993,
        system_version="51",
        init_month=5,
        lead_month=1,
        variable_id="tp",
    )
    assert clim["mean"] == pytest.approx(50.0)
    assert clim["held_out_excluded"] is True

    # Embargo violation rejected
    with pytest.raises(ValueError, match="embargo"):
        validate_chronological_split_and_embargo(
            list(range(1991, 2015)),
            list(range(2015, 2020)),
            list(range(2021, 2026)),
            embargo_years=1,
        )


def test_deterministic_categorical_probabilistic_and_immutable_contracts() -> None:
    obs = np.array([-1.5, -1.2, -0.5, 0.2, 0.8, -1.8, 0.1, -0.9, 1.1, -1.1])
    fc = obs + 0.1
    det = compute_deterministic_metrics(fc, obs, baseline_forecast=np.zeros_like(obs))
    assert det["mae"] == pytest.approx(0.1, abs=1e-4)
    assert det["msess"] is not None and det["msess"] > 0.9

    # Zero positive events -> POD & recall must be None!
    zero_pos = compute_categorical_drought_metrics(
        np.array([0.2, 0.5]), np.array([0.1, 0.4]), threshold=-1.0
    )
    assert zero_pos["pod"] is None and zero_pos["recall"] is None

    rng = np.random.default_rng(11)
    ens = obs[:, None] + rng.normal(0.0, 0.3, size=(obs.size, 10))
    prob = compute_probabilistic_metrics(
        ens, obs, threshold=-1.0, train_climatology_event_prob=0.2
    )
    assert prob["empirical_crps"] > 0.0
    assert prob["fair_crps"] <= prob["empirical_crps"]
    assert prob["calibrated_probability"] is None
    assert sum(prob["rank_histogram"]) == obs.size

    boot = compute_init_year_bootstrap_ci(np.arange(2016, 2026), fc, obs)
    assert boot["unique_init_years"] == 10
    assert classify_onset_recovery_transition(-1.3, -1.5)["left_censored"] is True
    assert (
        READINESS_CONTRACTS_DR9["SPEI_FORECAST"]["status"]
        == "SPEI_FORECAST_INSUFFICIENT_INPUTS"
    )
    assert IMMUTABLE_DR9_STATUS["calibration_status"] == "NOT_CALIBRATED"
    assert IMMUTABLE_DR9_STATUS["forecast_active"] is False
    assert len(compute_dr9_method_fingerprint()["method_artifact_sha256"]) == 64


def test_drought9_24_endpoints_190_total_openapi_and_migration() -> None:
    class _EmptyRes:
        def scalar(self) -> int:
            return 0

        def scalar_one(self) -> int:
            return 0

        def mappings(self) -> "_EmptyRes":
            return self

        def all(self) -> list[dict[str, object]]:
            return []

    class _EmptyConn:
        async def execute(self, *_a: object, **_k: object) -> _EmptyRes:
            return _EmptyRes()

    class _FailConn:
        async def execute(self, *_a: object, **_k: object) -> None:
            raise OperationalError("SELECT 1", {}, Exception("db down"))

    async def _empty_dep():
        yield _EmptyConn()

    app = FastAPI()
    app.include_router(drought_router)
    app.dependency_overrides[operational_connection] = _empty_dep
    client = TestClient(app)

    dr9_paths = [
        "/api/v1/drought/forecasts/sources",
        "/api/v1/drought/forecasts/systems",
        "/api/v1/drought/forecasts/runs",
        "/api/v1/drought/forecasts/runs/run_demo",
        "/api/v1/drought/forecasts/ensemble",
        "/api/v1/drought/forecasts/coverage",
        "/api/v1/drought/forecasts/grid",
        "/api/v1/drought/forecasts/climatologies",
        "/api/v1/drought/forecasts/indicators",
        "/api/v1/drought/forecasts/spi",
        "/api/v1/drought/forecasts/spei-readiness",
        "/api/v1/drought/forecasts/onset-recovery",
        "/api/v1/drought/forecasts/verification/pairs",
        "/api/v1/drought/forecasts/verification/deterministic",
        "/api/v1/drought/forecasts/verification/categorical",
        "/api/v1/drought/forecasts/verification/probabilistic",
        "/api/v1/drought/forecasts/verification/baselines",
        "/api/v1/drought/forecasts/verification/reliability",
        "/api/v1/drought/forecasts/verification/spread-skill",
        "/api/v1/drought/forecasts/calibration-readiness",
        "/api/v1/drought/forecasts/strict-as-of",
        "/api/v1/drought/forecasts/data-quality",
        "/api/v1/drought/forecasts/map/layers",
        "/api/v1/drought/forecasts/prospective-capture",
    ]
    assert len(dr9_paths) == 24
    for path in dr9_paths:
        resp = client.get(path)
        assert resp.status_code == 200, f"{path}: {resp.text}"
        assert resp.json()["database_status"] == "CONNECTED_EMPTY"

    # Verify exact OpenAPI GET route count (166 prior + 24 DROUGHT-9 = 190)
    schema = app.openapi()
    drought_get_paths = [
        p
        for p, ops in schema["paths"].items()
        if p.startswith("/api/v1/drought") and "get" in ops
    ]
    assert len(drought_get_paths) == 190

    async def _fail_dep():
        yield _FailConn()

    app.dependency_overrides[operational_connection] = _fail_dep
    assert client.get("/api/v1/drought/forecasts/sources").status_code == 503

    repo_root = Path(__file__).resolve().parents[2]
    mig_py = (
        repo_root
        / "infrastructure"
        / "alembic"
        / "versions"
        / "dr_0010_forecast_verification.py"
    )
    assert mig_py.exists() and mig_py.with_suffix(".sql").exists()
    txt = mig_py.read_text(encoding="utf-8")
    assert f'revision = "{DROUGHT9_SCHEMA_REVISION}"' in txt
    assert 'down_revision = "dr_0009_historical_impacts"' in txt
    assert len(DROUGHT9_SCHEMA_REVISION) <= 32


def test_dr9r_acquisition_status_roster_overflow_crpss_and_transition_verif() -> None:
    # No provider_request_id -> MUST be REQUEST_NOT_SUBMITTED, NEVER PROVIDER_QUEUED
    acq = classify_forecast_acquisition_status(
        portal_reachable=True, provider_request_id=None
    )
    assert acq["portal_status"] == "PORTAL_REACHABLE"
    assert acq["request_status"] == "REQUEST_NOT_SUBMITTED"
    assert acq["data_acquisition_status"] == "NOT_ACQUIRED"

    # Leakage envelope distinguishes fixed vs fold-specific index
    env = evaluate_forecast_leakage_envelope(
        experiment_scope="FOLD_SPECIFIC_TRAINING_ONLY_INDEX_VERIFICATION",
        feature_fit_period="1991-2014",
        target_definition="FOLD_SPI",
        index_reference_period="1991-2014",
        training_period="1991-2014",
        validation_period="2016-2019",
        evaluation_period="2021-2025",
        observation_availability_cutoff="2025-11",
    )
    assert (
        env["leakage_qa_status"]
        == "TRAINING_FOLD_ONLY_INDEX_AND_PARAMETERS_LEAKAGE_GUARDED"
    )

    # Overflow member count and unexpected member IDs rejected
    with pytest.raises(ValueError, match="exceeds"):
        validate_ensemble_roster(
            [0, 1, 2], np.array([-1.0, -1.1, -1.2]), expected_member_count=2
        )
    with pytest.raises(ValueError, match="Unexpected"):
        validate_ensemble_roster(
            [0, 99],
            np.array([-1.0, -1.1]),
            expected_member_count=2,
            expected_member_ids={0, 1},
        )
    full = validate_ensemble_roster(
        [0, 1],
        np.array([-1.0, -1.2]),
        expected_member_count=2,
        expected_member_ids={0, 1},
    )
    assert full["roster_scope"] == "FULL_ROSTER"

    # Calendar-month Brier ref + CRPSS + invalid probability guard
    obs = np.array([-1.5, -0.2, 0.5, -1.2, 0.3])
    ens = obs[:, None] + np.array([-0.2, 0.0, 0.2])[None, :]
    prob = compute_probabilistic_metrics(
        ens,
        obs,
        threshold=-1.0,
        train_climatology_event_prob=np.array([0.2, 0.1, 0.1, 0.3, 0.15]),
        reference_crps=0.5,
    )
    assert prob["crp_skill_score"] is not None
    assert prob["rank_histogram_tie_aware"] is True

    # Non-leaking transition verification separates forecast candidate vs observed transition
    tv = verify_onset_recovery_transition(
        initial_spi=-1.2, forecast_spi=-0.5, observed_target_spi=-1.4, threshold=-1.0
    )
    assert tv["forecast_candidate"]["transition_class"] == "RECOVERY_CANDIDATE"
    assert tv["observed_transition"]["transition_class"] == "PERSISTENCE_CANDIDATE"
    assert tv["exact_class_match"] is False
