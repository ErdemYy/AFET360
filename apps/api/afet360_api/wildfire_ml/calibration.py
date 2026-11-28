"""Post-hoc probability calibration (Platt sigmoid & Isotonic) and threshold selection (WF-4D-PREP).

Scientific & Leakage Guarantees:
- Calibration fit strictly requires `EvaluationPartition.CALIBRATION` (never `HELD_OUT_TEST`!).
- Threshold selection strictly requires `EvaluationPartition.THRESHOLD_SELECTION` or
  `MODEL_SELECTION_VALIDATION` (never `HELD_OUT_TEST`!).
- Small calibration sets fail closed with `CALIBRATION_INSUFFICIENT_SAMPLE` rather than overfitting.
- Raw logits vs uncalibrated probabilities are strictly tracked (`input_score_kind`).
- All calibrators serialize cleanly to pure JSON (zero pickle).
"""

from __future__ import annotations

from hashlib import sha256
import json
import math
from typing import Any, Literal
from uuid import NAMESPACE_URL, UUID, uuid5

import numpy as np

from afet360_api.science.observations import ObservationLabel

from .evaluation_contracts import (
    CalibrationRun,
    EvaluationPartition,
    EvaluationProtocol,
    EvaluationSample,
    ThresholdSelectionResult,
)
from .metrics import compute_brier_score, compute_log_loss, validate_probability


class CalibrationLeakageError(ValueError):
    """Raised when HELD_OUT_TEST or TRAIN samples are improperly passed to calibration fit."""


class ThresholdLeakageError(ValueError):
    """Raised when HELD_OUT_TEST samples are improperly passed to threshold selection."""


def _sha256_json(obj: Any) -> str:
    return sha256(
        json.dumps(obj, sort_keys=True, default=str).encode("utf-8")
    ).hexdigest()


def _sigmoid(x: float) -> float:
    if x >= 0.0:
        z = math.exp(-min(x, 60.0))
        return 1.0 / (1.0 + z)
    z = math.exp(max(x, -60.0))
    return z / (1.0 + z)


def _extract_calibration_arrays(
    samples: list[EvaluationSample],
    *,
    score_kind: Literal["RAW_LOGIT", "UNCALIBRATED_PROB"],
) -> tuple[list[float], list[int], str]:
    if not samples:
        return [], [], _sha256_json([])
    for s in samples:
        if s.partition == EvaluationPartition.HELD_OUT_TEST:
            raise CalibrationLeakageError(
                f"HELD_OUT_TEST sample {s.sample_id} is strictly forbidden during calibration fit."
            )
        if s.partition != EvaluationPartition.CALIBRATION:
            raise CalibrationLeakageError(
                f"Calibration fit requires EvaluationPartition.CALIBRATION, got {s.partition.value}."
            )
    scores: list[float] = []
    labels: list[int] = []
    audit_ids: list[str] = []
    for s in sorted(samples, key=lambda item: str(item.sample_id)):
        if s.true_label not in {
            ObservationLabel.POSITIVE,
            ObservationLabel.OBSERVED_NEGATIVE,
        }:
            continue
        if s.abstained:
            continue
        raw_val = s.raw_score if score_kind == "RAW_LOGIT" else s.predicted_probability
        if raw_val is None or not math.isfinite(raw_val):
            continue
        if score_kind == "UNCALIBRATED_PROB":
            validate_probability(raw_val)
        scores.append(float(raw_val))
        labels.append(1 if s.true_label == ObservationLabel.POSITIVE else 0)
        audit_ids.append(str(s.sample_id))
    return (
        scores,
        labels,
        _sha256_json({"score_kind": score_kind, "ids": audit_ids, "scores": scores}),
    )


