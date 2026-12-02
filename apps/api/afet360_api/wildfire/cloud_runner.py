"""Portable cross-platform cloud acquisition runner, storage adapters, checkpoint, bundle export & local import.

Design guarantees:
- Platform-independent Python (POSIX / Windows); zero PowerShell or Windows-only flags.
- Reuses canonical Phase 4A 31-package plan (`package_runner.build_package_plan`) and
  scientific outcome-window continuity (`coverage_streaming.evaluate_outcome_window_continuity`).
- Default execution mode is DRY_RUN or SYNTHETIC; real acquisition fails closed unless
  explicitly approved (`user_approved=True`) and strictly within pilot budgets.
- Never auto-starts the next shard or next package.
- Never writes raw HDF5/NetCDF into export bundles; never writes into real local archive
  unless `allow_real_archive=True` (default False).
- Negative training label generation remains strictly blocked (`negative_label_generation_blocked=True`).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import time
from typing import Any, Literal
import zipfile

from afet360_api.science.common import DataOrigin

from .cloud_contracts import (
    CLOUD_BUNDLE_SCHEMA_VERSION,
    CLOUD_PROCESSING_VERSION,
    DEFAULT_MAX_BUNDLE_BYTES,
    AssignmentRecord,
    BundleImportReport,
    CloudBundleManifest,
    CloudPlatform,
    ExecutionMode,
    GranuleCheckpointEntry,
    GranuleCompletionStatus,
    ShardBudget,
    ShardSpec,
    StorageBackendKind,
)
from .cloud_security import (
    BundleSecurityError,
    redact_secrets,
    validate_and_inspect_bundle_zip,
)
from .coverage_streaming import evaluate_outcome_window_continuity
from .package_runner import PackageSpec, build_package_plan


class RealCloudAcquisitionBlockedError(RuntimeError):
    """Raised when real external cloud acquisition is attempted without explicit approval and pilot budgets."""


class AssignmentConflictError(RuntimeError):
    """Raised when two runtimes/sessions attempt to claim the same package shard or granule item."""


class CloudBudgetExceededError(RuntimeError):
    """Raised when temp disk or package hard cap prevents starting the next item."""


# ---------------------------------------------------------------------------
# Atomic Cross-Platform File Persistence Helpers (POSIX & Windows)
# ---------------------------------------------------------------------------


def atomic_write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f"{path.suffix}.{os.getpid()}.tmp")
    with tmp.open("wb") as fh:
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


def atomic_write_json(path: Path, payload: Any) -> str:
    raw = json.dumps(payload, indent=2, sort_keys=True).encode("utf-8")
    atomic_write_bytes(path, raw)
    return sha256(raw).hexdigest()


# ---------------------------------------------------------------------------
# Decoupled Persistent Storage Adapters
# ---------------------------------------------------------------------------


class StorageAdapter(ABC):
    """Decoupled persistent storage interface (never embeds scientific logic)."""

    kind: StorageBackendKind

    @abstractmethod
    def write_bytes(self, relative_posix_path: str, data: bytes) -> Path: ...

    @abstractmethod
    def read_bytes(self, relative_posix_path: str) -> bytes: ...

    @abstractmethod
    def exists(self, relative_posix_path: str) -> bool: ...

    @abstractmethod
    def root_dir(self) -> Path: ...


class LocalFilesystemAdapter(StorageAdapter):
    kind = StorageBackendKind.LOCAL_FILESYSTEM

    def __init__(self, base_dir: Path) -> None:
        self._root = base_dir.resolve()
        self._root.mkdir(parents=True, exist_ok=True)

    def _resolve(self, relative_posix_path: str) -> Path:
        clean = relative_posix_path.replace("\\", "/").lstrip("/")
        if ".." in clean.split("/"):
            raise ValueError(
                f"Path traversal rejected in storage adapter: {relative_posix_path}"
            )
        target = (self._root / clean).resolve()
        if self._root not in target.parents and target != self._root:
            raise ValueError(f"Escaped storage root: {relative_posix_path}")
        return target

    def write_bytes(self, relative_posix_path: str, data: bytes) -> Path:
        target = self._resolve(relative_posix_path)
        atomic_write_bytes(target, data)
        return target

    def read_bytes(self, relative_posix_path: str) -> bytes:
        return self._resolve(relative_posix_path).read_bytes()

    def exists(self, relative_posix_path: str) -> bool:
        return self._resolve(relative_posix_path).is_file()

    def root_dir(self) -> Path:
        return self._root


class GoogleDriveAdapter(LocalFilesystemAdapter):
    """Persists ONLY small processed outputs, manifests, checkpoints, and logs to Drive mount."""

    kind = StorageBackendKind.GOOGLE_DRIVE

    def __init__(self, drive_subdir: Path) -> None:
        super().__init__(drive_subdir)


class KaggleOutputAdapter(LocalFilesystemAdapter):
    """Persists processed outputs under `/kaggle/working` (<= 20 GiB cap)."""

    kind = StorageBackendKind.KAGGLE_OUTPUT

    def __init__(self, working_dir: Path) -> None:
        super().__init__(working_dir)


class ZipBundleAdapter(LocalFilesystemAdapter):
    """Stages exportable bundle artifacts for user-downloadable ZIP packaging."""

    kind = StorageBackendKind.ZIP_BUNDLE

    def __init__(self, staging_dir: Path) -> None:
        super().__init__(staging_dir)


# ---------------------------------------------------------------------------
# Atomic Persistent Checkpoint Store & Single-Authority Assignment Ledger
# ---------------------------------------------------------------------------


class CloudCheckpointStore:
    """Atomic per-granule-pair persistent checkpoint surviving cloud runtime restarts."""

    def __init__(
        self,
        storage: StorageAdapter,
        rel_path: str = "checkpoints/cloud_checkpoint.json",
    ) -> None:
        self._storage = storage
        self._rel_path = rel_path
        self._entries: dict[str, GranuleCheckpointEntry] = {}
        self._load()

    def _load(self) -> None:
        if not self._storage.exists(self._rel_path):
            return
        raw = json.loads(self._storage.read_bytes(self._rel_path).decode("utf-8"))
        self._entries = {
            k: GranuleCheckpointEntry.model_validate(v)
            for k, v in raw.get("entries", {}).items()
        }

    def _save(self) -> str:
        payload = {
            "checkpoint_version": CLOUD_PROCESSING_VERSION,
            "updated_at_utc": datetime.now(UTC).isoformat(),
            "entry_count": len(self._entries),
            "entries": {
                k: v.model_dump(mode="json") for k, v in sorted(self._entries.items())
            },
        }
        raw = json.dumps(payload, indent=2, sort_keys=True).encode("utf-8")
        self._storage.write_bytes(self._rel_path, raw)
        return sha256(raw).hexdigest()

    def is_completed(self, granule_identity: str) -> bool:
        entry = self._entries.get(granule_identity)
        return (
            entry is not None
            and entry.completion_status == GranuleCompletionStatus.COMPLETED
        )

    def get(self, granule_identity: str) -> GranuleCheckpointEntry | None:
        return self._entries.get(granule_identity)

    def record(self, entry: GranuleCheckpointEntry) -> str:
        self._entries[entry.granule_identity] = entry
        return self._save()

    def entries_for_shard(
        self, package_id: str, shard_id: str
    ) -> list[GranuleCheckpointEntry]:
        return [
            e
            for e in self._entries.values()
            if e.package_id == package_id and e.shard_id == shard_id
        ]

    def all_entries(self) -> dict[str, GranuleCheckpointEntry]:
        return dict(self._entries)


class PackageAssignmentLedger:
    """Single-authority assignment ledger preventing local vs cloud concurrent item overlap."""

    def __init__(self, ledger_path: Path) -> None:
        self._path = ledger_path.resolve()
        self._assignments: dict[str, AssignmentRecord] = {}
        self._load()

    def _load(self) -> None:
        if not self._path.is_file():
            return
        raw = json.loads(self._path.read_text(encoding="utf-8"))
        self._assignments = {
            k: AssignmentRecord.model_validate(v)
            for k, v in raw.get("assignments", {}).items()
        }

    def _save(self) -> None:
        payload = {
            "ledger_version": "wf-4a-cloud-assignment.v1",
            "updated_at_utc": datetime.now(UTC).isoformat(),
            "assignments": {
                k: v.model_dump(mode="json")
                for k, v in sorted(self._assignments.items())
            },
        }
        atomic_write_json(self._path, payload)

    def claim_shard(
        self,
        *,
        shard: ShardSpec,
        owner_runtime: CloudPlatform,
        owner_session_id: str,
    ) -> AssignmentRecord:
        self._load()
        requested_items = set(shard.item_ids)
        for existing in self._assignments.values():
            if existing.status != "ASSIGNED":
                continue
            if (
                existing.package_id == shard.package_id
                and existing.shard_id == shard.shard_id
                and existing.owner_session_id == owner_session_id
            ):
                return existing
            overlap = requested_items.intersection(existing.item_ids)
            if overlap or (
                existing.package_id == shard.package_id
                and existing.shard_id == shard.shard_id
            ):
                raise AssignmentConflictError(
                    f"Concurrent assignment conflict on {shard.package_id}/{shard.shard_id}: "
                    f"already assigned to {existing.owner_runtime.value} session {existing.owner_session_id} "
                    f"(overlapping items={len(overlap)})."
                )
        now = datetime.now(UTC)
        aid = f"assign:{shard.package_id}:{shard.shard_id}:{owner_session_id}"
        rec = AssignmentRecord(
            assignment_id=aid,
            package_id=shard.package_id,
            shard_id=shard.shard_id,
            owner_runtime=owner_runtime,
            owner_session_id=owner_session_id,
            item_ids=shard.item_ids,
            status="ASSIGNED",
            assigned_at_utc=now,
            updated_at_utc=now,
        )
        self._assignments[aid] = rec
        self._save()
        return rec

    def complete_assignment(self, assignment_id: str) -> AssignmentRecord:
        self._load()
        rec = self._assignments[assignment_id]
        updated = rec.model_copy(
            update={"status": "COMPLETED", "updated_at_utc": datetime.now(UTC)}
        )
        self._assignments[assignment_id] = updated
        self._save()
        return updated


# ---------------------------------------------------------------------------
# Package -> Versioned Execution Shard Planner (Preserves 31 Packages & 50 GiB Cap)
# ---------------------------------------------------------------------------


def _map_domain(
    spec: PackageSpec,
) -> Literal["meteorology", "gfs", "vegetation", "viirs_coverage"]:
    if spec.package_id == "pkg-01":
        return "meteorology"
    if spec.package_id == "pkg-02":
        return "gfs"
    if spec.package_id == "pkg-03":
        return "vegetation"
    return "viirs_coverage"


def plan_package_shards(
    package_id: str,
    *,
    budget: ShardBudget | None = None,
    data_origin: DataOrigin = DataOrigin.SYNTHETIC,
) -> list[ShardSpec]:
    """Deterministically partition a logical Phase 4A package into resumable cloud shards."""
    b = budget or ShardBudget()
    plan_by_id = {p.package_id: p for p in build_package_plan()}
    if package_id not in plan_by_id:
        raise ValueError(f"Unknown Phase 4A package_id: {package_id}")
    pkg = plan_by_id[package_id]
    domain = _map_domain(pkg)
    total_items = max(1, pkg.target_items)
    est_bytes_per_item = int((pkg.estimated_transfer_gib * (1024**3)) / total_items)
    items_by_transfer = (
        max(1, b.max_transfer_bytes // max(1, est_bytes_per_item))
        if est_bytes_per_item > 0
        else b.max_granule_pairs
    )
    shard_size = max(1, min(b.max_granule_pairs, items_by_transfer))
    total_shards = int(math.ceil(total_items / shard_size))

    shards: list[ShardSpec] = []
    for idx in range(total_shards):
        start_i = idx * shard_size + 1
        end_i = min(total_items, (idx + 1) * shard_size)
        item_ids = tuple(
            f"{package_id}:item-{n:04d}" for n in range(start_i, end_i + 1)
        )
        shards.append(
            ShardSpec(
                package_id=package_id,
                shard_id=f"{package_id}-s{idx + 1:03d}",
                shard_index=idx + 1,
                total_shards_in_package=total_shards,
                domain=domain,
                item_ids=item_ids,
                estimated_transfer_bytes=len(item_ids) * est_bytes_per_item,
                budget=b,
                data_origin=data_origin,
            )
        )
    return shards


# ---------------------------------------------------------------------------
# Synthetic Cloud Fixture (All 14 Scenarios from Section 34 + Scientific Parity)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class SyntheticCloudGranuleItem:
    granule_identity: str
    source_revision: str
    transfer_bytes: int
    raw_temp_bytes: int
    observed_at_utc: datetime
    clear_land_pixels: int
    cloud_pixels: int
    water_pixels: int
    fire_pixels: int
    bowtie_pixels: int
    coverage_status: Literal["SUFFICIENT", "UNKNOWN", "INSUFFICIENT", "NO_OPPORTUNITY"]
    fault_mode: Literal[
        "NONE",
        "INTERRUPTED_DOWNLOAD",
        "INTERRUPTED_PROCESSING",
        "TEMP_DISK_EXHAUSTION",
    ] = "NONE"


def generate_synthetic_cloud_fixture(
    *,
    package_id: str = "pkg-04",
    shard_id: str = "pkg-04-s001",
    seed: int = 2026,
) -> tuple[ShardSpec, list[SyntheticCloudGranuleItem]]:
    """Deterministic synthetic cloud shard fixture preserving 229/813 grid & 24/48/72h semantics."""
    t0 = datetime(2022, 7, 15, 1, 0, tzinfo=UTC)
    items = [
        SyntheticCloudGranuleItem(
            granule_identity=f"{package_id}:syn-pair-{i:03d}",
            source_revision=f"rev-viirs-syn-{seed}-{i:03d}",
            transfer_bytes=120 * 1024 * 1024,  # 120 MiB simulated pair
            raw_temp_bytes=120 * 1024 * 1024,
            observed_at_utc=t0 + timedelta(hours=12 * (i - 1)),
            clear_land_pixels=46306 if i != 4 else 18,
            cloud_pixels=0 if i != 3 else 32000,
            water_pixels=24446,
            fire_pixels=50 if i == 1 else 0,
            bowtie_pixels=23530,
            coverage_status=(
                "UNKNOWN" if i == 3 else "INSUFFICIENT" if i == 4 else "SUFFICIENT"
            ),
            fault_mode="NONE",
        )
        for i in range(1, 7)
    ]
    shard = ShardSpec(
        package_id=package_id,
        shard_id=shard_id,
        shard_index=1,
        total_shards_in_package=30,
        domain="viirs_coverage",
        item_ids=tuple(it.granule_identity for it in items),
        estimated_transfer_bytes=sum(it.transfer_bytes for it in items),
        budget=ShardBudget(),
        data_origin=DataOrigin.SYNTHETIC,
    )
    return shard, items


def compute_portable_scientific_coverage_record(
    item: SyntheticCloudGranuleItem,
    *,
    all_primary_cell_keys: list[str] | None = None,
    planned_pairs_in_block: int = 14,
    completed_pairs_in_block: int = 6,
) -> dict[str, Any]:
    """Compute processed coverage record using the EXACT local `coverage_streaming` continuity logic."""
    cell_keys = all_primary_cell_keys or [f"mugla-10km-{k:03d}" for k in range(1, 230)]
    valid_pixels = item.clear_land_pixels + item.fire_pixels
    low_pixel_rejected = valid_pixels < 30
    land_sky_total = valid_pixels + item.cloud_pixels
    opp_frac = round(valid_pixels / land_sky_total, 6) if land_sky_total > 0 else 0.0
    per_cell_land_sky = max(0, land_sky_total // len(cell_keys))
    pass_records = [
        {
            "cell_key": ck,
            "platform": "NOAA-20",
            "acquisition_utc": item.observed_at_utc.isoformat(),
            "metrics": {
                "land_sky_denominator": per_cell_land_sky,
                "land_observation_opportunity": opp_frac,
            },
        }
        for ck in cell_keys
    ]
    continuity = evaluate_outcome_window_continuity(
        pass_cell_records=pass_records,
        candidate_issue_utc=item.observed_at_utc,
        all_primary_cell_keys=cell_keys,
        planned_pairs_in_block=planned_pairs_in_block,
        completed_pairs_in_block=completed_pairs_in_block,
    )
    return {
        "schema_version": CLOUD_PROCESSING_VERSION,
        "granule_identity": item.granule_identity,
        "source_revision": item.source_revision,
        "observed_at_utc": item.observed_at_utc.isoformat(),
        "crs": "EPSG:32635",
        "primary_grid_cells": 229,
        "sensitivity_grid_cells": 813,
        "horizons_hours": [24, 48, 72],
        "pixel_counts": {
            "clear_land": item.clear_land_pixels,
            "cloud": item.cloud_pixels,
            "water": item.water_pixels,
            "fire": item.fire_pixels,
            "bowtie": item.bowtie_pixels,
        },
        "low_pixel_coastal_rejected": low_pixel_rejected,
        "coverage_status": "INSUFFICIENT"
        if low_pixel_rejected
        else item.coverage_status,
        "outcome_window_continuity": continuity,
        "negative_label_generation_blocked": True,
        "data_origin": DataOrigin.SYNTHETIC.value,
    }


# ---------------------------------------------------------------------------
# Streaming 9-Step Cloud Shard Executor (Fail-Closed for Real Acquisition)
# ---------------------------------------------------------------------------


def assert_real_cloud_acquisition_allowed(
    *,
    mode: ExecutionMode,
    user_approved: bool,
    budget: ShardBudget,
) -> None:
    if mode in {ExecutionMode.DRY_RUN, ExecutionMode.SYNTHETIC}:
        return
    if not user_approved:
        raise RealCloudAcquisitionBlockedError(
            "Real cloud acquisition is BLOCKED by default: explicit user approval (`user_approved=True`) is required."
        )
    if (
        budget.max_transfer_bytes > 1 * 1024 * 1024 * 1024
        or budget.max_granule_pairs > 10
    ):
        raise RealCloudAcquisitionBlockedError(
            "Real cloud pilot exceeds safe starter shard budget (<= 1 GiB transfer and <= 10 granule pairs)."
        )


def run_cloud_shard(
    *,
    shard: ShardSpec,
    items: list[SyntheticCloudGranuleItem],
    storage: StorageAdapter,
    temp_dir: Path,
    checkpoint_store: CloudCheckpointStore,
    mode: ExecutionMode = ExecutionMode.SYNTHETIC,
    user_approved: bool = False,
    known_secrets: dict[str, str] | None = None,
    simulated_temp_disk_limit_bytes: int | None = None,
    package_cumulative_bytes_before: int = 0,
) -> dict[str, Any]:
    """Execute one cloud shard following the 9-step streaming & temp-cleanup protocol.

    Never auto-starts the next shard or package.
    """
    assert_real_cloud_acquisition_allowed(
        mode=mode, user_approved=user_approved, budget=shard.budget
    )
    if mode == ExecutionMode.APPROVED_REAL_PILOT:
        raise RealCloudAcquisitionBlockedError(
            "WF-4A-CLOUD-PREP preparation phase does not execute live external bulk downloads; "
            "await explicit user real-pilot approval."
        )

    t_start = time.perf_counter()
    temp_dir.mkdir(parents=True, exist_ok=True)
    log_lines: list[str] = []
    shard_transfer_bytes = 0
    processed_count = 0
    skipped_already_done = 0
    stopped_reason: str | None = None
    pkg_cap_bytes = int(shard.budget.package_hard_cap_gib * (1024**3))
    temp_limit = simulated_temp_disk_limit_bytes or shard.budget.max_temp_disk_bytes

    if mode == ExecutionMode.DRY_RUN:
        return {
            "mode": ExecutionMode.DRY_RUN.value,
            "package_id": shard.package_id,
            "shard_id": shard.shard_id,
            "planned_items": len(items),
            "estimated_transfer_bytes": sum(it.transfer_bytes for it in items),
            "auto_started_next_shard": False,
            "auto_started_next_package": False,
            "real_external_transfer_bytes": 0,
        }

    for item in items:
        if checkpoint_store.is_completed(item.granule_identity):
            skipped_already_done += 1
            log_lines.append(
                redact_secrets(
                    f"SKIP completed granule {item.granule_identity}", known_secrets
                )
            )
            continue

        # Pre-item budget checks (shard transfer, pair count, wall clock, package cap, temp disk)
        elapsed = time.perf_counter() - t_start
        if processed_count >= shard.budget.max_granule_pairs:
            stopped_reason = "SHARD_PAIR_BUDGET_REACHED"
            break
        if shard_transfer_bytes + item.transfer_bytes > shard.budget.max_transfer_bytes:
            stopped_reason = "SHARD_TRANSFER_BUDGET_REACHED"
            break
        if elapsed >= shard.budget.max_wall_seconds:
            stopped_reason = "SHARD_WALL_BUDGET_REACHED"
            break
        if (
            package_cumulative_bytes_before + shard_transfer_bytes + item.transfer_bytes
            > pkg_cap_bytes
        ):
            stopped_reason = "PACKAGE_HARD_CAP_REACHED"
            break
        if (
            item.raw_temp_bytes > temp_limit
            or item.fault_mode == "TEMP_DISK_EXHAUSTION"
        ):
            stopped_reason = "TEMP_DISK_EXHAUSTION"
            checkpoint_store.record(
                GranuleCheckpointEntry(
                    package_id=shard.package_id,
                    shard_id=shard.shard_id,
                    granule_identity=item.granule_identity,
                    source_revision=item.source_revision,
                    transfer_bytes=0,
                    completion_status=GranuleCompletionStatus.SKIPPED_BUDGET,
                    error_status="Temporary disk budget insufficient before acquire",
                    recorded_at_utc=datetime.now(UTC),
                )
            )
            break

        # Step 1-2: Acquire into temporary file & verify source identity
        raw_tmp_file = temp_dir / f"{item.granule_identity.replace(':', '_')}.raw.tmp"
        if item.fault_mode == "INTERRUPTED_DOWNLOAD":
            checkpoint_store.record(
                GranuleCheckpointEntry(
                    package_id=shard.package_id,
                    shard_id=shard.shard_id,
                    granule_identity=item.granule_identity,
                    source_revision=item.source_revision,
                    transfer_bytes=item.transfer_bytes // 3,
                    completion_status=GranuleCompletionStatus.FAILED_DOWNLOAD,
                    error_status="Simulated interrupted download before completion",
                    recorded_at_utc=datetime.now(UTC),
                )
            )
            stopped_reason = "INTERRUPTED_DOWNLOAD"
            break

        simulated_raw_payload = json.dumps(
            {
                "granule_identity": item.granule_identity,
                "source_revision": item.source_revision,
                "synthetic_origin": True,
            },
            sort_keys=True,
        ).encode("utf-8")
        raw_tmp_file.write_bytes(simulated_raw_payload)
        input_sha = sha256(simulated_raw_payload).hexdigest()

        # Step 3-5: Process fire mask/geolocation -> AOI & 229/813 grid coverage -> scientific QA
        if item.fault_mode == "INTERRUPTED_PROCESSING":
            # Do NOT delete temp raw file before verified output; mark FAILED_PROCESSING
            checkpoint_store.record(
                GranuleCheckpointEntry(
                    package_id=shard.package_id,
                    shard_id=shard.shard_id,
                    granule_identity=item.granule_identity,
                    source_revision=item.source_revision,
                    transfer_bytes=item.transfer_bytes,
                    input_checksum=input_sha,
                    completion_status=GranuleCompletionStatus.FAILED_PROCESSING,
                    error_status="Simulated interrupted processing before output verification",
                    recorded_at_utc=datetime.now(UTC),
                )
            )
            stopped_reason = "INTERRUPTED_PROCESSING"
            break

        processed_obj = compute_portable_scientific_coverage_record(item)
        processed_bytes = json.dumps(processed_obj, indent=2, sort_keys=True).encode(
            "utf-8"
        )
        output_sha = sha256(processed_bytes).hexdigest()

        # Step 6-7: Write small processed output + SHA-256 source manifest
        safe_name = item.granule_identity.replace(":", "_")
        out_rel = f"processed_coverage/{safe_name}.json"
        storage.write_bytes(out_rel, processed_bytes)
        manifest_rel = f"source_manifest/{safe_name}_manifest.json"
        storage.write_bytes(
            manifest_rel,
            json.dumps(
                {
                    "granule_identity": item.granule_identity,
                    "source_revision": item.source_revision,
                    "input_checksum": input_sha,
                    "output_checksum": output_sha,
                    "processing_version": CLOUD_PROCESSING_VERSION,
                },
                indent=2,
                sort_keys=True,
            ).encode("utf-8"),
        )

        # Step 8: Commit atomic persistent checkpoint
        checkpoint_store.record(
            GranuleCheckpointEntry(
                package_id=shard.package_id,
                shard_id=shard.shard_id,
                granule_identity=item.granule_identity,
                source_revision=item.source_revision,
                transfer_bytes=item.transfer_bytes,
                input_checksum=input_sha,
                output_checksum=output_sha,
                output_relative_path=out_rel,
                completion_status=GranuleCompletionStatus.COMPLETED,
                error_status=None,
                recorded_at_utc=datetime.now(UTC),
            )
        )

        # Step 9: Delete temporary raw file ONLY AFTER verified output & checkpoint commit
        raw_tmp_file.unlink(missing_ok=True)
        shard_transfer_bytes += item.transfer_bytes
        processed_count += 1
        log_lines.append(
            redact_secrets(
                f"COMPLETED {item.granule_identity} sha256={output_sha[:12]}",
                known_secrets,
            )
        )

    run_log_payload = {
        "package_id": shard.package_id,
        "shard_id": shard.shard_id,
        "mode": mode.value,
        "processed_count": processed_count,
        "skipped_already_done": skipped_already_done,
        "stopped_reason": stopped_reason,
        "log_lines": [redact_secrets(ln, known_secrets) for ln in log_lines],
    }
    storage.write_bytes(
        f"logs/{shard.shard_id}_redacted_run_log.json",
        json.dumps(run_log_payload, indent=2, sort_keys=True).encode("utf-8"),
    )

    return {
        "mode": mode.value,
        "package_id": shard.package_id,
        "shard_id": shard.shard_id,
        "processed_count": processed_count,
        "skipped_already_done": skipped_already_done,
        "simulated_transfer_bytes": shard_transfer_bytes,
        "real_external_transfer_bytes": 0,
        "stopped_reason": stopped_reason,
        "temp_files_remaining": len(list(temp_dir.glob("*.raw.tmp"))),
        "auto_started_next_shard": False,
        "auto_started_next_package": False,
        "wall_seconds": round(time.perf_counter() - t_start, 4),
    }


# ---------------------------------------------------------------------------
# Export Bundle & Safe Idempotent Local Import
# ---------------------------------------------------------------------------


def export_shard_bundle(
    *,
    shard: ShardSpec,
    storage: StorageAdapter,
    checkpoint_store: CloudCheckpointStore,
    bundle_output_path: Path,
    source_commit: str = "806e8286e38c9b893eff4cf7ecbcef39458d754d",
    known_secrets: dict[str, str] | None = None,
) -> tuple[Path, CloudBundleManifest]:
    """Package verified processed outputs, manifests, checkpoint delta, and SHA-256 into a portable ZIP."""
    completed = [
        e
        for e in checkpoint_store.entries_for_shard(shard.package_id, shard.shard_id)
        if e.completion_status == GranuleCompletionStatus.COMPLETED
    ]
    if not completed:
        raise ValueError(
            f"No COMPLETED granule entries found to export for {shard.package_id}/{shard.shard_id}"
        )

    members: dict[str, bytes] = {}
    members["package_identity.json"] = json.dumps(
        {"package_id": shard.package_id, "domain": shard.domain},
        indent=2,
        sort_keys=True,
    ).encode("utf-8")
    members["shard_identity.json"] = shard.model_dump_json(indent=2).encode("utf-8")
    members["checkpoint_delta.json"] = json.dumps(
        {
            "package_id": shard.package_id,
            "shard_id": shard.shard_id,
            "entries": [e.model_dump(mode="json") for e in completed],
        },
        indent=2,
        sort_keys=True,
    ).encode("utf-8")

    log_rel = f"logs/{shard.shard_id}_redacted_run_log.json"
    if storage.exists(log_rel):
        raw_log = storage.read_bytes(log_rel).decode("utf-8", errors="ignore")
        members["redacted_run_log.json"] = redact_secrets(
            raw_log, known_secrets
        ).encode("utf-8")
    else:
        members["redacted_run_log.json"] = json.dumps(
            {
                "package_id": shard.package_id,
                "shard_id": shard.shard_id,
                "log_lines": [],
            },
            indent=2,
            sort_keys=True,
        ).encode("utf-8")

    source_revs: list[str] = []
    for entry in sorted(completed, key=lambda x: x.granule_identity):
        source_revs.append(entry.source_revision)
        if entry.output_relative_path and storage.exists(entry.output_relative_path):
            members[entry.output_relative_path] = storage.read_bytes(
                entry.output_relative_path
            )
        safe_name = entry.granule_identity.replace(":", "_")
        m_rel = f"source_manifest/{safe_name}_manifest.json"
        if storage.exists(m_rel):
            members[m_rel] = storage.read_bytes(m_rel)

    file_digests = {
        rel: sha256(data).hexdigest() for rel, data in sorted(members.items())
    }
    bundle_seed = json.dumps(
        {
            "package_id": shard.package_id,
            "shard_id": shard.shard_id,
            "files": file_digests,
        },
        sort_keys=True,
    ).encode("utf-8")
    bundle_id = f"bundle-{shard.shard_id}-{sha256(bundle_seed).hexdigest()[:12]}"

    manifest = CloudBundleManifest(
        bundle_id=bundle_id,
        bundle_version=CLOUD_BUNDLE_SCHEMA_VERSION,
        package_id=shard.package_id,
        shard_id=shard.shard_id,
        domain=shard.domain,
        data_origin=shard.data_origin,
        source_commit=source_commit,
        processing_version=CLOUD_PROCESSING_VERSION,
        created_at_utc=datetime.now(UTC),
        item_count=len(completed),
        total_uncompressed_bytes=sum(len(b) for b in members.values()),
        source_revisions=tuple(sorted(set(source_revs))),
        files=file_digests,
    )
    members["bundle_manifest.json"] = manifest.model_dump_json(indent=2).encode("utf-8")

    chk_lines = [
        f"{sha256(data).hexdigest()}  {rel}"
        for rel, data in sorted(members.items())
        if rel != "checksums.sha256"
    ]
    members["checksums.sha256"] = ("\n".join(chk_lines) + "\n").encode("utf-8")

    bundle_output_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_zip = bundle_output_path.with_suffix(f".{os.getpid()}.tmp.zip")
    with zipfile.ZipFile(tmp_zip, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel, data in sorted(members.items()):
            zf.writestr(rel, data)
    os.replace(tmp_zip, bundle_output_path)
    return bundle_output_path, manifest


def import_bundle_to_archive(
    *,
    bundle_path: Path,
    target_archive_dir: Path,
    dry_run: bool = True,
    allow_real_archive: bool = False,
    max_bundle_bytes: int = DEFAULT_MAX_BUNDLE_BYTES,
) -> BundleImportReport:
    """Validate and dry-run/atomically import a cloud bundle into a local scientific archive.

    - Never overwrites already completed local items.
    - Idempotent on repeated import of identical bundle (`IDEMPOTENT_NOOP`).
    - Rejects conflicting source_revision for the same granule (`CONFLICT_BLOCKED`).
    - Blocks writing into the real `.local/research/wildfire` archive unless `allow_real_archive=True`.
    """
    resolved_target = target_archive_dir.resolve()
    if (
        not dry_run
        and not allow_real_archive
        and "research/wildfire" in resolved_target.as_posix().lower()
        and "cloud_prep" not in resolved_target.as_posix().lower()
        and "tmp" not in resolved_target.as_posix().lower()
    ):
        raise PermissionError(
            "Direct import into the real local scientific archive is BLOCKED in WF-4A-CLOUD-PREP; "
            "use dry_run=True or an isolated temporary/synthetic archive."
        )

    try:
        manifest, members = validate_and_inspect_bundle_zip(
            bundle_path, max_bundle_bytes=max_bundle_bytes
        )
    except BundleSecurityError as exc:
        return BundleImportReport(
            dry_run=dry_run,
            status="SECURITY_REJECTED",
            errors=(str(exc),),
        )

    manifest_sha = sha256(members["bundle_manifest.json"]).hexdigest()
    delta = json.loads(members["checkpoint_delta.json"].decode("utf-8"))
    incoming_entries = [
        GranuleCheckpointEntry.model_validate(e) for e in delta.get("entries", [])
    ]

    storage = LocalFilesystemAdapter(resolved_target)
    ckpt_store = CloudCheckpointStore(
        storage, rel_path="checkpoints/local_imported_checkpoint.json"
    )

    to_import: list[GranuleCheckpointEntry] = []
    skipped_dups = 0
    conflicts: list[str] = []

    for entry in incoming_entries:
        existing = ckpt_store.get(entry.granule_identity)
        if (
            existing is not None
            and existing.completion_status == GranuleCompletionStatus.COMPLETED
        ):
            if (
                existing.source_revision == entry.source_revision
                and existing.output_checksum == entry.output_checksum
            ):
                skipped_dups += 1
                continue
            conflicts.append(
                f"{entry.granule_identity}: existing rev={existing.source_revision} sha={existing.output_checksum} "
                f"vs incoming rev={entry.source_revision} sha={entry.output_checksum}"
            )
        else:
            to_import.append(entry)

    if conflicts:
        return BundleImportReport(
            dry_run=dry_run,
            status="CONFLICT_BLOCKED",
            bundle_id=manifest.bundle_id,
            package_id=manifest.package_id,
            shard_id=manifest.shard_id,
            imported_items=0,
            skipped_duplicate_items=skipped_dups,
            conflicting_items=tuple(conflicts),
            errors=(
                "Conflicting source revision or checksum detected; refusing silent overwrite.",
            ),
            manifest_sha256=manifest_sha,
        )

    if dry_run:
        return BundleImportReport(
            dry_run=True,
            status="DRY_RUN_VALID",
            bundle_id=manifest.bundle_id,
            package_id=manifest.package_id,
            shard_id=manifest.shard_id,
            imported_items=len(to_import),
            skipped_duplicate_items=skipped_dups,
            manifest_sha256=manifest_sha,
            details={"data_origin": manifest.data_origin.value},
        )

    if not to_import:
        return BundleImportReport(
            dry_run=False,
            status="IDEMPOTENT_NOOP",
            bundle_id=manifest.bundle_id,
            package_id=manifest.package_id,
            shard_id=manifest.shard_id,
            imported_items=0,
            skipped_duplicate_items=skipped_dups,
            manifest_sha256=manifest_sha,
        )

    # Atomic commit of new items + manifest audit
    for entry in to_import:
        if entry.output_relative_path and entry.output_relative_path in members:
            storage.write_bytes(
                entry.output_relative_path, members[entry.output_relative_path]
            )
        safe_name = entry.granule_identity.replace(":", "_")
        m_rel = f"source_manifest/{safe_name}_manifest.json"
        if m_rel in members:
            storage.write_bytes(m_rel, members[m_rel])
        ckpt_store.record(entry)

    storage.write_bytes(
        f"import_receipts/{manifest.bundle_id}_receipt.json",
        json.dumps(
            {
                "bundle_id": manifest.bundle_id,
                "manifest_sha256": manifest_sha,
                "imported_items": len(to_import),
                "skipped_duplicate_items": skipped_dups,
                "imported_at_utc": datetime.now(UTC).isoformat(),
            },
            indent=2,
            sort_keys=True,
        ).encode("utf-8"),
    )
    return BundleImportReport(
        dry_run=False,
        status="IMPORTED",
        bundle_id=manifest.bundle_id,
        package_id=manifest.package_id,
        shard_id=manifest.shard_id,
        imported_items=len(to_import),
        skipped_duplicate_items=skipped_dups,
        manifest_sha256=manifest_sha,
    )
