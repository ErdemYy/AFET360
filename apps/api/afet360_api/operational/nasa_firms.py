"""Bounded retrieval, path-redacted URL handling, and CSV normalization for NASA FIRMS VIIRS."""

import csv
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from hashlib import sha256
from io import StringIO
import json
from math import isfinite
import re

import httpx

from afet360_api.config import Settings
from afet360_api.science.spatial import GeoPoint

from .contracts import ErrorClass, FirmsPayload, JobError
from .firms_catalog import (
    ConfidenceClass,
    FirmsSourceId,
    MAX_BBOX_SPAN_DEG,
    PILOT_BBOXES,
    PilotBbox,
    VIIRS_MANDATORY_FIELDS,
    VIIRS_SOURCES,
)
from .probe_contracts import RETRYABLE, ProbeError
from .probe_targets import Endpoint, InvalidDocument, ProbeFailure
from .provider_http import HttpDocument, ProviderHttpClient

AREA_BASE_URL = "https://firms.modaps.eosdis.nasa.gov/api/area/csv"
_KEY_PATH_RE = re.compile(
    r"(/api/(?:area|data_availability)/csv/)([A-Za-z0-9_-]{8,128})(/)"
)
_KEY_QUERY_RE = re.compile(r"(MAP_KEY=)([A-Za-z0-9_-]{8,128})", re.IGNORECASE)
_ACQ_DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_ACQ_TIME_RE = re.compile(r"^[0-9]{1,4}$")
_COLLECTION_RE = re.compile(r"[0-9]+(?:\.[0-9]+)?")
_SATELLITE_CODES = {
    "Suomi-NPP": {"N"},
    "NOAA-20": {"N20", "1"},
    "NOAA-21": {"N21", "2"},
}
_CONFIDENCE_MAP: dict[str, ConfidenceClass] = {
    "l": "LOW",
    "low": "LOW",
    "n": "NOMINAL",
    "nominal": "NOMINAL",
    "h": "HIGH",
    "high": "HIGH",
}
_FUTURE_TOLERANCE = timedelta(minutes=15)


def redact_firms_url(url: str | httpx.URL) -> str:
    """Redact NASA FIRMS MAP_KEY from URL path segments and query parameters."""
    text = str(url)
    text = _KEY_PATH_RE.sub(r"\1[REDACTED]\3", text)
    text = _KEY_QUERY_RE.sub(r"\1[REDACTED]", text)
    return text


def redact_secret(text: str, secret: str | None = None) -> str:
    masked = redact_firms_url(text)
    if secret:
        masked = masked.replace(secret, "[REDACTED]")
    return masked


def validate_bbox(west: float, south: float, east: float, north: float) -> None:
    if not all(isfinite(v) for v in (west, south, east, north)):
        raise ValueError("Bounding box coordinates must be finite")
    if not (-180.0 <= west < east <= 180.0 and -90.0 <= south < north <= 90.0):
        raise ValueError("Bounding box must satisfy -180<=west<east<=180 and -90<=south<north<=90")
    if (east - west) > MAX_BBOX_SPAN_DEG or (north - south) > MAX_BBOX_SPAN_DEG:
        raise ValueError("Bounding box exceeds bounded pilot span")


def parse_acq_utc(acq_date_raw: str, acq_time_raw: str) -> datetime:
    """Combine FIRMS acq_date (YYYY-MM-DD) and acq_time (HHMM UTC, zero-padded)."""
    d_str = acq_date_raw.strip()
    t_str = acq_time_raw.strip()
    if _ACQ_DATE_RE.fullmatch(d_str) is None or _ACQ_TIME_RE.fullmatch(t_str) is None:
        raise InvalidDocument()
    parsed_date = date.fromisoformat(d_str)
    padded = t_str.zfill(4)
    hour = int(padded[:2])
    minute = int(padded[2:])
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise InvalidDocument()
    return datetime(
        parsed_date.year,
        parsed_date.month,
        parsed_date.day,
        hour,
        minute,
        tzinfo=UTC,
    )


def normalize_viirs_confidence(raw: str) -> tuple[str, ConfidenceClass]:
    cleaned = raw.strip()
    mapped = _CONFIDENCE_MAP.get(cleaned.lower())
    if mapped is None:
        raise InvalidDocument()
    return cleaned, mapped


def _parse_float(raw: str) -> float:
    cleaned = raw.strip()
    if not cleaned:
        raise InvalidDocument()
    val = float(cleaned)
    if not isfinite(val):
        raise InvalidDocument()
    return val


@dataclass(frozen=True)
class NormalizedHotspot:
    external_id: str
    source_id: FirmsSourceId
    observed_at: datetime
    location: GeoPoint
    satellite: str
    instrument: str
    bright_ti4_k: float
    bright_ti5_k: float
    scan_km: float
    track_km: float
    raw_confidence: str
    confidence_class: ConfidenceClass
    product_version: str
    frp_mw: float
    daynight: str
    anomaly_type: int | None


