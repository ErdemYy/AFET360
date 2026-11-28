"""Comprehensive CPU-only offline tests for WF-4D-PREP Scientific Evaluation, Calibration, and Uncertainty Engine."""

from __future__ import annotations

import json
import math
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from pathlib import Path
from uuid import NAMESPACE_URL, UUID, uuid5

import numpy as np
import pytest
from sklearn.metrics import (
    auc,
    average_precision_score,
    brier_score_loss,
    log_loss,
    precision_recall_curve,
    roc_auc_score,
)

from afet360_api.science.common import DataOrigin
from afet360_api.science.forecasts import ForecastHorizon
from afet360_api.science.models import CalibrationStatus
from afet360_api.science.observations import CoverageStatus, ObservationLabel
from afet360_api.science.research import EvaluationMode
from afet360_api.wildfire_ml.calibration import (
    CalibrationLeakageError,
    IsotonicCalibrator,
    PlattCalibrator,
    ThresholdLeakageError,
    select_calibration_method_on_partition,
    select_decision_threshold,
)
from afet360_api.wildfire_ml.contracts import ExperimentClass, TargetClusterRecord
from afet360_api.wildfire_ml.evaluation_contracts import (
    AbstentionReason,
    EvaluationPartition,
    EvaluationProtocol,
    EvaluationSample,
)
from afet360_api.wildfire_ml.evaluator import (
    RealEvaluationBlockedError,
    assert_real_evaluation_blocked,
    run_synthetic_evaluation_suite,
    validate_evaluation_artifacts,
)
from afet360_api.wildfire_ml.metrics import (
    EvaluationIntegrityError,
    assert_synthetic_evaluation_origin,
    compute_average_precision,
    compute_brier_score,
    compute_classification_metrics,
    compute_denominator_report,
    compute_log_loss,
    compute_reliability_diagram,
    compute_roc_auc,
    compute_trapezoidal_pr_auc,
    join_predictions_by_sample_id,
    validate_probability,
)
from afet360_api.wildfire_ml.synthetic_v3 import (
    SYNTHETIC_EVAL_FIXTURE_V3_VERSION,
    generate_synthetic_evaluation_fixture_v3,
)
from afet360_api.wildfire_ml.trainer import get_os_process_memory_mib
from afet360_api.wildfire_ml.uncertainty import (
    TestFreezeRegistry,
    TestFreezeViolationError,
    block_bootstrap_metric,
    evaluate_event_level,
    evaluate_risk_coverage,
    paired_block_bootstrap_comparison,
)

DS_CHECKSUM = sha256(b"wf4d-test-dataset-v3").hexdigest()
SPLIT_CHECKSUM = sha256(b"wf4d-test-split-v3").hexdigest()
DEFAULT_RUN_ID = uuid5(NAMESPACE_URL, "afet360:wf4d-test-run-1")
DEFAULT_DS_ID = uuid5(NAMESPACE_URL, "afet360:wf4d-test-ds-1")


def _uid(name: str) -> UUID:
    return uuid5(NAMESPACE_URL, f"afet360:wf4d-test:{name}")


def _make_sample(
    idx: int,
    *,
    y: int | None = 0,
    prob: float | None = 0.25,
    raw_score: float | None = None,
    partition: EvaluationPartition = EvaluationPartition.HELD_OUT_TEST,
    horizon: ForecastHorizon = ForecastHorizon.HOURS_24,
    label_status: ObservationLabel = ObservationLabel.OBSERVED_NEGATIVE,
    coverage_status: CoverageStatus = CoverageStatus.SUFFICIENT,
    feature_eligible: bool = True,
    abstained: bool = False,
    abstention_reason: AbstentionReason | None = None,
    spatial_block: str = "BLK-A",
    cell_name: str = "MUGLA-C01",
    day_offset: int = 0,
    clusters: tuple[UUID, ...] = (),
    data_origin: DataOrigin = DataOrigin.SYNTHETIC,
    dataset_checksum: str = DS_CHECKSUM,
    model_run_id: UUID = DEFAULT_RUN_ID,
) -> EvaluationSample:
    issue = datetime(2025, 7, 1, 12, 0, tzinfo=UTC) + timedelta(days=day_offset)
    if y == 1 and label_status == ObservationLabel.OBSERVED_NEGATIVE:
        label_status = ObservationLabel.POSITIVE
    if raw_score is None and prob is not None:
        clipped = min(max(prob, 1e-6), 1.0 - 1e-6)
        raw_score = math.log(clipped / (1.0 - clipped))
    return EvaluationSample(
        model_run_id=model_run_id,
        dataset_id=DEFAULT_DS_ID,
        dataset_checksum=dataset_checksum,
        split_manifest_checksum=SPLIT_CHECKSUM,
        sample_id=_uid(f"samp-{idx:04d}"),
        cell_id=_uid(f"cell-{cell_name}"),
        parent_10km_cell_id=_uid(f"parent-{spatial_block}"),
        spatial_block=spatial_block,
        temporal_block=issue.strftime("%Y-%m-%d"),
        horizon=horizon,
        grid_id="mugla_1km_v1",
        issue_time=issue,
        outcome_start=issue,
        outcome_end=issue + timedelta(hours=int(horizon.value)),
        partition=partition,
        true_label=label_status,
        coverage_status=coverage_status,
        feature_eligible=feature_eligible,
        raw_score=raw_score,
        predicted_probability=prob,
        calibration_status=CalibrationStatus.UNCALIBRATED,
        data_origin=data_origin,
        target_cluster_ids=clusters,
        abstained=abstained,
        abstention_reason=abstention_reason,
    )


