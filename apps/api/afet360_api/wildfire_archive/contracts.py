"""Strict Pydantic scientific contracts for WF-ARCHIVE + WF-DATASET."""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Any, Final, Literal, Self

from pydantic import Field, StrictInt, model_validator

from afet360_api.science.common import (
    Contract,
    Digest,
    Fraction,
    ScientificNumber,
    Text,
    UtcTime,
)

# Canonical Muğla AOI v1 reference SHA-256 (identical to afet360_api.wildfire.grid.MUGLA_REFERENCE_SHA256;
# defined here to keep wildfire_archive free of heavy GIS C-extension imports in minimal Kaggle runtimes).
MUGLA_AOI_REFERENCE_SHA256: Final = (
    "5db83beccb27d3b9a368a432ff847c501de94133d833cae4af6a3aa063adc693"
)


class WildfireObservationStatus(StrEnum):
    """Seven-state scientific observation taxonomy separating detection from absence."""

    FIRE_DETECTED = "FIRE_DETECTED"
    VALID_OBSERVATION_NO_FIRE_DETECTED = "VALID_OBSERVATION_NO_FIRE_DETECTED"
    NOT_OBSERVED = "NOT_OBSERVED"
    CLOUD_OBSCURED = "CLOUD_OBSCURED"
    INVALID_OBSERVATION = "INVALID_OBSERVATION"
    INSUFFICIENT_COVERAGE = "INSUFFICIENT_COVERAGE"
    UNKNOWN = "UNKNOWN"


class WildfireProductType(StrEnum):
    """Strictly separated wildfire product contracts (never interchangeable)."""

    STATIC_WILDFIRE_SUSCEPTIBILITY = "STATIC_WILDFIRE_SUSCEPTIBILITY"
    DYNAMIC_WILDFIRE_OCCURRENCE_FORECAST_RESEARCH = (
        "DYNAMIC_WILDFIRE_OCCURRENCE_FORECAST_RESEARCH"
    )
    ACTIVE_FIRE_DETECTION = "ACTIVE_FIRE_DETECTION"


class LabelQualityGrade(StrEnum):
    HIGH_VERIFIED = "HIGH_VERIFIED"
    MODERATE_VERIFIED = "MODERATE_VERIFIED"
    CENSORED_OR_PARTIAL = "CENSORED_OR_PARTIAL"
    REJECTED_INSUFFICIENT = "REJECTED_INSUFFICIENT"


class VariableAvailabilityStatus(StrEnum):
    AVAILABLE_PILOT_AOI = "AVAILABLE_PILOT_AOI"
    AVAILABLE_NATIONAL_MONTHLY = "AVAILABLE_NATIONAL_MONTHLY"
    AVAILABLE_PARTIAL = "AVAILABLE_PARTIAL"
    INSUFFICIENT_INPUTS = "INSUFFICIENT_INPUTS"
    NOT_AVAILABLE = "NOT_AVAILABLE"


class DatasetReadinessStatus(StrEnum):
    MODEL_DATA_INSUFFICIENT = "MODEL_DATA_INSUFFICIENT"
    REVIEW_REQUIRED_WITH_LIMITATIONS = "REVIEW_REQUIRED_WITH_LIMITATIONS"
    CANDIDATE_READY_FOR_USER_APPROVAL = "CANDIDATE_READY_FOR_USER_APPROVAL"


class ProductContractDefinition(Contract):
    """Immutable scientific definition of one wildfire modeling/detection product."""

    product_type: WildfireProductType
    title_tr: Text
    target_definition: Text
    horizons_hours: tuple[StrictInt, ...]
    spatial_support_required: Text
    temporal_semantics: Text
    forbidden_substitutions: tuple[WildfireProductType, ...]
    operational_warning_claim: Literal[False] = False


