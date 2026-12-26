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
    detect_ford_labosier_flash_drought,
    evaluate_compound_drought_state,
    fit_and_eval_pentad_soil_moisture_percentiles,
    normalize_indicator_sign,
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

    # Verify exact OpenAPI GET route count (126 prior + 20 DROUGHT-7 = 146)
    schema = app.openapi()
    drought_get_paths = [
        p
        for p, ops in schema["paths"].items()
        if p.startswith("/api/v1/drought") and "get" in ops
    ]
    assert len(drought_get_paths) == 146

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