# ---------------------------------------------------------------------------
# 1. Metric reference parity against scikit-learn & edge cases
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "y_true", "y_prob"),
    [
        ("perfect", [0, 0, 0, 1, 1, 1], [0.05, 0.1, 0.2, 0.8, 0.9, 0.95]),
        ("inverted", [1, 1, 1, 0, 0, 0], [0.05, 0.1, 0.2, 0.8, 0.9, 0.95]),
        ("constant", [0, 1, 0, 1, 0, 0], [0.3, 0.3, 0.3, 0.3, 0.3, 0.3]),
        ("imbalanced", [0] * 18 + [1, 1], [0.02 * i for i in range(18)] + [0.7, 0.9]),
        ("tied_scores", [0, 1, 0, 1, 1, 0], [0.2, 0.5, 0.5, 0.5, 0.8, 0.8]),
        (
            "hand_verified",
            [1, 0, 1, 0, 0, 1, 0, 0],
            [0.9, 0.8, 0.7, 0.6, 0.4, 0.35, 0.2, 0.1],
        ),
    ],
)
def test_metric_reference_parity_with_sklearn(
    name: str,
    y_true: list[int],
    y_prob: list[float],
) -> None:
    """Our pure-Python metrics must match scikit-learn reference formulas within 1e-8."""
    ap = compute_average_precision(y_true, y_prob)
    trap = compute_trapezoidal_pr_auc(y_true, y_prob)
    roc = compute_roc_auc(y_true, y_prob)
    brier = compute_brier_score(y_true, y_prob)
    ll = compute_log_loss(y_true, y_prob, eps=1e-15)

    sk_ap = float(average_precision_score(y_true, y_prob))
    prec_curve, rec_curve, _ = precision_recall_curve(y_true, y_prob)
    sk_trap = float(auc(rec_curve, prec_curve))
    sk_roc = float(roc_auc_score(y_true, y_prob))
    sk_brier = float(brier_score_loss(y_true, y_prob))
    clipped = np.clip(np.asarray(y_prob, dtype=float), 1e-15, 1.0 - 1e-15)
    sk_ll = float(log_loss(y_true, clipped))

    assert ap is not None and math.isclose(ap, sk_ap, abs_tol=1e-8), name
    assert trap is not None and math.isclose(trap, sk_trap, abs_tol=1e-8), name
    assert roc is not None and math.isclose(roc, sk_roc, abs_tol=1e-8), name
    assert brier is not None and math.isclose(brier, sk_brier, abs_tol=1e-8), name
    assert ll is not None and math.isclose(ll, sk_ll, abs_tol=1e-8), name


def test_step_average_precision_and_trapezoidal_pr_auc_are_distinct() -> None:
    """Step AP and trapezoidal PR-AUC are distinct estimators and must both be reported honestly."""
    y_true = [1, 0, 1, 0, 0]
    y_prob = [0.9, 0.7, 0.6, 0.3, 0.1]
    ap = compute_average_precision(y_true, y_prob)
    trap = compute_trapezoidal_pr_auc(y_true, y_prob)
    assert ap is not None and trap is not None
    assert not math.isclose(ap, trap, abs_tol=1e-4)


def test_single_class_empty_invalid_prob_and_threshold_boundary_edge_cases() -> None:
    """Single-class/empty inputs return None + status; NaN/Inf/out-of-range rejected; p==thr -> positive."""
    samples_zero = [_make_sample(i, y=0, prob=0.1 * (i + 1)) for i in range(5)]
    res_zero = compute_classification_metrics(
        eligible_samples=samples_zero,
        model_run_id=DEFAULT_RUN_ID,
        horizon=ForecastHorizon.HOURS_24,
        threshold=0.5,
    )
    assert res_zero.auc_status == "UNDEFINED_SINGLE_CLASS"
    assert res_zero.average_precision is None
    assert res_zero.trapezoidal_pr_auc is None
    assert res_zero.roc_auc is None
    assert res_zero.brier_score is not None

    res_empty = compute_classification_metrics(
        eligible_samples=[],
        model_run_id=DEFAULT_RUN_ID,
        horizon=ForecastHorizon.HOURS_24,
        threshold=0.5,
    )
    assert res_empty.auc_status == "UNDEFINED_EMPTY"
    assert res_empty.brier_score is None
    assert res_empty.log_loss is None

    for bad in [math.nan, math.inf, -math.inf, -0.01, 1.01]:
        with pytest.raises(EvaluationIntegrityError):
            validate_probability(bad, context="test")

    boundary = [
        _make_sample(0, y=1, prob=0.5),
        _make_sample(1, y=0, prob=0.499999),
    ]
    res_b = compute_classification_metrics(
        eligible_samples=boundary,
        model_run_id=DEFAULT_RUN_ID,
        horizon=ForecastHorizon.HOURS_24,
        threshold=0.5,
    )
    assert res_b.tp == 1 and res_b.tn == 1 and res_b.fp == 0 and res_b.fn == 0
    assert res_b.precision == 1.0 and res_b.recall == 1.0

    # Zero baseline Brier => BSS undefined (never divide by zero)
    res_zero_bss = compute_classification_metrics(
        eligible_samples=boundary,
        model_run_id=DEFAULT_RUN_ID,
        horizon=ForecastHorizon.HOURS_24,
        threshold=0.5,
        baseline_probabilities_by_id={
            boundary[0].sample_id: 1.0,
            boundary[1].sample_id: 0.0,
        },
    )
    assert res_zero_bss.brier_skill_score is None
    assert res_zero_bss.bss_status == "UNDEFINED_ZERO_BASELINE_BRIER"

    # Baseline denominator mismatch rejected
    with pytest.raises(EvaluationIntegrityError):
        compute_classification_metrics(
            eligible_samples=boundary,
            model_run_id=DEFAULT_RUN_ID,
            horizon=ForecastHorizon.HOURS_24,
            threshold=0.5,
            baseline_probabilities_by_id={boundary[0].sample_id: 0.5},
        )

    # Science EvaluationRecord interoperability
    sci_rec = res_b.to_science_evaluation_record(
        record_id=_uid("sci-eval-1"),
        split_manifest_ref=SPLIT_CHECKSUM,
        evaluated_at=datetime(2025, 8, 1, 0, 0, tzinfo=UTC),
    )
    assert sci_rec.evaluation_mode == EvaluationMode.SYNTHETIC
    assert sci_rec.model_version_id == DEFAULT_RUN_ID
    assert sci_rec.metrics["average_precision"] == res_b.average_precision


