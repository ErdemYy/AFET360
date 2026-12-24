"""DROUGHT-2 Scientific, API & Migration Tests (is_synthetic=True for all test series)."""

from __future__ import annotations

import math
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
import numpy as np
from sqlalchemy.exc import OperationalError

from afet360_api.drought.meteorological_drought import (
    ERA5L_PRCP_BASELINE_ID,
    build_frozen_baseline_artifact,
    classify_spi_severity,
    compute_empirical_gringorten_spi,
    compute_precipitation_anomalies,
    compute_rolling_precipitation_sums,
    compute_spi_from_params,
    compute_spi_series_leakage_free,
    detect_spi_episodes,
    evaluate_gamma_fit_qa,
    evaluate_met5_cdd_integration,
    fit_calendar_month_gamma_params,
    fit_gamma_mle,
    gringorten_plotting_positions,
    summarize_spatial_spi_coverage,
)
from afet360_api.drought.routes import router as drought_router
from afet360_api.operational.routes import operational_connection


class _FakeMappings:
    def __init__(self, rows: list[dict[str, object]]) -> None:
        self._rows = rows

    def first(self) -> dict[str, object] | None:
        return self._rows[0] if self._rows else None

    def __iter__(self):
        return iter(self._rows)


class _FakeResult:
    def __init__(
        self, scalar: int = 0, rows: list[dict[str, object]] | None = None
    ) -> None:
        self._scalar = scalar
        self._rows = rows or []

    def scalar_one(self) -> int:
        return self._scalar

    def mappings(self) -> _FakeMappings:
        return _FakeMappings(self._rows)


class _EmptyConn:
    async def execute(self, stmt, params=None):
        return _FakeResult(scalar=0, rows=[])


class _FailingConn:
    async def execute(self, stmt, params=None):
        raise OperationalError("SELECT 1", {}, Exception("db down"))


def test_dr2_gamma_mle_degeneracy_mixed_zero_and_finite_tail_clipping() -> None:
    # Constant & all-zero & insufficient positive samples (is_synthetic=True)
    assert fit_gamma_mle([12.0] * 25)["status"] == "CONSTANT_POSITIVE_SERIES"
    assert (
        fit_gamma_mle([10.0, 20.0, 30.0])["status"] == "INSUFFICIENT_POSITIVE_SAMPLES"
    )
    all_zero = fit_calendar_month_gamma_params([0.0] * 30)
    assert all_zero["fit_valid"] is False
    assert all_zero["status"] == "ALL_ZERO_SERIES"

    # Mixed zero precipitation q + Gamma MLE on synthetic 30-year month sample
    syn_sample = [0.0] * 6 + [5.0 + i * 2.5 for i in range(24)]
    params = fit_calendar_month_gamma_params(syn_sample)
    assert params["fit_valid"] is True
    assert abs(params["zero_probability_q"] - 0.2) < 1e-9

    # Zero value -> H(0) = q = 0.2 -> finite negative SPI
    res_zero = compute_spi_from_params(0.0, params)
    assert res_zero["status"] == "VALID"
    assert math.isfinite(res_zero["spi"]) and res_zero["spi"] < 0.0

    # Extreme tail probability -> finite SPI without arbitrary [-3, 3] clamp
    res_extreme = compute_spi_from_params(1e9, params)
    assert res_extreme["was_clipped"] is True
    assert math.isfinite(res_extreme["spi"]) and res_extreme["spi"] > 3.0

    # Invalid fit -> WITHHELD_INVALID_FIT
    assert compute_spi_from_params(10.0, all_zero)["status"] == "WITHHELD_INVALID_FIT"


