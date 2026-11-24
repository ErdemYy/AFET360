from datetime import timedelta
from enum import StrEnum
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import Field, model_validator

from .common import (
    Contract,
    DataQualityAssessment,
    Digest,
    EvidenceClassification,
    Reference,
    ScientificNumber,
    Text,
    TimeWindow,
    UtcTime,
)
from .forecasts import ForecastHorizon
from .observations import ObservationLabel


class CalibrationStatus(StrEnum):
    UNCALIBRATED = "UNCALIBRATED"
    CALIBRATED = "CALIBRATED"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    UNKNOWN = "UNKNOWN"


class PredictionStatus(StrEnum):
    PRODUCED = "PRODUCED"
    ABSTAINED = "ABSTAINED"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"
    NOT_AVAILABLE = "NOT_AVAILABLE"
    FAILED = "FAILED"


class ScoreKind(StrEnum):
    EVENT_PROBABILITY = "EVENT_PROBABILITY"
    RISK_INDEX = "RISK_INDEX"


class EvaluationMode(StrEnum):
    FORECAST_TIME = "FORECAST_TIME"
    RETROSPECTIVE = "RETROSPECTIVE"
    SYNTHETIC = "SYNTHETIC"


class Uncertainty(Contract):
    method: Text
    lower: ScientificNumber | None = None
    upper: ScientificNumber | None = None
    confidence_level: Annotated[ScientificNumber, Field(gt=0, lt=1)] | None = None
    ensemble_disagreement: Annotated[ScientificNumber, Field(ge=0)] | None = None
    distribution_shift: Literal["UNKNOWN", "IN_DISTRIBUTION", "OUT_OF_DISTRIBUTION"] = "UNKNOWN"
    calibration_ref: Reference | None = None

    @model_validator(mode="after")
    def validate_interval(self) -> Self:
        if (self.lower is None) != (self.upper is None):
            raise ValueError("Interval bounds must be provided together")
        if self.lower is not None and self.upper is not None and self.lower > self.upper:
            raise ValueError("Uncertainty bounds are reversed")
        if self.confidence_level is not None and self.lower is None:
            raise ValueError("A confidence level requires an interval")
        return self


class DatasetVersion(TimeWindow):
    id: UUID
    dataset_key: Text
    version: Text
    target: Text
    grid_id: UUID
    feature_registry_version: Text
    labeling_protocol_version: Text
    split_manifest_ref: Reference
    source_revision_ids: Annotated[tuple[UUID, ...], Field(min_length=1, max_length=512)]
    checksum: Digest
    created_at: UtcTime

    @model_validator(mode="after")
    def unique_sources(self) -> Self:
        if len(set(self.source_revision_ids)) != len(self.source_revision_ids):
            raise ValueError("Dataset lineage must be unique")
        return self


class FeatureDefinition(Contract):
    name: Text
    version: Text
    source_dataset_id: UUID
    unit: Text
    transformation: Text
    availability_policy: Text
    missing_policy: Text


class ModelArtifact(Contract):
    checksum: Digest
    format: Literal["ONNX", "XGBOOST_JSON", "XGBOOST_UBJ", "OTHER"]
    reference: Reference


class ModelVersion(Contract):
    id: UUID
    model_key: Text
    version: Text
    dataset_version_id: UUID
    algorithm: Text
    artifact: ModelArtifact | None = None
    training_config_hash: Digest
    feature_schema_version: Text
    target: Text
    training_environment: Text | None = None
    trained_at: UtcTime | None = None
    evaluation_status: Literal["NOT_EVALUATED", "EVALUATED", "REJECTED"]
    calibration_status: CalibrationStatus
    compatibility: dict[str, Text] = Field(default_factory=dict)

    @model_validator(mode="after")
    def artifact_has_training(self) -> Self:
        if self.artifact is not None and (
            self.trained_at is None or self.training_environment is None
        ):
            raise ValueError("Artifact metadata requires training provenance")
        if self.evaluation_status == "EVALUATED" and self.artifact is None:
            raise ValueError("An evaluated model must identify its artifact")
        return self


class EvaluationRecord(Contract):
    id: UUID
    model_version_id: UUID
    evaluation_mode: EvaluationMode
    split_manifest_ref: Reference
    evaluated_at: UtcTime
    metrics: dict[str, ScientificNumber]


class PredictionRun(Contract):
    id: UUID
    model_version_id: UUID
    experiment_id: Text
    mode: EvaluationMode
    prediction_issued_at: UtcTime
    inferred_at: UtcTime | None = None


class ResearchPrediction(TimeWindow):
    id: UUID
    prediction_run_id: UUID
    spatial_cell_id: UUID
    prediction_issued_at: UtcTime
    horizon: ForecastHorizon
    target: Text
    score_kind: ScoreKind
    predicted_value: ScientificNumber | None = None
    uncertainty: Uncertainty | None = None
    calibration_status: CalibrationStatus
    status: PredictionStatus
    quality: DataQualityAssessment
    reason: Text | None = None
    input_revision_ids: Annotated[tuple[UUID, ...], Field(max_length=512)]
    evidence: Literal[EvidenceClassification.RESEARCH_PREDICTION] = EvidenceClassification.RESEARCH_PREDICTION

    @model_validator(mode="after")
    def semantics(self) -> Self:
        if self.valid_from != self.prediction_issued_at or (
            self.valid_to != self.valid_from + timedelta(hours=self.horizon)
        ):
            raise ValueError("Prediction window must start at issue and match its horizon")
        if len(set(self.input_revision_ids)) != len(self.input_revision_ids):
            raise ValueError("Prediction input IDs must be distinct")
        if self.status != PredictionStatus.PRODUCED:
            if self.predicted_value is not None or self.uncertainty is not None or not self.reason:
                raise ValueError("An unproduced prediction has a reason and no numeric output")
            return self
        if self.predicted_value is None or not self.input_revision_ids or self.reason is not None:
            raise ValueError("Produced predictions require a value and lineage")
        maximum = 1 if self.score_kind == ScoreKind.EVENT_PROBABILITY else 100
        if not 0 <= self.predicted_value <= maximum:
            raise ValueError("Prediction value is outside the selected score scale")
        if self.score_kind == ScoreKind.EVENT_PROBABILITY and (
            self.calibration_status != CalibrationStatus.CALIBRATED
            or self.uncertainty is None
            or self.uncertainty.calibration_ref is None
        ):
            raise ValueError("Event probability requires calibration evidence")
        if self.uncertainty is not None and self.uncertainty.lower is not None and (
            self.uncertainty.upper is None
            or not 0 <= self.uncertainty.lower <= self.uncertainty.upper <= maximum
        ):
            raise ValueError("Uncertainty exceeds the selected score scale")
        return self


class PredictionOutcome(Contract):
    id: UUID
    prediction_id: UUID
    coverage_id: UUID
    observation_id: UUID | None = None
    label: ObservationLabel
    evaluated_at: UtcTime

    @model_validator(mode="after")
    def positive_has_observation(self) -> Self:
        if (self.label == ObservationLabel.POSITIVE) != (self.observation_id is not None):
            raise ValueError("A positive outcome requires an observation reference")
        return self


class PredictionCorrection(Contract):
    id: UUID
    prediction_id: UUID
    replacement_id: UUID | None = None
    reason: Text
    created_at: UtcTime

    @model_validator(mode="after")
    def no_self_replacement(self) -> Self:
        if self.replacement_id == self.prediction_id:
            raise ValueError("A prediction cannot replace itself")
        return self
