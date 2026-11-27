"""Idempotent, immutable persistence for EQ-1 multi-source earthquake records."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from uuid import UUID, uuid4, uuid5

from sqlalchemy import Connection, func, select
from sqlalchemy.orm import Session

from afet360_api.science.common import (
    DataOrigin,
    DataQualityAssessment,
    ValidationStatus,
)
from afet360_api.science.earthquake_models import (
    earthquake_acquisition_runs,
    earthquake_provider_records,
)
from afet360_api.science.models import RevisionRow
from afet360_api.science.observations import Observation
from afet360_api.science.repository import ScientificRepository
from afet360_api.science.sources import (
    ForecastAvailability,
    ProvenanceRecord,
    SourceRevision,
)

from .contracts import (
    EMSC_DATASET_ID,
    ISC_DATASET_ID,
    USGS_DATASET_ID,
    EarthquakeProviderRecord,
)
from .emsc import EMSC_PARSER_VERSION
from .isc import ISC_PARSER_VERSION, may_persist_isc
from .usgs import USGS_PARSER_VERSION, ProviderFetchBatch, may_persist_usgs

DATASET_BY_PROVIDER: dict[str, UUID] = {
    "usgs": USGS_DATASET_ID,
    "emsc": EMSC_DATASET_ID,
    "isc": ISC_DATASET_ID,
}

PARSER_BY_PROVIDER: dict[str, str] = {
    "usgs": USGS_PARSER_VERSION,
    "emsc": EMSC_PARSER_VERSION,
    "isc": ISC_PARSER_VERSION,
}


def may_persist_record(record: EarthquakeProviderRecord) -> bool:
    """Fail-closed per-provider license gate before database persistence."""
    if record.provider == "usgs":
        return may_persist_usgs(record)
    if record.provider == "emsc":
        return record.product_id == "emsc-seismicportal-fdsn-v1"
    if record.provider == "isc":
        return may_persist_isc(record.product_id)
    return False


@dataclass(frozen=True)
class PersistenceSummary:
    acquisition_run_id: UUID
    provider: str
    inserted_revisions: int
    replayed_duplicates: int
    skipped_unauthorized: int
    revision_ids: tuple[UUID, ...]


def persist_provider_batch(
    connection: Connection,
    batch: ProviderFetchBatch,
    *,
    aoi_code: str | None,
    window_start: datetime,
    window_end: datetime,
    cutoff_at: datetime,
) -> PersistenceSummary:
    """Persist authorized provider records with deterministic UUIDv5 revisioning.

    - Reuses science.source_revisions, science.provenance_records, science.observations.
    - Preserves prior revisions when provider content changes.
    - Skips exact duplicate content on replay (idempotent).
    - Does NOT bulk-merge multi-source records into canonical events (EQ-2 scope).
    """
    dataset_id = DATASET_BY_PROVIDER.get(batch.provider)
    parser = PARSER_BY_PROVIDER.get(batch.provider)
    if dataset_id is None or parser is None:
        raise ValueError(f"Unsupported persistence provider: {batch.provider!r}")

    run_id = uuid4()
    first_resp = batch.responses[0] if batch.responses else None
    retrieved_at = first_resp.retrieved_at if first_resp else cutoff_at
    http_status = first_resp.status_code if first_resp else 204
    total_bytes = sum(len(r.body) for r in batch.responses)
    combined_raw_sha256 = sha256(
        "\n".join(r.raw_sha256 for r in batch.responses).encode("utf-8")
    ).hexdigest()
    combined_req_sha256 = sha256(
        "\n".join(r.request_sha256 for r in batch.responses).encode("utf-8")
    ).hexdigest()
    first_rec = batch.records[0] if batch.records else None
    license_ref = (
        first_rec.license_ref if first_rec else "https://example.invalid/empty"
    )
    attribution = first_rec.attribution if first_rec else batch.provider.upper()

    inserted = 0
    replayed = 0
    unauthorized = 0
    rev_ids: list[UUID] = []

    connection.execute(
        earthquake_acquisition_runs.insert().values(
            id=run_id,
            provider=batch.provider,
            product_id=batch.product_id,
            aoi_key=aoi_code,
            window_start=window_start,
            window_end=window_end,
            cutoff_at=cutoff_at,
            retrieved_at=retrieved_at,
            http_status=http_status,
            downloaded_count=batch.downloaded_count,
            valid_count=len(batch.records),
            invalid_count=batch.invalid_count,
            response_bytes=total_bytes,
            raw_sha256=combined_raw_sha256,
            normalized_sha256=batch.normalized_sha256,
            request_sha256=combined_req_sha256,
            license_ref=license_ref,
            attribution=attribution,
            automatic_collection_enabled=False,
            details={"page_count": len(batch.responses)},
        )
    )

    with Session(bind=connection) as session:
        repository = ScientificRepository(session)
        for rec in sorted(batch.records, key=lambda r: r.provider_event_id):
            if not may_persist_record(rec):
                unauthorized += 1
                continue
            event_namespace = uuid5(dataset_id, rec.provider_event_id)
            checksum = rec.content_checksum
            revision_id = uuid5(event_namespace, f"{parser}:{checksum}")
            lock_key = int.from_bytes(
                event_namespace.bytes[:8], byteorder="big", signed=True
            )
            session.execute(select(func.pg_advisory_xact_lock(lock_key)))
            if session.get(RevisionRow, revision_id) is not None:
                replayed += 1
                rev_ids.append(revision_id)
                continue

            prior = session.scalar(
                select(func.max(RevisionRow.revision)).where(
                    RevisionRow.dataset_id == dataset_id,
                    RevisionRow.external_id == rec.provider_event_id,
                )
            )
            revision_num = (prior or 0) + 1
            provenance_id = uuid5(revision_id, "eq1-normalized")
            observation_id = uuid5(revision_id, "eq1-observation")

            repository.add_revision(
                SourceRevision(
                    id=revision_id,
                    dataset_id=dataset_id,
                    external_id=rec.provider_event_id,
                    revision=revision_num,
                    origin=DataOrigin.OBSERVED,
                    checksum=checksum,
                    availability=ForecastAvailability(),
                    ingested_at=rec.retrieved_at,
                )
            )
            repository.add_provenance(
                ProvenanceRecord(
                    id=provenance_id,
                    source_revision_id=revision_id,
                    processing_step=f"{batch.provider.upper()}_EQ1_NORMALIZATION",
                    software_version=parser,
                    config_hash=combined_req_sha256,
                    input_checksum=combined_raw_sha256,
                    created_at=rec.retrieved_at,
                )
            )
            repository.add_observation(
                Observation(
                    id=observation_id,
                    source_revision_id=revision_id,
                    provenance_id=provenance_id,
                    external_id=rec.provider_event_id,
                    origin=DataOrigin.OBSERVED,
                    observed_at=rec.origin_time,
                    location=rec.location,
                    kind="GENERIC",
                    quality=DataQualityAssessment(
                        version=parser,
                        status=ValidationStatus.VALID,
                        limitations=("AS_OF_UNKNOWN", "UNRECONCILED_PROVIDER_RECORD"),
                    ),
                )
            )
            session.execute(
                earthquake_provider_records.insert().values(
                    provider_revision_id=revision_id,
                    source_revision_id=revision_id,
                    provenance_id=provenance_id,
                    observation_id=observation_id,
                    acquisition_run_id=run_id,
                    provider=rec.provider,
                    product_id=rec.product_id,
                    provider_event_id=rec.provider_event_id,
                    canonical_event_id=None,
                    origin_time=rec.origin_time,
                    latitude=rec.latitude,
                    longitude=rec.longitude,
                    depth_km=rec.depth_km,
                    depth_fixed=rec.depth_fixed,
                    magnitude=rec.magnitude,
                    magnitude_type=rec.magnitude_type,
                    magnitude_uncertainty=rec.magnitude_uncertainty,
                    horizontal_uncertainty_km=rec.horizontal_uncertainty_km,
                    vertical_uncertainty_km=rec.vertical_uncertainty_km,
                    origin_time_uncertainty_s=rec.origin_time_uncertainty_s,
                    event_type=rec.event_type,
                    review_status=rec.review_status.value,
                    station_count=rec.station_count,
                    azimuthal_gap_deg=rec.azimuthal_gap_deg,
                    rms_residual_s=rec.rms_residual_s,
                    source_agency=rec.source_agency,
                    place=rec.place,
                    published_at=rec.published_at,
                    updated_at=rec.updated_at,
                    retrieved_at=rec.retrieved_at,
                    license_ref=rec.license_ref,
                    attribution=rec.attribution,
                    rights_status=rec.rights_status.value,
                    as_of_eligible=False,
                    alternative_origins_count=rec.alternative_origins_count,
                    alternative_magnitudes=[
                        m.model_dump(mode="json") for m in rec.alternative_magnitudes
                    ],
                    raw_payload=rec.raw_payload,
                    content_sha256=checksum,
                )
            )
            inserted += 1
            rev_ids.append(revision_id)

    return PersistenceSummary(
        acquisition_run_id=run_id,
        provider=batch.provider,
        inserted_revisions=inserted,
        replayed_duplicates=replayed,
        skipped_unauthorized=unauthorized,
        revision_ids=tuple(rev_ids),
    )
