"""LIVE-0R + LIVE-1 Hardened Live Ingestion Engine.

Zero new third-party dependencies — built on `httpx` and Python stdlib.
Hardened LIVE-0R security & reliability guarantees:
- Streaming HTTP responses (`client.stream`) enforcing transfer limits DURING download.
- Exact byte accounting including failed and retried transfers (`total_transfer_bytes`,
  `failed_transfer_bytes`, `retried_transfer_bytes`).
- `Content-Length` pre-check before reading body + hard `max_response_bytes` cap.
- Decompression bomb protection (hard `max_decompressed_bytes` + `max_decompression_ratio`).
- HTTP 429 `Retry-After` support (both integer seconds AND RFC 7231 HTTP-date).
- Non-retryable 4xx responses (400/401/403/404/405/410/422) NEVER retried.
- Mandatory TLS verification (`verify_tls=True`) + HTTPS-only + allowed-host validation + SSRF IP block.
- Manual bounded redirect loop validating EVERY redirect target URL/host before following.
- Persistent per-source rate-limit budget (sliding 60s window + daily cap).
- Bounded pagination helper (`fetch_paginated`) with Link-header or callback support.
- Transient network error retry with exponential backoff.
- ETag / Last-Modified conditional GET (`304 Not Modified`), never fabricating new observation time on 304.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
import hashlib
import ipaddress
import json
import math
from pathlib import Path
import re
import time
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx

from .freshness import evaluate_source_freshness
from .source_registry import LiveSourceSpec
from .temporal import TemporalScientificEnvelope

MAX_PILOT_TRANSFER_BYTES = 10 * 1024 * 1024        # 10 MiB per single pilot/source default
MAX_TOTAL_LIVE0_TRANSFER_BYTES = 30 * 1024 * 1024  # 30 MiB LIVE-0 cap
MAX_LIVE1_TOTAL_TRANSFER_BYTES = 100 * 1024 * 1024 # 100 MiB LIVE-1 pilot total cap

RETRYABLE_HTTP_STATUS_CODES: frozenset[int] = frozenset({408, 429, 500, 502, 503, 504})
REDIRECT_HTTP_STATUS_CODES: frozenset[int] = frozenset({301, 302, 303, 307, 308})


class TransferBudgetExceededError(RuntimeError):
    """Raised fail-closed when a live transfer exceeds its byte budget."""


class ResponseSizeExceededError(TransferBudgetExceededError):
    """Raised fail-closed when a single response exceeds `max_response_bytes`."""


class DecompressionBombError(TransferBudgetExceededError):
    """Raised fail-closed when decompressed output exceeds safe size or ratio bounds."""


class EndpointSecurityError(PermissionError):
    """Raised fail-closed on non-HTTPS, disallowed host, SSRF IP, or unsafe redirect target."""


class RateLimitBudgetExceededError(RuntimeError):
    """Raised fail-closed when a source exceeds its persistent rate-limit budget."""


class SourcePermissionError(PermissionError):
    """Raised fail-closed when attempting live ingestion from an unpermitted source."""


def validate_endpoint_url(
    url: str,
    *,
    allowed_hosts: tuple[str, ...] = (),
    require_https: bool = True,
    allow_private_ips: bool = False,
) -> str:
    """Validate scheme, host allowlist, credentials absence, and SSRF IP protections."""
    parsed = urlparse(url)
    scheme = (parsed.scheme or "").lower()
    if require_https and scheme != "https":
        raise EndpointSecurityError(f"Non-HTTPS endpoint rejected fail-closed: {url!r}")
    if scheme not in ("https", "http"):
        raise EndpointSecurityError(f"Unsupported URL scheme {scheme!r} in {url!r}")
    if parsed.username or parsed.password:
        raise EndpointSecurityError("Embedded URL credentials are prohibited.")
    hostname = (parsed.hostname or "").strip().lower()
    if not hostname:
        raise EndpointSecurityError(f"Missing hostname in endpoint URL: {url!r}")

    # Block IP literals in loopback/private/link-local/reserved ranges unless explicitly in local mock
    if not allow_private_ips:
        try:
            ip = ipaddress.ip_address(hostname)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
                raise EndpointSecurityError(f"Private/loopback/reserved IP rejected fail-closed: {hostname}")
        except ValueError:
            # Domain name (not an IP literal); still reject bare 'localhost'
            if hostname == "localhost" or hostname.endswith(".local") or hostname.endswith(".internal"):
                raise EndpointSecurityError(f"Local/internal hostname rejected fail-closed: {hostname}")

    if allowed_hosts:
        normalized_allowed = tuple(h.strip().lower() for h in allowed_hosts if h.strip())
        if not any(
            hostname == allowed or hostname.endswith(f".{allowed}")
            for allowed in normalized_allowed
        ):
            raise EndpointSecurityError(
                f"Hostname {hostname!r} is not in allowed_hosts={normalized_allowed!r}."
            )
    return url


def parse_retry_after_seconds(
    header_value: str | None,
    *,
    now_utc: datetime | None = None,
    max_seconds: float = 30.0,
) -> float | None:
    """Parse HTTP `Retry-After` supporting both delta-seconds and RFC 7231 HTTP-date."""
    if not header_value:
        return None
    raw = header_value.strip()
    if not raw:
        return None
    try:
        secs = float(raw)
        if math.isfinite(secs):
            return max(0.0, min(secs, max_seconds))
    except ValueError:
        pass
    try:
        target_dt = parsedate_to_datetime(raw)
        if target_dt.tzinfo is None:
            target_dt = target_dt.replace(tzinfo=UTC)
        ref = now_utc or datetime.now(UTC)
        delta = (target_dt.astimezone(UTC) - ref.astimezone(UTC)).total_seconds()
        return max(0.0, min(delta, max_seconds))
    except (TypeError, ValueError):
        return None


def _parse_next_link_header(link_header: str | None) -> str | None:
    """Extract RFC 8288 `rel=\"next\"` URL from HTTP Link header if present."""
    if not link_header:
        return None
    for part in link_header.split(","):
        m = re.search(r'<([^>]+)>\s*;\s*[^,]*rel\s*=\s*"?next"?', part, flags=re.IGNORECASE)
        if m:
            return m.group(1).strip()
    return None


@dataclass
class PersistentRateLimitBudget:
    """Persistent per-source sliding-window (RPM) and daily request budget tracker."""

    source_id: str
    max_requests_per_minute: int = 10
    max_requests_per_day: int = 1440
    recent_request_epochs: list[float] = field(default_factory=list)
    daily_date_utc: str = ""
    daily_request_count: int = 0

    def _prune(self, now_epoch: float, today_str: str) -> None:
        cutoff = now_epoch - 60.0
        self.recent_request_epochs = [t for t in self.recent_request_epochs if t >= cutoff]
        if self.daily_date_utc != today_str:
            self.daily_date_utc = today_str
            self.daily_request_count = 0

    def check_and_record(self, *, now_utc: datetime | None = None) -> tuple[bool, float]:
        """Check whether a request is within budget; returns (allowed, wait_seconds_if_rpm_full)."""
        now = now_utc or datetime.now(UTC)
        now_epoch = now.timestamp()
        today_str = now.date().isoformat()
        self._prune(now_epoch, today_str)

        if self.max_requests_per_day > 0 and self.daily_request_count >= self.max_requests_per_day:
            raise RateLimitBudgetExceededError(
                f"Daily rate-limit budget exceeded for {self.source_id}: "
                f"{self.daily_request_count}/{self.max_requests_per_day}"
            )
        if self.max_requests_per_minute > 0 and len(self.recent_request_epochs) >= self.max_requests_per_minute:
            oldest = min(self.recent_request_epochs)
            wait = max(0.0, 60.0 - (now_epoch - oldest))
            return False, round(wait, 3)

        self.recent_request_epochs.append(now_epoch)
        self.daily_request_count += 1
        return True, 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_id": self.source_id,
            "max_requests_per_minute": self.max_requests_per_minute,
            "max_requests_per_day": self.max_requests_per_day,
            "recent_request_epochs": list(self.recent_request_epochs[-120:]),
            "daily_date_utc": self.daily_date_utc,
            "daily_request_count": self.daily_request_count,
        }

    @classmethod
    def from_dict(
        cls,
        data: dict[str, Any] | None,
        *,
        source_id: str,
        max_requests_per_minute: int = 10,
        max_requests_per_day: int = 1440,
    ) -> PersistentRateLimitBudget:
        if not isinstance(data, dict):
            return cls(
                source_id=source_id,
                max_requests_per_minute=max_requests_per_minute,
                max_requests_per_day=max_requests_per_day,
            )
        raw_epochs = data.get("recent_request_epochs")
        epochs = (
            [float(x) for x in raw_epochs if isinstance(x, (int, float))]
            if isinstance(raw_epochs, list)
            else []
        )
        return cls(
            source_id=source_id,
            max_requests_per_minute=max_requests_per_minute,
            max_requests_per_day=max_requests_per_day,
            recent_request_epochs=epochs,
            daily_date_utc=str(data.get("daily_date_utc") or ""),
            daily_request_count=int(data.get("daily_request_count") or 0),
        )


@dataclass(frozen=True)
class LiveHttpConfig:
    timeout_seconds: float = 15.0
    max_retries: int = 3
    backoff_base_seconds: float = 0.5
    max_backoff_seconds: float = 30.0
    rate_limit_min_interval_seconds: float = 0.25
    max_transfer_bytes: int = MAX_PILOT_TRANSFER_BYTES
    max_response_bytes: int = MAX_PILOT_TRANSFER_BYTES
    max_decompressed_bytes: int = 20 * 1024 * 1024
    max_decompression_ratio: float = 25.0
    max_redirects: int = 5
    allowed_hosts: tuple[str, ...] = ()
    require_https: bool = True
    verify_tls: bool = True
    user_agent: str = "AFET360-LIVE1-ResearchClient/1.0 (academic-research; non-commercial)"

    def __post_init__(self) -> None:
        if not self.verify_tls:
            raise ValueError("TLS verification cannot be disabled in LIVE-0R/LIVE-1 (verify_tls must be True).")
        if self.timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive.")
        if self.max_retries < 0:
            raise ValueError("max_retries must be >= 0.")
        if self.max_transfer_bytes <= 0 or self.max_transfer_bytes > MAX_LIVE1_TOTAL_TRANSFER_BYTES:
            raise ValueError(
                f"max_transfer_bytes must be within (0, {MAX_LIVE1_TOTAL_TRANSFER_BYTES}]."
            )
        if self.max_response_bytes <= 0 or self.max_response_bytes > MAX_LIVE1_TOTAL_TRANSFER_BYTES:
            raise ValueError(
                f"max_response_bytes must be within (0, {MAX_LIVE1_TOTAL_TRANSFER_BYTES}]."
            )
        if self.max_decompressed_bytes <= 0:
            raise ValueError("max_decompressed_bytes must be positive.")
        if self.max_decompression_ratio < 1.0:
            raise ValueError("max_decompression_ratio must be >= 1.0.")
        if self.max_redirects < 0 or self.max_redirects > 10:
            raise ValueError("max_redirects must be within [0, 10].")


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
    wire_bytes: int = 0
    failed_or_retried_bytes: int = 0
    redirect_hops: int = 0
    next_page_url: str | None = None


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
    provider_event_id: str | None = None
    revision_id: str | None = None
    record_type: str = "OBSERVATION"  # OBSERVATION | EARTHQUAKE_EVENT | PROVIDER_FORECAST | STATION_CATALOG
    location_key: str | None = None

    def effective_provider_event_id(self) -> str:
        if self.provider_event_id:
            return self.provider_event_id
        return self.record_key

    def effective_revision_id(self) -> str:
        if self.revision_id:
            return self.revision_id
        canonical = json.dumps(self.payload, sort_keys=True, default=str).encode("utf-8")
        return hashlib.sha256(canonical).hexdigest()[:16]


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
    freshness_status: str  # FRESH | STALE | EXPIRED | NOT_AVAILABLE | NEVER_ACQUIRED | UNKNOWN
    health_status: str     # HEALTHY | DEGRADED | BLOCKED | FAILED
    retrieved_at_utc: str
    elapsed_seconds: float
    provenance: dict[str, Any] = field(default_factory=dict)
    records_revised: int = 0
    records_out_of_order: int = 0
    records_late_arriving: int = 0
    failed_or_retried_bytes: int = 0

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
    """Hardened streaming, TLS-verified HTTP client with live budget enforcement & redirect validation."""

    def __init__(
        self,
        config: LiveHttpConfig | None = None,
        *,
        transport: httpx.BaseTransport | None = None,
        sleep_fn: Any = time.sleep,
        clock_fn: Callable[[], datetime] | None = None,
    ) -> None:
        self.config = config or LiveHttpConfig()
        self._transport = transport
        self._sleep = sleep_fn
        self._clock = clock_fn or (lambda: datetime.now(UTC))
        self._last_request_monotonic: float = 0.0
        self.total_transfer_bytes: int = 0
        self.failed_transfer_bytes: int = 0
        self.retried_transfer_bytes: int = 0
        self._rate_budgets: dict[str, PersistentRateLimitBudget] = {}

    def register_rate_budget(self, budget: PersistentRateLimitBudget) -> None:
        self._rate_budgets[budget.source_id] = budget

    def get_rate_budget(self, source_id: str) -> PersistentRateLimitBudget | None:
        return self._rate_budgets.get(source_id)

    def _pace(self, source_id: str | None = None) -> None:
        if source_id and source_id in self._rate_budgets:
            budget = self._rate_budgets[source_id]
            allowed, wait_sec = budget.check_and_record(now_utc=self._clock())
            if not allowed:
                if wait_sec > self.config.max_backoff_seconds:
                    raise RateLimitBudgetExceededError(
                        f"Per-minute rate-limit budget saturated for {source_id}; wait={wait_sec}s"
                    )
                self._sleep(wait_sec)
                allowed2, _ = budget.check_and_record(now_utc=self._clock())
                if not allowed2:
                    raise RateLimitBudgetExceededError(
                        f"Per-minute rate-limit budget still saturated for {source_id}"
                    )

        if self._last_request_monotonic > 0:
            elapsed = time.monotonic() - self._last_request_monotonic
            wait = self.config.rate_limit_min_interval_seconds - elapsed
            if wait > 0:
                self._sleep(wait)
        self._last_request_monotonic = time.monotonic()

    def _stream_single_hop(
        self,
        client: httpx.Client,
        url: str,
        *,
        params: dict[str, Any] | None,
        headers: dict[str, str],
    ) -> tuple[int, dict[str, str], bytes, int, str]:
        """Execute a single streaming GET with Content-Length pre-check & decompression bomb guard."""
        with client.stream("GET", url, params=params, headers=headers) as resp:
            status = resp.status_code
            resp_headers = dict(resp.headers)
            final_url = str(resp.url)

            if status == 304 or status in REDIRECT_HTTP_STATUS_CODES:
                return status, resp_headers, b"", 0, final_url

            # Content-Length pre-check before reading body
            cl_raw = resp.headers.get("Content-Length")
            if cl_raw is not None:
                try:
                    cl_val = int(cl_raw.strip())
                except ValueError:
                    cl_val = -1
                if cl_val > self.config.max_response_bytes:
                    raise ResponseSizeExceededError(
                        f"Content-Length {cl_val} B exceeds max_response_bytes {self.config.max_response_bytes} B."
                    )
                if cl_val > 0 and self.total_transfer_bytes + cl_val > self.config.max_transfer_bytes:
                    raise TransferBudgetExceededError(
                        f"Content-Length {cl_val} B would exceed transfer budget "
                        f"({self.total_transfer_bytes} + {cl_val} > {self.config.max_transfer_bytes})."
                    )

            chunks: list[bytes] = []
            decompressed_total = 0
            wire_total = 0
            prev_downloaded = int(resp.num_bytes_downloaded)

            for chunk in resp.iter_bytes():
                if not chunk:
                    continue
                cur_downloaded = int(resp.num_bytes_downloaded)
                delta_wire = max(0, cur_downloaded - prev_downloaded)
                prev_downloaded = cur_downloaded
                # MockTransport sometimes keeps num_bytes_downloaded == 0; fall back to chunk length
                effective_wire_delta = delta_wire if delta_wire > 0 else len(chunk)

                wire_total += effective_wire_delta
                decompressed_total += len(chunk)
                self.total_transfer_bytes += effective_wire_delta

                if self.total_transfer_bytes > self.config.max_transfer_bytes:
                    self.failed_transfer_bytes += wire_total
                    raise TransferBudgetExceededError(
                        f"Transfer budget exceeded during streaming: {self.total_transfer_bytes} B > "
                        f"{self.config.max_transfer_bytes} B limit."
                    )
                if wire_total > self.config.max_response_bytes:
                    self.failed_transfer_bytes += wire_total
                    raise ResponseSizeExceededError(
                        f"Response wire size exceeded during streaming: {wire_total} B > "
                        f"{self.config.max_response_bytes} B."
                    )
                if decompressed_total > self.config.max_decompressed_bytes:
                    self.failed_transfer_bytes += wire_total
                    raise DecompressionBombError(
                        f"Decompressed payload exceeded limit: {decompressed_total} B > "
                        f"{self.config.max_decompressed_bytes} B."
                    )
                if (
                    wire_total > 0
                    and decompressed_total > 65536
                    and (decompressed_total / wire_total) > self.config.max_decompression_ratio
                ):
                    self.failed_transfer_bytes += wire_total
                    raise DecompressionBombError(
                        f"Decompression ratio {decompressed_total / wire_total:.1f}x exceeds "
                        f"max_decompression_ratio={self.config.max_decompression_ratio}x."
                    )

                chunks.append(chunk)

            body = b"".join(chunks)
            return status, resp_headers, body, wire_total, final_url

    def fetch(
        self,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        etag: str | None = None,
        last_modified: str | None = None,
        allowed_hosts: tuple[str, ...] | None = None,
        source_id: str | None = None,
    ) -> FetchResult:
        effective_hosts = allowed_hosts if allowed_hosts is not None else self.config.allowed_hosts
        validate_endpoint_url(
            url,
            allowed_hosts=effective_hosts,
            require_https=self.config.require_https,
            allow_private_ips=False,
        )

        headers: dict[str, str] = {"User-Agent": self.config.user_agent}
        if etag:
            headers["If-None-Match"] = etag
        if last_modified:
            headers["If-Modified-Since"] = last_modified

        t0 = time.monotonic()
        last_exc: Exception | None = None
        run_failed_or_retried_bytes = 0

        client_kwargs: dict[str, Any] = {
            "timeout": self.config.timeout_seconds,
            "verify": True,
            "follow_redirects": False,  # Manual validated redirect loop!
        }
        if self._transport is not None:
            client_kwargs["transport"] = self._transport

        with httpx.Client(**client_kwargs) as client:
            for attempt in range(1, self.config.max_retries + 2):
                self._pace(source_id=source_id)
                current_url = url
                current_params = params
                redirect_hops = 0

                try:
                    while True:
                        status, resp_headers, body, wire_bytes, final_url = self._stream_single_hop(
                            client, current_url, params=current_params, headers=headers
                        )
                        retrieved_at = self._clock()

                        if status in REDIRECT_HTTP_STATUS_CODES:
                            location = resp_headers.get("location") or resp_headers.get("Location")
                            if not location:
                                raise EndpointSecurityError(
                                    f"HTTP {status} redirect missing Location header from {current_url!r}"
                                )
                            redirect_hops += 1
                            if redirect_hops > self.config.max_redirects:
                                raise EndpointSecurityError(
                                    f"Exceeded max_redirects={self.config.max_redirects} starting at {url!r}"
                                )
                            next_url = urljoin(current_url, location)
                            validate_endpoint_url(
                                next_url,
                                allowed_hosts=effective_hosts,
                                require_https=self.config.require_https,
                                allow_private_ips=False,
                            )
                            current_url = next_url
                            current_params = None  # Query params already resolved in redirect target
                            continue
                        break

                    if status == 304:
                        return FetchResult(
                            url=final_url,
                            status_code=304,
                            not_modified=True,
                            raw_bytes=b"",
                            content_sha256=compute_bytes_sha256(b""),
                            transfer_bytes=0,
                            etag=resp_headers.get("etag") or resp_headers.get("ETag") or etag,
                            last_modified=(
                                resp_headers.get("last-modified")
                                or resp_headers.get("Last-Modified")
                                or last_modified
                            ),
                            retrieved_at_utc=retrieved_at,
                            attempts=attempt,
                            elapsed_seconds=round(time.monotonic() - t0, 3),
                            wire_bytes=0,
                            failed_or_retried_bytes=run_failed_or_retried_bytes,
                            redirect_hops=redirect_hops,
                        )

                    if status in RETRYABLE_HTTP_STATUS_CODES:
                        self.retried_transfer_bytes += wire_bytes
                        run_failed_or_retried_bytes += wire_bytes
                        if attempt <= self.config.max_retries:
                            ra_header = resp_headers.get("retry-after") or resp_headers.get("Retry-After")
                            parsed_ra = parse_retry_after_seconds(
                                ra_header,
                                now_utc=retrieved_at,
                                max_seconds=self.config.max_backoff_seconds,
                            )
                            delay = (
                                parsed_ra
                                if parsed_ra is not None
                                else min(
                                    self.config.backoff_base_seconds * (2 ** (attempt - 1)),
                                    self.config.max_backoff_seconds,
                                )
                            )
                            self._sleep(delay)
                            continue
                        self.failed_transfer_bytes += wire_bytes
                        req = httpx.Request("GET", final_url)
                        raise httpx.HTTPStatusError(
                            f"HTTP {status} after {attempt} attempt(s)",
                            request=req,
                            response=httpx.Response(status, request=req, headers=resp_headers, content=body),
                        )

                    if status >= 400:
                        # Non-retryable 4xx (400, 401, 403, 404, 405, 410, 422, etc.): NEVER RETRY!
                        self.failed_transfer_bytes += wire_bytes
                        req = httpx.Request("GET", final_url)
                        raise httpx.HTTPStatusError(
                            f"Non-retryable HTTP {status} from {final_url}",
                            request=req,
                            response=httpx.Response(status, request=req, headers=resp_headers, content=body),
                        )

                    next_page = _parse_next_link_header(
                        resp_headers.get("link") or resp_headers.get("Link")
                    )
                    if next_page:
                        next_page = urljoin(final_url, next_page)

                    return FetchResult(
                        url=final_url,
                        status_code=status,
                        not_modified=False,
                        raw_bytes=body,
                        content_sha256=compute_bytes_sha256(body),
                        transfer_bytes=wire_bytes,
                        etag=resp_headers.get("etag") or resp_headers.get("ETag"),
                        last_modified=(
                            resp_headers.get("last-modified") or resp_headers.get("Last-Modified")
                        ),
                        retrieved_at_utc=retrieved_at,
                        attempts=attempt,
                        elapsed_seconds=round(time.monotonic() - t0, 3),
                        wire_bytes=wire_bytes,
                        failed_or_retried_bytes=run_failed_or_retried_bytes,
                        redirect_hops=redirect_hops,
                        next_page_url=next_page,
                    )

                except (
                    TransferBudgetExceededError,
                    EndpointSecurityError,
                    RateLimitBudgetExceededError,
                ):
                    raise
                except httpx.HTTPStatusError:
                    # Already handled retryable statuses above; any HTTPStatusError here is final
                    raise
                except (httpx.TimeoutException, httpx.TransportError) as exc:
                    last_exc = exc
                    if attempt <= self.config.max_retries:
                        delay = min(
                            self.config.backoff_base_seconds * (2 ** (attempt - 1)),
                            self.config.max_backoff_seconds,
                        )
                        self._sleep(delay)
                        continue
                    raise

        assert last_exc is not None
        raise last_exc

    def fetch_paginated(
        self,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        etag: str | None = None,
        last_modified: str | None = None,
        allowed_hosts: tuple[str, ...] | None = None,
        source_id: str | None = None,
        max_pages: int = 5,
        next_page_fn: Callable[[FetchResult, int], tuple[str, dict[str, Any] | None] | None] | None = None,
    ) -> list[FetchResult]:
        """Bounded paginated fetch supporting Link headers or explicit next-page callbacks."""
        if max_pages < 1 or max_pages > 50:
            raise ValueError("max_pages must be within [1, 50].")
        results: list[FetchResult] = []
        cur_url: str | None = url
        cur_params: dict[str, Any] | None = params

        for page_idx in range(1, max_pages + 1):
            if cur_url is None:
                break
            res = self.fetch(
                cur_url,
                params=cur_params,
                etag=etag if page_idx == 1 else None,
                last_modified=last_modified if page_idx == 1 else None,
                allowed_hosts=allowed_hosts,
                source_id=source_id,
            )
            results.append(res)
            if res.not_modified:
                break
            if next_page_fn is not None:
                nxt = next_page_fn(res, page_idx)
                if nxt is None:
                    break
                cur_url, cur_params = nxt
            elif res.next_page_url:
                cur_url, cur_params = res.next_page_url, None
            else:
                break
        return results


class LiveCheckpointStore:
    """Local JSON checkpoint, audit log, and quarantine store (used in offline/unit-test mode).

    In LIVE-1 persistent DB mode, `LiveRepository` replaces the 5000-key JSON seen_keys list
    with unbounded PostgreSQL unique constraints and append-only revision history.
    """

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
    """Execute a single bounded, fail-closed, idempotent live pilot acquisition (file-checkpoint mode)."""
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
            "last_accepted_observation_utc": None,
            "last_provider_publication_utc": None,
            "last_data_revision_utc": None,
            "health_status": "NEVER_ACQUIRED",
        },
    )
    seen_set: set[str] = set(src_state.get("seen_keys", []))
    watermark_before = src_state.get("watermark")
    allowed_host = urlparse(spec.endpoint_url).hostname
    allowed_hosts = (allowed_host,) if allowed_host else ()

    fetch_res = client.fetch(
        spec.endpoint_url,
        params=params,
        etag=src_state.get("etag"),
        last_modified=src_state.get("last_modified"),
        allowed_hosts=allowed_hosts,
        source_id=spec.source_id,
    )

    accepted: list[NormalizedLiveRecord] = []
    quarantined: list[QuarantineItem] = []
    dup_skipped = 0
    records_read = 0
    latest_watermark = watermark_before
    last_obs_utc: str | None = src_state.get("last_accepted_observation_utc")
    last_pub_utc: str | None = src_state.get("last_provider_publication_utc")
    last_rev_utc: str | None = src_state.get("last_data_revision_utc")
    latest_valid_utc: str | None = src_state.get("forecast_valid_time_utc")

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
                if last_obs_utc is None or iso > last_obs_utc:
                    last_obs_utc = iso
            if rec.temporal.publication_time is not None:
                pub_iso = rec.temporal.publication_time.astimezone(UTC).isoformat()
                if last_pub_utc is None or pub_iso > last_pub_utc:
                    last_pub_utc = pub_iso
            if rec.temporal.revision_available_at is not None:
                rev_iso = rec.temporal.revision_available_at.astimezone(UTC).isoformat()
                if last_rev_utc is None or rev_iso > last_rev_utc:
                    last_rev_utc = rev_iso
            if rec.temporal.valid_time is not None:
                v_iso = rec.temporal.valid_time.astimezone(UTC).isoformat()
                if latest_valid_utc is None or v_iso > latest_valid_utc:
                    latest_valid_utc = v_iso

    # Source-specific freshness QA: on 304 / duplicate-only, previous real observation timestamps are preserved!
    fresh_eval = evaluate_source_freshness(
        spec,
        last_successful_http_retrieval_utc=fetch_res.retrieved_at_utc,
        last_accepted_observation_utc=last_obs_utc,
        last_provider_publication_utc=last_pub_utc,
        last_data_revision_utc=last_rev_utc,
        forecast_valid_time_utc=latest_valid_utc,
        last_http_status=fetch_res.status_code,
        last_run_was_not_modified=fetch_res.not_modified,
        has_real_measurements=any(r.record_type == "OBSERVATION" and r.value is not None for r in accepted),
        now_utc=fetch_res.retrieved_at_utc,
    )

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
        freshness_seconds=fresh_eval.current_observation_age_seconds,
        freshness_status=fresh_eval.data_freshness_status,
        health_status=health,
        retrieved_at_utc=fetch_res.retrieved_at_utc.isoformat(),
        elapsed_seconds=fetch_res.elapsed_seconds,
        failed_or_retried_bytes=fetch_res.failed_or_retried_bytes,
        provenance={
            "provider": spec.provider,
            "license_id": spec.license_id,
            "access_status": spec.access_status,
            "data_role": spec.data_role,
            "attempts": fetch_res.attempts,
            "redirect_hops": fetch_res.redirect_hops,
        },
    )

    # Persist updated checkpoint, audit log, and quarantine
    src_state["etag"] = fetch_res.etag
    src_state["last_modified"] = fetch_res.last_modified
    src_state["watermark"] = latest_watermark
    src_state["seen_keys"] = sorted(seen_set)[-5000:]
    src_state["last_success_utc"] = fetch_res.retrieved_at_utc.isoformat()
    src_state["last_accepted_observation_utc"] = last_obs_utc
    src_state["last_provider_publication_utc"] = last_pub_utc
    src_state["last_data_revision_utc"] = last_rev_utc
    src_state["forecast_valid_time_utc"] = latest_valid_utc
    src_state["health_status"] = health
    src_state["freshness_status"] = fresh_eval.data_freshness_status
    src_state["freshness_seconds"] = fresh_eval.current_observation_age_seconds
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
        depth_raw = coords[2] if len(coords) > 2 else None
        depth_km = (
            float(depth_raw)
            if depth_raw is not None and math.isfinite(float(depth_raw))
            else None
        )
        rev_token = str(upd_ms) if upd_ms is not None else str(obs_ms or "rev0")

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
                record_key=f"usgs:{fid}:{rev_token}",
                provider_event_id=fid,
                revision_id=rev_token,
                record_type="EARTHQUAKE_EVENT",
                location_key=str(props.get("place") or f"{lat:.3f},{lon:.3f}"),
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
                    "revision_id": rev_token,
                    "place": props.get("place"),
                    "depth_km": depth_km,
                    "mag": mag_val,
                    "mag_type": props.get("magType"),
                    "status": props.get("status"),
                    "net": props.get("net"),
                    "event_type": props.get("type"),
                    "scientific_note": "Real-time earthquake event detection only; NOT earthquake prediction.",
                },
            )
        )
    return records, quarantined


def parse_open_meteo_forecast_json(
    spec: LiveSourceSpec,
    fetch_res: FetchResult,
    dataset_revision: str,
    *,
    location_label: str | None = None,
) -> tuple[list[NormalizedLiveRecord], list[QuarantineItem]]:
    """Parse Open-Meteo hourly forecast JSON into normalized provider meteorological forecast records.

    Extracts temperature_2m, relative_humidity_2m, wind_speed_10m, wind_direction_10m, precipitation.
    Never invents `forecast_reference_time` or `publication_time`; keeps `as_of_eligible=False`
    whenever upstream provenance proof is absent.
    """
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
    if not ok_coord or lat is None or lon is None:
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
    rhs: list[Any] = hourly.get("relative_humidity_2m", [])
    winds: list[Any] = hourly.get("wind_speed_10m", [])
    wind_dirs: list[Any] = hourly.get("wind_direction_10m", [])
    prcps: list[Any] = hourly.get("precipitation", [])
    loc_key = location_label or f"{lat:.4f},{lon:.4f}"

    def _safe_float(arr: list[Any], i: int) -> float | None:
        if i >= len(arr) or arr[i] is None:
            return None
        v = float(arr[i])
        return v if math.isfinite(v) else None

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

        t2m = _safe_float(temps, idx)
        rh = _safe_float(rhs, idx)
        wind_spd = _safe_float(winds, idx)
        wind_dir = _safe_float(wind_dirs, idx)
        prcp = _safe_float(prcps, idx)

        # Never invent forecast_reference_time or publication_time if Open-Meteo does not supply them!
        env = TemporalScientificEnvelope(
            data_role="OPERATIONAL_FORECAST",
            retrieval_time=fetch_res.retrieved_at_utc,
            forecast_reference_time=None,
            valid_time=valid_dt,
            publication_time=None,
            available_at_time=None,
        )
        payload = {
            "location_label": loc_key,
            "valid_time_utc": valid_dt.isoformat(),
            "temperature_2m_degc": t2m,
            "relative_humidity_2m_pct": rh,
            "wind_speed_10m_kmh": wind_spd,
            "wind_direction_10m_deg": wind_dir,
            "precipitation_mm": prcp,
            "provider_model_version": data.get("model") or "UNSPECIFIED_OPEN_METEO_BLEND",
            "strict_as_of_eligible": False,
            "provider_forecast_not_afet360_model": True,
            "pilot_scope": "LIMITED_PILOT_POINTS_NOT_NATIONAL_GRID",
        }
        val_hash = hashlib.sha256(
            json.dumps(
                [t2m, rh, wind_spd, wind_dir, prcp], sort_keys=True
            ).encode("utf-8")
        ).hexdigest()[:12]
        event_id = f"open_meteo:{lat:.4f}:{lon:.4f}:{valid_dt.isoformat()}"

        records.append(
            NormalizedLiveRecord(
                record_key=event_id,
                provider_event_id=event_id,
                revision_id=val_hash,
                record_type="PROVIDER_FORECAST",
                location_key=loc_key,
                source_id=spec.source_id,
                hazard_module=spec.hazard_module,
                dataset_revision=dataset_revision,
                temporal=env,
                latitude=lat,
                longitude=lon,
                unit="degc",
                value=t2m,
                qc_status="PASS",
                payload=payload,
            )
        )
    return records, quarantined


def parse_ioc_slsmf_stations_json(
    spec: LiveSourceSpec, fetch_res: FetchResult, dataset_revision: str
) -> tuple[list[NormalizedLiveRecord], list[QuarantineItem]]:
    """Parse IOC UNESCO SLSMF station catalog JSON (metadata ONLY — never rapid sea-level series)."""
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
        if not code or not ok_coord or lat is None or lon is None:
            continue
        # Filter to Eastern Med / Aegean / Marmara / Black Sea research bounding box
        if not (34.0 <= lat <= 44.0 and 24.0 <= lon <= 45.0):
            continue
        env = TemporalScientificEnvelope(
            data_role="STATIC_REFERENCE",
            retrieval_time=fetch_res.retrieved_at_utc,
            publication_time=None,
            available_at_time=None,
        )
        payload = {
            "station_code": code,
            "location": item.get("Location"),
            "country": item.get("country"),
            "status": item.get("status"),
            "catalog_metadata_only": True,
            "measurement_series_status": "NOT_AVAILABLE",
        }
        rev_hash = hashlib.sha256(
            json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
        ).hexdigest()[:12]
        records.append(
            NormalizedLiveRecord(
                record_key=f"ioc_slsmf:{code}",
                provider_event_id=f"ioc_station:{code}",
                revision_id=rev_hash,
                record_type="STATION_CATALOG",
                location_key=code,
                source_id=spec.source_id,
                hazard_module=spec.hazard_module,
                dataset_revision=dataset_revision,
                temporal=env,
                latitude=lat,
                longitude=lon,
                unit="m",
                value=None,
                qc_status="PASS",
                payload=payload,
            )
        )
    return records, quarantined


def parse_ioc_slsmf_measurement_json(
    spec: LiveSourceSpec,
    fetch_res: FetchResult,
    dataset_revision: str,
    *,
    station_code: str,
    latitude: float | None = None,
    longitude: float | None = None,
) -> tuple[list[NormalizedLiveRecord], list[QuarantineItem]]:
    """Parse real IOC SLSMF sea-level measurement series (`service.php?query=data&code=...`).

    Strictly separate from station catalog metadata; requires real numeric sea-level value
    and real UTC observation timestamp (`stime`).
    """
    records: list[NormalizedLiveRecord] = []
    quarantined: list[QuarantineItem] = []
    try:
        data = json.loads(fetch_res.raw_bytes.decode("utf-8"))
        if not isinstance(data, list):
            raise ValueError("Expected list payload from IOC SLSMF data endpoint")
    except Exception as exc:
        quarantined.append(
            QuarantineItem(
                source_id=spec.source_id,
                reason_code="MALFORMED_MEASUREMENT_PAYLOAD",
                detail=str(exc),
                raw_excerpt=fetch_res.raw_bytes[:200].decode("utf-8", errors="replace"),
                quarantined_at_utc=fetch_res.retrieved_at_utc.isoformat(),
            )
        )
        return records, quarantined

    for item in data:
        if not isinstance(item, dict):
            continue
        raw_t = item.get("stime")
        raw_v = item.get("slevel")
        sensor = str(item.get("sensor") or "unknown").strip()
        if raw_t is None or raw_v is None:
            continue
        try:
            obs_dt = datetime.fromisoformat(str(raw_t).replace(" ", "T")).replace(tzinfo=UTC)
            slevel = float(raw_v)
            if not math.isfinite(slevel):
                raise ValueError("non-finite slevel")
        except (TypeError, ValueError):
            quarantined.append(
                QuarantineItem(
                    source_id=spec.source_id,
                    reason_code="INVALID_MEASUREMENT_ROW",
                    detail=f"Invalid stime={raw_t!r} or slevel={raw_v!r}",
                    raw_excerpt=json.dumps(item)[:160],
                    quarantined_at_utc=fetch_res.retrieved_at_utc.isoformat(),
                )
            )
            continue

        env = TemporalScientificEnvelope(
            data_role="LIVE_OBSERVATION",
            retrieval_time=fetch_res.retrieved_at_utc,
            observation_time=obs_dt,
            publication_time=None,
            available_at_time=None,
        )
        event_id = f"ioc_obs:{station_code}:{sensor}:{obs_dt.isoformat()}"
        rev_id = hashlib.sha256(f"{slevel:.6f}".encode("utf-8")).hexdigest()[:12]
        records.append(
            NormalizedLiveRecord(
                record_key=f"{event_id}:{rev_id}",
                provider_event_id=event_id,
                revision_id=rev_id,
                record_type="OBSERVATION",
                location_key=station_code,
                source_id=spec.source_id,
                hazard_module=spec.hazard_module,
                dataset_revision=dataset_revision,
                temporal=env,
                latitude=latitude,
                longitude=longitude,
                unit="m",
                value=slevel,
                qc_status="PASS",
                payload={
                    "station_code": station_code,
                    "sensor": sensor,
                    "sea_level_m": slevel,
                    "observation_time_utc": obs_dt.isoformat(),
                    "catalog_metadata_only": False,
                },
            )
        )
    return records, quarantined
