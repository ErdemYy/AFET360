from dataclasses import dataclass
from datetime import UTC, date as Date, datetime
from enum import StrEnum
from hashlib import sha256
import json
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from .firms_catalog import BboxId, FirmsSourceId


class JobState(StrEnum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    RETRY_WAIT = "RETRY_WAIT"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class JobType(StrEnum):
    SYNTHETIC_PROBE = "SYNTHETIC_PROBE"
    OPEN_METEO_FORECAST = "OPEN_METEO_FORECAST"
    NASA_FIRMS_INGESTION = "NASA_FIRMS_INGESTION"
    EARTHQUAKE_PILOT = "EARTHQUAKE_PILOT"
    HISTORICAL_PILOT = "HISTORICAL_PILOT"


class ErrorClass(StrEnum):
    TRANSIENT = "TRANSIENT"
    PERMANENT = "PERMANENT"
    RATE_LIMITED = "RATE_LIMITED"
    TIMEOUT = "TIMEOUT"
    CONFIGURATION_ERROR = "CONFIGURATION_ERROR"
    VALIDATION_ERROR = "VALIDATION_ERROR"
    CANCELLED = "CANCELLED"
    UNKNOWN = "UNKNOWN"


ERROR_SUMMARIES = {
    ErrorClass.TRANSIENT: "Temporary handler failure",
    ErrorClass.PERMANENT: "Permanent handler failure",
    ErrorClass.RATE_LIMITED: "Provider rate limit",
    ErrorClass.TIMEOUT: "Job execution timed out",
    ErrorClass.CONFIGURATION_ERROR: "Job configuration unavailable",
    ErrorClass.VALIDATION_ERROR: "Invalid job payload",
    ErrorClass.CANCELLED: "Job cancelled",
    ErrorClass.UNKNOWN: "Unhandled job failure",
}

RETRYABLE = {ErrorClass.TRANSIENT, ErrorClass.RATE_LIMITED, ErrorClass.TIMEOUT}


class JobError(Exception):
    def __init__(self, category: ErrorClass, retry_after: int = 0) -> None:
        super().__init__(ERROR_SUMMARIES[category])
        self.category = category
        self.retry_after = max(0, min(86_400, retry_after))


class IdempotencyConflict(ValueError):
    """The key was previously used for a different job specification."""


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)


class SyntheticPayload(Contract):
    scenario: Literal["success", "transient", "permanent", "timeout", "rate_limited", "wait"] = "success"
    delay_ms: Annotated[int, Field(strict=True, ge=0, le=30_000)] = 0


LocationId = Literal["mugla-central", "mugla-coast", "mugla-inland"]


class WeatherPayload(Contract):
    location_id: LocationId
    retain_raw: Annotated[bool, Field(strict=True)] = False


class FirmsPayload(Contract):
    source_id: FirmsSourceId
    bbox_id: BboxId = "mugla-pilot-bbox"
    day_range: Annotated[int, Field(strict=True, ge=1, le=5)] = 1
    date: Date | None = None
    retain_raw: Annotated[bool, Field(strict=True)] = False


class EarthquakePayload(Contract):
    catalog: Literal["usgs"]


HistoricalPlan = Literal["firms-marmaris-standard", "mugla-historical-forecast", "mugla-era5-reanalysis"]


class HistoricalPayload(Contract):
    plan_id: HistoricalPlan


JobKey = Annotated[str, Field(min_length=1, max_length=96, pattern=r"^[a-zA-Z0-9_.:-]+$")]


class JobRequest(Contract):
    kind: JobType = JobType.SYNTHETIC_PROBE
    payload: SyntheticPayload | WeatherPayload | FirmsPayload | EarthquakePayload | HistoricalPayload
    payload_version: Literal[1] = 1
    key: JobKey
    priority: Annotated[int, Field(ge=-20, le=20)] = 0
    max_attempts: Annotated[int, Field(ge=1, le=8)] = 3
    timeout_seconds: Annotated[int, Field(ge=1, le=120)] = 10
    available_at: AwareDatetime | None = None

    @model_validator(mode="after")
    def match_kind(self) -> Self:
        expected = {
            JobType.SYNTHETIC_PROBE: SyntheticPayload,
            JobType.OPEN_METEO_FORECAST: WeatherPayload,
            JobType.NASA_FIRMS_INGESTION: FirmsPayload,
            JobType.EARTHQUAKE_PILOT: EarthquakePayload,
            JobType.HISTORICAL_PILOT: HistoricalPayload,
        }[self.kind]
        if not isinstance(self.payload, expected):
            raise ValueError("Job kind and payload do not match")
        return self

    def digest(self) -> str:
        request = self.model_dump(mode="json", exclude={"key", "available_at"})
        request["delay_until"] = self.available_at.astimezone(UTC).isoformat() if self.available_at else None
        return sha256(json.dumps(request, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


@dataclass(frozen=True)
class JobExecutionContext:
    job_id: UUID
    worker_id: UUID
    lease_token: UUID
    correlation_id: UUID
    attempt: int
    started_at: datetime
    timeout_seconds: int


def retry_delay(attempt: int, random_fraction: float, retry_after: int = 0) -> float:
    base = float(2 ** min(max(attempt - 1, 0), 6))
    jittered = base * (1.0 + 0.25 * min(max(random_fraction, 0.0), 1.0))
    return min(60.0, max(jittered, retry_after))
