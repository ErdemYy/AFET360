"""Bounded earthquake catalog normalization and provider rights."""

import json
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from math import isfinite
from typing import Literal
from uuid import UUID

import httpx
from pydantic import Field, StrictStr, ValidationError

from afet360_api.science.common import ScientificNumber, UtcTime
from afet360_api.science.spatial import GeoPoint

from .contracts import Contract, EarthquakePayload, ErrorClass, JobError
from .firms_catalog import PILOT_BBOXES
from .nasa_firms import as_job_error
from .probe_contracts import ProbeName
from .probe_targets import Endpoint, InvalidDocument, ProbeFailure
from .provider_http import HttpDocument, ProviderHttpClient

Provider = Literal["afad", "usgs"]
USGS_DATASET = UUID("baa4535d-3182-45c3-b228-fd3acd1c0a66")
USGS_LICENSE = (
    "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits"
)
PARSER = "usgs.fdsn.geojson.v1"
START = datetime(2017, 7, 20, 22, 25, tzinfo=UTC)
END = datetime(2017, 7, 20, 22, 40, tzinfo=UTC)
LIMIT = 5
MAX_BYTES = 65536
BBOX = PILOT_BBOXES["mugla-pilot-bbox"]


class CatalogEvent(Contract):
    provider: Provider
    external_id: StrictStr = Field(
        min_length=1, max_length=100, pattern=r"^[A-Za-z0-9_-]+$"
    )
    occurred_at: UtcTime
    updated_at: UtcTime | None = None
    location: GeoPoint
    depth_km: ScientificNumber
    magnitude: ScientificNumber
    magnitude_type: StrictStr | None = Field(default=None, max_length=32)
    network: StrictStr | None = Field(default=None, max_length=32)
    status: StrictStr | None = Field(default=None, max_length=32)
    event_type: StrictStr | None = Field(default=None, max_length=40)
    place: StrictStr | None = Field(default=None, max_length=250)
    horizontal_error_km: ScientificNumber | None = Field(default=None, ge=0)
    depth_error_km: ScientificNumber | None = Field(default=None, ge=0)
    magnitude_error: ScientificNumber | None = Field(default=None, ge=0)

    @property
    def checksum(self) -> str:
        return sha256(self.model_dump_json().encode()).hexdigest()


def epoch_ms(value: object) -> datetime:
    if type(value) is not int:
        raise InvalidDocument()
    return datetime(1970, 1, 1, tzinfo=UTC) + timedelta(milliseconds=value)


def afad_number(value: object) -> float:
    if not isinstance(value, (str, float)) and type(value) is not int:
        raise InvalidDocument()
    result = float(value)
    if not isfinite(result):
        raise InvalidDocument()
    return result


def parse_catalog(body: bytes, provider: Provider) -> tuple[CatalogEvent, ...]:
    try:
        data = json.loads(body)
        if provider == "usgs":
            if data["type"] != "FeatureCollection":
                raise InvalidDocument()
            rows = data["features"]
        else:
            rows = data
        if not isinstance(rows, list) or len(rows) > LIMIT:
            raise InvalidDocument()

        result: dict[str, CatalogEvent] = {}
        for row in rows:
            if provider == "usgs":
                props = row["properties"]
                geometry = row["geometry"]
                if row["type"] != "Feature" or geometry["type"] != "Point":
                    raise InvalidDocument()
                lon, lat, depth = geometry["coordinates"]
                event = CatalogEvent(
                    provider=provider,
                    external_id=row["id"],
                    occurred_at=epoch_ms(props["time"]),
                    updated_at=epoch_ms(props["updated"]),
                    location=GeoPoint(type="Point", coordinates=(lon, lat)),
                    depth_km=depth,
                    magnitude=props["mag"],
                    magnitude_type=props.get("magType"),
                    network=props.get("net"),
                    status=props.get("status"),
                    event_type=props.get("type"),
                    place=props.get("place"),
                    horizontal_error_km=props.get("horizontalError"),
                    depth_error_km=props.get("depthError"),
                    magnitude_error=props.get("magError"),
                )
            else:
                if type(row["eventID"]) is int:
                    row["eventID"] = str(row["eventID"])
                occurred_at = datetime.fromisoformat(row["date"])
                if occurred_at.tzinfo is None:
                    occurred_at = occurred_at.replace(tzinfo=UTC)
                event = CatalogEvent(
                    provider=provider,
                    external_id=row["eventID"],
                    occurred_at=occurred_at,
                    location=GeoPoint(
                        type="Point",
                        coordinates=(
                            afad_number(row["longitude"]),
                            afad_number(row["latitude"]),
                        ),
                    ),
                    depth_km=afad_number(row["depth"]),
                    magnitude=afad_number(row["magnitude"]),
                    magnitude_type=row.get("type"),
                    place=row.get("location"),
                )
            if event.updated_at is not None and event.updated_at < event.occurred_at:
                raise InvalidDocument()
            previous = result.setdefault(event.external_id, event)
            if previous != event:
                raise InvalidDocument()
        return tuple(result.values())
    except (
        ValueError,
        TypeError,
        AttributeError,
        KeyError,
        OverflowError,
        ValidationError,
    ):
        raise InvalidDocument() from None


def may_persist(event: CatalogEvent) -> bool:
    # Keep this authorization deliberately narrower than the aggregated ComCat catalog.
    return (
        event.provider == "usgs"
        and event.network == "us"
        and event.external_id.startswith("us")
    )


@dataclass(frozen=True)
class CatalogRetrieval:
    document: HttpDocument
    events: tuple[CatalogEvent, ...]
    request_checksum: str


async def fetch_earthquakes(
    client: ProviderHttpClient, payload: EarthquakePayload
) -> CatalogRetrieval:
    url = httpx.URL(
        "https://earthquake.usgs.gov/fdsnws/event/1/query",
        params={
            "format": "geojson",
            "catalog": "us",
            "eventtype": "earthquake",
            "starttime": START.strftime("%Y-%m-%dT%H:%M:%S"),
            "endtime": END.strftime("%Y-%m-%dT%H:%M:%S"),
            "limit": str(LIMIT),
            "minmagnitude": "5",
            "orderby": "time",
            "minlongitude": str(BBOX.west),
            "maxlongitude": str(BBOX.east),
            "minlatitude": str(BBOX.south),
            "maxlatitude": str(BBOX.north),
        },
    )

    def validate(body: bytes) -> int:
        events = parse_catalog(body, payload.catalog)
        for event in events:
            if not (
                may_persist(event)
                and event.event_type == "earthquake"
                and START <= event.occurred_at <= END
                and event.magnitude >= 5
                and BBOX.contains(*event.location.coordinates)
            ):
                raise InvalidDocument()
        return len(events)

    try:
        document = await client.fetch(
            ProbeName.USGS,
            Endpoint(
                url,
                ("application/json", "application/geo+json"),
                validate,
            ),
        )
    except ProbeFailure as exc:
        raise as_job_error(exc) from None
    if document.count == LIMIT:
        raise JobError(ErrorClass.VALIDATION_ERROR)
    return CatalogRetrieval(
        document,
        parse_catalog(document.body, payload.catalog),
        sha256(url.raw_path).hexdigest(),
    )
