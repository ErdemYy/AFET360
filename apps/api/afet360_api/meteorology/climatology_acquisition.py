"""MET-3 Controlled Acquisition Infrastructure for CDS ERA5 Daily Statistics & Extended GHCN-Daily.

Enforces:
- Strict 1.25 GiB total new external transfer budget (1.0 GiB ERA5 core, 150 MiB GHCN, remainder probes).
- TLS verification ALWAYS enabled.
- Chunked acquisition with atomic file writes, SHA-256 verification, and idempotent resume/recovery.
- Native 0.25° ERA5 grid alignment validation (rectangular bbox cells vs 1,467 Türkiye intersecting cells).
- No unauthorized bulk downloads; zero secret/credential leakage.
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Literal, Self

from pydantic import Field, FiniteFloat, StrictInt, model_validator

from afet360_api.science.common import Contract, Text, UtcTime

CDS_ERA5_DAILY_DATASET_ID = "derived-era5-single-levels-daily-statistics"
CDS_ERA5_DAILY_DOI = "10.24381/cds.4991cf48"
CDS_ERA5_DAILY_URL = "https://cds.climate.copernicus.eu/datasets/derived-era5-single-levels-daily-statistics"

# Türkiye ERA5 native 0.25° bounding box [North, West, South, East]
TURKIYE_ERA5_BBOX_NWSE: tuple[float, float, float, float] = (42.25, 25.5, 35.75, 45.0)
TURKIYE_ERA5_BBOX_CELL_COUNT = 27 * 79  # 2,133 rectangular bbox cells
TURKIYE_ERA5_INTERSECTING_CELL_COUNT = 1467

# Budget caps (bytes)
MET3_MAX_TOTAL_BYTES = int(1.25 * 1024 * 1024 * 1024)  # 1.25 GiB
MET3_MAX_ERA5_CORE_BYTES = 1024 * 1024 * 1024  # 1.0 GiB
MET3_MAX_GHCN_BYTES = 150 * 1024 * 1024  # 150 MiB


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
    actual_bytes: Annotated[StrictInt, Field(ge=0)] = 0
    sha256: Text | None = None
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


class Met3TransferBudgetTracker:
    """Enforces MET-3 1.25 GiB total, 1.0 GiB ERA5 core, and 150 MiB GHCN caps."""

    def __init__(
        self,
        max_total_bytes: int = MET3_MAX_TOTAL_BYTES,
        max_era5_core_bytes: int = MET3_MAX_ERA5_CORE_BYTES,
        max_ghcn_bytes: int = MET3_MAX_GHCN_BYTES,
    ) -> None:
        self.max_total_bytes = max_total_bytes
        self.max_era5_core_bytes = max_era5_core_bytes
        self.max_ghcn_bytes = max_ghcn_bytes
        self.bytes_by_category: dict[str, int] = {
            "era5_core": 0,
            "ghcn_extended": 0,
            "metadata_probes": 0,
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


def atomic_write_bytes(target_path: Path, payload: bytes) -> str:
    """Write bytes atomically via temp file + os.replace and return SHA-256 hex digest."""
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


def verify_existing_chunk_for_resume(
    file_path: Path, record: AcquisitionChunkRecord
) -> bool:
    """Return True iff file exists, matches recorded byte size & SHA-256, and record is VERIFIED_COMPLETE."""
    if record.verification_status != "VERIFIED_COMPLETE" or not record.sha256:
        return False
    if not file_path.exists():
        return False
    if file_path.stat().st_size != record.actual_bytes:
        return False
    digest = hashlib.sha256(file_path.read_bytes()).hexdigest()
    return digest == record.sha256


def validate_native_era5_grid_alignment(
    latitudes: list[float],
    longitudes: list[float],
    *,
    expected_step_deg: float = 0.25,
    tolerance: float = 1e-6,
) -> tuple[bool, str]:
    """Validate that CDS NetCDF coordinates strictly align to the 0.25° native ERA5 grid (no silent nearest-cell mapping)."""
    if len(latitudes) < 2 or len(longitudes) < 2:
        return False, "Grid must have at least 2 latitude and 2 longitude points"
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
    lat_diffs = [
        abs(latitudes[i + 1] - latitudes[i]) for i in range(len(latitudes) - 1)
    ]
    lon_diffs = [
        abs(longitudes[i + 1] - longitudes[i]) for i in range(len(longitudes) - 1)
    ]
    if any(abs(d - expected_step_deg) > tolerance for d in lat_diffs):
        return False, "Non-uniform latitude spacing detected"
    if any(abs(d - expected_step_deg) > tolerance for d in lon_diffs):
        return False, "Non-uniform longitude spacing detected"
    return True, (
        f"Verified native {expected_step_deg}° grid alignment: "
        f"{len(latitudes)}x{len(longitudes)}={len(latitudes) * len(longitudes)} bbox cells"
    )


def utc_now() -> datetime:
    return datetime.now(UTC)
