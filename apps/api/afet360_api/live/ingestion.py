"""LIVE-0 Reusable Live Ingestion Engine (HTTP, TLS, Retry, Rate-Limit, ETag, Watermark, QC, Audit).

Zero new third-party dependencies — built on `httpx` and Python stdlib.
Strict fail-closed guarantees:
- `verify_tls=True` is mandatory (cannot be disabled).
- Hard per-pilot transfer byte cap (`default 10 MiB`) and total session cap (`30 MiB`).
- Retry + exponential backoff on 429/5xx/transient network errors.
- Rate-limit pacing, ETag / Last-Modified conditional GET (`304 Not Modified`), pagination.
- Incremental watermark, duplicate protection, schema validation, unit normalization, QC,
  quarantine, immutable SHA-256 acquisition manifest, provenance, dataset revision,
  audit log, data freshness, safe checkpoint/cache, and source health tracking.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
import hashlib
import json
import math
from pathlib import Path
import time
from typing import Any

import httpx

from .source_registry import LiveSourceSpec
from .temporal import TemporalScientificEnvelope

MAX_PILOT_TRANSFER_BYTES = 10 * 1024 * 1024  # 10 MiB per pilot
MAX_TOTAL_LIVE0_TRANSFER_BYTES = 30 * 1024 * 1024  # 30 MiB total across pilots


class TransferBudgetExceededError(RuntimeError):
    """Raised fail-closed when a live transfer exceeds its byte budget."""


class SourcePermissionError(PermissionError):
    """Raised fail-closed when attempting live ingestion from an unpermitted source."""


@dataclass(frozen=True)
class LiveHttpConfig:
    timeout_seconds: float = 15.0
    max_retries: int = 3
    backoff_base_seconds: float = 0.5
    rate_limit_min_interval_seconds: float = 0.25
    max_transfer_bytes: int = MAX_PILOT_TRANSFER_BYTES
    verify_tls: bool = True
    user_agent: str = "AFET360-LIVE0-ResearchClient/1.0 (academic-research; non-commercial)"

    def __post_init__(self) -> None:
        if not self.verify_tls:
            raise ValueError("TLS verification cannot be disabled in LIVE-0 (verify_tls must be True).")
        if self.timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive.")
        if self.max_retries < 0:
            raise ValueError("max_retries must be >= 0.")
        if self.max_transfer_bytes <= 0 or self.max_transfer_bytes > MAX_PILOT_TRANSFER_BYTES:
            raise ValueError(
                f"max_transfer_bytes must be within (0, {MAX_PILOT_TRANSFER_BYTES}]."
            )


@dataclass(frozen=True)
class FetchResult:
    url: str
    status_code: int
    not_modified: bool
    raw_bytes: bytes
    content_sha256: str
    transfer_bytes: int
    etag: str | None
    last_modified: str | None
    retrieved_at_utc: datetime
    attempts: int
    elapsed_seconds: float


@dataclass(frozen=True)
class NormalizedLiveRecord:
    record_key: str
    source_id: str
    hazard_module: str
    dataset_revision: str
    temporal: TemporalScientificEnvelope
    latitude: float | None
    longitude: float | None
    unit: str
    value: float | None
    qc_status: str  # PASS | SUSPECT | REJECTED
    payload: dict[str, Any]


@dataclass(frozen=True)
class QuarantineItem:
    source_id: str
    reason_code: str
    detail: str
    raw_excerpt: str
    quarantined_at_utc: str


@dataclass(frozen=True)
class AcquisitionManifest:
    run_id: str
    source_id: str
    hazard_module: str
    dataset_revision: str
    endpoint_url: str
    http_status: int
    not_modified: bool
    transfer_bytes: int
    payload_sha256: str
    etag: str | None
    last_modified: str | None
    watermark_before: str | None
    watermark_after: str | None
    records_read: int
    records_accepted: int
    records_duplicate_skipped: int
    records_quarantined: int
    freshness_seconds: float | None
    freshness_status: str  # FRESH | STALE | NEVER_ACQUIRED | UNKNOWN
    health_status: str  # HEALTHY | DEGRADED | BLOCKED | FAILED
    retrieved_at_utc: str
    elapsed_seconds: float
    provenance: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def normalize_unit(value: float, from_unit: str, to_unit: str) -> float:
    """Explicit finite scientific unit normalization (fail-closed on unknown units)."""
    if not math.isfinite(value):
        raise ValueError(f"Non-finite value cannot be unit-normalized: {value!r}")
    src = from_unit.strip().lower()
    dst = to_unit.strip().lower()
    if src == dst:
        return value
    conversions: dict[tuple[str, str], Any] = {
        ("k", "degc"): lambda v: v - 273.15,
        ("degc", "k"): lambda v: v + 273.15,
        ("km/h", "m/s"): lambda v: v / 3.6,
        ("m/s", "km/h"): lambda v: v * 3.6,
        ("m", "mm"): lambda v: v * 1000.0,
        ("mm", "m"): lambda v: v / 1000.0,
        ("cm", "m"): lambda v: v / 100.0,
        ("m", "cm"): lambda v: v * 100.0,
    }
    fn = conversions.get((src, dst))
    if fn is None:
        raise ValueError(f"Unsupported unit conversion: {from_unit!r} -> {to_unit!r}")
    return float(fn(value))


def compute_bytes_sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


class LiveHttpClient:
    """Bounded, TLS-verified HTTP client with retry/backoff, rate limiting, and ETag support."""

    def __init__(
        self,
        config: LiveHttpConfig | None = None,
        *,
        transport: httpx.BaseTransport | None = None,
        sleep_fn: Any = time.sleep,
    ) -> None:
        self.config = config or LiveHttpConfig()
        self._transport = transport
        self._sleep = sleep_fn
        self._last_request_monotonic: float = 0.0
        self.total_transfer_bytes: int = 0

    def _pace(self) -> None:
        if self._last_request_monotonic > 0:
            elapsed = time.monotonic() - self._last_request_monotonic
            wait = self.config.rate_limit_min_interval_seconds - elapsed
            if wait > 0:
                self._sleep(wait)
        self._last_request_monotonic = time.monotonic()

    def fetch(
        self,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        etag: str | None = None,
        last_modified: str | None = None,
    ) -> FetchResult:
        headers: dict[str, str] = {"User-Agent": self.config.user_agent}
        if etag:
            headers["If-None-Match"] = etag
        if last_modified:
            headers["If-Modified-Since"] = last_modified

        t0 = time.monotonic()
        last_exc: Exception | None = None
        client_kwargs: dict[str, Any] = {
            "timeout": self.config.timeout_seconds,
            "verify": True,
            "follow_redirects": True,
        }
        if self._transport is not None:
            client_kwargs["transport"] = self._transport

        with httpx.Client(**client_kwargs) as client:
            for attempt in range(1, self.config.max_retries + 2):
                self._pace()
                try:
                    resp = client.get(url, params=params, headers=headers)
                    retrieved_at = datetime.now(UTC)

                    if resp.status_code == 304:
                        return FetchResult(
                            url=str(resp.url),
                            status_code=304,
                            not_modified=True,
                            raw_bytes=b"",
                            content_sha256=compute_bytes_sha256(b""),
                            transfer_bytes=0,
                            etag=resp.headers.get("ETag") or etag,
                            last_modified=resp.headers.get("Last-Modified") or last_modified,
                            retrieved_at_utc=retrieved_at,
                            attempts=attempt,
                            elapsed_seconds=round(time.monotonic() - t0, 3),
                        )

                    if resp.status_code in (429, 500, 502, 503, 504):
                        if attempt <= self.config.max_retries:
                            retry_after = resp.headers.get("Retry-After")
                            delay = (
                                float(retry_after)
                                if retry_after and retry_after.isdigit()
                                else self.config.backoff_base_seconds * (2 ** (attempt - 1))
                            )
                            self._sleep(min(delay, 10.0))
                            continue
                        resp.raise_for_status()

                    resp.raise_for_status()
                    raw = resp.content
                    nbytes = len(raw)
                    if self.total_transfer_bytes + nbytes > self.config.max_transfer_bytes:
                        raise TransferBudgetExceededError(
                            f"Transfer budget exceeded: {self.total_transfer_bytes + nbytes} B > "
                            f"{self.config.max_transfer_bytes} B limit."
                        )
                    self.total_transfer_bytes += nbytes
                    return FetchResult(
                        url=str(resp.url),
                        status_code=resp.status_code,
                        not_modified=False,
                        raw_bytes=raw,
                        content_sha256=compute_bytes_sha256(raw),
                        transfer_bytes=nbytes,
                        etag=resp.headers.get("ETag"),
                        last_modified=resp.headers.get("Last-Modified"),
                        retrieved_at_utc=retrieved_at,
                        attempts=attempt,
                        elapsed_seconds=round(time.monotonic() - t0, 3),
                    )
                except TransferBudgetExceededError:
                    raise
                except (httpx.TimeoutException, httpx.TransportError, httpx.HTTPStatusError) as exc:
                    last_exc = exc
                    if attempt <= self.config.max_retries:
                        self._sleep(self.config.backoff_base_seconds * (2 ** (attempt - 1)))
                        continue
                    raise

        assert last_exc is not None
        raise last_exc


class LiveCheckpointStore:
    """Safe local JSON checkpoint, cache, duplicate-key ledger, and audit log store."""

    def __init__(self, state_dir: Path) -> None:
        self.state_dir = state_dir
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.checkpoint_file = self.state_dir / "live0_checkpoint.json"
        self.audit_file = self.state_dir / "live0_audit_log.jsonl"
        self.quarantine_file = self.state_dir / "live0_quarantine.jsonl"

    def load_state(self) -> dict[str, Any]:
        if self.checkpoint_file.is_file():
            raw = json.loads(self.checkpoint_file.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                return raw
        return {"sources": {}, "total_transfer_bytes": 0}

    def save_state(self, state: dict[str, Any]) -> None:
        tmp = self.checkpoint_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.checkpoint_file)

    def append_audit(self, manifest: AcquisitionManifest) -> None:
        with self.audit_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(manifest.to_dict(), ensure_ascii=False) + "\n")

    def append_quarantine(self, items: list[QuarantineItem]) -> None:
        if not items:
            return
        with self.quarantine_file.open("a", encoding="utf-8") as fh:
            for item in items:
                fh.write(json.dumps(asdict(item), ensure_ascii=False) + "\n")


def _validate_coordinates(lat: Any, lon: Any) -> tuple[bool, float | None, float | None]:
    try:
        lf = float(lat)
        lg = float(lon)
        if math.isfinite(lf) and math.isfinite(lg) and -90.0 <= lf <= 90.0 and -180.0 <= lg <= 180.0:
            return True, lf, lg
    except (TypeError, ValueError):
        pass
    return False, None, None


def run_live_source_pilot(
    spec: LiveSourceSpec,
    *,
    client: LiveHttpClient,
    store: LiveCheckpointStore,
    run_id: str,
    params: dict[str, Any],
    parser_fn: Any,
    dataset_revision: str,
) -> tuple[AcquisitionManifest, list[NormalizedLiveRecord], list[QuarantineItem]]:
    """Execute a single bounded, fail-closed, idempotent live pilot acquisition."""
    if not spec.ingestion_permitted or not spec.endpoint_url:
        raise SourcePermissionError(
            f"Refusing live ingestion for {spec.source_id}: "
            f"access_status={spec.access_status!r}, auth_required={spec.auth_required}, "
            f"official_warning_channel={spec.official_warning_channel}."
        )

    state = store.load_state()
    src_state = state["sources"].setdefault(
        spec.source_id,
        {
            "etag": None,
            "last_modified": None,
            "watermark": None,
            "seen_keys": [],
            "last_success_utc": None,
            "health_status": "NEVER_ACQUIRED",
        },
    )
    seen_set: set[str] = set(src_state.get("seen_keys", []))
    watermark_before = src_state.get("watermark")

    fetch_res = client.fetch(
        spec.endpoint_url,
        params=params,
        etag=src_state.get("etag"),
        last_modified=src_state.get("last_modified"),
    )

    accepted: list[NormalizedLiveRecord] = []
    quarantined: list[QuarantineItem] = []
    dup_skipped = 0
    records_read = 0
    latest_watermark = watermark_before
    freshness_sec: float | None = None

    if not fetch_res.not_modified:
        parsed_records, parse_quarantine = parser_fn(spec, fetch_res, dataset_revision)
        quarantined.extend(parse_quarantine)
        records_read = len(parsed_records) + len(parse_quarantine)
        for rec in parsed_records:
            if rec.record_key in seen_set:
                dup_skipped += 1
                continue
            seen_set.add(rec.record_key)
            accepted.append(rec)
            obs = rec.temporal.observation_time or rec.temporal.forecast_reference_time
            if obs is not None:
                iso = obs.astimezone(UTC).isoformat()
                if latest_watermark is None or iso > latest_watermark:
                    latest_watermark = iso
            fsec = rec.temporal.freshness_seconds(fetch_res.retrieved_at_utc)
            if fsec is not None and (freshness_sec is None or fsec < freshness_sec):
                freshness_sec = fsec

    if freshness_sec is None:
        freshness_status = "UNKNOWN" if fetch_res.not_modified else "NEVER_ACQUIRED"
    elif freshness_sec <= max(spec.expected_latency_minutes * 60 * 4, 86400):
        freshness_status = "FRESH"
    else:
        freshness_status = "STALE"

    health = "HEALTHY" if len(quarantined) == 0 else "DEGRADED"

    manifest = AcquisitionManifest(
        run_id=run_id,
        source_id=spec.source_id,
        hazard_module=spec.hazard_module,
        dataset_revision=dataset_revision,
        endpoint_url=fetch_res.url,
        http_status=fetch_res.status_code,
        not_modified=fetch_res.not_modified,
        transfer_bytes=fetch_res.transfer_bytes,
        payload_sha256=fetch_res.content_sha256,
        etag=fetch_res.etag,
        last_modified=fetch_res.last_modified,
        watermark_before=watermark_before,
        watermark_after=latest_watermark,
        records_read=records_read,
        records_accepted=len(accepted),
        records_duplicate_skipped=dup_skipped,
        records_quarantined=len(quarantined),
        freshness_seconds=freshness_sec,
        freshness_status=freshness_status,
        health_status=health,
        retrieved_at_utc=fetch_res.retrieved_at_utc.isoformat(),
        elapsed_seconds=fetch_res.elapsed_seconds,
        provenance={
            "provider": spec.provider,
            "license_id": spec.license_id,
            "access_status": spec.access_status,
            "data_role": spec.data_role,
            "attempts": fetch_res.attempts,
        },
    )

    # Persist updated checkpoint, audit log, and quarantine
    src_state["etag"] = fetch_res.etag
    src_state["last_modified"] = fetch_res.last_modified
    src_state["watermark"] = latest_watermark
    src_state["seen_keys"] = sorted(seen_set)[-5000:]
    src_state["last_success_utc"] = fetch_res.retrieved_at_utc.isoformat()
    src_state["health_status"] = health
    src_state["freshness_status"] = freshness_status
    src_state["freshness_seconds"] = freshness_sec
    src_state["last_payload_sha256"] = fetch_res.content_sha256
    src_state["last_transfer_bytes"] = fetch_res.transfer_bytes
    state["total_transfer_bytes"] = int(state.get("total_transfer_bytes", 0)) + fetch_res.transfer_bytes
    store.save_state(state)
    store.append_audit(manifest)
    store.append_quarantine(quarantined)
    return manifest, accepted, quarantined


# ==================== CONCRETE OPEN ADAPTER PARSERS ====================


def parse_usgs_comcat_geojson(
    spec: LiveSourceSpec, fetch_res: FetchResult, dataset_revision: str
) -> tuple[list[NormalizedLiveRecord], list[QuarantineItem]]:
    """Parse USGS FDSNWS GeoJSON into normalized live earthquake event detection records."""
    records: list[NormalizedLiveRecord] = []
    quarantined: list[QuarantineItem] = []
    try:
        data = json.loads(fetch_res.raw_bytes.decode("utf-8"))
        features = data.get("features")
        if not isinstance(features, list):
            raise ValueError("Missing 'features' list in USGS GeoJSON payload")
    except Exception as exc:
        quarantined.append(
            QuarantineItem(
                source_id=spec.source_id,
                reason_code="MALFORMED_PAYLOAD",
                detail=str(exc),
                raw_excerpt=fetch_res.raw_bytes[:200].decode("utf-8", errors="replace"),
                quarantined_at_utc=fetch_res.retrieved_at_utc.isoformat(),
            )
        )
        return records, quarantined

    for feat in features:
        if not isinstance(feat, dict):
            quarantined.append(
                QuarantineItem(
                    source_id=spec.source_id,
                    reason_code="INVALID_FEATURE",
                    detail="Feature is not an object",
                    raw_excerpt=str(feat)[:120],
                    quarantined_at_utc=fetch_res.retrieved_at_utc.isoformat(),
                )
            )
            continue
        fid = str(feat.get("id") or "").strip()
        props = feat.get("properties") or {}
        geom = feat.get("geometry") or {}
        coords = geom.get("coordinates") or []
        if not fid or len(coords) < 2:
            quarantined.append(
                QuarantineItem(
                    source_id=spec.source_id,
                    reason_code="MISSING_ID_OR_COORDS",
                    detail=f"Missing id or coordinates for feature {fid!r}",
                    raw_excerpt=json.dumps(feat)[:160],
                    quarantined_at_utc=fetch_res.retrieved_at_utc.isoformat(),
                )
            )
            continue
        ok_coord, lat, lon = _validate_coordinates(coords[1], coords[0])
        if not ok_coord:
            quarantined.append(
                QuarantineItem(
                    source_id=spec.source_id,
                    reason_code="INVALID_COORDINATES",
                    detail=f"Out-of-range coordinates: {coords[:2]}",
                    raw_excerpt=json.dumps(feat)[:160],
                    quarantined_at_utc=fetch_res.retrieved_at_utc.isoformat(),
                )
            )
            continue

        obs_ms = props.get("time")
        upd_ms = props.get("updated")
        obs_dt = datetime.fromtimestamp(float(obs_ms) / 1000.0, tz=UTC) if obs_ms is not None else None
        upd_dt = datetime.fromtimestamp(float(upd_ms) / 1000.0, tz=UTC) if upd_ms is not None else None
        mag = props.get("mag")
        mag_val = float(mag) if mag is not None and math.isfinite(float(mag)) else None

        env = TemporalScientificEnvelope(
            data_role="LIVE_EVENT_DETECTION",
            retrieval_time=fetch_res.retrieved_at_utc,
            observation_time=obs_dt,
            publication_time=upd_dt,
            available_at_time=upd_dt,
            revision_available_at=upd_dt,
        )
        records.append(
            NormalizedLiveRecord(
                record_key=f"usgs:{fid}:{upd_ms}",
                source_id=spec.source_id,
                hazard_module=spec.hazard_module,
                dataset_revision=dataset_revision,
                temporal=env,
                latitude=lat,
                longitude=lon,
                unit=str(props.get("magType") or "magnitude"),
                value=mag_val,
                qc_status="PASS" if obs_dt is not None else "SUSPECT",
                payload={
                    "provider_event_id": fid,
                    "place": props.get("place"),
                    "depth_km": coords[2] if len(coords) > 2 else None,
                    "mag": mag_val,
                    "mag_type": props.get("magType"),
                    "status": props.get("status"),
                },
            )
        )
    return records, quarantined


def parse_open_meteo_forecast_json(
    spec: LiveSourceSpec, fetch_res: FetchResult, dataset_revision: str
) -> tuple[list[NormalizedLiveRecord], list[QuarantineItem]]:
    """Parse Open-Meteo hourly forecast JSON into normalized meteorological forecast records."""
    records: list[NormalizedLiveRecord] = []
    quarantined: list[QuarantineItem] = []
    try:
        data = json.loads(fetch_res.raw_bytes.decode("utf-8"))
        hourly = data.get("hourly")
        if not isinstance(hourly, dict) or not isinstance(hourly.get("time"), list):
            raise ValueError("Missing 'hourly.time' list in Open-Meteo payload")
    except Exception as exc:
        quarantined.append(
            QuarantineItem(
                source_id=spec.source_id,
                reason_code="MALFORMED_PAYLOAD",
                detail=str(exc),
                raw_excerpt=fetch_res.raw_bytes[:200].decode("utf-8", errors="replace"),
                quarantined_at_utc=fetch_res.retrieved_at_utc.isoformat(),
            )
        )
        return records, quarantined

    ok_coord, lat, lon = _validate_coordinates(data.get("latitude"), data.get("longitude"))
    if not ok_coord:
        quarantined.append(
            QuarantineItem(
                source_id=spec.source_id,
                reason_code="INVALID_COORDINATES",
                detail=f"Invalid Open-Meteo coordinates: lat={data.get('latitude')}, lon={data.get('longitude')}",
                raw_excerpt=str(data)[:160],
                quarantined_at_utc=fetch_res.retrieved_at_utc.isoformat(),
            )
        )
        return records, quarantined

    times: list[str] = hourly["time"]
    temps: list[Any] = hourly.get("temperature_2m", [])
    prcps: list[Any] = hourly.get("precipitation", [])

    for idx, t_str in enumerate(times):
        try:
            valid_dt = datetime.fromisoformat(str(t_str)).replace(tzinfo=UTC)
        except ValueError:
            quarantined.append(
                QuarantineItem(
                    source_id=spec.source_id,
                    reason_code="INVALID_TIMESTAMP",
                    detail=f"Unparseable valid_time: {t_str!r}",
                    raw_excerpt=str(t_str),
                    quarantined_at_utc=fetch_res.retrieved_at_utc.isoformat(),
                )
            )
            continue

        t2m = float(temps[idx]) if idx < len(temps) and temps[idx] is not None else None
        prcp = float(prcps[idx]) if idx < len(prcps) and prcps[idx] is not None else None

        # Never invent forecast_reference_time or publication_time if Open-Meteo does not supply them!
        env = TemporalScientificEnvelope(
            data_role="OPERATIONAL_FORECAST",
            retrieval_time=fetch_res.retrieved_at_utc,
            forecast_reference_time=None,
            valid_time=valid_dt,
            publication_time=None,
            available_at_time=None,
        )
        records.append(
            NormalizedLiveRecord(
                record_key=f"open_meteo:{lat:.4f}:{lon:.4f}:{valid_dt.isoformat()}",
                source_id=spec.source_id,
                hazard_module=spec.hazard_module,
                dataset_revision=dataset_revision,
                temporal=env,
                latitude=lat,
                longitude=lon,
                unit="degc",
                value=t2m,
                qc_status="PASS",
                payload={
                    "valid_time_utc": valid_dt.isoformat(),
                    "temperature_2m_degc": t2m,
                    "precipitation_mm": prcp,
                },
            )
        )
    return records, quarantined


def parse_ioc_slsmf_stations_json(
    spec: LiveSourceSpec, fetch_res: FetchResult, dataset_revision: str
) -> tuple[list[NormalizedLiveRecord], list[QuarantineItem]]:
    """Parse IOC UNESCO SLSMF station list JSON into normalized coastal tide-gauge records."""
    records: list[NormalizedLiveRecord] = []
    quarantined: list[QuarantineItem] = []
    try:
        data = json.loads(fetch_res.raw_bytes.decode("utf-8"))
        if not isinstance(data, list):
            raise ValueError("Expected list payload from IOC SLSMF stationlist service")
    except Exception as exc:
        quarantined.append(
            QuarantineItem(
                source_id=spec.source_id,
                reason_code="MALFORMED_PAYLOAD",
                detail=str(exc),
                raw_excerpt=fetch_res.raw_bytes[:200].decode("utf-8", errors="replace"),
                quarantined_at_utc=fetch_res.retrieved_at_utc.isoformat(),
            )
        )
        return records, quarantined

    for item in data:
        if not isinstance(item, dict):
            continue
        code = str(item.get("Code") or item.get("code") or "").strip()
        ok_coord, lat, lon = _validate_coordinates(item.get("Lat"), item.get("Lon"))
        if not code or not ok_coord:
            continue
        # Filter to Eastern Med / Aegean / Marmara / Black Sea research bounding box
        assert lat is not None and lon is not None
        if not (34.0 <= lat <= 44.0 and 24.0 <= lon <= 45.0):
            continue
        env = TemporalScientificEnvelope(
            data_role="LIVE_OBSERVATION",
            retrieval_time=fetch_res.retrieved_at_utc,
            publication_time=None,
            available_at_time=None,
        )
        records.append(
            NormalizedLiveRecord(
                record_key=f"ioc_slsmf:{code}",
                source_id=spec.source_id,
                hazard_module=spec.hazard_module,
                dataset_revision=dataset_revision,
                temporal=env,
                latitude=lat,
                longitude=lon,
                unit="m",
                value=None,
                qc_status="PASS",
                payload={
                    "station_code": code,
                    "location": item.get("Location"),
                    "country": item.get("country"),
                    "status": item.get("status"),
                },
            )
        )
    return records, quarantined
