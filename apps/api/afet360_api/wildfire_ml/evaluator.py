"""End-to-end WF-4D-PREP Synthetic Evaluation, Calibration, and Uncertainty Orchestrator.

Strictly synthetic-only:
- Non-bypassable `RealEvaluationBlockedError` blocks any real scientific evaluation until
  Phase 4A acceptance, 13+1 readiness gates, and explicit Phase 4B/4C/4D user approval.
- Never overwrites WF-4C-PREP v2 synthetic model artifacts.
- Stores evaluation artifacts ONLY under gitignored `.local/research/wildfire_ml_prep/synthetic/evaluation/`.
- Never writes synthetic predictions into the real research prediction registry.
"""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import time
from typing import Any, Literal
from uuid import UUID

from afet360_api.science.common import DataOrigin
from afet360_api.science.forecasts import ForecastHorizon
from afet360_api.science.observations import ObservationLabel
from afet360_api.science.research import CalibrationStatus

from .adapters import (
    ADAPTER_REGISTRY,
    RowContext,
    load_adapter_from_artifact,
)
from .builder import build_wildfire_dataset
from .calibration import (
    IsotonicCalibrator,
    PlattCalibrator,
    select_calibration_method_on_partition,
    select_decision_threshold,
)
from .contracts import ExperimentClass
from .evaluation_contracts import (
    EvaluationPartition,
    EvaluationProtocol,
    EvaluationSample,
)
from .feature_registry import WILDFIRE_FEATURE_REGISTRY_VERSION
from .metrics import (
    assert_synthetic_evaluation_origin,
    compute_classification_metrics,
    compute_denominator_report,
    compute_reliability_diagram,
    join_predictions_by_sample_id,
)
from .readiness import ArchiveReadinessInputs, evaluate_dataset_readiness
from .synthetic_v3 import (
    SYNTHETIC_EVAL_FIXTURE_V3_VERSION,
    SyntheticEvaluationFixtureV3,
    generate_synthetic_evaluation_fixture_v3,
)
from .trainer import get_os_process_memory_mib, train_synthetic_model
from .training_contracts import (
    ClassImbalanceStrategy,
    ModelFamily,
    ModelTrainingConfig,
)
from .uncertainty import (
    TestFreezeRegistry,
    block_bootstrap_metric,
    evaluate_event_level,
    evaluate_risk_coverage,
    paired_block_bootstrap_comparison,
)


class RealEvaluationBlockedError(RuntimeError):
    """Raised whenever real scientific wildfire model evaluation is attempted without readiness approval."""


def _sha256_json(obj: Any) -> str:
    return sha256(
        json.dumps(obj, sort_keys=True, default=str).encode("utf-8")
    ).hexdigest()


def _safe_eval_dir(output_dir: Path) -> Path:
    resolved = output_dir.resolve()
    if (
        "research/wildfire/" in resolved.as_posix().lower()
        and "wildfire_ml_prep" not in resolved.as_posix().lower()
    ):
        raise ValueError(
            "Evaluation artifacts must NEVER be written into the real scientific archive."
        )
    resolved.mkdir(parents=True, exist_ok=True)
    return resolved


def assert_real_evaluation_blocked(
    *,
    data_origin: DataOrigin,
    experiment_class: ExperimentClass,
    readiness_inputs: ArchiveReadinessInputs | None = None,
) -> None:
    if data_origin == DataOrigin.SYNTHETIC:
        return
    report = evaluate_dataset_readiness(
        data_origin=data_origin,
        experiment_class=experiment_class,
        inputs=readiness_inputs,
    )
    raise RealEvaluationBlockedError(
        f"Real wildfire model evaluation is BLOCKED ({report.verdict.value}): "
        "Phase 4A acceptance, 13+1 readiness gates, and explicit Phase 4B/4C/4D approvals are required."
    )


def _default_v3_hyperparams(family: ModelFamily) -> dict[str, Any]:
    if family == ModelFamily.CLIMATOLOGY_BASELINE:
        return {"mode": "cell_conditioned", "smoothing_alpha": 5.0}
    if family == ModelFamily.LOGISTIC_REGRESSION:
        return {"C": 1.0, "max_iter": 300, "solver": "lbfgs"}
    if family == ModelFamily.RANDOM_FOREST:
        return {
            "n_estimators": 60,
            "max_depth": 8,
            "min_samples_leaf": 5,
            "max_features": "sqrt",
        }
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


