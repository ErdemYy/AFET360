"""MET-3 / MET-3R Controlled, Resumable Acquisition Engine for CDS ERA5 Daily Statistics
& Extended GHCN-Daily.

Enforces:
- Strict 1.25 GiB total external transfer budget (1.0 GiB ERA5 core, 150 MiB GHCN, remainder probes).
- Persistent transfer ledger inheriting MET-3 prior checkpoint (75,273,766 B) — never resets on new session.
- Single concurrent CDS request policy (`MAX_CONCURRENT_CDS_REQUESTS = 1`) respecting ECMWF service protection.
- Explicit 10-state request lifecycle (`NOT_SUBMITTED`, `QUEUED`, `RUNNING`, `AVAILABLE`, `DOWNLOADING`,
  `VERIFIED_COMPLETE`, `RETRYABLE_FAILURE`, `TERMINAL_FAILURE`, `AUTH_REQUIRED`, `TERMS_REQUIRED`).
- Official `ecmwf.datastores` `get_remote(request_id)` request recovery (no guessed IDs or undocumented URLs).
- TLS verification ALWAYS enabled (`verify=True`).
- Streaming SHA-256 (never `Path.read_bytes()` on large files), atomic download -> verify -> commit stages.
- Strict native 0.25° ERA5 grid validation: format detection (NetCDF4/HDF5, NetCDF3, ZIP, GRIB), finite,
  monotonic, unique coordinates, exact bbox extent, expected date identity, and dimension order.
- Separation of 105 logical yearly packages (90 baseline + 15 evaluation) from physical CDS requests.
- Dry-run default; real external transfer requires explicit approval flag.
"""

from __future__ import annotations

import calendar
from datetime import UTC, date, datetime, timedelta
from enum import StrEnum
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile
import time
from typing import Annotated, Any, Literal, Self
import zipfile

import numpy as np
from pydantic import Field, FiniteFloat, StrictInt, model_validator

from afet360_api.science.common import Contract, Text, UtcTime

CDS_ERA5_DAILY_DATASET_ID = "derived-era5-single-levels-daily-statistics"
CDS_ERA5_DAILY_DOI = "10.24381/cds.4991cf48"
CDS_ERA5_DAILY_URL = "https://cds.climate.copernicus.eu/datasets/derived-era5-single-levels-daily-statistics"

# Türkiye ERA5 native 0.25° bounding box [North, West, South, East]
TURKIYE_ERA5_BBOX_NWSE: tuple[float, float, float, float] = (42.25, 25.5, 35.75, 45.0)
TURKIYE_ERA5_BBOX_CELL_COUNT = 27 * 79  # 2,133 rectangular bbox cells
TURKIYE_ERA5_INTERSECTING_CELL_COUNT = 1467

# Ankara smoke-test bbox [North, West, South, East]
ANKARA_SMOKE_BBOX_NWSE: tuple[float, float, float, float] = (40.5, 32.0, 39.5, 33.5)
ANKARA_SMOKE_CELL_COUNT = 5 * 7  # 35 cells

# Budget caps (bytes)
MET3_MAX_TOTAL_BYTES = int(1.25 * 1024 * 1024 * 1024)  # 1.25 GiB (1,342,177,280 B)
MET3_MAX_ERA5_CORE_BYTES = 1024 * 1024 * 1024  # 1.0 GiB
MET3_MAX_GHCN_BYTES = 150 * 1024 * 1024  # 150 MiB

# Prior verified MET-3 checkpoint transfers (inherited automatically — never zeroed)
MET3_PRIOR_GHCN_BYTES = 75_246_080
MET3_PRIOR_ERA5_SMOKE_BYTES = 27_686
MET3_PRIOR_TOTAL_BYTES = (
    MET3_PRIOR_GHCN_BYTES + MET3_PRIOR_ERA5_SMOKE_BYTES
)  # 75,273,766 B
MET3_VERIFIED_TMAX_SMOKE_REQUEST_ID = "d6a6c623-2a0c-4a8e-ae31-6137bb367756"
MET3_VERIFIED_TMAX_SMOKE_SHA256 = (
    "3beb8b50cbbc808c9d0d4ebf68951eca0c76c0e36cd0687ab81fbb4b428f89eb"
)
MET3_PENDING_TMIN_SMOKE_REQUEST_ID = "5c1d87e1-7f92-4246-9ead-00fc81c45d33"

# ECMWF service-protection guardrails
MAX_CONCURRENT_CDS_REQUESTS = 1
DEFAULT_POLL_INITIAL_SECONDS = 10.0
DEFAULT_POLL_MAX_SECONDS = 120.0
DEFAULT_POLL_BACKOFF_FACTOR = 1.5
SHA256_STREAM_CHUNK_BYTES = 1024 * 1024  # 1 MiB streaming buffer


class CdsRequestState(StrEnum):
    NOT_SUBMITTED = "NOT_SUBMITTED"
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    AVAILABLE = "AVAILABLE"
    DOWNLOADING = "DOWNLOADING"
    VERIFIED_COMPLETE = "VERIFIED_COMPLETE"
    RETRYABLE_FAILURE = "RETRYABLE_FAILURE"
    TERMINAL_FAILURE = "TERMINAL_FAILURE"
    AUTH_REQUIRED = "AUTH_REQUIRED"
    TERMS_REQUIRED = "TERMS_REQUIRED"


class ArtifactFileFormat(StrEnum):
    NETCDF4_HDF5 = "NETCDF4_HDF5"
    NETCDF3_CLASSIC = "NETCDF3_CLASSIC"
    ZIP_ARCHIVE = "ZIP_ARCHIVE"
    GRIB = "GRIB"
    UNKNOWN = "UNKNOWN"


class CdsDailyStatisticsRequest(Contract):
    """Validated request schema for Copernicus CDS derived-era5-single-levels-daily-statistics."""

    dataset_id: Literal["derived-era5-single-levels-daily-statistics"] = (
        "derived-era5-single-levels-daily-statistics"
    )
    product_type: Literal["reanalysis"] = "reanalysis"
    variable: Literal[
        "2m_temperature",
        "total_precipitation",
        "10m_wind_gust_since_previous_post_processing",
        "snow_depth",
        "snowfall",
        "volumetric_soil_water_layer_1",
    ]
    daily_statistic: Literal[
        "daily_maximum", "daily_minimum", "daily_mean", "daily_sum"
    ]
    year: Annotated[StrictInt, Field(ge=1940, le=2030)]
    months: tuple[str, ...] = (
        "01",
        "02",
        "03",
        "04",
        "05",
        "06",
        "07",
        "08",
        "09",
        "10",
        "11",
        "12",
    )
    time_zone: Literal["utc+00:00"] = "utc+00:00"
    frequency: Literal["1_hourly", "3_hourly", "6_hourly"] = "1_hourly"
    area_nwse: tuple[FiniteFloat, FiniteFloat, FiniteFloat, FiniteFloat] = (
        TURKIYE_ERA5_BBOX_NWSE
    )

    @model_validator(mode="after")
    def validate_variable_statistic_semantics(self) -> Self:
        n, w, s, e = self.area_nwse
        if not (s < n and w < e):
            raise ValueError("area_nwse must satisfy south < north and west < east")
        if (
            self.variable == "total_precipitation"
            and self.daily_statistic != "daily_sum"
        ):
            raise ValueError(
                "total_precipitation in MET-3 core requires daily_statistic='daily_sum'"
            )
        if self.variable == "2m_temperature" and self.daily_statistic == "daily_sum":
            raise ValueError("2m_temperature cannot use daily_statistic='daily_sum'")
        return self

    def expected_dates(self) -> list[date]:
        out: list[date] = []
        for mo_str in self.months:
            mo = int(mo_str)
            ndays = calendar.monthrange(self.year, mo)[1]
            for dy in range(1, ndays + 1):
                out.append(date(self.year, mo, dy))
        return out

    def to_cds_payload(self, days: list[str] | None = None) -> dict[str, object]:
        return {
            "product_type": self.product_type,
            "variable": [self.variable],
            "year": str(self.year),
            "month": list(self.months),
            "day": days or [f"{d:02d}" for d in range(1, 32)],
            "daily_statistic": self.daily_statistic,
            "time_zone": self.time_zone,
            "frequency": self.frequency,
            "area": [float(x) for x in self.area_nwse],
        }

    def request_digest(self) -> str:
        raw = json.dumps(self.to_cds_payload(), sort_keys=True).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()


