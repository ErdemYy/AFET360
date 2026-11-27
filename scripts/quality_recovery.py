"""Restore local archives only into registered, disposable test databases."""

from hashlib import sha256
import json
import re
import secrets
import shutil
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from uuid import uuid4

from alembic import command
from psycopg import sql
from sqlalchemy import Connection, Engine, text
from sqlalchemy.orm import Session

from afet360_api.config import Settings
from afet360_api.operational.contracts import JobRequest, SyntheticPayload
from afet360_api.operational.providers import SyntheticAdapter
from afet360_api.operational.queue import JobQueue
from afet360_api.operational.runtime import create_worker_engine
from afet360_api.science.repository import ScientificRepository
from afet360_api.science.sources import DataSource

from .operations_test_db import isolated_database
from .science_db import database_engine, identity, migration_config
from .quality_security import Blocked, ROOT


REQUIRED_HEAD = "eq4_earthquake_seismicity_analytics"
PREVIOUS_HEAD = "0002_scientific_integrity"
ISOLATED = re.compile(r"afet360_test_[0-9a-f]{32}\Z")


def docker_prefix() -> list[str]:
    import sys

    return (
        ["docker", "--context", "desktop-linux"]
        if sys.platform == "win32"
        else ["docker"]
    )


def container_command(
    container: str, utility: str, args: list[str], input_bytes: bytes | None = None
) -> bytes:
    if not re.fullmatch(r"[a-f0-9]{12,64}", container):
        raise ValueError("Unexpected Docker container ID")
    command_line = [
        *docker_prefix(),
        "exec",
        "-i",
        "--user",
        "postgres",
        container,
        utility,
        *args,
    ]
    result = subprocess.run(
        command_line,
        input=input_bytes,
        stdin=subprocess.DEVNULL if input_bytes is None else None,
        capture_output=True,
        timeout=90,
        check=False,
    )
    if result.returncode:
        raise RuntimeError(f"{utility} failed in the AFET360 database container")
    return result.stdout


def fingerprint(
    connection: Connection,
    *,
    include_heartbeats: bool = False,
    exclude_weather_catalog: bool = False,
) -> dict[str, object]:
    connection.exec_driver_sql(
        "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
    )
    details = identity(connection)
    revision = connection.scalar(
        text("SELECT version_num FROM public.afet360_alembic_version")
    )
    table_rows: dict[str, object] = {}
    relations = connection.execute(
        text("""
        SELECT schemaname, tablename FROM pg_tables WHERE schemaname IN ('science','operational')
        ORDER BY 1,2
    """)
    )
    for schema, table in relations:
        # Worker registration timestamps and heartbeat legitimately change in the live runtime.
        if not include_heartbeats and (schema, table) == ("operational", "workers"):
            continue
        catalog_ids = {
            ("science", "data_sources"): (
                "bc37ae98-c736-5ec3-8b61-62113b53cd2a",
                "2e62e60e-7b25-5e8b-a7cc-9988f8a4b211",
                "9b44d11e-eb0f-4995-96db-1b1d9710bb45",
                "ec11fc75-e413-48c4-ad01-5620dcaf0baa",
                "c7e4f821-8b14-5c3a-9d12-4a8e9f2c1b01",
                "d9a2b614-3e71-5f4c-8a23-7b5c1d9e2a01",
                "e3a1f900-4b2c-5d1e-8f03-6a7b8c9d0e01",
            ),
            ("science", "source_datasets"): (
                "85c3b246-84ba-59f1-ac5c-462dac6af00a",
                "3a4d620a-1767-513f-8b3d-90910f3c6a01",
                "3a4d620a-1767-513f-8b3d-90910f3c6a02",
                "3a4d620a-1767-513f-8b3d-90910f3c6a03",
                "3a4d620a-1767-513f-8b3d-90910f3c6a04",
                "3a4d620a-1767-513f-8b3d-90910f3c6a05",
                "3a4d620a-1767-513f-8b3d-90910f3c6a06",
                "baa4535d-3182-45c3-b228-fd3acd1c0a66",
                "4700067d-4e11-40f2-8a4a-a581bfcfa945",
                "e6246065-1cc8-4ab2-a539-d34e44292d70",
                "c7e4f821-8b14-5c3a-9d12-4a8e9f2c1b02",
                "d9a2b614-3e71-5f4c-8a23-7b5c1d9e2a02",
                "e3a1f900-4b2c-5d1e-8f03-6a7b8c9d0e02",
            ),
        }
        added_ids = (
            catalog_ids.get((schema, table)) if exclude_weather_catalog else None
        )
        restrict = (
            sql.SQL(" WHERE id NOT IN ({})").format(
                sql.SQL(", ").join(
                    sql.SQL("{}::uuid").format(sql.Literal(i)) for i in added_ids
                )
            )
            if added_ids
            else sql.SQL("")
        )
        query = sql.SQL("""
            SELECT count(*), md5(coalesce(string_agg(row_text, '|' ORDER BY row_text), ''))
            FROM (SELECT to_jsonb(row_record)::text AS row_text FROM {} row_record{}) AS rows
        """).format(sql.Identifier(schema, table), restrict)
        table_rows[f"{schema}.{table}"] = list(
            connection.exec_driver_sql(query.as_string()).one()
        )
    return {"identity": details, "revision": revision, "rows": table_rows}