def _build_eval_samples_for_partition(
    *,
    fixture: SyntheticEvaluationFixtureV3,
    horizon: ForecastHorizon,
    partition: EvaluationPartition,
    model_run_id: UUID,
    dataset_id: UUID,
    dataset_checksum: str,
    split_checksum: str,
    adapter: Any,
    feature_order: tuple[str, ...],
) -> list[EvaluationSample]:
    parts = fixture.partitions_by_horizon[horizon]
    vec_by_id = {v.sample_id: v for v in fixture.vectors_by_horizon[horizon]}
    part_cands = [
        c
        for c in fixture.candidates_by_horizon[horizon]
        if parts[c.sample_id] == partition
    ]
    rows = [vec_by_id[c.sample_id].values for c in part_cands]
    ctxs = [
        RowContext(
            sample_id=c.sample_id,
            cell_id=c.cell_id,
            issue_time=c.forecast_issue_time,
            split=partition.value,
        )
        for c in part_cands
    ]
    raw_preds = (
        adapter.predict_proba(
            rows=rows, contexts=ctxs, expected_feature_order=feature_order
        )
        if rows
        else []
    )
    preds_by_id: dict[UUID, tuple[float | None, float | None, CalibrationStatus]] = {
        c.sample_id: (raw_s, prob_s, CalibrationStatus.UNCALIBRATED)
        for c, (raw_s, prob_s) in zip(part_cands, raw_preds, strict=True)
    }
    label_samples = [
        EvaluationSample(
            model_run_id=model_run_id,
            dataset_id=dataset_id,
            dataset_checksum=dataset_checksum,
            split_manifest_checksum=split_checksum,
            sample_id=c.sample_id,
            cell_id=c.cell_id,
            parent_10km_cell_id=c.parent_10km_cell_id,
            spatial_block=fixture.spatial_block_by_cell[c.cell_id],
            temporal_block=fixture.temporal_block_by_sample[c.sample_id],
            horizon=horizon,
            grid_id=c.grid_id,
            issue_time=c.forecast_issue_time,
            outcome_start=c.outcome_start,
            outcome_end=c.outcome_end,
            partition=partition,
            true_label=c.label_decision.label,
            coverage_status=c.label_decision.coverage_status,
            feature_eligible=c.feature_eligible,
            data_origin=c.data_origin,
            target_cluster_ids=c.label_decision.target_cluster_ids,
        )
        for c in part_cands
    ]
    joined = join_predictions_by_sample_id(
        label_samples=label_samples,
        predictions_by_id=preds_by_id,
        expected_horizon=horizon,
        expected_dataset_checksum=dataset_checksum,
        prediction_sample_ids_raw=[c.sample_id for c in part_cands],
    )
    assert_synthetic_evaluation_origin(joined)
    return joined


