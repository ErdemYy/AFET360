# ruff: noqa: F401
"""AFET360 MODEL-02R Centralized Multi-Hazard Executable Training Framework.

Uses PEP 562 module-level lazy attribute loading (`__getattr__`) so importing any single
submodule (e.g., `afet360_training.security` or `afet360_training.wildfire_p1r` on Kaggle)
NEVER eagerly imports unrelated hazard modules or backend-only dependencies (`afet360_api`).
Import errors for explicitly requested modules are NEVER silently suppressed.
"""

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .avalanche_physical import (
        audit_av6r_v2_runout_scenarios,
        audit_avalanche_archives,
        run_av_p1_real_study,
        run_av_p1_synthetic_pra_benchmark,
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
    from .drought_national import (
        audit_drought_v2_v3_archives,
        build_national_drought_regional_dataset,
        fit_train_only_standardized_index,
        run_dr_p2_national_training,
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
    from .flood_hydrology import (
        audit_flood_archives,
        compute_basin_morphometric_index,
        run_fl_audit_and_hydrological_research,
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
    from .meteorology_study import (
        audit_era5_105_archive,
        run_met_readiness_and_station_pilot_study,
    )
    from .registry import PRODUCT_REGISTRY, evaluate_product_readiness
    from .serialization import (
        ModelParityError,
        ReloadedModel,
        SerializedModelRecord,
        load_verified_model,
        save_and_verify_model_roundtrip,
    )
    from .tsunami_physical import (
        audit_tsunami_archives,
        run_lswe_convergence_and_reflection_benchmarks,
        run_ts_p1_p2_real_study,
        run_ts_p1_source_study,
    )
    from .wf_r3_adapter import (
        WF_R3_JSON_FEATURE_ALLOWLIST,
        WF_R3_REQUIRED_COLUMNS,
        WFR3AdaptedDataset,
        adapt_wf_r3_records,
        extract_expected_hashes_from_commit_journal,
    )
    from .wildfire_p1r import (
        WF_P1_HISTORICAL_REFERENCE,
        apply_isotonic_pav_calibrator,
        apply_platt_sigmoid_calibrator,
        apply_prior_odds_correction,
        compute_calibration_diagnostics,
        evaluate_wildfire_predictions,
        fit_isotonic_pav_calibrator,
        fit_platt_sigmoid_calibrator,
        make_event_grouped_folds,
        run_wf_p1r_calibration_study,
        select_validation_thresholds,
    )
    from .wildfire_trainer import (
        EXPECTED_WF_R3_CONTRACT,
        WFDatasetVerificationEvidence,
        run_wfp1_training,
        verify_wf_dataset_evidence,
    )

_LAZY_EXPORTS: dict[str, tuple[str, str]] = {
    # avalanche_physical
    "audit_av6r_v2_runout_scenarios": (
        ".avalanche_physical",
        "audit_av6r_v2_runout_scenarios",
    ),
    "audit_avalanche_archives": (".avalanche_physical", "audit_avalanche_archives"),
    "run_av_p1_real_study": (".avalanche_physical", "run_av_p1_real_study"),
    "run_av_p1_synthetic_pra_benchmark": (
        ".avalanche_physical",
        "run_av_p1_synthetic_pra_benchmark",
    ),
    # contracts
    "ExecutionMode": (".contracts", "ExecutionMode"),
    "GoogleDriveLayout": (".contracts", "GoogleDriveLayout"),
    "ImmutableInputManifest": (".contracts", "ImmutableInputManifest"),
    "InputFileSpec": (".contracts", "InputFileSpec"),
    "ModelArtifactManifest": (".contracts", "ModelArtifactManifest"),
    "ModelCard": (".contracts", "ModelCard"),
    "ModelCategory": (".contracts", "ModelCategory"),
    "ModelLifecycleStatus": (".contracts", "ModelLifecycleStatus"),
    "ResourceUsageReport": (".contracts", "ResourceUsageReport"),
    "ScientificBoundaryGuard": (".contracts", "ScientificBoundaryGuard"),
    # drive_client
    "DriveCheckpointOwnershipError": (".drive_client", "DriveCheckpointOwnershipError"),
    "DriveCredentials": (".drive_client", "DriveCredentials"),
    "DriveDuplicateConflictError": (".drive_client", "DriveDuplicateConflictError"),
    "DriveIntegrityError": (".drive_client", "DriveIntegrityError"),
    "DriveReadOnlyViolationError": (".drive_client", "DriveReadOnlyViolationError"),
    "Model02DriveClient": (".drive_client", "Model02DriveClient"),
    "load_drive_credentials": (".drive_client", "load_drive_credentials"),
    # drought_national
    "audit_drought_v2_v3_archives": (
        ".drought_national",
        "audit_drought_v2_v3_archives",
    ),
    "build_national_drought_regional_dataset": (
        ".drought_national",
        "build_national_drought_regional_dataset",
    ),
    "fit_train_only_standardized_index": (
        ".drought_national",
        "fit_train_only_standardized_index",
    ),
    "run_dr_p2_national_training": (".drought_national", "run_dr_p2_national_training"),
    # drought_trainer
    "build_drought_compact_package": (
        ".drought_trainer",
        "build_drought_compact_package",
    ),
    "run_drp1_training": (".drought_trainer", "run_drp1_training"),
    # earthquake_study
    "estimate_b_value_mle": (".earthquake_study", "estimate_b_value_mle"),
    "estimate_mc_methods": (".earthquake_study", "estimate_mc_methods"),
    "evaluate_aftershock_sequence": (
        ".earthquake_study",
        "evaluate_aftershock_sequence",
    ),
    "fit_modified_omori_utsu": (".earthquake_study", "fit_modified_omori_utsu"),
    "fit_temporal_etas": (".earthquake_study", "fit_temporal_etas"),
    "run_eq_p1_catalog_analysis": (".earthquake_study", "run_eq_p1_catalog_analysis"),
    "run_eq_p1_p2_real_study": (".earthquake_study", "run_eq_p1_p2_real_study"),
    # engine
    "HazardTrainingRunner": (".engine", "HazardTrainingRunner"),
    "KaggleTimeGuard": (".engine", "KaggleTimeGuard"),
    "measure_peak_rss_mib": (".engine", "measure_peak_rss_mib"),
    "set_deterministic_seed": (".engine", "set_deterministic_seed"),
    # flood_hydrology
    "audit_flood_archives": (".flood_hydrology", "audit_flood_archives"),
    "compute_basin_morphometric_index": (
        ".flood_hydrology",
        "compute_basin_morphometric_index",
    ),
    "run_fl_audit_and_hydrological_research": (
        ".flood_hydrology",
        "run_fl_audit_and_hydrological_research",
    ),
    # hazard_entrypoints
    "run_av_p1_pra_sensitivity": (".hazard_entrypoints", "run_av_p1_pra_sensitivity"),
    "run_eq_p1_p2_study": (".hazard_entrypoints", "run_eq_p1_p2_study"),
    "run_ls_p1_pu_training": (".hazard_entrypoints", "run_ls_p1_pu_training"),
    "run_ts_p1_p2_simulation": (".hazard_entrypoints", "run_ts_p1_p2_simulation"),
    # landslide_pu
    "build_ls_spatial_block_folds": (".landslide_pu", "build_ls_spatial_block_folds"),
    "evaluate_pu_fold": (".landslide_pu", "evaluate_pu_fold"),
    "run_ls_p1_rize_study": (".landslide_pu", "run_ls_p1_rize_study"),
    # meteorology_study
    "audit_era5_105_archive": (".meteorology_study", "audit_era5_105_archive"),
    "run_met_readiness_and_station_pilot_study": (
        ".meteorology_study",
        "run_met_readiness_and_station_pilot_study",
    ),
    # registry
    "PRODUCT_REGISTRY": (".registry", "PRODUCT_REGISTRY"),
    "evaluate_product_readiness": (".registry", "evaluate_product_readiness"),
    # serialization
    "ModelParityError": (".serialization", "ModelParityError"),
    "ReloadedModel": (".serialization", "ReloadedModel"),
    "SerializedModelRecord": (".serialization", "SerializedModelRecord"),
    "load_verified_model": (".serialization", "load_verified_model"),
    "save_and_verify_model_roundtrip": (
        ".serialization",
        "save_and_verify_model_roundtrip",
    ),
    # tsunami_physical (requires afet360_api backend; never loaded eagerly)
    "audit_tsunami_archives": (".tsunami_physical", "audit_tsunami_archives"),
    "run_lswe_convergence_and_reflection_benchmarks": (
        ".tsunami_physical",
        "run_lswe_convergence_and_reflection_benchmarks",
    ),
    "run_ts_p1_p2_real_study": (".tsunami_physical", "run_ts_p1_p2_real_study"),
    "run_ts_p1_source_study": (".tsunami_physical", "run_ts_p1_source_study"),
    # wf_r3_adapter
    "WF_R3_JSON_FEATURE_ALLOWLIST": (".wf_r3_adapter", "WF_R3_JSON_FEATURE_ALLOWLIST"),
    "WF_R3_REQUIRED_COLUMNS": (".wf_r3_adapter", "WF_R3_REQUIRED_COLUMNS"),
    "WFR3AdaptedDataset": (".wf_r3_adapter", "WFR3AdaptedDataset"),
    "adapt_wf_r3_records": (".wf_r3_adapter", "adapt_wf_r3_records"),
    "extract_expected_hashes_from_commit_journal": (
        ".wf_r3_adapter",
        "extract_expected_hashes_from_commit_journal",
    ),
    # wildfire_p1r
    "WF_P1_HISTORICAL_REFERENCE": (".wildfire_p1r", "WF_P1_HISTORICAL_REFERENCE"),
    "apply_isotonic_pav_calibrator": (".wildfire_p1r", "apply_isotonic_pav_calibrator"),
    "apply_platt_sigmoid_calibrator": (
        ".wildfire_p1r",
        "apply_platt_sigmoid_calibrator",
    ),
    "apply_prior_odds_correction": (".wildfire_p1r", "apply_prior_odds_correction"),
    "compute_calibration_diagnostics": (
        ".wildfire_p1r",
        "compute_calibration_diagnostics",
    ),
    "evaluate_wildfire_predictions": (".wildfire_p1r", "evaluate_wildfire_predictions"),
    "fit_isotonic_pav_calibrator": (".wildfire_p1r", "fit_isotonic_pav_calibrator"),
    "fit_platt_sigmoid_calibrator": (".wildfire_p1r", "fit_platt_sigmoid_calibrator"),
    "make_event_grouped_folds": (".wildfire_p1r", "make_event_grouped_folds"),
    "run_wf_p1r_calibration_study": (".wildfire_p1r", "run_wf_p1r_calibration_study"),
    "select_validation_thresholds": (".wildfire_p1r", "select_validation_thresholds"),
    # wildfire_trainer
    "EXPECTED_WF_R3_CONTRACT": (".wildfire_trainer", "EXPECTED_WF_R3_CONTRACT"),
    "WFDatasetVerificationEvidence": (
        ".wildfire_trainer",
        "WFDatasetVerificationEvidence",
    ),
    "run_wfp1_training": (".wildfire_trainer", "run_wfp1_training"),
    "verify_wf_dataset_evidence": (".wildfire_trainer", "verify_wf_dataset_evidence"),
}

__all__ = sorted(_LAZY_EXPORTS.keys())


def __getattr__(name: str) -> Any:
    if name in _LAZY_EXPORTS:
        module_name, attr_name = _LAZY_EXPORTS[name]
        module = importlib.import_module(module_name, __name__)
        value = getattr(module, attr_name)
        globals()[name] = value
        return value
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> list[str]:
    return sorted(set(globals().keys()) | set(__all__))
