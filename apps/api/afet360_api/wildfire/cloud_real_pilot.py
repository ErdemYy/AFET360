"""Controlled real Google Colab VIIRS pilot engine (WF-4A-CLOUD-PILOT-ENABLEMENT).

Enables a strictly guarded, user-approved real NASA VIIRS cloud pilot (3-5 granule pairs,
<= 1 GiB total transfer including retries/failed/partial reads, <= 15 min wall-clock,
single-worker CPU-only) by reusing the canonical Phase 4A scientific engine
(`earthdata_coverage`, `coverage_streaming`, `grid`, `manifests`) and hardened ZIP bundle
security (`cloud_security`).

Real bulk acquisition remains BLOCKED. Real local archive writes remain BLOCKED; local
import targets an isolated quarantine directory only.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
import json
import math
import os
from pathlib import Path, PurePosixPath
import stat
import time
from typing import Annotated, Any, Final, Literal
from urllib.parse import urljoin, urlparse
import zipfile

import h5py
import httpx
import numpy as np
from pydantic import Field, StrictInt, model_validator

from afet360_api.science.common import (
    Contract,
    DataOrigin,
    ScientificNumber,
    Text,
)

from .catalog import PRIMARY_GRID_M, SENSITIVITY_GRID_M
from .cloud_contracts import (
    CLOUD_BUNDLE_SCHEMA_VERSION,
    CloudBundleManifest,
    CloudPlatform,
    ExecutionMode,
)
from .cloud_security import (
    VALID_PACKAGE_IDS,
    BundleSecurityError,
    inspect_earthdata_token_metadata,
    normalize_earthdata_token,
    redact_secrets,
    resolve_cloud_secrets,
    validate_and_inspect_bundle_zip,
)
from .coverage_streaming import (
    COVERAGE_ALGORITHM_VERSION,
    VIIRS_COVERAGE_PAIRS,
    compute_coverage_metrics,
)
from .earthdata_coverage import (
    HDF5_MAGIC,
    TRUSTED_EARTHDATA_AUTH_HOSTS,
    VIIRS_14IMG_FIRE_MASK_CLASSES,
)
from .grid import MUGLA_REFERENCE_SHA256, MuglaSpatialContext, load_mugla_context
from .manifests import (
    deterministic_provenance_id,
    deterministic_revision_id,
    file_sha256,
    get_process_rss_bytes,
    write_atomic_json,
)

REAL_PILOT_SCHEMA_VERSION: Final = "afet360.wildfire.real_cloud_pilot_plan.v1"
REAL_PILOT_HARD_MAX_PAIRS: Final = 5
REAL_PILOT_HARD_MAX_TRANSFER_BYTES: Final = 1024 * 1024 * 1024  # 1 GiB
REAL_PILOT_HARD_MAX_WALL_SECONDS: Final = 900.0  # 15 minutes
REAL_PILOT_HARD_MAX_CPU_THREADS: Final = 2
REAL_PILOT_HARD_MAX_RAM_MIB: Final = 2048.0
REAL_PILOT_HARD_MAX_TEMP_DISK_BYTES: Final = 2 * 1024 * 1024 * 1024  # 2 GiB
REAL_PILOT_HARD_MAX_RETRIES: Final = 3
MAX_PREFLIGHT_PROBE_BYTES: Final = 1024 * 1024  # 1 MiB hard cap for auth diagnostics
MAX_ERROR_BODY_BYTES: Final = 65_536  # 64 KiB cap for non-200 error response bodies
PREFLIGHT_RANGE_HEADER: Final = "bytes=0-63"
PREFLIGHT_SUCCESS_SAMPLE_BYTES: Final = 64
PREFLIGHT_ERROR_SAMPLE_BYTES: Final = 4_096

_FORBIDDEN_SYNTHETIC_TOKENS = ("syn-", "synthetic", "dummy", "mock-granule", "fake-")
_VALID_PLATFORM_PRODUCTS: dict[str, tuple[str, str]] = {
    p["platform"]: (p["fire_product"], p["geo_product"]) for p in VIIRS_COVERAGE_PAIRS
}


class RealPilotBlockedError(RuntimeError):
    """Raised when controlled real pilot execution is blocked by safety or readiness gates."""


class RealPilotBudgetExceededError(RuntimeError):
    """Raised when any hard real pilot budget cap is exceeded."""


class RealPilotCheckpointError(RuntimeError):
    """Raised when a real pilot checkpoint is contradictory, corrupted, or tampered."""


class RealPilotBudget(Contract):
    """Non-negotiable hard limits for a controlled real cloud pilot."""

    max_granule_pairs: Annotated[
        StrictInt, Field(ge=1, le=REAL_PILOT_HARD_MAX_PAIRS)
    ] = REAL_PILOT_HARD_MAX_PAIRS
    max_transfer_bytes: Annotated[
        StrictInt, Field(ge=1, le=REAL_PILOT_HARD_MAX_TRANSFER_BYTES)
    ] = REAL_PILOT_HARD_MAX_TRANSFER_BYTES
    max_wall_seconds: Annotated[
        ScientificNumber, Field(gt=0, le=REAL_PILOT_HARD_MAX_WALL_SECONDS)
    ] = REAL_PILOT_HARD_MAX_WALL_SECONDS
    max_cpu_threads: Annotated[
        StrictInt, Field(ge=1, le=REAL_PILOT_HARD_MAX_CPU_THREADS)
    ] = REAL_PILOT_HARD_MAX_CPU_THREADS
    max_ram_mib: Annotated[
        ScientificNumber, Field(gt=0, le=REAL_PILOT_HARD_MAX_RAM_MIB)
    ] = REAL_PILOT_HARD_MAX_RAM_MIB
    max_temp_disk_bytes: Annotated[
        StrictInt, Field(ge=1, le=REAL_PILOT_HARD_MAX_TEMP_DISK_BYTES)
    ] = REAL_PILOT_HARD_MAX_TEMP_DISK_BYTES
    max_retries_per_granule: Annotated[
        StrictInt, Field(ge=0, le=REAL_PILOT_HARD_MAX_RETRIES)
    ] = 2
    single_worker: Literal[True] = True
    cpu_only: Literal[True] = True


class RealPilotGranulePair(Contract):
    """One verified real NASA VIIRS fire-mask + I-band geolocation granule pair."""

    pair_key: Text
    provider: Literal["nasa_earthdata"] = "nasa_earthdata"
    platform: Literal["Suomi-NPP", "NOAA-20", "NOAA-21"]
    fire_product: Text
    geo_product: Text
    acquisition_timestamp_utc: Text
    time_end_utc: Text | None = None
    day_night_flag: Text = "UNKNOWN"
    aoi_overlap_fraction: Annotated[ScientificNumber, Field(gt=0.0, le=1.0)]
    fire_granule_id: Text
    fire_title: Text
    fire_size_mb: Annotated[ScientificNumber, Field(gt=0.0, le=512.0)]
    fire_url: Text
    geo_granule_id: Text
    geo_title: Text
    geo_size_mb: Annotated[ScientificNumber, Field(gt=0.0, le=512.0)]
    geo_url: Text
    source_revision: Text

    @model_validator(mode="after")
    def validate_real_pair_identity(self) -> RealPilotGranulePair:
        expected = _VALID_PLATFORM_PRODUCTS.get(self.platform)
        if expected is None or (self.fire_product, self.geo_product) != expected:
            raise ValueError(
                f"Fire/geo products ({self.fire_product}, {self.geo_product}) do not match platform {self.platform}"
            )
        for label, val in (
            ("pair_key", self.pair_key),
            ("fire_granule_id", self.fire_granule_id),
            ("geo_granule_id", self.geo_granule_id),
            ("fire_title", self.fire_title),
            ("geo_title", self.geo_title),
        ):
            lower = val.lower()
            if any(tok in lower for tok in _FORBIDDEN_SYNTHETIC_TOKENS):
                raise ValueError(
                    f"Real pilot pair rejected synthetic identifier in {label}: {val}"
                )
        for url_label, url in (("fire_url", self.fire_url), ("geo_url", self.geo_url)):
            parsed = urlparse(url)
            if parsed.scheme != "https" or not parsed.netloc:
                raise ValueError(f"{url_label} must be a valid HTTPS URL")
        return self


class RealPilotPlan(Contract):
    """Explicit, small, version-pinned real cloud pilot plan."""

    schema_version: Literal["afet360.wildfire.real_cloud_pilot_plan.v1"] = (
        REAL_PILOT_SCHEMA_VERSION
    )
    pilot_id: Text
    package_id: Text
    package_title: Text
    data_origin: Literal["observed"] = "observed"
    execution_mode: Literal["approved_real_pilot"] = "approved_real_pilot"
    provider: Literal["nasa_earthdata"] = "nasa_earthdata"
    cmr_queried_at_utc: Text | None = None
    bbox_wgs84: Text = "27.1,36.2,29.8,37.65"
    aoi_reference_sha256: Text = MUGLA_REFERENCE_SHA256
    grid_crs: Literal["EPSG:32635"] = "EPSG:32635"
    primary_cell_count: Literal[229] = 229
    sensitivity_cell_count: Literal[813] = 813
    processing_algorithm_version: Text = COVERAGE_ALGORITHM_VERSION
    overlap_with_local_jul2021_pilot: bool = False
    expected_pair_count: Annotated[StrictInt, Field(ge=1, le=REAL_PILOT_HARD_MAX_PAIRS)]
    expected_total_transfer_mb: Annotated[ScientificNumber, Field(gt=0.0, le=1024.0)]
    budget: RealPilotBudget = Field(default_factory=RealPilotBudget)
    pairs: tuple[RealPilotGranulePair, ...]

    @model_validator(mode="after")
    def validate_plan_bounds(self) -> RealPilotPlan:
        if self.package_id not in VALID_PACKAGE_IDS:
            raise ValueError(f"Invalid package_id: {self.package_id}")
        if self.aoi_reference_sha256 != MUGLA_REFERENCE_SHA256:
            raise ValueError("aoi_reference_sha256 does not match Muğla AOI v1 hash")
        if len(self.pairs) < 1 or len(self.pairs) > self.budget.max_granule_pairs:
            raise ValueError(
                f"Pilot plan has {len(self.pairs)} pairs; allowed 1..{self.budget.max_granule_pairs}"
            )
        if len(self.pairs) != self.expected_pair_count:
            raise ValueError("expected_pair_count does not match len(pairs)")
        keys = [p.pair_key for p in self.pairs]
        if len(set(keys)) != len(keys):
            raise ValueError("Duplicate pair_key found in pilot plan")
        return self


@dataclass(frozen=True)
class EarthdataHostProbeResult:
    """Safe, secret-free HTTP diagnostic result for one NASA Earthdata DAAC host."""

    provider_host: str
    verified: bool
    status: str
    http_status: int | None
    final_hostname: str | None
    redirect_statuses: tuple[int, ...]
    redirect_hosts: tuple[str, ...]
    auth_header_sent_to_final_host: bool
    error_class: str | None
    bytes_transferred: int
    elapsed_seconds: float
    detail: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "provider_host": self.provider_host,
            "verified": self.verified,
            "status": self.status,
            "http_status": self.http_status,
            "final_hostname": self.final_hostname,
            "redirect_statuses": list(self.redirect_statuses),
            "redirect_hosts": list(self.redirect_hosts),
            "auth_header_sent_to_final_host": self.auth_header_sent_to_final_host,
            "error_class": self.error_class,
            "bytes_transferred": self.bytes_transferred,
            "elapsed_seconds": self.elapsed_seconds,
            "detail": self.detail,
        }


@dataclass(frozen=True)
class EarthdataAuthPreflightResult:
    """Live NASA Earthdata authentication preflight summary (strictly <= 1 MiB diagnostic cap)."""

    verified: bool
    status: str
    auth_method: str
    error_class: str | None
    token_metadata: dict[str, Any]
    diagnostic_transfer_bytes: int
    elapsed_seconds: float
    probes: tuple[EarthdataHostProbeResult, ...]
    remediation_hint: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "verified": self.verified,
            "status": self.status,
            "auth_method": self.auth_method,
            "error_class": self.error_class,
            "token_metadata": dict(self.token_metadata),
            "diagnostic_transfer_bytes": self.diagnostic_transfer_bytes,
            "elapsed_seconds": self.elapsed_seconds,
            "probes": [p.to_dict() for p in self.probes],
            "remediation_hint": self.remediation_hint,
        }


@dataclass(frozen=True)
class RealPilotReadinessReport:
    """Structured pre-flight gate result for controlled real pilot execution."""

    ready: bool
    checks: dict[str, bool]
    blocking_reasons: tuple[str, ...]
    secret_source: str | None = None
    earthdata_authentication_verified: bool = False
    auth_preflight_status: str = "NOT_RUN_OFFLINE"

    def to_dict(self) -> dict[str, Any]:
        return {
            "ready": self.ready,
            "checks": dict(self.checks),
            "blocking_reasons": list(self.blocking_reasons),
            "secret_source": self.secret_source,
            "earthdata_authentication_verified": self.earthdata_authentication_verified,
            "auth_preflight_status": self.auth_preflight_status,
        }


@dataclass(frozen=True)
class DownloadAccountingResult:
    """Exact transfer accounting for one granule download (including retries/partials)."""

    status: str
    local_path: str | None
    file_size_bytes: int
    total_bytes_transferred: int
    failed_or_retry_bytes: int
    retry_count: int
    sha256: str | None
    elapsed_seconds: float
    error_message: str | None = None
    http_status: int | None = None
    final_hostname: str | None = None
    redirect_statuses: tuple[int, ...] = ()
    error_class: str | None = None


DownloaderFn = Callable[[str, Path, str, int, int], DownloadAccountingResult]
ProcessorFn = Callable[
    [RealPilotGranulePair, Path, Path, MuglaSpatialContext], dict[str, Any]
]
ProgressCallback = Callable[[dict[str, Any]], None]


def load_real_pilot_plan(plan_path: Path) -> RealPilotPlan:
    """Load and strictly validate a real cloud pilot plan JSON file."""
    if not plan_path.is_file():
        raise FileNotFoundError(f"Real pilot plan file not found: {plan_path}")
    raw = json.loads(plan_path.read_text(encoding="utf-8"))
    return RealPilotPlan.model_validate(raw)


def _is_inside_real_local_archive(target_path: Path) -> bool:
    norm = str(target_path.resolve()).replace("\\", "/").lower()
    return "/.local/research/wildfire" in norm or norm.endswith(
        "/.local/research/wildfire"
    )


def _read_capped_error_body(
    resp: httpx.Response,
    *,
    max_bytes: int = MAX_ERROR_BODY_BYTES,
) -> tuple[bytes, int, bool]:
    """Stream-read a bounded error body so huge error pages never blow RAM or transfer budget."""
    chunks: list[bytes] = []
    total = 0
    truncated = False
    for chunk in resp.iter_bytes(chunk_size=4096):
        if not chunk:
            continue
        remaining = max_bytes - total
        if remaining <= 0:
            truncated = True
            break
        if len(chunk) > remaining:
            chunks.append(chunk[:remaining])
            total += remaining
            truncated = True
            break
        chunks.append(chunk)
        total += len(chunk)
    return b"".join(chunks), total, truncated


def _classify_http_auth_error(
    *,
    status_code: int,
    body_bytes: bytes,
    final_hostname: str | None,
    redirect_hosts: tuple[str, ...],
    auth_sent_to_final: bool,
    token: str,
) -> tuple[str, str, str]:
    """Classify HTTP 401/403 responses into (status, error_class, redacted_detail)."""
    raw_text = body_bytes.decode("utf-8", errors="replace").strip()
    safe_text = redact_secrets(raw_text, {"EARTHDATA_TOKEN": token})[:200]
    json_error: str | None = None
    json_desc: str | None = None
    try:
        parsed = json.loads(raw_text)
        if isinstance(parsed, dict):
            if isinstance(parsed.get("error"), str):
                json_error = parsed["error"].strip().lower()
            if isinstance(parsed.get("error_description"), str):
                json_desc = redact_secrets(
                    parsed["error_description"].strip(), {"EARTHDATA_TOKEN": token}
                )[:140]
    except Exception:
        pass

    if status_code == 403:
        if not auth_sent_to_final and redirect_hosts:
            return (
                "FAILED_FORBIDDEN",
                "UNAUTHORIZED_REDIRECT_HOST_403",
                f"HTTP 403 from untrusted redirect host {final_hostname}",
            )
        detail = f"HTTP 403 Forbidden from {final_hostname}" + (
            f" ({json_error})" if json_error else ""
        )
        return ("FAILED_FORBIDDEN", "HTTP_403_FORBIDDEN", detail)

    # HTTP 401 classification
    if final_hostname == "urs.earthdata.nasa.gov":
        return (
            "FAILED_AUTH",
            "REDIRECT_AUTH_LOSS",
            "DAAC redirected to urs.earthdata.nasa.gov/oauth/authorize and rejected Bearer token (HTTP 401)",
        )
    if not auth_sent_to_final and redirect_hosts:
        return (
            "FAILED_AUTH",
            "UNAUTHORIZED_REDIRECT_HOST_401",
            f"HTTP 401 from untrusted redirect host {final_hostname} (Authorization stripped)",
        )
    if json_error and "expired" in json_error:
        return (
            "FAILED_AUTH",
            "EXPIRED_TOKEN",
            f"Earthdata token expired (HTTP 401: {json_error})",
        )
    if json_desc and "expired" in json_desc.lower():
        return (
            "FAILED_AUTH",
            "EXPIRED_TOKEN",
            f"Earthdata token expired (HTTP 401: {json_desc})",
        )
    if json_error == "invalid_token" or "invalid_token" in safe_text.lower():
        return (
            "FAILED_AUTH",
            "INVALID_TOKEN",
            f"NASA {final_hostname} rejected EARTHDATA_TOKEN with HTTP 401 invalid_token (revoked, expired, or wrong token)",
        )
    return (
        "FAILED_AUTH",
        "HTTP_401_UNAUTHORIZED",
        f"Earthdata auth failed with HTTP 401 on {final_hostname}",
    )


def _probe_single_earthdata_url(
    *,
    url: str,
    token: str,
    remaining_probe_bytes: int,
    timeout_seconds: float,
    transport: httpx.BaseTransport | None = None,
) -> EarthdataHostProbeResult:
    """Execute one strictly capped streaming Range GET probe against a NASA Earthdata DAAC URL.

    NOTE: Never uses HEAD (NASA Thin Egress App permits unauthenticated HEAD -> 303 CloudFront)
    and never uses CMR public search (which does not enforce EDL JWT revocation).
    """
    t0 = time.monotonic()
    initial_host = urlparse(url).hostname or "unknown"
    current_url = url
    redirect_statuses: list[int] = []
    redirect_hosts: list[str] = []
    bytes_transferred = 0
    max_redirects = 6

    try:
        client_kwargs: dict[str, Any] = {
            "timeout": httpx.Timeout(
                connect=min(15.0, timeout_seconds),
                read=timeout_seconds,
                write=10.0,
                pool=10.0,
            ),
            "follow_redirects": False,
            "verify": True,
        }
        if transport is not None:
            client_kwargs["transport"] = transport

        with httpx.Client(**client_kwargs) as client:
            for _hop in range(max_redirects + 1):
                parsed = urlparse(current_url)
                if parsed.scheme != "https" or not parsed.hostname:
                    return EarthdataHostProbeResult(
                        provider_host=initial_host,
                        verified=False,
                        status="FAILED_SOURCE",
                        http_status=None,
                        final_hostname=parsed.hostname,
                        redirect_statuses=tuple(redirect_statuses),
                        redirect_hosts=tuple(redirect_hosts),
                        auth_header_sent_to_final_host=False,
                        error_class="UNSAFE_NON_HTTPS_REDIRECT",
                        bytes_transferred=bytes_transferred,
                        elapsed_seconds=round(time.monotonic() - t0, 3),
                        detail=f"Refused non-HTTPS URL scheme: {parsed.scheme}",
                    )
                headers: dict[str, str] = {
                    "User-Agent": "AFET360-CloudPilot/1.1",
                    "Range": PREFLIGHT_RANGE_HEADER,
                }
                sent_auth = parsed.hostname in TRUSTED_EARTHDATA_AUTH_HOSTS
                if sent_auth:
                    headers["Authorization"] = f"Bearer {token}"

                with client.stream("GET", current_url, headers=headers) as resp:
                    if resp.status_code in {301, 302, 303, 307, 308}:
                        loc = resp.headers.get("location")
                        redirect_statuses.append(resp.status_code)
                        if not loc:
                            return EarthdataHostProbeResult(
                                provider_host=initial_host,
                                verified=False,
                                status="FAILED_SOURCE",
                                http_status=resp.status_code,
                                final_hostname=parsed.hostname,
                                redirect_statuses=tuple(redirect_statuses),
                                redirect_hosts=tuple(redirect_hosts),
                                auth_header_sent_to_final_host=sent_auth,
                                error_class="REDIRECT_MISSING_LOCATION",
                                bytes_transferred=bytes_transferred,
                                elapsed_seconds=round(time.monotonic() - t0, 3),
                                detail=f"HTTP {resp.status_code} redirect missing Location header",
                            )
                        next_url = urljoin(current_url, loc)
                        next_host = urlparse(next_url).hostname or "unknown"
                        redirect_hosts.append(next_host)
                        current_url = next_url
                        continue

                    if resp.status_code in {401, 403}:
                        cap = max(
                            0,
                            min(
                                PREFLIGHT_ERROR_SAMPLE_BYTES,
                                remaining_probe_bytes - bytes_transferred,
                            ),
                        )
                        err_body, err_len, _ = _read_capped_error_body(
                            resp, max_bytes=cap
                        )
                        bytes_transferred += err_len
                        st, err_cls, detail = _classify_http_auth_error(
                            status_code=resp.status_code,
                            body_bytes=err_body,
                            final_hostname=parsed.hostname,
                            redirect_hosts=tuple(redirect_hosts),
                            auth_sent_to_final=sent_auth,
                            token=token,
                        )
                        return EarthdataHostProbeResult(
                            provider_host=initial_host,
                            verified=False,
                            status=st,
                            http_status=resp.status_code,
                            final_hostname=parsed.hostname,
                            redirect_statuses=tuple(redirect_statuses),
                            redirect_hosts=tuple(redirect_hosts),
                            auth_header_sent_to_final_host=sent_auth,
                            error_class=err_cls,
                            bytes_transferred=bytes_transferred,
                            elapsed_seconds=round(time.monotonic() - t0, 3),
                            detail=detail,
                        )

                    if resp.status_code in {200, 206}:
                        sample_cap = max(
                            0,
                            min(
                                PREFLIGHT_SUCCESS_SAMPLE_BYTES,
                                remaining_probe_bytes - bytes_transferred,
                            ),
                        )
                        sample, sample_len, _ = _read_capped_error_body(
                            resp, max_bytes=sample_cap
                        )
                        bytes_transferred += sample_len
                        if len(sample) >= 8 and sample[:8] != HDF5_MAGIC:
                            return EarthdataHostProbeResult(
                                provider_host=initial_host,
                                verified=False,
                                status="FAILED_SOURCE",
                                http_status=resp.status_code,
                                final_hostname=parsed.hostname,
                                redirect_statuses=tuple(redirect_statuses),
                                redirect_hosts=tuple(redirect_hosts),
                                auth_header_sent_to_final_host=sent_auth,
                                error_class="NON_HDF5_PAYLOAD",
                                bytes_transferred=bytes_transferred,
                                elapsed_seconds=round(time.monotonic() - t0, 3),
                                detail="Authenticated response did not start with HDF5/NetCDF-4 magic bytes",
                            )
                        return EarthdataHostProbeResult(
                            provider_host=initial_host,
                            verified=True,
                            status="VERIFIED",
                            http_status=resp.status_code,
                            final_hostname=parsed.hostname,
                            redirect_statuses=tuple(redirect_statuses),
                            redirect_hosts=tuple(redirect_hosts),
                            auth_header_sent_to_final_host=sent_auth,
                            error_class=None,
                            bytes_transferred=bytes_transferred,
                            elapsed_seconds=round(time.monotonic() - t0, 3),
                            detail="Bearer token accepted and HDF5/NetCDF-4 stream verified",
                        )

                    cap = max(
                        0,
                        min(
                            PREFLIGHT_ERROR_SAMPLE_BYTES,
                            remaining_probe_bytes - bytes_transferred,
                        ),
                    )
                    _, err_len, _ = _read_capped_error_body(resp, max_bytes=cap)
                    bytes_transferred += err_len
                    return EarthdataHostProbeResult(
                        provider_host=initial_host,
                        verified=False,
                        status="FAILED_SOURCE",
                        http_status=resp.status_code,
                        final_hostname=parsed.hostname,
                        redirect_statuses=tuple(redirect_statuses),
                        redirect_hosts=tuple(redirect_hosts),
                        auth_header_sent_to_final_host=sent_auth,
                        error_class=f"HTTP_{resp.status_code}_SOURCE_ERROR",
                        bytes_transferred=bytes_transferred,
                        elapsed_seconds=round(time.monotonic() - t0, 3),
                        detail=f"Unexpected HTTP {resp.status_code} from {parsed.hostname}",
                    )

            return EarthdataHostProbeResult(
                provider_host=initial_host,
                verified=False,
                status="FAILED_SOURCE",
                http_status=redirect_statuses[-1] if redirect_statuses else None,
                final_hostname=urlparse(current_url).hostname,
                redirect_statuses=tuple(redirect_statuses),
                redirect_hosts=tuple(redirect_hosts),
                auth_header_sent_to_final_host=False,
                error_class="TOO_MANY_REDIRECTS",
                bytes_transferred=bytes_transferred,
                elapsed_seconds=round(time.monotonic() - t0, 3),
                detail="Exceeded maximum redirect hops during auth preflight",
            )
    except httpx.HTTPError as exc:
        safe_err = redact_secrets(
            f"{type(exc).__name__}: {str(exc)[:140]}", {"EARTHDATA_TOKEN": token}
        )
        return EarthdataHostProbeResult(
            provider_host=initial_host,
            verified=False,
            status="FAILED_NETWORK",
            http_status=None,
            final_hostname=urlparse(current_url).hostname,
            redirect_statuses=tuple(redirect_statuses),
            redirect_hosts=tuple(redirect_hosts),
            auth_header_sent_to_final_host=False,
            error_class=type(exc).__name__,
            bytes_transferred=bytes_transferred,
            elapsed_seconds=round(time.monotonic() - t0, 3),
            detail=safe_err,
        )


def verify_earthdata_authentication(
    *,
    plan: RealPilotPlan,
    bearer_token: str | None,
    max_probe_bytes: int = MAX_PREFLIGHT_PROBE_BYTES,
    timeout_seconds: float = 20.0,
    transport: httpx.BaseTransport | None = None,
) -> EarthdataAuthPreflightResult:
    """Explicit live NASA Earthdata authentication preflight across all DAAC hosts in the pilot plan.

    Uses bounded streaming Range GET (`bytes=0-63`, total diagnostic cap <= 1 MiB).
    NEVER logs or returns the token. Verifies both LP DAAC (`fire_url`) and LAADS DAAC (`geo_url`).
    """
    t0 = time.monotonic()
    capped_budget = max(64, min(max_probe_bytes, MAX_PREFLIGHT_PROBE_BYTES))
    token = normalize_earthdata_token(bearer_token)
    meta = inspect_earthdata_token_metadata(token)

    if not token:
        return EarthdataAuthPreflightResult(
            verified=False,
            status="FAILED_AUTH",
            auth_method="EARTHDATA_BEARER_TOKEN",
            error_class="MISSING_TOKEN",
            token_metadata=meta,
            diagnostic_transfer_bytes=0,
            elapsed_seconds=round(time.monotonic() - t0, 3),
            probes=(),
            remediation_hint=(
                "EARTHDATA_TOKEN eksik. Colab Secrets'a geçerli bir NASA Earthdata Login "
                "User Token ekleyin ve Notebook access'i açın."
            ),
        )

    if meta.get("has_internal_whitespace"):
        return EarthdataAuthPreflightResult(
            verified=False,
            status="FAILED_AUTH",
            auth_method="EARTHDATA_BEARER_TOKEN",
            error_class="MALFORMED_TOKEN",
            token_metadata=meta,
            diagnostic_transfer_bytes=0,
            elapsed_seconds=round(time.monotonic() - t0, 3),
            probes=(),
            remediation_hint=(
                "EARTHDATA_TOKEN içinde beklenmeyen boşluk/satır sonu var. "
                "urs.earthdata.nasa.gov -> Profile -> Generate Token sayfasından tek satır olarak yeniden kopyalayın."
            ),
        )

    if meta.get("is_expired") is True:
        return EarthdataAuthPreflightResult(
            verified=False,
            status="FAILED_AUTH",
            auth_method="EARTHDATA_BEARER_TOKEN",
            error_class="EXPIRED_TOKEN",
            token_metadata=meta,
            diagnostic_transfer_bytes=0,
            elapsed_seconds=round(time.monotonic() - t0, 3),
            probes=(),
            remediation_hint=(
                "EARTHDATA_TOKEN süresi dolmuş. urs.earthdata.nasa.gov -> Profile -> Generate Token "
                "sayfasından yeni token üretip Colab Secrets içinde güncelleyin."
            ),
        )

    # Deduplicate by DAAC hostname so we verify both LP DAAC and LAADS DAAC with minimal traffic
    target_urls: list[str] = []
    seen_hosts: set[str] = set()
    for pair in plan.pairs:
        for url in (pair.fire_url, pair.geo_url):
            host = urlparse(url).hostname or ""
            if host and host not in seen_hosts:
                seen_hosts.add(host)
                target_urls.append(url)

    probes: list[EarthdataHostProbeResult] = []
    total_diag_bytes = 0
    for url in target_urls:
        rem = max(0, capped_budget - total_diag_bytes)
        res = _probe_single_earthdata_url(
            url=url,
            token=token,
            remaining_probe_bytes=rem,
            timeout_seconds=timeout_seconds,
            transport=transport,
        )
        probes.append(res)
        total_diag_bytes += res.bytes_transferred

    all_ok = bool(probes) and all(p.verified for p in probes)
    if all_ok:
        return EarthdataAuthPreflightResult(
            verified=True,
            status="VERIFIED",
            auth_method="EARTHDATA_BEARER_TOKEN",
            error_class=None,
            token_metadata=meta,
            diagnostic_transfer_bytes=total_diag_bytes,
            elapsed_seconds=round(time.monotonic() - t0, 3),
            probes=tuple(probes),
            remediation_hint=None,
        )

    first_fail = next(p for p in probes if not p.verified)
    hint_map = {
        "FAILED_AUTH": (
            "NASA Earthdata sunucusu token'ı HTTP 401 ile reddetti. "
            "urs.earthdata.nasa.gov -> Profile -> Generate Token sayfasında aktif token sayısını (maks 2) "
            "kontrol edin, taze bir User Token üretin, Colab Secrets'taki EARTHDATA_TOKEN değerini güncelleyin "
            "ve Hücre 4'ü yeniden çalıştırın."
        ),
        "FAILED_FORBIDDEN": (
            "NASA Earthdata sunucusu HTTP 403 Forbidden döndürdü. "
            "urs.earthdata.nasa.gov -> Applications -> Authorized Apps bölümünden "
            "'LP DAAC Data Pool' / 'NASA Earthdata Cloud' ve 'LAADS' uygulamalarının onaylı olduğunu doğrulayın."
        ),
        "FAILED_NETWORK": (
            "NASA Earthdata sunucusuna ağ bağlantısı başarısız oldu. İnternet/Colab ağını kontrol edip tekrar deneyin."
        ),
        "FAILED_SOURCE": (
            "NASA veri uç noktası beklenmeyen yanıt döndürdü. Pilot planındaki URL ve sunucu durumunu kontrol edin."
        ),
    }
    return EarthdataAuthPreflightResult(
        verified=False,
        status=first_fail.status,
        auth_method="EARTHDATA_BEARER_TOKEN",
        error_class=first_fail.error_class,
        token_metadata=meta,
        diagnostic_transfer_bytes=total_diag_bytes,
        elapsed_seconds=round(time.monotonic() - t0, 3),
        probes=tuple(probes),
        remediation_hint=hint_map.get(first_fail.status),
    )


def validate_real_pilot_readiness(
    *,
    plan: RealPilotPlan | None,
    mode: ExecutionMode,
    user_approved: bool,
    storage_dir: Path,
    aoi_path: Path,
    bearer_token: str | None = None,
    secret_file: Path | None = None,
    active_assignments: list[dict[str, Any]] | None = None,
    auth_preflight: EarthdataAuthPreflightResult | None = None,
    require_auth_verified: bool = False,
) -> RealPilotReadinessReport:
    """Enforce mandatory safety and readiness gates before real pilot execution.

    Distinguishes offline token presence (`earthdata_token_available`, 0 B network transfer)
    from live NASA acceptance (`earthdata_authentication_verified`, explicit network preflight).
    """
    checks: dict[str, bool] = {}
    reasons: list[str] = []

    # 1. Explicit user approval + APPROVED_REAL_PILOT mode
    approved_ok = bool(user_approved and mode == ExecutionMode.APPROVED_REAL_PILOT)
    checks["explicit_user_approval"] = approved_ok
    if not approved_ok:
        reasons.append(
            "Explicit user approval (user_approved=True) and mode=APPROVED_REAL_PILOT are required."
        )

    # 2 & 3. Valid plan & valid fire/geo pairing
    plan_ok = plan is not None and 1 <= len(plan.pairs) <= REAL_PILOT_HARD_MAX_PAIRS
    checks["valid_pilot_plan"] = plan_ok
    if not plan_ok:
        reasons.append(
            "Valid RealPilotPlan with 1-5 real VIIRS granule pairs is required."
        )

    pairing_ok = False
    if plan is not None:
        pairing_ok = all(
            _VALID_PLATFORM_PRODUCTS.get(p.platform) == (p.fire_product, p.geo_product)
            for p in plan.pairs
        )
    checks["valid_fire_geo_pairing"] = pairing_ok
    if not pairing_ok:
        reasons.append(
            "Fire mask and geolocation granule pairs failed platform/product matching."
        )

    # 4. EARTHDATA_TOKEN present (never logged)
    secret_source: str | None = None
    token_val = normalize_earthdata_token(bearer_token)
    if token_val:
        secret_source = "explicit_parameter"
    else:
        resolved, status = resolve_cloud_secrets(
            ("EARTHDATA_TOKEN",), secret_file=secret_file
        )
        token_val = normalize_earthdata_token(resolved.get("EARTHDATA_TOKEN"))
        secret_source = status.sources.get("EARTHDATA_TOKEN")
    token_ok = bool(token_val)
    checks["earthdata_token_available"] = token_ok
    if not token_ok:
        reasons.append(
            "EARTHDATA_TOKEN is missing. Configure it in Colab Secrets or environment."
        )

    # 5. Hard budget bounds
    budget_ok = False
    if plan is not None:
        b = plan.budget
        budget_ok = (
            1 <= b.max_granule_pairs <= REAL_PILOT_HARD_MAX_PAIRS
            and 1 <= b.max_transfer_bytes <= REAL_PILOT_HARD_MAX_TRANSFER_BYTES
            and 0 < b.max_wall_seconds <= REAL_PILOT_HARD_MAX_WALL_SECONDS
            and 1 <= b.max_cpu_threads <= REAL_PILOT_HARD_MAX_CPU_THREADS
            and 0 < b.max_ram_mib <= REAL_PILOT_HARD_MAX_RAM_MIB
            and 1 <= b.max_temp_disk_bytes <= REAL_PILOT_HARD_MAX_TEMP_DISK_BYTES
            and b.single_worker is True
            and b.cpu_only is True
        )
    checks["budget_within_hard_limits"] = budget_ok
    if not budget_ok:
        reasons.append(
            "Pilot budget exceeds hard pilot caps (5 pairs / 1 GiB / 15 min / 2 threads / 2 GiB RAM)."
        )

    # 6. Persistent checkpoint storage separate from synthetic workspace and real archive
    storage_norm = str(storage_dir).replace("\\", "/").lower()
    storage_isolated = (
        "synthetic" not in storage_norm
        and not _is_inside_real_local_archive(storage_dir)
    )
    checks["isolated_checkpoint_storage"] = storage_isolated
    if not storage_isolated:
        reasons.append(
            "Real pilot checkpoint storage must be isolated from synthetic workspaces and real local archive."
        )

    # 7. Scientific engine + Muğla AOI v1 hash
    sci_ok = False
    if aoi_path.is_file():
        try:
            digest = file_sha256(aoi_path)
            sci_ok = digest == MUGLA_REFERENCE_SHA256
        except Exception:
            sci_ok = False
    checks["scientific_engine_ready"] = sci_ok
    if not sci_ok:
        reasons.append(
            f"Muğla AOI v1 reference file missing or SHA-256 mismatch at {aoi_path}."
        )

    # 8. No assignment conflict
    conflict_free = True
    if plan is not None and active_assignments:
        plan_keys = {p.pair_key for p in plan.pairs}
        for rec in active_assignments:
            if rec.get("status") == "ASSIGNED":
                rec_items = set(rec.get("item_ids", []))
                if plan_keys & rec_items or rec.get("shard_id") == plan.pilot_id:
                    conflict_free = False
                    break
    checks["no_assignment_conflict"] = conflict_free
    if not conflict_free:
        reasons.append(
            "Active assignment conflict detected for this pilot shard/granules."
        )

    # 9. Explicit live NASA Earthdata authentication verification (optional in offline mode)
    auth_verified = False
    auth_preflight_status = "NOT_RUN_OFFLINE"
    if auth_preflight is not None:
        auth_verified = bool(auth_preflight.verified)
        auth_preflight_status = auth_preflight.status
        checks["earthdata_authentication_verified"] = auth_verified
        if not auth_verified:
            reasons.append(
                f"NASA Earthdata authentication preflight failed ({auth_preflight.status}: {auth_preflight.error_class})."
            )
    elif require_auth_verified:
        checks["earthdata_authentication_verified"] = False
        auth_preflight_status = "REQUIRED_NOT_RUN"
        reasons.append(
            "Live NASA Earthdata authentication preflight has not been verified yet."
        )

    return RealPilotReadinessReport(
        ready=all(checks.values()),
        checks=checks,
        blocking_reasons=tuple(reasons),
        secret_source=secret_source,
        earthdata_authentication_verified=auth_verified,
        auth_preflight_status=auth_preflight_status,
    )


def download_granule_with_accounting(
    url: str,
    dest_path: Path,
    bearer_token: str,
    remaining_budget_bytes: int,
    max_retries: int = 2,
    *,
    transport: httpx.BaseTransport | None = None,
) -> DownloadAccountingResult:
    """Securely download one NASA Earthdata granule while accounting for EVERY byte transferred.

    Counts successful bytes, partial bytes before failure, capped non-200 error response bodies,
    and retry bytes against `remaining_budget_bytes`. Never logs `bearer_token`, strips
    `Authorization` when redirecting to pre-signed CloudFront/S3/untrusted hosts, and
    distinguishes FAILED_AUTH (401), FAILED_FORBIDDEN (403), FAILED_NETWORK, FAILED_SOURCE,
    and BUDGET_EXCEEDED.
    """
    t0 = time.monotonic()
    token = normalize_earthdata_token(bearer_token)
    if not token:
        return DownloadAccountingResult(
            status="FAILED_AUTH",
            local_path=None,
            file_size_bytes=0,
            total_bytes_transferred=0,
            failed_or_retry_bytes=0,
            retry_count=0,
            sha256=None,
            elapsed_seconds=0.0,
            error_message="EARTHDATA_TOKEN is required",
            error_class="MISSING_TOKEN",
        )

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    total_transferred = 0
    failed_or_retry_bytes = 0
    retry_count = 0
    last_error = "Unknown download error"
    last_status_kind = "FAILED_SOURCE"
    last_http_status: int | None = None
    last_hostname: str | None = urlparse(url).hostname
    last_redirect_statuses: tuple[int, ...] = ()
    last_error_class: str | None = None
    tmp_path = dest_path.with_suffix(dest_path.suffix + ".part")

    for attempt in range(max_retries + 1):
        if attempt > 0:
            retry_count += 1
        budget_left = remaining_budget_bytes - total_transferred
        if budget_left <= 0:
            return DownloadAccountingResult(
                status="BUDGET_EXCEEDED",
                local_path=None,
                file_size_bytes=0,
                total_bytes_transferred=total_transferred,
                failed_or_retry_bytes=failed_or_retry_bytes,
                retry_count=retry_count,
                sha256=None,
                elapsed_seconds=round(time.monotonic() - t0, 3),
                error_message="Cumulative real pilot transfer budget exhausted",
                http_status=last_http_status,
                final_hostname=last_hostname,
                redirect_statuses=last_redirect_statuses,
                error_class="TRANSFER_BUDGET_EXHAUSTED",
            )

        current_url = url
        redirects = 0
        max_redirects = 6
        attempt_bytes = 0
        redirect_statuses: list[int] = []
        redirect_hosts: list[str] = []
        try:
            client_kwargs: dict[str, Any] = {
                "timeout": httpx.Timeout(
                    connect=15.0, read=120.0, write=10.0, pool=10.0
                ),
                "follow_redirects": False,
                "verify": True,
            }
            if transport is not None:
                client_kwargs["transport"] = transport

            with httpx.Client(**client_kwargs) as client:
                while redirects <= max_redirects:
                    parsed = urlparse(current_url)
                    last_hostname = parsed.hostname
                    if parsed.scheme != "https" or not parsed.hostname:
                        last_status_kind = "FAILED_SOURCE"
                        last_error_class = "UNSAFE_NON_HTTPS_REDIRECT"
                        raise RuntimeError(
                            f"Refusing non-HTTPS URL scheme: {parsed.scheme}"
                        )
                    headers: dict[str, str] = {"User-Agent": "AFET360-CloudPilot/1.1"}
                    sent_auth = parsed.hostname in TRUSTED_EARTHDATA_AUTH_HOSTS
                    if sent_auth:
                        headers["Authorization"] = f"Bearer {token}"

                    with client.stream("GET", current_url, headers=headers) as resp:
                        last_http_status = resp.status_code
                        if resp.status_code in {301, 302, 303, 307, 308}:
                            redirect_statuses.append(resp.status_code)
                            last_redirect_statuses = tuple(redirect_statuses)
                            loc = resp.headers.get("location")
                            if not loc:
                                last_status_kind = "FAILED_SOURCE"
                                last_error_class = "REDIRECT_MISSING_LOCATION"
                                raise RuntimeError(
                                    f"HTTP {resp.status_code} redirect missing Location header"
                                )
                            next_url = urljoin(current_url, loc)
                            redirect_hosts.append(
                                urlparse(next_url).hostname or "unknown"
                            )
                            current_url = next_url
                            redirects += 1
                            continue
                        if resp.status_code in {401, 403}:
                            err_cap = max(
                                0,
                                min(
                                    MAX_ERROR_BODY_BYTES,
                                    remaining_budget_bytes - total_transferred,
                                ),
                            )
                            err_body, err_len, _ = _read_capped_error_body(
                                resp, max_bytes=err_cap
                            )
                            total_transferred += err_len
                            failed_or_retry_bytes += err_len
                            auth_status, err_cls, detail = _classify_http_auth_error(
                                status_code=resp.status_code,
                                body_bytes=err_body,
                                final_hostname=parsed.hostname,
                                redirect_hosts=tuple(redirect_hosts),
                                auth_sent_to_final=sent_auth,
                                token=token,
                            )
                            return DownloadAccountingResult(
                                status=auth_status,
                                local_path=None,
                                file_size_bytes=0,
                                total_bytes_transferred=total_transferred,
                                failed_or_retry_bytes=failed_or_retry_bytes,
                                retry_count=retry_count,
                                sha256=None,
                                elapsed_seconds=round(time.monotonic() - t0, 3),
                                error_message=redact_secrets(
                                    detail, {"EARTHDATA_TOKEN": token}
                                ),
                                http_status=resp.status_code,
                                final_hostname=parsed.hostname,
                                redirect_statuses=tuple(redirect_statuses),
                                error_class=err_cls,
                            )
                        if resp.status_code in {404, 410}:
                            err_cap = max(
                                0,
                                min(
                                    MAX_ERROR_BODY_BYTES,
                                    remaining_budget_bytes - total_transferred,
                                ),
                            )
                            _, err_len, _ = _read_capped_error_body(
                                resp, max_bytes=err_cap
                            )
                            total_transferred += err_len
                            failed_or_retry_bytes += err_len
                            return DownloadAccountingResult(
                                status="FAILED_SOURCE",
                                local_path=None,
                                file_size_bytes=0,
                                total_bytes_transferred=total_transferred,
                                failed_or_retry_bytes=failed_or_retry_bytes,
                                retry_count=retry_count,
                                sha256=None,
                                elapsed_seconds=round(time.monotonic() - t0, 3),
                                error_message=f"Earthdata source returned HTTP {resp.status_code} on {parsed.hostname}",
                                http_status=resp.status_code,
                                final_hostname=parsed.hostname,
                                redirect_statuses=tuple(redirect_statuses),
                                error_class=f"HTTP_{resp.status_code}_NOT_FOUND",
                            )
                        if resp.status_code != 200:
                            err_cap = max(
                                0,
                                min(
                                    MAX_ERROR_BODY_BYTES,
                                    remaining_budget_bytes - total_transferred,
                                ),
                            )
                            _, err_len, _ = _read_capped_error_body(
                                resp, max_bytes=err_cap
                            )
                            total_transferred += err_len
                            failed_or_retry_bytes += err_len
                            last_status_kind = "FAILED_SOURCE"
                            last_error_class = f"HTTP_{resp.status_code}_SOURCE_ERROR"
                            raise RuntimeError(
                                f"Earthdata HTTP {resp.status_code} (retryable)"
                            )

                        # Pre-check Content-Length against remaining budget before reading body
                        cl_header = resp.headers.get("content-length")
                        if cl_header is not None:
                            try:
                                cl_bytes = int(cl_header.strip())
                            except ValueError:
                                cl_bytes = -1
                            if cl_bytes > (remaining_budget_bytes - total_transferred):
                                return DownloadAccountingResult(
                                    status="BUDGET_EXCEEDED",
                                    local_path=None,
                                    file_size_bytes=0,
                                    total_bytes_transferred=total_transferred,
                                    failed_or_retry_bytes=failed_or_retry_bytes,
                                    retry_count=retry_count,
                                    sha256=None,
                                    elapsed_seconds=round(time.monotonic() - t0, 3),
                                    error_message=(
                                        f"Response Content-Length ({cl_bytes} B) exceeds remaining "
                                        f"transfer budget ({remaining_budget_bytes - total_transferred} B)"
                                    ),
                                    http_status=resp.status_code,
                                    final_hostname=parsed.hostname,
                                    redirect_statuses=tuple(redirect_statuses),
                                    error_class="CONTENT_LENGTH_EXCEEDS_BUDGET",
                                )

                        # Application-level streaming hard cap: accounted/persisted response-body
                        # bytes never exceed `remaining_budget_bytes`. (OS/TCP transport read-ahead
                        # buffers cannot be capped to the exact wire byte from user-space.)
                        hasher = sha256()
                        magic = b""
                        stream_chunk = min(
                            262_144, max(1, remaining_budget_bytes - total_transferred)
                        )
                        with tmp_path.open("wb") as fh:
                            for chunk in resp.iter_bytes(chunk_size=stream_chunk):
                                if not chunk:
                                    continue
                                allowance = remaining_budget_bytes - total_transferred
                                if allowance <= 0:
                                    raise RealPilotBudgetExceededError(
                                        f"Transfer budget cap reached ({total_transferred} == {remaining_budget_bytes} B)"
                                    )
                                if len(chunk) > allowance:
                                    attempt_bytes += allowance
                                    total_transferred += allowance
                                    raise RealPilotBudgetExceededError(
                                        f"Transfer budget cap reached during streaming ({total_transferred} == {remaining_budget_bytes} B)"
                                    )
                                attempt_bytes += len(chunk)
                                total_transferred += len(chunk)
                                if len(magic) < 8:
                                    magic += chunk[: 8 - len(magic)]
                                    if len(magic) == 8 and magic != HDF5_MAGIC:
                                        last_status_kind = "FAILED_SOURCE"
                                        last_error_class = "NON_HDF5_PAYLOAD"
                                        raise RuntimeError(
                                            f"Payload is not valid HDF5/NetCDF-4 (magic={magic!r})"
                                        )
                                hasher.update(chunk)
                                fh.write(chunk)
                        if attempt_bytes < 16 or magic != HDF5_MAGIC:
                            last_status_kind = "FAILED_SOURCE"
                            last_error_class = "TRUNCATED_HDF5_PAYLOAD"
                            raise RuntimeError(
                                "Truncated or invalid HDF5/NetCDF-4 file"
                            )
                        tmp_path.replace(dest_path)
                        return DownloadAccountingResult(
                            status="DOWNLOADED",
                            local_path=str(dest_path).replace("\\", "/"),
                            file_size_bytes=attempt_bytes,
                            total_bytes_transferred=total_transferred,
                            failed_or_retry_bytes=failed_or_retry_bytes,
                            retry_count=retry_count,
                            sha256=hasher.hexdigest(),
                            elapsed_seconds=round(time.monotonic() - t0, 3),
                            http_status=resp.status_code,
                            final_hostname=parsed.hostname,
                            redirect_statuses=tuple(redirect_statuses),
                            error_class=None,
                        )
                last_status_kind = "FAILED_SOURCE"
                last_error_class = "TOO_MANY_REDIRECTS"
                raise RuntimeError("Too many redirects during Earthdata download")
        except RealPilotBudgetExceededError as exc:
            tmp_path.unlink(missing_ok=True)
            failed_or_retry_bytes += attempt_bytes
            return DownloadAccountingResult(
                status="BUDGET_EXCEEDED",
                local_path=None,
                file_size_bytes=0,
                total_bytes_transferred=total_transferred,
                failed_or_retry_bytes=failed_or_retry_bytes,
                retry_count=retry_count,
                sha256=None,
                elapsed_seconds=round(time.monotonic() - t0, 3),
                error_message=redact_secrets(str(exc), {"EARTHDATA_TOKEN": token}),
                http_status=last_http_status,
                final_hostname=last_hostname,
                redirect_statuses=last_redirect_statuses,
                error_class="TRANSFER_BUDGET_EXHAUSTED",
            )
        except httpx.HTTPError as exc:
            tmp_path.unlink(missing_ok=True)
            failed_or_retry_bytes += attempt_bytes
            last_status_kind = "FAILED_NETWORK"
            last_error_class = type(exc).__name__
            last_error = redact_secrets(
                f"{type(exc).__name__}: {str(exc)[:180]}",
                {"EARTHDATA_TOKEN": token},
            )
            if attempt < max_retries:
                time.sleep(min(2.0, 0.25 * (attempt + 1)))
        except Exception as exc:
            tmp_path.unlink(missing_ok=True)
            failed_or_retry_bytes += attempt_bytes
            last_error = redact_secrets(
                f"{type(exc).__name__}: {str(exc)[:180]}",
                {"EARTHDATA_TOKEN": token},
            )
            if attempt < max_retries:
                time.sleep(min(2.0, 0.25 * (attempt + 1)))

    return DownloadAccountingResult(
        status=last_status_kind,
        local_path=None,
        file_size_bytes=0,
        total_bytes_transferred=total_transferred,
        failed_or_retry_bytes=failed_or_retry_bytes,
        retry_count=retry_count,
        sha256=None,
        elapsed_seconds=round(time.monotonic() - t0, 3),
        error_message=last_error,
        http_status=last_http_status,
        final_hostname=last_hostname,
        redirect_statuses=last_redirect_statuses,
        error_class=last_error_class,
    )


def process_real_viirs_pair(
    pair: RealPilotGranulePair,
    fire_path: Path,
    geo_path: Path,
    ctx: MuglaSpatialContext,
) -> dict[str, Any]:
    """Process one real VIIRS 14IMG + 03IMG HDF5/NetCDF-4 pair onto Muğla 229/813 EPSG:32635 grids."""
    with h5py.File(fire_path, "r") as ff:
        if "fire mask" in ff:
            fm = np.asarray(ff["fire mask"][:], dtype=np.uint8)
        elif "fire_mask" in ff:
            fm = np.asarray(ff["fire_mask"][:], dtype=np.uint8)
        else:
            raise ValueError(
                f"fire mask dataset missing in {fire_path.name}; keys={list(ff.keys())}"
            )
    with h5py.File(geo_path, "r") as gf:
        geo = gf["geolocation_data"] if "geolocation_data" in gf else gf
        lat_arr = np.asarray(geo["latitude"][:], dtype=np.float64)
        lon_arr = np.asarray(geo["longitude"][:], dtype=np.float64)

    if lat_arr.shape != fm.shape or lon_arr.shape != fm.shape:
        raise ValueError(
            f"Fire mask shape {fm.shape} != geolocation shape {lat_arr.shape}"
        )

    west, south, east, north = ctx.bounds_wgs84
    in_bbox = (
        (lon_arr >= west)
        & (lon_arr <= east)
        & (lat_arr >= south)
        & (lat_arr <= north)
        & np.isfinite(lon_arr)
        & np.isfinite(lat_arr)
    )
    sub_lon = lon_arr[in_bbox]
    sub_lat = lat_arr[in_bbox]
    sub_fm = fm[in_bbox]

    aoi_counts: dict[str, int] = {
        name: 0 for name in VIIRS_14IMG_FIRE_MASK_CLASSES.values()
    }
    primary_cells_counts: dict[str, dict[str, int]] = {}
    sensitivity_cells_counts: dict[str, dict[str, int]] = {}

    if sub_lon.size > 0:
        xs, ys = ctx.to_32635.transform(sub_lon, sub_lat)
        for x, y, cls_code in zip(xs, ys, sub_fm, strict=True):
            c10 = (
                math.floor(float(y) / PRIMARY_GRID_M),
                math.floor(float(x) / PRIMARY_GRID_M),
            )
            cell10 = ctx.primary_cells.get(c10)
            if cell10 is None:
                continue
            cls_name = VIIRS_14IMG_FIRE_MASK_CLASSES.get(
                int(cls_code), f"unknown_{int(cls_code)}"
            )
            aoi_counts[cls_name] = aoi_counts.get(cls_name, 0) + 1
            b10 = primary_cells_counts.setdefault(cell10.cell_key, {})
            b10[cls_name] = b10.get(cls_name, 0) + 1

            c5 = (
                math.floor(float(y) / SENSITIVITY_GRID_M),
                math.floor(float(x) / SENSITIVITY_GRID_M),
            )
            cell5 = ctx.sensitivity_cells.get(c5)
            if cell5 is not None:
                b5 = sensitivity_cells_counts.setdefault(cell5.cell_key, {})
                b5[cls_name] = b5.get(cls_name, 0) + 1

    aoi_metrics = compute_coverage_metrics(aoi_counts)
    primary_cell_records = [
        {
            "cell_key": cell_key,
            "class_counts": counts,
            "metrics": compute_coverage_metrics(counts),
        }
        for cell_key, counts in sorted(primary_cells_counts.items())
    ]
    sensitivity_cell_records = [
        {
            "cell_key": cell_key,
            "class_counts": counts,
            "metrics": compute_coverage_metrics(counts),
        }
        for cell_key, counts in sorted(sensitivity_cells_counts.items())
    ]

    fire_sha = file_sha256(fire_path)
    geo_sha = file_sha256(geo_path)
    rev_id = deterministic_revision_id(
        pair.pair_key,
        pair.fire_granule_id,
        pair.geo_granule_id,
        f"{fire_sha}:{geo_sha}",
    )
    prov_id = deterministic_provenance_id(rev_id, COVERAGE_ALGORITHM_VERSION)

    return {
        "schema_version": "afet360.wildfire.viirs_pair_coverage.v1",
        "data_origin": DataOrigin.OBSERVED.value,
        "execution_mode": ExecutionMode.APPROVED_REAL_PILOT.value,
        "pair_key": pair.pair_key,
        "provider": pair.provider,
        "platform": pair.platform,
        "fire_product": pair.fire_product,
        "geo_product": pair.geo_product,
        "fire_granule_id": pair.fire_granule_id,
        "geo_granule_id": pair.geo_granule_id,
        "fire_title": pair.fire_title,
        "geo_title": pair.geo_title,
        "fire_input_sha256": fire_sha,
        "geo_input_sha256": geo_sha,
        "acquisition_timestamp_utc": pair.acquisition_timestamp_utc,
        "day_night_flag": pair.day_night_flag,
        "source_revision": pair.source_revision,
        "revision_id": str(rev_id),
        "provenance_id": str(prov_id),
        "processing_algorithm_version": COVERAGE_ALGORITHM_VERSION,
        "aoi_reference_sha256": MUGLA_REFERENCE_SHA256,
        "grid_crs": "EPSG:32635",
        "primary_cell_count_total": len(ctx.primary_cells),
        "sensitivity_cell_count_total": len(ctx.sensitivity_cells),
        "primary_cells_observed": len(primary_cell_records),
        "sensitivity_cells_observed": len(sensitivity_cell_records),
        "aoi_class_counts": aoi_counts,
        "aoi_metrics": aoi_metrics,
        "primary_cell_records": primary_cell_records,
        "sensitivity_cell_records": sensitivity_cell_records,
        "processed_at_utc": datetime.now(UTC).isoformat(),
    }


class RealPilotCheckpointStore:
    """Atomic, contradiction-checked persistent checkpoint store for real cloud pilots."""

    def __init__(self, storage_dir: Path) -> None:
        self.storage_dir = storage_dir
        self.checkpoint_path = storage_dir / "real_pilot_checkpoint.json"
        self.outputs_dir = storage_dir / "processed"
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.outputs_dir.mkdir(parents=True, exist_ok=True)

    def load_or_init(self, plan: RealPilotPlan) -> dict[str, Any]:
        if not self.checkpoint_path.is_file():
            state: dict[str, Any] = {
                "schema_version": "afet360.wildfire.real_pilot_checkpoint.v1",
                "pilot_id": plan.pilot_id,
                "package_id": plan.package_id,
                "data_origin": DataOrigin.OBSERVED.value,
                "processing_algorithm_version": plan.processing_algorithm_version,
                "cumulative_transfer_bytes": 0,
                "diagnostic_transfer_bytes": 0,
                "failed_or_retry_transfer_bytes": 0,
                "total_retries": 0,
                "pair_records": {},
                "updated_at_utc": datetime.now(UTC).isoformat(),
            }
            self.save(state)
            return state

        try:
            raw = json.loads(self.checkpoint_path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise RealPilotCheckpointError(
                f"Corrupted real pilot checkpoint JSON: {exc}"
            ) from exc

        if not isinstance(raw, dict):
            raise RealPilotCheckpointError("Checkpoint root must be a JSON object")
        if (
            raw.get("pilot_id") != plan.pilot_id
            or raw.get("package_id") != plan.package_id
        ):
            raise RealPilotCheckpointError(
                f"Checkpoint identity mismatch: found ({raw.get('pilot_id')}, {raw.get('package_id')}) "
                f"vs plan ({plan.pilot_id}, {plan.package_id})"
            )
        cum_bytes = raw.get("cumulative_transfer_bytes")
        if not isinstance(cum_bytes, int) or cum_bytes < 0:
            raise RealPilotCheckpointError(
                "Invalid cumulative_transfer_bytes in checkpoint"
            )

        pair_records = raw.get("pair_records")
        if not isinstance(pair_records, dict):
            raise RealPilotCheckpointError("Invalid pair_records in checkpoint")

        recorded_sum = 0
        for pkey, rec in pair_records.items():
            if not isinstance(rec, dict):
                raise RealPilotCheckpointError(f"Invalid pair record for {pkey}")
            tb = rec.get("transfer_bytes", 0)
            if not isinstance(tb, int) or tb < 0:
                raise RealPilotCheckpointError(f"Invalid transfer_bytes for {pkey}")
            recorded_sum += tb
            if rec.get("status") == "COMPLETED":
                rel = rec.get("output_relative_path")
                expected_sha = rec.get("output_sha256")
                if not rel or not expected_sha:
                    raise RealPilotCheckpointError(
                        f"COMPLETED pair {pkey} missing output_relative_path or output_sha256"
                    )
                out_file = self.storage_dir / str(rel)
                if not out_file.is_file():
                    raise RealPilotCheckpointError(
                        f"COMPLETED pair {pkey} output file missing: {rel}"
                    )
                if file_sha256(out_file) != expected_sha:
                    raise RealPilotCheckpointError(
                        f"COMPLETED pair {pkey} output SHA-256 mismatch (corrupted output)"
                    )

        if cum_bytes < recorded_sum:
            raise RealPilotCheckpointError(
                f"Contradictory checkpoint transfer accounting: cumulative={cum_bytes} < pair_sum={recorded_sum}"
            )
        result: dict[str, Any] = dict(raw)
        result.setdefault("diagnostic_transfer_bytes", 0)
        return result

    def save(self, state: dict[str, Any]) -> None:
        state["updated_at_utc"] = datetime.now(UTC).isoformat()
        write_atomic_json(self.checkpoint_path, state)


def _dir_size_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())


def _classify_pilot_run_status(
    *,
    completed_total: int,
    target_pairs: int,
    stop_reason: str | None,
    pair_records: dict[str, Any],
) -> str:
    """Map real pilot outcome to an honest, unambiguous top-level status."""
    if completed_total == target_pairs and stop_reason is None:
        return "COMPLETED"
    if stop_reason in {
        "FAILED_AUTH",
        "FAILED_FORBIDDEN",
        "FAILED_NETWORK",
        "FAILED_SOURCE",
    }:
        return stop_reason
    if stop_reason == "WALL_CLOCK_BUDGET_REACHED":
        return "STOPPED_TIME_LIMIT"
    if stop_reason in {
        "BUDGET_EXCEEDED",
        "TRANSFER_BUDGET_EXHAUSTED",
        "RAM_BUDGET_EXCEEDED",
        "TEMP_DISK_BUDGET_EXCEEDED",
    }:
        return "STOPPED_BUDGET"
    if completed_total == 0 and pair_records:
        statuses = {str(rec.get("status", "")) for rec in pair_records.values()}
        for failure_status in (
            "FAILED_AUTH",
            "FAILED_FORBIDDEN",
            "FAILED_NETWORK",
            "FAILED_SOURCE",
        ):
            if failure_status in statuses:
                return failure_status
    return "PARTIAL"


def run_real_cloud_pilot(
    *,
    plan: RealPilotPlan,
    mode: ExecutionMode,
    user_approved: bool,
    storage_dir: Path,
    temp_dir: Path,
    aoi_path: Path,
    bearer_token: str | None = None,
    secret_file: Path | None = None,
    active_assignments: list[dict[str, Any]] | None = None,
    downloader: DownloaderFn | None = None,
    processor: ProcessorFn | None = None,
    progress_callback: ProgressCallback | None = None,
    platform_runtime: CloudPlatform = CloudPlatform.COLAB_FREE,
    auth_preflight: EarthdataAuthPreflightResult | None = None,
    run_live_auth_preflight: bool = True,
) -> dict[str, Any]:
    """Execute or resume a strictly guarded real NASA VIIRS cloud pilot."""
    readiness = validate_real_pilot_readiness(
        plan=plan,
        mode=mode,
        user_approved=user_approved,
        storage_dir=storage_dir,
        aoi_path=aoi_path,
        bearer_token=bearer_token,
        secret_file=secret_file,
        active_assignments=active_assignments,
    )
    if not readiness.ready:
        raise RealPilotBlockedError(
            "Controlled real pilot blocked: " + "; ".join(readiness.blocking_reasons)
        )

    token = normalize_earthdata_token(bearer_token)
    if not token:
        resolved, _ = resolve_cloud_secrets(
            ("EARTHDATA_TOKEN",), secret_file=secret_file
        )
        token = normalize_earthdata_token(resolved.get("EARTHDATA_TOKEN"))

    # Enforce single-worker / bounded thread env limits
    thread_str = str(plan.budget.max_cpu_threads)
    for env_key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[env_key] = thread_str

    ctx = load_mugla_context(aoi_path=aoi_path, verify_hash=True)
    store = RealPilotCheckpointStore(storage_dir)
    state = store.load_or_init(plan)
    state.setdefault("diagnostic_transfer_bytes", 0)

    temp_dir.mkdir(parents=True, exist_ok=True)
    run_t0 = time.monotonic()
    peak_ram_mib = round(get_process_rss_bytes() / (1024.0 * 1024.0), 2)
    peak_temp_disk_bytes = _dir_size_bytes(temp_dir)
    progress_events: list[dict[str, Any]] = []
    stop_reason: str | None = None

    completed_before = sum(
        1 for rec in state["pair_records"].values() if rec.get("status") == "COMPLETED"
    )
    processed_this_run = 0
    skipped_resumed = 0

    # Live NASA Earthdata auth preflight BEFORE starting real network downloads.
    # Skipped only when an offline mock downloader is injected and no auth_preflight is passed.
    effective_preflight = auth_preflight
    if effective_preflight is None and downloader is None and run_live_auth_preflight:
        remaining_for_probe = max(
            0, plan.budget.max_transfer_bytes - int(state["cumulative_transfer_bytes"])
        )
        effective_preflight = verify_earthdata_authentication(
            plan=plan,
            bearer_token=token,
            max_probe_bytes=min(MAX_PREFLIGHT_PROBE_BYTES, remaining_for_probe),
        )

    preflight_bytes = 0
    if effective_preflight is not None:
        preflight_bytes = int(effective_preflight.diagnostic_transfer_bytes)
        if preflight_bytes > 0:
            state["diagnostic_transfer_bytes"] = (
                int(state.get("diagnostic_transfer_bytes", 0)) + preflight_bytes
            )
            state["cumulative_transfer_bytes"] = (
                int(state["cumulative_transfer_bytes"]) + preflight_bytes
            )
            if not effective_preflight.verified:
                state["failed_or_retry_transfer_bytes"] = (
                    int(state["failed_or_retry_transfer_bytes"]) + preflight_bytes
                )
            store.save(state)

        if not effective_preflight.verified:
            wall_total = round(time.monotonic() - run_t0, 3)
            cum_final = int(state["cumulative_transfer_bytes"])
            summary: dict[str, Any] = {
                "status": effective_preflight.status,
                "stop_reason": effective_preflight.error_class
                or effective_preflight.status,
                "pilot_id": plan.pilot_id,
                "package_id": plan.package_id,
                "data_origin": DataOrigin.OBSERVED.value,
                "execution_mode": ExecutionMode.APPROVED_REAL_PILOT.value,
                "platform_runtime": platform_runtime.value,
                "target_pairs": len(plan.pairs),
                "completed_before_run": completed_before,
                "skipped_resumed": 0,
                "processed_this_run": 0,
                "completed_total": completed_before,
                "cumulative_transfer_bytes": cum_final,
                "cumulative_transfer_mib": round(cum_final / (1024.0 * 1024.0), 3),
                "diagnostic_transfer_bytes": int(
                    state.get("diagnostic_transfer_bytes", 0)
                ),
                "failed_or_retry_transfer_bytes": int(
                    state["failed_or_retry_transfer_bytes"]
                ),
                "total_retries": int(state["total_retries"]),
                "remaining_budget_bytes": max(
                    0, plan.budget.max_transfer_bytes - cum_final
                ),
                "wall_seconds": wall_total,
                "peak_ram_mib": peak_ram_mib,
                "peak_temp_disk_mib": round(
                    peak_temp_disk_bytes / (1024.0 * 1024.0), 3
                ),
                "temp_raw_files_remaining": sum(
                    1 for p in temp_dir.rglob("*") if p.is_file()
                ),
                "checkpoint_path": str(store.checkpoint_path).replace("\\", "/"),
                "auth_preflight": effective_preflight.to_dict(),
                "progress_events": [],
                "full_archive_eta_claimed": False,
                "auto_started_next_shard": False,
            }
            write_atomic_json(storage_dir / "real_pilot_benchmark_report.json", summary)
            return summary

    dl_fn: DownloaderFn = downloader or download_granule_with_accounting
    proc_fn: ProcessorFn = processor or process_real_viirs_pair

    for idx, pair in enumerate(plan.pairs, start=1):
        existing = state["pair_records"].get(pair.pair_key)
        if existing and existing.get("status") == "COMPLETED":
            skipped_resumed += 1
            continue

        elapsed_wall = time.monotonic() - run_t0
        if elapsed_wall >= plan.budget.max_wall_seconds:
            stop_reason = "WALL_CLOCK_BUDGET_REACHED"
            break

        cum_bytes = int(state["cumulative_transfer_bytes"])
        remaining_bytes = plan.budget.max_transfer_bytes - cum_bytes
        if remaining_bytes <= 0:
            stop_reason = "TRANSFER_BUDGET_EXHAUSTED"
            break

        rss_mib = round(get_process_rss_bytes() / (1024.0 * 1024.0), 2)
        peak_ram_mib = max(peak_ram_mib, rss_mib)
        if rss_mib > plan.budget.max_ram_mib:
            stop_reason = "RAM_BUDGET_EXCEEDED"
            break

        temp_used = _dir_size_bytes(temp_dir)
        peak_temp_disk_bytes = max(peak_temp_disk_bytes, temp_used)
        if temp_used > plan.budget.max_temp_disk_bytes:
            stop_reason = "TEMP_DISK_BUDGET_EXCEEDED"
            break

        pair_tmp_dir = temp_dir / pair.pair_key
        pair_tmp_dir.mkdir(parents=True, exist_ok=True)
        fire_tmp = pair_tmp_dir / f"{pair.fire_granule_id}.nc"
        geo_tmp = pair_tmp_dir / f"{pair.geo_granule_id}.nc"

        dl_t0 = time.monotonic()
        fire_res = dl_fn(
            pair.fire_url,
            fire_tmp,
            token,
            remaining_bytes,
            plan.budget.max_retries_per_granule,
        )
        state["cumulative_transfer_bytes"] = (
            int(state["cumulative_transfer_bytes"]) + fire_res.total_bytes_transferred
        )
        state["failed_or_retry_transfer_bytes"] = (
            int(state["failed_or_retry_transfer_bytes"])
            + fire_res.failed_or_retry_bytes
        )
        state["total_retries"] = int(state["total_retries"]) + fire_res.retry_count

        if fire_res.status != "DOWNLOADED":
            state["pair_records"][pair.pair_key] = {
                "pair_key": pair.pair_key,
                "status": fire_res.status,
                "transfer_bytes": fire_res.total_bytes_transferred,
                "failed_or_retry_bytes": fire_res.failed_or_retry_bytes,
                "retry_count": fire_res.retry_count,
                "error_status": redact_secrets(
                    fire_res.error_message or fire_res.status
                ),
                "recorded_at_utc": datetime.now(UTC).isoformat(),
            }
            store.save(state)
            fire_tmp.unlink(missing_ok=True)
            if fire_res.status in {
                "BUDGET_EXCEEDED",
                "FAILED_AUTH",
                "FAILED_FORBIDDEN",
            }:
                stop_reason = fire_res.status
                break
            continue

        remaining_after_fire = plan.budget.max_transfer_bytes - int(
            state["cumulative_transfer_bytes"]
        )
        geo_res = dl_fn(
            pair.geo_url,
            geo_tmp,
            token,
            remaining_after_fire,
            plan.budget.max_retries_per_granule,
        )
        state["cumulative_transfer_bytes"] = (
            int(state["cumulative_transfer_bytes"]) + geo_res.total_bytes_transferred
        )
        state["failed_or_retry_transfer_bytes"] = (
            int(state["failed_or_retry_transfer_bytes"]) + geo_res.failed_or_retry_bytes
        )
        state["total_retries"] = int(state["total_retries"]) + geo_res.retry_count

        pair_transfer_bytes = (
            fire_res.total_bytes_transferred + geo_res.total_bytes_transferred
        )
        pair_failed_bytes = (
            fire_res.failed_or_retry_bytes + geo_res.failed_or_retry_bytes
        )
        pair_retries = fire_res.retry_count + geo_res.retry_count

        if geo_res.status != "DOWNLOADED":
            state["pair_records"][pair.pair_key] = {
                "pair_key": pair.pair_key,
                "status": geo_res.status,
                "transfer_bytes": pair_transfer_bytes,
                "failed_or_retry_bytes": pair_failed_bytes,
                "retry_count": pair_retries,
                "error_status": redact_secrets(geo_res.error_message or geo_res.status),
                "recorded_at_utc": datetime.now(UTC).isoformat(),
            }
            store.save(state)
            fire_tmp.unlink(missing_ok=True)
            geo_tmp.unlink(missing_ok=True)
            if geo_res.status in {"BUDGET_EXCEEDED", "FAILED_AUTH", "FAILED_FORBIDDEN"}:
                stop_reason = geo_res.status
                break
            continue

        dl_elapsed = round(time.monotonic() - dl_t0, 3)
        peak_temp_disk_bytes = max(peak_temp_disk_bytes, _dir_size_bytes(temp_dir))

        # Scientific processing -> atomic output -> verified checkpoint -> ONLY THEN temp cleanup
        proc_t0 = time.monotonic()
        try:
            sci_output = proc_fn(pair, fire_tmp, geo_tmp, ctx)
            out_rel = f"processed/{pair.pair_key}.coverage.json"
            out_path = storage_dir / out_rel
            write_atomic_json(out_path, sci_output)
            out_sha = file_sha256(out_path)
            proc_elapsed = round(time.monotonic() - proc_t0, 3)

            state["pair_records"][pair.pair_key] = {
                "pair_key": pair.pair_key,
                "status": "COMPLETED",
                "platform": pair.platform,
                "fire_granule_id": pair.fire_granule_id,
                "geo_granule_id": pair.geo_granule_id,
                "fire_sha256": fire_res.sha256,
                "geo_sha256": geo_res.sha256,
                "source_revision": pair.source_revision,
                "output_relative_path": out_rel,
                "output_sha256": out_sha,
                "transfer_bytes": pair_transfer_bytes,
                "failed_or_retry_bytes": pair_failed_bytes,
                "retry_count": pair_retries,
                "download_seconds": dl_elapsed,
                "processing_seconds": proc_elapsed,
                "recorded_at_utc": datetime.now(UTC).isoformat(),
            }
            store.save(state)
            processed_this_run += 1

            # Delete raw temporary files ONLY AFTER verified output & checkpoint commit
            fire_tmp.unlink(missing_ok=True)
            geo_tmp.unlink(missing_ok=True)
            try:
                pair_tmp_dir.rmdir()
            except OSError:
                pass
        except Exception as exc:
            proc_elapsed = round(time.monotonic() - proc_t0, 3)
            state["pair_records"][pair.pair_key] = {
                "pair_key": pair.pair_key,
                "status": "FAILED_PROCESSING",
                "transfer_bytes": pair_transfer_bytes,
                "failed_or_retry_bytes": pair_failed_bytes,
                "retry_count": pair_retries,
                "download_seconds": dl_elapsed,
                "processing_seconds": proc_elapsed,
                "error_status": redact_secrets(
                    f"{type(exc).__name__}: {str(exc)[:180]}"
                ),
                "recorded_at_utc": datetime.now(UTC).isoformat(),
            }
            store.save(state)
            fire_tmp.unlink(missing_ok=True)
            geo_tmp.unlink(missing_ok=True)
            continue

        rss_now = round(get_process_rss_bytes() / (1024.0 * 1024.0), 2)
        peak_ram_mib = max(peak_ram_mib, rss_now)
        cum_now = int(state["cumulative_transfer_bytes"])
        rem_now = max(0, plan.budget.max_transfer_bytes - cum_now)
        throughput_mib_s = round(
            (pair_transfer_bytes / (1024.0 * 1024.0)) / max(0.001, dl_elapsed), 3
        )
        completed_now = sum(
            1
            for rec in state["pair_records"].values()
            if rec.get("status") == "COMPLETED"
        )
        event = {
            "pair_index": idx,
            "pair_key": pair.pair_key,
            "completed_pairs": completed_now,
            "target_pairs": len(plan.pairs),
            "downloaded_mib_total": round(cum_now / (1024.0 * 1024.0), 3),
            "remaining_budget_mib": round(rem_now / (1024.0 * 1024.0), 3),
            "throughput_mib_s": throughput_mib_s,
            "download_seconds": dl_elapsed,
            "processing_seconds": proc_elapsed,
            "peak_ram_mib": peak_ram_mib,
            "temp_disk_mib": round(_dir_size_bytes(temp_dir) / (1024.0 * 1024.0), 3),
            "checkpoint_status": "COMMITTED",
        }
        progress_events.append(event)
        if progress_callback is not None:
            progress_callback(event)

    completed_total = sum(
        1 for rec in state["pair_records"].values() if rec.get("status") == "COMPLETED"
    )
    wall_total = round(time.monotonic() - run_t0, 3)
    cum_final = int(state["cumulative_transfer_bytes"])
    status_str = _classify_pilot_run_status(
        completed_total=completed_total,
        target_pairs=len(plan.pairs),
        stop_reason=stop_reason,
        pair_records=state["pair_records"],
    )
    summary = {
        "status": status_str,
        "stop_reason": stop_reason,
        "pilot_id": plan.pilot_id,
        "package_id": plan.package_id,
        "data_origin": DataOrigin.OBSERVED.value,
        "execution_mode": ExecutionMode.APPROVED_REAL_PILOT.value,
        "platform_runtime": platform_runtime.value,
        "target_pairs": len(plan.pairs),
        "completed_before_run": completed_before,
        "skipped_resumed": skipped_resumed,
        "processed_this_run": processed_this_run,
        "completed_total": completed_total,
        "cumulative_transfer_bytes": cum_final,
        "cumulative_transfer_mib": round(cum_final / (1024.0 * 1024.0), 3),
        "diagnostic_transfer_bytes": int(state.get("diagnostic_transfer_bytes", 0)),
        "failed_or_retry_transfer_bytes": int(state["failed_or_retry_transfer_bytes"]),
        "total_retries": int(state["total_retries"]),
        "remaining_budget_bytes": max(0, plan.budget.max_transfer_bytes - cum_final),
        "wall_seconds": wall_total,
        "peak_ram_mib": peak_ram_mib,
        "peak_temp_disk_mib": round(peak_temp_disk_bytes / (1024.0 * 1024.0), 3),
        "temp_raw_files_remaining": sum(1 for p in temp_dir.rglob("*") if p.is_file()),
        "checkpoint_path": str(store.checkpoint_path).replace("\\", "/"),
        "auth_preflight": effective_preflight.to_dict()
        if effective_preflight is not None
        else None,
        "progress_events": progress_events,
        "full_archive_eta_claimed": False,
        "auto_started_next_shard": False,
    }
    write_atomic_json(storage_dir / "real_pilot_benchmark_report.json", summary)
    return summary


def export_real_pilot_bundle(
    *,
    plan: RealPilotPlan,
    storage_dir: Path,
    output_zip: Path,
    platform_runtime: CloudPlatform = CloudPlatform.COLAB_FREE,
) -> tuple[Path, CloudBundleManifest]:
    """Export completed real pilot processed scientific outputs into a verified ZIP bundle."""
    store = RealPilotCheckpointStore(storage_dir)
    state = store.load_or_init(plan)
    completed = [
        rec
        for rec in state["pair_records"].values()
        if rec.get("status") == "COMPLETED"
    ]
    if not completed:
        raise ValueError("No COMPLETED real pilot pairs available to export")

    output_zip.parent.mkdir(parents=True, exist_ok=True)
    bundle_id = (
        f"real-pilot-{plan.pilot_id}-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}"
    )

    file_entries: dict[str, bytes] = {}
    granule_manifest_items: list[dict[str, Any]] = []
    provenance_items: list[dict[str, Any]] = []

    for rec in sorted(completed, key=lambda r: str(r["pair_key"])):
        rel = str(rec["output_relative_path"])
        fpath = storage_dir / rel
        if not fpath.is_file():
            raise FileNotFoundError(f"Missing processed output file: {rel}")
        raw_bytes = fpath.read_bytes()
        parsed = json.loads(raw_bytes.decode("utf-8"))
        file_entries[rel] = raw_bytes
        granule_manifest_items.append(
            {
                "pair_key": rec["pair_key"],
                "platform": rec["platform"],
                "fire_granule_id": rec["fire_granule_id"],
                "geo_granule_id": rec["geo_granule_id"],
                "fire_sha256": rec["fire_sha256"],
                "geo_sha256": rec["geo_sha256"],
                "source_revision": rec["source_revision"],
                "output_relative_path": rel,
                "output_sha256": rec["output_sha256"],
            }
        )
        provenance_items.append(
            {
                "pair_key": rec["pair_key"],
                "revision_id": parsed.get("revision_id"),
                "provenance_id": parsed.get("provenance_id"),
                "processing_algorithm_version": parsed.get(
                    "processing_algorithm_version"
                ),
                "aoi_reference_sha256": parsed.get("aoi_reference_sha256"),
                "grid_crs": parsed.get("grid_crs"),
            }
        )

    transfer_accounting = {
        "pilot_id": plan.pilot_id,
        "package_id": plan.package_id,
        "cumulative_transfer_bytes": int(state["cumulative_transfer_bytes"]),
        "diagnostic_transfer_bytes": int(state.get("diagnostic_transfer_bytes", 0)),
        "failed_or_retry_transfer_bytes": int(state["failed_or_retry_transfer_bytes"]),
        "total_retries": int(state["total_retries"]),
        "budget_max_transfer_bytes": plan.budget.max_transfer_bytes,
        "within_budget": int(state["cumulative_transfer_bytes"])
        <= plan.budget.max_transfer_bytes,
    }
    benchmark_path = storage_dir / "real_pilot_benchmark_report.json"
    benchmark_data = (
        json.loads(benchmark_path.read_text(encoding="utf-8"))
        if benchmark_path.is_file()
        else {"pilot_id": plan.pilot_id, "completed_total": len(completed)}
    )
    # Redact any accidental paths/strings in benchmark report
    benchmark_clean = json.loads(
        redact_secrets(json.dumps(benchmark_data, ensure_ascii=False))
    )

    file_entries["granule_manifest.json"] = (
        json.dumps(granule_manifest_items, indent=2, ensure_ascii=False) + "\n"
    ).encode("utf-8")
    file_entries["provenance.json"] = (
        json.dumps(provenance_items, indent=2, ensure_ascii=False) + "\n"
    ).encode("utf-8")
    file_entries["transfer_accounting.json"] = (
        json.dumps(transfer_accounting, indent=2, ensure_ascii=False) + "\n"
    ).encode("utf-8")
    file_entries["checkpoint_delta.json"] = (
        json.dumps(state, indent=2, ensure_ascii=False) + "\n"
    ).encode("utf-8")
    file_entries["benchmark_report.json"] = (
        json.dumps(benchmark_clean, indent=2, ensure_ascii=False) + "\n"
    ).encode("utf-8")

    file_checksums = {
        rel: sha256(data).hexdigest() for rel, data in sorted(file_entries.items())
    }
    checksums_txt = (
        "\n".join(f"{digest}  {rel}" for rel, digest in sorted(file_checksums.items()))
        + "\n"
    )
    file_entries["checksums.sha256"] = checksums_txt.encode("utf-8")
    file_checksums["checksums.sha256"] = sha256(
        file_entries["checksums.sha256"]
    ).hexdigest()

    manifest = CloudBundleManifest(
        bundle_id=bundle_id,
        bundle_version=CLOUD_BUNDLE_SCHEMA_VERSION,
        package_id=plan.package_id,
        shard_id=plan.pilot_id,
        domain="viirs_coverage",
        data_origin=DataOrigin.OBSERVED,
        source_commit=f"cloud-real-pilot-{platform_runtime.value.lower()}",
        processing_version=plan.processing_algorithm_version,
        created_at_utc=datetime.now(UTC),
        item_count=len(completed),
        total_uncompressed_bytes=sum(len(b) for b in file_entries.values()),
        source_revisions=tuple(sorted({str(r["source_revision"]) for r in completed})),
        files=file_checksums,
    )

    tmp_zip = output_zip.with_suffix(output_zip.suffix + ".tmp")
    with zipfile.ZipFile(tmp_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "bundle_manifest.json",
            json.dumps(manifest.model_dump(mode="json"), indent=2) + "\n",
        )
        for rel, data in sorted(file_entries.items()):
            zf.writestr(rel, data)
    tmp_zip.replace(output_zip)

    # Self-verify exported bundle with hardened security checks
    validate_and_inspect_bundle_zip(output_zip)
    return output_zip, manifest


def import_real_pilot_to_quarantine(
    *,
    bundle_zip: Path,
    quarantine_dir: Path,
    commit: bool = False,
) -> dict[str, Any]:
    """Validate and optionally import a real pilot ZIP bundle into an isolated quarantine directory.

    NEVER writes into `.local/research/wildfire`. Enforces all 9 scientific, provenance,
    grid, duplicate, and budget checks.
    """
    if _is_inside_real_local_archive(quarantine_dir):
        raise RealPilotBlockedError(
            "Direct import into real local archive (.local/research/wildfire) is BLOCKED. Use a quarantine directory."
        )

    manifest, members_bytes = validate_and_inspect_bundle_zip(bundle_zip)
    if manifest.data_origin != DataOrigin.OBSERVED:
        raise BundleSecurityError(
            f"Real pilot quarantine import requires OBSERVED bundle; got {manifest.data_origin.value}"
        )

    validation_checks: dict[str, bool] = {
        "manifest_verified": True,
        "sha256_verified": True,
        "granule_identity_verified": False,
        "scientific_schema_verified": False,
        "processing_version_verified": manifest.processing_version
        == COVERAGE_ALGORITHM_VERSION,
        "source_revision_verified": bool(manifest.source_revisions),
        "grid_identity_verified": (
            "EPSG:32635" in manifest.grid_scope_note
            and "229" in manifest.grid_scope_note
            and "813" in manifest.grid_scope_note
        ),
        "transfer_budget_verified": False,
    }

    if (
        "granule_manifest.json" not in members_bytes
        or "transfer_accounting.json" not in members_bytes
    ):
        raise BundleSecurityError(
            "Real pilot bundle missing granule_manifest.json or transfer_accounting.json"
        )

    granule_manifest = json.loads(
        members_bytes["granule_manifest.json"].decode("utf-8")
    )
    transfer_acc = json.loads(members_bytes["transfer_accounting.json"].decode("utf-8"))

    # Check transfer budget compliance
    cum_tb = int(transfer_acc.get("cumulative_transfer_bytes", -1))
    validation_checks["transfer_budget_verified"] = (
        0 <= cum_tb <= REAL_PILOT_HARD_MAX_TRANSFER_BYTES
        and bool(transfer_acc.get("within_budget", False))
    )

    # Check granule identity and scientific schema for every processed pair output
    identities_ok = isinstance(granule_manifest, list) and len(granule_manifest) > 0
    schema_ok = identities_ok
    required_output_keys = {
        "pair_key",
        "fire_granule_id",
        "geo_granule_id",
        "source_revision",
        "provenance_id",
        "processing_algorithm_version",
        "aoi_reference_sha256",
        "grid_crs",
        "aoi_metrics",
        "primary_cell_records",
        "sensitivity_cell_records",
    }
    required_metric_keys = {
        "land_sky_denominator",
        "land_observation_opportunity",
        "cloud_obscured_fraction_of_land_sky",
        "bow_tie_deleted_fraction_of_total",
    }

    included_pair_keys: list[str] = []
    if identities_ok:
        for item in granule_manifest:
            pkey = str(item.get("pair_key", ""))
            fid = str(item.get("fire_granule_id", ""))
            gid = str(item.get("geo_granule_id", ""))
            included_pair_keys.append(pkey)
            if any(
                tok in f"{pkey} {fid} {gid}".lower()
                for tok in _FORBIDDEN_SYNTHETIC_TOKENS
            ):
                identities_ok = False
            rel = str(item.get("output_relative_path", ""))
            if rel not in members_bytes:
                schema_ok = False
                continue
            payload = json.loads(members_bytes[rel].decode("utf-8"))
            if not required_output_keys.issubset(payload.keys()):
                schema_ok = False
            if payload.get("aoi_reference_sha256") != MUGLA_REFERENCE_SHA256:
                validation_checks["grid_identity_verified"] = False
            if payload.get("grid_crs") != "EPSG:32635":
                validation_checks["grid_identity_verified"] = False
            if (
                payload.get("processing_algorithm_version")
                != COVERAGE_ALGORITHM_VERSION
            ):
                validation_checks["processing_version_verified"] = False
            metrics = payload.get("aoi_metrics", {})
            if not isinstance(metrics, dict) or not required_metric_keys.issubset(
                metrics.keys()
            ):
                schema_ok = False

    validation_checks["granule_identity_verified"] = identities_ok
    validation_checks["scientific_schema_verified"] = schema_ok

    if not all(validation_checks.values()):
        failed = [k for k, v in validation_checks.items() if not v]
        raise BundleSecurityError(
            f"Real pilot bundle failed quarantine validation checks: {', '.join(failed)}"
        )

    # Duplicate check against quarantine ledger
    ledger_path = quarantine_dir / "quarantine_import_ledger.json"
    existing_ledger: dict[str, Any] = (
        json.loads(ledger_path.read_text(encoding="utf-8"))
        if ledger_path.is_file()
        else {"imported_bundles": {}, "imported_granules": {}}
    )
    imported_granules: dict[str, Any] = existing_ledger.setdefault(
        "imported_granules", {}
    )
    new_items: list[str] = []
    duplicate_items: list[str] = []
    for g_id in sorted(included_pair_keys):
        if g_id in imported_granules:
            duplicate_items.append(g_id)
        else:
            new_items.append(g_id)

    committed = False
    if commit:
        quarantine_dir.mkdir(parents=True, exist_ok=True)
        bundle_dest = quarantine_dir / manifest.bundle_id
        bundle_dest.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(bundle_zip, "r") as zf:
            for member in zf.namelist():
                out_file = bundle_dest / member
                out_file.parent.mkdir(parents=True, exist_ok=True)
                out_file.write_bytes(zf.read(member))
        for g_id in new_items:
            imported_granules[g_id] = {
                "bundle_id": manifest.bundle_id,
                "package_id": manifest.package_id,
                "imported_at_utc": datetime.now(UTC).isoformat(),
            }
        existing_ledger.setdefault("imported_bundles", {})[manifest.bundle_id] = {
            "package_id": manifest.package_id,
            "shard_id": manifest.shard_id,
            "data_origin": manifest.data_origin.value,
            "new_items": len(new_items),
            "duplicate_items": len(duplicate_items),
            "imported_at_utc": datetime.now(UTC).isoformat(),
        }
        write_atomic_json(ledger_path, existing_ledger)
        committed = True

    return {
        "status": "IMPORTED_TO_QUARANTINE" if committed else "QUARANTINE_DRY_RUN_VALID",
        "committed": committed,
        "bundle_id": manifest.bundle_id,
        "package_id": manifest.package_id,
        "shard_id": manifest.shard_id,
        "data_origin": manifest.data_origin.value,
        "quarantine_dir": str(quarantine_dir).replace("\\", "/"),
        "real_archive_modified": False,
        "validation_checks": validation_checks,
        "new_items": new_items,
        "duplicate_items": duplicate_items,
        "cumulative_transfer_bytes": cum_tb,
    }


def verify_and_extract_source_bundle_zip(
    *,
    zip_path: Path,
    sha256_path: Path,
    dest_dir: Path,
    max_archive_bytes: int = 25 * 1024 * 1024,
    max_uncompressed_bytes: int = 100 * 1024 * 1024,
    max_members: int = 200,
    max_compression_ratio: float = 100.0,
) -> dict[str, Any]:
    """Verify mandatory SHA-256 and safely extract the Cloud Pilot Source Bundle ZIP.

    Fail-closed on: missing or mismatched `.sha256` file, oversized archive or
    uncompressed payload, excessive compression ratio, duplicate entries, symlinks,
    or path traversal / zip-slip attempts.
    """
    if not zip_path.is_file():
        raise BundleSecurityError(f"Source bundle ZIP not found: {zip_path}")
    if not sha256_path.is_file():
        raise BundleSecurityError(
            f"Mandatory source bundle SHA-256 file missing: {sha256_path}"
        )

    archive_size = zip_path.stat().st_size
    if archive_size <= 0 or archive_size > max_archive_bytes:
        raise BundleSecurityError(
            f"Source bundle ZIP size {archive_size} B outside allowed limit (1..{max_archive_bytes} B)"
        )

    sha_tokens = sha256_path.read_text(encoding="utf-8").strip().split()
    if not sha_tokens or len(sha_tokens[0]) != 64:
        raise BundleSecurityError("Malformed source bundle .sha256 file")
    expected_sha = sha_tokens[0].lower()
    actual_sha = sha256(zip_path.read_bytes()).hexdigest()
    if actual_sha != expected_sha:
        raise BundleSecurityError(
            f"Source bundle SHA-256 mismatch: expected {expected_sha}, got {actual_sha}"
        )

    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_root = dest_dir.resolve()
    seen_entries: set[str] = set()
    extracted_files = 0
    total_uncompressed = 0

    with zipfile.ZipFile(zip_path, "r") as zf:
        infos = zf.infolist()
        if len(infos) == 0 or len(infos) > max_members:
            raise BundleSecurityError(
                f"Source bundle member count {len(infos)} outside allowed limit (1..{max_members})"
            )

        # Pre-validate EVERY member before writing anything to disk
        validated: list[tuple[zipfile.ZipInfo, Path]] = []
        for info in infos:
            raw_name = info.filename
            if "\\" in raw_name or raw_name.startswith("/"):
                raise BundleSecurityError(f"Unsafe ZIP path rejected: {raw_name}")
            posix_path = PurePosixPath(raw_name)
            if (
                posix_path.is_absolute()
                or ".." in posix_path.parts
                or any(":" in part for part in posix_path.parts)
            ):
                raise BundleSecurityError(f"Path traversal entry rejected: {raw_name}")

            norm_key = posix_path.as_posix().rstrip("/")
            if norm_key in seen_entries:
                raise BundleSecurityError(f"Duplicate ZIP entry rejected: {raw_name}")
            seen_entries.add(norm_key)

            unix_mode = info.external_attr >> 16
            if stat.S_ISLNK(unix_mode):
                raise BundleSecurityError(f"Symlink ZIP entry rejected: {raw_name}")

            target = (dest_root / Path(*posix_path.parts)).resolve()
            if not target.is_relative_to(dest_root):
                raise BundleSecurityError(
                    f"Zip-slip outside destination rejected: {raw_name}"
                )

            if info.file_size < 0:
                raise BundleSecurityError(f"Negative ZIP file_size: {raw_name}")
            if (
                info.compress_size > 0
                and (info.file_size / info.compress_size) > max_compression_ratio
            ):
                raise BundleSecurityError(
                    f"Excessive ZIP compression ratio rejected: {raw_name}"
                )
            total_uncompressed += info.file_size
            if total_uncompressed > max_uncompressed_bytes:
                raise BundleSecurityError(
                    f"Total uncompressed size {total_uncompressed} B exceeds limit {max_uncompressed_bytes} B"
                )
            validated.append((info, target))

        actual_written_bytes = 0
        for info, target in validated:
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                data = zf.read(info)
                actual_written_bytes += len(data)
                if actual_written_bytes > max_uncompressed_bytes:
                    raise BundleSecurityError(
                        "Actual extracted bytes exceeded max_uncompressed_bytes"
                    )
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                extracted_files += 1

    return {
        "verified": True,
        "sha256": actual_sha,
        "archive_bytes": archive_size,
        "extracted_files": extracted_files,
        "total_uncompressed_bytes": actual_written_bytes,
        "dest_dir": str(dest_root).replace("\\", "/"),
    }


def discover_source_bundle_pair(
    search_dirs: tuple[Path, ...],
    *,
    bundle_zip_name: str = "AFET360_Cloud_Pilot_Source_Bundle.zip",
    bundle_sha_name: str = "AFET360_Cloud_Pilot_Source_Bundle.zip.sha256",
) -> tuple[Path, Path] | None:
    """Locate a verified (ZIP, .sha256) pair across Drive/local search directories without blocking UI uploads.

    Returns the first directory containing BOTH the ZIP and its matching `.sha256` file,
    or None if missing (caller remains fail-closed).
    """
    for directory in search_dirs:
        if not directory.is_dir():
            continue
        exact_zip = directory / bundle_zip_name
        exact_sha = directory / bundle_sha_name
        if exact_zip.is_file() and exact_sha.is_file():
            return exact_zip, exact_sha
    return None
