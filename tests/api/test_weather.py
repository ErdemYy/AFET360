"""Synthetic response fixtures exercise the Open-Meteo contract without network access."""

import asyncio
from datetime import UTC, datetime, timedelta
from hashlib import sha256
import json
from uuid import uuid4

import httpx
import pytest
from pydantic import ValidationError

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.operational.contracts import (
    ErrorClass,
    JobError,
    JobRequest,
    JobType,
    WeatherPayload,
)
from afet360_api.operational.open_meteo import (
    OpenMeteoAdapter,
    forecast_url,
    hour_floor,
    parse_forecast,
    validate_window,
)
from afet360_api.operational.provider_http import ProviderHttpClient
from afet360_api.operational.weather_catalog import (
    FORECAST_HOURS,
    HOUR,
    PILOT_VARIABLES,
    VARIABLES,
)
from afet360_api.operational.weather_routes import evaluate_coverage
from afet360_api.operational.weather_storage import weather_bounds


def fixture_weather(when=None, hours=FORECAST_HOURS):
    start = hour_floor(when or datetime.now(UTC))
    return {
        "latitude": 37.2,
        "longitude": 28.4,
        "timezone": "GMT",
        "utc_offset_seconds": 0,
        "generationtime_ms": 2.3,
        "hourly_units": {
            "time": "iso8601",
            **{name: VARIABLES[name].source_unit for name in PILOT_VARIABLES},
        },
        "hourly": {
            "time": [
                (start + index * HOUR).strftime("%Y-%m-%dT%H:%M")
                for index in range(hours)
            ],
            **{name: [3.6] * hours for name in PILOT_VARIABLES},
        },
    }


async def public_ip(_host):
    return ["1.1.1.1"]


def mocked_client(handler):
    return ProviderHttpClient(
        resolver=public_ip, transport=httpx.MockTransport(handler), max_attempts=1
    )


def response(body, *, status=200, **headers):
    return httpx.Response(
        status,
        headers={"content-type": "application/json", **headers},
        stream=httpx.ByteStream(body),
    )


def test_request_is_bounded_and_cannot_select_external_coordinates_model_or_variables():
    url = forecast_url(WeatherPayload(location_id="mugla-coast"))
    assert url.host == "api.open-meteo.com" and url.path == "/v1/forecast"
    assert url.params["timezone"] == "GMT"
    assert url.params["forecast_hours"] == "73"
    assert url.params["models"] == "icon_global"
    assert url.params["hourly"].split(",") == list(PILOT_VARIABLES)
    assert "apikey" not in url.params
    for extra in (
        {"location_id": "elsewhere"},
        {"variables": ["soil_moisture"]},
        {"retain_raw": "yes"},
    ):
        with pytest.raises(ValidationError):
            WeatherPayload.model_validate({"location_id": "mugla-coast", **extra})
    with pytest.raises(ValidationError):
        JobRequest(
            kind=JobType.SYNTHETIC_PROBE,
            key="weather",
            payload=WeatherPayload(location_id="mugla-coast"),
        )


def test_hourly_semantics_missing_data_and_content_identity():
    data = fixture_weather()
    data["hourly"]["temperature_2m"][1] = None
    first = parse_forecast(json.dumps(data).encode())
    assert first.timestamps[0].utcoffset() == timedelta(0)
    assert first.values["temperature_2m"][1] is None
    assert first.record_count == 437
    assert first.values["wind_speed_10m"][1] == 1.0
    assert weather_bounds("precipitation", first.timestamps[1]) == first.timestamps[:2]
    assert (
        weather_bounds("temperature_2m", first.timestamps[1]) == first.timestamps[1:3]
    )
    data["generationtime_ms"] = 100
    assert (
        parse_forecast(json.dumps(data).encode()).content_checksum
        == first.content_checksum
    )
    data["hourly"]["temperature_2m"][1] = 10
    assert (
        parse_forecast(json.dumps(data).encode()).content_checksum
        != first.content_checksum
    )


@pytest.mark.parametrize(
    "mutation",
    [
        lambda d: d["hourly"]["temperature_2m"].pop(),
        lambda d: d["hourly"]["time"].__setitem__(3, d["hourly"]["time"][2]),
        lambda d: d["hourly"]["time"].__setitem__(3, d["hourly"]["time"][4]),
        lambda d: d["hourly"]["time"].__setitem__(3, "2026-11-24T00:00+02:00"),
        lambda d: d["hourly_units"].__setitem__("precipitation", "inch"),
        lambda d: d.__setitem__("utc_offset_seconds", 3600),
        lambda d: d.__setitem__("timezone", "Europe/Istanbul"),
        lambda d: d.pop("latitude"),
        lambda d: d.__setitem__("latitude", 100),
        lambda d: d["hourly"]["precipitation"].__setitem__(1, -0.1),
        lambda d: d["hourly"]["wind_speed_10m"].__setitem__(1, -0.1),
        lambda d: d["hourly"]["relative_humidity_2m"].__setitem__(1, 101),
        lambda d: d["hourly"]["wind_direction_10m"].__setitem__(1, 361),
        lambda d: d["hourly"]["temperature_2m"].__setitem__(1, float("nan")),
        lambda d: d["hourly"]["temperature_2m"].__setitem__(1, float("inf")),
        lambda d: d["hourly"]["temperature_2m"].__setitem__(1, True),
        lambda d: d["hourly"].update({name: [None] * 73 for name in PILOT_VARIABLES}),
    ],
)
def test_invalid_payload_is_rejected(mutation):
    data = fixture_weather()
    mutation(data)
    with pytest.raises((ValueError, KeyError)):
        parse_forecast(json.dumps(data).encode())


