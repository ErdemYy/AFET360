"""Scientific evaluation, calibration, uncertainty, and test-freeze contracts (WF-4D-PREP).

Reuses canonical AFET360 science contracts (`afet360_api.science.*`) without creating
parallel model registries or database migrations.
"""

from __future__ import annotations

from enum import StrEnum
from hashlib import sha256
import json
from typing import Annotated, Any, Literal, Self
from uuid import UUID

from pydantic import Field, StrictInt, model_validator

from afet360_api.science.common import (
    Contract,
    DataOrigin,
    Digest,
    Fraction,
    ScientificNumber,
    Text,
    UtcTime,
)
from afet360_api.science.forecasts import ForecastHorizon
from afet360_api.science.observations import CoverageStatus, ObservationLabel
from afet360_api.science.research import (
    CalibrationStatus,
    EvaluationMode,
    EvaluationRecord,
)

from .contracts import ExperimentClass


class AbstentionReason(StrEnum):
    MISSING_REQUIRED_FEATURES = "MISSING_REQUIRED_FEATURES"
    INVALID_DATA_QUALITY = "INVALID_DATA_QUALITY"
    INSUFFICIENT_OBSERVATION_HISTORY = "INSUFFICIENT_OBSERVATION_HISTORY"
    DISTRIBUTION_SHIFT = "DISTRIBUTION_SHIFT"
    HIGH_MODEL_UNCERTAINTY = "HIGH_MODEL_UNCERTAINTY"
    UNSUPPORTED_EXPERIMENT_CLASS = "UNSUPPORTED_EXPERIMENT_CLASS"
    SCIENTIFIC_READINESS_BLOCKER = "SCIENTIFIC_READINESS_BLOCKER"


class EvaluationPartition(StrEnum):
    TRAIN = "TRAIN"
    MODEL_SELECTION_VALIDATION = "MODEL_SELECTION_VALIDATION"
    CALIBRATION = "CALIBRATION"
    THRESHOLD_SELECTION = "THRESHOLD_SELECTION"
    HELD_OUT_TEST = "HELD_OUT_TEST"
    PURGED_BUFFER = "PURGED_BUFFER"


class EvaluationProtocol(Contract):
    """Pre-registered WF-4D-PREP scientific evaluation & calibration protocol."""

    protocol_version: Text = "wf-4d-prep.evaluation.v1"
    primary_discrimination_metric: Literal["average_precision"] = "average_precision"
    log_loss_eps: Annotated[ScientificNumber, Field(gt=0, lt=0.1)] = 1e-15
    min_calibration_samples: Annotated[StrictInt, Field(ge=10)] = 40
    min_calibration_positives: Annotated[StrictInt, Field(ge=2)] = 5
    min_isotonic_samples: Annotated[StrictInt, Field(ge=20)] = 120
    min_isotonic_positives: Annotated[StrictInt, Field(ge=5)] = 15
    min_bootstrap_blocks: Annotated[StrictInt, Field(ge=3)] = 5
    reliability_bin_count: Annotated[StrictInt, Field(ge=2, le=20)] = 10
    calibration_selection_criterion: Literal["brier_score_then_log_loss"] = (
        "brier_score_then_log_loss"
    )
    threshold_tie_breaker: Literal["HIGHEST_THRESHOLD", "LOWEST_THRESHOLD"] = (
        "HIGHEST_THRESHOLD"
    )


class EvaluationSample(Contract):
    """Deterministic sample-ID-joined evaluation unit combining prediction, label, and provenance."""

    model_run_id: UUID
    dataset_id: UUID
    dataset_checksum: Digest
    split_manifest_checksum: Digest
    sample_id: UUID
    cell_id: UUID
    parent_10km_cell_id: UUID
    spatial_block: Text
    temporal_block: Text
    horizon: ForecastHorizon
    grid_id: Text
    issue_time: UtcTime
    outcome_start: UtcTime
    outcome_end: UtcTime
    partition: EvaluationPartition
    true_label: ObservationLabel
    coverage_status: CoverageStatus
    feature_eligible: bool
    raw_score: ScientificNumber | None = None
    predicted_probability: Fraction | None = None
    calibration_status: CalibrationStatus = CalibrationStatus.UNCALIBRATED
    data_origin: DataOrigin
    target_cluster_ids: tuple[UUID, ...] = ()
    abstained: bool = False
    abstention_reason: AbstentionReason | None = None
    scientific_blocker: Text | None = None

    @model_validator(mode="after")
    def verify_abstention_and_score_consistency(self) -> Self:
        if self.abstained and self.abstention_reason is None:
            raise ValueError(
                "Abstained evaluation sample must declare abstention_reason"
            )
        if self.outcome_end <= self.outcome_start:
            raise ValueError("outcome_end must be strictly after outcome_start")
        return self