def test_dr2_gringorten_ties_and_fit_qa() -> None:
    ties = [10.0, 20.0, 20.0, 40.0]
    probs = gringorten_plotting_positions(ties)
    assert probs[1] == probs[2]
    assert probs[0] < probs[1] < probs[3]
    emp_spi = compute_empirical_gringorten_spi(ties)
    assert all(math.isfinite(v) for v in emp_spi)

    syn = [5.0 + (i * 3.1) for i in range(30)]
    params = fit_calendar_month_gamma_params(syn)
    qa = evaluate_gamma_fit_qa(syn, params)
    assert qa["parameter_estimation_affects_ks_pvalue"] is True
    assert qa["ks_max_deviation"] is not None and 0.0 <= qa["ks_max_deviation"] <= 1.0


def test_dr2_rolling_no_zero_fill_warmup_spi24_and_leakage_separation() -> None:
    # 1989..2025 = 444 months synthetic monthly precip with distinct Jan vs Jul climatology
    ym_list = [(y, m) for y in range(1989, 2026) for m in range(1, 13)]
    vals = np.array(
        [
            100.0 + (y - 1989) * 1.1 if m == 1 else 15.0 + (y - 1989) * 0.4 + m
            for y, m in ym_list
        ],
        dtype=np.float64,
    )
    # Introduce 1 missing month at 2010-06 -> SPI-24 must be NaN for 24 months starting 2010-06
    miss_idx = ym_list.index((2010, 6))
    vals_with_gap = vals.copy()
    vals_with_gap[miss_idx] = np.nan

    r24 = compute_rolling_precipitation_sums(vals_with_gap, 24)
    # 1991-01 (index 24) uses 1989-02..1991-01 warm-up -> valid!
    idx_1991_01 = ym_list.index((1991, 1))
    assert math.isfinite(float(r24[idx_1991_01]))
    # 2010-06 must be NaN (never zero-filled)
    assert not math.isfinite(float(r24[miss_idx]))

    r1 = compute_rolling_precipitation_sums(vals, 1)
    spi_res = compute_spi_series_leakage_free(ym_list, r1.tolist())
    tags = {s["year"]: s["period_tag"] for s in spi_res["series"]}
    assert tags[1989] == "WARMUP_CONTEXT_ONLY"
    assert tags[2005] == "IN_SAMPLE_CLIMATOLOGY"
    assert tags[2023] == "OUT_OF_REFERENCE_APPLICATION"

    # Zero-mean reference -> percent_of_normal must be None (no division by zero)
    zero_series = [0.0 if m == 8 else 20.0 for _, m in ym_list]
    anoms = compute_precipitation_anomalies(ym_list, zero_series)
    aug_2022 = next(a for a in anoms if a["year"] == 2022 and a["month"] == 8)
    assert aug_2022["percent_of_normal"] is None


def test_dr2_severity_boundaries_episodes_dual_denominators_and_freeze() -> None:
    assert classify_spi_severity(None) == "UNCLASSIFIED_INSUFFICIENT_DATA"
    assert classify_spi_severity(-1.0) == "MODERATELY_DRY"
    assert classify_spi_severity(-1.5) == "SEVERELY_DRY"
    assert classify_spi_severity(-2.0) == "EXTREMELY_DRY"
    assert classify_spi_severity(-0.9999) == "NEAR_NORMAL"
    assert classify_spi_severity(2.0) == "EXTREMELY_WET"

    # Episode censoring & missing-data interruption
    yms = [(2021, m) for m in range(1, 8)]
    spis: list[float | None] = [-0.5, -1.2, -1.8, None, -0.8, -1.4, 0.2]
    eps = detect_spi_episodes(
        yms, spis, entity_type="CELL", entity_id="c1", window_months=3
    )
    assert len(eps) == 2
    assert eps[0]["left_censored"] is True
    assert eps[0]["missing_data_interrupted"] is True
    assert eps[0]["recovery_confirmed"] is False
    assert eps[1]["recovery_confirmed"] is True
    assert eps[1]["episode_category"] == "RESEARCH_INDICATOR_EPISODE"

    # Dual denominator separation
    cov = summarize_spatial_spi_coverage(
        [100.0, 100.0], [-1.5, None], total_target_area_km2=250.0
    )
    assert cov["valid_data_area_km2"] == 100.0
    assert cov["dry_pct_of_total_target_area"] == 40.0
    assert cov["dry_pct_of_valid_data_area"] == 100.0

    # Baseline freeze artifact determinism
    art = build_frozen_baseline_artifact(
        source_revision="rev1",
        file_manifest_sha256={"p1": "a" * 64},
        grid_fingerprint="b" * 64,
        eligible_cells_count=8258,
        excluded_cells_count=355,
        parameter_payload={"k": 1},
    )
    assert art["baseline_id"] == ERA5L_PRCP_BASELINE_ID
    assert art["baseline_frozen"] is True
    assert art["global_system_baseline_frozen"] is False
    assert art["met3_daily_era5_merged"] is False

    # MET-5 CDD/CWD withheld when strict daily windows insufficient
    assert evaluate_met5_cdd_integration("TU001", 0)["status"] == "WITHHELD"