def test_window_verifies_time_independently_of_record_count():
    now = datetime.now(UTC)
    full_late = parse_forecast(json.dumps(fixture_weather(now + 3 * HOUR)).encode())
    with pytest.raises(ValueError):
        validate_window(full_late, now)
    valid_short = parse_forecast(json.dumps(fixture_weather(now, hours=25)).encode())
    validate_window(valid_short, now)


def test_fetch_preserves_shared_tls_host_and_checksum():
    body = json.dumps(fixture_weather()).encode()

    def handler(request):
        assert (
            request.headers["host"]
            == request.extensions["sni_hostname"]
            == "api.open-meteo.com"
        )
        return response(body)

    async def run():
        async with mocked_client(handler) as client:
            return await OpenMeteoAdapter(client).fetch(
                WeatherPayload(location_id="mugla-coast")
            )

    result = asyncio.run(run())
    assert result.document.checksum == sha256(body).hexdigest()
    assert result.document.attempts == 1
    assert result.forecast.record_count == 438


@pytest.mark.parametrize(
    "status,expected,retry_after",
    [
        (401, ErrorClass.CONFIGURATION_ERROR, 0),
        (403, ErrorClass.CONFIGURATION_ERROR, 0),
        (429, ErrorClass.RATE_LIMITED, 120),
        (503, ErrorClass.TRANSIENT, 120),
        (200, ErrorClass.VALIDATION_ERROR, 0),
    ],
)
def test_provider_failures_are_classified_without_raw_error(
    status, expected, retry_after
):
    async def run():
        async with mocked_client(
            lambda _: response(
                b"PRIVATE malformed data",
                status=status,
                **{
                    "retry-after": "120",
                },
            )
        ) as client:
            return await OpenMeteoAdapter(client).fetch(
                WeatherPayload(location_id="mugla-coast")
            )

    with pytest.raises(JobError) as error:
        asyncio.run(run())
    assert error.value.category == expected and error.value.retry_after == retry_after
    assert "PRIVATE" not in str(error.value)


def test_coverage_distinguishes_horizons_gaps_and_retrieval_age():
    anchor = hour_floor(datetime.now(UTC)) + HOUR
    # Use a real typed forecast shell from the metadata expected by the API.
    from afet360_api.operational.weather_routes import ForecastInfo
    from afet360_api.science.spatial import GeoPoint

    point = GeoPoint(type="Point", coordinates=(28.4, 37.2))
    record = ForecastInfo(
        ingestion_run_id=uuid4(),
        forecast_run_id=uuid4(),
        source_revision_id=uuid4(),
        provenance_id=uuid4(),
        location_id="mugla-coast",
        requested_location=point,
        returned_location=point,
        requested_model="icon_global",
        forecast_initialized_at=None,
        forecast_issued_at=None,
        published_at=None,
        available_at=None,
        availability_evidence="UNKNOWN",
        retrieved_at=anchor - 10 * HOUR,
        first_valid_at=anchor,
        last_valid_at=anchor + 50 * HOUR,
        request_url="https://api.open-meteo.com/v1/forecast",
        request_signature="a" * 64,
        http_status=200,
        http_attempts=1,
        response_bytes=500,
        response_format="application/json",
        response_sha256="b" * 64,
        source_revision_sha256="b" * 64,
        parser_version="fixture",
        documentation_url="https://open-meteo.com/en/docs",
        documentation_reviewed="2026-11-24",
        record_count=48 * 6,
        missing_value_count=1,
        quality="PARTIAL",
    )
    complete = {anchor + i * HOUR for i in range(50)} - {anchor + 47 * HOUR}
    report = evaluate_coverage(anchor, complete, anchor, record)
    assert [item.state for item in report.coverage] == [
        "AVAILABLE",
        "PARTIAL",
        "PARTIAL",
    ]
    assert [item.complete_hours for item in report.coverage] == [24, 47, 49]
    assert report.usable_horizon_hours == 47 and report.freshness == "STALE"
    assert record.reported_model is None and record.as_of_eligible is False


def test_weather_catalog_and_openapi_work_without_database_or_network():
    async def run():
        app = create_app(
            Settings(
                _env_file=None,
                env="test",
                database_url="postgresql+psycopg://fixture:fixture@127.0.0.1:1/test",
            )
        )
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1"
        ) as client:
            result = await client.get("/api/v1/weather/locations")
            assert result.status_code == 200 and len(result.json()) == 3
            assert all(
                item["srid"] == 4326 and item["classification"] == "PILOT_SAMPLE_POINT"
                for item in result.json()
            )
            result = await client.get("/api/v1/weather/variables")
            assert result.status_code == 200
            assert (
                sum(item["availability"] == "PILOT_REQUESTED" for item in result.json())
                == 6
            )
            assert (
                "/api/v1/weather/forecasts/{run_id}/hourly"
                in (await client.get("/openapi.json")).json()["paths"]
            )
            assert (await client.post("/api/v1/weather/locations")).status_code == 405

    asyncio.run(run())
