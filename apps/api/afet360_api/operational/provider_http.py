"""Bounded HTTPS access for the fixed operational provider probes."""

import asyncio
from csv import Error as CsvError
from collections.abc import Awaitable, Callable
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from hashlib import sha256
from ipaddress import IPv6Address, ip_address
import logging
from math import ceil
from random import random
import socket
import ssl
from typing import cast
from uuid import uuid4

import httpx

from afet360_api.config import Settings

from .probe_contracts import (
    MEDIA,
    RETRYABLE,
    ProbeError,
    ProbeEvidence,
    ProbeName,
    status_for_error,
)
from .probe_targets import Endpoint, ProbeFailure, check_target, endpoint


logger = logging.getLogger("afet360.provider")
Resolver = Callable[[str], Awaitable[list[str]]]
_firms_request = ContextVar("firms_request", default=False)


def _allow_transport_log(_record: logging.LogRecord) -> bool:
    # httpcore traces unfiltered response headers, including redirect URLs.
    return not _firms_request.get()


for _transport_logger in ("httpcore.connection", "httpcore.http11", "httpx"):
    logging.getLogger(_transport_logger).addFilter(_allow_transport_log)


async def resolve(host: str) -> list[str]:
    answers = await asyncio.get_running_loop().getaddrinfo(
        host, 443, type=socket.SOCK_STREAM
    )
    return list(dict.fromkeys(str(answer[4][0]) for answer in answers))


def public_targets(answers: list[str]) -> list[str]:
    addresses = []
    for raw in answers:
        try:
            ip = ip_address(raw)
        except ValueError:
            raise ProbeFailure(ProbeError.ADDRESS_BLOCKED) from None
        if isinstance(ip, IPv6Address) and ip.ipv4_mapped is not None:
            ip = ip.ipv4_mapped
        if not ip.is_global or ip.is_multicast or ip.is_reserved or ip.is_unspecified:
            raise ProbeFailure(ProbeError.ADDRESS_BLOCKED)
        addresses.append(ip)
    if not addresses:
        raise ProbeFailure(ProbeError.TRANSPORT)
    return [str(ip) for ip in sorted(set(addresses), key=lambda ip: ip.version)]


def retry_after_seconds(raw: str | None) -> int | None:
    if raw is None:
        return None
    value = raw.strip()
    if value.isascii() and value.isdecimal():
        return min(86_400, int(value[:6]))
    try:
        boundary = parsedate_to_datetime(value)
        if boundary.utcoffset() is not None:
            return min(
                86_400, max(0, ceil((boundary - datetime.now(UTC)).total_seconds()))
            )
    except (ValueError, OverflowError, TypeError):
        pass
    return None


def transport_failure(error: httpx.TransportError) -> ProbeError:
    cause: BaseException | None = error
    while cause is not None:
        if isinstance(cause, ssl.SSLError):
            return ProbeError.TLS
        cause = cause.__cause__
    if isinstance(error, httpx.ConnectTimeout):
        return ProbeError.CONNECT_TIMEOUT
    if isinstance(error, httpx.ReadTimeout):
        return ProbeError.READ_TIMEOUT
    return ProbeError.TRANSPORT


def default_transport(context: ssl.SSLContext) -> httpx.AsyncHTTPTransport:
    if context.verify_mode != ssl.CERT_REQUIRED or not context.check_hostname:
        raise ValueError("Provider TLS requires certificate and hostname verification")
    return httpx.AsyncHTTPTransport(
        verify=context,
        trust_env=False,
        retries=0,
        http2=False,
        limits=httpx.Limits(max_connections=4, max_keepalive_connections=0),
    )


@dataclass(frozen=True)
class HttpDocument:
    body: bytes
    media: MEDIA
    count: int
    retrieved_at: datetime
    attempts: int

    @property
    def checksum(self) -> str:
        return sha256(self.body).hexdigest()


