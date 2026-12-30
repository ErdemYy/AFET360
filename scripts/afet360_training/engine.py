"""Centralized training orchestration, checkpoint/resume, quarantine, and experiment tracking."""

from __future__ import annotations

import os
import random
import shutil
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from .contracts import (
    ExecutionMode,
    ModelArtifactManifest,
    ModelCard,
    ModelLifecycleStatus,
    ResourceUsageReport,
    ScientificBoundaryGuard,
    utc_now_iso,
)
from .metrics import BaselineBeatResult
from .registry import PRODUCT_REGISTRY, evaluate_product_readiness
from .security import RunLock, SafeArtifactStore, check_python_compatibility, mask_secrets


def set_deterministic_seed(seed: int) -> None:
    """Set deterministic random seeds for Python and NumPy."""
    random.seed(seed)
    np.random.seed(seed)
    os.environ["PYTHONHASHSEED"] = str(seed)


def measure_peak_rss_mib() -> float:
    """Measure real OS process peak RSS in MiB (Linux/macOS via resource, Windows via psapi)."""
    try:
        import resource as _resource  # POSIX only
        import sys as _sys

        getrusage = getattr(_resource, "getrusage", None)
        rusage_self = getattr(_resource, "RUSAGE_SELF", None)
        if getrusage is not None and rusage_self is not None:
            ru = float(getrusage(rusage_self).ru_maxrss)
            if _sys.platform == "darwin":
                return round(ru / (1024.0 * 1024.0), 3)
            return round(ru / 1024.0, 3)
    except Exception:
        pass
    try:
        import ctypes

        class _ProcessMemoryCounters(ctypes.Structure):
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

        counters = _ProcessMemoryCounters()
        counters.cb = ctypes.sizeof(_ProcessMemoryCounters)
        kernel32 = getattr(ctypes, "windll").kernel32
        psapi = getattr(ctypes, "WinDLL")("psapi")
        kernel32.GetCurrentProcess.restype = ctypes.c_void_p
        psapi.GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]
        psapi.GetProcessMemoryInfo.restype = ctypes.c_int
        handle = kernel32.GetCurrentProcess()
        if psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
            return round(float(counters.PeakWorkingSetSize) / (1024.0 * 1024.0), 3)
    except Exception:
        pass
    return -1.0


def generate_run_id(product_id: str) -> str:
    """Generate a unique, traceable run ID for an experiment."""
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    short_uid = uuid.uuid4().hex[:8]
    clean_pid = product_id.lower().replace("_", "-")
    return f"{clean_pid}-{stamp}-{short_uid}"


class KaggleTimeGuard:
    """Monitor elapsed runtime and trigger graceful checkpoint/shutdown near Kaggle limit."""

    def __init__(self, max_runtime_seconds: float = 11.0 * 3600.0) -> None:
        self.start_time = time.monotonic()
        self.max_runtime_seconds = max_runtime_seconds

    def elapsed_seconds(self) -> float:
        return time.monotonic() - self.start_time

    def remaining_seconds(self) -> float:
        return max(0.0, self.max_runtime_seconds - self.elapsed_seconds())

    def should_checkpoint_and_stop(self, safety_margin_seconds: float = 900.0) -> bool:
        return self.remaining_seconds() <= safety_margin_seconds


class CheckpointManager:
    """Safe JSON/NPZ checkpointing and resume with SHA-256 verification."""

    def __init__(self, checkpoint_dir: Path) -> None:
        self.checkpoint_dir = checkpoint_dir
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)

    def save_state(self, run_id: str, step: str, payload: dict[str, Any]) -> Path:
        path = self.checkpoint_dir / f"{run_id}__{step}.json"
        SafeArtifactStore.save_json(
            {"run_id": run_id, "step": step, "saved_at_utc": utc_now_iso(), "state": payload},
            path,
        )
        return path

    def load_state(self, run_id: str, step: str) -> dict[str, Any] | None:
        path = self.checkpoint_dir / f"{run_id}__{step}.json"
        sha_path = path.with_suffix(".json.sha256")
        if not path.is_file() or not sha_path.is_file():
            return None
        expected_sha = sha_path.read_text(encoding="utf-8").strip().split()[0]
        return SafeArtifactStore.load_json(path, expected_sha256=expected_sha)