def test_dr2_20_new_meteorological_apis_empty_503_and_migration_chain() -> None:
    app = FastAPI()
    app.include_router(drought_router)

    async def _empty_dep():
        yield _EmptyConn()

    app.dependency_overrides[operational_connection] = _empty_dep
    client = TestClient(app)

    dr2_routes = [
        "/api/v1/drought/meteorological/overview",
        "/api/v1/drought/meteorological/definitions",
        "/api/v1/drought/meteorological/spi",
        "/api/v1/drought/meteorological/spi/timeseries",
        "/api/v1/drought/meteorological/spi/assets",
        "/api/v1/drought/meteorological/spi/coverage",
        "/api/v1/drought/meteorological/anomalies",
        "/api/v1/drought/meteorological/percentiles",
        "/api/v1/drought/meteorological/deficits",
        "/api/v1/drought/meteorological/episodes",
        "/api/v1/drought/meteorological/provinces",
        "/api/v1/drought/meteorological/basins",
        "/api/v1/drought/meteorological/severity",
        "/api/v1/drought/meteorological/area-summary",
        "/api/v1/drought/meteorological/baselines",
        "/api/v1/drought/meteorological/fit-quality",
        "/api/v1/drought/meteorological/comparisons",
        "/api/v1/drought/meteorological/limitations",
        "/api/v1/drought/meteorological/map/layers",
    ]
    for path in dr2_routes:
        resp = client.get(path)
        assert resp.status_code == 200, f"{path} failed: {resp.text}"
        assert resp.json()["database_status"] == "CONNECTED_EMPTY"

    # Detail route returns 404 on empty DB
    assert (
        client.get("/api/v1/drought/meteorological/episodes/nonexistent").status_code
        == 404
    )

    # Verify total /api/v1/drought GET routes = 53 (33 existing + 20 new)
    get_routes = [
        r.path
        for r in app.routes
        if hasattr(r, "methods")
        and "GET" in r.methods
        and r.path.startswith("/api/v1/drought")
    ]
    assert len(get_routes) >= 53

    # 503 on DB unavailable
    async def _fail_dep():
        yield _FailingConn()

    app.dependency_overrides[operational_connection] = _fail_dep
    assert client.get("/api/v1/drought/meteorological/overview").status_code == 503

    # Migration chain & zero BYTEA
    mig_py = Path(
        "infrastructure/alembic/versions/dr_0003_meteorological_drought.py"
    ).read_text(encoding="utf-8")
    mig_sql = Path(
        "infrastructure/alembic/versions/dr_0003_meteorological_drought.sql"
    ).read_text(encoding="utf-8")
    assert 'revision = "dr_0003_meteorological_drought"' in mig_py
    assert 'down_revision = "dr_0002_national_data"' in mig_py
    non_comment_sql = "\n".join(
        ln for ln in mig_sql.splitlines() if not ln.lstrip().startswith("--")
    )
    assert "BYTEA" not in non_comment_sql.upper()
    assert "GRANT SELECT ON" in mig_sql
