"""Exact set-difference archive count reconciliation engine (8193 vs 8189 vs 8203).

Never classifies the 4-pair or 14-pair delta as duplicate or pilot data without
explicit `pair_key` set-difference evidence.
"""

from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime
from hashlib import sha256
import json
from typing import Any, Final, Literal

from .contracts import (
    ArchiveFileAuditRecord,
    CountReconciliationReport,
    LegacyPilotReconciliationArtifact,
    LegacyPilotReconciliationRecord,
)

RECONCILIATION_SCHEMA_VERSION: Final = "afet360.wildfire.count_reconciliation.v1"

# Verified canonical 5 legacy pkg-04 pilot-reuse pair_keys (from real_pilot_quarantine
# bundle real-pilot-pkg-04-pilot-s001-20261202T141713Z)
LEGACY_PKG04_PILOT_REUSE_PAIR_KEYS: Final[tuple[str, ...]] = (
    "NOAA-20_20210501T110000.000Z",
    "NOAA-20_20210501T231800.000Z",
    "Suomi-NPP_20210501T003000.000Z",
    "Suomi-NPP_20210501T100600.000Z",
    "Suomi-NPP_20210501T114800.000Z",
)

# Verified canonical 4 seasonal overflow pair_keys (from inventory_overflow_plan.json)
SEASONAL_OVERFLOW_4_PAIR_KEYS: Final[tuple[str, ...]] = (
    "NOAA-20_20251031T114800.000Z",
    "NOAA-21_20251031T231800.000Z",
    "Suomi-NPP_20251031T113000.000Z",
    "Suomi-NPP_20251031T234800.000Z",
)

# Verified canonical 14 Phase 4A-R3 local Jul-2021 contiguous block pair_keys
# (block_2021_fire_season_jul15_18, all 14 confirmed in pkg-05 of the 8,189 manifest)
LOCAL_JUL2021_BLOCK_14_PAIR_KEYS: Final[tuple[str, ...]] = (
    "NOAA-20_20210715T105400.000Z",
    "NOAA-20_20210715T231200.000Z",
    "NOAA-20_20210716T005400.000Z",
    "NOAA-20_20210716T103600.000Z",
    "NOAA-20_20210716T121200.000Z",
    "NOAA-20_20210716T121800.000Z",
    "NOAA-20_20210716T225400.000Z",
    "Suomi-NPP_20210715T002400.000Z",
    "Suomi-NPP_20210715T100000.000Z",
    "Suomi-NPP_20210715T100600.000Z",
    "Suomi-NPP_20210715T114200.000Z",
    "Suomi-NPP_20210716T000600.000Z",
    "Suomi-NPP_20210716T094200.000Z",
    "Suomi-NPP_20210716T112400.000Z",
)