class AcquisitionChunkRecord(Contract):
    """Per-chunk acquisition manifest and checkpoint record."""

    package_id: Text
    logical_package_id: Text | None = None
    physical_request_index: Annotated[StrictInt, Field(ge=1)] = 1
    physical_request_total: Annotated[StrictInt, Field(ge=1)] = 1
    dataset_id: Text
    variable: Text
    daily_statistic: Text
    period_label: Text
    period_role: Literal["SMOKE_TEST", "BASELINE_1991_2020", "EVALUATION_2021_2025"]
    geographic_bbox_nwse: tuple[FiniteFloat, FiniteFloat, FiniteFloat, FiniteFloat]
    expected_time_count: Annotated[StrictInt, Field(ge=1)]
    actual_time_count: Annotated[StrictInt, Field(ge=0)] = 0
    expected_bbox_cell_count: Annotated[StrictInt, Field(ge=1)]
    turkiye_intersecting_cell_count: Annotated[StrictInt, Field(ge=0)]
    request_digest: Text
    source_revision: Text
    cds_request_id: Text | None = None
    request_state: CdsRequestState = CdsRequestState.NOT_SUBMITTED
    actual_bytes: Annotated[StrictInt, Field(ge=0)] = 0
    sha256: Text | None = None
    file_format: ArtifactFileFormat | None = None
    relative_path: Text | None = None
    verification_status: Literal[
        "VERIFIED_COMPLETE",
        "INCOMPLETE",
        "CORRUPT",
        "FAILED",
        "PENDING",
        "BLOCKED",
    ] = "PENDING"
    retrieved_at_utc: UtcTime | None = None
    retry_count: Annotated[StrictInt, Field(ge=0)] = 0
    error_note: Text | None = None


class LogicalAcquisitionPackage(Contract):
    """Logical yearly acquisition package (105 total: 90 baseline + 15 evaluation) decoupled from physical CDS requests."""

    logical_package_id: Text
    variable: Literal["2m_temperature", "total_precipitation"]
    daily_statistic: Literal["daily_maximum", "daily_minimum", "daily_sum"]
    year: Annotated[StrictInt, Field(ge=1991, le=2025)]
    period_role: Literal["BASELINE_1991_2020", "EVALUATION_2021_2025"]
    expected_days: Annotated[StrictInt, Field(ge=365, le=366)]
    physical_request_ids: tuple[Text, ...]


class TransferLedgerEvent(Contract):
    """Immutable audit entry for every external transfer (smoke, production, metadata, retry, failure)."""

    timestamp_utc: UtcTime
    category: Literal["era5_core", "ghcn_extended", "metadata_probes"]
    transfer_kind: Literal[
        "PRIOR_CHECKPOINT", "SMOKE", "PRODUCTION", "METADATA", "RETRY", "FAILED_ATTEMPT"
    ]
    bytes_transferred: Annotated[StrictInt, Field(ge=0)]
    package_id: Text
    cds_request_id: Text | None = None
    sha256: Text | None = None
    note: Text | None = None


class PersistentTransferLedger:
    """Disk-backed persistent transfer ledger enforcing MET-3 1.25 GiB total / 1.0 GiB ERA5 / 150 MiB GHCN caps.

    Inherits prior verified MET-3 checkpoint transfers (75,273,766 B) on first initialization and
    NEVER resets cumulative bytes across sessions.
    """

    def __init__(
        self,
        ledger_path: Path,
        *,
        max_total_bytes: int = MET3_MAX_TOTAL_BYTES,
        max_era5_core_bytes: int = MET3_MAX_ERA5_CORE_BYTES,
        max_ghcn_bytes: int = MET3_MAX_GHCN_BYTES,
        seed_met3_checkpoint: bool = True,
    ) -> None:
        self.ledger_path = ledger_path
        self.max_total_bytes = max_total_bytes
        self.max_era5_core_bytes = max_era5_core_bytes
        self.max_ghcn_bytes = max_ghcn_bytes
        self.bytes_by_category: dict[str, int] = {
            "era5_core": 0,
            "ghcn_extended": 0,
            "metadata_probes": 0,
        }
        self.events: list[TransferLedgerEvent] = []
        if ledger_path.exists():
            self._load()
        elif seed_met3_checkpoint:
            now = utc_now()
            self.record_event(
                category="ghcn_extended",
                transfer_kind="PRIOR_CHECKPOINT",
                bytes_transferred=MET3_PRIOR_GHCN_BYTES,
                package_id="met3_ghcn_59_stations_checkpoint",
                note="Inherited MET-3 verified 45 new + 14 reused GHCN-Daily transfer",
                timestamp_utc=now,
            )
            self.record_event(
                category="era5_core",
                transfer_kind="PRIOR_CHECKPOINT",
                bytes_transferred=MET3_PRIOR_ERA5_SMOKE_BYTES,
                package_id="smoke_tmax_2024_07",
                cds_request_id=MET3_VERIFIED_TMAX_SMOKE_REQUEST_ID,
                sha256=MET3_VERIFIED_TMAX_SMOKE_SHA256,
                note="Inherited MET-3 verified ERA5 smoke_tmax_2024_07.nc",
                timestamp_utc=now,
            )

    def _load(self) -> None:
        raw = json.loads(self.ledger_path.read_text(encoding="utf-8"))
        self.bytes_by_category = {
            "era5_core": int(raw.get("bytes_by_category", {}).get("era5_core", 0)),
            "ghcn_extended": int(
                raw.get("bytes_by_category", {}).get("ghcn_extended", 0)
            ),
            "metadata_probes": int(
                raw.get("bytes_by_category", {}).get("metadata_probes", 0)
            ),
        }
        self.events = [
            TransferLedgerEvent.model_validate(e) for e in raw.get("events", [])
        ]

    def save(self) -> None:
        payload = {
            "schema_version": "met3r.transfer_ledger.v1",
            "max_total_bytes": self.max_total_bytes,
            "max_era5_core_bytes": self.max_era5_core_bytes,
            "max_ghcn_bytes": self.max_ghcn_bytes,
            "total_bytes": self.total_bytes,
            "remaining_total_bytes": max(0, self.max_total_bytes - self.total_bytes),
            "bytes_by_category": dict(self.bytes_by_category),
            "event_count": len(self.events),
            "events": [e.model_dump(mode="json") for e in self.events],
        }
        atomic_write_bytes(
            self.ledger_path,
            json.dumps(payload, indent=2, sort_keys=True).encode("utf-8"),
        )

    @property
    def total_bytes(self) -> int:
        return sum(self.bytes_by_category.values())

    def remaining_bytes(
        self, category: Literal["era5_core", "ghcn_extended", "metadata_probes"]
    ) -> int:
        total_rem = max(0, self.max_total_bytes - self.total_bytes)
        if category == "era5_core":
            return min(
                total_rem,
                max(0, self.max_era5_core_bytes - self.bytes_by_category["era5_core"]),
            )
        if category == "ghcn_extended":
            return min(
                total_rem,
                max(0, self.max_ghcn_bytes - self.bytes_by_category["ghcn_extended"]),
            )
        return total_rem

    def assert_within_budget(
        self,
        category: Literal["era5_core", "ghcn_extended", "metadata_probes"],
        nbytes: int,
    ) -> None:
        if nbytes < 0:
            raise ValueError("Transfer byte count cannot be negative")
        if self.total_bytes + nbytes > self.max_total_bytes:
            raise RuntimeError(
                f"MET-3 total transfer budget exceeded: {self.total_bytes + nbytes} > {self.max_total_bytes}"
            )
        if (
            category == "era5_core"
            and self.bytes_by_category["era5_core"] + nbytes > self.max_era5_core_bytes
        ):
            raise RuntimeError(
                f"MET-3 ERA5 core budget exceeded: {self.bytes_by_category['era5_core'] + nbytes} > {self.max_era5_core_bytes}"
            )
        if (
            category == "ghcn_extended"
            and self.bytes_by_category["ghcn_extended"] + nbytes > self.max_ghcn_bytes
        ):
            raise RuntimeError(
                f"MET-3 GHCN budget exceeded: {self.bytes_by_category['ghcn_extended'] + nbytes} > {self.max_ghcn_bytes}"
            )

    def record_event(
        self,
        *,
        category: Literal["era5_core", "ghcn_extended", "metadata_probes"],
        transfer_kind: Literal[
            "PRIOR_CHECKPOINT",
            "SMOKE",
            "PRODUCTION",
            "METADATA",
            "RETRY",
            "FAILED_ATTEMPT",
        ],
        bytes_transferred: int,
        package_id: str,
        cds_request_id: str | None = None,
        sha256: str | None = None,
        note: str | None = None,
        timestamp_utc: datetime | None = None,
    ) -> TransferLedgerEvent:
        self.assert_within_budget(category, bytes_transferred)
        self.bytes_by_category[category] += bytes_transferred
        ev = TransferLedgerEvent(
            timestamp_utc=timestamp_utc or utc_now(),
            category=category,
            transfer_kind=transfer_kind,
            bytes_transferred=bytes_transferred,
            package_id=package_id,
            cds_request_id=cds_request_id,
            sha256=sha256,
            note=note or None,
        )
        self.events.append(ev)
        self.save()
        return ev