def catalog(connection: Connection) -> dict[str, object]:
    catalog = (
        connection.execute(
            text("""
        SELECT current_setting('server_version_num') AS postgres,
               postgis_lib_version() AS postgis,
               (SELECT version_num FROM public.afet360_alembic_version) AS head,
               (SELECT count(*) FROM pg_tables WHERE schemaname='science') AS science_tables,
               (SELECT count(*) FROM pg_views WHERE schemaname='science') AS science_views,
               (SELECT count(*) FROM pg_tables WHERE schemaname='operational') AS operational_tables,
               (SELECT count(*) FROM pg_views WHERE schemaname='operational') AS operational_views,
               (SELECT count(*) FROM pg_trigger WHERE NOT tgisinternal AND tgenabled='O'
                   AND tgrelid IN (SELECT oid FROM pg_class WHERE
                   relnamespace::regnamespace::text IN ('science','operational'))) AS enabled_triggers,
               (SELECT count(*) FROM pg_constraint WHERE NOT convalidated
                   AND connamespace::regnamespace::text IN ('science','operational')) AS unvalidated,
               has_table_privilege('afet360_app','science.research_predictions','INSERT') AS app_science_insert,
               NOT has_table_privilege('afet360_app','science.research_predictions','UPDATE') AS science_immutable,
               NOT has_table_privilege('afet360_ops_worker','science.research_predictions','INSERT')
                   AS worker_no_research_insert,
               EXISTS (SELECT 1 FROM pg_extension WHERE extname='postgis') AS extension_restored
    """)
        )
        .mappings()
        .one()
    )
    result = dict(catalog)
    if result["head"] == REQUIRED_HEAD:
        role = (
            connection.execute(
                text("""
            SELECT has_table_privilege('afet360_app','operational.job_status','SELECT') AS app_operational_read,
                   NOT has_table_privilege('afet360_app','operational.jobs','SELECT') AS app_no_payload,
                   has_table_privilege('afet360_ops_worker','operational.jobs','INSERT') AS worker_operational_insert,
                   NOT has_table_privilege('afet360_ops_worker','operational.jobs','DELETE') AS worker_no_delete,
                   has_table_privilege('afet360_ops_worker','science.weather_forecasts','INSERT')
                       AS worker_weather_insert,
                   NOT has_column_privilege('afet360_app','operational.weather_ingestions','raw_body','SELECT')
                       AS app_no_raw_weather,
                   has_table_privilege('afet360_ops_worker','science.observations','INSERT')
                       AS worker_observation_insert,
                   NOT has_column_privilege('afet360_app','operational.firms_ingestions','raw_body','SELECT')
                       AS app_no_raw_firms,
                   has_table_privilege('afet360_app','science.spatial_associations','SELECT')
                       AS app_spatial_read,
                   NOT has_table_privilege('afet360_app','science.spatial_associations','INSERT')
                       AS app_no_spatial_insert,
                   NOT has_table_privilege('afet360_ops_worker','science.spatial_associations','INSERT')
                       AS worker_no_spatial_insert
        """)
            )
            .mappings()
            .one()
        )
        result.update(role)
    return result