# ---------------------------------------------------------------------------
# 2. Deterministic sample-ID join & Denominator accounting
# ---------------------------------------------------------------------------


def test_deterministic_sample_id_join_and_integrity_checks() -> None:
    """Join matches by sample_id and rejects duplicates, horizon mismatches, and checksum mismatches."""
    s1 = _make_sample(1, y=1, prob=None, raw_score=None)
    s2 = _make_sample(2, y=0, prob=None, raw_score=None)
    labels = [s2, s1]  # intentionally out-of-order
    preds: dict[UUID, tuple[float | None, float | None, CalibrationStatus]] = {
        s1.sample_id: (1.386, 0.8, CalibrationStatus.UNCALIBRATED),
        s2.sample_id: (-1.386, 0.2, CalibrationStatus.UNCALIBRATED),
    }
    joined = join_predictions_by_sample_id(
        label_samples=labels,
        predictions_by_id=preds,
        expected_horizon=ForecastHorizon.HOURS_24,
        expected_dataset_checksum=DS_CHECKSUM,
    )
    by_id = {s.sample_id: s for s in joined}
    assert by_id[s1.sample_id].predicted_probability == 0.8
    assert by_id[s2.sample_id].predicted_probability == 0.2

    # Missing prediction -> marked missing (never fabricated)
    joined_miss = join_predictions_by_sample_id(
        label_samples=labels,
        predictions_by_id={s1.sample_id: (1.386, 0.8, CalibrationStatus.UNCALIBRATED)},
        expected_horizon=ForecastHorizon.HOURS_24,
        expected_dataset_checksum=DS_CHECKSUM,
    )
    denom_miss, elig_miss = compute_denominator_report(joined_miss)
    assert denom_miss.excluded_missing_prediction == 1
    assert denom_miss.eligible_total == 1
    assert len(elig_miss) == 1

    # Duplicate prediction sample_id rejected
    with pytest.raises(EvaluationIntegrityError, match="Duplicate sample_id"):
        join_predictions_by_sample_id(
            label_samples=labels,
            predictions_by_id=preds,
            expected_horizon=ForecastHorizon.HOURS_24,
            expected_dataset_checksum=DS_CHECKSUM,
            prediction_sample_ids_raw=[s1.sample_id, s1.sample_id],
        )

    # Duplicate label sample_id rejected
    with pytest.raises(EvaluationIntegrityError, match="Duplicate sample_id"):
        join_predictions_by_sample_id(
            label_samples=[s1, s1],
            predictions_by_id=preds,
            expected_horizon=ForecastHorizon.HOURS_24,
            expected_dataset_checksum=DS_CHECKSUM,
        )

    # Horizon mismatch rejected
    with pytest.raises(EvaluationIntegrityError, match="Horizon mismatch"):
        join_predictions_by_sample_id(
            label_samples=labels,
            predictions_by_id=preds,
            expected_horizon=ForecastHorizon.HOURS_48,
            expected_dataset_checksum=DS_CHECKSUM,
        )

    # Dataset checksum mismatch rejected
    with pytest.raises(EvaluationIntegrityError, match="Dataset checksum mismatch"):
        join_predictions_by_sample_id(
            label_samples=labels,
            predictions_by_id=preds,
            expected_horizon=ForecastHorizon.HOURS_24,
            expected_dataset_checksum=sha256(b"wrong").hexdigest(),
        )


def test_denominator_accounting_never_converts_unknown_or_abstained_to_negative() -> (
    None
):
    """UNKNOWN, INSUFFICIENT_OBSERVATION, NO_OPPORTUNITY, PURGED_BUFFER, and abstained are excluded cleanly."""
    samples = [
        _make_sample(1, y=1, prob=0.9),
        _make_sample(2, y=0, prob=0.1),
        _make_sample(
            3,
            y=None,
            prob=0.2,
            label_status=ObservationLabel.UNKNOWN,
            coverage_status=CoverageStatus.UNKNOWN,
        ),
        _make_sample(
            4,
            y=None,
            prob=0.3,
            label_status=ObservationLabel.INSUFFICIENT_OBSERVATION,
            coverage_status=CoverageStatus.INSUFFICIENT,
        ),
        _make_sample(
            5,
            y=None,
            prob=0.4,
            label_status=ObservationLabel.UNKNOWN,
            coverage_status=CoverageStatus.NO_OPPORTUNITY,
        ),
        _make_sample(
            6,
            y=0,
            prob=0.15,
            partition=EvaluationPartition.PURGED_BUFFER,
        ),
        _make_sample(
            7,
            y=0,
            prob=0.49,
            abstained=True,
            abstention_reason=AbstentionReason.HIGH_MODEL_UNCERTAINTY,
        ),
        _make_sample(8, y=0, prob=0.2, feature_eligible=False),
    ]
    denom, elig = compute_denominator_report(samples)
    assert denom.total_candidates == 8
    assert denom.eligible_total == 2
    assert denom.eligible_positive == 1
    assert denom.eligible_observed_negative == 1
    assert denom.excluded_total == 6
    assert denom.excluded_unknown == 1
    assert denom.excluded_insufficient_observation == 1
    assert denom.excluded_no_opportunity == 1
    assert denom.excluded_purged_buffer == 1
    assert denom.excluded_abstained == 1
    assert denom.excluded_scientific_blocker == 1
    assert denom.eligible_total + denom.excluded_total == denom.total_candidates
    assert len(elig) == 2
    assert denom.coverage_limitation_warning is not None


