"""Immutable training, model registry, artifact, and synthetic inference contracts (WF-4C-PREP).

Integrates directly with canonical `afet360_api.science.research` (`ModelVersion`, `ModelArtifact`)
without creating a duplicate incompatible model registry.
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
from afet360_api.science.research import CalibrationStatus, ModelArtifact, ModelVersion

from .contracts import ExperimentClass, ReadinessVerdict


class ModelFamily(StrEnum):
    CLIMATOLOGY_BASELINE = "CLIMATOLOGY_BASELINE"
    LOGISTIC_REGRESSION = "LOGISTIC_REGRESSION"
    RANDOM_FOREST = "RANDOM_FOREST"
    XGBOOST_CPU = "XGBOOST_CPU"
    LIGHTGBM_CPU = "LIGHTGBM_CPU"


class ClassImbalanceStrategy(StrEnum):
    NONE = "NONE"
    BALANCED = "BALANCED"
    BOUNDED_POS_WEIGHT = "BOUNDED_POS_WEIGHT"


class RunStatus(StrEnum):
    SYNTHETIC_SMOKE_TEST = "SYNTHETIC_SMOKE_TEST"
    FAILED = "FAILED"
    INSUFFICIENT_SAMPLE = "INSUFFICIENT_SAMPLE"
    NOT_ELIGIBLE = "NOT_ELIGIBLE"
    BLOCKED_DEPENDENCY = "BLOCKED_DEPENDENCY"
    BLOCKED_REAL_DATA = "BLOCKED_REAL_DATA"


class ModelTrainingConfig(Contract):
    """Immutable training configuration with deterministic hash covering library version."""

    model_family: ModelFamily
    model_version: Text
    algorithm_version: Text
    library_version: Text
    hyperparameters: dict[str, Any] = Field(default_factory=dict)
    dataset_id: UUID
    dataset_version: Text
    dataset_checksum: Digest
    feature_registry_version: Text
    feature_allowlist: Annotated[tuple[Text, ...], Field(min_length=1)]
    feature_order: Annotated[tuple[Text, ...], Field(min_length=1)]
    horizon: ForecastHorizon
    experiment_class: ExperimentClass
    split_id: Text
    split_checksum: Digest
    data_origin: DataOrigin
    random_seed: StrictInt = 42
    cpu_threads: Annotated[StrictInt, Field(ge=1, le=2)] = 2
    wall_clock_budget_seconds: Annotated[ScientificNumber, Field(gt=0, le=120.0)] = 120.0
    ram_budget_mib: Annotated[ScientificNumber, Field(gt=0, le=2048.0)] = 2048.0
    imbalance_strategy: ClassImbalanceStrategy = ClassImbalanceStrategy.BALANCED
    max_pos_weight: Annotated[ScientificNumber, Field(ge=1.0, le=50.0)] = 20.0
    include_missing_indicators: bool = True

    @model_validator(mode="after")
    def verify_feature_order_matches_allowlist(self) -> Self:
        if set(self.feature_order) != set(self.feature_allowlist):
            raise ValueError("feature_order must contain the exact same features as feature_allowlist")
        if len(set(self.feature_order)) != len(self.feature_order):
            raise ValueError("feature_order must not contain duplicates")
        return self

    def config_hash(self) -> str:
        payload = self.model_dump(mode="json")
        raw = json.dumps(payload, sort_keys=True).encode("utf-8")
        return sha256(raw).hexdigest()


class ClassImbalanceStats(Contract):
    """Explicit class distribution and weighting disclosure for a training split."""

    horizon: ForecastHorizon
    split_name: Literal["TRAIN", "VALIDATION", "TEST"]
    positive_count: Annotated[StrictInt, Field(ge=0)]
    observed_negative_count: Annotated[StrictInt, Field(ge=0)]
    unknown_or_excluded_count: Annotated[StrictInt, Field(ge=0)]
    eligible_count: Annotated[StrictInt, Field(ge=0)]
    class_prevalence: Fraction | None = None
    applied_positive_weight: ScientificNumber = 1.0
    calibrated_probability_warning: Text = (
        "Class-weighted scores are NOT calibrated probabilities; calibration is deferred to WF-4D-PREP."
    )


class ModelArtifactMetadata(Contract):
    """Verified local artifact metadata aligned with `science.research.ModelArtifact`."""

    sha256: Digest
    model_family: ModelFamily
    algorithm_version: Text
    library_version: Text
    training_config_hash: Digest
    dataset_id: UUID
    dataset_checksum: Digest
    feature_order: tuple[Text, ...]
    data_origin: DataOrigin
    artifact_format: Literal[
        "JSON_NATIVE",
        "XGBOOST_JSON",
        "LIGHTGBM_TXT",
        "SKLEARN_VERIFIED_LOCAL",
    ]
    artifact_path: Text
    size_bytes: Annotated[StrictInt, Field(ge=1)]
    security_boundary_note: Text

    def to_science_model_artifact(self) -> ModelArtifact:
        fmt: Literal["ONNX", "XGBOOST_JSON", "XGBOOST_UBJ", "OTHER"] = (
            "XGBOOST_JSON" if self.artifact_format == "XGBOOST_JSON" else "OTHER"
        )
        return ModelArtifact(
            checksum=self.sha256,
            format=fmt,
            reference=self.artifact_path,
        )


class ExperimentRunRecord(Contract):
    """Tracked training run record reusing `science.research.ModelVersion` semantics."""

    experiment_id: Text
    model_run_id: UUID
    dataset_id: UUID
    config: ModelTrainingConfig
    config_hash: Digest
    input_checksum: Digest
    output_checksum: Digest | None = None
    started_at: UtcTime
    finished_at: UtcTime
    fit_duration_seconds: Annotated[ScientificNumber, Field(ge=0)]
    train_sample_count: Annotated[StrictInt, Field(ge=0)]
    validation_sample_count: Annotated[StrictInt, Field(ge=0)]
    test_sample_count: Annotated[StrictInt, Field(ge=0)]
    purged_sample_count: Annotated[StrictInt, Field(ge=0)]
    train_imbalance: ClassImbalanceStats
    validation_imbalance: ClassImbalanceStats
    scientific_readiness: ReadinessVerdict
    run_status: RunStatus
    training_succeeded: bool
    scientific_validation_succeeded: Literal[False] = False
    convergence_status: Literal[
        "CONVERGED",
        "MAX_ITER_REACHED",
        "NOT_APPLICABLE",
        "FAILED",
        "BLOCKED",
    ]
    artifact: ModelArtifactMetadata | None = None
    peak_process_rss_mib: Annotated[ScientificNumber, Field(ge=0)] | None = None
    peak_traced_mib: Annotated[ScientificNumber, Field(ge=0)] | None = None
    cpu_threads: Annotated[StrictInt, Field(ge=1, le=2)]
    failure_reason: Text | None = None

    def to_science_model_version(self) -> ModelVersion:
        return ModelVersion(
            id=self.model_run_id,
            model_key=f"wildfire-{self.config.model_family.value.lower()}-h{int(self.config.horizon)}",
            version=self.config.model_version,
            dataset_version_id=self.dataset_id,
            algorithm=f"{self.config.model_family.value}:{self.config.algorithm_version}",
            artifact=self.artifact.to_science_model_artifact() if self.artifact else None,
            training_config_hash=self.config_hash,
            feature_schema_version=self.config.feature_registry_version,
            target=f"viirs_thermal_hotspot_cluster_{int(self.config.horizon)}h",
            training_environment=f"cpu_threads={self.cpu_threads};lib={self.config.library_version};origin={self.config.data_origin.value}",
            trained_at=self.finished_at if self.artifact else None,
            evaluation_status="NOT_EVALUATED",
            calibration_status=CalibrationStatus.UNCALIBRATED,
            compatibility={
                "experiment_class": self.config.experiment_class.value,
                "horizon_hours": str(int(self.config.horizon)),
                "run_status": self.run_status.value,
            },
        )


class SyntheticInferenceRecord(Contract):
    """Synthetic held-out inference output; strictly barred from operational/real registries."""

    model_run_id: UUID
    sample_id: UUID
    horizon: ForecastHorizon
    raw_score: ScientificNumber
    uncalibrated_probability_like: Fraction
    feature_order: tuple[Text, ...]
    scientific_status: Literal["SYNTHETIC_UNVERIFIED_SMOKE_OUTPUT"] = (
        "SYNTHETIC_UNVERIFIED_SMOKE_OUTPUT"
    )
    data_origin: Literal[DataOrigin.SYNTHETIC] = DataOrigin.SYNTHETIC
    is_operational_fire_probability: Literal[False] = False
