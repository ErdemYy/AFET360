"""CLI runner for MODEL-03D real flood data acquisition, label contract audit, and separated GloFAS pilot.

Usage:
    uv run python scripts/model03d_flood_acquisition.py --mode precheck
    uv run python scripts/model03d_flood_acquisition.py --mode run
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

from afet360_training.contracts import ExecutionMode  # noqa: E402
from afet360_training.flood_data_acquisition import run_model03d_flood_pipeline  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="AFET360 MODEL-03D Flood Acquisition & Readiness Pipeline")
    parser.add_argument("--mode", choices=("precheck", "run"), default="precheck")
    parser.add_argument(
        "--work-dir",
        type=Path,
        default=REPO_ROOT / ".local" / "research" / "model02",
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max-threads", type=int, default=2)
    args = parser.parse_args()

    exec_mode = ExecutionMode.TRAINING_APPROVED if args.mode == "run" else ExecutionMode.PRECHECK_ONLY
    result = run_model03d_flood_pipeline(
        work_dir=args.work_dir,
        execution_mode=exec_mode,
        random_seed=args.seed,
        max_cpu_threads=args.max_threads,
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