# ---------------------------------------------------------------------------
# 3. Calibration, Reliability Diagram & Leakage Guards
# ---------------------------------------------------------------------------


def test_calibration_platt_isotonic_insufficient_data_and_leakage_guards() -> None:
    """Calibration fits strictly on CALIBRATION partition, enforces min support, blocks TRAIN/TEST."""
    rng = np.random.default_rng(123)
    cal_samples: list[EvaluationSample] = []
    for i in range(150):
        logit = float(rng.normal(0.0, 1.5))
        true_p = 1.0 / (1.0 + math.exp(-logit))
        y = 1 if float(rng.random()) < true_p else 0
        raw_p = 1.0 / (1.0 + math.exp(-0.5 * logit))
        cal_samples.append(
            _make_sample(
                i,
                y=y,
                prob=raw_p,
                raw_score=logit,
                partition=EvaluationPartition.CALIBRATION,
            )
        )

    proto = EvaluationProtocol()
    platt = PlattCalibrator()
    p_run = platt.fit(
        samples=cal_samples, base_model_run_id=DEFAULT_RUN_ID, protocol=proto
    )
    assert p_run.fit_status == "FITTED"
    assert p_run.input_score_kind == "RAW_LOGIT"
    p_preds = platt.predict([-2.0, 0.0, 2.0])
    assert all(0.0 <= p <= 1.0 for p in p_preds)
    assert p_preds[0] < p_preds[1] < p_preds[2]

    iso = IsotonicCalibrator()
    i_run = iso.fit(
        samples=cal_samples, base_model_run_id=DEFAULT_RUN_ID, protocol=proto
    )
    assert i_run.fit_status == "FITTED"
    assert i_run.input_score_kind == "UNCALIBRATED_PROB"
    i_preds = iso.predict([0.1, 0.5, 0.9])
    assert all(0.0 <= p <= 1.0 for p in i_preds)
    assert i_preds[0] <= i_preds[1] <= i_preds[2]

    # Insufficient sample for Isotonic (n=50 < 120) -> honest CALIBRATION_INSUFFICIENT_SAMPLE
    small_iso = IsotonicCalibrator()
    s_run = small_iso.fit(
        samples=cal_samples[:50], base_model_run_id=DEFAULT_RUN_ID, protocol=proto
    )
    assert s_run.fit_status == "CALIBRATION_INSUFFICIENT_SAMPLE"
    assert not small_iso.is_fitted

    # Leakage guard: fitting on HELD_OUT_TEST or TRAIN must fail closed
    test_samples = [
        _make_sample(i, y=i % 2, prob=0.4, partition=EvaluationPartition.HELD_OUT_TEST)
        for i in range(50)
    ]
    with pytest.raises(CalibrationLeakageError):
        PlattCalibrator().fit(
            samples=test_samples, base_model_run_id=DEFAULT_RUN_ID, protocol=proto
        )

    train_samples = [
        _make_sample(i, y=i % 2, prob=0.4, partition=EvaluationPartition.TRAIN)
        for i in range(50)
    ]
    with pytest.raises(CalibrationLeakageError):
        IsotonicCalibrator().fit(
            samples=train_samples, base_model_run_id=DEFAULT_RUN_ID, protocol=proto
        )

    # Selecting calibration method on HELD_OUT_TEST must fail closed
    with pytest.raises(CalibrationLeakageError):
        select_calibration_method_on_partition(
            selection_samples=test_samples,
            raw_probs=[0.4] * 50,
            platt_probs=[0.4] * 50,
            isotonic_probs=None,
            protocol=proto,
        )


def test_reliability_diagram_empty_bins_and_wilson_ci() -> None:
    """Empty bins must expose None (never 0.0); non-empty bins must have valid Wilson 95% CI."""
    y_true = [0, 0, 1, 0, 1, 1]
    y_prob = [0.05, 0.08, 0.12, 0.85, 0.88, 0.92]
    rel_u = compute_reliability_diagram(
        y_true, y_prob, strategy="UNIFORM_FIXED", bin_count=10
    )
    assert len(rel_u.bins) == 10
    empty_bins = [b for b in rel_u.bins if b.is_empty]
    non_empty = [b for b in rel_u.bins if not b.is_empty]
    assert len(empty_bins) == 6
    assert len(non_empty) == 4
    for eb in empty_bins:
        assert eb.mean_predicted_probability is None
        assert eb.observed_positive_fraction is None
        assert eb.wilson_ci_lower is None and eb.wilson_ci_upper is None
    for nb in non_empty:
        lo = nb.wilson_ci_lower
        hi = nb.wilson_ci_upper
        obs = nb.observed_positive_fraction
        assert lo is not None and hi is not None and obs is not None
        assert 0.0 <= lo <= obs <= hi <= 1.0

    rel_q = compute_reliability_diagram(
        y_true, y_prob, strategy="EQUAL_FREQUENCY", bin_count=3
    )
    assert sum(b.sample_count for b in rel_q.bins) == len(y_true)


