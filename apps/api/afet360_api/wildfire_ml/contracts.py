"""Scientific domain contracts for WF-4B-PREP wildfire feature engineering and datasets.

Reuses canonical AFET360 science contracts (`afet360_api.science.*`) without creating
duplicate base types or database migrations.
"""

from __future__ import annotations

from datetime import timedelta
from enum import StrEnum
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
from afet360_api.science.observations import CoverageStatus, EventCluster, ObservationLabel
from afet360_api.science.research import FeatureDefinition


class ExperimentClass(StrEnum):
    RETROSPECTIVE_EXPLANATORY = "RETROSPECTIVE_EXPLANATORY"
    STRICT_AS_OF_FORECAST_RESEARCH = "STRICT_AS_OF_FORECAST_RESEARCH"


class FeatureGroup(StrEnum):
    METEOROLOGY = "METEOROLOGY"
    VEGETATION = "VEGETATION"
    TOPOGRAPHY = "TOPOGRAPHY"
    LAND_COVER = "LAND_COVER"
    SEASONALITY = "SEASONALITY"
    HISTORICAL_THERMAL = "HISTORICAL_THERMAL"
    OBSERVATION_COVERAGE = "OBSERVATION_COVERAGE"


class LeakageClass(StrEnum):
    STRICT_AS_OF_SAFE = "STRICT_AS_OF_SAFE"
    RETROSPECTIVE_REANALYSIS_ONLY = "RETROSPECTIVE_REANALYSIS_ONLY"
    STATIC_PROXY_POST_PUBLICATION_ONLY = "STATIC_PROXY_POST_PUBLICATION_ONLY"
    FORECAST_REQUIRES_PUBLICATION_PROOF = "FORECAST_REQUIRES_PUBLICATION_PROOF"


class MissingReason(StrEnum):
    MISSING_SOURCE_OBSERVATION = "MISSING_SOURCE_OBSERVATION"
    MISSING_SOURCE_VARIABLE = "MISSING_SOURCE_VARIABLE"
    INVALID_MEASUREMENT = "INVALID_MEASUREMENT"
    CLOUD_CONTAMINATION = "CLOUD_CONTAMINATION"
    NO_OBSERVATION_OPPORTUNITY = "NO_OBSERVATION_OPPORTUNITY"
    PUBLICATION_UNKNOWN = "PUBLICATION_UNKNOWN"
    INSUFFICIENT_HISTORY = "INSUFFICIENT_HISTORY"
    OUTSIDE_VALID_SPATIAL_SUPPORT = "OUTSIDE_VALID_SPATIAL_SUPPORT"
    FILL_VALUE_REJECTED = "FILL_VALUE_REJECTED"
    LEAKAGE_BLOCKED = "LEAKAGE_BLOCKED"


class AggregationMethod(StrEnum):
    AREA_WEIGHTED_MEAN = "AREA_WEIGHTED_MEAN"
    BILINEAR_CONTINUOUS = "BILINEAR_CONTINUOUS"
    NEAREST_NEIGHBOR_CATEGORICAL = "NEAREST_NEIGHBOR_CATEGORICAL"
    CIRCULAR_SIN_COS = "CIRCULAR_SIN_COS"
    ZONAL_CLASS_FRACTION = "ZONAL_CLASS_FRACTION"
    ROLLING_BACKWARD_MEAN = "ROLLING_BACKWARD_MEAN"
    ROLLING_BACKWARD_SUM = "ROLLING_BACKWARD_SUM"
    ROLLING_BACKWARD_MAX = "ROLLING_BACKWARD_MAX"
    ROLLING_BACKWARD_MIN = "ROLLING_BACKWARD_MIN"
    POINT_TO_CELL_COUNT = "POINT_TO_CELL_COUNT"
    EXACT_STATIC = "EXACT_STATIC"


class ReadinessVerdict(StrEnum):
    READY_SYNTHETIC_ONLY = "READY_SYNTHETIC_ONLY"
    BLOCKED = "BLOCKED"
    INSUFFICIENT_PUBLICATION_EVIDENCE = "INSUFFICIENT_PUBLICATION_EVIDENCE"
    NOT_READY = "NOT_READY"
    READY_FOR_APPROVED_PHASE_4B = "READY_FOR_APPROVED_PHASE_4B"


