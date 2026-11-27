"""Read-only EQ-1 earthquake source & catalogue foundation API routes.

Preserves all 5 Phase 2D /api/v1/earthquakes/* endpoints unchanged in
operational/earthquake_routes.py. Adds read-only provider readiness, research AOI,
provider event catalogue, detail, revision history, and provenance endpoints.
No analytics, no predictions, no operational early warning claims.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import text

from afet360_api.operational.routes import Database
from afet360_api.operational.wildfire_routes import _parse_bbox_query
from afet360_api.science.common import UtcTime

from .contracts import AOI_BY_KEY, PROVIDER_READINESS_CATALOG

router = APIRouter(prefix="/api/v1/earthquakes", tags=["Earthquake Foundation EQ-1"])
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0, le=10000)]

SCIENTIFIC_ENVELOPE: dict[str, Any] = {
    "official_warning": False,
    "official_early_warning": False,
    "as_of_eligible": False,
    "automatic_collection_enabled": False,
    "disclaimer": (
        "Research earthquake catalog data only. Not an official alert, not an "
        "operational earthquake early warning system, and not an earthquake prediction."
    ),
}

SELECT_PROVIDER_RECORD = """
    SELECT r.provider_revision_id, r.source_revision_id, r.provenance_id,
           r.observation_id, r.acquisition_run_id, sr.revision,
           r.provider, r.product_id, r.provider_event_id, r.canonical_event_id,
           r.origin_time, r.latitude, r.longitude, r.depth_km, r.depth_fixed,
           r.magnitude, r.magnitude_type, r.magnitude_uncertainty,
           r.horizontal_uncertainty_km, r.vertical_uncertainty_km,
           r.origin_time_uncertainty_s, r.event_type, r.review_status,
           r.station_count, r.azimuthal_gap_deg, r.rms_residual_s,
           r.source_agency, r.place, r.published_at, r.updated_at, r.retrieved_at,
           r.license_ref, r.attribution, r.rights_status, r.as_of_eligible,
           r.alternative_origins_count, r.alternative_magnitudes, r.content_sha256
    FROM science.earthquake_provider_records r
    JOIN science.source_revisions sr ON sr.id = r.source_revision_id
    WHERE sr.origin = 'OBSERVED'
"""


def _format_record(row: Any) -> dict[str, Any]:
    item = dict(row)
    item.update(
        {
            "depth_unit": "km",
            "srid": 4326,
            "official_warning": False,
            "official_early_warning": False,
            "synthetic": False,
        }
    )
    return item


@router.get("/providers/readiness")
async def providers_readiness() -> dict[str, Any]:
    return {
        **SCIENTIFIC_ENVELOPE,
        "items": [item.model_dump(mode="json") for item in PROVIDER_READINESS_CATALOG],
    }


@router.get("/aois")
async def research_aois(connection: Database) -> dict[str, Any]:
    rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT id, key, version, name, parent_aoi_key, crs, distance_method,
                           west, south, east, north, valid_from, valid_to,
                           research_purpose, disclaimer, provenance_ref, details
                    FROM science.earthquake_research_aois
                    ORDER BY parent_aoi_key NULLS FIRST, key
                    """
                )
            )
        )
        .mappings()
        .all()
    )
    return {
        **SCIENTIFIC_ENVELOPE,
        "items": [dict(row) for row in rows],
    }


