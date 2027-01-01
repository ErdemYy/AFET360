"""CLI for independent, crash-resilient Copernicus EWDS GloFAS v5 acquisition.

Usage (PowerShell):
    uv run --with httpx --with xarray --with h5netcdf python scripts/flood_glofas_ewds_acquisition.py auth-check
    uv run --with httpx --with xarray --with h5netcdf python scripts/flood_glofas_ewds_acquisition.py status
    uv run --with httpx --with xarray --with h5netcdf python scripts/flood_glofas_ewds_acquisition.py smoke --max-wait-seconds 180
    uv run --with httpx --with xarray --with h5netcdf python scripts/flood_glofas_ewds_acquisition.py run-loop --max-packets 46 --max-wait-seconds 600
    uv run --with httpx --with xarray --with h5netcdf python scripts/flood_glofas_ewds_acquisition.py stop
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

from afet360_training.ewds_glofas_acquisition import (  # noqa: E402
    DEFAULT_EWDS_WORK_DIR,
    EwdsGlofasAcquisitionRunner,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="AFET360 EWDS GloFAS v5 Acquisition CLI")
    parser.add_argument("command", choices=("auth-check", "status", "smoke", "run-loop", "resume", "stop"))
    parser.add_argument("--work-dir", type=Path, default=DEFAULT_EWDS_WORK_DIR)
    parser.add_argument("--max-wait-seconds", type=int, default=180)
    parser.add_argument("--max-packets", type=int, default=1)
    parser.add_argument(
        "--glofas-v4-npz",
        type=Path,
        default=Path(".local/research/model02/flood_model03d/glofas_v4_pilot_smoke/glofas_v4_pilot_smoke.npz"),
    )
    args = parser.parse_args()

    runner = EwdsGlofasAcquisitionRunner(work_dir=args.work_dir)
    if args.command == "auth-check":
        print(json.dumps(runner.auth_check(), indent=2, ensure_ascii=False))
        return 0
    if args.command == "status":
        print(json.dumps(runner.status_summary(), indent=2, ensure_ascii=False))
        return 0
    if args.command == "stop":
        fp = runner.request_stop()
        print(json.dumps({"stop_flag_created": str(fp)}, indent=2))
        return 0
    if args.command == "smoke":
        res = runner.run_packet(
            "smoke_2024_07",
            max_wait_seconds=args.max_wait_seconds,
            glofas_v4_npz_path=args.glofas_v4_npz if args.glofas_v4_npz.is_file() else None,
        )
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0

    # run-loop / resume: require smoke_2024_07 VERIFIED_COMPLETE first!
    ckpt = runner.load_checkpoint()
    smoke = ckpt["packets"]["smoke_2024_07"]
    if smoke["status"] != "VERIFIED_COMPLETE":
        raise RuntimeError("Cannot start national run-loop before smoke_2024_07 is VERIFIED_COMPLETE.")
    if runner.stop_flag_path.is_file():
        runner.stop_flag_path.unlink(missing_ok=True)

    processed = []
    # Prioritize any already-active packet first (resume without duplicate submit)
    ordered = [
        pid
        for pid, p in ckpt["packets"].items()
        if p["kind"] == "national_yearly" and p["status"] != "VERIFIED_COMPLETE"
    ]
    ordered.sort(key=lambda pid: (0 if ckpt["packets"][pid].get("request_id") else 1, pid))

    for pid in ordered[: max(1, args.max_packets)]:
        if runner.stop_flag_path.is_file():
            break
        res = runner.run_packet(pid, max_wait_seconds=args.max_wait_seconds)
        processed.append({"packet_id": pid, "status": res["status"], "request_id": res.get("request_id")})
        if res["status"] != "VERIFIED_COMPLETE":
            break

    print(json.dumps({"processed": processed, "summary": runner.status_summary()}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
