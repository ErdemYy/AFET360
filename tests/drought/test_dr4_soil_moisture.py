"""DROUGHT-4: Soil Moisture, Root-Zone, Climatology, Empirical SSMI-1..12,
Agricultural Readiness, API (90 total GET), and Migration dr_0005 Tests.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
import numpy as np
import pytest
from sqlalchemy.exc import OperationalError

from afet360_api.drought.soil_moisture import (
    AGRICULTURAL_DROUGHT_READINESS_REGISTER,
    CROSS_HAZARD_SOIL_MOISTURE_HANDOFFS,
    SOIL_MOISTURE_LAYER_REGISTRY,
    SSMI_METHOD_EMPIRICAL_GRINGORTEN,
    classify_soil_moisture_percentile_severity,
    compute_day_weighted_rolling_mean,
    compute_lag_response_correlation,
    compute_root_zone_soil_moisture,
    compute_soil_moisture_anomalies,
    compute_soil_moisture_climatology_1991_2020,
    compute_true_ssmi_parameter_artifact_sha256,
    eval_ssmi_empirical_matrix,
    fit_ssmi_empirical_reference,
    qc_soil_moisture_layer,
)
from afet360_api.drought.routes import router as drought_router
from afet360_api.operational.routes import operational_connection


def test_soil_moisture_layer_registry_and_qc_preserves_low_extremes() -> None:
    assert len(SOIL_MOISTURE_LAYER_REGISTRY) == 5
    for layer in SOIL_MOISTURE_LAYER_REGISTRY:
        assert layer["native_unit"] == "m3/m3"
        assert layer["is_in_situ_observation"] is False
        assert layer["affected_by_ecmwf_202209_202402_accum_issue"] is False

    sm = np.array([[0.01, -0.005, 1.2, np.nan, 0.35]])
    stl = np.array([[270.0, 280.0, 280.0, 280.0, 290.0]])
    snow = np.array([[50.0, 0.0, 0.0, 0.0, 0.0]])
    q = qc_soil_moisture_layer(sm, stl1_k=stl, snow_cover_frac=snow)
    assert q["qc_summary"]["negative_masked_elements"] == 1
    assert q["qc_summary"]["over_porosity_masked_elements"] == 1
    assert q["qc_summary"]["nonfinite_elements"] == 1
    assert q["qc_summary"]["frozen_soil_context_elements"] == 1
    assert q["qc_summary"]["snow_cover_context_elements"] == 1
    # Genuine low positive moisture (0.01) preserved!
    assert q["cleaned_m3_m3"][0, 0] == pytest.approx(0.01)
    assert np.isnan(q["cleaned_m3_m3"][0, 1])
    assert np.isnan(q["cleaned_m3_m3"][0, 2])


def test_root_zone_exact_thickness_weights_and_missing_layer_rejection() -> None:
    swvl1 = np.array([0.20, np.nan, 0.25])
    swvl2 = np.array([0.30, 0.30, 0.30])
    swvl3 = np.array([0.40, 0.40, np.nan])
    rz = compute_root_zone_soil_moisture(swvl1, swvl2, swvl3)
    assert rz["is_plant_available_water"] is False
    assert rz["l4_excluded"] is True
    assert rz["missing_layer_renormalized"] is False
    expected_m3 = 0.07 * 0.20 + 0.21 * 0.30 + 0.72 * 0.40
    assert rz["root_zone_m3_m3"][0] == pytest.approx(expected_m3, abs=1e-12)
    assert rz["root_zone_total_water_mm"][0] == pytest.approx(
        expected_m3 * 1000.0, abs=1e-9
    )
    # Missing ANY layer must produce strict NaN (never re-normalized!)
    assert np.isnan(rz["root_zone_m3_m3"][1])
    assert np.isnan(rz["root_zone_m3_m3"][2])


def test_day_weighted_rolling_mean_state_variable_no_zero_fill() -> None:
    ym = [(2024, 1), (2024, 2), (2024, 3)]  # 31, 29 (leap!), 31 days
    sm = np.array([[0.30, 0.30], [0.20, np.nan], [0.40, 0.40]])
    r3 = compute_day_weighted_rolling_mean(sm, ym, 3)
    expected = (31 * 0.30 + 29 * 0.20 + 31 * 0.40) / 91.0
    assert r3[2, 0] == pytest.approx(expected, abs=1e-12)
    assert np.isnan(r3[2, 1])  # Missing month NOT zero-filled!


def test_climatology_and_ssmi_zero_eval_leakage_ties_and_constant_rejection() -> None:
    ym = [(y, m) for y in range(1989, 2026) for m in range(1, 13)]
    rng = np.random.default_rng(42)
    base = rng.uniform(0.15, 0.40, size=(len(ym), 3))
    base[:, 1] = 0.25  # Constant series -> must be rejected!
    # Ties in column 2
    base[:100, 2] = 0.22

    mutated = base.copy()
    eval_start = (2021 - 1989) * 12
    mutated[eval_start:, 0] = (
        0.05  # Extreme eval drying must NOT alter 1991-2020 climatology or SSMI reference!
    )

    c_a = compute_soil_moisture_climatology_1991_2020(ym, base)
    c_b = compute_soil_moisture_climatology_1991_2020(ym, mutated)
    np.testing.assert_allclose(c_a["mean"], c_b["mean"], equal_nan=True)
    np.testing.assert_allclose(c_a["p20"], c_b["p20"], equal_nan=True)

    f_a = fit_ssmi_empirical_reference(ym, base)
    f_b = fit_ssmi_empirical_reference(ym, mutated)
    assert f_a["constant_rejected"] == 12  # 12 calendar months of col 1 rejected
    assert not np.any(f_a["fit_valid"][:, 1])
    np.testing.assert_allclose(f_a["ref_sorted"], f_b["ref_sorted"], equal_nan=True)

    h_a = compute_true_ssmi_parameter_artifact_sha256(
        {1: f_a},
        cell_ids=["c0", "c1", "c2"],
        layer_id="root_zone_0_100cm",
        reference_input_manifest_sha256={"r": "1"},
        grid_fingerprint="g",
    )
    h_b = compute_true_ssmi_parameter_artifact_sha256(
        {1: f_b},
        cell_ids=["c0", "c1", "c2"],
        layer_id="root_zone_0_100cm",
        reference_input_manifest_sha256={"r": "1"},
        grid_fingerprint="g",
    )
    assert h_a == h_b

    ev = eval_ssmi_empirical_matrix(ym, mutated, f_a)
    assert ev["below_ref_min_eval_count"] > 0
    assert ev["method_id"] == SSMI_METHOD_EMPIRICAL_GRINGORTEN
    # Percentage anomaly NULL when reference mean near zero
    anom = compute_soil_moisture_anomalies(ym, base, c_a)
    assert np.all(np.isfinite(anom["absolute_anomaly_m3_m3"][eval_start:, 0]))
    assert (
        classify_soil_moisture_percentile_severity(None)
        == "UNCLASSIFIED_INSUFFICIENT_DATA"
    )
    assert (
        classify_soil_moisture_percentile_severity(3.0)
        == "RESEARCH_P05_EXTREME_LOW_MOISTURE"
    )


def test_lag_response_and_agricultural_readiness_boundaries() -> None:
    x = np.sin(np.linspace(0, 12 * np.pi, 120))
    y = np.roll(x, 2)  # Response lags driver by 2 months
    y[:2] = np.nan
    lag = compute_lag_response_correlation(x, y, max_lag_months=6)
    assert lag["best_lag_months"] == 2
    assert lag["attribution_claim"] is False
    assert lag["shared_ecmwf_forcing_limitation"] is True
    assert len(AGRICULTURAL_DROUGHT_READINESS_REGISTER) >= 5
    assert len(CROSS_HAZARD_SOIL_MOISTURE_HANDOFFS) == 6


def test_dr4_19_endpoints_90_total_and_dr0005_migration_integrity() -> None:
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

    dr4_routes = [
        "/api/v1/drought/soil-moisture/layers",
        "/api/v1/drought/soil-moisture/coverage",
        "/api/v1/drought/soil-moisture/timeseries",
        "/api/v1/drought/soil-moisture/root-zone",
        "/api/v1/drought/soil-moisture/climatology",
        "/api/v1/drought/soil-moisture/anomalies",
        "/api/v1/drought/soil-moisture/percentiles",
        "/api/v1/drought/soil-moisture/ssmi/baselines",
        "/api/v1/drought/soil-moisture/ssmi/timeseries",
        "/api/v1/drought/soil-moisture/provinces",
        "/api/v1/drought/soil-moisture/basins",
        "/api/v1/drought/soil-moisture/spatial-summaries",
        "/api/v1/drought/soil-moisture/episodes",
        "/api/v1/drought/soil-moisture/cross-source-comparison",
        "/api/v1/drought/soil-moisture/spi-spei-ssmi-comparison",
        "/api/v1/drought/agricultural-drought/readiness",
        "/api/v1/drought/agricultural-drought/land-cover",
        "/api/v1/drought/soil-moisture/data-quality",
        "/api/v1/drought/soil-moisture/map/layers",
    ]
    for path in dr4_routes:
        resp = client.get(path)
        assert resp.status_code == 200, f"{path} failed: {resp.text}"
        assert resp.json()["database_status"] == "CONNECTED_EMPTY"

    get_routes = [
        r.path
        for r in app.routes
        if hasattr(r, "methods")
        and "GET" in r.methods
        and r.path.startswith("/api/v1/drought")
    ]
    assert len(get_routes) >= 90  # 71 existing + 19 DROUGHT-4 (+ subsequent phases)

    async def _fail_dep():
        yield _FailConn()

    app.dependency_overrides[operational_connection] = _fail_dep
    assert client.get("/api/v1/drought/soil-moisture/ssmi/baselines").status_code == 503

    mig_py = Path(
        "infrastructure/alembic/versions/dr_0005_soil_moisture_agricultural_drought.py"
    ).read_text(encoding="utf-8")
    mig_sql = Path(
        "infrastructure/alembic/versions/dr_0005_soil_moisture_agricultural_drought.sql"
    ).read_text(encoding="utf-8")
    assert 'revision = "dr_0005_soil_moisture_agri"' in mig_py
    assert 'down_revision = "dr_0004_evapotranspiration_spei"' in mig_py
    non_comment_sql = "\n".join(
        ln for ln in mig_sql.splitlines() if not ln.lstrip().startswith("--")
    )
    assert "BYTEA" not in non_comment_sql.upper()
    assert "GRANT SELECT ON" in mig_sql


def test_dr4r_dual_denominator_round_trip_tail_status_and_fixed_lag(
    tmp_path: Path,
) -> None:
    from afet360_api.drought.soil_moisture import (
        SSMI_STATUS_BELOW_REFERENCE_MIN,
        SSMI_STATUS_CONSTANT_SERIES,
        compute_severity_area_dual_denominators,
        compute_ssmi_method_artifact_fingerprint,
        evaluate_fixed_reference_lag,
    )

    # 1. Dual-denominator: unclassified cells NEVER counted as non-drought
    sev = compute_severity_area_dual_denominators(
        cell_areas_km2=np.array([100.0, 100.0, 100.0, 100.0]),
        total_target_area_km2=500.0,
        ref_eligible_mask=np.array([True, True, True, False]),
        obs_valid_mask=np.array([True, True, True, False]),
        percentile_values=np.array([4.0, 15.0, 50.0, np.nan]),
        threshold_pct=20.0,
    )
    assert sev["classified_area_km2"] == 300.0
    assert sev["unclassified_area_km2"] == 200.0
    assert sev["drought_area_km2"] == 200.0
    assert sev["pct_of_total_target_area"] == 40.0
    assert sev["pct_of_classified_area"] == pytest.approx(66.67, abs=0.01)

    # 2. Float64 artifact round-trip exact canonical hash & evaluation parity
    ym = [(y, 7) for y in range(1991, 2026)]
    rng = np.random.default_rng(99)
    mat = rng.uniform(0.15, 0.35, size=(len(ym), 2))
    mat[:, 1] = 0.25  # constant
    mat[-1, 0] = 0.05  # below ref min
    fit = fit_ssmi_empirical_reference(ym, mat, min_valid_samples=24)
    ev1 = eval_ssmi_empirical_matrix(ym, mat, fit)
    assert ev1["status_matrix"][-1, 0] == SSMI_STATUS_BELOW_REFERENCE_MIN
    assert ev1["status_matrix"][-1, 1] == SSMI_STATUS_CONSTANT_SERIES

    npz_p = tmp_path / "rt.npz"
    np.savez_compressed(
        npz_p,
        ref_sorted=fit["ref_sorted"].astype(np.float64),
        n_valid=fit["n_valid"],
        fit_valid=fit["fit_valid"],
    )
    rel = np.load(npz_p)
    fit_rel = {
        "ref_sorted": rel["ref_sorted"],
        "n_valid": rel["n_valid"],
        "fit_valid": rel["fit_valid"],
    }
    h1 = compute_true_ssmi_parameter_artifact_sha256(
        {1: fit},
        cell_ids=["c0", "c1"],
        layer_id="rz",
        reference_input_manifest_sha256={"a": "1"},
        grid_fingerprint="g",
    )
    h2 = compute_true_ssmi_parameter_artifact_sha256(
        {1: fit_rel},
        cell_ids=["c0", "c1"],
        layer_id="rz",
        reference_input_manifest_sha256={"a": "1"},
        grid_fingerprint="g",
    )
    assert h1 == h2
    ev2 = eval_ssmi_empirical_matrix(ym, mat, fit_rel)
    np.testing.assert_allclose(
        ev1["ssmi_matrix"], ev2["ssmi_matrix"], equal_nan=True, atol=0.0
    )

    # 3. Fixed-reference-lag evaluation
    t_ref = np.sin(np.linspace(0, 10 * np.pi, 120))
    r_ref = np.roll(t_ref, 2)
    r_ref[:2] = np.nan
    t_ev = np.sin(np.linspace(0, 5 * np.pi, 60))
    r_ev = np.roll(t_ev, 2)
    r_ev[:2] = np.nan
    fl = evaluate_fixed_reference_lag(t_ref, r_ref, t_ev, r_ev, max_lag_months=6)
    assert fl["reference_selected_lag_months"] == 2
    assert fl["eval_correlation_at_fixed_ref_lag"] is not None
    assert fl["eval_correlation_at_fixed_ref_lag"] > 0.95

    fp = compute_ssmi_method_artifact_fingerprint(
        method_id=SSMI_METHOD_EMPIRICAL_GRINGORTEN, layer_id="rz", grid_fingerprint="g"
    )
    assert len(fp["descriptor"]["full_pipeline_code_sha256"]) == 64
