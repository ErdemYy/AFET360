import argparse
from datetime import date as Date
import os
from pathlib import Path
import sys
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from afet360_api.config import get_settings
from afet360_api.logging_setup import configure_logging

from .contracts import FirmsPayload, IdempotencyConflict, JobRequest, JobType, SyntheticPayload, WeatherPayload
from .firms_catalog import SCHEDULE_SECONDS as FIRMS_SCHEDULE_SECONDS, VIIRS_SOURCES
from .queue import JobQueue
from .runtime import create_worker_engine, run_process
from .weather_catalog import LOCATIONS, SCHEDULE_SECONDS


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
    weather = actions.add_parser("enqueue-weather")
    weather.add_argument("--location", choices=LOCATIONS, required=True)
    weather.add_argument("--key", required=True)
    weather.add_argument("--retain-raw", action="store_true")
    weather_schedule = actions.add_parser("schedule-weather")
    weather_schedule.add_argument("--location", choices=LOCATIONS, required=True)
    firms = actions.add_parser("enqueue-firms")
    firms.add_argument("--source", choices=tuple(VIIRS_SOURCES), required=True)
    firms.add_argument("--day-range", type=int, default=1, choices=range(1, 6))
    firms.add_argument("--date", type=Date.fromisoformat, default=None)
    firms.add_argument("--key", required=True)
    firms.add_argument("--retain-raw", action="store_true")
    firms_schedule = actions.add_parser("schedule-firms")
    firms_schedule.add_argument("--source", choices=tuple(VIIRS_SOURCES), required=True)
    firms_schedule.add_argument("--day-range", type=int, default=1, choices=range(1, 6))
    actions.add_parser("cancel").add_argument("job_id", type=UUID)
    actions.add_parser("disable-schedule").add_argument("schedule_id", type=UUID)
    args = parser.parse_args()
    try:
        settings = get_settings()
        enabled = settings.env in {"development", "test"} and os.environ.get("AFET360_SYNTHETIC_JOBS") == "1"
        configure_logging(settings.log_level, getattr(args, "log_file", None))
        if not enabled and args.action in {"enqueue", "schedule"}:
            sys.exit("Enable synthetic jobs explicitly in a development or test environment.")
        if args.action in {"enqueue-weather", "schedule-weather"} and not (
            settings.env == "development" and settings.open_meteo_pilot_enabled
            and (args.action == "enqueue-weather" or settings.open_meteo_schedule_enabled)
        ):
            sys.exit("Enable the local Open-Meteo pilot explicitly before queuing work.")
        if args.action in {"enqueue-firms", "schedule-firms"} and not (
            settings.env == "development" and settings.nasa_firms_pilot_enabled
            and settings.firms_map_key_configured()
            and (args.action == "enqueue-firms" or settings.nasa_firms_schedule_enabled)
        ):
            sys.exit("Configure MAP_KEY and enable the local NASA FIRMS pilot explicitly before queuing work.")
        engine = create_worker_engine(settings)
        queue = JobQueue(engine)
        try:
            if args.action == "worker":
                run_process(queue, "WORKER", settings.env, enabled, args.stop_file, settings)
            elif args.action == "scheduler":
                run_process(queue, "SCHEDULER", settings.env, enabled, args.stop_file, settings)
            elif args.action == "enqueue":
                print(queue.enqueue(JobRequest(
                    key=args.key, payload=SyntheticPayload(scenario=args.scenario, delay_ms=args.delay_ms),
                    max_attempts=args.max_attempts, timeout_seconds=args.timeout,
                )))
            elif args.action == "schedule":
                print(queue.create_schedule(SyntheticPayload(), args.interval))
            elif args.action == "enqueue-weather":
                print(queue.enqueue(JobRequest(
                    kind=JobType.OPEN_METEO_FORECAST, key=args.key,
                    payload=WeatherPayload(location_id=args.location, retain_raw=args.retain_raw),
                    timeout_seconds=20, max_attempts=1,
                )))
            elif args.action == "schedule-weather":
                print(queue.create_schedule(WeatherPayload(location_id=args.location), SCHEDULE_SECONDS))
            elif args.action == "enqueue-firms":
                print(queue.enqueue(JobRequest(
                    kind=JobType.NASA_FIRMS_INGESTION, key=args.key,
                    payload=FirmsPayload(
                        source_id=args.source, day_range=args.day_range,
                        date=args.date, retain_raw=args.retain_raw,
                    ),
                    timeout_seconds=30, max_attempts=1,
                )))
            elif args.action == "schedule-firms":
                print(queue.create_schedule(
                    FirmsPayload(source_id=args.source, day_range=args.day_range, retain_raw=False),
                    FIRMS_SCHEDULE_SECONDS,
                ))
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
