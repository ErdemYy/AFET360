import asyncio
import json
import logging
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime
import ssl
from uuid import uuid4

import httpx
import pytest
from pydantic import ValidationError

from afet360_api.config import Settings
from afet360_api.operational.probe_contracts import (
    AccessState,
    ProbeError,
    ProbeEvidence,
    ProbeName,
)
from afet360_api.operational.probe_targets import (
    ProbeFailure,
    WEATHER_UNITS,
    check_target,
    endpoint,
)
from afet360_api.operational.provider_http import (
    ProviderHttpClient,
    default_transport,
    retry_after_seconds,
)
from afet360_api.operational.readiness import readiness


def settings(**overrides):
    return Settings(
        _env_file=None,
        env="test",
        database_url="postgresql+psycopg://fixture:fixture@127.0.0.1:1/test",
        **overrides,
    )


def weather():
    start = datetime(2026, 11, 24)
    return {
        "utc_offset_seconds": 0,
        "timezone": "GMT",
        "hourly_units": WEATHER_UNITS | {"time": "iso8601"},
        "hourly": {
            "time": [(start + timedelta(hours=i)).isoformat() for i in range(24)],
            **{k: [1] * 24 for k in WEATHER_UNITS},
        },
    }


async def public(_host):
    return ["1.1.1.1"]


def streamed(content, status=200, media="application/json", **headers):
    body = json.dumps(content).encode() if not isinstance(content, bytes) else content
    return httpx.Response(
        status,
        headers={"Content-Type": media, **headers},
        stream=httpx.ByteStream(body),
    )


def run(handler, *, name=ProbeName.OPEN_METEO, cfg=None, resolver=public, **kwargs):
    async def invoke():
        async with ProviderHttpClient(
            resolver=resolver, transport=httpx.MockTransport(handler), **kwargs
        ) as client:
            return await client.probe(name, cfg or settings())

    return asyncio.run(invoke())


def test_bounded_verified_weather_retains_only_evidence():
    def handler(request):
        assert request.url.host == "1.1.1.1"
        assert (
            request.headers["host"]
            == request.extensions["sni_hostname"]
            == "api.open-meteo.com"
        )
        assert request.url.params["forecast_days"] == "1"
        assert request.url.params["timezone"] == "UTC"
        assert request.headers["Accept-Encoding"] == "identity"
        return streamed(weather())

    data = run(handler)
    assert data.state == AccessState.ACCESS_VERIFIED
    assert (
        data.record_count == 24
        and data.response_bytes > 100
        and data.checked_at.utcoffset().total_seconds() == 0
    )
    serialized = data.model_dump_json()
    assert (
        "wind_speed" not in serialized
        and "published_at" not in serialized
        and "hourly" not in serialized
    )


def test_firms_missing_or_invalid_credentials_do_not_send_network(monkeypatch):
    for name in ("AFET360_NASA_FIRMS_MAP_KEY", "NASA_FIRMS_MAP_KEY"):
        monkeypatch.delenv(name, raising=False)
    for cfg in (settings(), settings(AFET360_NASA_FIRMS_MAP_KEY="invalid/test")):
        data = run(
            lambda _: pytest.fail("HTTP attempted without a valid key"),
            name=ProbeName.NASA_FIRMS,
            cfg=cfg,
        )
        assert data.state == AccessState.AUTH_REQUIRED and data.attempts == 0
        assert readiness("nasa_firms", cfg, None).credential_configured is False


def test_firms_credentials_never_appear_in_safe_error_or_log(caplog):
    token = "Z" * 32
    cfg = settings(AFET360_NASA_FIRMS_MAP_KEY=token)
    request_paths = []

    def handler(request):
        request_paths.append(request.url.path)
        return streamed({"error": token}, status=401)

    with caplog.at_level(logging.INFO):
        result = run(handler, name=ProbeName.NASA_FIRMS, cfg=cfg)
    assert token in request_paths[0]
    assert token not in caplog.text and token not in result.model_dump_json()
    assert result.error == ProbeError.HTTP_AUTH and result.attempts == 1


