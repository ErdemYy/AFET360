"""Exercise real operational processes and benchmark a disposable local database."""

import argparse
from collections.abc import Callable, Iterator
from contextlib import contextmanager
import json
import os
from pathlib import Path
import signal
import statistics
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from typing import TypeVar
from uuid import UUID, uuid4

from psycopg import sql
from sqlalchemy import Engine, text

from afet360_api.config import Settings
from afet360_api.operational.contracts import JobRequest, SyntheticPayload
from afet360_api.operational.queue import JobQueue
from afet360_api.operational.runtime import ROOT, create_worker_engine
from scripts.operations_test_db import isolated_database


T = TypeVar("T")
START = (
    "import os; print(os.getpid(), flush=True); "
    "from afet360_api.operational.__main__ import main; main()"
)


def until(predicate: Callable[[], T], label: str, seconds: float = 20) -> T:
    deadline = monotonic() + seconds
    while monotonic() < deadline:
        value = predicate()
        if value:
            return value
        sleep(0.08)
    raise RuntimeError(f"Timed out waiting for {label}")


class Process:
    def __init__(self, kind: str, directory: Path, settings: Settings) -> None:
        label = f"{kind}-{uuid4().hex}"
        self.marker = directory / f"{label}.stop"
        self.child: subprocess.Popen[str] | None = None
        self.pid: int | None = None
        env = os.environ.copy()
        env.update(AFET360_ENV="test", AFET360_SYNTHETIC_JOBS="1",
                   AFET360_DATABASE_URL=settings.database_url.get_secret_value())
        # The Windows venv launcher may spawn a different Python PID.
        path = directory / f"{label}.pid"
        with path.open("w", encoding="utf-8") as stdout, (
            directory / f"{label}.events"
        ).open("w", encoding="utf-8") as stderr:
            self.child = subprocess.Popen(
                [sys.executable, "-B", "-c", START, kind, "--stop-file", str(self.marker)],
                env=env, stdout=stdout, stderr=stderr, cwd=ROOT, text=True,
            )

        def child_pid() -> int | None:
            if self.child is not None and self.child.poll() is not None:
                raise RuntimeError("Operational child exited before startup")
            value = path.read_text(encoding="utf-8").strip()
            return int(value) if value.isdigit() else None

        try:
            self.pid = until(child_pid, "real child PID", 5)
        except BaseException:
            self.close()
            raise
        self.events = directory / f"{label}.events"

    def close(self) -> None:
        if self.child is None or self.child.poll() is not None:
            return
        self.marker.touch()
        try:
            self.child.wait(timeout=12)
        except subprocess.TimeoutExpired:
            self.crash()
            raise RuntimeError("Operational child did not stop within the smoke deadline") from None

    def crash(self) -> None:
        if self.child is not None and self.child.poll() is None:
            if self.pid is not None:
                if sys.platform == "win32":
                    os.kill(self.pid, signal.SIGTERM)
                else:
                    os.kill(self.pid, signal.SIGKILL)
            else:
                self.child.kill()
            self.child.wait(timeout=5)

    def resources(self) -> tuple[float, int]:
        if sys.platform != "win32" or self.pid is None:
            raise RuntimeError("This benchmark resource sampler requires Windows")
        sample = subprocess.check_output([
            "powershell.exe", "-NoProfile", "-Command",
            f"Get-Process -Id {self.pid} | Select-Object CPU,PeakWorkingSet64 | ConvertTo-Json -Compress",
        ], text=True, timeout=8)
        data = json.loads(sample)
        return float(data["CPU"]), int(data["PeakWorkingSet64"])


@contextmanager
def child(kind: str, directory: Path, settings: Settings) -> Iterator[Process]:
    process = Process(kind, directory, settings)
    try:
        yield process
    finally:
        process.close()


def job(engine: Engine, job_id: UUID, expected: str) -> bool:
    with engine.connect() as connection:
        return connection.scalar(text("SELECT state FROM operational.jobs WHERE id=:id"),
                                 {"id": job_id}) == expected


def outcomes(engine: Engine, job_id: UUID) -> list[tuple[str, str | None]]:
    with engine.connect() as connection:
        return [(state, error) for state, error in connection.execute(text(
            "SELECT outcome,error_class FROM operational.job_attempts WHERE job_id=:id ORDER BY number"
        ), {"id": job_id})]


def online(engine: Engine, kind: str, *, stopped: bool = False) -> int:
    with engine.connect() as connection:
        return int(connection.scalar(text("""
            SELECT count(*) FROM operational.workers WHERE kind=:kind AND
                ((:stopped AND stopped_at IS NOT NULL) OR
                 (NOT :stopped AND stopped_at IS NULL AND heartbeat_at >= clock_timestamp()-interval '3 seconds'))
        """), {"kind": kind, "stopped": stopped}) or 0)


