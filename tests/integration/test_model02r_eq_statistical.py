"""Real statistical execution, data contract, leakage, and safety tests for MODEL-02R EQ-P1/P2."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from afet360_training.contracts import ExecutionMode  # noqa: E402
from afet360_training.earthquake_study import (  # noqa: E402
    estimate_b_value_mle,
    estimate_mc_methods,
    evaluate_aftershock_sequence,
    fit_modified_omori_utsu,
    fit_temporal_etas,
    run_eq_p1_catalog_analysis,
    run_eq_p1_p2_real_study,
)
from afet360_training.engine import measure_peak_rss_mib  # noqa: E402


def _synthetic_gr_catalog(n: int = 800, b_true: float = 1.0, mc_true: float = 2.5, seed: int = 7) -> np.ndarray[Any, Any]:
    rng = np.random.default_rng(seed)
    beta = b_true * math.log(10.0)
    mags = mc_true + rng.exponential(scale=1.0 / beta, size=n)
    return np.round(mags, 1)


def _synthetic_omori_sequence(n: int = 180, c_true: float = 0.05, p_true: float = 1.15, seed: int = 11) -> tuple[np.ndarray[Any, Any], np.ndarray[Any, Any]]:
    rng = np.random.default_rng(seed)
    # Inverse-CDF sampling from (t + c)^(-p) on [0.1, 90.0]
    t0, t1 = 0.1, 90.0
    u = rng.uniform(0.0, 1.0, size=n)
    a0 = (t0 + c_true) ** (1.0 - p_true)
    a1 = (t1 + c_true) ** (1.0 - p_true)
    dt = np.sort(np.power(a0 + u * (a1 - a0), 1.0 / (1.0 - p_true)) - c_true)
    mags = np.round(3.0 + rng.exponential(scale=1.0 / math.log(10.0), size=n), 1)
    return dt, mags


def test_eq_p1_mc_and_gr_mle_recovery_and_insufficient_sample() -> None:
    mags = _synthetic_gr_catalog(n=1200, b_true=1.0, mc_true=2.5, seed=42)
    mc_res = estimate_mc_methods(mags)
    assert mc_res["scientific_status"] == "VALID"
    assert mc_res["maxc"] is not None
    assert 2.3 <= float(mc_res["recommended_mc"]) <= 3.1

    gr = estimate_b_value_mle(mags, mc=2.5, delta_m=0.1)
    assert gr["scientific_status"] == "VALID"
    assert 0.85 <= float(gr["b_aki_utsu"]) <= 1.15
    assert 0.85 <= float(gr["b_tinti_mulargia"]) <= 1.15
    assert float(gr["analytic_se_shi_bolt"]) > 0.0

    # Honest INSUFFICIENT_SAMPLE for small catalogs
    small = estimate_b_value_mle(mags[:15], mc=2.5, delta_m=0.1)
    assert small["scientific_status"] == "INSUFFICIENT_SAMPLE"
    assert small["b_aki_utsu"] is None


def test_eq_p1_full_catalog_analysis_bootstrap_and_spatial_insufficient_sample() -> None:
    rng = np.random.default_rng(123)
    n = 400
    mags = _synthetic_gr_catalog(n=n, b_true=1.0, mc_true=2.5, seed=123)
    epoch_s = np.linspace(1_262_304_000.0, 1_767_225_600.0, n)  # 2010..2026
    # Dense cluster in cell (36.5, 27.5) and sparse 5 events in (39.5, 30.5)
    lats = np.concatenate([rng.uniform(36.1, 36.9, n - 5), rng.uniform(39.1, 39.9, 5)])
    lons = np.concatenate([rng.uniform(27.1, 27.9, n - 5), rng.uniform(30.1, 30.9, 5)])
    mfam = np.where(np.arange(n) % 3 == 0, 1, 2).astype(np.int8)

    res = run_eq_p1_catalog_analysis(
        cohort_name="synthetic-test",
        aoi_code="eq-aoi-test",
        epoch_s=epoch_s,
        lats=lats,
        lons=lons,
        mags=mags,
        mag_family_codes=mfam,
        grid_step_deg=1.0,
        bootstrap_replicates=40,
        random_seed=42,
    )
    assert res["scientific_status"] == "VALID"
    assert res["as_of_eligible"] is False
    assert res["official_warning"] is False
    assert res["deterministic_earthquake_prediction"] is False
    assert res["bootstrap"]["b_aki_iid_ci95"] is not None
    assert res["bootstrap"]["b_aki_yearly_block_ci95"] is not None
    assert res["spatial_sensitivity"]["sufficient_cells"] >= 1
    assert res["spatial_sensitivity"]["insufficient_sample_cells"] >= 1
    assert "MW_FAMILY" in res["magnitude_family_effects"]
    assert "ML_FAMILY" in res["magnitude_family_effects"]


def test_eq_p2_chronological_zero_eval_leakage_and_insufficient_sample() -> None:
    dt, mags = _synthetic_omori_sequence(n=180, c_true=0.05, p_true=1.15, seed=19)

    # Run evaluation on original sequence
    res_orig = evaluate_aftershock_sequence(
        sequence_key="test_seq",
        snapshot_label="test",
        aoi_code="eq-aoi-test",
        mainshock_mag=6.5,
        mc_threshold=3.0,
        aftershock_dt_days=dt,
        aftershock_mags=mags,
        t_train_start=0.1,
        t_cutoff=30.0,
        t_eval_end=90.0,
    )
    assert res_orig["scientific_status"] == "EVALUATED"
    assert res_orig["as_of_eligible"] is False
    assert res_orig["official_warning"] is False
    assert res_orig["deterministic_earthquake_prediction"] is False

    # Mutate ONLY the eval window (t > 30.0) dramatically -> fitted parameters and selected model MUST be 100% identical!
    dt_mut = dt.copy()
    mags_mut = mags.copy()
    eval_idx = dt_mut > 30.0
    dt_mut[eval_idx] = np.linspace(31.0, 89.0, int(np.sum(eval_idx)))
    mags_mut[eval_idx] = 5.5
    res_mut = evaluate_aftershock_sequence(
        sequence_key="test_seq",
        snapshot_label="test",
        aoi_code="eq-aoi-test",
        mainshock_mag=6.5,
        mc_threshold=3.0,
        aftershock_dt_days=dt_mut,
        aftershock_mags=mags_mut,
        t_train_start=0.1,
        t_cutoff=30.0,
        t_eval_end=90.0,
    )
    assert res_orig["models"]["homogeneous_poisson"]["rate_per_day"] == res_mut["models"]["homogeneous_poisson"]["rate_per_day"]
    assert res_orig["models"]["omori_utsu"]["k"] == res_mut["models"]["omori_utsu"]["k"]
    assert res_orig["models"]["omori_utsu"]["c"] == res_mut["models"]["omori_utsu"]["c"]
    assert res_orig["models"]["omori_utsu"]["p"] == res_mut["models"]["omori_utsu"]["p"]
    assert res_orig["models"]["temporal_etas"]["mu"] == res_mut["models"]["temporal_etas"]["mu"]
    assert res_orig["models"]["temporal_etas"]["k"] == res_mut["models"]["temporal_etas"]["k"]
    assert res_orig["selected_model_by_train_aic"] == res_mut["selected_model_by_train_aic"]

    # Small sequence (e.g. 7 events like 2019 Bozkurt) -> honest INSUFFICIENT_SAMPLE
    res_small = evaluate_aftershock_sequence(
        sequence_key="tiny_seq",
        snapshot_label="test",
        aoi_code="eq-aoi-test",
        mainshock_mag=5.9,
        mc_threshold=3.5,
        aftershock_dt_days=np.array([0.2, 0.5, 1.2, 3.0, 10.0, 20.0, 45.0]),
        aftershock_mags=np.array([4.1, 3.8, 3.6, 3.5, 3.7, 3.6, 3.5]),
    )
    assert res_small["scientific_status"] == "INSUFFICIENT_SAMPLE"
    assert res_small["selected_model_by_train_aic"] is None


def test_eq_p2_omori_and_etas_standalone_fitters() -> None:
    dt, mags = _synthetic_omori_sequence(n=120, c_true=0.05, p_true=1.1, seed=29)
    om = fit_modified_omori_utsu(dt, t_start=0.1, t_end=30.0)
    assert om["scientific_status"] in {"VALID", "BOUNDARY_SOLUTION"}
    assert om["k"] > 0.0 and om["c"] > 0.0 and om["p"] > 0.0

    t_pre = np.concatenate([np.array([0.0]), dt[dt <= 30.0]])
    m_pre = np.concatenate([np.array([6.5]), mags[dt <= 30.0]])
    et = fit_temporal_etas(t_pre, m_pre, t_start=0.1, t_end=30.0, m0=3.0, b_assumed=1.0)
    assert et["scientific_status"] in {
        "VALID_SUBCRITICAL",
        "BOUNDARY_SOLUTION",
        "REJECTED_SUPERCRITICAL",
        "CONVERGENCE_FAILED",
    }
    assert et["train_count"] >= 25


def test_eq_p1_p2_real_study_precheck_and_pickle_free_roundtrip(tmp_path: Path) -> None:
    # Build a small synthetic compact NPZ matching the exact eq_p1_p2_compact_catalog_v1 schema
    n_a, n_m = 200, 250
    rng = np.random.default_rng(77)
    dt_seq, mg_seq = _synthetic_omori_sequence(n=120, seed=77)
    pkg = tmp_path / "eq_test_pkg.npz"
    np.savez_compressed(
        str(pkg),
        aegean_epoch_s=np.linspace(1_262_304_000.0, 1_767_225_600.0, n_a),
        aegean_lat=rng.uniform(35.5, 39.5, n_a),
        aegean_lon=rng.uniform(25.5, 30.5, n_a),
        aegean_mag=_synthetic_gr_catalog(n=n_a, seed=78),
        aegean_mag_family_code=np.full(n_a, 1, dtype=np.int8),
        mugla_epoch_s=np.linspace(1_262_304_000.0, 1_767_225_600.0, n_m),
        mugla_lat=rng.uniform(36.0, 37.8, n_m),
        mugla_lon=rng.uniform(26.8, 29.8, n_m),
        mugla_mag=_synthetic_gr_catalog(n=n_m, mc_true=2.0, seed=79),
        mugla_mag_family_code=np.full(n_m, 2, dtype=np.int8),
        seq_keys=np.array(["seq_sufficient", "seq_tiny"], dtype="U64"),
        seq_snapshots=np.array(["eq2-aegean-v1", "eq2-aegean-v1"], dtype="U64"),
        seq_aoi_codes=np.array(["eq-aoi-aegean-v1", "eq-aoi-aegean-v1"], dtype="U64"),
        seq_mainshock_mag=np.array([6.6, 5.8], dtype=np.float64),
        seq_mc_threshold=np.array([3.0, 3.5], dtype=np.float64),
        seq_offsets=np.array([0, len(dt_seq), len(dt_seq) + 5], dtype=np.int64),
        seq_aftershock_dt_days=np.concatenate([dt_seq, np.array([0.2, 1.0, 2.0, 5.0, 40.0])]),
        seq_aftershock_mag=np.concatenate([mg_seq, np.array([4.0, 3.8, 3.6, 3.7, 3.5])]),
        provenance_json=np.array([json.dumps({"test": True})], dtype="U64"),
    )

    # 1. PRECHECK_ONLY must not execute
    pre = run_eq_p1_p2_real_study(
        work_dir=tmp_path / "work_pre",
        package_path=pkg,
        execution_mode=ExecutionMode.PRECHECK_ONLY,
        bootstrap_replicates=20,
        is_test_fixture=True,
    )
    assert pre["status"] == "PRECHECK_ONLY_NO_EXECUTION"

    # 2. SHA-256 mismatch must fail closed
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        run_eq_p1_p2_real_study(
            work_dir=tmp_path / "work_bad",
            package_path=pkg,
            expected_package_sha256="0" * 64,
            execution_mode=ExecutionMode.TRAINING_APPROVED,
            bootstrap_replicates=20,
            is_test_fixture=True,
        )

    # 3. Real execution with pickle-free round-trip & measured Peak RSS
    res = run_eq_p1_p2_real_study(
        work_dir=tmp_path / "work_run",
        package_path=pkg,
        execution_mode=ExecutionMode.TRAINING_APPROVED,
        bootstrap_replicates=25,
        random_seed=42,
        is_test_fixture=True,
    )
    assert res["status"] == "COMPLETED_TEST_FIXTURE"
    assert res["roundtrip_verification"]["passed"] is True
    assert res["roundtrip_verification"]["allow_pickle"] is False
    assert res["metrics"]["evaluated_sequences"] == 1.0
    assert res["metrics"]["insufficient_sample_sequences"] == 1.0
    assert measure_peak_rss_mib() > 0.0
    assert res["peak_rss_mib"] > 0.0