class ArchiveFileAuditRecord(Contract):
    """Per-pair independent audit record computed from real streaming bytes."""

    pair_key: Text
    package_id: Text
    relative_path: Text
    file_exists: bool
    real_byte_size: Annotated[StrictInt, Field(ge=0)]
    expected_byte_size: Annotated[StrictInt, Field(ge=0)] | None = None
    byte_size_matches: bool = True
    manifest_sha256: Text | None = None
    drive_metadata_sha256: Text | None = None
    computed_streaming_sha256: Digest | None = None
    hash_verified_independently: bool
    hash_matches_manifest: bool
    drive_metadata_hash_matches: bool = True
    commit_journal_parity: bool
    package_parity: bool
    duplicate_remote_file_count: Annotated[StrictInt, Field(ge=0)] = 1
    fire_granule_id: Text | None = None
    geo_granule_id: Text | None = None
    platform: Text | None = None
    acquisition_timestamp_utc: Text | None = None
    grid_crs: Text | None = None
    primary_cells_observed: Annotated[StrictInt, Field(ge=0)] = 0
    sensitivity_cells_observed: Annotated[StrictInt, Field(ge=0)] = 0
    schema_valid: bool
    qc_status: Literal["PASS", "FAIL", "MISSING", "HASH_MISMATCH", "SCHEMA_INVALID"]
    failure_reasons: tuple[Text, ...] = ()

    @model_validator(mode="after")
    def verify_pass_requirements(self) -> Self:
        if self.qc_status == "PASS" and not (
            self.file_exists
            and self.hash_verified_independently
            and self.hash_matches_manifest
            and self.drive_metadata_hash_matches
            and self.byte_size_matches
            and self.schema_valid
            and self.commit_journal_parity
            and self.package_parity
            and self.duplicate_remote_file_count == 1
        ):
            raise ValueError(
                "qc_status='PASS' requires file existence, independent SHA-256 verification, "
                "manifest & Drive metadata hash parity, byte-size parity, valid schema, "
                "commit journal parity, package parity, and zero remote file duplicates."
            )
        return self


class ArchiveIntegritySummary(Contract):
    """Aggregate independent archive integrity audit report."""

    schema_version: Literal["afet360.wildfire.archive_integrity_audit.v1"] = (
        "afet360.wildfire.archive_integrity_audit.v1"
    )
    audited_at_utc: UtcTime
    execution_environment: Literal["LOCAL_OFFLINE_TEST", "KAGGLE_CPU_DRIVE_READONLY"]
    archive_root_label: Text
    raw_viirs_bytes_downloaded: Literal[0] = 0
    drive_scientific_bytes_read: Annotated[StrictInt, Field(ge=0)]
    total_manifest_pairs: Annotated[StrictInt, Field(ge=0)]
    audited_pairs: Annotated[StrictInt, Field(ge=0)]
    passed_pairs: Annotated[StrictInt, Field(ge=0)]
    missing_files: Annotated[StrictInt, Field(ge=0)]
    hash_mismatches: Annotated[StrictInt, Field(ge=0)]
    byte_size_mismatches: Annotated[StrictInt, Field(ge=0)] = 0
    schema_failures: Annotated[StrictInt, Field(ge=0)]
    journal_parity_failures: Annotated[StrictInt, Field(ge=0)]
    package_parity_failures: Annotated[StrictInt, Field(ge=0)]
    duplicate_pair_keys: Annotated[StrictInt, Field(ge=0)]
    remote_conflict_pairs: Annotated[StrictInt, Field(ge=0)] = 0
    unique_fire_granule_ids: Annotated[StrictInt, Field(ge=0)]
    unique_geo_granule_ids: Annotated[StrictInt, Field(ge=0)]
    platform_counts: dict[Text, StrictInt]
    independent_sha256_completed: bool
    verdict: Literal[
        "VERIFIED_PASS",
        "PARTIAL_CHECKPOINTED",
        "INTEGRITY_DEFECTS_FOUND",
        "NOT_RUN_NO_DRIVE_ACCESS",
    ]