def smoke(queue: JobQueue, owner: Engine, settings: Settings, directory: Path) -> dict[str, object]:
    def submit(scenario: str, delay: int = 0, *, max_attempts: int = 3, timeout: int = 10) -> UUID:
        return queue.enqueue(JobRequest(
            key=uuid4().hex, payload=SyntheticPayload(scenario=scenario, delay_ms=delay),
            max_attempts=max_attempts, timeout_seconds=timeout,
        ))

    engine = queue.engine
    with child("worker", directory, settings) as first:
        until(lambda: online(engine, "WORKER"), "worker heartbeat")
        with owner.begin() as connection:
            database_name = connection.scalar(text("SELECT current_database()"))
            assert isinstance(database_name, str) and database_name.startswith("afet360_test_")
            with connection.connection.driver_connection.cursor() as cursor:
                cursor.execute(sql.SQL("REVOKE CONNECT ON DATABASE {} FROM PUBLIC, afet360_ops_worker")
                               .format(sql.Identifier(database_name)))
        try:
            with owner.begin() as connection:
                connection.exec_driver_sql("""
                    SELECT pg_terminate_backend(pid) FROM pg_stat_activity
                    WHERE datname=current_database() AND usename='afet360_ops_worker'
                """)
            until(lambda: '"event": "database_unavailable"' in first.events.read_text(),
                  "bounded retry after connection loss")
        finally:
            with owner.begin() as connection:
                with connection.connection.driver_connection.cursor() as cursor:
                    cursor.execute(sql.SQL("GRANT CONNECT ON DATABASE {} TO afet360_ops_worker")
                                   .format(sql.Identifier(database_name)))
            engine.dispose()
        until(lambda: online(engine, "WORKER"), "worker heartbeat after connection recovery")
        success = submit("success", 1500)
        until(lambda: job(engine, success, "RUNNING"), "RUNNING")
        until(lambda: job(engine, success, "SUCCEEDED"), "success")
        transient = submit("transient")
        until(lambda: job(engine, transient, "SUCCEEDED"), "transient retry")
        assert outcomes(engine, transient) == [("RETRY_WAIT", "TRANSIENT"), ("SUCCEEDED", None)]
        permanent = submit("permanent")
        until(lambda: job(engine, permanent, "FAILED"), "permanent failure")
        assert outcomes(engine, permanent) == [("FAILED", "PERMANENT")]
        timeout = submit("timeout", max_attempts=1, timeout=1)
        until(lambda: job(engine, timeout, "FAILED"), "timeout")
        assert outcomes(engine, timeout) == [("FAILED", "TIMEOUT")]
        limited = submit("rate_limited")
        until(lambda: job(engine, limited, "SUCCEEDED"), "rate-limit retry")
        assert outcomes(engine, limited) == [("RETRY_WAIT", "RATE_LIMITED"), ("SUCCEEDED", None)]
        cancelled = submit("wait")
        until(lambda: job(engine, cancelled, "RUNNING"), "claim before cancellation")
        queue.cancel(cancelled)
        until(lambda: job(engine, cancelled, "CANCELLED"), "running cancellation")
        orphan = submit("success", 2200, max_attempts=2)
        until(lambda: job(engine, orphan, "RUNNING"), "claim before hard crash")
        first.crash()

    with child("worker", directory, settings) as recovered:
        until(lambda: job(engine, orphan, "SUCCEEDED"), "lease recovery after process crash")
        assert outcomes(engine, orphan) == [("LEASE_EXPIRED", "TRANSIENT"), ("SUCCEEDED", None)]
        with engine.connect() as connection:
            stale_worker = connection.scalar(text("""
                SELECT count(*) FROM operational.workers WHERE kind='WORKER' AND stopped_at IS NULL
                    AND heartbeat_at < clock_timestamp()-interval '6 seconds'
            """))
            assert stale_worker == 1
        with child("scheduler", directory, settings), child("scheduler", directory, settings):
            until(lambda: online(engine, "SCHEDULER") == 2, "both scheduler heartbeats")

            def job_count() -> int:
                with engine.connect() as connection:
                    return int(connection.scalar(text("SELECT count(*) FROM operational.jobs")) or 0)

            before = job_count()
            schedule = queue.create_schedule(SyntheticPayload(), interval_seconds=5)
            until(lambda: job_count() == before + 1, "first scheduled job")
            until(lambda: job_count() == before + 2, "second slot without duplicates")
            assert queue.disable_schedule(schedule)
            with engine.connect() as connection:
                next_run, last = connection.execute(text(
                    "SELECT next_run_at, last_scheduled_at FROM operational.job_schedules WHERE id=:id"
                ), {"id": schedule}).one()
                assert (next_run - last).total_seconds() == 5

        long_job = submit("wait", max_attempts=2, timeout=40)
        until(lambda: job(engine, long_job, "RUNNING"), "claim before controlled stop")
        recovered.close()
        assert online(engine, "WORKER", stopped=True) == 1
        assert online(engine, "SCHEDULER", stopped=True) == 2
        assert job(engine, long_job, "RETRY_WAIT")
        assert outcomes(engine, long_job) == [("INTERRUPTED", "TRANSIENT")]
        logs = [json.loads(line) for line in recovered.events.read_text().splitlines()]
        assert any(item["event"] == "job_retry_wait" and item["job_id"] == str(long_job) for item in logs)
        assert logs[-1]["event"] == "process_stopped"
        assert all("lease_token" not in item and "payload" not in item for item in logs)
    return {
        "isolated_database": True, "real_child_processes": 4, "observed_running": True,
        "success": True, "transient_retry": True, "permanent_failure": True, "timeout": True,
        "rate_limit_retry": True, "running_cancellation": True, "hard_crash_recovery": True,
        "heartbeat_and_stale_worker": True, "isolated_db_connection_loss_recovery": True, "scheduled_intervals": 2, "concurrent_schedulers": 2,
        "controlled_shutdown_interrupted_attempt": True, "structured_events_verified": True,
    }


