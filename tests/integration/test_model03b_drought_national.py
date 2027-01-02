"""Offline CI-safe integration tests for MODEL-03B DR-P2 national drought expansion engine."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from scripts.afet360_training.contracts import ExecutionMode
from scripts.afet360_training.drought_national import (
    compute_gaussian_crps,
    fit_train_only_standardized_index,
    run_dr_p2_national_training,
)


def _make_ym_1989_2025() -> np.ndarray:
    return np.array(
        [f"{yr:04d}-{m:02d}" for yr in range(1989, 2026) for m in range(1, 13)],
        dtype="U7",
    )


def test_train_only_index_refit_has_zero_future_distribution_leakage() -> None:
    """Perturbing 2016-2025 raw data must have ZERO effect on 1991-2015 fitted SPI values."""
    ym = _make_ym_1989_2025()
    rng = np.random.default_rng(7)
    raw_a = rng.gamma(shape=2.5, scale=20.0, size=(len(ym), 3))
    raw_b = raw_a.copy()
    # Massively perturb 2016..2025 (indices >= 27*12 = 324)
    raw_b[324:, :] *= 5.0

    spi_a = fit_train_only_standardized_index(raw_a, ym, scale_k=3)
    spi_b = fit_train_only_standardized_index(raw_b, ym, scale_k=3)
    # 1991..2015 indices [24:324] must be bit-identical
    assert np.allclose(spi_a[24:324], spi_b[24:324], atol=1e-12, equal_nan=True)
    assert np.all(np.isfinite(spi_a[24:]))
    assert float(np.max(np.abs(spi_a[24:]))) <= 3.5


def test_gaussian_crps_proper_scoring_property() -> None:
    y = np.array([0.0, -1.5, 1.2, -0.4], dtype=np.float64)
    crps_good = compute_gaussian_crps(y, y, sigma=0.5)
    crps_bad = compute_gaussian_crps(y, y + 2.0, sigma=0.5)
    assert crps_good >= 0.0
    assert crps_good < crps_bad


def test_dr_p2_precheck_only_blocks_execution(tmp_path: Path) -> None:
    res = run_dr_p2_national_training(
        work_dir=tmp_path / "work",
        execution_mode=ExecutionMode.PRECHECK_ONLY,
        is_test_fixture=True,
    )
    assert res["status"] == "PRECHECK_ONLY_NO_EXECUTION"
    assert res["lightgbm_blocked"] is True
    assert res["forecast_active"] is False
    assert res["official_warning"] is False


def test_dr_p2_end_to_end_embargo_backtest_and_roundtrip_parity(tmp_path: Path) -> None:
    ym = _make_ym_1989_2025()
    rng = np.random.default_rng(42)
    n_t = len(ym)
    n_u = 6
    # Generate correlated AR(1) standardized drought series across 3 provinces + 3 basins
    spi3 = np.zeros((n_t, n_u), dtype=np.float32)
    for t in range(1, n_t):
        spi3[t] = 0.72 * spi3[t - 1] + rng.normal(0.0, 0.55, size=n_u)
    spi3 = np.clip(spi3, -3.0, 3.0)

    ds_path = tmp_path / "synth_drp2.npz"
    np.savez(
        ds_path,
        ym=ym,
        unit_ids=np.array(
            ["TR-01", "TR-02", "TR-03", "2060000360", "2060001220", "2060001230"],
            dtype="U16",
        ),
        unit_types=np.array(
            ["PROVINCE", "PROVINCE", "PROVINCE", "BASIN", "BASIN", "BASIN"], dtype="U12"
        ),
        unit_areas_km2=np.array([1000.0] * n_u, dtype=np.float64),
        **{"SPI-3": spi3},
    )

    res = run_dr_p2_national_training(
        work_dir=tmp_path / "work",
        dataset_npz_path=ds_path,
        execution_mode=ExecutionMode.TRAINING_APPROVED,
        random_seed=42,
        max_cpu_threads=2,
        is_test_fixture=True,
    )
    assert res["status"] == "COMPLETED_TEST_FIXTURE"
    assert len(res["artifact_sha256"]) == 64
    assert res["roundtrip_max_abs_diff"] <= 1e-6
    assert res["peak_rss_mib"] > 0.0

    # Verify embargo >= max(L, k-1) across all 4 horizons for SPI-3 (k=3)
    table = res["compact_results_table"]
    assert len(table) == 4
    emb_by_h = {int(r["horizon_months"]): int(r["embargo_months"]) for r in table}
    assert emb_by_h == {1: 2, 2: 2, 3: 3, 6: 6}

    # Verify rolling-origin backtesting ran for 5 origins (2016..2020)
    assert len(res["rolling_origin_backtest"]["SPI-3_L1"]) == 5
    assert len(res["rolling_origin_backtest"]["SPI-3_L3"]) == 5

    bounds = res["study_report"]["scientific_boundaries"]
    assert bounds["dr_p1_preserved"] is True
    assert bounds["lightgbm_blocked"] is True
    assert bounds["calibration_status"] == "NOT_CALIBRATED"
    assert bounds["forecast_active"] is False
    assert bounds["official_warning"] is False