class EvaluationDenominatorReport(Contract):
    """Complete accounting of eligible vs excluded samples; UNKNOWN never becomes negative."""

    total_candidates: Annotated[StrictInt, Field(ge=0)]
    eligible_positive: Annotated[StrictInt, Field(ge=0)]
    eligible_observed_negative: Annotated[StrictInt, Field(ge=0)]
    eligible_total: Annotated[StrictInt, Field(ge=0)]
    observed_prevalence: Fraction | None = None
    excluded_unknown: Annotated[StrictInt, Field(ge=0)] = 0
    excluded_insufficient_observation: Annotated[StrictInt, Field(ge=0)] = 0
    excluded_no_opportunity: Annotated[StrictInt, Field(ge=0)] = 0
    excluded_purged_buffer: Annotated[StrictInt, Field(ge=0)] = 0
    excluded_missing_prediction: Annotated[StrictInt, Field(ge=0)] = 0
    excluded_invalid_prediction: Annotated[StrictInt, Field(ge=0)] = 0
    excluded_abstained: Annotated[StrictInt, Field(ge=0)] = 0
    excluded_scientific_blocker: Annotated[StrictInt, Field(ge=0)] = 0
    excluded_total: Annotated[StrictInt, Field(ge=0)] = 0
    coverage_limitation_warning: Text | None = None


class CalibrationBin(Contract):
    """Single reliability diagram bin; empty bins carry None (never 0.0 observed fraction)."""

    bin_index: Annotated[StrictInt, Field(ge=0)]
    lower_bound: Fraction
    upper_bound: Fraction
    sample_count: Annotated[StrictInt, Field(ge=0)]
    mean_predicted_probability: Fraction | None = None
    observed_positive_fraction: Fraction | None = None
    wilson_ci_lower: Fraction | None = None
    wilson_ci_upper: Fraction | None = None
    is_empty: bool


class ReliabilityDiagramResult(Contract):
    binning_strategy: Literal["UNIFORM_FIXED", "EQUAL_FREQUENCY"]
    bin_count: Annotated[StrictInt, Field(ge=2)]
    non_empty_bin_count: Annotated[StrictInt, Field(ge=0)]
    ece: Fraction | None = None
    ece_bin_dependency_note: Text = "ECE depends on bin count and binning strategy; never interpret ECE alone without Brier Score and Log Loss."
    bins: tuple[CalibrationBin, ...]


class ClassificationMetricResult(Contract):
    """Complete threshold-independent, probability-quality, and threshold-dependent metrics."""

    metric_version: Text = "wf-4d-prep.metrics.v1"
    model_run_id: UUID
    horizon: ForecastHorizon
    calibration_status: CalibrationStatus
    sample_count: Annotated[StrictInt, Field(ge=0)]
    positive_count: Annotated[StrictInt, Field(ge=0)]
    negative_count: Annotated[StrictInt, Field(ge=0)]
    evaluation_prevalence: Fraction | None = None
    # Threshold-independent discrimination (AP and trapezoidal PR-AUC kept strictly distinct!)
    average_precision: Fraction | None = None
    trapezoidal_pr_auc: Fraction | None = None
    roc_auc: Fraction | None = None
    auc_status: Literal["COMPUTED", "UNDEFINED_SINGLE_CLASS", "UNDEFINED_EMPTY"]
    tie_handling_note: Text = "Exact descending-score step thresholds matching sklearn average_precision_score."
    # Probability quality
    brier_score: Annotated[ScientificNumber, Field(ge=0)] | None = None
    baseline_brier_score: Annotated[ScientificNumber, Field(ge=0)] | None = None
    brier_skill_score: ScientificNumber | None = None
    bss_status: Literal[
        "COMPUTED",
        "UNDEFINED_NO_BASELINE",
        "UNDEFINED_ZERO_BASELINE_BRIER",
        "UNDEFINED_EMPTY",
    ]
    log_loss: Annotated[ScientificNumber, Field(ge=0)] | None = None
    log_loss_eps: ScientificNumber = 1e-15
    calibration_in_the_large: ScientificNumber | None = None
    # Threshold-dependent metrics (explicitly bound to threshold_used)
    threshold_used: Fraction
    tp: Annotated[StrictInt, Field(ge=0)]
    fp: Annotated[StrictInt, Field(ge=0)]
    tn: Annotated[StrictInt, Field(ge=0)]
    fn: Annotated[StrictInt, Field(ge=0)]
    precision: Fraction | None = None
    recall: Fraction | None = None
    f1: Fraction | None = None
    f2: Fraction | None = None
    specificity: Fraction | None = None
    balanced_accuracy: Fraction | None = None
    fpr: Fraction | None = None
    fnr: Fraction | None = None
    threshold_metric_status: Literal[
        "COMPUTED", "ZERO_DENOMINATOR_PARTIAL", "UNDEFINED_EMPTY"
    ]
    accuracy_not_primary_warning: Text = "Under rare-event imbalance, accuracy is NOT a primary scientific metric; report AP with prevalence."

    def to_science_evaluation_record(
        self,
        *,
        record_id: UUID,
        split_manifest_ref: str,
        evaluated_at: UtcTime,
        mode: EvaluationMode = EvaluationMode.SYNTHETIC,
    ) -> EvaluationRecord:
        metrics_map: dict[str, ScientificNumber] = {}
        for k, v in (
            ("average_precision", self.average_precision),
            ("trapezoidal_pr_auc", self.trapezoidal_pr_auc),
            ("roc_auc", self.roc_auc),
            ("brier_score", self.brier_score),
            ("brier_skill_score", self.brier_skill_score),
            ("log_loss", self.log_loss),
            ("f1", self.f1),
            ("precision", self.precision),
            ("recall", self.recall),
        ):
            if v is not None:
                metrics_map[k] = float(v)
        return EvaluationRecord(
            id=record_id,
            model_version_id=self.model_run_id,
            evaluation_mode=mode,
            split_manifest_ref=split_manifest_ref,
            evaluated_at=evaluated_at,
            metrics=metrics_map,
        )


