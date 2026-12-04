"""International Seismological Centre (ISC) FDSN QuakeML XML adapter (EQ-1).

Uses QuakeML XML (format=xml) rather than short pipe-delimited text so that
preferred origin, alternative origins, multiple agency magnitudes, depthType
(depth_fixed), and quality/uncertainty metadata are preserved losslessly.
Distinguishes ISC Bulletin from ISC-GEM and blocks sponsor-restricted ISC-CEL.
"""

from __future__ import annotations

from datetime import UTC, datetime
from hashlib import sha256
from math import isfinite
import xml.etree.ElementTree as ET

import httpx

from afet360_api.science.spatial import BoundingBox

from .client import EarthquakeHttpClient, FdsnHttpResponse
from .contracts import (
    ISC_LICENSE_URL,
    EarthquakeProviderRecord,
    MagnitudeMeasurement,
    ReviewStatus,
    RightsStatus,
)
from .usgs import ParseResult, ProviderFetchBatch

ISC_BASE_URL = "https://www.isc.ac.uk/fdsnws/event/1/query"
ISC_PARSER_VERSION = "eq1.isc.fdsn.quakeml.v1"
ISC_ALLOWED_MEDIA = ("application/xml", "text/xml")
ALLOWED_ISC_PRODUCTS = frozenset({"isc-bulletin-fdsn-v1"})
MAX_PAGE_LIMIT = 100
MAX_PAGES = 3


def may_persist_isc(product_id: str) -> bool:
    """Fail-closed license gate for ISC products (ISC-CEL and unknown products blocked)."""
    return product_id in ALLOWED_ISC_PRODUCTS


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def _child(elem: ET.Element, name: str) -> ET.Element | None:
    for node in elem:
        if _local_name(node.tag) == name:
            return node
    return None


def _children(elem: ET.Element, name: str) -> list[ET.Element]:
    return [node for node in elem if _local_name(node.tag) == name]


def _text(elem: ET.Element | None) -> str | None:
    if elem is None or elem.text is None:
        return None
    val = elem.text.strip()
    return val or None


def _opt_float(raw: str | None) -> float | None:
    if raw is None:
        return None
    try:
        val = float(raw)
        return val if isfinite(val) else None
    except ValueError:
        return None


def _opt_int(raw: str | None) -> int | None:
    if raw is None:
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def _parse_iso_utc(raw: str | None) -> datetime | None:
    if raw is None:
        return None
    text = raw.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    dt = datetime.fromisoformat(text)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _extract_event_id(public_id: str) -> str:
    for marker in ("event_id=", "eventid=", "evid="):
        if marker in public_id:
            return public_id.split(marker, 1)[1].strip()
    return public_id.rsplit("/", 1)[-1].strip()


def _map_review_status(raw: str | None) -> ReviewStatus:
    if raw is None:
        return ReviewStatus.UNKNOWN
    mapping = {
        "reviewed": ReviewStatus.REVIEWED,
        "preliminary": ReviewStatus.PRELIMINARY,
        "final": ReviewStatus.FINAL,
        "confirmed": ReviewStatus.REVIEWED,
        "rejected": ReviewStatus.DELETED,
    }
    return mapping.get(raw.strip().lower(), ReviewStatus.UNKNOWN)