class Met3TransferBudgetTracker:
    """In-memory tracker enforcing MET-3 1.25 GiB total, 1.0 GiB ERA5 core, and 150 MiB GHCN caps."""

    def __init__(
        self,
        max_total_bytes: int = MET3_MAX_TOTAL_BYTES,
        max_era5_core_bytes: int = MET3_MAX_ERA5_CORE_BYTES,
        max_ghcn_bytes: int = MET3_MAX_GHCN_BYTES,
        initial_era5_core_bytes: int = 0,
        initial_ghcn_bytes: int = 0,
        initial_metadata_bytes: int = 0,
    ) -> None:
        self.max_total_bytes = max_total_bytes
        self.max_era5_core_bytes = max_era5_core_bytes
        self.max_ghcn_bytes = max_ghcn_bytes
        self.bytes_by_category: dict[str, int] = {
            "era5_core": initial_era5_core_bytes,
            "ghcn_extended": initial_ghcn_bytes,
            "metadata_probes": initial_metadata_bytes,
        }

    @property
    def total_bytes(self) -> int:
        return sum(self.bytes_by_category.values())

    def check_and_record(
        self,
        category: Literal["era5_core", "ghcn_extended", "metadata_probes"],
        nbytes: int,
    ) -> None:
        if nbytes < 0:
            raise ValueError("Transfer byte count cannot be negative")
        if self.total_bytes + nbytes > self.max_total_bytes:
            raise RuntimeError(
                f"MET-3 total transfer budget exceeded: {self.total_bytes + nbytes} > {self.max_total_bytes}"
            )
        if (
            category == "era5_core"
            and self.bytes_by_category["era5_core"] + nbytes > self.max_era5_core_bytes
        ):
            raise RuntimeError(
                f"MET-3 ERA5 core budget exceeded: {self.bytes_by_category['era5_core'] + nbytes} > {self.max_era5_core_bytes}"
            )
        if (
            category == "ghcn_extended"
            and self.bytes_by_category["ghcn_extended"] + nbytes > self.max_ghcn_bytes
        ):
            raise RuntimeError(
                f"MET-3 GHCN budget exceeded: {self.bytes_by_category['ghcn_extended'] + nbytes} > {self.max_ghcn_bytes}"
            )
        self.bytes_by_category[category] += nbytes


def compute_file_sha256_streaming(
    file_path: Path, *, chunk_size: int = SHA256_STREAM_CHUNK_BYTES
) -> str:
    """Compute SHA-256 hex digest using bounded streaming chunks (never loads full file into RAM)."""
    h = hashlib.sha256()
    with file_path.open("rb") as fh:
        while True:
            buf = fh.read(chunk_size)
            if not buf:
                break
            h.update(buf)
    return h.hexdigest()


def atomic_write_bytes(target_path: Path, payload: bytes) -> str:
    """Write bytes atomically via temp file + fsync + os.replace and return SHA-256 hex digest."""
    target_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=str(target_path.parent), prefix=f".{target_path.name}.", suffix=".tmp"
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, target_path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise
    return hashlib.sha256(payload).hexdigest()


def atomic_commit_staged_file(staged_path: Path, target_path: Path) -> tuple[int, str]:
    """Verify staged file exists, compute streaming SHA-256, and atomically commit via os.replace."""
    if not staged_path.exists():
        raise FileNotFoundError(f"Staged artifact not found: {staged_path}")
    size_bytes = staged_path.stat().st_size
    if size_bytes <= 0:
        raise ValueError(f"Staged artifact is empty (0 B): {staged_path}")
    sha256_hex = compute_file_sha256_streaming(staged_path)
    target_path.parent.mkdir(parents=True, exist_ok=True)
    os.replace(staged_path, target_path)
    return size_bytes, sha256_hex


def verify_existing_chunk_for_resume(
    file_path: Path, record: AcquisitionChunkRecord
) -> bool:
    """Return True iff file exists, matches recorded byte size & streaming SHA-256, and is VERIFIED_COMPLETE."""
    if record.verification_status != "VERIFIED_COMPLETE" or not record.sha256:
        return False
    if not file_path.exists():
        return False
    if file_path.stat().st_size != record.actual_bytes:
        return False
    digest = compute_file_sha256_streaming(file_path)
    return digest == record.sha256


def detect_artifact_format(file_path: Path) -> ArtifactFileFormat:
    """Detect NetCDF4/HDF5, NetCDF3, ZIP, or GRIB format via magic bytes."""
    with file_path.open("rb") as fh:
        head = fh.read(8)
    if head.startswith(b"\x89HDF\r\n\x1a\n"):
        return ArtifactFileFormat.NETCDF4_HDF5
    if head.startswith(b"CDF"):
        return ArtifactFileFormat.NETCDF3_CLASSIC
    if head.startswith(b"PK\x03\x04"):
        return ArtifactFileFormat.ZIP_ARCHIVE
    if head.startswith(b"GRIB"):
        return ArtifactFileFormat.GRIB
    return ArtifactFileFormat.UNKNOWN


