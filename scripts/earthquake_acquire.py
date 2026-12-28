"""CLI runner for budgeted, resumable EQ-2 historical earthquake acquisition."""

from __future__ import annotations

import argparse
import asyncio
from datetime import UTC, datetime
import json
from pathlib import Path
from typing import Literal, cast

from afet360_api.earthquake.client import EarthquakeHttpClient
from afet360_api.earthquake.historical import (
    DEFAULT_CUTOFF_AT,
    DEFAULT_DISK_BUDGET_BYTES,
    DEFAULT_NETWORK_BUDGET_BYTES,
    HistoricalCheckpointStore,
    plan_yearly_batches,
    run_historical_acquisition,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="AFET360 EQ-2 resumable historical earthquake catalogue runner"
    )
    parser.add_argument(
        "--provider",
        choices=("usgs", "emsc", "isc"),
        required=True,
    )
    parser.add_argument("--aoi", default="eq-aoi-aegean-v1")
    parser.add_argument("--start-year", type=int, default=2000)
    parser.add_argument("--end-year", type=int, default=2026)
    parser.add_argument("--min-mag", type=float, default=3.5)
    parser.add_argument("--chunk-years", type=int, default=1)
    parser.add_argument(
        "--product-mode",
        choices=("default", "isc_text", "isc_quakeml"),
        default="default",
    )
    parser.add_argument(
        "--cutoff",
        default=DEFAULT_CUTOFF_AT.isoformat(),
        help="Fixed UTC ISO-8601 acquisition cutoff timestamp",
    )
    parser.add_argument("--snapshot", default="eq2-aegean-v1")
    parser.add_argument(
        "--output-dir",
        default=".local/research/earthquake",
    )
    parser.add_argument("--max-bytes", type=int, default=DEFAULT_NETWORK_BUDGET_BYTES)
    parser.add_argument("--max-disk-bytes", type=int, default=DEFAULT_DISK_BUDGET_BYTES)
    parser.add_argument("--max-requests", type=int, default=100)
    parser.add_argument("--wall-clock-seconds", type=float, default=300.0)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--status", action="store_true")
    return parser.parse_args()


async def _run(args: argparse.Namespace) -> int:
    store = HistoricalCheckpointStore(Path(args.output_dir), args.snapshot)
    if args.status:
        state = store.load()
        print(
            json.dumps(
                {
                    "snapshot": args.snapshot,
                    "cutoff_at": state.get("cutoff_at"),
                    "completed_batches": len(state.get("completed_batches", {})),
                    "failed_batches": len(state.get("failed_batches", {})),
                    "total_transfer_bytes": state.get("total_transfer_bytes", 0),
                    "disk_usage_bytes": store.disk_usage_bytes(),
                    "automatic_collection_enabled": False,
                },
                indent=2,
            )
        )
        return 0

    cutoff_dt = datetime.fromisoformat(args.cutoff.replace("Z", "+00:00")).astimezone(
        UTC
    )
    batches = plan_yearly_batches(
        provider=cast(Literal["usgs", "emsc", "isc"], args.provider),
        aoi_code=args.aoi,
        start_year=args.start_year,
        end_year=args.end_year,
        min_magnitude=args.min_mag,
        cutoff_at=cutoff_dt,
        product_mode=cast(
            Literal["default", "isc_text", "isc_quakeml"], args.product_mode
        ),
        chunk_years=args.chunk_years,
    )
    async with EarthquakeHttpClient(max_attempts=2, min_interval_s=0.5) as client:
        result = await run_historical_acquisition(
            client,
            store,
            batches,
            cutoff_at=cutoff_dt,
            max_network_bytes=args.max_bytes,
            max_disk_bytes=args.max_disk_bytes,
            max_requests=args.max_requests,
            wall_clock_seconds=args.wall_clock_seconds,
            dry_run=args.dry_run,
        )
    print(json.dumps(result, indent=2))
    return 0


def main() -> int:
    return asyncio.run(_run(parse_args()))


if __name__ == "__main__":
    raise SystemExit(main())
