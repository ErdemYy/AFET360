"""Leakage-free splitting, temporal embargo, spatial block CV, and fold preprocessing."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass(frozen=True)
class SplitIndices:
    """Disjoint index sets for train, validation, test, and optional spatial holdout."""

    train: np.ndarray[Any, np.dtype[np.intp]]
    val: np.ndarray[Any, np.dtype[np.intp]]
    test: np.ndarray[Any, np.dtype[np.intp]]
    spatial_holdout: np.ndarray[Any, np.dtype[np.intp]] | None = None


def chronological_split_with_embargo(
    timestamps: np.ndarray[Any, Any],
    train_end: Any,
    val_end: Any,
    embargo_steps: int,
) -> SplitIndices:
    """Create strict chronological train/val/test splits with an embargo gap.

    Args:
        timestamps: 1D sortable array of time indices (e.g., integer months or dates).
        train_end: Inclusive upper bound for training timestamps.
        val_end: Inclusive upper bound for validation timestamps.
        embargo_steps: Number of unique time steps to exclude after train_end and val_end.
    """
    if embargo_steps < 0:
        raise ValueError("embargo_steps must be >= 0")

    unique_times = np.unique(timestamps)
    train_cutoff_pos = int(np.searchsorted(unique_times, train_end, side="right")) - 1
    val_start_pos = train_cutoff_pos + 1 + embargo_steps
    val_cutoff_pos = int(np.searchsorted(unique_times, val_end, side="right")) - 1
    test_start_pos = val_cutoff_pos + 1 + embargo_steps

    train_mask = timestamps <= train_end
    if val_start_pos < len(unique_times) and val_start_pos <= val_cutoff_pos:
        val_start_time = unique_times[val_start_pos]
        val_mask = (timestamps >= val_start_time) & (timestamps <= val_end)
    else:
        val_mask = np.zeros(len(timestamps), dtype=bool)

    if test_start_pos < len(unique_times):
        test_start_time = unique_times[test_start_pos]
        test_mask = timestamps >= test_start_time
    else:
        test_mask = np.zeros(len(timestamps), dtype=bool)

    return SplitIndices(
        train=np.flatnonzero(train_mask),
        val=np.flatnonzero(val_mask),
        test=np.flatnonzero(test_mask),
    )


@dataclass(frozen=True)
class DroughtChronologicalSplit:
    """Chronological drought split with explicit embargo size."""

    train_indices: np.ndarray[Any, np.dtype[np.intp]]
    val_indices: np.ndarray[Any, np.dtype[np.intp]]
    test_indices: np.ndarray[Any, np.dtype[np.intp]]
    embargo_size: int


def chronological_drought_split(
    years: np.ndarray[Any, Any],
    *,
    lead_months: int,
    index_scale_months: int = 3,
    train_end_year: int = 2015,
    val_end_year: int = 2020,
) -> DroughtChronologicalSplit:
    """Strict chronological drought split (1991-2015 / 2016-2020 / 2021-2025) with embargo=max(L, k-1)."""
    embargo = max(int(lead_months), int(index_scale_months) - 1)
    idx = np.arange(len(years), dtype=np.int64)
    yr = np.asarray(years, dtype=np.int64)
    train_positions = np.flatnonzero(yr <= train_end_year)
    val_positions = np.flatnonzero(yr <= val_end_year)
    if len(train_positions) == 0 or len(val_positions) == 0:
        # Fallback proportional chronological split for short fixture series
        n = len(yr)
        t_end = int(n * 0.6)
        v_end = int(n * 0.8)
    else:
        t_end = int(train_positions[-1])
        v_end = int(val_positions[-1])
    sp = chronological_split_with_embargo(idx, train_end=t_end, val_end=v_end, embargo_steps=embargo)
    return DroughtChronologicalSplit(
        train_indices=sp.train,
        val_indices=sp.val,
        test_indices=sp.test,
        embargo_size=embargo,
    )


def spatial_block_split(
    x_coords_m: np.ndarray[Any, Any],
    y_coords_m: np.ndarray[Any, Any],
    *,
    block_size_m: float = 5000.0,
    n_folds: int = 5,
    seed: int = 42,
) -> list[tuple[np.ndarray[Any, np.dtype[np.intp]], np.ndarray[Any, np.dtype[np.intp]]]]:
    """Wrapper over spatial_block_kfold with float64 normalization."""
    return spatial_block_kfold(
        np.asarray(x_coords_m, dtype=np.float64),
        np.asarray(y_coords_m, dtype=np.float64),
        block_size_m=block_size_m,
        n_splits=n_folds,
        seed=seed,
    )


def assert_zero_group_leakage(
    train_groups: np.ndarray[Any, Any],
    val_groups: np.ndarray[Any, Any],
    test_groups: np.ndarray[Any, Any],
) -> None:
    """Assert zero event-group overlap across train, val, and test splits."""
    tr = {str(g) for g in train_groups if str(g) and str(g) not in ("none", "nan")}
    va = {str(g) for g in val_groups if str(g) and str(g) not in ("none", "nan")}
    te = {str(g) for g in test_groups if str(g) and str(g) not in ("none", "nan")}
    overlap = (tr & va) | (tr & te) | (va & te)
    if overlap:
        raise ValueError(f"Event-group leakage detected across splits: {len(overlap)} shared groups.")


def spatial_block_kfold(
    x_coords_m: np.ndarray[Any, np.dtype[np.float64]],
    y_coords_m: np.ndarray[Any, np.dtype[np.float64]],
    block_size_m: float = 5000.0,
    n_splits: int = 5,
    seed: int = 42,
) -> list[tuple[np.ndarray[Any, np.dtype[np.intp]], np.ndarray[Any, np.dtype[np.intp]]]]:
    """Deterministic spatial block k-fold CV (e.g., 5 km blocks for Rize LS-P1)."""
    if block_size_m <= 0:
        raise ValueError("block_size_m must be > 0")
    if n_splits < 2:
        raise ValueError("n_splits must be >= 2")

    bx = np.floor((x_coords_m - np.min(x_coords_m)) / block_size_m).astype(np.int64)
    by = np.floor((y_coords_m - np.min(y_coords_m)) / block_size_m).astype(np.int64)
    block_ids = bx * 1_000_000 + by
    unique_blocks = np.unique(block_ids)

    rng = np.random.default_rng(seed)
    shuffled_blocks = unique_blocks.copy()
    rng.shuffle(shuffled_blocks)

    folds: list[tuple[np.ndarray[Any, np.dtype[np.intp]], np.ndarray[Any, np.dtype[np.intp]]]] = []
    block_fold_map: dict[int, int] = {
        int(blk): idx % n_splits for idx, blk in enumerate(shuffled_blocks)
    }
    sample_folds = np.array([block_fold_map[int(b)] for b in block_ids], dtype=np.int64)

    for fold_idx in range(n_splits):
        val_idx = np.flatnonzero(sample_folds == fold_idx)
        train_idx = np.flatnonzero(sample_folds != fold_idx)
        folds.append((train_idx, val_idx))
    return folds


def verify_zero_leakage(
    splits: SplitIndices,
    timestamps: np.ndarray[Any, Any] | None = None,
    event_groups: np.ndarray[Any, Any] | None = None,
    spatial_blocks: np.ndarray[Any, Any] | None = None,
) -> dict[str, Any]:
    """Assert zero index, temporal, event-group, and spatial-holdout leakage."""
    sets: dict[str, set[int]] = {
        "train": set(int(i) for i in splits.train),
        "val": set(int(i) for i in splits.val),
        "test": set(int(i) for i in splits.test),
    }
    if splits.spatial_holdout is not None:
        sets["spatial_holdout"] = set(int(i) for i in splits.spatial_holdout)

    names = list(sets.keys())
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            overlap = sets[names[i]].intersection(sets[names[j]])
            if overlap:
                raise ValueError(
                    f"Index leakage detected between {names[i]} and {names[j]}: {len(overlap)} rows."
                )

    temporal_ok = True
    if timestamps is not None and len(splits.train) > 0 and len(splits.val) > 0:
        if np.max(timestamps[splits.train]) >= np.min(timestamps[splits.val]):
            raise ValueError("Temporal leakage: train max timestamp >= val min timestamp.")
    if timestamps is not None and len(splits.val) > 0 and len(splits.test) > 0:
        if np.max(timestamps[splits.val]) >= np.min(timestamps[splits.test]):
            raise ValueError("Temporal leakage: val max timestamp >= test min timestamp.")

    event_group_overlap = 0
    if event_groups is not None:
        train_g = set(event_groups[splits.train].tolist()) if len(splits.train) else set()
        val_g = set(event_groups[splits.val].tolist()) if len(splits.val) else set()
        test_g = set(event_groups[splits.test].tolist()) if len(splits.test) else set()
        event_group_overlap = (
            len(train_g & val_g) + len(train_g & test_g) + len(val_g & test_g)
        )
        if event_group_overlap > 0:
            raise ValueError(f"Event-group leakage detected: {event_group_overlap} shared groups.")

    spatial_overlap = 0
    if spatial_blocks is not None and splits.spatial_holdout is not None:
        holdout_b = set(spatial_blocks[splits.spatial_holdout].tolist())
        train_b = set(spatial_blocks[splits.train].tolist()) if len(splits.train) else set()
        spatial_overlap = len(holdout_b & train_b)
        if spatial_overlap > 0:
            raise ValueError(f"Spatial holdout leakage detected: {spatial_overlap} shared blocks.")

    return {
        "index_leakage": 0,
        "temporal_order_valid": temporal_ok,
        "event_group_leakage": event_group_overlap,
        "spatial_holdout_leakage": spatial_overlap,
        "counts": {k: len(v) for k, v in sets.items()},
    }


class FoldStandardScaler:
    """Fold-specific standardization fit strictly on training data to prevent leakage."""

    def __init__(self) -> None:
        self.mean_: np.ndarray[Any, np.dtype[np.float64]] | None = None
        self.std_: np.ndarray[Any, np.dtype[np.float64]] | None = None

    def fit(self, x_train: np.ndarray[Any, np.dtype[np.float64]]) -> FoldStandardScaler:
        self.mean_ = np.nanmean(x_train, axis=0)
        std = np.nanstd(x_train, axis=0)
        self.std_ = np.where(std == 0.0, 1.0, std)
        return self

    def transform(
        self, x: np.ndarray[Any, np.dtype[np.float64]]
    ) -> np.ndarray[Any, np.dtype[np.float64]]:
        if self.mean_ is None or self.std_ is None:
            raise RuntimeError("FoldStandardScaler must be fit on training fold before transform.")
        imputed = np.where(np.isnan(x), self.mean_, x)
        result: np.ndarray[Any, np.dtype[np.float64]] = (imputed - self.mean_) / self.std_
        return result
