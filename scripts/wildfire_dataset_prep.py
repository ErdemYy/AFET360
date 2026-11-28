"""WF-4B-PREP Synthetic Wildfire Dataset Preparation CLI.

Strictly offline and synthetic-only:
- NEVER triggers external network acquisition.
- NEVER writes to Phase 4A checkpoints, wildfire runners, or real scientific archives.
- Fail-closed blocks real scientific dataset generation until Phase 4A acceptance,
  full readiness gates, and explicit user Phase 4B approval.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time
import tracemalloc
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "apps" / "api") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.science.common import DataOrigin  # noqa: E402
from afet360_api.wildfire_ml.builder import (  # noqa: E402
    RealDatasetBlockedError,
    build_wildfire_dataset,
)
from afet360_api.wildfire_ml.contracts import ExperimentClass  # noqa: E402
from afet360_api.wildfire_ml.feature_registry import (  # noqa: E402
    WILDFIRE_FEATURE_REGISTRY,
    WILDFIRE_FEATURE_REGISTRY_VERSION,
    validate_feature_registry,
)
from afet360_api.wildfire_ml.readiness import evaluate_dataset_readiness  # noqa: E402
from afet360_api.wildfire_ml.synthetic import (  # noqa: E402
    SYNTHETIC_DATASET_VERSION,
    generate_synthetic_wildfire_fixture,
)


def _cmd_describe_features() -> int:
    counts = validate_feature_registry()
    payload = {
        "registry_version": WILDFIRE_FEATURE_REGISTRY_VERSION,
        "total_features": len(WILDFIRE_FEATURE_REGISTRY),
        "group_counts": counts,
        "features": [
            {
                "feature_id": f.feature_id,
                "group": f.group.value,
                "source_dataset": f.source_dataset,
                "unit": f.physical_unit,
                "leakage_class": f.leakage_class.value,
            }
            for f in WILDFIRE_FEATURE_REGISTRY.values()
        ],
    }
    print(json.dumps(payload, indent=2))
    return 0


def _cmd_validate_contracts() -> int:
    counts = validate_feature_registry()
    fixture = generate_synthetic_wildfire_fixture(seed=42)
    result = build_wildfire_dataset(
        dataset_version=SYNTHETIC_DATASET_VERSION,
        data_origin=DataOrigin.SYNTHETIC,
        experiment_class=ExperimentClass.RETROSPECTIVE_EXPLANATORY,
        candidates=list(fixture.candidates),
        feature_vectors=list(fixture.feature_vectors),
        split_strategy="CHRONOLOGICAL_BLOCK",
        train_end=fixture.train_end,
        val_end=fixture.val_end,
    )
    summary = {
        "status": "VALID",
        "registry_version": WILDFIRE_FEATURE_REGISTRY_VERSION,
        "feature_groups": counts,
        "synthetic_candidates": result.manifest.total_candidates,
        "leakage_findings": len(result.leakage_findings),
        "real_negative_labels_generated": result.manifest.real_negative_labels_generated,
        "real_research_predictions_generated": result.manifest.real_research_predictions_generated,
    }
    print(json.dumps(summary, indent=2))
    return 0


def _cmd_build_synthetic(output_dir: Path, seed: int, split_strategy: str) -> int:
    if "research/wildfire" in output_dir.as_posix().lower():
        print("ERROR: Synthetic output must never be written inside real scientific archive.", file=sys.stderr)
        return 2
    tracemalloc.start()
    t0 = time.perf_counter()
    fixture = generate_synthetic_wildfire_fixture(seed=seed)
    kwargs: dict[str, Any] = {
        "dataset_version": SYNTHETIC_DATASET_VERSION,
        "data_origin": DataOrigin.SYNTHETIC,
        "experiment_class": ExperimentClass.RETROSPECTIVE_EXPLANATORY,
        "candidates": list(fixture.candidates),
        "feature_vectors": list(fixture.feature_vectors),
    }
    if split_strategy == "spatial":
        kwargs.update(
            split_strategy="SPATIAL_BLOCK_HOLDOUT",
            parent_cell_to_block=fixture.parent_cell_to_block,
            train_blocks={"BLK_TRAIN_W", "BLK_TRAIN_C"},
            val_blocks={"BLK_VAL_E"},
            test_blocks={"BLK_TEST_S"},
            buffer_blocks={"BLK_BUFFER"},
        )
    else:
        kwargs.update(
            split_strategy="CHRONOLOGICAL_BLOCK",
            train_end=fixture.train_end,
            val_end=fixture.val_end,
        )
    result = build_wildfire_dataset(**kwargs)
    elapsed_s = round(time.perf_counter() - t0, 4)
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    output_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = output_dir / f"synthetic_manifest_seed{seed}_{split_strategy}.json"
    split_path = output_dir / f"synthetic_split_seed{seed}_{split_strategy}.json"
    manifest_path.write_text(result.manifest.model_dump_json(indent=2), encoding="utf-8")
    split_path.write_text(result.split_manifest.model_dump_json(indent=2), encoding="utf-8")

    summary = {
        "status": "SYNTHETIC_BUILT",
        "data_origin": result.manifest.data_origin.value,
        "dataset_id": str(result.manifest.dataset_id),
        "input_checksum": result.manifest.input_checksum,
        "output_checksum": result.manifest.output_checksum,
        "total_candidates": result.manifest.total_candidates,
        "eligible_sample_count": result.manifest.eligible_sample_count,
        "label_counts": result.manifest.label_counts,
        "split_counts": result.split_manifest.counts,
        "elapsed_seconds": elapsed_s,
        "peak_traced_mib": round(peak_bytes / (1024 * 1024), 3),
        "manifest_path": str(manifest_path),
    }
    print(json.dumps(summary, indent=2))
    return 0


def _cmd_validate_synthetic(seed: int) -> int:
    f1 = generate_synthetic_wildfire_fixture(seed=seed)
    f2 = generate_synthetic_wildfire_fixture(seed=seed)
    r1 = build_wildfire_dataset(
        dataset_version=SYNTHETIC_DATASET_VERSION,
        data_origin=DataOrigin.SYNTHETIC,
        experiment_class=ExperimentClass.RETROSPECTIVE_EXPLANATORY,
        candidates=list(f1.candidates),
        feature_vectors=list(f1.feature_vectors),
        split_strategy="CHRONOLOGICAL_BLOCK",
        train_end=f1.train_end,
        val_end=f1.val_end,
    )
    r2 = build_wildfire_dataset(
        dataset_version=SYNTHETIC_DATASET_VERSION,
        data_origin=DataOrigin.SYNTHETIC,
        experiment_class=ExperimentClass.RETROSPECTIVE_EXPLANATORY,
        candidates=list(f2.candidates),
        feature_vectors=list(f2.feature_vectors),
        split_strategy="CHRONOLOGICAL_BLOCK",
        train_end=f2.train_end,
        val_end=f2.val_end,
    )
    deterministic = (
        r1.manifest.dataset_id == r2.manifest.dataset_id
        and r1.manifest.input_checksum == r2.manifest.input_checksum
        and r1.manifest.output_checksum == r2.manifest.output_checksum
    )
    out = {
        "status": "PASS" if deterministic and len(r1.leakage_findings) == 0 else "FAIL",
        "deterministic_checksums": deterministic,
        "input_checksum": r1.manifest.input_checksum,
        "output_checksum": r1.manifest.output_checksum,
        "scenarios_registered": sorted(f1.scenario_sample_ids.keys()),
        "duplicate_detections_removed": f1.duplicate_detections_removed,
        "label_counts": r1.manifest.label_counts,
        "split_counts": r1.split_manifest.counts,
    }
    print(json.dumps(out, indent=2))
    return 0 if out["status"] == "PASS" else 1


def _cmd_inspect_readiness() -> int:
    retro = evaluate_dataset_readiness(
        data_origin=DataOrigin.OBSERVED,
        experiment_class=ExperimentClass.RETROSPECTIVE_EXPLANATORY,
    )
    strict = evaluate_dataset_readiness(
        data_origin=DataOrigin.OBSERVED,
        experiment_class=ExperimentClass.STRICT_AS_OF_FORECAST_RESEARCH,
    )
    synth = evaluate_dataset_readiness(
        data_origin=DataOrigin.SYNTHETIC,
        experiment_class=ExperimentClass.RETROSPECTIVE_EXPLANATORY,
    )
    print(
        json.dumps(
            {
                "real_retrospective": retro.model_dump(mode="json"),
                "real_strict_as_of": strict.model_dump(mode="json"),
                "synthetic_dev": synth.model_dump(mode="json"),
            },
            indent=2,
        )
    )
    return 0


def _cmd_build_real() -> int:
    fixture = generate_synthetic_wildfire_fixture(seed=42)
    try:
        build_wildfire_dataset(
            dataset_version="wf-4b.real.v1",
            data_origin=DataOrigin.OBSERVED,
            experiment_class=ExperimentClass.STRICT_AS_OF_FORECAST_RESEARCH,
            candidates=list(fixture.candidates),
            feature_vectors=list(fixture.feature_vectors),
            split_strategy="CHRONOLOGICAL_BLOCK",
            train_end=fixture.train_end,
            val_end=fixture.val_end,
        )
    except RealDatasetBlockedError as exc:
        print(json.dumps({"status": "BLOCKED", "reason": str(exc)}, indent=2))
        return 2
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AFET360 WF-4B-PREP Synthetic Dataset Prep CLI")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("describe-features", help="List versioned wildfire feature registry")
    sub.add_parser("validate-contracts", help="Validate domain contracts and synthetic pipeline")
    p_build = sub.add_parser("build-synthetic", help="Build deterministic synthetic dataset manifest")
    p_build.add_argument(
        "--output-dir",
        type=Path,
        default=REPO_ROOT / ".local" / "wf-4b-prep" / "synthetic",
    )
    p_build.add_argument("--seed", type=int, default=42)
    p_build.add_argument("--split", choices=("chronological", "spatial"), default="chronological")
    p_val = sub.add_parser("validate-synthetic", help="Verify deterministic synthetic fixture & splits")
    p_val.add_argument("--seed", type=int, default=42)
    sub.add_parser("inspect-readiness", help="Inspect 13-gate real scientific dataset readiness")
    sub.add_parser("build-real", help="Fail-closed guard demonstrating real dataset block")

    args = parser.parse_args(argv)
    if args.command == "describe-features":
        return _cmd_describe_features()
    if args.command == "validate-contracts":
        return _cmd_validate_contracts()
    if args.command == "build-synthetic":
        return _cmd_build_synthetic(args.output_dir, args.seed, args.split)
    if args.command == "validate-synthetic":
        return _cmd_validate_synthetic(args.seed)
    if args.command == "inspect-readiness":
        return _cmd_inspect_readiness()
    if args.command == "build-real":
        return _cmd_build_real()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
