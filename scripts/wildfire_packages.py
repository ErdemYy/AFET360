"""Controlled 31-package acquisition CLI for AFET360 Phase 4A."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

from afet360_api.wildfire.grid import load_mugla_context
from afet360_api.wildfire.package_runner import (
    DEFAULT_RECOVERY_MAX_WALL_SECONDS,
    GracefulStopController,
    PackageRunnerStore,
    compute_runner_status,
    is_pid_alive,
    run_parallel_recovery,
    run_single_package,
    validate_recovery_package_allowlist,
)


def _load_env(path: Path = Path(".env")) -> dict[str, str]:
    env: dict[str, str] = {}
    if not path.is_file():
        return env
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s and not s.startswith("#") and "=" in s:
            k, v = s.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def _print_table(status: dict[str, Any]) -> None:
    print(f"AFET360 Phase 4A Paket Edinim Durumu ({status['checked_at_utc']})")
    print(
        f"Toplam Paket: {status['completed_packages']}/{status['total_planned_packages']} | "
        f"Genel İlerleme: {status['overall_progress_pct_by_transfer']:.2f}% | "
        f"İndirilen: {status['total_downloaded_gib']:.3f} GiB | "
        f"Kalan Tahmini: {status['total_remaining_est_gib']:.3f} GiB | "
        f"Üst Sınır: {status['project_hard_cap_gib']:.0f} GiB"
    )
    print(
        f"OS Process RSS: {status['os_process_rss_mib']:.2f} MiB | "
        f"Geçici Disk: {status['temp_disk_mib']:.2f} MiB | "
        f"Kalıcı Bilimsel Disk: {status['permanent_scientific_disk_mib']:.2f} MiB | "
        f"Aktif Paket: {status['active_package_id'] or 'YOK'} (PID: {status['active_pid'] or '-'})"
    )
    print("-" * 118)
    print(f"{'ID':<8} {'Durum':<16} {'İlerleme':>9} {'Tamam/Hedef':>13} {'İndirilen':>11} {'Tahm.GiB':>9} {'Cap':>6}  {'Kapsam'}")
    print("-" * 118)
    for p in status["packages"]:
        print(
            f"{p['package_id']:<8} {p['status']:<16} {p['progress_pct']:>8.1f}% "
            f"{p['completed_items']:>6}/{p['target_items']:<6} "
            f"{p['downloaded_gib']:>8.3f}GiB {p['estimated_transfer_gib']:>8.2f} {p['hard_cap_gib']:>5.0f}G  {p['title']}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="AFET360 Phase 4A 31-Package Acquisition Runner")
    parser.add_argument(
        "command",
        choices=[
            "list",
            "status",
            "run",
            "resume",
            "stop",
            "start-detached",
            "run-recovery",
            "start-recovery-detached",
        ],
        help="Runner command",
    )
    parser.add_argument("--package", type=str, default="pkg-01", help="Package ID (pkg-01..pkg-31)")
    parser.add_argument(
        "--packages",
        type=str,
        default="pkg-01,pkg-02",
        help="Comma-separated recovery allowlist (pkg-01,pkg-02,pkg-03 only)",
    )
    parser.add_argument("--cds-workers", type=int, default=3, help="CDS parallel workers (1..4)")
    parser.add_argument("--gfs-workers", type=int, default=4, help="GFS HTTP range workers (1..8)")
    parser.add_argument("--base-dir", type=Path, default=Path(".local/research/wildfire"))
    parser.add_argument("--dry-run", action="store_true", help="Show plan without downloading")
    parser.add_argument("--max-wall-seconds", type=float, default=None, help="Optional wall-clock limit")
    parser.add_argument("--max-cds-months", type=int, default=None, help="Optional CDS monthly chunk limit")
    parser.add_argument("--json", action="store_true", help="Print JSON output")
    args = parser.parse_args()

    store = PackageRunnerStore(args.base_dir)

    if args.command in {"list", "status"}:
        st = compute_runner_status(args.base_dir)
        st["active_pid_alive"] = is_pid_alive(st.get("active_pid"))
        if args.json:
            print(json.dumps(st, indent=2))
        else:
            _print_table(st)
            print(f"Aktif PID Canlı mı?: {st['active_pid_alive']} | Stop İstendi mi?: {st['stop_requested']}")
        return

    if args.command == "stop":
        ctrl = GracefulStopController(store.stop_file)
        ctrl.request_stop("CLI stop command invoked")
        st = store.load()
        print(
            json.dumps(
                {
                    "stop_file_created": str(store.stop_file).replace("\\", "/"),
                    "active_package_id": st.get("active_package_id"),
                    "active_pid": st.get("active_pid"),
                    "note": "Running package will flush checkpoint and exit cleanly after current atomic item.",
                }
            )
        )
        return

    if args.command == "start-detached":
        log_file = store.logs_dir / f"{args.package}.log"
        cmd = [
            sys.executable,
            str(Path("scripts/wildfire_packages.py").resolve()),
            "run",
            "--package",
            args.package,
            "--base-dir",
            str(args.base_dir),
        ]
        if args.max_wall_seconds is not None:
            cmd.extend(["--max-wall-seconds", str(args.max_wall_seconds)])
        if args.max_cds_months is not None:
            cmd.extend(["--max-cds-months", str(args.max_cds_months)])
        creationflags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(
            subprocess, "CREATE_NEW_PROCESS_GROUP", 0
        )
        with log_file.open("a", encoding="utf-8") as lf:
            proc = subprocess.Popen(
                cmd,
                stdout=lf,
                stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL,
                creationflags=creationflags,
                close_fds=True,
            )
        st = store.load()
        st["active_package_id"] = args.package
        st["active_pid"] = proc.pid
        st["active_log_path"] = str(log_file).replace("\\", "/")
        store.save(st)
        print(
            json.dumps(
                {
                    "started_detached": True,
                    "package_id": args.package,
                    "pid": proc.pid,
                    "log_path": str(log_file).replace("\\", "/"),
                    "continues_after_antigravity_closes": True,
                }
            )
        )
        return

    if args.command == "run-recovery":
        pkgs = validate_recovery_package_allowlist(args.packages.split(","))
        wall = (
            args.max_wall_seconds
            if args.max_wall_seconds is not None
            else DEFAULT_RECOVERY_MAX_WALL_SECONDS
        )
        res = run_parallel_recovery(
            packages=pkgs,
            base_dir=args.base_dir,
            cds_workers=args.cds_workers,
            gfs_workers=args.gfs_workers,
            max_wall_seconds=wall,
            dry_run=args.dry_run,
        )
        print(json.dumps(res, indent=2))
        return

    if args.command == "start-recovery-detached":
        pkgs = validate_recovery_package_allowlist(args.packages.split(","))
        st_cur = store.load()
        if is_pid_alive(st_cur.get("active_pid")):
            print(
                json.dumps(
                    {
                        "started_detached": False,
                        "reason": f"Active runner already running (PID {st_cur.get('active_pid')})",
                        "active_package_id": st_cur.get("active_package_id"),
                    }
                )
            )
            return
        log_file = store.logs_dir / "wf4a_recovery.log"
        cmd = [
            sys.executable,
            str(Path("scripts/wildfire_packages.py").resolve()),
            "run-recovery",
            "--packages",
            ",".join(pkgs),
            "--cds-workers",
            str(args.cds_workers),
            "--gfs-workers",
            str(args.gfs_workers),
            "--base-dir",
            str(args.base_dir),
        ]
        if args.max_wall_seconds is not None:
            cmd.extend(["--max-wall-seconds", str(args.max_wall_seconds)])
        creationflags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(
            subprocess, "CREATE_NEW_PROCESS_GROUP", 0
        )
        with log_file.open("a", encoding="utf-8") as lf:
            proc = subprocess.Popen(
                cmd,
                stdout=lf,
                stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL,
                creationflags=creationflags,
                close_fds=True,
            )
        st_cur["active_package_id"] = ",".join(pkgs)
        st_cur["active_pid"] = proc.pid
        st_cur["active_log_path"] = str(log_file).replace("\\", "/")
        store.save(st_cur)
        print(
            json.dumps(
                {
                    "started_detached": True,
                    "packages": pkgs,
                    "pid": proc.pid,
                    "cds_workers": args.cds_workers,
                    "gfs_workers": args.gfs_workers,
                    "log_path": str(log_file).replace("\\", "/"),
                    "continues_after_antigravity_closes": True,
                }
            )
        )
        return

    if args.command in {"run", "resume"}:
        env = _load_env()
        earthdata_token = env.get("EARTHDATA_TOKEN") or env.get("NASA_EARTHDATA_TOKEN") or ""
        ctx = load_mugla_context()
        res = run_single_package(
            package_id=args.package,
            base_dir=args.base_dir,
            ctx=ctx,
            earthdata_token=earthdata_token,
            dry_run=args.dry_run,
            max_wall_seconds=args.max_wall_seconds,
            max_cds_months=args.max_cds_months,
        )
        print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