@router.get("/provider-events")
async def provider_events(
    connection: Database,
    provider: Literal["usgs", "emsc", "isc"] | None = None,
    aoi: str | None = Query(None, max_length=64),
    start: UtcTime | None = None,
    end: UtcTime | None = None,
    bbox: str | None = Query(None, max_length=90),
    min_magnitude: float | None = Query(None, ge=-10, le=15),
    max_magnitude: float | None = Query(None, ge=-10, le=15),
    magnitude_type: str | None = Query(None, max_length=32),
    review_status: str | None = Query(None, max_length=24),
    limit: Limit = 50,
    offset: Offset = 0,
) -> dict[str, Any]:
    if (start and end and start >= end) or (
        min_magnitude is not None
        and max_magnitude is not None
        and min_magnitude > max_magnitude
    ):
        raise HTTPException(422, "Invalid catalog filter range")
    if aoi is not None and aoi not in AOI_BY_KEY:
        raise HTTPException(404, "Unknown earthquake research AOI")

    clauses: list[str] = []
    params: dict[str, Any] = {"limit": limit + 1, "offset": offset}
    for name, value, cond in (
        ("provider", provider, "r.provider = :provider"),
        ("start", start, "r.origin_time >= :start"),
        ("end", end, "r.origin_time < :end"),
        ("min_mag", min_magnitude, "r.magnitude >= :min_mag"),
        ("max_mag", max_magnitude, "r.magnitude <= :max_mag"),
        ("mag_type", magnitude_type, "r.magnitude_type = :mag_type"),
        ("rev_status", review_status, "r.review_status = :rev_status"),
    ):
        if value is not None:
            params[name] = value
            clauses.append(cond)

    if aoi is not None:
        bounds = AOI_BY_KEY[aoi].bounds_wgs84
        params.update(
            aoi_w=bounds.west,
            aoi_s=bounds.south,
            aoi_e=bounds.east,
            aoi_n=bounds.north,
        )
        clauses.append(
            "r.longitude BETWEEN :aoi_w AND :aoi_e AND r.latitude BETWEEN :aoi_s AND :aoi_n"
        )
    if bbox is not None:
        west, south, east, north = _parse_bbox_query(bbox)
        params.update(west=west, south=south, east=east, north=north)
        clauses.append(
            "r.longitude BETWEEN :west AND :east AND r.latitude BETWEEN :south AND :north"
        )

    # Return latest revision per (provider, provider_event_id).
    clauses.append(
        """
        r.provider_revision_id = (
            SELECT other.provider_revision_id
            FROM science.earthquake_provider_records other
            JOIN science.source_revisions osr ON osr.id = other.source_revision_id
            WHERE other.provider = r.provider
              AND other.provider_event_id = r.provider_event_id
            ORDER BY other.updated_at DESC NULLS LAST, osr.revision DESC
            LIMIT 1
        )
        """
    )

    sql = SELECT_PROVIDER_RECORD + " AND " + " AND ".join(clauses)
    rows = (
        (
            await connection.execute(
                text(
                    sql
                    + " ORDER BY r.origin_time DESC, r.provider, r.provider_event_id "
                    "LIMIT :limit OFFSET :offset"
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    return {
        **SCIENTIFIC_ENVELOPE,
        "items": [_format_record(row) for row in rows[:limit]],
        "next_offset": offset + limit
        if len(rows) > limit and offset + limit <= 10000
        else None,
    }


@router.get("/provider-events/{provider}/{provider_event_id}")
async def provider_event_detail(
    provider: Literal["usgs", "emsc", "isc"],
    provider_event_id: str,
    connection: Database,
) -> dict[str, Any]:
    row = (
        (
            await connection.execute(
                text(
                    SELECT_PROVIDER_RECORD
                    + """
                    AND r.provider = :provider AND r.provider_event_id = :ext_id
                    ORDER BY r.updated_at DESC NULLS LAST, sr.revision DESC
                    LIMIT 1
                    """
                ),
                {"provider": provider, "ext_id": provider_event_id},
            )
        )
        .mappings()
        .first()
    )
    if row is None:
        raise HTTPException(404, "Provider earthquake event not found")
    return {**SCIENTIFIC_ENVELOPE, "item": _format_record(row)}


@router.get("/provider-events/{provider}/{provider_event_id}/revisions")
async def provider_event_revisions(
    provider: Literal["usgs", "emsc", "isc"],
    provider_event_id: str,
    connection: Database,
    limit: Limit = 50,
    offset: Offset = 0,
) -> dict[str, Any]:
    rows = (
        (
            await connection.execute(
                text(
                    SELECT_PROVIDER_RECORD
                    + """
                    AND r.provider = :provider AND r.provider_event_id = :ext_id
                    ORDER BY sr.revision DESC
                    LIMIT :limit OFFSET :offset
                    """
                ),
                {
                    "provider": provider,
                    "ext_id": provider_event_id,
                    "limit": limit + 1,
                    "offset": offset,
                },
            )
        )
        .mappings()
        .all()
    )
    if not rows and offset == 0:
        raise HTTPException(404, "Provider earthquake event not found")
    return {
        **SCIENTIFIC_ENVELOPE,
        "items": [_format_record(row) for row in rows[:limit]],
        "next_offset": offset + limit
        if len(rows) > limit and offset + limit <= 10000
        else None,
    }


@router.get("/provider-events/{provider}/{provider_event_id}/provenance")
async def provider_event_provenance(
    provider: Literal["usgs", "emsc", "isc"],
    provider_event_id: str,
    connection: Database,
) -> dict[str, Any]:
    rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT r.provider_revision_id, sr.revision, sr.checksum AS content_sha256,
                           sr.ingested_at, sr.published_at, sr.available_at, sr.evidence,
                           p.id AS provenance_id, p.processing_step, p.software_version,
                           p.config_hash, p.input_checksum, p.created_at AS provenance_created_at,
                           a.id AS acquisition_run_id, a.product_id, a.aoi_key,
                           a.window_start, a.window_end, a.cutoff_at, a.http_status,
                           a.raw_sha256, a.normalized_sha256, a.license_ref, a.attribution
                    FROM science.earthquake_provider_records r
                    JOIN science.source_revisions sr ON sr.id = r.source_revision_id
                    JOIN science.provenance_records p
                      ON p.id = r.provenance_id AND p.source_revision_id = r.source_revision_id
                    JOIN science.earthquake_acquisition_runs a ON a.id = r.acquisition_run_id
                    WHERE r.provider = :provider AND r.provider_event_id = :ext_id
                    ORDER BY sr.revision DESC
                    """
                ),
                {"provider": provider, "ext_id": provider_event_id},
            )
        )
        .mappings()
        .all()
    )
    if not rows:
        raise HTTPException(404, "Provider earthquake event not found")
    return {
        **SCIENTIFIC_ENVELOPE,
        "items": [dict(row) for row in rows],
    }


# ---------------------------------------------------------------------------
# EQ-2 Read-Only Historical Catalogue & Multi-Source Reconciliation Endpoints
# ---------------------------------------------------------------------------


@router.get("/historical/readiness")
async def historical_catalogue_readiness(connection: Database) -> dict[str, Any]:
    runs = (
        (
            await connection.execute(
                text(
                    """
                    SELECT count(*) AS reconciliation_runs,
                           max(created_at) AS latest_reconciliation_at
                    FROM science.earthquake_reconciliation_runs
                    """
                )
            )
        )
        .mappings()
        .one()
    )
    canon = (
        (
            await connection.execute(
                text(
                    """
                    SELECT count(*) AS canonical_events,
                           count(*) FILTER (WHERE provider_count > 1) AS multi_source_events
                    FROM science.canonical_earthquake_events
                    """
                )
            )
        )
        .mappings()
        .one()
    )
    amb = (
        (
            await connection.execute(
                text(
                    """
                    SELECT count(*) AS pending_ambiguous
                    FROM science.earthquake_ambiguous_reviews
                    WHERE decision_status = 'PENDING_REVIEW'
                    """
                )
            )
        )
        .mappings()
        .one()
    )
    return {
        **SCIENTIFIC_ENVELOPE,
        "reconciliation_runs": runs["reconciliation_runs"],
        "latest_reconciliation_at": runs["latest_reconciliation_at"],
        "canonical_events": canon["canonical_events"],
        "multi_source_events": canon["multi_source_events"],
        "pending_ambiguous_reviews": amb["pending_ambiguous"],
        "completeness_analysis_status": "DEFERRED_EQ4",
    }


@router.get("/historical/snapshots")
async def historical_snapshots(
    connection: Database, limit: Limit = 20, offset: Offset = 0
) -> dict[str, Any]:
    rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT id, provider, product_id, aoi_key, window_start, window_end,
                           cutoff_at, retrieved_at, http_status, downloaded_count,
                           valid_count, invalid_count, response_bytes, raw_sha256,
                           normalized_sha256, license_ref, attribution,
                           automatic_collection_enabled
                    FROM science.earthquake_acquisition_runs
                    ORDER BY retrieved_at DESC, id
                    LIMIT :limit OFFSET :offset
                    """
                ),
                {"limit": limit + 1, "offset": offset},
            )
        )
        .mappings()
        .all()
    )
    return {
        **SCIENTIFIC_ENVELOPE,
        "items": [dict(r) for r in rows[:limit]],
        "next_offset": offset + limit
        if len(rows) > limit and offset + limit <= 10000
        else None,
    }


