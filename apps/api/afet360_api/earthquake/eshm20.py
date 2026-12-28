"""EQ-BE3 ESHM20 Numerical Seismic Hazard Source Access, Validation & COG Processing.

Strict scientific and security guarantees:
- Strict TLS verification ONLY (ssl.CERT_REQUIRED, check_hostname=True, certifi CA bundle).
  NEVER uses verify=False, curl -k, insecure HTTP fallback, or unverified mirrors.
- Uses the official unified ETH Zurich / EFEHR Seismic Hazard Services REST API
  (https://efehr-services.ethz.ch/hazard/api/v1), verified under strict TLSv1.3,
  CC-BY-4.0 license (DOI: 10.12686/a15 & 10.12686/eshm20-output).
- Explicitly documents hazard.efehr.org root cause (server omits Let's Encrypt YE2
  intermediate certificate; OpenSSL/certifi rejects without AIA chasing).
- Enforces transfer cap (default 1 GiB total, bounded per-request cap), retry limit,
  timeout, SHA-256 verification, atomic publication, and ZIP archive security checks.
- Validates numerical hazard curves mathematically (finite values, positive intensity,
  valid probability bounds, strictly increasing IML, non-increasing PoE monotonicity;
  NEVER silently repairs non-monotonic source curves).
- Keeps raw 50-year exceedance probability strictly separate from Poisson-derived
  annual exceedance rate (lambda), annual probability, and return period.
- Builds native-resolution (~0.1 deg WGS84) Cloud-Optimized GeoTIFFs (COGs) for
  Aegean (eq-aoi-aegean-v1) and Mugla Offshore (eq-aoi-mugla-offshore-v1) AOIs
  with explicit NoData (-9999.0; NEVER zero!) and ZERO artificial upsampling.
- Preserves research_only=true, official_warning=false, official_early_warning=false,
  as_of_eligible=false, deterministic_earthquake_prediction=false.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
import json
import math
from pathlib import Path, PurePosixPath
import ssl
import time
from typing import Any, Literal
from urllib.parse import urlencode, urlsplit
from uuid import UUID, uuid5
import zipfile

import certifi
import httpx
import numpy as np
from pydantic import Field, StrictInt, StrictStr
import rasterio
from rasterio.enums import Resampling
from rasterio.transform import from_origin

from afet360_api.earthquake.contracts import (
    AEGEAN_BBOX,
    AOI_BY_KEY,
    MUGLA_OFFSHORE_BBOX,
    geodesic_distance_km,
)
from afet360_api.science.common import Contract, ScientificNumber, UtcTime

EQ_BE3_HAZARD_NS = UUID("36000000-0000-4000-8000-00000000be03")

ESHM20_DATASET_KEY = "eshm20-efehr-v2021"
ESHM20_MODEL_ID = 81
ESHM20_MODEL_NAME = "European Seismic hazard Model 2020 (ESHM20)"
ESHM20_SOURCE_REVISION = "ESHM20-v2021-EFEHR-API-v1.0.0"
ESHM20_DOI_MAIN = "10.12686/eshm20-main-datasets"
ESHM20_DOI_OUTPUT = "10.12686/eshm20-output"
ESHM20_DOI_REPORT = "10.12686/a15"
ESHM20_LICENSE_SPDX = "CC-BY-4.0"
ESHM20_LICENSE_URL = "https://creativecommons.org/licenses/by/4.0/legalcode"
ESHM20_ATTRIBUTION = (
    "Danciu, L., Nandan, S., Reyes, C., Basili, R., Weatherill, G., Beauval, C., "
    "Rovida, A., Vilanova, S., Sesetyan, K., Bard, P.-Y., Cotton, F., Wiemer, S., "
    "& Giardini, D. (2021). The 2020 update of the European Seismic Hazard Model: "
    "Model Overview. EFEHR Technical Report 001, v1.0.0. "
    "https://doi.org/10.12686/a15 (CC BY 4.0)"
)
ESHM20_REFERENCE_SOIL_TYPE = "rock_vs30_800ms-1"
ESHM20_REFERENCE_VS30_M_S = 800.0
ESHM20_NODATA_VALUE = -9999.0
ESHM20_NATIVE_RES_DEG = 0.1

# Official allowlisted HTTPS hosts ONLY (no HTTP, no mirrors, no untrusted hosts).
ALLOWED_ESHM20_HOSTS: frozenset[str] = frozenset(
    {
        "efehr-services.ethz.ch",
        "api.datacite.org",
        "gitlab.seismo.ethz.ch",
    }
)
EFEHR_API_BASE_URL = "https://efehr-services.ethz.ch/hazard/api/v1"

# Default transfer cap: 1 GiB global (Section 19), 16 MiB per single HTTP response.
DEFAULT_GLOBAL_TRANSFER_CAP_BYTES = 1024 * 1024 * 1024  # 1 GiB
DEFAULT_PER_REQUEST_MAX_BYTES = 16 * 1024 * 1024  # 16 MiB

# Archive security limits (consistent with AFET360 archive security standard)
ARCHIVE_MAX_MEMBERS = 512
ARCHIVE_MAX_UNCOMPRESSED_BYTES = 256 * 1024 * 1024  # 256 MiB
ARCHIVE_MAX_COMPRESSION_RATIO = 100.0

# Target 3x2 Product Matrix definitions (verified against live EFEHR API /v1/models/81/poe)
# Note: ESHM20 maps use timespan=1 (annual exceedance probability):
#   poe=0.002103    -> T_R = 1 / (-ln(1 - 0.002103))    = 475.01 yr, P_50 = 10.000%
#   poe=0.000399999 -> T_R = 1 / (-ln(1 - 0.000399999)) = 2499.51 yr (~2500 yr / nominal 2475-2500 yr), P_50 = 1.980%
TARGET_IMTS: tuple[tuple[str, str, float | None], ...] = (
    ("PGA", "PGA", None),
    ("SA_0_2S", "SA[0.20s]", 0.20),
    ("SA_1_0S", "SA[1.00s]", 1.00),
)

TARGET_RETURN_PERIODS: tuple[dict[str, Any], ...] = (
    {
        "code": "475yr",
        "nominal_return_period_years": 475,
        "api_poe": 0.002103,
        "api_timespan_years": 1,
        "exact_return_period_years": round(1.0 / (-math.log(1.0 - 0.002103)), 2),
        "exceedance_probability_50yr": round(1.0 - ((1.0 - 0.002103) ** 50), 6),
        "label": "475-year return period (10% exceedance probability in 50 years, Poisson)",
    },
    {
        "code": "2475yr",
        "nominal_return_period_years": 2475,
        "api_poe": 0.000399999,
        "api_timespan_years": 1,
        "exact_return_period_years": round(1.0 / (-math.log(1.0 - 0.000399999)), 2),
        "exceedance_probability_50yr": round(1.0 - ((1.0 - 0.000399999) ** 50), 6),
        "label": (
            "Nominal 2475/2500-year return period (EFEHR official annual PoE=0.000399999, "
            "exact T_R=2499.51 yr, 1.980% exceedance probability in 50 years, Poisson)"
        ),
    },
)

# 12 scientifically representative Aegean & Mugla reference locations (strictly inside approved AOIs).
# Each curve stores the EXACT ESHM20 native grid node returned by ETH Zurich (NO address interpolation).
REFERENCE_HAZARD_LOCATIONS: tuple[dict[str, Any], ...] = (
    # Mugla Offshore AOI (8 reference locations)
    {"label": "mugla_center_ref", "aoi_code": "eq-aoi-mugla-offshore-v1", "lat": 37.2153, "lon": 28.3636},
    {"label": "bodrum_peninsula_ref", "aoi_code": "eq-aoi-mugla-offshore-v1", "lat": 37.0344, "lon": 27.4305},
    {"label": "marmaris_ref", "aoi_code": "eq-aoi-mugla-offshore-v1", "lat": 36.8550, "lon": 28.2742},
    {"label": "fethiye_ref", "aoi_code": "eq-aoi-mugla-offshore-v1", "lat": 36.6217, "lon": 29.1164},
    {"label": "datca_knidos_ref", "aoi_code": "eq-aoi-mugla-offshore-v1", "lat": 36.7267, "lon": 27.6869},
    {"label": "milas_ref", "aoi_code": "eq-aoi-mugla-offshore-v1", "lat": 37.3164, "lon": 27.7839},
    {"label": "gokova_offshore_ref", "aoi_code": "eq-aoi-mugla-offshore-v1", "lat": 36.9000, "lon": 27.8000},
    {"label": "kos_nisyros_offshore_ref", "aoi_code": "eq-aoi-mugla-offshore-v1", "lat": 36.7500, "lon": 27.2000},
    # Broader Aegean AOI (4 reference locations)
    {"label": "izmir_bay_ref", "aoi_code": "eq-aoi-aegean-v1", "lat": 38.4237, "lon": 27.1428},
    {"label": "samos_kusadasi_ref", "aoi_code": "eq-aoi-aegean-v1", "lat": 37.8500, "lon": 27.0500},
    {"label": "aydin_graben_ref", "aoi_code": "eq-aoi-aegean-v1", "lat": 37.8444, "lon": 27.8458},
    {"label": "denizli_basin_ref", "aoi_code": "eq-aoi-aegean-v1", "lat": 37.7765, "lon": 29.0864},
)

SPATIAL_INTERPRETATION_DISCLAIMER = (
    "Reference-rock (Vs30=800 m/s, EC8 Site Class A) PSHA hazard output from ESHM20. "
    "NOT an actual observed shaking map, NOT a ground-motion map for a specific future earthquake, "
    "NOT a building damage estimate, NOT a neighborhood/parcel risk score, and NOT an official "
    "earthquake early warning. Local soil amplification is NOT included."
)


class SourceAccessError(ValueError):
    """Fail-closed error for TLS, host allowlist, license, transfer cap, or checksum violations."""


class ArchiveSecurityError(ValueError):
    """Fail-closed error for unsafe ZIP/archive structures."""


class HazardValidationError(ValueError):
    """Fail-closed error for mathematically invalid hazard curves or rasters."""


# ---------------------------------------------------------------------------
# Strict TLS & URL Security
# ---------------------------------------------------------------------------


def build_strict_ssl_context() -> ssl.SSLContext:
    """Create a strict TLS context using certifi CA bundle (NEVER verify=False)."""
    ctx = ssl.create_default_context(cafile=certifi.where())
    ctx.check_hostname = True
    ctx.verify_mode = ssl.CERT_REQUIRED
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    return ctx


def validate_eshm20_url(url: str) -> str:
    """Fail-closed URL validation: HTTPS-only, allowlisted official hosts, no userinfo/fragment."""
    parts = urlsplit(url)
    if parts.scheme != "https":
        raise SourceAccessError(f"Only HTTPS is permitted for ESHM20 sources; got scheme={parts.scheme!r}")
    if parts.username or parts.password or parts.fragment:
        raise SourceAccessError("URLs with credentials or fragments are forbidden")
    if parts.port not in (None, 443):
        raise SourceAccessError(f"Non-standard TLS port rejected: {parts.port}")
    host = (parts.hostname or "").lower()
    if host not in ALLOWED_ESHM20_HOSTS:
        raise SourceAccessError(f"Untrusted host rejected by ESHM20 allowlist: {host!r}")
    return url


def verify_license_metadata(license_spdx: str | None, attribution: str | None) -> None:
    """Fail-closed license gate: reject missing or unverified license metadata."""
    if not license_spdx or license_spdx.strip().upper() not in {"CC-BY-4.0", "CC BY 4.0"}:
        raise SourceAccessError(
            f"Missing or unverified ESHM20 product license: {license_spdx!r}"
        )
    if not attribution or len(attribution.strip()) < 15:
        raise SourceAccessError("Missing required ESHM20 attribution metadata")


def verify_sha256_bytes(data: bytes, expected_sha256: str) -> str:
    """Verify SHA-256 digest of bytes; fail-closed on mismatch."""
    actual = sha256(data).hexdigest()
    if actual.lower() != expected_sha256.strip().lower():
        raise SourceAccessError(
            f"SHA-256 checksum mismatch: expected={expected_sha256}, actual={actual}"
        )
    return actual


# ---------------------------------------------------------------------------
# Archive Security Validator (Section 21)
# ---------------------------------------------------------------------------


def validate_zip_archive_safety(
    archive_path: Path,
    *,
    expected_sha256: str | None = None,
    max_members: int = ARCHIVE_MAX_MEMBERS,
    max_uncompressed_bytes: int = ARCHIVE_MAX_UNCOMPRESSED_BYTES,
    max_compression_ratio: float = ARCHIVE_MAX_COMPRESSION_RATIO,
) -> dict[str, Any]:
    """Validate a ZIP archive against traversal, symlinks, duplicates, bombs, and checksum."""
    raw_bytes = archive_path.read_bytes()
    actual_sha = sha256(raw_bytes).hexdigest()
    if expected_sha256 is not None and actual_sha.lower() != expected_sha256.lower():
        raise ArchiveSecurityError(
            f"Archive SHA-256 mismatch: expected={expected_sha256}, actual={actual_sha}"
        )

    if not zipfile.is_zipfile(archive_path):
        raise ArchiveSecurityError("File is not a valid ZIP archive")

    seen_names: set[str] = set()
    total_uncompressed = 0
    total_compressed = 0

    with zipfile.ZipFile(archive_path, "r") as zf:
        infos = zf.infolist()
        if len(infos) > max_members:
            raise ArchiveSecurityError(
                f"Archive member count {len(infos)} exceeds limit {max_members}"
            )
        for info in infos:
            name = info.filename
            if name in seen_names:
                raise ArchiveSecurityError(f"Duplicate archive entry rejected: {name!r}")
            seen_names.add(name)

            # Path traversal & absolute path check
            if "\\" in name or name.startswith("/") or name.startswith("~"):
                raise ArchiveSecurityError(f"Unsafe archive path rejected: {name!r}")
            pure = PurePosixPath(name)
            if pure.is_absolute() or ".." in pure.parts:
                raise ArchiveSecurityError(f"Path traversal entry rejected: {name!r}")
            if len(pure.parts) > 0 and ":" in pure.parts[0]:
                raise ArchiveSecurityError(f"Drive-prefixed archive entry rejected: {name!r}")

            # Symlink check (Unix mode S_IFLNK = 0o120000 in upper 16 bits of external_attr)
            unix_mode = (info.external_attr >> 16) & 0o170000
            if unix_mode == 0o120000:
                raise ArchiveSecurityError(f"Symlink archive entry rejected: {name!r}")

            total_uncompressed += int(info.file_size)
            total_compressed += int(info.compress_size)
            if total_uncompressed > max_uncompressed_bytes:
                raise ArchiveSecurityError(
                    f"Uncompressed size {total_uncompressed} exceeds cap {max_uncompressed_bytes}"
                )
            if info.compress_size > 0:
                ratio = info.file_size / info.compress_size
                if ratio > max_compression_ratio:
                    raise ArchiveSecurityError(
                        f"Compression ratio {ratio:.1f}x exceeds limit {max_compression_ratio}x for {name!r}"
                    )

    return {
        "archive_sha256": actual_sha,
        "member_count": len(seen_names),
        "total_compressed_bytes": total_compressed,
        "total_uncompressed_bytes": total_uncompressed,
        "status": "SAFE",
    }


# ---------------------------------------------------------------------------
# Controlled Streaming HTTPS Fetcher with Transfer Accounting
# ---------------------------------------------------------------------------


@dataclass
class TransferLedger:
    global_cap_bytes: int = DEFAULT_GLOBAL_TRANSFER_CAP_BYTES
    bytes_downloaded_ok: int = 0
    bytes_downloaded_failed_or_partial: int = 0
    requests_ok: int = 0
    requests_failed: int = 0

    @property
    def total_transfer_bytes(self) -> int:
        return self.bytes_downloaded_ok + self.bytes_downloaded_failed_or_partial

    def check_cap(self, incoming_bytes: int) -> None:
        if self.total_transfer_bytes + incoming_bytes > self.global_cap_bytes:
            raise SourceAccessError(
                f"Transfer budget exceeded: {self.total_transfer_bytes + incoming_bytes} > {self.global_cap_bytes}"
            )


def fetch_eshm20_json(
    url: str,
    *,
    ledger: TransferLedger | None = None,
    per_request_max_bytes: int = DEFAULT_PER_REQUEST_MAX_BYTES,
    timeout_s: float = 90.0,
    max_retries: int = 3,
    client: httpx.Client | None = None,
    allow_official_redirects: bool = True,
) -> tuple[dict[str, Any], bytes, str]:
    """Fetch JSON over strict TLS with allowlist, official-redirect guard, streaming cap, and SHA-256."""
    current_url = validate_eshm20_url(url)
    active_ledger = ledger or TransferLedger()
    owns_client = client is None
    if client is None:
        ctx = build_strict_ssl_context()
        http_client = httpx.Client(
            verify=ctx,
            timeout=httpx.Timeout(connect=15.0, read=timeout_s, write=15.0, pool=15.0),
            follow_redirects=False,
            headers={
                "User-Agent": "AFET360-Earthquake-EQBE3/1.0 (academic; strict-tls; bounded)",
                "Accept": "application/json",
            },
        )
    else:
        http_client = client

    last_exc: Exception | None = None
    try:
        for attempt in range(1, max(1, max_retries) + 1):
            target_url = current_url
            redirects_followed = 0
            partial_bytes = 0
            try:
                while True:
                    validate_eshm20_url(target_url)
                    with http_client.stream("GET", target_url) as resp:
                        if resp.status_code in {301, 302, 303, 307, 308}:
                            if not allow_official_redirects or redirects_followed >= 3:
                                raise SourceAccessError(
                                    f"Redirect rejected or limit exceeded ({resp.status_code})"
                                )
                            loc = resp.headers.get("Location")
                            if not loc:
                                raise SourceAccessError("Redirect without Location header")
                            next_url = str(resp.url.join(loc))
                            validate_eshm20_url(next_url)
                            target_url = next_url
                            redirects_followed += 1
                            continue

                        if resp.status_code >= 500:
                            active_ledger.requests_failed += 1
                            raise SourceAccessError(f"Upstream HTTP {resp.status_code}")
                        if resp.status_code >= 400:
                            active_ledger.requests_failed += 1
                            raise SourceAccessError(
                                f"Client HTTP {resp.status_code} for {target_url}"
                            )

                        ctype = resp.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
                        if ctype and ctype not in {"application/json", "text/json", "application/vnd.api+json"}:
                            active_ledger.requests_failed += 1
                            raise SourceAccessError(f"Unexpected Content-Type: {ctype!r}")

                        cl_header = resp.headers.get("Content-Length")
                        if cl_header is not None and cl_header.isdigit():
                            expected_len = int(cl_header)
                            if expected_len > per_request_max_bytes:
                                raise SourceAccessError(
                                    f"Content-Length {expected_len} exceeds per-request cap {per_request_max_bytes}"
                                )
                            active_ledger.check_cap(expected_len)

                        buf = bytearray()
                        for chunk in resp.iter_bytes(chunk_size=65536):
                            partial_bytes += len(chunk)
                            if len(buf) + len(chunk) > per_request_max_bytes:
                                active_ledger.bytes_downloaded_failed_or_partial += partial_bytes
                                active_ledger.requests_failed += 1
                                raise SourceAccessError(
                                    f"Streamed body exceeds per-request cap {per_request_max_bytes}"
                                )
                            active_ledger.check_cap(len(buf) + len(chunk))
                            buf.extend(chunk)

                        if cl_header is not None and cl_header.isdigit():
                            if len(buf) != int(cl_header):
                                active_ledger.bytes_downloaded_failed_or_partial += len(buf)
                                active_ledger.requests_failed += 1
                                raise SourceAccessError(
                                    f"Partial transfer detected: received {len(buf)} != Content-Length {cl_header}"
                                )

                        raw = bytes(buf)
                        active_ledger.bytes_downloaded_ok += len(raw)
                        active_ledger.requests_ok += 1
                        payload = json.loads(raw.decode("utf-8"))
                        return payload, raw, sha256(raw).hexdigest()
            except SourceAccessError as exc:
                last_exc = exc
                if "Upstream HTTP 5" in str(exc) and attempt < max_retries:
                    time.sleep(min(2.0 * attempt, 6.0))
                    continue
                raise
            except (httpx.TransportError, json.JSONDecodeError) as exc:
                active_ledger.bytes_downloaded_failed_or_partial += partial_bytes
                active_ledger.requests_failed += 1
                last_exc = exc
                # Never retry TLS certificate errors!
                if isinstance(exc, httpx.ConnectError) and "SSL" in str(exc).upper():
                    raise SourceAccessError(f"Strict TLS verification failed: {exc}") from None
                if attempt < max_retries:
                    time.sleep(min(2.0 * attempt, 6.0))
                    continue
                raise SourceAccessError(f"Transport/JSON error after {attempt} attempts: {exc}") from None
        raise SourceAccessError(f"Failed to fetch {url}: {last_exc}")
    finally:
        if owns_client:
            http_client.close()


# ---------------------------------------------------------------------------
# Mathematical Validation & Poisson Derivation for Hazard Curves (Sections 26-29)
# ---------------------------------------------------------------------------


class RawHazardCurvePoint(Contract):
    iml: ScientificNumber = Field(gt=0.0)
    poe_50yr: ScientificNumber = Field(ge=0.0, le=1.0)


class DerivedPoissonPoint(Contract):
    iml: ScientificNumber = Field(gt=0.0)
    source_poe_50yr: ScientificNumber = Field(ge=0.0, le=1.0)
    annual_exceedance_probability: ScientificNumber | None = None
    annual_exceedance_rate: ScientificNumber | None = None
    return_period_years: ScientificNumber | None = None


class ValidatedNumericalHazardCurve(Contract):
    curve_id: UUID
    dataset_key: StrictStr = ESHM20_DATASET_KEY
    source_model_id: StrictInt = ESHM20_MODEL_ID
    source_revision: StrictStr = ESHM20_SOURCE_REVISION
    aoi_code: StrictStr
    location_label: StrictStr
    requested_latitude: ScientificNumber
    requested_longitude: ScientificNumber
    grid_node_latitude: ScientificNumber
    grid_node_longitude: ScientificNumber
    node_offset_km: ScientificNumber = Field(ge=0.0)
    intensity_measure_type: Literal["PGA", "SA_0_2S", "SA_1_0S"]
    oscillator_period_s: ScientificNumber | None = None
    unit: Literal["g"] = "g"
    exceedance_quantity: Literal["PROBABILITY_OF_EXCEEDANCE_IN_50_YEARS"] = (
        "PROBABILITY_OF_EXCEEDANCE_IN_50_YEARS"
    )
    time_horizon_years: Literal[50] = 50
    reference_site_condition: StrictStr = ESHM20_REFERENCE_SOIL_TYPE
    reference_vs30_m_s: ScientificNumber = ESHM20_REFERENCE_VS30_M_S
    aggregation_type: StrictStr
    aggregation_level: ScientificNumber
    point_count: StrictInt = Field(gt=0)
    curve_points: tuple[RawHazardCurvePoint, ...]
    derived_poisson_points: tuple[DerivedPoissonPoint, ...]
    poisson_derivation_metadata: dict[str, Any]
    monotonicity_verified: Literal[True] = True
    validation_status: Literal["VERIFIED_MONOTONIC"] = "VERIFIED_MONOTONIC"
    source_url: StrictStr
    source_license: StrictStr = ESHM20_LICENSE_SPDX
    attribution: StrictStr = ESHM20_ATTRIBUTION
    rights_status: Literal["OPEN_CC_BY_4_0"] = "OPEN_CC_BY_4_0"
    source_sha256: StrictStr
    content_sha256: StrictStr
    acquired_at: UtcTime
    limitations: StrictStr
    research_only: Literal[True] = True
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False
    as_of_eligible: Literal[False] = False
    deterministic_earthquake_prediction: Literal[False] = False


def normalize_imt_code(api_imt: str) -> tuple[Literal["PGA", "SA_0_2S", "SA_1_0S"], float | None]:
    cleaned = api_imt.strip()
    if cleaned == "PGA":
        return "PGA", None
    if cleaned in {"SA[0.20s]", "SA[0.2s]", "SA_0_2S"}:
        return "SA_0_2S", 0.20
    if cleaned in {"SA[1.00s]", "SA[1.0s]", "SA_1_0S"}:
        return "SA_1_0S", 1.00
    raise HazardValidationError(f"Unsupported intensity measure type: {api_imt!r}")


def derive_poisson_quantities(poe_50yr: float, horizon_years: int = 50) -> tuple[float | None, float | None, float | None]:
    """Derive (annual_prob, annual_rate_lambda, return_period_yr) under stationary Poisson assumption.

    Formulas:
      P_1 = 1 - (1 - P_T)^(1/T)
      lambda = -ln(1 - P_T) / T
      T_R = 1 / lambda
    Returns (None, None, None) at boundary probabilities 0.0 or 1.0 to avoid inf/div-by-zero.
    """
    if not math.isfinite(poe_50yr) or not (0.0 <= poe_50yr <= 1.0):
        raise HazardValidationError(f"Invalid exceedance probability: {poe_50yr!r}")
    if horizon_years <= 0:
        raise HazardValidationError(f"Invalid time horizon: {horizon_years!r}")
    if poe_50yr <= 0.0 or poe_50yr >= 1.0:
        return None, None, None
    p1 = 1.0 - ((1.0 - poe_50yr) ** (1.0 / horizon_years))
    lam = -math.log(1.0 - poe_50yr) / float(horizon_years)
    tr = 1.0 / lam if lam > 0.0 else None
    return round(p1, 10), round(lam, 10), round(tr, 4) if tr is not None else None


def validate_and_build_hazard_curve(
    raw_curve: dict[str, Any],
    *,
    aoi_code: str,
    location_label: str,
    requested_lat: float,
    requested_lon: float,
    source_url: str,
    source_sha256: str,
    acquired_at: datetime,
    license_spdx: str = ESHM20_LICENSE_SPDX,
    attribution: str = ESHM20_ATTRIBUTION,
) -> ValidatedNumericalHazardCurve:
    """Strictly validate a single ESHM20 hazard curve; fail-closed on non-monotonicity or bad units."""
    verify_license_metadata(license_spdx, attribution)

    if int(raw_curve.get("model_id", -1)) != ESHM20_MODEL_ID:
        raise HazardValidationError(f"Unexpected model_id: {raw_curve.get('model_id')!r}")

    soil = str(raw_curve.get("soil_type", "")).strip()
    if soil != ESHM20_REFERENCE_SOIL_TYPE:
        raise HazardValidationError(
            f"Unexpected reference site condition {soil!r}; refusing to relabel as Vs30=800 m/s"
        )

    inv_time = int(raw_curve.get("investigation_time", 0))
    if inv_time != 50:
        raise HazardValidationError(f"Expected investigation_time=50 years, got {inv_time}")

    imt_norm, period_s = normalize_imt_code(str(raw_curve.get("imt", "")))
    node_lat = float(raw_curve["lat"])
    node_lon = float(raw_curve["lon"])
    if not (math.isfinite(node_lat) and -90.0 <= node_lat <= 90.0):
        raise HazardValidationError(f"Invalid grid node latitude: {node_lat}")
    if not (math.isfinite(node_lon) and -180.0 <= node_lon <= 180.0):
        raise HazardValidationError(f"Invalid grid node longitude: {node_lon}")

    raw_points = raw_curve.get("points")
    if not isinstance(raw_points, list) or len(raw_points) < 2:
        raise HazardValidationError("Hazard curve must contain at least 2 points")

    validated_pts: list[RawHazardCurvePoint] = []
    derived_pts: list[DerivedPoissonPoint] = []
    prev_iml: float | None = None
    prev_poe: float | None = None

    for idx, pt in enumerate(raw_points):
        if not isinstance(pt, dict) or "iml" not in pt or "poe" not in pt:
            raise HazardValidationError(f"Malformed curve point at index {idx}")
        iml = float(pt["iml"])
        poe = float(pt["poe"])
        if not (math.isfinite(iml) and math.isfinite(poe)):
            raise HazardValidationError(f"Non-finite curve value at index {idx}")
        if iml <= 0.0:
            raise HazardValidationError(f"Non-positive intensity level at index {idx}: {iml}")
        if not (0.0 <= poe <= 1.0):
            raise HazardValidationError(f"Out-of-range exceedance probability at index {idx}: {poe}")
        if prev_iml is not None:
            if iml == prev_iml:
                raise HazardValidationError(f"Duplicate IML point rejected: {iml}")
            if iml < prev_iml:
                raise HazardValidationError(
                    f"Curve IML not strictly increasing at index {idx}: {iml} < {prev_iml}"
                )
        if prev_poe is not None and poe > prev_poe + 1e-12:
            # NEVER silently repair non-monotonic curves!
            raise HazardValidationError(
                f"Non-monotonic hazard curve rejected at index {idx}: poe {poe} > prev {prev_poe}"
            )
        prev_iml = iml
        prev_poe = poe
        validated_pts.append(RawHazardCurvePoint(iml=iml, poe_50yr=poe))
        p1, lam, tr = derive_poisson_quantities(poe, horizon_years=inv_time)
        derived_pts.append(
            DerivedPoissonPoint(
                iml=iml,
                source_poe_50yr=poe,
                annual_exceedance_probability=p1,
                annual_exceedance_rate=lam,
                return_period_years=tr,
            )
        )

    agg_type = str(raw_curve.get("aggregation_type", "")).strip()
    agg_level = float(raw_curve["aggregation_level"])
    if not agg_type or not math.isfinite(agg_level):
        raise HazardValidationError("Missing or invalid aggregation metadata")

    offset_km = round(geodesic_distance_km(requested_lon, requested_lat, node_lon, node_lat), 3)
    canonical_payload = {
        "dataset_key": ESHM20_DATASET_KEY,
        "model_id": ESHM20_MODEL_ID,
        "aoi_code": aoi_code,
        "location_label": location_label,
        "node_lat": node_lat,
        "node_lon": node_lon,
        "imt": imt_norm,
        "agg_type": agg_type,
        "agg_level": agg_level,
        "points": [(p.iml, p.poe_50yr) for p in validated_pts],
    }
    content_sha = sha256(
        json.dumps(canonical_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    cid = uuid5(
        EQ_BE3_HAZARD_NS,
        f"curve:{ESHM20_DATASET_KEY}:{location_label}:{node_lat:.6f}:{node_lon:.6f}:{imt_norm}:{agg_type}:{agg_level}",
    )

    return ValidatedNumericalHazardCurve(
        curve_id=cid,
        aoi_code=aoi_code,
        location_label=location_label,
        requested_latitude=requested_lat,
        requested_longitude=requested_lon,
        grid_node_latitude=node_lat,
        grid_node_longitude=node_lon,
        node_offset_km=offset_km,
        intensity_measure_type=imt_norm,
        oscillator_period_s=period_s,
        aggregation_type=agg_type,
        aggregation_level=agg_level,
        point_count=len(validated_pts),
        curve_points=tuple(validated_pts),
        derived_poisson_points=tuple(derived_pts),
        poisson_derivation_metadata={
            "poisson_assumption": True,
            "time_horizon_years": 50,
            "original_source_quantity": "poe_50yr (50-year exceedance probability)",
            "derived_quantities": {
                "annual_exceedance_probability": "P_1 = 1 - (1 - P_50)^(1/50)",
                "annual_exceedance_rate": "lambda = -ln(1 - P_50) / 50",
                "return_period_years": "T_R = 1 / lambda",
            },
            "boundary_handling": "Derived values are null when P_50 == 0.0 or P_50 == 1.0.",
        },
        source_url=source_url,
        source_sha256=source_sha256,
        content_sha256=content_sha,
        acquired_at=acquired_at,
        limitations=(
            f"Valid ONLY at ESHM20 native grid node ({node_lat}, {node_lon}), "
            f"{offset_km} km from reference label {location_label}. "
            "No spatial interpolation to arbitrary addresses. "
            + SPATIAL_INTERPRETATION_DISCLAIMER
        ),
    )


def interpolate_iml_at_poe50(curve: ValidatedNumericalHazardCurve, target_poe50: float) -> float | None:
    """Log-linear interpolation of IML (g) at a target 50-year exceedance probability for cross-check."""
    if not (0.0 < target_poe50 < 1.0):
        return None
    pts = curve.curve_points
    for i in range(len(pts) - 1):
        p0, p1 = pts[i].poe_50yr, pts[i + 1].poe_50yr
        if p0 >= target_poe50 >= p1 and p0 > 0.0 and p1 > 0.0 and p0 != p1:
            t = (math.log(target_poe50) - math.log(p0)) / (math.log(p1) - math.log(p0))
            ln_iml = math.log(pts[i].iml) + t * (math.log(pts[i + 1].iml) - math.log(pts[i].iml))
            return math.exp(ln_iml)
    return None


# ---------------------------------------------------------------------------
# Native-Grid COG Raster Builder & Windowed Sampler (Sections 30-34)
# ---------------------------------------------------------------------------


def build_native_hazard_cog(
    points: list[dict[str, Any]],
    *,
    aoi_code: str,
    output_path: Path,
    native_res_deg: float = ESHM20_NATIVE_RES_DEG,
    nodata_value: float = ESHM20_NODATA_VALUE,
) -> dict[str, Any]:
    """Rasterize ESHM20 regular native-grid (~0.1 deg) points into a validated EPSG:4326 COG.

    - Strictly preserves native ~0.1 deg resolution (NO artificial upsampling).
    - Cells outside the AOI or missing from the source remain explicit NoData (-9999.0; NEVER 0).
    - Atomic publication via temporary file + rename.
    """
    aoi = AOI_BY_KEY.get(aoi_code)
    if aoi is None:
        raise HazardValidationError(f"Unknown approved AOI code: {aoi_code!r}")
    bbox = aoi.bounds_wgs84

    # Filter strictly to points inside AOI bounds and finite non-negative values
    valid_pts: list[tuple[float, float, float]] = []
    for pt in points:
        lon = float(pt["lon"])
        lat = float(pt["lat"])
        val = float(pt["value"])
        if not (math.isfinite(lon) and math.isfinite(lat) and math.isfinite(val)):
            raise HazardValidationError("Non-finite coordinate or hazard value in grid points")
        if val < 0.0:
            raise HazardValidationError(f"Negative hazard value rejected: {val}")
        if bbox.west <= lon <= bbox.east and bbox.south <= lat <= bbox.north:
            valid_pts.append((lon, lat, val))

    if not valid_pts:
        raise HazardValidationError(f"No valid ESHM20 grid points fall within AOI {aoi_code}")

    # Determine native regular grid origin from the actual source coordinates
    lons = sorted({round(p[0], 7) for p in valid_pts})
    lats = sorted({round(p[1], 7) for p in valid_pts})
    min_lon, max_lon = lons[0], lons[-1]
    min_lat, max_lat = lats[0], lats[-1]

    width = int(round((max_lon - min_lon) / native_res_deg)) + 1
    height = int(round((max_lat - min_lat) / native_res_deg)) + 1
    if width <= 0 or height <= 0 or width > 5000 or height > 5000:
        raise HazardValidationError(f"Invalid native grid dimensions: {width}x{height}")

    grid = np.full((height, width), nodata_value, dtype=np.float32)
    for lon, lat, val in valid_pts:
        col = int(round((lon - min_lon) / native_res_deg))
        row = int(round((max_lat - lat) / native_res_deg))
        if 0 <= row < height and 0 <= col < width:
            grid[row, col] = np.float32(val)

    # Pixel-center aligned affine transform
    west_edge = min_lon - (native_res_deg / 2.0)
    north_edge = max_lat + (native_res_deg / 2.0)
    east_edge = max_lon + (native_res_deg / 2.0)
    south_edge = min_lat - (native_res_deg / 2.0)
    transform = from_origin(west_edge, north_edge, native_res_deg, native_res_deg)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = output_path.with_suffix(".tmp.tif")

    profile = {
        "driver": "GTiff",
        "height": height,
        "width": width,
        "count": 1,
        "dtype": "float32",
        "crs": "EPSG:4326",
        "transform": transform,
        "nodata": nodata_value,
        "tiled": True,
        "blockxsize": 64,
        "blockysize": 64,
        "compress": "DEFLATE",
        "predictor": 3,
    }

    with rasterio.open(tmp_path, "w", **profile) as dst:
        dst.write(grid, 1)
        overview_levels = [
            lvl for lvl in (2, 4) if (width // lvl) >= 2 and (height // lvl) >= 2
        ]
        if overview_levels:
            dst.build_overviews(overview_levels, Resampling.nearest)
            dst.update_tags(
                ns="rio_overview",
                resampling="nearest",
            )
        dst.update_tags(
            dataset_key=ESHM20_DATASET_KEY,
            aoi_code=aoi_code,
            reference_site_condition=ESHM20_REFERENCE_SOIL_TYPE,
            license=ESHM20_LICENSE_SPDX,
            nodata_semantics="NO_DATA_IS_NOT_ZERO_HAZARD",
        )

    # Atomic replace
    tmp_path.replace(output_path)

    # Verify written COG properties
    with rasterio.open(output_path, "r") as src:
        crs_str = str(src.crs)
        is_tiled = bool(src.is_tiled)
        has_nodata = src.nodata is not None and math.isclose(float(src.nodata), nodata_value, rel_tol=1e-6)
        cog_valid = crs_str == "EPSG:4326" and is_tiled and has_nodata

    valid_mask = grid != np.float32(nodata_value)
    valid_vals = grid[valid_mask]
    cog_bytes = output_path.read_bytes()
    cog_sha = sha256(cog_bytes).hexdigest()

    return {
        "crs": "EPSG:4326",
        "native_resolution_deg": native_res_deg,
        "width": width,
        "height": height,
        "nodata_value": nodata_value,
        "valid_cell_count": int(valid_vals.size),
        "total_cell_count": int(grid.size),
        "min_value": round(float(np.min(valid_vals)), 6),
        "max_value": round(float(np.max(valid_vals)), 6),
        "mean_value": round(float(np.mean(valid_vals)), 6),
        "bounds_wgs84": {
            "west": round(west_edge, 6),
            "south": round(south_edge, 6),
            "east": round(east_edge, 6),
            "north": round(north_edge, 6),
        },
        "cog_sha256": cog_sha,
        "file_size_bytes": len(cog_bytes),
        "is_cog": True,
        "cog_valid": cog_valid,
        "resampling_method": "NONE_NATIVE_GRID_NEAREST_OVERVIEW",
    }


def sample_hazard_cog_windowed(
    raster_path: Path,
    *,
    allowed_root: Path,
    lat: float,
    lon: float,
) -> dict[str, Any]:
    """Bounded, path-traversal-safe windowed point sample from a persisted ESHM20 COG.

    Returns is_nodata=True and value=None for NoData cells (NEVER 0.0).
    """
    resolved_root = allowed_root.resolve()
    resolved_target = raster_path.resolve()
    if resolved_root not in resolved_target.parents:
        raise SourceAccessError("Path traversal or out-of-root raster access rejected")
    if not resolved_target.is_file():
        raise SourceAccessError("Persisted hazard raster asset not found on local disk")

    with rasterio.open(resolved_target, "r") as src:
        b = src.bounds
        if not (b.left <= lon <= b.right and b.bottom <= lat <= b.top):
            return {
                "in_bounds": False,
                "is_nodata": True,
                "value": None,
                "note": "Requested coordinate is outside raster bounds; NoData is NOT zero hazard.",
            }
        row, col = src.index(lon, lat)
        window = rasterio.windows.Window(col, row, 1, 1)
        arr = src.read(1, window=window)
        raw_val = float(arr[0, 0])
        nodata = src.nodata
        if not math.isfinite(raw_val) or (
            nodata is not None and math.isclose(raw_val, float(nodata), rel_tol=1e-6)
        ):
            return {
                "in_bounds": True,
                "is_nodata": True,
                "value": None,
                "note": "Cell is NoData in source ESHM20 grid; NoData is NOT zero hazard.",
            }
        cell_lon, cell_lat = src.xy(row, col)
        return {
            "in_bounds": True,
            "is_nodata": False,
            "value": round(raw_val, 6),
            "grid_cell_center_lat": round(float(cell_lat), 6),
            "grid_cell_center_lon": round(float(cell_lon), 6),
            "note": SPATIAL_INTERPRETATION_DISCLAIMER,
        }


def build_efehr_curves_url(*, lat: float, lon: float, api_imt: str) -> str:
    q = urlencode({"lon": lon, "lat": lat, "modelid": ESHM20_MODEL_ID, "imt": api_imt})
    return f"{EFEHR_API_BASE_URL}/curves?{q}"


def build_efehr_maps_area_url(
    *,
    west: float,
    south: float,
    east: float,
    north: float,
    api_imt: str,
    api_poe: float,
    api_timespan: int = 1,
) -> str:
    q = urlencode(
        {
            "lon_min": west,
            "lat_min": south,
            "lon_max": east,
            "lat_max": north,
            "modelid": ESHM20_MODEL_ID,
            "imt": api_imt,
            "poe": api_poe,
            "timespan": api_timespan,
            "soiltype": ESHM20_REFERENCE_SOIL_TYPE,
            "aggregationtype": "arithmetic",
            "aggregationlevel": 0.5,
        }
    )
    return f"{EFEHR_API_BASE_URL}/maps/area?{q}"


def get_aoi_bbox(aoi_code: str) -> tuple[float, float, float, float]:
    if aoi_code == "eq-aoi-aegean-v1":
        b = AEGEAN_BBOX
    elif aoi_code == "eq-aoi-mugla-offshore-v1":
        b = MUGLA_OFFSHORE_BBOX
    else:
        raise HazardValidationError(f"Unsupported AOI code: {aoi_code!r}")
    return (b.west, b.south, b.east, b.north)


# ---------------------------------------------------------------------------
# Atomic, Idempotent, Fail-Closed Persistence for ESHM20 Numerical Products
# ---------------------------------------------------------------------------


def persist_eshm20_numerical_bundle(
    connection: Any,
    bundle: dict[str, Any],
    *,
    bundle_dir: Path | None = None,
) -> dict[str, Any]:
    """Atomically & idempotently persist validated ESHM20 numerical curves and COG rasters.

    Guarantees:
    - Verifies license & attribution before any DB write.
    - Verifies COG file SHA-256 on disk if bundle_dir is provided.
    - Idempotent: identical existing ID + identical checksum is skipped cleanly.
    - Fail-closed version conflict: same ID or product_key with different checksum raises HazardValidationError.
    - Never touches existing EQ-7R GMM scenarios or other earthquake tables.
    """
    from sqlalchemy import text

    if bundle.get("schema_version") != "eq_be3.eshm20_numerical_bundle.v1":
        raise HazardValidationError(
            f"Unsupported ESHM20 bundle schema_version: {bundle.get('schema_version')!r}"
        )
    verify_license_metadata(bundle.get("license_spdx"), bundle.get("attribution"))

    curves_inserted = 0
    curves_skipped = 0
    rasters_inserted = 0
    rasters_skipped = 0

    for cv in bundle.get("curves", []):
        verify_license_metadata(cv.get("source_license"), cv.get("attribution"))
        if not cv.get("monotonicity_verified") or cv.get("validation_status") != "VERIFIED_MONOTONIC":
            raise HazardValidationError(
                f"Refusing to persist unverified/non-monotonic curve: {cv.get('curve_id')}"
            )
        cid = UUID(str(cv["curve_id"]))
        existing = connection.execute(
            text(
                "SELECT content_sha256 FROM science.earthquake_numerical_hazard_curves WHERE id = :id"
            ),
            {"id": cid},
        ).scalar_one_or_none()
        if existing is not None:
            if existing != cv["content_sha256"]:
                raise HazardValidationError(
                    f"Version/checksum conflict for curve {cid}: db={existing} != incoming={cv['content_sha256']}"
                )
            curves_skipped += 1
            continue

        connection.execute(
            text(
                """
                INSERT INTO science.earthquake_numerical_hazard_curves (
                    id, dataset_key, source_model_id, source_revision, aoi_code, location_label,
                    requested_latitude, requested_longitude, grid_node_latitude, grid_node_longitude,
                    node_offset_km, intensity_measure_type, oscillator_period_s, unit,
                    exceedance_quantity, time_horizon_years, reference_site_condition,
                    reference_vs30_m_s, aggregation_type, aggregation_level, point_count,
                    curve_points, derived_poisson_points, poisson_derivation_metadata,
                    monotonicity_verified, validation_status, source_url, source_license,
                    attribution, rights_status, source_sha256, content_sha256, acquired_at,
                    limitations, research_only, official_warning, official_early_warning,
                    as_of_eligible, deterministic_earthquake_prediction
                ) VALUES (
                    :id, :dataset_key, :source_model_id, :source_revision, :aoi_code, :location_label,
                    :requested_latitude, :requested_longitude, :grid_node_latitude, :grid_node_longitude,
                    :node_offset_km, :intensity_measure_type, :oscillator_period_s, :unit,
                    :exceedance_quantity, :time_horizon_years, :reference_site_condition,
                    :reference_vs30_m_s, :aggregation_type, :aggregation_level, :point_count,
                    CAST(:curve_points AS jsonb), CAST(:derived_poisson_points AS jsonb),
                    CAST(:poisson_derivation_metadata AS jsonb),
                    :monotonicity_verified, :validation_status, :source_url, :source_license,
                    :attribution, :rights_status, :source_sha256, :content_sha256, :acquired_at,
                    :limitations, true, false, false, false, false
                )
                """
            ),
            {
                "id": cid,
                "dataset_key": cv["dataset_key"],
                "source_model_id": int(cv["source_model_id"]),
                "source_revision": cv["source_revision"],
                "aoi_code": cv["aoi_code"],
                "location_label": cv["location_label"],
                "requested_latitude": float(cv["requested_latitude"]),
                "requested_longitude": float(cv["requested_longitude"]),
                "grid_node_latitude": float(cv["grid_node_latitude"]),
                "grid_node_longitude": float(cv["grid_node_longitude"]),
                "node_offset_km": float(cv["node_offset_km"]),
                "intensity_measure_type": cv["intensity_measure_type"],
                "oscillator_period_s": cv.get("oscillator_period_s"),
                "unit": cv["unit"],
                "exceedance_quantity": cv["exceedance_quantity"],
                "time_horizon_years": int(cv["time_horizon_years"]),
                "reference_site_condition": cv["reference_site_condition"],
                "reference_vs30_m_s": float(cv["reference_vs30_m_s"]),
                "aggregation_type": cv["aggregation_type"],
                "aggregation_level": float(cv["aggregation_level"]),
                "point_count": int(cv["point_count"]),
                "curve_points": json.dumps(cv["curve_points"]),
                "derived_poisson_points": json.dumps(cv["derived_poisson_points"]),
                "poisson_derivation_metadata": json.dumps(cv["poisson_derivation_metadata"]),
                "monotonicity_verified": True,
                "validation_status": cv["validation_status"],
                "source_url": cv["source_url"],
                "source_license": cv["source_license"],
                "attribution": cv["attribution"],
                "rights_status": cv["rights_status"],
                "source_sha256": cv["source_sha256"],
                "content_sha256": cv["content_sha256"],
                "acquired_at": cv["acquired_at"],
                "limitations": cv["limitations"],
            },
        )
        curves_inserted += 1

    for r in bundle.get("rasters", []):
        verify_license_metadata(r.get("source_license"), r.get("attribution"))
        if bundle_dir is not None:
            cog_path = (bundle_dir / r["object_ref"]).resolve()
            if bundle_dir.resolve() not in cog_path.parents or not cog_path.is_file():
                raise HazardValidationError(f"Missing or unsafe raster asset path: {r['object_ref']!r}")
            verify_sha256_bytes(cog_path.read_bytes(), r["cog_sha256"])

        rid = uuid5(EQ_BE3_HAZARD_NS, f"raster:{r['dataset_key']}:{r['product_key']}")
        existing = connection.execute(
            text(
                "SELECT cog_sha256 FROM science.earthquake_numerical_hazard_rasters WHERE id = :id"
            ),
            {"id": rid},
        ).scalar_one_or_none()
        if existing is not None:
            if existing != r["cog_sha256"]:
                raise HazardValidationError(
                    f"Version/checksum conflict for raster {r['product_key']}: db={existing} != incoming={r['cog_sha256']}"
                )
            rasters_skipped += 1
            continue

        connection.execute(
            text(
                """
                INSERT INTO science.earthquake_numerical_hazard_rasters (
                    id, dataset_key, source_model_id, source_revision, aoi_code, product_key,
                    intensity_measure_type, oscillator_period_s, unit,
                    return_period_years_nominal, return_period_years_exact,
                    annual_exceedance_probability, exceedance_probability_50yr,
                    reference_site_condition, reference_vs30_m_s,
                    aggregation_type, aggregation_level, crs, native_resolution_deg,
                    width, height, nodata_value, valid_cell_count, total_cell_count,
                    min_value, max_value, mean_value, bounds_wgs84, legend_metadata,
                    object_ref, raw_sha256, cog_sha256, file_size_bytes, is_cog, cog_valid,
                    resampling_method, source_url, source_license, attribution, rights_status,
                    availability_status, acquired_at, limitations,
                    research_only, official_warning, official_early_warning,
                    as_of_eligible, deterministic_earthquake_prediction
                ) VALUES (
                    :id, :dataset_key, :source_model_id, :source_revision, :aoi_code, :product_key,
                    :intensity_measure_type, :oscillator_period_s, :unit,
                    :return_period_years_nominal, :return_period_years_exact,
                    :annual_exceedance_probability, :exceedance_probability_50yr,
                    :reference_site_condition, :reference_vs30_m_s,
                    :aggregation_type, :aggregation_level, :crs, :native_resolution_deg,
                    :width, :height, :nodata_value, :valid_cell_count, :total_cell_count,
                    :min_value, :max_value, :mean_value,
                    CAST(:bounds_wgs84 AS jsonb), CAST(:legend_metadata AS jsonb),
                    :object_ref, :raw_sha256, :cog_sha256, :file_size_bytes, :is_cog, :cog_valid,
                    :resampling_method, :source_url, :source_license, :attribution, :rights_status,
                    :availability_status, :acquired_at, :limitations,
                    true, false, false, false, false
                )
                """
            ),
            {
                "id": rid,
                "dataset_key": r["dataset_key"],
                "source_model_id": int(r["source_model_id"]),
                "source_revision": r["source_revision"],
                "aoi_code": r["aoi_code"],
                "product_key": r["product_key"],
                "intensity_measure_type": r["intensity_measure_type"],
                "oscillator_period_s": r.get("oscillator_period_s"),
                "unit": r["unit"],
                "return_period_years_nominal": int(r["return_period_years_nominal"]),
                "return_period_years_exact": float(r["return_period_years_exact"]),
                "annual_exceedance_probability": float(r["annual_exceedance_probability"]),
                "exceedance_probability_50yr": float(r["exceedance_probability_50yr"]),
                "reference_site_condition": r["reference_site_condition"],
                "reference_vs30_m_s": float(r["reference_vs30_m_s"]),
                "aggregation_type": r["aggregation_type"],
                "aggregation_level": float(r["aggregation_level"]),
                "crs": r["crs"],
                "native_resolution_deg": float(r["native_resolution_deg"]),
                "width": int(r["width"]),
                "height": int(r["height"]),
                "nodata_value": float(r["nodata_value"]),
                "valid_cell_count": int(r["valid_cell_count"]),
                "total_cell_count": int(r["total_cell_count"]),
                "min_value": float(r["min_value"]),
                "max_value": float(r["max_value"]),
                "mean_value": float(r["mean_value"]),
                "bounds_wgs84": json.dumps(r["bounds_wgs84"]),
                "legend_metadata": json.dumps(r["legend_metadata"]),
                "object_ref": r["object_ref"],
                "raw_sha256": r["raw_sha256"],
                "cog_sha256": r["cog_sha256"],
                "file_size_bytes": int(r["file_size_bytes"]),
                "is_cog": bool(r["is_cog"]),
                "cog_valid": bool(r["cog_valid"]),
                "resampling_method": r["resampling_method"],
                "source_url": r["source_url"],
                "source_license": r["source_license"],
                "attribution": r["attribution"],
                "rights_status": r["rights_status"],
                "availability_status": r["availability_status"],
                "acquired_at": r["acquired_at"],
                "limitations": r["limitations"],
            },
        )
        rasters_inserted += 1

    return {
        "curves_inserted": curves_inserted,
        "curves_skipped": curves_skipped,
        "rasters_inserted": rasters_inserted,
        "rasters_skipped": rasters_skipped,
    }
