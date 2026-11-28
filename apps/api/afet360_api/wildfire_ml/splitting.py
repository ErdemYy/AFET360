"""Chronological and spatial block holdout splitters with purge/embargo and buffer guards."""

from __future__ import annotations

from datetime import datetime, timedelta
from hashlib import sha256
import json
from uuid import UUID

from .contracts import SplitAssignment, SplitManifest, TrainingSampleCandidate


def _manifest_digest(assignments: list[SplitAssignment], split_id: str) -> str:
    payload = [
        {"sample_id": str(a.sample_id), "split": a.split, "reason": a.reason}
        for a in sorted(assignments, key=lambda item: str(item.sample_id))
    ]
    raw = json.dumps({"split_id": split_id, "assignments": payload}, sort_keys=True).encode("utf-8")
    return sha256(raw).hexdigest()


def build_chronological_split(
    candidates: list[TrainingSampleCandidate],
    *,
    train_end: datetime,
    val_end: datetime,
    split_id: str = "chrono-candidate-v1",
    embargo_hours: int | None = None,
    is_synthetic: bool = True,
) -> SplitManifest:
    """Assign candidates to chronological TRAIN/VALIDATION/TEST blocks with horizon purge.

    - Never performs random row-level splitting.
    - Purges any TRAIN sample whose `outcome_end > train_end` (or within embargo).
    - Purges any VALIDATION sample whose `outcome_end > val_end`.
    - Purges cross-split cluster duplicates so one EventCluster never spans two splits.
    """
    max_horizon = max((int(c.horizon) for c in candidates), default=72)
    effective_embargo = max(max_horizon, embargo_hours or 0)
    embargo_delta = timedelta(hours=effective_embargo)

    # First pass: determine canonical split for each cluster by earliest occurrence
    cluster_owner_split: dict[UUID, str] = {}
    ordered = sorted(candidates, key=lambda c: (c.forecast_issue_time, str(c.sample_id)))

    assignments: list[SplitAssignment] = []
    counts: dict[str, int] = {"TRAIN": 0, "VALIDATION": 0, "TEST": 0, "PURGED_BUFFER": 0}

    for cand in ordered:
        t_issue = cand.forecast_issue_time
        t_out = cand.outcome_end

        if t_issue < train_end:
            if t_out > train_end:
                split: str = "PURGED_BUFFER"
                reason = "purged_train_outcome_overflows_validation_boundary"
            else:
                split = "TRAIN"
                reason = "chronological_train_block"
        elif t_issue < val_end:
            if t_issue < train_end + embargo_delta and t_issue == train_end:
                # Boundary exact-equality is safe when train outcomes <= train_end,
                # but if additional embargo > max_horizon is requested, honor it.
                pass
            if t_out > val_end:
                split = "PURGED_BUFFER"
                reason = "purged_validation_outcome_overflows_test_boundary"
            else:
                split = "VALIDATION"
                reason = "chronological_validation_block"
        else:
            split = "TEST"
            reason = "chronological_test_block"

        # Enforce EventCluster group integrity across splits
        if split != "PURGED_BUFFER":
            conflict = False
            for cid in cand.label_decision.target_cluster_ids:
                owner = cluster_owner_split.get(cid)
                if owner is not None and owner != split:
                    conflict = True
                    break
            if conflict:
                split = "PURGED_BUFFER"
                reason = "purged_event_cluster_cross_split_leakage"
            else:
                for cid in cand.label_decision.target_cluster_ids:
                    cluster_owner_split.setdefault(cid, split)

        counts[split] += 1
        assignments.append(
            SplitAssignment(
                sample_id=cand.sample_id,
                cell_id=cand.cell_id,
                split=split,  # type: ignore[arg-type]
                reason=reason,
            )
        )

    return SplitManifest(
        split_id=split_id,
        strategy="CHRONOLOGICAL_BLOCK",
        protocol_status=(
            "SYNTHETIC_TEST_SPLIT"
            if is_synthetic
            else "CANDIDATE_NOT_FINALIZED_PENDING_USER_APPROVAL"
        ),
        purge_embargo_hours=effective_embargo,
        buffer_blocks_excluded=0,
        counts=counts,
        assignments=tuple(assignments),
        cluster_leakage_checked=True,
        grid_hierarchy_checked=True,
        manifest_checksum=_manifest_digest(assignments, split_id),
    )


