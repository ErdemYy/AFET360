"""Fixed Phase 2A probe endpoints and response validators."""

from collections.abc import Callable
import csv
from dataclasses import dataclass
from datetime import datetime
from io import StringIO
import json
from math import isfinite
import re

import httpx

from afet360_api.config import Settings

from .probe_contracts import MEDIA, ProbeError, ProbeName


class ProbeFailure(Exception):
    def __init__(
        self,
        category: ProbeError,
        status: int | None = None,
        retry_after: int | None = None,
    ) -> None:
        super().__init__(category.value)
        self.category, self.status, self.retry_after = category, status, retry_after


class InvalidDocument(ValueError):
    """A response did not match the bounded probe contract."""


@dataclass(frozen=True)
class Endpoint:
    url: httpx.URL
    media: tuple[MEDIA, ...]
    validate: Callable[[bytes], int]
    min_interval: float = 1


WEATHER_UNITS = {
    "temperature_2m": "°C",
    "relative_humidity_2m": "%",
    "precipitation": "mm",
    "wind_speed_10m": "km/h",
    "wind_direction_10m": "°",
    "wind_gusts_10m": "km/h",
    "soil_moisture_0_to_1cm": "m³/m³",
}


def number(value: object) -> bool:
    return type(value) in (int, float) and isfinite(value)  # type: ignore[arg-type]


def open_meteo(body: bytes) -> int:
    data = json.loads(body)
    hourly, units = data["hourly"], data["hourly_units"]
    if data["utc_offset_seconds"] != 0 or data["timezone"] not in {
        "GMT",
        "UTC",
        "Etc/UTC",
    }:
        raise InvalidDocument()
    if units["time"] != "iso8601" or any(
        units[key] != unit for key, unit in WEATHER_UNITS.items()
    ):
        raise InvalidDocument()
    times = hourly["time"]
    if not isinstance(times, list) or len(times) != 24:
        raise InvalidDocument()
    points = [datetime.fromisoformat(stamp) for stamp in times]
    if any(point.tzinfo is not None for point in points) or any(
        (second - first).total_seconds() != 3600
        for first, second in zip(points, points[1:])
    ):
        raise InvalidDocument()
    for key in WEATHER_UNITS:
        values = hourly[key]
        if (
            not isinstance(values, list)
            or len(values) != 24
            or not any(number(value) for value in values)
        ):
            raise InvalidDocument()
        if any(value is not None and not number(value) for value in values):
            raise InvalidDocument()
    return len(times)


def usgs(body: bytes) -> int:
    data = json.loads(body)
    features = data["features"]
    if (
        data["type"] != "FeatureCollection"
        or not isinstance(features, list)
        or len(features) != 1
    ):
        raise InvalidDocument()
    feature = features[0]
    props, geometry = feature["properties"], feature["geometry"]
    lon, lat, depth = geometry["coordinates"]
    valid = (
        feature["type"] == "Feature"
        and isinstance(feature["id"], str)
        and bool(feature["id"])
        and geometry["type"] == "Point"
        and all(number(x) for x in (lon, lat, depth, props["mag"]))
        and -180 <= lon <= 180
        and -90 <= lat <= 90
        and type(props["time"]) is int
        and type(props["updated"]) is int
        and props["time"] > 0
        and props["updated"] >= props["time"]
        and props["type"] == "earthquake"
        and all(isinstance(props[k], str) and props[k] for k in ("net", "status"))
    )
    if not valid:
        raise InvalidDocument()
    return 1


def afad(body: bytes) -> int:
    rows = json.loads(body)
    if not isinstance(rows, list) or len(rows) > 1:
        raise InvalidDocument()
    for row in rows:
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("eventID"), (int, str))
            or not all(
                key in row
                for key in ("date", "latitude", "longitude", "depth", "magnitude")
            )
        ):
            raise InvalidDocument()
        datetime.fromisoformat(row["date"])
        lat, lon, depth, magnitude = (
            float(row[key]) for key in ("latitude", "longitude", "depth", "magnitude")
        )
        if not (
            -90 <= lat <= 90
            and -180 <= lon <= 180
            and isfinite(depth)
            and isfinite(magnitude)
        ):
            raise InvalidDocument()
    return len(rows)


def firms(body: bytes) -> int:
    text = body.decode("utf-8-sig")
    if "invalid map_key" in text.lower():
        raise ProbeFailure(ProbeError.HTTP_AUTH, 200)
    reader = csv.DictReader(StringIO(text), strict=True)
    fields = set(reader.fieldnames or ())
    key_col = "data_id" if "data_id" in fields else "source" if "source" in fields else None
    if key_col is None or not {"min_date", "max_date"}.issubset(fields):
        raise InvalidDocument()
    count = 0
    for row in reader:
        if not row[key_col] or count >= 100:
            raise InvalidDocument()
        first = datetime.fromisoformat(row["min_date"])
        last = datetime.fromisoformat(row["max_date"])
        if first > last:
            raise InvalidDocument()
        count += 1
    if not count:
        raise InvalidDocument()
    return count