def parse_isc_quakeml(
    body: bytes,
    *,
    retrieved_at: datetime,
    product_id: str = "isc-bulletin-fdsn-v1",
) -> ParseResult:
    """Parse ISC FDSN QuakeML XML safely (rejecting DTD/XXE) with full metadata."""
    if not may_persist_isc(product_id):
        raise PermissionError(
            f"ISC product {product_id!r} is not authorized for persistence"
        )
    if b"<!DOCTYPE" in body[:2048] or b"<!ENTITY" in body[:2048]:
        raise ValueError("XML DTD/ENTITY declarations are rejected")

    root = ET.fromstring(body)
    event_params = _child(root, "eventParameters")
    if event_params is None:
        raise ValueError("QuakeML missing eventParameters")
    events = _children(event_params, "event")

    records: list[EarthquakeProviderRecord] = []
    invalid_count = 0

    for ev in events:
        try:
            public_id = ev.attrib.get("publicID", "")
            ext_id = _extract_event_id(public_id)
            if not ext_id:
                raise ValueError("Missing ISC event publicID")

            pref_origin_id = _text(_child(ev, "preferredOriginID"))
            pref_mag_id = _text(_child(ev, "preferredMagnitudeID"))
            origins = _children(ev, "origin")
            if not origins:
                raise ValueError("ISC event has no origins")

            preferred_origin = next(
                (o for o in origins if o.attrib.get("publicID") == pref_origin_id),
                origins[0],
            )
            alt_origins_count = max(0, len(origins) - 1)

            time_el = _child(preferred_origin, "time")
            origin_time = _parse_iso_utc(
                _text(_child(time_el, "value")) if time_el is not None else None
            )
            origin_time_unc = _opt_float(
                _text(_child(time_el, "uncertainty")) if time_el is not None else None
            )

            lat_el = _child(preferred_origin, "latitude")
            lon_el = _child(preferred_origin, "longitude")
            lat = _opt_float(
                _text(_child(lat_el, "value")) if lat_el is not None else None
            )
            lon = _opt_float(
                _text(_child(lon_el, "value")) if lon_el is not None else None
            )
            if origin_time is None or lat is None or lon is None:
                raise ValueError("Missing ISC origin time/lat/lon")

            # Depth in QuakeML is in metres; convert to km. Missing stays None!
            depth_el = _child(preferred_origin, "depth")
            depth_m = _opt_float(
                _text(_child(depth_el, "value")) if depth_el is not None else None
            )
            depth_km = (depth_m / 1000.0) if depth_m is not None else None
            depth_unc_m = _opt_float(
                _text(_child(depth_el, "uncertainty")) if depth_el is not None else None
            )
            vertical_unc_km = (
                (depth_unc_m / 1000.0) if depth_unc_m is not None else None
            )
            depth_type = _text(_child(preferred_origin, "depthType"))
            depth_fixed: bool | None = None
            if depth_type is not None:
                dt_lower = depth_type.lower()
                if "operator" in dt_lower or "fixed" in dt_lower:
                    depth_fixed = True
                elif (
                    "location" in dt_lower
                    or "phase" in dt_lower
                    or "modeling" in dt_lower
                ):
                    depth_fixed = False

            # Horizontal uncertainty from originUncertainty (metres -> km).
            hor_unc_km: float | None = None
            ou_el = _child(preferred_origin, "originUncertainty")
            if ou_el is not None:
                hm = _opt_float(
                    _text(_child(ou_el, "horizontalUncertainty"))
                    or _text(_child(ou_el, "maxHorizontalUncertainty"))
                )
                if hm is not None:
                    hor_unc_km = hm / 1000.0

            quality_el = _child(preferred_origin, "quality")
            station_count = (
                _opt_int(_text(_child(quality_el, "usedStationCount")))
                if quality_el is not None
                else None
            )
            az_gap = (
                _opt_float(_text(_child(quality_el, "azimuthalGap")))
                if quality_el is not None
                else None
            )
            rms = (
                _opt_float(_text(_child(quality_el, "standardError")))
                if quality_el is not None
                else None
            )

            eval_status = _text(_child(preferred_origin, "evaluationStatus"))
            creation_el = _child(preferred_origin, "creationInfo")
            source_agency = (
                _text(_child(creation_el, "author"))
                or _text(_child(creation_el, "agencyID"))
                if creation_el is not None
                else None
            )

            # Parse all magnitudes; keep preferred + alternative magnitudes list.
            mag_elems = _children(ev, "magnitude")
            all_mags: list[MagnitudeMeasurement] = []
            preferred_mag: MagnitudeMeasurement | None = None
            for m_el in mag_elems:
                val_el = _child(m_el, "mag")
                m_val = _opt_float(
                    _text(_child(val_el, "value")) if val_el is not None else None
                )
                if m_val is None:
                    continue
                m_unc = _opt_float(
                    _text(_child(val_el, "uncertainty")) if val_el is not None else None
                )
                m_type = _text(_child(m_el, "type"))
                m_ci = _child(m_el, "creationInfo")
                m_agency = (
                    _text(_child(m_ci, "author")) or _text(_child(m_ci, "agencyID"))
                    if m_ci is not None
                    else None
                )
                is_pref = bool(
                    pref_mag_id and m_el.attrib.get("publicID") == pref_mag_id
                )
                meas = MagnitudeMeasurement(
                    value=m_val,
                    magnitude_type=m_type,
                    uncertainty=m_unc,
                    agency=m_agency,
                    is_preferred=is_pref,
                )
                all_mags.append(meas)
                if is_pref and preferred_mag is None:
                    preferred_mag = meas
            if preferred_mag is None and all_mags:
                preferred_mag = all_mags[0]

            desc_el = _child(ev, "description")
            desc_text = _text(_child(desc_el, "text")) if desc_el is not None else None
            place = desc_text[:250] if desc_text else None
            ev_type = _text(_child(ev, "type"))

            raw_summary = {
                "publicID": public_id,
                "preferredOriginID": pref_origin_id,
                "preferredMagnitudeID": pref_mag_id,
                "depthType": depth_type,
                "evaluationStatus": eval_status,
                "originCount": len(origins),
                "magnitudeCount": len(all_mags),
            }

            record = EarthquakeProviderRecord(
                provider="isc",
                product_id=product_id,
                provider_event_id=ext_id,
                origin_time=origin_time,
                latitude=lat,
                longitude=lon,
                depth_km=depth_km,
                depth_fixed=depth_fixed,
                magnitude=preferred_mag.value if preferred_mag else None,
                magnitude_type=preferred_mag.magnitude_type if preferred_mag else None,
                magnitude_uncertainty=preferred_mag.uncertainty
                if preferred_mag
                else None,
                horizontal_uncertainty_km=hor_unc_km,
                vertical_uncertainty_km=vertical_unc_km,
                origin_time_uncertainty_s=origin_time_unc,
                event_type=ev_type,
                review_status=_map_review_status(eval_status),
                station_count=station_count,
                azimuthal_gap_deg=az_gap,
                rms_residual_s=rms,
                source_agency=source_agency or "ISC",
                place=place,
                published_at=None,
                updated_at=None,
                retrieved_at=retrieved_at,
                alternative_origins_count=alt_origins_count,
                alternative_magnitudes=tuple(all_mags),
                raw_payload=raw_summary,
                license_ref=ISC_LICENSE_URL,
                attribution="International Seismological Centre (ISC), https://doi.org/10.31905/D808B830",
                rights_status=RightsStatus.ACADEMIC_CITATION_REQUIRED,
            )
            records.append(record)
        except (KeyError, TypeError, ValueError):
            invalid_count += 1

    return ParseResult(
        records=tuple(records),
        invalid_count=invalid_count,
        raw_count=len(events),
    )


