"""Portable scientific cloud acquisition contracts for AFET360 (WF-4A-CLOUD-PREP).

Reuses canonical AFET360 science types (`afet360_api.science.common`) and preserves
all Phase 4A 31-package identities, 229/813 Muğla AOI v1 grid semantics, 24/48/72h
outcome windows, and fail-closed negative-label boundaries.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Any, Literal

from pydantic import Field, StrictInt, model_validator

from afet360_api.science.common import (
    Contract,
    DataOrigin,
    Digest,
    ScientificNumber,
    Text,
    UtcTime,
)

CLOUD_PROCESSING_VERSION = "wf-4a-cloud-prep.v1"
CLOUD_BUNDLE_SCHEMA_VERSION = "wf-4a-cloud-bundle.v1"
DEFAULT_PILOT_MAX_TRANSFER_BYTES = 1 * 1024 * 1024 * 1024  # 1 GiB
DEFAULT_PILOT_MAX_GRANULE_PAIRS = 10
DEFAULT_PILOT_MAX_WALL_SECONDS = 900.0  # 15 minutes
DEFAULT_MAX_BUNDLE_BYTES = 100 * 1024 * 1024  # 100 MiB


class CloudPlatform(StrEnum):
    COLAB_FREE = "COLAB_FREE"
    KAGGLE_NOTEBOOK = "KAGGLE_NOTEBOOK"
    NASA_DATA_PROXIMATE = "NASA_DATA_PROXIMATE"
    UNIVERSITY_HPC = "UNIVERSITY_HPC"
    LOCAL_LINUX = "LOCAL_LINUX"
    LOCAL_WINDOWS = "LOCAL_WINDOWS"


class ExecutionMode(StrEnum):
    DRY_RUN = "DRY_RUN"
    SYNTHETIC = "SYNTHETIC"
    APPROVED_REAL_PILOT = "APPROVED_REAL_PILOT"
    APPROVED_REAL_PRODUCTION = "APPROVED_REAL_PRODUCTION"


class StorageBackendKind(StrEnum):
    LOCAL_FILESYSTEM = "LOCAL_FILESYSTEM"
    GOOGLE_DRIVE = "GOOGLE_DRIVE"
    KAGGLE_OUTPUT = "KAGGLE_OUTPUT"
    ZIP_BUNDLE = "ZIP_BUNDLE"


class GranuleCompletionStatus(StrEnum):
    PENDING = "PENDING"
    DOWNLOADING = "DOWNLOADING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED_DOWNLOAD = "FAILED_DOWNLOAD"
    FAILED_PROCESSING = "FAILED_PROCESSING"
    SKIPPED_BUDGET = "SKIPPED_BUDGET"


class ShardBudget(Contract):
    """Hard resource and transfer caps for a single cloud execution shard."""

    max_transfer_bytes: Annotated[StrictInt, Field(ge=1)] = (
        DEFAULT_PILOT_MAX_TRANSFER_BYTES
    )
    max_granule_pairs: Annotated[StrictInt, Field(ge=1, le=293)] = (
        DEFAULT_PILOT_MAX_GRANULE_PAIRS
    )
    max_wall_seconds: Annotated[ScientificNumber, Field(gt=0, le=36000)] = (
        DEFAULT_PILOT_MAX_WALL_SECONDS
    )
    max_temp_disk_bytes: Annotated[StrictInt, Field(ge=1)] = (
        2 * 1024 * 1024 * 1024
    )  # 2 GiB
    package_hard_cap_gib: Annotated[ScientificNumber, Field(gt=0, le=50.0)] = 50.0


class ShardSpec(Contract):
    """Versioned execution sub-unit of one logical Phase 4A package (`pkg-01..pkg-31`)."""

    package_id: Text
    shard_id: Text
    shard_index: Annotated[StrictInt, Field(ge=1)]
    total_shards_in_package: Annotated[StrictInt, Field(ge=1)]
    domain: Literal["meteorology", "gfs", "vegetation", "viirs_coverage"]
    item_ids: tuple[Text, ...]
    estimated_transfer_bytes: Annotated[StrictInt, Field(ge=0)]
    budget: ShardBudget
    processing_version: Text = CLOUD_PROCESSING_VERSION
    data_origin: DataOrigin = DataOrigin.SYNTHETIC

    @model_validator(mode="after")
    def validate_shard_bounds(self) -> ShardSpec:
        if self.shard_index > self.total_shards_in_package:
            raise ValueError("shard_index cannot exceed total_shards_in_package")
        if not self.package_id.startswith("pkg-"):
            raise ValueError(f"Invalid package_id: {self.package_id}")
        return self


class GranuleCheckpointEntry(Contract):
    """Atomic per-granule-pair persistent checkpoint record surviving cloud restarts."""

    package_id: Text
    shard_id: Text
    granule_identity: Text
    source_revision: Text
    transfer_bytes: Annotated[StrictInt, Field(ge=0)]
    input_checksum: Digest | None = None
    processing_version: Text = CLOUD_PROCESSING_VERSION
    output_checksum: Digest | None = None
    output_relative_path: Text | None = None
    completion_status: GranuleCompletionStatus
    error_status: Text | None = None
    recorded_at_utc: UtcTime

    @model_validator(mode="after")
    def validate_completed_requires_checksum(self) -> GranuleCheckpointEntry:
        if self.completion_status == GranuleCompletionStatus.COMPLETED and (
            self.output_checksum is None or self.input_checksum is None
        ):
            raise ValueError(
                "COMPLETED granule checkpoint entry requires both input_checksum and output_checksum"
            )
        return self


class AssignmentRecord(Contract):
    """Single-authority assignment preventing local and cloud concurrent overlap."""

    assignment_id: Text
    package_id: Text
    shard_id: Text
    owner_runtime: CloudPlatform
    owner_session_id: Text
    item_ids: tuple[Text, ...]
    status: Literal["ASSIGNED", "COMPLETED", "RELEASED"]
    assigned_at_utc: UtcTime
    updated_at_utc: UtcTime


class CloudBundleManifest(Contract):
    """Deterministic, version-pinned manifest for cloud-to-local processed output transfer."""

    bundle_id: Text
    bundle_version: Text = CLOUD_BUNDLE_SCHEMA_VERSION
    package_id: Text
    shard_id: Text
    domain: Literal["meteorology", "gfs", "vegetation", "viirs_coverage"]
    data_origin: DataOrigin
    source_commit: Text
    processing_version: Text = CLOUD_PROCESSING_VERSION
    created_at_utc: UtcTime
    item_count: Annotated[StrictInt, Field(ge=0)]
    total_uncompressed_bytes: Annotated[StrictInt, Field(ge=0)]
    source_revisions: tuple[Text, ...]
    files: dict[str, Digest]
    grid_scope_note: Text = "Mugla AOI v1 (EPSG:32635): 229 primary 10km cells, 813 sensitivity 5km cells, 24/48/72h horizons."
    negative_label_generation_blocked: Literal[True] = True
    contains_raw_hdf5_or_netcdf: Literal[False] = False


class BundleImportReport(Contract):
    """Structured audit report for dry-run or committed local bundle import."""

    dry_run: bool
    status: Literal[
        "DRY_RUN_VALID",
        "IMPORTED",
        "IDEMPOTENT_NOOP",
        "CONFLICT_BLOCKED",
        "SECURITY_REJECTED",
    ]
    bundle_id: Text | None = None
    package_id: Text | None = None
    shard_id: Text | None = None
    imported_items: Annotated[StrictInt, Field(ge=0)] = 0
    skipped_duplicate_items: Annotated[StrictInt, Field(ge=0)] = 0
    conflicting_items: tuple[Text, ...] = ()
    errors: tuple[Text, ...] = ()
    manifest_sha256: Digest | None = None
    details: dict[str, Any] = Field(default_factory=dict)
