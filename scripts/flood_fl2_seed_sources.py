"""Safe, dry-run-by-default CLI for FL-2 Historical Flood Event Catalog seeding & local ingestion.

Security & scientific guardrails:
- Default mode is `--dry-run` (zero DB writes).
- `--dry-run` and `--commit` are mutually exclusive.
- Production ingestion requires BOTH `--commit` AND `--allow-production-ingest`.
- Sources with `RESTRICTED`, `UNAVAILABLE`, `AUTH_REQUIRED`, `LICENSE_REVIEW_REQUIRED`, or `NOT_ACQUIRED`
  fail closed.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict
from pathlib import Path

from sqlalchemy import create_engine

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.flood.event_ingestion import (  # noqa: E402
    CsvFloodEventAdapter,
    FloodEventIngestionService,
    FloodEventSourceAdapter,
    GeoJsonFloodEventAdapter,
    JsonFloodEventAdapter,
)


def _sync_url(url: str) -> str:
    if url.startswith("postgresql+psycopg://"):
        return url
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database-url",
        default=os.environ.get("AFET360_ADMIN_DATABASE_URL")
        or os.environ.get("DATABASE_URL"),
    )
    parser.add_argument(
        "--input-file",
        type=Path,
        default=None,
        help="Optional local verified CSV/JSON/GeoJSON event file to evaluate or ingest.",
    )
    parser.add_argument(
        "--source-id",
        default=None,
        help="Registered FL-2 source_id for --input-file.",
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--dry-run",
        action="store_true",
        default=False,
        help="Validate and report without writing to PostgreSQL (default behavior).",
    )
    mode_group.add_argument(
        "--commit",
        action="store_true",
        default=False,
        help="Explicitly authorize writing to PostgreSQL.",
    )
    parser.add_argument(
        "--allow-production-ingest",
        action="store_true",
        default=False,
        help="Explicitly authorize promoting license-verified non-synthetic records to production.",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    do_commit = bool(args.commit)
    svc = FloodEventIngestionService()

    if args.input_file is None:
        if not do_commit:
            print(
                json.dumps(
                    {
                        "mode": "DRY_RUN",
                        "action": "seed_sources_preview",
                        "message": "Pass --commit with --database-url to upsert flood.flood_data_sources.",
                    },
                    indent=2,
                )
            )
            return
        if not args.database_url:
            raise SystemExit("Database URL required with --commit.")
        engine = create_engine(_sync_url(args.database_url), future=True)
        try:
            with engine.begin() as conn:
                seeded = svc.seed_data_sources(conn)
            print(
                json.dumps(
                    {
                        "mode": "COMMITTED",
                        "sources_seeded": seeded,
                        "real_events_ingested": 0,
                    },
                    indent=2,
                )
            )
        finally:
            engine.dispose()
        return

    if not args.source_id:
        raise SystemExit("--source-id is required when --input-file is provided.")
    suffix = args.input_file.suffix.lower()
    adapter: FloodEventSourceAdapter
    if suffix == ".csv":
        adapter = CsvFloodEventAdapter(args.source_id)
    elif suffix == ".geojson":
        adapter = GeoJsonFloodEventAdapter(args.source_id)
    elif suffix == ".json":
        adapter = JsonFloodEventAdapter(args.source_id)
    else:
        raise SystemExit(f"Unsupported input format: {suffix}")

    records = adapter.load_records(args.input_file)
    if not do_commit:
        report = svc.dry_run(
            records, allow_production_ingest=bool(args.allow_production_ingest)
        )
        print(
            json.dumps(
                {"mode": "DRY_RUN", **asdict(report)}, indent=2, ensure_ascii=False
            )
        )
        return

    if not args.database_url:
        raise SystemExit("Database URL required with --commit.")
    engine = create_engine(_sync_url(args.database_url), future=True)
    try:
        res = svc.ingest_records(
            engine,
            records,
            allow_production_ingest=bool(args.allow_production_ingest),
            commit=True,
        )
        print(json.dumps(asdict(res), indent=2, ensure_ascii=False))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
