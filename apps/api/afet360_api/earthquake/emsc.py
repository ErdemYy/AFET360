"""EMSC-CSEM SeismicPortal FDSN GeoJSON adapter (EQ-1, CC BY 4.0)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from hashlib import sha256
import json
from math import isfinite
import re
from typing import Literal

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
EMSC_COUNT_URL = "https://www.seismicportal.eu/fdsnws/event/1/count"
EMSC_PARSER_VERSION = "eq1.emsc.fdsn.json.v1"
EMSC_ALLOWED_MEDIA = ("application/json", "application/geo+json")
EMSC_COUNT_ALLOWED_MEDIA = ("application/xml", "text/xml", "text/plain")
MAX_PAGE_LIMIT = 1000
MAX_PAGES = 100

CoverageStatus = Literal[
    "REQUEST_COMPLETED",
    "COVERAGE_COMPLETE",
    "TRUNCATED",
    "PARTIAL",
    "PROVIDER_GAP",
    "BLOCKED_QUOTA",
    "COUNT_MISMATCH",
    "UNKNOWN",
]


@dataclass(frozen=True)
class CoverageWindowLedger:
    """Auditable per-window coverage proof separating HTTP 200 from true catalogue completeness."""

    query_identity: str
    provider: str
    start: datetime
    end: datetime
    expected_count: int | None
    count_endpoint_available: bool
    returned_count: int
    unique_provider_ids: int
    pagination_complete: bool
    truncated: bool
    page_count: int
    transfer_bytes: int
    raw_sha256: str
    normalized_sha256: str
    rights_status: str
    coverage_status: CoverageStatus
    note: str | None = None


def parse_emsc_count(body: bytes) -> int:
    """Parse EMSC FDSN /count response (XML <Events>N</Events> or plain integer)."""
    text = body.decode("utf-8", errors="replace").strip()
    if not text:
        return 0
    m = re.search(r"<Events>\s*(\d+)\s*</Events>", text, flags=re.IGNORECASE)
    if m:
        return int(m.group(1))
    if text.isdigit():
        return int(text)
    raise ValueError(f"Unrecognized EMSC /count payload: {text[:120]!r}")


async def fetch_emsc_count(
    client: EarthquakeHttpClient,
    *,
    start: datetime,
    end: datetime,
    bbox: BoundingBox,
    min_magnitude: float | None = None,
    max_magnitude: float | None = None,
) -> tuple[int | None, FdsnHttpResponse | None, str | None]:
    """Query EMSC official FDSN /count endpoint with identical AOI/time/magnitude parameters."""
    params: dict[str, str] = {
        "start": start.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S"),
        "end": end.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S"),
        "minlon": str(bbox.west),
        "maxlon": str(bbox.east),
        "minlat": str(bbox.south),
        "maxlat": str(bbox.north),
    }
    if min_magnitude is not None:
        params["minmag"] = str(min_magnitude)
    if max_magnitude is not None:
        params["maxmag"] = str(max_magnitude)
    url = httpx.URL(EMSC_COUNT_URL, params=params)
    try:
        resp = await client.get("emsc", url, allowed_media=EMSC_COUNT_ALLOWED_MEDIA)
    except Exception as exc:
        return None, None, f"count_request_error:{type(exc).__name__}"
    if resp.status_code == 204 or not resp.body:
        return 0, resp, None
    try:
        return parse_emsc_count(resp.body), resp, None
    except ValueError as exc:
        return None, resp, str(exc)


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
    max_pages: int = 5,
    expected_count: int | None = None,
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
            pagination_complete = True
            break
        parsed = parse_emsc_json(resp.body, retrieved_at=resp.retrieved_at)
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
        provider="emsc",
        product_id="emsc-seismicportal-fdsn-v1",
        responses=tuple(responses),
        records=tuple(all_records),
        downloaded_count=downloaded,
        invalid_count=invalid,
        normalized_sha256=norm_hash,
        truncated=truncated,
        pagination_complete=pagination_complete,
        expected_count=expected_count,
    )


async def fetch_emsc_window_complete(
    client: EarthquakeHttpClient,
    *,
    start: datetime,
    end: datetime,
    bbox: BoundingBox,
    min_magnitude: float | None = None,
    max_magnitude: float | None = None,
    page_limit: int = MAX_PAGE_LIMIT,
    max_pages_per_window: int = 10,
    min_window_seconds: int = 60,
    query_count_endpoint: bool = True,
    max_depth: int = 12,
    _depth: int = 0,
) -> tuple[tuple[EarthquakeProviderRecord, ...], tuple[CoverageWindowLedger, ...], int]:
    """Complete EMSC acquisition using official FDSN /count + pagination + adaptive splitting.

    Guarantees that a window hitting provider/page limits is NEVER marked COVERAGE_COMPLETE:
    it is deterministically split until terminal windows finish cleanly or reach min_window_seconds.
    Boundary duplicates are deduplicated deterministically by (provider_event_id, content_checksum).
    """
    expected_count: int | None = None
    count_available = False
    count_note: str | None = None
    transfer_bytes = 0

    if query_count_endpoint:
        cnt, cnt_resp, cnt_err = await fetch_emsc_count(
            client,
            start=start,
            end=end,
            bbox=bbox,
            min_magnitude=min_magnitude,
            max_magnitude=max_magnitude,
        )
        if cnt_resp is not None:
            transfer_bytes += len(cnt_resp.body)
        if cnt is not None:
            expected_count = cnt
            count_available = True
        else:
            count_note = cnt_err

    if expected_count == 0:
        qid = (
            f"emsc:{start.astimezone(UTC).isoformat()}..{end.astimezone(UTC).isoformat()}:"
            f"{bbox.west},{bbox.south},{bbox.east},{bbox.north}:m{min_magnitude}"
        )
        empty_hash = sha256(b"").hexdigest()
        ledger = CoverageWindowLedger(
            query_identity=qid,
            provider="emsc",
            start=start.astimezone(UTC),
            end=end.astimezone(UTC),
            expected_count=0,
            count_endpoint_available=True,
            returned_count=0,
            unique_provider_ids=0,
            pagination_complete=True,
            truncated=False,
            page_count=0,
            transfer_bytes=transfer_bytes,
            raw_sha256=empty_hash,
            normalized_sha256=empty_hash,
            rights_status=RightsStatus.OPEN_CC_BY_4_0.value,
            coverage_status="COVERAGE_COMPLETE",
            note="Official /count returned 0 events.",
        )
        return (), (ledger,), transfer_bytes

    batch = await fetch_emsc_catalog(
        client,
        start=start,
        end=end,
        bbox=bbox,
        min_magnitude=min_magnitude,
        max_magnitude=max_magnitude,
        limit=page_limit,
        max_pages=max_pages_per_window,
        expected_count=expected_count,
    )
    transfer_bytes += sum(len(r.body) for r in batch.responses)

    span_seconds = (end - start).total_seconds()
    needs_split = batch.truncated and span_seconds > float(min_window_seconds) and _depth < max_depth
    if needs_split:
        mid = start + timedelta(seconds=int(span_seconds // 2))
        if mid > start and mid < end:
            left_recs, left_ledgers, left_bytes = await fetch_emsc_window_complete(
                client,
                start=start,
                end=mid,
                bbox=bbox,
                min_magnitude=min_magnitude,
                max_magnitude=max_magnitude,
                page_limit=page_limit,
                max_pages_per_window=max_pages_per_window,
                min_window_seconds=min_window_seconds,
                query_count_endpoint=query_count_endpoint,
                max_depth=max_depth,
                _depth=_depth + 1,
            )
            right_recs, right_ledgers, right_bytes = await fetch_emsc_window_complete(
                client,
                start=mid,
                end=end,
                bbox=bbox,
                min_magnitude=min_magnitude,
                max_magnitude=max_magnitude,
                page_limit=page_limit,
                max_pages_per_window=max_pages_per_window,
                min_window_seconds=min_window_seconds,
                query_count_endpoint=query_count_endpoint,
                max_depth=max_depth,
                _depth=_depth + 1,
            )
            # Deduplicate boundary timestamps deterministically while preserving distinct revisions
            deduped: list[EarthquakeProviderRecord] = []
            seen: set[tuple[str, str]] = set()
            for r in (*left_recs, *right_recs):
                key = (r.provider_event_id, r.content_checksum)
                if key not in seen:
                    seen.add(key)
                    deduped.append(r)
            return (
                tuple(deduped),
                (*left_ledgers, *right_ledgers),
                transfer_bytes + left_bytes + right_bytes,
            )

    # Terminal window: deduplicate and classify coverage status honestly
    deduped_term: list[EarthquakeProviderRecord] = []
    seen_term: set[tuple[str, str]] = set()
    unique_ids: set[str] = set()
    for r in batch.records:
        key = (r.provider_event_id, r.content_checksum)
        if key not in seen_term:
            seen_term.add(key)
            deduped_term.append(r)
            unique_ids.add(r.provider_event_id)

    note: str | None = None
    if batch.truncated:
        status: CoverageStatus = "TRUNCATED"
        note = "Hit pagination/page cap at terminal window granularity; coverage incomplete."
    elif count_available and expected_count is not None:
        if len(unique_ids) == expected_count or batch.downloaded_count == expected_count:
            status = "COVERAGE_COMPLETE"
            note = count_note
        else:
            status = "COUNT_MISMATCH"
            note = (
                f"official_count={expected_count}, returned={batch.downloaded_count}, "
                f"unique_ids={len(unique_ids)} (possible provider revision drift)."
            )
    else:
        status = "REQUEST_COMPLETED"
        note = count_note or "Count endpoint unavailable; pagination exhausted cleanly."

    qid = (
        f"emsc:{start.astimezone(UTC).isoformat()}..{end.astimezone(UTC).isoformat()}:"
        f"{bbox.west},{bbox.south},{bbox.east},{bbox.north}:m{min_magnitude}"
    )
    raw_hash = sha256(
        "\n".join(r.raw_sha256 for r in batch.responses).encode("utf-8")
    ).hexdigest()
    ledger = CoverageWindowLedger(
        query_identity=qid,
        provider="emsc",
        start=start.astimezone(UTC),
        end=end.astimezone(UTC),
        expected_count=expected_count,
        count_endpoint_available=count_available,
        returned_count=batch.downloaded_count,
        unique_provider_ids=len(unique_ids),
        pagination_complete=batch.pagination_complete,
        truncated=batch.truncated,
        page_count=len(batch.responses),
        transfer_bytes=transfer_bytes,
        raw_sha256=raw_hash,
        normalized_sha256=batch.normalized_sha256,
        rights_status=RightsStatus.OPEN_CC_BY_4_0.value,
        coverage_status=status,
        note=note,
    )
    return tuple(deduped_term), (ledger,), transfer_bytes