def reconcile_legacy_pilot_reuse_records(
    *,
    audit_records: list[ArchiveFileAuditRecord],
    ledger_pair_records: dict[str, dict[str, Any]],
    package_index_by_pair: dict[str, str],
    quarantine_bundle_id: str | None = "real-pilot-pkg-04-pilot-s001-20261202T141713Z",
) -> LegacyPilotReconciliationArtifact:
    """Create an append-only evidenced reconciliation artifact for legacy pkg-04 pilot reuse.

    Fail-closed rules:
    - NEVER mutates commit_journal.jsonl or fabricates PAIR_COMMITTED events.
    - Preserves original audit qc_status='FAIL' and failure_reasons=('missing_in_commit_journal',).
    - Accepts VERIFIED_LEGACY_PILOT_REUSE ONLY when ALL 8 independent physical/hash/schema/package
      checks pass, failure_reasons is exclusively ('missing_in_commit_journal',), package_id == 'pkg-04',
      and production_ledger explicitly records reused_from_pilot=True + matching output_sha256.
    - Any candidate failing even a single condition is placed in `rejected_candidates`.
    """
    now = datetime.now(UTC)
    verified: list[LegacyPilotReconciliationRecord] = []
    rejected: list[dict[str, Any]] = []

    for rec in sorted(audit_records, key=lambda r: r.pair_key):
        if rec.qc_status == "PASS":
            continue
        reasons: list[str] = []
        lrec = ledger_pair_records.get(rec.pair_key)

        if rec.qc_status != "FAIL":
            reasons.append(f"unsupported_original_qc_status:{rec.qc_status}")
        if rec.failure_reasons != ("missing_in_commit_journal",):
            reasons.append(
                f"non_exclusive_journal_failure:{list(rec.failure_reasons)}"
            )
        if rec.package_id != "pkg-04" or package_index_by_pair.get(rec.pair_key) != "pkg-04":
            reasons.append(f"not_pkg04:{rec.package_id}")
        if not rec.file_exists:
            reasons.append("file_missing")
        if not rec.byte_size_matches or rec.real_byte_size <= 0:
            reasons.append("byte_size_mismatch")
        if not rec.hash_verified_independently or not rec.computed_streaming_sha256:
            reasons.append("hash_not_verified_independently")
        if not rec.hash_matches_manifest:
            reasons.append("hash_mismatch_manifest")
        if not rec.drive_metadata_hash_matches:
            reasons.append("drive_metadata_hash_mismatch")
        if not rec.schema_valid:
            reasons.append("schema_invalid")
        if not rec.package_parity:
            reasons.append("package_parity_failed")
        if rec.duplicate_remote_file_count != 1:
            reasons.append(
                f"duplicate_remote_file_count:{rec.duplicate_remote_file_count}"
            )

        if not isinstance(lrec, dict):
            reasons.append("missing_in_production_ledger")
        else:
            if lrec.get("status") != "COMPLETED":
                reasons.append(f"ledger_status_not_completed:{lrec.get('status')}")
            if lrec.get("reused_from_pilot") is not True:
                reasons.append("ledger_reused_from_pilot_not_true")
            ledger_sha = str(lrec.get("output_sha256") or "").lower()
            if (
                not rec.computed_streaming_sha256
                or ledger_sha != rec.computed_streaming_sha256.lower()
            ):
                reasons.append("ledger_output_sha256_mismatch")

        if reasons:
            rejected.append(
                {
                    "pair_key": rec.pair_key,
                    "package_id": rec.package_id,
                    "original_qc_status": rec.qc_status,
                    "rejection_reasons": reasons,
                }
            )
            continue

        assert rec.computed_streaming_sha256 is not None
        verified.append(
            LegacyPilotReconciliationRecord(
                pair_key=rec.pair_key,
                package_id="pkg-04",
                original_audit_qc_status="FAIL",
                original_failure_reasons=("missing_in_commit_journal",),
                reconciled_status="VERIFIED_LEGACY_PILOT_REUSE",
                computed_streaming_sha256=rec.computed_streaming_sha256,
                real_byte_size=rec.real_byte_size,
                quarantine_bundle_id=quarantine_bundle_id,
                reconciled_at_utc=now,
                justification_note=(
                    "Independent SHA-256, manifest/Drive hashes, byte size, coverage schema, "
                    "pkg-04 parity, single remote file, and ledger reused_from_pilot=true "
                    "all verified; original commit_journal.jsonl untouched."
                ),
            )
        )

    artifact = LegacyPilotReconciliationArtifact(
        created_at_utc=now,
        reconciled_count=len(verified),
        rejected_candidates=tuple(rejected),
        records=tuple(verified),
    )
    canonical_bytes = json.dumps(
        artifact.model_dump(mode="json", exclude={"artifact_sha256"}),
        sort_keys=True,
    ).encode("utf-8")
    return artifact.model_copy(
        update={"artifact_sha256": sha256(canonical_bytes).hexdigest()}
    )


def _find_duplicates(keys: list[str]) -> tuple[str, ...]:
    counts = Counter(keys)
    return tuple(sorted(k for k, c in counts.items() if c > 1))