# ---------------------------------------------------------------------------
# 4. Threshold selection policies & Leakage guard
# ---------------------------------------------------------------------------


def test_threshold_selection_policies_and_test_leakage_guard() -> None:
    """All 5 threshold policies work on THRESHOLD_SELECTION and reject HELD_OUT_TEST."""
    thr_samples = [
        _make_sample(
            0, y=0, prob=0.1, partition=EvaluationPartition.THRESHOLD_SELECTION
        ),
        _make_sample(
            1, y=0, prob=0.2, partition=EvaluationPartition.THRESHOLD_SELECTION
        ),
        _make_sample(
            2, y=1, prob=0.4, partition=EvaluationPartition.THRESHOLD_SELECTION
        ),
        _make_sample(
            3, y=0, prob=0.5, partition=EvaluationPartition.THRESHOLD_SELECTION
        ),
        _make_sample(
            4, y=1, prob=0.75, partition=EvaluationPartition.THRESHOLD_SELECTION
        ),
        _make_sample(
            5, y=1, prob=0.9, partition=EvaluationPartition.THRESHOLD_SELECTION
        ),
    ]
    res_f05 = select_decision_threshold(samples=thr_samples, policy="FIXED_05")
    assert res_f05.selected_threshold == 0.5 and res_f05.feasible

    res_f1 = select_decision_threshold(samples=thr_samples, policy="MAX_F1")
    assert res_f1.feasible and 0.0 <= res_f1.selected_threshold <= 1.0

    res_rec = select_decision_threshold(
        samples=thr_samples, policy="RECALL_CONSTRAINED", min_recall=0.9
    )
    assert res_rec.feasible and res_rec.selected_threshold <= 0.4

    res_prec = select_decision_threshold(
        samples=thr_samples, policy="PRECISION_CONSTRAINED", min_precision=0.95
    )
    assert res_prec.feasible and res_prec.selected_threshold >= 0.75

    res_cost = select_decision_threshold(
        samples=thr_samples, policy="COST_SENSITIVE", fn_to_fp_cost_ratio=5.0
    )
    assert res_cost.feasible

    # Must reject HELD_OUT_TEST
    test_samples = [
        _make_sample(i, y=i % 2, prob=0.5, partition=EvaluationPartition.HELD_OUT_TEST)
        for i in range(6)
    ]
    with pytest.raises(ThresholdLeakageError):
        select_decision_threshold(samples=test_samples, policy="MAX_F1")


# ---------------------------------------------------------------------------
# 5. Spatial-Temporal Block Bootstrap, Event-Level, Abstention & Test Freeze
# ---------------------------------------------------------------------------


def test_paired_block_bootstrap_and_insufficient_blocks() -> None:
    """Paired bootstrap resamples identical spatial-temporal blocks and fails honestly with <5 blocks."""
    run_a = _uid("run-a")
    run_b = _uid("run-b")
    samples_a: list[EvaluationSample] = []
    samples_b: list[EvaluationSample] = []
    idx = 0
    for blk in range(6):
        for j in range(6):
            y = 1 if j == 0 else 0
            pa = 0.85 if y == 1 else 0.15
            pb = 0.55 if y == 1 else 0.35
            samples_a.append(
                _make_sample(
                    idx,
                    y=y,
                    prob=pa,
                    spatial_block=f"BLK-{blk}",
                    day_offset=blk,
                    model_run_id=run_a,
                )
            )
            samples_b.append(
                _make_sample(
                    idx,
                    y=y,
                    prob=pb,
                    spatial_block=f"BLK-{blk}",
                    day_offset=blk,
                    model_run_id=run_b,
                )
            )
            idx += 1

    ci_single = block_bootstrap_metric(
        eligible_samples=samples_a,
        metric_name="average_precision",
        replicates=80,
        seed=42,
    )
    assert ci_single.status == "COMPUTED"
    lo = ci_single.ci_lower
    hi = ci_single.ci_upper
    est = ci_single.point_estimate
    assert lo is not None and hi is not None and est is not None
    assert lo <= est <= hi

    paired = paired_block_bootstrap_comparison(
        samples_a=samples_a,
        samples_b=samples_b,
        model_a_name="MODEL_A",
        model_b_name="MODEL_B",
        metric_name="brier_score",
        horizon=ForecastHorizon.HOURS_24,
        replicates=80,
        seed=42,
    )
    assert paired.status == "COMPUTED"
    assert paired.point_difference is not None and paired.point_difference < 0.0
    assert paired.ci_upper is not None and paired.ci_upper < 0.0
    assert "does NOT prove" in paired.zero_in_ci_not_equivalence_note

    # Fewer than 5 blocks -> INSUFFICIENT_BLOCKS
    few_blocks = samples_a[:12]  # only 2 blocks
    ci_few = block_bootstrap_metric(
        eligible_samples=few_blocks,
        metric_name="brier_score",
        replicates=50,
        seed=42,
    )
    assert ci_few.status == "INSUFFICIENT_BLOCKS"
    assert ci_few.ci_lower is None

    # Mismatched sample IDs rejected
    with pytest.raises(ValueError, match="identical eligible sample_id denominators"):
        paired_block_bootstrap_comparison(
            samples_a=samples_a,
            samples_b=samples_b[:-1],
            model_a_name="A",
            model_b_name="B",
            metric_name="brier_score",
            horizon=ForecastHorizon.HOURS_24,
            replicates=20,
            seed=42,
        )


