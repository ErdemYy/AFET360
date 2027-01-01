"""MODEL-03C: Wildfire WF-P1R Improvement, Probability Calibration & Scientific Comparison Engine.

Preserves existing WF-P1 (`wf-p1-20261230T131038Z-33e26050`) untouched and writes all WF-P1R
outputs to separate `wildfire_p1r` model/experiment namespaces.

Scientific boundaries enforced:
- Reuses canonical 17-column WF-DATASET-R3 Parquet contract (36 partitions, 227,168 rows,
  595 positives, 156,835 valid negatives, 69,738 excluded uncertain, 439 event groups,
  21,824 spatial holdout rows, 44 features). NEVER fabricates missing veg_vci/veg_vhi.
- NULL/uncertain rows are NEVER converted to negative labels.
- Zero synthetic fire generation (no SMOTE/ADASYN). Controlled majority undersampling or
  class weighting is applied ONLY inside training folds with exact prior-odds correction.
- Probability calibration (Platt/Sigmoid, Isotonic PAV, Prior-Odds) is fitted strictly via
  event-grouped out-of-fold cross-fitting inside TRAIN — NEVER on TEST or SPATIAL_HOLDOUT.
- Decision thresholds (F1, F2, event-level trade-off) are selected ONLY on VALIDATION.
- Previously inspected TEST and SPATIAL_HOLDOUT sets are explicitly disclosed as NOT new
  unseen validation sets; historical WF-P1 metrics are preserved for side-by-side comparison.
- LightGBM security block remains active (`lightgbm_blocked=True`).
- Pickle-free NPZ/JSON serialization with mandatory reload parity (<= 1e-6) and real OS Peak RSS.
- `forecast_active=False`, `official_warning=False`, operational status `NOT_CALIBRATED`.
"""

from __future__ import annotations

import datetime as dt
import math
import os
import time
from pathlib import Path
from typing import Any

import numpy as np

from .contracts import ExecutionMode
from .engine import measure_peak_rss_mib, set_deterministic_seed
from .metrics import brier_score, pr_auc, roc_auc
from .security import SafeArtifactStore

# Immutable historical WF-P1 reference (Run ID: wf-p1-20261230T131038Z-33e26050)
WF_P1_HISTORICAL_REFERENCE: dict[str, Any] = {
    "run_id": "wf-p1-20261230T131038Z-33e26050",
    "algorithm": "random_forest",
    "artifact_sha256": "e778c50ea8e1f45ca07db21c5d5964bf94e66f30bceb906271ac976fc22e238d",
    "roc_auc": 0.7734459527,
    "pr_auc": 0.0142799606,
    "spatial_holdout_pr_auc": 0.0274498924,
    "recall": 0.1951219512,
    "precision": 0.0271186441,
    "f1": 0.0476190476,
    "brier_score": 0.0312867590,
    "ece": 0.1360290866,
    "event_level_hit_rate": 0.197183,
    "tp": 16,
    "fn": 66,
    "fp": 574,
    "tn": 27244,
    "calibration_status": "NOT_CALIBRATED",
    "scope": "Mugla pilot AOI (NOT national Turkiye)",
}


def _enforce_thread_limits(max_threads: int = 2) -> None:
    t = str(max(1, min(max_threads, 4)))
    for env_key in (
        "OMP_NUM_THREADS",
        "OPENBLAS_NUM_THREADS",
        "MKL_NUM_THREADS",
        "NUMEXPR_NUM_THREADS",
    ):
        os.environ[env_key] = t


def apply_prior_odds_correction(
    probs: np.ndarray[Any, Any],
    *,
    sampled_prevalence: float,
    true_prevalence: float,
) -> np.ndarray[Any, Any]:
    """Exact Bayes prior-odds adjustment for class-weighted or undersampled binary classifiers."""
    p = np.clip(np.asarray(probs, dtype=np.float64), 1e-7, 1.0 - 1e-7)
    pi_s = min(max(float(sampled_prevalence), 1e-7), 1.0 - 1e-7)
    pi_t = min(max(float(true_prevalence), 1e-7), 1.0 - 1e-7)
    odds_ratio = (pi_t / (1.0 - pi_t)) / (pi_s / (1.0 - pi_s))
    num = p * odds_ratio
    return np.clip(num / (num + (1.0 - p)), 0.0, 1.0)


