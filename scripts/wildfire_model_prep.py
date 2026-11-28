"""WF-4C-PREP Synthetic Wildfire Model Training CLI.

Strictly offline, CPU-only (`n_jobs <= 2`), and synthetic-only:
- NEVER triggers external scientific acquisition.
- NEVER writes to real scientific wildfire archives or real prediction registries.
- `train-real` ALWAYS fails closed with non-zero exit code (2).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "apps" / "api") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.science.common import DataOrigin  # noqa: E402
from afet360_api.science.forecasts import ForecastHorizon  # noqa: E402
from afet360_api.wildfire_ml.adapters import (  # noqa: E402
    ADAPTER_REGISTRY,
    create_adapter,
    list_model_families,
)
from afet360_api.wildfire_ml.builder import build_wildfire_dataset  # noqa: E402
from afet360_api.wildfire_ml.contracts import ExperimentClass  # noqa: E402
from afet360_api.wildfire_ml.feature_registry import (  # noqa: E402
    WILDFIRE_FEATURE_REGISTRY_VERSION,
)
from afet360_api.wildfire_ml.readiness import evaluate_dataset_readiness  # noqa: E402
from afet360_api.wildfire_ml.synthetic_v2 import (  # noqa: E402
    SYNTHETIC_MODEL_FIXTURE_V2_VERSION,
    generate_synthetic_model_fixture_v2,
)
from afet360_api.wildfire_ml.trainer import (  # noqa: E402
    RealTrainingBlockedError,
    get_os_process_memory_mib,
    train_synthetic_model,
    verify_synthetic_reproducibility,
)
from afet360_api.wildfire_ml.training_contracts import (  # noqa: E402
    ClassImbalanceStrategy,
    ModelArtifactMetadata,
    ModelFamily,
    ModelTrainingConfig,
)

DEFAULT_ARTIFACT_DIR = REPO_ROOT / ".local" / "research" / "wildfire_ml_prep" / "synthetic"

HORIZON_MAP: dict[int, ForecastHorizon] = {
    24: ForecastHorizon.HOURS_24,
    48: ForecastHorizon.HOURS_48,
    72: ForecastHorizon.HOURS_72,
}


def _default_hyperparams(family: ModelFamily) -> dict[str, Any]:
    if family == ModelFamily.CLIMATOLOGY_BASELINE:
        return {"mode": "cell_conditioned", "smoothing_alpha": 5.0}
    if family == ModelFamily.LOGISTIC_REGRESSION:
        return {"C": 1.0, "max_iter": 300, "solver": "lbfgs"}
    if family == ModelFamily.RANDOM_FOREST:
        return {"n_estimators": 60, "max_depth": 8, "min_samples_leaf": 5, "max_features": "sqrt"}
    if family == ModelFamily.XGBOOST_CPU:
        return {
            "n_estimators": 80,
            "max_depth": 4,
            "learning_rate": 0.05,
            "min_child_weight": 3.0,
            "subsample": 0.8,
            "colsample_bytree": 0.8,
            "reg_lambda": 1.0,
            "reg_alpha": 0.1,
            "early_stopping_rounds": 15,
        }
    return {
        "num_leaves": 15,
        "max_depth": 5,
        "min_child_samples": 15,
        "learning_rate": 0.05,
        "n_estimators": 80,
        "feature_fraction": 0.8,
        "bagging_fraction": 0.8,
        "reg_lambda": 1.0,
        "reg_alpha": 0.1,
    }


def _build_horizon_dataset(seed: int, horizon_hours: int) -> tuple[Any, Any]:
    fixture = generate_synthetic_model_fixture_v2(seed=seed)
    horizon = HORIZON_MAP[horizon_hours]
    ds = build_wildfire_dataset(
        dataset_version=f"{SYNTHETIC_MODEL_FIXTURE_V2_VERSION}-h{horizon_hours}",
        data_origin=DataOrigin.SYNTHETIC,
        experiment_class=ExperimentClass.RETROSPECTIVE_EXPLANATORY,
        candidates=list(fixture.candidates_by_horizon[horizon]),
        feature_vectors=list(fixture.vectors_by_horizon[horizon]),
        split_strategy="CHRONOLOGICAL_BLOCK",
        train_end=fixture.train_end,
        val_end=fixture.val_end,
    )
    return fixture, ds


def _make_config(
    *,
    family: ModelFamily,
    fixture: Any,
    ds: Any,
    horizon_hours: int,
    seed: int,
    cpu_threads: int,
) -> ModelTrainingConfig:
    cls = ADAPTER_REGISTRY[family]
    return ModelTrainingConfig(
        model_family=family,
        model_version="wf-4c-prep.v1",
        algorithm_version=cls.algorithm_version,
        library_version=cls.library_version(),
        hyperparameters=_default_hyperparams(family),
        dataset_id=ds.manifest.dataset_id,
        dataset_version=ds.manifest.dataset_version,
        dataset_checksum=ds.manifest.input_checksum,
        feature_registry_version=WILDFIRE_FEATURE_REGISTRY_VERSION,
        feature_allowlist=fixture.feature_order,
        feature_order=fixture.feature_order,
        horizon=HORIZON_MAP[horizon_hours],
        experiment_class=ExperimentClass.RETROSPECTIVE_EXPLANATORY,
        split_id=ds.split_manifest.split_id,
        split_checksum=ds.split_manifest.manifest_checksum,
        data_origin=DataOrigin.SYNTHETIC,
        random_seed=seed,
        cpu_threads=cpu_threads,
        imbalance_strategy=ClassImbalanceStrategy.BALANCED,
    )


def _cmd_list_models() -> int:
    print(json.dumps({"models": list_model_families()}, indent=2))
    return 0


def _cmd_describe_model(family_name: str) -> int:
    fam = ModelFamily(family_name)
    cls = ADAPTER_REGISTRY[fam]
    print(
        json.dumps(
            {
                "model_family": fam.value,
                "algorithm_version": cls.algorithm_version,
                "library_version": cls.library_version(),
                "default_hyperparameters": _default_hyperparams(fam),
                "cpu_thread_limit": 2,
                "gpu_enabled": False,
                "real_training_allowed": False,
            },
            indent=2,
        )
    )
    return 0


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
                "real_training_allowed": False,
                "real_retrospective": retro.model_dump(mode="json"),
                "real_strict_as_of": strict.model_dump(mode="json"),
                "synthetic_smoke": synth.model_dump(mode="json"),
            },
            indent=2,
        )
    )
    return 0


def _cmd_train_synthetic(
    family_name: str,
    horizon_hours: int,
    seed: int,
    cpu_threads: int,
    output_dir: Path,
) -> int:
    fam = ModelFamily(family_name)
    fixture, ds = _build_horizon_dataset(seed, horizon_hours)
    cfg = _make_config(
        family=fam,
        fixture=fixture,
        ds=ds,
        horizon_hours=horizon_hours,
        seed=seed,
        cpu_threads=cpu_threads,
    )
    outcome = train_synthetic_model(
        dataset=ds,
        config=cfg,
        artifact_dir=output_dir / f"h{horizon_hours}" / fam.value.lower(),
        experiment_id=f"wf-4c-prep-smoke-h{horizon_hours}",
        train_end=fixture.train_end,
        val_end=fixture.val_end,
    )
    manifest_dir = output_dir / "runs"
    manifest_dir.mkdir(parents=True, exist_ok=True)
    run_file = manifest_dir / f"run_{fam.value.lower()}_h{horizon_hours}_seed{seed}.json"
    run_file.write_text(outcome.record.model_dump_json(indent=2), encoding="utf-8")
    print(
        json.dumps(
            {
                "run_file": str(run_file),
                "model_family": fam.value,
                "horizon_hours": horizon_hours,
                "run_status": outcome.record.run_status.value,
                "training_succeeded": outcome.record.training_succeeded,
                "fit_duration_seconds": outcome.record.fit_duration_seconds,
                "train_sample_count": outcome.record.train_sample_count,
                "validation_sample_count": outcome.record.validation_sample_count,
                "test_predictions_count": len(outcome.synthetic_test_predictions),
                "peak_process_rss_mib": outcome.record.peak_process_rss_mib,
                "artifact_sha256": outcome.record.artifact.sha256 if outcome.record.artifact else None,
            },
            indent=2,
        )
    )
    return 0 if outcome.record.training_succeeded else 1


def _cmd_train_synthetic_all(seed: int, cpu_threads: int, output_dir: Path) -> int:
    t0 = time.perf_counter()
    results: list[dict[str, Any]] = []
    manifest_dir = output_dir / "runs"
    manifest_dir.mkdir(parents=True, exist_ok=True)
    succeeded = 0
    failed = 0

    for h in (24, 48, 72):
        fixture, ds = _build_horizon_dataset(seed, h)
        for fam in ModelFamily:
            cfg = _make_config(
                family=fam,
                fixture=fixture,
                ds=ds,
                horizon_hours=h,
                seed=seed,
                cpu_threads=cpu_threads,
            )
            outcome = train_synthetic_model(
                dataset=ds,
                config=cfg,
                artifact_dir=output_dir / f"h{h}" / fam.value.lower(),
                experiment_id=f"wf-4c-prep-smoke-all-seed{seed}",
                train_end=fixture.train_end,
                val_end=fixture.val_end,
            )
            if outcome.record.training_succeeded:
                succeeded += 1
            else:
                failed += 1
            run_file = manifest_dir / f"run_{fam.value.lower()}_h{h}_seed{seed}.json"
            run_file.write_text(outcome.record.model_dump_json(indent=2), encoding="utf-8")
            results.append(
                {
                    "model_family": fam.value,
                    "horizon_hours": h,
                    "run_status": outcome.record.run_status.value,
                    "training_succeeded": outcome.record.training_succeeded,
                    "convergence_status": outcome.record.convergence_status,
                    "fit_duration_seconds": outcome.record.fit_duration_seconds,
                    "train_samples": outcome.record.train_sample_count,
                    "train_pos": outcome.record.train_imbalance.positive_count,
                    "train_neg": outcome.record.train_imbalance.observed_negative_count,
                    "train_unknown_excluded": outcome.record.train_imbalance.unknown_or_excluded_count,
                    "val_samples": outcome.record.validation_sample_count,
                    "test_predictions": len(outcome.synthetic_test_predictions),
                    "artifact_format": outcome.record.artifact.artifact_format if outcome.record.artifact else None,
                    "artifact_bytes": outcome.record.artifact.size_bytes if outcome.record.artifact else 0,
                    "artifact_sha256": outcome.record.artifact.sha256 if outcome.record.artifact else None,
                    "peak_process_rss_mib": outcome.record.peak_process_rss_mib,
                }
            )

    ws_mib, peak_rss_mib = get_os_process_memory_mib()
    total_artifact_bytes = sum(
        f.stat().st_size for f in output_dir.rglob("*") if f.is_file()
    )
    summary = {
        "total_runs": len(results),
        "succeeded": succeeded,
        "failed": failed,
        "total_wall_clock_seconds": round(time.perf_counter() - t0, 4),
        "working_set_mib": ws_mib,
        "peak_process_rss_mib": peak_rss_mib,
        "total_artifact_dir_bytes": total_artifact_bytes,
        "total_artifact_dir_mib": round(total_artifact_bytes / (1024 * 1024), 4),
        "real_models_trained": 0,
        "real_negative_labels_generated": 0,
        "real_research_predictions_generated": 0,
        "runs": results,
    }
    (output_dir / f"smoke_all_summary_seed{seed}.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))
    return 0 if failed == 0 else 1


def _cmd_validate_artifacts(output_dir: Path) -> int:
    run_files = sorted((output_dir / "runs").glob("run_*.json"))
    verified = 0
    errors: list[str] = []
    for rf in run_files:
        rec = json.loads(rf.read_text(encoding="utf-8"))
        art = rec.get("artifact")
        if not art:
            continue
        meta = ModelArtifactMetadata.model_validate(art)
        adapter = create_adapter(meta.model_family)
        try:
            adapter.validate_artifact(meta)
            verified += 1
        except Exception as exc:
            errors.append(f"{rf.name}: {exc}")
    print(
        json.dumps(
            {"artifacts_checked": len(run_files), "verified": verified, "errors": errors},
            indent=2,
        )
    )
    return 0 if not errors and verified > 0 else 1


def _cmd_reproduce_synthetic(seed: int, cpu_threads: int, output_dir: Path) -> int:
    fixture, ds = _build_horizon_dataset(seed, 24)
    reports = []
    all_ok = True
    for fam in ModelFamily:
        cfg = _make_config(
            family=fam,
            fixture=fixture,
            ds=ds,
            horizon_hours=24,
            seed=seed,
            cpu_threads=cpu_threads,
        )
        rep = verify_synthetic_reproducibility(
            dataset=ds,
            config=cfg,
            artifact_dir=output_dir / "repro" / fam.value.lower(),
            train_end=fixture.train_end,
            val_end=fixture.val_end,
            tolerance=1e-6,
        )
        if not rep.get("reproducible_within_tolerance"):
            all_ok = False
        reports.append(rep)
    print(json.dumps({"all_reproducible": all_ok, "reports": reports}, indent=2))
    return 0 if all_ok else 1


def _cmd_train_real() -> int:
    fixture, ds = _build_horizon_dataset(1042, 24)
    fam = ModelFamily.LOGISTIC_REGRESSION
    cfg = _make_config(
        family=fam,
        fixture=fixture,
        ds=ds,
        horizon_hours=24,
        seed=1042,
        cpu_threads=2,
    )
    real_cfg = cfg.model_copy(update={"data_origin": DataOrigin.OBSERVED})
    try:
        train_synthetic_model(
            dataset=ds,
            config=real_cfg,
            artifact_dir=DEFAULT_ARTIFACT_DIR / "blocked_real",
        )
    except RealTrainingBlockedError as exc:
        print(json.dumps({"status": "BLOCKED", "reason": str(exc)}, indent=2))
        return 2
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AFET360 WF-4C-PREP Synthetic Model Training CLI")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list-models", help="List available CPU wildfire model adapters")
    p_desc = sub.add_parser("describe-model", help="Describe a single model adapter")
    p_desc.add_argument("--family", required=True, choices=[m.value for m in ModelFamily])
    sub.add_parser("inspect-readiness", help="Inspect real vs synthetic training readiness gates")

    p_one = sub.add_parser("train-synthetic", help="Train a single synthetic horizon-specific model")
    p_one.add_argument("--family", required=True, choices=[m.value for m in ModelFamily])
    p_one.add_argument("--horizon", type=int, choices=(24, 48, 72), default=24)
    p_one.add_argument("--seed", type=int, default=1042)
    p_one.add_argument("--cpu-threads", type=int, choices=(1, 2), default=2)
    p_one.add_argument("--output-dir", type=Path, default=DEFAULT_ARTIFACT_DIR)

    p_all = sub.add_parser("train-synthetic-all", help="Train all 5 models x 3 horizons (15 synthetic runs)")
    p_all.add_argument("--seed", type=int, default=1042)
    p_all.add_argument("--cpu-threads", type=int, choices=(1, 2), default=2)
    p_all.add_argument("--output-dir", type=Path, default=DEFAULT_ARTIFACT_DIR)

    p_val = sub.add_parser("validate-artifacts", help="Verify SHA-256 & safe load of synthetic artifacts")
    p_val.add_argument("--output-dir", type=Path, default=DEFAULT_ARTIFACT_DIR)

    p_rep = sub.add_parser("reproduce-synthetic", help="Verify deterministic reproducibility across 5 models")
    p_rep.add_argument("--seed", type=int, default=1042)
    p_rep.add_argument("--cpu-threads", type=int, choices=(1, 2), default=2)
    p_rep.add_argument("--output-dir", type=Path, default=DEFAULT_ARTIFACT_DIR)

    sub.add_parser("train-real", help="Fail-closed real training guard (always exits 2)")

    args = parser.parse_args(argv)
    if args.command == "list-models":
        return _cmd_list_models()
    if args.command == "describe-model":
        return _cmd_describe_model(args.family)
    if args.command == "inspect-readiness":
        return _cmd_inspect_readiness()
    if args.command == "train-synthetic":
        return _cmd_train_synthetic(args.family, args.horizon, args.seed, args.cpu_threads, args.output_dir)
    if args.command == "train-synthetic-all":
        return _cmd_train_synthetic_all(args.seed, args.cpu_threads, args.output_dir)
    if args.command == "validate-artifacts":
        return _cmd_validate_artifacts(args.output_dir)
    if args.command == "reproduce-synthetic":
        return _cmd_reproduce_synthetic(args.seed, args.cpu_threads, args.output_dir)
    if args.command == "train-real":
        return _cmd_train_real()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