class CountReconciliationReport(Contract):
    """Exact set-difference reconciliation across 8193, 8189, and 8203 counters."""

    schema_version: Literal["afet360.wildfire.count_reconciliation.v1"] = (
        "afet360.wildfire.count_reconciliation.v1"
    )
    reconciled_at_utc: UtcTime
    reference_baseline_count: Annotated[StrictInt, Field(ge=0)]
    final_manifest_unique_count: Annotated[StrictInt, Field(ge=0)]
    cumulative_viirs_counter_reported: Annotated[StrictInt, Field(ge=0)]
    drive_processed_unique_count: Annotated[StrictInt, Field(ge=0)]
    ledger_completed_unique_count: Annotated[StrictInt, Field(ge=0)]
    journal_committed_unique_count: Annotated[StrictInt, Field(ge=0)]
    delta_baseline_minus_manifest: StrictInt
    delta_cumulative_minus_manifest: StrictInt
    overflow_pairs_verified: tuple[Text, ...]
    pilot_reused_pairs_verified: tuple[Text, ...]
    local_historical_block_pairs_verified: tuple[Text, ...]
    local_historical_overlap_with_manifest: tuple[Text, ...]
    local_historical_outside_manifest: tuple[Text, ...]
    out_of_manifest_drive_files: tuple[Text, ...]
    missing_from_drive_files: tuple[Text, ...]
    duplicate_pair_keys_in_manifest: tuple[Text, ...]
    duplicate_pair_keys_in_drive: tuple[Text, ...]
    unexplained_baseline_delta_count: Annotated[StrictInt, Field(ge=0)]
    unexplained_cumulative_delta_count: Annotated[StrictInt, Field(ge=0)]
    canonical_archive_integrity_status: Literal[
        "VERIFIED_CANONICAL_8189_COMPLETE",
        "INCOMPLETE_OR_DEFECTIVE",
        "PENDING_DRIVE_AUDIT",
    ] = "PENDING_DRIVE_AUDIT"
    historical_cumulative_counter_status: Literal[
        "EXPLAINED_DOUBLE_COUNTED_LOCAL_BLOCK",
        "UNEXPLAINED_HISTORICAL_DELTA_OPEN",
        "EXACT_MATCH",
    ] = "UNEXPLAINED_HISTORICAL_DELTA_OPEN"
    reconciliation_status: Literal[
        "FULLY_RECONCILED_BY_SET_PROOF",
        "PARTIALLY_RECONCILED_PENDING_DRIVE_AUDIT",
        "UNEXPLAINED_DISCREPANCY_BLOCKED",
    ]
    notes: tuple[Text, ...] = ()


