"""Controlled, resumable production cloud acquisition engine for AFET360 (WF-4A-CLOUD-PRODUCTION).

Reuses the canonical scientific VIIRS coverage processor (`process_real_viirs_pair`),
hardened Earthdata downloader (`download_granule_with_accounting`), live authentication
preflight (`verify_earthdata_authentication`), and ZIP security validator
(`validate_and_inspect_bundle_zip`) without duplicating scientific logic.

Enforces:
- Strict separation between DRY_RUN / SYNTHETIC / APPROVED_REAL_PILOT / APPROVED_REAL_PRODUCTION.
- Logical package caps (50 GiB/VIIRS package), global caps (1,500 GiB VIIRS / 1,540 GiB all),
  and user-selected cloud session budgets (1 / 5 / 10 / 25 GiB + bounded wall-clock).
- Non-POSIX-safe Google Drive persistence: single-active-writer lease, write-ahead commit
  journal, checksum verification, interrupted commit recovery, and conflict detection.
- Automatic pilot-output reuse without overwriting pilot artifacts or double-counting.
- Fail-closed negative-label protection on partial windows.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import time
from typing import Annotated, Any, Final, Literal
import uuid
import zipfile

from pydantic import Field, StrictInt, model_validator

from afet360_api.science.common import (
    Contract,
    DataOrigin,
    ScientificNumber,
    Text,
)

from .cloud_contracts import (
    CLOUD_BUNDLE_SCHEMA_VERSION,
    CloudBundleManifest,
    CloudPlatform,
    ExecutionMode,
)
from .cloud_real_pilot import (
    MAX_PREFLIGHT_PROBE_BYTES,
    DownloaderFn,
    EarthdataAuthPreflightResult,
    ProcessorFn,
    ProgressCallback,
    RealPilotGranulePair,
    RealPilotPlan,
    _dir_size_bytes,
    _is_inside_real_local_archive,
    download_granule_with_accounting,
    process_real_viirs_pair,
    verify_earthdata_authentication,
)
from .cloud_security import (
    VALID_PACKAGE_IDS,
    normalize_earthdata_token,
    redact_secrets,
    resolve_cloud_secrets,
    validate_and_inspect_bundle_zip,
)
from .coverage_streaming import COVERAGE_ALGORITHM_VERSION
from .grid import MUGLA_REFERENCE_SHA256, load_mugla_context
from .manifests import file_sha256, get_process_rss_bytes, write_atomic_json

PRODUCTION_SCHEMA_VERSION: Final = "afet360.wildfire.cloud_production_session.v1"
PRODUCTION_VIIRS_PACKAGE_MAX_BYTES: Final = 50 * 1024 * 1024 * 1024  # 50 GiB
PRODUCTION_VIIRS_GLOBAL_MAX_BYTES: Final = 1500 * 1024 * 1024 * 1024  # 1,500 GiB
PRODUCTION_ALL_GLOBAL_MAX_BYTES: Final = 1540 * 1024 * 1024 * 1024  # 1,540 GiB
PRODUCTION_HARD_MAX_SESSION_BYTES: Final = 25 * 1024 * 1024 * 1024  # 25 GiB
PRODUCTION_HARD_MAX_SESSION_WALL_SECONDS: Final = 14_400.0  # 4 hours max
PRODUCTION_HARD_MAX_CPU_THREADS: Final = 2
PRODUCTION_HARD_MAX_RAM_MIB: Final = 2048.0
PRODUCTION_HARD_MAX_TEMP_DISK_BYTES: Final = 2 * 1024 * 1024 * 1024  # 2 GiB
PRODUCTION_HARD_MAX_RETRIES: Final = 3

# Exact baseline VIIRS 2021-2025 inventory from Phase 4A-R3
VIIRS_SEASONAL_TOTAL_PAIRS: Final = 7_613
VIIRS_CONTROL_TOTAL_PAIRS: Final = 580
VIIRS_TOTAL_PAIRS: Final = VIIRS_SEASONAL_TOTAL_PAIRS + VIIRS_CONTROL_TOTAL_PAIRS
VIIRS_ESTIMATED_TOTAL_GIB: Final = 1_397.69
LOCAL_JUL2021_COMPLETED_PAIRS: Final = 14
LOCAL_JUL2021_TRANSFER_GIB: Final = 2.396
LOCAL_JUL2021_TRANSFER_BYTES: Final = int(2.396 * 1024 * 1024 * 1024)
CLOUD_PILOT_MAY2021_COMPLETED_PAIRS: Final = 5
CLOUD_PILOT_MAY2021_TRANSFER_GIB: Final = 0.848  # 867.867 MiB
CLOUD_PILOT_MAY2021_TRANSFER_BYTES: Final = 910_024_787  # exact verified pilot transfer
CLOUD_PILOT_PRIOR_AUTH_FAILURE_BYTES: Final = 50
CLOUD_PILOT_DIAGNOSTIC_BYTES: Final = 128
BASELINE_HISTORICAL_VIIRS_TRANSFER_BYTES: Final = (
    LOCAL_JUL2021_TRANSFER_BYTES + CLOUD_PILOT_MAY2021_TRANSFER_BYTES
)
VIIRS_CONTROL_PACKAGE_IDS: Final[frozenset[str]] = frozenset({"pkg-30", "pkg-31"})

SESSION_TRANSFER_PRESETS_GIB: Final[dict[str, float]] = {
    "1_GIB_DIAGNOSTIC": 1.0,
    "5_GIB_VALIDATION": 5.0,
    "10_GIB_PRODUCTION": 10.0,
    "25_GIB_PRODUCTION": 25.0,
}

# Recommended max granule pairs aligned with each transfer preset (~175 MiB/pair)
SESSION_PRESET_DEFAULT_PAIRS: Final[dict[str, int]] = {
    "1_GIB_DIAGNOSTIC": 6,
    "5_GIB_VALIDATION": 30,
    "10_GIB_PRODUCTION": 65,
    "25_GIB_PRODUCTION": 160,
}

PAIR_ADMISSION_SAFETY_MARGIN: Final = 0.05  # 5% headroom for real vs CMR size variance


def estimate_pair_admission_bytes(
    pair: RealPilotGranulePair,
    *,
    safety_margin: float = PAIR_ADMISSION_SAFETY_MARGIN,
) -> int:
    """Compute conservative pre-admission byte requirement for one VIIRS pair."""
    raw_est = (float(pair.fire_size_mb) + float(pair.geo_size_mb)) * 1024.0 * 1024.0
    return max(1, int(math.ceil(raw_est * (1.0 + max(0.0, safety_margin)))))


# Modular cloud compatibility profiles (keeps VIIRS source bundle dependency-minimal)
SOURCE_EXECUTION_PROFILES: Final[dict[str, dict[str, Any]]] = {
    "viirs_coverage": {
        "packages": [f"pkg-{i:02d}" for i in range(4, 32)],
        "cloud_parity_status": "CLOUD_PILOT_VALIDATED",
        "required_secrets": ["EARTHDATA_TOKEN"],
        "extra_dependencies": [],
        "notes": "5/5 real Colab pairs validated (20.58 MiB/s small-pilot rate; no full-archive guarantee).",
    },
    "meteorology": {
        "packages": ["pkg-01"],
        "cloud_parity_status": "REVIEW_REQUIRED_NOT_RUN_CLOUD",
        "required_secrets": ["CDSAPI_KEY"],
        "extra_dependencies": ["cdsapi", "netCDF4"],
        "notes": "Open-Meteo hourly quota + Copernicus CDS v2 queue limits; kept out of VIIRS bundle.",
    },
    "gfs": {
        "packages": ["pkg-02"],
        "cloud_parity_status": "REVIEW_REQUIRED_NOT_RUN_CLOUD",
        "required_secrets": [],
        "extra_dependencies": ["eccodes/cfgrib"],
        "notes": "AWS Open Data anonymous byte-range GRIB2; cloud parity NOT_RUN.",
    },
    "vegetation": {
        "packages": ["pkg-03"],
        "cloud_parity_status": "REVIEW_REQUIRED_NOT_RUN_CLOUD",
        "required_secrets": ["EARTHDATA_TOKEN"],
        "extra_dependencies": ["rasterio"],
        "notes": "VNP13A1 HDF-EOS5 h20v05 streaming; cloud parity NOT_RUN.",
    },
}


class ProgressionScope(StrEnum):
    SINGLE_PACKAGE = "SINGLE_PACKAGE"
    SELECTED_PACKAGES = "SELECTED_PACKAGES"
    SEQUENTIAL_RANGE = "SEQUENTIAL_RANGE"


class ProductionBlockedError(RuntimeError):
    """Raised when production cloud execution is blocked by safety or approval gates."""


class ProductionCheckpointError(RuntimeError):
    """Raised when production checkpoint, journal, or output integrity is compromised."""


class ProductionSessionConflictError(RuntimeError):
    """Raised when another active session holds the single-writer lease."""


class ProductionSessionBudget(Contract):
    """Explicit user-selected session budget plus immutable global/package safety caps."""

    session_max_transfer_bytes: Annotated[
        StrictInt, Field(ge=1, le=PRODUCTION_HARD_MAX_SESSION_BYTES)
    ] = 5 * 1024 * 1024 * 1024  # 5 GiB default validation cap
    session_max_granule_pairs: Annotated[StrictInt, Field(ge=1, le=2000)] = 30
    session_max_wall_seconds: Annotated[
        ScientificNumber, Field(gt=0, le=PRODUCTION_HARD_MAX_SESSION_WALL_SECONDS)
    ] = 1800.0  # 30 minutes default
    package_max_transfer_bytes: Annotated[
        StrictInt, Field(ge=1, le=PRODUCTION_VIIRS_PACKAGE_MAX_BYTES)
    ] = PRODUCTION_VIIRS_PACKAGE_MAX_BYTES
    global_viirs_max_transfer_bytes: Annotated[
        StrictInt, Field(ge=1, le=PRODUCTION_VIIRS_GLOBAL_MAX_BYTES)
    ] = PRODUCTION_VIIRS_GLOBAL_MAX_BYTES
    global_all_max_transfer_bytes: Annotated[
        StrictInt, Field(ge=1, le=PRODUCTION_ALL_GLOBAL_MAX_BYTES)
    ] = PRODUCTION_ALL_GLOBAL_MAX_BYTES
    max_cpu_threads: Annotated[
        StrictInt, Field(ge=1, le=PRODUCTION_HARD_MAX_CPU_THREADS)
    ] = PRODUCTION_HARD_MAX_CPU_THREADS
    max_ram_mib: Annotated[
        ScientificNumber, Field(gt=0, le=PRODUCTION_HARD_MAX_RAM_MIB)
    ] = PRODUCTION_HARD_MAX_RAM_MIB
    max_temp_disk_bytes: Annotated[
        StrictInt, Field(ge=1, le=PRODUCTION_HARD_MAX_TEMP_DISK_BYTES)
    ] = PRODUCTION_HARD_MAX_TEMP_DISK_BYTES
    max_retries_per_granule: Annotated[
        StrictInt, Field(ge=0, le=PRODUCTION_HARD_MAX_RETRIES)
    ] = 2
    single_worker: Literal[True] = True
    cpu_only: Literal[True] = True


class ProductionPackageInventory(Contract):
    """Versioned inventory of real VIIRS pairs belonging to one logical package."""

    schema_version: Literal["afet360.wildfire.production_package_inventory.v1"] = (
        "afet360.wildfire.production_package_inventory.v1"
    )
    package_id: Text
    shard_id: Text
    package_title: Text
    domain: Literal["viirs_coverage"] = "viirs_coverage"
    aoi_reference_sha256: Text = MUGLA_REFERENCE_SHA256
    grid_crs: Literal["EPSG:32635"] = "EPSG:32635"
    processing_algorithm_version: Text = COVERAGE_ALGORITHM_VERSION
    pairs: tuple[RealPilotGranulePair, ...]

    @model_validator(mode="after")
    def validate_package_inventory(self) -> ProductionPackageInventory:
        if self.package_id not in VALID_PACKAGE_IDS:
            raise ValueError(f"Invalid package_id: {self.package_id}")
        if self.aoi_reference_sha256 != MUGLA_REFERENCE_SHA256:
            raise ValueError("aoi_reference_sha256 mismatch with Muğla AOI v1")
        keys = [p.pair_key for p in self.pairs]
        if len(keys) != len(set(keys)):
            raise ValueError("Duplicate pair_key in production package inventory")
        return self


class ProductionSessionConfig(Contract):
    """Explicit, user-approved configuration for one controlled cloud production session."""

    schema_version: Literal["afet360.wildfire.cloud_production_session.v1"] = (
        PRODUCTION_SCHEMA_VERSION
    )
    session_id: Text = Field(
        default_factory=lambda: (
            f"prod-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:8]}"
        )
    )
    source_type: Literal["viirs_coverage", "meteorology", "gfs", "vegetation"] = (
        "viirs_coverage"
    )
    mode: ExecutionMode = ExecutionMode.DRY_RUN
    user_approved_production: bool = False
    progression_scope: ProgressionScope = ProgressionScope.SINGLE_PACKAGE
    selected_package_ids: tuple[Text, ...] = ("pkg-04",)
    resume_existing: bool = True
    budget: ProductionSessionBudget = Field(default_factory=ProductionSessionBudget)
    platform_runtime: CloudPlatform = CloudPlatform.COLAB_FREE

    @model_validator(mode="after")
    def validate_scope(self) -> ProductionSessionConfig:
        if not self.selected_package_ids:
            raise ValueError("At least one package_id must be selected")
        for pid in self.selected_package_ids:
            if pid not in VALID_PACKAGE_IDS:
                raise ValueError(f"Unknown package_id: {pid}")
        if (
            self.progression_scope == ProgressionScope.SINGLE_PACKAGE
            and len(self.selected_package_ids) != 1
        ):
            raise ValueError(
                "SINGLE_PACKAGE progression scope requires exactly one selected_package_id"
            )
        return self


@dataclass(frozen=True)
class PilotReconciliationResult:
    """Summary of safe, non-destructive pilot output reuse into production ledger."""

    reused_pair_keys: tuple[str, ...]
    conflict_pair_keys: tuple[str, ...]
    skipped_unmatched_keys: tuple[str, ...]
    pilot_artifacts_modified: bool = False
    pilot_dir_found: bool = True
    checkpoint_found: bool = True
    diagnostic_reason: str = "OK"

    def to_dict(self) -> dict[str, Any]:
        return {
            "reused_pair_keys": list(self.reused_pair_keys),
            "conflict_pair_keys": list(self.conflict_pair_keys),
            "skipped_unmatched_keys": list(self.skipped_unmatched_keys),
            "pilot_artifacts_modified": self.pilot_artifacts_modified,
            "pilot_dir_found": self.pilot_dir_found,
            "checkpoint_found": self.checkpoint_found,
            "diagnostic_reason": self.diagnostic_reason,
        }


def sync_bundled_inventories(
    *,
    bundled_inventory_dir: Path,
    production_root: Path,
) -> dict[str, Any]:
    """Copy verified bundled `*_inventory.json` files into `production/inventory/` without overwriting mismatches."""
    dest_dir = production_root / "inventory"
    dest_dir.mkdir(parents=True, exist_ok=True)
    installed: list[str] = []
    unchanged: list[str] = []
    conflicts: list[dict[str, str]] = []

    if not bundled_inventory_dir.is_dir():
        return {
            "installed": installed,
            "unchanged": unchanged,
            "conflicts": conflicts,
        }

    for src_file in sorted(bundled_inventory_dir.glob("*_inventory.json")):
        raw = src_file.read_bytes()
        # Validate schema before installing
        ProductionPackageInventory.model_validate(json.loads(raw.decode("utf-8")))
        src_sha = sha256(raw).hexdigest()
        dest_file = dest_dir / src_file.name
        if dest_file.is_file():
            dest_sha = file_sha256(dest_file)
            if dest_sha == src_sha:
                unchanged.append(src_file.name)
            else:
                conflicts.append(
                    {
                        "file": src_file.name,
                        "bundled_sha256": src_sha,
                        "existing_drive_sha256": dest_sha,
                        "action": "NOT_OVERWRITTEN",
                    }
                )
        else:
            dest_file.write_bytes(raw)
            installed.append(src_file.name)

    return {
        "installed": installed,
        "unchanged": unchanged,
        "conflicts": conflicts,
    }


def compute_remaining_inventory(
    *,
    local_viirs_completed: int = LOCAL_JUL2021_COMPLETED_PAIRS,
    cloud_pilot_completed: int = CLOUD_PILOT_MAY2021_COMPLETED_PAIRS,
    production_newly_acquired_seasonal: int = 0,
    production_newly_acquired_control: int = 0,
    production_reused_from_pilot: int = 0,
    local_viirs_gib: float = LOCAL_JUL2021_TRANSFER_GIB,
    cloud_pilot_gib: float = CLOUD_PILOT_MAY2021_TRANSFER_GIB,
    production_new_gib: float = 0.0,
) -> dict[str, Any]:
    """Compute exact remaining Phase 4A inventory using unique pair identities (zero double-counting).

    - Reused pilot pairs in production ledger do NOT double-count against baseline cloud pilot pairs.
    - Control packages (`pkg-30..pkg-31`) decrement ONLY control remaining count, never seasonal.
    - Retry/diagnostic transfer bytes never inflate scientific completion counts.
    """
    unique_seasonal_completed = (
        local_viirs_completed
        + cloud_pilot_completed
        + production_newly_acquired_seasonal
    )
    unique_control_completed = production_newly_acquired_control
    completed_viirs = unique_seasonal_completed + unique_control_completed
    remaining_seasonal = max(0, VIIRS_SEASONAL_TOTAL_PAIRS - unique_seasonal_completed)
    remaining_control = max(0, VIIRS_CONTROL_TOTAL_PAIRS - unique_control_completed)
    remaining_viirs = remaining_seasonal + remaining_control
    remaining_viirs_gib = round(
        max(
            0.0,
            VIIRS_ESTIMATED_TOTAL_GIB
            - local_viirs_gib
            - cloud_pilot_gib
            - production_new_gib,
        ),
        3,
    )
    return {
        "viirs_total_pairs": VIIRS_TOTAL_PAIRS,
        "viirs_seasonal_total_pairs": VIIRS_SEASONAL_TOTAL_PAIRS,
        "viirs_control_total_pairs": VIIRS_CONTROL_TOTAL_PAIRS,
        "viirs_completed_local_jul2021": local_viirs_completed,
        "viirs_completed_cloud_pilot_may2021": cloud_pilot_completed,
        "viirs_reused_from_pilot_in_production": production_reused_from_pilot,
        "viirs_newly_acquired_seasonal_production": production_newly_acquired_seasonal,
        "viirs_newly_acquired_control_production": production_newly_acquired_control,
        "viirs_completed_unique_seasonal": unique_seasonal_completed,
        "viirs_completed_unique_control": unique_control_completed,
        "viirs_completed_total": completed_viirs,
        "viirs_remaining_seasonal_pairs": remaining_seasonal,
        "viirs_remaining_control_pairs": remaining_control,
        "viirs_remaining_total_pairs": remaining_viirs,
        "viirs_estimated_remaining_gib": remaining_viirs_gib,
        "non_viirs_packages": {
            "pkg-01": {
                "domain": "meteorology",
                "status": "IN_PROGRESS_LOCAL",
                "cloud_parity": "REVIEW_REQUIRED_NOT_RUN_CLOUD",
            },
            "pkg-02": {
                "domain": "gfs",
                "completed_days": 6,
                "total_days": 990,
                "remaining_days": 984,
                "estimated_remaining_gib": 13.21,
                "cloud_parity": "REVIEW_REQUIRED_NOT_RUN_CLOUD",
            },
            "pkg-03": {
                "domain": "vegetation",
                "completed_granules": 20,
                "total_granules": 240,
                "remaining_granules": 220,
                "estimated_remaining_gib": 12.67,
                "cloud_parity": "REVIEW_REQUIRED_NOT_RUN_CLOUD",
            },
        },
        "double_counting_prevented": True,
    }


class ProductionDriveStore:
    """Non-POSIX-safe persistent production checkpoint, journal, lease, and progress store.

    Directory structure under `production_root`:
    - inventory/
    - assignments/
    - checkpoints/
    - processed/
    - manifests/
    - exported_bundles/
    - logs/
    """

    SUBDIRS: Final[tuple[str, ...]] = (
        "inventory",
        "assignments",
        "checkpoints",
        "processed",
        "manifests",
        "exported_bundles",
        "logs",
    )

    def __init__(self, production_root: Path) -> None:
        if _is_inside_real_local_archive(production_root):
            raise ProductionBlockedError(
                "Production cloud store must NEVER target real local archive (.local/research/wildfire)."
            )
        self.root = production_root
        for sub in self.SUBDIRS:
            (self.root / sub).mkdir(parents=True, exist_ok=True)
        self.ledger_path = self.root / "checkpoints" / "production_ledger.json"
        self.journal_path = self.root / "checkpoints" / "commit_journal.jsonl"
        self.lease_path = self.root / "assignments" / "active_session_lease.json"
        self.progress_summary_path = self.root / "manifests" / "progress_summary.json"

    def acquire_session_lease(
        self,
        *,
        session_id: str,
        package_ids: tuple[str, ...],
        lease_ttl_seconds: int = 15_000,
    ) -> dict[str, Any]:
        """Enforce single-active-writer policy to prevent concurrent session corruption.

        NOTE: Google Drive mount does not provide distributed POSIX atomic locking.
        Only ONE production notebook session may run at a time; this lease + ownership
        fencing fails closed if a concurrent session is detected.
        """
        now = datetime.now(UTC)
        if self.lease_path.is_file():
            try:
                existing = json.loads(self.lease_path.read_text(encoding="utf-8"))
            except Exception as exc:
                raise ProductionCheckpointError(
                    f"Corrupted session lease file: {exc}"
                ) from exc
            if (
                isinstance(existing, dict)
                and existing.get("active") is True
                and existing.get("session_id") != session_id
            ):
                expires_raw = existing.get("expires_at_utc")
                still_valid = True
                if isinstance(expires_raw, str):
                    try:
                        still_valid = datetime.fromisoformat(expires_raw) > now
                    except ValueError:
                        still_valid = True
                if still_valid:
                    raise ProductionSessionConflictError(
                        f"Active production session lease already held by {existing.get('session_id')} "
                        f"(packages={existing.get('package_ids')}). Single-writer policy blocks concurrent notebooks."
                    )

        lease = {
            "active": True,
            "session_id": session_id,
            "package_ids": list(package_ids),
            "acquired_at_utc": now.isoformat(),
            "heartbeat_at_utc": now.isoformat(),
            "expires_at_utc": (now + timedelta(seconds=lease_ttl_seconds)).isoformat(),
        }
        write_atomic_json(self.lease_path, lease)
        return lease

    def assert_session_lease_held(self, session_id: str) -> dict[str, Any]:
        """Ownership fencing: verify `session_id` still owns the active lease before mutating state."""
        if not self.lease_path.is_file():
            raise ProductionSessionConflictError(
                f"Session lease missing for {session_id}; aborting write (ownership fencing)."
            )
        try:
            existing = json.loads(self.lease_path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise ProductionCheckpointError(f"Corrupted lease file: {exc}") from exc
        if (
            not isinstance(existing, dict)
            or existing.get("active") is not True
            or existing.get("session_id") != session_id
        ):
            raise ProductionSessionConflictError(
                f"Lease ownership lost for {session_id} (current owner={existing.get('session_id') if isinstance(existing, dict) else 'unknown'})."
            )
        return existing

    def renew_session_lease(
        self,
        session_id: str,
        *,
        lease_ttl_seconds: int = 15_000,
    ) -> dict[str, Any]:
        """Heartbeat renewal for long-running sessions (up to 14,400s)."""
        existing = self.assert_session_lease_held(session_id)
        now = datetime.now(UTC)
        existing["heartbeat_at_utc"] = now.isoformat()
        existing["expires_at_utc"] = (
            now + timedelta(seconds=lease_ttl_seconds)
        ).isoformat()
        write_atomic_json(self.lease_path, existing)
        return existing

    def has_active_lease(self, *, excluding_session_id: str | None = None) -> bool:
        if not self.lease_path.is_file():
            return False
        try:
            existing = json.loads(self.lease_path.read_text(encoding="utf-8"))
        except Exception:
            return False
        if not isinstance(existing, dict) or existing.get("active") is not True:
            return False
        if excluding_session_id and existing.get("session_id") == excluding_session_id:
            return False
        expires_raw = existing.get("expires_at_utc")
        if isinstance(expires_raw, str):
            try:
                return datetime.fromisoformat(expires_raw) > datetime.now(UTC)
            except ValueError:
                return True
        return True

    def release_session_lease(self, session_id: str) -> None:
        if not self.lease_path.is_file():
            return
        try:
            existing = json.loads(self.lease_path.read_text(encoding="utf-8"))
        except Exception:
            return
        if isinstance(existing, dict) and existing.get("session_id") == session_id:
            existing["active"] = False
            existing["released_at_utc"] = datetime.now(UTC).isoformat()
            write_atomic_json(self.lease_path, existing)

    def append_journal(self, event: dict[str, Any]) -> None:
        rec = dict(event)
        rec.setdefault("ts_utc", datetime.now(UTC).isoformat())
        with self.journal_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def load_or_init_ledger(self, *, allow_write: bool = True) -> dict[str, Any]:
        if not self.ledger_path.is_file():
            state: dict[str, Any] = {
                "schema_version": "afet360.wildfire.production_ledger.v1",
                "baseline_historical_viirs_transfer_bytes": BASELINE_HISTORICAL_VIIRS_TRANSFER_BYTES,
                "baseline_prior_auth_failure_bytes": CLOUD_PILOT_PRIOR_AUTH_FAILURE_BYTES,
                "baseline_pilot_diagnostic_bytes": CLOUD_PILOT_DIAGNOSTIC_BYTES,
                "global_viirs_transfer_bytes": 0,
                "global_all_transfer_bytes": 0,
                "diagnostic_transfer_bytes": 0,
                "failed_or_retry_transfer_bytes": 0,
                "total_retries": 0,
                "packages": {},
                "last_completed_package": None,
                "last_error": None,
                "updated_at_utc": datetime.now(UTC).isoformat(),
            }
            if allow_write and not self.has_active_lease():
                self.save_ledger(state)
            return state

        try:
            raw = json.loads(self.ledger_path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise ProductionCheckpointError(
                f"Corrupted production ledger JSON: {exc}"
            ) from exc
        if not isinstance(raw, dict) or not isinstance(raw.get("packages"), dict):
            raise ProductionCheckpointError("Malformed production ledger structure")

        raw.setdefault(
            "baseline_historical_viirs_transfer_bytes",
            BASELINE_HISTORICAL_VIIRS_TRANSFER_BYTES,
        )
        raw.setdefault(
            "baseline_prior_auth_failure_bytes", CLOUD_PILOT_PRIOR_AUTH_FAILURE_BYTES
        )
        raw.setdefault("baseline_pilot_diagnostic_bytes", CLOUD_PILOT_DIAGNOSTIC_BYTES)

        # Recover any committed journal entries that crashed before ledger flush
        recovered = self._recover_from_journal(raw)
        self._verify_completed_outputs(raw)
        if recovered > 0 and allow_write:
            self.save_ledger(raw)
        return raw

    def _recover_from_journal(self, ledger: dict[str, Any]) -> int:
        """Replay verified COMMITTED journal records missing from ledger (crash recovery)."""
        if not self.journal_path.is_file():
            return 0
        recovered = 0
        for line in self.journal_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
            except Exception:
                continue
            if not isinstance(ev, dict) or ev.get("event") != "PAIR_COMMITTED":
                continue
            pkg_id = str(ev.get("package_id", ""))
            pkey = str(ev.get("pair_key", ""))
            rel = str(ev.get("output_relative_path", ""))
            exp_sha = str(ev.get("output_sha256", ""))
            if not (pkg_id and pkey and rel and exp_sha):
                continue
            pkg_rec = ledger["packages"].setdefault(
                pkg_id,
                {
                    "package_id": pkg_id,
                    "status": "IN_PROGRESS",
                    "cumulative_transfer_bytes": 0,
                    "failed_or_retry_transfer_bytes": 0,
                    "total_retries": 0,
                    "pair_records": {},
                },
            )
            existing = pkg_rec["pair_records"].get(pkey)
            if existing and existing.get("status") == "COMPLETED":
                continue
            out_file = self.root / rel
            if out_file.is_file() and file_sha256(out_file) == exp_sha:
                tb = int(ev.get("transfer_bytes", 0))
                pkg_rec["pair_records"][pkey] = {
                    "pair_key": pkey,
                    "status": "COMPLETED",
                    "platform": ev.get("platform"),
                    "fire_granule_id": ev.get("fire_granule_id"),
                    "geo_granule_id": ev.get("geo_granule_id"),
                    "fire_sha256": ev.get("fire_sha256"),
                    "geo_sha256": ev.get("geo_sha256"),
                    "source_revision": ev.get("source_revision"),
                    "processing_algorithm_version": ev.get(
                        "processing_algorithm_version", COVERAGE_ALGORITHM_VERSION
                    ),
                    "output_relative_path": rel,
                    "output_sha256": exp_sha,
                    "transfer_bytes": tb,
                    "failed_or_retry_bytes": int(ev.get("failed_or_retry_bytes", 0)),
                    "retry_count": int(ev.get("retry_count", 0)),
                    "recovered_from_journal": True,
                    "recorded_at_utc": ev.get("ts_utc", datetime.now(UTC).isoformat()),
                }
                pkg_rec["cumulative_transfer_bytes"] = (
                    int(pkg_rec.get("cumulative_transfer_bytes", 0)) + tb
                )
                ledger["global_viirs_transfer_bytes"] = (
                    int(ledger.get("global_viirs_transfer_bytes", 0)) + tb
                )
                ledger["global_all_transfer_bytes"] = (
                    int(ledger.get("global_all_transfer_bytes", 0)) + tb
                )
                recovered += 1
        return recovered

    def _verify_completed_outputs(self, ledger: dict[str, Any]) -> None:
        for pkg_id, pkg_rec in ledger.get("packages", {}).items():
            if not isinstance(pkg_rec, dict):
                raise ProductionCheckpointError(f"Invalid package entry: {pkg_id}")
            for pkey, rec in pkg_rec.get("pair_records", {}).items():
                if rec.get("status") != "COMPLETED":
                    continue
                rel = rec.get("output_relative_path")
                exp_sha = rec.get("output_sha256")
                if not rel or not exp_sha:
                    raise ProductionCheckpointError(
                        f"COMPLETED pair {pkg_id}/{pkey} missing output path or checksum"
                    )
                fpath = self.root / str(rel)
                if not fpath.is_file():
                    raise ProductionCheckpointError(
                        f"COMPLETED pair {pkg_id}/{pkey} output missing on disk: {rel}"
                    )
                if file_sha256(fpath) != exp_sha:
                    raise ProductionCheckpointError(
                        f"COMPLETED pair {pkg_id}/{pkey} output SHA-256 mismatch (corrupted)"
                    )

    def save_ledger(
        self, state: dict[str, Any], *, session_id: str | None = None
    ) -> None:
        if session_id is not None:
            self.assert_session_lease_held(session_id)
        state["updated_at_utc"] = datetime.now(UTC).isoformat()
        write_atomic_json(self.ledger_path, state)

    def write_progress_summary(
        self,
        ledger: dict[str, Any],
        *,
        session_status: str,
        resume_eligible: bool,
        allow_write: bool = True,
    ) -> dict[str, Any]:
        unique_reused_pilot: set[str] = set()
        unique_new_seasonal: set[str] = set()
        unique_new_control: set[str] = set()
        pkg_summaries: dict[str, Any] = {}
        for pid, prec in sorted(ledger.get("packages", {}).items()):
            prs = prec.get("pair_records", {})
            c_cnt = 0
            reused_cnt = 0
            new_cnt = 0
            conflict_cnt = 0
            for pkey, r in prs.items():
                st = r.get("status")
                if st == "CONFLICT":
                    conflict_cnt += 1
                    continue
                if st != "COMPLETED":
                    continue
                c_cnt += 1
                if r.get("reused_from_pilot"):
                    reused_cnt += 1
                    unique_reused_pilot.add(pkey)
                else:
                    new_cnt += 1
                    if pid in VIIRS_CONTROL_PACKAGE_IDS:
                        unique_new_control.add(pkey)
                    else:
                        unique_new_seasonal.add(pkey)
            pkg_summaries[pid] = {
                "status": prec.get("status", "IN_PROGRESS"),
                "completed_pairs": c_cnt,
                "reused_from_pilot_pairs": reused_cnt,
                "newly_acquired_pairs": new_cnt,
                "conflict_pairs": conflict_cnt,
                "cumulative_transfer_bytes": int(
                    prec.get("cumulative_transfer_bytes", 0)
                ),
            }

        prod_new_viirs_bytes = int(ledger.get("global_viirs_transfer_bytes", 0))
        baseline_hist_bytes = int(
            ledger.get(
                "baseline_historical_viirs_transfer_bytes",
                BASELINE_HISTORICAL_VIIRS_TRANSFER_BYTES,
            )
        )
        effective_global_viirs_bytes = baseline_hist_bytes + prod_new_viirs_bytes

        inv = compute_remaining_inventory(
            production_newly_acquired_seasonal=len(unique_new_seasonal),
            production_newly_acquired_control=len(unique_new_control),
            production_reused_from_pilot=len(unique_reused_pilot),
            production_new_gib=round(prod_new_viirs_bytes / (1024.0**3), 4),
        )
        summary = {
            "schema_version": "afet360.wildfire.production_progress_summary.v1",
            "updated_at_utc": datetime.now(UTC).isoformat(),
            "last_session_status": session_status,
            "last_completed_package": ledger.get("last_completed_package"),
            "completed_granule_count_reused_pilot": len(unique_reused_pilot),
            "completed_granule_count_newly_acquired_seasonal": len(unique_new_seasonal),
            "completed_granule_count_newly_acquired_control": len(unique_new_control),
            "completed_granule_count_total_viirs": inv["viirs_completed_total"],
            "remaining_granule_count_seasonal": inv["viirs_remaining_seasonal_pairs"],
            "remaining_granule_count_control": inv["viirs_remaining_control_pairs"],
            "remaining_granule_count_viirs": inv["viirs_remaining_total_pairs"],
            "estimated_remaining_gib_viirs": inv["viirs_estimated_remaining_gib"],
            "baseline_historical_viirs_transfer_bytes": baseline_hist_bytes,
            "baseline_prior_auth_failure_bytes": int(
                ledger.get(
                    "baseline_prior_auth_failure_bytes",
                    CLOUD_PILOT_PRIOR_AUTH_FAILURE_BYTES,
                )
            ),
            "baseline_pilot_diagnostic_bytes": int(
                ledger.get(
                    "baseline_pilot_diagnostic_bytes", CLOUD_PILOT_DIAGNOSTIC_BYTES
                )
            ),
            "production_new_viirs_transfer_bytes": prod_new_viirs_bytes,
            "global_viirs_effective_transfer_bytes": effective_global_viirs_bytes,
            "diagnostic_transfer_bytes": int(
                ledger.get("diagnostic_transfer_bytes", 0)
            ),
            "failed_or_retry_transfer_bytes": int(
                ledger.get("failed_or_retry_transfer_bytes", 0)
            ),
            "last_error": ledger.get("last_error"),
            "last_checkpoint_utc": ledger.get("updated_at_utc"),
            "resume_eligible": resume_eligible,
            "packages": pkg_summaries,
        }
        if allow_write:
            write_atomic_json(self.progress_summary_path, summary)
        return summary


def reconcile_pilot_outputs(
    *,
    store: ProductionDriveStore,
    inventory: ProductionPackageInventory,
    pilot_storage_dir: Path,
    session_id: str | None = None,
) -> PilotReconciliationResult:
    """Safely reuse completed real pilot outputs into production without mutating pilot files.

    Verifies pair_key, source_revision, processing_algorithm_version, grid_crs,
    aoi_reference_sha256, and output_sha256. Any mismatch is recorded as an explicit
    CONFLICT state rather than silently overwriting pilot or production artifacts.
    """
    if not pilot_storage_dir.is_dir():
        return PilotReconciliationResult(
            (),
            (),
            (),
            pilot_dir_found=False,
            checkpoint_found=False,
            diagnostic_reason="PILOT_DIR_MISSING",
        )
    ck_path = pilot_storage_dir / "real_pilot_checkpoint.json"
    if not ck_path.is_file():
        ck_path = pilot_storage_dir / "checkpoint_delta.json"
    if not ck_path.is_file():
        return PilotReconciliationResult(
            (),
            (),
            (),
            pilot_dir_found=True,
            checkpoint_found=False,
            diagnostic_reason="CHECKPOINT_MISSING",
        )

    ledger = store.load_or_init_ledger()
    pkg_rec = ledger["packages"].setdefault(
        inventory.package_id,
        {
            "package_id": inventory.package_id,
            "status": "IN_PROGRESS",
            "cumulative_transfer_bytes": 0,
            "failed_or_retry_transfer_bytes": 0,
            "total_retries": 0,
            "pair_records": {},
        },
    )

    pilot_state = json.loads(ck_path.read_text(encoding="utf-8"))
    pilot_records = pilot_state.get("pair_records", {})
    inv_by_key = {p.pair_key: p for p in inventory.pairs}

    reused: list[str] = []
    conflicts: list[str] = []
    unmatched: list[str] = []

    for pkey, prec in sorted(pilot_records.items()):
        if prec.get("status") != "COMPLETED":
            continue
        pair_spec = inv_by_key.get(pkey)
        if pair_spec is None:
            unmatched.append(pkey)
            continue

        existing_prod = pkg_rec["pair_records"].get(pkey)
        if existing_prod and existing_prod.get("status") == "COMPLETED":
            # Idempotent reconciliation: verify revision & checksum match
            if existing_prod.get(
                "source_revision"
            ) == pair_spec.source_revision and existing_prod.get(
                "output_sha256"
            ) == prec.get("output_sha256"):
                reused.append(pkey)
                continue
            pkg_rec["pair_records"][pkey] = {
                **existing_prod,
                "status": "CONFLICT",
                "conflict_reason": "Existing production record conflicts with pilot output checksum/revision",
                "recorded_at_utc": datetime.now(UTC).isoformat(),
            }
            conflicts.append(pkey)
            continue

        rel_src = str(prec.get("output_relative_path", ""))
        src_file = pilot_storage_dir / rel_src
        expected_sha = str(prec.get("output_sha256", ""))
        if not src_file.is_file() or file_sha256(src_file) != expected_sha:
            pkg_rec["pair_records"][pkey] = {
                "pair_key": pkey,
                "status": "CONFLICT",
                "conflict_reason": "Pilot output file missing or SHA-256 mismatch",
                "recorded_at_utc": datetime.now(UTC).isoformat(),
            }
            conflicts.append(pkey)
            continue

        payload = json.loads(src_file.read_text(encoding="utf-8"))
        rev_ok = (
            prec.get("source_revision") == pair_spec.source_revision
            and payload.get("source_revision") == pair_spec.source_revision
        )
        alg_ok = (
            payload.get("processing_algorithm_version") == COVERAGE_ALGORITHM_VERSION
        )
        grid_ok = (
            payload.get("grid_crs") == "EPSG:32635"
            and payload.get("aoi_reference_sha256") == MUGLA_REFERENCE_SHA256
        )
        if not (rev_ok and alg_ok and grid_ok):
            pkg_rec["pair_records"][pkey] = {
                "pair_key": pkey,
                "status": "CONFLICT",
                "conflict_reason": (
                    f"Compatibility mismatch: rev_ok={rev_ok}, alg_ok={alg_ok}, grid_ok={grid_ok}"
                ),
                "source_revision": prec.get("source_revision"),
                "recorded_at_utc": datetime.now(UTC).isoformat(),
            }
            conflicts.append(pkey)
            continue

        # Copy non-destructively into production/processed/<package_id>/
        dest_rel = f"processed/{inventory.package_id}/{pkey}.coverage.json"
        dest_file = store.root / dest_rel
        dest_file.parent.mkdir(parents=True, exist_ok=True)
        dest_file.write_bytes(src_file.read_bytes())
        assert file_sha256(dest_file) == expected_sha

        pkg_rec["pair_records"][pkey] = {
            "pair_key": pkey,
            "status": "COMPLETED",
            "reused_from_pilot": True,
            "platform": pair_spec.platform,
            "fire_granule_id": pair_spec.fire_granule_id,
            "geo_granule_id": pair_spec.geo_granule_id,
            "fire_sha256": prec.get("fire_sha256"),
            "geo_sha256": prec.get("geo_sha256"),
            "source_revision": pair_spec.source_revision,
            "processing_algorithm_version": COVERAGE_ALGORITHM_VERSION,
            "output_relative_path": dest_rel,
            "output_sha256": expected_sha,
            "transfer_bytes": 0,  # Already transferred during pilot; 0 new production transfer
            "failed_or_retry_bytes": 0,
            "retry_count": 0,
            "recorded_at_utc": datetime.now(UTC).isoformat(),
        }
        reused.append(pkey)

    store.save_ledger(ledger, session_id=session_id)
    reason = (
        "REUSED_OK"
        if reused
        else ("CONFLICT_DETECTED" if conflicts else "NO_OVERLAPPING_PAIRS")
    )
    return PilotReconciliationResult(
        reused_pair_keys=tuple(reused),
        conflict_pair_keys=tuple(conflicts),
        skipped_unmatched_keys=tuple(unmatched),
        pilot_artifacts_modified=False,
        pilot_dir_found=True,
        checkpoint_found=True,
        diagnostic_reason=reason,
    )


def run_production_acquisition_session(
    *,
    config: ProductionSessionConfig,
    inventories: tuple[ProductionPackageInventory, ...],
    production_root: Path,
    temp_dir: Path,
    aoi_path: Path,
    bearer_token: str | None = None,
    secret_file: Path | None = None,
    pilot_storage_dir: Path | None = None,
    downloader: DownloaderFn | None = None,
    processor: ProcessorFn | None = None,
    progress_callback: ProgressCallback | None = None,
    stop_requested_fn: Callable[[], bool] | None = None,
    auth_preflight: EarthdataAuthPreflightResult | None = None,
    run_live_auth_preflight: bool = True,
    enforce_pair_admission_control: bool = True,
) -> dict[str, Any]:
    """Execute or resume a bounded, user-approved cloud production acquisition session."""
    if config.mode == ExecutionMode.DRY_RUN:
        inv_summary = compute_remaining_inventory()
        return {
            "status": "DRY_RUN_PLANNED",
            "session_id": config.session_id,
            "mode": config.mode.value,
            "selected_package_ids": list(config.selected_package_ids),
            "progression_scope": config.progression_scope.value,
            "session_budget": config.budget.model_dump(mode="json"),
            "remaining_inventory": inv_summary,
            "real_external_transfer_bytes": 0,
            "negative_label_generation_blocked": True,
        }

    if config.mode == ExecutionMode.APPROVED_REAL_PRODUCTION:
        if not config.user_approved_production:
            raise ProductionBlockedError(
                "APPROVED_REAL_PRODUCTION requires explicit user_approved_production=True."
            )
    elif config.mode != ExecutionMode.SYNTHETIC:
        raise ProductionBlockedError(
            f"Unsupported production runner mode: {config.mode.value}"
        )

    if config.source_type != "viirs_coverage":
        prof = SOURCE_EXECUTION_PROFILES[config.source_type]
        raise ProductionBlockedError(
            f"Source type {config.source_type!r} cloud parity is {prof['cloud_parity_status']}. "
            "Only viirs_coverage is cloud-validated for production execution."
        )

    inv_map = {inv.package_id: inv for inv in inventories}
    ordered_inventories: list[ProductionPackageInventory] = []
    for pid in config.selected_package_ids:
        if pid not in inv_map:
            raise ValueError(f"Missing inventory for selected package_id={pid}")
        ordered_inventories.append(inv_map[pid])

    # Thread bounds
    for env_key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[env_key] = str(config.budget.max_cpu_threads)

    token = normalize_earthdata_token(bearer_token)
    if not token and config.mode == ExecutionMode.APPROVED_REAL_PRODUCTION:
        resolved, _ = resolve_cloud_secrets(
            ("EARTHDATA_TOKEN",), secret_file=secret_file
        )
        token = normalize_earthdata_token(resolved.get("EARTHDATA_TOKEN"))
        if not token:
            raise ProductionBlockedError(
                "EARTHDATA_TOKEN is missing for APPROVED_REAL_PRODUCTION."
            )

    ctx = load_mugla_context(aoi_path=aoi_path, verify_hash=True)
    store = ProductionDriveStore(production_root)
    lease_ttl = max(3600, int(config.budget.session_max_wall_seconds) + 600)
    store.acquire_session_lease(
        session_id=config.session_id,
        package_ids=config.selected_package_ids,
        lease_ttl_seconds=lease_ttl,
    )

    try:
        ledger = store.load_or_init_ledger()
        reconciliation_reports: dict[str, Any] = {}
        if pilot_storage_dir is not None:
            for inv in ordered_inventories:
                rec = reconcile_pilot_outputs(
                    store=store,
                    inventory=inv,
                    pilot_storage_dir=pilot_storage_dir,
                    session_id=config.session_id,
                )
                reconciliation_reports[inv.package_id] = rec.to_dict()
            ledger = store.load_or_init_ledger()

        # Live NASA Earthdata authentication preflight before any real download
        effective_preflight = auth_preflight
        if (
            config.mode == ExecutionMode.APPROVED_REAL_PRODUCTION
            and effective_preflight is None
            and downloader is None
            and run_live_auth_preflight
        ):
            first_pairs = ordered_inventories[0].pairs[:1]
            probe_plan = RealPilotPlan(
                pilot_id=f"{ordered_inventories[0].package_id}-preflight",
                package_id=ordered_inventories[0].package_id,
                package_title=ordered_inventories[0].package_title,
                expected_pair_count=len(first_pairs),
                expected_total_transfer_mb=round(
                    sum(p.fire_size_mb + p.geo_size_mb for p in first_pairs), 3
                ),
                pairs=first_pairs,
            )
            effective_preflight = verify_earthdata_authentication(
                plan=probe_plan,
                bearer_token=token,
                max_probe_bytes=MAX_PREFLIGHT_PROBE_BYTES,
            )

        session_transfer_bytes = 0
        if effective_preflight is not None:
            diag_b = int(effective_preflight.diagnostic_transfer_bytes)
            if diag_b > 0:
                session_transfer_bytes += diag_b
                ledger["diagnostic_transfer_bytes"] = (
                    int(ledger.get("diagnostic_transfer_bytes", 0)) + diag_b
                )
                ledger["global_viirs_transfer_bytes"] = (
                    int(ledger.get("global_viirs_transfer_bytes", 0)) + diag_b
                )
                ledger["global_all_transfer_bytes"] = (
                    int(ledger.get("global_all_transfer_bytes", 0)) + diag_b
                )
                if not effective_preflight.verified:
                    ledger["failed_or_retry_transfer_bytes"] = (
                        int(ledger.get("failed_or_retry_transfer_bytes", 0)) + diag_b
                    )
                    ledger["last_error"] = effective_preflight.error_class
                store.save_ledger(ledger)

            if not effective_preflight.verified:
                prog = store.write_progress_summary(
                    ledger,
                    session_status=effective_preflight.status,
                    resume_eligible=True,
                )
                return {
                    "status": effective_preflight.status,
                    "stop_reason": effective_preflight.error_class
                    or effective_preflight.status,
                    "session_id": config.session_id,
                    "mode": config.mode.value,
                    "session_processed_pairs": 0,
                    "session_transfer_bytes": session_transfer_bytes,
                    "auth_preflight": effective_preflight.to_dict(),
                    "reconciliation": reconciliation_reports,
                    "progress_summary": prog,
                    "negative_label_generation_blocked": True,
                    "outcome_window_completeness": "INCOMPLETE_PARTIAL_BLOCK",
                }

        dl_fn: DownloaderFn = downloader or download_granule_with_accounting
        proc_fn: ProcessorFn = processor or process_real_viirs_pair
        temp_dir.mkdir(parents=True, exist_ok=True)

        run_t0 = time.monotonic()
        session_processed = 0
        session_skipped_resumed = 0
        session_failed = 0
        session_retries = 0
        peak_ram_mib = round(get_process_rss_bytes() / (1024.0 * 1024.0), 2)
        peak_temp_disk_bytes = _dir_size_bytes(temp_dir)
        stop_reason: str | None = None
        progress_events: list[dict[str, Any]] = []
        package_statuses: dict[str, str] = {}

        for inv in ordered_inventories:
            if stop_reason is not None:
                break
            pkg_rec = ledger["packages"].setdefault(
                inv.package_id,
                {
                    "package_id": inv.package_id,
                    "status": "IN_PROGRESS",
                    "cumulative_transfer_bytes": 0,
                    "failed_or_retry_transfer_bytes": 0,
                    "total_retries": 0,
                    "pair_records": {},
                },
            )
            pkg_overflow = False
            for pair in inv.pairs:
                existing = pkg_rec["pair_records"].get(pair.pair_key)
                if existing and existing.get("status") == "COMPLETED":
                    session_skipped_resumed += 1
                    continue
                if existing and existing.get("status") == "CONFLICT":
                    continue

                if stop_requested_fn is not None and stop_requested_fn():
                    stop_reason = "USER_STOP_REQUESTED"
                    break
                if session_processed >= config.budget.session_max_granule_pairs:
                    stop_reason = "SESSION_PAIR_LIMIT_REACHED"
                    break
                if (
                    time.monotonic() - run_t0
                ) >= config.budget.session_max_wall_seconds:
                    stop_reason = "SESSION_TIME_LIMIT_REACHED"
                    break

                sess_rem = (
                    config.budget.session_max_transfer_bytes - session_transfer_bytes
                )
                if sess_rem <= 0:
                    stop_reason = "SESSION_TRANSFER_BUDGET_REACHED"
                    break

                pkg_rem = config.budget.package_max_transfer_bytes - int(
                    pkg_rec["cumulative_transfer_bytes"]
                )
                if pkg_rem <= 0:
                    pkg_overflow = True
                    pkg_rec["status"] = "OVERFLOW_REQUIRES_APPROVAL"
                    store.save_ledger(ledger)
                    break

                baseline_hist = int(
                    ledger.get(
                        "baseline_historical_viirs_transfer_bytes",
                        BASELINE_HISTORICAL_VIIRS_TRANSFER_BYTES,
                    )
                )
                effective_global_viirs = baseline_hist + int(
                    ledger["global_viirs_transfer_bytes"]
                )
                effective_global_all = baseline_hist + int(
                    ledger["global_all_transfer_bytes"]
                )
                glob_viirs_rem = (
                    config.budget.global_viirs_max_transfer_bytes
                    - effective_global_viirs
                )
                glob_all_rem = (
                    config.budget.global_all_max_transfer_bytes - effective_global_all
                )
                if glob_viirs_rem <= 0 or glob_all_rem <= 0:
                    stop_reason = "GLOBAL_BUDGET_REACHED"
                    break

                rss_mib = round(get_process_rss_bytes() / (1024.0 * 1024.0), 2)
                peak_ram_mib = max(peak_ram_mib, rss_mib)
                if rss_mib > config.budget.max_ram_mib:
                    stop_reason = "RAM_BUDGET_EXCEEDED"
                    break

                temp_used = _dir_size_bytes(temp_dir)
                peak_temp_disk_bytes = max(peak_temp_disk_bytes, temp_used)
                if temp_used > config.budget.max_temp_disk_bytes:
                    stop_reason = "TEMP_DISK_BUDGET_EXCEEDED"
                    break

                effective_budget = min(sess_rem, pkg_rem, glob_viirs_rem, glob_all_rem)

                # Pair-level pre-admission control: do NOT start a pair whose conservative
                # estimated size exceeds remaining session/package/global budget.
                if (
                    enforce_pair_admission_control
                    and config.mode == ExecutionMode.APPROVED_REAL_PRODUCTION
                ):
                    est_pair_bytes = estimate_pair_admission_bytes(pair)
                    if est_pair_bytes > effective_budget:
                        if pkg_rem == effective_budget and pkg_rem < est_pair_bytes:
                            pkg_overflow = True
                            pkg_rec["status"] = "OVERFLOW_REQUIRES_APPROVAL"
                            store.save_ledger(ledger, session_id=config.session_id)
                            break
                        if (
                            min(glob_viirs_rem, glob_all_rem) == effective_budget
                            and min(glob_viirs_rem, glob_all_rem) < est_pair_bytes
                        ):
                            stop_reason = "GLOBAL_BUDGET_REACHED"
                            break
                        stop_reason = "STOPPED_BUDGET_BEFORE_NEXT_PAIR"
                        break

                pair_tmp = temp_dir / inv.package_id / pair.pair_key
                pair_tmp.mkdir(parents=True, exist_ok=True)
                fire_tmp = pair_tmp / f"{pair.fire_granule_id}.nc"
                geo_tmp = pair_tmp / f"{pair.geo_granule_id}.nc"

                dl_t0 = time.monotonic()
                fire_res = dl_fn(
                    pair.fire_url,
                    fire_tmp,
                    token or "synthetic_token",
                    effective_budget,
                    config.budget.max_retries_per_granule,
                )
                session_transfer_bytes += fire_res.total_bytes_transferred
                session_retries += fire_res.retry_count
                pkg_rec["cumulative_transfer_bytes"] = (
                    int(pkg_rec["cumulative_transfer_bytes"])
                    + fire_res.total_bytes_transferred
                )
                pkg_rec["failed_or_retry_transfer_bytes"] = (
                    int(pkg_rec["failed_or_retry_transfer_bytes"])
                    + fire_res.failed_or_retry_bytes
                )
                pkg_rec["total_retries"] = (
                    int(pkg_rec["total_retries"]) + fire_res.retry_count
                )
                ledger["global_viirs_transfer_bytes"] = (
                    int(ledger["global_viirs_transfer_bytes"])
                    + fire_res.total_bytes_transferred
                )
                ledger["global_all_transfer_bytes"] = (
                    int(ledger["global_all_transfer_bytes"])
                    + fire_res.total_bytes_transferred
                )
                ledger["failed_or_retry_transfer_bytes"] = (
                    int(ledger["failed_or_retry_transfer_bytes"])
                    + fire_res.failed_or_retry_bytes
                )
                ledger["total_retries"] = (
                    int(ledger["total_retries"]) + fire_res.retry_count
                )

                if fire_res.status != "DOWNLOADED":
                    session_failed += 1
                    err_clean = redact_secrets(
                        fire_res.error_message or fire_res.status
                    )
                    ledger["last_error"] = err_clean
                    pkg_rec["pair_records"][pair.pair_key] = {
                        "pair_key": pair.pair_key,
                        "status": fire_res.status,
                        "transfer_bytes": fire_res.total_bytes_transferred,
                        "failed_or_retry_bytes": fire_res.failed_or_retry_bytes,
                        "retry_count": fire_res.retry_count,
                        "error_status": err_clean,
                        "recorded_at_utc": datetime.now(UTC).isoformat(),
                    }
                    store.save_ledger(ledger)
                    fire_tmp.unlink(missing_ok=True)
                    if fire_res.status in {
                        "BUDGET_EXCEEDED",
                        "FAILED_AUTH",
                        "FAILED_FORBIDDEN",
                    }:
                        stop_reason = fire_res.status
                        break
                    continue

                rem_after_fire = max(
                    0, effective_budget - fire_res.total_bytes_transferred
                )
                geo_res = dl_fn(
                    pair.geo_url,
                    geo_tmp,
                    token or "synthetic_token",
                    rem_after_fire,
                    config.budget.max_retries_per_granule,
                )
                session_transfer_bytes += geo_res.total_bytes_transferred
                session_retries += geo_res.retry_count
                pkg_rec["cumulative_transfer_bytes"] = (
                    int(pkg_rec["cumulative_transfer_bytes"])
                    + geo_res.total_bytes_transferred
                )
                pkg_rec["failed_or_retry_transfer_bytes"] = (
                    int(pkg_rec["failed_or_retry_transfer_bytes"])
                    + geo_res.failed_or_retry_bytes
                )
                pkg_rec["total_retries"] = (
                    int(pkg_rec["total_retries"]) + geo_res.retry_count
                )
                ledger["global_viirs_transfer_bytes"] = (
                    int(ledger["global_viirs_transfer_bytes"])
                    + geo_res.total_bytes_transferred
                )
                ledger["global_all_transfer_bytes"] = (
                    int(ledger["global_all_transfer_bytes"])
                    + geo_res.total_bytes_transferred
                )
                ledger["failed_or_retry_transfer_bytes"] = (
                    int(ledger["failed_or_retry_transfer_bytes"])
                    + geo_res.failed_or_retry_bytes
                )
                ledger["total_retries"] = (
                    int(ledger["total_retries"]) + geo_res.retry_count
                )

                pair_tb = (
                    fire_res.total_bytes_transferred + geo_res.total_bytes_transferred
                )
                pair_fb = fire_res.failed_or_retry_bytes + geo_res.failed_or_retry_bytes
                pair_rt = fire_res.retry_count + geo_res.retry_count

                if geo_res.status != "DOWNLOADED":
                    session_failed += 1
                    err_clean = redact_secrets(geo_res.error_message or geo_res.status)
                    ledger["last_error"] = err_clean
                    pkg_rec["pair_records"][pair.pair_key] = {
                        "pair_key": pair.pair_key,
                        "status": geo_res.status,
                        "transfer_bytes": pair_tb,
                        "failed_or_retry_bytes": pair_fb,
                        "retry_count": pair_rt,
                        "error_status": err_clean,
                        "recorded_at_utc": datetime.now(UTC).isoformat(),
                    }
                    store.save_ledger(ledger)
                    fire_tmp.unlink(missing_ok=True)
                    geo_tmp.unlink(missing_ok=True)
                    if geo_res.status in {
                        "BUDGET_EXCEEDED",
                        "FAILED_AUTH",
                        "FAILED_FORBIDDEN",
                    }:
                        stop_reason = geo_res.status
                        break
                    continue

                dl_elapsed = round(time.monotonic() - dl_t0, 3)
                peak_temp_disk_bytes = max(
                    peak_temp_disk_bytes, _dir_size_bytes(temp_dir)
                )

                proc_t0 = time.monotonic()
                try:
                    sci_output = proc_fn(pair, fire_tmp, geo_tmp, ctx)
                    sci_output["data_origin"] = (
                        DataOrigin.OBSERVED.value
                        if config.mode == ExecutionMode.APPROVED_REAL_PRODUCTION
                        else DataOrigin.SYNTHETIC.value
                    )
                    sci_output["execution_mode"] = config.mode.value
                    sci_output["package_id"] = inv.package_id
                    sci_output["shard_id"] = inv.shard_id
                    sci_output["session_id"] = config.session_id
                    sci_output["negative_label_generation_blocked"] = True
                    out_rel = (
                        f"processed/{inv.package_id}/{pair.pair_key}.coverage.json"
                    )
                    out_path = store.root / out_rel
                    write_atomic_json(out_path, sci_output)
                    out_sha = file_sha256(out_path)
                    proc_elapsed = round(time.monotonic() - proc_t0, 3)

                    # Ownership fencing + lease heartbeat renewal before committing
                    store.renew_session_lease(
                        config.session_id, lease_ttl_seconds=lease_ttl
                    )

                    # Write-ahead journal entry BEFORE ledger flush (crash-resilient)
                    store.append_journal(
                        {
                            "event": "PAIR_COMMITTED",
                            "session_id": config.session_id,
                            "package_id": inv.package_id,
                            "pair_key": pair.pair_key,
                            "platform": pair.platform,
                            "fire_granule_id": pair.fire_granule_id,
                            "geo_granule_id": pair.geo_granule_id,
                            "fire_sha256": fire_res.sha256,
                            "geo_sha256": geo_res.sha256,
                            "source_revision": pair.source_revision,
                            "processing_algorithm_version": COVERAGE_ALGORITHM_VERSION,
                            "output_relative_path": out_rel,
                            "output_sha256": out_sha,
                            "transfer_bytes": pair_tb,
                            "failed_or_retry_bytes": pair_fb,
                            "retry_count": pair_rt,
                        }
                    )

                    pkg_rec["pair_records"][pair.pair_key] = {
                        "pair_key": pair.pair_key,
                        "status": "COMPLETED",
                        "session_id": config.session_id,
                        "reused_from_pilot": False,
                        "platform": pair.platform,
                        "fire_granule_id": pair.fire_granule_id,
                        "geo_granule_id": pair.geo_granule_id,
                        "fire_sha256": fire_res.sha256,
                        "geo_sha256": geo_res.sha256,
                        "source_revision": pair.source_revision,
                        "processing_algorithm_version": COVERAGE_ALGORITHM_VERSION,
                        "output_relative_path": out_rel,
                        "output_sha256": out_sha,
                        "transfer_bytes": pair_tb,
                        "failed_or_retry_bytes": pair_fb,
                        "retry_count": pair_rt,
                        "download_seconds": dl_elapsed,
                        "processing_seconds": proc_elapsed,
                        "recorded_at_utc": datetime.now(UTC).isoformat(),
                    }
                    store.save_ledger(ledger, session_id=config.session_id)
                    session_processed += 1

                    # Delete raw HDF5 ONLY AFTER verified output + journal + ledger commit
                    fire_tmp.unlink(missing_ok=True)
                    geo_tmp.unlink(missing_ok=True)
                    try:
                        pair_tmp.rmdir()
                    except OSError:
                        pass
                except Exception as exc:
                    session_failed += 1
                    err_clean = redact_secrets(
                        f"{type(exc).__name__}: {str(exc)[:180]}"
                    )
                    ledger["last_error"] = err_clean
                    pkg_rec["pair_records"][pair.pair_key] = {
                        "pair_key": pair.pair_key,
                        "status": "FAILED_PROCESSING",
                        "transfer_bytes": pair_tb,
                        "failed_or_retry_bytes": pair_fb,
                        "retry_count": pair_rt,
                        "error_status": err_clean,
                        "recorded_at_utc": datetime.now(UTC).isoformat(),
                    }
                    store.save_ledger(ledger)
                    fire_tmp.unlink(missing_ok=True)
                    geo_tmp.unlink(missing_ok=True)
                    continue

                rss_now = round(get_process_rss_bytes() / (1024.0 * 1024.0), 2)
                peak_ram_mib = max(peak_ram_mib, rss_now)
                pkg_done = sum(
                    1
                    for r in pkg_rec["pair_records"].values()
                    if r.get("status") == "COMPLETED"
                )
                pkg_rem_cnt = max(0, len(inv.pairs) - pkg_done)
                unique_new_prod_keys = {
                    pkey
                    for p in ledger["packages"].values()
                    for pkey, r in p["pair_records"].items()
                    if r.get("status") == "COMPLETED" and not r.get("reused_from_pilot")
                }
                overall_done = (
                    LOCAL_JUL2021_COMPLETED_PAIRS
                    + CLOUD_PILOT_MAY2021_COMPLETED_PAIRS
                    + len(unique_new_prod_keys)
                )
                ev = {
                    "package_id": inv.package_id,
                    "pair_key": pair.pair_key,
                    "completed_pairs_in_package": pkg_done,
                    "remaining_pairs_in_package": pkg_rem_cnt,
                    "package_pct": round(100.0 * pkg_done / max(1, len(inv.pairs)), 2),
                    "overall_inventory_pct": round(
                        100.0 * overall_done / VIIRS_TOTAL_PAIRS, 4
                    ),
                    "session_transfer_mib": round(
                        session_transfer_bytes / (1024.0 * 1024.0), 3
                    ),
                    "package_cumulative_transfer_mib": round(
                        int(pkg_rec["cumulative_transfer_bytes"]) / (1024.0 * 1024.0), 3
                    ),
                    "global_cumulative_transfer_gib": round(
                        int(ledger["global_viirs_transfer_bytes"]) / (1024.0**3), 4
                    ),
                    "throughput_mib_s": round(
                        (pair_tb / (1024.0 * 1024.0)) / max(0.001, dl_elapsed), 3
                    ),
                    "processing_seconds": proc_elapsed,
                    "elapsed_session_seconds": round(time.monotonic() - run_t0, 3),
                    "remaining_session_budget_mib": round(
                        max(
                            0,
                            config.budget.session_max_transfer_bytes
                            - session_transfer_bytes,
                        )
                        / (1024.0 * 1024.0),
                        3,
                    ),
                    "peak_ram_mib": peak_ram_mib,
                    "temp_disk_mib": round(
                        _dir_size_bytes(temp_dir) / (1024.0 * 1024.0), 3
                    ),
                    "persistent_output_kib": round(
                        _dir_size_bytes(store.root / "processed") / 1024.0, 2
                    ),
                    "checkpoint_status": "COMMITTED",
                }
                progress_events.append(ev)
                if progress_callback is not None:
                    progress_callback(ev)

            # Evaluate package completion status distinctly from session status
            done_in_pkg = sum(
                1
                for r in pkg_rec["pair_records"].values()
                if r.get("status") == "COMPLETED"
            )
            has_conflict = any(
                r.get("status") == "CONFLICT" for r in pkg_rec["pair_records"].values()
            )
            if has_conflict:
                pkg_rec["status"] = "CONFLICT"
            elif pkg_overflow:
                pkg_rec["status"] = "OVERFLOW_REQUIRES_APPROVAL"
            elif done_in_pkg == len(inv.pairs):
                pkg_rec["status"] = "COMPLETED"
                ledger["last_completed_package"] = inv.package_id
            else:
                pkg_rec["status"] = "IN_PROGRESS"
            package_statuses[inv.package_id] = str(pkg_rec["status"])
            store.save_ledger(ledger)

        # Determine honest session-level status
        all_pkgs_done = all(
            package_statuses.get(inv.package_id) == "COMPLETED"
            for inv in ordered_inventories
        )
        if stop_reason in {"FAILED_AUTH", "FAILED_FORBIDDEN"}:
            session_status = stop_reason
        elif stop_reason == "SESSION_TIME_LIMIT_REACHED":
            session_status = "STOPPED_TIME_LIMIT"
        elif stop_reason in {
            "SESSION_TRANSFER_BUDGET_REACHED",
            "STOPPED_BUDGET_BEFORE_NEXT_PAIR",
            "SESSION_PAIR_LIMIT_REACHED",
            "GLOBAL_BUDGET_REACHED",
            "BUDGET_EXCEEDED",
            "RAM_BUDGET_EXCEEDED",
            "TEMP_DISK_BUDGET_EXCEEDED",
        }:
            session_status = "STOPPED_BUDGET"
        elif stop_reason == "USER_STOP_REQUESTED":
            session_status = "STOPPED_USER_REQUEST"
        elif all_pkgs_done:
            session_status = "COMPLETED"
        elif any(
            st == "OVERFLOW_REQUIRES_APPROVAL" for st in package_statuses.values()
        ):
            session_status = "STOPPED_PACKAGE_OVERFLOW"
        else:
            session_status = "PARTIAL"

        prog_summary = store.write_progress_summary(
            ledger,
            session_status=session_status,
            resume_eligible=not all_pkgs_done,
        )
        return {
            "status": session_status,
            "stop_reason": stop_reason,
            "session_id": config.session_id,
            "mode": config.mode.value,
            "progression_scope": config.progression_scope.value,
            "package_statuses": package_statuses,
            "session_processed_pairs": session_processed,
            "session_skipped_resumed": session_skipped_resumed,
            "session_failed_pairs": session_failed,
            "session_retries": session_retries,
            "session_transfer_bytes": session_transfer_bytes,
            "session_transfer_mib": round(
                session_transfer_bytes / (1024.0 * 1024.0), 3
            ),
            "global_viirs_transfer_bytes": int(ledger["global_viirs_transfer_bytes"]),
            "wall_seconds": round(time.monotonic() - run_t0, 3),
            "peak_ram_mib": peak_ram_mib,
            "peak_temp_disk_mib": round(peak_temp_disk_bytes / (1024.0 * 1024.0), 3),
            "temp_raw_files_remaining": sum(
                1 for p in temp_dir.rglob("*") if p.is_file()
            ),
            "reconciliation": reconciliation_reports,
            "progress_events": progress_events,
            "progress_summary": prog_summary,
            "full_archive_eta_guaranteed": False,
            "negative_label_generation_blocked": True,
            "outcome_window_completeness": "INCOMPLETE_PARTIAL_BLOCK",
        }
    finally:
        store.release_session_lease(config.session_id)


def export_production_bundle(
    *,
    store: ProductionDriveStore,
    package_id: str,
    shard_id: str,
    output_zip: Path,
    export_scope: Literal["PACKAGE_CUMULATIVE", "SESSION_ONLY"] = "PACKAGE_CUMULATIVE",
    session_id_filter: str | None = None,
    platform_runtime: CloudPlatform = CloudPlatform.COLAB_FREE,
    benchmark_report: dict[str, Any] | None = None,
) -> tuple[Path, Path, CloudBundleManifest]:
    """Export completed package/session outputs into a security-verified ZIP + .sha256.

    Derives `data_origin` strictly from persisted output provenance (NEVER from caller mode)
    and fails closed if OBSERVED and SYNTHETIC outputs are mixed in the same bundle.
    """
    ledger = store.load_or_init_ledger(allow_write=False)
    pkg_rec = ledger.get("packages", {}).get(package_id)
    if not isinstance(pkg_rec, dict):
        raise ValueError(f"Package {package_id} not found in production ledger")

    completed = [
        rec
        for rec in pkg_rec.get("pair_records", {}).values()
        if rec.get("status") == "COMPLETED"
        and (
            export_scope == "PACKAGE_CUMULATIVE"
            or (
                session_id_filter is not None
                and rec.get("session_id") == session_id_filter
            )
        )
    ]
    if not completed:
        raise ValueError(
            f"No COMPLETED pairs available for {package_id} (scope={export_scope}) to export"
        )

    output_zip.parent.mkdir(parents=True, exist_ok=True)
    # Clean up any leftover .tmp from a previously interrupted export
    tmp_zip = output_zip.with_suffix(output_zip.suffix + ".tmp")
    tmp_zip.unlink(missing_ok=True)

    bundle_id = (
        f"prod-{package_id}-{shard_id}-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}"
    )
    file_entries: dict[str, bytes] = {}
    granule_manifest_items: list[dict[str, Any]] = []
    provenance_items: list[dict[str, Any]] = []
    observed_origins: set[str] = set()

    for rec in sorted(completed, key=lambda r: str(r["pair_key"])):
        rel = str(rec["output_relative_path"])
        fpath = store.root / rel
        if not fpath.is_file():
            raise FileNotFoundError(f"Missing processed output file: {rel}")
        raw_bytes = fpath.read_bytes()
        parsed = json.loads(raw_bytes.decode("utf-8"))
        origin_val = str(parsed.get("data_origin", "")).strip().upper()
        if origin_val not in {DataOrigin.OBSERVED.value, DataOrigin.SYNTHETIC.value}:
            raise ValueError(
                f"Persisted output {rel} has missing or invalid data_origin={origin_val!r}"
            )
        observed_origins.add(origin_val)
        file_entries[rel] = raw_bytes
        granule_manifest_items.append(
            {
                "pair_key": rec["pair_key"],
                "platform": rec.get("platform"),
                "fire_granule_id": rec.get("fire_granule_id"),
                "geo_granule_id": rec.get("geo_granule_id"),
                "fire_sha256": rec.get("fire_sha256"),
                "geo_sha256": rec.get("geo_sha256"),
                "source_revision": rec.get("source_revision"),
                "data_origin": origin_val,
                "reused_from_pilot": bool(rec.get("reused_from_pilot", False)),
                "output_relative_path": rel,
                "output_sha256": rec.get("output_sha256"),
            }
        )
        provenance_items.append(
            {
                "pair_key": rec["pair_key"],
                "data_origin": origin_val,
                "revision_id": parsed.get("revision_id"),
                "provenance_id": parsed.get("provenance_id"),
                "processing_algorithm_version": parsed.get(
                    "processing_algorithm_version", COVERAGE_ALGORITHM_VERSION
                ),
                "aoi_reference_sha256": parsed.get("aoi_reference_sha256"),
                "grid_crs": parsed.get("grid_crs"),
            }
        )

    if len(observed_origins) != 1:
        raise ValueError(
            f"Refusing mixed OBSERVED and SYNTHETIC records in one production bundle: {sorted(observed_origins)}"
        )
    derived_origin = DataOrigin(next(iter(observed_origins)))

    quality_summary = {
        "package_id": package_id,
        "shard_id": shard_id,
        "export_scope": export_scope,
        "data_origin": derived_origin.value,
        "completed_pairs": len(completed),
        "reused_from_pilot_count": sum(
            1 for r in completed if r.get("reused_from_pilot")
        ),
        "grid_crs": "EPSG:32635",
        "primary_cells": 229,
        "sensitivity_cells": 813,
        "negative_label_generation_blocked": True,
        "outcome_window_completeness": "INCOMPLETE_PARTIAL_BLOCK",
    }
    transfer_accounting = {
        "package_id": package_id,
        "shard_id": shard_id,
        "package_cumulative_transfer_bytes": int(
            pkg_rec.get("cumulative_transfer_bytes", 0)
        ),
        "global_viirs_transfer_bytes": int(
            ledger.get("global_viirs_transfer_bytes", 0)
        ),
        "diagnostic_transfer_bytes": int(ledger.get("diagnostic_transfer_bytes", 0)),
        "failed_or_retry_transfer_bytes": int(
            pkg_rec.get("failed_or_retry_transfer_bytes", 0)
        ),
        "total_retries": int(pkg_rec.get("total_retries", 0)),
        "within_package_50gib_cap": int(pkg_rec.get("cumulative_transfer_bytes", 0))
        <= PRODUCTION_VIIRS_PACKAGE_MAX_BYTES,
    }
    bm_clean = json.loads(
        redact_secrets(
            json.dumps(
                benchmark_report
                or {"package_id": package_id, "completed_pairs": len(completed)},
                ensure_ascii=False,
            )
        )
    )

    file_entries["granule_manifest.json"] = (
        json.dumps(granule_manifest_items, indent=2, ensure_ascii=False) + "\n"
    ).encode("utf-8")
    file_entries["provenance.json"] = (
        json.dumps(provenance_items, indent=2, ensure_ascii=False) + "\n"
    ).encode("utf-8")
    file_entries["scientific_quality_summary.json"] = (
        json.dumps(quality_summary, indent=2, ensure_ascii=False) + "\n"
    ).encode("utf-8")
    file_entries["transfer_accounting.json"] = (
        json.dumps(transfer_accounting, indent=2, ensure_ascii=False) + "\n"
    ).encode("utf-8")
    file_entries["checkpoint_delta.json"] = (
        json.dumps(pkg_rec, indent=2, ensure_ascii=False) + "\n"
    ).encode("utf-8")
    file_entries["benchmark_report.json"] = (
        json.dumps(bm_clean, indent=2, ensure_ascii=False) + "\n"
    ).encode("utf-8")

    file_checksums = {
        rel: sha256(data).hexdigest() for rel, data in sorted(file_entries.items())
    }
    checksums_txt = (
        "\n".join(f"{digest}  {rel}" for rel, digest in sorted(file_checksums.items()))
        + "\n"
    )
    file_entries["checksums.sha256"] = checksums_txt.encode("utf-8")
    file_checksums["checksums.sha256"] = sha256(
        file_entries["checksums.sha256"]
    ).hexdigest()

    revisions = tuple(
        sorted({str(r.get("source_revision") or "unknown") for r in completed})
    )
    manifest = CloudBundleManifest(
        bundle_id=bundle_id,
        bundle_version=CLOUD_BUNDLE_SCHEMA_VERSION,
        package_id=package_id,
        shard_id=shard_id,
        domain="viirs_coverage",
        data_origin=derived_origin,
        source_commit=f"cloud-production-{platform_runtime.value.lower()}",
        processing_version=COVERAGE_ALGORITHM_VERSION,
        created_at_utc=datetime.now(UTC),
        item_count=len(completed),
        total_uncompressed_bytes=sum(len(b) for b in file_entries.values()),
        source_revisions=revisions,
        files=file_checksums,
    )

    with zipfile.ZipFile(tmp_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "bundle_manifest.json",
            json.dumps(manifest.model_dump(mode="json"), indent=2) + "\n",
        )
        for rel, data in sorted(file_entries.items()):
            zf.writestr(rel, data)
    tmp_zip.replace(output_zip)

    validate_and_inspect_bundle_zip(output_zip)
    zip_sha = sha256(output_zip.read_bytes()).hexdigest()
    sha_path = output_zip.with_suffix(output_zip.suffix + ".sha256")
    sha_path.write_text(f"{zip_sha}  {output_zip.name}\n", encoding="utf-8")
    return output_zip, sha_path, manifest
