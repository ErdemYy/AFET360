"""DROUGHT-7 Comprehensive Compound Drought, Flash Drought & API Test Suite."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
import numpy as np
import pytest
from sqlalchemy.exc import OperationalError

from afet360_api.drought.compound_drought import (
    CROSS_HAZARD_DR7_HANDOFFS,
    DROUGHT7_SCHEMA_REVISION,
    EDDI_SESR_READINESS_CONTRACTS,
    IMMUTABLE_DR7_STATUS,
    MULTI_INDICATOR_REGISTRY,
    aggregate_daily_to_calendar_pentads,
    compute_compound_sensitivity_analysis,
    compute_dr7_method_fingerprint,
    detect_compound_episodes_v2,
    detect_ford_labosier_flash_drought,
    eval_pentad_percentiles_from_persisted_params,
    evaluate_compound_drought_state,
    fit_and_eval_pentad_soil_moisture_percentiles,
    normalize_indicator_sign,
    safe_pearson_corr,
)
from scripts.drought_dr7_daily_acquisition import (
    ActiveCDSLockError,
    acquire_atomic_cds_lock,
    compute_cell_rootzone_then_spatial_mean,
    release_atomic_cds_lock,
)
from afet360_api.drought.routes import router as drought_router
from afet360_api.operational.routes import operational_connection


def test_sign_normalization_and_no_silent_reweighting() -> None:
    assert normalize_indicator_sign(-1.5, sign_convention="NEGATIVE_IS_DRY") == 1.5
    assert (
        normalize_indicator_sign(2.0, sign_convention="POSITIVE_IS_HOT_STRESS") == 2.0
    )
    assert normalize_indicator_sign(
        20.0, sign_convention="LOW_VALUE_IS_STRESS_0_TO_100"
    ) == pytest.approx(2.0)
    with pytest.raises(ValueError, match="Unsupported sign_convention"):
        normalize_indicator_sign(1.0, sign_convention="UNKNOWN")

    # Missing indicator MUST NOT silently reweight composite!
    inc = evaluate_compound_drought_state(spi=-1.5, spei=-1.8, ssmi=None, sri=-1.2)
    assert inc["completeness_status"] == "INCOMPLETE_INDICATOR_SET"
    assert inc["compound_state"] == "INCOMPLETE_INDICATOR_SET"
    assert inc["exploratory_domain_balanced_stress_score"] is None
    assert inc["silent_reweighting_applied"] is False

    # Complete triple compound + hot stress
    tri = evaluate_compound_drought_state(
        spi=-1.4, spei=-1.8, ssmi=-1.3, sri=-1.1, t2m_anom_c=2.4
    )
    assert tri["compound_state"] == "TRIPLE_COMPOUND_DROUGHT_HOT"
    assert tri["active_domain_count"] == 3
    assert tri["correlated_met_double_count_guarded"] is True
    assert tri["exploratory_domain_balanced_stress_score"] == pytest.approx(
        (1.6 + 1.3 + 1.1) / 3.0, abs=1e-4
    )

    # SPI vs SPEI disagreement (evaporative demand driven)
    dis = evaluate_compound_drought_state(
        spi=-0.4, spei=-1.6, ssmi=-0.5, sri=-0.2, t2m_anom_c=2.0
    )
    assert dis["spi_spei_disagreement"] is True
    assert dis["compound_state"] == "SINGLE_DOMAIN_DROUGHT_HOT"


def test_sensitivity_analysis_and_immutable_contracts() -> None:
    rng = np.random.default_rng(7)
    spi = rng.normal(0.0, 1.0, 120)
    spei = spi - 0.3 + rng.normal(0.0, 0.2, 120)
    ssmi = 0.6 * spei + rng.normal(0.0, 0.5, 120)
    sri = 0.5 * spi + rng.normal(0.0, 0.6, 120)
    sens = compute_compound_sensitivity_analysis(spi, spei, ssmi, sri)
    assert sens["status"] == "COMPUTED"
    assert sens["valid_samples"] == 120
    assert sens["corr_equal4_vs_domain3"] is not None

    assert len(MULTI_INDICATOR_REGISTRY) == 7
    assert len(CROSS_HAZARD_DR7_HANDOFFS) == 4
    assert EDDI_SESR_READINESS_CONTRACTS["EDDI"]["status"] == "EDDI_NOT_AVAILABLE"
    assert EDDI_SESR_READINESS_CONTRACTS["SESR"]["status"] == "SESR_NOT_AVAILABLE"
    assert IMMUTABLE_DR7_STATUS["official_flash_drought_warning"] is False
    assert IMMUTABLE_DR7_STATUS["operational_drought_declaration"] is False
    assert IMMUTABLE_DR7_STATUS["crop_yield_prediction_active"] is False
    assert IMMUTABLE_DR7_STATUS["attribution_claim"] is False
    assert len(compute_dr7_method_fingerprint()["method_artifact_sha256"]) == 64


def test_pentad_aggregation_leap_year_zero_gap_fill_and_flash_drought() -> None:
    # Build 2020 (leap year = 366 days) with 1 NaN in pentad 20 -> pentad 20 MUST be NaN!
    import datetime as dt

    d0 = dt.date(2020, 1, 1)
    dates = [
        (d.year, d.month, d.day)
        for d in (d0 + dt.timedelta(days=i) for i in range(366))
    ]
    vals = np.full(366, 0.25, dtype=np.float64)
    vals[97] = np.nan  # day inside pentad 20
    agg = aggregate_daily_to_calendar_pentads(dates, vals)
    assert agg["years"].size == 73
    assert agg["leap_year_policy"] == "FEB29_ABSORBED_INTO_PENTAD_12_6DAY_SUPPORT"
    assert agg["gap_interpolation_applied"] is False
    # Pentad 12 in leap year has 6 days
    assert int(agg["day_counts"][11]) == 6
    assert np.isfinite(agg["values"][11])
    # Pentad with NaN day MUST remain NaN (no interpolation/zero-fill)
    assert np.isnan(agg["values"][19])

    # Zero leakage in pentad percentile fitting (1991-2020 vs 2021-2025)
    yrs = np.repeat(np.arange(1991, 2026), 73)
    pts = np.tile(np.arange(1, 74), 35)
    rng = np.random.default_rng(99)
    sm_a = rng.uniform(0.15, 0.35, yrs.size)
    sm_b = sm_a.copy()
    sm_b[yrs >= 2021] = 0.05
    r_a = fit_and_eval_pentad_soil_moisture_percentiles(yrs, pts, sm_a)
    r_b = fit_and_eval_pentad_soil_moisture_percentiles(yrs, pts, sm_b)
    assert r_a["ref_params"] == r_b["ref_params"]

    # Ford & Labosier (2017): drop >=40th -> <=20th in <=4 pentads, sustained >=2 pentads
    test_yrs = np.full(10, 2023, dtype=np.int32)
    test_pts = np.arange(30, 40, dtype=np.int32)
    test_pct = np.array([50.0, 45.0, 30.0, 15.0, 12.0, 10.0, 25.0, 42.0, 18.0, np.nan])
    fd = detect_ford_labosier_flash_drought(
        test_yrs,
        test_pts,
        test_pct,
        depth_method_id="FORD_LABOSIER_2017_SURFACE_0_7CM",
    )
    assert fd["event_count"] == 1
    ev = fd["events"][0]
    assert ev["censoring_status"] == "CONFIRMED"
    assert ev["recovery_confirmed"] is True
    assert ev["onset_speed_pentads"] <= 4
    assert ev["sustained_pentads"] == 3
    assert ev["is_official_flash_drought_warning"] is False

    # Monthly input MUST be rejected!
    with pytest.raises(ValueError, match="prohibits monthly"):
        detect_ford_labosier_flash_drought(
            test_yrs,
            test_pts,
            test_pct,
            depth_method_id="FORD_LABOSIER_2017_SURFACE_0_7CM",
            is_submonthly_input=False,
        )


def test_drought7_20_endpoints_146_total_openapi_and_migration() -> None:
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

    dr7_paths = [
        "/api/v1/drought/compound/indicators",
        "/api/v1/drought/compound/state",
        "/api/v1/drought/compound/timeseries",
        "/api/v1/drought/compound/agreement",
        "/api/v1/drought/compound/disagreement",
        "/api/v1/drought/compound/sensitivity",
        "/api/v1/drought/compound/provinces",
        "/api/v1/drought/compound/basins",
        "/api/v1/drought/compound/episodes",
        "/api/v1/drought/compound/heat-drought",
        "/api/v1/drought/compound/modis-overlap",
        "/api/v1/drought/compound/flash/pilot-regions",
        "/api/v1/drought/compound/flash/pentad-percentiles",
        "/api/v1/drought/compound/flash/events",
        "/api/v1/drought/compound/flash/eddi-sesr-readiness",
        "/api/v1/drought/compound/cross-hazard-handoffs",
        "/api/v1/drought/compound/data-quality",
        "/api/v1/drought/compound/method-fingerprint",
        "/api/v1/drought/compound/map/layers",
        "/api/v1/drought/compound/status",
    ]
    assert len(dr7_paths) == 20
    for path in dr7_paths:
        resp = client.get(path)
        assert resp.status_code == 200, f"{path}: {resp.text}"
        assert resp.json()["database_status"] == "CONNECTED_EMPTY"

    # Verify exact OpenAPI GET route count (>= 146 after DROUGHT-7, 166 with DROUGHT-8)
    schema = app.openapi()
    drought_get_paths = [
        p
        for p, ops in schema["paths"].items()
        if p.startswith("/api/v1/drought") and "get" in ops
    ]
    assert len(drought_get_paths) >= 146

    async def _fail_dep():
        yield _FailConn()

    app.dependency_overrides[operational_connection] = _fail_dep
    assert client.get("/api/v1/drought/compound/status").status_code == 503

    repo_root = Path(__file__).resolve().parents[2]
    mig_py = (
        repo_root
        / "infrastructure"
        / "alembic"
        / "versions"
        / "dr_0008_compound_drought.py"
    )
    assert mig_py.exists() and mig_py.with_suffix(".sql").exists()
    txt = mig_py.read_text(encoding="utf-8")
    assert f'revision = "{DROUGHT7_SCHEMA_REVISION}"' in txt
    assert 'down_revision = "dr_0007_hydrological_drought"' in txt
    assert len(DROUGHT7_SCHEMA_REVISION) <= 32


def test_dr7r_temperature_unknown_constant_corr_and_compound_episodes_v2() -> None:
    st = evaluate_compound_drought_state(
        spi=-1.2, spei=-1.4, ssmi=-1.1, sri=-1.3, t2m_anom_c=None
    )
    assert st["hot_stress_status"] == "UNKNOWN"
    assert st["hot_stress_flag"] is False
    assert safe_pearson_corr(np.ones(10), np.arange(10, dtype=float)) is None

    # Compound episodes V2: incomplete month MUST NOT mark recovery_confirmed=True
    ym = ["2024-01", "2024-02", "2024-03", "2024-04"]
    recs = [
        evaluate_compound_drought_state(spi=-1.5, spei=-1.6, ssmi=-1.2, sri=-1.3),
        evaluate_compound_drought_state(spi=-1.4, spei=-1.5, ssmi=-1.1, sri=-1.2),
        evaluate_compound_drought_state(spi=-0.2, spei=-0.1, ssmi=None, sri=0.0),
        evaluate_compound_drought_state(spi=0.2, spei=0.3, ssmi=0.1, sri=0.2),
    ]
    eps = detect_compound_episodes_v2(
        ym,
        recs,
        dataset_revision="V3",
        baseline_id="REF",
        method_version="M2",
        entity_id="TURKIYE",
        window_months=3,
    )
    assert len(eps) == 1
    assert eps[0]["censoring_status"] == "INTERRUPTED_BY_MISSING_DATA"
    assert eps[0]["recovery_confirmed"] is False

    # Duplicate month rejected
    with pytest.raises(ValueError, match="Duplicate"):
        detect_compound_episodes_v2(
            ["2024-01", "2024-01"],
            recs[:2],
            dataset_revision="V3",
            baseline_id="REF",
            method_version="M2",
            entity_id="TURKIYE",
            window_months=3,
        )


def test_dr7r_flash_drought_qa_and_atomic_cds_lock(tmp_path: Path) -> None:
    # Duplicate day rejected (cannot mask missing day)
    with pytest.raises(ValueError, match="Duplicate"):
        aggregate_daily_to_calendar_pentads(
            [(2023, 1, 1), (2023, 1, 1)], np.array([0.2, 0.2])
        )
    # Invalid calendar date rejected
    with pytest.raises(ValueError):
        aggregate_daily_to_calendar_pentads([(2023, 2, 29)], np.array([0.2]))
    # Misordered dates rejected
    with pytest.raises(ValueError, match="Misordered"):
        aggregate_daily_to_calendar_pentads(
            [(2023, 1, 2), (2023, 1, 1)], np.array([0.2, 0.2])
        )

    # Constant reference series -> CONSTANT_SERIES (all NaN, zero fake events)
    yrs = np.repeat(np.arange(1991, 2026), 73)
    pts = np.tile(np.arange(1, 74), 35)
    const_res = fit_and_eval_pentad_soil_moisture_percentiles(
        yrs, pts, np.full(yrs.size, 0.25)
    )
    assert const_res["ref_params"][1]["status"] == "CONSTANT_SERIES"
    assert np.all(np.isnan(const_res["percentiles"]))

    # Persisted-parameter round-trip = 0.0 diff
    rng = np.random.default_rng(77)
    sm = rng.uniform(0.1, 0.4, yrs.size)
    fit_r = fit_and_eval_pentad_soil_moisture_percentiles(yrs, pts, sm)
    re_pct = eval_pentad_percentiles_from_persisted_params(pts, sm, fit_r["ref_params"])
    assert np.nanmax(np.abs(fit_r["percentiles"] - re_pct)) == pytest.approx(
        0.0, abs=1e-12
    )

    # Out-of-range percentile rejected
    with pytest.raises(ValueError, match="\\[0, 100\\]"):
        detect_ford_labosier_flash_drought(
            np.array([2023, 2023]),
            np.array([30, 31]),
            np.array([50.0, 105.0]),
            depth_method_id="FORD_LABOSIER_2017_SURFACE_0_7CM",
        )

    # Non-consecutive pentads MUST NOT trigger onset
    non_consec = detect_ford_labosier_flash_drought(
        np.array([2023, 2023, 2023]),
        np.array([30, 35, 36]),
        np.array([50.0, 15.0, 12.0]),
        depth_method_id="FORD_LABOSIER_2017_SURFACE_0_7CM",
    )
    assert non_consec["event_count"] == 0

    # Distinct region_id -> distinct event_id
    y_e = np.full(5, 2023, dtype=np.int32)
    p_e = np.arange(30, 35, dtype=np.int32)
    v_e = np.array([50.0, 15.0, 12.0, 10.0, 30.0])
    e1 = detect_ford_labosier_flash_drought(
        y_e,
        p_e,
        v_e,
        depth_method_id="FORD_LABOSIER_2017_SURFACE_0_7CM",
        region_id="R1",
    )
    e2 = detect_ford_labosier_flash_drought(
        y_e,
        p_e,
        v_e,
        depth_method_id="FORD_LABOSIER_2017_SURFACE_0_7CM",
        region_id="R2",
    )
    assert e1["events"][0]["event_id"] != e2["events"][0]["event_id"]

    # Atomic CDS lock fails closed if lock already exists
    lock = tmp_path / ".active_cds.lock"
    acquire_atomic_cds_lock(lock, {"req": "1"})
    with pytest.raises(ActiveCDSLockError):
        acquire_atomic_cds_lock(lock, {"req": "2"})
    release_atomic_cds_lock(lock)

    # Cell-level root-zone computed BEFORE spatial mean
    s1 = np.array([[0.2, np.nan]])
    s2 = np.array([[0.3, 0.3]])
    s3 = np.array([[0.4, 0.4]])
    rz_mean = compute_cell_rootzone_then_spatial_mean(s1, s2, s3)
    assert rz_mean[0] == pytest.approx(0.07 * 0.2 + 0.21 * 0.3 + 0.72 * 0.4)
