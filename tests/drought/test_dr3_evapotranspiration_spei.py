"""DROUGHT-3 Scientific, FAO-56 Worked Example, Log-Logistic SPEI, API & Migration Tests."""

from __future__ import annotations

import math
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
import numpy as np
from sqlalchemy.exc import OperationalError

from afet360_api.drought.evapotranspiration_spei import (
    ET0_METHOD_FAO56_MONTHLY_APPROX,
    PET_METHOD_ERA5L_PEV,
    PET_METHOD_THORNTHWAITE,
    compare_spi_vs_spei,
    compute_climatic_water_balance,
    compute_fao56_et0_daily,
    compute_fao56_et0_monthly_approx_matrix,
    compute_rolling_water_balance_sums,
    compute_thornthwaite_pet_monthly_matrix,
    compute_true_spei_parameter_artifact_sha256,
    convert_era5_land_evap_to_positive_mm_month,
    eval_loglogistic_spei_scalar,
    eval_spei_from_fitted_parameters_matrix,
    fit_loglogistic_pwm_matrix_vectorized,
    fit_loglogistic_pwm_scalar,
    wind_10m_to_2m_fao56,
)
from afet360_api.drought.routes import router as drought_router
from afet360_api.operational.routes import operational_connection


class _FakeResult:
    def scalar_one(self) -> int:
        return 0

    def mappings(self):
        return []


class _EmptyConn:
    async def execute(self, stmt, params=None):
        return _FakeResult()


class _FailingConn:
    async def execute(self, stmt, params=None):
        raise OperationalError("SELECT 1", {}, Exception("db down"))


def test_dr3_fao56_example18_worked_benchmark_and_missing_input_guards() -> None:
    # FAO-56 Paper Chapter 4, Example 18: Uccle, Brussels, Belgium, 6 July (J=187)
    # Tmax=21.5 C, Tmin=12.3 C, RHmax=84%, RHmin=63%, u10=2.78 m/s, n=9.25 h, lat=50.80 N, z=100 m
    # Published FAO-56 benchmark: ~3.88 - 3.9 mm/day
    res = compute_fao56_et0_daily(
        tmax_c=21.5,
        tmin_c=12.3,
        rh_max_pct=84.0,
        rh_min_pct=63.0,
        u10_ms=2.78,
        sunshine_hours=9.25,
        lat_deg=50.80,
        elevation_m=100.0,
        doy=187,
    )
    assert res["status"] == "VALID"
    assert abs(float(res["et0_mm_day"]) - 3.88) < 0.08
    assert abs(float(wind_10m_to_2m_fao56(2.78)) - 2.08) < 0.02

    # Missing inputs rejected cleanly
    assert (
        compute_fao56_et0_daily(
            tmax_c=20.0, tmin_c=10.0, lat_deg=39.0, elevation_m=500.0, doy=150
        )["status"]
        == "MISSING_HUMIDITY_INPUT"
    )
    assert (
        compute_fao56_et0_daily(
            tmax_c=10.0,
            tmin_c=20.0,
            ea_kpa=1.0,
            u2_ms=2.0,
            rs_mj_m2_day=20.0,
            lat_deg=39.0,
            elevation_m=500.0,
            doy=150,
        )["status"]
        == "INVALID_TEMPERATURE"
    )


def test_dr3_evap_sign_radiation_water_balance_and_method_distinction() -> None:
    ym = [(2024, 2), (2024, 7)]  # leap Feb (29 days) + Jul (31 days)
    # ECMWF native evaporation is negative -> positive depth mm/month
    raw_pev = np.array([[-0.002], [-0.006]], dtype=np.float64)
    pos_pev = convert_era5_land_evap_to_positive_mm_month(raw_pev, ym)
    assert abs(float(pos_pev[0, 0]) - 58.0) < 1e-9  # 2 mm/day * 29 days
    assert abs(float(pos_pev[1, 0]) - 186.0) < 1e-9  # 6 mm/day * 31 days

    # Monthly approx FAO-56 explicitly tagged APPROXIMATE_METHOD
    et0_res = compute_fao56_et0_monthly_approx_matrix(
        t2m_c=np.array([[5.0], [26.0]]),
        d2m_c=np.array([[1.0], [14.0]]),
        sp_pa=np.array([[95000.0], [95000.0]]),
        u10_ms=np.array([[2.0], [3.0]]),
        v10_ms=np.array([[1.0], [1.0]]),
        ssrd_j_m2_day=np.array([[10e6], [26e6]]),
        str_net_j_m2_day=np.array([[-4e6], [-7e6]]),
        ym_list=ym,
    )
    assert et0_res["readiness_status"] == "APPROXIMATE_METHOD"
    assert et0_res["method_id"] == ET0_METHOD_FAO56_MONTHLY_APPROX
    assert et0_res["method_id"] != PET_METHOD_ERA5L_PEV
    assert float(et0_res["et0_mm_month"][1, 0]) > float(et0_res["et0_mm_month"][0, 0])

    # Negative climatic water balance D = P - ET0 is preserved; missing P or ET0 -> NaN
    d = compute_climatic_water_balance(
        np.array([[50.0], [10.0], [np.nan]]),
        np.array([[30.0], [150.0], [40.0]]),
    )
    assert float(d[0, 0]) == 20.0
    assert float(d[1, 0]) == -140.0
    assert math.isnan(float(d[2, 0]))


