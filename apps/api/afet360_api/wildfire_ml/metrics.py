"""Deterministic scientific classification, probability-quality, and reliability metrics (WF-4D-PREP).

Enforces:
- Deterministic sample-ID joining (never list-order matching).
- Strict separation between Average Precision (step recall-weighted) and Trapezoidal PR-AUC.
- Explicit denominator accounting (UNKNOWN / INSUFFICIENT / NO_OPPORTUNITY / PURGED / ABSTAINED
  are NEVER silently converted into negative labels).
- Zero-denominator and single-class safety (undefined AUC returns None + status, never 0 or 1).
- Non-empty vs empty bin transparency in reliability diagrams with Wilson 95% intervals.
"""

from __future__ import annotations

import math
from uuid import UUID

from afet360_api.science.common import DataOrigin
from afet360_api.science.forecasts import ForecastHorizon
from afet360_api.science.observations import CoverageStatus, ObservationLabel
from afet360_api.science.research import CalibrationStatus

from .evaluation_contracts import (
    CalibrationBin,
    ClassificationMetricResult,
    EvaluationDenominatorReport,
    EvaluationPartition,
    EvaluationProtocol,
    EvaluationSample,
    ReliabilityDiagramResult,
)


class EvaluationIntegrityError(ValueError):
    """Raised when evaluation inputs fail ID join, checksum, horizon, or probability validity checks."""


def validate_probability(value: float, *, context: str = "probability") -> float:
    if isinstance(value, bool) or not math.isfinite(value) or not (0.0 <= value <= 1.0):
        raise EvaluationIntegrityError(
            f"Invalid {context}: expected finite float in [0, 1], got {value!r}"
        )
    return float(value)


def join_predictions_by_sample_id(
    *,
    label_samples: list[EvaluationSample],
    predictions_by_id: dict[UUID, tuple[float | None, float | None, CalibrationStatus]],
    expected_horizon: ForecastHorizon,
    expected_dataset_checksum: str,
    prediction_sample_ids_raw: list[UUID] | None = None,
) -> list[EvaluationSample]:
    """Deterministically join predictions onto label samples by `sample_id` (NEVER list order).

    Rejects duplicate prediction IDs, horizon mismatches, dataset checksum mismatches, and
    invalid/NaN/out-of-[0,1] probability values.
    """
    if prediction_sample_ids_raw is not None:
        if len(prediction_sample_ids_raw) != len(set(prediction_sample_ids_raw)):
            raise EvaluationIntegrityError(
                "Duplicate sample_id detected in prediction inputs"
            )

    seen_labels: set[UUID] = set()
    joined: list[EvaluationSample] = []

    for sample in sorted(label_samples, key=lambda s: str(s.sample_id)):
        if sample.sample_id in seen_labels:
            raise EvaluationIntegrityError(
                f"Duplicate sample_id detected in label inputs: {sample.sample_id}"
            )
        seen_labels.add(sample.sample_id)
        if sample.horizon != expected_horizon:
            raise EvaluationIntegrityError(
                f"Horizon mismatch for sample {sample.sample_id}: "
                f"expected {int(expected_horizon)}h, got {int(sample.horizon)}h"
            )
        if sample.dataset_checksum != expected_dataset_checksum:
            raise EvaluationIntegrityError(
                f"Dataset checksum mismatch for sample {sample.sample_id}"
            )

        pred_entry = predictions_by_id.get(sample.sample_id)
        if pred_entry is None:
            joined.append(
                sample.model_copy(
                    update={"raw_score": None, "predicted_probability": None}
                )
            )
            continue

        raw_score, prob, cal_status = pred_entry
        if prob is not None:
            prob = validate_probability(
                prob, context=f"sample {sample.sample_id} probability"
            )
        if raw_score is not None and (
            isinstance(raw_score, bool) or not math.isfinite(raw_score)
        ):
            raise EvaluationIntegrityError(
                f"Non-finite raw_score for sample {sample.sample_id}"
            )

        joined.append(
            sample.model_copy(
                update={
                    "raw_score": raw_score,
                    "predicted_probability": prob,
                    "calibration_status": cal_status,
                }
            )
        )
    return joined


