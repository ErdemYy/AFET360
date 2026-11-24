import asyncio
import json
from contextlib import asynccontextmanager
from datetime import datetime
from typing import cast

import pytest
from fastapi.testclient import TestClient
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


@pytest.fixture
def client(settings):
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def test_import_without_settings():
    from afet360_api import main
    assert callable(main.create_app)


@pytest.mark.parametrize("overrides", [
    {"env": "production"},
    {"cors_origins": ["*"]},
    {"api_host": "0.0.0.0"},
    {"database_url": "postgresql+psycopg://test:synthetic-only@10.0.0.1/test"},
    {"database_url": SYNTHETIC_TEST_URL + "?hostaddr=10.0.0.1"},
])
def test_invalid_settings_keep_input_hidden(overrides):
    arguments = {"_env_file": None, "database_url": SYNTHETIC_TEST_URL, **overrides}
    with pytest.raises(ValidationError) as caught:
        Settings(**arguments)
    assert "synthetic-only" not in str(caught.value)


def test_liveness_independent_of_postgres(client):
    assert client.get("/health/live").json() == {"status": "AVAILABLE"}


def test_unavailable_readiness_has_no_dsn(client):
    response = client.get("/health/ready")
    assert response.status_code == 503
    assert Readiness.model_validate(response.json()).model_dump() == {
        "status": "DEGRADED", "postgres": "UNAVAILABLE", "postgis": "NOT_CHECKED",
    }
    assert "synthetic-only" not in response.text and "127.0.0.1" not in response.text


def test_api_response_schema(client):
    response = client.get("/api/v1/system/info")
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"name", "version", "api_version", "environment", "checked_at"}
    assert body["name"] == "AFET360" and body["api_version"] == "v1"
    assert datetime.fromisoformat(body["checked_at"]).utcoffset().total_seconds() == 0
    assert client.get("/docs").status_code == 404
    openapi = client.get("/openapi.json").json()
    assert "503" in openapi["paths"]["/health/ready"]["get"]["responses"]


def test_capabilities_are_truthful(client):
    response = client.get("/api/v1/system/capabilities")
    assert response.status_code == 200
    statuses = {item["id"]: item["status"] for item in response.json()}
    assert statuses["live_data_sources"] == "DISABLED"
    assert sum(value == "NOT_IMPLEMENTED" for value in statuses.values()) == 5
    assert {key for key, value in statuses.items() if value == "AVAILABLE"} == {"system_diagnostics"}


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


@pytest.mark.parametrize(("scenario", "expected"), [
    ("ok", ("AVAILABLE", "AVAILABLE", "AVAILABLE")),
    ("postgis", ("DEGRADED", "AVAILABLE", "UNAVAILABLE")),
    ("timeout", ("DEGRADED", "UNAVAILABLE", "NOT_CHECKED")),
])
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

    with TestClient(app) as client:
        response = client.get("/test-error")
    assert response.status_code == 500
    assert json.loads(response.text) == {"detail": "Internal service error"}