def test_event_level_deduplication_and_risk_coverage_edge_cases() -> None:
    """Duplicate cluster alerts collapse so detected_clusters <= unique_target_clusters; all-abstained safe."""
    cl1_id = _uid("cluster-1")
    cl2_id = _uid("cluster-2")
    t0 = datetime(2025, 7, 1, 20, 0, tzinfo=UTC)
    clusters_by_id = {
        cl1_id: TargetClusterRecord(
            cluster_id=cl1_id,
            protocol_version="wf-4b-prep.cluster.v1",
            spatial_cluster_id="SP-1",
            cell_ids=(_uid("cell-C1"),),
            first_observed_at=t0,
            last_observed_at=t0 + timedelta(hours=24),
            observation_ids=(_uid("obs-1"),),
            source_revision_ids=(_uid("rev-1"),),
            provenance_note="Synthetic cluster 1 for event-level deduplication test.",
        ),
        cl2_id: TargetClusterRecord(
            cluster_id=cl2_id,
            protocol_version="wf-4b-prep.cluster.v1",
            spatial_cluster_id="SP-2",
            cell_ids=(_uid("cell-C2"),),
            first_observed_at=t0 + timedelta(days=5),
            last_observed_at=t0 + timedelta(days=5, hours=12),
            observation_ids=(_uid("obs-2"),),
            source_revision_ids=(_uid("rev-2"),),
            provenance_note="Synthetic cluster 2 for event-level deduplication test.",
        ),
    }
    samples = [
        _make_sample(
            1, y=1, prob=0.9, cell_name="C1", day_offset=0, clusters=(cl1_id,)
        ),
        _make_sample(
            2, y=1, prob=0.85, cell_name="C1", day_offset=1, clusters=(cl1_id,)
        ),
        _make_sample(
            3, y=1, prob=0.2, cell_name="C2", day_offset=5, clusters=(cl2_id,)
        ),
        _make_sample(4, y=0, prob=0.8, cell_name="C3", day_offset=10, clusters=()),
        _make_sample(5, y=0, prob=0.1, cell_name="C4", day_offset=12, clusters=()),
    ]
    evt = evaluate_event_level(
        eligible_samples=samples,
        clusters_by_id=clusters_by_id,
        threshold=0.5,
        horizon=ForecastHorizon.HOURS_24,
    )
    assert evt.unique_target_clusters == 2
    assert evt.detected_clusters == 1
    assert evt.missed_clusters == 1
    assert evt.detected_clusters <= evt.unique_target_clusters
    assert evt.duplicate_alerts_collapsed == 1
    assert evt.operational_early_warning_claim is False
    assert evt.independent_fire_event_claim is False

    # Risk-coverage curve including all-abstained (confidence_threshold=0.49)
    rc = evaluate_risk_coverage(
        all_eligible_or_abstained=samples,
        decision_threshold=0.5,
        confidence_thresholds=(0.0, 0.35, 0.49),
    )
    assert len(rc.points) == 3
    assert rc.points[0].coverage == 1.0
    assert rc.points[-1].coverage == 0.0
    assert rc.points[-1].abstained_count == len(samples)
    assert rc.points[-1].selective_risk_brier is None
    assert rc.points[-1].selective_error_rate is None


def test_test_set_freeze_blocks_silent_mutation_and_real_reuse() -> None:
    """Silent config mutation after held-out test access raises TestFreezeViolationError."""
    reg = TestFreezeRegistry()
    art1 = sha256(b"art1").hexdigest()
    pre1 = sha256(b"pre1").hexdigest()
    cal1 = sha256(b"cal1").hexdigest()
    cal2 = sha256(b"cal2").hexdigest()
    thr1 = sha256(b"thr1").hexdigest()
    samp_chk = sha256(b"samples1").hexdigest()

    m1 = reg.register_freeze(
        experiment_revision=1,
        dataset_checksum=DS_CHECKSUM,
        model_artifact_checksum=art1,
        preprocessor_checksum=pre1,
        calibrator_checksum=cal1,
        threshold_policy_checksum=thr1,
        sample_identity_checksum=samp_chk,
        evaluation_protocol_version="wf-4d-prep.evaluation.v1",
        horizon=ForecastHorizon.HOURS_24,
        data_origin=DataOrigin.SYNTHETIC,
        experiment_class=ExperimentClass.RETROSPECTIVE_EXPLANATORY,
        model_key="XGBOOST_CPU",
    )
    reg.record_test_access(
        freeze_id=m1.freeze_id,
        expected_fingerprint=m1.fingerprint(),
        access_note="first_synthetic_eval",
    )

    # Silent mutation under the same revision -> BLOCKED
    with pytest.raises(TestFreezeViolationError):
        reg.register_freeze(
            experiment_revision=1,
            dataset_checksum=DS_CHECKSUM,
            model_artifact_checksum=art1,
            preprocessor_checksum=pre1,
            calibrator_checksum=cal2,
            threshold_policy_checksum=thr1,
            sample_identity_checksum=samp_chk,
            evaluation_protocol_version="wf-4d-prep.evaluation.v1",
            horizon=ForecastHorizon.HOURS_24,
            data_origin=DataOrigin.SYNTHETIC,
            experiment_class=ExperimentClass.RETROSPECTIVE_EXPLANATORY,
            model_key="XGBOOST_CPU",
        )

    # Explicit new revision for synthetic is allowed
    m2 = reg.register_freeze(
        experiment_revision=2,
        dataset_checksum=DS_CHECKSUM,
        model_artifact_checksum=art1,
        preprocessor_checksum=pre1,
        calibrator_checksum=cal2,
        threshold_policy_checksum=thr1,
        sample_identity_checksum=samp_chk,
        evaluation_protocol_version="wf-4d-prep.evaluation.v1",
        horizon=ForecastHorizon.HOURS_24,
        data_origin=DataOrigin.SYNTHETIC,
        experiment_class=ExperimentClass.RETROSPECTIVE_EXPLANATORY,
        model_key="XGBOOST_CPU",
    )
    assert m2.freeze_id != m1.freeze_id

    # Real test set second access is strictly blocked
    m_real = reg.register_freeze(
        experiment_revision=1,
        dataset_checksum=sha256(b"real-ds").hexdigest(),
        model_artifact_checksum=art1,
        preprocessor_checksum=pre1,
        calibrator_checksum=cal1,
        threshold_policy_checksum=thr1,
        sample_identity_checksum=samp_chk,
        evaluation_protocol_version="wf-4d-prep.evaluation.v1",
        horizon=ForecastHorizon.HOURS_24,
        data_origin=DataOrigin.OBSERVED,
        experiment_class=ExperimentClass.STRICT_AS_OF_FORECAST_RESEARCH,
        model_key="XGBOOST_CPU",
    )
    reg.record_test_access(
        freeze_id=m_real.freeze_id,
        expected_fingerprint=m_real.fingerprint(),
        access_note="first_real_eval",
    )
    with pytest.raises(TestFreezeViolationError, match="already been accessed once"):
        reg.record_test_access(
            freeze_id=m_real.freeze_id,
            expected_fingerprint=m_real.fingerprint(),
            access_note="second_real_eval",
        )


