"""Common Multi-Hazard Data Importer Orchestration Engine (INTEGRATION-01).

Provides unified dry-run, streaming SHA-256 verification, license enforcement,
active-vs-superseded revision checks, real-vs-synthetic separation, duplicate
protection, idempotency verification, atomic transactions, and persistent audit
journal / quarantine logging in integration.import_audit_journal and
integration.import_quarantine.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
import json
from typing import Any

from sqlalchemy import Connection, text

from .artifact_registry import ArtifactSpec, VerifiedArtifactRecord, verify_artifact


@dataclass(frozen=True)
class ImportBatchResult:
    run_id: str
    hazard_module: str
    dataset_id: str
    revision_tag: str
    execution_mode: str  # DRY_RUN | IMPORT
    outcome_status: (
        str  # DRY_RUN_READY | IMPORTED | IDEMPOTENT_NOOP | QUARANTINED | FAILED
    )
    artifact_sha256: str | None
    rows_read: int
    rows_inserted: int
    rows_skipped_duplicate: int
    reason: str | None = None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


BatchLoader = Callable[[Connection, VerifiedArtifactRecord], tuple[int, int, int]]
"""Callable returning (rows_read, rows_inserted, rows_skipped_duplicate) using ON CONFLICT DO NOTHING."""


def _record_quarantine(
    conn: Connection,
    spec: ArtifactSpec,
    verified: VerifiedArtifactRecord,
    reason_code: str,
    reason_detail: str,
) -> None:
    quarantine_key = (
        f"{spec.hazard_module}:{spec.dataset_id}:{spec.active_revision}:{reason_code}"
    )
    conn.execute(
        text(
            """
            INSERT INTO integration.import_quarantine (
                quarantine_key, hazard_module, dataset_id, revision_tag,
                artifact_path, expected_sha256, actual_sha256,
                reason_code, reason_detail
            )
            VALUES (
                :qkey, :hazard, :dataset_id, :rev,
                :path, :expected_sha, :actual_sha,
                :reason_code, :reason_detail
            )
            ON CONFLICT (quarantine_key) DO UPDATE SET
                actual_sha256 = EXCLUDED.actual_sha256,
                reason_detail = EXCLUDED.reason_detail,
                quarantined_at_utc = NOW()
            """
        ),
        {
            "qkey": quarantine_key,
            "hazard": spec.hazard_module,
            "dataset_id": spec.dataset_id,
            "rev": spec.active_revision,
            "path": spec.file_path,
            "expected_sha": spec.expected_sha256,
            "actual_sha": verified.sha256,
            "reason_code": reason_code,
            "reason_detail": reason_detail,
        },
    )


def _record_audit(
    conn: Connection,
    *,
    run_id: str,
    spec: ArtifactSpec,
    artifact_sha256: str,
    execution_mode: str,
    outcome_status: str,
    rows_read: int,
    rows_inserted: int,
    rows_skipped_duplicate: int,
    started_at: datetime,
    details: dict[str, Any],
) -> None:
    conn.execute(
        text(
            """
            INSERT INTO integration.import_audit_journal (
                run_id, hazard_module, dataset_id, revision_tag,
                artifact_path, artifact_sha256, license_id, license_status,
                is_synthetic, is_superseded, execution_mode, outcome_status,
                rows_read, rows_inserted, rows_skipped_duplicate,
                started_at_utc, finished_at_utc, details_json
            )
            VALUES (
                :run_id, :hazard, :dataset_id, :rev,
                :path, :sha, :lic_id, :lic_status,
                :is_syn, :is_sup, :mode, :outcome,
                :r_read, :r_ins, :r_skip,
                :started_at, NOW(), CAST(:details AS jsonb)
            )
            ON CONFLICT (run_id, hazard_module, dataset_id, artifact_sha256, execution_mode)
            DO UPDATE SET
                outcome_status = EXCLUDED.outcome_status,
                rows_read = EXCLUDED.rows_read,
                rows_inserted = EXCLUDED.rows_inserted,
                rows_skipped_duplicate = EXCLUDED.rows_skipped_duplicate,
                finished_at_utc = NOW(),
                details_json = EXCLUDED.details_json
            """
        ),
        {
            "run_id": run_id,
            "hazard": spec.hazard_module,
            "dataset_id": spec.dataset_id,
            "rev": spec.active_revision,
            "path": spec.file_path,
            "sha": artifact_sha256,
            "lic_id": spec.license_id,
            "lic_status": spec.license_status,
            "is_syn": spec.is_synthetic,
            "is_sup": spec.is_superseded,
            "mode": execution_mode,
            "outcome": outcome_status,
            "r_read": rows_read,
            "r_ins": rows_inserted,
            "r_skip": rows_skipped_duplicate,
            "started_at": started_at,
            "details": json.dumps(details, sort_keys=True),
        },
    )


def orchestrate_artifact_import(
    conn: Connection,
    spec: ArtifactSpec,
    *,
    run_id: str,
    dry_run: bool = True,
    loader: BatchLoader | None = None,
) -> ImportBatchResult:
    """Validate and optionally import a single verified scientific artifact with full audit."""
    started_at = datetime.now(UTC)
    mode = "DRY_RUN" if dry_run else "IMPORT"
    verified = verify_artifact(spec)

    # Gate 1: Missing file -> ARTIFACT_NOT_FOUND quarantine
    if not verified.exists or verified.sha256 is None:
        _record_quarantine(
            conn,
            spec,
            verified,
            "ARTIFACT_NOT_FOUND",
            f"Artifact file not found at {spec.file_path}",
        )
        return ImportBatchResult(
            run_id=run_id,
            hazard_module=spec.hazard_module,
            dataset_id=spec.dataset_id,
            revision_tag=spec.active_revision,
            execution_mode=mode,
            outcome_status="QUARANTINED",
            artifact_sha256=None,
            rows_read=0,
            rows_inserted=0,
            rows_skipped_duplicate=0,
            reason="ARTIFACT_NOT_FOUND",
        )

    # Gate 2: SHA-256 mismatch
    if verified.status == "SHA256_MISMATCH":
        _record_quarantine(
            conn,
            spec,
            verified,
            "SHA256_MISMATCH",
            f"Expected {spec.expected_sha256}, computed {verified.sha256}",
        )
        _record_audit(
            conn,
            run_id=run_id,
            spec=spec,
            artifact_sha256=verified.sha256,
            execution_mode=mode,
            outcome_status="QUARANTINED",
            rows_read=0,
            rows_inserted=0,
            rows_skipped_duplicate=0,
            started_at=started_at,
            details={"reason": "SHA256_MISMATCH"},
        )
        return ImportBatchResult(
            run_id=run_id,
            hazard_module=spec.hazard_module,
            dataset_id=spec.dataset_id,
            revision_tag=spec.active_revision,
            execution_mode=mode,
            outcome_status="QUARANTINED",
            artifact_sha256=verified.sha256,
            rows_read=0,
            rows_inserted=0,
            rows_skipped_duplicate=0,
            reason="SHA256_MISMATCH",
        )

    # Gate 3: Superseded revision protection
    if spec.is_superseded:
        _record_quarantine(
            conn,
            spec,
            verified,
            "SUPERSEDED_REVISION",
            f"Revision {spec.active_revision} is superseded and excluded from active import.",
        )
        _record_audit(
            conn,
            run_id=run_id,
            spec=spec,
            artifact_sha256=verified.sha256,
            execution_mode=mode,
            outcome_status="QUARANTINED",
            rows_read=0,
            rows_inserted=0,
            rows_skipped_duplicate=0,
            started_at=started_at,
            details={"reason": "SUPERSEDED_REVISION"},
        )
        return ImportBatchResult(
            run_id=run_id,
            hazard_module=spec.hazard_module,
            dataset_id=spec.dataset_id,
            revision_tag=spec.active_revision,
            execution_mode=mode,
            outcome_status="QUARANTINED",
            artifact_sha256=verified.sha256,
            rows_read=0,
            rows_inserted=0,
            rows_skipped_duplicate=0,
            reason="SUPERSEDED_REVISION",
        )

    # Gate 4: License check
    if spec.license_status in ("BLOCKED", "UNVERIFIED"):
        _record_quarantine(
            conn,
            spec,
            verified,
            "LICENSE_BLOCKED",
            f"License {spec.license_id} has status {spec.license_status}.",
        )
        _record_audit(
            conn,
            run_id=run_id,
            spec=spec,
            artifact_sha256=verified.sha256,
            execution_mode=mode,
            outcome_status="QUARANTINED",
            rows_read=0,
            rows_inserted=0,
            rows_skipped_duplicate=0,
            started_at=started_at,
            details={"reason": "LICENSE_BLOCKED"},
        )
        return ImportBatchResult(
            run_id=run_id,
            hazard_module=spec.hazard_module,
            dataset_id=spec.dataset_id,
            revision_tag=spec.active_revision,
            execution_mode=mode,
            outcome_status="QUARANTINED",
            artifact_sha256=verified.sha256,
            rows_read=0,
            rows_inserted=0,
            rows_skipped_duplicate=0,
            reason="LICENSE_BLOCKED",
        )

    # Gate 5: Real vs synthetic guard
    if spec.is_synthetic:
        _record_quarantine(
            conn,
            spec,
            verified,
            "SYNTHETIC_REJECTED",
            "Synthetic artifacts are blocked from active scientific import.",
        )
        _record_audit(
            conn,
            run_id=run_id,
            spec=spec,
            artifact_sha256=verified.sha256,
            execution_mode=mode,
            outcome_status="QUARANTINED",
            rows_read=0,
            rows_inserted=0,
            rows_skipped_duplicate=0,
            started_at=started_at,
            details={"reason": "SYNTHETIC_REJECTED"},
        )
        return ImportBatchResult(
            run_id=run_id,
            hazard_module=spec.hazard_module,
            dataset_id=spec.dataset_id,
            revision_tag=spec.active_revision,
            execution_mode=mode,
            outcome_status="QUARANTINED",
            artifact_sha256=verified.sha256,
            rows_read=0,
            rows_inserted=0,
            rows_skipped_duplicate=0,
            reason="SYNTHETIC_REJECTED",
        )

    # Gate 6: Target schema/table existence verification (if declared)
    if spec.target_table and "." in spec.target_table:
        t_schema, t_name = spec.target_table.split(".", 1)
        exists = conn.scalar(
            text(
                "SELECT EXISTS (SELECT 1 FROM pg_tables WHERE schemaname = :s AND tablename = :t)"
            ),
            {"s": t_schema, "t": t_name},
        )
        if not exists:
            _record_quarantine(
                conn,
                spec,
                verified,
                "SCHEMA_VALIDATION_FAILED",
                f"Target table {spec.target_table} does not exist.",
            )
            _record_audit(
                conn,
                run_id=run_id,
                spec=spec,
                artifact_sha256=verified.sha256,
                execution_mode=mode,
                outcome_status="QUARANTINED",
                rows_read=0,
                rows_inserted=0,
                rows_skipped_duplicate=0,
                started_at=started_at,
                details={"reason": "SCHEMA_VALIDATION_FAILED"},
            )
            return ImportBatchResult(
                run_id=run_id,
                hazard_module=spec.hazard_module,
                dataset_id=spec.dataset_id,
                revision_tag=spec.active_revision,
                execution_mode=mode,
                outcome_status="QUARANTINED",
                artifact_sha256=verified.sha256,
                rows_read=0,
                rows_inserted=0,
                rows_skipped_duplicate=0,
                reason="SCHEMA_VALIDATION_FAILED",
            )

    if dry_run or loader is None:
        _record_audit(
            conn,
            run_id=run_id,
            spec=spec,
            artifact_sha256=verified.sha256,
            execution_mode=mode,
            outcome_status="DRY_RUN_READY",
            rows_read=0,
            rows_inserted=0,
            rows_skipped_duplicate=0,
            started_at=started_at,
            details={
                "size_bytes": verified.size_bytes,
                "target_table": spec.target_table,
            },
        )
        return ImportBatchResult(
            run_id=run_id,
            hazard_module=spec.hazard_module,
            dataset_id=spec.dataset_id,
            revision_tag=spec.active_revision,
            execution_mode=mode,
            outcome_status="DRY_RUN_READY",
            artifact_sha256=verified.sha256,
            rows_read=0,
            rows_inserted=0,
            rows_skipped_duplicate=0,
        )

    # Execute idempotent batch loader inside a savepoint for transaction safety
    with conn.begin_nested():
        rows_read, rows_inserted, rows_skipped = loader(conn, verified)

    outcome = (
        "IDEMPOTENT_NOOP" if rows_inserted == 0 and rows_skipped >= 0 else "IMPORTED"
    )
    _record_audit(
        conn,
        run_id=run_id,
        spec=spec,
        artifact_sha256=verified.sha256,
        execution_mode=mode,
        outcome_status=outcome,
        rows_read=rows_read,
        rows_inserted=rows_inserted,
        rows_skipped_duplicate=rows_skipped,
        started_at=started_at,
        details={"size_bytes": verified.size_bytes, "target_table": spec.target_table},
    )
    return ImportBatchResult(
        run_id=run_id,
        hazard_module=spec.hazard_module,
        dataset_id=spec.dataset_id,
        revision_tag=spec.active_revision,
        execution_mode=mode,
        outcome_status=outcome,
        artifact_sha256=verified.sha256,
        rows_read=rows_read,
        rows_inserted=rows_inserted,
        rows_skipped_duplicate=rows_skipped,
    )
