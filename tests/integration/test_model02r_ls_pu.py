"""Real PU-learning, spatial block CV, leakage, and parity tests for MODEL-02R LS-P1."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from afet360_training.contracts import ExecutionMode  # noqa: E402
from afet360_training.landslide_pu import (  # noqa: E402
    build_ls_spatial_block_folds,
    evaluate_pu_fold,
    run_ls_p1_rize_study,
)


def _make_synthetic_ls_dataset(
    n_units: int = 300, n_pos_blocks: int = 5, seed: int = 42
) -> dict[str, np.ndarray[object, object]]:
    rng = np.random.default_rng(seed)
    # Place units across a 35 km x 35 km grid (7 x 7 blocks of 5 km)
    x_m = rng.uniform(620_000.0, 655_000.0, size=n_units)
    y_m = rng.uniform(4_520_000.0, 4_555_000.0, size=n_units)
    bx = np.floor((x_m - np.min(x_m)) / 5000.0).astype(np.int64)
    by = np.floor((y_m - np.min(y_m)) / 5000.0).astype(np.int64)
    bkey = bx * 100_000 + by
    uniq_blocks = sorted({int(b) for b in bkey})

    pos_mask = np.zeros(n_units, dtype=np.int8)
    for bk in uniq_blocks[:n_pos_blocks]:
        idxs = np.flatnonzero(bkey == bk)
        if len(idxs) > 0:
            pos_mask[idxs[: min(3, len(idxs))]] = 1

    # Create a multi-slope-unit landslide spanning two different raw blocks to test zero leakage
    group_ids = np.arange(n_units, dtype=np.int64)
    pos_idxs = np.flatnonzero(pos_mask == 1)
    if len(pos_idxs) >= 2:
        group_ids[pos_idxs[1]] = group_ids[pos_idxs[0]]

    # 8 features: slope correlates positively with landslide presence; col 7 has 20% NaN
    n_feat = 8
    feats = rng.normal(0.0, 1.0, size=(n_units, n_feat))
    feats[:, 0] = np.where(pos_mask == 1, rng.uniform(22.0, 38.0, n_units), rng.uniform(5.0, 26.0, n_units))
    feats[:, 1] = np.where(pos_mask == 1, rng.uniform(500.0, 1200.0, n_units), rng.uniform(50.0, 900.0, n_units))
    nan_idx = rng.choice(n_units, size=n_units // 5, replace=False)
    feats[nan_idx, 7] = np.nan

    return {
        "features": feats,
        "feature_names": np.array([f"feat_{i}" for i in range(n_feat)], dtype="U32"),
        "positive_mask": pos_mask,
        "landslide_group_id": group_ids,
        "x_coords_m": x_m,
        "y_coords_m": y_m,
    }


def test_ls_spatial_block_folds_zero_leakage_and_fail_closed() -> None:
    ds = _make_synthetic_ls_dataset(n_units=300, n_pos_blocks=6, seed=11)
    info = build_ls_spatial_block_folds(
        x_coords_m=ds["x_coords_m"],
        y_coords_m=ds["y_coords_m"],
        positive_mask=ds["positive_mask"],
        landslide_group_id=ds["landslide_group_id"],
        block_size_m=5000.0,
        n_folds=5,
        seed=11,
    )
    assert info["landslide_geometry_leakage_count"] == 0
    assert info["spatial_block_leakage_count"] == 0
    assert len(info["folds"]) == 5
    for fsum in info["fold_summary"]:
        assert fsum["val_positives"] >= 1

    # Reject block size < 5 km
    with pytest.raises(ValueError, match="block_size_m >= 5000.0"):
        build_ls_spatial_block_folds(
            x_coords_m=ds["x_coords_m"],
            y_coords_m=ds["y_coords_m"],
            positive_mask=ds["positive_mask"],
            landslide_group_id=ds["landslide_group_id"],
            block_size_m=2000.0,
            n_folds=5,
        )

    # Fail closed when < 5 positive spatial blocks exist
    ds_small = _make_synthetic_ls_dataset(n_units=200, n_pos_blocks=3, seed=13)
    with pytest.raises(ValueError, match="INSUFFICIENT_SPATIAL_SUPPORT"):
        build_ls_spatial_block_folds(
            x_coords_m=ds_small["x_coords_m"],
            y_coords_m=ds_small["y_coords_m"],
            positive_mask=ds_small["positive_mask"],
            landslide_group_id=ds_small["landslide_group_id"],
            block_size_m=5000.0,
            n_folds=5,
        )


def test_ls_p1_rize_study_precheck_parity_and_pu_boundaries(tmp_path: Path) -> None:
    ds = _make_synthetic_ls_dataset(n_units=320, n_pos_blocks=5, seed=21)
    pkg = tmp_path / "ls_test_pkg.npz"
    np.savez_compressed(
        str(pkg),
        features=ds["features"],
        feature_names=ds["feature_names"],
        positive_mask=ds["positive_mask"],
        landslide_group_id=ds["landslide_group_id"],
        x_coords_m=ds["x_coords_m"],
        y_coords_m=ds["y_coords_m"],
        provenance_json=np.array([json.dumps({"synthetic_test": True})], dtype="U64"),
    )

    # 1. PRECHECK_ONLY must not execute training
    pre = run_ls_p1_rize_study(
        work_dir=tmp_path / "work_pre",
        package_path=pkg,
        execution_mode=ExecutionMode.PRECHECK_ONLY,
        is_test_fixture=True,
    )
    assert pre["status"] == "PRECHECK_ONLY_NO_TRAINING"

    # 2. SHA-256 mismatch must fail closed
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        run_ls_p1_rize_study(
            work_dir=tmp_path / "work_bad",
            package_path=pkg,
            expected_package_sha256="0" * 64,
            execution_mode=ExecutionMode.TRAINING_APPROVED,
            is_test_fixture=True,
        )

    # 3. Full PU execution with 4 models & <= 1e-6 pickle-free round-trip parity
    res = run_ls_p1_rize_study(
        work_dir=tmp_path / "work_run",
        package_path=pkg,
        execution_mode=ExecutionMode.TRAINING_APPROVED,
        block_size_m=5000.0,
        n_folds=5,
        random_seed=42,
        max_cpu_threads=2,
        is_test_fixture=True,
    )
    assert res["status"] == "COMPLETED_TEST_FIXTURE"
    assert res["peak_rss_mib"] > 0.0
    sr = res["study_report"]
    assert sr["pu_assumptions"]["negative_label_count"] == 0
    assert sr["scientific_boundaries"]["lightgbm_blocked"] is True
    assert sr["scientific_boundaries"]["forecast_active"] is False
    assert sr["scientific_boundaries"]["official_warning"] is False
    assert sr["spatial_validation"]["landslide_geometry_leakage_count"] == 0

    for algo_name in (
        "slope_frequency_ratio",
        "pu_logistic_regression",
        "pu_random_forest",
        "pu_hist_gradient_boosting",
    ):
        rt = sr["algorithms"][algo_name]["roundtrip"]
        assert rt["parity_passed"] is True
        assert float(rt["max_abs_diff"]) <= 1e-6

    # Standalone PU metric sanity check
    m = evaluate_pu_fold(np.array([1, 1, 0, 0, 0, 0, 0, 0, 0, 0]), np.array([0.9, 0.8, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.05, 0.01]))
    assert m["pu_recall_top_20pct"] == 1.0
    assert m["pu_enrichment_top_20pct"] == 5.0