class SpatialCoverageSummary(Contract):
    """Verified geographic support summary separating pilot AOI from national scope."""

    schema_version: Literal["afet360.wildfire.spatial_coverage_summary.v1"] = (
        "afet360.wildfire.spatial_coverage_summary.v1"
    )
    aoi_name: Text
    aoi_reference_sha256: Digest
    grid_crs: Literal["EPSG:32635"] = "EPSG:32635"
    primary_resolution_m: Literal[10000] = 10000
    sensitivity_resolution_m: Literal[5000] = 5000
    primary_cell_count: Literal[229] = 229
    sensitivity_cell_count: Literal[813] = 813
    provinces_covered_count: Annotated[StrictInt, Field(ge=1, le=81)]
    provinces_total_turkiye: Literal[81] = 81
    is_national_coverage: bool
    national_expansion_requires_user_approval: Literal[True] = True
    observed_primary_cells_with_valid_passes: Annotated[StrictInt, Field(ge=0, le=229)]
    observed_sensitivity_cells_with_valid_passes: Annotated[StrictInt, Field(ge=0, le=813)]
    primary_cells_with_fire_detected: Annotated[StrictInt, Field(ge=0, le=229)] = 0
    sensitivity_cells_with_fire_detected: Annotated[StrictInt, Field(ge=0, le=813)] = 0
    primary_cells_valid_no_fire: Annotated[StrictInt, Field(ge=0, le=229)] = 0
    sensitivity_cells_valid_no_fire: Annotated[StrictInt, Field(ge=0, le=813)] = 0
    missing_or_invalid_primary_cells: Annotated[StrictInt, Field(ge=0, le=229)] = 0
    missing_or_invalid_sensitivity_cells: Annotated[StrictInt, Field(ge=0, le=813)] = 0
    temporal_span_start_utc: UtcTime | None = None
    temporal_span_end_utc: UtcTime | None = None
    mean_overpasses_per_day: ScientificNumber | None = None
    coverage_completeness_status: Literal[
        "COMPLETE_ALL_VERIFIED_PAIRS",
        "PARTIAL_RESUMED_STATE_INCOMPLETE",
        "EMPTY_NOT_COMPUTED",
    ] = "COMPLETE_ALL_VERIFIED_PAIRS"
    spatial_coverage_complete: bool = True
    accumulated_pair_count: Annotated[StrictInt, Field(ge=0)] = 0
    expected_total_pairs: Annotated[StrictInt, Field(ge=0)] | None = None
    missing_spatial_pair_count: Annotated[StrictInt, Field(ge=0)] = 0
    reconstruction_source: Literal[
        "AUDIT_STREAM_FULL",
        "DATASET_PRODUCTION_STREAM",
        "PARTIAL_CHECKPOINT_RESUME",
        "NONE",
    ] = "NONE"
    completeness_notes: tuple[Text, ...] = ()

    @model_validator(mode="after")
    def verify_pilot_vs_national_honesty(self) -> Self:
        if self.provinces_covered_count < 81 and self.is_national_coverage:
            raise ValueError(
                "Pilot AOI with fewer than 81 provinces can NEVER be marked as national coverage."
            )
        if self.primary_cells_with_fire_detected > self.observed_primary_cells_with_valid_passes:
            raise ValueError(
                "primary_cells_with_fire_detected cannot exceed observed_primary_cells_with_valid_passes."
            )
        if (
            self.sensitivity_cells_with_fire_detected
            > self.observed_sensitivity_cells_with_valid_passes
        ):
            raise ValueError(
                "sensitivity_cells_with_fire_detected cannot exceed observed_sensitivity_cells_with_valid_passes."
            )
        if (
            self.expected_total_pairs is not None
            and self.expected_total_pairs > 0
            and (
                self.accumulated_pair_count < self.expected_total_pairs
                or self.missing_spatial_pair_count > 0
            )
        ):
            if (
                self.spatial_coverage_complete
                or self.coverage_completeness_status == "COMPLETE_ALL_VERIFIED_PAIRS"
            ):
                raise ValueError(
                    "Incomplete spatial coverage (accumulated_pair_count < expected_total_pairs or "
                    "missing_spatial_pair_count > 0) can NEVER be marked as complete."
                )
        return self


class CrossHazardVariableStatus(Contract):
    """Availability and scientific contract entry for one candidate ML variable."""

    variable_id: Text
    domain: Literal["METEOROLOGY", "DROUGHT", "VEGETATION", "TERRAIN", "FIRE_OBSERVATIONS"]
    source_module: Text
    source_dataset: Text
    native_spatial_resolution: Text
    native_temporal_cadence: Text
    availability_status: VariableAvailabilityStatus
    reused_without_redownload: bool
    monthly_duplication_prohibited: Literal[True] = True
    publication_lag_rule: Text
    scientific_notes: Text


