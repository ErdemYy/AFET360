from enum import StrEnum
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import Field, StrictInt, model_validator

from .common import (
    Contract,
    DataOrigin,
    DataQualityAssessment,
    Fraction,
    HazardType,
    Reference,
    ScientificNumber,
    Text,
    TimeWindow,
    UtcTime,
    VerificationStatus,
)
from .spatial import Footprint, GeoPoint


class ObservationLabel(StrEnum):
    POSITIVE = "POSITIVE"
    OBSERVED_NEGATIVE = "OBSERVED_NEGATIVE"
    UNKNOWN = "UNKNOWN"
    INSUFFICIENT_OBSERVATION = "INSUFFICIENT_OBSERVATION"
    EXCLUDED_NON_WILDFIRE_SOURCE = "EXCLUDED_NON_WILDFIRE_SOURCE"


class CoverageStatus(StrEnum):
    SUFFICIENT = "SUFFICIENT"
    UNKNOWN = "UNKNOWN"
    NO_OPPORTUNITY = "NO_OPPORTUNITY"
    INSUFFICIENT = "INSUFFICIENT"


class ActiveFireDetection(Contract):
    satellite: Text | None = None
    sensor: Text | None = None
    confidence_code: Text | None = None
    confidence_scale: Text | None = None
    fire_radiative_power_mw: Annotated[ScientificNumber, Field(ge=0)] | None = None
    brightness_temperature_k: Annotated[ScientificNumber, Field(gt=0)] | None = None

    @model_validator(mode="after")
    def confidence_has_scale(self) -> Self:
        if self.confidence_code is not None and self.confidence_scale is None:
            raise ValueError("A confidence code requires its product-specific scale")
        return self


class Observation(Contract):
    id: UUID
    source_revision_id: UUID
    provenance_id: UUID
    external_id: Text
    origin: Literal[DataOrigin.OBSERVED, DataOrigin.SYNTHETIC]
    observed_at: UtcTime
    location: GeoPoint
    kind: Literal["GENERIC", "ACTIVE_FIRE"]
    quality: DataQualityAssessment
    fire: ActiveFireDetection | None = None

    @model_validator(mode="after")
    def fire_metadata(self) -> Self:
        if (self.kind == "ACTIVE_FIRE") != (self.fire is not None):
            raise ValueError("Active-fire metadata only belongs to active-fire observations")
        return self


class HazardEvent(Contract):
    id: UUID
    hazard_type: HazardType
    source_revision_id: UUID
    verification: VerificationStatus
    occurred_at: UtcTime | None = None
    first_observed_at: UtcTime | None = None
    observation_id: UUID | None = None
    footprint: Footprint | None = None


class EventCluster(Contract):
    id: UUID
    protocol_version: Text
    first_observed_at: UtcTime
    observation_ids: Annotated[tuple[UUID, ...], Field(min_length=1)]


class ObservationCoverage(TimeWindow):
    id: UUID
    source_revision_id: UUID
    provenance_id: UUID
    spatial_cell_id: UUID
    status: CoverageStatus
    label: ObservationLabel = ObservationLabel.UNKNOWN
    labeling_protocol_version: Text
    evidence_ref: Reference | None = None
    valid_fraction: Fraction | None = None
    cloud_fraction: Fraction | None = None
    detection_count: Annotated[StrictInt, Field(ge=0)] | None = None
    satellite: Text | None = None
    sensor: Text | None = None
    geometry: Footprint | None = None

    @model_validator(mode="after")
    def validate_label(self) -> Self:
        if self.status in {CoverageStatus.UNKNOWN, CoverageStatus.NO_OPPORTUNITY} and (
            self.valid_fraction is not None or self.detection_count is not None
        ):
            raise ValueError("Unknown or absent observation opportunities cannot carry counts")
        if self.status == CoverageStatus.SUFFICIENT and not self.evidence_ref:
            raise ValueError("Sufficient coverage requires observation evidence")
        if self.label == ObservationLabel.OBSERVED_NEGATIVE and not (
            self.status == CoverageStatus.SUFFICIENT
            and self.valid_fraction is not None and self.valid_fraction > 0
            and self.detection_count == 0
        ):
            raise ValueError("Negative labels require verified coverage and zero detections")
        if self.label == ObservationLabel.POSITIVE and not (
            self.evidence_ref is not None
            and self.detection_count is not None and self.detection_count > 0
        ):
            raise ValueError("Positive labels require evidence and a detection")
        if self.label == ObservationLabel.EXCLUDED_NON_WILDFIRE_SOURCE and not self.evidence_ref:
            raise ValueError("Exclusion requires evidence")
        return self