class ProviderHttpClient:
    """One rate-limit and connection budget for the lifetime of a caller's client."""

    def __init__(
        self,
        *,
        resolver: Resolver = resolve,
        transport: httpx.AsyncBaseTransport | None = None,
        max_attempts: int = 3,
        total_seconds: float = 15,
        max_bytes: int = 16_384,
    ) -> None:
        if (
            not 1 <= max_attempts <= 3
            or not 0 < total_seconds <= 30
            or not 1 <= max_bytes <= 2_097_152
        ):
            raise ValueError("Invalid probe budget")
        self.max_attempts = max_attempts
        self.total_seconds = total_seconds
        self.max_bytes = max_bytes
        self.resolver = resolver
        self.transport = (
            transport
            if transport is not None
            else default_transport(ssl.create_default_context())
        )
        self._next: dict[ProbeName, float] = {}
        self._locks: dict[ProbeName, asyncio.Lock] = {}

    async def __aenter__(self) -> "ProviderHttpClient":
        return self

    async def __aexit__(self, *_exc: object) -> None:
        await self.transport.aclose()

    async def _wait(self, source: ProbeName, gap: float) -> None:
        loop = asyncio.get_running_loop()
        while (delay := self._next.get(source, 0) - loop.time()) > 0:
            await asyncio.sleep(delay)
        self._next[source] = loop.time() + gap

    async def _request(
        self, source: ProbeName, target: Endpoint, attempt: int
    ) -> tuple[bytes, MEDIA, int]:
        check_target(source, target.url)
        host = target.url.host
        ip_addresses = public_targets(await self.resolver(host))
        address = ip_addresses[(attempt - 1) % len(ip_addresses)]
        # Connect to the vetted IP. TLS still authenticates the original provider's hostname.
        request = httpx.Request(
            "GET",
            target.url.copy_with(host=address),
            headers={
                "Host": host,
                "Accept": ", ".join(target.media),
                "Accept-Encoding": "identity",
                "User-Agent": "AFET360-readiness/2A",
            },
            extensions={
                "sni_hostname": host,
                "timeout": {"connect": 4, "read": 5, "write": 4, "pool": 4},
            },
        )
        credential = (
            target.url.path.split("/")[4].encode("ascii")
            if source == ProbeName.NASA_FIRMS
            else None
        )
        log_token = _firms_request.set(credential is not None)
        try:
            response = await self.transport.handle_async_request(request)
            try:
                return await self._payload(response, target, credential)
            finally:
                await response.aclose()
        except httpx.TransportError as exc:
            raise ProbeFailure(transport_failure(exc)) from None
        finally:
            _firms_request.reset(log_token)

    async def _payload(
        self, response: httpx.Response, target: Endpoint, credential: bytes | None
    ) -> tuple[bytes, MEDIA, int]:
        code = response.status_code
        if 300 <= code < 400:
            raise ProbeFailure(ProbeError.REDIRECT, code)
        if code == 401:
            raise ProbeFailure(ProbeError.HTTP_AUTH, code)
        if code == 403:
            raise ProbeFailure(ProbeError.HTTP_FORBIDDEN, code)
        if code == 429 or 500 <= code < 600:
            raise ProbeFailure(
                ProbeError.RATE_LIMIT if code == 429 else ProbeError.HTTP_SERVER,
                code,
                retry_after_seconds(response.headers.get("retry-after")),
            )
        if code != 200:
            raise ProbeFailure(ProbeError.HTTP_STATUS, code)
        media = (
            response.headers.get("content-type", "").partition(";")[0].lower().strip()
        )
        if (
            media not in target.media
            or response.headers.get("content-encoding", "identity").lower()
            != "identity"
        ):
            raise ProbeFailure(ProbeError.CONTENT_TYPE, code)
        length = response.headers.get("content-length")
        if length is not None and (
            not length.isascii()
            or not length.isdecimal()
            or len(length) > 7
            or int(length) > self.max_bytes
        ):
            raise ProbeFailure(ProbeError.RESPONSE_SIZE, code)
        body = bytearray()
        async for chunk in response.aiter_raw():
            if len(body) + len(chunk) > self.max_bytes:
                raise ProbeFailure(ProbeError.RESPONSE_SIZE, code)
            body.extend(chunk)
        try:
            if not body:
                raise ValueError("Empty document")
            payload = bytes(body)
            count = target.validate(payload)
            if credential is not None and credential in payload:
                raise ValueError("Response contains credential")
        except ProbeFailure:
            raise
        except (
            ValueError,
            KeyError,
            TypeError,
            OverflowError,
            RecursionError,
            CsvError,
        ):
            raise ProbeFailure(ProbeError.INVALID_DOCUMENT, code) from None
        return payload, cast(MEDIA, media), count

    async def _retrieve(
        self, source: ProbeName, target: Endpoint
    ) -> tuple[HttpDocument | None, ProbeFailure | None, int]:
        attempts = 0
        result: HttpDocument | None = None
        failure: ProbeFailure | None = None
        loop = asyncio.get_running_loop()
        deadline = loop.time() + self.total_seconds
        lock = self._locks.setdefault(source, asyncio.Lock())
        try:
            async with asyncio.timeout_at(deadline), lock:
                for attempt in range(1, self.max_attempts + 1):
                    await self._wait(source, target.min_interval)
                    attempts = attempt
                    try:
                        body, media, count = await self._request(
                            source, target, attempt
                        )
                    except (ProbeFailure, OSError) as exc:
                        failure = (
                            exc
                            if isinstance(exc, ProbeFailure)
                            else ProbeFailure(ProbeError.TRANSPORT)
                        )
                        if failure.category not in RETRYABLE:
                            break
                        delay = max(
                            float(failure.retry_after or 0),
                            2 ** (attempt - 1) * (1 + random() * 0.25),
                        )
                        self._next[source] = max(
                            self._next[source], loop.time() + delay
                        )
                        if (
                            self._next[source] >= deadline
                            or attempt == self.max_attempts
                        ):
                            break
                    else:
                        result = HttpDocument(body, media, count, datetime.now(UTC), attempts)
                        failure = None
                        break
        except ProbeFailure as exc:
            failure = exc
        except TimeoutError:
            failure = ProbeFailure(ProbeError.TOTAL_TIMEOUT)
        return result, failure, attempts

    async def fetch_forecast(self, target: Endpoint) -> HttpDocument:
        return await self.fetch(ProbeName.OPEN_METEO, target)

    async def fetch(self, source: ProbeName, target: Endpoint) -> HttpDocument:
        result, failure, _ = await self._retrieve(source, target)
        if failure is not None:
            raise failure
        assert result is not None
        return result

    async def fetch_firms(self, target: Endpoint) -> HttpDocument:
        result, failure, _ = await self._retrieve(ProbeName.NASA_FIRMS, target)
        if failure is not None:
            raise failure
        assert result is not None
        return result

    async def probe(self, source: ProbeName, settings: Settings) -> ProbeEvidence:
        correlation = uuid4()
        failure: ProbeFailure | None
        try:
            target = endpoint(source, settings)
        except ProbeFailure as exc:
            result, failure, attempts = None, exc, 0
        else:
            result, failure, attempts = await self._retrieve(source, target)
        error = failure.category if failure else None
        evidence = ProbeEvidence(
            source_id=source,
            correlation_id=correlation,
            checked_at=datetime.now(UTC),
            attempts=attempts,
            state=status_for_error(error),
            error=error,
            http_status=failure.status if failure else 200,
            retry_after_seconds=failure.retry_after if failure else None,
            response_bytes=len(result.body) if result else None,
            response_format=result.media if result else None,
            response_sha256=result.checksum if result else None,
            record_count=result.count if result else None,
        )
        logger.info(
            "provider_probe source=%s correlation_id=%s state=%s error=%s attempts=%d",
            source.value,
            correlation,
            evidence.state.value,
            error.value if error else "NONE",
            attempts,
        )
        return evidence
