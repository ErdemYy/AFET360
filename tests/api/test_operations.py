import asyncio
import json
import logging
import sys
from datetime import UTC, datetime, timedelta, timezone
from uuid import uuid4

import httpx
import pytest
from pydantic import ValidationError

from afet360_api.config import Settings
from afet360_api.logging_setup import JsonFormatter
from afet360_api.main import create_app
from afet360_api.operational.contracts import (
    ErrorClass, JobError, JobExecutionContext, JobRequest, JobType, SyntheticPayload, retry_delay,
)
from afet360_api.operational.providers import ProviderConfiguration, ProviderMetadata, SyntheticAdapter, handlers
from afet360_api.operational.queue import Claim, next_schedule_slot
from afet360_api.operational.runtime import event, invoke


def test_request_digest_is_typed_and_timezone_invariant():
    moment = datetime(2026, 11, 24, tzinfo=UTC)
    job = JobRequest(key="fixture", payload=SyntheticPayload(), available_at=moment)
    equivalent = JobRequest(
        key="other", payload=SyntheticPayload(), available_at=moment.astimezone(timezone(timedelta(hours=3))),
    )
    assert job.digest() == equivalent.digest()
    assert job.digest() != JobRequest(key="fixture", payload=SyntheticPayload(), timeout_seconds=12).digest()


@pytest.mark.parametrize("payload", [{"secret": "not-accepted"}, {"delay_ms": "10"}, {"delay_ms": 30_001},
                                     {"scenario": "execute-anything"}])
def test_payload_rejects_unknown_or_excessive_input(payload):
    with pytest.raises(ValidationError):
        SyntheticPayload.model_validate(payload)


def test_retry_saturates_and_honors_retry_after():
    assert retry_delay(1, 0) == 1
    assert retry_delay(2, 1) == 2.5
    assert retry_delay(3, 0, 20) == 20
    assert retry_delay(9, 0, 1000) == 60


def test_schedule_coalesces_elapsed_slots_in_utc():
    due = datetime(2026, 11, 24, tzinfo=UTC)
    assert next_schedule_slot(due, due + timedelta(seconds=77), 10) == (
        due + timedelta(seconds=70), due + timedelta(seconds=80),
    )
    with pytest.raises(ValueError):
        next_schedule_slot(due, due - timedelta(seconds=1), 10)


def context():
    return JobExecutionContext(uuid4(), uuid4(), uuid4(), uuid4(), 1, datetime.now(UTC), 1)


def test_handler_allowlist_and_validation():
    assert not handlers("development", False)
    assert not handlers("production", True)
    registry = handlers("test", True)
    with pytest.raises(JobError) as exc:
        asyncio.run(invoke(Claim(context(), "custom", {}, 1), registry))
    assert exc.value.category is ErrorClass.VALIDATION_ERROR
    with pytest.raises(JobError) as disabled:
        asyncio.run(invoke(Claim(context(), JobType.SYNTHETIC_PROBE, {}, 1), {}))
    assert disabled.value.category is ErrorClass.CONFIGURATION_ERROR


def test_synthetic_contract_and_sanitized_errors():
    adapter = SyntheticAdapter()
    with pytest.raises(ValueError, match="do not accept credentials"):
        adapter.validate_configuration(ProviderConfiguration(credentials_configured=True))
    result = asyncio.run(adapter.fetch(SyntheticPayload(), context()))
    assert result.origin == result.quality == "SYNTHETIC"
    with pytest.raises(ValidationError):
        ProviderMetadata.model_validate({**result.model_dump(), "quality": "VERIFIED"})
    with pytest.raises(JobError) as err:
        asyncio.run(adapter.fetch(SyntheticPayload(scenario="rate_limited"), context()))
    assert err.value.category is ErrorClass.RATE_LIMITED and err.value.retry_after == 2


def test_json_log_excludes_payload_and_exception_text(caplog):
    job = context()
    with caplog.at_level(logging.INFO):
        event("job_failed", kind="WORKER", worker=job.worker_id, context=job,
              classification=ErrorClass.PERMANENT)
    record = caplog.records[-1]
    record.exc_info = (ValueError, ValueError("credential-should-not-escape"), None)
    serialized = JsonFormatter().format(record)
    data = json.loads(serialized)
    assert data["error_class"] == "PERMANENT"
    assert data["correlation_id"] == str(job.correlation_id)
    assert data["job_id"] == str(job.job_id)
    assert str(job.lease_token) not in serialized and "credential" not in serialized

def test_operational_error_masks_connection_details():
    async def check():
        settings = Settings(
            _env_file=None, env="test", readiness_timeout=0.3,
            database_url="postgresql+psycopg://test:synthetic-only@127.0.0.1:1/test",
        )
        app = create_app(settings)
        async with app.router.lifespan_context(app), httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1"
        ) as client:
            response = await client.get("/api/v1/operations")
            assert response.status_code == 503
            assert response.json() == {"detail": "Operational data unavailable"}
            assert "synthetic-only" not in response.text
            assert (await client.get("/health/live")).status_code == 200

    loop_factory = asyncio.SelectorEventLoop if sys.platform == "win32" else None
    asyncio.run(check(), loop_factory=loop_factory)
