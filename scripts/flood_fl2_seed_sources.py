"""Idempotent CLI for FL-2 Historical Flood Event Catalog source seeding and local verified ingestion.

Never initiates external bulk downloads. Seeds the canonical candidate source registry into
`flood.flood_data_sources` and optionally ingests a local verified JSON/CSV/GeoJSON file.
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


def main() -> None:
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
        help="Optional local verified CSV/JSON/GeoJSON event file to ingest.",
    )
    parser.add_argument(
        "--source-id",
        default=None,
        help="Registered FL-2 source_id for --input-file.",
    )
    args = parser.parse_args()
    if not args.database_url:
        raise SystemExit("Database URL required via --database-url or DATABASE_URL.")

    engine = create_engine(_sync_url(args.database_url), future=True)
    svc = FloodEventIngestionService()
    try:
        if args.input_file is None:
            with engine.begin() as conn:
                seeded = svc.seed_data_sources(conn)
            print(
                json.dumps(
                    {"sources_seeded": seeded, "real_events_ingested": 0}, indent=2
                )
            )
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
        res = svc.ingest_records(engine, records)
        print(json.dumps(asdict(res), indent=2, ensure_ascii=False))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