class CalibrationRun(Contract):
    """Audit record for a single post-hoc probability calibrator fit strictly on CALIBRATION partition."""

    calibrator_id: UUID
    method: Literal["PLATT_SIGMOID", "ISOTONIC"]
    input_score_kind: Literal["RAW_LOGIT", "UNCALIBRATED_PROB"]
    base_model_run_id: UUID
    calibration_partition: EvaluationPartition
    sample_count: Annotated[StrictInt, Field(ge=0)]
    positive_count: Annotated[StrictInt, Field(ge=0)]
    negative_count: Annotated[StrictInt, Field(ge=0)]
    input_checksum: Digest
    output_checksum: Digest | None = None
    algorithm_version: Text
    fit_status: Literal[
        "FITTED",
        "CALIBRATION_INSUFFICIENT_SAMPLE",
        "CONVERGENCE_FAILED",
        "LEAKAGE_BLOCKED",
    ]
    parameters: dict[str, Any] = Field(default_factory=dict)
    failure_reason: Text | None = None


class ThresholdSelectionResult(Contract):
    """Decision threshold selected strictly on THRESHOLD_SELECTION partition (never HELD_OUT_TEST)."""

    policy: Literal[
        "FIXED_05",
        "MAX_F1",
        "RECALL_CONSTRAINED",
        "PRECISION_CONSTRAINED",
        "COST_SENSITIVE",
    ]
    selected_threshold: Fraction
    selection_partition: EvaluationPartition
    objective_name: Text
    objective_value: ScientificNumber | None = None
    constraints: dict[str, Any] = Field(default_factory=dict)
    feasible: bool
    tie_breaking_rule: Text
    input_checksum: Digest
    policy_checksum: Digest


class BootstrapConfidenceInterval(Contract):
    """Spatial-temporal block bootstrap confidence interval."""

    metric_name: Text
    point_estimate: ScientificNumber | None = None
    ci_lower: ScientificNumber | None = None
    ci_upper: ScientificNumber | None = None
    confidence_level: Annotated[ScientificNumber, Field(gt=0, lt=1)] = 0.95
    block_definition: Text
    block_count: Annotated[StrictInt, Field(ge=0)]
    sampling_strategy: Literal["PAIRED_SPATIOTEMPORAL_BLOCK_BOOTSTRAP"] = (
        "PAIRED_SPATIOTEMPORAL_BLOCK_BOOTSTRAP"
    )
    random_seed: StrictInt
    replicates_requested: Annotated[StrictInt, Field(ge=1)]
    valid_replicates: Annotated[StrictInt, Field(ge=0)]
    failed_replicates: Annotated[StrictInt, Field(ge=0)]
    ci_method: Literal["PERCENTILE"] = "PERCENTILE"
    status: Literal["COMPUTED", "INSUFFICIENT_BLOCKS", "INSUFFICIENT_VALID_REPLICATES"]
    input_checksum: Digest


