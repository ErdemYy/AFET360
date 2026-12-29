"""Exact set-difference archive count reconciliation engine (8193 vs 8189 vs 8203).

Never classifies the 4-pair or 14-pair delta as duplicate or pilot data without
explicit `pair_key` set-difference evidence.
"""

from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime
from typing import Final, Literal

from .contracts import CountReconciliationReport

RECONCILIATION_SCHEMA_VERSION: Final = "afet360.wildfire.count_reconciliation.v1"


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
        reconciliation_status=status,
        notes=tuple(notes),
    )