class SpatialAlignmentRecord(Contract):
    """Provenance and validity record for aligning a source variable to an AOI grid cell."""

    source_crs: Text
    target_crs: Text = "EPSG:32635"
    source_resolution: Text
    target_resolution_m: Annotated[StrictInt, Field(gt=0)]
    variable_kind: Literal["CONTINUOUS", "CATEGORICAL", "ANGULAR", "POINT_COUNT"]
    aggregation_method: AggregationMethod
    weighting_method: Text
    valid_area_m2: Annotated[ScientificNumber, Field(ge=0)]
    coverage_fraction: Fraction
    quality_status: Literal["VALID", "PARTIAL", "LOW_SUPPORT", "INVALID"]
    downscaling_warning: Text | None = None

    @model_validator(mode="after")
    def categorical_no_continuous_interp(self) -> Self:
        if self.variable_kind == "CATEGORICAL" and self.aggregation_method in {
            AggregationMethod.BILINEAR_CONTINUOUS,
            AggregationMethod.AREA_WEIGHTED_MEAN,
        }:
            raise ValueError("Categorical land-cover variables cannot use continuous interpolation")
        return self


class WildfireFeatureDefinition(Contract):
    """Versioned scientific feature metadata extending `science.research.FeatureDefinition`."""

    feature_id: Text
    version: Text
    group: FeatureGroup
    scientific_description: Text
    source_dataset: Text
    source_variable: Text
    physical_unit: Text
    input_cadence: Text
    spatial_resolution: Text
    temporal_aggregation: Text
    spatial_aggregation: AggregationMethod
    required_history_hours: Annotated[StrictInt, Field(ge=0)]
    publication_semantics: Text
    validity_min: ScientificNumber | None = None
    validity_max: ScientificNumber | None = None
    missingness_policy: Text
    quality_requirements: Text
    leakage_class: LeakageClass
    provenance_note: Text

    @model_validator(mode="after")
    def ordered_bounds(self) -> Self:
        if (
            self.validity_min is not None
            and self.validity_max is not None
            and self.validity_min > self.validity_max
        ):
            raise ValueError("validity_min cannot exceed validity_max")
        if "centered" in self.temporal_aggregation.lower():
            raise ValueError("Centered rolling windows are prohibited due to future leakage")
        return self

    def to_science_feature_definition(self, source_dataset_id: UUID) -> FeatureDefinition:
        """Convert to the canonical shared `afet360_api.science.research.FeatureDefinition`."""
        return FeatureDefinition(
            name=self.feature_id,
            version=self.version,
            source_dataset_id=source_dataset_id,
            unit=self.physical_unit,
            transformation=f"{self.temporal_aggregation} | {self.spatial_aggregation.value}",
            availability_policy=self.publication_semantics,
            missing_policy=self.missingness_policy,
        )


class FeatureObservation(Contract):
    """Single cell-level aligned feature observation with full temporal & availability lineage."""

    feature_id: Text
    cell_id: UUID
    value: ScientificNumber | None = None
    missing_reason: MissingReason | None = None
    source_dataset: Text
    source_revision_id: UUID
    data_origin: DataOrigin
    valid_start: UtcTime
    valid_end: UtcTime
    observed_at: UtcTime | None = None
    published_at: UtcTime | None = None
    retrieved_at: UtcTime | None = None
    forecast_run_time: UtcTime | None = None
    availability_evidence: Literal[
        "VERIFIED_PUBLICATION_PROOF",
        "S3_LAST_MODIFIED_ONLY",
        "REANALYSIS_RETROSPECTIVE",
        "STATIC_PRODUCT_PUBLICATION",
        "UNVERIFIED",
    ]
    temporal_window_mode: Literal["BACKWARD_ONLY", "POINT_IN_TIME", "CENTERED", "STATIC"] = (
        "BACKWARD_ONLY"
    )
    quality_fraction: Fraction | None = None
    spatial_alignment: SpatialAlignmentRecord | None = None

    @model_validator(mode="after")
    def value_or_reason(self) -> Self:
        if self.valid_end < self.valid_start:
            raise ValueError("valid_end cannot precede valid_start")
        if self.value is None and self.missing_reason is None:
            raise ValueError("Missing feature value must declare an explicit missing_reason")
        return self


