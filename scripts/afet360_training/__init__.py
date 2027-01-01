"""AFET360 MODEL-02R Centralized Multi-Hazard Executable Training Framework."""

from .avalanche_physical import (
    audit_av6r_v2_runout_scenarios,
    audit_avalanche_archives,
    run_av_p1_real_study,
    run_av_p1_synthetic_pra_benchmark,
)
from .drought_national import (
    audit_drought_v2_v3_archives,
    build_national_drought_regional_dataset,
    fit_train_only_standardized_index,
    run_dr_p2_national_training,
)
from .flood_hydrology import (
    audit_flood_archives,
    compute_basin_morphometric_index,
    run_fl_audit_and_hydrological_research,
)
from .meteorology_study import (
    audit_era5_105_archive,
    run_met_readiness_and_station_pilot_study,
)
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
from .earthquake_study import (
    estimate_b_value_mle,
    estimate_mc_methods,
    evaluate_aftershock_sequence,
    fit_modified_omori_utsu,
    fit_temporal_etas,
    run_eq_p1_catalog_analysis,
    run_eq_p1_p2_real_study,
)
from .engine import (
    HazardTrainingRunner,
    KaggleTimeGuard,
    measure_peak_rss_mib,
    set_deterministic_seed,
)
from .hazard_entrypoints import (
    run_av_p1_pra_sensitivity,
    run_eq_p1_p2_study,
    run_ls_p1_pu_training,
    run_ts_p1_p2_simulation,
)
from .landslide_pu import (
    build_ls_spatial_block_folds,
    evaluate_pu_fold,
    run_ls_p1_rize_study,
)
from .tsunami_physical import (
    audit_tsunami_archives,
    run_lswe_convergence_and_reflection_benchmarks,
    run_ts_p1_p2_real_study,
    run_ts_p1_source_study,
)
from .registry import PRODUCT_REGISTRY, evaluate_product_readiness
from .serialization import (
    ModelParityError,
    ReloadedModel,
    SerializedModelRecord,
    load_verified_model,
    save_and_verify_model_roundtrip,
)
from .wf_r3_adapter import (
    WF_R3_JSON_FEATURE_ALLOWLIST,
    WF_R3_REQUIRED_COLUMNS,
    WFR3AdaptedDataset,
    adapt_wf_r3_records,
    extract_expected_hashes_from_commit_journal,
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
    "WF_R3_JSON_FEATURE_ALLOWLIST",
    "WF_R3_REQUIRED_COLUMNS",
    "WFR3AdaptedDataset",
    "adapt_wf_r3_records",
    "audit_av6r_v2_runout_scenarios",
    "audit_avalanche_archives",
    "audit_drought_v2_v3_archives",
    "audit_era5_105_archive",
    "audit_flood_archives",
    "audit_tsunami_archives",
    "build_drought_compact_package",
    "build_ls_spatial_block_folds",
    "build_national_drought_regional_dataset",
    "compute_basin_morphometric_index",
    "estimate_b_value_mle",
    "estimate_mc_methods",
    "evaluate_aftershock_sequence",
    "evaluate_product_readiness",
    "evaluate_pu_fold",
    "extract_expected_hashes_from_commit_journal",
    "fit_modified_omori_utsu",
    "fit_temporal_etas",
    "fit_train_only_standardized_index",
    "load_drive_credentials",
    "load_verified_model",
    "measure_peak_rss_mib",
    "run_av_p1_pra_sensitivity",
    "run_av_p1_real_study",
    "run_av_p1_synthetic_pra_benchmark",
    "run_dr_p2_national_training",
    "run_fl_audit_and_hydrological_research",
    "run_met_readiness_and_station_pilot_study",
    "run_drp1_training",
    "run_eq_p1_catalog_analysis",
    "run_eq_p1_p2_real_study",
    "run_eq_p1_p2_study",
    "run_ls_p1_pu_training",
    "run_ls_p1_rize_study",
    "run_lswe_convergence_and_reflection_benchmarks",
    "run_ts_p1_p2_real_study",
    "run_ts_p1_p2_simulation",
    "run_ts_p1_source_study",
    "run_wfp1_training",
    "save_and_verify_model_roundtrip",
    "set_deterministic_seed",
    "verify_wf_dataset_evidence",
]