class PlattCalibrator:
    """Deterministic 1D Platt sigmoid calibrator fit strictly on `RAW_LOGIT` in CALIBRATION partition."""

    algorithm_version = "platt-sigmoid-lbfgs.v1"

    def __init__(self) -> None:
        self._slope: float = 1.0
        self._intercept: float = 0.0
        self._fitted: bool = False
        self._run: CalibrationRun | None = None

    @property
    def is_fitted(self) -> bool:
        return self._fitted

    @property
    def run(self) -> CalibrationRun | None:
        return self._run

    def fit(
        self,
        *,
        samples: list[EvaluationSample],
        base_model_run_id: UUID,
        protocol: EvaluationProtocol | None = None,
    ) -> CalibrationRun:
        proto = protocol or EvaluationProtocol()
        scores, labels, in_hash = _extract_calibration_arrays(
            samples, score_kind="RAW_LOGIT"
        )
        n = len(labels)
        pos = sum(labels)
        neg = n - pos
        cal_id = uuid5(
            NAMESPACE_URL,
            f"afet360:wf4d:platt:{base_model_run_id}:{in_hash}:{self.algorithm_version}",
        )
        if (
            n < proto.min_calibration_samples
            or pos < proto.min_calibration_positives
            or neg < proto.min_calibration_positives
        ):
            self._fitted = False
            self._run = CalibrationRun(
                calibrator_id=cal_id,
                method="PLATT_SIGMOID",
                input_score_kind="RAW_LOGIT",
                base_model_run_id=base_model_run_id,
                calibration_partition=EvaluationPartition.CALIBRATION,
                sample_count=n,
                positive_count=pos,
                negative_count=neg,
                input_checksum=in_hash,
                output_checksum=None,
                algorithm_version=self.algorithm_version,
                fit_status="CALIBRATION_INSUFFICIENT_SAMPLE",
                parameters={},
                failure_reason=(
                    f"Insufficient calibration support (n={n}, pos={pos}, neg={neg}; "
                    f"requires n>={proto.min_calibration_samples}, pos/neg>={proto.min_calibration_positives})."
                ),
            )
            return self._run

        from sklearn.linear_model import LogisticRegression

        x_arr = np.asarray(scores, dtype=np.float64).reshape(-1, 1)
        y_arr = np.asarray(labels, dtype=np.int64)
        lr = LogisticRegression(C=1e6, solver="lbfgs", max_iter=500, random_state=0)
        lr.fit(x_arr, y_arr)
        n_iter = int(np.max(lr.n_iter_))
        if n_iter >= 500:
            self._fitted = False
            self._run = CalibrationRun(
                calibrator_id=cal_id,
                method="PLATT_SIGMOID",
                input_score_kind="RAW_LOGIT",
                base_model_run_id=base_model_run_id,
                calibration_partition=EvaluationPartition.CALIBRATION,
                sample_count=n,
                positive_count=pos,
                negative_count=neg,
                input_checksum=in_hash,
                output_checksum=None,
                algorithm_version=self.algorithm_version,
                fit_status="CONVERGENCE_FAILED",
                parameters={},
                failure_reason="Platt sigmoid optimizer reached max_iter without convergence.",
            )
            return self._run

        self._slope = round(float(lr.coef_[0][0]), 10)
        self._intercept = round(float(lr.intercept_[0]), 10)
        self._fitted = True
        params = {"slope": self._slope, "intercept": self._intercept, "n_iter": n_iter}
        self._run = CalibrationRun(
            calibrator_id=cal_id,
            method="PLATT_SIGMOID",
            input_score_kind="RAW_LOGIT",
            base_model_run_id=base_model_run_id,
            calibration_partition=EvaluationPartition.CALIBRATION,
            sample_count=n,
            positive_count=pos,
            negative_count=neg,
            input_checksum=in_hash,
            output_checksum=_sha256_json(params),
            algorithm_version=self.algorithm_version,
            fit_status="FITTED",
            parameters=params,
            failure_reason=None,
        )
        return self._run

    def predict(self, raw_logits: list[float]) -> list[float]:
        if not self._fitted:
            raise RuntimeError("PlattCalibrator is not fitted.")
        out: list[float] = []
        for x in raw_logits:
            if not math.isfinite(x):
                raise ValueError(f"Non-finite raw logit: {x}")
            out.append(round(_sigmoid(self._slope * x + self._intercept), 8))
        return out


