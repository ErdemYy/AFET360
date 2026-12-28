"""TSUNAMI-1: Disposable Isolated PostGIS QA (Migration, Downgrade, SELECT-only, Idempotent Import,
Rollback Atomicity & Live 25-GET Populated API Verification).

Uses a disposable `--rm` PostGIS container on an ephemeral port (`55439`) with database
`afet360_test_ts1`. Zero contact with any persistent user database.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
import subprocess
import sys
import time
from typing import Any

from alembic import command
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import create_async_engine

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))
sys.path.insert(0, str(ROOT))

from afet360_api.config import Settings  # noqa: E402
from afet360_api.main import create_app  # noqa: E402
from afet360_api.operational.routes import operational_connection  # noqa: E402
from scripts.science_db import migration_config  # noqa: E402
from scripts.tsunami_ts1_import_isolated import (  # noqa: E402
    import_ts1_artifacts_to_isolated_db,
)

CONTAINER_NAME = "afet360_ts1_isolated_qa"
HOST_PORT = 55439
DB_NAME = "afet360_test_ts1"
ART_DIR = ROOT / ".local" / "research" / "tsunami" / "ts1" / "artifacts"


def _docker(*args: str) -> subprocess.CompletedProcess[str]:
    cmd = ["docker", "--context", "desktop-linux", *args]
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def main() -> None:
    t0 = time.perf_counter()
    _docker("rm", "-f", CONTAINER_NAME)
    res = _docker(
        "run",
        "-d",
        "--rm",
        "--name",
        CONTAINER_NAME,
        "-e",
        "POSTGRES_USER=postgres",
        "-e",
        "POSTGRES_PASSWORD=ts1_isolated_pass",
        "-e",
        f"POSTGRES_DB={DB_NAME}",
        "-p",
        f"127.0.0.1:{HOST_PORT}:5432",
        "postgis/postgis:17-3.6",
    )
    if res.returncode != 0:
        raise RuntimeError(f"Failed to start PostGIS container: {res.stderr}")

    admin_url = f"postgresql+psycopg://postgres:ts1_isolated_pass@127.0.0.1:{HOST_PORT}/{DB_NAME}"
    app_url = (
        f"postgresql+psycopg://afet360_app:ts1_app_pass@127.0.0.1:{HOST_PORT}/{DB_NAME}"
    )

    try:
        # Wait for PostGIS ready
        engine = create_engine(admin_url, pool_pre_ping=True)
        for _ in range(40):
            try:
                with engine.connect() as conn:
                    conn.execute(text("SELECT 1"))
                    break
            except Exception:
                time.sleep(0.75)
        else:
            raise RuntimeError("PostGIS container did not become ready in time")

        with engine.begin() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
            conn.execute(
                text(
                    "DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_app') "
                    "THEN CREATE ROLE afet360_app LOGIN PASSWORD 'ts1_app_pass'; END IF; END $$;"
                )
            )
            # Create alembic version table stamped at av_0009_model_verification so we test the exact tsunami chain
            conn.execute(
                text(
                    "CREATE TABLE IF NOT EXISTS public.afet360_alembic_version "
                    "(version_num VARCHAR(32) NOT NULL PRIMARY KEY)"
                )
            )
            conn.execute(
                text(
                    "INSERT INTO public.afet360_alembic_version (version_num) "
                    "VALUES ('av_0009_model_verification') ON CONFLICT DO NOTHING"
                )
            )

        with engine.connect() as conn:
            cfg = migration_config(conn, isolated_database=DB_NAME)
            # 1. Upgrade ts_0001 -> ts_0002 -> ts_0003
            command.upgrade(cfg, "ts_0003_ts1_coastal_bathymetry")
            # 2. Downgrade ts_0003 -> ts_0002 -> ts_0001 and re-upgrade to ts_0003
            command.downgrade(cfg, "ts_0002_ts0r_hardening")
            command.downgrade(cfg, "ts_0001_foundation")
            command.upgrade(cfg, "ts_0003_ts1_coastal_bathymetry")
            conn.commit()

        with engine.connect() as conn:
            table_count = conn.scalar(
                text("SELECT COUNT(*) FROM pg_tables WHERE schemaname = 'tsunami'")
            )
            bytea_count = conn.scalar(
                text(
                    "SELECT COUNT(*) FROM information_schema.columns "
                    "WHERE table_schema = 'tsunami' AND data_type = 'bytea'"
                )
            )
            gist_count = conn.scalar(
                text(
                    "SELECT COUNT(*) FROM pg_indexes "
                    "WHERE schemaname = 'tsunami' AND indexdef ILIKE '%USING gist%'"
                )
            )
            assert table_count == 24, f"Expected 24 tsunami tables, got {table_count}"
            assert bytea_count == 0, f"Expected 0 BYTEA columns, got {bytea_count}"
            assert gist_count == 3, f"Expected 3 GiST indices, got {gist_count}"

        # 3. Atomic rollback check
        try:
            with engine.begin() as conn:
                conn.execute(
                    text(
                        "INSERT INTO tsunami.tsunami_coastal_profiles "
                        "(profile_id, province_code, marine_system_id, vertical_datum, transect_length_km, source_provenance) "
                        "VALUES ('rollback_test', 'TR-34', 'marmara_sea', 'UNKNOWN', 1.0, 'test')"
                    )
                )
                raise RuntimeError("Simulated rollback")
        except RuntimeError:
            pass
        with engine.connect() as conn:
            assert (
                conn.scalar(
                    text("SELECT COUNT(*) FROM tsunami.tsunami_coastal_profiles")
                )
                == 0
            )

        # 4. Idempotent real TSUNAMI-1 artifact import (twice!)
        with engine.begin() as conn:
            counts_1 = import_ts1_artifacts_to_isolated_db(conn, ART_DIR)
        with engine.begin() as conn:
            counts_2 = import_ts1_artifacts_to_isolated_db(conn, ART_DIR)
        assert counts_1 == counts_2, f"Idempotency mismatch: {counts_1} != {counts_2}"

        # 5. afet360_app SELECT-only privilege verification
        app_sync_engine = create_engine(app_url)
        with app_sync_engine.connect() as aconn:
            assert (
                aconn.scalar(
                    text(
                        "SELECT COUNT(*) FROM tsunami.tsunami_province_coastline_links"
                    )
                )
                == 81
            )
            write_blocked = False
            try:
                aconn.execute(
                    text(
                        "INSERT INTO tsunami.tsunami_coastal_profiles "
                        "(profile_id, province_code, marine_system_id, vertical_datum, transect_length_km, source_provenance) "
                        "VALUES ('blocked_write', 'TR-34', 'marmara_sea', 'UNKNOWN', 1.0, 'test')"
                    )
                )
                aconn.commit()
            except Exception:
                write_blocked = True
                aconn.rollback()
            assert write_blocked is True, "afet360_app MUST NOT have INSERT privileges!"
        app_sync_engine.dispose()

        # 6. Live FastAPI TestClient across all 25 GET endpoints against populated isolated PostGIS
        if sys.platform == "win32":
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

        settings = Settings.model_validate(
            {
                "env": "development",
                "database_url": SecretStr(app_url),
                "cors_origins": ["http://127.0.0.1:3000"],
            }
        )
        app = create_app(settings)

        async def _dep() -> Any:
            aeng = create_async_engine(app_url)
            try:
                async with aeng.connect() as conn:
                    yield conn
            finally:
                await aeng.dispose()

        app.dependency_overrides[operational_connection] = _dep

        api_results: dict[str, dict[str, Any]] = {}
        with TestClient(
            app, base_url="http://127.0.0.1", raise_server_exceptions=True
        ) as client:
            schema = client.get("/openapi.json").json()
            tsunami_paths = sorted(
                p for p in schema["paths"] if p.startswith("/api/v1/tsunami/")
            )
            assert len(tsunami_paths) == 25, (
                f"Expected 25 GET routes, got {len(tsunami_paths)}"
            )
            for p in tsunami_paths:
                r = client.get(p)
                assert r.status_code == 200, (
                    f"{p} returned {r.status_code}: {r.text[:200]}"
                )
                body = r.json()
                api_results[p] = {
                    "status_code": r.status_code,
                    "database_status": body.get("database_status"),
                    "total_count": body.get("total_count"),
                }

            # Geometry bbox & simplify test on populated PostGIS
            r_seg = client.get(
                "/api/v1/tsunami/coastal-segments?bbox=28.0,40.0,30.0,41.5&include_geometry=true&simplify=0.005&limit=20"
            )
            assert r_seg.status_code == 200
            assert len(r_seg.json()["items"]) >= 1
            r_ms = client.get(
                "/api/v1/tsunami/marine-systems?include_geometry=true&simplify=0.01"
            )
            assert r_ms.status_code == 200
            assert len(r_ms.json()["items"]) == 7

        engine.dispose()

        report = {
            "status": "PASS",
            "isolated_database": DB_NAME,
            "elapsed_seconds": round(time.perf_counter() - t0, 2),
            "tsunami_tables": table_count,
            "bytea_columns": bytea_count,
            "gist_indices": gist_count,
            "upgrade_downgrade_reupgrade": "PASS",
            "rollback_atomicity": "PASS",
            "idempotent_import": "PASS",
            "afet360_app_select_only": "PASS",
            "imported_row_counts": counts_1,
            "openapi_get_count": 25,
            "populated_endpoints_count": sum(
                1
                for v in api_results.values()
                if v["database_status"] == "CONNECTED_POPULATED"
            ),
            "empty_endpoints_count": sum(
                1
                for v in api_results.values()
                if v["database_status"] == "CONNECTED_EMPTY"
            ),
            "api_results": api_results,
        }
        out = ART_DIR / "ts1_isolated_postgis_qa_results.json"
        out.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(
            "ISOLATED POSTGIS QA PASS:",
            json.dumps({k: v for k, v in report.items() if k != "api_results"}),
        )
    finally:
        _docker("rm", "-f", CONTAINER_NAME)


if __name__ == "__main__":
    main()
