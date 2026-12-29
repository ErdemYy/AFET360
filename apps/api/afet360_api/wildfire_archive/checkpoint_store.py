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

from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path
from typing import Any, Final, Protocol

from .contracts import (
    ArchiveAuditCheckpoint,
    ArchiveFileAuditRecord,
    LegacyPilotReconciliationArtifact,
)
from .integrity_audit import (
    SpatialCoverageAccumulator,
    merge_spatial_coverage_states,
)

CHECKPOINT_LATEST_FILENAME: Final = "checkpoint_latest.json"
SESSION_LEASE_FILENAME: Final = "active_session_lease.json"
DEFAULT_LEASE_TTL_SECONDS: Final = 14_400  # 4 hours, renewed per batch

# Prior approved PR #69, R2 pre-hotfix, and R2 spatial-resume hotfix source bundle SHA-256s
# whose verified 8,189 audit evidence can be safely migrated without re-running audit
APPROVED_PRIOR_BUNDLE_SHA256S: Final[frozenset[str]] = frozenset(
    {
        "49678f5a3af1e9c08f582e2a7f9f73ff9c524107ff0c3a8f456b3ea75f80a67a",  # PR #69 v34
        "dd807c95dd8092223e0ef36fd73af6a4ac34f4eb638ced998cb688bb9ec73cb7",  # R2 pre-hotfix
        "c5bc9307f1ee6d314448ad78650e430b10214d0381747f0b5db2ccb958a31e4f",  # R2 spatial-resume hotfix
    }
)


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
    *,
    allow_verified_legacy_pilot_reuse: bool = True,
) -> tuple[bool, tuple[str, ...]]:
    """Verify exact pair_key set equality (not merely count equality) for audit completion.

    When `allow_verified_legacy_pilot_reuse=True`, reconciled pkg-04 legacy pilot records
    carrying `reconciled_status == 'VERIFIED_LEGACY_PILOT_REUSE'` and valid 64-hex
    independent streaming SHA-256 are counted alongside strict PASS records, while keeping
    their original audit FAIL status intact inside `reconciled_legacy_pilot_results`.
    """
    reasons: list[str] = []
    manifest_set = set(manifest_pair_keys)
    if not manifest_set:
        return False, ("empty_manifest_pair_set",)

    completed_set = set(checkpoint.completed_pair_keys)
    reconciled_map = (
        checkpoint.reconciled_legacy_pilot_results
        if allow_verified_legacy_pilot_reuse
        else {}
    )
    reconciled_set = set(reconciled_map.keys())
    effective_verified_set = completed_set | reconciled_set

    if effective_verified_set != manifest_set:
        missing = sorted(manifest_set - effective_verified_set)
        extra = sorted(effective_verified_set - manifest_set)
        if missing:
            reasons.append(f"missing_completed_pair_keys:{len(missing)}")
        if extra:
            reasons.append(f"unexpected_completed_pair_keys:{len(extra)}")

    unresolved_failed = set(checkpoint.failed_pair_results.keys()) - reconciled_set
    if unresolved_failed:
        reasons.append(f"failed_pairs_present:{len(unresolved_failed)}")
    if checkpoint.pending_pair_keys:
        reasons.append(f"pending_pairs_present:{len(checkpoint.pending_pair_keys)}")

    for pk in sorted(manifest_set):
        if pk in completed_set:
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
        elif pk in reconciled_set:
            rrec = reconciled_map.get(pk)
            if not isinstance(rrec, dict):
                reasons.append(f"missing_reconciled_pilot_record:{pk}")
                break
            if rrec.get("reconciled_status") != "VERIFIED_LEGACY_PILOT_REUSE":
                reasons.append(
                    f"invalid_reconciled_status:{pk}:{rrec.get('reconciled_status')}"
                )
                break
            if rrec.get("package_id") != "pkg-04":
                reasons.append(f"reconciled_non_pkg04:{pk}:{rrec.get('package_id')}")
                break
            if list(rrec.get("original_failure_reasons") or []) != [
                "missing_in_commit_journal"
            ]:
                reasons.append(f"reconciled_non_exclusive_journal_failure:{pk}")
                break
            csha = str(rrec.get("computed_streaming_sha256") or "")
            if len(csha) != 64:
                reasons.append(f"missing_reconciled_sha256:{pk}")
                break

    return (len(reasons) == 0), tuple(reasons)