@pytest.mark.parametrize(
    ("status", "error", "state"),
    [
        (401, ProbeError.HTTP_AUTH, AccessState.AUTH_REQUIRED),
        (403, ProbeError.HTTP_FORBIDDEN, AccessState.ACCESS_BLOCKED),
        (302, ProbeError.REDIRECT, AccessState.ACCESS_BLOCKED),
        (404, ProbeError.HTTP_STATUS, AccessState.ACCESS_BLOCKED),
        (500, ProbeError.HTTP_SERVER, AccessState.TEMPORARILY_UNAVAILABLE),
        (429, ProbeError.RATE_LIMIT, AccessState.RATE_LIMITED),
    ],
)
def test_status_classes_ignore_error_body_and_redirect_target(status, error, state):
    result = run(
        lambda _: streamed(
            b"credential-in-upstream-error",
            status=status,
            Location="http://127.0.0.1/private",
            **{"Retry-After": "60"},
        ),
        total_seconds=0.5,
    )
    assert (
        result.error == error and result.state == state and result.http_status == status
    )
    assert result.attempts == 1
    assert "credential" not in result.model_dump_json()
    if status in (429, 500):
        assert result.retry_after_seconds == 60


@pytest.mark.parametrize(
    ("exception", "error"),
    [
        (httpx.ConnectTimeout("masked text"), ProbeError.CONNECT_TIMEOUT),
        (httpx.ReadTimeout("masked text"), ProbeError.READ_TIMEOUT),
        (httpx.ConnectError("masked text"), ProbeError.TRANSPORT),
    ],
)
def test_transport_classification(exception, error):
    def handler(_):
        raise exception

    assert run(handler, max_attempts=1).error == error


def test_tls_failure_is_not_retried():
    def handler(_):
        raise httpx.ConnectError(
            "hidden certificate data"
        ) from ssl.SSLCertVerificationError("untrusted")

    result = run(handler)
    assert result.error == ProbeError.TLS and result.attempts == 1


def test_tls_requires_certificate_and_hostname_checks():
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    with pytest.raises(ValueError, match="certificate and hostname verification"):
        default_transport(context)


@pytest.mark.parametrize(
    ("response", "expected"),
    [
        (lambda: streamed(b"{broken"), ProbeError.INVALID_DOCUMENT),
        (
            lambda: streamed(weather() | {"utc_offset_seconds": 3600}),
            ProbeError.INVALID_DOCUMENT,
        ),
        (lambda: streamed(b"valid text", media="text/html"), ProbeError.CONTENT_TYPE),
        (
            lambda: streamed(b"anything", **{"Content-Encoding": "gzip"}),
            ProbeError.CONTENT_TYPE,
        ),
        (
            lambda: streamed(b"large", **{"Content-Length": "999999"}),
            ProbeError.RESPONSE_SIZE,
        ),
        (lambda: streamed(b"z" * 16_385), ProbeError.RESPONSE_SIZE),
    ],
)
def test_content_error_is_never_scientific_data(response, expected):
    result = run(lambda _: response())
    assert result.error == expected and result.response_sha256 is None


@pytest.mark.parametrize(
    "ip",
    [
        "127.0.0.1",
        "169.254.169.254",
        "10.0.0.1",
        "::1",
        "::ffff:127.0.0.1",
        "fe80::1",
        "224.0.0.1",
        "100.64.0.1",
    ],
)
def test_all_dns_answers_must_be_public(ip):
    async def mixed(_):
        return ["1.1.1.1", ip]

    evidence = run(
        lambda _: pytest.fail("Network used for a prohibited address"), resolver=mixed
    )
    assert evidence.error == ProbeError.ADDRESS_BLOCKED


