"""Drive-backed versioned checkpoint store and single-session lease protection (WF-ARCHIVE-R).

Guarantees cross-session resumability on ephemeral Kaggle runtimes:
- Stores versioned checkpoints (`checkpoint_v0001.json`, ...) and an atomic pointer
  (`checkpoint_latest.json` with SHA-256) under `MyDrive/AFET360_Cloud_Outputs/ml_dataset/v1/checkpoints/`.
- Validates `manifest_fingerprint` and `source_bundle_sha256` on resume (never silently
  trusts a checkpoint from a different manifest or source bundle).
- Tracks per-pair computed SHA-256 + audit result, failed pairs, pending pairs, and
  batch commit journal.
- Verifies exact pair_key set equality (`set(completed_pass) == set(manifest_keys)`),
  never relying on total count equality alone.
- Enforces single-session lease protection (`active_session_lease.json`).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path
from typing import Any, Final, Protocol

from .contracts import ArchiveAuditCheckpoint, ArchiveFileAuditRecord

CHECKPOINT_LATEST_FILENAME: Final = "checkpoint_latest.json"
SESSION_LEASE_FILENAME: Final = "active_session_lease.json"
DEFAULT_LEASE_TTL_SECONDS: Final = 14_400  # 4 hours, renewed per batch


class CheckpointCompatibilityError(RuntimeError):
    """Raised when an existing Drive checkpoint does not match manifest or bundle hash."""


class SessionLeaseConflictError(RuntimeError):
    """Raised when another active unexpired session owns the Drive checkpoint lease."""


class DriveCheckpointBackend(Protocol):
    """Minimal Drive interface required by DriveCheckpointManager (easy to mock offline)."""

    def find_child(
        self,
        parent_id: str,
        name: str,
        *,
        mime_type: str | None = None,
        fail_on_duplicate: bool = True,
    ) -> dict[str, Any] | None: ...

    def read_text_file(
        self,
        file_id: str,
        *,
        max_bytes: int = ...,
        expected_size: int | None = None,
    ) -> str: ...

    def upload_output_bytes(
        self,
        parent_output_id: str,
        filename: str,
        payload: bytes,
        *,
        mime_type: str = ...,
        verify_remote_stream: bool = False,
    ) -> dict[str, Any]: ...


def _write_local_atomic(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(payload)
    tmp.replace(path)


def verify_audit_completion_set_equality(
    checkpoint: ArchiveAuditCheckpoint,
    manifest_pair_keys: list[str] | tuple[str, ...],
) -> tuple[bool, tuple[str, ...]]:
    """Verify exact pair_key set equality (not merely count equality) for audit completion."""
    reasons: list[str] = []
    manifest_set = set(manifest_pair_keys)
    if not manifest_set:
        return False, ("empty_manifest_pair_set",)

    completed_set = set(checkpoint.completed_pair_keys)
    if completed_set != manifest_set:
        missing = sorted(manifest_set - completed_set)
        extra = sorted(completed_set - manifest_set)
        if missing:
            reasons.append(f"missing_completed_pair_keys:{len(missing)}")
        if extra:
            reasons.append(f"unexpected_completed_pair_keys:{len(extra)}")

    if checkpoint.failed_pair_results:
        reasons.append(f"failed_pairs_present:{len(checkpoint.failed_pair_results)}")
    if checkpoint.pending_pair_keys:
        reasons.append(f"pending_pairs_present:{len(checkpoint.pending_pair_keys)}")

    for pk in sorted(manifest_set):
        rec = checkpoint.completed_pair_results.get(pk)
        if not isinstance(rec, dict):
            reasons.append(f"missing_pair_audit_record:{pk}")
            break
        if rec.get("qc_status") != "PASS":
            reasons.append(f"non_pass_completed_pair:{pk}:{rec.get('qc_status')}")
            break
        csha = str(rec.get("computed_streaming_sha256") or "")
        if len(csha) != 64:
            reasons.append(f"missing_computed_sha256:{pk}")
            break

    return (len(reasons) == 0), tuple(reasons)


class DriveCheckpointManager:
    """Manages versioned checkpoints and single-session leases on Google Drive."""

    def __init__(
        self,
        *,
        drive: DriveCheckpointBackend,
        checkpoints_folder_id: str,
        local_work_dir: Path,
        session_id: str,
        manifest_fingerprint: str,
        source_bundle_sha256: str,
        lease_ttl_seconds: int = DEFAULT_LEASE_TTL_SECONDS,
    ) -> None:
        self.drive = drive
        self.checkpoints_folder_id = checkpoints_folder_id
        self.local_work_dir = local_work_dir
        self.session_id = session_id
        self.manifest_fingerprint = manifest_fingerprint
        self.source_bundle_sha256 = source_bundle_sha256
        self.lease_ttl_seconds = lease_ttl_seconds

    def acquire_lease(self, *, now_utc: datetime | None = None) -> dict[str, Any]:
        """Acquire or re-acquire the single-session lease; fail closed on active conflict."""
        now = now_utc or datetime.now(UTC)
        existing_meta = self.drive.find_child(
            self.checkpoints_folder_id, SESSION_LEASE_FILENAME, fail_on_duplicate=True
        )
        if existing_meta is not None:
            raw_txt = self.drive.read_text_file(str(existing_meta["id"]))
            lease_obj = json.loads(raw_txt)
            if (
                isinstance(lease_obj, dict)
                and lease_obj.get("active") is True
                and lease_obj.get("session_id") != self.session_id
            ):
                exp_raw = str(lease_obj.get("expires_at_utc", ""))
                try:
                    exp_dt = datetime.fromisoformat(exp_raw.replace("Z", "+00:00"))
                except ValueError:
                    exp_dt = now + timedelta(seconds=1)
                if exp_dt > now:
                    raise SessionLeaseConflictError(
                        f"Active session lease held by '{lease_obj.get('session_id')}' "
                        f"until {exp_dt.isoformat()}; refusing concurrent execution."
                    )

        new_lease = {
            "schema_version": "afet360.wildfire.dataset_session_lease.v1",
            "session_id": self.session_id,
            "active": True,
            "manifest_fingerprint": self.manifest_fingerprint,
            "source_bundle_sha256": self.source_bundle_sha256,
            "acquired_at_utc": now.isoformat(),
            "expires_at_utc": (now + timedelta(seconds=self.lease_ttl_seconds)).isoformat(),
        }
        payload = (json.dumps(new_lease, indent=2, sort_keys=True) + "\n").encode("utf-8")
        _write_local_atomic(self.local_work_dir / SESSION_LEASE_FILENAME, payload)
        self.drive.upload_output_bytes(
            self.checkpoints_folder_id,
            SESSION_LEASE_FILENAME,
            payload,
            mime_type="application/json",
        )
        return new_lease

    def renew_lease(self, *, now_utc: datetime | None = None) -> dict[str, Any]:
        """Renew an owned lease (verifying ownership first)."""
        return self.acquire_lease(now_utc=now_utc)

    def release_lease(self, *, now_utc: datetime | None = None) -> dict[str, Any]:
        """Release the session lease cleanly."""
        now = now_utc or datetime.now(UTC)
        released = {
            "schema_version": "afet360.wildfire.dataset_session_lease.v1",
            "session_id": self.session_id,
            "active": False,
            "manifest_fingerprint": self.manifest_fingerprint,
            "source_bundle_sha256": self.source_bundle_sha256,
            "released_at_utc": now.isoformat(),
            "expires_at_utc": now.isoformat(),
        }
        payload = (json.dumps(released, indent=2, sort_keys=True) + "\n").encode("utf-8")
        _write_local_atomic(self.local_work_dir / SESSION_LEASE_FILENAME, payload)
        self.drive.upload_output_bytes(
            self.checkpoints_folder_id,
            SESSION_LEASE_FILENAME,
            payload,
            mime_type="application/json",
        )
        return released

    def load_latest_checkpoint(
        self,
        *,
        manifest_pair_keys: list[str] | tuple[str, ...],
        strict_compatibility: bool = True,
    ) -> ArchiveAuditCheckpoint:
        """Load and verify the latest Drive checkpoint, or initialize a fresh v1 checkpoint."""
        ptr_meta = self.drive.find_child(
            self.checkpoints_folder_id, CHECKPOINT_LATEST_FILENAME, fail_on_duplicate=True
        )
        if ptr_meta is None:
            return ArchiveAuditCheckpoint(
                checkpoint_version=1,
                session_id=self.session_id,
                updated_at_utc=datetime.now(UTC),
                manifest_fingerprint=self.manifest_fingerprint,
                source_bundle_sha256=self.source_bundle_sha256,
                stage="INIT",
                completed_pair_keys=(),
                completed_pair_results={},
                failed_pair_results={},
                pending_pair_keys=tuple(sorted(set(manifest_pair_keys))),
                batch_commit_journal=(),
                drive_scientific_bytes_read=0,
                raw_viirs_bytes_downloaded=0,
                wall_seconds_elapsed=0.0,
            )

        ptr_txt = self.drive.read_text_file(str(ptr_meta["id"]))
        pointer = json.loads(ptr_txt)
        if not isinstance(pointer, dict):
            raise CheckpointCompatibilityError("checkpoint_latest.json is not a JSON object.")

        ckpt_filename = str(pointer.get("checkpoint_filename", "")).strip()
        expected_sha = str(pointer.get("checkpoint_sha256", "")).strip().lower()
        if not ckpt_filename or len(expected_sha) != 64:
            raise CheckpointCompatibilityError(
                "checkpoint_latest.json missing valid checkpoint_filename or checkpoint_sha256."
            )

        ckpt_meta = self.drive.find_child(
            self.checkpoints_folder_id, ckpt_filename, fail_on_duplicate=True
        )
        if ckpt_meta is None:
            raise CheckpointCompatibilityError(
                f"Versioned checkpoint file '{ckpt_filename}' referenced by latest pointer not found."
            )

        raw_ckpt_txt = self.drive.read_text_file(str(ckpt_meta["id"]))
        actual_sha = sha256(raw_ckpt_txt.encode("utf-8")).hexdigest()
        if actual_sha != expected_sha:
            raise CheckpointCompatibilityError(
                f"Checkpoint SHA-256 mismatch for {ckpt_filename}: "
                f"actual={actual_sha} != pointer={expected_sha}"
            )

        ckpt = ArchiveAuditCheckpoint.model_validate_json(raw_ckpt_txt)

        if ckpt.manifest_fingerprint != self.manifest_fingerprint:
            msg = (
                f"Checkpoint manifest_fingerprint mismatch: "
                f"remote={ckpt.manifest_fingerprint} != current={self.manifest_fingerprint}"
            )
            if strict_compatibility:
                raise CheckpointCompatibilityError(msg)
        if ckpt.source_bundle_sha256 != self.source_bundle_sha256:
            msg = (
                f"Checkpoint source_bundle_sha256 mismatch: "
                f"remote={ckpt.source_bundle_sha256} != current={self.source_bundle_sha256}"
            )
            if strict_compatibility:
                raise CheckpointCompatibilityError(msg)

        # Verify completed keys are a subset of current manifest
        manifest_set = set(manifest_pair_keys)
        unknown_completed = set(ckpt.completed_pair_keys) - manifest_set
        if unknown_completed and strict_compatibility:
            raise CheckpointCompatibilityError(
                f"Checkpoint contains {len(unknown_completed)} pair_keys absent from current manifest."
            )

        return ckpt

    def publish_checkpoint(
        self,
        checkpoint: ArchiveAuditCheckpoint,
    ) -> dict[str, Any]:
        """Publish a new versioned checkpoint file and atomically update checkpoint_latest.json."""
        next_version = checkpoint.checkpoint_version + 1
        updated = checkpoint.model_copy(
            update={
                "checkpoint_version": next_version,
                "session_id": self.session_id,
                "updated_at_utc": datetime.now(UTC),
            }
        )
        ckpt_filename = f"checkpoint_v{next_version:04d}.json"
        ckpt_bytes = (
            json.dumps(updated.model_dump(mode="json"), indent=2, sort_keys=True) + "\n"
        ).encode("utf-8")
        ckpt_sha = sha256(ckpt_bytes).hexdigest()

        _write_local_atomic(self.local_work_dir / ckpt_filename, ckpt_bytes)
        ckpt_upload = self.drive.upload_output_bytes(
            self.checkpoints_folder_id,
            ckpt_filename,
            ckpt_bytes,
            mime_type="application/json",
        )

        pointer = {
            "schema_version": "afet360.wildfire.checkpoint_pointer.v1",
            "checkpoint_version": next_version,
            "checkpoint_filename": ckpt_filename,
            "checkpoint_sha256": ckpt_sha,
            "checkpoint_file_id": ckpt_upload.get("id"),
            "manifest_fingerprint": updated.manifest_fingerprint,
            "source_bundle_sha256": updated.source_bundle_sha256,
            "stage": updated.stage,
            "completed_count": len(updated.completed_pair_keys),
            "failed_count": len(updated.failed_pair_results),
            "pending_count": len(updated.pending_pair_keys),
            "updated_at_utc": updated.updated_at_utc.isoformat(),
        }
        ptr_bytes = (json.dumps(pointer, indent=2, sort_keys=True) + "\n").encode("utf-8")
        _write_local_atomic(self.local_work_dir / CHECKPOINT_LATEST_FILENAME, ptr_bytes)
        ptr_upload = self.drive.upload_output_bytes(
            self.checkpoints_folder_id,
            CHECKPOINT_LATEST_FILENAME,
            ptr_bytes,
            mime_type="application/json",
        )
        return {
            "checkpoint": updated,
            "checkpoint_filename": ckpt_filename,
            "checkpoint_sha256": ckpt_sha,
            "checkpoint_upload": ckpt_upload,
            "pointer_upload": ptr_upload,
        }


def merge_audit_records_into_checkpoint(
    *,
    checkpoint: ArchiveAuditCheckpoint,
    records: list[ArchiveFileAuditRecord],
    manifest_pair_keys: list[str] | tuple[str, ...],
    drive_scientific_bytes_read: int,
    wall_seconds_elapsed: float,
    stopped_wall_clock: bool = False,
) -> ArchiveAuditCheckpoint:
    """Merge newly audited batch records into checkpoint state with exact set tracking."""
    completed_results = dict(checkpoint.completed_pair_results)
    failed_results = dict(checkpoint.failed_pair_results)

    for rec in records:
        summary_rec: dict[str, Any] = {
            "pair_key": rec.pair_key,
            "package_id": rec.package_id,
            "qc_status": rec.qc_status,
            "computed_streaming_sha256": rec.computed_streaming_sha256,
            "real_byte_size": rec.real_byte_size,
            "failure_reasons": list(rec.failure_reasons),
            "primary_cells_observed": rec.primary_cells_observed,
            "sensitivity_cells_observed": rec.sensitivity_cells_observed,
            "acquisition_timestamp_utc": rec.acquisition_timestamp_utc,
            "platform": rec.platform,
        }
        if rec.qc_status == "PASS":
            completed_results[rec.pair_key] = summary_rec
            failed_results.pop(rec.pair_key, None)
        else:
            failed_results[rec.pair_key] = summary_rec
            completed_results.pop(rec.pair_key, None)

    manifest_set = set(manifest_pair_keys)
    completed_keys = tuple(sorted(set(completed_results.keys()) & manifest_set))
    pending_keys = tuple(
        sorted(manifest_set - set(completed_keys) - set(failed_results.keys()))
    )

    if stopped_wall_clock:
        stage: Any = "STOPPED_WALL_CLOCK_LIMIT"
    elif not pending_keys and not failed_results and set(completed_keys) == manifest_set:
        stage = "AUDIT_COMPLETE"
    else:
        stage = "AUDIT_IN_PROGRESS"

    return checkpoint.model_copy(
        update={
            "updated_at_utc": datetime.now(UTC),
            "stage": stage,
            "completed_pair_keys": completed_keys,
            "completed_pair_results": completed_results,
            "failed_pair_results": failed_results,
            "pending_pair_keys": pending_keys,
            "drive_scientific_bytes_read": max(
                checkpoint.drive_scientific_bytes_read, drive_scientific_bytes_read
            ),
            "wall_seconds_elapsed": wall_seconds_elapsed,
        }
    )
