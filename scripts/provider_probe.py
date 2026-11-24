"""Run one bounded local provider probe and persist safe operational evidence."""

import argparse
import asyncio
import json
import sys

from sqlalchemy.exc import SQLAlchemyError

from afet360_api.config import get_settings
from afet360_api.logging_setup import configure_logging
from afet360_api.operational.probe_contracts import ProbeName
from afet360_api.operational.provider_http import ProviderHttpClient
from afet360_api.operational.readiness import record_probe
from afet360_api.operational.runtime import create_worker_engine


async def run(source: ProbeName, record: bool) -> None:
    settings = get_settings()
    configure_logging(settings.log_level)
    async with ProviderHttpClient(max_attempts=1, total_seconds=12) as client:
        evidence = await client.probe(source, settings)
    stored = False
    if record and evidence.attempts:
        engine = create_worker_engine(settings)
        try:
            stored = record_probe(engine, evidence)
        finally:
            engine.dispose()
    print(json.dumps(evidence.model_dump(mode="json") | {"persisted": stored}))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=ProbeName, choices=list(ProbeName))
    parser.add_argument(
        "--record",
        action="store_true",
        help="Write only safe evidence to the operational registry.",
    )
    args = parser.parse_args()
    try:
        asyncio.run(run(args.source, args.record))
    except (OSError, ValueError, RuntimeError, SQLAlchemyError):
        sys.exit(
            "Provider probe setup or evidence storage failed. Check local configuration."
        )


if __name__ == "__main__":
    main()
