"""LIVE-0 Common Scheduler Readiness & Safe Single-Run Lease (INACTIVE BY DEFAULT).

Hard safety invariant:
  `LIVE_SCHEDULER_ACTIVE = False`
No continuous background downloader or automatic periodic acquisition is started in LIVE-0.
This module defines the verified LIVE-1 scheduling contracts, single-run lease protection,
disk capacity gate, circuit-breaker/failure handling, and rate-limit budgets.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, datetime
import json
import os
from pathlib import Path
import shutil

from .source_registry import LIVE_SOURCE_REGISTRY

# Hardcoded fail-closed default for LIVE-0.
LIVE_SCHEDULER_ACTIVE: bool = False


@dataclass(frozen=True)
class SourceSchedulePolicy:
    source_id: str
    hazard_module: str
    ingestion_permitted: bool
    recommended_interval_minutes: int
    expected_latency_minutes: int
    rate_limit_rpm: int
    max_consecutive_failures_before_circuit_open: int
    circuit_cooldown_minutes: int
    disk_min_free_gib: float
    scheduler_enabled: bool = False

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


class SingleRunLeaseError(RuntimeError):
    """Raised fail-closed when another active scheduler lease already holds the lock."""


class SingleRunLease:
    """File-based single-run lease preventing concurrent overlapping ingestion jobs."""

    def __init__(self, lease_path: Path, *, owner: str = "live0-scheduler") -> None:
        self.lease_path = lease_path
        self.owner = owner
        self._acquired = False

    def acquire(self) -> None:
        self.lease_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(str(self.lease_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError as exc:
            raise SingleRunLeaseError(
                f"Active lease already exists at {self.lease_path}; refusing concurrent execution."
            ) from exc
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(
                {
                    "owner": self.owner,
                    "pid": os.getpid(),
                    "acquired_at_utc": datetime.now(UTC).isoformat(),
                },
                fh,
            )
        self._acquired = True

    def release(self) -> None:
        if self._acquired and self.lease_path.exists():
            self.lease_path.unlink(missing_ok=True)
            self._acquired = False

    def __enter__(self) -> SingleRunLease:
        self.acquire()
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        self.release()


def check_scheduler_disk_gate(path: Path, *, min_free_gib: float = 5.0) -> tuple[bool, float]:
    free_gib = round(shutil.disk_usage(path).free / (1024**3), 2)
    return (free_gib >= min_free_gib, free_gib)


def build_live1_schedule_policies() -> list[dict[str, object]]:
    """Return read-only LIVE-1 scheduling readiness policies for all registered sources."""
    policies: list[dict[str, object]] = []
    for src in LIVE_SOURCE_REGISTRY:
        policies.append(
            SourceSchedulePolicy(
                source_id=src.source_id,
                hazard_module=src.hazard_module,
                ingestion_permitted=src.ingestion_permitted,
                recommended_interval_minutes=src.recommended_interval_minutes,
                expected_latency_minutes=src.expected_latency_minutes,
                rate_limit_rpm=src.rate_limit_rpm,
                max_consecutive_failures_before_circuit_open=3,
                circuit_cooldown_minutes=30,
                disk_min_free_gib=5.0,
                scheduler_enabled=False,
            ).to_dict()
        )
    return policies
