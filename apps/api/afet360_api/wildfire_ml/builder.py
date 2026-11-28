"""Versioned wildfire dataset builder with fail-closed real-data readiness gate (WF-4B-PREP)."""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from hashlib import sha256
import json
from typing import Literal
from uuid import NAMESPACE_URL, UUID, uuid5

from afet360_api.science.common import DataOrigin
from afet360_api.science.forecasts import ForecastHorizon
from afet360_api.science.observations import ObservationLabel

from .contracts import (
    DatasetBuildResult,
    DatasetManifest,
    ExperimentClass,
    FeatureVector,
    TrainingSampleCandidate,
)
from .feature_registry import WILDFIRE_FEATURE_REGISTRY_VERSION
from .labeling import LABEL_POLICY_VERSION
from .leakage import detect_feature_leakage, detect_split_leakage
from .readiness import ArchiveReadinessInputs, evaluate_dataset_readiness
from .splitting import build_chronological_split, build_spatial_holdout_split


class RealDatasetBlockedError(RuntimeError):
    """Raised when a real scientific wildfire dataset build is attempted without readiness approval."""


class LeakageGateError(RuntimeError):
    """Raised when fail-closed leakage detection finds CRITICAL violations."""


def _sha256_canonical(obj: object) -> str:
    encoded = json.dumps(obj, sort_keys=True, default=str).encode("utf-8")
    return sha256(encoded).hexdigest()


