"""Horizon-specific CPU model training, reproducibility, and synthetic inference engine (WF-4C-PREP).

Enforces:
- Hard fail-closed blocking of real scientific model training (NOT bypassable by env/CLI flags).
- Pre-fit dataset checksum, horizon isolation, feature allowlist, and split/feature leakage verification.
- UNKNOWN / INSUFFICIENT_OBSERVATION exclusion from training labels (never turned into negative).
- OS-level process RSS measurement (`GetProcessMemoryInfo` on Windows / `ru_maxrss` on Linux).
- Synthetic-only inference (`DataOrigin.SYNTHETIC`, uncalibrated, never writes to real registries).
"""

from __future__ import annotations

import ctypes
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
import tracemalloc
from typing import Any, Literal
from uuid import NAMESPACE_URL, uuid5

from afet360_api.science.common import DataOrigin
from afet360_api.science.forecasts import ForecastHorizon
from afet360_api.science.observations import ObservationLabel

from .adapters import (
    MissingDependencyError,
    RowContext,
    WildfireModelAdapter,
    create_adapter,
)
from .contracts import DatasetBuildResult, ReadinessVerdict
from .leakage import detect_feature_leakage, detect_split_leakage
from .predictive_policy import resolve_predictive_feature_allowlist
from .readiness import ArchiveReadinessInputs, evaluate_dataset_readiness
from .training_contracts import (
    ClassImbalanceStats,
    ExperimentRunRecord,
    ModelTrainingConfig,
    RunStatus,
    SyntheticInferenceRecord,
)


class RealTrainingBlockedError(RuntimeError):
    """Raised whenever real scientific wildfire model training is attempted without readiness approval."""


class TrainingGateError(ValueError):
    """Raised when dataset eligibility, checksum, horizon, or leakage gates fail before fit."""


def get_os_process_memory_mib() -> tuple[float, float]:
    """Return `(working_set_mib, peak_working_set_mib)` from OS kernel APIs."""
    if sys.platform == "win32":
        class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
            _fields_ = [
                ("cb", ctypes.c_ulong),
                ("PageFaultCount", ctypes.c_ulong),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        counters = PROCESS_MEMORY_COUNTERS()
        counters.cb = ctypes.sizeof(counters)
        get_proc = ctypes.windll.kernel32.GetCurrentProcess
        get_proc.restype = ctypes.c_void_p
        get_mem = ctypes.windll.psapi.GetProcessMemoryInfo
        get_mem.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]
        get_mem.restype = ctypes.c_int
        handle = get_proc()
        ok = get_mem(handle, ctypes.byref(counters), counters.cb)
        if ok:
            return (
                round(counters.WorkingSetSize / (1024 * 1024), 3),
                round(counters.PeakWorkingSetSize / (1024 * 1024), 3),
            )
    else:
        import resource

        usage = resource.getrusage(resource.RUSAGE_SELF)
        # Linux ru_maxrss is in KiB
        rss_mib = round(usage.ru_maxrss / 1024.0, 3)
        return rss_mib, rss_mib
    return 0.0, 0.0


def _compute_split_imbalance(
    *,
    horizon: ForecastHorizon,
    split_name: Literal["TRAIN", "VALIDATION", "TEST"],
    labels_all: list[ObservationLabel],
    applied_pos_weight: float = 1.0,
) -> ClassImbalanceStats:
    pos = sum(1 for lbl in labels_all if lbl == ObservationLabel.POSITIVE)
    neg = sum(1 for lbl in labels_all if lbl == ObservationLabel.OBSERVED_NEGATIVE)
    unk = len(labels_all) - pos - neg
    eligible = pos + neg
    prev = round(pos / eligible, 6) if eligible > 0 else None
    return ClassImbalanceStats(
        horizon=horizon,
        split_name=split_name,
        positive_count=pos,
        observed_negative_count=neg,
        unknown_or_excluded_count=unk,
        eligible_count=eligible,
        class_prevalence=prev,
        applied_positive_weight=applied_pos_weight,
    )