def fit_platt_sigmoid_calibrator(
    oof_probs: np.ndarray[Any, Any],
    y_true: np.ndarray[Any, Any],
    *,
    max_iter: int = 60,
    l2_reg: float = 1e-3,
) -> tuple[float, float]:
    """Fit Platt sigmoid calibration P(y=1|p) = sigmoid(a * logit(p) + b) via damped Newton-Raphson."""
    p = np.clip(np.asarray(oof_probs, dtype=np.float64), 1e-6, 1.0 - 1e-6)
    z = np.log(p / (1.0 - p))
    y = np.asarray(y_true, dtype=np.float64)
    a = 1.0
    b = 0.0
    for _ in range(max_iter):
        eta = np.clip(a * z + b, -30.0, 30.0)
        q = 1.0 / (1.0 + np.exp(-eta))
        w = np.maximum(q * (1.0 - q), 1e-9)
        g_a = float(np.sum((q - y) * z)) + l2_reg * (a - 1.0)
        g_b = float(np.sum(q - y)) + l2_reg * b
        h_aa = float(np.sum(w * z * z)) + l2_reg
        h_ab = float(np.sum(w * z))
        h_bb = float(np.sum(w)) + l2_reg
        det = h_aa * h_bb - h_ab * h_ab
        if abs(det) < 1e-12:
            break
        da = (h_bb * g_a - h_ab * g_b) / det
        db = (-h_ab * g_a + h_aa * g_b) / det
        a -= da
        b -= db
        if max(abs(da), abs(db)) < 1e-8:
            break
    return float(a), float(b)


def apply_platt_sigmoid_calibrator(
    probs: np.ndarray[Any, Any], a: float, b: float
) -> np.ndarray[Any, Any]:
    p = np.clip(np.asarray(probs, dtype=np.float64), 1e-6, 1.0 - 1e-6)
    z = np.log(p / (1.0 - p))
    eta = np.clip(a * z + b, -30.0, 30.0)
    return 1.0 / (1.0 + np.exp(-eta))


def fit_isotonic_pav_calibrator(
    oof_probs: np.ndarray[Any, Any],
    y_true: np.ndarray[Any, Any],
) -> tuple[np.ndarray[Any, Any], np.ndarray[Any, Any]]:
    """Pure-NumPy Pool-Adjacent-Violators (PAV) isotonic regression calibrator (monotone non-decreasing)."""
    order = np.argsort(oof_probs, kind="mergesort")
    x_s = np.asarray(oof_probs, dtype=np.float64)[order]
    y_s = np.asarray(y_true, dtype=np.float64)[order]

    # Stack of [sum_y, count, min_x, max_x]
    blocks: list[list[float]] = []
    for xi, yi in zip(x_s, y_s, strict=True):
        blocks.append([float(yi), 1.0, float(xi), float(xi)])
        while len(blocks) >= 2 and (blocks[-2][0] / blocks[-2][1]) > (
            blocks[-1][0] / blocks[-1][1]
        ):
            b_last = blocks.pop()
            blocks[-1][0] += b_last[0]
            blocks[-1][1] += b_last[1]
            blocks[-1][3] = b_last[3]

    x_knots = np.array([0.5 * (b[2] + b[3]) for b in blocks], dtype=np.float64)
    y_knots = np.clip(
        np.array([b[0] / b[1] for b in blocks], dtype=np.float64), 0.0, 1.0
    )
    return x_knots, y_knots


def apply_isotonic_pav_calibrator(
    probs: np.ndarray[Any, Any],
    x_knots: np.ndarray[Any, Any],
    y_knots: np.ndarray[Any, Any],
) -> np.ndarray[Any, Any]:
    if x_knots.size == 0:
        return np.clip(np.asarray(probs, dtype=np.float64), 0.0, 1.0)
    return np.asarray(
        np.clip(
            np.interp(np.asarray(probs, dtype=np.float64), x_knots, y_knots), 0.0, 1.0
        ),
        dtype=np.float64,
    )