def build_wildfire_dataset(
    *,
    dataset_version: str,
    data_origin: DataOrigin,
    experiment_class: ExperimentClass,
    candidates: list[TrainingSampleCandidate],
    feature_vectors: list[FeatureVector],
    split_strategy: Literal["CHRONOLOGICAL_BLOCK", "SPATIAL_BLOCK_HOLDOUT"] = "CHRONOLOGICAL_BLOCK",
    train_end: datetime | None = None,
    val_end: datetime | None = None,
    parent_cell_to_block: dict[UUID, str] | None = None,
    train_blocks: set[str] | None = None,
    val_blocks: set[str] | None = None,
    test_blocks: set[str] | None = None,
    buffer_blocks: set[str] | None = None,
    source_snapshot_hashes: dict[str, str] | None = None,
    readiness_inputs: ArchiveReadinessInputs | None = None,
    fail_on_leakage: bool = True,
    chunk_size: int = 64,
) -> DatasetBuildResult:
    """Build a versioned dataset candidate with manifest, split, and leakage checks.

    - Fail-closed blocks any non-SYNTHETIC dataset build unless all 13 readiness gates
      AND Phase 4A acceptance AND user Phase 4B approval are satisfied.
    - Processes feature vectors in bounded chunks (`chunk_size`) for predictable memory.
    """
    readiness = evaluate_dataset_readiness(
        data_origin=data_origin,
        experiment_class=experiment_class,
        inputs=readiness_inputs,
    )
    if data_origin != DataOrigin.SYNTHETIC and not readiness.real_dataset_generation_allowed:
        raise RealDatasetBlockedError(
            f"Real scientific dataset generation is BLOCKED ({readiness.verdict.value}): "
            f"{'; '.join(readiness.blockers[:3])}"
        )
    if not candidates:
        raise ValueError("Cannot build dataset from empty candidate list")

    is_synthetic = data_origin == DataOrigin.SYNTHETIC
    if split_strategy == "CHRONOLOGICAL_BLOCK":
        if train_end is None or val_end is None:
            raise ValueError("Chronological split requires train_end and val_end")
        split_manifest = build_chronological_split(
            candidates,
            train_end=train_end,
            val_end=val_end,
            is_synthetic=is_synthetic,
        )
    else:
        if not (parent_cell_to_block and train_blocks and val_blocks and test_blocks):
            raise ValueError("Spatial holdout split requires block mapping and block sets")
        split_manifest = build_spatial_holdout_split(
            candidates,
            parent_cell_to_block=parent_cell_to_block,
            train_blocks=train_blocks,
            val_blocks=val_blocks,
            test_blocks=test_blocks,
            buffer_blocks=buffer_blocks or set(),
            is_synthetic=is_synthetic,
        )

    # Chunked leakage inspection & missingness statistics
    feature_leakage = []
    missing_counts: Counter[str] = Counter()
    total_rows = 0
    for start in range(0, len(feature_vectors), max(1, chunk_size)):
        chunk_vecs = feature_vectors[start : start + max(1, chunk_size)]
        feature_leakage.extend(
            detect_feature_leakage(candidates=candidates, feature_vectors=chunk_vecs)
        )
        for vec in chunk_vecs:
            total_rows += 1
            for feat_id, is_missing in vec.missingness_mask.items():
                if is_missing:
                    missing_counts[feat_id] += 1

    split_leakage = detect_split_leakage(
        candidates=candidates,
        split_manifest=split_manifest,
        train_end=train_end,
        val_end=val_end,
    )
    all_findings = tuple(feature_leakage + split_leakage)
    if fail_on_leakage and any(f.severity == "CRITICAL" for f in all_findings):
        raise LeakageGateError(
            f"Fail-closed leakage gate triggered with {len(all_findings)} findings "
            f"(first: {all_findings[0].rule_id})"
        )

    label_counts: Counter[str] = Counter()
    exclusion_counts: Counter[str] = Counter()
    eligible_count = 0
    for cand in candidates:
        label_counts[cand.label_decision.label.value] += 1
        if cand.feature_eligible and cand.label_decision.label in {
            ObservationLabel.POSITIVE,
            ObservationLabel.OBSERVED_NEGATIVE,
        }:
            eligible_count += 1
        for reason in cand.exclusion_reasons:
            exclusion_counts[reason] += 1

    missingness_stats = {
        feat_id: round(count / max(1, total_rows), 6)
        for feat_id, count in sorted(missing_counts.items())
    }
    horizons = tuple(sorted({c.horizon for c in candidates}, key=int))
    time_start = min(c.forecast_issue_time for c in candidates)
    time_end = max(c.outcome_end for c in candidates)

    snap_hashes = source_snapshot_hashes or {
        "synthetic_fixture": _sha256_canonical(
            [str(c.sample_id) for c in sorted(candidates, key=lambda x: str(x.sample_id))]
        )
    }
    input_checksum = _sha256_canonical(
        {
            "dataset_version": dataset_version,
            "data_origin": data_origin.value,
            "experiment_class": experiment_class.value,
            "source_snapshot_hashes": snap_hashes,
            "candidate_ids": [str(c.sample_id) for c in candidates],
        }
    )
    output_checksum = _sha256_canonical(
        {
            "split_checksum": split_manifest.manifest_checksum,
            "label_counts": dict(sorted(label_counts.items())),
            "missingness_stats": missingness_stats,
            "eligible_count": eligible_count,
        }
    )
    dataset_id = uuid5(
        NAMESPACE_URL,
        f"afet360:wildfire:dataset:{dataset_version}:{data_origin.value}:{input_checksum}",
    )

    manifest = DatasetManifest(
        dataset_id=dataset_id,
        dataset_version=dataset_version,
        data_origin=data_origin,
        aoi_version=candidates[0].aoi_version,
        grid_resolution_m=candidates[0].grid_resolution_m,
        forecast_horizons=horizons or (ForecastHorizon.HOURS_24,),
        time_range_start=time_start,
        time_range_end=time_end,
        source_snapshot_hashes=snap_hashes,
        feature_registry_version=WILDFIRE_FEATURE_REGISTRY_VERSION,
        label_policy_version=LABEL_POLICY_VERSION,
        experiment_class=experiment_class,
        total_candidates=len(candidates),
        eligible_sample_count=eligible_count,
        label_counts=dict(sorted(label_counts.items())),
        missingness_statistics=missingness_stats,
        exclusion_statistics=dict(sorted(exclusion_counts.items())),
        split_id=split_manifest.split_id,
        scientific_readiness=readiness.verdict,
        input_checksum=input_checksum,
        output_checksum=output_checksum,
    )

    return DatasetBuildResult(
        manifest=manifest,
        candidates=tuple(candidates),
        feature_vectors=tuple(feature_vectors),
        split_manifest=split_manifest,
        leakage_findings=all_findings,
        readiness=readiness,
    )
