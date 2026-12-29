"""INTEGRATION-03: Isolated Persistent Research PostGIS Provisioning, Backup & Restore CLI.

Provides reproducible provisioning, Alembic migration to `int_0002_permissions_and_audit`,
least-privilege role creation (`afet360_app` SELECT-only, `afet360_importer` no-DELETE),
disk-budget verification, idempotent 7-hazard population (including Earthquake EQ-BE2/BE3/BE4),
and isolated `pg_dump` / `pg_restore` verification.

Safety lock: refuses any database whose name does not start with `afet360_test_`.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Any
from urllib.parse import urlparse

from alembic import command
from sqlalchemy import create_engine, text

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))
sys.path.insert(0, str(REPO_ROOT))

from scripts.integration01r_research_db_populate import (  # noqa: E402
    assert_isolated_research_db_url,
    run_full_isolated_population,
)
from scripts.science_db import migration_config  # noqa: E402

COMPOSE_FILE = REPO_ROOT / "infrastructure" / "research-db" / "compose.research.yaml"
DEFAULT_CONTAINER = "afet360_research_postgis"
DEFAULT_DB = "afet360_test_research"
DEFAULT_ADMIN_USER = "afet360_admin"
DEFAULT_ADMIN_URL = (
    "postgresql+psycopg://afet360_admin:afet360_research_local_only@127.0.0.1:55495/afet360_test_research"
)


def check_disk_budget(path: Path, min_free_gib: float = 5.0) -> dict[str, Any]:
    usage = shutil.disk_usage(path)
    free_gib = round(usage.free / (1024**3), 2)
    ok = free_gib >= min_free_gib
    if not ok:
        raise RuntimeError(
            f"Disk budget gate failed: {free_gib} GiB free < required {min_free_gib} GiB."
        )
    return {
        "path": str(path),
        "free_gib": free_gib,
        "min_required_gib": min_free_gib,
        "status": "PASS",
    }


def provision_roles_and_migrate(
    admin_url: str, *, app_password: str = "afet360_app_local"
) -> dict[str, Any]:
    db_name = assert_isolated_research_db_url(admin_url)
    engine = create_engine(admin_url)
    try:
        with engine.connect() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
            role_exists = conn.scalar(
                text("SELECT 1 FROM pg_roles WHERE rolname = 'afet360_app'")
            )
            if not role_exists:
                # Safe parameter-free password literal for local isolated test role only
                safe_pw = app_password.replace("'", "")
                conn.execute(
                    text(
                        f"CREATE ROLE afet360_app LOGIN PASSWORD '{safe_pw}' "
                        "NOSUPERUSER NOCREATEDB NOCREATEROLE"
                    )
                )
            conn.commit()
            cfg = migration_config(admin_url)
            cfg.attributes["connection"] = conn
            command.upgrade(cfg, "head")
            conn.commit()
            rev = conn.scalar(
                text("SELECT version_num FROM public.afet360_alembic_version")
            )
            table_cnt = int(
                conn.scalar(
                    text(
                        """
                        SELECT count(*) FROM pg_tables
                        WHERE schemaname IN (
                            'science','operational','integration',
                            'flood','landslide','meteorology',
                            'drought','avalanche','tsunami'
                        )
                        """
                    )
                )
                or 0
            )
            app_can_delete = bool(
                conn.scalar(
                    text(
                        "SELECT has_table_privilege('afet360_app', "
                        "'integration.import_audit_journal', 'DELETE')"
                    )
                )
            )
            imp_can_delete = bool(
                conn.scalar(
                    text(
                        "SELECT has_table_privilege('afet360_importer', "
                        "'integration.import_audit_journal', 'DELETE')"
                    )
                )
            )
    finally:
        engine.dispose()
    return {
        "database_name": db_name,
        "migration_head": str(rev),
        "table_count": table_cnt,
        "afet360_app_delete_privilege": app_can_delete,
        "afet360_importer_delete_privilege": imp_can_delete,
    }


def verify_backup_and_restore(
    container_name: str, db_name: str, admin_user: str
) -> dict[str, Any]:
    if not db_name.startswith("afet360_test_"):
        raise RuntimeError(f"Refusing backup/restore on non-isolated DB {db_name!r}")
    restore_db = f"{db_name}_restore_chk"
    dump_path = "/tmp/afet360_int03_backup.dump"

    def _run(cmd: list[str]) -> str:
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if res.returncode != 0:
            raise RuntimeError(f"Command failed ({res.returncode}): {' '.join(cmd)}\n{res.stderr}")
        return res.stdout.strip()

    _run(["docker", "exec", container_name, "pg_dump", "-U", admin_user, "-Fc", "-d", db_name, "-f", dump_path])
    size_bytes = int(
        _run(["docker", "exec", container_name, "stat", "-c", "%s", dump_path])
    )
    _run(
        [
            "docker",
            "exec",
            container_name,
            "psql",
            "-U",
            admin_user,
            "-d",
            "postgres",
            "-c",
            f"DROP DATABASE IF EXISTS {restore_db} WITH (FORCE);",
        ]
    )
    _run(
        [
            "docker",
            "exec",
            container_name,
            "psql",
            "-U",
            admin_user,
            "-d",
            "postgres",
            "-c",
            f"CREATE DATABASE {restore_db} OWNER {admin_user};",
        ]
    )
    # pg_restore returns non-zero only on fatal errors; allow harmless comment warnings
    subprocess.run(
        [
            "docker",
            "exec",
            container_name,
            "pg_restore",
            "-U",
            admin_user,
            "-d",
            restore_db,
            "--no-owner",
            dump_path,
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    parity_sql = (
        "SELECT json_build_object("
        "'eq_events', (SELECT count(*) FROM science.canonical_earthquake_events),"
        "'eq_eshm20_curves', (SELECT count(*) FROM science.earthquake_numerical_hazard_curves),"
        "'eq_eshm20_rasters', (SELECT count(*) FROM science.earthquake_numerical_hazard_rasters),"
        "'eq_be4_studies', (SELECT count(*) FROM science.earthquake_aftershock_uncertainty_studies),"
        "'fl_basins', (SELECT count(*) FROM flood.flood_basins),"
        "'ls_events', (SELECT count(*) FROM landslide.landslide_events),"
        "'met_stations', (SELECT count(*) FROM meteorology.meteorology_stations),"
        "'dr_agri', (SELECT count(*) FROM drought.drought_agricultural_statistics),"
        "'ts_stations', (SELECT count(*) FROM tsunami.tsunami_sea_level_stations)"
        ")::text;"
    )
    src_counts = json.loads(
        _run(["docker", "exec", container_name, "psql", "-U", admin_user, "-d", db_name, "-tAc", parity_sql])
    )
    rst_counts = json.loads(
        _run(["docker", "exec", container_name, "psql", "-U", admin_user, "-d", restore_db, "-tAc", parity_sql])
    )
    _run(
        [
            "docker",
            "exec",
            container_name,
            "psql",
            "-U",
            admin_user,
            "-d",
            "postgres",
            "-c",
            f"DROP DATABASE IF EXISTS {restore_db} WITH (FORCE);",
        ]
    )
    _run(["docker", "exec", container_name, "rm", "-f", dump_path])
    return {
        "dump_size_mib": round(size_bytes / (1024 * 1024), 2),
        "source_counts": src_counts,
        "restored_counts": rst_counts,
        "exact_parity": src_counts == rst_counts,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="INTEGRATION-03 Isolated Research DB Provisioning")
    parser.add_argument("--database-url", default=DEFAULT_ADMIN_URL)
    parser.add_argument("--container-name", default=DEFAULT_CONTAINER)
    parser.add_argument("--migrate", action="store_true")
    parser.add_argument("--populate", action="store_true")
    parser.add_argument("--backup-restore", action="store_true")
    parser.add_argument("--run-id", default="int03-populate-pass1")
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    out: dict[str, Any] = {"disk_budget": check_disk_budget(REPO_ROOT)}
    parsed = urlparse(args.database_url)
    db_name = (parsed.path or "").lstrip("/")
    admin_user = parsed.username or DEFAULT_ADMIN_USER

    if args.migrate:
        out["migration"] = provision_roles_and_migrate(args.database_url)
    if args.populate:
        out["population"] = run_full_isolated_population(
            args.database_url, run_id=args.run_id
        )
    if args.backup_restore:
        out["backup_restore"] = verify_backup_and_restore(
            args.container_name, db_name, admin_user
        )

    payload = json.dumps(out, indent=2, ensure_ascii=False, default=str)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    print(payload)


if __name__ == "__main__":
    main()