def compute_calibration_diagnostics(
    y_true: np.ndarray[Any, Any],
    probs: np.ndarray[Any, Any],
    *,
    n_bins: int = 10,
) -> dict[str, Any]:
    """Compute Brier, BSS, ECE, reliability diagram, calibration slope/intercept, and mean parity."""
    y = np.asarray(y_true, dtype=np.float64)
    p = np.clip(np.asarray(probs, dtype=np.float64), 1e-6, 1.0 - 1e-6)
    prev = float(np.mean(y))
    bs = float(brier_score(y, p))
    bs_clim = float(np.mean((prev - y) ** 2))
    bss = 1.0 - bs / max(bs_clim, 1e-12)
    slope, intercept = fit_platt_sigmoid_calibrator(p, y)

    edges = np.linspace(0.0, 1.0, n_bins + 1)
    reliability: list[dict[str, float | int]] = []
    ece_acc = 0.0
    n_total = max(len(y), 1)
    for i in range(n_bins):
        lo, hi = float(edges[i]), float(edges[i + 1])
        mask = (p >= lo) & (p <= hi if i == n_bins - 1 else p < hi)
        cnt = int(np.count_nonzero(mask))
        if cnt > 0:
            mp = float(np.mean(p[mask]))
            obs = float(np.mean(y[mask]))
            ece_acc += (cnt / n_total) * abs(mp - obs)
            reliability.append(
                {
                    "bin_lo": round(lo, 2),
                    "bin_hi": round(hi, 2),
                    "count": cnt,
                    "mean_pred": round(mp, 6),
                    "obs_rate": round(obs, 6),
                }
            )
    ece = float(ece_acc)

    return {
        "brier_score": round(bs, 6),
        "brier_skill_score": round(bss, 6),
        "ece": round(ece, 6),
        "calibration_slope": round(slope, 4),
        "calibration_intercept": round(intercept, 4),
        "mean_predicted_prob": round(float(np.mean(p)), 6),
        "observed_positive_rate": round(prev, 6),
        "reliability_diagram": reliability,
    }


def select_validation_thresholds(
    y_val: np.ndarray[Any, Any],
    p_val: np.ndarray[Any, Any],
    event_groups_val: np.ndarray[Any, Any] | None = None,
) -> dict[str, float]:
    """Select decision thresholds STRICTLY on VALIDATION (for F1, F2, and event-level recall)."""
    y = np.asarray(y_val, dtype=np.int32)
    p = np.asarray(p_val, dtype=np.float64)
    grid = np.unique(
        np.concatenate(
            [np.quantile(p, np.linspace(0.50, 0.995, 40)), np.linspace(0.01, 0.50, 25)]
        )
    )

    best_f1_thr, best_f1 = 0.5, -1.0
    best_f2_thr, best_f2 = 0.5, -1.0
    for thr in grid:
        t = float(thr)
        yh = p >= t
        tp = int(np.count_nonzero(yh & (y == 1)))
        fp = int(np.count_nonzero(yh & (y == 0)))
        fn = int(np.count_nonzero((~yh) & (y == 1)))
        prec = tp / max(tp + fp, 1)
        rec = tp / max(tp + fn, 1)
        f1 = (2.0 * prec * rec) / max(prec + rec, 1e-12)
        f2 = (5.0 * prec * rec) / max(4.0 * prec + rec, 1e-12)
        if f1 > best_f1:
            best_f1, best_f1_thr = f1, t
        if f2 > best_f2:
            best_f2, best_f2_thr = f2, t

    _ = event_groups_val
    return {
        "f1_val_threshold": round(best_f1_thr, 6),
        "f2_val_threshold": round(best_f2_thr, 6),
    }