class DatasetSampleRecord(Contract):
    """Canonical versioned training sample record with explicit leakage & provenance metadata."""

    sample_id: Text
    grid_id: Text
    spatial_support: dict[Text, Any]
    observation_time: UtcTime
    information_cutoff_time: UtcTime
    forecast_horizon: Annotated[StrictInt, Field(ge=0)]
    meteorological_features: dict[Text, ScientificNumber | None]
    drought_features: dict[Text, ScientificNumber | None]
    vegetation_features: dict[Text, ScientificNumber | None]
    terrain_features: dict[Text, ScientificNumber | None]
    fire_target: Literal[0, 1] | None
    observation_status: WildfireObservationStatus
    label_quality: LabelQualityGrade
    independent_event_id: Text | None = None
    source_revision: Text
    provenance: dict[Text, Any]
    is_synthetic: bool

    @model_validator(mode="after")
    def enforce_scientific_label_invariants(self) -> Self:
        if self.observation_status == WildfireObservationStatus.FIRE_DETECTED:
            if self.fire_target != 1:
                raise ValueError("FIRE_DETECTED must have fire_target=1")
        elif (
            self.observation_status
            == WildfireObservationStatus.VALID_OBSERVATION_NO_FIRE_DETECTED
        ):
            if self.fire_target != 0:
                raise ValueError(
                    "VALID_OBSERVATION_NO_FIRE_DETECTED must have fire_target=0"
                )
            if self.label_quality == LabelQualityGrade.REJECTED_INSUFFICIENT:
                raise ValueError(
                    "REJECTED_INSUFFICIENT sample cannot carry a negative fire_target=0"
                )
        else:
            if self.fire_target is not None:
                raise ValueError(
                    f"Observation status {self.observation_status.value} cannot be coerced "
                    "into a binary fire_target (0 or 1); must remain None."
                )
        if self.information_cutoff_time > self.observation_time:
            raise ValueError(
                "information_cutoff_time cannot be later than observation_time."
            )
        return self


class DatasetQualityReport(Contract):
    """Empirical dataset quality report computed from real produced Parquet samples."""

    schema_version: Literal["afet360.wildfire.dataset_quality_report.v1"] = (
        "afet360.wildfire.dataset_quality_report.v1"
    )
    generated_at_utc: UtcTime
    is_synthetic: bool
    total_unique_samples: Annotated[StrictInt, Field(ge=0)]
    positive_labels: Annotated[StrictInt, Field(ge=0)]
    valid_negative_labels: Annotated[StrictInt, Field(ge=0)]
    unknown_or_excluded_labels: Annotated[StrictInt, Field(ge=0)]
    observation_status_counts: dict[Text, StrictInt] = Field(default_factory=dict)
    independent_fire_events: Annotated[StrictInt, Field(ge=0)]
    class_imbalance_ratio: ScientificNumber | None = None
    aoi_coverage_label: Text
    observed_unique_grid_cells: Annotated[StrictInt, Field(ge=0)] = 0
    temporal_span_start_utc: UtcTime | None = None
    temporal_span_end_utc: UtcTime | None = None
    yearly_counts: dict[Text, StrictInt]
    monthly_counts: dict[Text, StrictInt]
    satellite_counts: dict[Text, StrictInt] = Field(default_factory=dict)
    seasonal_counts: dict[Text, StrictInt] = Field(default_factory=dict)
    feature_missingness: dict[Text, Fraction]
    feature_temporal_support: dict[Text, Text] = Field(default_factory=dict)
    qc_rejected_count: Annotated[StrictInt, Field(ge=0)]
    duplicate_sample_count: Annotated[StrictInt, Field(ge=0)]
    split_sizes: dict[Text, StrictInt]
    split_manifest_sha256: Digest | None = None
    event_group_leakage_violations: Annotated[StrictInt, Field(ge=0)] = 0
    spatial_leakage_violations: Annotated[StrictInt, Field(ge=0)]
    temporal_leakage_violations: Annotated[StrictInt, Field(ge=0)]
    top_feature_correlations: dict[Text, ScientificNumber]
    target_suitability_note: Text = (
        "VIIRS 24h cluster-detection target; retrospective reanalysis meteorology/drought "
        "(NOT operational NWP forecast); physical ignition onset unverified."
    )
    blocked_ml_models: tuple[Text, ...] = (
        "lightgbm==4.7.0 (BLOCKED: unpatched CVE-2026-92786 / GHSA-fhjh-xqqj-cjf5)",
    )
    readiness_status: DatasetReadinessStatus
    blocking_reasons: tuple[Text, ...] = ()


