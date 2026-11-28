"""WF-4D-PREP Synthetic Scientific Evaluation, Calibration & Uncertainty CLI.

Strictly offline, CPU-only (`cpu_threads <= 2`), and synthetic-only:
- NEVER initiates external scientific acquisition, real dataset builds, or real training.
- NEVER writes synthetic predictions to real scientific archives or prediction registries.
- `evaluate-real` ALWAYS fails closed with non-zero exit code (2).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "apps" / "api") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.science.common import DataOrigin  # noqa: E402
from afet360_api.science.forecasts import ForecastHorizon  # noqa: E402
from afet360_api.wildfire_ml.contracts import ExperimentClass  # noqa: E402
from afet360_api.wildfire_ml.evaluation_contracts import EvaluationProtocol  # noqa: E402
from afet360_api.wildfire_ml.evaluator import (  # noqa: E402
    RealEvaluationBlockedError,
    assert_real_evaluation_blocked,
    run_synthetic_evaluation_suite,
    validate_evaluation_artifacts,
)
from afet360_api.wildfire_ml.readiness import evaluate_dataset_readiness  # noqa: E402
from afet360_api.wildfire_ml.training_contracts import ModelFamily  # noqa: E402

DEFAULT_EVAL_DIR = (
    REPO_ROOT / ".local" / "research" / "wildfire_ml_prep" / "synthetic" / "evaluation"
)

HORIZON_MAP: dict[int, ForecastHorizon] = {
    24: ForecastHorizon.HOURS_24,
    48: ForecastHorizon.HOURS_48,
    72: ForecastHorizon.HOURS_72,
}


def _cmd_describe_metrics() -> int:
    proto = EvaluationProtocol()
    payload = {
        "protocol": proto.model_dump(mode="json"),
        "discrimination_metrics": [
            "average_precision (step recall-weighted, primary)",
            "trapezoidal_pr_auc (explicitly distinct from step AP)",
            "roc_auc (undefined single-class -> None, never 0 or 1)",
        ],
        "probability_quality_metrics": [
            "brier_score",
            "brier_skill_score (same-denominator Climatology reference)",
            "log_loss (versioned eps=1e-15 clipping)",
            "calibration_in_the_large",
            "reliability_diagram (uniform + equal-frequency, Wilson 95% CI, empty bins None)",
        ],
        "threshold_dependent_metrics": [
            "precision",
            "recall",
            "f1",
            "f2",
            "specificity",
            "balanced_accuracy",
            "fpr",
            "fnr",
            "confusion_matrix (tp, fp, tn, fn)",
        ],
        "uncertainty_and_event_metrics": [
            "paired_spatiotemporal_block_bootstrap_95_ci",
            "event_level_cluster_deduplicated_recall_and_episode_precision",
            "selective_abstention_and_risk_coverage_curve",
            "test_set_freeze_manifest",
        ],
    }
    print(json.dumps(payload, indent=2))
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
                "real_evaluation_allowed": False,
                "real_retrospective": retro.model_dump(mode="json"),
                "real_strict_as_of": strict.model_dump(mode="json"),
                "synthetic_evaluation": synth.model_dump(mode="json"),
            },
            indent=2,
        )
    )
    return 0


def _cmd_evaluate_synthetic(
    family_name: str, horizon_hours: int, seed: int, replicates: int, output_dir: Path
) -> int:
    fam = ModelFamily(family_name)
    fams = (
        (ModelFamily.CLIMATOLOGY_BASELINE, fam)
        if fam != ModelFamily.CLIMATOLOGY_BASELINE
        else (fam,)
    )
    summary = run_synthetic_evaluation_suite(
        output_dir=output_dir,
        horizons=(HORIZON_MAP[horizon_hours],),
        families=fams,
        seed=seed,
        bootstrap_replicates=replicates,
    )
    print(
        json.dumps(
            {
                "horizon": f"{horizon_hours}h",
                "model": fam.value,
                "result": summary["horizons"][f"{horizon_hours}h"]["models"][fam.value],
                "resources": summary["resources"],
                "timings_seconds": summary["timings_seconds"],
            },
            indent=2,
        )
    )
    return 0


def _cmd_evaluate_synthetic_all(seed: int, replicates: int, output_dir: Path) -> int:
    summary = run_synthetic_evaluation_suite(
        output_dir=output_dir,
        seed=seed,
        bootstrap_replicates=replicates,
    )
    print(
        json.dumps(
            {
                "attempted_evaluation_runs": summary["attempted_evaluation_runs"],
                "completed_evaluation_runs": summary["completed_evaluation_runs"],
                "calibration_runs_attempted": summary["calibration_runs_attempted"],
                "calibration_runs_rejected_or_insufficient": summary[
                    "calibration_runs_rejected_or_insufficient"
                ],
                "timings_seconds": summary["timings_seconds"],
                "resources": summary["resources"],
                "spatial_holdout_24h": summary["spatial_holdout_24h"],
                "summary_path": summary["summary_path"],
            },
            indent=2,
        )
    )
    return 0


def _cmd_calibrate_synthetic(horizon_hours: int, seed: int, output_dir: Path) -> int:
    summary = run_synthetic_evaluation_suite(
        output_dir=output_dir,
        horizons=(HORIZON_MAP[horizon_hours],),
        seed=seed,
        bootstrap_replicates=100,
    )
    h_key = f"{horizon_hours}h"
    cal_table = {
        fam: {
            "selected_calibration": info.get("selected_calibration"),
            "platt_status": info.get("platt_status"),
            "isotonic_status": info.get("isotonic_status"),
            "raw_brier": info.get("raw_brier"),
            "cal_brier": info.get("cal_brier"),
            "raw_log_loss": info.get("raw_log_loss"),
            "cal_log_loss": info.get("cal_log_loss"),
        }
        for fam, info in summary["horizons"][h_key]["models"].items()
    }
    print(json.dumps({"horizon": h_key, "calibration_summary": cal_table}, indent=2))
    return 0


def _cmd_compare_synthetic_models(
    horizon_hours: int, seed: int, replicates: int, output_dir: Path
) -> int:
    summary = run_synthetic_evaluation_suite(
        output_dir=output_dir,
        horizons=(HORIZON_MAP[horizon_hours],),
        seed=seed,
        bootstrap_replicates=replicates,
    )
    h_key = f"{horizon_hours}h"
    print(
        json.dumps(
            {
                "horizon": h_key,
                "paired_comparisons": summary["horizons"][h_key]["paired_comparisons"],
            },
            indent=2,
        )
    )
    return 0


def _cmd_validate_artifacts(output_dir: Path) -> int:
    res = validate_evaluation_artifacts(output_dir)
    print(json.dumps(res, indent=2))
    return 0 if res["status"] == "PASS" else 1


def _cmd_evaluate_real() -> int:
    try:
        assert_real_evaluation_blocked(
            data_origin=DataOrigin.OBSERVED,
            experiment_class=ExperimentClass.STRICT_AS_OF_FORECAST_RESEARCH,
        )
    except RealEvaluationBlockedError as exc:
        print(
            json.dumps(
                {
                    "status": "BLOCKED",
                    "reason": str(exc),
                    "real_models_evaluated": 0,
                },
                indent=2,
            )
        )
        return 2
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="AFET360 WF-4D-PREP Synthetic Evaluation CLI"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser(
        "describe-metrics", help="Describe scientific evaluation metrics & protocol"
    )
    sub.add_parser(
        "inspect-readiness", help="Inspect real vs synthetic evaluation readiness"
    )

    p_one = sub.add_parser(
        "evaluate-synthetic", help="Evaluate one model family on one horizon"
    )
    p_one.add_argument(
        "--family", required=True, choices=[m.value for m in ModelFamily]
    )
    p_one.add_argument("--horizon", type=int, choices=(24, 48, 72), default=24)
    p_one.add_argument("--seed", type=int, default=2042)
    p_one.add_argument("--replicates", type=int, default=200)
    p_one.add_argument("--output-dir", type=Path, default=DEFAULT_EVAL_DIR)

    p_all = sub.add_parser(
        "evaluate-synthetic-all", help="Evaluate all 5 models x 3 horizons (15 runs)"
    )
    p_all.add_argument("--seed", type=int, default=2042)
    p_all.add_argument("--replicates", type=int, default=200)
    p_all.add_argument("--output-dir", type=Path, default=DEFAULT_EVAL_DIR)

    p_cal = sub.add_parser(
        "calibrate-synthetic", help="Run Platt & Isotonic calibration on one horizon"
    )
    p_cal.add_argument("--horizon", type=int, choices=(24, 48, 72), default=24)
    p_cal.add_argument("--seed", type=int, default=2042)
    p_cal.add_argument("--output-dir", type=Path, default=DEFAULT_EVAL_DIR)

    p_cmp = sub.add_parser(
        "compare-synthetic-models", help="Paired block-bootstrap model comparisons"
    )
    p_cmp.add_argument("--horizon", type=int, choices=(24, 48, 72), default=24)
    p_cmp.add_argument("--seed", type=int, default=2042)
    p_cmp.add_argument("--replicates", type=int, default=200)
    p_cmp.add_argument("--output-dir", type=Path, default=DEFAULT_EVAL_DIR)

    p_val = sub.add_parser(
        "validate-evaluation-artifacts", help="Verify SHA-256 of evaluation bundles"
    )
    p_val.add_argument("--output-dir", type=Path, default=DEFAULT_EVAL_DIR)

    sub.add_parser(
        "evaluate-real",
        help="Fail-closed guard blocking real scientific evaluation (exit 2)",
    )

    args = parser.parse_args(argv)
    if args.command == "describe-metrics":
        return _cmd_describe_metrics()
    if args.command == "inspect-readiness":
        return _cmd_inspect_readiness()
    if args.command == "evaluate-synthetic":
        return _cmd_evaluate_synthetic(
            args.family, args.horizon, args.seed, args.replicates, args.output_dir
        )
    if args.command == "evaluate-synthetic-all":
        return _cmd_evaluate_synthetic_all(args.seed, args.replicates, args.output_dir)
    if args.command == "calibrate-synthetic":
        return _cmd_calibrate_synthetic(args.horizon, args.seed, args.output_dir)
    if args.command == "compare-synthetic-models":
        return _cmd_compare_synthetic_models(
            args.horizon, args.seed, args.replicates, args.output_dir
        )
    if args.command == "validate-evaluation-artifacts":
        return _cmd_validate_artifacts(args.output_dir)
    if args.command == "evaluate-real":
        return _cmd_evaluate_real()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