class QuarantineManager:
    """Isolate failed or invalid training runs without polluting valid model registries."""

    def __init__(self, quarantine_dir: Path) -> None:
        self.quarantine_dir = quarantine_dir
        self.quarantine_dir.mkdir(parents=True, exist_ok=True)

    def record_failure(
        self,
        run_id: str,
        product_id: str,
        reason: str,
        details: dict[str, Any] | None = None,
    ) -> Path:
        path = self.quarantine_dir / f"quarantine__{run_id}.json"
        SafeArtifactStore.save_json(
            {
                "run_id": run_id,
                "product_id": product_id,
                "status": ModelLifecycleStatus.VALIDATION_FAILED.value,
                "quarantined_at_utc": utc_now_iso(),
                "reason": mask_secrets(reason),
                "details": details or {},
            },
            path,
        )
        return path


@dataclass
class RunContext:
    """Execution context for a single MODEL-02 notebook or engine run."""

    product_id: str
    run_id: str
    execution_mode: ExecutionMode
    random_seed: int
    work_dir: Path
    guard: ScientificBoundaryGuard


class HazardTrainingRunner:
    """Unified precheck, readiness gate, locking, and artifact registration controller."""

    def __init__(self, work_dir: Path) -> None:
        self.work_dir = work_dir
        self.work_dir.mkdir(parents=True, exist_ok=True)
        self.checkpoints = CheckpointManager(work_dir / "checkpoints")
        self.quarantine = QuarantineManager(work_dir / "quarantine")

    def precheck(
        self,
        product_id: str,
        *,
        execution_mode: ExecutionMode = ExecutionMode.PRECHECK_ONLY,
        random_seed: int = 42,
        era5_daily_completed: int = 2,
        drive_manifest_verified: bool = False,
        flood_labels_verified: bool = False,
    ) -> dict[str, Any]:
        """Run mandatory safety, Python compatibility, and product readiness checks."""
        guard = ScientificBoundaryGuard()
        guard.assert_safe()
        set_deterministic_seed(random_seed)

        py_ok, py_ver = check_python_compatibility()
        if not py_ok:
            raise RuntimeError(f"Unsupported Python version: {py_ver} (requires >=3.10)")

        readiness = evaluate_product_readiness(
            product_id,
            era5_daily_completed=era5_daily_completed,
            drive_manifest_verified=drive_manifest_verified,
            flood_labels_verified=flood_labels_verified,
        )
        run_id = generate_run_id(product_id)
        disk_free_gib = shutil.disk_usage(self.work_dir).free / (1024**3)

        can_execute_training = (
            execution_mode == ExecutionMode.TRAINING_APPROVED and readiness.allowed_to_train
        )

        return {
            "run_id": run_id,
            "product_id": product_id,
            "python_version": py_ver,
            "execution_mode": execution_mode.value,
            "readiness_allowed": readiness.allowed_to_train,
            "readiness_status": readiness.status.value,
            "readiness_reasons": list(readiness.reasons),
            "can_execute_training": can_execute_training,
            "disk_free_gib": round(disk_free_gib, 3),
            "forecast_active": guard.forecast_active,
            "official_warning": guard.official_warning,
            "lightgbm_blocked": guard.lightgbm_blocked,
        }

    def register_experiment_result(
        self,
        *,
        run_id: str,
        product_id: str,
        algorithm_name: str,
        input_manifest_id: str,
        random_seed: int,
        model_arrays: dict[str, np.ndarray[Any, Any]],
        metrics: dict[str, float],
        baseline_beat: BaselineBeatResult,
        resource_usage: ResourceUsageReport,
        is_test_fixture: bool = False,
        existing_model_path: Path | None = None,
        existing_model_sha256: str | None = None,
    ) -> tuple[ModelArtifactManifest, ModelCard]:
        """Serialize model safely, enforce Baseline Beat Gate, and write manifest + ModelCard."""
        if is_test_fixture:
            # Test fixtures are isolated under test_fixtures/ and never marked TRAINED_RESEARCH
            target_root = self.work_dir / "test_fixtures" / run_id
            lifecycle = ModelLifecycleStatus.NOT_READY
        else:
            target_root = self.work_dir / "experiments" / run_id
            lifecycle = (
                ModelLifecycleStatus.TRAINED_RESEARCH
                if baseline_beat.passed
                else ModelLifecycleStatus.VALIDATION_FAILED
            )

        spec = PRODUCT_REGISTRY[product_id]
        lock = RunLock(self.work_dir / "locks", f"{product_id}_{run_id}")
        lock.acquire(run_id)
        try:
            if existing_model_path is not None and existing_model_sha256 is not None:
                artifact_path = existing_model_path
                artifact_sha = existing_model_sha256
                artifact_format = "npz_allow_pickle_false_full_model_v1"
            else:
                artifact_path = target_root / f"{algorithm_name}.npz"
                artifact_sha = SafeArtifactStore.save_npz(model_arrays, artifact_path)
                artifact_format = "npz_allow_pickle_false"

            manifest = ModelArtifactManifest(
                run_id=run_id,
                product_id=product_id,
                hazard=spec.hazard,
                model_category=spec.model_category,
                algorithm_name=algorithm_name,
                lifecycle_status=lifecycle,
                artifact_format=artifact_format,
                artifact_path=str(artifact_path),
                artifact_sha256=artifact_sha,
                input_manifest_id=input_manifest_id,
                random_seed=random_seed,
                created_at_utc=utc_now_iso(),
                metrics_summary=metrics,
                baseline_beat_passed=baseline_beat.passed,
            )
            SafeArtifactStore.save_json(manifest.to_dict(), target_root / "artifact_manifest.json")

            card = ModelCard(
                run_id=run_id,
                product_id=product_id,
                hazard=spec.hazard,
                model_category=spec.model_category,
                geographic_scope=spec.geographic_scope,
                temporal_scope=spec.validation_method,
                forecast_horizon=spec.forecast_horizon,
                validation_protocol=spec.validation_method,
                lifecycle_status=lifecycle,
                limitations=spec.limitations,
                metrics=metrics,
                baseline_comparison={
                    "metric": baseline_beat.metric_name,
                    "baseline": baseline_beat.baseline_value,
                    "candidate": baseline_beat.candidate_value,
                    "passed": baseline_beat.passed,
                    "margin": baseline_beat.margin,
                },
            )
            (target_root / "MODEL_CARD.md").write_text(card.to_markdown(), encoding="utf-8")
            SafeArtifactStore.save_json(
                {
                    "wall_time_seconds": resource_usage.wall_time_seconds,
                    "peak_rss_mib": resource_usage.peak_rss_mib,
                    "cpu_count": resource_usage.cpu_count,
                    "gpu_used": resource_usage.gpu_used,
                    "gpu_name": resource_usage.gpu_name,
                    "disk_free_gib": resource_usage.disk_free_gib,
                },
                target_root / "resource_usage.json",
            )

            if not baseline_beat.passed and not is_test_fixture:
                self.quarantine.record_failure(
                    run_id=run_id,
                    product_id=product_id,
                    reason=f"Candidate {algorithm_name} failed Baseline Beat Gate on {baseline_beat.metric_name}.",
                    details={"baseline": baseline_beat.baseline_value, "candidate": baseline_beat.candidate_value},
                )
            return manifest, card
        finally:
            lock.release()
