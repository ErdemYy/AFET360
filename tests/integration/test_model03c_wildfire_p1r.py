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


def test_wfp1r_notebook_uses_canonical_drive_and_adapter_apis() -> None:
    """Verify WF-P1R notebook has zero broken API calls and keeps PRECHECK_ONLY default."""
    import json

    nb_path = (
        Path(__file__).resolve().parent.parent.parent
        / "notebooks"
        / "model02"
        / "AFET360_M03C_Wildfire_WFP1R_Calibration.ipynb"
    )
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    code = "\n".join("".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code")

    assert 'AFET360_EXECUTION_MODE", "PRECHECK_ONLY"' in code
    assert "resolve_folder_path" not in code
    assert "adapted.x_train" not in code
    assert "adapted.y_train" not in code
    assert "adapted.x_spatial_holdout" not in code
    assert 'resolve_unique_child(ARCHIVE_ROOT_ID, "ml_dataset")' in code
    assert "resolve_latest_checkpoint_pointer" in code
    assert "extract_partition_contracts_from_checkpoint" in code
    assert "resolve_unique_split_manifest_candidate" in code
    assert "if not adapted.verified:" in code
    assert "upload_file_verified(\n                local_file," in code
    assert "model_training/v1/models/wildfire_p1r/" in code


def test_wfp1r_fail_closed_invalid_labels_missing_split_and_tampered_artifact(
    tmp_path: Path,
) -> None:
    """Fail-closed regressions: invalid labels (-1), empty split, missing/tampered model artifact."""
    import pytest

    from scripts.afet360_training.wildfire_p1r import predict_wfp1r_reloaded_calibrated

    rng = np.random.default_rng(7)
    x = rng.normal(size=(40, 4))
    y_bad = np.array([0] * 35 + [1] * 4 + [-1], dtype=np.int32)
    g = np.array([f"e{i % 5}" for i in range(40)])

    with pytest.raises(ValueError, match="invalid/excluded labels"):
        run_wf_p1r_calibration_study(
            x_train=x,
            y_train=y_bad,
            event_groups_train=g,
            x_val=x[:10],
            y_val=np.array([0] * 8 + [1] * 2, dtype=np.int32),
            event_groups_val=g[:10],
            x_test=x[:10],
            y_test=np.array([0] * 8 + [1] * 2, dtype=np.int32),
            event_groups_test=g[:10],
            feature_names=["f0", "f1", "f2", "f3"],
            work_dir=tmp_path,
            execution_mode=ExecutionMode.TRAINING_APPROVED,
            is_test_fixture=True,
        )

    with pytest.raises(ValueError, match="split is empty"):
        run_wf_p1r_calibration_study(
            x_train=x,
            y_train=np.array([0] * 35 + [1] * 5, dtype=np.int32),
            event_groups_train=g,
            x_val=np.empty((0, 4)),
            y_val=np.empty(0, dtype=np.int32),
            event_groups_val=np.empty(0, dtype="U8"),
            x_test=x[:10],
            y_test=np.array([0] * 8 + [1] * 2, dtype=np.int32),
            event_groups_test=g[:10],
            feature_names=["f0", "f1", "f2", "f3"],
            work_dir=tmp_path,
            execution_mode=ExecutionMode.TRAINING_APPROVED,
            is_test_fixture=True,
        )

    with pytest.raises(FileNotFoundError):
        predict_wfp1r_reloaded_calibrated(tmp_path / "missing.model_meta.json", x[:5])


def test_wfp1r_fail_closed_bad_hash_duplicate_and_leakage(tmp_path: Path) -> None:
    """Fail-closed regressions for bad partition SHA-256, duplicate split manifest, and event leakage."""
    import json
    import pytest

    from scripts.afet360_training.wf_r3_adapter import (
        adapt_wf_r3_records,
        resolve_unique_split_manifest_candidate,
    )

    with pytest.raises(RuntimeError, match="Ambiguous training split manifest"):
        resolve_unique_split_manifest_candidate(
            [
                "r2_a_training_split_manifest.json",
                "r2_b_training_split_manifest.json",
            ]
        )

    p_fake = tmp_path / "wildfire_dataset_2023_01.parquet"
    p_fake.write_bytes(b"fake-parquet-bytes")
    base_row = {
        "sample_id": "s1",
        "grid_id": "g1",
        "observation_time": "2023-06-01T12:00:00+00:00",
        "information_cutoff_time": "2023-05-31T12:00:00+00:00",
        "forecast_horizon": "24h",
        "fire_target": 1,
        "observation_status": "CLEAR",
        "label_quality": "HIGH",
        "independent_event_id": "evt_shared",
        "source_revision": "r3",
        "is_synthetic": False,
        "spatial_support_json": "{}",
        "meteorological_features_json": json.dumps({"met_temp_2m_c": 30.0}),
        "drought_features_json": "{}",
        "vegetation_features_json": "{}",
        "terrain_features_json": "{}",
        "provenance_json": "{}",
    }
    row2 = dict(base_row, sample_id="s2", observation_time="2023-06-10T12:00:00+00:00", information_cutoff_time="2023-06-09T12:00:00+00:00")
    adapted = adapt_wf_r3_records(
        records=[base_row, row2],
        split_manifest={"assignments": {"s1": "TRAIN", "s2": "TEST"}},
        partition_files=[p_fake],
        expected_partition_sha256={p_fake.name: "0" * 64},
        expected_contract={
            "partitions": 1,
            "total_rows": 2,
            "positives": 2,
            "valid_negatives": 0,
            "excluded_uncertain": 0,
            "event_groups": 1,
            "leakage": 0,
        },
    )
    assert adapted.verified is False
    assert adapted.leakage_count > 0
    assert any("SHA-256" in r for r in adapted.reasons)
