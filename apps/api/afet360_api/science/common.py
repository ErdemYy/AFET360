from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated, Any, Self

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    FiniteFloat,
    StrictInt,
    TypeAdapter,
    model_validator,
)


def reject_epoch(value: Any) -> Any:
    if not isinstance(value, datetime) and (
        not isinstance(value, str) or "T" not in value
    ):
        raise ValueError("Supply a timezone-aware ISO 8601 datetime")
    return value


def normalize_utc(value: datetime) -> datetime:
    return value.astimezone(UTC)


UtcTime = Annotated[
    AwareDatetime, BeforeValidator(reject_epoch), AfterValidator(normalize_utc)
]
UTC_TIME_ADAPTER = TypeAdapter(UtcTime)
Text = Annotated[str, Field(min_length=1, max_length=256)]
Reference = Annotated[str, Field(min_length=1, max_length=1024)]
Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
ScientificNumber = Annotated[FiniteFloat, Field(strict=True)]
Fraction = Annotated[ScientificNumber, Field(ge=0, le=1)]
PositiveMeasure = Annotated[ScientificNumber, Field(gt=0)]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, str_strip_whitespace=True, hide_input_in_errors=True)


class HazardType(StrEnum):
    WILDFIRE = "WILDFIRE"
    EARTHQUAKE = "EARTHQUAKE"
    FLOOD = "FLOOD"
    LANDSLIDE = "LANDSLIDE"
    WEATHER = "WEATHER"
    DROUGHT = "DROUGHT"
    STORM = "STORM"
    EXTREME_HEAT = "EXTREME_HEAT"
    FROST = "FROST"
    AVALANCHE = "AVALANCHE"
    TSUNAMI = "TSUNAMI"


class DataOrigin(StrEnum):
    OBSERVED = "OBSERVED"
    FORECAST = "FORECAST"
    REANALYSIS = "REANALYSIS"
    DERIVED = "DERIVED"
    SIMULATED = "SIMULATED"
    SYNTHETIC = "SYNTHETIC"


class DataAvailability(StrEnum):
    AVAILABLE = "AVAILABLE"
    UNAVAILABLE = "UNAVAILABLE"
    UNKNOWN = "UNKNOWN"
    STALE = "STALE"
    PARTIAL = "PARTIAL"


class ValidationStatus(StrEnum):
    VALID = "VALID"
    STALE = "STALE"
    PARTIAL = "PARTIAL"
    QUARANTINED = "QUARANTINED"
    UNKNOWN = "UNKNOWN"


class VerificationStatus(StrEnum):
    VERIFIED = "VERIFIED"
    UNVERIFIED = "UNVERIFIED"
    REJECTED = "REJECTED"


class EvidenceClassification(StrEnum):
    OBSERVATION = "OBSERVATION"
    OFFICIAL_ALERT = "OFFICIAL_ALERT"
    RESEARCH_PREDICTION = "RESEARCH_PREDICTION"
    RESEARCH_ADVISORY = "RESEARCH_ADVISORY"
    SIMULATION_OUTPUT = "SIMULATION_OUTPUT"


class TimeWindow(Contract):
    valid_from: UtcTime
    valid_to: UtcTime

    @model_validator(mode="after")
    def ordered(self) -> Self:
        if self.valid_to <= self.valid_from:
            raise ValueError("The half-open interval requires valid_from < valid_to")
        return self


class DataQualityAssessment(Contract):
    version: Text
    status: ValidationStatus
    source_verification: VerificationStatus = VerificationStatus.UNVERIFIED
    freshness_seconds: Annotated[StrictInt, Field(ge=0)] | None = None
    completeness: Fraction | None = None
    coverage: Fraction | None = None
    missing_fields: tuple[Text, ...] = ()
    warnings: tuple[Text, ...] = ()
    limitations: tuple[Text, ...] = ()