@dataclass(frozen=True)
class ParsedFirmsBatch:
    source_id: FirmsSourceId
    header: tuple[str, ...]
    hotspots: tuple[NormalizedHotspot, ...]
    rejected_count: int
    duplicate_count: int
    canonical_checksum: str

    @property
    def accepted_count(self) -> int:
        return len(self.hotspots)

    @property
    def is_empty_valid(self) -> bool:
        return len(self.hotspots) == 0 and self.rejected_count == 0


@dataclass(frozen=True)
class FirmsRetrieval:
    redacted_url: str
    document: HttpDocument
    batch: ParsedFirmsBatch

    @property
    def request_signature(self) -> str:
        # Derived strictly from the redacted URL — MAP_KEY never enters the hash.
        return sha256(self.redacted_url.encode("ascii")).hexdigest()


def _detect_http_200_error(text: str) -> None:
    stripped = text.strip()
    if not stripped:
        raise InvalidDocument()
    lowered = stripped.lower()
    if "invalid map_key" in lowered or "invalid map key" in lowered or "unauthorized" in lowered:
        raise ProbeFailure(ProbeError.HTTP_AUTH, 200)
    if (
        "exceeded" in lowered
        and ("transaction" in lowered or "limit" in lowered or "quota" in lowered)
    ) or "too many requests" in lowered:
        raise ProbeFailure(ProbeError.RATE_LIMIT, 200)
    if lowered.startswith(("<!doctype", "<html", "error", "invalid ")):
        raise InvalidDocument()