def verify_and_reuse_audit_evidence(
    *,
    checkpoint: ArchiveAuditCheckpoint,
    audit_entries: list[dict[str, Any]],
    expected_audit_records_sha256: str | None = None,
    actual_audit_records_sha256: str | None = None,
) -> dict[str, Any]:
    """Verify saved checkpoint audit evidence against current Drive metadata before reusing.

    Guarantees:
    - Never blindly trusts stale evidence if Drive file size, Drive metadata SHA-256,
      manifest SHA-256, duplicate remote count, or saved audit artifact SHA-256 drifted.
    - Returns exact sets of `reused_pair_keys` (0 B re-read needed) vs `pairs_requiring_reaudit`.
    """
    tamper_or_drift: list[str] = []
    if expected_audit_records_sha256 is not None:
        if (
            not actual_audit_records_sha256
            or actual_audit_records_sha256.lower()
            != expected_audit_records_sha256.lower()
        ):
            tamper_or_drift.append(
                f"audit_records_artifact_sha256_mismatch:actual={actual_audit_records_sha256}!=expected={expected_audit_records_sha256}"
            )

    reused_keys: list[str] = []
    reaudit_keys: list[str] = []
    reaudit_reasons: dict[str, list[str]] = {}

    # If the saved audit records artifact itself was tampered with, force full re-audit
    artifact_tampered = len(tamper_or_drift) > 0

    for entry in audit_entries:
        pk = str(entry["pair_key"])
        if artifact_tampered:
            reaudit_keys.append(pk)
            reaudit_reasons[pk] = ["audit_records_artifact_tampered"]
            continue

        reasons: list[str] = []
        dup_cnt = int(entry.get("duplicate_remote_file_count", 1))
        if dup_cnt != 1:
            reasons.append(f"remote_duplicate_or_missing:{dup_cnt}")

        prev_pass = checkpoint.completed_pair_results.get(pk)
        prev_rec = checkpoint.reconciled_legacy_pilot_results.get(pk)
        rec = (
            prev_pass
            if isinstance(prev_pass, dict)
            else (prev_rec if isinstance(prev_rec, dict) else None)
        )

        if rec is None:
            reasons.append("no_verified_evidence_in_checkpoint")
        else:
            prev_sha = str(rec.get("computed_streaming_sha256") or "").lower()
            prev_size = rec.get("real_byte_size")
            manifest_sha = str(entry.get("manifest_sha256") or "").lower()
            drive_sha = str(entry.get("drive_metadata_sha256") or "").lower()
            exp_size = entry.get("expected_byte_size")

            if len(prev_sha) != 64:
                reasons.append("missing_computed_sha256")
            if manifest_sha and prev_sha != manifest_sha:
                reasons.append("manifest_sha256_drifted")
            if drive_sha and prev_sha != drive_sha:
                reasons.append("drive_metadata_sha256_drifted")
            if (
                exp_size is not None
                and prev_size is not None
                and int(prev_size) != int(exp_size)
            ):
                reasons.append(f"byte_size_drifted:{prev_size}!={exp_size}")

        if reasons:
            reaudit_keys.append(pk)
            reaudit_reasons[pk] = reasons
        else:
            reused_keys.append(pk)

    return {
        "checkpoint_version": checkpoint.checkpoint_version,
        "manifest_fingerprint": checkpoint.manifest_fingerprint,
        "source_bundle_sha256": checkpoint.source_bundle_sha256,
        "migrated_from_checkpoint_version": checkpoint.migrated_from_checkpoint_version,
        "previous_source_bundle_sha256": checkpoint.previous_source_bundle_sha256,
        "artifact_tamper_or_drift": tamper_or_drift,
        "reused_pair_count": len(reused_keys),
        "reaudit_pair_count": len(reaudit_keys),
        "reused_pair_keys": tuple(sorted(reused_keys)),
        "pairs_requiring_reaudit": tuple(sorted(reaudit_keys)),
        "reaudit_reasons": reaudit_reasons,
    }