def test_dr3_loglogistic_pwm_out_of_support_leakage_and_spi_spei_comparison() -> None:
    rng = np.random.default_rng(123)
    # Constant series rejected (never silently falls back to Normal/Gamma)
    assert fit_loglogistic_pwm_scalar([10.0] * 30)["fit_valid"] is False

    # Synthetic negative + positive water balance 1989-2025 (is_synthetic=True)
    ym_list = [(y, m) for y in range(1989, 2026) for m in range(1, 13)]
    d_mat = rng.normal(-40.0, 35.0, size=(len(ym_list), 3))
    d_mat[:, 2] = -25.0  # constant cell -> fails fit

    # Out-of-support test (strictly beyond gamma bound -> withheld as NaN, never coerced!)
    p_sc = fit_loglogistic_pwm_scalar(d_mat[:360:12, 0].tolist())
    assert p_sc["fit_valid"] is True
    assert p_sc["gamma"] is not None
    # If kappa < 0 (lower bound), x < gamma is OOS; if kappa > 0 (upper bound), x > gamma is OOS
    oos_x = (
        float(p_sc["gamma"]) - 10.0
        if float(p_sc["kappa"]) < 0.0
        else float(p_sc["gamma"]) + 10.0
    )
    oos = eval_loglogistic_spei_scalar(oos_x, p_sc)
    assert oos["status"] == "OUT_OF_DISTRIBUTION_SUPPORT"
    assert oos["out_of_support"] is True
    assert oos["spei"] is None

    # Reference/evaluation hash isolation
    d_mod = d_mat.copy()
    eval_idx = [i for i, (y, _) in enumerate(ym_list) if y >= 2021]
    d_mod[eval_idx, 0] = -99999.0 if float(p_sc["kappa"]) < 0.0 else 99999.0

    r3_a = compute_rolling_water_balance_sums(d_mat, 3)
    r3_b = compute_rolling_water_balance_sums(d_mod, 3)
    fit_a = fit_loglogistic_pwm_matrix_vectorized(ym_list, r3_a)
    fit_b = fit_loglogistic_pwm_matrix_vectorized(ym_list, r3_b)
    h_a = compute_true_spei_parameter_artifact_sha256(
        {3: fit_a},
        cell_ids=["c0", "c1", "c2"],
        reference_input_manifest_sha256={"r": "a" * 64},
        et0_method_id=ET0_METHOD_FAO56_MONTHLY_APPROX,
        grid_fingerprint="b" * 64,
    )
    h_b = compute_true_spei_parameter_artifact_sha256(
        {3: fit_b},
        cell_ids=["c0", "c1", "c2"],
        reference_input_manifest_sha256={"r": "a" * 64},
        et0_method_id=ET0_METHOD_FAO56_MONTHLY_APPROX,
        grid_fingerprint="b" * 64,
    )
    assert h_a == h_b

    ev_b = eval_spei_from_fitted_parameters_matrix(ym_list, r3_b, fit_b)
    assert ev_b["out_of_support_count"] > 0

    # Thornthwaite exploratory PET works cleanly
    tw = compute_thornthwaite_pet_monthly_matrix(
        t2m_c=np.full((len(ym_list), 2), 15.0),
        lat_deg_vec=np.array([38.0, 41.0]),
        ym_list=ym_list,
    )
    assert tw["method_id"] == PET_METHOD_THORNTHWAITE
    assert tw["is_exploratory"] is True

    # SPI vs SPEI comparison
    cmp = compare_spi_vs_spei(np.linspace(-2, 2, 30), np.linspace(-2.5, 1.5, 30))
    assert cmp["status"] == "COMPARED"
    assert cmp["mean_spei_minus_spi"] == -0.5


