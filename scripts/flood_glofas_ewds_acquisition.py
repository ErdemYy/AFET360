"""CLI for independent, crash-resilient Copernicus EWDS GloFAS v5 acquisition.

Windows PowerShell 5.1 compatible commands:
    uv run --with httpx --with xarray --with h5netcdf --with h5py python scripts/flood_glofas_ewds_acquisition.py auth-check
    uv run --with httpx --with xarray --with h5netcdf --with h5py python scripts/flood_glofas_ewds_acquisition.py status
    uv run --with httpx --with xarray --with h5netcdf --with h5py python scripts/flood_glofas_ewds_acquisition.py smoke --max-wait-seconds 180
    uv run --with httpx --with xarray --with h5netcdf --with h5py python scripts/flood_glofas_ewds_acquisition.py run-loop --max-packets 46 --max-wait-seconds 3600
    uv run --with httpx --with xarray --with h5netcdf --with h5py python scripts/flood_glofas_ewds_acquisition.py resume --max-packets 46 --max-wait-seconds 3600
    uv run --with httpx --with xarray --with h5netcdf --with h5py python scripts/flood_glofas_ewds_acquisition.py stop
    uv run --with httpx --with xarray --with h5netcdf --with h5py python scripts/flood_glofas_ewds_acquisition.py verify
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
    EWDS_NATIONAL_CAP_BYTES,
    EwdsAssetDownloadError,
    EwdsGlofasAcquisitionRunner,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="AFET360 EWDS GloFAS v5 Acquisition CLI")
    parser.add_argument(
        "command",
        choices=(
            "auth-check",
            "status",
            "smoke",
            "run-loop",
            "resume",
            "stop",
            "verify",
            "upgrade-budget",
            "resubmit-packet",
        ),
    )
    parser.add_argument("--work-dir", type=Path, default=DEFAULT_EWDS_WORK_DIR)
    parser.add_argument("--packet-id", type=str, default="")
    parser.add_argument("--reason", type=str, default="USER_AUTHORIZED_PERSISTENT_403_RECOVERY")
    parser.add_argument("--max-wait-seconds", type=int, default=3600)
    parser.add_argument("--min-poll-seconds", type=float, default=30.0)
    parser.add_argument("--max-poll-seconds", type=float, default=300.0)
    parser.add_argument("--max-packets", type=int, default=46)
    parser.add_argument("--approved-by", type=str, default="USER_OPTION_A_MODEL_03D_ACQ02")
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
    if args.command == "verify":
        print(json.dumps(runner.verify_archive(), indent=2, ensure_ascii=False))
        return 0
    if args.command == "stop":
        fp = runner.request_stop()
        print(json.dumps({"stop_flag_created": str(fp)}, indent=2))
        return 0
    if args.command == "upgrade-budget":
        runner.upgrade_budget_cap(EWDS_NATIONAL_CAP_BYTES, approved_by=args.approved_by)
        print(json.dumps(runner.status_summary(), indent=2, ensure_ascii=False))
        return 0
    if args.command == "resubmit-packet":
        if not args.packet_id:
            raise ValueError("--packet-id is required for resubmit-packet.")
        audit = runner.authorize_packet_resubmit(
            args.packet_id,
            approved_by=args.approved_by,
            reason=args.reason,
        )
        print(json.dumps({"resubmit_audit": audit, "summary": runner.status_summary()}, indent=2, ensure_ascii=False))
        return 0
    if args.command == "smoke":
        res = runner.run_packet(
            "smoke_2024_07",
            max_wait_seconds=min(args.max_wait_seconds, 300),
            min_poll_seconds=5.0,
            max_poll_seconds=30.0,
            glofas_v4_npz_path=args.glofas_v4_npz if args.glofas_v4_npz.is_file() else None,
        )
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0

    # run-loop / resume: preflight disk/RAM + require smoke_2024_07 VERIFIED_COMPLETE
    preflight = runner.preflight_disk_and_memory_check(min_free_gib=3.0, max_rss_mib=2048.0)
    print(f"[EWDS PREFLIGHT] {json.dumps(preflight)}", flush=True)

    ckpt = runner.load_checkpoint()
    smoke = ckpt["packets"]["smoke_2024_07"]
    if smoke["status"] != "VERIFIED_COMPLETE":
        raise RuntimeError("Cannot start national run-loop before smoke_2024_07 is VERIFIED_COMPLETE.")
    if runner.stop_flag_path.is_file():
        runner.stop_flag_path.unlink(missing_ok=True)

    processed = []
    ordered = [
        pid
        for pid, p in ckpt["packets"].items()
        if p["kind"] == "national_yearly" and p["status"] != "VERIFIED_COMPLETE"
    ]
    # Resume any already-active packet first (prevents duplicate requests!)
    ordered.sort(key=lambda pid: (0 if ckpt["packets"][pid].get("request_id") else 1, pid))

    for idx, pid in enumerate(ordered[: max(1, args.max_packets)], start=1):
        if runner.stop_flag_path.is_file():
            print("[EWDS] Stop flag detected; halting cleanly.", flush=True)
            break
        cur_summary = runner.status_summary()
        print(
            f"[EWDS] ({idx}/{min(len(ordered), args.max_packets)}) Starting {pid} | "
            f"verified={cur_summary['yearly_packets_verified']}/{cur_summary['yearly_packets_expected']} | "
            f"used={cur_summary['transfer_budget']['total_used_mib']} MiB / "
            f"{cur_summary['transfer_budget']['total_cap_gib']} GiB",
            flush=True,
        )
        try:
            res = runner.run_packet(
                pid,
                max_wait_seconds=args.max_wait_seconds,
                min_poll_seconds=args.min_poll_seconds,
                max_poll_seconds=args.max_poll_seconds,
            )
        except EwdsAssetDownloadError as exc:
            print(
                f"[EWDS RECOVERY HALT] {pid}: http={exc.status_code} reason={exc.reason_code} "
                f"attempts={exc.attempts} failed_bytes={exc.failed_bytes} "
                f"requires_new_request_approval={exc.requires_new_request_approval}",
                flush=True,
            )
            return 2
        processed.append({"packet_id": pid, "status": res["status"], "request_id": res.get("request_id")})
        print(f"[EWDS] {pid} -> {res['status']} (request_id={res.get('request_id')})", flush=True)
        if res["status"] != "VERIFIED_COMPLETE":
            break

    print(json.dumps({"processed": processed, "summary": runner.status_summary()}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