def compute_denominator_report(
    samples: list[EvaluationSample],
) -> tuple[EvaluationDenominatorReport, list[EvaluationSample]]:
    """Separate strictly eligible (`POSITIVE`/`OBSERVED_NEGATIVE` with valid prediction) from excluded."""
    eligible: list[EvaluationSample] = []
    pos_n = 0
    neg_n = 0
    ex_unknown = 0
    ex_insuff = 0
    ex_no_opp = 0
    ex_purged = 0
    ex_missing_pred = 0
    ex_invalid_pred = 0
    ex_abstained = 0
    ex_blocker = 0

    for s in samples:
        if s.partition == EvaluationPartition.PURGED_BUFFER:
            ex_purged += 1
            continue
        if not s.feature_eligible or s.scientific_blocker is not None:
            ex_blocker += 1
            continue
        if (
            s.coverage_status == CoverageStatus.NO_OPPORTUNITY
            and s.true_label != ObservationLabel.POSITIVE
        ):
            ex_no_opp += 1
            continue
        if s.true_label == ObservationLabel.UNKNOWN:
            ex_unknown += 1
            continue
        if s.true_label in {
            ObservationLabel.INSUFFICIENT_OBSERVATION,
            ObservationLabel.EXCLUDED_NON_WILDFIRE_SOURCE,
        }:
            ex_insuff += 1
            continue
        if s.abstained:
            ex_abstained += 1
            continue
        if s.predicted_probability is None:
            ex_missing_pred += 1
            continue
        if not math.isfinite(s.predicted_probability) or not (
            0.0 <= s.predicted_probability <= 1.0
        ):
            ex_invalid_pred += 1
            continue

        eligible.append(s)
        if s.true_label == ObservationLabel.POSITIVE:
            pos_n += 1
        elif s.true_label == ObservationLabel.OBSERVED_NEGATIVE:
            neg_n += 1

    total = len(samples)
    elig_n = len(eligible)
    ex_total = total - elig_n
    prev = round(pos_n / elig_n, 8) if elig_n > 0 else None
    warning: str | None = None
    if total > 0 and (ex_total / total) >= 0.25:
        warning = (
            f"High exclusion ratio ({ex_total}/{total} = {ex_total / total:.1%}); "
            "evaluation scope is restricted to verified eligible observation windows."
        )
    report = EvaluationDenominatorReport(
        total_candidates=total,
        eligible_positive=pos_n,
        eligible_observed_negative=neg_n,
        eligible_total=elig_n,
        observed_prevalence=prev,
        excluded_unknown=ex_unknown,
        excluded_insufficient_observation=ex_insuff,
        excluded_no_opportunity=ex_no_opp,
        excluded_purged_buffer=ex_purged,
        excluded_missing_prediction=ex_missing_pred,
        excluded_invalid_prediction=ex_invalid_pred,
        excluded_abstained=ex_abstained,
        excluded_scientific_blocker=ex_blocker,
        excluded_total=ex_total,
        coverage_limitation_warning=warning,
    )
    return report, eligible


def _precision_recall_curve_exact(
    y_true: list[int], y_score: list[float]
) -> tuple[list[float], list[float]]:
    """Exact PR curve points sorted by descending distinct score (handles ties identically to sklearn)."""
    total_pos = sum(y_true)
    if total_pos == 0:
        return [], []
    pairs = sorted(
        zip(y_score, y_true, strict=True), key=lambda item: item[0], reverse=True
    )
    tps = 0
    fps = 0
    precisions: list[float] = []
    recalls: list[float] = []
    n = len(pairs)
    idx = 0
    while idx < n:
        score = pairs[idx][0]
        while idx < n and pairs[idx][0] == score:
            if pairs[idx][1] == 1:
                tps += 1
            else:
                fps += 1
            idx += 1
        precisions.append(tps / (tps + fps))
        recalls.append(tps / total_pos)
    return precisions, recalls


def compute_average_precision(y_true: list[int], y_score: list[float]) -> float | None:
    """Step-function Average Precision = sum((R_n - R_{n-1}) * P_n) matching sklearn average_precision_score."""
    if not y_true or len(set(y_true)) < 2:
        return None
    precisions, recalls = _precision_recall_curve_exact(y_true, y_score)
    ap = 0.0
    prev_r = 0.0
    for p, r in zip(precisions, recalls, strict=True):
        ap += (r - prev_r) * p
        prev_r = r
    return round(min(1.0, max(0.0, ap)), 10)


