"""AFET360 MET-3R Resumable CDS ERA5 Daily Statistics Acquisition CLI.

Subcommands:
- plan            : Display/initialize the 35-year national logical/physical plan (dry-run, 0 B)
- status          : Show persistent ledger, smoke gate (3/3), and inflight/completed request status
- smoke-test      : Recover pending Tmin smoke request & run remaining smoke tests (dry-run default)
- submit          : Submit ONE physical national request (requires 3/3 smoke PASS + --approve-real-acquisition)
- resume          : Poll/recover active inflight CDS requests via official get_remote() (dry-run default)
- verify          : Verify all local NetCDF/ZIP artifacts (streaming SHA-256, grid, bbox, dates, dims)
- export-manifest : Export clean shareable manifest JSON without secrets or personal paths

Safety:
- Dry-run is ALWAYS the default. Real external CDS submission/download requires `--approve-real-acquisition`.
- Single concurrent CDS request enforced (`MAX_CONCURRENT_CDS_REQUESTS = 1`).
- TLS verification is ALWAYS enabled (`verify=True`).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
from pathlib import Path
import socket
import sys
import time

from afet360_api.meteorology.climatology_acquisition import (
    CdsRequestState,
    Era5AcquisitionRunner,
)

DEFAULT_WORK_DIR = Path(".local/research/meteorology/met3")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="meteorology_era5_acquisition",
        description="AFET360 MET-3R Resumable CDS ERA5 Daily Statistics Acquisition Runner",
    )
    parser.add_argument(
        "--work-dir",
        type=Path,
        default=DEFAULT_WORK_DIR,
        help="Local state/artifact directory (default: .local/research/meteorology/met3)",
    )
    parser.add_argument(
        "--months-per-request",
        type=int,
        default=12,
        choices=(1, 2, 3, 4, 6, 12),
        help="Months per physical CDS request (12=yearly, 6=half-year, 3=quarterly, 1=monthly)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser(
        "plan", help="Initialize and print 35-year national acquisition plan"
    )
    sub.add_parser(
        "status", help="Show current acquisition status and persistent transfer ledger"
    )

    p_smoke = sub.add_parser(
        "smoke-test", help="Recover/run 3 Ankara July 2024 smoke tests"
    )
    p_smoke.add_argument(
        "--approve-real-acquisition",
        action="store_true",
        help="Explicitly approve real external CDS polling/submission/download",
    )
    p_smoke.add_argument(
        "--wait-seconds",
        type=float,
        default=0.0,
        help="Bounded wait seconds when polling CDS queue (default: 0 = non-blocking check)",
    )

    p_submit = sub.add_parser(
        "submit", help="Submit one national ERA5 physical request"
    )
    p_submit.add_argument(
        "--package-id", required=True, help="Physical package_id to submit"
    )
    p_submit.add_argument(
        "--approve-real-acquisition",
        action="store_true",
        help="Explicitly approve real external CDS submission/download",
    )
    p_submit.add_argument("--wait-seconds", type=float, default=0.0)

    p_resume = sub.add_parser("resume", help="Poll and recover inflight CDS request(s)")
    p_resume.add_argument(
        "--approve-real-acquisition",
        action="store_true",
        help="Explicitly approve downloading AVAILABLE results from CDS",
    )
    p_resume.add_argument("--wait-seconds", type=float, default=0.0)

    sub.add_parser(
        "verify",
        help="Verify all local ERA5 artifacts (streaming SHA-256 + grid + dates)",
    )

    p_exp = sub.add_parser(
        "export-manifest", help="Export clean shareable manifest JSON"
    )
    p_exp.add_argument(
        "--output", type=Path, default=None, help="Optional output JSON path"
    )

    p_loop = sub.add_parser(
        "run-loop",
        help="User-launchable durable single-worker ERA5 completion loop with lease & backoff",
    )
    p_loop.add_argument(
        "--approve-real-acquisition",
        action="store_true",
        help="Explicitly approve real external CDS polling/submission/download",
    )
    p_loop.add_argument(
        "--poll-initial-seconds",
        type=float,
        default=30.0,
        help="Initial polling interval in seconds (default: 30)",
    )
    p_loop.add_argument(
        "--poll-max-seconds",
        type=float,
        default=300.0,
        help="Maximum exponential-backoff polling interval in seconds (default: 300)",
    )
    p_loop.add_argument(
        "--max-packages",
        type=int,
        default=105,
        help="Maximum number of newly verified packages in this session (default: 105)",
    )
    p_loop.add_argument(
        "--max-runtime-minutes",
        type=float,
        default=0.0,
        help="Optional bounded runtime in minutes (0 = run until 105/105 or stop signal)",
    )
    p_loop.add_argument(
        "--force-lease",
        action="store_true",
        help="Override an existing lease file only if you verified no other worker is running",
    )

    sub.add_parser(
        "stop",
        help="Signal a running ERA5 run-loop worker to stop gracefully at the next checkpoint",
    )
    return parser


def _atomic_write_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + f".tmp.{os.getpid()}")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    os.replace(tmp, path)


def _acquire_worker_lease(work_dir: Path, *, force: bool = False) -> Path:
    lease_path = work_dir / "era5_worker.lease.json"
    if lease_path.is_file() and not force:
        try:
            existing = json.loads(lease_path.read_text(encoding="utf-8"))
        except Exception:
            existing = {}
        raise RuntimeError(
            f"Single-worker lease already active at {lease_path} (owner={existing}). "
            "Stop the existing worker or pass --force-lease after verifying it is not running."
        )
    _atomic_write_json(
        lease_path,
        {
            "pid": os.getpid(),
            "host": socket.gethostname(),
            "acquired_at_utc": dt.datetime.now(dt.UTC).isoformat(),
            "policy": "SINGLE_WORKER_SINGLE_CDS_REQUEST",
        },
    )
    return lease_path


def _next_not_submitted_package_id(runner: Era5AcquisitionRunner) -> str | None:
    """Select next chronological NOT_SUBMITTED national package (1991..2025, tmax->tmin->prcp)."""
    var_order = {"tmax": 0, "tmin": 1, "prcp": 2}
    candidates: list[tuple[int, int, str]] = []
    for pkg_id, rec in runner.national_records.items():
        if (
            rec.request_state == CdsRequestState.NOT_SUBMITTED
            and not rec.cds_request_id
        ):
            parts = pkg_id.split("_")
            yr = int(parts[-1]) if parts[-1].isdigit() else 9999
            v_rank = var_order.get(parts[2] if len(parts) >= 4 else "", 9)
            candidates.append((yr, v_rank, pkg_id))
    if not candidates:
        return None
    candidates.sort()
    return candidates[0][2]


def _run_durable_loop(runner: Era5AcquisitionRunner, args: argparse.Namespace) -> int:
    work_dir: Path = args.work_dir
    stop_path = work_dir / "era5_worker.stop"
    if not args.approve_real_acquisition:
        print(
            json.dumps(
                {
                    "command": "run-loop",
                    "dry_run": True,
                    "message": "Pass --approve-real-acquisition to execute real CDS polling/submission.",
                    "status": runner.status_summary(),
                },
                indent=2,
            )
        )
        return 0

    if not runner.smoke_gate_passed():
        raise RuntimeError(
            "Smoke gate (3/3 VERIFIED_COMPLETE) must pass before national run-loop."
        )

    lease_path = _acquire_worker_lease(work_dir, force=bool(args.force_lease))
    started_mono = time.monotonic()
    verified_this_session = 0
    backoff_s = max(5.0, float(args.poll_initial_seconds))
    max_backoff_s = max(backoff_s, float(args.poll_max_seconds))
    stop_reason = "COMPLETED_105_OF_105"

    try:
        while True:
            if stop_path.is_file():
                stop_reason = "GRACEFUL_STOP_SIGNAL"
                stop_path.unlink(missing_ok=True)
                break
            if (
                args.max_runtime_minutes > 0.0
                and (time.monotonic() - started_mono) >= args.max_runtime_minutes * 60.0
            ):
                stop_reason = "MAX_RUNTIME_REACHED"
                break
            if verified_this_session >= int(args.max_packages):
                stop_reason = "MAX_PACKAGES_REACHED"
                break

            # Enforce 1 GiB ERA5 sub-budget and total transfer budget before any new transfer
            summary = runner.status_summary()
            budget = summary["transfer_budget"]
            era5_used = int(budget["used_by_category"].get("era5_core", 0))
            era5_cap = int(budget["max_era5_core_bytes"])
            era5_remaining = int(budget["remaining_era5_core_bytes"])
            total_used = int(budget["used_total_bytes"])
            total_cap = int(budget["max_total_bytes"])
            if era5_used >= era5_cap or era5_remaining <= 0 or total_used >= total_cap:
                stop_reason = "ERA5_BUDGET_CAP_REACHED"
                break

            inflight = runner.active_inflight_records()
            if inflight:
                rec = inflight[0]
                is_smoke = rec.package_id in runner.smoke_records
                req = (
                    runner.smoke_requests[rec.package_id]
                    if is_smoke
                    else runner.national_requests[rec.package_id]
                )
                updated = runner.recover_or_poll_request(
                    rec,
                    req,
                    is_smoke=is_smoke,
                    approve_real_acquisition=True,
                    max_wait_seconds=0.0,
                )
                runner.save_state()
                if updated.request_state == CdsRequestState.VERIFIED_COMPLETE:
                    verified_this_session += 1
                    backoff_s = max(5.0, float(args.poll_initial_seconds))
                    continue
                if updated.request_state in {
                    CdsRequestState.QUEUED,
                    CdsRequestState.RUNNING,
                    CdsRequestState.AVAILABLE,
                }:
                    time.sleep(backoff_s)
                    backoff_s = min(max_backoff_s, backoff_s * 1.5)
                    continue
                stop_reason = f"INFLIGHT_ERROR_{updated.request_state.value}"
                break

            next_pkg = _next_not_submitted_package_id(runner)
            if next_pkg is None:
                verified_total = sum(
                    1
                    for r in runner.national_records.values()
                    if r.request_state == CdsRequestState.VERIFIED_COMPLETE
                )
                stop_reason = (
                    "COMPLETED_105_OF_105"
                    if verified_total == 105
                    else "NO_MORE_NOT_SUBMITTED_BUT_INCOMPLETE"
                )
                break

            res = runner.submit_single_request(
                next_pkg,
                is_smoke=False,
                approve_real_acquisition=True,
                wait_seconds=0.0,
            )
            runner.save_state()
            if res.get("state") == CdsRequestState.VERIFIED_COMPLETE.value:
                verified_this_session += 1
                backoff_s = max(5.0, float(args.poll_initial_seconds))
            else:
                time.sleep(backoff_s)
                backoff_s = min(max_backoff_s, backoff_s * 1.5)
    finally:
        lease_path.unlink(missing_ok=True)

    final_summary = runner.status_summary()
    verified_total = sum(
        1
        for r in runner.national_records.values()
        if r.request_state == CdsRequestState.VERIFIED_COMPLETE
    )
    print(
        json.dumps(
            {
                "command": "run-loop",
                "stop_reason": stop_reason,
                "verified_this_session": verified_this_session,
                "national_verified_complete": verified_total,
                "national_total": len(runner.national_records),
                "archive_complete": verified_total == 105,
                "transfer_budget": final_summary["transfer_budget"],
            },
            indent=2,
        )
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    runner = Era5AcquisitionRunner(
        args.work_dir,
        months_per_physical_request=args.months_per_request,
    )

    if args.command == "plan":
        runner.save_state()
        out = {
            "command": "plan",
            "dry_run": True,
            "logical_packages": len(runner.logical_packages),
            "baseline_logical_packages": sum(
                1
                for p in runner.logical_packages
                if p.period_role == "BASELINE_1991_2020"
            ),
            "evaluation_logical_packages": sum(
                1
                for p in runner.logical_packages
                if p.period_role == "EVALUATION_2021_2025"
            ),
            "physical_requests": len(runner.national_records),
            "months_per_physical_request": runner.months_per_physical_request,
            "smoke_packages": list(runner.smoke_records.keys()),
            "transfer_budget": runner.status_summary()["transfer_budget"],
        }
        print(json.dumps(out, indent=2))
        return 0

    if args.command == "status":
        print(json.dumps(runner.status_summary(), indent=2))
        return 0

    if args.command == "verify":
        print(json.dumps(runner.verify_all_local_artifacts(), indent=2))
        return 0

    if args.command == "export-manifest":
        manifest = runner.export_clean_manifest(output_path=args.output)
        if args.output is None:
            print(json.dumps(manifest, indent=2))
        else:
            print(json.dumps({"exported": True, "output": str(args.output)}, indent=2))
        return 0

    if args.command == "resume":
        inflight = runner.active_inflight_records()
        results = []
        for rec in inflight:
            is_smoke = rec.package_id in runner.smoke_records
            req = (
                runner.smoke_requests[rec.package_id]
                if is_smoke
                else runner.national_requests[rec.package_id]
            )
            updated = runner.recover_or_poll_request(
                rec,
                req,
                is_smoke=is_smoke,
                approve_real_acquisition=args.approve_real_acquisition,
                max_wait_seconds=args.wait_seconds,
            )
            results.append(
                {
                    "package_id": updated.package_id,
                    "cds_request_id": updated.cds_request_id,
                    "state": updated.request_state.value,
                    "verification_status": updated.verification_status,
                    "actual_bytes": updated.actual_bytes,
                    "sha256": updated.sha256,
                    "error_note": updated.error_note,
                }
            )
        print(
            json.dumps(
                {
                    "command": "resume",
                    "inflight_checked": len(results),
                    "results": results,
                },
                indent=2,
            )
        )
        return 0

    if args.command == "smoke-test":
        actions: list[dict[str, object]] = []
        for pkg_id in (
            "smoke_tmax_2024_07",
            "smoke_tmin_2024_07",
            "smoke_prcp_2024_07",
        ):
            rec = runner.smoke_records[pkg_id]
            req = runner.smoke_requests[pkg_id]
            if rec.request_state == CdsRequestState.VERIFIED_COMPLETE:
                actions.append(
                    {
                        "package_id": pkg_id,
                        "action": "ALREADY_VERIFIED",
                        "sha256": rec.sha256,
                    }
                )
                continue
            if rec.cds_request_id and rec.request_state in {
                CdsRequestState.QUEUED,
                CdsRequestState.RUNNING,
                CdsRequestState.AVAILABLE,
            }:
                updated = runner.recover_or_poll_request(
                    rec,
                    req,
                    is_smoke=True,
                    approve_real_acquisition=args.approve_real_acquisition,
                    max_wait_seconds=args.wait_seconds,
                )
                actions.append(
                    {
                        "package_id": pkg_id,
                        "action": "RECOVERED_OR_POLLED",
                        "cds_request_id": updated.cds_request_id,
                        "state": updated.request_state.value,
                        "verification_status": updated.verification_status,
                        "actual_bytes": updated.actual_bytes,
                        "sha256": updated.sha256,
                        "error_note": updated.error_note,
                    }
                )
                # Respect single concurrent CDS request policy: do not submit next if still active
                if updated.request_state in {
                    CdsRequestState.QUEUED,
                    CdsRequestState.RUNNING,
                    CdsRequestState.AVAILABLE,
                }:
                    break
                continue
            res = runner.submit_single_request(
                pkg_id,
                is_smoke=True,
                approve_real_acquisition=args.approve_real_acquisition,
                wait_seconds=args.wait_seconds,
            )
            actions.append(res)
            if res.get("state") in {
                CdsRequestState.QUEUED.value,
                CdsRequestState.RUNNING.value,
            }:
                break
        print(
            json.dumps(
                {
                    "command": "smoke-test",
                    "approve_real_acquisition": args.approve_real_acquisition,
                    "smoke_passed": runner.smoke_passed_count(),
                    "smoke_gate_passed": runner.smoke_gate_passed(),
                    "actions": actions,
                },
                indent=2,
            )
        )
        return 0

    if args.command == "submit":
        res = runner.submit_single_request(
            args.package_id,
            is_smoke=False,
            approve_real_acquisition=args.approve_real_acquisition,
            wait_seconds=args.wait_seconds,
        )
        print(json.dumps(res, indent=2))
        return 0

    if args.command == "stop":
        stop_path = args.work_dir / "era5_worker.stop"
        stop_path.parent.mkdir(parents=True, exist_ok=True)
        stop_path.write_text(dt.datetime.now(dt.UTC).isoformat(), encoding="utf-8")
        print(
            json.dumps(
                {"command": "stop", "stop_signal_written": str(stop_path)}, indent=2
            )
        )
        return 0

    if args.command == "run-loop":
        return _run_durable_loop(runner, args)

    return 1


if __name__ == "__main__":
    sys.exit(main())
