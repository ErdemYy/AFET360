"""LIVE-1 Controlled Persistent Multi-Hazard Acquisition Scheduler (OFF BY DEFAULT).

Hard safety invariants:
- `LIVE_SCHEDULER_ACTIVE = False` by default.
- Activation requires BOTH `SchedulerConfig.enabled = True` AND
  `SchedulerConfig.explicit_operator_approval = True`, PLUS an explicit allowlist
  of permitted sources (`ingestion_permitted = True`).
- Single worker lease + per-source concurrency lock with stale lease recovery
  and strict owner/token validation.
- Disk capacity gate (`>= 5 GiB`), transfer budget gate (`<= 100 MiB`),
  source-specific schedules, persistent job state, retry/backoff, circuit breaker,
  heartbeat, graceful shutdown, and restart recovery.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime, timedelta
import json
import os
from pathlib import Path
import shutil
from typing import Any, Protocol
from uuid import uuid4

from .repository import LeaseConflictError, LeaseHandle, LeaseOwnershipError, LiveRepository
from .source_registry import LIVE_SOURCE_REGISTRY, LiveSourceSpec, get_live_source

# Hardcoded fail-closed default. Never flips to True automatically at import/startup.
LIVE_SCHEDULER_ACTIVE: bool = False


class SchedulerActivationError(PermissionError):
    """Raised fail-closed when scheduler activation lacks explicit config + operator approval."""


class SingleRunLeaseError(RuntimeError):
    """Raised fail-closed when another active scheduler lease already holds the lock."""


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


class SingleRunLease:
    """File-based single-run lease with stale-lease recovery and owner/token validation."""

    def __init__(
        self,
        lease_path: Path,
        *,
        owner: str = "live1-scheduler",
        ttl_seconds: int = 300,
        clock_fn: Callable[[], datetime] | None = None,
    ) -> None:
        self.lease_path = lease_path
        self.owner = owner
        self.ttl_seconds = ttl_seconds
        self._clock = clock_fn or (lambda: datetime.now(UTC))
        self.lease_token: str = uuid4().hex
        self._acquired = False
        self.recovered_stale = False

    def _read_existing(self) -> dict[str, Any] | None:
        if not self.lease_path.exists():
            return None
        try:
            raw = json.loads(self.lease_path.read_text(encoding="utf-8"))
            return raw if isinstance(raw, dict) else None
        except Exception:
            return None

    def acquire(self) -> None:
        self.lease_path.parent.mkdir(parents=True, exist_ok=True)
        now = self._clock()
        expires = now + timedelta(seconds=self.ttl_seconds)
        payload = {
            "owner": self.owner,
            "lease_token": self.lease_token,
            "pid": os.getpid(),
            "acquired_at_utc": now.isoformat(),
            "expires_at_utc": expires.isoformat(),
        }
        try:
            fd = os.open(str(self.lease_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(payload, fh)
            self._acquired = True
            self.recovered_stale = False
            return
        except FileExistsError:
            existing = self._read_existing()
            if existing is not None:
                exp_str = existing.get("expires_at_utc")
                if isinstance(exp_str, str):
                    try:
                        exp_dt = datetime.fromisoformat(exp_str)
                        if exp_dt.tzinfo is None:
                            exp_dt = exp_dt.replace(tzinfo=UTC)
                        if exp_dt <= now:
                            # Stale lease recovery: atomically replace expired lease
                            tmp = self.lease_path.with_suffix(".recover.tmp")
                            tmp.write_text(json.dumps(payload), encoding="utf-8")
                            tmp.replace(self.lease_path)
                            self._acquired = True
                            self.recovered_stale = True
                            return
                    except ValueError:
                        pass
            raise SingleRunLeaseError(
                f"Active lease already exists at {self.lease_path}; refusing concurrent execution."
            )

    def release(self) -> None:
        if not self._acquired or not self.lease_path.exists():
            return
        existing = self._read_existing()
        if existing is not None and (
            existing.get("owner") != self.owner
            or existing.get("lease_token") != self.lease_token
        ):
            self._acquired = False
            raise LeaseOwnershipError(
                f"Refusing to release file lease {self.lease_path}: owner/token mismatch."
            )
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


# ==================== CONTROLLED PERSISTENT SCHEDULER SERVICE ====================


class SchedulerStateBackend(Protocol):
    def get_total_transfer_bytes(self) -> int: ...
    def get_job_state(self, source_id: str) -> dict[str, Any] | None: ...
    def upsert_job_state(
        self,
        source_id: str,
        hazard_module: str,
        *,
        scheduler_enabled: bool,
        interval_minutes: int,
        next_run_at_utc: datetime | None,
        last_run_started_utc: datetime | None,
        last_run_finished_utc: datetime | None,
        last_run_id: str | None,
        last_outcome: str | None,
        consecutive_failures: int,
        circuit_state: str,
        circuit_opened_at_utc: datetime | None,
        circuit_cooldown_until_utc: datetime | None,
        backoff_until_utc: datetime | None,
        heartbeat_utc: datetime | None,
        worker_owner_id: str | None,
        now_utc: datetime | None = None,
    ) -> None: ...
    def acquire_lease(
        self,
        lease_key: str,
        *,
        owner_id: str,
        ttl_seconds: int = 300,
        now_utc: datetime | None = None,
    ) -> LeaseHandle: ...
    def renew_lease(
        self,
        handle: LeaseHandle,
        *,
        ttl_seconds: int = 300,
        now_utc: datetime | None = None,
    ) -> LeaseHandle: ...
    def release_lease(
        self,
        handle: LeaseHandle,
        *,
        now_utc: datetime | None = None,
    ) -> None: ...


class InMemorySchedulerStore:
    """Deterministic in-memory state backend for synthetic-clock unit tests (mirrors LiveRepository)."""

    def __init__(self) -> None:
        self.jobs: dict[str, dict[str, Any]] = {}
        self.leases: dict[str, dict[str, Any]] = {}
        self.total_transfer_bytes: int = 0

    def get_total_transfer_bytes(self) -> int:
        return self.total_transfer_bytes

    def get_job_state(self, source_id: str) -> dict[str, Any] | None:
        row = self.jobs.get(source_id)
        return dict(row) if row is not None else None

    def upsert_job_state(
        self,
        source_id: str,
        hazard_module: str,
        *,
        scheduler_enabled: bool,
        interval_minutes: int,
        next_run_at_utc: datetime | None,
        last_run_started_utc: datetime | None,
        last_run_finished_utc: datetime | None,
        last_run_id: str | None,
        last_outcome: str | None,
        consecutive_failures: int,
        circuit_state: str,
        circuit_opened_at_utc: datetime | None,
        circuit_cooldown_until_utc: datetime | None,
        backoff_until_utc: datetime | None,
        heartbeat_utc: datetime | None,
        worker_owner_id: str | None,
        now_utc: datetime | None = None,
    ) -> None:
        self.jobs[source_id] = {
            "source_id": source_id,
            "hazard_module": hazard_module,
            "scheduler_enabled": scheduler_enabled,
            "interval_minutes": interval_minutes,
            "next_run_at_utc": next_run_at_utc,
            "last_run_started_utc": last_run_started_utc,
            "last_run_finished_utc": last_run_finished_utc,
            "last_run_id": last_run_id,
            "last_outcome": last_outcome,
            "consecutive_failures": consecutive_failures,
            "circuit_state": circuit_state,
            "circuit_opened_at_utc": circuit_opened_at_utc,
            "circuit_cooldown_until_utc": circuit_cooldown_until_utc,
            "backoff_until_utc": backoff_until_utc,
            "heartbeat_utc": heartbeat_utc,
            "worker_owner_id": worker_owner_id,
            "updated_at_utc": now_utc or datetime.now(UTC),
        }

    def acquire_lease(
        self,
        lease_key: str,
        *,
        owner_id: str,
        ttl_seconds: int = 300,
        now_utc: datetime | None = None,
    ) -> LeaseHandle:
        now = now_utc or datetime.now(UTC)
        exp = now + timedelta(seconds=ttl_seconds)
        tok = uuid4().hex
        existing = self.leases.get(lease_key)
        if existing and existing["is_active"] and existing["expires_at_utc"] > now:
            raise LeaseConflictError(
                f"Active lease {lease_key!r} held by {existing['owner_id']!r}"
            )
        recovered = bool(existing and existing["is_active"] and existing["expires_at_utc"] <= now)
        prev_cnt = int(existing["stale_recovery_count"]) if existing else 0
        self.leases[lease_key] = {
            "lease_key": lease_key,
            "owner_id": owner_id,
            "lease_token": tok,
            "is_active": True,
            "acquired_at_utc": now,
            "heartbeat_utc": now,
            "expires_at_utc": exp,
            "released_at_utc": None,
            "stale_recovery_count": prev_cnt + (1 if recovered else 0),
        }
        return LeaseHandle(
            lease_key=lease_key,
            owner_id=owner_id,
            lease_token=tok,
            acquired_at_utc=now,
            expires_at_utc=exp,
            recovered_stale=recovered,
        )

    def renew_lease(
        self,
        handle: LeaseHandle,
        *,
        ttl_seconds: int = 300,
        now_utc: datetime | None = None,
    ) -> LeaseHandle:
        now = now_utc or datetime.now(UTC)
        existing = self.leases.get(handle.lease_key)
        if (
            not existing
            or not existing["is_active"]
            or existing["owner_id"] != handle.owner_id
            or existing["lease_token"] != handle.lease_token
        ):
            raise LeaseOwnershipError(f"Lease ownership mismatch for {handle.lease_key!r}")
        new_exp = now + timedelta(seconds=ttl_seconds)
        existing["heartbeat_utc"] = now
        existing["expires_at_utc"] = new_exp
        return LeaseHandle(
            lease_key=handle.lease_key,
            owner_id=handle.owner_id,
            lease_token=handle.lease_token,
            acquired_at_utc=handle.acquired_at_utc,
            expires_at_utc=new_exp,
            recovered_stale=handle.recovered_stale,
        )

    def release_lease(
        self,
        handle: LeaseHandle,
        *,
        now_utc: datetime | None = None,
    ) -> None:
        now = now_utc or datetime.now(UTC)
        existing = self.leases.get(handle.lease_key)
        if (
            not existing
            or not existing["is_active"]
            or existing["owner_id"] != handle.owner_id
            or existing["lease_token"] != handle.lease_token
        ):
            raise LeaseOwnershipError(f"Lease ownership mismatch for {handle.lease_key!r}")
        existing["is_active"] = False
        existing["released_at_utc"] = now


@dataclass(frozen=True)
class SchedulerConfig:
    enabled: bool = False
    explicit_operator_approval: bool = False
    enabled_sources: tuple[str, ...] = ()
    worker_owner_id: str = "live1-scheduler-worker"
    lease_ttl_seconds: int = 300
    disk_path: Path = Path(".")
    disk_min_free_gib: float = 5.0
    max_total_transfer_bytes: int = 100 * 1024 * 1024  # 100 MiB pilot cap
    max_run_duration_seconds: int = 7200               # 2 hours max controlled pilot
    max_consecutive_failures: int = 3
    circuit_cooldown_minutes: int = 30
    backoff_base_seconds: int = 60
    backoff_max_seconds: int = 1800
    source_interval_overrides: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class JobExecutionResult:
    run_id: str
    source_id: str
    success: bool
    outcome_status: str
    transfer_bytes: int = 0
    error_detail: str | None = None


@dataclass(frozen=True)
class SchedulerTickReport:
    tick_at_utc: str
    worker_owner_id: str
    disk_gate_ok: bool
    disk_free_gib: float
    transfer_budget_ok: bool
    total_transfer_bytes: int
    executed_jobs: tuple[JobExecutionResult, ...]
    skipped_reasons: dict[str, str]
    shutdown_requested: bool


class LiveAcquisitionScheduler:
    """Controlled, lease-protected, restart-recoverable multi-hazard scheduler."""

    GLOBAL_LEASE_KEY = "live:scheduler:worker"

    def __init__(
        self,
        config: SchedulerConfig,
        *,
        backend: SchedulerStateBackend | LiveRepository,
        job_runner: Callable[[LiveSourceSpec, datetime], JobExecutionResult],
        clock_fn: Callable[[], datetime] | None = None,
        disk_check_fn: Callable[[Path, float], tuple[bool, float]] | None = None,
    ) -> None:
        self.config = config
        self.backend = backend
        self.job_runner = job_runner
        self._clock = clock_fn or (lambda: datetime.now(UTC))
        self._disk_check = disk_check_fn or (
            lambda p, m: check_scheduler_disk_gate(p, min_free_gib=m)
        )
        self._worker_lease: LeaseHandle | None = None
        self._started_at_utc: datetime | None = None
        self._shutdown_requested: bool = False
        self._active: bool = False
        self._allowed_specs: dict[str, LiveSourceSpec] = {}

    @property
    def is_active(self) -> bool:
        return self._active

    @property
    def worker_lease(self) -> LeaseHandle | None:
        return self._worker_lease

    def _validate_activation(self) -> dict[str, LiveSourceSpec]:
        if not self.config.enabled or not self.config.explicit_operator_approval:
            raise SchedulerActivationError(
                "Scheduler is OFF by default. Activation requires BOTH "
                "enabled=True AND explicit_operator_approval=True."
            )
        if not self.config.enabled_sources:
            raise SchedulerActivationError(
                "enabled_sources allowlist is empty; refusing to start scheduler."
            )
        specs: dict[str, LiveSourceSpec] = {}
        for sid in self.config.enabled_sources:
            spec = get_live_source(sid)
            if spec is None:
                raise SchedulerActivationError(f"Unknown source_id in allowlist: {sid!r}")
            if not spec.ingestion_permitted:
                raise SchedulerActivationError(
                    f"Source {sid!r} is fail-closed (ingestion_permitted=False); "
                    f"access_status={spec.access_status!r}."
                )
            specs[sid] = spec
        return specs

    def activate(self) -> LeaseHandle:
        """Validate allowlist & approval, acquire global worker lease, and recover persisted state."""
        self._allowed_specs = self._validate_activation()
        now = self._clock()
        self._worker_lease = self.backend.acquire_lease(
            self.GLOBAL_LEASE_KEY,
            owner_id=self.config.worker_owner_id,
            ttl_seconds=self.config.lease_ttl_seconds,
            now_utc=now,
        )
        self._started_at_utc = now
        self._shutdown_requested = False
        self._active = True

        # Initialize or recover persisted job state for every allowlisted source
        for sid, spec in self._allowed_specs.items():
            interval = self.config.source_interval_overrides.get(
                sid, max(spec.recommended_interval_minutes, 1)
            )
            existing = self.backend.get_job_state(sid)
            if existing is None:
                self.backend.upsert_job_state(
                    sid,
                    spec.hazard_module,
                    scheduler_enabled=True,
                    interval_minutes=interval,
                    next_run_at_utc=now,  # Due immediately on first activation
                    last_run_started_utc=None,
                    last_run_finished_utc=None,
                    last_run_id=None,
                    last_outcome=None,
                    consecutive_failures=0,
                    circuit_state="CLOSED",
                    circuit_opened_at_utc=None,
                    circuit_cooldown_until_utc=None,
                    backoff_until_utc=None,
                    heartbeat_utc=now,
                    worker_owner_id=self.config.worker_owner_id,
                    now_utc=now,
                )
            else:
                # Restart recovery: preserve next_run_at_utc, consecutive_failures, circuit_state, backoff!
                self.backend.upsert_job_state(
                    sid,
                    spec.hazard_module,
                    scheduler_enabled=True,
                    interval_minutes=interval,
                    next_run_at_utc=existing.get("next_run_at_utc") or now,
                    last_run_started_utc=existing.get("last_run_started_utc"),
                    last_run_finished_utc=existing.get("last_run_finished_utc"),
                    last_run_id=existing.get("last_run_id"),
                    last_outcome=existing.get("last_outcome"),
                    consecutive_failures=int(existing.get("consecutive_failures") or 0),
                    circuit_state=str(existing.get("circuit_state") or "CLOSED"),
                    circuit_opened_at_utc=existing.get("circuit_opened_at_utc"),
                    circuit_cooldown_until_utc=existing.get("circuit_cooldown_until_utc"),
                    backoff_until_utc=existing.get("backoff_until_utc"),
                    heartbeat_utc=now,
                    worker_owner_id=self.config.worker_owner_id,
                    now_utc=now,
                )
        return self._worker_lease

    def request_shutdown(self) -> None:
        self._shutdown_requested = True

    def shutdown(self) -> None:
        """Graceful shutdown: mark jobs inactive and release worker lease with owner validation."""
        self._shutdown_requested = True
        now = self._clock()
        if self._active:
            for sid, spec in self._allowed_specs.items():
                existing = self.backend.get_job_state(sid)
                if existing is not None:
                    self.backend.upsert_job_state(
                        sid,
                        spec.hazard_module,
                        scheduler_enabled=False,
                        interval_minutes=int(existing.get("interval_minutes") or spec.recommended_interval_minutes),
                        next_run_at_utc=existing.get("next_run_at_utc"),
                        last_run_started_utc=existing.get("last_run_started_utc"),
                        last_run_finished_utc=existing.get("last_run_finished_utc"),
                        last_run_id=existing.get("last_run_id"),
                        last_outcome=existing.get("last_outcome"),
                        consecutive_failures=int(existing.get("consecutive_failures") or 0),
                        circuit_state=str(existing.get("circuit_state") or "CLOSED"),
                        circuit_opened_at_utc=existing.get("circuit_opened_at_utc"),
                        circuit_cooldown_until_utc=existing.get("circuit_cooldown_until_utc"),
                        backoff_until_utc=existing.get("backoff_until_utc"),
                        heartbeat_utc=now,
                        worker_owner_id=None,
                        now_utc=now,
                    )
        if self._worker_lease is not None:
            self.backend.release_lease(self._worker_lease, now_utc=now)
            self._worker_lease = None
        self._active = False

    def tick(self) -> SchedulerTickReport:
        """Run one deterministic scheduler cycle across all allowlisted sources."""
        if not self._active or self._worker_lease is None:
            raise RuntimeError("Scheduler is not active; call activate() first.")

        now = self._clock()
        skipped: dict[str, str] = {}
        executed: list[JobExecutionResult] = []

        # Renew global worker lease (validates ownership!)
        self._worker_lease = self.backend.renew_lease(
            self._worker_lease,
            ttl_seconds=self.config.lease_ttl_seconds,
            now_utc=now,
        )

        # Max controlled pilot duration guard
        if (
            self._started_at_utc is not None
            and (now - self._started_at_utc).total_seconds() >= self.config.max_run_duration_seconds
        ):
            self._shutdown_requested = True

        disk_ok, free_gib = self._disk_check(self.config.disk_path, self.config.disk_min_free_gib)
        total_bytes = self.backend.get_total_transfer_bytes()
        budget_ok = total_bytes < self.config.max_total_transfer_bytes

        if self._shutdown_requested:
            return SchedulerTickReport(
                tick_at_utc=now.isoformat(),
                worker_owner_id=self.config.worker_owner_id,
                disk_gate_ok=disk_ok,
                disk_free_gib=free_gib,
                transfer_budget_ok=budget_ok,
                total_transfer_bytes=total_bytes,
                executed_jobs=(),
                skipped_reasons={"_scheduler": "SHUTDOWN_REQUESTED"},
                shutdown_requested=True,
            )

        if not disk_ok:
            return SchedulerTickReport(
                tick_at_utc=now.isoformat(),
                worker_owner_id=self.config.worker_owner_id,
                disk_gate_ok=False,
                disk_free_gib=free_gib,
                transfer_budget_ok=budget_ok,
                total_transfer_bytes=total_bytes,
                executed_jobs=(),
                skipped_reasons={"_scheduler": f"DISK_GATE_BLOCKED:{free_gib}GiB"},
                shutdown_requested=False,
            )

        if not budget_ok:
            return SchedulerTickReport(
                tick_at_utc=now.isoformat(),
                worker_owner_id=self.config.worker_owner_id,
                disk_gate_ok=disk_ok,
                disk_free_gib=free_gib,
                transfer_budget_ok=False,
                total_transfer_bytes=total_bytes,
                executed_jobs=(),
                skipped_reasons={"_scheduler": f"TRANSFER_BUDGET_EXCEEDED:{total_bytes}B"},
                shutdown_requested=False,
            )

        for sid, spec in self._allowed_specs.items():
            if self._shutdown_requested:
                skipped[sid] = "SHUTDOWN_REQUESTED"
                break

            state = self.backend.get_job_state(sid)
            assert state is not None
            interval_min = int(state["interval_minutes"])
            circuit_state = str(state["circuit_state"])
            failures = int(state["consecutive_failures"])
            next_run: datetime | None = state.get("next_run_at_utc")
            backoff_until: datetime | None = state.get("backoff_until_utc")
            cooldown_until: datetime | None = state.get("circuit_cooldown_until_utc")

            # Circuit breaker check
            if circuit_state == "OPEN":
                if cooldown_until is not None and now < cooldown_until:
                    skipped[sid] = "CIRCUIT_OPEN_COOLDOWN"
                    continue
                circuit_state = "HALF_OPEN"

            # Backoff check
            if backoff_until is not None and now < backoff_until:
                skipped[sid] = "BACKOFF_ACTIVE"
                continue

            # Schedule due check
            if next_run is not None and now < next_run and circuit_state != "HALF_OPEN":
                skipped[sid] = "NOT_DUE_YET"
                continue

            # Per-source concurrency lock (prevents overlapping jobs for same source!)
            source_lease_key = f"live:source:{sid}"
            try:
                src_lease = self.backend.acquire_lease(
                    source_lease_key,
                    owner_id=self.config.worker_owner_id,
                    ttl_seconds=self.config.lease_ttl_seconds,
                    now_utc=now,
                )
            except LeaseConflictError:
                skipped[sid] = "SOURCE_LEASE_BUSY"
                continue

            run_started = self._clock()
            try:
                result = self.job_runner(spec, run_started)
            except Exception as exc:
                result = JobExecutionResult(
                    run_id=f"err-{sid}-{uuid4().hex[:8]}",
                    source_id=sid,
                    success=False,
                    outcome_status="FAILED",
                    transfer_bytes=0,
                    error_detail=str(exc),
                )
            finally:
                self.backend.release_lease(src_lease, now_utc=self._clock())

            run_finished = self._clock()
            executed.append(result)

            if result.success:
                next_due = run_finished + timedelta(minutes=max(interval_min, 1))
                self.backend.upsert_job_state(
                    sid,
                    spec.hazard_module,
                    scheduler_enabled=True,
                    interval_minutes=interval_min,
                    next_run_at_utc=next_due,
                    last_run_started_utc=run_started,
                    last_run_finished_utc=run_finished,
                    last_run_id=result.run_id,
                    last_outcome=result.outcome_status,
                    consecutive_failures=0,
                    circuit_state="CLOSED",
                    circuit_opened_at_utc=None,
                    circuit_cooldown_until_utc=None,
                    backoff_until_utc=None,
                    heartbeat_utc=run_finished,
                    worker_owner_id=self.config.worker_owner_id,
                    now_utc=run_finished,
                )
            else:
                new_failures = failures + 1
                if new_failures >= self.config.max_consecutive_failures:
                    new_circuit = "OPEN"
                    c_open = run_finished
                    c_cool = run_finished + timedelta(minutes=self.config.circuit_cooldown_minutes)
                    backoff_dt = c_cool
                else:
                    new_circuit = "CLOSED"
                    c_open = None
                    c_cool = None
                    backoff_sec = min(
                        self.config.backoff_base_seconds * (2 ** (new_failures - 1)),
                        self.config.backoff_max_seconds,
                    )
                    backoff_dt = run_finished + timedelta(seconds=backoff_sec)

                self.backend.upsert_job_state(
                    sid,
                    spec.hazard_module,
                    scheduler_enabled=True,
                    interval_minutes=interval_min,
                    next_run_at_utc=backoff_dt,
                    last_run_started_utc=run_started,
                    last_run_finished_utc=run_finished,
                    last_run_id=result.run_id,
                    last_outcome=result.outcome_status,
                    consecutive_failures=new_failures,
                    circuit_state=new_circuit,
                    circuit_opened_at_utc=c_open,
                    circuit_cooldown_until_utc=c_cool,
                    backoff_until_utc=backoff_dt,
                    heartbeat_utc=run_finished,
                    worker_owner_id=self.config.worker_owner_id,
                    now_utc=run_finished,
                )

            # Re-check transfer budget after each source execution
            total_bytes = self.backend.get_total_transfer_bytes()
            if total_bytes >= self.config.max_total_transfer_bytes:
                budget_ok = False
                break

        return SchedulerTickReport(
            tick_at_utc=now.isoformat(),
            worker_owner_id=self.config.worker_owner_id,
            disk_gate_ok=disk_ok,
            disk_free_gib=free_gib,
            transfer_budget_ok=budget_ok,
            total_transfer_bytes=total_bytes,
            executed_jobs=tuple(executed),
            skipped_reasons=skipped,
            shutdown_requested=self._shutdown_requested,
        )