def parse_firms_csv(
    body: bytes,
    *,
    source_id: FirmsSourceId,
    bbox: PilotBbox,
    retrieved_at: datetime,
) -> ParsedFirmsBatch:
    if source_id not in VIIRS_SOURCES:
        raise InvalidDocument()
    spec = VIIRS_SOURCES[source_id]
    try:
        text = body.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise InvalidDocument() from None
    # Error messages are document-level. Data fields and unknown columns may contain text.
    _detect_http_200_error(text.lstrip().partition("\n")[0])

    reader = csv.reader(StringIO(text, newline=""), strict=True)
    rows = list(reader)
    if not rows:
        raise InvalidDocument()
    header = [col.strip() for col in rows[0]]
    if not header or len(set(header)) != len(header):
        raise InvalidDocument()
    if not set(VIIRS_MANDATORY_FIELDS).issubset(header):
        raise InvalidDocument()

    col_index = {name: idx for idx, name in enumerate(header)}
    max_allowed_time = retrieved_at.astimezone(UTC) + _FUTURE_TOLERANCE
    seen_ids: set[str] = set()
    accepted: list[NormalizedHotspot] = []
    rejected_count = 0
    duplicate_count = 0

    for raw_row in rows[1:]:
        if not raw_row:
            continue
        if len(raw_row) != len(header):
            rejected_count += 1
            continue
        try:
            lat = _parse_float(raw_row[col_index["latitude"]])
            lon = _parse_float(raw_row[col_index["longitude"]])
            if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
                raise InvalidDocument()
            if not bbox.contains(lon, lat):
                raise InvalidDocument()
            observed_at = parse_acq_utc(
                raw_row[col_index["acq_date"]], raw_row[col_index["acq_time"]]
            )
            if observed_at > max_allowed_time:
                raise InvalidDocument()
            bright_ti4 = _parse_float(raw_row[col_index["bright_ti4"]])
            bright_ti5 = _parse_float(raw_row[col_index["bright_ti5"]])
            if not (150.0 <= bright_ti4 <= 600.0 and 150.0 <= bright_ti5 <= 600.0):
                raise InvalidDocument()
            scan = _parse_float(raw_row[col_index["scan"]])
            track = _parse_float(raw_row[col_index["track"]])
            if scan <= 0.0 or track <= 0.0:
                raise InvalidDocument()
            frp = _parse_float(raw_row[col_index["frp"]])
            if frp < 0.0:
                raise InvalidDocument()
            satellite = raw_row[col_index["satellite"]].strip()
            instrument = raw_row[col_index["instrument"]].strip()
            version = raw_row[col_index["version"]].strip()
            daynight = raw_row[col_index["daynight"]].strip().upper()
            collection = _COLLECTION_RE.fullmatch(
                version.removesuffix("NRT") if spec.product_family == "NRT" else version
            )
            if collection is None:
                raise InvalidDocument()
            if (
                satellite not in _SATELLITE_CODES[spec.satellite]
                or instrument.upper() != spec.instrument
                or (spec.product_family == "NRT" and not version.endswith("NRT"))
            ):
                raise InvalidDocument()
            if daynight not in {"D", "N"}:
                raise InvalidDocument()
            raw_conf, conf_class = normalize_viirs_confidence(
                raw_row[col_index["confidence"]]
            )
            anomaly_type: int | None = None
            if "type" in col_index:
                type_raw = raw_row[col_index["type"]].strip()
                if type_raw:
                    if not type_raw.isdigit():
                        raise InvalidDocument()
                    anomaly_type = int(type_raw)
                    if anomaly_type not in {0, 1, 2, 3}:
                        raise InvalidDocument()
            # FIRMS has no row ID. Only identical normalized observations can be collapsed.
            row_identity = (
                source_id, satellite, spec.instrument, observed_at.isoformat(),
                lon, lat, version, bright_ti4, bright_ti5, scan, track, frp,
                raw_conf, conf_class, daynight, anomaly_type,
            )
            encoded_identity = json.dumps(row_identity, separators=(",", ":"), allow_nan=False)
            ext_id = sha256(encoded_identity.encode("utf-8")).hexdigest()[:40]
            if ext_id in seen_ids:
                duplicate_count += 1
                continue
            seen_ids.add(ext_id)
            accepted.append(
                NormalizedHotspot(
                    external_id=ext_id,
                    source_id=source_id,
                    observed_at=observed_at,
                    location=GeoPoint(type="Point", coordinates=(lon, lat)),
                    satellite=satellite,
                    instrument="VIIRS",
                    bright_ti4_k=bright_ti4,
                    bright_ti5_k=bright_ti5,
                    scan_km=scan,
                    track_km=track,
                    raw_confidence=raw_conf,
                    confidence_class=conf_class,
                    product_version=version,
                    frp_mw=frp,
                    daynight=daynight,
                    anomaly_type=anomaly_type,
                )
            )
        except (InvalidDocument, ValueError):
            rejected_count += 1

    accepted.sort(key=lambda item: (item.observed_at.isoformat(), item.external_id))
    canonical_payload = {
        "source_id": source_id,
        "bbox": bbox.api_param(),
        "header": sorted(header),
        "rows": [
            {
                "external_id": h.external_id,
                "observed_at": h.observed_at.isoformat(),
                "lon": h.location.coordinates[0],
                "lat": h.location.coordinates[1],
                "satellite": h.satellite,
                "bright_ti4_k": h.bright_ti4_k,
                "bright_ti5_k": h.bright_ti5_k,
                "scan_km": h.scan_km,
                "track_km": h.track_km,
                "raw_confidence": h.raw_confidence,
                "confidence_class": h.confidence_class,
                "version": h.product_version,
                "frp_mw": h.frp_mw,
                "daynight": h.daynight,
                "anomaly_type": h.anomaly_type,
            }
            for h in accepted
        ],
    }
    canonical_checksum = sha256(
        json.dumps(
            canonical_payload,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    ).hexdigest()

    return ParsedFirmsBatch(
        source_id=source_id,
        header=tuple(header),
        hotspots=tuple(accepted),
        rejected_count=rejected_count,
        duplicate_count=duplicate_count,
        canonical_checksum=canonical_checksum,
    )


def firms_area_url(payload: FirmsPayload, map_key: str) -> httpx.URL:
    bbox = PILOT_BBOXES[payload.bbox_id]
    validate_bbox(bbox.west, bbox.south, bbox.east, bbox.north)
    parts = [
        AREA_BASE_URL,
        map_key,
        payload.source_id,
        bbox.api_param(),
        str(payload.day_range),
    ]
    if payload.date is not None:
        parts.append(payload.date.isoformat())
    return httpx.URL("/".join(parts))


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
            ProbeError.MISSING_CREDENTIAL
            | ProbeError.HTTP_AUTH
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


class NasaFirmsAdapter:
    def __init__(self, client: ProviderHttpClient, settings: Settings) -> None:
        self.client = client
        self.settings = settings

    async def fetch(self, payload: FirmsPayload) -> FirmsRetrieval:
        if not self.settings.firms_map_key_configured():
            raise JobError(ErrorClass.CONFIGURATION_ERROR)
        assert self.settings.nasa_firms_map_key is not None
        key = self.settings.nasa_firms_map_key.get_secret_value()
        bbox = PILOT_BBOXES[payload.bbox_id]
        url = firms_area_url(payload, key)
        redacted = redact_firms_url(url)
        parsed: ParsedFirmsBatch | None = None

        def validate(body: bytes) -> int:
            nonlocal parsed
            parsed = parse_firms_csv(
                body,
                source_id=payload.source_id,
                bbox=bbox,
                retrieved_at=datetime.now(UTC),
            )
            return parsed.accepted_count

        try:
            document = await self.client.fetch_firms(
                Endpoint(url, ("text/csv", "text/plain"), validate, min_interval=1.0)
            )
            assert parsed is not None
            return FirmsRetrieval(redacted, document, parsed)
        except ProbeFailure as exc:
            raise as_job_error(exc) from None
        except InvalidDocument:
            raise JobError(ErrorClass.VALIDATION_ERROR) from None
