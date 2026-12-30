"""Real WF-DATASET-R3 17-column Parquet & split-manifest adapter for MODEL-02R-FINAL.

Enforces:
- Exact 17-column PR #69 DatasetSampleRecord Parquet schema.
- Discovery of 36 Parquet partitions from batch commit journal with MANDATORY expected SHA-256
  (fail-closed: never returns verified=True when expected SHA-256 is absent).
- Real `training_split_manifest.json` (`sample_id -> assignment`) supporting
  TRAIN, VALIDATION, TEST, SPATIAL_HOLDOUT_TEST, and EMBARGO_PURGED.
- Explicit numeric feature allowlist extracted from JSON feature columns only;
  identity, target, observation_status, provenance, and leakage metadata are never features.
- NULL `fire_target` stays excluded (-1), never converted to negative (0).
- Truly independent `SPATIAL_HOLDOUT_TEST` accounting and evaluation.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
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

WF_R3_JSON_FEATURE_ALLOWLIST: dict[str, tuple[str, ...]] = {
    "meteorological_features_json": (
        "temperature_2m_c",
        "relative_humidity_2m_pct",
        "wind_speed_10m_ms",
        "precipitation_24h_mm",
        "vpd_kpa",
        "fwi",
    ),
    "drought_features_json": (
        "spi_3",
        "spei_3",
        "soil_moisture_rz_anom",
    ),
    "vegetation_features_json": (
        "ndvi",
        "vci",
        "fuel_moisture_proxy",
    ),
    "terrain_features_json": (
        "elevation_m",
        "slope_deg",
        "aspect_sin",
        "aspect_cos",
        "ruggedness",
    ),
}

VALID_SPLIT_ASSIGNMENTS: frozenset[str] = frozenset(
    {"TRAIN", "VALIDATION", "TEST", "SPATIAL_HOLDOUT_TEST", "EMBARGO_PURGED"}
)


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
    reasons: tuple[str, ...]


def extract_expected_hashes_from_commit_journal(journal_payload: dict[str, Any]) -> dict[str, str]:
    """Extract {parquet_filename: expected_sha256} from WF-DATASET-R3 batch commit journal."""
    hashes: dict[str, str] = {}
    batches = journal_payload.get("batches", journal_payload.get("partitions", []))
    if isinstance(batches, dict):
        entries = list(batches.values())
    elif isinstance(batches, list):
        entries = batches
    else:
        entries = []

    for entry in entries:
        if not isinstance(entry, dict):
            continue
        name = str(entry.get("filename") or entry.get("parquet_filename") or entry.get("name") or "").strip()
        sha = str(entry.get("sha256") or entry.get("parquet_sha256") or "").strip()
        if name and sha:
            hashes[Path(name).name] = sha.lower()
    return hashes


def adapt_wf_r3_records(
    *,
    records: list[dict[str, Any]],
    split_manifest: dict[str, Any],
    partition_files: list[Path],
    expected_partition_sha256: dict[str, str],
    expected_contract: dict[str, int] | None = None,
) -> WFR3AdaptedDataset:
    """Validate 17-column WF-DATASET-R3 records, hashes, split manifest, and extract allowlisted features."""
    reasons: list[str] = []

    # 1. Fail-closed partition SHA-256 verification (expected hashes are MANDATORY)
    partitions_verified = 0
    if not partition_files:
        reasons.append("No Parquet partition files provided for verification.")
    elif not expected_partition_sha256:
        reasons.append("Missing expected SHA-256 map from batch commit journal (fail-closed).")
    else:
        for pfile in partition_files:
            if not pfile.is_file():
                reasons.append(f"Missing partition file: {pfile.name}")
                continue
            exp_sha = expected_partition_sha256.get(pfile.name, "").strip().lower()
            if not exp_sha:
                reasons.append(f"No expected SHA-256 in commit journal for partition: {pfile.name}")
                continue
            actual_sha = compute_sha256(pfile).lower()
            if actual_sha != exp_sha:
                reasons.append(f"SHA-256 mismatch for {pfile.name}: {actual_sha} != {exp_sha}")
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
    for json_col, keys in WF_R3_JSON_FEATURE_ALLOWLIST.items():
        prefix = json_col.replace("_features_json", "")
        for k in keys:
            feature_names.append(f"{prefix}__{k}")

    n = len(records)
    x_mat = np.full((n, len(feature_names)), np.nan, dtype=np.float64)
    labels = np.full(n, -1, dtype=np.int64)
    splits = np.empty(n, dtype=object)
    groups = np.empty(n, dtype=object)
    sample_ids = np.empty(n, dtype=object)

    seen_ids: set[str] = set()
    duplicate_ids = 0
    temporal_violations = 0
    missing_assignments = 0

    for idx, rec in enumerate(records):
        sid = str(rec.get("sample_id", "")).strip()
        sample_ids[idx] = sid
        if sid in seen_ids:
            duplicate_ids += 1
        seen_ids.add(sid)

        # Temporal cutoff check: information_cutoff_time <= observation_time
        t_cut = str(rec.get("information_cutoff_time", ""))
        t_obs = str(rec.get("observation_time", ""))
        if t_cut and t_obs and t_cut > t_obs:
            temporal_violations += 1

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

        ev_id = rec.get("independent_event_id")
        groups[idx] = "" if ev_id is None else str(ev_id).strip()

        # Explicit numeric allowlist extraction from JSON feature columns only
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

    if duplicate_ids > 0:
        reasons.append(f"Duplicate sample_id detected: {duplicate_ids}")
    if temporal_violations > 0:
        reasons.append(f"Temporal cutoff violation (cutoff > observation_time): {temporal_violations}")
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
        reasons=tuple(reasons),
    )