class FeatureVector(Contract):
    """Aligned feature row for a single `(cell_id, issue_time, horizon)` candidate sample."""

    sample_id: UUID
    cell_id: UUID
    forecast_issue_time: UtcTime
    horizon: ForecastHorizon
    values: dict[str, ScientificNumber | None]
    missingness_mask: dict[str, bool]
    missing_reasons: dict[str, MissingReason | None]
    observations: tuple[FeatureObservation, ...] = ()


class TargetClusterRecord(Contract):
    """Scientific target hotspot cluster reusing `science.observations.EventCluster` semantics."""

    cluster_id: UUID
    protocol_version: Text
    target_event_type: Literal["VIIRS_THERMAL_HOTSPOT_CLUSTER"] = "VIIRS_THERMAL_HOTSPOT_CLUSTER"
    spatial_cluster_id: Text
    first_observed_at: UtcTime
    last_observed_at: UtcTime
    cell_ids: Annotated[tuple[UUID, ...], Field(min_length=1)]
    observation_ids: Annotated[tuple[UUID, ...], Field(min_length=1)]
    source_revision_ids: Annotated[tuple[UUID, ...], Field(min_length=1)]
    provenance_note: Text
    independent_fire_event_claim: Literal[False] = False

    @model_validator(mode="after")
    def ordered_cluster_times(self) -> Self:
        if self.last_observed_at < self.first_observed_at:
            raise ValueError("last_observed_at cannot precede first_observed_at")
        if len(set(self.observation_ids)) != len(self.observation_ids):
            raise ValueError("Duplicate observation_ids in target cluster")
        return self

    def to_event_cluster(self) -> EventCluster:
        return EventCluster(
            id=self.cluster_id,
            protocol_version=self.protocol_version,
            first_observed_at=self.first_observed_at,
            observation_ids=self.observation_ids,
        )


class LabelEligibilityDecision(Contract):
    """Fail-closed outcome labeling decision for a single candidate sample."""

    sample_id: UUID
    outcome_start: UtcTime
    outcome_end: UtcTime
    coverage_status: CoverageStatus
    label: ObservationLabel
    negative_label_generation_blocked: bool
    temporal_completeness_verified: bool
    pass_count: Annotated[StrictInt, Field(ge=0)]
    valid_pixel_count: Annotated[StrictInt, Field(ge=0)]
    min_pixel_threshold: Annotated[StrictInt, Field(gt=0)]
    fire_mask_valid: bool
    cloud_fraction: Fraction | None = None
    spatial_coverage_fraction: Fraction | None = None
    acquisition_complete: bool
    target_cluster_ids: tuple[UUID, ...] = ()
    reasons: tuple[Text, ...] = ()
    observed_no_target_is_not_certain_zero_fire: Literal[True] = True

    @model_validator(mode="after")
    def fail_closed_negative_guard(self) -> Self:
        if self.label == ObservationLabel.OBSERVED_NEGATIVE:
            if self.negative_label_generation_blocked:
                raise ValueError("OBSERVED_NEGATIVE forbidden when negative_label_generation_blocked=True")
            if self.coverage_status != CoverageStatus.SUFFICIENT:
                raise ValueError("OBSERVED_NEGATIVE requires CoverageStatus.SUFFICIENT")
            if not (
                self.temporal_completeness_verified
                and self.pass_count > 0
                and self.valid_pixel_count >= self.min_pixel_threshold
                and self.fire_mask_valid
                and self.acquisition_complete
                and len(self.target_cluster_ids) == 0
            ):
                raise ValueError("OBSERVED_NEGATIVE failed one or more mandatory coverage checks")
        if self.label == ObservationLabel.POSITIVE and len(self.target_cluster_ids) == 0:
            raise ValueError("POSITIVE label requires at least one target cluster ID")
        return self


