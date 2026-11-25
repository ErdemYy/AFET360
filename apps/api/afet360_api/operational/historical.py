"""Small, registered historical acquisition plans and quality evidence."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from hashlib import sha256
import json
from math import isfinite
from typing import Any, Literal, Self
from uuid import UUID

import httpx
from pydantic import model_validator

from afet360_api.config import Settings
from afet360_api.science.common import DataOrigin, Digest, UtcTime
from afet360_api.science.sources import ForecastAvailability

from .contracts import Contract, FirmsPayload, HistoricalPlan
from .firms_catalog import MAX_CSV_BYTES, PILOT_BBOXES, LICENSE as FIRMS_LICENSE
from .nasa_firms import FirmsRetrieval, NasaFirmsAdapter, as_job_error
from .probe_targets import Endpoint, InvalidDocument, ProbeFailure
from .provider_http import HttpDocument, ProviderHttpClient
from .weather_catalog import LOCATIONS

WEATHER_LICENSE = "https://creativecommons.org/licenses/by/4.0/"
WEATHER_MAX_BYTES = 16384
PARSER = "historical-pilot.v1"
UNITS = {"temperature_2m": "°C", "precipitation": "mm"}
FORECAST_DATASET = UUID("4700067d-4e11-40f2-8a4a-a581bfcfa945")
REANALYSIS_DATASET = UUID("e6246065-1cc8-4ab2-a539-d34e44292d70")


@dataclass(frozen=True)
class Plan:
    provider: Literal["nasa_firms", "open_meteo"]
    product: str
    version: str
    origin: DataOrigin
    day: date
    max_bytes: int
    license_ref: str

    @property
    def window(self) -> tuple[datetime, datetime]:
        start = datetime.combine(self.day, time.min, UTC)
        return start, start + timedelta(days=1)


PLANS: dict[HistoricalPlan, Plan] = {
    "firms-marmaris-standard": Plan(
        "nasa_firms",
        "VIIRS_NOAA20_SP",
        "standard",
        DataOrigin.OBSERVED,
        date(2022, 6, 22),
        MAX_CSV_BYTES,
        FIRMS_LICENSE,
    ),
    "mugla-historical-forecast": Plan(
        "open_meteo",
        "historical-forecast",
        "icon_global",
        DataOrigin.FORECAST,
        date(2025, 6, 22),
        WEATHER_MAX_BYTES,
        WEATHER_LICENSE,
    ),
    "mugla-era5-reanalysis": Plan(
        "open_meteo",
        "historical-weather",
        "era5",
        DataOrigin.REANALYSIS,
        date(2025, 6, 22),
        WEATHER_MAX_BYTES,
        WEATHER_LICENSE,
    ),
}


class DataManifest(Contract):
    version: Literal[1] = 1
    plan_id: HistoricalPlan
    provider: Literal["nasa_firms", "open_meteo"]
    product: str
    requested_product_version: str
    actual_product_versions: tuple[str, ...]
    origin: DataOrigin
    mode: Literal["HISTORICAL"] = "HISTORICAL"
    synthetic: Literal[False] = False
    retrieved_at: UtcTime
    valid_from: UtcTime
    valid_to: UtcTime
    spatial_scope: dict[str, Any]
    request_budget: Literal[1] = 1
    byte_budget: int
    response_bytes: int
    license_ref: str
    attribution: str
    parser_version: str
    normalization_version: str = PARSER
    raw_checksum: Digest
    canonical_checksum: Digest | None
    revision_id: UUID | None
    provenance_id: UUID | None
    accepted_count: int
    rejected_count: int
    duplicate_count: int
    missing_by_variable: dict[str, int]
    expected_units: dict[str, str]
    actual_variables: tuple[str, ...]
    quality_status: Literal["ACCEPTED", "PARTIAL", "EMPTY_VALID", "QUARANTINED"]
    quarantine: tuple[str, ...]
    coverage: Literal["UNKNOWN"] = "UNKNOWN"
    availability: ForecastAvailability = ForecastAvailability()
    as_of_eligible: Literal[False] = False
    intended_use: Literal["RETROSPECTIVE_RESEARCH"] = "RETROSPECTIVE_RESEARCH"

    @model_validator(mode="after")
    def verify_lineage_and_budget(self) -> Self:
        plan = PLANS[self.plan_id]
        lineage = self.revision_id is not None and self.provenance_id is not None
        if (
            (self.provider, self.product, self.origin)
            != (plan.provider, plan.product, plan.origin)
            or (self.valid_from, self.valid_to) != plan.window
            or self.byte_budget != plan.max_bytes
            or not 1 <= self.response_bytes <= self.byte_budget
            or self.quality_status == "QUARANTINED"
            and (
                self.revision_id is not None
                or self.provenance_id is not None
                or not self.quarantine
            )
            or self.quality_status != "QUARANTINED"
            and (not lineage or self.canonical_checksum is None)
            or self.availability != ForecastAvailability()
            or min(
                (
                    self.accepted_count,
                    self.rejected_count,
                    self.duplicate_count,
                    *self.missing_by_variable.values(),
                )
            )
            < 0
        ):
            raise ValueError(
                "Manifest is inconsistent with its bounded plan or lineage"
            )
        return self


@dataclass(frozen=True)
class ArchiveSample:
    checksum: str
    number_of_values: int
    missing: dict[str, int]
    returned_location: tuple[float, float]
    present_variables: tuple[str, ...]


def canonical_json(value: object) -> str:
    return sha256(
        json.dumps(
            value, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode()
    ).hexdigest()


def parse_archive(body: bytes, plan: Plan) -> ArchiveSample:
    try:
        payload = json.loads(body)
        if payload["utc_offset_seconds"] != 0 or payload["timezone"] not in {
            "GMT",
            "UTC",
            "Etc/UTC",
        }:
            raise InvalidDocument()
        start, _ = plan.window
        expected = [
            (start + timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M") for h in range(24)
        ]
        hourly, units = payload["hourly"], payload["hourly_units"]
        if hourly["time"] != expected or units["time"] != "iso8601":
            raise InvalidDocument()
        location = (payload["longitude"], payload["latitude"])
        if not all(type(x) in (int, float) and isfinite(x) for x in location):
            raise InvalidDocument()
        if not (-180 <= location[0] <= 180 and -90 <= location[1] <= 90):
            raise InvalidDocument()
        missing: dict[str, int] = {}
        canonical: dict[str, Any] = {
            "product": plan.product,
            "model": plan.version,
            "location": location,
            "time": expected,
        }
        for name, unit in UNITS.items():
            values = hourly[name]
            if units[name] != unit or not isinstance(values, list) or len(values) != 24:
                raise InvalidDocument()
            for item in values:
                if item is not None and (
                    type(item) not in (float, int)
                    or not isfinite(item)
                    or (name == "precipitation" and item < 0)
                ):
                    raise InvalidDocument()
            missing[name] = values.count(None)
            canonical[name] = values
        return ArchiveSample(
            canonical_json(canonical),
            48 - sum(missing.values()),
            missing,
            location,
            tuple(name for name in UNITS if missing[name] < 24),
        )
    except (ValueError, KeyError, TypeError, AttributeError, OverflowError):
        raise InvalidDocument() from None


@dataclass(frozen=True)
class HistoricalRetrieval:
    document: HttpDocument
    request_checksum: str
    firms: FirmsRetrieval | None = None
    weather: ArchiveSample | None = None
    quarantine: str | None = None


async def fetch_historical(
    client: ProviderHttpClient,
    settings: Settings,
    plan_id: HistoricalPlan,
) -> HistoricalRetrieval:
    plan = PLANS[plan_id]
    if client.max_attempts != 1 or client.max_bytes > plan.max_bytes:
        raise ValueError("Historical client exceeds acquisition budget")
    if plan.provider == "nasa_firms":
        payload = FirmsPayload(
            source_id="VIIRS_NOAA20_SP", date=plan.day, day_range=1, retain_raw=True
        )
        firms = await NasaFirmsAdapter(client, settings).fetch(payload)
        start, end = plan.window
        if any(not start <= row.observed_at < end for row in firms.batch.hotspots):
            return HistoricalRetrieval(
                firms.document,
                firms.request_signature,
                quarantine="OBSERVATION_TIME_OUTSIDE_PLAN",
            )
        return HistoricalRetrieval(firms.document, firms.request_signature, firms=firms)

    place = LOCATIONS["mugla-central"]
    api = (
        "https://historical-forecast-api.open-meteo.com/v1/forecast"
        if plan.origin == DataOrigin.FORECAST
        else "https://archive-api.open-meteo.com/v1/archive"
    )
    url = httpx.URL(
        api,
        params={
            "latitude": str(place.point.coordinates[1]),
            "longitude": str(place.point.coordinates[0]),
            "timezone": "UTC",
            "start_date": plan.day.isoformat(),
            "end_date": plan.day.isoformat(),
            "hourly": ",".join(UNITS),
            "models": plan.version,
        },
    )
    request_checksum = canonical_json(
        {"plan": plan_id, "path": url.raw_path.decode("ascii")}
    )
    try:
        document = await client.fetch_forecast(
            Endpoint(url, ("application/json",), lambda _body: 0)
        )
    except ProbeFailure as exc:
        raise as_job_error(exc) from None
    try:
        weather = parse_archive(document.body, plan)
        if (
            abs(weather.returned_location[0] - place.point.coordinates[0]) > 0.5
            or abs(weather.returned_location[1] - place.point.coordinates[1]) > 0.5
        ):
            raise InvalidDocument()
    except InvalidDocument:
        return HistoricalRetrieval(
            document,
            request_checksum,
            quarantine="ARCHIVE_SCHEMA_UNIT_TIME_OR_LOCATION",
        )
    return HistoricalRetrieval(document, request_checksum, weather=weather)


def firms_spatial_scope() -> dict[str, Any]:
    bbox = PILOT_BBOXES["mugla-pilot-bbox"]
    return {
        "type": "REQUEST_BBOX",
        "id": bbox.bbox_id,
        "srid": 4326,
        "bounds": [bbox.west, bbox.south, bbox.east, bbox.north],
    }
