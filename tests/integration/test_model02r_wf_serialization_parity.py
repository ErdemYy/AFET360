"""MODEL-02R-WF-FIX regression tests: RF & HGB pickle-free round-trip parity and embargo/leakage proofs."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from afet360_training.contracts import ExecutionMode  # noqa: E402
from afet360_training.security import compute_sha256  # noqa: E402
from afet360_training.serialization import (  # noqa: E402
    ModelParityError,
    extract_sklearn_cart_arrays,
    extract_sklearn_hgb_arrays,
    load_verified_model,
    save_and_verify_model_roundtrip,
)
from afet360_training.wf_r3_adapter import adapt_wf_r3_records  # noqa: E402
from afet360_training.wildfire_trainer import (  # noqa: E402
    _apply_preprocess,
    _fit_preprocess,
    run_wfp1_training,
)


def _make_wf_record(
    *,
    sample_id: str,
    grid_id: str,
    cutoff_time: str,
    obs_time: str,
    fire_target: int | None,
    event_id: str | None,
    horizon: int = 24,
) -> dict[str, Any]:
    return {
        "sample_id": sample_id,
        "grid_id": grid_id,
        "observation_time": obs_time,
        "information_cutoff_time": cutoff_time,
        "forecast_horizon": horizon,
        "fire_target": fire_target,
        "observation_status": "CLEAR" if fire_target is not None else "CLOUD_MASKED",
        "label_quality": "HIGH" if fire_target is not None else "UNCERTAIN",
        "independent_event_id": event_id,
        "source_revision": "rev1",
        "is_synthetic": False,
        "spatial_support_json": json.dumps({"block": grid_id}),
        "meteorological_features_json": json.dumps({"met_temp_2m_c": 33.0 if fire_target == 1 else 21.0}),
        "drought_features_json": json.dumps({"drought_spi_3": -1.5 if fire_target == 1 else 0.1}),
        "vegetation_features_json": json.dumps({"veg_ndvi_16d": 0.4, "veg_vci": None, "veg_vhi": None}),
        "terrain_features_json": json.dumps({"terrain_elevation_m": 300.0, "terrain_slope_deg": 12.0}),
        "provenance_json": json.dumps({"feature_metadata": []}),
    }


def test_rf_float32_threshold_boundary_weighted_imbalanced_roundtrip_parity(tmp_path: Path) -> None:
    """Reproduces the float64/float32 threshold boundary mismatch and verifies <= 1e-6 parity after fix."""
    sklearn_ensemble = pytest.importorskip("sklearn.ensemble")
    RandomForestClassifier = sklearn_ensemble.RandomForestClassifier

    rng = np.random.default_rng(7)
    base = np.linspace(-2.0, 2.0, 500, dtype=np.float64)
    x_tr = np.repeat(base, 4).reshape(-1, 1) + rng.uniform(-1e-7, 1e-7, size=(2000, 1))
    x_tr = np.hstack([x_tr, rng.choice(np.linspace(0.0, 1.0, 200), size=(2000, 9))])
    # Inject missing values to test preprocessing + imputation parity
    x_tr[rng.random(x_tr.shape) < 0.08] = np.nan

    y_tr = ((np.nan_to_num(x_tr[:, 0]) > 0.1) & (np.nan_to_num(x_tr[:, 1]) > 0.3)).astype(np.int64)
    # Highly imbalanced (~1.5% positives)
    y_tr[rng.random(len(y_tr)) < 0.9] = 0
    y_tr[:10] = 1
    sample_weight = rng.uniform(0.5, 2.5, size=len(y_tr))

    x_va = x_tr.copy()
    x_va[:, 0] = np.nan_to_num(x_va[:, 0], nan=0.0) + rng.uniform(-5e-8, 5e-8, size=len(x_va))
    x_va[rng.random(x_va.shape) < 0.08] = np.nan

    medians, mean, scale = _fit_preprocess(x_tr)
    x_tr_s = _apply_preprocess(x_tr, medians, mean, scale)
    x_va_s = _apply_preprocess(x_va, medians, mean, scale)
    prep = {"imputer_medians": medians, "scaler_mean": mean, "scaler_scale": scale}

    rf = RandomForestClassifier(
        n_estimators=100,
        max_depth=8,
        class_weight="balanced_subsample",
        random_state=42,
        n_jobs=1,
    )
    rf.fit(x_tr_s, y_tr, sample_weight=sample_weight)
    orig_va = rf.predict_proba(x_va_s)[:, 1]

    meta, arrays = extract_sklearn_cart_arrays(list(rf.estimators_), extra_arrays=prep)
    assert meta["input_dtype"] == "float32"

    rec = save_and_verify_model_roundtrip(
        algorithm_name="rf_boundary_test",
        metadata=meta,
        arrays=arrays,
        x_check=x_va,
        original_predictions=orig_va,
        target_dir=tmp_path / "rf_fixed",
        tolerance=1e-6,
    )
    assert rec.parity_passed is True
    assert rec.max_abs_diff <= 1e-6

    # Prove that forcing legacy float64 comparison WOULD fail parity on this boundary case
    legacy_meta = {**meta, "input_dtype": "float64"}
    with pytest.raises(ModelParityError, match="Round-trip parity check FAILED"):
        save_and_verify_model_roundtrip(
            algorithm_name="rf_legacy_f64_fails",
            metadata=legacy_meta,
            arrays=arrays,
            x_check=x_va,
            original_predictions=orig_va,
            target_dir=tmp_path / "rf_legacy",
            tolerance=1e-6,
        )


def test_rf_native_nan_and_hgb_weighted_imbalanced_roundtrip_parity(tmp_path: Path) -> None:
    """Verify native NaN handling in both RandomForestClassifier and HistGradientBoostingClassifier."""
    sklearn_ensemble = pytest.importorskip("sklearn.ensemble")
    RandomForestClassifier = sklearn_ensemble.RandomForestClassifier
    HistGradientBoostingClassifier = sklearn_ensemble.HistGradientBoostingClassifier

    rng = np.random.default_rng(123)
    base = np.linspace(-2.0, 2.0, 250, dtype=np.float64)
    x_tr = np.repeat(base, 8).reshape(-1, 1) + rng.uniform(-1e-7, 1e-7, size=(2000, 1))
    x_tr = np.hstack([x_tr, rng.normal(0.0, 1.0, size=(2000, 11))])
    x_tr[rng.random(x_tr.shape) < 0.12] = np.nan

    y_tr = ((np.nan_to_num(x_tr[:, 0]) > 0.25) & (np.nan_to_num(x_tr[:, 1]) > 0.2)).astype(np.int64)
    y_tr[rng.random(len(y_tr)) < 0.92] = 0
    y_tr[:12] = 1
    sw = rng.uniform(0.5, 3.0, size=len(y_tr))

    x_va = x_tr[:600].copy()
    x_va[:, 0] = x_va[:, 0] + rng.uniform(-5e-8, 5e-8, size=len(x_va))
    x_va[rng.random(x_va.shape) < 0.12] = np.nan

    # 1. RF with native NaNs (no imputer)
    rf = RandomForestClassifier(
        n_estimators=50,
        max_depth=7,
        class_weight="balanced_subsample",
        random_state=42,
        n_jobs=1,
    )
    rf.fit(x_tr, y_tr, sample_weight=sw)
    rf_orig = rf.predict_proba(x_va)[:, 1]
    rf_meta, rf_arrays = extract_sklearn_cart_arrays(list(rf.estimators_))
    rf_rec = save_and_verify_model_roundtrip(
        algorithm_name="rf_native_nan",
        metadata=rf_meta,
        arrays=rf_arrays,
        x_check=x_va,
        original_predictions=rf_orig,
        target_dir=tmp_path / "rf_nan",
        tolerance=1e-6,
    )
    assert rf_rec.parity_passed is True
    assert rf_rec.max_abs_diff <= 1e-6

    # 2. HistGradientBoosting with native NaNs, class_weight="balanced", and sample_weight
    hgb = HistGradientBoostingClassifier(
        max_iter=80,
        max_depth=5,
        learning_rate=0.05,
        class_weight="balanced",
        random_state=42,
    )
    hgb.fit(x_tr, y_tr, sample_weight=sw)
    hgb_orig = hgb.predict_proba(x_va)[:, 1]
    hgb_meta, hgb_arrays = extract_sklearn_hgb_arrays(hgb, is_classifier=True)
    hgb_rec = save_and_verify_model_roundtrip(
        algorithm_name="hgb_native_nan",
        metadata=hgb_meta,
        arrays=hgb_arrays,
        x_check=x_va,
        original_predictions=hgb_orig,
        target_dir=tmp_path / "hgb_nan",
        tolerance=1e-6,
    )
    assert hgb_rec.parity_passed is True
    assert hgb_rec.max_abs_diff <= 1e-6


def test_wfp1_end_to_end_four_real_sklearn_models_all_splits_parity(tmp_path: Path) -> None:
    """End-to-end WF-P1 training with all 4 real scikit-learn algorithms, empty features, and val/test/spatial parity."""
    pytest.importorskip("sklearn")

    rng = np.random.default_rng(42)
    n_tr, n_va, n_te, n_sh, n_excl = 1200, 400, 400, 300, 100
    total = n_tr + n_va + n_te + n_sh + n_excl
    n_features = 14
    feature_names = tuple(
        [f"met_f{i}" for i in range(6)]
        + ["veg_vci", "veg_vhi"]  # 100% empty columns like real WF-DATASET-R3
        + [f"terrain_f{i}" for i in range(6)]
    )

    # Include finely spaced values + repeated grid values + partial NaNs
    base_vals = rng.choice(np.linspace(-1.5, 1.5, 60), size=(total, n_features))
    base_vals[:, 0] += rng.uniform(-1e-7, 1e-7, size=total)
    base_vals[rng.random(base_vals.shape) < 0.08] = np.nan
    base_vals[:, 6] = np.nan  # veg_vci empty
    base_vals[:, 7] = np.nan  # veg_vhi empty

    logits = 2.0 * np.nan_to_num(base_vals[:, 0]) - 1.5 * np.nan_to_num(base_vals[:, 1]) - 3.2
    probs = 1.0 / (1.0 + np.exp(-logits))
    y = (rng.random(total) < probs).astype(np.int64)

    splits = np.array(
        ["TRAIN"] * n_tr
        + ["VALIDATION"] * n_va
        + ["TEST"] * n_te
        + ["SPATIAL_HOLDOUT_TEST"] * n_sh
        + ["TRAIN"] * n_excl
    )
    # Mark last n_excl rows as uncertain/excluded (-1)
    y[-n_excl:] = -1
    # Guarantee positives in every split
    for start in (0, n_tr, n_tr + n_va, n_tr + n_va + n_te):
        y[start : start + 8] = 1
        y[start + 8 : start + 20] = 0

    groups = np.array(
        [f"ev_{splits[i]}_{i}" if y[i] == 1 else "" for i in range(total)],
        dtype=str,
    )
    unique_groups = {g for g in groups if g}
    contract = {
        "partitions": 0,
        "total_rows": total,
        "positives": int(np.sum(y == 1)),
        "valid_negatives": int(np.sum(y == 0)),
        "excluded_uncertain": int(np.sum(y == -1)),
        "event_groups": len(unique_groups),
        "leakage": 0,
    }

    res = run_wfp1_training(
        work_dir=tmp_path / "wfp1_real_sklearn",
        features=base_vals,
        feature_names=feature_names,
        labels=y,
        splits=splits,
        event_groups=groups,
        input_manifest_id="wf_r3_sklearn_e2e_test",
        execution_mode=ExecutionMode.TRAINING_APPROVED,
        expected_contract=contract,
        random_seed=42,
        is_test_fixture=False,  # Production mode: forbids non-sklearn fallback!
    )

    assert res["status"] == "COMPLETED_RESEARCH_RUN"
    assert set(res["dropped_empty_features"]) == {"veg_vci", "veg_vhi"}
    assert set(res["algorithms"].keys()) == {
        "climatological_prevalence",
        "logistic_regression",
        "random_forest",
        "hist_gradient_boosting",
    }

    for algo_name, algo_res in res["algorithms"].items():
        rt = algo_res["roundtrip"]
        assert rt["parity_passed"] is True, f"{algo_name} failed parity"
        assert rt["val_max_abs_diff"] <= 1e-6, f"{algo_name} val diff {rt['val_max_abs_diff']}"
        assert rt["test_max_abs_diff"] <= 1e-6, f"{algo_name} test diff {rt['test_max_abs_diff']}"
        assert rt["spatial_holdout_max_abs_diff"] is not None
        assert rt["spatial_holdout_max_abs_diff"] <= 1e-6, f"{algo_name} sh diff"
        assert algo_res["spatial_holdout"]["status"] == "EVALUATED"
        # Verify reloaded artifact directly from disk
        reloaded = load_verified_model(Path(rt["meta_path"]), expected_meta_sha256=rt["meta_sha256"])
        assert reloaded.metadata["pickle_free"] is True


def test_wf_r3_adapter_embargo_zero_offseason_gap_and_fail_closed_leakage(tmp_path: Path) -> None:
    """Prove embargo_purged=0 is valid when off-season gaps >> 72h, and fail closed on embargo/spatial violations."""
    pfile = tmp_path / "batch_001.parquet"
    pfile.write_bytes(b"wf-r3-embargo-audit")
    psha = compute_sha256(pfile)

    # 1. Off-season winter gap between fire seasons (Oct -> May = ~4,300+ hours >> 72h embargo) => embargo_purged=0
    recs = [
        _make_wf_record(
            sample_id="s_tr",
            grid_id="g_main_1",
            cutoff_time="2023-10-20T00:00:00Z",
            obs_time="2023-10-20T12:00:00Z",
            fire_target=1,
            event_id="ev_1",
        ),
        _make_wf_record(
            sample_id="s_va",
            grid_id="g_main_1",
            cutoff_time="2024-05-05T00:00:00Z",
            obs_time="2024-05-05T12:00:00Z",
            fire_target=0,
            event_id=None,
        ),
        _make_wf_record(
            sample_id="s_te",
            grid_id="g_main_1",
            cutoff_time="2025-05-05T00:00:00Z",
            obs_time="2025-05-05T12:00:00Z",
            fire_target=0,
            event_id=None,
        ),
        _make_wf_record(
            sample_id="s_sh",
            grid_id="g_holdout_99",
            cutoff_time="2023-08-01T00:00:00Z",
            obs_time="2023-08-01T12:00:00Z",
            fire_target=1,
            event_id="ev_2",
        ),
    ]
    manifest = {
        "effective_embargo_hours": 72,
        "train_end_utc": "2024-01-01T00:00:00+00:00",
        "val_end_utc": "2025-01-01T00:00:00+00:00",
        "assignments": {
            "s_tr": "TRAIN",
            "s_va": "VALIDATION",
            "s_te": "TEST",
            "s_sh": "SPATIAL_HOLDOUT_TEST",
        },
    }
    ok = adapt_wf_r3_records(
        records=recs,
        split_manifest=manifest,
        partition_files=[pfile],
        expected_partition_sha256={pfile.name: psha},
    )
    assert ok.verified is True
    assert ok.embargo_purged_rows == 0
    assert ok.effective_embargo_hours == 72
    assert ok.train_to_val_gap_hours is not None and ok.train_to_val_gap_hours > 4000.0
    assert ok.val_to_test_gap_hours is not None and ok.val_to_test_gap_hours > 8000.0
    assert ok.temporal_leakage_count == 0
    assert ok.spatial_leakage_count == 0
    assert ok.leakage_count == 0

    # 2. Temporal embargo violation (VALIDATION sample inside 72h embargo window after train_end_utc) must fail closed
    bad_embargo_recs = list(recs)
    bad_embargo_recs[1] = _make_wf_record(
        sample_id="s_va",
        grid_id="g_main_1",
        cutoff_time="2024-01-02T00:00:00Z",  # only 24h after train_end_utc < 72h embargo!
        obs_time="2024-01-02T12:00:00Z",
        fire_target=0,
        event_id=None,
    )
    bad_emb = adapt_wf_r3_records(
        records=bad_embargo_recs,
        split_manifest=manifest,
        partition_files=[pfile],
        expected_partition_sha256={pfile.name: psha},
    )
    assert bad_emb.verified is False
    assert bad_emb.temporal_leakage_count >= 1
    assert any("embargo" in r.lower() for r in bad_emb.reasons)

    # 3. Spatial holdout grid_id overlap with TRAIN must fail closed
    bad_spatial_recs = list(recs)
    bad_spatial_recs[3] = _make_wf_record(
        sample_id="s_sh",
        grid_id="g_main_1",  # overlaps TRAIN grid!
        cutoff_time="2023-08-01T00:00:00Z",
        obs_time="2023-08-01T12:00:00Z",
        fire_target=1,
        event_id="ev_2",
    )
    bad_sp = adapt_wf_r3_records(
        records=bad_spatial_recs,
        split_manifest=manifest,
        partition_files=[pfile],
        expected_partition_sha256={pfile.name: psha},
    )
    assert bad_sp.verified is False
    assert bad_sp.spatial_leakage_count == 1
    assert any("Spatial holdout grid_id leakage" in r for r in bad_sp.reasons)