def reconcile_archive_counts(
    *,
    reference_baseline_count: int,
    manifest_pair_keys: list[str],
    drive_processed_pair_keys: list[str],
    ledger_completed_pair_keys: list[str],
    journal_committed_pair_keys: list[str],
    cumulative_viirs_counter_reported: int,
    overflow_pair_keys: list[str] | None = None,
    pilot_reused_pair_keys: list[str] | None = None,
    local_historical_block_pair_keys: list[str] | None = None,
    drive_audit_executed: bool = True,
) -> CountReconciliationReport:
    """Reconcile baseline (8193), final manifest (8189), and cumulative counter (8203) by sets."""
    manifest_dupes = _find_duplicates(manifest_pair_keys)
    drive_dupes = _find_duplicates(drive_processed_pair_keys)

    manifest_set = set(manifest_pair_keys)
    drive_set = set(drive_processed_pair_keys)
    ledger_set = set(ledger_completed_pair_keys)
    journal_set = set(journal_committed_pair_keys)

    overflow_set = set(overflow_pair_keys or [])
    pilot_set = set(pilot_reused_pair_keys or [])
    local_block_set = set(local_historical_block_pair_keys or [])

    # Exact set differences
    out_of_manifest_drive = tuple(sorted(drive_set - manifest_set))
    missing_from_drive = tuple(sorted(manifest_set - drive_set))
    local_overlap_manifest = tuple(sorted(local_block_set & manifest_set))
    local_outside_manifest = tuple(sorted(local_block_set - manifest_set))

    # Verified overflow pairs must be disjoint from the final manifest
    verified_overflow = tuple(sorted(overflow_set - manifest_set))
    verified_pilot = tuple(sorted(pilot_set & manifest_set))

    delta_baseline_manifest = reference_baseline_count - len(manifest_set)
    delta_cumulative_manifest = cumulative_viirs_counter_reported - len(manifest_set)

    unexplained_baseline = max(0, abs(delta_baseline_manifest - len(verified_overflow)))

    # Cumulative counter difference is explained ONLY by verified local historical block
    # pairs that were added separately in compute_remaining_inventory() (or explicit out-of-manifest).
    explained_cumulative = len(local_block_set) + len(out_of_manifest_drive)
    unexplained_cumulative = max(0, abs(delta_cumulative_manifest - explained_cumulative))

    notes: list[str] = []
    if len(verified_overflow) > 0:
        notes.append(
            f"Baseline-to-manifest delta ({delta_baseline_manifest}) matched by "
            f"{len(verified_overflow)} verified overflow pair_keys disjoint from final manifest."
        )
    if len(local_block_set) > 0:
        notes.append(
            f"Cumulative counter delta ({delta_cumulative_manifest}) compared against "
            f"{len(local_block_set)} local Jul-2021 block pair_keys "
            f"({len(local_overlap_manifest)} overlap manifest, "
            f"{len(local_outside_manifest)} outside manifest)."
        )
    if not drive_audit_executed:
        notes.append(
            "Drive processed/ directory audit not yet executed in this offline run; "
            "final reconciliation requires live Kaggle Drive set-difference execution."
        )

    canonical_status: Literal[
        "VERIFIED_CANONICAL_8189_COMPLETE",
        "INCOMPLETE_OR_DEFECTIVE",
        "PENDING_DRIVE_AUDIT",
    ]
    if not drive_audit_executed:
        canonical_status = "PENDING_DRIVE_AUDIT"
    elif (
        len(missing_from_drive) == 0
        and len(out_of_manifest_drive) == 0
        and len(manifest_dupes) == 0
        and len(drive_dupes) == 0
        and len(manifest_set) == len(drive_set) == len(ledger_set)
    ):
        canonical_status = "VERIFIED_CANONICAL_8189_COMPLETE"
    else:
        canonical_status = "INCOMPLETE_OR_DEFECTIVE"

    hist_counter_status: Literal[
        "EXPLAINED_DOUBLE_COUNTED_LOCAL_BLOCK",
        "UNEXPLAINED_HISTORICAL_DELTA_OPEN",
        "EXACT_MATCH",
    ]
    if delta_cumulative_manifest == 0:
        hist_counter_status = "EXACT_MATCH"
    elif unexplained_cumulative == 0 and len(local_overlap_manifest) == len(local_block_set) and len(local_block_set) > 0:
        hist_counter_status = "EXPLAINED_DOUBLE_COUNTED_LOCAL_BLOCK"
    else:
        hist_counter_status = "UNEXPLAINED_HISTORICAL_DELTA_OPEN"

    status: Literal[
        "FULLY_RECONCILED_BY_SET_PROOF",
        "PARTIALLY_RECONCILED_PENDING_DRIVE_AUDIT",
        "UNEXPLAINED_DISCREPANCY_BLOCKED",
    ]
    if not drive_audit_executed:
        status = "PARTIALLY_RECONCILED_PENDING_DRIVE_AUDIT"
    elif (
        unexplained_baseline == 0
        and unexplained_cumulative == 0
        and len(missing_from_drive) == 0
        and len(manifest_dupes) == 0
        and len(drive_dupes) == 0
    ):
        status = "FULLY_RECONCILED_BY_SET_PROOF"
    else:
        status = "UNEXPLAINED_DISCREPANCY_BLOCKED"

    return CountReconciliationReport(
        reconciled_at_utc=datetime.now(UTC),
        reference_baseline_count=reference_baseline_count,
        final_manifest_unique_count=len(manifest_set),
        cumulative_viirs_counter_reported=cumulative_viirs_counter_reported,
        drive_processed_unique_count=len(drive_set),
        ledger_completed_unique_count=len(ledger_set),
        journal_committed_unique_count=len(journal_set),
        delta_baseline_minus_manifest=delta_baseline_manifest,
        delta_cumulative_minus_manifest=delta_cumulative_manifest,
        overflow_pairs_verified=verified_overflow,
        pilot_reused_pairs_verified=verified_pilot,
        local_historical_block_pairs_verified=tuple(sorted(local_block_set)),
        local_historical_overlap_with_manifest=local_overlap_manifest,
        local_historical_outside_manifest=local_outside_manifest,
        out_of_manifest_drive_files=out_of_manifest_drive,
        missing_from_drive_files=missing_from_drive,
        duplicate_pair_keys_in_manifest=manifest_dupes,
        duplicate_pair_keys_in_drive=drive_dupes,
        unexplained_baseline_delta_count=unexplained_baseline,
        unexplained_cumulative_delta_count=unexplained_cumulative,
        canonical_archive_integrity_status=canonical_status,
        historical_cumulative_counter_status=hist_counter_status,
        reconciliation_status=status,
        notes=tuple(notes),
    )