def validate_native_era5_grid_alignment(
    latitudes: list[float],
    longitudes: list[float],
    *,
    expected_step_deg: float = 0.25,
    expected_bbox_nwse: tuple[float, float, float, float] | None = None,
    tolerance: float = 1e-6,
) -> tuple[bool, str]:
    """Validate native 0.25° ERA5 grid alignment: finite, unique, strictly monotonic,
    exact uniform spacing, and optional exact bbox extent verification."""
    if len(latitudes) < 2 or len(longitudes) < 2:
        return False, "Grid must have at least 2 latitude and 2 longitude points"
    if not all(math.isfinite(x) for x in latitudes) or not all(
        math.isfinite(x) for x in longitudes
    ):
        return False, "Non-finite (NaN/Inf) coordinates detected in grid"
    if len(set(round(x, 6) for x in latitudes)) != len(latitudes):
        return False, "Duplicate latitude coordinates detected"
    if len(set(round(x, 6) for x in longitudes)) != len(longitudes):
        return False, "Duplicate longitude coordinates detected"

    # Strict monotonicity check (either strictly ascending or strictly descending)
    lat_deltas = [latitudes[i + 1] - latitudes[i] for i in range(len(latitudes) - 1)]
    lon_deltas = [longitudes[i + 1] - longitudes[i] for i in range(len(longitudes) - 1)]
    if not (all(d > 0 for d in lat_deltas) or all(d < 0 for d in lat_deltas)):
        return False, "Latitude coordinates are not strictly monotonic"
    if not (all(d > 0 for d in lon_deltas) or all(d < 0 for d in lon_deltas)):
        return False, "Longitude coordinates are not strictly monotonic"

    for val in latitudes:
        if abs((val / expected_step_deg) - round(val / expected_step_deg)) > tolerance:
            return (
                False,
                f"Latitude {val} is not aligned to {expected_step_deg}° native grid",
            )
    for val in longitudes:
        if abs((val / expected_step_deg) - round(val / expected_step_deg)) > tolerance:
            return (
                False,
                f"Longitude {val} is not aligned to {expected_step_deg}° native grid",
            )
    if any(abs(abs(d) - expected_step_deg) > tolerance for d in lat_deltas):
        return False, "Non-uniform latitude spacing detected"
    if any(abs(abs(d) - expected_step_deg) > tolerance for d in lon_deltas):
        return False, "Non-uniform longitude spacing detected"

    if expected_bbox_nwse is not None:
        exp_n, exp_w, exp_s, exp_e = expected_bbox_nwse
        act_n, act_s = max(latitudes), min(latitudes)
        act_w, act_e = min(longitudes), max(longitudes)
        if (
            abs(act_n - exp_n) > tolerance
            or abs(act_s - exp_s) > tolerance
            or abs(act_w - exp_w) > tolerance
            or abs(act_e - exp_e) > tolerance
        ):
            return (
                False,
                f"Grid extent mismatch: actual NWSE=({act_n},{act_w},{act_s},{act_e}) != expected ({exp_n},{exp_w},{exp_s},{exp_e})",
            )

    return True, (
        f"Verified native {expected_step_deg}° grid alignment: "
        f"{len(latitudes)}x{len(longitudes)}={len(latitudes) * len(longitudes)} bbox cells"
    )


class Era5ArtifactVerificationReport(Contract):
    """Detailed verification result for a downloaded CDS ERA5 daily statistics artifact."""

    file_name: Text
    file_format: ArtifactFileFormat
    bytes_size: Annotated[StrictInt, Field(ge=0)]
    sha256: Text
    data_variable_key: Text | None = None
    units: Text | None = None
    shape: tuple[StrictInt, ...] = ()
    dimension_order_valid: bool = False
    grid_alignment_valid: bool = False
    grid_alignment_note: Text | None = None
    expected_date_count: Annotated[StrictInt, Field(ge=0)] = 0
    actual_date_count: Annotated[StrictInt, Field(ge=0)] = 0
    date_identity_valid: bool = False
    nan_count: Annotated[StrictInt, Field(ge=0)] = 0
    value_min: FiniteFloat | None = None
    value_max: FiniteFloat | None = None
    passed: bool = False
    error_note: Text | None = None


def _decode_cf_time_to_dates(t_raw: np.ndarray, units_str: str) -> list[date]:
    """Decode CF-convention time coordinate (`(days|hours|minutes|seconds) since YYYY-MM-DD[...]`) to UTC dates."""
    norm = units_str.strip().lower()
    if " since " in norm:
        unit_part, origin_part = norm.split(" since ", 1)
        unit_part = unit_part.strip()
        origin_clean = origin_part.strip().replace("z", "").replace("t", " ")
        origin_date_str = origin_clean.split()[0]
        try:
            y_s, m_s, d_s = origin_date_str.split("-")
            base_dt = datetime(int(y_s), int(m_s), int(d_s), tzinfo=UTC)
            if unit_part.startswith("day"):
                return [(base_dt + timedelta(days=float(v))).date() for v in t_raw]
            if unit_part.startswith("hour"):
                return [(base_dt + timedelta(hours=float(v))).date() for v in t_raw]
            if unit_part.startswith("minute"):
                return [(base_dt + timedelta(minutes=float(v))).date() for v in t_raw]
            if unit_part.startswith("second"):
                return [(base_dt + timedelta(seconds=float(v))).date() for v in t_raw]
        except ValueError:
            pass
    return [datetime.fromtimestamp(int(v), tz=UTC).date() for v in t_raw]


