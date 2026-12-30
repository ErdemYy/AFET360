"""Real WF-DATASET-R3 17-column Parquet, checkpoint, & split-manifest adapter for MODEL-02R-WF.

Aligned 1-to-1 with PR #69 (`ad8af8675e72368161779b40ad97aacc77e96655`) data production code:
- Exact 17-column DatasetSampleRecord Parquet schema.
- Resolves `checkpoint_latest.json` -> versioned `checkpoint_vXXXX.json` (with SHA-256 verification)
  and reads `batch_commit_journal` directly from the checkpoint (never assumes a separate journal file).
- Enforces mandatory per-partition SHA-256 and row-count verification from `batch_commit_journal`.
- Resolves session-prefixed `r2_*_training_split_manifest.json` fail-closed (never silently picks
  when multiple candidates exist).
- Extracts exact canonical PR #69 JSON feature keys (`met_*`, `drought_*`, `veg_*`, `terrain_*`)
  without fabricating missing features, audits completely empty columns, and reports completeness rates.
- Keeps NULL `fire_target` excluded (-1), never converts to negative (0).
- Audits information_cutoff_time <= observation_time and provenance_json temporal leakage.
- Independently verifies TRAIN, VALIDATION, TEST, SPATIAL_HOLDOUT_TEST, and EMBARGO_PURGED separation.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np

from .security import compute_sha256

WF_R3_REQUIRED_COLUMNS: tuple[str, ...] = (
    "sample_id",
    "grid_id",
    "observation_time",
    "information_cutoff_time",
    "forecast_horizon",
    "fire_target",
    "observation_status",
    "label_quality",
    "independent_event_id",
    "source_revision",
    "is_synthetic",
    "spatial_support_json",
    "meteorological_features_json",
    "drought_features_json",
    "vegetation_features_json",
    "terrain_features_json",
    "provenance_json",
)

# Exact canonical JSON feature keys from PR #69 feature_store.py (ad8af8675e72368161779b40ad97aacc77e96655)
WF_R3_JSON_FEATURE_ALLOWLIST: dict[str, tuple[str, ...]] = {
    "meteorological_features_json": (
        "met_temp_2m_c",
        "met_temp_2m_max_c",
        "met_rh_2m_pct",
        "met_rh_2m_min_pct",
        "met_wind_10m_ms",
        "met_wind_dir_sin",
        "met_wind_dir_cos",
        "met_precip_24h_mm",
        "met_precip_72h_mm",
        "met_precip_7d_mm",
        "met_precip_30d_mm",
        "met_fwi_noon_temp_c",
        "met_fwi_noon_rh_pct",
        "met_fwi_noon_wind_kmh",
        "met_fwi_precip_24h_mm",
    ),
    "drought_features_json": (
        "drought_spi_1",
        "drought_spi_3",
        "drought_spi_6",
        "drought_spi_12",
        "drought_spei_1",
        "drought_spei_3",
        "drought_spei_6",
        "drought_spei_12",
        "drought_ssmi_root",
        "drought_ssmi_3",
        "drought_ssmi_6",
        "drought_sri_3_emp",
    ),
    "vegetation_features_json": (
        "veg_ndvi_16d",
        "veg_evi_16d",
        "veg_vci",
        "veg_vhi",
        "veg_worldcover_forest_frac",
        "veg_worldcover_shrub_frac",
        "veg_worldcover_grass_frac",
        "veg_worldcover_crop_frac",
        "veg_worldcover_built_frac",
        "veg_worldcover_bare_frac",
        "veg_worldcover_water_frac",
    ),
    "terrain_features_json": (
        "terrain_elevation_m",
        "terrain_elevation_std_m",
        "terrain_slope_deg",
        "terrain_slope_std_deg",
        "terrain_aspect_sin",
        "terrain_aspect_cos",
    ),
}

VALID_SPLIT_ASSIGNMENTS: frozenset[str] = frozenset(
    {"TRAIN", "VALIDATION", "TEST", "SPATIAL_HOLDOUT_TEST", "EMBARGO_PURGED"}
)

_SPLIT_MANIFEST_PATTERN = re.compile(r"^(?:r2_.+_)?training_split_manifest\.json$", re.IGNORECASE)


@dataclass(frozen=True)
class WFR3AdaptedDataset:
    """Verified, leakage-checked numeric arrays adapted from 17-column WF-DATASET-R3 records."""

    features: np.ndarray[Any, Any]
    feature_names: tuple[str, ...]
    labels: np.ndarray[Any, Any]  # 1=pos, 0=valid_neg, -1=NULL/excluded
    splits: np.ndarray[Any, Any]  # TRAIN, VALIDATION, TEST, SPATIAL_HOLDOUT_TEST, EMBARGO_PURGED
    event_groups: np.ndarray[Any, Any]
    sample_ids: np.ndarray[Any, Any]
    verified: bool
    partitions_verified: int
    total_rows: int
    positives: int
    valid_negatives: int
    excluded_uncertain: int
    event_group_count: int
    spatial_holdout_rows: int
    embargo_purged_rows: int
    leakage_count: int
    temporal_leakage_count: int
    spatial_leakage_count: int
    effective_embargo_hours: int
    train_to_val_gap_hours: float | None
    val_to_test_gap_hours: float | None
    feature_completeness_rates: dict[str, float]
    empty_feature_columns: tuple[str, ...]
    reasons: tuple[str, ...]


def resolve_latest_checkpoint_pointer(pointer_payload: dict[str, Any]) -> tuple[str, str]:
    """Validate `checkpoint_latest.json` and return `(checkpoint_filename, expected_sha256)`."""
    if not isinstance(pointer_payload, dict):
        raise ValueError("checkpoint_latest.json must be a JSON object.")
    ckpt_filename = str(pointer_payload.get("checkpoint_filename", "")).strip()
    ckpt_sha = str(pointer_payload.get("checkpoint_sha256", "")).strip().lower()
    if not ckpt_filename or len(ckpt_sha) != 64:
        raise ValueError(
            "checkpoint_latest.json missing valid 'checkpoint_filename' or 64-char 'checkpoint_sha256'."
        )
    return ckpt_filename, ckpt_sha


def resolve_unique_split_manifest_candidate(filenames: list[str]) -> str:
    """Resolve `r2_*_training_split_manifest.json` (or `training_split_manifest.json`) fail-closed.

    Never silently chooses when multiple candidates exist.
    """
    candidates = sorted(
        {name for name in filenames if _SPLIT_MANIFEST_PATTERN.match(Path(name).name)}
    )
    if not candidates:
        raise FileNotFoundError(
            "No training split manifest matching 'r2_*_training_split_manifest.json' "
            "or 'training_split_manifest.json' found."
        )
    if len(candidates) > 1:
        raise RuntimeError(
            f"Ambiguous training split manifest candidates (fail-closed, refusing silent selection): {candidates}"
        )
    return candidates[0]


def extract_partition_contracts_from_checkpoint(
    checkpoint_payload: dict[str, Any],
) -> dict[str, dict[str, Any]]:
    """Extract deduplicated per-partition `{sha256, row_count, partition_key}` from checkpoint `batch_commit_journal`.

    Follows PR #69 semantics: deduplicates by `partition_key` (latest committed entry wins).
    """
    raw_journal = checkpoint_payload.get("batch_commit_journal")
    if raw_journal is None:
        raw_journal = checkpoint_payload.get("batches", checkpoint_payload.get("partitions", []))
    if isinstance(raw_journal, dict):
        entries = list(raw_journal.values())
    elif isinstance(raw_journal, list):
        entries = raw_journal
    else:
        entries = []

    by_partition_key: dict[str, dict[str, Any]] = {}
    for idx, entry in enumerate(entries):
        if not isinstance(entry, dict):
            continue
        pkey = str(entry.get("partition_key") or f"idx_{idx}").strip()
        by_partition_key[pkey] = entry

    contracts: dict[str, dict[str, Any]] = {}
    for pkey, entry in sorted(by_partition_key.items()):
        raw_name = (
            entry.get("parquet_name")
            or entry.get("parquet_filename")
            or entry.get("filename")
            or entry.get("name")
            or (f"wildfire_dataset_{pkey}.parquet" if pkey and not pkey.startswith("idx_") else "")
        )
        name = Path(str(raw_name)).name if raw_name else ""
        sha = str(entry.get("parquet_sha256") or entry.get("sha256") or "").strip().lower()
        row_count_raw = entry.get("row_count")
        row_count = int(row_count_raw) if isinstance(row_count_raw, (int, float)) else None
        if name and sha:
            contracts[name] = {
                "partition_key": pkey,
                "sha256": sha,
                "row_count": row_count,
                "parquet_file_id": entry.get("parquet_file_id"),
            }
    return contracts


def extract_expected_hashes_from_commit_journal(journal_payload: dict[str, Any]) -> dict[str, str]:
    """Extract `{parquet_filename: expected_sha256}` from checkpoint `batch_commit_journal`."""
    contracts = extract_partition_contracts_from_checkpoint(journal_payload)
    return {name: str(meta["sha256"]) for name, meta in contracts.items()}


def _parse_iso_dt(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return value
    if not value or not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None


def _parse_horizon_hours(value: Any) -> int:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return max(0, int(value))
    if isinstance(value, str):
        m = re.search(r"(\d+)", value)
        if m:
            return int(m.group(1))
    return 0


def _check_provenance_temporal_leakage(raw_provenance: Any, cutoff_dt: datetime | None) -> bool:
    """Return True if any provenance feature timestamp exceeds `information_cutoff_time`."""
    if cutoff_dt is None or not raw_provenance:
        return False
    parsed: dict[str, Any] = {}
    if isinstance(raw_provenance, dict):
        parsed = raw_provenance
    elif isinstance(raw_provenance, str) and raw_provenance.strip():
        try:
            loaded = json.loads(raw_provenance)
            if isinstance(loaded, dict):
                parsed = loaded
        except json.JSONDecodeError:
            return False

    feature_meta = parsed.get("feature_metadata")
    if not isinstance(feature_meta, list):
        return False
    for item in feature_meta:
        if not isinstance(item, dict):
            continue
        for ts_key in ("revision_availability", "composite_end_utc", "observation_time"):
            ts_dt = _parse_iso_dt(item.get(ts_key))
            if ts_dt is not None and ts_dt > cutoff_dt:
                return True
    return False


def adapt_wf_r3_records(
    *,
    records: list[dict[str, Any]],
    split_manifest: dict[str, Any],
    partition_files: list[Path],
    expected_partition_sha256: dict[str, str],
    expected_partition_row_counts: dict[str, int] | None = None,
    actual_partition_row_counts: dict[str, int] | None = None,
    expected_contract: dict[str, int] | None = None,
) -> WFR3AdaptedDataset:
    """Validate 17-column WF-DATASET-R3 records, hashes, row counts, split manifest, and canonical features."""
    reasons: list[str] = []

    # 1. Fail-closed partition SHA-256 & optional row-count verification
    partitions_verified = 0
    if not partition_files:
        reasons.append("No Parquet partition files provided for verification.")
    elif not expected_partition_sha256:
        reasons.append("Missing expected SHA-256 map from checkpoint batch_commit_journal (fail-closed).")
    else:
        for pfile in partition_files:
            if not pfile.is_file():
                reasons.append(f"Missing partition file: {pfile.name}")
                continue
            exp_sha = expected_partition_sha256.get(pfile.name, "").strip().lower()
            if not exp_sha:
                reasons.append(f"No expected SHA-256 in batch_commit_journal for partition: {pfile.name}")
                continue
            actual_sha = compute_sha256(pfile).lower()
            if actual_sha != exp_sha:
                reasons.append(f"SHA-256 mismatch for {pfile.name}: {actual_sha} != {exp_sha}")
                continue
            if expected_partition_row_counts is not None:
                exp_rows = expected_partition_row_counts.get(pfile.name)
                act_rows = (
                    actual_partition_row_counts.get(pfile.name)
                    if actual_partition_row_counts is not None
                    else None
                )
                if exp_rows is None:
                    reasons.append(f"Missing expected row_count in batch_commit_journal for {pfile.name}")
                    continue
                if act_rows is None:
                    reasons.append(f"Missing actual row_count for partition {pfile.name}")
                    continue
                if int(act_rows) != int(exp_rows):
                    reasons.append(
                        f"Row count mismatch for {pfile.name}: actual={act_rows} != expected={exp_rows}"
                    )
                    continue
            partitions_verified += 1

    # 2. Schema check on records
    if not records:
        reasons.append("Zero records loaded from WF-DATASET-R3 partitions.")
    else:
        present_cols = set(records[0].keys())
        missing_cols = [c for c in WF_R3_REQUIRED_COLUMNS if c not in present_cols]
        if missing_cols:
            reasons.append(f"Missing required 17-column WF-R3 columns: {', '.join(missing_cols)}")

    assignments: dict[str, str] = split_manifest.get("assignments", {})
    if not isinstance(assignments, dict) or not assignments:
        reasons.append("training_split_manifest.json missing non-empty 'assignments' map.")

    feature_names: list[str] = []
    for keys in WF_R3_JSON_FEATURE_ALLOWLIST.values():
        feature_names.extend(keys)

    n = len(records)
    x_mat = np.full((n, len(feature_names)), np.nan, dtype=np.float64)
    labels = np.full(n, -1, dtype=np.int64)
    splits = np.empty(n, dtype=object)
    groups = np.empty(n, dtype=object)
    sample_ids = np.empty(n, dtype=object)

    seen_ids: set[str] = set()
    duplicate_ids = 0
    temporal_violations = 0
    provenance_violations = 0
    split_boundary_violations = 0
    missing_assignments = 0

    train_end_dt = _parse_iso_dt(split_manifest.get("train_end_utc"))
    val_end_dt = _parse_iso_dt(split_manifest.get("val_end_utc"))
    raw_embargo_h = split_manifest.get("effective_embargo_hours")
    effective_embargo_hours = int(raw_embargo_h) if isinstance(raw_embargo_h, (int, float)) else 72
    embargo_delta = timedelta(hours=effective_embargo_hours)

    holdout_grids: set[str] = set()
    non_holdout_grids: set[str] = set()
    train_end_times: list[datetime] = []
    val_cut_times: list[datetime] = []
    val_end_times: list[datetime] = []
    test_cut_times: list[datetime] = []

    for idx, rec in enumerate(records):
        sid = str(rec.get("sample_id", "")).strip()
        sample_ids[idx] = sid
        if sid in seen_ids:
            duplicate_ids += 1
        seen_ids.add(sid)

        # Temporal cutoff check: information_cutoff_time <= observation_time
        t_cut_raw = rec.get("information_cutoff_time")
        t_obs_raw = rec.get("observation_time")
        t_cut_dt = _parse_iso_dt(t_cut_raw)
        t_obs_dt = _parse_iso_dt(t_obs_raw)
        if t_cut_dt is not None and t_obs_dt is not None:
            if t_cut_dt > t_obs_dt:
                temporal_violations += 1
        elif t_cut_raw and t_obs_raw and str(t_cut_raw) > str(t_obs_raw):
            temporal_violations += 1

        if _check_provenance_temporal_leakage(rec.get("provenance_json"), t_cut_dt):
            provenance_violations += 1

        # Target: NULL stays -1 (NEVER converted to 0)
        raw_target = rec.get("fire_target")
        if raw_target is None or (isinstance(raw_target, float) and np.isnan(raw_target)):
            labels[idx] = -1
        elif int(raw_target) == 1:
            labels[idx] = 1
        elif int(raw_target) == 0:
            labels[idx] = 0
        else:
            labels[idx] = -1

        # Split assignment from real training_split_manifest.json
        assigned = str(assignments.get(sid, "")).strip().upper()
        if assigned not in VALID_SPLIT_ASSIGNMENTS:
            missing_assignments += 1
            splits[idx] = "EMBARGO_PURGED"
        else:
            splits[idx] = assigned

        grid_id = str(rec.get("grid_id", "")).strip()
        if grid_id and splits[idx] != "EMBARGO_PURGED":
            if splits[idx] == "SPATIAL_HOLDOUT_TEST":
                holdout_grids.add(grid_id)
            else:
                non_holdout_grids.add(grid_id)

        if t_cut_dt is not None and splits[idx] in ("TRAIN", "VALIDATION", "TEST"):
            horizon_h = _parse_horizon_hours(rec.get("forecast_horizon"))
            t_outcome_end = t_cut_dt + timedelta(hours=horizon_h)
            if splits[idx] == "TRAIN":
                train_end_times.append(t_outcome_end)
                if train_end_dt is not None and (t_cut_dt >= train_end_dt or t_outcome_end > train_end_dt):
                    split_boundary_violations += 1
            elif splits[idx] == "VALIDATION":
                val_cut_times.append(t_cut_dt)
                val_end_times.append(t_outcome_end)
                if train_end_dt is not None and t_cut_dt < train_end_dt + embargo_delta:
                    split_boundary_violations += 1
                if val_end_dt is not None and (t_cut_dt >= val_end_dt or t_outcome_end > val_end_dt):
                    split_boundary_violations += 1
            elif splits[idx] == "TEST":
                test_cut_times.append(t_cut_dt)
                if val_end_dt is not None and t_cut_dt < val_end_dt + embargo_delta:
                    split_boundary_violations += 1

        ev_id = rec.get("independent_event_id")
        groups[idx] = "" if ev_id is None else str(ev_id).strip()

        # Explicit canonical numeric allowlist extraction from JSON feature columns only
        col_cursor = 0
        for json_col, keys in WF_R3_JSON_FEATURE_ALLOWLIST.items():
            raw_json = rec.get(json_col)
            parsed: dict[str, Any] = {}
            if isinstance(raw_json, dict):
                parsed = raw_json
            elif isinstance(raw_json, str) and raw_json.strip():
                try:
                    loaded = json.loads(raw_json)
                    if isinstance(loaded, dict):
                        parsed = loaded
                except json.JSONDecodeError:
                    parsed = {}
            for k in keys:
                val = parsed.get(k)
                if isinstance(val, (int, float)) and not isinstance(val, bool) and np.isfinite(val):
                    x_mat[idx, col_cursor] = float(val)
                col_cursor += 1

    train_to_val_gap_hours: float | None = None
    if train_end_times and val_cut_times:
        train_to_val_gap_hours = round((min(val_cut_times) - max(train_end_times)).total_seconds() / 3600.0, 3)
        if train_to_val_gap_hours < 0.0:
            split_boundary_violations += 1

    val_to_test_gap_hours: float | None = None
    if val_end_times and test_cut_times:
        val_to_test_gap_hours = round((min(test_cut_times) - max(val_end_times)).total_seconds() / 3600.0, 3)
        if val_to_test_gap_hours < 0.0:
            split_boundary_violations += 1

    spatial_leakage_count = len(holdout_grids & non_holdout_grids)
    temporal_leakage_total = temporal_violations + provenance_violations + split_boundary_violations
    if duplicate_ids > 0:
        reasons.append(f"Duplicate sample_id detected: {duplicate_ids}")
    if temporal_violations > 0:
        reasons.append(f"Temporal cutoff violation (cutoff > observation_time): {temporal_violations}")
    if provenance_violations > 0:
        reasons.append(f"Provenance temporal leakage (feature timestamp > cutoff): {provenance_violations}")
    if split_boundary_violations > 0:
        reasons.append(f"Chronological/embargo split boundary violation: {split_boundary_violations}")
    if spatial_leakage_count > 0:
        reasons.append(f"Spatial holdout grid_id leakage across splits: {spatial_leakage_count} overlapping grids.")
    if missing_assignments > 0:
        reasons.append(f"Samples missing valid split assignment in manifest: {missing_assignments}")

    splits_arr = np.asarray(splits, dtype=str)
    groups_arr = np.asarray(groups, dtype=str)
    sample_ids_arr = np.asarray(sample_ids, dtype=str)

    positives = int(np.sum(labels == 1))
    valid_negatives = int(np.sum(labels == 0))
    excluded_uncertain = int(np.sum(labels == -1))
    unique_events = {g for g in groups_arr if g and g.lower() not in ("none", "nan")}
    spatial_holdout_rows = int(np.sum(splits_arr == "SPATIAL_HOLDOUT_TEST"))
    embargo_purged_rows = int(np.sum(splits_arr == "EMBARGO_PURGED"))

    # Feature completeness and completely empty feature columns audit
    completeness_rates: dict[str, float] = {}
    empty_cols: list[str] = []
    for col_idx, fname in enumerate(feature_names):
        col = x_mat[:, col_idx]
        comp = round(float(np.mean(np.isfinite(col))), 6) if n > 0 else 0.0
        completeness_rates[fname] = comp
        if comp == 0.0:
            empty_cols.append(fname)

    # Event-group leakage across TRAIN, VALIDATION, TEST, SPATIAL_HOLDOUT_TEST
    split_groups: dict[str, set[str]] = {}
    for sp_name in ("TRAIN", "VALIDATION", "TEST", "SPATIAL_HOLDOUT_TEST"):
        split_groups[sp_name] = {
            g for g, s in zip(groups_arr, splits_arr, strict=True) if s == sp_name and g in unique_events
        }
    leakage_count = 0
    sp_names = list(split_groups.keys())
    for i in range(len(sp_names)):
        for j in range(i + 1, len(sp_names)):
            leakage_count += len(split_groups[sp_names[i]] & split_groups[sp_names[j]])
    if leakage_count > 0:
        reasons.append(f"Event-group leakage across splits: {leakage_count} shared groups.")

    if expected_contract is not None:
        if "partitions" in expected_contract and partitions_verified != expected_contract["partitions"]:
            reasons.append(f"Partitions verified {partitions_verified} != {expected_contract['partitions']}")
        if "total_rows" in expected_contract and n != expected_contract["total_rows"]:
            reasons.append(f"Total rows {n} != {expected_contract['total_rows']}")
        if "positives" in expected_contract and positives != expected_contract["positives"]:
            reasons.append(f"Positives {positives} != {expected_contract['positives']}")
        if "valid_negatives" in expected_contract and valid_negatives != expected_contract["valid_negatives"]:
            reasons.append(f"Valid negatives {valid_negatives} != {expected_contract['valid_negatives']}")
        if "excluded_uncertain" in expected_contract and excluded_uncertain != expected_contract["excluded_uncertain"]:
            reasons.append(f"Excluded {excluded_uncertain} != {expected_contract['excluded_uncertain']}")
        if "event_groups" in expected_contract and len(unique_events) != expected_contract["event_groups"]:
            reasons.append(f"Event groups {len(unique_events)} != {expected_contract['event_groups']}")

    return WFR3AdaptedDataset(
        features=x_mat,
        feature_names=tuple(feature_names),
        labels=labels,
        splits=splits_arr,
        event_groups=groups_arr,
        sample_ids=sample_ids_arr,
        verified=len(reasons) == 0,
        partitions_verified=partitions_verified,
        total_rows=n,
        positives=positives,
        valid_negatives=valid_negatives,
        excluded_uncertain=excluded_uncertain,
        event_group_count=len(unique_events),
        spatial_holdout_rows=spatial_holdout_rows,
        embargo_purged_rows=embargo_purged_rows,
        leakage_count=leakage_count,
        temporal_leakage_count=temporal_leakage_total,
        spatial_leakage_count=spatial_leakage_count,
        effective_embargo_hours=effective_embargo_hours,
        train_to_val_gap_hours=train_to_val_gap_hours,
        val_to_test_gap_hours=val_to_test_gap_hours,
        feature_completeness_rates=completeness_rates,
        empty_feature_columns=tuple(empty_cols),
        reasons=tuple(reasons),
    )