@router.get("/canonical-events")
async def canonical_events(
    connection: Database,
    run_id: UUID | None = None,
    aoi: str | None = Query(None, max_length=64),
    start: UtcTime | None = None,
    end: UtcTime | None = None,
    min_magnitude: float | None = Query(None, ge=-10, le=15),
    max_magnitude: float | None = Query(None, ge=-10, le=15),
    reconciliation_status: Literal["SINGLE_SOURCE", "CONFIRMED_MULTI_SOURCE"]
    | None = None,
    limit: Limit = 50,
    offset: Offset = 0,
) -> dict[str, Any]:
    if (start and end and start >= end) or (
        min_magnitude is not None
        and max_magnitude is not None
        and min_magnitude > max_magnitude
    ):
        raise HTTPException(422, "Invalid canonical catalog filter range")
    if aoi is not None and aoi not in AOI_BY_KEY:
        raise HTTPException(404, "Unknown earthquake research AOI")

    clauses: list[str] = ["1=1"]
    params: dict[str, Any] = {"limit": limit + 1, "offset": offset}
    for name, value, cond in (
        ("run_id", run_id, "c.reconciliation_run_id = :run_id"),
        ("start", start, "c.origin_time >= :start"),
        ("end", end, "c.origin_time < :end"),
        ("min_mag", min_magnitude, "c.magnitude >= :min_mag"),
        ("max_mag", max_magnitude, "c.magnitude <= :max_mag"),
        ("rec_status", reconciliation_status, "c.reconciliation_status = :rec_status"),
    ):
        if value is not None:
            params[name] = value
            clauses.append(cond)
    if aoi is not None:
        bounds = AOI_BY_KEY[aoi].bounds_wgs84
        params.update(
            aoi_w=bounds.west, aoi_s=bounds.south, aoi_e=bounds.east, aoi_n=bounds.north
        )
        clauses.append(
            "c.longitude BETWEEN :aoi_w AND :aoi_e AND c.latitude BETWEEN :aoi_s AND :aoi_n"
        )

    rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT c.id, c.canonical_event_id, c.reconciliation_run_id,
                           c.canonical_revision_checksum, c.preferred_provider,
                           c.preferred_provider_event_id, c.origin_time,
                           c.latitude, c.longitude, c.depth_km, c.depth_fixed,
                           c.magnitude, c.magnitude_type, c.review_status,
                           c.source_preference_version, c.reconciliation_algorithm_version,
                           c.provider_count, c.providers_present, c.member_identities,
                           c.magnitude_types_present, c.max_time_diff_s,
                           c.max_distance_km, c.max_mag_diff, c.depth_range_km,
                           c.reconciliation_status, c.as_of_eligible,
                           c.official_warning, c.official_early_warning
                    FROM science.canonical_earthquake_events c
                    WHERE """
                    + " AND ".join(clauses)
                    + " ORDER BY c.origin_time DESC, c.canonical_event_id LIMIT :limit OFFSET :offset"
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    return {
        **SCIENTIFIC_ENVELOPE,
        "items": [dict(r) for r in rows[:limit]],
        "next_offset": offset + limit
        if len(rows) > limit and offset + limit <= 10000
        else None,
    }


@router.get("/canonical-events/{canonical_event_id}")
async def canonical_event_detail(
    canonical_event_id: UUID, connection: Database
) -> dict[str, Any]:
    row = (
        (
            await connection.execute(
                text(
                    """
                    SELECT c.*
                    FROM science.canonical_earthquake_events c
                    WHERE c.canonical_event_id = :cid
                    ORDER BY c.created_at DESC
                    LIMIT 1
                    """
                ),
                {"cid": canonical_event_id},
            )
        )
        .mappings()
        .first()
    )
    if row is None:
        raise HTTPException(404, "Canonical earthquake event not found")
    return {**SCIENTIFIC_ENVELOPE, "item": dict(row)}


@router.get("/canonical-events/{canonical_event_id}/providers")
async def canonical_event_providers(
    canonical_event_id: UUID, connection: Database
) -> dict[str, Any]:
    row = (
        (
            await connection.execute(
                text(
                    """
                    SELECT canonical_event_id, reconciliation_run_id,
                           preferred_provider, preferred_provider_event_id,
                           providers_present, member_identities,
                           magnitude_types_present, max_time_diff_s,
                           max_distance_km, max_mag_diff, depth_range_km
                    FROM science.canonical_earthquake_events
                    WHERE canonical_event_id = :cid
                    ORDER BY created_at DESC
                    LIMIT 1
                    """
                ),
                {"cid": canonical_event_id},
            )
        )
        .mappings()
        .first()
    )
    if row is None:
        raise HTTPException(404, "Canonical earthquake event not found")
    return {**SCIENTIFIC_ENVELOPE, "item": dict(row)}


@router.get("/reconciliation/runs")
async def reconciliation_runs(
    connection: Database, limit: Limit = 20, offset: Offset = 0
) -> dict[str, Any]:
    rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT *
                    FROM science.earthquake_reconciliation_runs
                    ORDER BY created_at DESC, id
                    LIMIT :limit OFFSET :offset
                    """
                ),
                {"limit": limit + 1, "offset": offset},
            )
        )
        .mappings()
        .all()
    )
    return {
        **SCIENTIFIC_ENVELOPE,
        "items": [dict(r) for r in rows[:limit]],
        "next_offset": offset + limit
        if len(rows) > limit and offset + limit <= 10000
        else None,
    }