def verify_era5_artifact_file(
    file_path: Path,
    *,
    expected_bbox_nwse: tuple[float, float, float, float] | None = None,
    expected_dates: list[date] | None = None,
) -> Era5ArtifactVerificationReport:
    """Validate downloaded CDS ERA5 artifact (NetCDF4/HDF5, ZIP-wrapped NetCDF, etc.) without full-RAM read_bytes."""
    fmt = detect_artifact_format(file_path)
    size_b = file_path.stat().st_size
    sha = compute_file_sha256_streaming(file_path)

    if fmt == ArtifactFileFormat.ZIP_ARCHIVE:
        # Check if ZIP contains a NetCDF4 file inside; inspect safely
        with zipfile.ZipFile(file_path, "r") as zf:
            nc_members = [n for n in zf.namelist() if n.endswith(".nc")]
            if not nc_members:
                return Era5ArtifactVerificationReport(
                    file_name=file_path.name,
                    file_format=fmt,
                    bytes_size=size_b,
                    sha256=sha,
                    passed=False,
                    error_note="ZIP archive contains no .nc member",
                )
            with tempfile.TemporaryDirectory() as td:
                extracted = Path(td) / Path(nc_members[0]).name
                with zf.open(nc_members[0], "r") as src, extracted.open("wb") as dst:
                    while True:
                        chunk = src.read(SHA256_STREAM_CHUNK_BYTES)
                        if not chunk:
                            break
                        dst.write(chunk)
                inner = verify_era5_artifact_file(
                    extracted,
                    expected_bbox_nwse=expected_bbox_nwse,
                    expected_dates=expected_dates,
                )
                return inner.model_copy(
                    update={
                        "file_name": file_path.name,
                        "file_format": ArtifactFileFormat.ZIP_ARCHIVE,
                        "bytes_size": size_b,
                        "sha256": sha,
                    }
                )

    if fmt != ArtifactFileFormat.NETCDF4_HDF5:
        return Era5ArtifactVerificationReport(
            file_name=file_path.name,
            file_format=fmt,
            bytes_size=size_b,
            sha256=sha,
            passed=False,
            error_note=f"Unsupported or non-NetCDF4 artifact format: {fmt.value}",
        )

    import h5py  # type: ignore[import-untyped]  # local import to keep lightweight imports fast

    with h5py.File(file_path, "r") as f:
        keys = list(f.keys())
        if "latitude" not in f or "longitude" not in f:
            return Era5ArtifactVerificationReport(
                file_name=file_path.name,
                file_format=fmt,
                bytes_size=size_b,
                sha256=sha,
                passed=False,
                error_note="Missing latitude/longitude coordinate variables",
            )
        lats = [float(x) for x in np.asarray(f["latitude"][:]).ravel()]
        lons = [float(x) for x in np.asarray(f["longitude"][:]).ravel()]
        grid_ok, grid_note = validate_native_era5_grid_alignment(
            lats, lons, expected_bbox_nwse=expected_bbox_nwse
        )

        tvar = "valid_time" if "valid_time" in f else ("time" if "time" in f else None)
        if tvar is None:
            return Era5ArtifactVerificationReport(
                file_name=file_path.name,
                file_format=fmt,
                bytes_size=size_b,
                sha256=sha,
                grid_alignment_valid=grid_ok,
                grid_alignment_note=grid_note,
                passed=False,
                error_note="Missing valid_time/time coordinate variable",
            )

        t_raw = np.asarray(f[tvar][:]).ravel()
        t_units_raw = f[tvar].attrs.get("units", b"seconds since 1970-01-01")
        if isinstance(t_units_raw, bytes):
            t_units_raw = t_units_raw.decode("utf-8", errors="replace")
        actual_dates = _decode_cf_time_to_dates(t_raw, str(t_units_raw))

        date_ok = True
        exp_cnt = (
            len(expected_dates) if expected_dates is not None else len(actual_dates)
        )
        if expected_dates is not None:
            date_ok = sorted(set(actual_dates)) == sorted(set(expected_dates)) and len(
                actual_dates
            ) == len(expected_dates)

        coord_keys = {"latitude", "longitude", "valid_time", "time", "number", "expver"}
        data_keys = [k for k in keys if k not in coord_keys]
        if not data_keys:
            return Era5ArtifactVerificationReport(
                file_name=file_path.name,
                file_format=fmt,
                bytes_size=size_b,
                sha256=sha,
                grid_alignment_valid=grid_ok,
                grid_alignment_note=grid_note,
                passed=False,
                error_note="No physical data variable found in NetCDF4 file",
            )
        dk = data_keys[0]
        arr = np.asarray(f[dk][:], dtype=np.float64)
        units_raw = f[dk].attrs.get("units", b"")
        if isinstance(units_raw, bytes):
            units_raw = units_raw.decode("utf-8", errors="replace")
        shape_tuple = tuple(int(s) for s in arr.shape)
        dim_ok = shape_tuple == (len(actual_dates), len(lats), len(lons))
        nan_cnt = int(np.isnan(arr).sum())
        finite_arr = arr[np.isfinite(arr)]
        v_min = round(float(np.min(finite_arr)), 4) if len(finite_arr) > 0 else None
        v_max = round(float(np.max(finite_arr)), 4) if len(finite_arr) > 0 else None

        passed = grid_ok and date_ok and dim_ok and nan_cnt == 0
        err_parts: list[str] = []
        if not grid_ok:
            err_parts.append(grid_note)
        if not date_ok:
            err_parts.append(
                f"Date identity mismatch: actual={len(actual_dates)} vs expected={exp_cnt}"
            )
        if not dim_ok:
            err_parts.append(
                f"Dimension order mismatch: shape={shape_tuple} != ({len(actual_dates)}, {len(lats)}, {len(lons)})"
            )
        if nan_cnt > 0:
            err_parts.append(f"Contains {nan_cnt} NaN values")

        return Era5ArtifactVerificationReport(
            file_name=file_path.name,
            file_format=fmt,
            bytes_size=size_b,
            sha256=sha,
            data_variable_key=dk,
            units=str(units_raw),
            shape=shape_tuple,
            dimension_order_valid=dim_ok,
            grid_alignment_valid=grid_ok,
            grid_alignment_note=grid_note,
            expected_date_count=exp_cnt,
            actual_date_count=len(actual_dates),
            date_identity_valid=date_ok,
            nan_count=nan_cnt,
            value_min=v_min,
            value_max=v_max,
            passed=passed,
            error_note="; ".join(err_parts) if err_parts else None,
        )


def build_smoke_test_plan() -> list[
    tuple[CdsDailyStatisticsRequest, AcquisitionChunkRecord]
]:
    """Build the 3 mandatory Ankara July 2024 smoke test chunks (Tmax, Tmin, Prcp)."""
    specs: list[
        tuple[
            str,
            Literal["2m_temperature", "total_precipitation"],
            Literal["daily_maximum", "daily_minimum", "daily_sum"],
            str | None,
            CdsRequestState,
        ]
    ] = [
        (
            "smoke_tmax_2024_07",
            "2m_temperature",
            "daily_maximum",
            MET3_VERIFIED_TMAX_SMOKE_REQUEST_ID,
            CdsRequestState.VERIFIED_COMPLETE,
        ),
        (
            "smoke_tmin_2024_07",
            "2m_temperature",
            "daily_minimum",
            MET3_PENDING_TMIN_SMOKE_REQUEST_ID,
            CdsRequestState.QUEUED,
        ),
        (
            "smoke_prcp_2024_07",
            "total_precipitation",
            "daily_sum",
            None,
            CdsRequestState.NOT_SUBMITTED,
        ),
    ]
    plan: list[tuple[CdsDailyStatisticsRequest, AcquisitionChunkRecord]] = []
    for pkg_id, var, stat, req_id, init_state in specs:
        req = CdsDailyStatisticsRequest(
            variable=var,
            daily_statistic=stat,
            year=2024,
            months=("07",),
            area_nwse=ANKARA_SMOKE_BBOX_NWSE,
        )
        rec = AcquisitionChunkRecord(
            package_id=pkg_id,
            logical_package_id=pkg_id,
            dataset_id=CDS_ERA5_DAILY_DATASET_ID,
            variable=var,
            daily_statistic=stat,
            period_label="2024-07",
            period_role="SMOKE_TEST",
            geographic_bbox_nwse=ANKARA_SMOKE_BBOX_NWSE,
            expected_time_count=31,
            expected_bbox_cell_count=ANKARA_SMOKE_CELL_COUNT,
            turkiye_intersecting_cell_count=ANKARA_SMOKE_CELL_COUNT,
            request_digest=req.request_digest(),
            source_revision=f"cds-era5-daily-{CDS_ERA5_DAILY_DOI}",
            cds_request_id=req_id,
            request_state=init_state,
            relative_path=f"smoke/{pkg_id}.nc",
            actual_bytes=MET3_PRIOR_ERA5_SMOKE_BYTES
            if pkg_id == "smoke_tmax_2024_07"
            else 0,
            sha256=MET3_VERIFIED_TMAX_SMOKE_SHA256
            if pkg_id == "smoke_tmax_2024_07"
            else None,
            verification_status="VERIFIED_COMPLETE"
            if pkg_id == "smoke_tmax_2024_07"
            else "PENDING",
        )
        plan.append((req, rec))
    return plan