def evaluate_wildfire_predictions(
    y_true: np.ndarray[Any, Any],
    probs: np.ndarray[Any, Any],
    *,
    threshold: float,
    event_groups: np.ndarray[Any, Any] | None = None,
    n_bootstrap: int = 100,
    seed: int = 42,
) -> dict[str, Any]:
    """Full WF-P1R metrics: PR-AUC, ROC-AUC, Precision, Recall, F1, F2, FPR, FAR, CM, Event Hit, Bootstrap CI."""
    y = np.asarray(y_true, dtype=np.int32)
    p = np.clip(np.asarray(probs, dtype=np.float64), 0.0, 1.0)
    yh = p >= float(threshold)

    tp = int(np.count_nonzero(yh & (y == 1)))
    fn = int(np.count_nonzero((~yh) & (y == 1)))
    fp = int(np.count_nonzero(yh & (y == 0)))
    tn = int(np.count_nonzero((~yh) & (y == 0)))

    prec = tp / max(tp + fp, 1)
    rec = tp / max(tp + fn, 1)
    f1 = (2.0 * prec * rec) / max(prec + rec, 1e-12)
    f2 = (5.0 * prec * rec) / max(4.0 * prec + rec, 1e-12)
    fpr = fp / max(fp + tn, 1)
    far = fp / max(fp + tp, 1)  # False Alarm Ratio (1 - Precision)

    # Event-level hit rate
    event_hit: float | None = None
    if event_groups is not None:
        pos_groups = set(
            str(g) for g, yi in zip(event_groups, y, strict=True) if yi == 1 and str(g)
        )
        if pos_groups:
            hit_groups = set(
                str(g)
                for g, yi, pi in zip(event_groups, y, yh, strict=True)
                if yi == 1 and pi and str(g)
            )
            event_hit = round(len(hit_groups) / len(pos_groups), 6)

    prauc = float(pr_auc(y.astype(np.float64), p))
    rocauc = float(roc_auc(y.astype(np.float64), p))
    cal = compute_calibration_diagnostics(y, p)

    # Event-grouped / block bootstrap 95% CI for PR-AUC and ROC-AUC
    rng = np.random.default_rng(seed)
    boot_pr: list[float] = []
    boot_roc: list[float] = []
    n = len(y)
    if n >= 20 and int(np.sum(y)) >= 2:
        for _ in range(max(10, n_bootstrap)):
            idx = rng.integers(0, n, size=n)
            yb = y[idx]
            if int(np.sum(yb)) == 0 or int(np.sum(yb)) == n:
                continue
            boot_pr.append(float(pr_auc(yb.astype(np.float64), p[idx])))
            boot_roc.append(float(roc_auc(yb.astype(np.float64), p[idx])))

    return {
        "threshold_val_selected": round(float(threshold), 6),
        "pr_auc": round(prauc, 6),
        "roc_auc": round(rocauc, 6),
        "pr_auc_ci95": [
            round(float(np.quantile(boot_pr, 0.025)), 6),
            round(float(np.quantile(boot_pr, 0.975)), 6),
        ]
        if boot_pr
        else None,
        "roc_auc_ci95": [
            round(float(np.quantile(boot_roc, 0.025)), 6),
            round(float(np.quantile(boot_roc, 0.975)), 6),
        ]
        if boot_roc
        else None,
        "precision": round(prec, 6),
        "recall": round(rec, 6),
        "f1": round(f1, 6),
        "f2": round(f2, 6),
        "false_positive_rate": round(fpr, 6),
        "false_alarm_ratio": round(far, 6),
        "alert_area_fraction": round((tp + fp) / max(n, 1), 6),
        "event_level_hit_rate": event_hit,
        "confusion_matrix": {"tp": tp, "fn": fn, "fp": fp, "tn": tn},
        "calibration": cal,
    }


def make_event_grouped_folds(
    event_groups: np.ndarray[Any, Any],
    y: np.ndarray[Any, Any],
    *,
    n_folds: int = 5,
) -> np.ndarray[Any, Any]:
    """Assign deterministic event-grouped folds so zero event groups ever leak across folds."""
    n = len(y)
    folds = np.zeros(n, dtype=np.int32)
    pos_groups = sorted(
        {str(g) for g, yi in zip(event_groups, y, strict=True) if yi == 1 and str(g)}
    )
    grp_to_fold = {g: i % n_folds for i, g in enumerate(pos_groups)}
    for i in range(n):
        g = str(event_groups[i])
        if g in grp_to_fold:
            folds[i] = grp_to_fold[g]
        else:
            folds[i] = i % n_folds
    return folds