class TrainingSampleCandidate(Contract):
    """Canonical forecast-research sample record `(cell, issue_time, horizon)`."""

    sample_id: UUID
    grid_id: Text
    cell_id: UUID
    grid_resolution_m: Literal[10000, 5000]
    parent_10km_cell_id: UUID
    aoi_version: Text
    forecast_issue_time: UtcTime
    horizon: ForecastHorizon
    feature_history_start: UtcTime
    feature_history_end: UtcTime
    outcome_start: UtcTime
    outcome_end: UtcTime
    source_revision_ids: tuple[UUID, ...]
    experiment_class: ExperimentClass
    data_origin: DataOrigin
    feature_eligible: bool
    label_decision: LabelEligibilityDecision
    exclusion_reasons: tuple[Text, ...] = ()
    dataset_version: Text

    @model_validator(mode="after")
    def verify_windows(self) -> Self:
        if self.feature_history_end > self.forecast_issue_time:
            raise ValueError("Feature history window cannot extend past forecast_issue_time")
        if self.outcome_start != self.forecast_issue_time:
            raise ValueError("Outcome window must start exactly at forecast_issue_time")
        if self.outcome_end != self.forecast_issue_time + timedelta(hours=int(self.horizon)):
            raise ValueError("Outcome window end must equal forecast_issue_time + horizon")
        return self


class LeakageFinding(Contract):
    """Structured fail-closed scientific leakage violation."""

    rule_id: Text
    severity: Literal["CRITICAL", "HIGH"]
    sample_id: UUID | None = None
    feature_id: Text | None = None
    message: Text
    evidence: dict[str, Any] = Field(default_factory=dict)


class SplitAssignment(Contract):
    sample_id: UUID
    cell_id: UUID
    split: Literal["TRAIN", "VALIDATION", "TEST", "PURGED_BUFFER"]
    reason: Text


class SplitManifest(Contract):
    split_id: Text
    strategy: Literal["CHRONOLOGICAL_BLOCK", "SPATIAL_BLOCK_HOLDOUT"]
    protocol_status: Literal[
        "CANDIDATE_NOT_FINALIZED_PENDING_USER_APPROVAL", "SYNTHETIC_TEST_SPLIT"
    ]
    purge_embargo_hours: Annotated[StrictInt, Field(ge=0)]
    buffer_blocks_excluded: Annotated[StrictInt, Field(ge=0)] = 0
    counts: dict[str, int]
    assignments: tuple[SplitAssignment, ...]
    cluster_leakage_checked: bool
    grid_hierarchy_checked: bool
    manifest_checksum: Digest


class ReadinessGateCheck(Contract):
    gate_id: Text
    status: Literal["PASS", "FAIL", "BLOCKED", "NOT_APPLICABLE_SYNTHETIC"]
    reason: Text


class DatasetReadinessReport(Contract):
    data_origin: DataOrigin
    experiment_class: ExperimentClass
    verdict: ReadinessVerdict
    real_dataset_generation_allowed: bool
    phase_4a_accepted: bool
    phase_4b_user_approved: bool
    gates: tuple[ReadinessGateCheck, ...]
    blockers: tuple[Text, ...]


class DatasetManifest(Contract):
    dataset_id: UUID
    dataset_version: Text
    data_origin: DataOrigin
    aoi_version: Text
    grid_resolution_m: Literal[10000, 5000]
    forecast_horizons: tuple[ForecastHorizon, ...]
    time_range_start: UtcTime
    time_range_end: UtcTime
    source_snapshot_hashes: dict[str, Digest]
    feature_registry_version: Text
    label_policy_version: Text
    experiment_class: ExperimentClass
    total_candidates: Annotated[StrictInt, Field(ge=0)]
    eligible_sample_count: Annotated[StrictInt, Field(ge=0)]
    label_counts: dict[str, int]
    missingness_statistics: dict[str, float]
    exclusion_statistics: dict[str, int]
    split_id: Text
    scientific_readiness: ReadinessVerdict
    input_checksum: Digest
    output_checksum: Digest
    real_negative_labels_generated: Literal[0] = 0
    real_research_predictions_generated: Literal[0] = 0


class DatasetBuildResult(Contract):
    manifest: DatasetManifest
    candidates: tuple[TrainingSampleCandidate, ...]
    feature_vectors: tuple[FeatureVector, ...]
    split_manifest: SplitManifest
    leakage_findings: tuple[LeakageFinding, ...]
    readiness: DatasetReadinessReport