async def fetch_isc_bulletin(
    client: EarthquakeHttpClient,
    *,
    start: datetime,
    end: datetime,
    bbox: BoundingBox,
    min_magnitude: float | None = None,
    max_magnitude: float | None = None,
    include_all_origins: bool = True,
    include_all_magnitudes: bool = True,
    limit: int = 50,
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
            "format": "xml",
            "starttime": start.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S"),
            "endtime": end.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S"),
            "minlongitude": str(bbox.west),
            "maxlongitude": str(bbox.east),
            "minlatitude": str(bbox.south),
            "maxlatitude": str(bbox.north),
            "includeallorigins": "true" if include_all_origins else "false",
            "includeallmagnitudes": "true" if include_all_magnitudes else "false",
            "orderby": "time-asc",
            "limit": str(page_limit),
            "offset": str(offset),
        }
        if min_magnitude is not None:
            params["minmagnitude"] = str(min_magnitude)
        if max_magnitude is not None:
            params["maxmagnitude"] = str(max_magnitude)

        url = httpx.URL(ISC_BASE_URL, params=params)
        resp = await client.get("isc", url, allowed_media=ISC_ALLOWED_MEDIA)
        responses.append(resp)
        if resp.status_code == 204 or not resp.body:
            break
        parsed = parse_isc_quakeml(resp.body, retrieved_at=resp.retrieved_at)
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
        provider="isc",
        product_id="isc-bulletin-fdsn-v1",
        responses=tuple(responses),
        records=tuple(all_records),
        downloaded_count=downloaded,
        invalid_count=invalid,
        normalized_sha256=norm_hash,
    )