@pytest.mark.parametrize(
    "url",
    [
        "http://api.open-meteo.com/v1/forecast",
        "https://127.0.0.1/v1/forecast",
        "https://api.open-meteo.com:443/v1/other",
        endpoint(ProbeName.OPEN_METEO, settings()).url.copy_with(port=8443),
        httpx.URL("https://api.open-meteo.com/v1/forecast").copy_with(
            fragment="fixture"
        ),
    ],
)
def test_fixed_endpoint_and_port_allowlist(url):
    with pytest.raises(ProbeFailure, match="ADDRESS_BLOCKED"):
        check_target(ProbeName.OPEN_METEO, httpx.URL(url))


def test_retry_and_shared_provider_cooldown():
    sends = []

    def handler(_):
        sends.append(asyncio.get_running_loop().time())
        return (
            streamed({}, status=429, **{"Retry-After": "1"})
            if len(sends) == 1
            else streamed(weather())
        )

    result = run(handler, total_seconds=4)
    assert result.state == AccessState.ACCESS_VERIFIED and result.attempts == 2
    assert sends[1] - sends[0] >= 1
    assert retry_after_seconds(
        format_datetime(datetime.now(UTC) + timedelta(seconds=30))
    ) in range(28, 31)
    assert retry_after_seconds("invalid-date") is None


def test_total_deadline_and_cooperative_cancellation():
    async def slow(_):
        await asyncio.sleep(10)
        return streamed(weather())

    assert run(slow, total_seconds=0.02).error == ProbeError.TOTAL_TIMEOUT

    async def cancel():
        async with ProviderHttpClient(
            resolver=public, transport=httpx.MockTransport(slow)
        ) as client:
            task = asyncio.create_task(client.probe(ProbeName.OPEN_METEO, settings()))
            await asyncio.sleep(0)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task

    asyncio.run(cancel())


def test_verified_result_rejects_naive_time_and_unknown_science_evidence():
    common = {
        "source_id": "open_meteo",
        "state": "ACCESS_VERIFIED",
        "attempts": 1,
        "correlation_id": uuid4(),
    }
    with pytest.raises(ValidationError):
        ProbeEvidence.model_validate(common | {"checked_at": datetime.now()})
    with pytest.raises(ValidationError):
        ProbeEvidence.model_validate(
            common | {"checked_at": datetime.now(UTC), "publication_time": "fabricated"}
        )


def test_independent_readiness_status_and_staleness():
    evidence = run(lambda _: streamed(weather()))
    when = evidence.checked_at - timedelta(days=31)
    evidence = evidence.model_copy(update={"checked_at": when})
    status = readiness(
        "open_meteo",
        settings(),
        {
            "readiness_probe": evidence.model_dump(),
            "status": "NOT_IMPLEMENTED",
            "last_access_success_at": when,
        },
    )
    assert (
        status.access_status == AccessState.STALE
        and status.adapter_status == "NOT_IMPLEMENTED"
    )
    assert (
        status.scientific_use == "NOT_ASSESSED"
        and status.collection_status == "DISABLED"
    )
    unresolved = readiness("afad", settings(), None)
    assert unresolved.license_status == "LICENSE_REVIEW_REQUIRED"
    assert unresolved.documentation_status == "DOCUMENTATION_VERIFIED"


def test_open_meteo_versioned_adapter_is_implemented_with_collection_disabled():
    row = {
        "readiness_probe": None,
        "status": "DISABLED",
        "adapter_version": "2B.1",
        "last_access_success_at": None,
    }
    result = readiness("open_meteo", settings(), row)
    assert result.adapter_status == "IMPLEMENTED"
    assert result.collection_status == "DISABLED"
    assert result.access_status == AccessState.NOT_CHECKED
    assert (
        readiness(
            "open_meteo", settings(), row | {"status": "NOT_CONFIGURED"}
        ).adapter_status
        == "NOT_CONFIGURED"
    )