def restore(container: str, name: str, archive: bytes) -> float:
    if not ISOLATED.fullmatch(name) or not archive.startswith(b"PGDMP"):
        raise ValueError(
            "Restore requires a generated test DB and a PostgreSQL custom archive"
        )
    contents = container_command(container, "pg_restore", ["--list"], archive)
    if (
        b"TABLE science research_predictions" not in contents
        or b"TABLE public afet360_alembic_version" not in contents
    ):
        raise RuntimeError("Archive catalog is incomplete")
    started = monotonic()
    container_command(
        container,
        "pg_restore",
        [
            "--exit-on-error",
            "--single-transaction",
            "--no-owner",
            "--username=afet360_admin",
            "--dbname=" + name,
        ],
        archive,
    )
    return round(monotonic() - started, 3)


def get_snapshot(
    engine: Engine,
    *,
    include_heartbeats: bool = False,
    exclude_weather_catalog: bool = False,
) -> dict[str, object]:
    with engine.connect() as connection:
        return fingerprint(
            connection,
            include_heartbeats=include_heartbeats,
            exclude_weather_catalog=exclude_weather_catalog,
        )


def validate_schema(engine: Engine, head: str) -> dict[str, object]:
    with engine.connect() as connection:
        details = catalog(connection)
    expected = {
        "head": head,
        "science_tables": 41 if head == REQUIRED_HEAD else 18,
        "science_views": 1,
        "operational_tables": 11 if head == REQUIRED_HEAD else 0,
        "operational_views": 4 if head == REQUIRED_HEAD else 0,
        "enabled_triggers": 109 if head == REQUIRED_HEAD else 48,
        "unvalidated": 0,
        "app_science_insert": True,
        "science_immutable": True,
        "worker_no_research_insert": True,
        "extension_restored": True,
    }
    if head == REQUIRED_HEAD:
        expected.update(
            app_operational_read=True,
            app_no_payload=True,
            worker_operational_insert=True,
            worker_no_delete=True,
            worker_weather_insert=True,
            app_no_raw_weather=True,
            worker_observation_insert=True,
            app_no_raw_firms=True,
            app_spatial_read=True,
            app_no_spatial_insert=True,
            worker_no_spatial_insert=True,
        )
    if any(details[key] != value for key, value in expected.items()):
        raise RuntimeError("Restored catalog or role grants diverged")
    return details


def seed_fixture(owner: Engine, app: Engine) -> None:
    import asyncio

    with Session(owner) as session, session.begin():
        ScientificRepository(session).add_source(
            DataSource(
                id=uuid4(),
                key="restore-fixture",
                name="Synthetic restore fixture",
                provider="fixture",
                documentation_url="https://example.invalid/fixtures",
                retrieval_method="fixture",
            )
        )
    settings = Settings(
        _env_file=None,
        env="test",
        database_url=app.url.render_as_string(hide_password=False),
    )
    worker = create_worker_engine(settings)
    try:
        queue = JobQueue(worker)
        identity_key = uuid4()
        queue.register(identity_key, "WORKER")
        job_id = queue.enqueue(JobRequest(key=uuid4().hex, payload=SyntheticPayload()))
        claim = queue.claim(identity_key)
        if claim is None or claim.context.job_id != job_id:
            raise RuntimeError("Could not seed an isolated operational result")
        result = asyncio.run(
            SyntheticAdapter().fetch(SyntheticPayload(), claim.context)
        )
        queue.complete(claim.context, result=result)
        queue.heartbeat(identity_key, stopped=True)
    finally:
        worker.dispose()


