"""Bounded retrieval and normalization for the Open-Meteo live Forecast API."""

from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
import json
import re
from typing import Any

import httpx

from afet360_api.science.spatial import GeoPoint

from .contracts import ErrorClass, JobError, WeatherPayload
from .probe_contracts import RETRYABLE, ProbeError
from .probe_targets import Endpoint, InvalidDocument, ProbeFailure, number
from .provider_http import HttpDocument, ProviderHttpClient
from .weather_catalog import (
    FORECAST_HOURS,
    HOUR,
    LOCATIONS,
    MODEL,
    PILOT_VARIABLES,
    VARIABLES,
)


BASE_URL = "https://api.open-meteo.com/v1/forecast"
TIMESTAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:00")


@dataclass(frozen=True)
class HourlyForecast:
    timestamps: tuple[datetime, ...]
    values: dict[str, tuple[float | None, ...]]
    returned_point: GeoPoint
    content_checksum: str

    @property
    def record_count(self) -> int:
        return sum(
            value is not None for series in self.values.values() for value in series
        )


@dataclass(frozen=True)
class ForecastRetrieval:
    url: str
    document: HttpDocument
    forecast: HourlyForecast

    @property
    def request_signature(self) -> str:
        return sha256(self.url.encode("ascii")).hexdigest()


def normalized_value(name: str, value: Any) -> float | None:
    if value is None:
        return None
    if not number(value):
        raise InvalidDocument()
    return VARIABLES[name].normalize(float(value))


def timestamp(value: Any) -> datetime:
    if not isinstance(value, str) or TIMESTAMP.fullmatch(value) is None:
        raise InvalidDocument()
    return datetime.fromisoformat(value).replace(tzinfo=UTC)


def parse_forecast(body: bytes) -> HourlyForecast:
    data = json.loads(body)
    if not isinstance(data, dict) or data.get("error") is True:
        raise InvalidDocument()
    if (
        type(data.get("utc_offset_seconds")) is not int
        or data["utc_offset_seconds"] != 0
    ):
        raise InvalidDocument()
    if data["timezone"] not in ("GMT", "UTC", "Etc/UTC"):
        raise InvalidDocument()
    latitude, longitude = data["latitude"], data["longitude"]
    if not number(latitude) or not number(longitude):
        raise InvalidDocument()
    point = GeoPoint(type="Point", coordinates=(longitude, latitude))
    hourly, units = data["hourly"], data["hourly_units"]
    if (
        not isinstance(hourly, dict)
        or not isinstance(units, dict)
        or units["time"] != "iso8601"
    ):
        raise InvalidDocument()
    times = hourly["time"]
    if not isinstance(times, list) or not 1 <= len(times) <= FORECAST_HOURS:
        raise InvalidDocument()
    stamps = tuple(timestamp(time) for time in times)
    if any(after - before != HOUR for before, after in zip(stamps, stamps[1:])):
        raise InvalidDocument()
    values = {}
    for name in PILOT_VARIABLES:
        series = hourly[name]
        if (
            units[name] != VARIABLES[name].source_unit
            or not isinstance(series, list)
            or len(series) != len(stamps)
        ):
            raise InvalidDocument()
        values[name] = tuple(normalized_value(name, value) for value in series)

    # Processing latency varies per HTTP response and carries no forecast identity.
    del_keys = {"generationtime_ms"}
    canonical = json.dumps(
        {key: value for key, value in data.items() if key not in del_keys},
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )
    result = HourlyForecast(
        stamps, values, point, sha256(canonical.encode()).hexdigest()
    )
    if not result.record_count:
        raise InvalidDocument()
    return result


def hour_floor(value: datetime) -> datetime:
    return value.astimezone(UTC).replace(minute=0, second=0, microsecond=0)


def validate_window(forecast: HourlyForecast, retrieved_at: datetime) -> None:
    current = hour_floor(retrieved_at)
    if not current - HOUR <= forecast.timestamps[0] <= current:
        raise InvalidDocument()
    if not any(
        stamp > current
        and any(series[index] is not None for series in forecast.values.values())
        for index, stamp in enumerate(forecast.timestamps)
    ):
        raise InvalidDocument()


def forecast_url(payload: WeatherPayload) -> httpx.URL:
    longitude, latitude = LOCATIONS[payload.location_id].point.coordinates
    return httpx.URL(
        BASE_URL,
        params={
            "latitude": str(latitude),
            "longitude": str(longitude),
            "models": MODEL,
            "hourly": ",".join(PILOT_VARIABLES),
            "timezone": "GMT",
            "timeformat": "iso8601",
            "forecast_hours": str(FORECAST_HOURS),
            "cell_selection": "land",
            "temperature_unit": "celsius",
            "precipitation_unit": "mm",
            "wind_speed_unit": "kmh",
        },
    )


def as_job_error(exc: ProbeFailure) -> JobError:
    match exc.category:
        case ProbeError.RATE_LIMIT:
            return JobError(ErrorClass.RATE_LIMITED, exc.retry_after or 0)
        case (
            ProbeError.CONNECT_TIMEOUT
            | ProbeError.READ_TIMEOUT
            | ProbeError.TOTAL_TIMEOUT
        ):
            return JobError(ErrorClass.TIMEOUT)
        case (
            ProbeError.HTTP_AUTH
            | ProbeError.HTTP_FORBIDDEN
            | ProbeError.TLS
            | ProbeError.ADDRESS_BLOCKED
        ):
            return JobError(ErrorClass.CONFIGURATION_ERROR)
        case (
            ProbeError.INVALID_DOCUMENT
            | ProbeError.CONTENT_TYPE
            | ProbeError.RESPONSE_SIZE
        ):
            return JobError(ErrorClass.VALIDATION_ERROR)
        case _:
            return JobError(
                ErrorClass.TRANSIENT
                if exc.category in RETRYABLE
                else ErrorClass.PERMANENT,
                exc.retry_after or 0,
            )


class OpenMeteoAdapter:
    def __init__(self, client: ProviderHttpClient) -> None:
        self.client = client

    async def fetch(self, payload: WeatherPayload) -> ForecastRetrieval:
        url = forecast_url(payload)
        parsed: HourlyForecast | None = None

        def validate(body: bytes) -> int:
            nonlocal parsed
            parsed = parse_forecast(body)
            return parsed.record_count

        try:
            document = await self.client.fetch_forecast(
                Endpoint(url, ("application/json",), validate)
            )
            assert parsed is not None
            validate_window(parsed, document.retrieved_at)
            return ForecastRetrieval(str(url), document, parsed)
        except ProbeFailure as exc:
            raise as_job_error(exc) from None
        except InvalidDocument:
            raise JobError(ErrorClass.VALIDATION_ERROR) from None