def run_synthetic_evaluation_suite(
    *,
    output_dir: Path,
    horizons: tuple[ForecastHorizon, ...] = (
        ForecastHorizon.HOURS_24,
        ForecastHorizon.HOURS_48,
        ForecastHorizon.HOURS_72,
    ),
    families: tuple[ModelFamily, ...] = tuple(ModelFamily),
    seed: int = 2042,
    cpu_threads: int = 2,
    bootstrap_replicates: int = 200,
    protocol: EvaluationProtocol | None = None,
) -> dict[str, Any]:
    """Run complete WF-4D-PREP synthetic evaluation, calibration, bootstrap, and spatial holdout suite."""
    proto = protocol or EvaluationProtocol()
    safe_dir = _safe_eval_dir(output_dir)
    t_total = time.perf_counter()
    cal_time_s = 0.0
    boot_time_s = 0.0
    eval_time_s = 0.0

    fixture = generate_synthetic_evaluation_fixture_v3(seed=seed)
    freeze_registry = TestFreezeRegistry(
        ledger_path=safe_dir / f"test_freeze_ledger_seed{seed}.json"
    )

    horizon_reports: dict[str, Any] = {}
    all_runs_summary: list[dict[str, Any]] = []
    attempted = 0
    completed = 0
    cal_runs_total = 0
    cal_rejected_total = 0

    for horizon in horizons:
        h_key = f"{int(horizon)}h"
        parts = fixture.partitions_by_horizon[horizon]
        # Build TRAIN + MODEL_SELECTION_VALIDATION training dataset for v3 (strictly excludes CAL/THR/TEST!)
        train_val_cands = [
            c
            for c in fixture.candidates_by_horizon[horizon]
            if parts[c.sample_id]
            in {
                EvaluationPartition.TRAIN,
                EvaluationPartition.MODEL_SELECTION_VALIDATION,
            }
        ]
        tv_ids = {c.sample_id for c in train_val_cands}
        train_val_vecs = [
            v for v in fixture.vectors_by_horizon[horizon] if v.sample_id in tv_ids
        ]
        tv_ds = build_wildfire_dataset(
            dataset_version=f"{SYNTHETIC_EVAL_FIXTURE_V3_VERSION}-h{int(horizon)}",
            data_origin=DataOrigin.SYNTHETIC,
            experiment_class=ExperimentClass.RETROSPECTIVE_EXPLANATORY,
            candidates=train_val_cands,
            feature_vectors=train_val_vecs,
            split_strategy="CHRONOLOGICAL_BLOCK",
            train_end=fixture.partition_boundaries["train_end"],
            val_end=fixture.partition_boundaries["val_end"],
        )

        # Store held-out samples per model for paired comparisons & baseline BSS
        test_raw_by_family: dict[str, list[EvaluationSample]] = {}
        test_cal_by_family: dict[str, list[EvaluationSample]] = {}
        model_results: dict[str, Any] = {}
        clim_baseline_probs: dict[UUID, float] | None = None

        # Ensure Climatology runs first so its exact held-out denominator provides BSS reference
        ordered_families = sorted(
            families,
            key=lambda f: (0 if f == ModelFamily.CLIMATOLOGY_BASELINE else 1, f.value),
        )

        for fam in ordered_families:
            attempted += 1
            cls = ADAPTER_REGISTRY[fam]
            cfg = ModelTrainingConfig(
                model_family=fam,
                model_version="wf-4d-prep.v3",
                algorithm_version=cls.algorithm_version,
                library_version=cls.library_version(),
                hyperparameters=_default_v3_hyperparams(fam),
                dataset_id=tv_ds.manifest.dataset_id,
                dataset_version=tv_ds.manifest.dataset_version,
                dataset_checksum=tv_ds.manifest.input_checksum,
                feature_registry_version=WILDFIRE_FEATURE_REGISTRY_VERSION,
                feature_allowlist=fixture.feature_order,
                feature_order=fixture.feature_order,
                horizon=horizon,
                experiment_class=ExperimentClass.RETROSPECTIVE_EXPLANATORY,
                split_id=tv_ds.split_manifest.split_id,
                split_checksum=tv_ds.split_manifest.manifest_checksum,
                data_origin=DataOrigin.SYNTHETIC,
                random_seed=seed,
                cpu_threads=cpu_threads,
                imbalance_strategy=ClassImbalanceStrategy.BALANCED,
            )
            train_out = train_synthetic_model(
                dataset=tv_ds,
                config=cfg,
                artifact_dir=safe_dir / "v3_models" / h_key / fam.value.lower(),
                experiment_id=f"wf-4d-prep-v3-{h_key}",
                train_end=fixture.partition_boundaries["train_end"],
                val_end=fixture.partition_boundaries["val_end"],
            )
            if (
                not train_out.record.training_succeeded
                or train_out.record.artifact is None
            ):
                model_results[fam.value] = {
                    "status": train_out.record.run_status.value,
                    "failure_reason": train_out.record.failure_reason,
                }
                continue

            # Round-trip restore from verified artifact (SHA-256 checked, zero pickle!)
            restored_adapter = load_adapter_from_artifact(train_out.record.artifact)
            ds_chk = fixture.dataset_checksum_by_horizon[horizon]
            sp_chk = tv_ds.split_manifest.manifest_checksum

            t_ev0 = time.perf_counter()
            cal_samples = _build_eval_samples_for_partition(
                fixture=fixture,
                horizon=horizon,
                partition=EvaluationPartition.CALIBRATION,
                model_run_id=train_out.record.model_run_id,
                dataset_id=tv_ds.manifest.dataset_id,
                dataset_checksum=ds_chk,
                split_checksum=sp_chk,
                adapter=restored_adapter,
                feature_order=fixture.feature_order,
            )
            thr_samples = _build_eval_samples_for_partition(
                fixture=fixture,
                horizon=horizon,
                partition=EvaluationPartition.THRESHOLD_SELECTION,
                model_run_id=train_out.record.model_run_id,
                dataset_id=tv_ds.manifest.dataset_id,
                dataset_checksum=ds_chk,
                split_checksum=sp_chk,
                adapter=restored_adapter,
                feature_order=fixture.feature_order,
            )
            test_samples_raw = _build_eval_samples_for_partition(
                fixture=fixture,
                horizon=horizon,
                partition=EvaluationPartition.HELD_OUT_TEST,
                model_run_id=train_out.record.model_run_id,
                dataset_id=tv_ds.manifest.dataset_id,
                dataset_checksum=ds_chk,
                split_checksum=sp_chk,
                adapter=restored_adapter,
                feature_order=fixture.feature_order,
            )
            eval_time_s += time.perf_counter() - t_ev0

            # Post-hoc calibration strictly on CALIBRATION partition
            t_cal0 = time.perf_counter()
            platt = PlattCalibrator()
            platt_run = platt.fit(
                samples=cal_samples,
                base_model_run_id=train_out.record.model_run_id,
                protocol=proto,
            )
            iso = IsotonicCalibrator()
            iso_run = iso.fit(
                samples=cal_samples,
                base_model_run_id=train_out.record.model_run_id,
                protocol=proto,
            )
            cal_runs_total += 2
            if platt_run.fit_status != "FITTED":
                cal_rejected_total += 1
            if iso_run.fit_status != "FITTED":
                cal_rejected_total += 1

            # Select best calibration method strictly on THRESHOLD_SELECTION (NEVER HELD_OUT_TEST!)
            _, thr_elig = compute_denominator_report(thr_samples)
            thr_raw_probs = [
                float(s.predicted_probability)
                for s in thr_elig
                if s.predicted_probability is not None
            ]
            thr_raw_logits = [
                float(s.raw_score) for s in thr_elig if s.raw_score is not None
            ]
            thr_platt_probs = platt.predict(thr_raw_logits) if platt.is_fitted else None
            thr_iso_probs = iso.predict(thr_raw_probs) if iso.is_fitted else None
            cal_sel = select_calibration_method_on_partition(
                selection_samples=thr_elig,
                raw_probs=thr_raw_probs,
                platt_probs=thr_platt_probs,
                isotonic_probs=thr_iso_probs,
                protocol=proto,
            )
            selected_cal_name = str(cal_sel["selected_method"])

            # Apply selected calibrator to THRESHOLD_SELECTION and HELD_OUT_TEST
            def _apply_cal(
                samples_in: list[EvaluationSample],
            ) -> list[EvaluationSample]:
                out_list: list[EvaluationSample] = []
                for s in samples_in:
                    if s.predicted_probability is None or s.raw_score is None:
                        out_list.append(s)
                        continue
                    if selected_cal_name == "PLATT_SIGMOID" and platt.is_fitted:
                        cp = platt.predict([float(s.raw_score)])[0]
                        out_list.append(
                            s.model_copy(
                                update={
                                    "predicted_probability": cp,
                                    "calibration_status": CalibrationStatus.CALIBRATED,
                                }
                            )
                        )
                    elif selected_cal_name == "ISOTONIC" and iso.is_fitted:
                        cp = iso.predict([float(s.predicted_probability)])[0]
                        out_list.append(
                            s.model_copy(
                                update={
                                    "predicted_probability": cp,
                                    "calibration_status": CalibrationStatus.CALIBRATED,
                                }
                            )
                        )
                    else:
                        out_list.append(s)
                return out_list

            thr_cal_samples = _apply_cal(thr_samples)
            test_cal_samples = _apply_cal(test_samples_raw)

            # Threshold selection strictly on THRESHOLD_SELECTION partition
            thr_fixed = select_decision_threshold(
                samples=thr_cal_samples, policy="FIXED_05", protocol=proto
            )
            thr_f1 = select_decision_threshold(
                samples=thr_cal_samples, policy="MAX_F1", protocol=proto
            )
            thr_recall = select_decision_threshold(
                samples=thr_cal_samples,
                policy="RECALL_CONSTRAINED",
                min_recall=0.60,
                protocol=proto,
            )
            cal_time_s += time.perf_counter() - t_cal0

            # Freeze held-out test configuration BEFORE evaluating HELD_OUT_TEST
            denom_test, test_elig_raw = compute_denominator_report(test_samples_raw)
            _, test_elig_cal = compute_denominator_report(test_cal_samples)
            sample_id_hash = _sha256_json([str(s.sample_id) for s in test_elig_cal])
            cal_checksum = (
                platt_run.output_checksum
                if selected_cal_name == "PLATT_SIGMOID" and platt_run.output_checksum
                else iso_run.output_checksum
                if selected_cal_name == "ISOTONIC" and iso_run.output_checksum
                else _sha256_json({"method": "RAW_UNCALIBRATED"})
            )
            freeze = freeze_registry.register_freeze(
                experiment_revision=1,
                dataset_checksum=ds_chk,
                model_artifact_checksum=train_out.record.artifact.sha256,
                preprocessor_checksum=train_out.record.config_hash,
                calibrator_checksum=cal_checksum,
                threshold_policy_checksum=thr_f1.policy_checksum,
                evaluation_protocol_version=proto.protocol_version,
                sample_identity_checksum=sample_id_hash,
                experiment_class=ExperimentClass.RETROSPECTIVE_EXPLANATORY,
                horizon=horizon,
                data_origin=DataOrigin.SYNTHETIC,
                model_key=fam.value,
            )
            freeze = freeze_registry.record_test_access(
                freeze_id=freeze.freeze_id,
                expected_fingerprint=freeze.fingerprint(),
                access_note=f"WF-4D-PREP synthetic evaluation ({fam.value}, {h_key})",
            )

            if fam == ModelFamily.CLIMATOLOGY_BASELINE:
                clim_baseline_probs = {
                    s.sample_id: float(s.predicted_probability)
                    for s in test_elig_cal
                    if s.predicted_probability is not None
                }

            t_ev1 = time.perf_counter()
            raw_metrics = compute_classification_metrics(
                eligible_samples=test_elig_raw,
                model_run_id=train_out.record.model_run_id,
                horizon=horizon,
                threshold=thr_fixed.selected_threshold,
                baseline_probabilities_by_id=clim_baseline_probs,
                protocol=proto,
            )
            cal_metrics = compute_classification_metrics(
                eligible_samples=test_elig_cal,
                model_run_id=train_out.record.model_run_id,
                horizon=horizon,
                threshold=thr_f1.selected_threshold,
                baseline_probabilities_by_id=clim_baseline_probs,
                protocol=proto,
            )
            y_test = [
                1 if s.true_label == ObservationLabel.POSITIVE else 0
                for s in test_elig_cal
            ]
            p_test = [
                float(s.predicted_probability)
                for s in test_elig_cal
                if s.predicted_probability is not None
            ]
            rel_uniform = compute_reliability_diagram(
                y_test,
                p_test,
                bin_count=proto.reliability_bin_count,
                strategy="UNIFORM_FIXED",
            )
            rel_quantile = compute_reliability_diagram(
                y_test, p_test, bin_count=5, strategy="EQUAL_FREQUENCY"
            )
            event_res = evaluate_event_level(
                eligible_samples=test_elig_cal,
                clusters_by_id=fixture.clusters_by_id,
                horizon=horizon,
                threshold=thr_f1.selected_threshold,
            )
            rc_curve = evaluate_risk_coverage(
                all_eligible_or_abstained=test_cal_samples,
                decision_threshold=thr_f1.selected_threshold,
            )
            eval_time_s += time.perf_counter() - t_ev1

            t_b0 = time.perf_counter()
            ap_ci = block_bootstrap_metric(
                eligible_samples=test_elig_cal,
                metric_name="average_precision",
                replicates=bootstrap_replicates,
                seed=seed + int(horizon),
                protocol=proto,
            )
            brier_ci = block_bootstrap_metric(
                eligible_samples=test_elig_cal,
                metric_name="brier_score",
                replicates=bootstrap_replicates,
                seed=seed + int(horizon),
                protocol=proto,
            )
            boot_time_s += time.perf_counter() - t_b0

            test_raw_by_family[fam.value] = test_elig_raw
            test_cal_by_family[fam.value] = test_elig_cal

            # Persist per-run evaluation bundle JSON
            run_bundle = {
                "model_family": fam.value,
                "horizon_hours": int(horizon),
                "model_run_id": str(train_out.record.model_run_id),
                "artifact_sha256": train_out.record.artifact.sha256,
                "denominator": denom_test.model_dump(mode="json"),
                "raw_metrics": raw_metrics.model_dump(mode="json"),
                "calibrated_metrics": cal_metrics.model_dump(mode="json"),
                "calibration_selection": cal_sel,
                "platt_run": platt_run.model_dump(mode="json"),
                "isotonic_run": iso_run.model_dump(mode="json"),
                "thresholds": {
                    "fixed_05": thr_fixed.model_dump(mode="json"),
                    "max_f1": thr_f1.model_dump(mode="json"),
                    "recall_constrained": thr_recall.model_dump(mode="json"),
                },
                "reliability_uniform": rel_uniform.model_dump(mode="json"),
                "reliability_quantile": rel_quantile.model_dump(mode="json"),
                "bootstrap_ci": {
                    "average_precision": ap_ci.model_dump(mode="json"),
                    "brier_score": brier_ci.model_dump(mode="json"),
                },
                "event_level": event_res.model_dump(mode="json"),
                "risk_coverage": rc_curve.model_dump(mode="json"),
                "test_freeze": freeze.model_dump(mode="json"),
            }
            bundle_path = safe_dir / f"eval_{fam.value.lower()}_{h_key}_seed{seed}.json"
            bundle_bytes = json.dumps(run_bundle, indent=2, sort_keys=True).encode(
                "utf-8"
            )
            bundle_path.write_bytes(bundle_bytes)
            bundle_sha = sha256(bundle_bytes).hexdigest()

            completed += 1
            model_results[fam.value] = {
                "bundle_path": str(bundle_path),
                "bundle_sha256": bundle_sha,
                "selected_calibration": selected_cal_name,
                "platt_status": platt_run.fit_status,
                "isotonic_status": iso_run.fit_status,
                "threshold_max_f1": thr_f1.selected_threshold,
                "raw_ap": raw_metrics.average_precision,
                "raw_trap_pr_auc": raw_metrics.trapezoidal_pr_auc,
                "raw_roc_auc": raw_metrics.roc_auc,
                "raw_brier": raw_metrics.brier_score,
                "raw_log_loss": raw_metrics.log_loss,
                "cal_ap": cal_metrics.average_precision,
                "cal_brier": cal_metrics.brier_score,
                "cal_bss_vs_clim": cal_metrics.brier_skill_score,
                "cal_log_loss": cal_metrics.log_loss,
                "cal_precision": cal_metrics.precision,
                "cal_recall": cal_metrics.recall,
                "cal_f1": cal_metrics.f1,
                "ap_ci_95": [ap_ci.ci_lower, ap_ci.ci_upper],
                "brier_ci_95": [brier_ci.ci_lower, brier_ci.ci_upper],
                "event_cluster_recall": event_res.cluster_detection_recall,
                "event_unique_clusters": event_res.unique_target_clusters,
                "event_episode_precision": event_res.event_episode_precision,
                "test_freeze_fingerprint": freeze.fingerprint(),
            }
            all_runs_summary.append(
                {
                    "horizon": h_key,
                    "model_family": fam.value,
                    "bundle_sha256": bundle_sha,
                    "cal_ap": cal_metrics.average_precision,
                    "cal_brier": cal_metrics.brier_score,
                    "selected_calibration": selected_cal_name,
                    "isotonic_status": iso_run.fit_status,
                }
            )

        # Paired block-bootstrap model comparisons on identical HELD_OUT_TEST denominator
        t_b1 = time.perf_counter()
        comparisons: list[dict[str, Any]] = []
        clim_key = ModelFamily.CLIMATOLOGY_BASELINE.value
        lr_key = ModelFamily.LOGISTIC_REGRESSION.value
        paired_metrics: tuple[Literal["average_precision", "brier_score"], ...] = (
            "average_precision",
            "brier_score",
        )
        if clim_key in test_cal_by_family:
            for fam_name in (
                ModelFamily.LOGISTIC_REGRESSION.value,
                ModelFamily.RANDOM_FOREST.value,
                ModelFamily.XGBOOST_CPU.value,
                ModelFamily.LIGHTGBM_CPU.value,
            ):
                if fam_name in test_cal_by_family:
                    for metric_n in paired_metrics:
                        comp = paired_block_bootstrap_comparison(
                            samples_a=test_cal_by_family[fam_name],
                            samples_b=test_cal_by_family[clim_key],
                            model_a_name=fam_name,
                            model_b_name=clim_key,
                            metric_name=metric_n,
                            horizon=horizon,
                            replicates=bootstrap_replicates,
                            seed=seed + int(horizon),
                            protocol=proto,
                        )
                        comparisons.append(comp.model_dump(mode="json"))
        if lr_key in test_cal_by_family:
            for fam_name in (
                ModelFamily.RANDOM_FOREST.value,
                ModelFamily.XGBOOST_CPU.value,
                ModelFamily.LIGHTGBM_CPU.value,
            ):
                if fam_name in test_cal_by_family:
                    comp = paired_block_bootstrap_comparison(
                        samples_a=test_cal_by_family[fam_name],
                        samples_b=test_cal_by_family[lr_key],
                        model_a_name=fam_name,
                        model_b_name=lr_key,
                        metric_name="average_precision",
                        horizon=horizon,
                        replicates=bootstrap_replicates,
                        seed=seed + int(horizon),
                        protocol=proto,
                    )
                    comparisons.append(comp.model_dump(mode="json"))
        # Raw vs Calibrated Brier comparison for Logistic Regression
        if lr_key in test_cal_by_family and lr_key in test_raw_by_family:
            comp_cal = paired_block_bootstrap_comparison(
                samples_a=test_cal_by_family[lr_key],
                samples_b=test_raw_by_family[lr_key],
                model_a_name=f"{lr_key}_CALIBRATED",
                model_b_name=f"{lr_key}_RAW",
                metric_name="brier_score",
                horizon=horizon,
                replicates=bootstrap_replicates,
                seed=seed + int(horizon),
                protocol=proto,
            )
            comparisons.append(comp_cal.model_dump(mode="json"))
        boot_time_s += time.perf_counter() - t_b1

        horizon_reports[h_key] = {
            "models": model_results,
            "paired_comparisons": comparisons,
        }

    # Dedicated Spatial Holdout Generalization Evaluation (24h, strictly separate from Chronological!)
    spatial_h = ForecastHorizon.HOURS_24
    spatial_ds = build_wildfire_dataset(
        dataset_version=f"{SYNTHETIC_EVAL_FIXTURE_V3_VERSION}-spatial-h24",
        data_origin=DataOrigin.SYNTHETIC,
        experiment_class=ExperimentClass.RETROSPECTIVE_EXPLANATORY,
        candidates=list(fixture.candidates_by_horizon[spatial_h]),
        feature_vectors=list(fixture.vectors_by_horizon[spatial_h]),
        split_strategy="SPATIAL_BLOCK_HOLDOUT",
        parent_cell_to_block=fixture.parent_cell_to_block,
        train_blocks={"BLK_TRAIN_NW", "BLK_TRAIN_N", "BLK_TRAIN_NE"},
        val_blocks={"BLK_VAL_SW"},
        test_blocks={"BLK_TEST_SE"},
        buffer_blocks={"BLK_BUFFER_C"},
    )
    spatial_eval: dict[str, Any] = {
        "split_strategy": "SPATIAL_BLOCK_HOLDOUT",
        "buffer_blocks_excluded": spatial_ds.split_manifest.buffer_blocks_excluded,
        "split_counts": spatial_ds.split_manifest.counts,
        "models": {},
    }
    for fam in (ModelFamily.CLIMATOLOGY_BASELINE, ModelFamily.LOGISTIC_REGRESSION):
        cls = ADAPTER_REGISTRY[fam]
        scfg = ModelTrainingConfig(
            model_family=fam,
            model_version="wf-4d-prep.v3.spatial",
            algorithm_version=cls.algorithm_version,
            library_version=cls.library_version(),
            hyperparameters=_default_v3_hyperparams(fam),
            dataset_id=spatial_ds.manifest.dataset_id,
            dataset_version=spatial_ds.manifest.dataset_version,
            dataset_checksum=spatial_ds.manifest.input_checksum,
            feature_registry_version=WILDFIRE_FEATURE_REGISTRY_VERSION,
            feature_allowlist=fixture.feature_order,
            feature_order=fixture.feature_order,
            horizon=spatial_h,
            experiment_class=ExperimentClass.RETROSPECTIVE_EXPLANATORY,
            split_id=spatial_ds.split_manifest.split_id,
            split_checksum=spatial_ds.split_manifest.manifest_checksum,
            data_origin=DataOrigin.SYNTHETIC,
            random_seed=seed,
            cpu_threads=cpu_threads,
            imbalance_strategy=ClassImbalanceStrategy.BALANCED,
        )
        sout = train_synthetic_model(
            dataset=spatial_ds,
            config=scfg,
            artifact_dir=safe_dir / "v3_spatial" / fam.value.lower(),
            experiment_id="wf-4d-prep-spatial-h24",
        )
        cand_by_id = {c.sample_id: c for c in spatial_ds.candidates}
        s_preds: dict[UUID, tuple[float | None, float | None, CalibrationStatus]] = {
            p.sample_id: (
                p.raw_score,
                p.uncalibrated_probability_like,
                CalibrationStatus.UNCALIBRATED,
            )
            for p in sout.synthetic_test_predictions
        }
        test_assign_ids = [
            a.sample_id
            for a in spatial_ds.split_manifest.assignments
            if a.split == "TEST"
        ]
        s_labels = [
            EvaluationSample(
                model_run_id=sout.record.model_run_id,
                dataset_id=spatial_ds.manifest.dataset_id,
                dataset_checksum=spatial_ds.manifest.input_checksum,
                split_manifest_checksum=spatial_ds.split_manifest.manifest_checksum,
                sample_id=sid,
                cell_id=cand_by_id[sid].cell_id,
                parent_10km_cell_id=cand_by_id[sid].parent_10km_cell_id,
                spatial_block=fixture.spatial_block_by_cell[cand_by_id[sid].cell_id],
                temporal_block=fixture.temporal_block_by_sample[sid],
                horizon=spatial_h,
                grid_id=cand_by_id[sid].grid_id,
                issue_time=cand_by_id[sid].forecast_issue_time,
                outcome_start=cand_by_id[sid].outcome_start,
                outcome_end=cand_by_id[sid].outcome_end,
                partition=EvaluationPartition.HELD_OUT_TEST,
                true_label=cand_by_id[sid].label_decision.label,
                coverage_status=cand_by_id[sid].label_decision.coverage_status,
                feature_eligible=cand_by_id[sid].feature_eligible,
                data_origin=DataOrigin.SYNTHETIC,
                target_cluster_ids=cand_by_id[sid].label_decision.target_cluster_ids,
            )
            for sid in test_assign_ids
        ]
        s_joined = join_predictions_by_sample_id(
            label_samples=s_labels,
            predictions_by_id=s_preds,
            expected_horizon=spatial_h,
            expected_dataset_checksum=spatial_ds.manifest.input_checksum,
        )
        s_denom, s_elig = compute_denominator_report(s_joined)
        s_met = compute_classification_metrics(
            eligible_samples=s_elig,
            model_run_id=sout.record.model_run_id,
            horizon=spatial_h,
            threshold=0.5,
            protocol=proto,
        )
        spatial_eval["models"][fam.value] = {
            "eligible_samples": s_denom.eligible_total,
            "excluded_samples": s_denom.excluded_total,
            "average_precision": s_met.average_precision,
            "roc_auc": s_met.roc_auc,
            "brier_score": s_met.brier_score,
            "unseen_cell_fallback_verified": (fam == ModelFamily.CLIMATOLOGY_BASELINE),
        }

    ws_mib, peak_rss_mib = get_os_process_memory_mib()
    total_artifact_bytes = sum(
        f.stat().st_size for f in safe_dir.rglob("*") if f.is_file()
    )

    summary: dict[str, Any] = {
        "protocol_version": proto.protocol_version,
        "fixture_version": fixture.version,
        "seed": seed,
        "data_origin": DataOrigin.SYNTHETIC.value,
        "attempted_evaluation_runs": attempted,
        "completed_evaluation_runs": completed,
        "calibration_runs_attempted": cal_runs_total,
        "calibration_runs_rejected_or_insufficient": cal_rejected_total,
        "bootstrap_replicates": bootstrap_replicates,
        "timings_seconds": {
            "total_wall_clock": round(time.perf_counter() - t_total, 4),
            "evaluation": round(eval_time_s, 4),
            "calibration": round(cal_time_s, 4),
            "bootstrap": round(boot_time_s, 4),
        },
        "resources": {
            "working_set_mib": ws_mib,
            "peak_process_rss_mib": peak_rss_mib,
            "cpu_threads": cpu_threads,
            "gpu_used": False,
            "evaluation_artifact_dir_bytes": total_artifact_bytes,
            "evaluation_artifact_dir_mib": round(
                total_artifact_bytes / (1024 * 1024), 4
            ),
        },
        "scientific_boundaries": {
            "real_models_trained": 0,
            "real_models_evaluated": 0,
            "real_negative_labels_generated": 0,
            "real_research_predictions_generated": 0,
            "phase_4b_status": "NOT_STARTED",
        },
        "horizons": horizon_reports,
        "spatial_holdout_24h": spatial_eval,
        "runs_index": all_runs_summary,
    }
    if len(horizons) == 3:
        summary_path = safe_dir / f"evaluation_suite_summary_seed{seed}.json"
    else:
        h_tag = "_".join(f"{h}h" for h in horizons)
        summary_path = safe_dir / f"evaluation_suite_summary_{h_tag}_seed{seed}.json"
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    summary["summary_path"] = str(summary_path)
    return summary


def validate_evaluation_artifacts(output_dir: Path) -> dict[str, Any]:
    """Verify SHA-256 digests and presence of all evaluation bundles listed in the latest summary."""
    full_summaries = sorted(output_dir.glob("evaluation_suite_summary_seed*.json"))
    summary_files = full_summaries or sorted(
        output_dir.glob("evaluation_suite_summary_*.json")
    )
    if not summary_files:
        return {
            "status": "FAIL",
            "verified_bundles": 0,
            "errors": ["No evaluation summary found"],
        }
    data = json.loads(summary_files[-1].read_text(encoding="utf-8"))
    verified = 0
    errors: list[str] = []
    for h_data in data.get("horizons", {}).values():
        for fam, info in h_data.get("models", {}).items():
            bpath = Path(info["bundle_path"])
            if not bpath.is_file():
                errors.append(f"Missing bundle for {fam}: {bpath}")
                continue
            actual = sha256(bpath.read_bytes()).hexdigest()
            if actual != info["bundle_sha256"]:
                errors.append(f"SHA-256 mismatch for {fam}: {bpath}")
            else:
                verified += 1
    return {
        "status": "PASS" if not errors and verified > 0 else "FAIL",
        "verified_bundles": verified,
        "errors": errors,
    }
