"""Core contracts, enums, manifests, and Drive layout for AFET360 MODEL-02."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import StrEnum
from typing import Any


class ModelLifecycleStatus(StrEnum):
    """Explicit separation of model lifecycle and acceptance states."""

    NOT_READY = "NOT_READY"
    READY_FOR_TRAINING = "READY_FOR_TRAINING"
    TRAINED_RESEARCH = "TRAINED_RESEARCH"
    VALIDATION_FAILED = "VALIDATION_FAILED"
    VALIDATED_WITH_LIMITATIONS = "VALIDATED_WITH_LIMITATIONS"
    NOT_CALIBRATED = "NOT_CALIBRATED"
    CALIBRATION_PENDING = "CALIBRATION_PENDING"
    OPERATIONAL_BLOCKED = "OPERATIONAL_BLOCKED"


class ModelCategory(StrEnum):
    """Strict scientific model taxonomy — never conflate physical/statistical with ML."""

    STATISTICAL_BASELINE = "STATISTICAL_BASELINE"
    MACHINE_LEARNING = "MACHINE_LEARNING"
    PHYSICAL_MODEL = "PHYSICAL_MODEL"
    PHYSICAL_RULE_BASED = "PHYSICAL_RULE_BASED"
    FORECAST_POSTPROCESSING = "FORECAST_POSTPROCESSING"
    FORECAST_AND_EVENT_DETECTION = "FORECAST_AND_EVENT_DETECTION"
    SCIENTIFICALLY_UNSUPPORTED = "SCIENTIFICALLY_UNSUPPORTED"


class ExecutionMode(StrEnum):
    """Notebook execution safety mode; defaults to PRECHECK_ONLY."""

    PRECHECK_ONLY = "PRECHECK_ONLY"
    TRAINING_APPROVED = "TRAINING_APPROVED"


@dataclass(frozen=True)
class ScientificBoundaryGuard:
    """Immutable scientific and operational safety flags."""

    forecast_active: bool = False
    official_warning: bool = False
    model_not_trained: bool = True
    not_calibrated: bool = True
    test_set_isolated: bool = True
    lightgbm_blocked: bool = True
    raw_viirs_redownload_bytes: int = 0
    new_bulk_acquisition_bytes: int = 0

    def assert_safe(self) -> None:
        """Fail closed if any invariant is violated."""
        if self.forecast_active:
            raise ValueError("forecast_active must remain False in MODEL-02.")
        if self.official_warning:
            raise ValueError("official_warning must remain False in MODEL-02.")
        if not self.test_set_isolated:
            raise ValueError("Test set must remain strictly isolated from tuning/calibration.")
        if not self.lightgbm_blocked:
            raise ValueError("LightGBM security block must remain active.")
        if self.raw_viirs_redownload_bytes != 0:
            raise ValueError("Raw VIIRS redownload is strictly forbidden (must be 0 B).")


@dataclass(frozen=True)
class InputFileSpec:
    """Immutable specification of an input dataset file."""

    logical_name: str
    relative_path: str
    expected_sha256: str | None
    expected_size_bytes: int | None
    required_columns: tuple[str, ...] = ()
    crs: str | None = None
    units: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class ImmutableInputManifest:
    """Immutable input manifest bound to a training run."""

    manifest_id: str
    product_id: str
    hazard: str
    created_at_utc: str
    files: tuple[InputFileSpec, ...]
    data_cutoff_utc: str | None = None
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ResourceUsageReport:
    """Measured compute and memory footprint of a run."""

    wall_time_seconds: float
    peak_rss_mib: float
    cpu_count: int
    gpu_used: bool
    gpu_name: str | None = None
    disk_free_gib: float | None = None


@dataclass(frozen=True)
class ModelArtifactManifest:
    """Manifest describing a safely serialized research model artifact."""

    run_id: str
    product_id: str
    hazard: str
    model_category: ModelCategory
    algorithm_name: str
    lifecycle_status: ModelLifecycleStatus
    artifact_format: str
    artifact_path: str
    artifact_sha256: str
    input_manifest_id: str
    random_seed: int
    created_at_utc: str
    metrics_summary: dict[str, float]
    baseline_beat_passed: bool
    forecast_active: bool = False
    official_warning: bool = False
    calibration_status: ModelLifecycleStatus = ModelLifecycleStatus.NOT_CALIBRATED

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["model_category"] = self.model_category.value
        payload["lifecycle_status"] = self.lifecycle_status.value
        payload["calibration_status"] = self.calibration_status.value
        return payload


@dataclass(frozen=True)
class ModelCard:
    """Structured scientific model card generated for every experiment."""

    run_id: str
    product_id: str
    hazard: str
    model_category: ModelCategory
    geographic_scope: str
    temporal_scope: str
    forecast_horizon: str
    validation_protocol: str
    lifecycle_status: ModelLifecycleStatus
    limitations: tuple[str, ...]
    metrics: dict[str, float]
    baseline_comparison: dict[str, Any]
    scientific_disclaimer: str = (
        "Research artifact only (MODEL-02). Not calibrated for operational forecasting "
        "(forecast_active=false, official_warning=false)."
    )

    def to_markdown(self) -> str:
        lines = [
            f"# Model Card — {self.product_id} ({self.run_id})",
            "",
            f"- **Hazard:** `{self.hazard}`",
            f"- **Model Category:** `{self.model_category.value}`",
            f"- **Lifecycle Status:** `{self.lifecycle_status.value}`",
            f"- **Geographic Scope:** {self.geographic_scope}",
            f"- **Temporal Scope:** {self.temporal_scope}",
            f"- **Forecast Horizon:** {self.forecast_horizon}",
            f"- **Validation Protocol:** {self.validation_protocol}",
            "",
            "## Scientific Disclaimer",
            self.scientific_disclaimer,
            "",
            "## Known Limitations",
        ]
        for item in self.limitations:
            lines.append(f"- {item}")
        lines.append("")
        lines.append("## Metrics")
        for key, value in sorted(self.metrics.items()):
            lines.append(f"- `{key}`: `{value:.6f}`")
        return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class GoogleDriveLayout:
    """Central Google Drive archive layout under AFET360_Cloud_Outputs."""

    root: str = "AFET360_Cloud_Outputs"
    training_root: str = "AFET360_Cloud_Outputs/model_training/v1"
    readonly_roots: tuple[str, ...] = (
        "AFET360_Cloud_Outputs/production",
        "AFET360_Cloud_Outputs/ml_dataset/v1",
    )
    subfolders: tuple[str, ...] = (
        "source_bundle",
        "shared_data",
        "manifests",
        "experiments",
        "checkpoints",
        "models",
        "evaluation",
        "reports",
    )

    def hazard_path(self, subfolder: str, hazard: str, run_id: str | None = None) -> str:
        if subfolder not in self.subfolders:
            raise ValueError(f"Unknown Drive subfolder: {subfolder}")
        base = f"{self.training_root}/{subfolder}/{hazard}"
        return f"{base}/{run_id}" if run_id else base

    def assert_writable(self, target_path: str) -> None:
        normalized = target_path.replace("\\", "/").strip("/")
        for ro in self.readonly_roots:
            if normalized == ro or normalized.startswith(f"{ro}/"):
                raise PermissionError(
                    f"Write blocked: '{target_path}' is inside read-only archive '{ro}'."
                )


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat()