@dataclass(frozen=True)
class TrainingOutcome:
    record: ExperimentRunRecord
    adapter: WildfireModelAdapter | None
    synthetic_test_predictions: tuple[SyntheticInferenceRecord, ...]


def train_synthetic_model(
    *,
    dataset: DatasetBuildResult,
    config: ModelTrainingConfig,
    artifact_dir: Path,
    experiment_id: str = "wf-4c-prep-synthetic-smoke",
    train_end: datetime | None = None,
    val_end: datetime | None = None,
    readiness_inputs: ArchiveReadinessInputs | None = None,
) -> TrainingOutcome:
    """Train a single horizon-specific CPU model on a verified synthetic dataset.

    Non-bypassable fail-closed gates:
    - Real scientific data is ALWAYS rejected with `RealTrainingBlockedError`.
    - Dataset checksum, split checksum, horizon isolation, feature allowlist, and leakage
      checks are re-verified before fit.
    - Empty or single-class training splits return `INSUFFICIENT_SAMPLE` with NO artifact.
    """
    started_at = datetime.now(UTC)
    cfg_hash = config.config_hash()
    model_run_id = uuid5(NAMESPACE_URL, f"afet360:wf4c:run:{experiment_id}:{cfg_hash}")

    # 1. Non-bypassable real-data fail-closed gate (checks config, manifest, AND every candidate/observation!)
    non_synth_cand = next(
        (c.data_origin for c in dataset.candidates if c.data_origin != DataOrigin.SYNTHETIC),
        None,
    )
    non_synth_obs = next(
        (
            obs.data_origin
            for vec in dataset.feature_vectors
            for obs in vec.observations
            if obs.data_origin != DataOrigin.SYNTHETIC
        ),
        None,
    )
    if (
        config.data_origin != DataOrigin.SYNTHETIC
        or dataset.manifest.data_origin != DataOrigin.SYNTHETIC
        or non_synth_cand is not None
        or non_synth_obs is not None
    ):
        effective_origin = (
            config.data_origin
            if config.data_origin != DataOrigin.SYNTHETIC
            else dataset.manifest.data_origin
            if dataset.manifest.data_origin != DataOrigin.SYNTHETIC
            else non_synth_cand
            if non_synth_cand is not None
            else non_synth_obs
            if non_synth_obs is not None
            else DataOrigin.OBSERVED
        )
        readiness = evaluate_dataset_readiness(
            data_origin=effective_origin,
            experiment_class=config.experiment_class,
            inputs=readiness_inputs,
        )
        raise RealTrainingBlockedError(
            f"Real wildfire model training is BLOCKED ({readiness.verdict.value}): "
            "Phase 4A acceptance, 13+1 readiness gates, and explicit Phase 4B/4C user approvals are required."
        )

    # 2. Dataset & split integrity checks
    if dataset.manifest.dataset_id != config.dataset_id:
        raise TrainingGateError("Dataset ID mismatch between dataset manifest and training config")
    if dataset.manifest.input_checksum != config.dataset_checksum:
        raise TrainingGateError("Dataset input_checksum mismatch")
    if dataset.split_manifest.split_id != config.split_id:
        raise TrainingGateError("Split ID mismatch")
    if dataset.split_manifest.manifest_checksum != config.split_checksum:
        raise TrainingGateError("Split manifest checksum mismatch")
    if dataset.manifest.experiment_class != config.experiment_class:
        raise TrainingGateError("ExperimentClass mismatch between dataset and config")

    # 3. Horizon isolation verification (no silent cross-horizon mixing!)
    horizons_in_ds = {c.horizon for c in dataset.candidates}
    if horizons_in_ds != {config.horizon}:
        raise TrainingGateError(
            f"Horizon isolation violated: config expects {int(config.horizon)}h, "
            f"dataset contains {[int(h) for h in sorted(horizons_in_ds, key=int)]}"
        )

    # 4. Predictive feature allowlist verification (blocks labels, outcome coverage, memorization fields)
    is_spatial = dataset.split_manifest.strategy == "SPATIAL_BLOCK_HOLDOUT"
    resolve_predictive_feature_allowlist(
        experiment_class=config.experiment_class,
        requested_features=config.feature_order,
        spatial_holdout=is_spatial,
    )

    # 5. Re-run leakage detectors before fit
    feat_leaks = detect_feature_leakage(
        candidates=list(dataset.candidates),
        feature_vectors=list(dataset.feature_vectors),
    )
    split_leaks = detect_split_leakage(
        candidates=list(dataset.candidates),
        split_manifest=dataset.split_manifest,
        train_end=train_end,
        val_end=val_end,
    )
    if feat_leaks or split_leaks:
        first = (feat_leaks + split_leaks)[0]
        raise TrainingGateError(
            f"Pre-training leakage gate blocked run: {first.rule_id} — {first.message}"
        )

    # 6. Partition candidates by split — UNKNOWN / INSUFFICIENT_OBSERVATION are NEVER made negative!
    cand_by_id = {c.sample_id: c for c in dataset.candidates}
    vec_by_id = {v.sample_id: v for v in dataset.feature_vectors}

    train_rows: list[dict[str, float | None]] = []
    train_labels: list[int] = []
    train_ctxs: list[RowContext] = []
    train_all_obs_labels: list[ObservationLabel] = []

    val_rows: list[dict[str, float | None]] = []
    val_labels: list[int] = []
    val_all_obs_labels: list[ObservationLabel] = []

    test_rows: list[dict[str, float | None]] = []
    test_ctxs: list[RowContext] = []
    purged_count = 0

    for assign in dataset.split_manifest.assignments:
        if assign.split == "PURGED_BUFFER":
            purged_count += 1
            continue
        cand = cand_by_id.get(assign.sample_id)
        vec = vec_by_id.get(assign.sample_id)
        if cand is None or vec is None:
            continue
        lbl = cand.label_decision.label
        ctx = RowContext(
            sample_id=cand.sample_id,
            cell_id=cand.cell_id,
            issue_time=cand.forecast_issue_time,
            split=assign.split,
        )
        if assign.split == "TRAIN":
            train_all_obs_labels.append(lbl)
            if cand.feature_eligible and lbl in {ObservationLabel.POSITIVE, ObservationLabel.OBSERVED_NEGATIVE}:
                train_rows.append(vec.values)
                train_labels.append(1 if lbl == ObservationLabel.POSITIVE else 0)
                train_ctxs.append(ctx)
        elif assign.split == "VALIDATION":
            val_all_obs_labels.append(lbl)
            if cand.feature_eligible and lbl in {ObservationLabel.POSITIVE, ObservationLabel.OBSERVED_NEGATIVE}:
                val_rows.append(vec.values)
                val_labels.append(1 if lbl == ObservationLabel.POSITIVE else 0)
        elif assign.split == "TEST":
            if cand.feature_eligible and lbl in {ObservationLabel.POSITIVE, ObservationLabel.OBSERVED_NEGATIVE}:
                test_rows.append(vec.values)
                test_ctxs.append(ctx)

    train_imb = _compute_split_imbalance(
        horizon=config.horizon, split_name="TRAIN", labels_all=train_all_obs_labels
    )
    val_imb = _compute_split_imbalance(
        horizon=config.horizon, split_name="VALIDATION", labels_all=val_all_obs_labels
    )

    def _fail_record(status: RunStatus, reason: str, elapsed_s: float) -> TrainingOutcome:
        _, peak_rss = get_os_process_memory_mib()
        rec = ExperimentRunRecord(
            experiment_id=experiment_id,
            model_run_id=model_run_id,
            dataset_id=dataset.manifest.dataset_id,
            config=config,
            config_hash=cfg_hash,
            input_checksum=dataset.manifest.input_checksum,
            output_checksum=None,
            started_at=started_at,
            finished_at=datetime.now(UTC),
            fit_duration_seconds=round(elapsed_s, 6),
            train_sample_count=len(train_labels),
            validation_sample_count=len(val_labels),
            test_sample_count=len(test_rows),
            purged_sample_count=purged_count,
            train_imbalance=train_imb,
            validation_imbalance=val_imb,
            scientific_readiness=ReadinessVerdict.READY_SYNTHETIC_ONLY,
            run_status=status,
            training_succeeded=False,
            convergence_status="FAILED",
            artifact=None,
            peak_process_rss_mib=peak_rss,
            peak_traced_mib=0.0,
            cpu_threads=config.cpu_threads,
            failure_reason=reason,
        )
        return TrainingOutcome(record=rec, adapter=None, synthetic_test_predictions=())

    # 7. Empty / single-class training protection (no fake artifact!)
    if len(train_labels) == 0:
        return _fail_record(RunStatus.INSUFFICIENT_SAMPLE, "Empty eligible TRAIN split", 0.0)
    if len(set(train_labels)) < 2:
        return _fail_record(
            RunStatus.INSUFFICIENT_SAMPLE,
            f"Single-class TRAIN split (unique labels={sorted(set(train_labels))})",
            0.0,
        )

    # 8. Fit adapter with OS RAM & wall-clock budget checks
    adapter = create_adapter(config.model_family)
    try:
        adapter.validate_config(config)
    except MissingDependencyError as exc:
        return _fail_record(RunStatus.BLOCKED_DEPENDENCY, str(exc), 0.0)

    tracemalloc.start()
    t0 = time.perf_counter()
    try:
        adapter.fit(
            config=config,
            train_rows=train_rows,
            train_labels=train_labels,
            train_contexts=train_ctxs,
            val_rows=val_rows if val_rows else None,
            val_labels=val_labels if val_labels else None,
        )
    except MissingDependencyError as exc:
        tracemalloc.stop()
        return _fail_record(RunStatus.BLOCKED_DEPENDENCY, str(exc), time.perf_counter() - t0)
    except Exception as exc:
        tracemalloc.stop()
        return _fail_record(RunStatus.FAILED, f"{type(exc).__name__}: {exc}", time.perf_counter() - t0)

    elapsed = time.perf_counter() - t0
    _, peak_traced_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    peak_traced_mib = round(peak_traced_bytes / (1024 * 1024), 3)
    _, peak_rss_mib = get_os_process_memory_mib()

    if elapsed > config.wall_clock_budget_seconds:
        return _fail_record(
            RunStatus.FAILED,
            f"Model fit exceeded wall_clock_budget_seconds ({elapsed:.2f}s > {config.wall_clock_budget_seconds}s)",
            elapsed,
        )
    if peak_rss_mib > config.ram_budget_mib:
        return _fail_record(
            RunStatus.FAILED,
            f"Process peak RSS exceeded ram_budget_mib ({peak_rss_mib:.2f} MiB > {config.ram_budget_mib} MiB)",
            elapsed,
        )

    # 9. Export & verify safe artifact
    artifact_meta = adapter.export_artifact(
        output_dir=artifact_dir, config=config, run_id=model_run_id
    )
    adapter.validate_artifact(artifact_meta)

    # 10. Synthetic-only held-out inference (never writes to real prediction registry)
    test_preds: list[SyntheticInferenceRecord] = []
    if test_rows:
        scores = adapter.predict_proba(
            rows=test_rows,
            contexts=test_ctxs,
            expected_feature_order=config.feature_order,
        )
        for ctx, (raw_s, prob_s) in zip(test_ctxs, scores, strict=True):
            test_preds.append(
                SyntheticInferenceRecord(
                    model_run_id=model_run_id,
                    sample_id=ctx.sample_id,
                    horizon=config.horizon,
                    raw_score=raw_s,
                    uncalibrated_probability_like=prob_s,
                    feature_order=config.feature_order,
                )
            )

    train_meta = adapter.get_training_metadata()
    applied_w = float(train_meta.get("applied_pos_weight", 1.0))
    train_imb_final = _compute_split_imbalance(
        horizon=config.horizon,
        split_name="TRAIN",
        labels_all=train_all_obs_labels,
        applied_pos_weight=applied_w,
    )
    conv_raw = str(train_meta.get("convergence_status", "CONVERGED"))
    conv_status: Literal["CONVERGED", "MAX_ITER_REACHED", "NOT_APPLICABLE", "FAILED", "BLOCKED"]
    if conv_raw == "MAX_ITER_REACHED":
        conv_status = "MAX_ITER_REACHED"
    elif conv_raw == "NOT_APPLICABLE":
        conv_status = "NOT_APPLICABLE"
    elif conv_raw == "FAILED":
        conv_status = "FAILED"
    elif conv_raw == "BLOCKED":
        conv_status = "BLOCKED"
    else:
        conv_status = "CONVERGED"

    out_checksum = sha256(
        json.dumps(
            {
                "artifact_sha256": artifact_meta.sha256,
                "pred_scores": [p.uncalibrated_probability_like for p in test_preds],
            },
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()

    rec = ExperimentRunRecord(
        experiment_id=experiment_id,
        model_run_id=model_run_id,
        dataset_id=dataset.manifest.dataset_id,
        config=config,
        config_hash=cfg_hash,
        input_checksum=dataset.manifest.input_checksum,
        output_checksum=out_checksum,
        started_at=started_at,
        finished_at=datetime.now(UTC),
        fit_duration_seconds=round(elapsed, 6),
        train_sample_count=len(train_labels),
        validation_sample_count=len(val_labels),
        test_sample_count=len(test_rows),
        purged_sample_count=purged_count,
        train_imbalance=train_imb_final,
        validation_imbalance=val_imb,
        scientific_readiness=ReadinessVerdict.READY_SYNTHETIC_ONLY,
        run_status=RunStatus.SYNTHETIC_SMOKE_TEST,
        training_succeeded=True,
        convergence_status=conv_status,
        artifact=artifact_meta,
        peak_process_rss_mib=peak_rss_mib,
        peak_traced_mib=peak_traced_mib,
        cpu_threads=config.cpu_threads,
        failure_reason=None,
    )
    return TrainingOutcome(
        record=rec,
        adapter=adapter,
        synthetic_test_predictions=tuple(test_preds),
    )


def verify_synthetic_reproducibility(
    *,
    dataset: DatasetBuildResult,
    config: ModelTrainingConfig,
    artifact_dir: Path,
    train_end: datetime | None = None,
    val_end: datetime | None = None,
    tolerance: float = 1e-6,
) -> dict[str, Any]:
    """Run two independent fits under identical seed/config/threads and compare predictions within tolerance."""
    out1 = train_synthetic_model(
        dataset=dataset,
        config=config,
        artifact_dir=artifact_dir / "repro_run1",
        experiment_id="wf-4c-repro-1",
        train_end=train_end,
        val_end=val_end,
    )
    out2 = train_synthetic_model(
        dataset=dataset,
        config=config,
        artifact_dir=artifact_dir / "repro_run2",
        experiment_id="wf-4c-repro-2",
        train_end=train_end,
        val_end=val_end,
    )
    if not (out1.record.training_succeeded and out2.record.training_succeeded):
        return {"reproducible": False, "reason": "One or both runs did not succeed"}
    p1 = [p.uncalibrated_probability_like for p in out1.synthetic_test_predictions]
    p2 = [p.uncalibrated_probability_like for p in out2.synthetic_test_predictions]
    max_abs_diff = max((abs(a - b) for a, b in zip(p1, p2, strict=True)), default=0.0)
    artifact_equal = (
        out1.record.artifact is not None
        and out2.record.artifact is not None
        and out1.record.artifact.sha256 == out2.record.artifact.sha256
    )
    return {
        "model_family": config.model_family.value,
        "horizon_hours": int(config.horizon),
        "reproducible_within_tolerance": max_abs_diff <= tolerance,
        "tolerance": tolerance,
        "max_abs_prediction_diff": round(max_abs_diff, 10),
        "artifact_sha256_equal": artifact_equal,
        "run1_artifact_sha256": out1.record.artifact.sha256 if out1.record.artifact else None,
        "run2_artifact_sha256": out2.record.artifact.sha256 if out2.record.artifact else None,
        "predictions_compared": len(p1),
    }
