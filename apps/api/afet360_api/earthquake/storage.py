"""Idempotent, immutable persistence for EQ-1 multi-source earthquake records."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
import json
from typing import Any
from uuid import UUID, uuid4, uuid5

from sqlalchemy import Connection, func, select, text
from sqlalchemy.orm import Session

from afet360_api.science.common import (
    DataOrigin,
    DataQualityAssessment,
    ValidationStatus,
)
from afet360_api.science.earthquake_models import (
    canonical_earthquake_events,
    earthquake_acquisition_runs,
    earthquake_ambiguous_reviews,
    earthquake_analysis_runs,
    earthquake_completeness_estimates,
    earthquake_fault_datasets,
    earthquake_fault_geometry_revisions,
    earthquake_fault_proximity_results,
    earthquake_gr_estimates,
    earthquake_match_evidence,
    earthquake_provider_records,
    earthquake_reconciliation_runs,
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


def persist_reconciliation_result(
    connection: Connection,
    result: Any,
    *,
    provenance_ref: str = "eq2-reconciliation-v1",
) -> dict[str, Any]:
    """Persist an immutable EQ-2 reconciliation run idempotently (skips if run_id exists)."""
    from uuid import NAMESPACE_URL

    summary = result.summary
    existing = connection.execute(
        select(earthquake_reconciliation_runs.c.id).where(
            earthquake_reconciliation_runs.c.id == summary.run_id
        )
    ).first()
    if existing is not None:
        return {"run_id": str(summary.run_id), "replayed": True}

    connection.execute(
        earthquake_reconciliation_runs.insert().values(
            id=summary.run_id,
            algorithm_version=summary.algorithm_version,
            source_preference_version=summary.source_preference_version,
            snapshot_label=summary.snapshot_label,
            thresholds=summary.thresholds.model_dump(mode="json"),
            input_record_count=summary.input_record_count,
            candidate_pair_count=summary.candidate_pair_count,
            confirmed_match_pairs=summary.confirmed_match_pairs,
            probable_match_pairs=summary.probable_match_pairs,
            ambiguous_pair_count=summary.ambiguous_pair_count,
            distinct_pair_count=summary.distinct_pair_count,
            same_provider_revision_pairs=summary.same_provider_revision_pairs,
            canonical_event_count=summary.canonical_event_count,
            multi_source_canonical_count=summary.multi_source_canonical_count,
            single_source_canonical_count=summary.single_source_canonical_count,
            matched_provider_records=summary.matched_provider_records,
            unmatched_provider_records=summary.unmatched_provider_records,
            input_checksum=summary.input_checksum,
            output_checksum=summary.output_checksum,
            provenance_ref=provenance_ref,
            created_at=summary.created_at,
        )
    )

    if result.canonical_events:
        connection.execute(
            canonical_earthquake_events.insert(),
            [
                {
                    "id": uuid5(
                        NAMESPACE_URL,
                        f"afet360:eq2:canonrow:{summary.run_id}:{ev.canonical_event_id}",
                    ),
                    "canonical_event_id": ev.canonical_event_id,
                    "reconciliation_run_id": summary.run_id,
                    "canonical_revision_checksum": ev.canonical_revision_checksum,
                    "preferred_provider": ev.preferred_provider,
                    "preferred_provider_event_id": ev.preferred_provider_event_id,
                    "preferred_record_checksum": ev.preferred_record_checksum,
                    "origin_time": ev.origin_time,
                    "latitude": ev.latitude,
                    "longitude": ev.longitude,
                    "depth_km": ev.depth_km,
                    "depth_fixed": ev.depth_fixed,
                    "magnitude": ev.magnitude,
                    "magnitude_type": ev.magnitude_type,
                    "review_status": ev.review_status.value,
                    "source_preference_version": ev.source_preference_version,
                    "reconciliation_algorithm_version": ev.reconciliation_algorithm_version,
                    "provider_count": ev.provider_count,
                    "providers_present": list(ev.providers_present),
                    "member_identities": list(ev.member_identities),
                    "magnitude_types_present": list(ev.magnitude_types_present),
                    "max_time_diff_s": ev.max_time_diff_s,
                    "max_distance_km": ev.max_distance_km,
                    "max_mag_diff": ev.max_mag_diff,
                    "depth_range_km": ev.depth_range_km,
                    "reconciliation_status": ev.reconciliation_status,
                    "as_of_eligible": False,
                    "official_warning": False,
                    "official_early_warning": False,
                    "created_at": summary.created_at,
                }
                for ev in result.canonical_events
            ],
        )

    if result.evidence:
        connection.execute(
            earthquake_match_evidence.insert(),
            [
                {
                    "id": uuid5(
                        NAMESPACE_URL,
                        f"afet360:eq2:evrow:{summary.run_id}:{ev.pair_id}",
                    ),
                    "reconciliation_run_id": summary.run_id,
                    "pair_id": ev.pair_id,
                    "record_a_provider": ev.record_a_provider,
                    "record_a_event_id": ev.record_a_event_id,
                    "record_a_checksum": ev.record_a_checksum,
                    "record_b_provider": ev.record_b_provider,
                    "record_b_event_id": ev.record_b_event_id,
                    "record_b_checksum": ev.record_b_checksum,
                    "time_diff_s": ev.time_diff_s,
                    "geodesic_distance_km": ev.geodesic_distance_km,
                    "magnitude_diff": ev.magnitude_diff,
                    "magnitude_compatibility": ev.magnitude_compatibility,
                    "depth_diff_km": ev.depth_diff_km,
                    "missing_evidence": list(ev.missing_evidence),
                    "compatibility_score": ev.compatibility_score,
                    "compatibility_score_is_probability": False,
                    "decision": ev.decision.value,
                    "reason": ev.reason,
                    "created_at": summary.created_at,
                }
                for ev in result.evidence
            ],
        )

    if result.ambiguous_queue:
        connection.execute(
            earthquake_ambiguous_reviews.insert(),
            [
                {
                    "id": uuid5(
                        NAMESPACE_URL,
                        f"afet360:eq2:ambrow:{summary.run_id}:{item.review_id}",
                    ),
                    "reconciliation_run_id": summary.run_id,
                    "review_id": item.review_id,
                    "pair_id": item.pair_id,
                    "record_a_provider": item.record_a_provider,
                    "record_a_event_id": item.record_a_event_id,
                    "record_b_provider": item.record_b_provider,
                    "record_b_event_id": item.record_b_event_id,
                    "time_diff_s": item.time_diff_s,
                    "geodesic_distance_km": item.geodesic_distance_km,
                    "magnitude_compatibility": item.magnitude_compatibility,
                    "missing_evidence": list(item.missing_evidence),
                    "conflict_reason": item.conflict_reason,
                    "decision_status": item.decision_status,
                    "algorithm_version": item.algorithm_version,
                    "created_at": summary.created_at,
                }
                for item in result.ambiguous_queue
            ],
        )

    return {"run_id": str(summary.run_id), "replayed": False}


def persist_fault_bundle(connection: Connection, bundle: Any) -> dict[str, Any]:
    """Persist an immutable EQ-3 active fault dataset, segments, and geometry revisions idempotently."""
    ds = bundle.dataset
    existing = connection.execute(
        select(earthquake_fault_datasets.c.id).where(
            earthquake_fault_datasets.c.id == ds.dataset_id
        )
    ).first()
    if existing is not None:
        return {"dataset_id": str(ds.dataset_id), "replayed": True}

    connection.execute(
        earthquake_fault_datasets.insert().values(
            id=ds.dataset_id,
            dataset_code=ds.dataset_code,
            source_code=ds.source_code,
            dataset_version=ds.dataset_version,
            pinned_commit_sha=ds.pinned_commit_sha,
            doi=ds.doi,
            license_spdx=ds.license_spdx,
            license_verified=ds.license_verified,
            share_alike_required=ds.share_alike_required,
            attribution=ds.attribution,
            raw_file_sha256=ds.raw_file_sha256,
            raw_file_bytes=ds.raw_file_bytes,
            total_global_features=ds.total_global_features,
            valid_buffered_segments=ds.valid_buffered_segments,
            aegean_aoi_segments=ds.aegean_aoi_segments,
            mugla_offshore_segments=ds.mugla_offshore_segments,
            invalid_features_rejected=ds.invalid_features_rejected,
            duplicate_features_flagged=ds.duplicate_features_flagged,
            aoi_code=ds.aoi_code,
            outer_buffer_policy_version=ds.outer_buffer_policy_version,
            outer_buffer_deg=ds.outer_buffer_deg,
            outer_buffer_is_new_aoi=False,
            coverage_west=ds.coverage_west,
            coverage_south=ds.coverage_south,
            coverage_east=ds.coverage_east,
            coverage_north=ds.coverage_north,
            method_version=ds.method_version,
            retrieved_at=ds.retrieved_at,
            as_of_eligible=False,
            official_warning=False,
            official_early_warning=False,
        )
    )

    if bundle.segments:
        for seg in bundle.segments:
            connection.execute(
                text(
                    """
                    INSERT INTO science.earthquake_fault_segments (
                        id, dataset_id, catalog_id, catalog_name, fault_name, slip_type,
                        intersects_aegean_aoi, intersects_aegean_buffer, intersects_mugla_offshore,
                        raw_geometry_sha256, raw_geometry, derived_clipped_geometry,
                        geodesic_length_km, bbox_west, bbox_south, bbox_east, bbox_north,
                        uncertainty, source_reference, was_repaired, repair_reason,
                        validation_status, is_duplicate_flagged,
                        as_of_eligible, official_warning, official_early_warning
                    ) VALUES (
                        :id, :dataset_id, :catalog_id, :catalog_name, :fault_name, :slip_type,
                        :intersects_aegean_aoi, :intersects_aegean_buffer, :intersects_mugla_offshore,
                        :raw_geometry_sha256,
                        ST_GeomFromText(CAST(:raw_wkt AS text), 4326),
                        ST_GeomFromText(CAST(:clip_wkt AS text), 4326),
                        :geodesic_length_km, :bbox_west, :bbox_south, :bbox_east, :bbox_north,
                        CAST(:uncertainty AS jsonb), CAST(:source_reference AS jsonb),
                        :was_repaired, :repair_reason, :validation_status, :is_duplicate_flagged,
                        false, false, false
                    )
                    """
                ),
                {
                    "id": seg.segment_id,
                    "dataset_id": seg.dataset_id,
                    "catalog_id": seg.catalog_id,
                    "catalog_name": seg.catalog_name,
                    "fault_name": seg.fault_name,
                    "slip_type": seg.slip_type,
                    "intersects_aegean_aoi": seg.intersects_aegean_aoi,
                    "intersects_aegean_buffer": seg.intersects_aegean_buffer,
                    "intersects_mugla_offshore": seg.intersects_mugla_offshore,
                    "raw_geometry_sha256": seg.raw_geometry_sha256,
                    "raw_wkt": seg.raw_geometry_wkt,
                    "clip_wkt": seg.derived_clipped_wkt,
                    "geodesic_length_km": seg.geodesic_length_km,
                    "bbox_west": seg.bbox_west,
                    "bbox_south": seg.bbox_south,
                    "bbox_east": seg.bbox_east,
                    "bbox_north": seg.bbox_north,
                    "uncertainty": seg.uncertainty.model_dump_json(),
                    "source_reference": seg.source_reference.model_dump_json(),
                    "was_repaired": seg.was_repaired,
                    "repair_reason": seg.repair_reason,
                    "validation_status": seg.validation_status,
                    "is_duplicate_flagged": seg.is_duplicate_flagged,
                },
            )

    if bundle.revisions:
        connection.execute(
            earthquake_fault_geometry_revisions.insert(),
            [
                {
                    "id": rev.revision_id,
                    "segment_id": rev.segment_id,
                    "geometry_role": rev.geometry_role,
                    "crs": rev.crs,
                    "geometry_type": rev.geometry_type,
                    "vertex_count": rev.vertex_count,
                    "geodesic_length_km": rev.geodesic_length_km,
                    "was_repaired": rev.was_repaired,
                    "repair_reason": rev.repair_reason,
                    "aoi_code": rev.aoi_code,
                    "outer_buffer_deg": rev.outer_buffer_deg,
                    "geometry_sha256": rev.geometry_sha256,
                    "wkt": rev.wkt,
                }
                for rev in bundle.revisions
            ],
        )

    return {
        "dataset_id": str(ds.dataset_id),
        "replayed": False,
        "segments_inserted": len(bundle.segments),
        "revisions_inserted": len(bundle.revisions),
    }


def persist_fault_proximity_results(
    connection: Connection, results: list[Any] | tuple[Any, ...]
) -> int:
    """Persist immutable EQ-3 fault proximity results idempotently."""
    inserted = 0
    for item in results:
        exists = connection.execute(
            select(earthquake_fault_proximity_results.c.id).where(
                earthquake_fault_proximity_results.c.id == item.proximity_id
            )
        ).first()
        if exists is not None:
            continue
        connection.execute(
            earthquake_fault_proximity_results.insert().values(
                id=item.proximity_id,
                event_id=item.event_id,
                dataset_id=item.dataset_id,
                event_latitude=item.event_latitude,
                event_longitude=item.event_longitude,
                event_depth_km=item.event_depth_km,
                nearest_segment_id=item.nearest_segment_id,
                nearest_catalog_id=item.nearest_catalog_id,
                nearest_slip_type=item.nearest_slip_type,
                nearest_point_latitude=item.nearest_point_latitude,
                nearest_point_longitude=item.nearest_point_longitude,
                distance_m=item.distance_m,
                distance_km=item.distance_km,
                distance_metric=item.distance_metric,
                is_3d_fault_plane_distance=False,
                distance_to_coverage_boundary_km=item.distance_to_coverage_boundary_km,
                coverage_status=item.coverage_status,
                boundary_warning=item.boundary_warning,
                fault_association_confirmed=False,
                causal_attribution="NOT_ESTABLISHED",
                official_warning=False,
                official_early_warning=False,
                as_of_eligible=False,
                method_version=item.method_version,
            )
        )
        inserted += 1
    return inserted


def persist_completeness_run(
    connection: Connection,
    run: Any,
    spatial_cells: list[Any] | tuple[Any, ...] = (),
) -> dict[str, Any]:
    """Persist an immutable EQ-4 completeness + Gutenberg-Richter + spatial grid run idempotently."""
    from uuid import NAMESPACE_URL

    existing = connection.execute(
        select(earthquake_analysis_runs.c.id).where(
            earthquake_analysis_runs.c.id == run.run_id
        )
    ).first()
    if existing is not None:
        return {"run_id": str(run.run_id), "replayed": True}

    c = run.cohort
    connection.execute(
        earthquake_analysis_runs.insert().values(
            id=run.run_id,
            cohort_id=c.cohort_id,
            snapshot_label=c.snapshot_label,
            aoi_code=c.aoi_code,
            start_time=c.start_time,
            end_time=c.end_time,
            observation_years=c.observation_years,
            magnitude_type_group=c.magnitude_type_group,
            acquisition_magnitude_floor=c.acquisition_magnitude_floor,
            reconciliation_policy=c.reconciliation_policy,
            depth_policy=c.depth_policy,
            total_records=c.total_records,
            eligible_records=c.eligible_records,
            excluded_records=c.excluded_records,
            cohort_payload=c.model_dump(mode="json"),
            mfd_payload=run.mfd.model_dump(mode="json"),
            depth_payload=run.depth_distribution.model_dump(mode="json"),
            rate_payload=run.seismicity_rate.model_dump(mode="json"),
            inter_event_payload=run.inter_event_time.model_dump(mode="json"),
            input_checksum=run.input_checksum,
            output_checksum=run.output_checksum,
            official_warning=False,
            official_early_warning=False,
            as_of_eligible=False,
            created_at=run.created_at,
        )
    )

    connection.execute(
        earthquake_completeness_estimates.insert(),
        [
            {
                "id": uuid5(NAMESPACE_URL, f"afet360:eq4:comp:{run.run_id}:{est.method}"),
                "analysis_run_id": run.run_id,
                "method": est.method,
                "algorithm_version": est.algorithm_version,
                "parameters": est.parameters,
                "acquisition_magnitude_floor": est.acquisition_magnitude_floor,
                "estimated_mc": est.estimated_mc,
                "effective_analysis_threshold": est.effective_analysis_threshold,
                "censoring_status": est.censoring_status,
                "method_validity": est.method_validity,
                "sample_count_above_mc": est.sample_count_above_mc,
                "uncertainty_mc": est.uncertainty_mc,
                "selection_reason": est.selection_reason,
                "failure_reason": est.failure_reason,
                "created_at": run.created_at,
            }
            for est in (run.maxc, run.gft90, run.gft95, run.mbs)
        ],
    )

    gr = run.gr_estimate
    connection.execute(
        earthquake_gr_estimates.insert().values(
            id=uuid5(NAMESPACE_URL, f"afet360:eq4:gr:{run.run_id}"),
            analysis_run_id=run.run_id,
            algorithm_version=gr.algorithm_version,
            magnitude_type_group=gr.magnitude_type_group,
            bin_width=gr.bin_width,
            acquisition_magnitude_floor=gr.acquisition_magnitude_floor,
            mc_used=gr.mc_used,
            censoring_status=gr.censoring_status,
            sample_count=gr.sample_count,
            observation_years=gr.observation_years,
            b_value=gr.b_value,
            a_value_cumulative=gr.a_value_cumulative,
            a_value_annualized=gr.a_value_annualized,
            annual_rate_above_mc=gr.annual_rate_above_mc,
            uncertainty=gr.uncertainty.model_dump(mode="json") if gr.uncertainty else None,
            scientific_status=gr.scientific_status,
            failure_reason=gr.failure_reason,
            official_warning=False,
            official_early_warning=False,
            as_of_eligible=False,
            created_at=run.created_at,
        )
    )

    for cell in spatial_cells:
        connection.execute(
            text(
                """
                INSERT INTO science.earthquake_spatial_completeness_cells (
                    id, analysis_run_id, cell_id, grid_version, aoi_code,
                    west, south, east, north, geometry,
                    sample_count, analysis_method, mc_estimate, mc_status,
                    censoring_status, b_value, b_ci95_lower, b_ci95_upper,
                    b_status, boundary_effect, land_offshore_class, provenance_ref, created_at
                ) VALUES (
                    :id, :run_id, :cell_id, :grid_version, :aoi_code,
                    :west, :south, :east, :north,
                    ST_SetSRID(ST_MakeEnvelope(:west, :south, :east, :north, 4326), 4326),
                    :sample_count, :analysis_method, :mc_estimate, :mc_status,
                    :censoring_status, :b_value, :b_ci95_lower, :b_ci95_upper,
                    :b_status, :boundary_effect, :land_offshore_class, :provenance_ref, :created_at
                )
                """
            ),
            {
                "id": uuid5(NAMESPACE_URL, f"afet360:eq4:cell:{run.run_id}:{cell.cell_id}"),
                "run_id": run.run_id,
                "cell_id": cell.cell_id,
                "grid_version": cell.grid_version,
                "aoi_code": cell.aoi_code,
                "west": cell.west,
                "south": cell.south,
                "east": cell.east,
                "north": cell.north,
                "sample_count": cell.sample_count,
                "analysis_method": cell.analysis_method,
                "mc_estimate": cell.mc_estimate,
                "mc_status": cell.mc_status,
                "censoring_status": cell.censoring_status,
                "b_value": cell.b_value,
                "b_ci95_lower": cell.b_ci95_lower,
                "b_ci95_upper": cell.b_ci95_upper,
                "b_status": cell.b_status,
                "boundary_effect": cell.boundary_effect,
                "land_offshore_class": cell.land_offshore_class,
                "provenance_ref": cell.provenance_ref,
                "created_at": run.created_at,
            },
        )

    return {
        "run_id": str(run.run_id),
        "replayed": False,
        "spatial_cells_inserted": len(spatial_cells),
    }


# ---------------------------------------------------------------------------
# EQ-5 Spatiotemporal Clustering, KDE, and Spatial Statistics Persistence
# ---------------------------------------------------------------------------


def persist_clustering_run(
    connection: Connection,
    run: Any,
) -> dict[str, Any]:
    """Idempotently persist an immutable EQ-5 clustering run, clusters, and memberships."""
    existing = connection.execute(
        text("SELECT id FROM science.earthquake_clustering_runs WHERE id = :id"),
        {"id": run.run_id},
    ).scalar_one_or_none()
    if existing is not None:
        return {
            "run_id": str(run.run_id),
            "replayed": True,
            "clusters_inserted": 0,
            "memberships_inserted": 0,
        }

    connection.execute(
        text(
            """
            INSERT INTO science.earthquake_clustering_runs (
                id, snapshot_label, aoi_code, start_time, end_time,
                provider_cohort, magnitude_threshold, mc_status,
                magnitude_type_group, reconciliation_policy,
                algorithm, algorithm_version, configuration_payload,
                event_count, cluster_count, noise_count, noise_ratio,
                runtime_seconds, peak_ram_mib, scientific_status,
                input_checksum, output_checksum,
                official_warning, official_early_warning,
                causal_attribution, as_of_eligible, created_at
            ) VALUES (
                :id, :snapshot_label, :aoi_code, :start_time, :end_time,
                :provider_cohort, :magnitude_threshold, :mc_status,
                :magnitude_type_group, :reconciliation_policy,
                :algorithm, :algorithm_version, CAST(:cfg AS jsonb),
                :event_count, :cluster_count, :noise_count, :noise_ratio,
                :runtime_seconds, :peak_ram_mib, :scientific_status,
                :input_checksum, :output_checksum,
                false, false, 'NOT_ESTABLISHED', false, :created_at
            )
            """
        ),
        {
            "id": run.run_id,
            "snapshot_label": run.snapshot_label,
            "aoi_code": run.aoi_code,
            "start_time": run.start_time,
            "end_time": run.end_time,
            "provider_cohort": run.provider_cohort,
            "magnitude_threshold": run.magnitude_threshold,
            "mc_status": run.mc_status,
            "magnitude_type_group": run.magnitude_type_group,
            "reconciliation_policy": run.reconciliation_policy,
            "algorithm": run.configuration.algorithm,
            "algorithm_version": run.configuration.algorithm_version,
            "cfg": json.dumps(run.configuration.model_dump(mode="json")),
            "event_count": run.event_count,
            "cluster_count": run.cluster_count,
            "noise_count": run.noise_count,
            "noise_ratio": run.noise_ratio,
            "runtime_seconds": run.runtime_seconds,
            "peak_ram_mib": run.peak_ram_mib,
            "scientific_status": run.scientific_status,
            "input_checksum": run.input_checksum,
            "output_checksum": run.output_checksum,
            "created_at": run.created_at,
        },
    )

    label_to_cid: dict[int, UUID] = {}
    for cl in run.clusters:
        label_to_cid[cl.cluster_label] = cl.cluster_id
        connection.execute(
            text(
                """
                INSERT INTO science.earthquake_clusters (
                    id, clustering_run_id, cluster_label, event_count,
                    core_count, border_count, temporal_start, temporal_end,
                    duration_days, centroid_lat, centroid_lon, centroid_geom,
                    spatial_radius_km, max_magnitude, mean_magnitude,
                    mean_membership_strength, persistence, stability_status,
                    cluster_payload, created_at
                ) VALUES (
                    :id, :run_id, :cluster_label, :event_count,
                    :core_count, :border_count, :temporal_start, :temporal_end,
                    :duration_days, :centroid_lat, :centroid_lon,
                    ST_SetSRID(ST_MakePoint(:centroid_lon, :centroid_lat), 4326),
                    :spatial_radius_km, :max_magnitude, :mean_magnitude,
                    :mean_membership_strength, :persistence, :stability_status,
                    CAST(:payload AS jsonb), :created_at
                )
                """
            ),
            {
                "id": cl.cluster_id,
                "run_id": run.run_id,
                "cluster_label": cl.cluster_label,
                "event_count": cl.event_count,
                "core_count": cl.core_count,
                "border_count": cl.border_count,
                "temporal_start": cl.temporal_start,
                "temporal_end": cl.temporal_end,
                "duration_days": cl.duration_days,
                "centroid_lat": cl.centroid_lat,
                "centroid_lon": cl.centroid_lon,
                "spatial_radius_km": cl.spatial_radius_km,
                "max_magnitude": cl.max_magnitude,
                "mean_magnitude": cl.mean_magnitude,
                "mean_membership_strength": cl.mean_membership_strength,
                "persistence": cl.persistence,
                "stability_status": cl.stability_status,
                "payload": json.dumps(cl.model_dump(mode="json")),
                "created_at": run.created_at,
            },
        )

    if run.memberships:
        rows = [
            {
                "run_id": run.run_id,
                "event_id": m.event_id,
                "cluster_id": label_to_cid.get(m.cluster_label) if not m.is_noise else None,
                "cluster_label": m.cluster_label,
                "is_noise": m.is_noise,
                "point_role": m.point_role,
                "membership_strength": m.membership_strength,
                "core_distance_km": m.core_distance_km,
                "created_at": run.created_at,
            }
            for m in run.memberships
        ]
        connection.execute(
            text(
                """
                INSERT INTO science.earthquake_cluster_memberships (
                    clustering_run_id, event_id, cluster_id, cluster_label,
                    is_noise, point_role, membership_strength, core_distance_km, created_at
                ) VALUES (
                    :run_id, :event_id, :cluster_id, :cluster_label,
                    :is_noise, :point_role, :membership_strength, :core_distance_km, :created_at
                )
                """
            ),
            rows,
        )

    return {
        "run_id": str(run.run_id),
        "replayed": False,
        "clusters_inserted": len(run.clusters),
        "memberships_inserted": len(run.memberships),
    }


def persist_cluster_stability(connection: Connection, stab: Any) -> dict[str, Any]:
    existing = connection.execute(
        text("SELECT id FROM science.earthquake_cluster_stability_results WHERE id = :id"),
        {"id": stab.stability_id},
    ).scalar_one_or_none()
    if existing is not None:
        return {"stability_id": str(stab.stability_id), "replayed": True}

    connection.execute(
        text(
            """
            INSERT INTO science.earthquake_cluster_stability_results (
                id, base_run_id, algorithm, perturbation_type, perturbation_detail,
                shared_event_count, adjusted_rand_index, adjusted_mutual_info,
                base_cluster_count, perturbed_cluster_count, stability_status,
                random_seed, official_warning, official_early_warning,
                causal_attribution, as_of_eligible
            ) VALUES (
                :id, :base_run_id, :algorithm, :perturbation_type, :perturbation_detail,
                :shared_event_count, :ari, :ami,
                :base_cluster_count, :perturbed_cluster_count, :stability_status,
                :random_seed, false, false, 'NOT_ESTABLISHED', false
            )
            """
        ),
        {
            "id": stab.stability_id,
            "base_run_id": stab.base_run_id,
            "algorithm": stab.algorithm,
            "perturbation_type": stab.perturbation_type,
            "perturbation_detail": stab.perturbation_detail,
            "shared_event_count": stab.shared_event_count,
            "ari": stab.adjusted_rand_index,
            "ami": stab.adjusted_mutual_info,
            "base_cluster_count": stab.base_cluster_count,
            "perturbed_cluster_count": stab.perturbed_cluster_count,
            "stability_status": stab.stability_status,
            "random_seed": stab.random_seed,
        },
    )
    return {"stability_id": str(stab.stability_id), "replayed": False}


def persist_density_run(connection: Connection, kde: Any) -> dict[str, Any]:
    existing = connection.execute(
        text("SELECT id FROM science.earthquake_density_runs WHERE id = :id"),
        {"id": kde.run_id},
    ).scalar_one_or_none()
    if existing is not None:
        return {"run_id": str(kde.run_id), "replayed": True}

    connection.execute(
        text(
            """
            INSERT INTO science.earthquake_density_runs (
                id, snapshot_label, aoi_code, magnitude_cohort, magnitude_threshold,
                observation_years, event_count, kernel_type, bandwidth_km,
                spatial_resolution_deg, max_density, mean_density, density_payload,
                input_checksum, output_checksum,
                official_warning, official_early_warning, causal_attribution, as_of_eligible
            ) VALUES (
                :id, :snapshot_label, :aoi_code, :magnitude_cohort, :magnitude_threshold,
                :observation_years, :event_count, :kernel_type, :bandwidth_km,
                :spatial_resolution_deg, :max_density, :mean_density, CAST(:payload AS jsonb),
                :input_checksum, :output_checksum,
                false, false, 'NOT_ESTABLISHED', false
            )
            """
        ),
        {
            "id": kde.run_id,
            "snapshot_label": kde.snapshot_label,
            "aoi_code": kde.aoi_code,
            "magnitude_cohort": kde.magnitude_cohort,
            "magnitude_threshold": kde.magnitude_threshold,
            "observation_years": kde.observation_years,
            "event_count": kde.event_count,
            "kernel_type": kde.kernel_type,
            "bandwidth_km": kde.bandwidth_km,
            "spatial_resolution_deg": kde.spatial_resolution_deg,
            "max_density": kde.max_density,
            "mean_density": kde.mean_density,
            "payload": json.dumps(kde.model_dump(mode="json")),
            "input_checksum": kde.input_checksum,
            "output_checksum": kde.output_checksum,
        },
    )
    return {"run_id": str(kde.run_id), "replayed": False}


def persist_spatial_study(
    connection: Connection,
    *,
    study_id: UUID,
    study_type: str,
    snapshot_label: str,
    aoi_code: str,
    scientific_status: str,
    payload: dict[str, Any],
    input_checksum: str,
    clustering_run_id: UUID | None = None,
) -> dict[str, Any]:
    existing = connection.execute(
        text("SELECT id FROM science.earthquake_spatial_statistics_studies WHERE id = :id"),
        {"id": study_id},
    ).scalar_one_or_none()
    if existing is not None:
        return {"study_id": str(study_id), "replayed": True}

    connection.execute(
        text(
            """
            INSERT INTO science.earthquake_spatial_statistics_studies (
                id, study_type, clustering_run_id, snapshot_label, aoi_code,
                scientific_status, study_payload, input_checksum,
                official_warning, official_early_warning, causal_attribution, as_of_eligible
            ) VALUES (
                :id, :study_type, :clustering_run_id, :snapshot_label, :aoi_code,
                :scientific_status, CAST(:payload AS jsonb), :input_checksum,
                false, false, 'NOT_ESTABLISHED', false
            )
            """
        ),
        {
            "id": study_id,
            "study_type": study_type,
            "clustering_run_id": clustering_run_id,
            "snapshot_label": snapshot_label,
            "aoi_code": aoi_code,
            "scientific_status": scientific_status,
            "payload": json.dumps(payload),
            "input_checksum": input_checksum,
        },
    )
    return {"study_id": str(study_id), "replayed": False}


# ---------------------------------------------------------------------------
# EQ-6 Aftershock Modelling, Declustering, Evaluation, and Hazard Persistence
# ---------------------------------------------------------------------------


def persist_earthquake_sequence(connection: Connection, seq: Any) -> dict[str, Any]:
    existing = connection.execute(
        text("SELECT id FROM science.earthquake_sequences WHERE id = :id"),
        {"id": seq.sequence_id},
    ).scalar_one_or_none()
    if existing is not None:
        return {"sequence_id": str(seq.sequence_id), "replayed": True}

    connection.execute(
        text(
            """
            INSERT INTO science.earthquake_sequences (
                id, sequence_key, snapshot_label, aoi_code,
                mainshock_event_id, mainshock_provider, mainshock_origin_time,
                mainshock_latitude, mainshock_longitude, mainshock_geom,
                mainshock_magnitude, mainshock_magnitude_type,
                spatial_radius_km, temporal_window_days, mc_threshold,
                candidate_aftershock_count, eligible_aftershock_count,
                sequence_payload, input_checksum,
                research_only, official_warning, official_early_warning,
                as_of_eligible, deterministic_earthquake_prediction
            ) VALUES (
                :id, :sequence_key, :snapshot_label, :aoi_code,
                :mainshock_event_id, :mainshock_provider, :mainshock_origin_time,
                :mainshock_latitude, :mainshock_longitude,
                ST_SetSRID(ST_MakePoint(:mainshock_longitude, :mainshock_latitude), 4326),
                :mainshock_magnitude, :mainshock_magnitude_type,
                :spatial_radius_km, :temporal_window_days, :mc_threshold,
                :candidate_aftershock_count, :eligible_aftershock_count,
                CAST(:payload AS jsonb), :input_checksum,
                true, false, false, false, false
            )
            """
        ),
        {
            "id": seq.sequence_id,
            "sequence_key": seq.sequence_key,
            "snapshot_label": seq.snapshot_label,
            "aoi_code": seq.aoi_code,
            "mainshock_event_id": seq.mainshock_event_id,
            "mainshock_provider": seq.mainshock_provider,
            "mainshock_origin_time": seq.mainshock_origin_time,
            "mainshock_latitude": seq.mainshock_latitude,
            "mainshock_longitude": seq.mainshock_longitude,
            "mainshock_magnitude": seq.mainshock_magnitude,
            "mainshock_magnitude_type": seq.mainshock_magnitude_type,
            "spatial_radius_km": seq.spatial_radius_km,
            "temporal_window_days": seq.temporal_window_days,
            "mc_threshold": seq.mc_threshold,
            "candidate_aftershock_count": seq.candidate_aftershock_count,
            "eligible_aftershock_count": seq.eligible_aftershock_count,
            "payload": json.dumps(seq.model_dump(mode="json")),
            "input_checksum": seq.input_checksum,
        },
    )
    return {"sequence_id": str(seq.sequence_id), "replayed": False}


def persist_decluster_run(connection: Connection, run: Any) -> dict[str, Any]:
    existing = connection.execute(
        text("SELECT id FROM science.earthquake_declustering_runs WHERE id = :id"),
        {"id": run.run_id},
    ).scalar_one_or_none()
    if existing is not None:
        return {"run_id": str(run.run_id), "replayed": True}

    connection.execute(
        text(
            """
            INSERT INTO science.earthquake_declustering_runs (
                id, snapshot_label, aoi_code, method, algorithm_version,
                event_count, background_count, clustered_count, clustered_fraction,
                scientific_status, run_payload, input_checksum, output_checksum,
                research_only, official_warning, official_early_warning,
                as_of_eligible, deterministic_earthquake_prediction
            ) VALUES (
                :id, :snapshot_label, :aoi_code, :method, :algorithm_version,
                :event_count, :background_count, :clustered_count, :clustered_fraction,
                :scientific_status, CAST(:payload AS jsonb), :input_checksum, :output_checksum,
                true, false, false, false, false
            )
            """
        ),
        {
            "id": run.run_id,
            "snapshot_label": run.snapshot_label,
            "aoi_code": run.aoi_code,
            "method": run.method,
            "algorithm_version": run.algorithm_version,
            "event_count": run.event_count,
            "background_count": run.background_count,
            "clustered_count": run.clustered_count,
            "clustered_fraction": run.clustered_fraction,
            "scientific_status": run.scientific_status,
            "payload": json.dumps(run.model_dump(mode="json", exclude={"memberships"})),
            "input_checksum": run.input_checksum,
            "output_checksum": run.output_checksum,
        },
    )
    return {"run_id": str(run.run_id), "replayed": False}


def persist_aftershock_model_run(
    connection: Connection,
    *,
    run_id: UUID,
    model_type: str,
    sequence_key: str,
    snapshot_label: str,
    algorithm_version: str,
    scientific_status: str,
    payload: dict[str, Any],
    input_checksum: str,
) -> dict[str, Any]:
    existing = connection.execute(
        text("SELECT id FROM science.earthquake_aftershock_model_runs WHERE id = :id"),
        {"id": run_id},
    ).scalar_one_or_none()
    if existing is not None:
        return {"run_id": str(run_id), "replayed": True}

    connection.execute(
        text(
            """
            INSERT INTO science.earthquake_aftershock_model_runs (
                id, model_type, sequence_key, snapshot_label, algorithm_version,
                scientific_status, model_payload, input_checksum,
                research_only, official_warning, official_early_warning,
                as_of_eligible, deterministic_earthquake_prediction
            ) VALUES (
                :id, :model_type, :sequence_key, :snapshot_label, :algorithm_version,
                :scientific_status, CAST(:payload AS jsonb), :input_checksum,
                true, false, false, false, false
            )
            """
        ),
        {
            "id": run_id,
            "model_type": model_type,
            "sequence_key": sequence_key,
            "snapshot_label": snapshot_label,
            "algorithm_version": algorithm_version,
            "scientific_status": scientific_status,
            "payload": json.dumps(payload),
            "input_checksum": input_checksum,
        },
    )
    return {"run_id": str(run_id), "replayed": False}


def persist_model_evaluation(connection: Connection, ev: Any) -> dict[str, Any]:
    existing = connection.execute(
        text("SELECT id FROM science.earthquake_model_evaluations WHERE id = :id"),
        {"id": ev.evaluation_id},
    ).scalar_one_or_none()
    if existing is not None:
        return {"evaluation_id": str(ev.evaluation_id), "replayed": True}

    connection.execute(
        text(
            """
            INSERT INTO science.earthquake_model_evaluations (
                id, sequence_key, snapshot_label, algorithm_version,
                train_event_count, eval_event_count, best_model_by_ll,
                evaluation_payload, input_checksum,
                research_only, official_warning, official_early_warning,
                as_of_eligible, deterministic_earthquake_prediction
            ) VALUES (
                :id, :sequence_key, :snapshot_label, :algorithm_version,
                :train_event_count, :eval_event_count, :best_model_by_ll,
                CAST(:payload AS jsonb), :input_checksum,
                true, false, false, false, false
            )
            """
        ),
        {
            "id": ev.evaluation_id,
            "sequence_key": ev.sequence_key,
            "snapshot_label": ev.snapshot_label,
            "algorithm_version": ev.algorithm_version,
            "train_event_count": ev.train_event_count,
            "eval_event_count": ev.eval_event_count,
            "best_model_by_ll": ev.best_model_by_ll,
            "payload": json.dumps(ev.model_dump(mode="json")),
            "input_checksum": ev.input_checksum,
        },
    )
    return {"evaluation_id": str(ev.evaluation_id), "replayed": False}


def persist_hazard_research_record(
    connection: Connection,
    *,
    record_id: UUID,
    record_type: str,
    record_key: str,
    scientific_status: str,
    payload: dict[str, Any],
    input_checksum: str,
) -> dict[str, Any]:
    existing = connection.execute(
        text("SELECT id FROM science.earthquake_hazard_research_records WHERE id = :id"),
        {"id": record_id},
    ).scalar_one_or_none()
    if existing is not None:
        return {"record_id": str(record_id), "replayed": True}

    connection.execute(
        text(
            """
            INSERT INTO science.earthquake_hazard_research_records (
                id, record_type, record_key, scientific_status,
                record_payload, input_checksum,
                research_only, official_warning, official_early_warning,
                as_of_eligible, deterministic_earthquake_prediction
            ) VALUES (
                :id, :record_type, :record_key, :scientific_status,
                CAST(:payload AS jsonb), :input_checksum,
                true, false, false, false, false
            )
            """
        ),
        {
            "id": record_id,
            "record_type": record_type,
            "record_key": record_key,
            "scientific_status": scientific_status,
            "payload": json.dumps(payload),
            "input_checksum": input_checksum,
        },
    )
    return {"record_id": str(record_id), "replayed": False}
