from enum import StrEnum
from typing import Annotated, Self
from uuid import UUID

from pydantic import Field, StrictInt, HttpUrl, model_validator

from .common import (
    Contract,
    DataAvailability,
    DataOrigin,
    Digest,
    PositiveMeasure,
    Reference,
    Text,
    UTC_TIME_ADAPTER,
    UtcTime,
    VerificationStatus,
)


class AvailabilityEvidence(StrEnum):
    VERIFIED_SOURCE_METADATA = "VERIFIED_SOURCE_METADATA"
    VERIFIED_ARCHIVE_METADATA = "VERIFIED_ARCHIVE_METADATA"
    DOCUMENTED_PROVIDER_POLICY = "DOCUMENTED_PROVIDER_POLICY"
    ESTIMATED = "ESTIMATED"
    UNKNOWN = "UNKNOWN"


VERIFIED_EVIDENCE = frozenset({
    AvailabilityEvidence.VERIFIED_SOURCE_METADATA,
    AvailabilityEvidence.VERIFIED_ARCHIVE_METADATA,
})
STRICT_ORIGINS = frozenset({DataOrigin.OBSERVED, DataOrigin.FORECAST})


class ForecastAvailability(Contract):
    published_at: UtcTime | None = None
    available_at: UtcTime | None = None
    availability: DataAvailability = DataAvailability.UNKNOWN
    evidence: AvailabilityEvidence = AvailabilityEvidence.UNKNOWN
    evidence_ref: Reference | None = None

    @model_validator(mode="after")
    def requires_proof(self) -> Self:
        if self.evidence in VERIFIED_EVIDENCE and (
            self.available_at is None or self.evidence_ref is None
        ):
            raise ValueError("Verified availability requires a timestamp and proof reference")
        return self


class DataSource(Contract):
    id: UUID
    key: Text
    name: Text
    provider: Text
    documentation_url: HttpUrl
    retrieval_method: Text
    status: DataAvailability = DataAvailability.UNKNOWN
    verification: VerificationStatus = VerificationStatus.UNVERIFIED
    last_verified_at: UtcTime | None = None


class SourceDataset(Contract):
    id: UUID
    source_id: UUID
    identifier: Text
    version: Text
    product_type: Text
    license_ref: Reference | None = None
    attribution: Reference | None = None
    native_spatial_resolution: PositiveMeasure | None = None
    spatial_unit: Text | None = None
    native_temporal_seconds: Annotated[StrictInt, Field(gt=0)] | None = None

    @model_validator(mode="after")
    def resolution_unit(self) -> Self:
        if (self.native_spatial_resolution is None) != (self.spatial_unit is None):
            raise ValueError("Spatial resolution and unit must be provided together")
        return self


class SourceRevision(Contract):
    id: UUID
    dataset_id: UUID
    external_id: Text
    revision: Annotated[StrictInt, Field(ge=1)]
    origin: DataOrigin
    checksum: Digest
    artifact_ref: Reference | None = None
    availability: ForecastAvailability
    ingested_at: UtcTime | None = None


class IngestionRecord(Contract):
    id: UUID
    source_revision_id: UUID
    retrieved_at: UtcTime
    retrieval_ref: Reference


class ProvenanceRecord(Contract):
    id: UUID
    source_revision_id: UUID
    processing_step: Text
    software_version: Text
    config_hash: Digest
    input_checksum: Digest
    created_at: UtcTime
    parent_ids: Annotated[tuple[UUID, ...], Field(max_length=32)] = ()

    @model_validator(mode="after")
    def distinct_parents(self) -> Self:
        if self.id in self.parent_ids or len(set(self.parent_ids)) != len(self.parent_ids):
            raise ValueError("Provenance requires distinct parent IDs without a self-edge")
        return self


def forecast_time_eligible(
    availability: ForecastAvailability, origin: DataOrigin, issue: UtcTime
) -> bool:
    issue = UTC_TIME_ADAPTER.validate_python(issue)
    return (
        origin in STRICT_ORIGINS
        and availability.availability == DataAvailability.AVAILABLE
        and availability.evidence in VERIFIED_EVIDENCE
        and availability.evidence_ref is not None
        and availability.available_at is not None
        and availability.available_at <= issue
        and (availability.published_at is None or availability.published_at <= issue)
    )