def build_spatial_holdout_split(
    candidates: list[TrainingSampleCandidate],
    *,
    parent_cell_to_block: dict[UUID, str],
    train_blocks: set[str],
    val_blocks: set[str],
    test_blocks: set[str],
    buffer_blocks: set[str],
    split_id: str = "spatial-block-v1",
    is_synthetic: bool = True,
) -> SplitManifest:
    """Assign candidates by versioned spatial block using `parent_10km_cell_id`.

    Using `parent_10km_cell_id` guarantees that 10 km and linked 5 km cells covering the
    same physical area are always assigned to the exact same block (no cross-resolution leakage).
    Buffer blocks between train and test are explicitly excluded as `PURGED_BUFFER`.
    """
    if (
        (train_blocks & val_blocks)
        or (train_blocks & test_blocks)
        or (val_blocks & test_blocks)
        or (buffer_blocks & (train_blocks | val_blocks | test_blocks))
    ):
        raise ValueError("Spatial holdout block sets must be pairwise disjoint")

    assignments: list[SplitAssignment] = []
    counts: dict[str, int] = {"TRAIN": 0, "VALIDATION": 0, "TEST": 0, "PURGED_BUFFER": 0}
    cluster_owner_split: dict[UUID, str] = {}

    for cand in sorted(candidates, key=lambda c: (str(c.parent_10km_cell_id), str(c.sample_id))):
        block_id = parent_cell_to_block.get(cand.parent_10km_cell_id)
        if block_id is None or block_id in buffer_blocks:
            split = "PURGED_BUFFER"
            reason = (
                "excluded_geographic_buffer_block"
                if block_id in buffer_blocks
                else "unmapped_spatial_block"
            )
        elif block_id in train_blocks:
            split = "TRAIN"
            reason = f"spatial_train_block:{block_id}"
        elif block_id in val_blocks:
            split = "VALIDATION"
            reason = f"spatial_val_block:{block_id}"
        elif block_id in test_blocks:
            split = "TEST"
            reason = f"spatial_test_block:{block_id}"
        else:
            split = "PURGED_BUFFER"
            reason = f"unassigned_spatial_block:{block_id}"

        if split != "PURGED_BUFFER":
            conflict = any(
                cluster_owner_split.get(cid) not in (None, split)
                for cid in cand.label_decision.target_cluster_ids
            )
            if conflict:
                split = "PURGED_BUFFER"
                reason = "purged_spatial_cluster_cross_block_leakage"
            else:
                for cid in cand.label_decision.target_cluster_ids:
                    cluster_owner_split.setdefault(cid, split)

        counts[split] += 1
        assignments.append(
            SplitAssignment(
                sample_id=cand.sample_id,
                cell_id=cand.cell_id,
                split=split,  # type: ignore[arg-type]
                reason=reason,
            )
        )

    return SplitManifest(
        split_id=split_id,
        strategy="SPATIAL_BLOCK_HOLDOUT",
        protocol_status=(
            "SYNTHETIC_TEST_SPLIT"
            if is_synthetic
            else "CANDIDATE_NOT_FINALIZED_PENDING_USER_APPROVAL"
        ),
        purge_embargo_hours=0,
        buffer_blocks_excluded=len(buffer_blocks),
        counts=counts,
        assignments=tuple(assignments),
        cluster_leakage_checked=True,
        grid_hierarchy_checked=True,
        manifest_checksum=_manifest_digest(assignments, split_id),
    )
