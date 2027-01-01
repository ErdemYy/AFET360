"""Offline CI-safe integration tests for MODEL-03C WF-P1R wildfire improvement & calibration."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import zipfile

import numpy as np

from scripts.afet360_training.contracts import ExecutionMode
from scripts.afet360_training.wildfire_p1r import (
    WF_P1_HISTORICAL_REFERENCE,
    apply_isotonic_pav_calibrator,
    apply_platt_sigmoid_calibrator,
    apply_prior_odds_correction,
    fit_isotonic_pav_calibrator,
    fit_platt_sigmoid_calibrator,
    make_event_grouped_folds,
    run_wf_p1r_calibration_study,
)


def test_prior_odds_correction_recovers_true_prevalence() -> None:
    # Balanced sampling (pi_s=0.5) predicting 0.5 must map back to true prevalence pi_t=0.004
    p_adj = apply_prior_odds_correction(
        np.array([0.5]), sampled_prevalence=0.5, true_prevalence=0.004
    )
    assert abs(float(p_adj[0]) - 0.004) < 1e-9


def test_platt_and_isotonic_calibrators_are_monotone_and_bounded() -> None:
    rng = np.random.default_rng(11)
    raw = rng.uniform(0.05, 0.95, size=400)
    y = (rng.uniform(0.0, 1.0, size=400) < (0.02 + 0.15 * raw)).astype(np.int32)

    a, b = fit_platt_sigmoid_calibrator(raw, y)
    p_platt = apply_platt_sigmoid_calibrator(raw, a, b)
    assert np.all((p_platt >= 0.0) & (p_platt <= 1.0))

    xk, yk = fit_isotonic_pav_calibrator(raw, y)
    assert np.all(np.diff(yk) >= -1e-12)
    p_iso = apply_isotonic_pav_calibrator(raw, xk, yk)
    assert np.all((p_iso >= 0.0) & (p_iso <= 1.0))


def test_event_grouped_folds_have_zero_event_leakage() -> None:
    groups = np.array([f"ev_{i % 20}" for i in range(200)])
    y = np.array([1 if i % 5 == 0 else 0 for i in range(200)], dtype=np.int32)
    folds = make_event_grouped_folds(groups, y, n_folds=5)
    # Every positive event group must appear in strictly ONE fold
    for g in set(groups[y == 1]):
        assert len(set(folds[(groups == g) & (y == 1)])) == 1


def test_wf_p1r_precheck_only_and_end_to_end_roundtrip_parity(tmp_path: Path) -> None:
    rng = np.random.default_rng(42)
    n_tr, n_va, n_te, n_sp = 600, 200, 200, 150
    x_tr = rng.normal(0.0, 1.0, size=(n_tr, 6))
    y_tr = (
        rng.uniform(0, 1, size=n_tr) < 1.0 / (1.0 + np.exp(-(x_tr[:, 0] * 1.2 - 3.0)))
    ).astype(np.int32)
    g_tr = np.array([f"tr_ev_{i % 25}" for i in range(n_tr)])

    x_va = rng.normal(0.0, 1.0, size=(n_va, 6))
    y_va = (
        rng.uniform(0, 1, size=n_va) < 1.0 / (1.0 + np.exp(-(x_va[:, 0] * 1.2 - 3.0)))
    ).astype(np.int32)
    g_va = np.array([f"va_ev_{i % 10}" for i in range(n_va)])

    x_te = rng.normal(0.0, 1.0, size=(n_te, 6))
    y_te = (
        rng.uniform(0, 1, size=n_te) < 1.0 / (1.0 + np.exp(-(x_te[:, 0] * 1.2 - 3.0)))
    ).astype(np.int32)
    g_te = np.array([f"te_ev_{i % 10}" for i in range(n_te)])

    x_sp = rng.normal(0.0, 1.0, size=(n_sp, 6))
    y_sp = (
        rng.uniform(0, 1, size=n_sp) < 1.0 / (1.0 + np.exp(-(x_sp[:, 0] * 1.2 - 3.0)))
    ).astype(np.int32)
    g_sp = np.array([f"sp_ev_{i % 8}" for i in range(n_sp)])

    # Precheck-only stops cleanly
    pre = run_wf_p1r_calibration_study(
        x_train=x_tr,
        y_train=y_tr,
        event_groups_train=g_tr,
        x_val=x_va,
        y_val=y_va,
        event_groups_val=g_va,
        x_test=x_te,
        y_test=y_te,
        event_groups_test=g_te,
        feature_names=[f"f{i}" for i in range(6)],
        work_dir=tmp_path / "work",
        execution_mode=ExecutionMode.PRECHECK_ONLY,
        is_test_fixture=True,
    )
    assert pre["status"] == "PRECHECK_ONLY_NO_EXECUTION"
    assert pre["wf_p1_reference"]["run_id"] == WF_P1_HISTORICAL_REFERENCE["run_id"]

    # End-to-end fixture run verifies calibration, parity <= 1e-6, and all boundaries
    res = run_wf_p1r_calibration_study(
        x_train=x_tr,
        y_train=y_tr,
        event_groups_train=g_tr,
        x_val=x_va,
        y_val=y_va,
        event_groups_val=g_va,
        x_test=x_te,
        y_test=y_te,
        event_groups_test=g_te,
        x_spatial=x_sp,
        y_spatial=y_sp,
        event_groups_spatial=g_sp,
        feature_names=[f"f{i}" for i in range(6)],
        work_dir=tmp_path / "work",
        execution_mode=ExecutionMode.TRAINING_APPROVED,
        random_seed=42,
        max_cpu_threads=2,
        is_test_fixture=True,
    )
    assert res["status"] == "COMPLETED_TEST_FIXTURE"
    assert len(res["artifact_sha256"]) == 64
    assert res["roundtrip_max_abs_diff"] <= 1e-6
    assert res["peak_rss_mib"] > 0.0

    bounds = res["study_report"]["scientific_boundaries"]
    assert bounds["wf_p1_preserved_untouched"] is True
    assert bounds["synthetic_fire_records_generated"] == 0
    assert bounds["lightgbm_blocked"] is True
    assert bounds["operational_calibration_status"] == "NOT_CALIBRATED"
    assert bounds["forecast_active"] is False
    assert bounds["official_warning"] is False
    assert bounds["era5_reanalysis_is_operational_nwp"] is False


def test_source_bundle_isolated_subprocess_without_backend_api(tmp_path: Path) -> None:
    """Verify the Kaggle source bundle ZIP imports cleanly in an isolated Python (-I)
    process where neither repo root nor apps/api (afet360_api) is on sys.path.
    """
    bundle_zip = (
        Path(__file__).resolve().parent.parent.parent
        / "notebooks"
        / "model02"
        / "afet360_model02_source_bundle.zip"
    )
    assert bundle_zip.is_file()
    extract_dir = tmp_path / "bundle"
    with zipfile.ZipFile(bundle_zip, "r") as zf:
        zf.extractall(extract_dir)

    script = (
        "import sys\n"
        f"sys.path.insert(0, {str(extract_dir)!r})\n"
        "from afet360_training.security import assert_no_forbidden_packages, check_python_compatibility\n"
        "assert_no_forbidden_packages(['numpy', 'scikit-learn'])\n"
        "import afet360_training.drive_client\n"
        "import afet360_training.wf_r3_adapter\n"
        "import afet360_training.wildfire_p1r\n"
        "assert 'afet360_api' not in sys.modules\n"
        "try:\n"
        "    import afet360_training.tsunami_physical\n"
        "    raise AssertionError('Expected ModuleNotFoundError for afet360_api')\n"
        "except ModuleNotFoundError as exc:\n"
        "    assert 'afet360_api' in str(exc)\n"
        "print('ISOLATED_BUNDLE_OK')\n"
    )
    proc = subprocess.run(
        [sys.executable, "-I", "-c", script],
        cwd=str(tmp_path),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"Isolated bundle import failed: {proc.stderr}"
    assert "ISOLATED_BUNDLE_OK" in proc.stdout