def fresh_role_bootstrap(existing: str) -> bool:
    """Prove role creation in a disposable tmpfs-backed cluster with no network."""
    image = subprocess.check_output(
        [*docker_prefix(), "inspect", "--format={{.Config.Image}}", existing],
        cwd=ROOT,
        timeout=15,
        text=True,
    ).strip()
    if not re.fullmatch(r"postgis/postgis:17-3\.6@sha256:[a-f0-9]{64}", image):
        raise RuntimeError("Role rehearsal requires the pinned PostGIS image")
    with TemporaryDirectory(prefix="phase-1d-role-", dir=ROOT / ".local") as directory:
        temp = ROOT.joinpath(directory)
        admin, app = temp / "admin", temp / "app"
        for path in (admin, app):
            path.write_text(secrets.token_hex(32), encoding="ascii")
        role_script = ROOT / "infrastructure/docker/20-afet360-role.sh"
        name = "afet360-qa-role-" + uuid4().hex
        flags = [
            *docker_prefix(),
            "run",
            "--detach",
            "--rm",
            "--name",
            name,
            "--network=none",
            "--tmpfs",
            "/var/lib/postgresql/data:rw,size=256m",
            "--memory=512m",
            "--cpus=1",
            "--env=POSTGRES_USER=afet360_admin",
            "--env=POSTGRES_DB=afet360",
            "--env=POSTGRES_PASSWORD_FILE=/run/secrets/db_admin_password",
        ]
        for source, target in (
            (admin, "/run/secrets/db_admin_password"),
            (app, "/run/secrets/db_app_password"),
            (role_script, "/docker-entrypoint-initdb.d/20-afet360-role.sh"),
        ):
            flags.extend(
                ["--mount", f"type=bind,source={source},target={target},readonly"]
            )
        result = subprocess.run(
            [*flags, image], cwd=ROOT, capture_output=True, timeout=30, check=False
        )
        if result.returncode:
            raise Blocked("Disposable role bootstrap container could not start")
        container = result.stdout.decode().strip()
        try:
            deadline = monotonic() + 35
            while monotonic() < deadline:
                try:
                    container_command(
                        container,
                        "pg_isready",
                        ["-h", "127.0.0.1", "-U", "afet360_admin"],
                    )
                    break
                except RuntimeError:
                    sleep(0.5)
            else:
                raise RuntimeError("Disposable role bootstrap did not become healthy")
            common = [
                "-U",
                "afet360_admin",
                "-d",
                "afet360",
                "-v",
                "ON_ERROR_STOP=1",
                "-At",
            ]
            ddl = (
                ROOT / "infrastructure/alembic/versions/0003_operational.sql"
            ).read_bytes()
            container_command(container, "psql", common, ddl)
            sql_check = """
                SELECT postgis_lib_version() IS NOT NULL
                AND EXISTS (SELECT 1 FROM pg_roles WHERE rolname='afet360_app' AND rolcanlogin AND NOT rolsuper)
                AND EXISTS (SELECT 1 FROM pg_roles WHERE rolname='afet360_ops_worker' AND NOT rolcanlogin
                            AND NOT rolsuper AND NOT rolcreatedb)
                AND has_table_privilege('afet360_app','operational.job_status','SELECT')
                AND NOT has_table_privilege('afet360_app','operational.jobs','SELECT');
            """
            if (
                container_command(container, "psql", [*common, "-c", sql_check]).strip()
                != b"t"
            ):
                raise RuntimeError(
                    "Fresh database role bootstrap failed privilege checks"
                )
            return True
        finally:
            subprocess.run(
                [*docker_prefix(), "stop", "--time", "5", container],
                cwd=ROOT,
                capture_output=True,
                timeout=20,
                check=True,
            )


