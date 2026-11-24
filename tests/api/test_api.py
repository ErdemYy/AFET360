import asyncio
import json
import sys
from contextlib import asynccontextmanager
from datetime import datetime
from typing import cast

import httpx
import pytest
from pydantic import ValidationError
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncEngine

from afet360_api.config import Settings
from afet360_api.database import probe
from afet360_api.main import create_app
from afet360_api.schemas import Readiness

SYNTHETIC_TEST_URL = "postgresql+psycopg://test:synthetic-only@127.0.0.1:1/test"


@pytest.fixture
def settings():
    return Settings(env="test", database_url=SYNTHETIC_TEST_URL, readiness_timeout=0.2)


def request(app, path, **kwargs):
    async def send():
        async with (
            app.router.lifespan_context(app),
            httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1"
            ) as client,
        ):
            return await client.get(path, **kwargs)

    loop_factory = asyncio.SelectorEventLoop if sys.platform == "win32" else None
    return asyncio.run(send(), loop_factory=loop_factory)


@pytest.fixture
def get(settings):
    app = create_app(settings)
    return lambda path, **kwargs: request(app, path, **kwargs)


def test_import_without_settings():
    from afet360_api import main

    assert callable(main.create_app)


@pytest.mark.parametrize(
    "overrides",
    [
        {"env": "production"},
        {"cors_origins": ["*"]},
        {"api_host": "0.0.0.0"},
        {"database_url": "postgresql+psycopg://test:synthetic-only@10.0.0.1/test"},
        {"database_url": SYNTHETIC_TEST_URL + "?hostaddr=10.0.0.1"},
    ],
)
def test_invalid_settings_keep_input_hidden(overrides):
    arguments = {"_env_file": None, "database_url": SYNTHETIC_TEST_URL, **overrides}
    with pytest.raises(ValidationError) as caught:
        Settings(**arguments)
    assert "synthetic-only" not in str(caught.value)


def test_liveness_independent_of_postgres(get):
    assert get("/health/live").json() == {"status": "AVAILABLE"}


def test_unavailable_readiness_has_no_dsn(get):
    response = get("/health/ready")
    assert response.status_code == 503
    assert Readiness.model_validate(response.json()).model_dump() == {
        "status": "DEGRADED",
        "postgres": "UNAVAILABLE",
        "postgis": "NOT_CHECKED",
    }
    assert "synthetic-only" not in response.text and "127.0.0.1" not in response.text


def test_api_response_schema(get):
    response = get("/api/v1/system/info")
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"name", "version", "api_version", "environment", "checked_at"}
    assert body["name"] == "AFET360" and body["api_version"] == "v1"
    assert datetime.fromisoformat(body["checked_at"]).utcoffset().total_seconds() == 0
    assert get("/docs").status_code == 404
    openapi = get("/openapi.json").json()
    assert "503" in openapi["paths"]["/health/ready"]["get"]["responses"]


def test_capabilities_are_truthful(get):
    response = get("/api/v1/system/capabilities")
    assert response.status_code == 200
    statuses = {item["id"]: item["status"] for item in response.json()}
    assert statuses["live_data_sources"] == "DISABLED"
    assert sum(value == "NOT_IMPLEMENTED" for value in statuses.values()) == 5
    assert {key for key, value in statuses.items() if value == "AVAILABLE"} == {
        "system_diagnostics"
    }


class TestConnection:
    __test__ = False

    def __init__(self, failure):
        self.failure = failure
        self.calls = 0

    async def execute(self, statement):
        self.calls += 1
        if self.failure == "timeout":
            await asyncio.sleep(1)
        if self.failure == "postgis" and self.calls == 2:
            raise OperationalError(str(statement), {}, Exception("sensitive detail"))


@pytest.mark.parametrize(
    ("scenario", "expected"),
    [
        ("ok", ("AVAILABLE", "AVAILABLE", "AVAILABLE")),
        ("postgis", ("DEGRADED", "AVAILABLE", "UNAVAILABLE")),
        ("timeout", ("DEGRADED", "UNAVAILABLE", "NOT_CHECKED")),
    ],
)
def test_probe_timeout_and_postgis_failure(scenario, expected, caplog):
    connection = TestConnection(scenario)

    class TestEngine:
        @asynccontextmanager
        async def connect(self):
            yield connection

    result = asyncio.run(probe(cast(AsyncEngine, TestEngine()), 0.05))
    assert (result.status, result.postgres, result.postgis) == expected
    assert "sensitive detail" not in caplog.text


def test_generic_error_masking(settings):
    app = create_app(settings)

    @app.get("/test-error")
    async def test_error():
        raise RuntimeError("synthetic sensitive value")

    response = request(app, "/test-error")
    assert response.status_code == 500
    assert json.loads(response.text) == {"detail": "Internal service error"}


@pytest.mark.parametrize("host", ["127.0.0.1:8000", "localhost:8000", "[::1]:8000"])
def test_trusted_local_hosts(get, host):
    assert get("/health/live", headers={"Host": host}).status_code == 200


def test_unknown_host_and_read_only_body_rejected(get):
    assert get("/health/live", headers={"Host": "example.invalid"}).status_code == 400
    response = get("/health/live", headers={"Content-Length": "1024"})
    assert response.status_code == 413
    assert response.json() == {"detail": "Request body not allowed"}
