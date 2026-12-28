"""USGS ANSS ComCat FDSN GeoJSON adapter (EQ-1)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from hashlib import sha256
import json
from math import isfinite

import httpx

from afet360_api.science.spatial import BoundingBox

from .client import EarthquakeHttpClient, FdsnHttpResponse
from .contracts import (
    USGS_LICENSE_URL,
    EarthquakeProviderRecord,
    ReviewStatus,
    RightsStatus,
)

USGS_BASE_URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"
USGS_PARSER_VERSION = "eq1.usgs.fdsn.geojson.v1"
USGS_ALLOWED_MEDIA = ("application/json", "application/geo+json")
MAX_PAGE_LIMIT = 200
MAX_PAGES = 5


@dataclass(frozen=True)
class ParseResult:
    records: tuple[EarthquakeProviderRecord, ...]
    invalid_count: int
    raw_count: int


def _opt_float(value: object) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    val = float(value)
    return val if isfinite(val) else None


def _opt_int(value: object) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    return None


def _epoch_ms(value: object) -> datetime | None:
    if type(value) is not int:
        return None
    return datetime(1970, 1, 1, tzinfo=UTC) + timedelta(milliseconds=value)


def _map_review_status(raw: object) -> ReviewStatus:
    if not isinstance(raw, str):
        return ReviewStatus.UNKNOWN
    mapping = {
        "automatic": ReviewStatus.AUTOMATIC,
        "reviewed": ReviewStatus.REVIEWED,
        "deleted": ReviewStatus.DELETED,
    }
    return mapping.get(raw.strip().lower(), ReviewStatus.UNKNOWN)


def may_persist_usgs(record: EarthquakeProviderRecord) -> bool:
    """Only USGS-authored NEIC records (net='us') inherit USGS public-domain status.

    Third-party ComCat contributor networks are NOT equated to USGS public domain.
    """
    return (
        record.provider == "usgs"
        and record.source_agency == "us"
        and record.provider_event_id.startswith("us")
        and record.rights_status == RightsStatus.PUBLIC_DOMAIN_USGS_AUTHORED
    )


def parse_usgs_geojson(body: bytes, *, retrieved_at: datetime) -> ParseResult:
    data = json.loads(body)
    if not isinstance(data, dict):
        raise ValueError("USGS payload must be a JSON object")
    if data.get("type") == "Feature":
        features = [data]
    elif data.get("type") == "FeatureCollection" and isinstance(
        data.get("features"), list
    ):
        features = data["features"]
    else:
        raise ValueError("Unsupported USGS GeoJSON root type")

    records: list[EarthquakeProviderRecord] = []
    invalid_count = 0

    for feat in features:
        try:
            if not isinstance(feat, dict) or feat.get("type") != "Feature":
                raise ValueError("Invalid feature")
            geom = feat.get("geometry")
            props = feat.get("properties")
            if (
                not isinstance(geom, dict)
                or geom.get("type") != "Point"
                or not isinstance(props, dict)
            ):
                raise ValueError("Invalid geometry or properties")
            coords = geom.get("coordinates")
            if not isinstance(coords, list) or len(coords) < 2:
                raise ValueError("Missing coordinates")
            lon = _opt_float(coords[0])
            lat = _opt_float(coords[1])
            depth = _opt_float(coords[2]) if len(coords) >= 3 else None
            origin_time = _epoch_ms(props.get("time"))
            if lon is None or lat is None or origin_time is None:
                raise ValueError("Missing required lon/lat/time")
            ext_id = str(feat["id"])
            net = props.get("net")
            source_agency = str(net) if isinstance(net, str) and net else None
            is_usgs_authored = source_agency == "us" and ext_id.startswith("us")
            rights = (
                RightsStatus.PUBLIC_DOMAIN_USGS_AUTHORED
                if is_usgs_authored
                else RightsStatus.CONTRIBUTOR_RIGHTS_UNVERIFIED
            )
            record = EarthquakeProviderRecord(
                provider="usgs",
                product_id="usgs-neic-catalog"
                if is_usgs_authored
                else "usgs-comcat-contributor",
                provider_event_id=ext_id,
                origin_time=origin_time,
                latitude=lat,
                longitude=lon,
                depth_km=depth,
                depth_fixed=None,  # USGS summary GeoJSON does not expose depthType
                magnitude=_opt_float(props.get("mag")),
                magnitude_type=(
                    str(props["magType"])
                    if isinstance(props.get("magType"), str) and props["magType"]
                    else None
                ),
                magnitude_uncertainty=_opt_float(props.get("magError")),
                horizontal_uncertainty_km=_opt_float(props.get("horizontalError")),
                vertical_uncertainty_km=_opt_float(props.get("depthError")),
                origin_time_uncertainty_s=None,
                event_type=(
                    str(props["type"])
                    if isinstance(props.get("type"), str) and props["type"]
                    else None
                ),
                review_status=_map_review_status(props.get("status")),
                station_count=_opt_int(props.get("nst")),
                azimuthal_gap_deg=_opt_float(props.get("gap")),
                rms_residual_s=_opt_float(props.get("rms")),
                source_agency=source_agency,
                place=(
                    str(props["place"])[:250]
                    if isinstance(props.get("place"), str) and props["place"]
                    else None
                ),
                published_at=None,
                updated_at=_epoch_ms(props.get("updated")),
                retrieved_at=retrieved_at,
                raw_payload=dict(props),
                license_ref=USGS_LICENSE_URL,
                attribution="U.S. Geological Survey"
                if is_usgs_authored
                else f"USGS ComCat contributor ({source_agency or 'unknown'})",
                rights_status=rights,
            )
            records.append(record)
        except (KeyError, TypeError, ValueError):
            invalid_count += 1

    return ParseResult(
        records=tuple(records),
        invalid_count=invalid_count,
        raw_count=len(features),
    )


@dataclass(frozen=True)
class ProviderFetchBatch:
    provider: str
    product_id: str
    responses: tuple[FdsnHttpResponse, ...]
    records: tuple[EarthquakeProviderRecord, ...]
    downloaded_count: int
    invalid_count: int
    normalized_sha256: str
    truncated: bool = False
    pagination_complete: bool = True
    expected_count: int | None = None


async def fetch_usgs_catalog(
    client: EarthquakeHttpClient,
    *,
    start: datetime,
    end: datetime,
    bbox: BoundingBox,
    min_magnitude: float | None = None,
    max_magnitude: float | None = None,
    usgs_authored_only: bool = True,
    limit: int = 100,
    max_pages: int = MAX_PAGES,
) -> ProviderFetchBatch:
    if end <= start:
        raise ValueError("end must be after start")
    page_limit = max(1, min(limit, MAX_PAGE_LIMIT))
    pages_cap = max(1, min(max_pages, MAX_PAGES))
    offset = 1
    responses: list[FdsnHttpResponse] = []
    all_records: list[EarthquakeProviderRecord] = []
    downloaded = 0
    invalid = 0
    pagination_complete = False

    for _ in range(pages_cap):
        params: dict[str, str] = {
            "format": "geojson",
            "eventtype": "earthquake",
            "starttime": start.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S"),
            "endtime": end.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S"),
            "minlongitude": str(bbox.west),
            "maxlongitude": str(bbox.east),
            "minlatitude": str(bbox.south),
            "maxlatitude": str(bbox.north),
            "orderby": "time-asc",
            "limit": str(page_limit),
            "offset": str(offset),
        }
        if usgs_authored_only:
            params["catalog"] = "us"
        if min_magnitude is not None:
            params["minmagnitude"] = str(min_magnitude)
        if max_magnitude is not None:
            params["maxmagnitude"] = str(max_magnitude)

        url = httpx.URL(USGS_BASE_URL, params=params)
        resp = await client.get("usgs", url, allowed_media=USGS_ALLOWED_MEDIA)
        responses.append(resp)
        if resp.status_code == 204 or not resp.body:
            pagination_complete = True
            break
        parsed = parse_usgs_geojson(resp.body, retrieved_at=resp.retrieved_at)
        downloaded += parsed.raw_count
        invalid += parsed.invalid_count
        all_records.extend(parsed.records)
        if parsed.raw_count < page_limit:
            pagination_complete = True
            break
        offset += page_limit

    truncated = not pagination_complete
    norm_hash = sha256(
        "\n".join(r.content_checksum for r in all_records).encode("utf-8")
    ).hexdigest()
    return ProviderFetchBatch(
        provider="usgs",
        product_id="usgs-neic-catalog",
        responses=tuple(responses),
        records=tuple(all_records),
        downloaded_count=downloaded,
        invalid_count=invalid,
        normalized_sha256=norm_hash,
        truncated=truncated,
        pagination_complete=pagination_complete,
    )


async def fetch_usgs_event_detail(
    client: EarthquakeHttpClient, event_id: str
) -> tuple[FdsnHttpResponse, EarthquakeProviderRecord | None]:
    url = httpx.URL(USGS_BASE_URL, params={"format": "geojson", "eventid": event_id})
    resp = await client.get("usgs", url, allowed_media=USGS_ALLOWED_MEDIA)
    if resp.status_code == 204 or not resp.body:
        return resp, None
    parsed = parse_usgs_geojson(resp.body, retrieved_at=resp.retrieved_at)
    return resp, (parsed.records[0] if parsed.records else None)