@router.get("/reconciliation/ambiguous-queue")
async def reconciliation_ambiguous_queue(
    connection: Database,
    run_id: UUID | None = None,
    decision_status: Literal[
        "PENDING_REVIEW", "ADJUDICATED_MATCH", "ADJUDICATED_DISTINCT"
    ]
    | None = None,
    limit: Limit = 50,
    offset: Offset = 0,
) -> dict[str, Any]:
    clauses = ["1=1"]
    params: dict[str, Any] = {"limit": limit + 1, "offset": offset}
    if run_id is not None:
        clauses.append("reconciliation_run_id = :run_id")
        params["run_id"] = run_id
    if decision_status is not None:
        clauses.append("decision_status = :status")
        params["status"] = decision_status
    rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT *
                    FROM science.earthquake_ambiguous_reviews
                    WHERE """
                    + " AND ".join(clauses)
                    + " ORDER BY created_at DESC, review_id LIMIT :limit OFFSET :offset"
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    return {
        **SCIENTIFIC_ENVELOPE,
        "note": "Ambiguous pairs are NOT merged into canonical events.",
        "items": [dict(r) for r in rows[:limit]],
        "next_offset": offset + limit
        if len(rows) > limit and offset + limit <= 10000
        else None,
    }


@router.get("/reconciliation/evidence")
async def reconciliation_evidence(
    connection: Database,
    run_id: UUID | None = None,
    decision: str | None = Query(None, max_length=32),
    limit: Limit = 50,
    offset: Offset = 0,
) -> dict[str, Any]:
    clauses = ["1=1"]
    params: dict[str, Any] = {"limit": limit + 1, "offset": offset}
    if run_id is not None:
        clauses.append("reconciliation_run_id = :run_id")
        params["run_id"] = run_id
    if decision is not None:
        clauses.append("decision = :decision")
        params["decision"] = decision
    rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT *
                    FROM science.earthquake_match_evidence
                    WHERE """
                    + " AND ".join(clauses)
                    + " ORDER BY created_at DESC, pair_id LIMIT :limit OFFSET :offset"
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    return {
        **SCIENTIFIC_ENVELOPE,
        "compatibility_score_is_probability": False,
        "items": [dict(r) for r in rows[:limit]],
        "next_offset": offset + limit
        if len(rows) > limit and offset + limit <= 10000
        else None,
    }


# ---------------------------------------------------------------------------
# EQ-3 Read-Only Active Faults & Geodesic Proximity Endpoints
# ---------------------------------------------------------------------------


@router.get("/faults/readiness")
async def faults_readiness(connection: Database) -> dict[str, Any]:
    from .faults import get_fault_readiness

    readiness = get_fault_readiness()
    counts = (
        (
            await connection.execute(
                text(
                    """
                    SELECT count(*) AS dataset_count,
                           coalesce(sum(valid_buffered_segments), 0) AS segment_count
                    FROM science.earthquake_fault_datasets
                    """
                )
            )
        )
        .mappings()
        .one()
    )
    return {
        **SCIENTIFIC_ENVELOPE,
        "readiness": readiness.model_dump(mode="json"),
        "persisted_datasets": counts["dataset_count"],
        "persisted_segments": counts["segment_count"],
    }


@router.get("/faults/datasets")
async def faults_datasets(
    connection: Database, limit: Limit = 20, offset: Offset = 0
) -> dict[str, Any]:
    rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT *
                    FROM science.earthquake_fault_datasets
                    ORDER BY retrieved_at DESC, id
                    LIMIT :limit OFFSET :offset
                    """
                ),
                {"limit": limit + 1, "offset": offset},
            )
        )
        .mappings()
        .all()
    )
    return {
        **SCIENTIFIC_ENVELOPE,
        "items": [dict(r) for r in rows[:limit]],
        "next_offset": offset + limit
        if len(rows) > limit and offset + limit <= 10000
        else None,
    }


@router.get("/faults/segments")
async def faults_segments(
    connection: Database,
    dataset_id: UUID | None = None,
    aoi: Literal["eq-aoi-aegean-v1", "eq-aoi-mugla-offshore-v1"] | None = None,
    slip_type: str | None = Query(None, max_length=64),
    limit: Limit = 50,
    offset: Offset = 0,
) -> dict[str, Any]:
    clauses = ["1=1"]
    params: dict[str, Any] = {"limit": limit + 1, "offset": offset}
    if dataset_id is not None:
        clauses.append("dataset_id = :dataset_id")
        params["dataset_id"] = dataset_id
    if aoi == "eq-aoi-aegean-v1":
        clauses.append("intersects_aegean_aoi = true")
    elif aoi == "eq-aoi-mugla-offshore-v1":
        clauses.append("intersects_mugla_offshore = true")
    if slip_type is not None:
        clauses.append("slip_type = :slip_type")
        params["slip_type"] = slip_type

    rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT id, dataset_id, catalog_id, catalog_name, fault_name, slip_type,
                           intersects_aegean_aoi, intersects_aegean_buffer, intersects_mugla_offshore,
                           raw_geometry_sha256, geodesic_length_km,
                           bbox_west, bbox_south, bbox_east, bbox_north,
                           uncertainty, source_reference, was_repaired, repair_reason,
                           validation_status, is_duplicate_flagged,
                           as_of_eligible, official_warning, official_early_warning
                    FROM science.earthquake_fault_segments
                    WHERE """
                    + " AND ".join(clauses)
                    + " ORDER BY catalog_id, id LIMIT :limit OFFSET :offset"
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    return {
        **SCIENTIFIC_ENVELOPE,
        "items": [dict(r) for r in rows[:limit]],
        "next_offset": offset + limit
        if len(rows) > limit and offset + limit <= 10000
        else None,
    }


@router.get("/faults/segments/{segment_id}")
async def fault_segment_detail(
    segment_id: UUID, connection: Database
) -> dict[str, Any]:
    row = (
        (
            await connection.execute(
                text(
                    """
                    SELECT id, dataset_id, catalog_id, catalog_name, fault_name, slip_type,
                           intersects_aegean_aoi, intersects_aegean_buffer, intersects_mugla_offshore,
                           raw_geometry_sha256, ST_AsText(raw_geometry) AS raw_geometry_wkt,
                           ST_AsText(derived_clipped_geometry) AS derived_clipped_wkt,
                           geodesic_length_km, bbox_west, bbox_south, bbox_east, bbox_north,
                           uncertainty, source_reference, was_repaired, repair_reason,
                           validation_status, is_duplicate_flagged,
                           as_of_eligible, official_warning, official_early_warning
                    FROM science.earthquake_fault_segments
                    WHERE id = :segment_id
                    """
                ),
                {"segment_id": segment_id},
            )
        )
        .mappings()
        .first()
    )
    if row is None:
        raise HTTPException(404, "Active fault segment not found")
    return {**SCIENTIFIC_ENVELOPE, "segment": dict(row)}