def recovery() -> dict[str, object]:
    if shutil.disk_usage(ROOT).free < 64 * 1024 * 1024:
        raise Blocked("Insufficient disk space for disposable restore")
    command_line = [
        *docker_prefix(),
        "compose",
        "ps",
        "--status",
        "running",
        "-q",
        "db",
    ]
    try:
        container = subprocess.check_output(
            command_line, cwd=ROOT, timeout=15, text=True
        ).strip()
    except (OSError, subprocess.SubprocessError) as exc:
        raise Blocked("AFET360 Docker service unavailable") from exc
    if not container:
        raise Blocked("AFET360 Docker service unavailable")

    dump_version = (
        container_command(container, "pg_dump", ["--version"]).decode().strip()
    )
    restore_version = (
        container_command(container, "pg_restore", ["--version"]).decode().strip()
    )
    free = (
        container_command(container, "df", ["-Pk", "/var/lib/postgresql/data"])
        .decode()
        .splitlines()[-1]
    )
    if int(free.split()[3]) < 64 * 1024:
        raise Blocked("Insufficient container disk space for disposable restore")
    host = database_engine(owner=True)
    try:
        before = get_snapshot(host)
        before_catalog = validate_schema(host, REQUIRED_HEAD)
        postgres_major = int(str(before_catalog["postgres"])) // 10_000
        expected = rf"\(PostgreSQL\) {postgres_major}\."
        if not all(
            re.search(expected, version) for version in (dump_version, restore_version)
        ):
            raise RuntimeError("Backup client major version differs from PostgreSQL")
        archive_path = ROOT / ".local/phase-1c-pre-migration.dump"
        historical: dict[str, object] = {
            "status": "NOT_RUN",
            "reason": "Historical local archive unavailable",
        }
        if archive_path.is_file():
            if archive_path.stat().st_size > 16 * 1024 * 1024:
                raise Blocked("Historical archive exceeds the rehearsal size budget")
            old = archive_path.read_bytes()
            with isolated_database(migrate=False) as (name, restored, _):
                seconds = restore(container, name, old)
                details = validate_schema(restored, PREVIOUS_HEAD)
                historical_rows = get_snapshot(restored)["rows"]
                with restored.begin() as connection:
                    command.upgrade(migration_config(connection, name), "head")
                validate_schema(restored, REQUIRED_HEAD)
                after_upgrade = get_snapshot(restored, exclude_weather_catalog=True)[
                    "rows"
                ]
                if (
                    not isinstance(historical_rows, dict)
                    or not isinstance(after_upgrade, dict)
                    or any(
                        after_upgrade.get(key) != value
                        for key, value in historical_rows.items()
                    )
                ):
                    raise RuntimeError(
                        "Historical scientific rows changed on isolated upgrade"
                    )
            if sha256(old).digest() != sha256(archive_path.read_bytes()).digest():
                raise RuntimeError("Historical archive changed during rehearsal")
            historical = {
                "status": "PASS",
                "seconds": seconds,
                "sha256": sha256(old).hexdigest(),
                "bytes": len(old),
                "catalog": details,
                "upgraded_isolated_database": True,
            }
        with isolated_database() as (source_name, source, app):
            seed_fixture(source, app)
            expected_rows = get_snapshot(source, include_heartbeats=True)["rows"]
            expected_catalog = validate_schema(source, REQUIRED_HEAD)
            archive = container_command(
                container,
                "pg_dump",
                [
                    "--format=custom",
                    "--username=afet360_admin",
                    "--dbname=" + source_name,
                ],
            )
            with isolated_database(migrate=False) as (target_name, restored, _):
                seconds = restore(container, target_name, archive)
                if (
                    get_snapshot(restored, include_heartbeats=True)["rows"]
                    != expected_rows
                ):
                    raise RuntimeError("Restored rows differ from the seeded source")
                if validate_schema(restored, REQUIRED_HEAD) != expected_catalog:
                    raise RuntimeError(
                        "Restored catalog differs from the seeded source"
                    )
                with restored.begin() as connection:
                    command.check(migration_config(connection, target_name))
        bootstrap = fresh_role_bootstrap(container)
        after = get_snapshot(host)
        if before != after or before_catalog != validate_schema(host, REQUIRED_HEAD):
            raise RuntimeError("Development database fingerprint changed")
        return {
            "historical": historical,
            "fixture": {
                "status": "PASS",
                "seconds": seconds,
                "bytes": len(archive),
                "catalog": expected_catalog,
                "rows_equal": True,
            },
            "development_fingerprint_equal": True,
            "cluster_roles_in_archive": False,
            "fresh_container_role_bootstrap": bootstrap,
            "pg_dump": dump_version,
            "pg_restore": restore_version,
        }
    finally:
        host.dispose()


if __name__ == "__main__":
    print(json.dumps(recovery()))
