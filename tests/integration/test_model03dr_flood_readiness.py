"""Integration tests for MODEL-03D-R National Flood Readiness, Label QA, and 5-Model Hydrology."""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from afet360_training.contracts import ExecutionMode  # noqa: E402
from afet360_training.flood_readiness_expansion import (  # noqa: E402
    compute_hydrological_metrics,
    compute_kge,
    run_model03dr_hydrological_study,
)
from afet360_training.security import SafeArtifactStore  # noqa: E402


def test_kge_and_hydrological_metrics_exact_properties() -> None:
    y = np.array([10.0, 20.0, 30.0, 40.0, 100.0], dtype=np.float64)
    kge_perfect = compute_kge(y, y)
    assert kge_perfect["kge"] == 1.0
    assert kge_perfect["kge_r"] == 1.0

    m = compute_hydrological_metrics(y, y, high_flow_threshold_m3s=50.0)
    assert m["rmse_m3s"] == 0.0
    assert m["nse"] == 1.0
    assert m["kge"] == 1.0
    assert m["high_flow_days"] == 1
    assert m["high_flow_p95_csi"] == 1.0


def test_model03dr_precheck_default(tmp_path: Path) -> None:
    res = run_model03dr_hydrological_study(
        glofas_npz_path=tmp_path / "unused.npz",
        work_dir=tmp_path,
        execution_mode=ExecutionMode.PRECHECK_ONLY,
    )
    assert res["status"] == "PRECHECK_ONLY_NO_EXECUTION"


def test_model03dr_five_model_three_horizon_fixture_and_boundaries(tmp_path: Path) -> None:
    start = dt.date(1997, 1, 1)
    end = dt.date(2025, 12, 31)
    n_days = (end - start).days + 1
    dates = [(start + dt.timedelta(days=i)).isoformat() for i in range(n_days)]

    rng = np.random.default_rng(42)
    t = np.arange(n_days, dtype=np.float64)
    seas = 25.0 + 12.0 * np.sin(2.0 * np.pi * t / 365.25)
    q = np.zeros(n_days, dtype=np.float64)
    q[0] = seas[0]
    for i in range(1, n_days):
        q[i] = max(0.2, 0.88 * q[i - 1] + 0.12 * seas[i] + rng.normal(0.0, 1.2))

    npz_in = tmp_path / "fixture_glofas_03dr.npz"
    SafeArtifactStore.save_npz(
        {
            "pilot_ids": np.array(["pilot-fixture-01"], dtype="U64"),
            "dates_iso": np.array(dates, dtype="U10"),
            "river_discharge_m3s": q.reshape(1, -1),
        },
        npz_in,
    )

    out = run_model03dr_hydrological_study(
        glofas_npz_path=npz_in,
        work_dir=tmp_path,
        execution_mode=ExecutionMode.TRAINING_APPROVED,
        random_seed=42,
        max_cpu_threads=2,
        is_test_fixture=True,
    )
    assert out["product_class"] == "FL_GLOFAS_PILOT_HYDROLOGICAL_RESEARCH_ARTIFACT"
    assert out["glofas_is_model_reanalysis_not_dsi_gauge"] is True
    assert out["not_operational_fl_p3"] is True
    assert out["lightgbm_blocked"] is True
    assert out["calibration_status"] == "NOT_CALIBRATED"
    assert out["forecast_active"] is False
    assert out["official_warning"] is False
    assert out["validated_inundation_prediction"] is False
    assert out["horizons_days"] == [1, 3, 7]
    assert set(out["models_compared"]).issuperset({"persistence", "seasonal_climatology", "ar_ridge"})
    assert out["artifact"]["pickle_free"] is True
    assert out["artifact"]["roundtrip_max_abs_diff"] <= 1e-6
    assert len(out["results_table"]) == 3
    for row in out["results_table"]:
        assert row["embargo_days"] >= row["horizon_days"]
        assert "kge" in row["test_metrics_by_model"]["ar_ridge"]
        assert "high_flow_p95_csi" in row["test_metrics_by_model"]["ar_ridge"]
