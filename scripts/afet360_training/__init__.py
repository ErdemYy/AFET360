"""AFET360 MODEL-02R Centralized Multi-Hazard Executable Training Framework."""

from .contracts import (
    ExecutionMode,
    GoogleDriveLayout,
    ImmutableInputManifest,
    InputFileSpec,
    ModelArtifactManifest,
    ModelCard,
    ModelCategory,
    ModelLifecycleStatus,
    ResourceUsageReport,
    ScientificBoundaryGuard,
)
from .drive_client import (
    DriveCheckpointOwnershipError,
    DriveCredentials,
    DriveDuplicateConflictError,
    DriveIntegrityError,
    DriveReadOnlyViolationError,
    Model02DriveClient,
    load_drive_credentials,
)
from .drought_trainer import build_drought_compact_package, run_drp1_training
from .engine import HazardTrainingRunner, KaggleTimeGuard, set_deterministic_seed
from .hazard_entrypoints import (
    run_av_p1_pra_sensitivity,
    run_eq_p1_p2_study,
    run_ls_p1_pu_training,
    run_ts_p1_p2_simulation,
)
from .registry import PRODUCT_REGISTRY, evaluate_product_readiness
from .serialization import (
    ModelParityError,
    ReloadedModel,
    SerializedModelRecord,
    load_verified_model,
    save_and_verify_model_roundtrip,
)
from .wildfire_trainer import (
    EXPECTED_WF_R3_CONTRACT,
    WFDatasetVerificationEvidence,
    run_wfp1_training,
    verify_wf_dataset_evidence,
)

__all__ = [
    "DriveCheckpointOwnershipError",
    "DriveCredentials",
    "DriveDuplicateConflictError",
    "DriveIntegrityError",
    "DriveReadOnlyViolationError",
    "EXPECTED_WF_R3_CONTRACT",
    "ExecutionMode",
    "GoogleDriveLayout",
    "HazardTrainingRunner",
    "ImmutableInputManifest",
    "InputFileSpec",
    "KaggleTimeGuard",
    "Model02DriveClient",
    "ModelArtifactManifest",
    "ModelCard",
    "ModelCategory",
    "ModelLifecycleStatus",
    "ModelParityError",
    "PRODUCT_REGISTRY",
    "ReloadedModel",
    "ResourceUsageReport",
    "ScientificBoundaryGuard",
    "SerializedModelRecord",
    "WFDatasetVerificationEvidence",
    "build_drought_compact_package",
    "evaluate_product_readiness",
    "load_drive_credentials",
    "load_verified_model",
    "run_av_p1_pra_sensitivity",
    "run_drp1_training",
    "run_eq_p1_p2_study",
    "run_ls_p1_pu_training",
    "run_ts_p1_p2_simulation",
    "run_wfp1_training",
    "save_and_verify_model_roundtrip",
    "set_deterministic_seed",
    "verify_wf_dataset_evidence",
]