def compute_trapezoidal_pr_auc(y_true: list[int], y_score: list[float]) -> float | None:
    """Trapezoidal integral over the Precision-Recall curve (strictly distinct from step AP!)."""
    if not y_true or len(set(y_true)) < 2:
        return None
    precisions, recalls = _precision_recall_curve_exact(y_true, y_score)
    # Anchor at (recall=0.0, precision=1.0) matching sklearn precision_recall_curve + auc convention
    r_pts = [0.0, *recalls]
    p_pts = [1.0, *precisions]
    area = 0.0
    for i in range(1, len(r_pts)):
        area += 0.5 * (p_pts[i] + p_pts[i - 1]) * (r_pts[i] - r_pts[i - 1])
    return round(min(1.0, max(0.0, area)), 10)


def compute_roc_auc(y_true: list[int], y_score: list[float]) -> float | None:
    """Exact rank-based ROC-AUC with mid-rank tie handling (returns None for single-class)."""
    if not y_true or len(set(y_true)) < 2:
        return None
    n = len(y_true)
    n_pos = sum(y_true)
    n_neg = n - n_pos
    order = sorted(range(n), key=lambda i: y_score[i])
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and y_score[order[j + 1]] == y_score[order[i]]:
            j += 1
        avg_rank = 0.5 * (i + j) + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg_rank
        i = j + 1
    sum_pos_ranks = sum(ranks[idx] for idx in range(n) if y_true[idx] == 1)
    auc = (sum_pos_ranks - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg)
    return round(min(1.0, max(0.0, auc)), 10)


def compute_brier_score(y_true: list[int], y_prob: list[float]) -> float | None:
    if not y_true:
        return None
    for p in y_prob:
        validate_probability(p)
    brier = sum((p - y) ** 2 for y, p in zip(y_true, y_prob, strict=True)) / len(y_true)
    return round(brier, 10)


def compute_log_loss(
    y_true: list[int], y_prob: list[float], *, eps: float = 1e-15
) -> float | None:
    if not y_true:
        return None
    total = 0.0
    for y, p in zip(y_true, y_prob, strict=True):
        pv = validate_probability(p)
        clipped = min(1.0 - eps, max(eps, pv))
        total += -(y * math.log(clipped) + (1 - y) * math.log(1.0 - clipped))
    return round(total / len(y_true), 10)


def _wilson_ci(
    successes: int, total: int, z: float = 1.959963984540054
) -> tuple[float, float]:
    if total <= 0:
        return 0.0, 1.0
    p = successes / total
    denom = 1.0 + (z * z) / total
    center = (p + (z * z) / (2.0 * total)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * total)) / total)) / denom
    return round(max(0.0, center - half), 8), round(min(1.0, center + half), 8)


def compute_reliability_diagram(
    y_true: list[int],
    y_prob: list[float],
    *,
    bin_count: int = 10,
    strategy: str = "UNIFORM_FIXED",
) -> ReliabilityDiagramResult:
    """Compute reliability diagram bins (uniform or equal-frequency) with Wilson 95% CIs.

    Empty bins explicitly carry `is_empty=True` and `observed_positive_fraction=None`.
    """
    n = len(y_true)
    for p in y_prob:
        validate_probability(p)

    edges: list[float]
    strat_lit: str = (
        "EQUAL_FREQUENCY" if strategy == "EQUAL_FREQUENCY" else "UNIFORM_FIXED"
    )
    if strat_lit == "EQUAL_FREQUENCY" and n >= bin_count:
        sorted_p = sorted(y_prob)
        edges = [0.0]
        for b in range(1, bin_count):
            pos = int(round(b * n / bin_count))
            pos = min(n - 1, max(0, pos))
            edges.append(sorted_p[pos])
        edges.append(1.0)
    else:
        edges = [round(b / bin_count, 8) for b in range(bin_count + 1)]

    bins: list[CalibrationBin] = []
    ece_acc = 0.0
    non_empty = 0

    for b in range(bin_count):
        lo = edges[b]
        hi = edges[b + 1]
        if b == bin_count - 1:
            idxs = [i for i, p in enumerate(y_prob) if lo <= p <= hi]
        else:
            idxs = [i for i, p in enumerate(y_prob) if lo <= p < hi]
        cnt = len(idxs)
        if cnt == 0:
            bins.append(
                CalibrationBin(
                    bin_index=b,
                    lower_bound=lo,
                    upper_bound=hi,
                    sample_count=0,
                    mean_predicted_probability=None,
                    observed_positive_fraction=None,
                    wilson_ci_lower=None,
                    wilson_ci_upper=None,
                    is_empty=True,
                )
            )
            continue
        non_empty += 1
        mean_p = sum(y_prob[i] for i in idxs) / cnt
        pos_cnt = sum(y_true[i] for i in idxs)
        obs_frac = pos_cnt / cnt
        w_lo, w_hi = _wilson_ci(pos_cnt, cnt)
        if n > 0:
            ece_acc += (cnt / n) * abs(obs_frac - mean_p)
        bins.append(
            CalibrationBin(
                bin_index=b,
                lower_bound=lo,
                upper_bound=hi,
                sample_count=cnt,
                mean_predicted_probability=round(mean_p, 8),
                observed_positive_fraction=round(obs_frac, 8),
                wilson_ci_lower=w_lo,
                wilson_ci_upper=w_hi,
                is_empty=False,
            )
        )

    return ReliabilityDiagramResult(
        binning_strategy="EQUAL_FREQUENCY"
        if strat_lit == "EQUAL_FREQUENCY"
        else "UNIFORM_FIXED",
        bin_count=bin_count,
        non_empty_bin_count=non_empty,
        ece=round(min(1.0, max(0.0, ece_acc)), 8) if n > 0 else None,
        bins=tuple(bins),
    )