def apply_legacy_pilot_reconciliation_to_checkpoint(
    *,
    checkpoint: ArchiveAuditCheckpoint,
    reconciliation_artifact: LegacyPilotReconciliationArtifact,
    manifest_pair_keys: list[str] | tuple[str, ...],
) -> ArchiveAuditCheckpoint:
    """Apply evidenced VERIFIED_LEGACY_PILOT_REUSE records to checkpoint without mutating PASS set."""
    reconciled_map = dict(checkpoint.reconciled_legacy_pilot_results)
    failed_map = dict(checkpoint.failed_pair_results)

    for rec in reconciliation_artifact.records:
        reconciled_map[rec.pair_key] = rec.model_dump(mode="json")
        failed_map.pop(rec.pair_key, None)

    manifest_set = set(manifest_pair_keys)
    effective_verified = set(checkpoint.completed_pair_keys) | set(
        reconciled_map.keys()
    )
    pending_keys = tuple(
        sorted(manifest_set - effective_verified - set(failed_map.keys()))
    )

    stage: Any = checkpoint.stage
    if not pending_keys and not failed_map and effective_verified == manifest_set:
        if stage in ("INIT", "AUDIT_IN_PROGRESS", "STOPPED_WALL_CLOCK_LIMIT"):
            stage = "AUDIT_COMPLETE"

    return checkpoint.model_copy(
        update={
            "updated_at_utc": datetime.now(UTC),
            "stage": stage,
            "reconciled_legacy_pilot_results": reconciled_map,
            "failed_pair_results": failed_map,
            "pending_pair_keys": pending_keys,
        }
    )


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
            "expires_at_utc": (
                now + timedelta(seconds=self.lease_ttl_seconds)
            ).isoformat(),
        }
        payload = (json.dumps(new_lease, indent=2, sort_keys=True) + "\n").encode(
            "utf-8"
        )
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
        payload = (json.dumps(released, indent=2, sort_keys=True) + "\n").encode(
            "utf-8"
        )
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
        allowed_prior_bundle_sha256s: frozenset[str] | set[str] | None = None,
    ) -> ArchiveAuditCheckpoint:
        """Load and verify the latest Drive checkpoint, or initialize a fresh v1 checkpoint.

        Supports explicit, audited migration from an approved prior source bundle SHA-256
        (e.g., PR #69 v34 checkpoint) when `manifest_fingerprint` matches identically,
        so verified streaming SHA-256 evidence is never wiped on bundle upgrades.
        """
        ptr_meta = self.drive.find_child(
            self.checkpoints_folder_id,
            CHECKPOINT_LATEST_FILENAME,
            fail_on_duplicate=True,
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
                reconciled_legacy_pilot_results={},
                failed_pair_results={},
                pending_pair_keys=tuple(sorted(set(manifest_pair_keys))),
                spatial_coverage_state={},
                batch_commit_journal=(),
                drive_scientific_bytes_read=0,
                raw_viirs_bytes_downloaded=0,
                wall_seconds_elapsed=0.0,
            )

        ptr_txt = self.drive.read_text_file(str(ptr_meta["id"]))
        pointer = json.loads(ptr_txt)
        if not isinstance(pointer, dict):
            raise CheckpointCompatibilityError(
                "checkpoint_latest.json is not a JSON object."
            )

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

        allowed_prior = (
            {s.lower() for s in allowed_prior_bundle_sha256s}
            if allowed_prior_bundle_sha256s is not None
            else set(APPROVED_PRIOR_BUNDLE_SHA256S)
        )
        if ckpt.source_bundle_sha256.lower() != self.source_bundle_sha256.lower():
            if ckpt.source_bundle_sha256.lower() in allowed_prior:
                ckpt = ckpt.model_copy(
                    update={
                        "schema_version": "afet360.wildfire.archive_audit_checkpoint.v3",
                        "previous_source_bundle_sha256": ckpt.source_bundle_sha256,
                        "source_bundle_sha256": self.source_bundle_sha256,
                        "migrated_from_checkpoint_version": ckpt.checkpoint_version,
                        "migration_reason": (
                            f"APPROVED_BUNDLE_UPGRADE_MIGRATION_FROM_V{ckpt.checkpoint_version}"
                        ),
                        "updated_at_utc": datetime.now(UTC),
                    }
                )
            elif strict_compatibility:
                raise CheckpointCompatibilityError(
                    f"Checkpoint source_bundle_sha256 mismatch: "
                    f"remote={ckpt.source_bundle_sha256} != current={self.source_bundle_sha256}"
                )

        # Verify completed + reconciled keys are a subset of current manifest
        manifest_set = set(manifest_pair_keys)
        unknown_completed = (
            set(ckpt.completed_pair_keys)
            | set(ckpt.reconciled_legacy_pilot_results.keys())
        ) - manifest_set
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
        ptr_bytes = (json.dumps(pointer, indent=2, sort_keys=True) + "\n").encode(
            "utf-8"
        )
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
    spatial_coverage_state: dict[str, Any] | None = None,
) -> ArchiveAuditCheckpoint:
    """Merge newly audited batch records into checkpoint state with exact set tracking."""
    completed_results = dict(checkpoint.completed_pair_results)
    failed_results = dict(checkpoint.failed_pair_results)
    reconciled_results = dict(checkpoint.reconciled_legacy_pilot_results)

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
            reconciled_results.pop(rec.pair_key, None)
        else:
            failed_results[rec.pair_key] = summary_rec
            completed_results.pop(rec.pair_key, None)

    manifest_set = set(manifest_pair_keys)
    completed_keys = tuple(sorted(set(completed_results.keys()) & manifest_set))
    effective_verified = set(completed_keys) | (
        set(reconciled_results.keys()) & manifest_set
    )
    unresolved_failed = set(failed_results.keys()) - set(reconciled_results.keys())
    pending_keys = tuple(sorted(manifest_set - effective_verified - unresolved_failed))

    if stopped_wall_clock:
        stage: Any = "STOPPED_WALL_CLOCK_LIMIT"
    elif (
        not pending_keys
        and not unresolved_failed
        and effective_verified == manifest_set
    ):
        stage = "AUDIT_COMPLETE"
    else:
        stage = "AUDIT_IN_PROGRESS"

    merged_spatial = (
        merge_spatial_coverage_states(
            checkpoint.spatial_coverage_state, spatial_coverage_state
        )
        if spatial_coverage_state is not None
        else checkpoint.spatial_coverage_state
    )

    return checkpoint.model_copy(
        update={
            "updated_at_utc": datetime.now(UTC),
            "stage": stage,
            "completed_pair_keys": completed_keys,
            "completed_pair_results": completed_results,
            "reconciled_legacy_pilot_results": reconciled_results,
            "failed_pair_results": failed_results,
            "pending_pair_keys": pending_keys,
            "spatial_coverage_state": merged_spatial,
            "drive_scientific_bytes_read": max(
                checkpoint.drive_scientific_bytes_read, drive_scientific_bytes_read
            ),
            "wall_seconds_elapsed": wall_seconds_elapsed,
        }
    )


def assess_checkpoint_spatial_completeness(
    *,
    checkpoint: ArchiveAuditCheckpoint,
    manifest_pair_keys: Iterable[str],
) -> dict[str, Any]:
    """Check whether checkpoint.spatial_coverage_state covers all verified manifest pairs.

    Explicitly documents that prior v34 checkpoints and saved `archive_audit_records.jsonl.gz`
    only retain aggregate cell counts (not per-cell IDs), so cell-level coverage cannot be
    safely reconstructed from audit artifacts and must be rebuilt during dataset production
    streaming when incomplete.
    """
    acc = SpatialCoverageAccumulator.from_state_dict(checkpoint.spatial_coverage_state)
    is_complete, matched_cnt, expected_total, missing_cnt = acc.assess_completeness(
        manifest_pair_keys
    )
    return {
        "spatial_coverage_complete": is_complete,
        "state_has_exact_pair_tracking": acc.state_has_exact_pair_tracking,
        "accumulated_pair_count": matched_cnt,
        "expected_total_pairs": expected_total,
        "missing_spatial_pair_count": missing_cnt,
        "can_reconstruct_from_audit_artifacts": False,
        "requires_dataset_stream_reconstruction": not is_complete,
        "reconstruction_source": acc.reconstruction_source,
    }