def build_national_35yr_plan(
    *,
    months_per_physical_request: int = 12,
    variables: tuple[
        tuple[
            Literal["2m_temperature", "total_precipitation"],
            Literal["daily_maximum", "daily_minimum", "daily_sum"],
            str,
        ],
        ...,
    ] = (
        ("2m_temperature", "daily_maximum", "tmax"),
        ("2m_temperature", "daily_minimum", "tmin"),
        ("total_precipitation", "daily_sum", "prcp"),
    ),
    start_year: int = 1991,
    end_year: int = 2025,
) -> tuple[
    list[LogicalAcquisitionPackage],
    list[tuple[CdsDailyStatisticsRequest, AcquisitionChunkRecord]],
]:
    """Generate the 35-year national ERA5 plan (105 logical yearly packages: 90 baseline + 15 evaluation).

    Decouples logical yearly packages from physical CDS requests (`months_per_physical_request`
    can be 12 for yearly, 6 for half-yearly, 3 for quarterly, or 1 for monthly without altering
    the 105 logical package contract).
    """
    if months_per_physical_request not in {1, 2, 3, 4, 6, 12}:
        raise ValueError(
            "months_per_physical_request must divide 12 evenly (1, 2, 3, 4, 6, or 12)"
        )

    all_months = [f"{m:02d}" for m in range(1, 13)]
    month_chunks = [
        tuple(all_months[i : i + months_per_physical_request])
        for i in range(0, 12, months_per_physical_request)
    ]

    logical_packages: list[LogicalAcquisitionPackage] = []
    physical_requests: list[
        tuple[CdsDailyStatisticsRequest, AcquisitionChunkRecord]
    ] = []

    for var, stat, short_tag in variables:
        for yr in range(start_year, end_year + 1):
            role: Literal["BASELINE_1991_2020", "EVALUATION_2021_2025"] = (
                "BASELINE_1991_2020" if yr <= 2020 else "EVALUATION_2021_2025"
            )
            logical_id = f"era5_tr_{short_tag}_{yr}"
            exp_yr_days = 366 if calendar.isleap(yr) else 365
            phys_ids: list[str] = []

            for idx, m_tuple in enumerate(month_chunks, start=1):
                if len(month_chunks) == 1:
                    phys_id = logical_id
                    p_label = str(yr)
                else:
                    phys_id = f"{logical_id}_p{idx:02d}of{len(month_chunks):02d}"
                    p_label = f"{yr}-{m_tuple[0]}..{m_tuple[-1]}"
                phys_ids.append(phys_id)

                req = CdsDailyStatisticsRequest(
                    variable=var,
                    daily_statistic=stat,
                    year=yr,
                    months=m_tuple,
                    area_nwse=TURKIYE_ERA5_BBOX_NWSE,
                )
                exp_days = len(req.expected_dates())
                rec = AcquisitionChunkRecord(
                    package_id=phys_id,
                    logical_package_id=logical_id,
                    physical_request_index=idx,
                    physical_request_total=len(month_chunks),
                    dataset_id=CDS_ERA5_DAILY_DATASET_ID,
                    variable=var,
                    daily_statistic=stat,
                    period_label=p_label,
                    period_role=role,
                    geographic_bbox_nwse=TURKIYE_ERA5_BBOX_NWSE,
                    expected_time_count=exp_days,
                    expected_bbox_cell_count=TURKIYE_ERA5_BBOX_CELL_COUNT,
                    turkiye_intersecting_cell_count=TURKIYE_ERA5_INTERSECTING_CELL_COUNT,
                    request_digest=req.request_digest(),
                    source_revision=f"cds-era5-daily-{CDS_ERA5_DAILY_DOI}",
                    relative_path=f"era5_national/{short_tag}/{phys_id}.nc",
                )
                physical_requests.append((req, rec))

            logical_packages.append(
                LogicalAcquisitionPackage(
                    logical_package_id=logical_id,
                    variable=var,
                    daily_statistic=stat,
                    year=yr,
                    period_role=role,
                    expected_days=exp_yr_days,
                    physical_request_ids=tuple(phys_ids),
                )
            )
    return logical_packages, physical_requests


def map_cds_remote_status(raw_status: str) -> CdsRequestState:
    """Map official ecmwf.datastores remote status strings to AFET360 CdsRequestState."""
    s = raw_status.strip().lower()
    if s in {"accepted", "queued"}:
        return CdsRequestState.QUEUED
    if s in {"running", "in_progress"}:
        return CdsRequestState.RUNNING
    if s in {"successful", "completed", "available"}:
        return CdsRequestState.AVAILABLE
    if s in {"failed", "dismissed", "rejected"}:
        return CdsRequestState.RETRYABLE_FAILURE
    return CdsRequestState.QUEUED


def classify_cds_exception(exc: Exception) -> CdsRequestState:
    """Classify CDS client exceptions without conflating queue waits or transient errors with terminal failure."""
    msg = str(exc).lower()
    if (
        "401" in msg
        or "unauthorized" in msg
        or "authentication" in msg
        or "missing/incomplete configuration" in msg
    ):
        return CdsRequestState.AUTH_REQUIRED
    if "licence" in msg or "license" in msg or "terms" in msg or "403" in msg:
        return CdsRequestState.TERMS_REQUIRED
    if (
        "429" in msg
        or "rate" in msg
        or "502" in msg
        or "503" in msg
        or "504" in msg
        or "timeout" in msg
    ):
        return CdsRequestState.RETRYABLE_FAILURE
    if "400" in msg or "invalid request" in msg:
        return CdsRequestState.TERMINAL_FAILURE
    return CdsRequestState.RETRYABLE_FAILURE


