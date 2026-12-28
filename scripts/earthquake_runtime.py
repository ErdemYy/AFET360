"""Reproducible isolated Earthquake runtime CLI for Codex EQ-8 and local verification.

Commands:
  start   Start isolated PostGIS 17/3.6 container (127.0.0.1:55439), provision least-privilege
          roles (afet360_owner, afet360_app, afet360_ops_worker), and run Alembic upgrade head.
  import  Idempotently import all authorized real archives from .local/research/earthquake/.
  serve   Start read-only FastAPI server (afet360_app) on 127.0.0.1:18087 using Windows-safe
          asyncio.SelectorEventLoop for psycopg async compatibility.
  health  Probe /health/ready and /api/v1/earthquakes/capabilities on 127.0.0.1:18087.
  status  Report isolated container status and persisted snapshot counts.
  stop    Stop and remove the isolated earthquake PostGIS container cleanly.

Never touches the main Wildfire worktree, .env, Docker volumes, or PostgreSQL database.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
import time

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "apps" / "api") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

DEFAULT_CONTAINER = "afet360-eq-runtime-postgis"
DEFAULT_VOLUME = "afet360_eq_runtime_pgdata"
DEFAULT_PG_PORT = 55439
DEFAULT_API_PORT = 18087
DEFAULT_DB_NAME = "afet360_eq_runtime"
DEFAULT_LOCAL_PASS = "localdev"  # noqa: S105


def _run(cmd: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, check=check)


def _urls(port: int, db_name: str, local_pw: str) -> tuple[str, str]:
    owner = f"postgresql+psycopg://afet360_owner:{local_pw}@127.0.0.1:{port}/{db_name}"
    app = f"postgresql+psycopg://afet360_app:{local_pw}@127.0.0.1:{port}/{db_name}"
    return owner, app


def _wait_for_pg(container: str) -> None:
    for _ in range(60):
        r = _run(
            [
                "docker",
                "exec",
                container,
                "pg_isready",
                "-h",
                "127.0.0.1",
                "-U",
                "postgres",
            ],
            check=False,
        )
        if r.returncode == 0:
            q = _run(
                [
                    "docker",
                    "exec",
                    container,
                    "psql",
                    "-h",
                    "127.0.0.1",
                    "-U",
                    "postgres",
                    "-c",
                    "SELECT 1",
                ],
                check=False,
            )
            if q.returncode == 0:
                return
        time.sleep(0.5)
    raise RuntimeError("Isolated PostGIS container did not become ready on TCP")


def cmd_start(args: argparse.Namespace) -> None:
    pw = os.environ.get("AFET360_EQ_LOCAL_DB_PASS", DEFAULT_LOCAL_PASS)
    owner_url, _ = _urls(args.pg_port, args.db_name, pw)

    inspect = _run(
        ["docker", "inspect", "-f", "{{.State.Running}}", args.container], check=False
    )
    if inspect.returncode == 0 and inspect.stdout.strip() == "false":
        # Existing stopped container with persistent volume: start without recreating!
        _run(["docker", "start", args.container])
        _wait_for_pg(args.container)
    elif inspect.returncode != 0:
        # Create container backed by named persistent Docker volume (NO --rm!)
        _run(["docker", "volume", "create", args.volume])
        _run(
            [
                "docker",
                "run",
                "-d",
                "--name",
                args.container,
                "-e",
                f"POSTGRES_PASSWORD={pw}",
                "-p",
                f"127.0.0.1:{args.pg_port}:5432",
                "-v",
                f"{args.volume}:/var/lib/postgresql/data",
                "postgis/postgis:17-3.6",
            ]
        )
        _wait_for_pg(args.container)

        for stmt in (
            f"DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='afet360_owner') THEN CREATE ROLE afet360_owner LOGIN PASSWORD '{pw}' CREATEDB; END IF; END $$;",
            f"DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='afet360_app') THEN CREATE ROLE afet360_app LOGIN PASSWORD '{pw}' NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS NOINHERIT; END IF; END $$;",
            f"DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='afet360_ops_worker') THEN CREATE ROLE afet360_ops_worker LOGIN PASSWORD '{pw}' NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS NOINHERIT; END IF; END $$;",
        ):
            _run(
                [
                    "docker",
                    "exec",
                    args.container,
                    "psql",
                    "-h",
                    "127.0.0.1",
                    "-U",
                    "postgres",
                    "-v",
                    "ON_ERROR_STOP=1",
                    "-c",
                    stmt,
                ]
            )

        db_exists = _run(
            [
                "docker",
                "exec",
                args.container,
                "psql",
                "-h",
                "127.0.0.1",
                "-U",
                "postgres",
                "-tAc",
                f"SELECT 1 FROM pg_database WHERE datname='{args.db_name}'",
            ],
            check=False,
        )
        if db_exists.stdout.strip() != "1":
            _run(
                [
                    "docker",
                    "exec",
                    args.container,
                    "psql",
                    "-h",
                    "127.0.0.1",
                    "-U",
                    "postgres",
                    "-v",
                    "ON_ERROR_STOP=1",
                    "-c",
                    f"CREATE DATABASE {args.db_name} OWNER afet360_owner;",
                ]
            )
        _run(
            [
                "docker",
                "exec",
                args.container,
                "psql",
                "-h",
                "127.0.0.1",
                "-U",
                "postgres",
                "-d",
                args.db_name,
                "-c",
                "CREATE EXTENSION IF NOT EXISTS postgis WITH SCHEMA public;",
            ]
        )

    from alembic import command
    from alembic.config import Config
    from sqlalchemy import create_engine

    cfg = Config(str(REPO_ROOT / "alembic.ini"))
    eng = create_engine(owner_url)
    with eng.connect() as conn:
        cfg.attributes["connection"] = conn
        command.upgrade(cfg, "head")
        conn.commit()
    eng.dispose()
    print(
        json.dumps(
            {
                "status": "STARTED",
                "container": args.container,
                "volume": args.volume,
                "pg_port": args.pg_port,
                "db_name": args.db_name,
            }
        )
    )


def cmd_import(args: argparse.Namespace) -> None:
    pw = os.environ.get("AFET360_EQ_LOCAL_DB_PASS", DEFAULT_LOCAL_PASS)
    owner_url, _ = _urls(args.pg_port, args.db_name, pw)
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    from import_earthquake_archives import run_import

    res = run_import(
        owner_url,
        Path(args.archive_dir),
        export_bundle_path=Path(args.export_bundle) if args.export_bundle else None,
        from_bundle_path=Path(args.from_bundle) if args.from_bundle else None,
    )
    print(
        json.dumps(
            {
                "status": "IMPORTED",
                "elapsed_seconds": res["elapsed_seconds"],
                "db_size_mib": res["db_size_mib"],
                "snapshot_canonical_counts": res["snapshot_canonical_counts"],
                "db_table_counts": res["db_table_counts"],
                "content_checksums": res["content_checksums"],
                "bundle_export": res.get("bundle_export"),
                "bundle_import": res.get("bundle_import"),
            },
            indent=2,
        )
    )


def cmd_serve(args: argparse.Namespace) -> None:
    import uvicorn

    pw = os.environ.get("AFET360_EQ_LOCAL_DB_PASS", DEFAULT_LOCAL_PASS)
    _, app_url = _urls(args.pg_port, args.db_name, pw)
    os.environ["DATABASE_URL"] = app_url
    os.environ["AFET360_DATABASE_URL"] = app_url
    os.environ["AFET360_ENV"] = "development"

    cfg = uvicorn.Config(
        "afet360_api.main:create_app",
        factory=True,
        host="127.0.0.1",
        port=args.api_port,
        log_level="info",
    )
    srv = uvicorn.Server(cfg)
    if sys.platform == "win32":
        asyncio.run(srv.serve(), loop_factory=asyncio.SelectorEventLoop)
    else:
        asyncio.run(srv.serve())


def cmd_health(args: argparse.Namespace) -> None:
    import httpx

    base = f"http://127.0.0.1:{args.api_port}"
    hr = httpx.get(f"{base}/health/ready", timeout=5.0)
    cap = httpx.get(f"{base}/api/v1/earthquakes/capabilities", timeout=5.0)
    print(
        json.dumps(
            {
                "health_ready_status": hr.status_code,
                "health_ready": hr.json(),
                "capabilities_status": cap.status_code,
                "capabilities_count": len(cap.json().get("capabilities", {})),
            },
            indent=2,
        )
    )


def cmd_status(args: argparse.Namespace) -> None:
    inspect = _run(
        ["docker", "inspect", "-f", "{{.State.Running}}", args.container], check=False
    )
    running = inspect.returncode == 0 and inspect.stdout.strip() == "true"
    out: dict[str, object] = {
        "container": args.container,
        "volume": args.volume,
        "running": running,
        "pg_port": args.pg_port,
        "api_port": args.api_port,
    }
    if running:
        from sqlalchemy import create_engine, text

        pw = os.environ.get("AFET360_EQ_LOCAL_DB_PASS", DEFAULT_LOCAL_PASS)
        _, app_url = _urls(args.pg_port, args.db_name, pw)
        eng = create_engine(app_url)
        try:
            with eng.connect() as conn:
                out["snapshots"] = {
                    r[0]: int(r[1])
                    for r in conn.execute(
                        text(
                            "SELECT rr.snapshot_label, count(c.id) "
                            "FROM science.earthquake_reconciliation_runs rr "
                            "LEFT JOIN science.canonical_earthquake_events c ON c.reconciliation_run_id = rr.id "
                            "GROUP BY rr.snapshot_label ORDER BY rr.snapshot_label"
                        )
                    )
                }
        except Exception as exc:
            out["db_error"] = type(exc).__name__
        finally:
            eng.dispose()
    print(json.dumps(out, indent=2))


def cmd_stop(args: argparse.Namespace) -> None:
    """Stop container cleanly WITHOUT deleting the persistent PostgreSQL volume."""
    _run(["docker", "stop", args.container], check=False)
    print(
        json.dumps(
            {
                "status": "STOPPED_VOLUME_PRESERVED",
                "container": args.container,
                "volume": args.volume,
            }
        )
    )


def cmd_restart(args: argparse.Namespace) -> None:
    """Restart the isolated PostGIS container and verify DB readiness."""
    _run(["docker", "restart", args.container])
    _wait_for_pg(args.container)
    print(
        json.dumps(
            {
                "status": "RESTARTED",
                "container": args.container,
                "volume": args.volume,
                "pg_port": args.pg_port,
            }
        )
    )


def cmd_backup(args: argparse.Namespace) -> None:
    """Create a verified pg_dump -Fc backup of the isolated earthquake database."""
    from hashlib import sha256

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_in_container = "/tmp/afet360_eq_backup.dump"
    _run(
        [
            "docker",
            "exec",
            args.container,
            "pg_dump",
            "-U",
            "postgres",
            "-Fc",
            args.db_name,
            "-f",
            tmp_in_container,
        ]
    )
    _run(["docker", "cp", f"{args.container}:{tmp_in_container}", str(out_path)])
    _run(["docker", "exec", args.container, "rm", "-f", tmp_in_container], check=False)
    digest = sha256(out_path.read_bytes()).hexdigest()
    print(
        json.dumps(
            {
                "status": "BACKUP_CREATED",
                "output": str(out_path),
                "size_bytes": out_path.stat().st_size,
                "sha256": digest,
            },
            indent=2,
        )
    )


def cmd_verify_persistence(args: argparse.Namespace) -> None:
    """Report all 28 earthquake table counts and 10 SHA-256 content digests."""
    from sqlalchemy import create_engine, text

    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    from import_earthquake_archives import (
        ALL_EARTHQUAKE_TABLES,
        compute_content_checksums,
    )

    pw = os.environ.get("AFET360_EQ_LOCAL_DB_PASS", DEFAULT_LOCAL_PASS)
    _, app_url = _urls(args.pg_port, args.db_name, pw)
    eng = create_engine(app_url)
    try:
        with eng.connect() as conn:
            counts = {
                tbl: int(
                    conn.execute(
                        text(f"SELECT count(*) FROM science.{tbl}")
                    ).scalar_one()
                )
                for tbl in ALL_EARTHQUAKE_TABLES
            }
            checksums = compute_content_checksums(conn)
    finally:
        eng.dispose()
    print(
        json.dumps(
            {
                "container": args.container,
                "volume": args.volume,
                "db_table_counts": counts,
                "content_checksums": checksums,
            },
            indent=2,
        )
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Isolated AFET360 Earthquake runtime manager"
    )
    parser.add_argument("--container", default=DEFAULT_CONTAINER)
    parser.add_argument("--volume", default=DEFAULT_VOLUME)
    parser.add_argument("--pg-port", type=int, default=DEFAULT_PG_PORT)
    parser.add_argument("--api-port", type=int, default=DEFAULT_API_PORT)
    parser.add_argument("--db-name", default=DEFAULT_DB_NAME)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("start")
    p_imp = sub.add_parser("import")
    p_imp.add_argument(
        "--archive-dir", default=str(REPO_ROOT / ".local" / "research" / "earthquake")
    )
    p_imp.add_argument("--export-bundle", default=None)
    p_imp.add_argument("--from-bundle", default=None)
    sub.add_parser("serve")
    sub.add_parser("health")
    sub.add_parser("status")
    sub.add_parser("stop")
    sub.add_parser("restart")
    p_bkp = sub.add_parser("backup")
    p_bkp.add_argument("--output", required=True)
    sub.add_parser("verify-persistence")
    args = parser.parse_args()
    {
        "start": cmd_start,
        "import": cmd_import,
        "serve": cmd_serve,
        "health": cmd_health,
        "status": cmd_status,
        "stop": cmd_stop,
        "restart": cmd_restart,
        "backup": cmd_backup,
        "verify-persistence": cmd_verify_persistence,
    }[args.command](args)


if __name__ == "__main__":
    main()