def benchmark(queue: JobQueue, settings: Settings, directory: Path, count: int) -> dict[str, object]:
    requests = [JobRequest(key=uuid4().hex, payload=SyntheticPayload()) for _ in range(count)]
    started = monotonic()
    ids = [queue.enqueue(request) for request in requests]
    enqueue_seconds = monotonic() - started
    assert [queue.enqueue(request) for request in requests[:10]] == ids[:10]
    with queue.engine.connect() as connection:
        plan = connection.execute(text("""
            EXPLAIN (ANALYZE, FORMAT JSON)
            SELECT id FROM operational.jobs
            WHERE state IN ('PENDING','RETRY_WAIT') AND available_at <= statement_timestamp()
            ORDER BY priority DESC, available_at, id LIMIT 1 FOR UPDATE SKIP LOCKED
        """)).scalar_one()[0]

    began = monotonic()
    with child("worker", directory, settings) as worker:
        until(lambda: job(queue.engine, ids[-1], "SUCCEEDED"), "benchmark final FIFO job", 45)
        cpu_seconds, peak_bytes = worker.resources()
        elapsed = monotonic() - began
        with queue.engine.connect() as connection:
            rows = connection.execute(text("""
                SELECT extract(epoch FROM started_at-created_at), attempt_count, started_at, finished_at
                FROM operational.jobs WHERE state='SUCCEEDED' ORDER BY started_at
            """)).all()
        assert len(rows) == count and all(row[1] == 1 for row in rows)
    delays = sorted(float(row[0]) * 1000 for row in rows)
    active_seconds = (rows[-1][3] - rows[0][2]).total_seconds()
    claim_span = (rows[-1][2] - rows[0][2]).total_seconds()
    return {
        "isolated_database": True, "jobs": count, "workers": 1, "enqueue_per_second": round(count / enqueue_seconds, 2),
        "claim_per_second": round((count - 1) / claim_span, 2),
        "claim_and_complete_per_second": round(count / active_seconds, 2),
        "average_queue_delay_ms": round(statistics.mean(delays), 2),
        "p95_queue_delay_ms": round(delays[(95 * count + 99) // 100 - 1], 2),
        "duplicate_submissions": 10, "duplicate_executions": 0,
        "worker_cpu_seconds": round(cpu_seconds, 3),
        "worker_peak_working_set_mib": round(peak_bytes / (1024 * 1024), 2),
        "start_to_sample_seconds": round(elapsed, 3),
        "worker_cpu_percent_of_one_core": round(100 * cpu_seconds / elapsed, 2),
        "claim_query_execution_ms": plan["Execution Time"], "claim_plan_type": plan["Plan"]["Node Type"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", type=int, choices=range(100, 1001), metavar="[100, 1000]")
    args = parser.parse_args()
    with isolated_database() as (_, owner, app), TemporaryDirectory(dir=ROOT / ".local") as temp:
        settings = Settings(
            _env_file=None, env="test", database_url=app.url.render_as_string(hide_password=False),
        )
        worker = create_worker_engine(settings)
        try:
            queue = JobQueue(worker)
            result = (
                benchmark(queue, settings, Path(temp), args.benchmark)
                if args.benchmark else smoke(queue, owner, settings, Path(temp))
            )
        finally:
            worker.dispose()
    print(json.dumps(result))


if __name__ == "__main__":
    main()