class Era5AcquisitionRunner:
    """Stateful, resumable, single-concurrency CDS ERA5 acquisition engine.

    Supports:
    - plan, status, smoke-test, submit, resume, verify, export-manifest
    - Dry-run default (`approve_real_acquisition=False`)
    - Official `ecmwf.datastores` `get_remote(request_id)` recovery
    - Persistent transfer ledger inheriting MET-3 prior checkpoint
    - Atomic download -> verify -> commit with streaming SHA-256
    """

    def __init__(
        self,
        work_dir: Path,
        *,
        months_per_physical_request: int = 12,
        seed_met3_checkpoint: bool = True,
    ) -> None:
        self.work_dir = work_dir
        self.work_dir.mkdir(parents=True, exist_ok=True)
        self.state_path = work_dir / "era5_acquisition_state.json"
        self.ledger = PersistentTransferLedger(
            work_dir / "era5_transfer_ledger.json",
            seed_met3_checkpoint=seed_met3_checkpoint,
        )
        self.months_per_physical_request = months_per_physical_request
        self.smoke_records: dict[str, AcquisitionChunkRecord] = {}
        self.national_records: dict[str, AcquisitionChunkRecord] = {}
        self.smoke_requests: dict[str, CdsDailyStatisticsRequest] = {}
        self.national_requests: dict[str, CdsDailyStatisticsRequest] = {}
        self.logical_packages: list[LogicalAcquisitionPackage] = []
        self._init_or_load_state()

    def _init_or_load_state(self) -> None:
        smoke_plan = build_smoke_test_plan()
        for req, rec in smoke_plan:
            self.smoke_requests[rec.package_id] = req
            self.smoke_records[rec.package_id] = rec

        logical_pkgs, phys_plan = build_national_35yr_plan(
            months_per_physical_request=self.months_per_physical_request
        )
        self.logical_packages = logical_pkgs
        for req, rec in phys_plan:
            self.national_requests[rec.package_id] = req
            self.national_records[rec.package_id] = rec

        if self.state_path.exists():
            raw = json.loads(self.state_path.read_text(encoding="utf-8"))
            for k, v in raw.get("smoke_records", {}).items():
                if k in self.smoke_records:
                    self.smoke_records[k] = AcquisitionChunkRecord.model_validate(v)
            for k, v in raw.get("national_records", {}).items():
                if k in self.national_records:
                    self.national_records[k] = AcquisitionChunkRecord.model_validate(v)

        # Reconcile existing verified Tmax smoke file if present on disk
        tmax_rec = self.smoke_records["smoke_tmax_2024_07"]
        tmax_path = self.resolve_artifact_path(tmax_rec)
        if (
            tmax_path.exists()
            and tmax_path.stat().st_size == MET3_PRIOR_ERA5_SMOKE_BYTES
        ):
            sha = compute_file_sha256_streaming(tmax_path)
            if sha == MET3_VERIFIED_TMAX_SMOKE_SHA256:
                self.smoke_records["smoke_tmax_2024_07"] = tmax_rec.model_copy(
                    update={
                        "actual_bytes": MET3_PRIOR_ERA5_SMOKE_BYTES,
                        "actual_time_count": 31,
                        "sha256": sha,
                        "file_format": ArtifactFileFormat.NETCDF4_HDF5,
                        "request_state": CdsRequestState.VERIFIED_COMPLETE,
                        "verification_status": "VERIFIED_COMPLETE",
                    }
                )

    def save_state(self) -> None:
        payload = {
            "schema_version": "met3r.era5_acquisition_state.v1",
            "updated_at_utc": utc_now().isoformat(),
            "months_per_physical_request": self.months_per_physical_request,
            "logical_package_count": len(self.logical_packages),
            "physical_request_count": len(self.national_records),
            "smoke_passed_count": self.smoke_passed_count(),
            "smoke_gate_passed": self.smoke_gate_passed(),
            "smoke_records": {
                k: v.model_dump(mode="json") for k, v in self.smoke_records.items()
            },
            "national_records": {
                k: v.model_dump(mode="json") for k, v in self.national_records.items()
            },
        }
        atomic_write_bytes(
            self.state_path,
            json.dumps(payload, indent=2, sort_keys=True).encode("utf-8"),
        )

    def resolve_artifact_path(self, rec: AcquisitionChunkRecord) -> Path:
        rel = rec.relative_path or f"{rec.package_id}.nc"
        return self.work_dir / rel

    def smoke_passed_count(self) -> int:
        return sum(
            1
            for r in self.smoke_records.values()
            if r.verification_status == "VERIFIED_COMPLETE"
            and r.request_state == CdsRequestState.VERIFIED_COMPLETE
        )

    def smoke_gate_passed(self) -> bool:
        return self.smoke_passed_count() == len(self.smoke_records) == 3

    def active_inflight_records(self) -> list[AcquisitionChunkRecord]:
        active_states = {
            CdsRequestState.QUEUED,
            CdsRequestState.RUNNING,
            CdsRequestState.AVAILABLE,
            CdsRequestState.DOWNLOADING,
        }
        out: list[AcquisitionChunkRecord] = []
        for rec in list(self.smoke_records.values()) + list(
            self.national_records.values()
        ):
            if rec.request_state in active_states and rec.cds_request_id:
                out.append(rec)
        return out

    def status_summary(self) -> dict[str, Any]:
        nat_by_state: dict[str, int] = {}
        for r in self.national_records.values():
            nat_by_state[r.request_state.value] = (
                nat_by_state.get(r.request_state.value, 0) + 1
            )
        return {
            "dataset_id": CDS_ERA5_DAILY_DATASET_ID,
            "doi": CDS_ERA5_DAILY_DOI,
            "tls_verify_enforced": True,
            "max_concurrent_cds_requests": MAX_CONCURRENT_CDS_REQUESTS,
            "smoke_passed": self.smoke_passed_count(),
            "smoke_total": len(self.smoke_records),
            "smoke_gate_passed": self.smoke_gate_passed(),
            "smoke_details": {
                k: {
                    "state": v.request_state.value,
                    "verification_status": v.verification_status,
                    "cds_request_id": v.cds_request_id,
                    "actual_bytes": v.actual_bytes,
                    "sha256": v.sha256,
                }
                for k, v in self.smoke_records.items()
            },
            "national_logical_packages": len(self.logical_packages),
            "national_physical_requests": len(self.national_records),
            "national_by_state": nat_by_state,
            "active_inflight_count": len(self.active_inflight_records()),
            "transfer_budget": {
                "max_total_bytes": self.ledger.max_total_bytes,
                "max_era5_core_bytes": self.ledger.max_era5_core_bytes,
                "max_ghcn_bytes": self.ledger.max_ghcn_bytes,
                "used_total_bytes": self.ledger.total_bytes,
                "used_by_category": dict(self.ledger.bytes_by_category),
                "remaining_total_bytes": max(
                    0, self.ledger.max_total_bytes - self.ledger.total_bytes
                ),
                "remaining_era5_core_bytes": self.ledger.remaining_bytes("era5_core"),
            },
        }

    def _create_cds_client(self) -> Any:
        import cdsapi  # type: ignore[import-untyped]

        # TLS verification is ALWAYS True (never bypassed)
        return cdsapi.Client(verify=True, timeout=120, quiet=True)

    def recover_or_poll_request(
        self,
        rec: AcquisitionChunkRecord,
        req: CdsDailyStatisticsRequest,
        *,
        is_smoke: bool,
        approve_real_acquisition: bool = False,
        max_wait_seconds: float = 0.0,
        client: Any | None = None,
    ) -> AcquisitionChunkRecord:
        """Poll or recover an existing CDS request via official `ecmwf.datastores` `get_remote()`.

        Never guesses request IDs or uses undocumented endpoints.
        If `AVAILABLE` and `approve_real_acquisition=True`, performs atomic download -> verify -> commit.
        """
        if not rec.cds_request_id:
            return rec
        cds_client = client or self._create_cds_client()
        inner = getattr(cds_client, "client", None)
        if inner is None or not hasattr(inner, "get_remote"):
            return rec.model_copy(
                update={
                    "error_note": "Official client does not expose get_remote(request_id) recovery"
                }
            )

        deadline = time.monotonic() + max(0.0, max_wait_seconds)
        poll_delay = DEFAULT_POLL_INITIAL_SECONDS
        while True:
            try:
                remote = inner.get_remote(rec.cds_request_id)
                raw_status = str(getattr(remote, "status", "accepted"))
                mapped = map_cds_remote_status(raw_status)
                results_ready = bool(getattr(remote, "results_ready", False))
                if results_ready:
                    mapped = CdsRequestState.AVAILABLE
                rec = rec.model_copy(
                    update={"request_state": mapped, "error_note": None}
                )
            except Exception as exc:
                err_state = classify_cds_exception(exc)
                rec = rec.model_copy(
                    update={
                        "request_state": err_state,
                        "retry_count": rec.retry_count + 1,
                        "error_note": f"{type(exc).__name__}: {str(exc)[:300]}",
                    }
                )
                break

            if rec.request_state == CdsRequestState.AVAILABLE:
                if approve_real_acquisition:
                    rec = self._download_verify_commit(
                        remote, rec, req, is_smoke=is_smoke
                    )
                break
            if rec.request_state not in {
                CdsRequestState.QUEUED,
                CdsRequestState.RUNNING,
            }:
                break
            if time.monotonic() >= deadline:
                break
            time.sleep(min(poll_delay, max(1.0, deadline - time.monotonic())))
            poll_delay = min(
                DEFAULT_POLL_MAX_SECONDS, poll_delay * DEFAULT_POLL_BACKOFF_FACTOR
            )

        self._store_record(rec, is_smoke=is_smoke)
        self.save_state()
        return rec

    def _download_verify_commit(
        self,
        remote: Any,
        rec: AcquisitionChunkRecord,
        req: CdsDailyStatisticsRequest,
        *,
        is_smoke: bool,
    ) -> AcquisitionChunkRecord:
        """Stage download -> enforce transfer budget -> verify NetCDF/grid/dates -> atomic commit."""
        target = self.resolve_artifact_path(rec)
        target.parent.mkdir(parents=True, exist_ok=True)
        staged = target.parent / f".{target.name}.staging.tmp"
        rec = rec.model_copy(update={"request_state": CdsRequestState.DOWNLOADING})
        try:
            remote.download(str(staged))
            nbytes = staged.stat().st_size
            self.ledger.assert_within_budget("era5_core", nbytes)
            report = verify_era5_artifact_file(
                staged,
                expected_bbox_nwse=req.area_nwse,
                expected_dates=req.expected_dates(),
            )
            if not report.passed:
                self.ledger.record_event(
                    category="era5_core",
                    transfer_kind="FAILED_ATTEMPT",
                    bytes_transferred=nbytes,
                    package_id=rec.package_id,
                    cds_request_id=rec.cds_request_id,
                    sha256=report.sha256,
                    note=f"Verification failed: {report.error_note}",
                )
                staged.unlink(missing_ok=True)
                return rec.model_copy(
                    update={
                        "request_state": CdsRequestState.RETRYABLE_FAILURE,
                        "verification_status": "CORRUPT",
                        "error_note": report.error_note,
                    }
                )
            committed_bytes, committed_sha = atomic_commit_staged_file(staged, target)
            self.ledger.record_event(
                category="era5_core",
                transfer_kind="SMOKE" if is_smoke else "PRODUCTION",
                bytes_transferred=committed_bytes,
                package_id=rec.package_id,
                cds_request_id=rec.cds_request_id,
                sha256=committed_sha,
                note=f"Verified {report.file_format.value} {report.shape} {report.units}",
            )
            return rec.model_copy(
                update={
                    "request_state": CdsRequestState.VERIFIED_COMPLETE,
                    "verification_status": "VERIFIED_COMPLETE",
                    "actual_bytes": committed_bytes,
                    "actual_time_count": report.actual_date_count,
                    "sha256": committed_sha,
                    "file_format": report.file_format,
                    "retrieved_at_utc": utc_now(),
                    "error_note": None,
                }
            )
        except Exception as exc:
            if staged.exists():
                staged.unlink(missing_ok=True)
            err_state = classify_cds_exception(exc)
            return rec.model_copy(
                update={
                    "request_state": err_state,
                    "verification_status": "FAILED",
                    "retry_count": rec.retry_count + 1,
                    "error_note": f"{type(exc).__name__}: {str(exc)[:300]}",
                }
            )

    def submit_single_request(
        self,
        package_id: str,
        *,
        is_smoke: bool,
        approve_real_acquisition: bool = False,
        wait_seconds: float = 0.0,
        client: Any | None = None,
    ) -> dict[str, Any]:
        """Submit at most ONE CDS request (strictly single-concurrency; dry-run by default)."""
        store = self.smoke_records if is_smoke else self.national_records
        req_store = self.smoke_requests if is_smoke else self.national_requests
        if package_id not in store:
            raise KeyError(f"Unknown package_id: {package_id}")
        rec = store[package_id]
        req = req_store[package_id]

        if not is_smoke and not self.smoke_gate_passed():
            return {
                "action": "BLOCKED_SMOKE_GATE",
                "package_id": package_id,
                "smoke_passed": self.smoke_passed_count(),
                "message": "3/3 smoke tests MUST pass before national production acquisition",
            }

        target = self.resolve_artifact_path(rec)
        if verify_existing_chunk_for_resume(target, rec):
            return {
                "action": "SKIPPED_ALREADY_VERIFIED",
                "package_id": package_id,
                "sha256": rec.sha256,
            }

        if rec.cds_request_id and rec.request_state in {
            CdsRequestState.QUEUED,
            CdsRequestState.RUNNING,
            CdsRequestState.AVAILABLE,
        }:
            return {
                "action": "ALREADY_SUBMITTED_USE_RESUME",
                "package_id": package_id,
                "cds_request_id": rec.cds_request_id,
                "state": rec.request_state.value,
            }

        inflight = self.active_inflight_records()
        if len(inflight) >= MAX_CONCURRENT_CDS_REQUESTS:
            return {
                "action": "BLOCKED_SINGLE_CONCURRENCY",
                "package_id": package_id,
                "active_package_id": inflight[0].package_id,
                "active_cds_request_id": inflight[0].cds_request_id,
                "message": "Single concurrent CDS request policy: resume/complete active request first",
            }

        if not approve_real_acquisition:
            return {
                "action": "DRY_RUN",
                "package_id": package_id,
                "dataset_id": req.dataset_id,
                "payload": req.to_cds_payload(),
                "request_digest": req.request_digest(),
                "remaining_era5_bytes": self.ledger.remaining_bytes("era5_core"),
                "message": "Dry-run only. Pass approve_real_acquisition=True to submit to CDS.",
            }

        cds_client = client or self._create_cds_client()
        inner = getattr(cds_client, "client", None)
        if inner is None or not hasattr(inner, "submit"):
            raise RuntimeError("CDS client does not expose official submit() method")
        try:
            remote = inner.submit(req.dataset_id, req.to_cds_payload())
            req_id = str(getattr(remote, "request_id", ""))
            state = map_cds_remote_status(str(getattr(remote, "status", "accepted")))
            rec = rec.model_copy(
                update={
                    "cds_request_id": req_id or None,
                    "request_state": state,
                    "error_note": None,
                }
            )
            self._store_record(rec, is_smoke=is_smoke)
            self.save_state()
            if wait_seconds > 0 and rec.cds_request_id:
                rec = self.recover_or_poll_request(
                    rec,
                    req,
                    is_smoke=is_smoke,
                    approve_real_acquisition=True,
                    max_wait_seconds=wait_seconds,
                    client=cds_client,
                )
            return {
                "action": "SUBMITTED",
                "package_id": package_id,
                "cds_request_id": rec.cds_request_id,
                "state": rec.request_state.value,
                "verification_status": rec.verification_status,
            }
        except Exception as exc:
            err_state = classify_cds_exception(exc)
            rec = rec.model_copy(
                update={
                    "request_state": err_state,
                    "retry_count": rec.retry_count + 1,
                    "error_note": f"{type(exc).__name__}: {str(exc)[:300]}",
                }
            )
            self._store_record(rec, is_smoke=is_smoke)
            self.save_state()
            return {
                "action": "SUBMIT_ERROR",
                "package_id": package_id,
                "state": err_state.value,
                "error": rec.error_note,
            }

    def verify_all_local_artifacts(self) -> dict[str, Any]:
        """Verify all downloaded local smoke and national artifacts (streaming SHA-256 + grid + dates)."""
        results: list[dict[str, Any]] = []
        for is_smoke, store, req_store in (
            (True, self.smoke_records, self.smoke_requests),
            (False, self.national_records, self.national_requests),
        ):
            for pkg_id, rec in store.items():
                path = self.resolve_artifact_path(rec)
                if not path.exists():
                    continue
                req = req_store[pkg_id]
                rep = verify_era5_artifact_file(
                    path,
                    expected_bbox_nwse=req.area_nwse,
                    expected_dates=req.expected_dates(),
                )
                results.append(
                    {
                        "package_id": pkg_id,
                        "is_smoke": is_smoke,
                        "report": rep.model_dump(mode="json"),
                    }
                )
        passed = sum(1 for r in results if r["report"]["passed"])
        return {
            "checked_files": len(results),
            "passed_files": passed,
            "failed_files": len(results) - passed,
            "items": results,
        }

    def export_clean_manifest(self, output_path: Path | None = None) -> dict[str, Any]:
        """Export shareable manifest JSON without secrets or personal absolute paths."""
        manifest = {
            "schema_version": "met3r.era5_acquisition_manifest.v1",
            "exported_at_utc": utc_now().isoformat(),
            "status": self.status_summary(),
            "logical_packages_summary": {
                "total": len(self.logical_packages),
                "baseline_1991_2020": sum(
                    1
                    for p in self.logical_packages
                    if p.period_role == "BASELINE_1991_2020"
                ),
                "evaluation_2021_2025": sum(
                    1
                    for p in self.logical_packages
                    if p.period_role == "EVALUATION_2021_2025"
                ),
                "months_per_physical_request": self.months_per_physical_request,
            },
            "smoke_records": [
                r.model_dump(mode="json") for r in self.smoke_records.values()
            ],
            "national_records_completed": [
                r.model_dump(mode="json")
                for r in self.national_records.values()
                if r.verification_status == "VERIFIED_COMPLETE"
            ],
        }
        if output_path is not None:
            atomic_write_bytes(
                output_path,
                json.dumps(manifest, indent=2, sort_keys=True).encode("utf-8"),
            )
        return manifest

    def _store_record(self, rec: AcquisitionChunkRecord, *, is_smoke: bool) -> None:
        if is_smoke:
            self.smoke_records[rec.package_id] = rec
        else:
            self.national_records[rec.package_id] = rec


def utc_now() -> datetime:
    return datetime.now(UTC)
