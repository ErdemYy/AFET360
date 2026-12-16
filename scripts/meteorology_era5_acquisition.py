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
import json
from pathlib import Path
import sys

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
    return parser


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

    return 1


if __name__ == "__main__":
    sys.exit(main())