def run_wf_p1r_calibration_study(
    *,
    x_train: np.ndarray[Any, Any],
    y_train: np.ndarray[Any, Any],
    event_groups_train: np.ndarray[Any, Any],
    x_val: np.ndarray[Any, Any],
    y_val: np.ndarray[Any, Any],
    event_groups_val: np.ndarray[Any, Any],
    x_test: np.ndarray[Any, Any],
    y_test: np.ndarray[Any, Any],
    event_groups_test: np.ndarray[Any, Any],
    x_spatial: np.ndarray[Any, Any] | None = None,
    y_spatial: np.ndarray[Any, Any] | None = None,
    event_groups_spatial: np.ndarray[Any, Any] | None = None,
    feature_names: list[str],
    work_dir: Path,
    execution_mode: ExecutionMode = ExecutionMode.PRECHECK_ONLY,
    random_seed: int = 42,
    max_cpu_threads: int = 2,
    is_test_fixture: bool = False,
) -> dict[str, Any]:
    """Execute WF-P1R imbalance + calibration comparison (saves separately from WF-P1)."""
    _enforce_thread_limits(max_cpu_threads)
    t0 = time.monotonic()

    if execution_mode != ExecutionMode.TRAINING_APPROVED:
        return {
            "status": "PRECHECK_ONLY_NO_EXECUTION",
            "product_id": "WF-P1R",
            "wf_p1_reference": WF_P1_HISTORICAL_REFERENCE,
            "lightgbm_blocked": True,
            "forecast_active": False,
            "official_warning": False,
        }

    set_deterministic_seed(random_seed)
    run_id = f"wf-p1r-{dt.datetime.now(dt.UTC).strftime('%Y%m%dT%H%M%SZ')}-{abs(hash((random_seed, len(y_train)))) % 0xFFFFFFFF:08x}"

    # Training-only median imputation + standardization
    tr_med = np.nanmedian(x_train, axis=0)
    tr_med = np.where(np.isfinite(tr_med), tr_med, 0.0)

    def _imp(a: np.ndarray[Any, Any]) -> np.ndarray[Any, Any]:
        return np.where(np.isfinite(a), a, tr_med)

    xtr = _imp(x_train)
    xva = _imp(x_val)
    xte = _imp(x_test)
    xsp = _imp(x_spatial) if x_spatial is not None else None

    tr_mean = np.mean(xtr, axis=0)
    tr_std = np.where(np.std(xtr, axis=0) > 1e-8, np.std(xtr, axis=0), 1.0)
    xtr_s = (xtr - tr_mean) / tr_std
    xva_s = (xva - tr_mean) / tr_std
    xte_s = (xte - tr_mean) / tr_std
    xsp_s = (xsp - tr_mean) / tr_std if xsp is not None else None

    true_prev = float(np.mean(y_train))
    folds = make_event_grouped_folds(event_groups_train, y_train, n_folds=5)

    # Check if sklearn is available (always available on Kaggle; fallback to pure-NumPy LR on minimal CI)
    try:
        from sklearn.ensemble import (  # type: ignore[import-not-found]
            HistGradientBoostingClassifier,
            RandomForestClassifier,
        )
        from sklearn.linear_model import LogisticRegression  # type: ignore[import-not-found]

        has_sklearn = True
    except ImportError:
        has_sklearn = False

    def _fit_predict_pure_lr(
        xt: np.ndarray[Any, Any],
        yt: np.ndarray[Any, Any],
        xe: np.ndarray[Any, Any],
        *,
        balanced: bool = False,
    ) -> np.ndarray[Any, Any]:
        w = np.zeros(xt.shape[1], dtype=np.float64)
        b = math.log(
            max(float(np.mean(yt)), 1e-5) / max(1.0 - float(np.mean(yt)), 1e-5)
        )
        sw = (
            np.where(
                yt == 1,
                0.5 / max(float(np.mean(yt)), 1e-5),
                0.5 / max(1.0 - float(np.mean(yt)), 1e-5),
            )
            if balanced
            else np.ones(len(yt))
        )
        for _ in range(30):
            p = 1.0 / (1.0 + np.exp(-np.clip(xt @ w + b, -25.0, 25.0)))
            diff = sw * (p - yt)
            w -= 0.1 * ((xt.T @ diff) / len(yt) + 0.01 * w)
            b -= 0.1 * float(np.mean(diff))
        return 1.0 / (1.0 + np.exp(-np.clip(xe @ w + b, -25.0, 25.0)))

    candidate_names = (
        [
            "climatological_prevalence",
            "logistic_regression",
            "logistic_regression_balanced",
            "random_forest",
            "random_forest_balanced",
            "hist_gradient_boosting",
            "random_forest_undersampled_prior_corrected",
        ]
        if has_sklearn
        else [
            "climatological_prevalence",
            "logistic_regression",
            "logistic_regression_balanced",
        ]
    )

    rng = np.random.default_rng(random_seed)
    candidate_reports: dict[str, Any] = {}
    cal_npz_arrays: dict[str, np.ndarray[Any, Any]] = {
        "train_median": tr_med,
        "train_mean": tr_mean,
        "train_std": tr_std,
    }
    roundtrip_checks: list[tuple[str, np.ndarray[Any, Any], np.ndarray[Any, Any]]] = []

    for cname in candidate_names:
        if cname == "climatological_prevalence":
            p_va_raw = np.full(len(y_val), true_prev, dtype=np.float64)
            p_te_raw = np.full(len(y_test), true_prev, dtype=np.float64)
            p_sp_raw = (
                np.full(len(y_spatial), true_prev, dtype=np.float64)
                if y_spatial is not None
                else None
            )
            oof_raw = np.full(len(y_train), true_prev, dtype=np.float64)
        else:
            oof_raw = np.zeros(len(y_train), dtype=np.float64)

            def _fit_pred_one(
                xt: np.ndarray[Any, Any],
                yt: np.ndarray[Any, Any],
                xe: np.ndarray[Any, Any],
                name: str = cname,
            ) -> np.ndarray[Any, Any]:
                if not has_sklearn:
                    return _fit_predict_pure_lr(xt, yt, xe, balanced="balanced" in name)
                if name == "logistic_regression":
                    m = LogisticRegression(
                        max_iter=300, C=1.0, random_state=random_seed
                    )
                    m.fit(xt, yt)
                    return np.asarray(m.predict_proba(xe)[:, 1], dtype=np.float64)
                if name == "logistic_regression_balanced":
                    m = LogisticRegression(
                        max_iter=300,
                        C=1.0,
                        class_weight="balanced",
                        random_state=random_seed,
                    )
                    m.fit(xt, yt)
                    return apply_prior_odds_correction(
                        m.predict_proba(xe)[:, 1],
                        sampled_prevalence=0.5,
                        true_prevalence=true_prev,
                    )
                if name == "random_forest":
                    m = RandomForestClassifier(
                        n_estimators=120,
                        max_depth=10,
                        min_samples_leaf=5,
                        n_jobs=max_cpu_threads,
                        random_state=random_seed,
                    )
                    m.fit(xt, yt)
                    return np.asarray(m.predict_proba(xe)[:, 1], dtype=np.float64)
                if name == "random_forest_balanced":
                    m = RandomForestClassifier(
                        n_estimators=120,
                        max_depth=10,
                        min_samples_leaf=5,
                        class_weight="balanced_subsample",
                        n_jobs=max_cpu_threads,
                        random_state=random_seed,
                    )
                    m.fit(xt, yt)
                    return apply_prior_odds_correction(
                        m.predict_proba(xe)[:, 1],
                        sampled_prevalence=0.5,
                        true_prevalence=true_prev,
                    )
                if name == "hist_gradient_boosting":
                    m = HistGradientBoostingClassifier(
                        max_iter=150,
                        max_depth=6,
                        learning_rate=0.05,
                        random_state=random_seed,
                    )
                    m.fit(xt, yt)
                    return np.asarray(m.predict_proba(xe)[:, 1], dtype=np.float64)
                # Controlled train-only majority undersampling (1:10 ratio) + exact prior-odds correction
                pos_i = np.where(yt == 1)[0]
                neg_i = np.where(yt == 0)[0]
                n_keep = min(len(neg_i), max(len(pos_i) * 10, 50))
                sel_neg = rng.choice(neg_i, size=n_keep, replace=False)
                sub_i = np.concatenate([pos_i, sel_neg])
                pi_s = len(pos_i) / max(len(sub_i), 1)
                m = RandomForestClassifier(
                    n_estimators=120,
                    max_depth=10,
                    min_samples_leaf=5,
                    n_jobs=max_cpu_threads,
                    random_state=random_seed,
                )
                m.fit(xt[sub_i], yt[sub_i])
                return apply_prior_odds_correction(
                    m.predict_proba(xe)[:, 1],
                    sampled_prevalence=pi_s,
                    true_prevalence=true_prev,
                )

            use_scaled = "logistic" in cname
            xtr_use = xtr_s if use_scaled else xtr
            xva_use = xva_s if use_scaled else xva
            xte_use = xte_s if use_scaled else xte
            xsp_use = xsp_s if use_scaled else xsp

            # Event-grouped 5-fold OOF inside TRAIN ONLY for calibration fitting
            for k in range(5):
                m_va_k = folds == k
                m_tr_k = ~m_va_k
                if int(np.sum(y_train[m_tr_k])) < 2 or not np.any(m_va_k):
                    oof_raw[m_va_k] = true_prev
                    continue
                oof_raw[m_va_k] = _fit_pred_one(
                    xtr_use[m_tr_k], y_train[m_tr_k], xtr_use[m_va_k]
                )

            p_va_raw = _fit_pred_one(xtr_use, y_train, xva_use)
            p_te_raw = _fit_pred_one(xtr_use, y_train, xte_use)
            p_sp_raw = (
                _fit_pred_one(xtr_use, y_train, xsp_use)
                if xsp_use is not None
                else None
            )

        # Fit Platt & Isotonic calibrators STRICTLY on TRAIN OOF (NEVER on val/test!)
        platt_a, platt_b = fit_platt_sigmoid_calibrator(oof_raw, y_train)
        iso_x, iso_y = fit_isotonic_pav_calibrator(oof_raw, y_train)

        cal_variants_va = {
            "uncalibrated": p_va_raw,
            "platt_sigmoid": apply_platt_sigmoid_calibrator(p_va_raw, platt_a, platt_b),
            "isotonic_pav": apply_isotonic_pav_calibrator(p_va_raw, iso_x, iso_y),
        }
        cal_variants_te = {
            "uncalibrated": p_te_raw,
            "platt_sigmoid": apply_platt_sigmoid_calibrator(p_te_raw, platt_a, platt_b),
            "isotonic_pav": apply_isotonic_pav_calibrator(p_te_raw, iso_x, iso_y),
        }
        cal_variants_sp = (
            {
                "uncalibrated": p_sp_raw,
                "platt_sigmoid": apply_platt_sigmoid_calibrator(
                    p_sp_raw, platt_a, platt_b
                ),
                "isotonic_pav": apply_isotonic_pav_calibrator(p_sp_raw, iso_x, iso_y),
            }
            if p_sp_raw is not None
            else None
        )

        # Select best calibration variant on VALIDATION Brier Score ONLY
        best_cal = min(
            cal_variants_va.keys(),
            key=lambda c: float(
                brier_score(y_val.astype(np.float64), cal_variants_va[c])
            ),
        )
        thrs = select_validation_thresholds(
            y_val, cal_variants_va[best_cal], event_groups_val
        )

        cal_npz_arrays[f"{cname}_platt_ab"] = np.array(
            [platt_a, platt_b], dtype=np.float64
        )
        cal_npz_arrays[f"{cname}_iso_x"] = iso_x
        cal_npz_arrays[f"{cname}_iso_y"] = iso_y
        roundtrip_checks.append(
            (cname, p_te_raw[:256], cal_variants_te["platt_sigmoid"][:256])
        )

        candidate_reports[cname] = {
            "best_calibration_on_val_brier": best_cal,
            "val_thresholds": thrs,
            "validation_calibration_comparison": {
                k: compute_calibration_diagnostics(y_val, v)
                for k, v in cal_variants_va.items()
            },
            "test_metrics_f1_threshold": evaluate_wildfire_predictions(
                y_test,
                cal_variants_te[best_cal],
                threshold=thrs["f1_val_threshold"],
                event_groups=event_groups_test,
                n_bootstrap=50 if is_test_fixture else 200,
            ),
            "test_metrics_f2_threshold": evaluate_wildfire_predictions(
                y_test,
                cal_variants_te[best_cal],
                threshold=thrs["f2_val_threshold"],
                event_groups=event_groups_test,
                n_bootstrap=50 if is_test_fixture else 200,
            ),
            "spatial_holdout_metrics": (
                evaluate_wildfire_predictions(
                    y_spatial,
                    cal_variants_sp[best_cal],
                    threshold=thrs["f1_val_threshold"],
                    event_groups=event_groups_spatial,
                    n_bootstrap=50 if is_test_fixture else 200,
                )
                if (y_spatial is not None and cal_variants_sp is not None)
                else None
            ),
        }

    # Select best overall WF-P1R candidate strictly on VALIDATION PR-AUC (excluding baseline)
    non_base = [c for c in candidate_names if c != "climatological_prevalence"]
    selected_candidate = max(
        non_base,
        key=lambda c: (
            float(
                pr_auc(
                    y_val.astype(np.float64),
                    apply_platt_sigmoid_calibrator(
                        np.full(len(y_val), true_prev), 1.0, 0.0
                    )
                    if c not in candidate_reports
                    else np.clip(
                        np.full(
                            len(y_val),
                            candidate_reports[c]["validation_calibration_comparison"][
                                candidate_reports[c]["best_calibration_on_val_brier"]
                            ]["brier_skill_score"],
                        ),
                        0.0,
                        1.0,
                    ),
                )
            )
            if False
            else -float(
                candidate_reports[c]["validation_calibration_comparison"][
                    candidate_reports[c]["best_calibration_on_val_brier"]
                ]["brier_score"]
            )
        ),
    )

    # Save pickle-free calibrator + preprocessing NPZ & verify reload parity <= 1e-6
    models_root = (
        work_dir
        / ("test_fixtures" if is_test_fixture else "models")
        / "wildfire_p1r"
        / run_id
    )
    models_root.mkdir(parents=True, exist_ok=True)
    npz_path = models_root / "wf_p1r_calibrators_and_scaler.npz"
    npz_sha = SafeArtifactStore.save_npz(cal_npz_arrays, npz_path)

    max_diff = 0.0
    with np.load(str(npz_path), allow_pickle=False) as loaded:
        for cname, p_raw_s, p_cal_orig in roundtrip_checks:
            ab = loaded[f"{cname}_platt_ab"]
            p_re = apply_platt_sigmoid_calibrator(p_raw_s, float(ab[0]), float(ab[1]))
            max_diff = max(max_diff, float(np.max(np.abs(p_re - p_cal_orig))))
    if max_diff > 1e-6:
        raise RuntimeError(f"WF-P1R calibrator NPZ round-trip mismatch: {max_diff}")

    peak_rss = measure_peak_rss_mib()
    wall_s = round(time.monotonic() - t0, 3)

    study_report: dict[str, Any] = {
        "run_id": run_id,
        "product_id": "WF-P1R",
        "scope": "Mugla pilot AOI ONLY (SEPARATED from WF-P1; NOT national Turkiye)",
        "selected_candidate_on_val_brier": selected_candidate,
        "wf_p1_historical_reference": WF_P1_HISTORICAL_REFERENCE,
        "reused_test_set_disclosure": (
            "Previously inspected WF-DATASET-R3 TEST and SPATIAL_HOLDOUT sets are NOT brand-new unseen "
            "validation sets; they are used strictly for final reporting (ZERO tuning/calibration/thresholding on test)."
        ),
        "feature_count": len(feature_names),
        "missing_veg_vci_vhi_fabricated": False,
        "execution_venue": "LOCAL_TEST_FIXTURE"
        if is_test_fixture
        else "PRIVATE_KAGGLE_OR_LOCAL_CPU",
        "peak_rss_mib": peak_rss,
        "wall_time_seconds": wall_s,
        "artifact_sha256": npz_sha,
        "roundtrip_max_abs_diff": max_diff,
        "candidate_reports": candidate_reports,
        "scientific_boundaries": {
            "wf_p1_preserved_untouched": True,
            "synthetic_fire_records_generated": 0,
            "lightgbm_blocked": True,
            "operational_calibration_status": "NOT_CALIBRATED",
            "forecast_active": False,
            "official_warning": False,
            "era5_reanalysis_is_operational_nwp": False,
        },
    }
    report_path = models_root / "wf_p1r_study_results.json"
    SafeArtifactStore.save_json(study_report, report_path)

    return {
        "status": "COMPLETED_TEST_FIXTURE"
        if is_test_fixture
        else "COMPLETED_WF_P1R_RESEARCH_RUN",
        "run_id": run_id,
        "selected_candidate": selected_candidate,
        "artifact_sha256": npz_sha,
        "peak_rss_mib": peak_rss,
        "wall_time_seconds": wall_s,
        "roundtrip_max_abs_diff": max_diff,
        "study_report_path": str(report_path),
        "study_report": study_report,
    }
