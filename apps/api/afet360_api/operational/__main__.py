import argparse
import os
from pathlib import Path
import sys
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from afet360_api.config import get_settings
from afet360_api.logging_setup import configure_logging

from .contracts import IdempotencyConflict, JobRequest, SyntheticPayload
from .queue import JobQueue
from .runtime import create_worker_engine, run_process


def main() -> None:
    parser = argparse.ArgumentParser(description="AFET360 local operational runtime")
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("worker", "scheduler"):
        process = actions.add_parser(action)
        process.add_argument("--stop-file", type=Path)
        process.add_argument("--log-file", type=Path)
    enqueue = actions.add_parser("enqueue")
    enqueue.add_argument("--key", required=True)
    enqueue.add_argument("--scenario", default="success")
    enqueue.add_argument("--delay-ms", type=int, default=0)
    enqueue.add_argument("--max-attempts", type=int, default=3)
    enqueue.add_argument("--timeout", type=int, default=10)
    schedule = actions.add_parser("schedule")
    schedule.add_argument("--interval", type=int, required=True, choices=range(5, 86401), metavar="[5, 86400]")
    actions.add_parser("cancel").add_argument("job_id", type=UUID)
    actions.add_parser("disable-schedule").add_argument("schedule_id", type=UUID)
    args = parser.parse_args()
    try:
        settings = get_settings()
        enabled = settings.env in {"development", "test"} and os.environ.get("AFET360_SYNTHETIC_JOBS") == "1"
        configure_logging(settings.log_level, getattr(args, "log_file", None))
        if not enabled and args.action in {"enqueue", "schedule"}:
            sys.exit("Enable synthetic jobs explicitly in a development or test environment.")
        engine = create_worker_engine(settings)
        queue = JobQueue(engine)
        try:
            if args.action == "worker":
                run_process(queue, "WORKER", settings.env, enabled, args.stop_file)
            elif args.action == "scheduler":
                run_process(queue, "SCHEDULER", settings.env, enabled, args.stop_file)
            elif args.action == "enqueue":
                print(queue.enqueue(JobRequest(
                    key=args.key, payload=SyntheticPayload(scenario=args.scenario, delay_ms=args.delay_ms),
                    max_attempts=args.max_attempts, timeout_seconds=args.timeout,
                )))
            elif args.action == "schedule":
                print(queue.create_schedule(SyntheticPayload(), args.interval))
            elif args.action == "cancel":
                state = queue.cancel(args.job_id)
                if state is None:
                    sys.exit("Job not found.")
                print(state)
            elif not queue.disable_schedule(args.schedule_id):
                sys.exit("Schedule not found.")
        finally:
            engine.dispose()
    except IdempotencyConflict as exc:
        sys.exit(str(exc))
    except (OSError, ValidationError, SQLAlchemyError, ValueError):
        sys.exit("Operational command failed. Verify local configuration, migration, and input.")


if __name__ == "__main__":
    main()