class PairedModelComparison(Contract):
    """Paired block-bootstrap comparison on identical samples & block draws."""

    model_a_name: Text
    model_b_name: Text
    metric_name: Text
    horizon: ForecastHorizon
    model_a_estimate: ScientificNumber | None = None
    model_b_estimate: ScientificNumber | None = None
    point_difference: ScientificNumber | None = None  # model_a - model_b
    ci_lower: ScientificNumber | None = None
    ci_upper: ScientificNumber | None = None
    sample_support: Annotated[StrictInt, Field(ge=0)]
    block_support: Annotated[StrictInt, Field(ge=0)]
    valid_replicates: Annotated[StrictInt, Field(ge=0)]
    status: Literal["COMPUTED", "INSUFFICIENT_BLOCKS", "INSUFFICIENT_VALID_REPLICATES"]
    zero_in_ci_not_equivalence_note: Text = "A confidence interval containing 0 does NOT prove strict equivalence between models."
    multiple_testing_note: Text = "Multiple pairwise comparisons require family-wise or FDR adjustment before confirmatory thesis claims."


class EventLevelEvaluationResult(Contract):
    """Cluster-deduplicated event-level evaluation reusing `TargetClusterRecord` identity."""

    horizon: ForecastHorizon
    threshold_used: Fraction
    unique_target_clusters: Annotated[StrictInt, Field(ge=0)]
    detected_clusters: Annotated[StrictInt, Field(ge=0)]
    missed_clusters: Annotated[StrictInt, Field(ge=0)]
    cluster_detection_recall: Fraction | None = None
    alert_sample_count: Annotated[StrictInt, Field(ge=0)]
    matched_alert_episode_count: Annotated[StrictInt, Field(ge=0)]
    unmatched_alert_episode_count: Annotated[StrictInt, Field(ge=0)]
    duplicate_alerts_collapsed: Annotated[StrictInt, Field(ge=0)]
    event_episode_precision: Fraction | None = None
    episode_grouping_policy: Text = "Contiguous/same-cell predicted alert samples grouped by (cell_id, spatial_block, non-overlapping episode window)."
    lead_time_hours_min: ScientificNumber | None = None
    lead_time_hours_median: ScientificNumber | None = None
    lead_time_hours_max: ScientificNumber | None = None
    operational_early_warning_claim: Literal[False] = False
    independent_fire_event_claim: Literal[False] = False


class RiskCoveragePoint(Contract):
    confidence_threshold: Fraction
    coverage: Fraction
    evaluated_sample_count: Annotated[StrictInt, Field(ge=0)]
    abstained_count: Annotated[StrictInt, Field(ge=0)]
    selective_risk_brier: Annotated[ScientificNumber, Field(ge=0)] | None = None
    selective_error_rate: Fraction | None = None
    positive_support: Annotated[StrictInt, Field(ge=0)]
    negative_support: Annotated[StrictInt, Field(ge=0)]


class RiskCoverageCurve(Contract):
    uncertainty_proxy_name: Text = "abs_prob_distance_from_0.5"
    proxy_limitation_note: Text = "|p - 0.5| is a calibration-dependent confidence proxy, NOT true epistemic uncertainty."
    total_eligible_before_abstention: Annotated[StrictInt, Field(ge=0)]
    always_abstained_count: Annotated[StrictInt, Field(ge=0)]
    points: tuple[RiskCoveragePoint, ...]


class TestFreezeManifest(Contract):
    """Immutable held-out test evaluation freeze manifest guarding against silent re-tuning."""

    freeze_id: UUID
    experiment_revision: Annotated[StrictInt, Field(ge=1)]
    dataset_checksum: Digest
    model_artifact_checksum: Digest
    preprocessor_checksum: Digest
    calibrator_checksum: Digest
    threshold_policy_checksum: Digest
    evaluation_protocol_version: Text
    sample_identity_checksum: Digest
    experiment_class: ExperimentClass
    horizon: ForecastHorizon
    data_origin: DataOrigin
    created_at: UtcTime
    access_count: Annotated[StrictInt, Field(ge=0)] = 0
    prior_access_audit: tuple[Text, ...] = ()

    def fingerprint(self) -> str:
        payload = {
            "dataset_checksum": self.dataset_checksum,
            "model_artifact_checksum": self.model_artifact_checksum,
            "preprocessor_checksum": self.preprocessor_checksum,
            "calibrator_checksum": self.calibrator_checksum,
            "threshold_policy_checksum": self.threshold_policy_checksum,
            "evaluation_protocol_version": self.evaluation_protocol_version,
            "sample_identity_checksum": self.sample_identity_checksum,
            "experiment_class": self.experiment_class.value,
            "horizon": int(self.horizon),
            "data_origin": self.data_origin.value,
        }
        return sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