def test_dr3_18_new_readonly_apis_empty_503_and_dr0004_migration() -> None:
    app = FastAPI()
    app.include_router(drought_router)

    async def _empty_dep():
        yield _EmptyConn()

    app.dependency_overrides[operational_connection] = _empty_dep
    client = TestClient(app)

    dr3_routes = [
        "/api/v1/drought/evapotranspiration/methods",
        "/api/v1/drought/evapotranspiration/readiness",
        "/api/v1/drought/evapotranspiration/summary",
        "/api/v1/drought/evapotranspiration/timeseries",
        "/api/v1/drought/evapotranspiration/provider-pev",
        "/api/v1/drought/water-balance",
        "/api/v1/drought/water-balance/anomalies",
        "/api/v1/drought/spei/baselines",
        "/api/v1/drought/spei/timeseries",
        "/api/v1/drought/spei/spatial-summaries",
        "/api/v1/drought/spei/provinces",
        "/api/v1/drought/spei/basins",
        "/api/v1/drought/spei/episodes",
        "/api/v1/drought/spei/spi-comparison",
        "/api/v1/drought/spei/validation",
        "/api/v1/drought/spei/data-quality",
        "/api/v1/drought/spei/map/layers",
        "/api/v1/drought/spei/limitations",
    ]
    for path in dr3_routes:
        resp = client.get(path)
        assert resp.status_code == 200, f"{path} failed: {resp.text}"
        assert resp.json()["database_status"] == "CONNECTED_EMPTY"

    # Total /api/v1/drought GET routes = 71 (53 existing + 18 new)
    get_routes = [
        r.path
        for r in app.routes
        if hasattr(r, "methods")
        and "GET" in r.methods
        and r.path.startswith("/api/v1/drought")
    ]
    assert len(get_routes) >= 71

    # 503 on DB unavailable
    async def _fail_dep():
        yield _FailingConn()

    app.dependency_overrides[operational_connection] = _fail_dep
    assert client.get("/api/v1/drought/spei/baselines").status_code == 503

    # dr_0004 migration chain & zero BYTEA
    mig_py = Path(
        "infrastructure/alembic/versions/dr_0004_evapotranspiration_spei.py"
    ).read_text(encoding="utf-8")
    mig_sql = Path(
        "infrastructure/alembic/versions/dr_0004_evapotranspiration_spei.sql"
    ).read_text(encoding="utf-8")
    assert 'revision = "dr_0004_evapotranspiration_spei"' in mig_py
    assert 'down_revision = "dr_0003_meteorological_drought"' in mig_py
    non_comment_sql = "\n".join(
        ln for ln in mig_sql.splitlines() if not ln.lstrip().startswith("--")
    )
    assert "BYTEA" not in non_comment_sql.upper()
    assert "GRANT SELECT ON" in mig_sql


def test_dr3r_zero_leakage_eval_mutation_preserves_reference_params_and_hash() -> None:
    """Mutating 2021-2025 evaluation data must NOT alter 1991-2020 fitted parameters or artifact hash."""
    ym = [(y, m) for y in range(1989, 2026) for m in range(1, 13)]
    rng = np.random.default_rng(2026)
    base_d = rng.normal(loc=-10.0, scale=40.0, size=(len(ym), 5))
    mutated_d = base_d.copy()
    # Corrupt 2021-2025 with NaNs and extreme values
    eval_start_idx = (2021 - 1989) * 12
    mutated_d[eval_start_idx:, 0] = np.nan
    mutated_d[eval_start_idx:, 1] = -9999.0

    fit_a = fit_loglogistic_pwm_matrix_vectorized(ym, base_d, min_valid_samples=24)
    fit_b = fit_loglogistic_pwm_matrix_vectorized(ym, mutated_d, min_valid_samples=24)
    np.testing.assert_allclose(fit_a["xi"], fit_b["xi"], equal_nan=True)
    np.testing.assert_allclose(fit_a["alpha"], fit_b["alpha"], equal_nan=True)
    np.testing.assert_allclose(fit_a["kappa"], fit_b["kappa"], equal_nan=True)
    assert np.array_equal(fit_a["fit_valid"], fit_b["fit_valid"])

    h_a = compute_true_spei_parameter_artifact_sha256(
        {1: fit_a},
        cell_ids=[f"c{i}" for i in range(5)],
        reference_input_manifest_sha256={"ref": "abc"},
        et0_method_id=ET0_METHOD_FAO56_MONTHLY_APPROX,
        grid_fingerprint="gfp",
    )
    h_b = compute_true_spei_parameter_artifact_sha256(
        {1: fit_b},
        cell_ids=[f"c{i}" for i in range(5)],
        reference_input_manifest_sha256={"ref": "abc"},
        et0_method_id=ET0_METHOD_FAO56_MONTHLY_APPROX,
        grid_fingerprint="gfp",
    )
    assert h_a == h_b


