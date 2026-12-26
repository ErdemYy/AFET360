"""DROUGHT-6 Comprehensive Hydrological, Snow, Surface Water & API Test Suite."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
import numpy as np
import pytest
from sqlalchemy.exc import OperationalError

from afet360_api.drought.hydrological_drought import (
    CROSS_HAZARD_HYDROLOGICAL_HANDOFFS,
    DROUGHT6_SCHEMA_REVISION,
    HYDROLOGICAL_CONCEPT_TAXONOMY,
    IMMUTABLE_HYDROLOGICAL_STATUS,
    classify_snow_drought_mechanism,
    classify_snow_drought_mechanism_v2,
    compute_dr6_method_fingerprint,
    compute_exploratory_water_balance_residual,
    compute_jrc_surface_water_areas,
    compute_jrc_surface_water_areas_v2,
    compute_kge,
    compute_nse,
    compute_rolling_runoff_sums,
    compute_runoff_generation_volume_m3,
    compute_sri_gamma_zero_prob_1d,
    detect_sri_episodes_v2,
    eval_sri_empirical_from_persisted_params,
    eval_sri_gamma_from_persisted_params,
    fit_and_eval_sri_empirical_1d,
    fit_and_eval_sri_gamma_zero_prob_series,
    verify_runoff_partition,
)
from afet360_api.drought.routes import router as drought_router
from afet360_api.operational.routes import operational_connection


def test_runoff_partition_and_volume_vs_discharge_distinction() -> None:
    ro = np.array([20.0, 5.0, -0.01])
    sro = np.array([8.0, 1.0, 0.0])
    ssro = np.array([12.0, 4.0, -0.01])
    qa = verify_runoff_partition(ro, sro, ssro)
    assert qa["status"] == "PASS"
    assert qa["negative_ro_count"] == 1
    assert qa["negative_values_auto_zeroed"] is False

    vol = compute_runoff_generation_volume_m3(
        np.array([10.0, 20.0]), np.array([1e6, 2e6])
    )
    assert vol["runoff_generation_volume_m3"] == pytest.approx(50_000.0)
    assert vol["is_routed_outlet_discharge"] is False


def test_sri_empirical_zero_leakage_and_gamma_zero_prob() -> None:
    years = np.repeat(np.arange(1991, 2026), 12)
    months = np.tile(np.arange(1, 13), 35)
    rng = np.random.default_rng(42)
    ro_a = rng.gamma(2.0, 15.0, size=years.size)
    ro_b = ro_a.copy()
    # Wildly mutate 2021-2025 evaluation; 1991-2020 reference params MUST NOT change
    ro_b[years >= 2021] = 0.0

    r_a = fit_and_eval_sri_empirical_1d(years, months, ro_a)
    r_b = fit_and_eval_sri_empirical_1d(years, months, ro_b)
    assert r_a["ref_params"] == r_b["ref_params"]

    # Rolling sums strictly preserve NaN (never zero-fill missing months)
    s = compute_rolling_runoff_sums(np.array([10.0, np.nan, 20.0, 30.0]), 2)
    assert np.isnan(s[1]) and np.isnan(s[2]) and s[3] == pytest.approx(50.0)

    # Gamma-with-zero-probability preserves zeros & rejects negative runoff
    ref = np.array([0.0, 0.0, 0.0] + list(np.linspace(5.0, 60.0, 27)))
    g_zero = compute_sri_gamma_zero_prob_1d(ref, 0.0)
    assert g_zero["status"] == "VALID_GAMMA_ZERO_PROB"
    assert g_zero["zero_prob_q"] == pytest.approx(0.1)
    assert g_zero["sri"] is not None and g_zero["sri"] < 0.0
    assert (
        compute_sri_gamma_zero_prob_1d(ref, -1.0)["status"]
        == "NEGATIVE_RUNOFF_EXCLUDED_FROM_GAMMA"
    )


def test_snow_drought_classification_and_jrc_surface_water_area() -> None:
    # Minimum snow climatology gate: no percent deficit when ref normal < 10 mm
    insuff = classify_snow_drought_mechanism(2.0, 3.0, -30.0, 2.0)
    assert insuff["mechanism"] == "INSUFFICIENT_SNOW_CLIMATOLOGY"
    assert insuff["swe_deficit_pct"] is None

    dry = classify_snow_drought_mechanism(40.0, 100.0, -35.0, 0.2)
    assert dry["mechanism"] == "DRY_SNOW_DROUGHT_LOW_PRECIP"

    warm = classify_snow_drought_mechanism(40.0, 100.0, 5.0, 2.5)
    assert warm["mechanism"] == "WARM_SNOW_DROUGHT_WARM_TEMP"

    comp = classify_snow_drought_mechanism(40.0, 100.0, -30.0, 2.2)
    assert comp["mechanism"] == "COMPOUND_DRY_AND_WARM_SNOW_DROUGHT"

    # JRC surface water area vs reservoir storage volume
    occ = np.array([[100, 50], [0, 255]], dtype=np.uint8)
    sea = np.array([[12, 4], [0, 255]], dtype=np.uint8)
    sw = compute_jrc_surface_water_areas(
        occ, sea, center_lat_deg=38.8, res_deg_x=0.00025, res_deg_y=0.00025
    )
    assert sw["reservoir_storage_volume_status"] == "INSUFFICIENT_INPUTS"
    assert sw["water_classified_area_km2"] > 0.0
    assert sw["no_observation_area_km2"] > 0.0


def test_water_balance_nse_kge_and_immutable_contracts() -> None:
    wb = compute_exploratory_water_balance_residual(
        np.array([60.0, 50.0]), np.array([30.0, 25.0]), np.array([20.0, 15.0])
    )
    assert wb["status"] == "EXPLORATORY_UNCLOSED_WATER_BALANCE"
    assert wb["is_groundwater_recharge"] is False

    obs = np.array([10.0, 20.0, 30.0, 40.0])
    assert compute_nse(obs, obs) == pytest.approx(1.0)
    assert compute_kge(obs, obs) == pytest.approx(1.0)

    assert len(HYDROLOGICAL_CONCEPT_TAXONOMY) == 17
    assert len(CROSS_HAZARD_HYDROLOGICAL_HANDOFFS) == 7
    assert (
        IMMUTABLE_HYDROLOGICAL_STATUS["official_hydrological_drought_declaration"]
        is False
    )
    assert IMMUTABLE_HYDROLOGICAL_STATUS["reservoir_operation_forecast_active"] is False
    assert IMMUTABLE_HYDROLOGICAL_STATUS["groundwater_prediction_active"] is False
    assert len(compute_dr6_method_fingerprint()["method_artifact_sha256"]) == 64


def test_drought6_22_endpoints_126_total_openapi_and_migration() -> None:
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

    dr6_paths = [
        "/api/v1/drought/hydrological/sources",
        "/api/v1/drought/hydrological/coverage",
        "/api/v1/drought/hydrological/runoff/timeseries",
        "/api/v1/drought/hydrological/runoff/climatology",
        "/api/v1/drought/hydrological/runoff/anomalies",
        "/api/v1/drought/hydrological/sri/baselines",
        "/api/v1/drought/hydrological/sri/timeseries",
        "/api/v1/drought/hydrological/streamflow/points",
        "/api/v1/drought/hydrological/streamflow/timeseries",
        "/api/v1/drought/hydrological/ssi",
        "/api/v1/drought/hydrological/snow/swe",
        "/api/v1/drought/hydrological/snow/cover",
        "/api/v1/drought/hydrological/snow/drought",
        "/api/v1/drought/hydrological/surface-water",
        "/api/v1/drought/hydrological/tws",
        "/api/v1/drought/hydrological/groundwater/readiness",
        "/api/v1/drought/hydrological/episodes",
        "/api/v1/drought/hydrological/provinces",
        "/api/v1/drought/hydrological/basins",
        "/api/v1/drought/hydrological/propagation",
        "/api/v1/drought/hydrological/data-quality",
        "/api/v1/drought/hydrological/map/layers",
    ]
    assert len(dr6_paths) == 22
    for path in dr6_paths:
        resp = client.get(path)
        assert resp.status_code == 200, f"{path}: {resp.text}"
        assert resp.json()["database_status"] == "CONNECTED_EMPTY"

    # Verify exact OpenAPI GET route count (>= 126 after DROUGHT-6, 146 with DROUGHT-7)
    schema = app.openapi()
    drought_get_paths = [
        p
        for p, ops in schema["paths"].items()
        if p.startswith("/api/v1/drought") and "get" in ops
    ]
    assert len(drought_get_paths) >= 126

    async def _fail_dep():
        yield _FailConn()

    app.dependency_overrides[operational_connection] = _fail_dep
    assert client.get("/api/v1/drought/hydrological/sources").status_code == 503

    repo_root = Path(__file__).resolve().parents[2]
    mig_py = (
        repo_root
        / "infrastructure"
        / "alembic"
        / "versions"
        / "dr_0007_hydrological_groundwater.py"
    )
    assert mig_py.exists() and mig_py.with_suffix(".sql").exists()
    txt = mig_py.read_text(encoding="utf-8")
    assert f'revision = "{DROUGHT6_SCHEMA_REVISION}"' in txt
    assert 'down_revision = "dr_0006_vegetation_stress"' in txt
    assert len(DROUGHT6_SCHEMA_REVISION) <= 32


def test_dr6r_episode_missing_data_interruption_and_deterministic_id() -> None:
    ym = ["2024-01", "2024-02", "2024-03", "2024-04", "2024-05", "2024-06"]
    # Episode interrupted by NaN at 2024-04 -> MUST NOT mark recovery_confirmed=True!
    vals = np.array([0.2, -1.3, -1.5, np.nan, -0.2, 0.4])
    eps = detect_sri_episodes_v2(
        ym,
        vals,
        threshold=-1.0,
        source_revision="ERA5L_GRPD_V2",
        baseline_id="SRI12_V2",
        method_version="EMP_V2",
        window_months=12,
        entity_id="TURKIYE",
    )
    assert len(eps) == 1
    assert eps[0]["status"] == "INTERRUPTED_BY_MISSING_DATA"
    assert eps[0]["recovery_status"] == "RECOVERY_UNCONFIRMED"
    assert eps[0]["recovery_confirmed"] is False
    assert eps[0]["definition_type"] == "THRESHOLD_BELOW_SRI"
    # Deterministic ID parity
    eps2 = detect_sri_episodes_v2(
        ym,
        vals,
        threshold=-1.0,
        source_revision="ERA5L_GRPD_V2",
        baseline_id="SRI12_V2",
        method_version="EMP_V2",
        window_months=12,
        entity_id="TURKIYE",
    )
    assert eps[0]["episode_id"] == eps2[0]["episode_id"]

    # Confirmed recovery when followed by valid above-threshold value
    vals_rec = np.array([0.2, -1.3, -1.5, -0.4, 0.1, 0.4])
    eps_rec = detect_sri_episodes_v2(
        ym,
        vals_rec,
        threshold=-1.0,
        source_revision="ERA5L_GRPD_V2",
        baseline_id="SRI12_V2",
        method_version="EMP_V2",
        window_months=12,
        entity_id="TURKIYE",
    )
    assert len(eps_rec) == 1
    assert eps_rec[0]["status"] == "CONFIRMED"
    assert eps_rec[0]["recovery_status"] == "RECOVERY_CONFIRMED"
    assert eps_rec[0]["recovery_confirmed"] is True


def test_dr6r_snow_v2_missing_temp_and_jrc_v2_geodesic_separation() -> None:
    # Missing temperature MUST return INSUFFICIENT_INPUTS
    miss_t = classify_snow_drought_mechanism_v2(40.0, 100.0, -30.0, None)
    assert miss_t["mechanism"] == "INSUFFICIENT_INPUTS"
    miss_p = classify_snow_drought_mechanism_v2(40.0, 100.0, None, 2.5)
    assert miss_p["mechanism"] == "INSUFFICIENT_INPUTS"
    comp = classify_snow_drought_mechanism_v2(40.0, 100.0, -30.0, 2.5)
    assert comp["mechanism"] == "COMPOUND_SNOW_DROUGHT_RESEARCH"

    # JRC V2 geodesic equal-area & layer parity guard
    occ = np.array([[100, 30], [0, 255]], dtype=np.uint8)
    sea = np.array([[12, 4], [0, 255]], dtype=np.uint8)
    chg = np.array([[0, 110], [253, 255]], dtype=np.uint8)
    res = compute_jrc_surface_water_areas_v2(
        occ,
        sea,
        chg,
        bbox=[32.0, 38.5, 32.0005, 38.5005],
    )
    assert res["layer_grid_parity_verified"] is True
    assert res["area_method"] == "WGS84_AUTHALIC_LATITUDE_BAND_EQUAL_AREA"
    assert res["high_occurrence_water_area_km2"] > 0.0
    assert res["low_to_moderate_occurrence_water_area_km2"] > 0.0
    assert res["historical_detected_water_footprint_area_km2"] == pytest.approx(
        res["high_occurrence_water_area_km2"]
        + res["low_to_moderate_occurrence_water_area_km2"],
        abs=1e-4,
    )
    assert res["seasonality_month_count_mean"] == pytest.approx(8.0)
    assert res["reservoir_storage_volume_status"] == "INSUFFICIENT_INPUTS"
    # Grid mismatch raises ValueError
    with pytest.raises(ValueError, match="grid parity mismatch"):
        compute_jrc_surface_water_areas_v2(
            occ, sea[:1, :], chg, bbox=[32.0, 38.5, 32.0005, 38.5005]
        )


def test_dr6r_persisted_parameter_recomputation_roundtrip() -> None:
    years = np.repeat(np.arange(1991, 2026), 12)
    months = np.tile(np.arange(1, 13), 35)
    rng = np.random.default_rng(123)
    ro = rng.gamma(2.5, 12.0, size=years.size)

    emp = fit_and_eval_sri_empirical_1d(years, months, ro)
    re_emp = eval_sri_empirical_from_persisted_params(months, ro, emp["ref_params"])
    assert np.nanmax(np.abs(emp["sri_values"] - re_emp)) == pytest.approx(
        0.0, abs=1e-12
    )

    gam = fit_and_eval_sri_gamma_zero_prob_series(years, months, ro)
    re_gam = eval_sri_gamma_from_persisted_params(months, ro, gam["params_by_month"])
    assert np.nanmax(np.abs(gam["sri_values"] - re_gam)) == pytest.approx(
        0.0, abs=1e-12
    )