@router.get("/faults/segments/{segment_id}/provenance")
async def fault_segment_provenance(
    segment_id: UUID, connection: Database
) -> dict[str, Any]:
    seg = (
        (
            await connection.execute(
                text(
                    """
                    SELECT s.id, s.catalog_id, s.raw_geometry_sha256, s.source_reference,
                           s.was_repaired, s.repair_reason, s.validation_status,
                           d.dataset_code, d.pinned_commit_sha, d.doi, d.license_spdx,
                           d.share_alike_required, d.attribution, d.raw_file_sha256,
                           d.outer_buffer_policy_version, d.outer_buffer_deg
                    FROM science.earthquake_fault_segments s
                    JOIN science.earthquake_fault_datasets d ON d.id = s.dataset_id
                    WHERE s.id = :segment_id
                    """
                ),
                {"segment_id": segment_id},
            )
        )
        .mappings()
        .first()
    )
    if seg is None:
        raise HTTPException(404, "Active fault segment not found")
    revs = (
        (
            await connection.execute(
                text(
                    """
                    SELECT id, geometry_role, crs, geometry_type, vertex_count,
                           geodesic_length_km, was_repaired, repair_reason,
                           aoi_code, outer_buffer_deg, geometry_sha256, created_at
                    FROM science.earthquake_fault_geometry_revisions
                    WHERE segment_id = :segment_id
                    ORDER BY geometry_role, created_at
                    """
                ),
                {"segment_id": segment_id},
            )
        )
        .mappings()
        .all()
    )
    return {
        **SCIENTIFIC_ENVELOPE,
        "provenance": dict(seg),
        "geometry_revisions": [dict(r) for r in revs],
    }


