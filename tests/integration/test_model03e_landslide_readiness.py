"""Integration tests for MODEL-03E National Landslide Readiness & LS-P1R PU Improvement."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from afet360_training.contracts import ExecutionMode  # noqa: E402
from afet360_training.landslide_national_readiness import (  # noqa: E402
    compute_class_prior_sensitivity,
    compute_spatial_block_sensitivity,
    run_ls_p1r_improvement_study,
)
from afet360_training.security import SafeArtifactStore  # noqa: E402


def test_class_prior_sensitivity_and_precheck_default(tmp_path: Path) -> None:
    sens = compute_class_prior_sensitivity(0.009707)
    assert len(sens) == 5
    assert sens[0]["assumed_class_prior_pi"] == 0.01
    assert sens[-1]["probability_scale_multiplier_1_over_c"] > 10.0

    pre = run_ls_p1r_improvement_study(
        npz_path=tmp_path / "unused.npz",
        work_dir=tmp_path,
        execution_mode=ExecutionMode.PRECHECK_ONLY,
    )
    assert pre["status"] == "PRECHECK_ONLY_NO_EXECUTION"
    assert pre["lightgbm_blocked"] is True
    assert pre["forecast_active"] is False
    assert pre["official_warning"] is False


def test_ls_p1r_fixture_spatial_cv_sensitivity_and_roundtrip_parity(tmp_path: Path) -> None:
    rng = np.random.default_rng(42)
    n = 250
    x = rng.normal(size=(n, 6))
    x[:, 0] = np.abs(x[:, 0]) * 15.0 + 10.0  # slope_mean_deg
    # Inject some NaNs in soil column to verify in-fold median imputation
    x[::7, 5] = np.nan

    # Place 5 positive 5 km spatial blocks across 25 km x 25 km grid
    x_m = np.array([(i % 5) * 6000.0 + rng.uniform(0, 500) for i in range(n)], dtype=np.float64)
    y_m = np.array([((i // 5) % 5) * 6000.0 + rng.uniform(0, 500) for i in range(n)], dtype=np.float64)
    pos = np.zeros(n, dtype=np.int8)
    for blk in range(5):
        idxs = [i for i in range(n) if (i % 5) == blk and ((i // 5) % 5) == blk][:5]
        pos[idxs] = 1
        x[idxs, 0] += 15.0
    grp = np.arange(n, dtype=np.int32)

    npz_in = tmp_path / "fixture_ls_p1r.npz"
    SafeArtifactStore.save_npz(
        {
            "features": x,
            "feature_names": np.array([f"f{j}" for j in range(6)], dtype="U16"),
            "positive_mask": pos,
            "landslide_group_id": grp,
            "x_coords_m": x_m,
            "y_coords_m": y_m,
        },
        npz_in,
    )

    block_sens = compute_spatial_block_sensitivity(
        x_coords_m=x_m,
        y_coords_m=y_m,
        positive_mask=pos,
        landslide_group_id=grp,
    )
    assert len(block_sens) == 3
    assert block_sens[0]["five_fold_cv_feasible"] is True

    out = run_ls_p1r_improvement_study(
        npz_path=npz_in,
        work_dir=tmp_path,
        execution_mode=ExecutionMode.TRAINING_APPROVED,
        random_seed=42,
        max_cpu_threads=2,
        is_test_fixture=True,
    )
    assert out["status"] == "COMPLETED_TEST_FIXTURE"
    assert out["roundtrip_max_abs_diff"] <= 1e-6
    st = out["study"]
    assert st["spatial_validation"]["landslide_geometry_leakage_count"] == 0
    assert st["spatial_validation"]["spatial_block_leakage_count"] == 0
    assert st["pu_assumptions_and_sensitivity"]["negative_label_count"] == 0
    assert st["pu_assumptions_and_sensitivity"]["synthetic_landslides_generated"] == 0
    assert st["pu_assumptions_and_sensitivity"]["standard_precision_specificity_claimed"] is False
    assert st["boundaries"]["lightgbm_blocked"] is True
    assert st["boundaries"]["calibration_status"] == "NOT_CALIBRATED"
    assert st["boundaries"]["forecast_active"] is False
    assert st["boundaries"]["official_warning"] is False
