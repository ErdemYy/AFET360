"""Scientific evaluation metrics and Baseline Beat Gate for AFET360 MODEL-02."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np


def rmse(
    y_true: np.ndarray[Any, np.dtype[np.float64]],
    y_pred: np.ndarray[Any, np.dtype[np.float64]],
) -> float:
    return float(np.sqrt(np.mean((y_true - y_pred) ** 2)))


def mae(
    y_true: np.ndarray[Any, np.dtype[np.float64]],
    y_pred: np.ndarray[Any, np.dtype[np.float64]],
) -> float:
    return float(np.mean(np.abs(y_true - y_pred)))


def msess(
    y_true: np.ndarray[Any, np.dtype[np.float64]],
    y_pred: np.ndarray[Any, np.dtype[np.float64]],
    y_ref: np.ndarray[Any, np.dtype[np.float64]],
) -> float:
    """Mean Squared Error Skill Score relative to reference baseline."""
    mse_model = float(np.mean((y_true - y_pred) ** 2))
    mse_ref = float(np.mean((y_true - y_ref) ** 2))
    if mse_ref == 0.0:
        return 0.0
    return 1.0 - (mse_model / mse_ref)


def brier_score(
    y_true_binary: np.ndarray[Any, np.dtype[np.float64]],
    y_prob: np.ndarray[Any, np.dtype[np.float64]],
) -> float:
    return float(np.mean((y_prob - y_true_binary) ** 2))


def crps_gaussian(
    y_true: np.ndarray[Any, np.dtype[np.float64]],
    mu: np.ndarray[Any, np.dtype[np.float64]],
    sigma: np.ndarray[Any, np.dtype[np.float64]],
) -> float:
    """Closed-form Continuous Ranked Probability Score for Gaussian predictive distribution."""
    safe_sigma = np.maximum(sigma, 1e-6)
    z = (y_true - mu) / safe_sigma
    inv_sqrt_2pi = 1.0 / math.sqrt(2.0 * math.pi)
    pdf = inv_sqrt_2pi * np.exp(-0.5 * z * z)
    cdf = 0.5 * (1.0 + np.vectorize(math.erf)(z / math.sqrt(2.0)))
    crps_vals = safe_sigma * (z * (2.0 * cdf - 1.0) + 2.0 * pdf - 1.0 / math.sqrt(math.pi))
    return float(np.mean(crps_vals))


def pr_auc(
    y_true_binary: np.ndarray[Any, np.dtype[np.int64]],
    y_scores: np.ndarray[Any, np.dtype[np.float64]],
) -> float:
    """Average Precision / PR-AUC for imbalanced binary classification."""
    total_pos = int(np.sum(y_true_binary == 1))
    if total_pos == 0:
        return 0.0
    order = np.argsort(-y_scores, kind="mergesort")
    y_sorted = y_true_binary[order]
    tp = np.cumsum(y_sorted == 1)
    ranks = np.arange(1, len(y_sorted) + 1)
    precisions = tp / ranks
    return float(np.sum(precisions[y_sorted == 1]) / total_pos)


def roc_auc(
    y_true_binary: np.ndarray[Any, np.dtype[np.int64]],
    y_scores: np.ndarray[Any, np.dtype[np.float64]],
) -> float:
    """Trapezoidal ROC-AUC (secondary metric for imbalanced hazards)."""
    n_pos = int(np.sum(y_true_binary == 1))
    n_neg = int(np.sum(y_true_binary == 0))
    if n_pos == 0 or n_neg == 0:
        return 0.0
    order = np.argsort(-y_scores, kind="mergesort")
    y_sorted = y_true_binary[order]
    tps = np.cumsum(y_sorted == 1) / n_pos
    fps = np.cumsum(y_sorted == 0) / n_neg
    tps = np.concatenate(([0.0], tps))
    fps = np.concatenate(([0.0], fps))
    return float(np.trapezoid(tps, fps))


def expected_calibration_error(
    y_true_binary: np.ndarray[Any, np.dtype[np.int64]],
    y_prob: np.ndarray[Any, np.dtype[np.float64]],
    n_bins: int = 10,
) -> float:
    """Compute 10-bin Expected Calibration Error (ECE)."""
    n = len(y_true_binary)
    if n == 0:
        return 0.0
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        if i == n_bins - 1:
            mask = (y_prob >= lo) & (y_prob <= hi)
        else:
            mask = (y_prob >= lo) & (y_prob < hi)
        count = int(np.sum(mask))
        if count == 0:
            continue
        avg_conf = float(np.mean(y_prob[mask]))
        avg_acc = float(np.mean(y_true_binary[mask] == 1))
        ece += (count / n) * abs(avg_acc - avg_conf)
    return float(ece)


def select_decision_threshold_on_validation(
    y_val_binary: np.ndarray[Any, Any],
    y_val_prob: np.ndarray[Any, Any],
) -> float:
    """Select F1-maximizing decision threshold strictly on validation predictions (never test)."""
    y_v = np.asarray(y_val_binary, dtype=np.int64)
    p_v = np.asarray(y_val_prob, dtype=np.float64)
    if len(y_v) == 0 or int(np.sum(y_v == 1)) == 0:
        return 0.5
    candidates = np.unique(np.concatenate(([0.5], np.quantile(p_v, np.linspace(0.05, 0.99, 39)))))
    best_thresh = 0.5
    best_f1 = -1.0
    for thr in candidates:
        preds = (p_v >= float(thr)).astype(np.int64)
        tp = int(np.sum((preds == 1) & (y_v == 1)))
        fp = int(np.sum((preds == 1) & (y_v == 0)))
        fn = int(np.sum((preds == 0) & (y_v == 1)))
        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2.0 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        if f1 > best_f1:
            best_f1 = f1
            best_thresh = float(thr)
    return best_thresh


def classification_summary(
    y_true_binary: np.ndarray[Any, np.dtype[np.int64]],
    y_prob: np.ndarray[Any, np.dtype[np.float64]],
    threshold: float = 0.5,
) -> dict[str, float]:
    """Compute PR-AUC, ROC-AUC, Brier, Precision, Recall, F1, confusion matrix, and calibration."""
    preds = (y_prob >= threshold).astype(np.int64)
    tp = int(np.sum((preds == 1) & (y_true_binary == 1)))
    fp = int(np.sum((preds == 1) & (y_true_binary == 0)))
    fn = int(np.sum((preds == 0) & (y_true_binary == 1)))
    tn = int(np.sum((preds == 0) & (y_true_binary == 0)))

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2.0 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    far = fp / (fp + tn) if (fp + tn) > 0 else 0.0

    return {
        "pr_auc": pr_auc(y_true_binary, y_prob),
        "roc_auc": roc_auc(y_true_binary, y_prob),
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
        "false_alarm_rate": float(far),
        "brier_score": brier_score(y_true_binary.astype(np.float64), y_prob),
        "ece": expected_calibration_error(y_true_binary, y_prob),
        "mean_predicted_prob": float(np.mean(y_prob)) if len(y_prob) > 0 else 0.0,
        "observed_positive_rate": float(np.mean(y_true_binary == 1)) if len(y_true_binary) > 0 else 0.0,
        "threshold": float(threshold),
        "tp": float(tp),
        "fp": float(fp),
        "fn": float(fn),
        "tn": float(tn),
    }


def regression_metrics(
    y_true: np.ndarray[Any, Any],
    y_pred: np.ndarray[Any, Any],
    *,
    baseline_pred: np.ndarray[Any, Any] | None = None,
) -> dict[str, float]:
    """Compute RMSE, MAE, MSESS, and skill_score for continuous forecast evaluation."""
    yt = np.asarray(y_true, dtype=np.float64)
    yp = np.asarray(y_pred, dtype=np.float64)
    ref = np.asarray(baseline_pred, dtype=np.float64) if baseline_pred is not None else np.full_like(yt, float(np.mean(yt)))
    msess_val = msess(yt, yp, ref)
    return {
        "rmse": rmse(yt, yp),
        "mae": mae(yt, yp),
        "msess": msess_val,
        "skill_score": msess_val,
    }


def binary_classification_metrics(
    y_true_binary: np.ndarray[Any, Any],
    y_prob: np.ndarray[Any, Any],
    threshold: float = 0.5,
) -> dict[str, float]:
    """Wrapper over classification_summary with explicit dtype normalization."""
    return classification_summary(
        np.asarray(y_true_binary, dtype=np.int64),
        np.asarray(y_prob, dtype=np.float64),
        threshold=threshold,
    )


def pu_learning_metrics(
    y_positive_mask: np.ndarray[Any, Any],
    scores: np.ndarray[Any, Any],
    top_fraction: float = 0.2,
) -> dict[str, float]:
    """Compute Positive-Unlabeled recall and enrichment factor at top_fraction."""
    y_pos = np.asarray(y_positive_mask, dtype=np.int64)
    sc = np.asarray(scores, dtype=np.float64)
    total_pos = int(np.sum(y_pos == 1))
    if total_pos == 0 or len(sc) == 0:
        return {"pu_recall": 0.0, "pu_enrichment_factor": 0.0}
    k = max(1, int(math.ceil(len(sc) * top_fraction)))
    top_idx = np.argsort(-sc, kind="mergesort")[:k]
    hits = int(np.sum(y_pos[top_idx] == 1))
    recall_k = hits / total_pos
    actual_frac = k / len(sc)
    return {
        "pu_recall": round(float(recall_k), 6),
        "pu_enrichment_factor": round(float(recall_k / max(actual_frac, 1e-9)), 6),
    }


def pu_metrics(
    y_positive_mask: np.ndarray[Any, np.dtype[np.bool_]],
    scores: np.ndarray[Any, np.dtype[np.float64]],
    top_fraction: float = 0.2,
) -> dict[str, float]:
    """Positive-Unlabeled metrics (preserves negative_label_count=0)."""
    n_total = len(scores)
    n_pos = int(np.sum(y_positive_mask))
    if n_total == 0 or n_pos == 0:
        return {"pu_recall": 0.0, "pu_enrichment_factor": 0.0}
    k = max(1, int(math.ceil(n_total * top_fraction)))
    top_idx = np.argsort(-scores, kind="mergesort")[:k]
    pos_in_top = int(np.sum(y_positive_mask[top_idx]))
    recall = pos_in_top / n_pos
    enrichment = recall / (k / n_total)
    return {"pu_recall": float(recall), "pu_enrichment_factor": float(enrichment)}


@dataclass(frozen=True)
class BaselineBeatResult:
    """Result of comparing a candidate model against a mandatory baseline."""

    metric_name: str
    higher_is_better: bool
    baseline_value: float
    candidate_value: float
    passed: bool
    margin: float


def evaluate_baseline_beat(
    metric_name: str,
    baseline_value: float,
    candidate_value: float,
    *,
    higher_is_better: bool,
    min_improvement: float = 0.0,
) -> BaselineBeatResult:
    """Never silently promote a candidate that fails to beat the baseline."""
    if higher_is_better:
        margin = candidate_value - baseline_value
    else:
        margin = baseline_value - candidate_value
    passed = margin > min_improvement
    return BaselineBeatResult(
        metric_name=metric_name,
        higher_is_better=higher_is_better,
        baseline_value=baseline_value,
        candidate_value=candidate_value,
        passed=passed,
        margin=margin,
    )
