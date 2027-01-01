"""Targeted integration, security, and offline notebook smoke tests for AFET360 MODEL-02."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from afet360_training.contracts import (  # noqa: E402
    ExecutionMode,
    GoogleDriveLayout,
    ModelLifecycleStatus,
    ResourceUsageReport,
    ScientificBoundaryGuard,
)
from afet360_training.engine import HazardTrainingRunner, KaggleTimeGuard  # noqa: E402
from afet360_training.metrics import (  # noqa: E402
    classification_summary,
    crps_gaussian,
    evaluate_baseline_beat,
    mae,
    msess,
    pu_metrics,
    rmse,
)
from afet360_training.registry import (  # noqa: E402
    DATA_REALITY_SNAPSHOT,
    PRODUCT_REGISTRY,
    evaluate_product_readiness,
)
from afet360_training.security import (  # noqa: E402
    RunLock,
    SafeArtifactStore,
    assert_no_forbidden_packages,
    compute_sha256,
    mask_secrets,
)
from afet360_training.splits import (  # noqa: E402
    FoldStandardScaler,
    chronological_split_with_embargo,
    spatial_block_kfold,
    verify_zero_leakage,
)


def test_data_reality_and_readiness_gates() -> None:
    assert DATA_REALITY_SNAPSHOT["glo30_verified_tiles"] == 114
    assert DATA_REALITY_SNAPSHOT["glo30_full_provinces"] == 76
    assert DATA_REALITY_SNAPSHOT["glo30_partial_provinces"] == 5
    assert DATA_REALITY_SNAPSHOT["glo30_missing_provinces"] == 0
    assert DATA_REALITY_SNAPSHOT["era5_daily_completed_packages"] == 4
    assert DATA_REALITY_SNAPSHOT["viirs_verified_pairs"] == 8189
    assert DATA_REALITY_SNAPSHOT["wf_dataset_r3_total_rows"] == 227168

    assert evaluate_product_readiness("DR-P1").allowed_to_train is True
    assert evaluate_product_readiness("WF-P1", drive_manifest_verified=False).allowed_to_train is False
    assert evaluate_product_readiness("WF-P1", drive_manifest_verified=True).allowed_to_train is True
    assert evaluate_product_readiness("MET-P1", era5_daily_completed=2).allowed_to_train is False
    assert evaluate_product_readiness("MET-P1", era5_daily_completed=105).allowed_to_train is True
    assert evaluate_product_readiness("FL-P1", flood_labels_verified=False).allowed_to_train is False


def test_security_gates_drive_readonly_and_safe_serialization(tmp_path: Path) -> None:
    ScientificBoundaryGuard().assert_safe()
    with pytest.raises(RuntimeError, match="lightgbm"):
        assert_no_forbidden_packages(["scikit-learn", "lightgbm==4.5.0"])

    masked = mask_secrets("token=ya29.secret_value_123456 and GOCSPX-abcdef123456")
    assert "ya29." not in masked
    assert "GOCSPX-" not in masked

    layout = GoogleDriveLayout()
    with pytest.raises(PermissionError):
        layout.assert_writable("AFET360_Cloud_Outputs/production/wildfire.parquet")
    with pytest.raises(PermissionError):
        layout.assert_writable("AFET360_Cloud_Outputs/ml_dataset/v1/part0.parquet")
    layout.assert_writable(layout.hazard_path("models", "drought", "dr-p1-run1"))

    lock = RunLock(tmp_path / "locks", "dr_p1")
    lock.acquire("run-1")
    with pytest.raises(RuntimeError, match="Duplicate concurrent run"):
        lock.acquire("run-2")
    lock.release()

    npz_path = tmp_path / "model.npz"
    sha = SafeArtifactStore.save_npz({"weights": np.array([1.0, 2.0])}, npz_path)
    loaded = SafeArtifactStore.load_npz(npz_path, expected_sha256=sha)
    assert np.allclose(loaded["weights"], np.array([1.0, 2.0]))


def test_splits_embargo_zero_leakage_and_fold_scaler() -> None:
    ts = np.arange(1, 101)
    splits = chronological_split_with_embargo(ts, train_end=60, val_end=80, embargo_steps=3)
    report = verify_zero_leakage(splits, timestamps=ts)
    assert report["index_leakage"] == 0
    assert int(np.min(ts[splits.val])) == 64
    assert int(np.min(ts[splits.test])) == 84

    x = np.linspace(0.0, 25000.0, 50)
    y = np.linspace(0.0, 25000.0, 50)
    folds = spatial_block_kfold(x, y, block_size_m=5000.0, n_splits=5, seed=42)
    assert len(folds) == 5
    for tr, va in folds:
        assert len(set(tr.tolist()).intersection(set(va.tolist()))) == 0

    scaler = FoldStandardScaler().fit(np.array([[1.0, 10.0], [3.0, 20.0]], dtype=np.float64))
    out = scaler.transform(np.array([[2.0, np.nan]], dtype=np.float64))
    assert np.allclose(out, np.array([[0.0, 0.0]]))


def test_metrics_baseline_beat_and_fixture_isolation(tmp_path: Path) -> None:
    y_true = np.array([0.0, 1.0, 2.0, 3.0], dtype=np.float64)
    y_pred = np.array([0.1, 0.9, 2.1, 2.9], dtype=np.float64)
    y_ref = np.array([1.5, 1.5, 1.5, 1.5], dtype=np.float64)
    assert rmse(y_true, y_pred) < rmse(y_true, y_ref)
    assert mae(y_true, y_pred) < mae(y_true, y_ref)
    assert msess(y_true, y_pred, y_ref) > 0.9
    assert crps_gaussian(y_true, y_pred, np.full_like(y_true, 0.2)) > 0.0

    cls = classification_summary(
        np.array([0, 0, 1, 1], dtype=np.int64),
        np.array([0.1, 0.2, 0.8, 0.9], dtype=np.float64),
    )
    assert cls["pr_auc"] == pytest.approx(1.0)
    assert cls["roc_auc"] == pytest.approx(1.0)

    pu = pu_metrics(
        np.array([False, False, True, True, False], dtype=np.bool_),
        np.array([0.1, 0.2, 0.9, 0.8, 0.3], dtype=np.float64),
        top_fraction=0.4,
    )
    assert pu["pu_recall"] == pytest.approx(1.0)

    failed_gate = evaluate_baseline_beat("pr_auc", 0.50, 0.45, higher_is_better=True)
    assert failed_gate.passed is False

    runner = HazardTrainingRunner(tmp_path)
    manifest, _card = runner.register_experiment_result(
        run_id="fixture-run-1",
        product_id="DR-P1",
        algorithm_name="persistence",
        input_manifest_id="fixture-manifest",
        random_seed=42,
        model_arrays={"coef": np.array([0.5])},
        metrics={"rmse": 0.1},
        baseline_beat=evaluate_baseline_beat("rmse", 0.2, 0.1, higher_is_better=False),
        resource_usage=ResourceUsageReport(1.0, 64.0, 2, False),
        is_test_fixture=True,
    )
    assert manifest.lifecycle_status == ModelLifecycleStatus.NOT_READY
    assert KaggleTimeGuard(100.0).remaining_seconds() <= 100.0


def test_offline_notebook_execution_smoke_and_bundle_integrity(tmp_path: Path) -> None:
    nb_dir = REPO_ROOT / "notebooks" / "model02"
    bundle_zip = nb_dir / "afet360_model02_source_bundle.zip"
    bundle_sha_file = nb_dir / "afet360_model02_source_bundle.zip.sha256"
    assert bundle_zip.is_file()
    expected_sha = bundle_sha_file.read_text(encoding="utf-8").strip().split()[0]
    assert compute_sha256(bundle_zip) == expected_sha

    old_cwd = Path.cwd()
    old_work_dir = os.environ.get("AFET360_WORK_DIR")
    os.environ["AFET360_WORK_DIR"] = str(tmp_path / "kaggle_work")
    try:
        os.chdir(REPO_ROOT)
        for spec in PRODUCT_REGISTRY.values():
            nb_path = nb_dir / spec.notebook_filename
            assert nb_path.is_file()
            nb_data = json.loads(nb_path.read_text(encoding="utf-8"))
            assert nb_data["nbformat"] == 4
            ns: dict[str, object] = {}
            for cell in nb_data["cells"]:
                if cell["cell_type"] == "code":
                    code = "".join(cell["source"])
                    exec(compile(code, str(nb_path), "exec"), ns)
            assert ns["EXECUTION_MODE"] == ExecutionMode.PRECHECK_ONLY.value
            precheck = ns["PRECHECK"]
            assert isinstance(precheck, dict)
            assert precheck["can_execute_training"] is False
            assert precheck["forecast_active"] is False
            assert precheck["official_warning"] is False
    finally:
        os.chdir(old_cwd)
        if old_work_dir is None:
            os.environ.pop("AFET360_WORK_DIR", None)
        else:
            os.environ["AFET360_WORK_DIR"] = old_work_dir
