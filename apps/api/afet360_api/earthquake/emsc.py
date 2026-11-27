"""EMSC-CSEM SeismicPortal FDSN GeoJSON adapter (EQ-1, CC BY 4.0)."""

from __future__ import annotations

from datetime import UTC, datetime
from hashlib import sha256
import json
from math import isfinite

import httpx

from afet360_api.science.spatial import BoundingBox

from .client import EarthquakeHttpClient, FdsnHttpResponse
from .contracts import (
    EMSC_LICENSE_URL,
    EarthquakeProviderRecord,
    ReviewStatus,
    RightsStatus,
)
from .usgs import ParseResult, ProviderFetchBatch

EMSC_BASE_URL = "https://www.seismicportal.eu/fdsnws/event/1/query"
EMSC_PARSER_VERSION = "eq1.emsc.fdsn.json.v1"
EMSC_ALLOWED_MEDIA = ("application/json", "application/geo+json")
MAX_PAGE_LIMIT = 200
MAX_PAGES = 5


def _opt_float(value: object) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        val = float(value)
        return val if isfinite(val) else None
    return None


def _parse_iso_utc(value: object) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    raw = value.strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    dt = datetime.fromisoformat(raw)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def parse_emsc_json(body: bytes, *, retrieved_at: datetime) -> ParseResult:
    """Parse EMSC SeismicPortal FDSN GeoJSON without assuming USGS semantics."""
    data = json.loads(body)
    if not isinstance(data, dict) or data.get("type") != "FeatureCollection":
        raise ValueError("EMSC response must be a GeoJSON FeatureCollection")
    features = data.get("features")
    if not isinstance(features, list):
        raise ValueError("EMSC features must be a list")

    records: list[EarthquakeProviderRecord] = []
    invalid_count = 0

    for feat in features:
        try:
            if not isinstance(feat, dict) or feat.get("type") != "Feature":
                raise ValueError("Invalid EMSC feature")
            props = feat.get("properties")
            if not isinstance(props, dict):
                raise ValueError("Missing EMSC properties")

            # EMSC exposes unid / id as its primary event identifier.
            ext_id_raw = feat.get("id") or props.get("unid")
            if not isinstance(ext_id_raw, str) or not ext_id_raw.strip():
                raise ValueError("Missing EMSC event ID")
            ext_id = ext_id_raw.strip()

            origin_time = _parse_iso_utc(props.get("time"))
            lat = _opt_float(props.get("lat"))
            lon = _opt_float(props.get("lon"))
            if origin_time is None or lat is None or lon is None:
                raise ValueError("Missing EMSC origin time or coordinates")

            # EMSC summary JSON provides depth in km (positive down); missing stays None.
            depth_km = _opt_float(props.get("depth"))
            mag = _opt_float(props.get("mag"))
            mag_type_raw = props.get("magtype")
            mag_type = (
                str(mag_type_raw).strip()
                if isinstance(mag_type_raw, str) and mag_type_raw.strip()
                else None
            )
            auth = props.get("auth")
            source_agency = (
                str(auth).strip() if isinstance(auth, str) and auth.strip() else None
            )
            evtype = props.get("evtype")
            event_type = (
                str(evtype).strip()
                if isinstance(evtype, str) and evtype.strip()
                else None
            )
            region = props.get("flynn_region")
            place = (
                str(region).strip()[:250]
                if isinstance(region, str) and region.strip()
                else None
            )
            updated_at = _parse_iso_utc(props.get("lastupdate"))

            record = EarthquakeProviderRecord(
                provider="emsc",
                product_id="emsc-seismicportal-fdsn-v1",
                provider_event_id=ext_id,
                origin_time=origin_time,
                latitude=lat,
                longitude=lon,
                depth_km=depth_km,
                depth_fixed=None,  # Not exposed in EMSC summary JSON
                magnitude=mag,
                magnitude_type=mag_type,
                magnitude_uncertainty=None,  # Not exposed in EMSC summary JSON
                horizontal_uncertainty_km=None,
                vertical_uncertainty_km=None,
                origin_time_uncertainty_s=None,
                event_type=event_type,
                review_status=ReviewStatus.UNKNOWN,  # Not exposed in EMSC summary JSON
                station_count=None,
                azimuthal_gap_deg=None,
                rms_residual_s=None,
                source_agency=source_agency,
                place=place,
                published_at=None,
                updated_at=updated_at,
                retrieved_at=retrieved_at,
                raw_payload=dict(props),
                license_ref=EMSC_LICENSE_URL,
                attribution="EMSC-CSEM (CC BY 4.0)",
                rights_status=RightsStatus.OPEN_CC_BY_4_0,
            )
            records.append(record)
        except (KeyError, TypeError, ValueError):
            invalid_count += 1

    return ParseResult(
        records=tuple(records),
        invalid_count=invalid_count,
        raw_count=len(features),
    )


async def fetch_emsc_catalog(
    client: EarthquakeHttpClient,
    *,
    start: datetime,
    end: datetime,
    bbox: BoundingBox,
    min_magnitude: float | None = None,
    max_magnitude: float | None = None,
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

    for _ in range(pages_cap):
        params: dict[str, str] = {
            "format": "json",
            "start": start.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S"),
            "end": end.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S"),
            "minlon": str(bbox.west),
            "maxlon": str(bbox.east),
            "minlat": str(bbox.south),
            "maxlat": str(bbox.north),
            "orderby": "time-asc",
            "limit": str(page_limit),
            "offset": str(offset),
        }
        if min_magnitude is not None:
            params["minmag"] = str(min_magnitude)
        if max_magnitude is not None:
            params["maxmag"] = str(max_magnitude)

        url = httpx.URL(EMSC_BASE_URL, params=params)
        resp = await client.get("emsc", url, allowed_media=EMSC_ALLOWED_MEDIA)
        responses.append(resp)
        if resp.status_code == 204 or not resp.body:
            break
        parsed = parse_emsc_json(resp.body, retrieved_at=resp.retrieved_at)
        downloaded += parsed.raw_count
        invalid += parsed.invalid_count
        all_records.extend(parsed.records)
        if parsed.raw_count < page_limit:
            break
        offset += page_limit

    norm_hash = sha256(
        "\n".join(r.content_checksum for r in all_records).encode("utf-8")
    ).hexdigest()
    return ProviderFetchBatch(
        provider="emsc",
        product_id="emsc-seismicportal-fdsn-v1",
        responses=tuple(responses),
        records=tuple(all_records),
        downloaded_count=downloaded,
        invalid_count=invalid,
        normalized_sha256=norm_hash,
    )