def compute_classification_metrics(
    *,
    eligible_samples: list[EvaluationSample],
    model_run_id: UUID,
    horizon: ForecastHorizon,
    threshold: float = 0.5,
    baseline_probabilities_by_id: dict[UUID, float] | None = None,
    protocol: EvaluationProtocol | None = None,
) -> ClassificationMetricResult:
    """Compute full threshold-independent, probability-quality, and threshold-dependent metrics."""
    proto = protocol or EvaluationProtocol()
    validate_probability(threshold, context="decision threshold")

    if not eligible_samples:
        return ClassificationMetricResult(
            model_run_id=model_run_id,
            horizon=horizon,
            calibration_status=CalibrationStatus.UNKNOWN,
            sample_count=0,
            positive_count=0,
            negative_count=0,
            evaluation_prevalence=None,
            average_precision=None,
            trapezoidal_pr_auc=None,
            roc_auc=None,
            auc_status="UNDEFINED_EMPTY",
            brier_score=None,
            baseline_brier_score=None,
            brier_skill_score=None,
            bss_status="UNDEFINED_EMPTY",
            log_loss=None,
            log_loss_eps=proto.log_loss_eps,
            calibration_in_the_large=None,
            threshold_used=threshold,
            tp=0,
            fp=0,
            tn=0,
            fn=0,
            threshold_metric_status="UNDEFINED_EMPTY",
        )

    y_true: list[int] = []
    y_prob: list[float] = []
    for s in eligible_samples:
        if s.true_label not in {
            ObservationLabel.POSITIVE,
            ObservationLabel.OBSERVED_NEGATIVE,
        }:
            raise EvaluationIntegrityError(
                f"Ineligible label {s.true_label} passed into compute_classification_metrics"
            )
        if s.predicted_probability is None:
            raise EvaluationIntegrityError(
                f"Missing predicted_probability for sample {s.sample_id}"
            )
        y_true.append(1 if s.true_label == ObservationLabel.POSITIVE else 0)
        y_prob.append(validate_probability(s.predicted_probability))

    n = len(y_true)
    pos = sum(y_true)
    neg = n - pos
    prev = round(pos / n, 8)
    cal_status = eligible_samples[0].calibration_status

    ap: float | None
    trap_pr: float | None
    roc: float | None
    if pos == 0 or neg == 0:
        ap = None
        trap_pr = None
        roc = None
        auc_status: str = "UNDEFINED_SINGLE_CLASS"
    else:
        ap = compute_average_precision(y_true, y_prob)
        trap_pr = compute_trapezoidal_pr_auc(y_true, y_prob)
        roc = compute_roc_auc(y_true, y_prob)
        auc_status = "COMPUTED"

    brier = compute_brier_score(y_true, y_prob)
    ll = compute_log_loss(y_true, y_prob, eps=proto.log_loss_eps)
    citl = round((sum(y_prob) / n) - (pos / n), 8)

    # Brier Skill Score on exact same eligible sample set
    base_brier: float | None = None
    bss: float | None = None
    bss_status: str = "UNDEFINED_NO_BASELINE"
    if baseline_probabilities_by_id is not None:
        missing_base = [
            s.sample_id
            for s in eligible_samples
            if s.sample_id not in baseline_probabilities_by_id
        ]
        if missing_base:
            raise EvaluationIntegrityError(
                f"Baseline denominator mismatch: missing {len(missing_base)} sample IDs"
            )
        base_probs = [
            validate_probability(baseline_probabilities_by_id[s.sample_id])
            for s in eligible_samples
        ]
        base_brier = compute_brier_score(y_true, base_probs)
        if base_brier is None or base_brier <= 1e-15:
            bss = None
            bss_status = "UNDEFINED_ZERO_BASELINE_BRIER"
        elif brier is not None:
            bss = round(1.0 - (brier / base_brier), 8)
            bss_status = "COMPUTED"

    tp = sum(
        1 for y, p in zip(y_true, y_prob, strict=True) if y == 1 and p >= threshold
    )
    fp = sum(
        1 for y, p in zip(y_true, y_prob, strict=True) if y == 0 and p >= threshold
    )
    tn = sum(1 for y, p in zip(y_true, y_prob, strict=True) if y == 0 and p < threshold)
    fn = sum(1 for y, p in zip(y_true, y_prob, strict=True) if y == 1 and p < threshold)

    prec = round(tp / (tp + fp), 8) if (tp + fp) > 0 else None
    rec = round(tp / (tp + fn), 8) if (tp + fn) > 0 else None
    spec = round(tn / (tn + fp), 8) if (tn + fp) > 0 else None
    fpr = round(fp / (fp + tn), 8) if (fp + tn) > 0 else None
    fnr = round(fn / (fn + tp), 8) if (fn + tp) > 0 else None
    f1 = (
        round((2.0 * prec * rec) / (prec + rec), 8)
        if (prec is not None and rec is not None and (prec + rec) > 0)
        else None
    )
    f2 = (
        round((5.0 * prec * rec) / (4.0 * prec + rec), 8)
        if (prec is not None and rec is not None and (4.0 * prec + rec) > 0)
        else None
    )
    bal_acc = (
        round(0.5 * (rec + spec), 8) if (rec is not None and spec is not None) else None
    )
    t_status: str = (
        "COMPUTED"
        if all(x is not None for x in (prec, rec, spec, f1))
        else "ZERO_DENOMINATOR_PARTIAL"
    )

    return ClassificationMetricResult(
        model_run_id=model_run_id,
        horizon=horizon,
        calibration_status=cal_status,
        sample_count=n,
        positive_count=pos,
        negative_count=neg,
        evaluation_prevalence=prev,
        average_precision=ap,
        trapezoidal_pr_auc=trap_pr,
        roc_auc=roc,
        auc_status="COMPUTED" if auc_status == "COMPUTED" else "UNDEFINED_SINGLE_CLASS",
        brier_score=brier,
        baseline_brier_score=base_brier,
        brier_skill_score=bss,
        bss_status=(
            "COMPUTED"
            if bss_status == "COMPUTED"
            else "UNDEFINED_ZERO_BASELINE_BRIER"
            if bss_status == "UNDEFINED_ZERO_BASELINE_BRIER"
            else "UNDEFINED_NO_BASELINE"
        ),
        log_loss=ll,
        log_loss_eps=proto.log_loss_eps,
        calibration_in_the_large=citl,
        threshold_used=threshold,
        tp=tp,
        fp=fp,
        tn=tn,
        fn=fn,
        precision=prec,
        recall=rec,
        f1=f1,
        f2=f2,
        specificity=spec,
        balanced_accuracy=bal_acc,
        fpr=fpr,
        fnr=fnr,
        threshold_metric_status=(
            "COMPUTED" if t_status == "COMPUTED" else "ZERO_DENOMINATOR_PARTIAL"
        ),
    )


def assert_synthetic_evaluation_origin(samples: list[EvaluationSample]) -> None:
    """Fail-closed check ensuring synthetic evaluator never ingests non-SYNTHETIC records."""
    bad = [s.data_origin for s in samples if s.data_origin != DataOrigin.SYNTHETIC]
    if bad:
        raise EvaluationIntegrityError(
            f"Real/non-synthetic data origin ({bad[0].value}) is BLOCKED in WF-4D-PREP synthetic evaluation."
        )