class LegacyPilotReconciliationRecord(Contract):
    """Append-only evidenced reconciliation for one legacy pkg-04 pilot-reuse record.

    NEVER mutates original production commit_journal.jsonl or fabricates PAIR_COMMITTED.
    Requires ALL 8 physical/manifest/schema integrity checks to pass simultaneously.
    """

    pair_key: Text
    package_id: Literal["pkg-04"] = "pkg-04"
    original_audit_qc_status: Literal["FAIL"] = "FAIL"
    original_failure_reasons: tuple[Text, ...] = ("missing_in_commit_journal",)
    reconciled_status: Literal["VERIFIED_LEGACY_PILOT_REUSE"] = (
        "VERIFIED_LEGACY_PILOT_REUSE"
    )
    file_exists: Literal[True] = True
    byte_size_matches: Literal[True] = True
    hash_verified_independently: Literal[True] = True
    hash_matches_manifest: Literal[True] = True
    drive_metadata_hash_matches: Literal[True] = True
    schema_valid: Literal[True] = True
    package_parity: Literal[True] = True
    duplicate_remote_file_count: Literal[1] = 1
    ledger_reused_from_pilot: Literal[True] = True
    computed_streaming_sha256: Digest
    real_byte_size: Annotated[StrictInt, Field(gt=0)]
    quarantine_bundle_id: Text | None = None
    reconciled_at_utc: UtcTime
    justification_note: Text

    @model_validator(mode="after")
    def verify_only_missing_journal_failure(self) -> Self:
        if self.original_failure_reasons != ("missing_in_commit_journal",):
            raise ValueError(
                "VERIFIED_LEGACY_PILOT_REUSE is strictly forbidden when any defect "
                "other than 'missing_in_commit_journal' is present."
            )
        return self


class LegacyPilotReconciliationArtifact(Contract):
    """Append-only scientific reconciliation artifact stored under ml_dataset/v1/reports/."""

    schema_version: Literal["afet360.wildfire.legacy_pilot_reconciliation.v1"] = (
        "afet360.wildfire.legacy_pilot_reconciliation.v1"
    )
    created_at_utc: UtcTime
    original_commit_journal_modified: Literal[False] = False
    fabricated_pair_committed_events: Literal[0] = 0
    reconciled_count: Annotated[StrictInt, Field(ge=0)]
    rejected_candidates: tuple[dict[Text, Any], ...] = ()
    records: tuple[LegacyPilotReconciliationRecord, ...] = ()
    artifact_sha256: Digest | None = None


class ArchiveAuditCheckpoint(Contract):
    """Resumable Drive-backed versioned checkpoint for 11-hour Kaggle CPU runs."""

    schema_version: Literal[
        "afet360.wildfire.archive_audit_checkpoint.v2",
        "afet360.wildfire.archive_audit_checkpoint.v3",
    ] = "afet360.wildfire.archive_audit_checkpoint.v3"
    checkpoint_version: Annotated[StrictInt, Field(ge=1)] = 1
    session_id: Text
    updated_at_utc: UtcTime
    manifest_fingerprint: Digest
    source_bundle_sha256: Digest
    previous_source_bundle_sha256: Digest | None = None
    migrated_from_checkpoint_version: Annotated[StrictInt, Field(ge=1)] | None = None
    migration_reason: Text | None = None
    stage: Literal[
        "INIT",
        "AUDIT_IN_PROGRESS",
        "AUDIT_COMPLETE",
        "DATASET_IN_PROGRESS",
        "DATASET_COMPLETE",
        "STOPPED_WALL_CLOCK_LIMIT",
    ]
    completed_pair_keys: tuple[Text, ...] = ()
    completed_pair_results: dict[Text, dict[Text, Any]] = Field(default_factory=dict)
    reconciled_legacy_pilot_results: dict[Text, dict[Text, Any]] = Field(
        default_factory=dict
    )
    failed_pair_results: dict[Text, dict[Text, Any]] = Field(default_factory=dict)
    pending_pair_keys: tuple[Text, ...] = ()
    spatial_coverage_state: dict[Text, Any] = Field(default_factory=dict)
    batch_commit_journal: tuple[dict[Text, Any], ...] = ()
    drive_scientific_bytes_read: Annotated[StrictInt, Field(ge=0)] = 0
    raw_viirs_bytes_downloaded: Literal[0] = 0
    wall_seconds_elapsed: Annotated[ScientificNumber, Field(ge=0)] = 0.0
    notes: Text | None = None