class IsotonicCalibrator:
    """Monotonic Isotonic Regression calibrator with strict minimum sample guard against overfitting."""

    algorithm_version = "isotonic-pava.v1"

    def __init__(self) -> None:
        self._x_thresholds: list[float] = []
        self._y_thresholds: list[float] = []
        self._fitted: bool = False
        self._run: CalibrationRun | None = None

    @property
    def is_fitted(self) -> bool:
        return self._fitted

    @property
    def run(self) -> CalibrationRun | None:
        return self._run

    def fit(
        self,
        *,
        samples: list[EvaluationSample],
        base_model_run_id: UUID,
        protocol: EvaluationProtocol | None = None,
    ) -> CalibrationRun:
        proto = protocol or EvaluationProtocol()
        scores, labels, in_hash = _extract_calibration_arrays(
            samples, score_kind="UNCALIBRATED_PROB"
        )
        n = len(labels)
        pos = sum(labels)
        neg = n - pos
        cal_id = uuid5(
            NAMESPACE_URL,
            f"afet360:wf4d:isotonic:{base_model_run_id}:{in_hash}:{self.algorithm_version}",
        )
        if (
            n < proto.min_isotonic_samples
            or pos < proto.min_isotonic_positives
            or neg < proto.min_isotonic_positives
        ):
            self._fitted = False
            self._run = CalibrationRun(
                calibrator_id=cal_id,
                method="ISOTONIC",
                input_score_kind="UNCALIBRATED_PROB",
                base_model_run_id=base_model_run_id,
                calibration_partition=EvaluationPartition.CALIBRATION,
                sample_count=n,
                positive_count=pos,
                negative_count=neg,
                input_checksum=in_hash,
                output_checksum=None,
                algorithm_version=self.algorithm_version,
                fit_status="CALIBRATION_INSUFFICIENT_SAMPLE",
                parameters={},
                failure_reason=(
                    f"Isotonic calibration blocked to prevent small-sample overfitting "
                    f"(n={n}, pos={pos}, neg={neg}; requires n>={proto.min_isotonic_samples}, "
                    f"pos/neg>={proto.min_isotonic_positives})."
                ),
            )
            return self._run

        from sklearn.isotonic import IsotonicRegression

        iso = IsotonicRegression(y_min=0.0, y_max=1.0, out_of_bounds="clip")
        iso.fit(
            np.asarray(scores, dtype=np.float64), np.asarray(labels, dtype=np.float64)
        )
        self._x_thresholds = [round(float(v), 10) for v in iso.X_thresholds_.tolist()]
        self._y_thresholds = [round(float(v), 10) for v in iso.y_thresholds_.tolist()]
        self._fitted = True
        params = {
            "x_thresholds": self._x_thresholds,
            "y_thresholds": self._y_thresholds,
            "knot_count": len(self._x_thresholds),
        }
        self._run = CalibrationRun(
            calibrator_id=cal_id,
            method="ISOTONIC",
            input_score_kind="UNCALIBRATED_PROB",
            base_model_run_id=base_model_run_id,
            calibration_partition=EvaluationPartition.CALIBRATION,
            sample_count=n,
            positive_count=pos,
            negative_count=neg,
            input_checksum=in_hash,
            output_checksum=_sha256_json(params),
            algorithm_version=self.algorithm_version,
            fit_status="FITTED",
            parameters=params,
            failure_reason=None,
        )
        return self._run

    def predict(self, probabilities: list[float]) -> list[float]:
        if not self._fitted:
            raise RuntimeError("IsotonicCalibrator is not fitted.")
        xs = np.asarray(self._x_thresholds, dtype=np.float64)
        ys = np.asarray(self._y_thresholds, dtype=np.float64)
        out: list[float] = []
        for p in probabilities:
            pv = validate_probability(p)
            val = float(np.interp(pv, xs, ys))
            out.append(round(min(1.0, max(0.0, val)), 8))
        return out


def select_calibration_method_on_partition(
    *,
    selection_samples: list[EvaluationSample],
    raw_probs: list[float],
    platt_probs: list[float] | None,
    isotonic_probs: list[float] | None,
    protocol: EvaluationProtocol | None = None,
) -> dict[str, Any]:
    """Select among RAW, PLATT_SIGMOID, and ISOTONIC strictly on non-TEST partition by Brier then LogLoss."""
    proto = protocol or EvaluationProtocol()
    for s in selection_samples:
        if s.partition == EvaluationPartition.HELD_OUT_TEST:
            raise CalibrationLeakageError(
                "Calibration method selection must NEVER inspect HELD_OUT_TEST samples."
            )
    y_true = [
        1 if s.true_label == ObservationLabel.POSITIVE else 0 for s in selection_samples
    ]
    candidates: dict[str, list[float]] = {"RAW_UNCALIBRATED": raw_probs}
    if platt_probs is not None:
        candidates["PLATT_SIGMOID"] = platt_probs
    if isotonic_probs is not None:
        candidates["ISOTONIC"] = isotonic_probs

    scores_table: dict[str, dict[str, float | None]] = {}
    best_name = "RAW_UNCALIBRATED"
    best_key = (float("inf"), float("inf"))

    for name, probs in candidates.items():
        b = compute_brier_score(y_true, probs)
        ll = compute_log_loss(y_true, probs, eps=proto.log_loss_eps)
        scores_table[name] = {"brier_score": b, "log_loss": ll}
        if b is not None and ll is not None:
            key = (b, ll)
            if key < best_key:
                best_key = key
                best_name = name

    return {
        "selected_method": best_name,
        "selection_criterion": proto.calibration_selection_criterion,
        "candidate_scores": scores_table,
    }