def test_dr3r_et0_qc_flags_and_masking_of_invalid_physical_inputs() -> None:
    """Negative ET0, d2m > t2m + 0.5, negative ssrd, and nonfinite values must be masked and flagged."""
    ym = [(2024, 1), (2024, 7)]
    t2m = np.array([[5.0, 20.0, 20.0, np.nan], [25.0, 25.0, 25.0, 25.0]])
    d2m = np.array(
        [[2.0, 22.0, 10.0, 10.0], [15.0, 15.0, 15.0, 15.0]]
    )  # col 1: d2m > t2m + 0.5
    sp = np.full((2, 4), 101325.0)
    u10 = np.full((2, 4), 2.0)
    v10 = np.full((2, 4), 0.0)
    ssrd = np.array(
        [[1e6, 10e6, -500.0, 10e6], [25e6, 25e6, 25e6, 25e6]]
    )  # col 2: negative ssrd
    str_net = np.array(
        [[-20e6, -5e6, -5e6, -5e6], [-5e6, -5e6, -5e6, -5e6]]
    )  # col 0 row 0 -> negative ET0

    res = compute_fao56_et0_monthly_approx_matrix(
        t2m_c=t2m,
        d2m_c=d2m,
        sp_pa=sp,
        u10_ms=u10,
        v10_ms=v10,
        ssrd_j_m2_day=ssrd,
        str_net_j_m2_day=str_net,
        ym_list=ym,
    )
    qc = res["qc_flags"]
    assert qc["nonfinite_input_cell_months"] == 1
    assert qc["invalid_radiation_cell_months"] == 1
    assert qc["dewpoint_gt_t2m_masked_cell_months"] == 1
    assert qc["negative_et0_masked_cell_months"] >= 1
    assert res["strict_as_of_requires_provider_publication_provenance"] is True
    # All 4 invalid cells in row 0 must be NaN (never silently passed to D = P - ET0)
    assert np.all(np.isnan(res["et0_mm_month"][0, :]))
    assert np.all(np.isfinite(res["et0_mm_month"][1, :]))


def test_dr3r_glo_cdf_monotonicity_scalar_vectorized_parity_and_oos_split() -> None:
    """Verify GLO CDF increases with x for right-skewed, left-skewed, and logistic limit; verify 8-cat OOS."""
    from afet360_api.drought.evapotranspiration_spei import (
        compute_et0_method_artifact_fingerprint,
    )

    rng = np.random.default_rng(77)
    # Right-skewed (kappa < 0), left-skewed (kappa > 0), symmetric (~0)
    right_s = np.exp(rng.normal(0.0, 0.5, size=30)) * 50.0 - 20.0
    left_s = -np.exp(rng.normal(0.0, 0.5, size=30)) * 50.0 + 20.0
    sym_s = np.linspace(-30.0, 30.0, 30)

    for arr in (right_s, left_s, sym_s):
        fit = fit_loglogistic_pwm_scalar(arr.tolist(), min_valid_samples=24)
        assert fit["fit_valid"] is True
        # Check CDF monotonicity across interior grid
        q_grid = np.linspace(
            float(np.percentile(arr, 15)), float(np.percentile(arr, 85)), 7
        )
        cdfs = [
            eval_loglogistic_spei_scalar(float(v), fit)["unclipped_f"] for v in q_grid
        ]
        assert all(cdfs[i] < cdfs[i + 1] for i in range(len(cdfs) - 1))

    # Vectorized 8-category OOS breakdown check
    ym = [(y, 1) for y in range(1991, 2026)]
    mat = np.column_stack(
        [
            np.concatenate([right_s, [-500.0, 0.0, 10.0, 20.0, 30.0]]),
            np.concatenate([left_s, [500.0, 0.0, -10.0, -20.0, -30.0]]),
        ]
    )
    vf = fit_loglogistic_pwm_matrix_vectorized(ym, mat, min_valid_samples=24)
    ve = eval_spei_from_fitted_parameters_matrix(ym, mat, vf)
    assert ve["eval_lower_out_of_support"] >= 1
    assert ve["eval_upper_out_of_support"] >= 1
    assert ve["out_of_support_count"] == (
        ve["ref_lower_out_of_support"]
        + ve["ref_upper_out_of_support"]
        + ve["eval_lower_out_of_support"]
        + ve["eval_upper_out_of_support"]
    )

    # Real ET0 method artifact fingerprint includes implementation code SHA-256
    fp = compute_et0_method_artifact_fingerprint(
        method_id=ET0_METHOD_FAO56_MONTHLY_APPROX,
        grid_fingerprint="gfp",
        input_provenance={"a": "1"},
    )
    assert len(fp["et0_method_artifact_sha256"]) == 64
    assert len(fp["descriptor"]["implementation_code_sha256"]) == 64
