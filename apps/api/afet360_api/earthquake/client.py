"""Bounded HTTPS client for authorized earthquake FDSN providers (USGS, EMSC, ISC)."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
import logging
import ssl

import httpx

from afet360_api.operational.probe_contracts import ProbeError
from afet360_api.operational.probe_targets import ProbeFailure
from afet360_api.operational.provider_http import (
    Resolver,
    default_transport,
    public_targets,
    resolve,
    retry_after_seconds,
    transport_failure,
)

logger = logging.getLogger("afet360.earthquake.http")

ALLOWED_EARTHQUAKE_TARGETS: dict[str, tuple[str, str]] = {
    "usgs": ("earthquake.usgs.gov", "/fdsnws/event/1/query"),
    "emsc": ("www.seismicportal.eu", "/fdsnws/event/1/query"),
    "isc": ("www.isc.ac.uk", "/fdsnws/event/1/query"),
}
ALLOWED_EARTHQUAKE_COUNT_PATHS: dict[str, str] = {
    "usgs": "/fdsnws/event/1/count",
    "emsc": "/fdsnws/event/1/count",
}

DEFAULT_MAX_BYTES = 2 * 1024 * 1024  # 2 MiB per bounded page
DEFAULT_CONNECT_TIMEOUT = 10.0
DEFAULT_READ_TIMEOUT = 25.0
DEFAULT_MAX_ATTEMPTS = 3
DEFAULT_MIN_INTERVAL_S = 1.0


@dataclass(frozen=True)
class FdsnHttpResponse:
    provider: str
    url_redacted: str
    status_code: int
    content_type: str
    body: bytes
    retrieved_at: datetime
    raw_sha256: str
    request_sha256: str


def check_earthquake_url(provider: str, url: httpx.URL) -> None:
    expected = ALLOWED_EARTHQUAKE_TARGETS.get(provider)
    if expected is None:
        raise ProbeFailure(ProbeError.ADDRESS_BLOCKED)
    host, path = expected
    allowed_paths = {path}
    count_path = ALLOWED_EARTHQUAKE_COUNT_PATHS.get(provider)
    if count_path is not None:
        allowed_paths.add(count_path)
    if (
        url.scheme != "https"
        or url.host != host
        or url.path not in allowed_paths
        or url.port not in (None, 443)
        or url.userinfo
        or url.fragment
    ):
        raise ProbeFailure(ProbeError.ADDRESS_BLOCKED)


class EarthquakeHttpClient:
    """Strict-TLS, allowlisted, bounded, rate-limited HTTP client for FDSN providers."""

    def __init__(
        self,
        *,
        max_bytes: int = DEFAULT_MAX_BYTES,
        connect_timeout: float = DEFAULT_CONNECT_TIMEOUT,
        read_timeout: float = DEFAULT_READ_TIMEOUT,
        max_attempts: int = DEFAULT_MAX_ATTEMPTS,
        min_interval_s: float = DEFAULT_MIN_INTERVAL_S,
        resolver: Resolver = resolve,
        transport: httpx.AsyncBaseTransport | None = None,
        ssl_context: ssl.SSLContext | None = None,
    ) -> None:
        self._max_bytes = max_bytes
        self._max_attempts = max(1, min(max_attempts, 5))
        self._min_interval_s = max(0.0, min_interval_s)
        self._resolver = resolver
        self._last_request_at: dict[str, float] = {}
        context = ssl_context or ssl.create_default_context()
        if context.verify_mode != ssl.CERT_REQUIRED or not context.check_hostname:
            raise ValueError("Earthquake HTTP client requires strict TLS verification")
        self._client = httpx.AsyncClient(
            transport=transport or default_transport(context),
            timeout=httpx.Timeout(
                connect=connect_timeout,
                read=read_timeout,
                write=10.0,
                pool=10.0,
            ),
            follow_redirects=False,
            headers={
                "User-Agent": "AFET360-Earthquake-EQ1/1.0 (academic; bounded-read-only)",
                "Accept": "application/json, application/geo+json, application/xml, text/xml",
            },
        )

    async def __aenter__(self) -> EarthquakeHttpClient:
        return self

    async def __aexit__(self, *_args: object) -> None:
        await self._client.aclose()

    async def get(
        self,
        provider: str,
        url: httpx.URL,
        *,
        allowed_media: tuple[str, ...],
    ) -> FdsnHttpResponse:
        check_earthquake_url(provider, url)
        public_targets(await self._resolver(url.host))

        loop = asyncio.get_running_loop()
        last_at = self._last_request_at.get(provider)
        if last_at is not None and self._min_interval_s > 0:
            wait_s = self._min_interval_s - (loop.time() - last_at)
            if wait_s > 0:
                await asyncio.sleep(wait_s)

        request_sha256 = sha256(str(url).encode("utf-8")).hexdigest()
        last_error: ProbeFailure | None = None

        for attempt in range(1, self._max_attempts + 1):
            self._last_request_at[provider] = loop.time()
            try:
                async with self._client.stream("GET", url) as response:
                    status = response.status_code
                    if 300 <= status < 400:
                        raise ProbeFailure(ProbeError.REDIRECT, status=status)
                    if status == 429:
                        delay = retry_after_seconds(response.headers.get("Retry-After"))
                        last_error = ProbeFailure(
                            ProbeError.RATE_LIMIT, status=429, retry_after=delay
                        )
                        if attempt < self._max_attempts:
                            await asyncio.sleep(min(float(delay or attempt), 5.0))
                            continue
                        raise last_error
                    if status == 204:
                        retrieved = datetime.now(UTC)
                        return FdsnHttpResponse(
                            provider=provider,
                            url_redacted=f"https://{url.host}{url.path}",
                            status_code=204,
                            content_type="text/plain",
                            body=b"",
                            retrieved_at=retrieved,
                            raw_sha256=sha256(b"").hexdigest(),
                            request_sha256=request_sha256,
                        )
                    if status >= 500:
                        last_error = ProbeFailure(ProbeError.HTTP_SERVER, status=status)
                        if attempt < self._max_attempts:
                            await asyncio.sleep(min(0.5 * (2 ** (attempt - 1)), 4.0))
                            continue
                        raise last_error
                    if status >= 400:
                        raise ProbeFailure(ProbeError.HTTP_STATUS, status=status)

                    media = (
                        response.headers.get("Content-Type", "")
                        .split(";", 1)[0]
                        .strip()
                        .lower()
                    )
                    if media not in allowed_media:
                        raise ProbeFailure(ProbeError.CONTENT_TYPE, status=status)

                    chunks = bytearray()
                    async for chunk in response.aiter_bytes():
                        chunks.extend(chunk)
                        if len(chunks) > self._max_bytes:
                            raise ProbeFailure(ProbeError.RESPONSE_SIZE, status=status)
                    body = bytes(chunks)
                    retrieved = datetime.now(UTC)
                    logger.info(
                        "earthquake_provider_fetch_ok",
                        extra={
                            "provider": provider,
                            "status": status,
                            "bytes": len(body),
                        },
                    )
                    return FdsnHttpResponse(
                        provider=provider,
                        url_redacted=f"https://{url.host}{url.path}",
                        status_code=status,
                        content_type=media,
                        body=body,
                        retrieved_at=retrieved,
                        raw_sha256=sha256(body).hexdigest(),
                        request_sha256=request_sha256,
                    )
            except httpx.TransportError as exc:
                err_code = transport_failure(exc)
                last_error = ProbeFailure(err_code)
                if err_code == ProbeError.TLS or attempt >= self._max_attempts:
                    raise last_error from None
                await asyncio.sleep(min(0.5 * (2 ** (attempt - 1)), 4.0))

        raise last_error or ProbeFailure(ProbeError.TRANSPORT)