# ---------------------------------------------------------------------------
# 6. Synthetic v3 Fixture, Real Fail-Closed, End-to-End Suite & Resource Bounds
# ---------------------------------------------------------------------------


def test_real_evaluation_fail_closed_and_cli_exit_code() -> None:
    """Real evaluation must always fail closed with RealEvaluationBlockedError and CLI exit code 2."""
    with pytest.raises(RealEvaluationBlockedError):
        assert_real_evaluation_blocked(
            data_origin=DataOrigin.OBSERVED,
            experiment_class=ExperimentClass.STRICT_AS_OF_FORECAST_RESEARCH,
        )

    real_sample = _make_sample(1, y=1, prob=0.8, data_origin=DataOrigin.OBSERVED)
    with pytest.raises(EvaluationIntegrityError, match="non-synthetic"):
        assert_synthetic_evaluation_origin([real_sample])

    repo_root = Path(__file__).resolve().parents[2]
    proc = subprocess.run(
        [
            sys.executable,
            str(repo_root / "scripts" / "wildfire_evaluation_prep.py"),
            "evaluate-real",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 2
    payload = json.loads(proc.stdout)
    assert payload["status"] == "BLOCKED"
    assert payload["real_models_evaluated"] == 0


def test_synthetic_v3_five_partitions_disjoint_and_end_to_end_smoke(
    tmp_path: Path,
) -> None:
    """v3 fixture enforces 5 disjoint chronological partitions and end-to-end suite validates SHA-256 & RAM."""
    fix = generate_synthetic_evaluation_fixture_v3(seed=2042)
    assert fix.version == SYNTHETIC_EVAL_FIXTURE_V3_VERSION
    assert len(fix.cells) == 24

    part_map = fix.partitions_by_horizon[ForecastHorizon.HOURS_24]
    p_times: dict[EvaluationPartition, list[datetime]] = {}
    for cand in fix.candidates_by_horizon[ForecastHorizon.HOURS_24]:
        part = part_map[cand.sample_id]
        p_times.setdefault(part, []).append(cand.forecast_issue_time)

    order = [
        EvaluationPartition.TRAIN,
        EvaluationPartition.MODEL_SELECTION_VALIDATION,
        EvaluationPartition.CALIBRATION,
        EvaluationPartition.THRESHOLD_SELECTION,
        EvaluationPartition.HELD_OUT_TEST,
    ]
    for prev_p, next_p in zip(order[:-1], order[1:], strict=True):
        assert max(p_times[prev_p]) < min(p_times[next_p])

    # Run a fast 1-horizon (24h), 30-replicate end-to-end suite into tmp_path
    summary = run_synthetic_evaluation_suite(
        output_dir=tmp_path / "eval_out",
        seed=2042,
        horizons=(ForecastHorizon.HOURS_24,),
        bootstrap_replicates=30,
        cpu_threads=2,
    )
    assert summary["attempted_evaluation_runs"] == 5
    assert summary["completed_evaluation_runs"] == 5
    assert summary["scientific_boundaries"]["real_models_evaluated"] == 0
    assert summary["resources"]["gpu_used"] is False
    assert summary["resources"]["cpu_threads"] == 2
    assert summary["resources"]["peak_process_rss_mib"] < 2048.0

    val = validate_evaluation_artifacts(tmp_path / "eval_out")
    assert val["status"] == "PASS"
    assert val["verified_bundles"] == 5
    assert val["errors"] == []

    ws_mib, peak_mib = get_os_process_memory_mib()
    assert ws_mib > 0.0 and peak_mib < 2048.0


def test_persistent_test_freeze_ledger_survives_restart_changed_experiment_concurrency_and_interruption(
    tmp_path: Path,
) -> None:
    """Atomic persistent ledger blocks process-restart bypass, changed experiment ID, concurrency, and interruption."""
    ledger = tmp_path / "freeze" / "test_freeze_ledger.json"
    art1 = sha256(b"art-persist-1").hexdigest()
    pre1 = sha256(b"pre-persist-1").hexdigest()
    cal1 = sha256(b"cal-persist-1").hexdigest()
    thr1 = sha256(b"thr-persist-1").hexdigest()
    samp_chk = sha256(b"snapshot-real-sim-1").hexdigest()
    ds_real = sha256(b"ds-real-sim-1").hexdigest()

    # Process 1 registers and consumes a real-like snapshot (using tmp_path only; never real archive)
    reg1 = TestFreezeRegistry(ledger_path=ledger)
    m1 = reg1.register_freeze(
        experiment_revision=1,
        dataset_checksum=ds_real,
        model_artifact_checksum=art1,
        preprocessor_checksum=pre1,
        calibrator_checksum=cal1,
        threshold_policy_checksum=thr1,
        sample_identity_checksum=samp_chk,
        evaluation_protocol_version="wf-4d-prep.evaluation.v1",
        horizon=ForecastHorizon.HOURS_24,
        data_origin=DataOrigin.OBSERVED,
        experiment_class=ExperimentClass.STRICT_AS_OF_FORECAST_RESEARCH,
        model_key="XGBOOST_CPU",
    )
    reg1.begin_test_evaluation(
        freeze_id=m1.freeze_id,
        expected_fingerprint=m1.fingerprint(),
        access_note="proc1_begin",
    )
    reg1.record_test_access(
        freeze_id=m1.freeze_id,
        expected_fingerprint=m1.fingerprint(),
        access_note="proc1_commit",
    )
    assert ledger.is_file()

    # Process 2 (simulated restart with brand new registry instance): same snapshot with DIFFERENT revision & model_key -> BLOCKED
    reg2 = TestFreezeRegistry(ledger_path=ledger)
    with pytest.raises(TestFreezeViolationError, match="already consumed"):
        reg2.register_freeze(
            experiment_revision=99,
            dataset_checksum=ds_real,
            model_artifact_checksum=art1,
            preprocessor_checksum=pre1,
            calibrator_checksum=cal1,
            threshold_policy_checksum=thr1,
            sample_identity_checksum=samp_chk,
            evaluation_protocol_version="wf-4d-prep.evaluation.v1",
            horizon=ForecastHorizon.HOURS_24,
            data_origin=DataOrigin.OBSERVED,
            experiment_class=ExperimentClass.STRICT_AS_OF_FORECAST_RESEARCH,
            model_key="NEW_EXPERIMENT_MODEL",
        )

    # True subprocess restart verification against same persistent ledger
    repo_root = Path(__file__).resolve().parents[2]
    check_script = (
        "import sys; from pathlib import Path; "
        f"sys.path.insert(0, {str(repo_root / 'apps' / 'api')!r}); "
        "from afet360_api.science.common import DataOrigin; "
        "from afet360_api.science.forecasts import ForecastHorizon; "
        "from afet360_api.wildfire_ml.contracts import ExperimentClass; "
        "from afet360_api.wildfire_ml.uncertainty import TestFreezeRegistry, TestFreezeViolationError; "
        f"r = TestFreezeRegistry(ledger_path=Path({str(ledger)!r})); "
        "try:\n"
        f"    r.register_freeze(experiment_revision=2, dataset_checksum={ds_real!r}, "
        f"model_artifact_checksum={art1!r}, preprocessor_checksum={pre1!r}, calibrator_checksum={cal1!r}, "
        f"threshold_policy_checksum={thr1!r}, sample_identity_checksum={samp_chk!r}, "
        "evaluation_protocol_version='wf-4d-prep.evaluation.v1', horizon=ForecastHorizon.HOURS_24, "
        "data_origin=DataOrigin.OBSERVED, experiment_class=ExperimentClass.STRICT_AS_OF_FORECAST_RESEARCH, model_key='ALT')\n"
        "    sys.exit(1)\n"
        "except TestFreezeViolationError:\n"
        "    sys.exit(0)\n"
    )
    proc = subprocess.run([sys.executable, "-c", check_script], check=False)
    assert proc.returncode == 0

    # Interrupted evaluation (begin without commit) fails closed on restart
    ledger_int = tmp_path / "freeze" / "interrupted_ledger.json"
    reg_int1 = TestFreezeRegistry(ledger_path=ledger_int)
    m_int = reg_int1.register_freeze(
        experiment_revision=1,
        dataset_checksum=DS_CHECKSUM,
        model_artifact_checksum=art1,
        preprocessor_checksum=pre1,
        calibrator_checksum=cal1,
        threshold_policy_checksum=thr1,
        sample_identity_checksum=samp_chk,
        evaluation_protocol_version="wf-4d-prep.evaluation.v1",
        horizon=ForecastHorizon.HOURS_48,
        data_origin=DataOrigin.SYNTHETIC,
        experiment_class=ExperimentClass.RETROSPECTIVE_EXPLANATORY,
        model_key="LIGHTGBM_CPU",
    )
    reg_int1.begin_test_evaluation(
        freeze_id=m_int.freeze_id,
        expected_fingerprint=m_int.fingerprint(),
        access_note="interrupted_run",
    )
    reg_int2 = TestFreezeRegistry(ledger_path=ledger_int)
    with pytest.raises(TestFreezeViolationError, match="Interrupted"):
        reg_int2.begin_test_evaluation(
            freeze_id=m_int.freeze_id,
            expected_fingerprint=m_int.fingerprint(),
            access_note="retry_without_audit",
        )

    # Concurrent evaluation attempt blocked by exclusive lockfile
    lock_file = ledger_int.with_suffix(ledger_int.suffix + ".lock")
    lock_file.write_text('{"pid": 99999}', encoding="utf-8")
    try:
        with pytest.raises(TestFreezeViolationError, match="Concurrent"):
            reg_int2.record_test_access(
                freeze_id=m_int.freeze_id,
                expected_fingerprint=m_int.fingerprint(),
                access_note="concurrent_attempt",
            )
    finally:
        lock_file.unlink(missing_ok=True)