def endpoint(name: ProbeName, settings: Settings) -> Endpoint:
    match name:
        case ProbeName.OPEN_METEO:
            return Endpoint(
                httpx.URL(
                    "https://api.open-meteo.com/v1/forecast",
                    params={
                        "latitude": "37.22",
                        "longitude": "28.36",
                        "timezone": "UTC",
                        "forecast_days": "1",
                        "hourly": ",".join(WEATHER_UNITS),
                    },
                ),
                ("application/json",),
                open_meteo,
            )
        case ProbeName.USGS:
            return Endpoint(
                httpx.URL(
                    "https://earthquake.usgs.gov/fdsnws/event/1/query",
                    params={
                        "format": "geojson",
                        "starttime": "2023-02-06T00:00:00",
                        "endtime": "2023-02-07T00:00:00",
                        "minlatitude": "35",
                        "maxlatitude": "43",
                        "minlongitude": "25",
                        "maxlongitude": "45",
                        "eventtype": "earthquake",
                        "minmagnitude": "6",
                        "limit": "1",
                        "orderby": "magnitude",
                    },
                ),
                ("application/json", "application/geo+json"),
                usgs,
            )
        case ProbeName.AFAD:
            return Endpoint(
                httpx.URL(
                    "https://servisnet.afad.gov.tr/apigateway/deprem/apiv2/event/filter",
                    params={"limit": "1", "format": "json"},
                ),
                ("application/json",),
                afad,
                min_interval=10,
            )
        case ProbeName.NASA_FIRMS:
            value = settings.nasa_firms_map_key
            key = value.get_secret_value() if value is not None else ""
            if not settings.firms_map_key_configured():
                raise ProbeFailure(ProbeError.MISSING_CREDENTIAL)
            return Endpoint(
                httpx.URL(
                    "https://firms.modaps.eosdis.nasa.gov/api/data_availability/csv/"
                    + key
                    + "/ALL"
                ),
                ("text/csv", "text/plain"),
                firms,
            )


ALLOWED_HOSTS = {
    ProbeName.OPEN_METEO: "api.open-meteo.com",
    ProbeName.USGS: "earthquake.usgs.gov",
    ProbeName.AFAD: "servisnet.afad.gov.tr",
    ProbeName.NASA_FIRMS: "firms.modaps.eosdis.nasa.gov",
}

EXACT_PATHS = {
    ProbeName.OPEN_METEO: "/v1/forecast",
    ProbeName.USGS: "/fdsnws/event/1/query",
    ProbeName.AFAD: "/apigateway/deprem/apiv2/event/filter",
}


FIRMS_PATH_RE = re.compile(
    r"^/api/(?:"
    r"data_availability/csv/[A-Za-z0-9_-]{16,128}/ALL"
    r"|area/csv/[A-Za-z0-9_-]{16,128}/"
    r"(?:VIIRS_SNPP_NRT|VIIRS_SNPP_SP|VIIRS_NOAA20_NRT|VIIRS_NOAA20_SP|VIIRS_NOAA21_NRT|VIIRS_NOAA21_SP)/"
    r"-?[0-9]+(?:\.[0-9]+)?,-?[0-9]+(?:\.[0-9]+)?,-?[0-9]+(?:\.[0-9]+)?,-?[0-9]+(?:\.[0-9]+)?/"
    r"[1-5](?:/[0-9]{4}-[0-9]{2}-[0-9]{2})?"
    r")$"
)


ARCHIVE_TARGETS = {
    ("historical-forecast-api.open-meteo.com", "/v1/forecast"),
    ("archive-api.open-meteo.com", "/v1/archive"),
}


def check_target(name: ProbeName, url: httpx.URL) -> None:
    valid = (
        FIRMS_PATH_RE.fullmatch(url.path) is not None and not url.query
        if name == ProbeName.NASA_FIRMS
        else url.path == EXACT_PATHS[name]
    )
    allowed_host = url.host == ALLOWED_HOSTS[name]
    if name == ProbeName.OPEN_METEO and (url.host, url.path) in ARCHIVE_TARGETS:
        allowed_host = valid = True
    if (
        url.scheme != "https"
        or not allowed_host
        or url.port not in (None, 443)
        or url.userinfo
        or url.fragment
        or not valid
    ):
        raise ProbeFailure(ProbeError.ADDRESS_BLOCKED)
