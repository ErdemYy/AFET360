"""AFET360 MODEL-02R — LS-P1 Rize Pilot Positive-Unlabeled (PU) Landslide Susceptibility Engine.

Strict scientific & safety boundaries:
- Positive-Unlabeled (PU) learning ONLY: negative_label_count = 0. Unlabeled slope units are
  NEVER treated as verified true negatives.
- Class prior P(y=1) is UNKNOWN without mapping observation coverage polygons; SCAR assumption
  violation (spatial concentration in Kaptanpasa) is explicitly reported.
- Zero reliable-negative pseudo-labeling (no fabricated negatives).
- Spatial block CV >= 5 km with atomic connected-component landslide_group_id merging so the
  same landslide geometry NEVER leaks across folds.
- Preprocessing (median imputation, z-score standardization) fitted strictly inside each
  training fold ONLY.
- LightGBM security block remains active (lightgbm_blocked=True).
- Pure-NumPy + stdlib execution with <= 2 CPU threads, Peak RSS << 2 GiB, and mandatory
  pickle-free (allow_pickle=False NPZ + JSON + SHA-256) round-trip parity <= 1e-6 via
  ReloadedModel for all 4 compared models.
- Rize pilot scope only; national Turkey generalization is strictly forbidden.
- forecast_active=false, official_warning=false, calibration_status=NOT_CALIBRATED.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any

import numpy as np

from .contracts import ExecutionMode, ResourceUsageReport
from .engine import HazardTrainingRunner, measure_peak_rss_mib, set_deterministic_seed
from .metrics import evaluate_baseline_beat, pu_learning_metrics, roc_auc
from .security import SafeArtifactStore, compute_sha256
from .serialization import SerializedModelRecord, save_and_verify_model_roundtrip

PARITY_TOLERANCE = 1e-6


def _enforce_thread_limits(max_threads: int = 2) -> None:
    """Cap BLAS/OpenMP threads to <= max_threads for local CPU discipline."""
    val = str(max_threads)
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[var] = val


def _sigmoid(z: np.ndarray[Any, Any]) -> np.ndarray[Any, Any]:
    return np.asarray(1.0 / (1.0 + np.exp(-np.clip(z, -500.0, 500.0))), dtype=np.float64)


# ---------------------------------------------------------------------------
# Spatial Block CV (>= 5 km) with Atomic Landslide-Geometry Group Integrity
# ---------------------------------------------------------------------------


def build_ls_spatial_block_folds(
    *,
    x_coords_m: np.ndarray[Any, Any],
    y_coords_m: np.ndarray[Any, Any],
    positive_mask: np.ndarray[Any, Any],
    landslide_group_id: np.ndarray[Any, Any],
    block_size_m: float = 5000.0,
    n_folds: int = 5,
    seed: int = 42,
) -> dict[str, Any]:
    """Build >= 5 km spatial block folds ensuring 0 landslide-geometry leakage across folds.

    Any slope units sharing a landslide_group_id are merged into the same spatial block
    before fold assignment. Fails closed if fewer than n_folds positive spatial blocks exist.
    """
    if block_size_m < 5000.0:
        raise ValueError(f"LS-P1 requires block_size_m >= 5000.0 m; got {block_size_m}.")

    n = len(positive_mask)
    x = np.asarray(x_coords_m, dtype=np.float64)
    y = np.asarray(y_coords_m, dtype=np.float64)
    pos = np.asarray(positive_mask, dtype=np.int8)
    grp = np.asarray(landslide_group_id, dtype=np.int64)

    x0, y0 = float(np.min(x)), float(np.min(y))
    raw_bx = np.floor((x - x0) / block_size_m).astype(np.int64)
    raw_by = np.floor((y - y0) / block_size_m).astype(np.int64)
    raw_block_key = raw_bx * 100_000 + raw_by

    # Merge any slope units sharing the same landslide_group_id into a single atomic block key
    # (deterministic canonical key = smallest raw_block_key in the group)
    grp_to_block: dict[int, int] = {}
    for i in range(n):
        g = int(grp[i])
        bk = int(raw_block_key[i])
        if g not in grp_to_block or bk < grp_to_block[g]:
            grp_to_block[g] = bk

    atomic_block = np.array([grp_to_block[int(grp[i])] for i in range(n)], dtype=np.int64)
    unique_blocks = sorted({int(b) for b in atomic_block})

    pos_blocks: list[tuple[int, int]] = []
    unlabeled_blocks: list[int] = []
    for bk in unique_blocks:
        cnt_pos = int(np.sum((atomic_block == bk) & (pos == 1)))
        if cnt_pos > 0:
            pos_blocks.append((bk, cnt_pos))
        else:
            unlabeled_blocks.append(bk)

    if len(pos_blocks) < n_folds:
        raise ValueError(
            f"INSUFFICIENT_SPATIAL_SUPPORT: only {len(pos_blocks)} positive >={block_size_m/1000:.0f} km "
            f"blocks available for {n_folds}-fold spatial CV (fail-closed)."
        )

    # Sort positive blocks by positive count descending and assign round-robin to folds 0..n_folds-1
    pos_blocks.sort(key=lambda item: (-item[1], item[0]))
    block_to_fold: dict[int, int] = {}
    fold_pos_totals = [0] * n_folds
    for bk, cnt_pos in pos_blocks:
        target_fold = int(np.argmin(fold_pos_totals))
        block_to_fold[bk] = target_fold
        fold_pos_totals[target_fold] += cnt_pos

    # Deterministically distribute unlabeled blocks across folds
    rng = np.random.default_rng(seed)
    unlabeled_arr = np.array(unlabeled_blocks, dtype=np.int64)
    rng.shuffle(unlabeled_arr)
    for idx_u, bk in enumerate(unlabeled_arr.tolist()):
        block_to_fold[int(bk)] = idx_u % n_folds

    fold_ids = np.array([block_to_fold[int(atomic_block[i])] for i in range(n)], dtype=np.int32)

    # Independent leakage verification: 0 landslide groups split, 0 atomic blocks split
    ls_group_leakage = 0
    for g in np.unique(grp):
        if len(np.unique(fold_ids[grp == g])) > 1:
            ls_group_leakage += 1
    block_leakage = 0
    for bk in unique_blocks:
        if len(np.unique(fold_ids[atomic_block == bk])) > 1:
            block_leakage += 1
    if ls_group_leakage != 0 or block_leakage != 0:
        raise RuntimeError(
            f"Spatial fold integrity violated: ls_group_leakage={ls_group_leakage}, block_leakage={block_leakage}"
        )

    folds: list[tuple[np.ndarray[Any, Any], np.ndarray[Any, Any]]] = []
    fold_summary: list[dict[str, Any]] = []
    for f in range(n_folds):
        val_idx = np.flatnonzero(fold_ids == f)
        tr_idx = np.flatnonzero(fold_ids != f)
        folds.append((tr_idx, val_idx))
        fold_summary.append(
            {
                "fold": f,
                "train_units": int(len(tr_idx)),
                "train_positives": int(np.sum(pos[tr_idx] == 1)),
                "val_units": int(len(val_idx)),
                "val_positives": int(np.sum(pos[val_idx] == 1)),
            }
        )

    separate_holdout_feasible = len(pos_blocks) >= (n_folds + 1)
    return {
        "folds": folds,
        "fold_ids": fold_ids,
        "fold_summary": fold_summary,
        "block_size_m": block_size_m,
        "total_atomic_blocks": len(unique_blocks),
        "positive_atomic_blocks": len(pos_blocks),
        "positive_block_counts": [{"block_id": b, "positives": c} for b, c in pos_blocks],
        "landslide_geometry_leakage_count": ls_group_leakage,
        "spatial_block_leakage_count": block_leakage,
        "separate_spatial_holdout_status": (
            "FEASIBLE"
            if separate_holdout_feasible
            else f"INSUFFICIENT_SPATIAL_SUPPORT_ONLY_{len(pos_blocks)}_POSITIVE_5KM_BLOCKS"
        ),
    }


# ---------------------------------------------------------------------------
# Strict In-Fold Preprocessing (Median Impute + Z-Score Scale)
# ---------------------------------------------------------------------------


def _fit_preprocess(x_train: np.ndarray[Any, Any]) -> tuple[np.ndarray[Any, Any], np.ndarray[Any, Any], np.ndarray[Any, Any]]:
    n_feat = x_train.shape[1]
    medians = np.zeros(n_feat, dtype=np.float64)
    for j in range(n_feat):
        col = x_train[:, j]
        fin = col[np.isfinite(col)]
        medians[j] = float(np.median(fin)) if len(fin) > 0 else 0.0
    imputed = np.where(np.isfinite(x_train), x_train, medians[None, :])
    mean = np.mean(imputed, axis=0)
    scale = np.std(imputed, axis=0)
    scale = np.where(scale < 1e-9, 1.0, scale)
    return medians, mean, scale


def _apply_preprocess(
    x: np.ndarray[Any, Any],
    medians: np.ndarray[Any, Any],
    mean: np.ndarray[Any, Any],
    scale: np.ndarray[Any, Any],
) -> np.ndarray[Any, Any]:
    imputed = np.where(np.isfinite(x), x, medians[None, :])
    return np.asarray((imputed - mean[None, :]) / scale[None, :], dtype=np.float64)


# ---------------------------------------------------------------------------
# Pure-NumPy PU Models (100% ReloadedModel-Compatible Pickle-Free Arrays)
# ---------------------------------------------------------------------------


def _fit_predict_slope_fr(
    x_tr: np.ndarray[Any, Any], y_tr: np.ndarray[Any, Any], x_va: np.ndarray[Any, Any]
) -> tuple[np.ndarray[Any, Any], dict[str, Any], dict[str, np.ndarray[Any, Any]]]:
    """Simple scientific baseline: Slope-only Frequency Ratio (feature 0 = slope_mean_deg)."""
    s_tr = x_tr[:, 0]
    s_va = x_va[:, 0]
    fin = s_tr[np.isfinite(s_tr)]
    edges = np.quantile(fin, np.linspace(0.0, 1.0, 6))
    # Ensure strictly increasing bin edges
    for k in range(1, len(edges)):
        if edges[k] <= edges[k - 1]:
            edges[k] = edges[k - 1] + 1e-6
    edges[-1] += 1e-6
    pos_rate = max(float(np.mean(y_tr == 1)), 1e-6)
    weights = np.ones(len(edges) - 1, dtype=np.float64)
    for b in range(len(weights)):
        m = (s_tr >= edges[b]) & (s_tr < edges[b + 1])
        if np.any(m):
            # Laplace-smoothed frequency ratio to avoid degenerate zero weights
            p_bin = (float(np.sum(y_tr[m] == 1)) + 0.5 * pos_rate) / (float(np.sum(m)) + 0.5)
            weights[b] = p_bin / pos_rate
    preds = weights[np.clip(np.digitize(s_va, edges) - 1, 0, len(weights) - 1)]
    return (
        np.asarray(preds, dtype=np.float64),
        {"model_type": "frequency_ratio", "feature_name": "slope_mean_deg"},
        {"bin_edges": edges.astype(np.float64), "bin_weights": weights.astype(np.float64)},
    )


def _fit_predict_pu_logistic(
    x_tr: np.ndarray[Any, Any],
    y_tr: np.ndarray[Any, Any],
    x_va: np.ndarray[Any, Any],
    *,
    c_reg: float = 0.5,
    max_iter: int = 200,
) -> tuple[np.ndarray[Any, Any], dict[str, Any], dict[str, np.ndarray[Any, Any]]]:
    """Class-balanced L2-regularized PU Logistic Regression (strictly in-fold preprocessing)."""
    medians, mean, scale = _fit_preprocess(x_tr)
    xs_tr = _apply_preprocess(x_tr, medians, mean, scale)
    xs_va = _apply_preprocess(x_va, medians, mean, scale)

    n, d = xs_tr.shape
    n_pos = max(int(np.sum(y_tr == 1)), 1)
    n_u = max(n - n_pos, 1)
    # Class-balanced P-vs-U weights (sum to n)
    w_sample = np.where(y_tr == 1, n / (2.0 * n_pos), n / (2.0 * n_u)).astype(np.float64)
    y_f = y_tr.astype(np.float64)

    w = np.zeros(d, dtype=np.float64)
    b = 0.0
    lam = 1.0 / max(c_reg * n, 1e-6)

    # Iteratively Reweighted Least Squares (damped Newton) — converges in ~15 iterations
    for _ in range(max_iter):
        logits = xs_tr @ w + b
        p = _sigmoid(logits)
        r = w_sample * (p - y_f)
        grad_w = (xs_tr.T @ r) / n + lam * w
        grad_b = float(np.sum(r)) / n
        if float(np.max(np.abs(grad_w))) < 1e-7 and abs(grad_b) < 1e-7:
            break
        s = w_sample * np.maximum(p * (1.0 - p), 1e-6)
        h_ww = (xs_tr.T * s) @ xs_tr / n + (lam + 1e-6) * np.eye(d, dtype=np.float64)
        h_wb = (xs_tr.T @ s) / n
        h_bb = float(np.sum(s)) / n + 1e-6
        h_full = np.empty((d + 1, d + 1), dtype=np.float64)
        h_full[:d, :d] = h_ww
        h_full[:d, d] = h_wb
        h_full[d, :d] = h_wb
        h_full[d, d] = h_bb
        g_full = np.append(grad_w, grad_b)
        try:
            step = np.linalg.solve(h_full, g_full)
        except np.linalg.LinAlgError:
            step = 0.1 * g_full
        w -= step[:d]
        b -= float(step[d])

    preds = _sigmoid(xs_va @ w + b)
    arrays = {
        "imputer_medians": medians,
        "scaler_mean": mean,
        "scaler_scale": scale,
        "coef": w.astype(np.float64),
        "intercept": np.array([b], dtype=np.float64),
    }
    return preds, {"model_type": "logistic_regression"}, arrays


def _build_cart_tree(
    x: np.ndarray[Any, Any],
    y: np.ndarray[Any, Any],
    weights: np.ndarray[Any, Any],
    *,
    max_depth: int,
    min_samples_leaf: int,
    max_features: int,
    rng: np.random.Generator,
) -> dict[str, np.ndarray[Any, Any]]:
    """Build a single multi-depth weighted Gini CART tree in ReloadedModel array format."""
    left_list: list[int] = []
    right_list: list[int] = []
    feat_list: list[int] = []
    thresh_list: list[float] = []
    prob_list: list[float] = []

    n_feat = x.shape[1]

    def _recurse(indices: np.ndarray[Any, Any], depth: int) -> int:
        node_id = len(left_list)
        w_sub = weights[indices]
        y_sub = y[indices]
        w_tot = float(np.sum(w_sub))
        w_pos = float(np.sum(w_sub[y_sub == 1]))
        p_pos = w_pos / max(w_tot, 1e-12)

        left_list.append(-1)
        right_list.append(-1)
        feat_list.append(-2)
        thresh_list.append(-2.0)
        prob_list.append(p_pos)

        if depth >= max_depth or len(indices) < 2 * min_samples_leaf or p_pos <= 1e-9 or p_pos >= 1.0 - 1e-9:
            return node_id

        parent_gini = 2.0 * p_pos * (1.0 - p_pos)
        best_gain = 1e-9
        best_f = -1
        best_t = 0.0
        best_left: np.ndarray[Any, Any] | None = None
        best_right: np.ndarray[Any, Any] | None = None

        cand_feats = rng.choice(n_feat, size=min(max_features, n_feat), replace=False)
        for f_idx in cand_feats:
            vals = x[indices, int(f_idx)]
            uniq = np.unique(vals)
            if len(uniq) < 2:
                continue
            # Evaluate up to 16 quantile thresholds for speed and stability
            if len(uniq) > 17:
                qs = np.quantile(vals, np.linspace(0.06, 0.94, 16))
                thresholds = np.unique(qs)
            else:
                thresholds = 0.5 * (uniq[:-1] + uniq[1:])
            for t in thresholds:
                l_mask = vals <= t
                n_l = int(np.sum(l_mask))
                n_r = len(indices) - n_l
                if n_l < min_samples_leaf or n_r < min_samples_leaf:
                    continue
                w_l = float(np.sum(w_sub[l_mask]))
                w_r = w_tot - w_l
                if w_l <= 1e-12 or w_r <= 1e-12:
                    continue
                p_l = float(np.sum(w_sub[l_mask & (y_sub == 1)])) / w_l
                p_r = (w_pos - p_l * w_l) / w_r
                gini_split = (w_l / w_tot) * (2.0 * p_l * (1.0 - p_l)) + (w_r / w_tot) * (
                    2.0 * p_r * (1.0 - p_r)
                )
                gain = parent_gini - gini_split
                if gain > best_gain:
                    best_gain = gain
                    best_f = int(f_idx)
                    best_t = float(t)
                    best_left = indices[l_mask]
                    best_right = indices[~l_mask]

        if best_f >= 0 and best_left is not None and best_right is not None:
            feat_list[node_id] = best_f
            thresh_list[node_id] = best_t
            left_list[node_id] = _recurse(best_left, depth + 1)
            right_list[node_id] = _recurse(best_right, depth + 1)
        return node_id

    _recurse(np.arange(len(y), dtype=np.int64), 0)
    return {
        "children_left": np.array(left_list, dtype=np.int32),
        "children_right": np.array(right_list, dtype=np.int32),
        "feature": np.array(feat_list, dtype=np.int32),
        "threshold": np.array(thresh_list, dtype=np.float64),
        "pos_prob": np.array(prob_list, dtype=np.float64),
    }


def _eval_cart_tree(x: np.ndarray[Any, Any], tree: dict[str, np.ndarray[Any, Any]]) -> np.ndarray[Any, Any]:
    left = tree["children_left"]
    right = tree["children_right"]
    feat = tree["feature"]
    thresh = tree["threshold"]
    prob = tree["pos_prob"]
    nodes = np.zeros(x.shape[0], dtype=np.int32)
    while True:
        active = left[nodes] != -1
        if not np.any(active):
            break
        ai = np.flatnonzero(active)
        an = nodes[ai]
        go_l = x[ai, feat[an]] <= thresh[an]
        nodes[ai] = np.where(go_l, left[an], right[an])
    return np.asarray(prob[nodes], dtype=np.float64)


def _fit_predict_pu_rf(
    x_tr: np.ndarray[Any, Any],
    y_tr: np.ndarray[Any, Any],
    x_va: np.ndarray[Any, Any],
    *,
    n_trees: int = 40,
    max_depth: int = 4,
    min_samples_leaf: int = 5,
    seed: int = 42,
) -> tuple[np.ndarray[Any, Any], dict[str, Any], dict[str, np.ndarray[Any, Any]]]:
    """PU Random Forest: bagged multi-depth CART trees with stratified P + balanced U bootstrap."""
    medians, mean, scale = _fit_preprocess(x_tr)
    xs_tr = _apply_preprocess(x_tr, medians, mean, scale)
    xs_va = _apply_preprocess(x_va, medians, mean, scale)

    rng = np.random.default_rng(seed)
    pos_idx = np.flatnonzero(y_tr == 1)
    u_idx = np.flatnonzero(y_tr == 0)
    max_feat = max(2, int(round(np.sqrt(xs_tr.shape[1]))))

    arrays: dict[str, np.ndarray[Any, Any]] = {
        "imputer_medians": medians,
        "scaler_mean": mean,
        "scaler_scale": scale,
    }
    preds_sum = np.zeros(xs_va.shape[0], dtype=np.float64)

    for t_i in range(n_trees):
        # PU bagging (Mordelet & Vert 2014): bootstrap positives + balanced subsample of unlabeled
        b_pos = rng.choice(pos_idx, size=len(pos_idx), replace=True)
        u_size = min(len(u_idx), max(len(pos_idx) * 4, 60))
        b_u = rng.choice(u_idx, size=u_size, replace=True)
        b_idx = np.concatenate([b_pos, b_u])
        yb = y_tr[b_idx]
        wb = np.where(yb == 1, float(u_size) / max(len(pos_idx), 1), 1.0).astype(np.float64)
        tree = _build_cart_tree(
            xs_tr[b_idx],
            yb,
            wb,
            max_depth=max_depth,
            min_samples_leaf=min_samples_leaf,
            max_features=max_feat,
            rng=rng,
        )
        preds_sum += _eval_cart_tree(xs_va, tree)
        arrays[f"t{t_i}_children_left"] = tree["children_left"]
        arrays[f"t{t_i}_children_right"] = tree["children_right"]
        arrays[f"t{t_i}_feature"] = tree["feature"]
        arrays[f"t{t_i}_threshold"] = tree["threshold"]
        arrays[f"t{t_i}_pos_prob"] = tree["pos_prob"]

    meta = {
        "model_type": "random_forest_classifier",
        "n_trees": n_trees,
        "input_dtype": "float64",
        "fallback_no_sklearn": True,
    }
    return preds_sum / max(n_trees, 1), meta, arrays


def _build_hgb_tree(
    x: np.ndarray[Any, Any],
    grad: np.ndarray[Any, Any],
    hess: np.ndarray[Any, Any],
    *,
    max_depth: int,
    min_samples_leaf: int,
    l2_reg: float,
    learning_rate: float,
) -> dict[str, np.ndarray[Any, Any]]:
    """Build a single Newton-step histogram regression tree for HistGradientBoosting."""
    left_list: list[int] = []
    right_list: list[int] = []
    feat_list: list[int] = []
    thresh_list: list[float] = []
    is_leaf_list: list[bool] = []
    miss_left_list: list[bool] = []
    val_list: list[float] = []

    n_feat = x.shape[1]

    def _recurse(indices: np.ndarray[Any, Any], depth: int) -> int:
        node_id = len(left_list)
        g_sum = float(np.sum(grad[indices]))
        h_sum = float(np.sum(hess[indices]))
        leaf_val = -learning_rate * g_sum / (h_sum + l2_reg)

        left_list.append(-1)
        right_list.append(-1)
        feat_list.append(0)
        thresh_list.append(0.0)
        is_leaf_list.append(True)
        miss_left_list.append(True)
        val_list.append(leaf_val)

        if depth >= max_depth or len(indices) < 2 * min_samples_leaf:
            return node_id

        parent_score = (g_sum * g_sum) / (h_sum + l2_reg)
        best_gain = 1e-7
        best_f = -1
        best_t = 0.0
        best_left: np.ndarray[Any, Any] | None = None
        best_right: np.ndarray[Any, Any] | None = None

        for f_idx in range(n_feat):
            vals = x[indices, f_idx]
            qs = np.unique(np.quantile(vals, np.linspace(0.08, 0.92, 12)))
            for t in qs:
                l_mask = vals <= t
                n_l = int(np.sum(l_mask))
                n_r = len(indices) - n_l
                if n_l < min_samples_leaf or n_r < min_samples_leaf:
                    continue
                g_l = float(np.sum(grad[indices[l_mask]]))
                h_l = float(np.sum(hess[indices[l_mask]]))
                g_r = g_sum - g_l
                h_r = h_sum - h_l
                gain = 0.5 * (
                    (g_l * g_l) / (h_l + l2_reg) + (g_r * g_r) / (h_r + l2_reg) - parent_score
                )
                if gain > best_gain:
                    best_gain = gain
                    best_f = f_idx
                    best_t = float(t)
                    best_left = indices[l_mask]
                    best_right = indices[~l_mask]

        if best_f >= 0 and best_left is not None and best_right is not None:
            is_leaf_list[node_id] = False
            feat_list[node_id] = best_f
            thresh_list[node_id] = best_t
            left_list[node_id] = _recurse(best_left, depth + 1)
            right_list[node_id] = _recurse(best_right, depth + 1)
        return node_id

    _recurse(np.arange(len(grad), dtype=np.int64), 0)
    return {
        "left": np.array(left_list, dtype=np.int32),
        "right": np.array(right_list, dtype=np.int32),
        "feature": np.array(feat_list, dtype=np.int32),
        "threshold": np.array(thresh_list, dtype=np.float64),
        "is_leaf": np.array(is_leaf_list, dtype=np.bool_),
        "missing_left": np.array(miss_left_list, dtype=np.bool_),
        "value": np.array(val_list, dtype=np.float64),
    }


def _eval_hgb_tree(x: np.ndarray[Any, Any], tree: dict[str, np.ndarray[Any, Any]]) -> np.ndarray[Any, Any]:
    left = tree["left"]
    right = tree["right"]
    feat = tree["feature"]
    thresh = tree["threshold"]
    is_leaf = tree["is_leaf"]
    val = tree["value"]
    nodes = np.zeros(x.shape[0], dtype=np.int32)
    while True:
        active = ~is_leaf[nodes]
        if not np.any(active):
            break
        ai = np.flatnonzero(active)
        an = nodes[ai]
        go_l = x[ai, feat[an]] <= thresh[an]
        nodes[ai] = np.where(go_l, left[an], right[an])
    return np.asarray(val[nodes], dtype=np.float64)


def _fit_predict_pu_hgb(
    x_tr: np.ndarray[Any, Any],
    y_tr: np.ndarray[Any, Any],
    x_va: np.ndarray[Any, Any],
    *,
    n_trees: int = 35,
    max_depth: int = 3,
    min_samples_leaf: int = 8,
    learning_rate: float = 0.08,
    l2_reg: float = 2.0,
) -> tuple[np.ndarray[Any, Any], dict[str, Any], dict[str, np.ndarray[Any, Any]]]:
    """Class-balanced PU HistGradientBoosting (LightGBM strictly blocked; pure NumPy)."""
    medians, mean, scale = _fit_preprocess(x_tr)
    xs_tr = _apply_preprocess(x_tr, medians, mean, scale)
    xs_va = _apply_preprocess(x_va, medians, mean, scale)

    n = len(y_tr)
    n_pos = max(int(np.sum(y_tr == 1)), 1)
    n_u = max(n - n_pos, 1)
    w_s = np.where(y_tr == 1, n / (2.0 * n_pos), n / (2.0 * n_u)).astype(np.float64)
    y_f = y_tr.astype(np.float64)

    baseline = 0.0
    raw_tr = np.full(n, baseline, dtype=np.float64)
    raw_va = np.full(xs_va.shape[0], baseline, dtype=np.float64)

    arrays: dict[str, np.ndarray[Any, Any]] = {
        "imputer_medians": medians,
        "scaler_mean": mean,
        "scaler_scale": scale,
        "baseline_prediction": np.array([baseline], dtype=np.float64),
    }

    for t_i in range(n_trees):
        p = _sigmoid(raw_tr)
        grad = w_s * (p - y_f)
        hess = w_s * np.maximum(p * (1.0 - p), 1e-6)
        tree = _build_hgb_tree(
            xs_tr,
            grad,
            hess,
            max_depth=max_depth,
            min_samples_leaf=min_samples_leaf,
            l2_reg=l2_reg,
            learning_rate=learning_rate,
        )
        raw_tr += _eval_hgb_tree(xs_tr, tree)
        raw_va += _eval_hgb_tree(xs_va, tree)
        arrays[f"h{t_i}_left"] = tree["left"]
        arrays[f"h{t_i}_right"] = tree["right"]
        arrays[f"h{t_i}_feature"] = tree["feature"]
        arrays[f"h{t_i}_threshold"] = tree["threshold"]
        arrays[f"h{t_i}_is_leaf"] = tree["is_leaf"]
        arrays[f"h{t_i}_missing_left"] = tree["missing_left"]
        arrays[f"h{t_i}_value"] = tree["value"]

    meta = {
        "model_type": "hist_gbdt_classifier",
        "n_trees": n_trees,
        "input_dtype": "float64",
    }
    return _sigmoid(raw_va), meta, arrays


# ---------------------------------------------------------------------------
# PU Evaluation Metrics (No Classical True-Negative Claims)
# ---------------------------------------------------------------------------


def evaluate_pu_fold(y_pos: np.ndarray[Any, Any], scores: np.ndarray[Any, Any]) -> dict[str, float]:
    """Compute PU-appropriate ranking and enrichment metrics on a held-out spatial fold."""
    base = pu_learning_metrics(y_pos, scores, top_fraction=0.20)
    top10 = pu_learning_metrics(y_pos, scores, top_fraction=0.10)
    # Lee & Liu (2003) PU score proxy: recall^2 / P(selected) at top-20% threshold
    lee_liu_20 = (base["pu_recall"] ** 2) / 0.20
    # P-vs-U rank separation (explicitly NOT classical P-vs-N ROC-AUC!)
    n_pos = int(np.sum(y_pos == 1))
    n_u = int(np.sum(y_pos == 0))
    rank_auc = roc_auc(y_pos, scores) if (n_pos > 0 and n_u > 0) else 0.5
    c_hat = float(np.mean(scores[y_pos == 1])) if n_pos > 0 else 0.0
    return {
        "pu_recall_top_10pct": round(float(top10["pu_recall"]), 6),
        "pu_enrichment_top_10pct": round(float(top10["pu_enrichment_factor"]), 6),
        "pu_recall_top_20pct": round(float(base["pu_recall"]), 6),
        "pu_enrichment_top_20pct": round(float(base["pu_enrichment_factor"]), 6),
        "pu_lee_liu_top_20pct": round(float(lee_liu_20), 6),
        "pu_rank_auc_p_vs_u": round(float(rank_auc), 6),
        "elkan_noto_c_hat_diagnostic": round(c_hat, 6),
    }


def _aggregate_cv_metrics(fold_metrics: list[dict[str, float]]) -> dict[str, float]:
    keys = sorted(fold_metrics[0].keys())
    out: dict[str, float] = {}
    for k in keys:
        vals = np.array([m[k] for m in fold_metrics], dtype=np.float64)
        out[f"{k}_mean"] = round(float(np.mean(vals)), 6)
        out[f"{k}_std"] = round(float(np.std(vals)), 6)
        out[f"{k}_min"] = round(float(np.min(vals)), 6)
        out[f"{k}_max"] = round(float(np.max(vals)), 6)
    return out


# ---------------------------------------------------------------------------
# Unified LS-P1 Rize Pilot Study Entrypoint
# ---------------------------------------------------------------------------


def run_ls_p1_rize_study(
    *,
    work_dir: Path,
    package_path: Path,
    expected_package_sha256: str | None = None,
    execution_mode: ExecutionMode = ExecutionMode.PRECHECK_ONLY,
    block_size_m: float = 5000.0,
    n_folds: int = 5,
    random_seed: int = 42,
    max_cpu_threads: int = 2,
    is_test_fixture: bool = False,
) -> dict[str, Any]:
    """Execute real LS-P1 Rize PU-learning study with 5 km spatial block CV & round-trip parity."""
    _enforce_thread_limits(max_cpu_threads)
    t0 = time.monotonic()
    runner = HazardTrainingRunner(work_dir)
    precheck = runner.precheck("LS-P1", execution_mode=execution_mode, random_seed=random_seed)
    if not precheck["can_execute_training"]:
        return {"status": "PRECHECK_ONLY_NO_TRAINING", "precheck": precheck}

    if not package_path.is_file():
        raise FileNotFoundError(f"LS-P1 verified package not found: {package_path}")
    actual_sha = compute_sha256(package_path)
    if expected_package_sha256 and actual_sha.lower() != expected_package_sha256.lower():
        raise ValueError(f"LS-P1 package SHA-256 mismatch: {actual_sha} != {expected_package_sha256}")

    set_deterministic_seed(random_seed)
    run_id = str(precheck["run_id"])

    with np.load(str(package_path), allow_pickle=False) as d:
        features = np.asarray(d["features"], dtype=np.float64)
        feature_names = tuple(str(x) for x in d["feature_names"])
        positive_mask = np.asarray(d["positive_mask"], dtype=np.int8)
        landslide_group_id = np.asarray(d["landslide_group_id"], dtype=np.int64)
        x_coords_m = np.asarray(d["x_coords_m"], dtype=np.float64)
        y_coords_m = np.asarray(d["y_coords_m"], dtype=np.float64)
        provenance_raw = str(d["provenance_json"][0]) if "provenance_json" in d.files else "{}"

    split_info = build_ls_spatial_block_folds(
        x_coords_m=x_coords_m,
        y_coords_m=y_coords_m,
        positive_mask=positive_mask,
        landslide_group_id=landslide_group_id,
        block_size_m=block_size_m,
        n_folds=n_folds,
        seed=random_seed,
    )
    folds: list[tuple[np.ndarray[Any, Any], np.ndarray[Any, Any]]] = split_info["folds"]

    algorithms = (
        "slope_frequency_ratio",
        "pu_logistic_regression",
        "pu_random_forest",
        "pu_hist_gradient_boosting",
    )
    cv_per_algo: dict[str, list[dict[str, float]]] = {a: [] for a in algorithms}
    oof_scores: dict[str, np.ndarray[Any, Any]] = {
        a: np.zeros(len(positive_mask), dtype=np.float64) for a in algorithms
    }

    for fold_idx, (tr_idx, va_idx) in enumerate(folds):
        x_tr, y_tr = features[tr_idx], positive_mask[tr_idx]
        x_va, y_va = features[va_idx], positive_mask[va_idx]

        fr_va, _, _ = _fit_predict_slope_fr(x_tr, y_tr, x_va)
        lr_va, _, _ = _fit_predict_pu_logistic(x_tr, y_tr, x_va)
        rf_va, _, _ = _fit_predict_pu_rf(x_tr, y_tr, x_va, seed=random_seed + fold_idx)
        hgb_va, _, _ = _fit_predict_pu_hgb(x_tr, y_tr, x_va)

        for name, preds in (
            ("slope_frequency_ratio", fr_va),
            ("pu_logistic_regression", lr_va),
            ("pu_random_forest", rf_va),
            ("pu_hist_gradient_boosting", hgb_va),
        ):
            oof_scores[name][va_idx] = preds
            cv_per_algo[name].append(evaluate_pu_fold(y_va, preds))

    # Aggregate 5-fold spatial CV + pooled out-of-fold metrics
    algo_summaries: dict[str, Any] = {}
    for name in algorithms:
        agg = _aggregate_cv_metrics(cv_per_algo[name])
        pooled_oof = evaluate_pu_fold(positive_mask, oof_scores[name])
        algo_summaries[name] = {
            "cv_aggregate": agg,
            "pooled_oof_metrics": pooled_oof,
            "per_fold": cv_per_algo[name],
        }

    # Refit all 4 models on full Rize pilot dev set & enforce mandatory <= 1e-6 round-trip parity!
    models_root = work_dir / ("test_fixtures" if is_test_fixture else "models") / "landslide" / run_id
    models_root.mkdir(parents=True, exist_ok=True)

    full_fits: list[tuple[str, np.ndarray[Any, Any], dict[str, Any], dict[str, np.ndarray[Any, Any]], np.ndarray[Any, Any]]] = []
    fr_full, fr_meta, fr_arr = _fit_predict_slope_fr(features, positive_mask, features)
    full_fits.append(("slope_frequency_ratio", fr_full, fr_meta, fr_arr, features[:, :1]))

    lr_full, lr_meta, lr_arr = _fit_predict_pu_logistic(features, positive_mask, features)
    full_fits.append(("pu_logistic_regression", lr_full, {**lr_meta, "feature_names": list(feature_names)}, lr_arr, features))

    rf_full, rf_meta, rf_arr = _fit_predict_pu_rf(features, positive_mask, features, seed=random_seed)
    full_fits.append(("pu_random_forest", rf_full, {**rf_meta, "feature_names": list(feature_names)}, rf_arr, features))

    hgb_full, hgb_meta, hgb_arr = _fit_predict_pu_hgb(features, positive_mask, features)
    full_fits.append(("pu_hist_gradient_boosting", hgb_full, {**hgb_meta, "feature_names": list(feature_names)}, hgb_arr, features))

    roundtrip_records: dict[str, SerializedModelRecord] = {}
    for name, preds_full, meta, arrs, x_chk in full_fits:
        rec = save_and_verify_model_roundtrip(
            algorithm_name=name,
            metadata=meta,
            arrays=arrs,
            x_check=x_chk,
            original_predictions=preds_full,
            target_dir=models_root,
            tolerance=PARITY_TOLERANCE,
        )
        roundtrip_records[name] = rec
        algo_summaries[name]["roundtrip"] = rec.__dict__

    # Select best model strictly by 5-fold Spatial CV mean PU enrichment at top-20%
    best_name = max(
        algorithms,
        key=lambda a: float(algo_summaries[a]["cv_aggregate"]["pu_enrichment_top_20pct_mean"]),
    )
    baseline_val = float(algo_summaries["slope_frequency_ratio"]["cv_aggregate"]["pu_enrichment_top_20pct_mean"])
    best_val = float(algo_summaries[best_name]["cv_aggregate"]["pu_enrichment_top_20pct_mean"])
    beat = evaluate_baseline_beat(
        metric_name="spatial_cv_pu_enrichment_top_20pct_mean",
        baseline_value=baseline_val,
        candidate_value=best_val,
        higher_is_better=True,
    )

    best_rec = roundtrip_records[best_name]
    metrics_summary = {
        "best_cv_pu_enrichment_top_20pct_mean": best_val,
        "best_cv_pu_enrichment_top_20pct_std": float(
            algo_summaries[best_name]["cv_aggregate"]["pu_enrichment_top_20pct_std"]
        ),
        "best_cv_pu_recall_top_20pct_mean": float(
            algo_summaries[best_name]["cv_aggregate"]["pu_recall_top_20pct_mean"]
        ),
        "best_cv_pu_enrichment_top_10pct_mean": float(
            algo_summaries[best_name]["cv_aggregate"]["pu_enrichment_top_10pct_mean"]
        ),
        "best_cv_pu_lee_liu_top_20pct_mean": float(
            algo_summaries[best_name]["cv_aggregate"]["pu_lee_liu_top_20pct_mean"]
        ),
        "best_cv_pu_rank_auc_p_vs_u_mean": float(
            algo_summaries[best_name]["cv_aggregate"]["pu_rank_auc_p_vs_u_mean"]
        ),
        "baseline_slope_fr_enrichment_top_20pct_mean": baseline_val,
        "positive_slope_units": float(np.sum(positive_mask == 1)),
        "unlabeled_slope_units": float(np.sum(positive_mask == 0)),
        "negative_label_count": 0.0,
    }

    peak_rss = measure_peak_rss_mib()
    wall_s = round(time.monotonic() - t0, 3)

    study_report = {
        "run_id": run_id,
        "product_id": "LS-P1",
        "model_category": "MACHINE_LEARNING",
        "execution_venue": "LOCAL_ISOLATED_CPU",
        "max_cpu_threads": max_cpu_threads,
        "peak_rss_mib": peak_rss,
        "wall_time_seconds": wall_s,
        "input_package_sha256": actual_sha,
        "selected_algorithm": best_name,
        "selected_model_artifact_sha256": best_rec.npz_sha256,
        "baseline_beat": {
            "metric": beat.metric_name,
            "baseline_slope_fr": baseline_val,
            "selected_candidate": best_val,
            "passed": beat.passed,
        },
        "pu_assumptions": {
            "negative_label_count": 0,
            "observed_labeled_fraction": round(float(np.mean(positive_mask == 1)), 6),
            "true_class_prior_pi": "UNKNOWN_WITHOUT_OBSERVATION_COVERAGE_POLYGONS",
            "reliable_negative_assumption": "NONE_NO_PSEUDO_NEGATIVES_CREATED",
            "scar_assumption_status": "VIOLATED_SPATIAL_CONCENTRATION_IN_KAPTANPASA",
            "probability_calibration": "NOT_CALIBRATED_RELATIVE_RANKING_SCORE_ONLY",
        },
        "spatial_validation": {
            "block_size_m": split_info["block_size_m"],
            "n_folds": n_folds,
            "total_atomic_blocks": split_info["total_atomic_blocks"],
            "positive_atomic_blocks": split_info["positive_atomic_blocks"],
            "positive_block_counts": split_info["positive_block_counts"],
            "landslide_geometry_leakage_count": split_info["landslide_geometry_leakage_count"],
            "spatial_block_leakage_count": split_info["spatial_block_leakage_count"],
            "separate_spatial_holdout_status": split_info["separate_spatial_holdout_status"],
            "fold_summary": split_info["fold_summary"],
        },
        "algorithms": algo_summaries,
        "provenance": json.loads(provenance_raw),
        "scientific_boundaries": {
            "geographic_scope": "Rize pilot only; national Turkey generalization forbidden",
            "forecast_active": False,
            "official_warning": False,
            "calibration_status": "NOT_CALIBRATED",
            "lightgbm_blocked": True,
            "negative_label_count": 0,
        },
    }
    report_path = models_root / "ls_p1_study_results.json"
    SafeArtifactStore.save_json(study_report, report_path)

    usage = ResourceUsageReport(
        wall_time_seconds=wall_s,
        peak_rss_mib=peak_rss,
        cpu_count=max_cpu_threads,
        gpu_used=False,
    )
    manifest, _ = runner.register_experiment_result(
        run_id=run_id,
        product_id="LS-P1",
        algorithm_name=best_name,
        input_manifest_id=f"ls_p1_rize_slope_units_v1:{actual_sha[:12]}",
        random_seed=random_seed,
        model_arrays={"negative_label_count": np.array([0], dtype=np.int64)},
        metrics=metrics_summary,
        baseline_beat=beat,
        resource_usage=usage,
        is_test_fixture=is_test_fixture,
        existing_model_path=Path(best_rec.npz_path),
        existing_model_sha256=best_rec.npz_sha256,
    )
    return {
        "status": "COMPLETED_TEST_FIXTURE" if is_test_fixture else "COMPLETED_RESEARCH_RUN",
        "run_id": run_id,
        "precheck": precheck,
        "selected_algorithm": best_name,
        "baseline_beat_passed": beat.passed,
        "model_artifact_sha256": best_rec.npz_sha256,
        "peak_rss_mib": peak_rss,
        "wall_time_seconds": wall_s,
        "metrics": metrics_summary,
        "manifest_path": manifest.artifact_path,
        "study_report_path": str(report_path),
        "study_report": study_report,
    }