def select_decision_threshold(
    *,
    samples: list[EvaluationSample],
    policy: Literal[
        "FIXED_05",
        "MAX_F1",
        "RECALL_CONSTRAINED",
        "PRECISION_CONSTRAINED",
        "COST_SENSITIVE",
    ],
    min_recall: float = 0.60,
    min_precision: float = 0.25,
    fn_to_fp_cost_ratio: float = 3.0,
    protocol: EvaluationProtocol | None = None,
) -> ThresholdSelectionResult:
    """Select decision threshold strictly on THRESHOLD_SELECTION / MODEL_SELECTION_VALIDATION (NEVER TEST)."""
    proto = protocol or EvaluationProtocol()
    if not samples:
        raise ValueError("Cannot select decision threshold on empty samples")

    partition_used = samples[0].partition
    for s in samples:
        if s.partition == EvaluationPartition.HELD_OUT_TEST:
            raise ThresholdLeakageError(
                f"HELD_OUT_TEST sample {s.sample_id} is strictly forbidden during threshold selection."
            )
        if s.partition not in {
            EvaluationPartition.THRESHOLD_SELECTION,
            EvaluationPartition.MODEL_SELECTION_VALIDATION,
        }:
            raise ThresholdLeakageError(
                f"Threshold selection requires THRESHOLD_SELECTION or MODEL_SELECTION_VALIDATION, got {s.partition.value}."
            )

    eligible = [
        s
        for s in sorted(samples, key=lambda x: str(x.sample_id))
        if s.true_label
        in {ObservationLabel.POSITIVE, ObservationLabel.OBSERVED_NEGATIVE}
        and s.predicted_probability is not None
        and not s.abstained
    ]
    y_true = [1 if s.true_label == ObservationLabel.POSITIVE else 0 for s in eligible]
    y_prob = [
        validate_probability(float(s.predicted_probability))
        for s in eligible
        if s.predicted_probability is not None
    ]
    in_hash = _sha256_json([str(s.sample_id) for s in eligible])

    def _finish(
        thr: float,
        obj_name: str,
        obj_val: float | None,
        constraints: dict[str, Any],
        feasible: bool,
    ) -> ThresholdSelectionResult:
        p_hash = _sha256_json(
            {
                "policy": policy,
                "threshold": thr,
                "constraints": constraints,
                "tie_breaker": proto.threshold_tie_breaker,
                "input_checksum": in_hash,
            }
        )
        return ThresholdSelectionResult(
            policy=policy,
            selected_threshold=round(min(1.0, max(0.0, thr)), 8),
            selection_partition=partition_used,
            objective_name=obj_name,
            objective_value=round(obj_val, 8) if obj_val is not None else None,
            constraints=constraints,
            feasible=feasible,
            tie_breaking_rule=proto.threshold_tie_breaker,
            input_checksum=in_hash,
            policy_checksum=p_hash,
        )

    if policy == "FIXED_05" or not y_true or len(set(y_true)) < 2:
        return _finish(
            0.5,
            "fixed_baseline_0.5",
            None,
            {"fixed": 0.5},
            feasible=(policy == "FIXED_05"),
        )

    grid = sorted(
        set(
            [round(i / 100.0, 4) for i in range(1, 100)] + [round(p, 6) for p in y_prob]
        )
    )
    best_thr = 0.5
    best_obj: float | None = None
    feasible_found = False

    for thr in grid:
        tp = sum(1 for y, p in zip(y_true, y_prob, strict=True) if y == 1 and p >= thr)
        fp = sum(1 for y, p in zip(y_true, y_prob, strict=True) if y == 0 and p >= thr)
        fn = sum(1 for y, p in zip(y_true, y_prob, strict=True) if y == 1 and p < thr)
        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2.0 * prec * rec) / (prec + rec) if (prec + rec) > 0 else 0.0

        is_ok = True
        if policy == "MAX_F1":
            obj = f1
        elif policy == "RECALL_CONSTRAINED":
            is_ok = rec >= min_recall
            obj = prec
        elif policy == "PRECISION_CONSTRAINED":
            is_ok = prec >= min_precision
            obj = rec
        else:  # COST_SENSITIVE (minimize expected weighted cost -> maximize negative cost)
            obj = -(fn_to_fp_cost_ratio * fn + fp) / len(y_true)

        if not is_ok:
            continue
        feasible_found = True
        if best_obj is None or obj > best_obj + 1e-12:
            best_obj = obj
            best_thr = thr
        elif abs(obj - best_obj) <= 1e-12:
            if proto.threshold_tie_breaker == "HIGHEST_THRESHOLD" and thr > best_thr:
                best_thr = thr
            elif proto.threshold_tie_breaker == "LOWEST_THRESHOLD" and thr < best_thr:
                best_thr = thr

    constraints_map: dict[str, Any] = {}
    if policy == "RECALL_CONSTRAINED":
        constraints_map = {"min_recall": min_recall}
    elif policy == "PRECISION_CONSTRAINED":
        constraints_map = {"min_precision": min_precision}
    elif policy == "COST_SENSITIVE":
        constraints_map = {
            "fn_to_fp_cost_ratio": fn_to_fp_cost_ratio,
            "note": "Synthetic sensitivity ratio only; NOT verified real disaster operation cost.",
        }

    return _finish(
        best_thr if feasible_found else 0.5,
        policy.lower(),
        best_obj,
        constraints_map,
        feasible_found,
    )