@router.get("/faults/geojson")
async def faults_geojson(
    connection: Database,
    dataset_id: UUID | None = None,
    west: float | None = Query(None, ge=-180, le=180),
    south: float | None = Query(None, ge=-90, le=90),
    east: float | None = Query(None, ge=-180, le=180),
    north: float | None = Query(None, ge=-90, le=90),
    geometry_mode: Literal["raw", "clipped"] = "clipped",
    limit: int = Query(200, ge=1, le=500),
) -> dict[str, Any]:
    import json as _json

    from .faults import MAX_GEOJSON_RESPONSE_BYTES

    bbox_vals = (west, south, east, north)
    if any(v is not None for v in bbox_vals):
        if not all(v is not None for v in bbox_vals) or west >= east or south >= north:  # type: ignore[operator]
            raise HTTPException(422, "Invalid bounding box parameters")

    ds_query = (
        "SELECT * FROM science.earthquake_fault_datasets WHERE id = :ds_id"
        if dataset_id is not None
        else "SELECT * FROM science.earthquake_fault_datasets ORDER BY retrieved_at DESC LIMIT 1"
    )
    ds = (
        (
            await connection.execute(
                text(ds_query), {"ds_id": dataset_id} if dataset_id is not None else {}
            )
        )
        .mappings()
        .first()
    )
    if ds is None:
        raise HTTPException(404, "No active fault dataset persisted")

    clauses = ["dataset_id = :dataset_id"]
    params: dict[str, Any] = {"dataset_id": ds["id"], "limit": limit + 1}
    if all(v is not None for v in bbox_vals):
        clauses.append(
            "NOT (bbox_east < :west OR bbox_west > :east OR bbox_north < :south OR bbox_south > :north)"
        )
        params.update({"west": west, "south": south, "east": east, "north": north})

    geom_expr = (
        "COALESCE(derived_clipped_geometry, raw_geometry)"
        if geometry_mode == "clipped"
        else "raw_geometry"
    )
    rows = (
        (
            await connection.execute(
                text(
                    f"""
                    SELECT id, catalog_id, catalog_name, fault_name, slip_type,
                           geodesic_length_km, intersects_aegean_aoi, intersects_mugla_offshore,
                           validation_status, ST_AsGeoJSON({geom_expr}, 6) AS geom_json
                    FROM science.earthquake_fault_segments
                    WHERE """
                    + " AND ".join(clauses)
                    + " ORDER BY catalog_id, id LIMIT :limit"
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    truncated = len(rows) > limit
    features = [
        {
            "type": "Feature",
            "id": str(r["id"]),
            "geometry": _json.loads(r["geom_json"]),
            "properties": {
                "segment_id": str(r["id"]),
                "catalog_id": r["catalog_id"],
                "catalog_name": r["catalog_name"],
                "fault_name": r["fault_name"],
                "slip_type": r["slip_type"],
                "geodesic_length_km": r["geodesic_length_km"],
                "intersects_aegean_aoi": r["intersects_aegean_aoi"],
                "intersects_mugla_offshore": r["intersects_mugla_offshore"],
                "validation_status": r["validation_status"],
                "license_spdx": ds["license_spdx"],
            },
        }
        for r in rows[:limit]
    ]
    payload = {
        "type": "FeatureCollection",
        "metadata": {
            "dataset_id": str(ds["id"]),
            "dataset_code": ds["dataset_code"],
            "pinned_commit_sha": ds["pinned_commit_sha"],
            "doi": ds["doi"],
            "license_spdx": ds["license_spdx"],
            "share_alike_required": ds["share_alike_required"],
            "attribution": ds["attribution"],
            "geometry_mode": geometry_mode,
            "feature_count": len(features),
            "truncated": truncated,
            **SCIENTIFIC_ENVELOPE,
        },
        "features": features,
    }
    encoded_size = len(_json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    if encoded_size > MAX_GEOJSON_RESPONSE_BYTES:
        raise HTTPException(
            413,
            "GeoJSON payload exceeds 2 MiB response limit; narrow bbox or reduce limit.",
        )
    return payload


@router.get("/canonical-events/{canonical_event_id}/fault-proximity")
async def canonical_event_fault_proximity(
    canonical_event_id: UUID,
    connection: Database,
    dataset_id: UUID | None = None,
) -> dict[str, Any]:
    event = (
        (
            await connection.execute(
                text(
                    """
                    SELECT canonical_event_id, origin_time, latitude, longitude, depth_km,
                           magnitude, magnitude_type, preferred_provider, preferred_provider_event_id
                    FROM science.canonical_earthquake_events
                    WHERE canonical_event_id = :cid
                    ORDER BY created_at DESC
                    LIMIT 1
                    """
                ),
                {"cid": canonical_event_id},
            )
        )
        .mappings()
        .first()
    )
    if event is None:
        raise HTTPException(404, "Canonical earthquake event not found")

    prox_clauses = ["event_id = :eid"]
    prox_params: dict[str, Any] = {"eid": str(canonical_event_id)}
    if dataset_id is not None:
        prox_clauses.append("dataset_id = :dataset_id")
        prox_params["dataset_id"] = dataset_id

    persisted = (
        (
            await connection.execute(
                text(
                    """
                    SELECT *
                    FROM science.earthquake_fault_proximity_results
                    WHERE """
                    + " AND ".join(prox_clauses)
                    + " ORDER BY created_at DESC LIMIT 1"
                ),
                prox_params,
            )
        )
        .mappings()
        .first()
    )
    if persisted is not None:
        return {
            **SCIENTIFIC_ENVELOPE,
            "source": "PERSISTED",
            "proximity": dict(persisted),
        }

    ds_query = (
        "SELECT * FROM science.earthquake_fault_datasets WHERE id = :ds_id"
        if dataset_id is not None
        else "SELECT * FROM science.earthquake_fault_datasets ORDER BY retrieved_at DESC LIMIT 1"
    )
    ds = (
        (
            await connection.execute(
                text(ds_query), {"ds_id": dataset_id} if dataset_id is not None else {}
            )
        )
        .mappings()
        .first()
    )
    if ds is None:
        return {
            **SCIENTIFIC_ENVELOPE,
            "source": "COMPUTED_ON_DEMAND",
            "proximity": {
                "event_id": str(canonical_event_id),
                "dataset_id": None,
                "distance_m": None,
                "distance_km": None,
                "distance_metric": "WGS84_GEODESIC_SURFACE_2D_POINT_TO_LINE",
                "is_3d_fault_plane_distance": False,
                "coverage_status": "INSUFFICIENT_FAULT_COVERAGE",
                "boundary_warning": "No active fault dataset persisted.",
                "fault_association_confirmed": False,
                "causal_attribution": "NOT_ESTABLISHED",
                "official_warning": False,
                "official_early_warning": False,
                "as_of_eligible": False,
            },
        }

    from afet360_api.science.spatial import BoundingBox
    from .faults import FAULT_PROXIMITY_METHOD_VERSION, distance_to_bbox_boundary_km

    lon = float(event["longitude"])
    lat = float(event["latitude"])
    bounds = BoundingBox(
        west=float(ds["coverage_west"]),
        south=float(ds["coverage_south"]),
        east=float(ds["coverage_east"]),
        north=float(ds["coverage_north"]),
    )
    if not (bounds.west <= lon <= bounds.east and bounds.south <= lat <= bounds.north):
        return {
            **SCIENTIFIC_ENVELOPE,
            "source": "COMPUTED_ON_DEMAND",
            "proximity": {
                "event_id": str(canonical_event_id),
                "dataset_id": str(ds["id"]),
                "event_latitude": lat,
                "event_longitude": lon,
                "event_depth_km": event["depth_km"],
                "distance_m": None,
                "distance_km": None,
                "distance_metric": "WGS84_GEODESIC_SURFACE_2D_POINT_TO_LINE",
                "is_3d_fault_plane_distance": False,
                "coverage_status": "INSUFFICIENT_FAULT_COVERAGE",
                "boundary_warning": "Event lies outside active fault dataset buffered coverage bounds.",
                "fault_association_confirmed": False,
                "causal_attribution": "NOT_ESTABLISHED",
                "official_warning": False,
                "official_early_warning": False,
                "as_of_eligible": False,
                "method_version": FAULT_PROXIMITY_METHOD_VERSION,
            },
        }

    nearest = (
        (
            await connection.execute(
                text(
                    """
                    SELECT id, catalog_id, slip_type,
                           ST_Distance(
                               raw_geometry::geography,
                               ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography
                           ) AS distance_m,
                           ST_Y(ST_ClosestPoint(raw_geometry, ST_SetSRID(ST_MakePoint(:lon, :lat), 4326))) AS near_lat,
                           ST_X(ST_ClosestPoint(raw_geometry, ST_SetSRID(ST_MakePoint(:lon, :lat), 4326))) AS near_lon
                    FROM science.earthquake_fault_segments
                    WHERE dataset_id = :ds_id
                    ORDER BY raw_geometry::geography <-> ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography
                    LIMIT 1
                    """
                ),
                {"ds_id": ds["id"], "lon": lon, "lat": lat},
            )
        )
        .mappings()
        .first()
    )
    if nearest is None:
        return {
            **SCIENTIFIC_ENVELOPE,
            "source": "COMPUTED_ON_DEMAND",
            "proximity": {
                "event_id": str(canonical_event_id),
                "dataset_id": str(ds["id"]),
                "distance_m": None,
                "distance_km": None,
                "coverage_status": "INSUFFICIENT_FAULT_COVERAGE",
                "boundary_warning": "No fault segments found in dataset.",
                "is_3d_fault_plane_distance": False,
                "fault_association_confirmed": False,
                "causal_attribution": "NOT_ESTABLISHED",
                "official_warning": False,
                "official_early_warning": False,
                "as_of_eligible": False,
            },
        }

    dist_m = round(float(nearest["distance_m"]), 2)
    dist_km = round(dist_m / 1000.0, 4)
    dist_bound_km = distance_to_bbox_boundary_km(lon, lat, bounds)
    cov_status = "BOUNDARY_LIMITED" if dist_km > dist_bound_km else "OK"
    warning = (
        f"Nearest mapped fault ({dist_km:.2f} km) is farther than coverage boundary ({dist_bound_km:.2f} km)."
        if cov_status == "BOUNDARY_LIMITED"
        else None
    )
    return {
        **SCIENTIFIC_ENVELOPE,
        "source": "COMPUTED_ON_DEMAND",
        "proximity": {
            "event_id": str(canonical_event_id),
            "dataset_id": str(ds["id"]),
            "event_latitude": lat,
            "event_longitude": lon,
            "event_depth_km": event["depth_km"],
            "nearest_segment_id": str(nearest["id"]),
            "nearest_catalog_id": nearest["catalog_id"],
            "nearest_slip_type": nearest["slip_type"],
            "nearest_point_latitude": round(float(nearest["near_lat"]), 6),
            "nearest_point_longitude": round(float(nearest["near_lon"]), 6),
            "distance_m": dist_m,
            "distance_km": dist_km,
            "distance_metric": "WGS84_GEODESIC_SURFACE_2D_POINT_TO_LINE",
            "is_3d_fault_plane_distance": False,
            "distance_to_coverage_boundary_km": dist_bound_km,
            "coverage_status": cov_status,
            "boundary_warning": warning,
            "fault_association_confirmed": False,
            "causal_attribution": "NOT_ESTABLISHED",
            "official_warning": False,
            "official_early_warning": False,
            "as_of_eligible": False,
            "method_version": FAULT_PROXIMITY_METHOD_VERSION,
        },
    }


# ---------------------------------------------------------------------------
# EQ-4 Read-Only Catalogue Completeness & Seismicity Analytics Endpoints (11)
# ---------------------------------------------------------------------------


@router.get("/analytics/readiness")
async def analytics_readiness(connection: Database) -> dict[str, Any]:
    from .seismicity import get_seismicity_readiness

    readiness = get_seismicity_readiness()
    counts = (
        (
            await connection.execute(
                text(
                    """
                    SELECT count(*) AS analysis_runs,
                           count(DISTINCT snapshot_label) AS snapshots_analyzed
                    FROM science.earthquake_analysis_runs
                    """
                )
            )
        )
        .mappings()
        .one()
    )
    return {
        **SCIENTIFIC_ENVELOPE,
        "readiness": readiness.model_dump(mode="json"),
        "persisted_analysis_runs": counts["analysis_runs"],
        "snapshots_analyzed": counts["snapshots_analyzed"],
    }


@router.get("/analytics/runs")
async def analytics_runs(
    connection: Database,
    snapshot_label: str | None = Query(None, max_length=96),
    aoi_code: str | None = Query(None, max_length=64),
    magnitude_type_group: str | None = Query(None, max_length=64),
    limit: Limit = 50,
    offset: Offset = 0,
) -> dict[str, Any]:
    clauses = ["1=1"]
    params: dict[str, Any] = {"limit": limit + 1, "offset": offset}
    if snapshot_label is not None:
        clauses.append("snapshot_label = :snapshot_label")
        params["snapshot_label"] = snapshot_label
    if aoi_code is not None:
        clauses.append("aoi_code = :aoi_code")
        params["aoi_code"] = aoi_code
    if magnitude_type_group is not None:
        clauses.append("magnitude_type_group = :magnitude_type_group")
        params["magnitude_type_group"] = magnitude_type_group
    rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT id, cohort_id, snapshot_label, aoi_code, start_time, end_time,
                           observation_years, magnitude_type_group, acquisition_magnitude_floor,
                           reconciliation_policy, depth_policy, total_records, eligible_records,
                           excluded_records, input_checksum, output_checksum,
                           official_warning, official_early_warning, as_of_eligible, created_at
                    FROM science.earthquake_analysis_runs
                    WHERE """
                    + " AND ".join(clauses)
                    + " ORDER BY created_at DESC, id LIMIT :limit OFFSET :offset"
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    return {
        **SCIENTIFIC_ENVELOPE,
        "items": [dict(r) for r in rows[:limit]],
        "next_offset": offset + limit if len(rows) > limit and offset + limit <= 10000 else None,
    }


@router.get("/analytics/cohorts")
async def analytics_cohorts(
    connection: Database,
    snapshot_label: str | None = Query(None, max_length=96),
    limit: Limit = 50,
    offset: Offset = 0,
) -> dict[str, Any]:
    clauses = ["1=1"]
    params: dict[str, Any] = {"limit": limit + 1, "offset": offset}
    if snapshot_label is not None:
        clauses.append("snapshot_label = :snapshot_label")
        params["snapshot_label"] = snapshot_label
    rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT id AS run_id, cohort_id, snapshot_label, aoi_code,
                           magnitude_type_group, acquisition_magnitude_floor,
                           eligible_records, cohort_payload, created_at
                    FROM science.earthquake_analysis_runs
                    WHERE """
                    + " AND ".join(clauses)
                    + " ORDER BY created_at DESC, id LIMIT :limit OFFSET :offset"
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    return {
        **SCIENTIFIC_ENVELOPE,
        "items": [dict(r) for r in rows[:limit]],
        "next_offset": offset + limit if len(rows) > limit and offset + limit <= 10000 else None,
    }


async def _fetch_analysis_run(connection: Database, run_id: UUID | None) -> dict[str, Any]:
    q = (
        "SELECT * FROM science.earthquake_analysis_runs WHERE id = :run_id"
        if run_id is not None
        else "SELECT * FROM science.earthquake_analysis_runs ORDER BY created_at DESC LIMIT 1"
    )
    row = (
        (await connection.execute(text(q), {"run_id": run_id} if run_id is not None else {}))
        .mappings()
        .first()
    )
    if row is None:
        raise HTTPException(404, "Earthquake seismicity analysis run not found")
    return dict(row)


@router.get("/analytics/magnitude-frequency")
async def analytics_magnitude_frequency(
    connection: Database, run_id: UUID | None = None
) -> dict[str, Any]:
    run = await _fetch_analysis_run(connection, run_id)
    return {
        **SCIENTIFIC_ENVELOPE,
        "run_id": str(run["id"]),
        "snapshot_label": run["snapshot_label"],
        "aoi_code": run["aoi_code"],
        "magnitude_type_group": run["magnitude_type_group"],
        "acquisition_magnitude_floor": run["acquisition_magnitude_floor"],
        "mfd": run["mfd_payload"],
    }


@router.get("/analytics/completeness")
async def analytics_completeness(
    connection: Database,
    run_id: UUID | None = None,
    method: Literal["MAXC", "GFT_90", "GFT_95", "MBS"] | None = None,
) -> dict[str, Any]:
    run = await _fetch_analysis_run(connection, run_id)
    clauses = ["analysis_run_id = :run_id"]
    params: dict[str, Any] = {"run_id": run["id"]}
    if method is not None:
        clauses.append("method = :method")
        params["method"] = method
    rows = (
        (
            await connection.execute(
                text(
                    "SELECT * FROM science.earthquake_completeness_estimates WHERE "
                    + " AND ".join(clauses)
                    + " ORDER BY method"
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    return {
        **SCIENTIFIC_ENVELOPE,
        "run_id": str(run["id"]),
        "snapshot_label": run["snapshot_label"],
        "aoi_code": run["aoi_code"],
        "magnitude_type_group": run["magnitude_type_group"],
        "estimates": [dict(r) for r in rows],
    }


@router.get("/analytics/completeness/temporal")
async def analytics_completeness_temporal(
    connection: Database,
    snapshot_label: str | None = Query(None, max_length=96),
    aoi_code: str | None = Query(None, max_length=64),
    limit: Limit = 50,
    offset: Offset = 0,
) -> dict[str, Any]:
    clauses = ["1=1"]
    params: dict[str, Any] = {"limit": limit + 1, "offset": offset}
    if snapshot_label is not None:
        clauses.append("r.snapshot_label = :snapshot_label")
        params["snapshot_label"] = snapshot_label
    if aoi_code is not None:
        clauses.append("r.aoi_code = :aoi_code")
        params["aoi_code"] = aoi_code
    rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT r.id AS run_id, r.snapshot_label, r.aoi_code, r.start_time, r.end_time,
                           r.magnitude_type_group, r.acquisition_magnitude_floor, r.eligible_records,
                           c.method, c.estimated_mc, c.effective_analysis_threshold,
                           c.censoring_status, c.method_validity, c.sample_count_above_mc
                    FROM science.earthquake_analysis_runs r
                    JOIN science.earthquake_completeness_estimates c ON c.analysis_run_id = r.id
                    WHERE """
                    + " AND ".join(clauses)
                    + " ORDER BY r.start_time ASC, c.method ASC LIMIT :limit OFFSET :offset"
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    return {
        **SCIENTIFIC_ENVELOPE,
        "items": [dict(r) for r in rows[:limit]],
        "next_offset": offset + limit if len(rows) > limit and offset + limit <= 10000 else None,
    }


@router.get("/analytics/completeness/spatial")
async def analytics_completeness_spatial(
    connection: Database,
    run_id: UUID | None = None,
    aoi_code: str | None = Query(None, max_length=64),
    limit: Limit = 100,
    offset: Offset = 0,
) -> dict[str, Any]:
    clauses = ["1=1"]
    params: dict[str, Any] = {"limit": limit + 1, "offset": offset}
    if run_id is not None:
        clauses.append("analysis_run_id = :run_id")
        params["run_id"] = run_id
    if aoi_code is not None:
        clauses.append("aoi_code = :aoi_code")
        params["aoi_code"] = aoi_code
    rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT id, analysis_run_id, cell_id, grid_version, aoi_code,
                           west, south, east, north, sample_count, analysis_method,
                           mc_estimate, mc_status, censoring_status, b_value,
                           b_ci95_lower, b_ci95_upper, b_status, boundary_effect,
                           land_offshore_class, provenance_ref
                    FROM science.earthquake_spatial_completeness_cells
                    WHERE """
                    + " AND ".join(clauses)
                    + " ORDER BY cell_id LIMIT :limit OFFSET :offset"
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    return {
        **SCIENTIFIC_ENVELOPE,
        "items": [dict(r) for r in rows[:limit]],
        "next_offset": offset + limit if len(rows) > limit and offset + limit <= 10000 else None,
    }


@router.get("/analytics/gutenberg-richter")
async def analytics_gutenberg_richter(
    connection: Database, run_id: UUID | None = None
) -> dict[str, Any]:
    run = await _fetch_analysis_run(connection, run_id)
    gr = (
        (
            await connection.execute(
                text(
                    "SELECT * FROM science.earthquake_gr_estimates WHERE analysis_run_id = :run_id LIMIT 1"
                ),
                {"run_id": run["id"]},
            )
        )
        .mappings()
        .first()
    )
    if gr is None:
        raise HTTPException(404, "Gutenberg-Richter estimate not found for run")
    return {
        **SCIENTIFIC_ENVELOPE,
        "run_id": str(run["id"]),
        "snapshot_label": run["snapshot_label"],
        "aoi_code": run["aoi_code"],
        "estimate": dict(gr),
    }


@router.get("/analytics/seismicity-rate")
async def analytics_seismicity_rate(
    connection: Database, run_id: UUID | None = None
) -> dict[str, Any]:
    run = await _fetch_analysis_run(connection, run_id)
    return {
        **SCIENTIFIC_ENVELOPE,
        "run_id": str(run["id"]),
        "snapshot_label": run["snapshot_label"],
        "aoi_code": run["aoi_code"],
        "seismicity_rate": run["rate_payload"],
    }


@router.get("/analytics/depth-distribution")
async def analytics_depth_distribution(
    connection: Database, run_id: UUID | None = None
) -> dict[str, Any]:
    run = await _fetch_analysis_run(connection, run_id)
    return {
        **SCIENTIFIC_ENVELOPE,
        "run_id": str(run["id"]),
        "snapshot_label": run["snapshot_label"],
        "aoi_code": run["aoi_code"],
        "depth_distribution": run["depth_payload"],
    }


@router.get("/analytics/inter-event-time")
async def analytics_inter_event_time(
    connection: Database, run_id: UUID | None = None
) -> dict[str, Any]:
    run = await _fetch_analysis_run(connection, run_id)
    return {
        **SCIENTIFIC_ENVELOPE,
        "run_id": str(run["id"]),
        "snapshot_label": run["snapshot_label"],
        "aoi_code": run["aoi_code"],
        "inter_event_time": run["inter_event_payload"],
    }
