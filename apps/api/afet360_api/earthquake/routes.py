"""Read-only EQ-1 earthquake source & catalogue foundation API routes.

Preserves all 5 Phase 2D /api/v1/earthquakes/* endpoints unchanged in
operational/earthquake_routes.py. Adds read-only provider readiness, research AOI,
provider event catalogue, detail, revision history, and provenance endpoints.
No analytics, no predictions, no operational early warning claims.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Response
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
    snapshot_label: str | None = Query(None, max_length=96),
    aoi: str | None = Query(None, max_length=64),
    bbox: str | None = Query(
        None,
        max_length=128,
        description="WGS84 bounding box 'west,south,east,north' (antimeridian west > east rejected)",
    ),
    start: UtcTime | None = None,
    end: UtcTime | None = None,
    min_magnitude: float | None = Query(None, ge=-10, le=15),
    max_magnitude: float | None = Query(None, ge=-10, le=15),
    magnitude_type: str | None = Query(None, max_length=32),
    min_depth_km: float | None = Query(None, ge=-5, le=1000),
    max_depth_km: float | None = Query(None, ge=-5, le=1000),
    unknown_depth: Literal["include", "exclude", "only"] = "include",
    provider: str | None = Query(None, max_length=32),
    provider_scope: Literal["preferred", "any_contributing"] = "any_contributing",
    reconciliation_status: Literal["SINGLE_SOURCE", "CONFIRMED_MULTI_SOURCE"]
    | None = None,
    cursor: str | None = Query(None, max_length=256),
    include_total: bool = True,
    limit: Limit = 50,
    offset: Offset = 0,
) -> dict[str, Any]:
    from .extensions import (
        build_canonical_filter_sql,
        decode_canonical_cursor,
        encode_canonical_cursor,
    )

    try:
        clauses, params, applied = build_canonical_filter_sql(
            run_id=run_id,
            snapshot_label=snapshot_label,
            aoi=aoi,
            bbox=bbox,
            start=start,
            end=end,
            min_magnitude=min_magnitude,
            max_magnitude=max_magnitude,
            magnitude_type=magnitude_type,
            min_depth_km=min_depth_km,
            max_depth_km=max_depth_km,
            unknown_depth=unknown_depth,
            provider=provider,
            provider_scope=provider_scope,
            reconciliation_status=reconciliation_status,
        )
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc

    page_clauses = list(clauses)
    page_params = dict(params)
    if cursor is not None:
        if offset != 0:
            raise HTTPException(422, "Cannot combine cursor and non-zero offset")
        try:
            cur_t, cur_id = decode_canonical_cursor(cursor)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        page_clauses.append(
            "(c.origin_time < :cur_t OR (c.origin_time = :cur_t AND c.canonical_event_id > :cur_id))"
        )
        page_params["cur_t"] = cur_t
        page_params["cur_id"] = cur_id

    page_params["limit"] = limit + 1
    page_params["offset"] = offset

    await connection.execute(text("SET LOCAL statement_timeout = '8000ms'"))

    total_filtered: int | None = None
    if include_total:
        total_filtered = int(
            (
                await connection.execute(
                    text(
                        """
                        SELECT count(*)
                        FROM science.canonical_earthquake_events c
                        JOIN science.earthquake_reconciliation_runs rr
                          ON rr.id = c.reconciliation_run_id
                        WHERE """
                        + " AND ".join(clauses)
                    ),
                    params,
                )
            ).scalar_one()
        )

    rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT c.id, c.canonical_event_id, c.reconciliation_run_id,
                           rr.snapshot_label,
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
                    JOIN science.earthquake_reconciliation_runs rr
                      ON rr.id = c.reconciliation_run_id
                    WHERE """
                    + " AND ".join(page_clauses)
                    + " ORDER BY c.origin_time DESC, c.canonical_event_id ASC LIMIT :limit OFFSET :offset"
                ),
                page_params,
            )
        )
        .mappings()
        .all()
    )
    page_items = [dict(r) for r in rows[:limit]]
    has_more = len(rows) > limit
    next_cursor = (
        encode_canonical_cursor(
            page_items[-1]["origin_time"], page_items[-1]["canonical_event_id"]
        )
        if has_more and page_items
        else None
    )
    return {
        **SCIENTIFIC_ENVELOPE,
        "items": page_items,
        "returned_count": len(page_items),
        "total_filtered_count": total_filtered,
        "applied_filters": applied,
        "ordering": "origin_time DESC, canonical_event_id ASC",
        "next_cursor": next_cursor,
        "next_offset": offset + limit
        if has_more and cursor is None and offset + limit <= 10000
        else None,
        "source_scope": "LOCAL_RESEARCH_ONLY; PUBLIC_SERVING_FAIL_CLOSED_REQUIRED",
    }


@router.get("/canonical-events/temporal-aggregation")
async def canonical_events_temporal_aggregation(
    connection: Database,
    granularity: Literal["hour", "day", "week", "month", "year"] = "month",
    run_id: UUID | None = None,
    snapshot_label: str | None = Query(None, max_length=96),
    aoi: str | None = Query(None, max_length=64),
    bbox: str | None = Query(None, max_length=128),
    start: UtcTime | None = None,
    end: UtcTime | None = None,
    min_magnitude: float | None = Query(None, ge=-10, le=15),
    max_magnitude: float | None = Query(None, ge=-10, le=15),
    magnitude_type: str | None = Query(None, max_length=32),
    min_depth_km: float | None = Query(None, ge=-5, le=1000),
    max_depth_km: float | None = Query(None, ge=-5, le=1000),
    unknown_depth: Literal["include", "exclude", "only"] = "include",
    provider: str | None = Query(None, max_length=32),
    provider_scope: Literal["preferred", "any_contributing"] = "any_contributing",
    reconciliation_status: Literal["SINGLE_SOURCE", "CONFIRMED_MULTI_SOURCE"]
    | None = None,
    max_buckets: int = Query(500, ge=1, le=2000),
) -> dict[str, Any]:
    """Full-catalog UTC half-open [bucket_start, bucket_end) histogram over all filtered canonical events."""
    from .extensions import build_canonical_filter_sql

    try:
        clauses, params, applied = build_canonical_filter_sql(
            run_id=run_id,
            snapshot_label=snapshot_label,
            aoi=aoi,
            bbox=bbox,
            start=start,
            end=end,
            min_magnitude=min_magnitude,
            max_magnitude=max_magnitude,
            magnitude_type=magnitude_type,
            min_depth_km=min_depth_km,
            max_depth_km=max_depth_km,
            unknown_depth=unknown_depth,
            provider=provider,
            provider_scope=provider_scope,
            reconciliation_status=reconciliation_status,
        )
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc

    interval_map = {
        "hour": "1 hour",
        "day": "1 day",
        "week": "1 week",
        "month": "1 month",
        "year": "1 year",
    }
    step_sql = interval_map[granularity]
    params["granularity"] = granularity
    params["max_buckets"] = max_buckets + 1

    await connection.execute(text("SET LOCAL statement_timeout = '8000ms'"))

    total_filtered = int(
        (
            await connection.execute(
                text(
                    """
                    SELECT count(*)
                    FROM science.canonical_earthquake_events c
                    JOIN science.earthquake_reconciliation_runs rr
                      ON rr.id = c.reconciliation_run_id
                    WHERE """
                    + " AND ".join(clauses)
                ),
                params,
            )
        ).scalar_one()
    )

    rows = (
        (
            await connection.execute(
                text(
                    f"""
                    SELECT
                        (date_trunc(:granularity, c.origin_time AT TIME ZONE 'UTC') AT TIME ZONE 'UTC') AS bucket_start,
                        ((date_trunc(:granularity, c.origin_time AT TIME ZONE 'UTC') + INTERVAL '{step_sql}') AT TIME ZONE 'UTC') AS bucket_end,
                        count(*)::int AS event_count,
                        max(c.magnitude) AS max_magnitude
                    FROM science.canonical_earthquake_events c
                    JOIN science.earthquake_reconciliation_runs rr
                      ON rr.id = c.reconciliation_run_id
                    WHERE """
                    + " AND ".join(clauses)
                    + """
                    GROUP BY 1, 2
                    ORDER BY 1 ASC
                    LIMIT :max_buckets
                    """
                ),
                params,
            )
        )
        .mappings()
        .all()
    )

    if len(rows) > max_buckets:
        raise HTTPException(
            422,
            f"Requested granularity '{granularity}' exceeds max_buckets={max_buckets}; "
            "use a coarser granularity or narrower UTC [start, end) window",
        )

    buckets = [
        {
            "bucket_start": r["bucket_start"],
            "bucket_end": r["bucket_end"],
            "event_count": int(r["event_count"]),
            "max_magnitude": float(r["max_magnitude"])
            if r["max_magnitude"] is not None
            else None,
        }
        for r in rows
    ]
    bucket_sum = sum(b["event_count"] for b in buckets)
    return {
        **SCIENTIFIC_ENVELOPE,
        "granularity": granularity,
        "interval_convention": "HALF_OPEN_UTC_[bucket_start,bucket_end)",
        "applied_filters": applied,
        "total_filtered_count": total_filtered,
        "bucket_count": len(buckets),
        "bucket_event_sum": bucket_sum,
        "reconciled": bucket_sum == total_filtered,
        "buckets": buckets,
        "coverage_disclosure": (
            "Sparse non-empty UTC buckets; zero-event intervals represent zero catalogued events "
            "and NOT absence of physical seismicity. ISC 2023-2026 bulletin lag may affect recent periods."
        ),
        "source_scope": "LOCAL_RESEARCH_ONLY; PUBLIC_SERVING_FAIL_CLOSED_REQUIRED",
    }


@router.get("/canonical-events/density")
async def canonical_events_density(
    connection: Database,
    run_id: UUID | None = None,
    snapshot_label: str | None = Query(None, max_length=96),
    aoi: str | None = Query(None, max_length=64),
    bbox: str | None = Query(None, max_length=128),
    start: UtcTime | None = None,
    end: UtcTime | None = None,
    min_magnitude: float | None = Query(None, ge=-10, le=15),
    max_magnitude: float | None = Query(None, ge=-10, le=15),
    magnitude_type: str | None = Query(None, max_length=32),
    min_depth_km: float | None = Query(None, ge=-5, le=1000),
    max_depth_km: float | None = Query(None, ge=-5, le=1000),
    unknown_depth: Literal["include", "exclude", "only"] = "include",
    provider: str | None = Query(None, max_length=32),
    provider_scope: Literal["preferred", "any_contributing"] = "any_contributing",
    reconciliation_status: Literal["SINGLE_SOURCE", "CONFIRMED_MULTI_SOURCE"] | None = None,
    cell_size_deg: float = Query(0.25, ge=0.05, le=1.0),
    max_cells: int = Query(1500, ge=1, le=2000),
) -> dict[str, Any]:
    """Filter-consistent spatial grid density aggregation (display-only; NOT physical seismic hazard)."""
    from .extensions import build_canonical_filter_sql
    from .hazard_tiles import clamp_density_cell_deg

    try:
        step = clamp_density_cell_deg(cell_size_deg)
        clauses, params, applied = build_canonical_filter_sql(
            run_id=run_id,
            snapshot_label=snapshot_label,
            aoi=aoi,
            bbox=bbox,
            start=start,
            end=end,
            min_magnitude=min_magnitude,
            max_magnitude=max_magnitude,
            magnitude_type=magnitude_type,
            min_depth_km=min_depth_km,
            max_depth_km=max_depth_km,
            unknown_depth=unknown_depth,
            provider=provider,
            provider_scope=provider_scope,
            reconciliation_status=reconciliation_status,
        )
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc

    params["step"] = step
    params["max_cells"] = max_cells + 1
    where_sql = " AND ".join(clauses)

    await connection.execute(text("SET LOCAL statement_timeout = '8000ms'"))

    total_filtered = int(
        (
            await connection.execute(
                text(
                    """
                    SELECT count(*)
                    FROM science.canonical_earthquake_events c
                    JOIN science.earthquake_reconciliation_runs rr
                      ON rr.id = c.reconciliation_run_id
                    WHERE """
                    + where_sql
                ),
                params,
            )
        ).scalar_one()
    )

    rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT
                        floor(c.longitude / :step) * :step AS cell_lon_min,
                        floor(c.latitude / :step) * :step AS cell_lat_min,
                        count(*) AS event_count,
                        max(c.magnitude) AS max_magnitude,
                        avg(c.depth_km) AS mean_depth_km
                    FROM science.canonical_earthquake_events c
                    JOIN science.earthquake_reconciliation_runs rr
                      ON rr.id = c.reconciliation_run_id
                    WHERE """
                    + where_sql
                    + """
                    GROUP BY 1, 2
                    ORDER BY event_count DESC, cell_lat_min ASC, cell_lon_min ASC
                    LIMIT :max_cells
                    """
                ),
                params,
            )
        )
        .mappings()
        .all()
    )

    truncated = len(rows) > max_cells
    trimmed = rows[:max_cells]
    cells: list[dict[str, Any]] = [
        {
            "cell_lon_min": round(float(r["cell_lon_min"]), 4),
            "cell_lat_min": round(float(r["cell_lat_min"]), 4),
            "cell_lon_max": round(float(r["cell_lon_min"]) + step, 4),
            "cell_lat_max": round(float(r["cell_lat_min"]) + step, 4),
            "center_lon": round(float(r["cell_lon_min"]) + step / 2.0, 4),
            "center_lat": round(float(r["cell_lat_min"]) + step / 2.0, 4),
            "event_count": int(r["event_count"]),
            "max_magnitude": round(float(r["max_magnitude"]), 3)
            if r["max_magnitude"] is not None
            else None,
            "mean_depth_km": round(float(r["mean_depth_km"]), 2)
            if r["mean_depth_km"] is not None
            else None,
        }
        for r in trimmed
    ]
    sum_cells = sum(int(c["event_count"]) for c in cells)

    return {
        **EQ6_SCIENTIFIC_ENVELOPE,
        "aggregation_method": "REGULAR_WGS84_GRID_BINNING_DISPLAY_ONLY",
        "crs": "EPSG:4326",
        "cell_size_deg": step,
        "applied_filters": applied,
        "total_filtered_count": total_filtered,
        "returned_cell_count": len(cells),
        "sum_of_cells": sum_cells,
        "reconciled": (not truncated) and (sum_cells == total_filtered),
        "truncated": truncated,
        "sampling_status": "EXACT_FULL_FILTERED_AGGREGATION" if not truncated else "TRUNCATED_AT_MAX_CELLS",
        "is_display_aggregation": True,
        "not_physical_hazard_map": True,
        "disclaimer": (
            "Catalogue event density grid for Atlas display only; NOT a probabilistic seismic "
            "hazard map, NOT earthquake occurrence probability, and distinct from EQ-5 scientific clustering."
        ),
        "source_scope": "LOCAL_RESEARCH_ONLY; PUBLIC_SERVING_FAIL_CLOSED_REQUIRED",
        "cells": cells,
    }


@router.get("/canonical-events/tiles/{z}/{x}/{y}.mvt")
async def canonical_events_mvt_tile(
    z: int,
    x: int,
    y: int,
    connection: Database,
    run_id: UUID | None = None,
    snapshot_label: str | None = Query(None, max_length=96),
    aoi: str | None = Query(None, max_length=64),
    start: UtcTime | None = None,
    end: UtcTime | None = None,
    min_magnitude: float | None = Query(None, ge=-10, le=15),
    max_magnitude: float | None = Query(None, ge=-10, le=15),
    magnitude_type: str | None = Query(None, max_length=32),
    min_depth_km: float | None = Query(None, ge=-5, le=1000),
    max_depth_km: float | None = Query(None, ge=-5, le=1000),
    unknown_depth: Literal["include", "exclude", "only"] = "include",
    provider: str | None = Query(None, max_length=32),
    provider_scope: Literal["preferred", "any_contributing"] = "any_contributing",
    reconciliation_status: Literal["SINGLE_SOURCE", "CONFIRMED_MULTI_SOURCE"] | None = None,
) -> Response:
    """Bounded local-research-only PostGIS ST_AsMVT vector tile for canonical earthquake points."""
    from .extensions import build_canonical_filter_sql
    from .hazard_tiles import validate_mvt_xyz

    try:
        feature_cap = validate_mvt_xyz(z, x, y)
        clauses, params, _applied = build_canonical_filter_sql(
            run_id=run_id,
            snapshot_label=snapshot_label,
            aoi=aoi,
            bbox=None,
            start=start,
            end=end,
            min_magnitude=min_magnitude,
            max_magnitude=max_magnitude,
            magnitude_type=magnitude_type,
            min_depth_km=min_depth_km,
            max_depth_km=max_depth_km,
            unknown_depth=unknown_depth,
            provider=provider,
            provider_scope=provider_scope,
            reconciliation_status=reconciliation_status,
        )
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc

    params["z"] = z
    params["x"] = x
    params["y"] = y
    params["feature_cap"] = feature_cap
    where_sql = " AND ".join(clauses)

    await connection.execute(text("SET LOCAL statement_timeout = '8000ms'"))

    mvt_bytes = (
        await connection.execute(
            text(
                """
                WITH tile_env AS (
                    SELECT ST_TileEnvelope(:z, :x, :y) AS env3857,
                           ST_Transform(ST_TileEnvelope(:z, :x, :y), 4326) AS env4326
                ),
                filtered AS (
                    SELECT
                        c.canonical_event_id::text AS canonical_event_id,
                        rr.snapshot_label,
                        c.magnitude,
                        c.magnitude_type,
                        c.depth_km,
                        c.preferred_provider,
                        c.reconciliation_status,
                        to_char(c.origin_time AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"') AS origin_time_utc,
                        ST_AsMVTGeom(
                            ST_Transform(ST_SetSRID(ST_MakePoint(c.longitude, c.latitude), 4326), 3857),
                            te.env3857,
                            4096,
                            64,
                            true
                        ) AS geom
                    FROM science.canonical_earthquake_events c
                    JOIN science.earthquake_reconciliation_runs rr
                      ON rr.id = c.reconciliation_run_id
                    CROSS JOIN tile_env te
                    WHERE """
                + where_sql
                + """
                      AND c.longitude BETWEEN ST_XMin(te.env4326) AND ST_XMax(te.env4326)
                      AND c.latitude BETWEEN ST_YMin(te.env4326) AND ST_YMax(te.env4326)
                    ORDER BY c.magnitude DESC NULLS LAST, c.origin_time DESC
                    LIMIT :feature_cap
                )
                SELECT COALESCE(ST_AsMVT(filtered, 'canonical_events', 4096, 'geom'), ''::bytea)
                FROM filtered
                """
            ),
            params,
        )
    ).scalar_one()

    raw_mvt = bytes(mvt_bytes) if mvt_bytes else b""
    return Response(
        content=raw_mvt,
        media_type="application/vnd.mapbox-vector-tile",
        headers={
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
            "X-AFET360-Source-Scope": "LOCAL_RESEARCH_ONLY; PUBLIC_SERVING_FAIL_CLOSED_REQUIRED",
            "X-AFET360-Zoom-Feature-Cap": str(feature_cap),
            "X-AFET360-Tile-Bytes": str(len(raw_mvt)),
        },
    )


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
    connection: Database,
    snapshot_label: str | None = Query(None, max_length=96),
    limit: Limit = 20,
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
                    SELECT *
                    FROM science.earthquake_reconciliation_runs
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
        "next_offset": offset + limit
        if len(rows) > limit and offset + limit <= 10000
        else None,
    }


@router.get("/reconciliation/ambiguous-queue")
async def reconciliation_ambiguous_queue(
    connection: Database,
    run_id: UUID | None = None,
    snapshot_label: str | None = Query(None, max_length=96),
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
        clauses.append("a.reconciliation_run_id = :run_id")
        params["run_id"] = run_id
    if snapshot_label is not None:
        clauses.append("rr.snapshot_label = :snapshot_label")
        params["snapshot_label"] = snapshot_label
    if decision_status is not None:
        clauses.append("a.decision_status = :status")
        params["status"] = decision_status
    rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT a.*, rr.snapshot_label
                    FROM science.earthquake_ambiguous_reviews a
                    JOIN science.earthquake_reconciliation_runs rr
                      ON rr.id = a.reconciliation_run_id
                    WHERE """
                    + " AND ".join(clauses)
                    + " ORDER BY a.created_at DESC, a.review_id LIMIT :limit OFFSET :offset"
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
        "next_offset": offset + limit
        if len(rows) > limit and offset + limit <= 10000
        else None,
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
        "next_offset": offset + limit
        if len(rows) > limit and offset + limit <= 10000
        else None,
    }


async def _fetch_analysis_run(
    connection: Database, run_id: UUID | None
) -> dict[str, Any]:
    q = (
        "SELECT * FROM science.earthquake_analysis_runs WHERE id = :run_id"
        if run_id is not None
        else "SELECT * FROM science.earthquake_analysis_runs ORDER BY created_at DESC LIMIT 1"
    )
    row = (
        (
            await connection.execute(
                text(q), {"run_id": run_id} if run_id is not None else {}
            )
        )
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
        "next_offset": offset + limit
        if len(rows) > limit and offset + limit <= 10000
        else None,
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
        "next_offset": offset + limit
        if len(rows) > limit and offset + limit <= 10000
        else None,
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


# ---------------------------------------------------------------------------
# EQ-5 Read-Only Spatiotemporal Clustering, KDE, and Spatial Statistics APIs
# (11 new endpoints; preserves all 37 existing earthquake endpoints)
# ---------------------------------------------------------------------------

EQ5_SCIENTIFIC_ENVELOPE: dict[str, Any] = {
    "official_warning": False,
    "official_early_warning": False,
    "causal_attribution": "NOT_ESTABLISHED",
    "as_of_eligible": False,
}


@router.get("/clustering/readiness")
async def clustering_readiness() -> dict[str, Any]:
    from .clustering import get_clustering_readiness

    return get_clustering_readiness().model_dump(mode="json")


@router.get("/clustering/runs")
async def clustering_runs(
    connection: Database,
    snapshot_label: str | None = None,
    aoi_code: str | None = None,
    algorithm: str | None = None,
    include_approximate: bool = False,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    clauses: list[str] = []
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if snapshot_label:
        clauses.append("snapshot_label = :snapshot_label")
        params["snapshot_label"] = snapshot_label
    if aoi_code:
        clauses.append("aoi_code = :aoi_code")
        params["aoi_code"] = aoi_code
    if algorithm:
        clauses.append("algorithm = :algorithm")
        params["algorithm"] = algorithm
    if not include_approximate:
        clauses.append(
            "COALESCE(configuration_payload->>'approximation_status', 'EXACT_PRIM_MST') <> 'APPROXIMATE_SPARSE_KNN_MST'"
        )
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = (
        (
            await connection.execute(
                text(
                    f"""
                    SELECT id, snapshot_label, aoi_code, start_time, end_time,
                           provider_cohort, magnitude_threshold, mc_status,
                           magnitude_type_group, reconciliation_policy,
                           algorithm, algorithm_version, configuration_payload,
                           event_count, cluster_count, noise_count, noise_ratio,
                           runtime_seconds, peak_ram_mib, scientific_status,
                           input_checksum, output_checksum, created_at
                    FROM science.earthquake_clustering_runs
                    {where}
                    ORDER BY CASE WHEN algorithm = 'ST_DBSCAN' THEN 0 ELSE 1 END ASC, created_at DESC, id
                    LIMIT :limit OFFSET :offset
                    """
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    return {
        **EQ5_SCIENTIFIC_ENVELOPE,
        "count": len(rows),
        "limit": limit,
        "offset": offset,
        "runs": [dict(r) for r in rows],
    }


@router.get("/clustering/runs/{run_id}")
async def clustering_run_detail(connection: Database, run_id: UUID) -> dict[str, Any]:
    row = (
        (
            await connection.execute(
                text(
                    """
                    SELECT id, snapshot_label, aoi_code, start_time, end_time,
                           provider_cohort, magnitude_threshold, mc_status,
                           magnitude_type_group, reconciliation_policy,
                           algorithm, algorithm_version, configuration_payload,
                           event_count, cluster_count, noise_count, noise_ratio,
                           runtime_seconds, peak_ram_mib, scientific_status,
                           input_checksum, output_checksum, created_at
                    FROM science.earthquake_clustering_runs
                    WHERE id = :run_id
                    """
                ),
                {"run_id": run_id},
            )
        )
        .mappings()
        .first()
    )
    if row is None:
        raise HTTPException(404, "Clustering run not found")
    return {**EQ5_SCIENTIFIC_ENVELOPE, "run": dict(row)}


@router.get("/clustering/clusters")
async def clustering_clusters(
    connection: Database,
    run_id: UUID | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    where = ""
    if run_id is not None:
        where = "WHERE clustering_run_id = :run_id"
        params["run_id"] = run_id
    rows = (
        (
            await connection.execute(
                text(
                    f"""
                    SELECT id, clustering_run_id, cluster_label, event_count,
                           core_count, border_count, temporal_start, temporal_end,
                           duration_days, centroid_lat, centroid_lon,
                           spatial_radius_km, max_magnitude, mean_magnitude,
                           mean_membership_strength, persistence, stability_status,
                           created_at
                    FROM science.earthquake_clusters
                    {where}
                    ORDER BY event_count DESC, cluster_label ASC
                    LIMIT :limit OFFSET :offset
                    """
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    return {
        **EQ5_SCIENTIFIC_ENVELOPE,
        "count": len(rows),
        "limit": limit,
        "offset": offset,
        "clusters": [dict(r) for r in rows],
    }


@router.get("/clustering/clusters/{cluster_id}")
async def clustering_cluster_detail(
    connection: Database, cluster_id: UUID
) -> dict[str, Any]:
    row = (
        (
            await connection.execute(
                text(
                    """
                    SELECT id, clustering_run_id, cluster_label, event_count,
                           core_count, border_count, temporal_start, temporal_end,
                           duration_days, centroid_lat, centroid_lon,
                           spatial_radius_km, max_magnitude, mean_magnitude,
                           mean_membership_strength, persistence, stability_status,
                           cluster_payload, created_at
                    FROM science.earthquake_clusters
                    WHERE id = :cluster_id
                    """
                ),
                {"cluster_id": cluster_id},
            )
        )
        .mappings()
        .first()
    )
    if row is None:
        raise HTTPException(404, "Cluster not found")
    return {**EQ5_SCIENTIFIC_ENVELOPE, "cluster": dict(row)}


@router.get("/clustering/clusters/{cluster_id}/members")
async def clustering_cluster_members(
    connection: Database,
    cluster_id: UUID,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    exists = (
        await connection.execute(
            text("SELECT id FROM science.earthquake_clusters WHERE id = :cid"),
            {"cid": cluster_id},
        )
    ).scalar_one_or_none()
    if exists is None:
        raise HTTPException(404, "Cluster not found")
    rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT clustering_run_id, event_id, cluster_id, cluster_label,
                           is_noise, point_role, membership_strength, core_distance_km
                    FROM science.earthquake_cluster_memberships
                    WHERE cluster_id = :cid
                    ORDER BY event_id ASC
                    LIMIT :limit OFFSET :offset
                    """
                ),
                {"cid": cluster_id, "limit": limit, "offset": offset},
            )
        )
        .mappings()
        .all()
    )
    return {
        **EQ5_SCIENTIFIC_ENVELOPE,
        "cluster_id": str(cluster_id),
        "count": len(rows),
        "limit": limit,
        "offset": offset,
        "members": [dict(r) for r in rows],
    }


@router.get("/clustering/geojson")
async def clustering_geojson(
    connection: Database,
    run_id: UUID | None = None,
    limit: int = Query(default=100, ge=1, le=500),
) -> dict[str, Any]:
    params: dict[str, Any] = {"limit": limit}
    where = ""
    if run_id is not None:
        where = "WHERE clustering_run_id = :run_id"
        params["run_id"] = run_id
    rows = (
        (
            await connection.execute(
                text(
                    f"""
                    SELECT id, clustering_run_id, cluster_label, event_count,
                           temporal_start, temporal_end, duration_days,
                           centroid_lat, centroid_lon, spatial_radius_km,
                           max_magnitude, mean_membership_strength, persistence,
                           stability_status
                    FROM science.earthquake_clusters
                    {where}
                    ORDER BY event_count DESC, cluster_label ASC
                    LIMIT :limit
                    """
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    features = [
        {
            "type": "Feature",
            "id": str(r["id"]),
            "geometry": {
                "type": "Point",
                "coordinates": [float(r["centroid_lon"]), float(r["centroid_lat"])],
            },
            "properties": {
                "cluster_id": str(r["id"]),
                "clustering_run_id": str(r["clustering_run_id"]),
                "cluster_label": r["cluster_label"],
                "event_count": r["event_count"],
                "temporal_start": r["temporal_start"].isoformat()
                if r["temporal_start"]
                else None,
                "temporal_end": r["temporal_end"].isoformat()
                if r["temporal_end"]
                else None,
                "duration_days": r["duration_days"],
                "spatial_radius_km": r["spatial_radius_km"],
                "max_magnitude": r["max_magnitude"],
                "mean_membership_strength": r["mean_membership_strength"],
                "persistence": r["persistence"],
                "stability_status": r["stability_status"],
            },
        }
        for r in rows
    ]
    return {
        "type": "FeatureCollection",
        **EQ5_SCIENTIFIC_ENVELOPE,
        "count": len(features),
        "features": features,
    }


@router.get("/clustering/stability")
async def clustering_stability(
    connection: Database,
    base_run_id: UUID | None = None,
    limit: int = Query(default=50, ge=1, le=200),
) -> dict[str, Any]:
    params: dict[str, Any] = {"limit": limit}
    where = ""
    if base_run_id is not None:
        where = "WHERE base_run_id = :base_run_id"
        params["base_run_id"] = base_run_id
    rows = (
        (
            await connection.execute(
                text(
                    f"""
                    SELECT id, base_run_id, algorithm, perturbation_type,
                           perturbation_detail, shared_event_count,
                           adjusted_rand_index, adjusted_mutual_info,
                           base_cluster_count, perturbed_cluster_count,
                           stability_status, random_seed, created_at
                    FROM science.earthquake_cluster_stability_results
                    {where}
                    ORDER BY created_at DESC, id
                    LIMIT :limit
                    """
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    return {
        **EQ5_SCIENTIFIC_ENVELOPE,
        "count": len(rows),
        "results": [dict(r) for r in rows],
    }


@router.get("/clustering/density")
async def clustering_density(
    connection: Database,
    snapshot_label: str | None = None,
    aoi_code: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
) -> dict[str, Any]:
    clauses: list[str] = []
    params: dict[str, Any] = {"limit": limit}
    if snapshot_label:
        clauses.append("snapshot_label = :snapshot_label")
        params["snapshot_label"] = snapshot_label
    if aoi_code:
        clauses.append("aoi_code = :aoi_code")
        params["aoi_code"] = aoi_code
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = (
        (
            await connection.execute(
                text(
                    f"""
                    SELECT id, snapshot_label, aoi_code, magnitude_cohort,
                           magnitude_threshold, observation_years, event_count,
                           kernel_type, bandwidth_km, spatial_resolution_deg,
                           max_density, mean_density, density_payload,
                           input_checksum, output_checksum, created_at
                    FROM science.earthquake_density_runs
                    {where}
                    ORDER BY created_at DESC, id
                    LIMIT :limit
                    """
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    return {
        **EQ5_SCIENTIFIC_ENVELOPE,
        "count": len(rows),
        "density_runs": [dict(r) for r in rows],
    }


@router.get("/clustering/spatial-autocorrelation")
async def clustering_spatial_autocorrelation(
    connection: Database,
    snapshot_label: str | None = None,
    aoi_code: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
) -> dict[str, Any]:
    clauses = ["study_type = 'MORANS_I'"]
    params: dict[str, Any] = {"limit": limit}
    if snapshot_label:
        clauses.append("snapshot_label = :snapshot_label")
        params["snapshot_label"] = snapshot_label
    if aoi_code:
        clauses.append("aoi_code = :aoi_code")
        params["aoi_code"] = aoi_code
    where = f"WHERE {' AND '.join(clauses)}"
    rows = (
        (
            await connection.execute(
                text(
                    f"""
                    SELECT id, snapshot_label, aoi_code, scientific_status,
                           study_payload, input_checksum, created_at
                    FROM science.earthquake_spatial_statistics_studies
                    {where}
                    ORDER BY created_at DESC, id
                    LIMIT :limit
                    """
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    return {
        **EQ5_SCIENTIFIC_ENVELOPE,
        "count": len(rows),
        "studies": [dict(r) for r in rows],
    }


@router.get("/clustering/fault-association")
async def clustering_fault_association(
    connection: Database,
    snapshot_label: str | None = None,
    aoi_code: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
) -> dict[str, Any]:
    clauses = ["study_type = 'FAULT_CLUSTER_ASSOCIATION'"]
    params: dict[str, Any] = {"limit": limit}
    if snapshot_label:
        clauses.append("snapshot_label = :snapshot_label")
        params["snapshot_label"] = snapshot_label
    if aoi_code:
        clauses.append("aoi_code = :aoi_code")
        params["aoi_code"] = aoi_code
    where = f"WHERE {' AND '.join(clauses)}"
    rows = (
        (
            await connection.execute(
                text(
                    f"""
                    SELECT id, clustering_run_id, snapshot_label, aoi_code,
                           scientific_status, study_payload, input_checksum, created_at
                    FROM science.earthquake_spatial_statistics_studies
                    {where}
                    ORDER BY created_at DESC, id
                    LIMIT :limit
                    """
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    return {
        **EQ5_SCIENTIFIC_ENVELOPE,
        "count": len(rows),
        "studies": [dict(r) for r in rows],
    }


# ---------------------------------------------------------------------------
# EQ-6 Read-Only Aftershock Modelling, Evaluation, and Hazard Research APIs
# (14 new endpoints; preserves all 48 existing earthquake endpoints -> 62 total)
# ---------------------------------------------------------------------------

EQ6_SCIENTIFIC_ENVELOPE: dict[str, Any] = {
    "research_only": True,
    "official_warning": False,
    "official_early_warning": False,
    "as_of_eligible": False,
    "deterministic_earthquake_prediction": False,
}


@router.get("/aftershocks/readiness")
async def aftershocks_readiness() -> dict[str, Any]:
    from .aftershocks import get_aftershock_readiness

    return get_aftershock_readiness().model_dump(mode="json")


@router.get("/aftershocks/sequences")
async def aftershocks_sequences(
    connection: Database,
    snapshot_label: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
) -> dict[str, Any]:
    params: dict[str, Any] = {"limit": limit}
    where = ""
    if snapshot_label:
        where = "WHERE snapshot_label = :snapshot_label"
        params["snapshot_label"] = snapshot_label
    rows = (
        (
            await connection.execute(
                text(
                    f"""
                    SELECT id, sequence_key, snapshot_label, aoi_code,
                           mainshock_event_id, mainshock_provider, mainshock_origin_time,
                           mainshock_latitude, mainshock_longitude,
                           mainshock_magnitude, mainshock_magnitude_type,
                           spatial_radius_km, temporal_window_days, mc_threshold,
                           candidate_aftershock_count, eligible_aftershock_count,
                           input_checksum, created_at
                    FROM science.earthquake_sequences
                    {where}
                    ORDER BY mainshock_origin_time DESC
                    LIMIT :limit
                    """
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    return {
        **EQ6_SCIENTIFIC_ENVELOPE,
        "count": len(rows),
        "sequences": [dict(r) for r in rows],
    }


@router.get("/aftershocks/sequences/{sequence_id}")
async def aftershocks_sequence_detail(
    connection: Database, sequence_id: UUID
) -> dict[str, Any]:
    row = (
        (
            await connection.execute(
                text(
                    """
                    SELECT id, sequence_key, snapshot_label, aoi_code,
                           mainshock_event_id, mainshock_provider, mainshock_origin_time,
                           mainshock_latitude, mainshock_longitude,
                           mainshock_magnitude, mainshock_magnitude_type,
                           spatial_radius_km, temporal_window_days, mc_threshold,
                           candidate_aftershock_count, eligible_aftershock_count,
                           sequence_payload, input_checksum, created_at
                    FROM science.earthquake_sequences
                    WHERE id = :sid
                    """
                ),
                {"sid": sequence_id},
            )
        )
        .mappings()
        .first()
    )
    if row is None:
        raise HTTPException(404, "Earthquake sequence not found")
    return {**EQ6_SCIENTIFIC_ENVELOPE, "sequence": dict(row)}


@router.get("/aftershocks/declustering")
async def aftershocks_declustering(
    connection: Database,
    snapshot_label: str | None = None,
    method: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
) -> dict[str, Any]:
    clauses: list[str] = []
    params: dict[str, Any] = {"limit": limit}
    if snapshot_label:
        clauses.append("snapshot_label = :snapshot_label")
        params["snapshot_label"] = snapshot_label
    if method:
        clauses.append("method = :method")
        params["method"] = method
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = (
        (
            await connection.execute(
                text(
                    f"""
                    SELECT id, snapshot_label, aoi_code, method, algorithm_version,
                           event_count, background_count, clustered_count,
                           clustered_fraction, scientific_status, run_payload,
                           input_checksum, output_checksum, created_at
                    FROM science.earthquake_declustering_runs
                    {where}
                    ORDER BY created_at DESC, id
                    LIMIT :limit
                    """
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    return {
        **EQ6_SCIENTIFIC_ENVELOPE,
        "count": len(rows),
        "runs": [dict(r) for r in rows],
    }


async def _fetch_eq6_model_runs(
    connection: Database, model_type: str, sequence_key: str | None, limit: int
) -> list[dict[str, Any]]:
    clauses = ["model_type = :model_type"]
    params: dict[str, Any] = {"model_type": model_type, "limit": limit}
    if sequence_key:
        clauses.append("sequence_key = :sequence_key")
        params["sequence_key"] = sequence_key
    rows = (
        (
            await connection.execute(
                text(
                    f"""
                    SELECT id, model_type, sequence_key, snapshot_label,
                           algorithm_version, scientific_status, model_payload,
                           input_checksum, created_at
                    FROM science.earthquake_aftershock_model_runs
                    WHERE {" AND ".join(clauses)}
                    ORDER BY created_at DESC, id
                    LIMIT :limit
                    """
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    return [dict(r) for r in rows]


@router.get("/aftershocks/omori")
async def aftershocks_omori(
    connection: Database,
    sequence_key: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
) -> dict[str, Any]:
    rows = await _fetch_eq6_model_runs(connection, "OMORI_UTSU", sequence_key, limit)
    return {**EQ6_SCIENTIFIC_ENVELOPE, "count": len(rows), "estimates": rows}


@router.get("/aftershocks/bath-law")
async def aftershocks_bath_law(
    connection: Database,
    sequence_key: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
) -> dict[str, Any]:
    rows = await _fetch_eq6_model_runs(connection, "BATH_LAW", sequence_key, limit)
    return {**EQ6_SCIENTIFIC_ENVELOPE, "count": len(rows), "results": rows}


@router.get("/research-models/poisson")
async def research_models_poisson(
    connection: Database,
    sequence_key: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
) -> dict[str, Any]:
    rows = await _fetch_eq6_model_runs(
        connection, "POISSON_BASELINE", sequence_key, limit
    )
    return {**EQ6_SCIENTIFIC_ENVELOPE, "count": len(rows), "runs": rows}


@router.get("/research-models/etas")
async def research_models_etas(
    connection: Database,
    sequence_key: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
) -> dict[str, Any]:
    rows = await _fetch_eq6_model_runs(connection, "TEMPORAL_ETAS", sequence_key, limit)
    return {**EQ6_SCIENTIFIC_ENVELOPE, "count": len(rows), "runs": rows}


@router.get("/research-models/evaluations")
async def research_models_evaluations(
    connection: Database,
    sequence_key: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
) -> dict[str, Any]:
    params: dict[str, Any] = {"limit": limit}
    where = ""
    if sequence_key:
        where = "WHERE sequence_key = :sequence_key"
        params["sequence_key"] = sequence_key
    rows = (
        (
            await connection.execute(
                text(
                    f"""
                    SELECT id, sequence_key, snapshot_label, algorithm_version,
                           train_event_count, eval_event_count, best_model_by_ll,
                           evaluation_payload, input_checksum, created_at
                    FROM science.earthquake_model_evaluations
                    {where}
                    ORDER BY created_at DESC, id
                    LIMIT :limit
                    """
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    return {
        **EQ6_SCIENTIFIC_ENVELOPE,
        "count": len(rows),
        "evaluations": [dict(r) for r in rows],
    }


@router.get("/hazard/readiness")
async def hazard_readiness() -> dict[str, Any]:
    from .hazard import get_hazard_readiness

    return get_hazard_readiness().model_dump(mode="json")


@router.get("/hazard/datasets")
async def hazard_datasets(connection: Database) -> dict[str, Any]:
    from .hazard import get_verified_eshm20_dataset

    rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT id, record_key, scientific_status, record_payload,
                           input_checksum, created_at
                    FROM science.earthquake_hazard_research_records
                    WHERE record_type = 'HAZARD_DATASET'
                    ORDER BY created_at DESC
                    LIMIT 50
                    """
                )
            )
        )
        .mappings()
        .all()
    )
    datasets = (
        [dict(r) for r in rows]
        if rows
        else [get_verified_eshm20_dataset().model_dump(mode="json")]
    )
    return {**EQ6_SCIENTIFIC_ENVELOPE, "count": len(datasets), "datasets": datasets}


@router.get("/hazard/curves")
async def hazard_curves(connection: Database) -> dict[str, Any]:
    from .hazard import get_default_hazard_curve_metadata

    rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT id, record_key, scientific_status, record_payload,
                           input_checksum, created_at
                    FROM science.earthquake_hazard_research_records
                    WHERE record_type = 'HAZARD_CURVE_METADATA'
                    ORDER BY created_at DESC
                    LIMIT 50
                    """
                )
            )
        )
        .mappings()
        .all()
    )
    curves = (
        [dict(r) for r in rows]
        if rows
        else [c.model_dump(mode="json") for c in get_default_hazard_curve_metadata()]
    )
    return {**EQ6_SCIENTIFIC_ENVELOPE, "count": len(curves), "curves": curves}


@router.get("/hazard/ground-motion-scenarios")
async def hazard_ground_motion_scenarios(
    connection: Database,
    limit: int = Query(default=50, ge=1, le=200),
) -> dict[str, Any]:
    rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT id, record_key, scientific_status, record_payload,
                           input_checksum, created_at
                    FROM science.earthquake_hazard_research_records
                    WHERE record_type = 'GROUND_MOTION_SCENARIO'
                    ORDER BY created_at DESC
                    LIMIT :limit
                    """
                ),
                {"limit": limit},
            )
        )
        .mappings()
        .all()
    )
    return {
        **EQ6_SCIENTIFIC_ENVELOPE,
        "count": len(rows),
        "scenarios": [dict(r) for r in rows],
    }


@router.get("/hazard/methodology")
async def hazard_methodology() -> dict[str, Any]:
    from .hazard import EQ6_GMM_VERSION, EQ6_HAZARD_VERSION, get_hazard_readiness

    readiness = get_hazard_readiness()
    return {
        **EQ6_SCIENTIFIC_ENVELOPE,
        "hazard_metadata_version": EQ6_HAZARD_VERSION,
        "gmm_version": EQ6_GMM_VERSION,
        "psha_status": readiness.psha_status,
        "concept_boundaries": readiness.concept_boundaries,
        "source_gates": readiness.source_gates,
    }


# ---------------------------------------------------------------------------
# EQ-BE3 ESHM20 Numerical Seismic Hazard Read-Only Endpoints (Additive)
# ---------------------------------------------------------------------------


def _default_eshm20_hazard_root() -> Path:
    override = os.environ.get("AFET360_ESHM20_HAZARD_DIR")
    if override:
        return Path(override)
    return (
        Path(__file__).resolve().parents[4]
        / ".local"
        / "research"
        / "earthquake"
        / "hazard"
        / "eshm20-v2021"
    )


@router.get("/hazard/products")
async def hazard_numerical_products(
    connection: Database,
    aoi: str | None = Query(None, max_length=64),
) -> dict[str, Any]:
    """Return real DB-backed 3x2 ESHM20 numerical product availability matrix (PGA/SA x 475/2475 yr)."""
    from .eshm20 import (
        ESHM20_ATTRIBUTION,
        ESHM20_DATASET_KEY,
        ESHM20_DOI_MAIN,
        ESHM20_DOI_OUTPUT,
        ESHM20_DOI_REPORT,
        ESHM20_LICENSE_SPDX,
        ESHM20_REFERENCE_SOIL_TYPE,
        ESHM20_REFERENCE_VS30_M_S,
        ESHM20_SOURCE_REVISION,
        SPATIAL_INTERPRETATION_DISCLAIMER,
        TARGET_IMTS,
        TARGET_RETURN_PERIODS,
    )

    raster_clauses = ["1=1"]
    params: dict[str, Any] = {}
    if aoi is not None:
        raster_clauses.append("aoi_code = :aoi")
        params["aoi"] = aoi

    raster_rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT intensity_measure_type, return_period_years_nominal,
                           return_period_years_exact, annual_exceedance_probability,
                           exceedance_probability_50yr, aoi_code, availability_status,
                           valid_cell_count, min_value, max_value, mean_value,
                           reference_site_condition, reference_vs30_m_s, source_license,
                           rights_status, cog_sha256
                    FROM science.earthquake_numerical_hazard_rasters
                    WHERE """
                    + " AND ".join(raster_clauses)
                    + " ORDER BY intensity_measure_type, return_period_years_nominal, aoi_code"
                ),
                params,
            )
        )
        .mappings()
        .all()
    )

    curve_counts = (
        (
            await connection.execute(
                text(
                    """
                    SELECT intensity_measure_type, count(*) AS curve_count
                    FROM science.earthquake_numerical_hazard_curves
                    WHERE """
                    + ("aoi_code = :aoi" if aoi is not None else "1=1")
                    + " GROUP BY intensity_measure_type"
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    curves_by_imt = {r["intensity_measure_type"]: int(r["curve_count"]) for r in curve_counts}

    matrix: list[dict[str, Any]] = []
    for imt_norm, api_imt, period_s in TARGET_IMTS:
        for rp in TARGET_RETURN_PERIODS:
            matched_rasters = [
                dict(r)
                for r in raster_rows
                if r["intensity_measure_type"] == imt_norm
                and int(r["return_period_years_nominal"]) == int(rp["nominal_return_period_years"])
            ]
            has_verified_raster = any(
                r["availability_status"] == "VERIFIED_AVAILABLE" for r in matched_rasters
            )
            c_count = curves_by_imt.get(imt_norm, 0)
            if has_verified_raster:
                status = "VERIFIED_AVAILABLE"
            elif c_count > 0:
                status = "PARTIAL_PRODUCT_COVERAGE"
            else:
                status = "METADATA_ONLY"
            matrix.append(
                {
                    "dataset_key": ESHM20_DATASET_KEY,
                    "source_revision": ESHM20_SOURCE_REVISION,
                    "intensity_measure_type": imt_norm,
                    "api_imt": api_imt,
                    "oscillator_period_s": period_s,
                    "unit": "g",
                    "return_period_years_nominal": rp["nominal_return_period_years"],
                    "return_period_years_exact": rp["exact_return_period_years"],
                    "annual_exceedance_probability": rp["api_poe"],
                    "exceedance_probability_50yr": rp["exceedance_probability_50yr"],
                    "reference_site_condition": ESHM20_REFERENCE_SOIL_TYPE,
                    "reference_vs30_m_s": ESHM20_REFERENCE_VS30_M_S,
                    "availability_status": status,
                    "persisted_curve_count_for_imt": c_count,
                    "persisted_rasters": matched_rasters,
                    "source_license": ESHM20_LICENSE_SPDX,
                    "rights_status": "OPEN_CC_BY_4_0",
                }
            )

    return {
        **EQ6_SCIENTIFIC_ENVELOPE,
        "dataset_key": ESHM20_DATASET_KEY,
        "source_revision": ESHM20_SOURCE_REVISION,
        "dois": {
            "main_datasets": ESHM20_DOI_MAIN,
            "output_datasets": ESHM20_DOI_OUTPUT,
            "technical_report": ESHM20_DOI_REPORT,
        },
        "source_license": ESHM20_LICENSE_SPDX,
        "attribution": ESHM20_ATTRIBUTION,
        "psha_gmm_distinction_note": (
            "ESHM20 numerical PSHA products are strictly separate from EQ-7R Akkar-Sandikkaya-Bommer (2014) "
            "illustrative GMM scenarios; they are never merged or presented as the same model output."
        ),
        "spatial_interpretation_note": SPATIAL_INTERPRETATION_DISCLAIMER,
        "count": len(matrix),
        "products": matrix,
    }


@router.get("/hazard/numerical-curves")
async def hazard_numerical_curves(
    connection: Database,
    aoi: str | None = Query(None, max_length=64),
    location_label: str | None = Query(None, max_length=64),
    imt: Literal["PGA", "SA_0_2S", "SA_1_0S"] | None = Query(None),
    aggregation_type: Literal["arithmetic", "ordinal"] | None = Query(None),
    limit: int = Query(default=24, ge=1, le=50),
    offset: int = Query(default=0, ge=0, le=5000),
) -> dict[str, Any]:
    """Return persisted, mathematically validated ESHM20 numerical hazard curves."""
    clauses = ["1=1"]
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if aoi is not None:
        clauses.append("aoi_code = :aoi")
        params["aoi"] = aoi
    if location_label is not None:
        clauses.append("location_label = :loc")
        params["loc"] = location_label
    if imt is not None:
        clauses.append("intensity_measure_type = :imt")
        params["imt"] = imt
    if aggregation_type is not None:
        clauses.append("aggregation_type = :agg")
        params["agg"] = aggregation_type

    where_sql = " AND ".join(clauses)
    total = int(
        (
            await connection.execute(
                text(
                    "SELECT count(*) FROM science.earthquake_numerical_hazard_curves WHERE "
                    + where_sql
                ),
                params,
            )
        ).scalar_one()
    )
    rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT id, dataset_key, source_model_id, source_revision, aoi_code,
                           location_label, requested_latitude, requested_longitude,
                           grid_node_latitude, grid_node_longitude, node_offset_km,
                           intensity_measure_type, oscillator_period_s, unit,
                           exceedance_quantity, time_horizon_years,
                           reference_site_condition, reference_vs30_m_s,
                           aggregation_type, aggregation_level, point_count,
                           curve_points, derived_poisson_points, poisson_derivation_metadata,
                           monotonicity_verified, validation_status,
                           source_url, source_license, attribution, rights_status,
                           source_sha256, content_sha256, acquired_at, limitations
                    FROM science.earthquake_numerical_hazard_curves
                    WHERE """
                    + where_sql
                    + " ORDER BY location_label, intensity_measure_type, aggregation_type, aggregation_level "
                    "LIMIT :limit OFFSET :offset"
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    return {
        **EQ6_SCIENTIFIC_ENVELOPE,
        "availability_status": "VERIFIED_AVAILABLE" if total > 0 else "NOT_AVAILABLE",
        "total_count": total,
        "count": len(rows),
        "limit": limit,
        "offset": offset,
        "curves": [dict(r) for r in rows],
    }


@router.get("/hazard/numerical-curves/{curve_id}")
async def hazard_numerical_curve_detail(
    curve_id: UUID,
    connection: Database,
) -> dict[str, Any]:
    """Return a single persisted, mathematically validated ESHM20 numerical hazard curve."""
    row = (
        (
            await connection.execute(
                text(
                    """
                    SELECT id, dataset_key, source_model_id, source_revision, aoi_code,
                           location_label, requested_latitude, requested_longitude,
                           grid_node_latitude, grid_node_longitude, node_offset_km,
                           intensity_measure_type, oscillator_period_s, unit,
                           exceedance_quantity, time_horizon_years,
                           reference_site_condition, reference_vs30_m_s,
                           aggregation_type, aggregation_level, point_count,
                           curve_points, derived_poisson_points, poisson_derivation_metadata,
                           monotonicity_verified, validation_status,
                           source_url, source_license, attribution, rights_status,
                           source_sha256, content_sha256, acquired_at, limitations
                    FROM science.earthquake_numerical_hazard_curves
                    WHERE id = :cid
                    """
                ),
                {"cid": curve_id},
            )
        )
        .mappings()
        .first()
    )
    if row is None:
        raise HTTPException(404, "Numerical hazard curve not found")
    return {**EQ6_SCIENTIFIC_ENVELOPE, "curve": dict(row)}


@router.get("/hazard/rasters")
async def hazard_numerical_rasters(
    connection: Database,
    aoi: str | None = Query(None, max_length=64),
    imt: Literal["PGA", "SA_0_2S", "SA_1_0S"] | None = Query(None),
    return_period_years: int | None = Query(None, ge=1, le=100000),
    limit: int = Query(default=24, ge=1, le=50),
) -> dict[str, Any]:
    """Return MapLibre-ready metadata for persisted ESHM20 native-grid COG hazard rasters."""
    clauses = ["1=1"]
    params: dict[str, Any] = {"limit": limit}
    if aoi is not None:
        clauses.append("aoi_code = :aoi")
        params["aoi"] = aoi
    if imt is not None:
        clauses.append("intensity_measure_type = :imt")
        params["imt"] = imt
    if return_period_years is not None:
        clauses.append("return_period_years_nominal = :rp")
        params["rp"] = return_period_years

    rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT id, dataset_key, source_model_id, source_revision, aoi_code,
                           product_key, intensity_measure_type, oscillator_period_s, unit,
                           return_period_years_nominal, return_period_years_exact,
                           annual_exceedance_probability, exceedance_probability_50yr,
                           reference_site_condition, reference_vs30_m_s,
                           aggregation_type, aggregation_level, crs, native_resolution_deg,
                           width, height, nodata_value, valid_cell_count, total_cell_count,
                           min_value, max_value, mean_value, bounds_wgs84, legend_metadata,
                           object_ref, raw_sha256, cog_sha256, file_size_bytes,
                           is_cog, cog_valid, resampling_method,
                           source_license, attribution, rights_status, availability_status,
                           acquired_at, limitations
                    FROM science.earthquake_numerical_hazard_rasters
                    WHERE """
                    + " AND ".join(clauses)
                    + " ORDER BY aoi_code, intensity_measure_type, return_period_years_nominal "
                    "LIMIT :limit"
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    return {
        **EQ6_SCIENTIFIC_ENVELOPE,
        "availability_status": "VERIFIED_AVAILABLE" if rows else "NOT_AVAILABLE",
        "count": len(rows),
        "rasters": [dict(r) for r in rows],
    }


@router.get("/hazard/rasters/{raster_id}/sample")
async def hazard_numerical_raster_sample(
    raster_id: UUID,
    connection: Database,
    lat: float = Query(..., ge=-90.0, le=90.0),
    lon: float = Query(..., ge=-180.0, le=180.0),
) -> dict[str, Any]:
    """Bounded, path-traversal-safe windowed point sample from a persisted ESHM20 COG."""
    from .eshm20 import SourceAccessError, sample_hazard_cog_windowed

    row = (
        (
            await connection.execute(
                text(
                    """
                    SELECT id, dataset_key, source_revision, aoi_code, product_key,
                           intensity_measure_type, oscillator_period_s, unit,
                           return_period_years_nominal, return_period_years_exact,
                           reference_site_condition, reference_vs30_m_s,
                           crs, native_resolution_deg, nodata_value, object_ref,
                           cog_sha256, source_license, attribution, rights_status,
                           availability_status
                    FROM science.earthquake_numerical_hazard_rasters
                    WHERE id = :rid
                    """
                ),
                {"rid": raster_id},
            )
        )
        .mappings()
        .first()
    )
    if row is None:
        raise HTTPException(404, "Numerical hazard raster not found")
    if row["availability_status"] != "VERIFIED_AVAILABLE":
        raise HTTPException(409, f"Hazard raster unavailable: {row['availability_status']}")

    root = _default_eshm20_hazard_root()
    try:
        sample = sample_hazard_cog_windowed(
            root / str(row["object_ref"]),
            allowed_root=root,
            lat=lat,
            lon=lon,
        )
    except SourceAccessError as exc:
        raise HTTPException(403, str(exc)) from exc

    return {
        **EQ6_SCIENTIFIC_ENVELOPE,
        "raster_id": str(row["id"]),
        "product_key": row["product_key"],
        "aoi_code": row["aoi_code"],
        "intensity_measure_type": row["intensity_measure_type"],
        "oscillator_period_s": row["oscillator_period_s"],
        "unit": row["unit"],
        "return_period_years_nominal": int(row["return_period_years_nominal"]),
        "return_period_years_exact": float(row["return_period_years_exact"]),
        "reference_site_condition": row["reference_site_condition"],
        "reference_vs30_m_s": float(row["reference_vs30_m_s"]),
        "crs": row["crs"],
        "native_resolution_deg": float(row["native_resolution_deg"]),
        "requested_lat": lat,
        "requested_lon": lon,
        "sample": sample,
        "source_license": row["source_license"],
        "attribution": row["attribution"],
        "rights_status": row["rights_status"],
    }


# ---------------------------------------------------------------------------
# EQ-BE4 MapLibre Hazard Tiles, Atlas Density, MVT & Aftershock Uncertainty API
# ---------------------------------------------------------------------------


@router.get("/hazard/rasters/{raster_id}/tilejson")
async def hazard_numerical_raster_tilejson(
    raster_id: UUID,
    connection: Database,
) -> dict[str, Any]:
    """Return MapLibre TileJSON 3.0.0 metadata, legend stops, and NoData contract for a persisted COG."""
    from .hazard_tiles import build_hazard_tilejson

    row = (
        (
            await connection.execute(
                text(
                    """
                    SELECT id, dataset_key, source_revision, aoi_code, product_key,
                           intensity_measure_type, oscillator_period_s, unit,
                           return_period_years_nominal, return_period_years_exact,
                           reference_site_condition, reference_vs30_m_s,
                           native_resolution_deg, nodata_value, min_value, max_value,
                           bounds_wgs84, cog_sha256, source_license, attribution,
                           rights_status, availability_status
                    FROM science.earthquake_numerical_hazard_rasters
                    WHERE id = :rid
                    """
                ),
                {"rid": raster_id},
            )
        )
        .mappings()
        .first()
    )
    if row is None:
        raise HTTPException(404, "Numerical hazard raster not found")
    if row["availability_status"] != "VERIFIED_AVAILABLE":
        raise HTTPException(409, f"Hazard raster unavailable: {row['availability_status']}")

    tile_url = f"/api/v1/earthquakes/hazard/rasters/{row['id']}/tiles/{{z}}/{{x}}/{{y}}.png"
    return build_hazard_tilejson(raster_row=dict(row), tile_url_template=tile_url)


@router.get("/hazard/rasters/{raster_id}/tiles/{z}/{x}/{y}.png")
async def hazard_numerical_raster_tile_png(
    raster_id: UUID,
    z: int,
    x: int,
    y: int,
    connection: Database,
) -> Response:
    """Serve bounded EPSG:3857 RGBA PNG display tile for a persisted ESHM20 COG (NoData transparent)."""
    from .eshm20 import SourceAccessError
    from .hazard_tiles import render_hazard_cog_tile

    row = (
        (
            await connection.execute(
                text(
                    """
                    SELECT id, object_ref, min_value, max_value, nodata_value,
                           cog_sha256, source_revision, availability_status,
                           source_license, attribution
                    FROM science.earthquake_numerical_hazard_rasters
                    WHERE id = :rid
                    """
                ),
                {"rid": raster_id},
            )
        )
        .mappings()
        .first()
    )
    if row is None:
        raise HTTPException(404, "Numerical hazard raster not found")
    if row["availability_status"] != "VERIFIED_AVAILABLE":
        raise HTTPException(409, f"Hazard raster unavailable: {row['availability_status']}")

    root = _default_eshm20_hazard_root()
    try:
        png_bytes, has_data = render_hazard_cog_tile(
            root / str(row["object_ref"]),
            allowed_root=root,
            z=z,
            x=x,
            y=y,
            vmin=float(row["min_value"]),
            vmax=float(row["max_value"]),
            nodata=float(row["nodata_value"]),
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except SourceAccessError as exc:
        raise HTTPException(403, str(exc)) from exc

    return Response(
        content=png_bytes,
        media_type="image/png",
        headers={
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
            "X-AFET360-COG-SHA256": str(row["cog_sha256"]),
            "X-AFET360-Source-Revision": str(row["source_revision"]),
            "X-AFET360-Tile-Has-Data": "true" if has_data else "false",
            "X-AFET360-Source-License": str(row["source_license"]),
        },
    )


@router.get("/aftershocks/sequences/{sequence_id}/stai")
async def aftershock_sequence_stai(
    sequence_id: UUID,
    connection: Database,
) -> dict[str, Any]:
    """Return persisted STAI early-time empirical completeness diagnostics for an aftershock cohort."""
    row = (
        (
            await connection.execute(
                text(
                    """
                    SELECT id, study_type, sequence_id, sequence_key, snapshot_label,
                           method_version, random_seed, validity_status, parameters,
                           result_payload, input_checksum, output_checksum,
                           source_rights, created_at
                    FROM science.earthquake_aftershock_uncertainty_studies
                    WHERE sequence_id = :sid AND study_type = 'STAI_DIAGNOSTIC'
                    ORDER BY created_at DESC
                    LIMIT 1
                    """
                ),
                {"sid": sequence_id},
            )
        )
        .mappings()
        .first()
    )
    if row is None:
        raise HTTPException(404, "STAI diagnostic study not found for sequence")
    return {**EQ6_SCIENTIFIC_ENVELOPE, "study": dict(row)}


@router.get("/aftershocks/sequences/{sequence_id}/uncertainty")
async def aftershock_sequence_uncertainty(
    sequence_id: UUID,
    connection: Database,
    study_type: Literal["OMORI_JOINT_UNCERTAINTY", "AFTERSHOCK_SENSITIVITY_GRID"] | None = Query(
        None
    ),
) -> dict[str, Any]:
    """Return persisted Omori-Utsu joint NHPP bootstrap uncertainty and/or sensitivity grid."""
    clauses = [
        "sequence_id = :sid",
        "study_type IN ('OMORI_JOINT_UNCERTAINTY', 'AFTERSHOCK_SENSITIVITY_GRID')",
    ]
    params: dict[str, Any] = {"sid": sequence_id}
    if study_type is not None:
        clauses.append("study_type = :stype")
        params["stype"] = study_type

    rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT id, study_type, sequence_id, sequence_key, snapshot_label,
                           method_version, random_seed, validity_status, parameters,
                           result_payload, input_checksum, output_checksum,
                           source_rights, created_at
                    FROM science.earthquake_aftershock_uncertainty_studies
                    WHERE """
                    + " AND ".join(clauses)
                    + " ORDER BY study_type ASC, created_at DESC"
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    if not rows:
        raise HTTPException(404, "Aftershock uncertainty/sensitivity studies not found for sequence")
    return {
        **EQ6_SCIENTIFIC_ENVELOPE,
        "sequence_id": str(sequence_id),
        "count": len(rows),
        "studies": [dict(r) for r in rows],
    }


# ---------------------------------------------------------------------------
# EQ-BE2 Advanced Scientific & Provenance Read-Only Endpoints (Additive)
# ---------------------------------------------------------------------------


@router.get("/analytics/tinti-mulargia")
async def analytics_tinti_mulargia(
    connection: Database,
    analysis_run_id: UUID | None = None,
    snapshot_label: str | None = Query(None, max_length=96),
    limit: Limit = 50,
) -> dict[str, Any]:
    """Return persisted Tinti-Mulargia (1987) discrete MLE GR estimates paired with cohort metadata."""
    clauses = ["g.algorithm_version = 'eq4.gutenberg_richter.tinti_mulargia.v1'"]
    params: dict[str, Any] = {"limit": limit}
    if analysis_run_id is not None:
        clauses.append("g.analysis_run_id = :run_id")
        params["run_id"] = analysis_run_id
    if snapshot_label is not None:
        clauses.append("ar.snapshot_label = :snapshot_label")
        params["snapshot_label"] = snapshot_label

    rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT g.id, g.analysis_run_id, ar.snapshot_label, ar.aoi_code,
                           g.algorithm_version, g.magnitude_type_group, g.bin_width,
                           g.acquisition_magnitude_floor, g.mc_used, g.censoring_status,
                           g.sample_count, g.observation_years, g.b_value,
                           g.a_value_cumulative, g.a_value_annualized,
                           g.annual_rate_above_mc, g.uncertainty, g.scientific_status,
                           g.failure_reason, g.created_at
                    FROM science.earthquake_gr_estimates g
                    JOIN science.earthquake_analysis_runs ar ON ar.id = g.analysis_run_id
                    WHERE """
                    + " AND ".join(clauses)
                    + " ORDER BY g.created_at DESC, g.id LIMIT :limit"
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    return {
        **EQ6_SCIENTIFIC_ENVELOPE,
        "estimator": "TINTI_MULARGIA_DISCRETE_MLE",
        "count": len(rows),
        "estimates": [dict(r) for r in rows],
        "source_scope": "LOCAL_RESEARCH_ONLY; PUBLIC_SERVING_FAIL_CLOSED_REQUIRED",
    }


@router.get("/analytics/temporal-completeness")
async def analytics_temporal_completeness(
    connection: Database,
    analysis_run_id: UUID | None = None,
    snapshot_label: str | None = Query(None, max_length=96),
    estimator: Literal["MAXC", "GFT_90", "GFT_95", "MBS"] | None = None,
    limit: int = Query(default=100, ge=1, le=500),
) -> dict[str, Any]:
    """Return persisted multi-window temporal completeness Mc(t) records."""
    clauses = ["1=1"]
    params: dict[str, Any] = {"limit": limit}
    if analysis_run_id is not None:
        clauses.append("analysis_run_id = :run_id")
        params["run_id"] = analysis_run_id
    if snapshot_label is not None:
        clauses.append("snapshot_label = :snapshot_label")
        params["snapshot_label"] = snapshot_label
    if estimator is not None:
        clauses.append("estimator = :estimator")
        params["estimator"] = estimator

    rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT id, analysis_run_id, snapshot_label, aoi_code,
                           magnitude_type_group, window_start, window_end,
                           window_convention, is_overlapping, estimator,
                           sample_count, estimated_mc, uncertainty_mc,
                           validity_status, coverage_limitation,
                           input_checksum, output_checksum, created_at
                    FROM science.earthquake_temporal_completeness_windows
                    WHERE """
                    + " AND ".join(clauses)
                    + " ORDER BY snapshot_label, window_start ASC, estimator LIMIT :limit"
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    return {
        **EQ6_SCIENTIFIC_ENVELOPE,
        "count": len(rows),
        "windows": [dict(r) for r in rows],
        "scientific_caution": (
            "Temporal Mc variation reflects seismic network geometry, ISC 2023-2026 bulletin lag, "
            "and magnitude scale shifts; NEVER interpret Mc(t) directly as physical seismicity change."
        ),
        "source_scope": "LOCAL_RESEARCH_ONLY; PUBLIC_SERVING_FAIL_CLOSED_REQUIRED",
    }


@router.get("/clustering/runs/{run_id}/members-geojson")
async def clustering_run_members_geojson(
    connection: Database,
    run_id: UUID,
    cluster_id: UUID | None = None,
    include_noise: bool = True,
    only_noise: bool = False,
    limit: int = Query(default=200, ge=1, le=500),
    offset: Offset = 0,
) -> dict[str, Any]:
    """Run-scoped paginated GeoJSON of cluster member & noise geometries joined from canonical events."""
    run_row = (
        (
            await connection.execute(
                text(
                    "SELECT id, snapshot_label, aoi_code, algorithm, event_count, "
                    "cluster_count, noise_count FROM science.earthquake_clustering_runs WHERE id = :rid"
                ),
                {"rid": run_id},
            )
        )
        .mappings()
        .first()
    )
    if run_row is None:
        raise HTTPException(404, "Clustering run not found")
    if only_noise and cluster_id is not None:
        raise HTTPException(422, "Cannot combine only_noise=true with cluster_id")

    clauses = ["m.clustering_run_id = :rid"]
    params: dict[str, Any] = {
        "rid": run_id,
        "snap": run_row["snapshot_label"],
        "limit": limit + 1,
        "offset": offset,
    }
    if cluster_id is not None:
        clauses.append("m.cluster_id = :cid")
        params["cid"] = cluster_id
    if only_noise:
        clauses.append("m.is_noise = true")
    elif not include_noise:
        clauses.append("m.is_noise = false")

    await connection.execute(text("SET LOCAL statement_timeout = '8000ms'"))

    total_matched = int(
        (
            await connection.execute(
                text(
                    "SELECT count(*) FROM science.earthquake_cluster_memberships m WHERE "
                    + " AND ".join(clauses)
                ),
                params,
            )
        ).scalar_one()
    )

    rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT m.clustering_run_id, m.cluster_id, m.event_id, m.cluster_label,
                           m.is_noise, m.point_role, m.membership_strength, m.core_distance_km,
                           c.origin_time, c.latitude, c.longitude, c.depth_km, c.depth_fixed,
                           c.magnitude, c.magnitude_type
                    FROM science.earthquake_cluster_memberships m
                    LEFT JOIN (
                        SELECT ce.canonical_event_id::text AS ev_id_text,
                               ce.origin_time, ce.latitude, ce.longitude,
                               ce.depth_km, ce.depth_fixed, ce.magnitude, ce.magnitude_type
                        FROM science.canonical_earthquake_events ce
                        JOIN science.earthquake_reconciliation_runs rr
                          ON rr.id = ce.reconciliation_run_id
                        WHERE rr.snapshot_label = :snap
                    ) c ON c.ev_id_text = m.event_id
                    WHERE """
                    + " AND ".join(clauses)
                    + " ORDER BY m.cluster_label ASC, m.event_id ASC LIMIT :limit OFFSET :offset"
                ),
                params,
            )
        )
        .mappings()
        .all()
    )

    page_rows = rows[:limit]
    features: list[dict[str, Any]] = []
    missing_geom = 0
    for r in page_rows:
        has_geom = r["longitude"] is not None and r["latitude"] is not None
        if not has_geom:
            missing_geom += 1
        features.append(
            {
                "type": "Feature",
                "geometry": (
                    {
                        "type": "Point",
                        "coordinates": [float(r["longitude"]), float(r["latitude"])],
                    }
                    if has_geom
                    else None
                ),
                "properties": {
                    "clustering_run_id": str(r["clustering_run_id"]),
                    "cluster_id": str(r["cluster_id"]) if r["cluster_id"] else None,
                    "canonical_event_id": r["event_id"],
                    "cluster_label": int(r["cluster_label"]),
                    "membership_type": "NOISE" if r["is_noise"] else "ASSIGNED_MEMBER",
                    "point_role": r["point_role"],
                    "membership_strength": float(r["membership_strength"]),
                    "origin_time": r["origin_time"].isoformat()
                    if r["origin_time"]
                    else None,
                    "magnitude": float(r["magnitude"])
                    if r["magnitude"] is not None
                    else None,
                    "magnitude_type": r["magnitude_type"],
                    "depth_km": float(r["depth_km"])
                    if r["depth_km"] is not None
                    else None,
                    "depth_fixed": r["depth_fixed"],
                    "geometry_availability": "AVAILABLE"
                    if has_geom
                    else "MISSING_GEOMETRY",
                },
            }
        )

    assigned_total = int(run_row["event_count"]) - int(run_row["noise_count"])
    return {
        **EQ6_SCIENTIFIC_ENVELOPE,
        "type": "FeatureCollection",
        "crs": "OGC:CRS84 (WGS84 lon,lat)",
        "clustering_run_id": str(run_id),
        "snapshot_label": run_row["snapshot_label"],
        "run_event_count": int(run_row["event_count"]),
        "run_assigned_count": assigned_total,
        "run_noise_count": int(run_row["noise_count"]),
        "total_matched": total_matched,
        "returned_count": len(features),
        "missing_geometry_count": missing_geom,
        "next_offset": offset + limit
        if len(rows) > limit and offset + limit <= 10000
        else None,
        "features": features,
        "source_scope": "LOCAL_RESEARCH_ONLY; PUBLIC_SERVING_FAIL_CLOSED_REQUIRED",
    }


@router.get("/clustering/clusters/{cluster_id}/details")
async def clustering_cluster_extended_details(
    connection: Database, cluster_id: UUID
) -> dict[str, Any]:
    """Compute cluster-specific magnitude, depth, temporal & 2D fault proximity stats from real members."""
    cl_row = (
        (
            await connection.execute(
                text(
                    """
                    SELECT cl.id, cl.clustering_run_id, cl.cluster_label, cl.event_count,
                           cl.temporal_start, cl.temporal_end, cl.duration_days,
                           cl.centroid_lat, cl.centroid_lon, cl.spatial_radius_km,
                           cr.snapshot_label, cr.aoi_code, cr.algorithm
                    FROM science.earthquake_clusters cl
                    JOIN science.earthquake_clustering_runs cr ON cr.id = cl.clustering_run_id
                    WHERE cl.id = :cid
                    """
                ),
                {"cid": cluster_id},
            )
        )
        .mappings()
        .first()
    )
    if cl_row is None:
        raise HTTPException(404, "Cluster not found")

    stats = (
        (
            await connection.execute(
                text(
                    """
                    WITH mems AS (
                        SELECT m.event_id, ce.magnitude, ce.depth_km, ce.depth_fixed,
                               ce.origin_time, fp.distance_km AS fault_dist_km
                        FROM science.earthquake_cluster_memberships m
                        LEFT JOIN (
                            SELECT ce2.canonical_event_id::text AS ev_id_text,
                                   ce2.magnitude, ce2.depth_km, ce2.depth_fixed, ce2.origin_time
                            FROM science.canonical_earthquake_events ce2
                            JOIN science.earthquake_reconciliation_runs rr
                              ON rr.id = ce2.reconciliation_run_id
                            WHERE rr.snapshot_label = :snap
                        ) ce ON ce.ev_id_text = m.event_id
                        LEFT JOIN science.earthquake_fault_proximity_results fp
                          ON fp.event_id = m.event_id
                        WHERE m.cluster_id = :cid AND m.is_noise = false
                    )
                    SELECT
                        count(*)::int AS member_count,
                        min(magnitude) AS mag_min,
                        max(magnitude) AS mag_max,
                        avg(magnitude) AS mag_mean,
                        percentile_cont(0.5) WITHIN GROUP (ORDER BY magnitude) AS mag_median,
                        count(depth_km)::int AS depth_known_count,
                        min(depth_km) AS depth_min_km,
                        max(depth_km) AS depth_max_km,
                        percentile_cont(0.5) WITHIN GROUP (ORDER BY depth_km) AS depth_median_km,
                        count(*) FILTER (WHERE depth_fixed = true)::int AS depth_fixed_count,
                        min(origin_time) AS first_origin_utc,
                        max(origin_time) AS last_origin_utc,
                        count(fault_dist_km)::int AS fault_proximity_count,
                        min(fault_dist_km) AS fault_dist_min_km,
                        percentile_cont(0.5) WITHIN GROUP (ORDER BY fault_dist_km) AS fault_dist_median_km,
                        max(fault_dist_km) AS fault_dist_max_km
                    FROM mems
                    """
                ),
                {"cid": cluster_id, "snap": cl_row["snapshot_label"]},
            )
        )
        .mappings()
        .one()
    )

    return {
        **EQ6_SCIENTIFIC_ENVELOPE,
        "cluster_id": str(cluster_id),
        "clustering_run_id": str(cl_row["clustering_run_id"]),
        "snapshot_label": cl_row["snapshot_label"],
        "algorithm": cl_row["algorithm"],
        "cluster_label": int(cl_row["cluster_label"]),
        "member_count": int(stats["member_count"]),
        "magnitude_distribution": {
            "min": round(float(stats["mag_min"]), 3)
            if stats["mag_min"] is not None
            else None,
            "median": round(float(stats["mag_median"]), 3)
            if stats["mag_median"] is not None
            else None,
            "mean": round(float(stats["mag_mean"]), 3)
            if stats["mag_mean"] is not None
            else None,
            "max": round(float(stats["mag_max"]), 3)
            if stats["mag_max"] is not None
            else None,
        },
        "depth_distribution_km": {
            "known_count": int(stats["depth_known_count"]),
            "fixed_count": int(stats["depth_fixed_count"]),
            "min": round(float(stats["depth_min_km"]), 3)
            if stats["depth_min_km"] is not None
            else None,
            "median": round(float(stats["depth_median_km"]), 3)
            if stats["depth_median_km"] is not None
            else None,
            "max": round(float(stats["depth_max_km"]), 3)
            if stats["depth_max_km"] is not None
            else None,
        },
        "temporal_extent": {
            "start_utc": stats["first_origin_utc"],
            "end_utc": stats["last_origin_utc"],
            "duration_days": float(cl_row["duration_days"]),
        },
        "fault_proximity_2d_surface_km": {
            "available_count": int(stats["fault_proximity_count"]),
            "min": round(float(stats["fault_dist_min_km"]), 3)
            if stats["fault_dist_min_km"] is not None
            else None,
            "median": round(float(stats["fault_dist_median_km"]), 3)
            if stats["fault_dist_median_km"] is not None
            else None,
            "max": round(float(stats["fault_dist_max_km"]), 3)
            if stats["fault_dist_max_km"] is not None
            else None,
            "distance_metric": "2D_SURFACE_TRACE_WGS84_GEODESIC_NOT_CAUSAL",
        },
        "hull_or_rupture_extent": "NOT_FABRICATED_POINT_MEMBERS_ONLY",
        "source_scope": "LOCAL_RESEARCH_ONLY; PUBLIC_SERVING_FAIL_CLOSED_REQUIRED",
    }


@router.get("/aftershocks/sequences/{sequence_id}/members")
async def aftershock_sequence_members(
    connection: Database,
    sequence_id: UUID,
    eligibility: Literal["eligible", "excluded", "all"] = "eligible",
    min_magnitude: float | None = Query(None, ge=-10, le=15),
    start: UtcTime | None = None,
    end: UtcTime | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: Offset = 0,
) -> dict[str, Any]:
    """Sequence-scoped paginated aftershock members separated from the mainshock."""
    if start is not None and end is not None and start >= end:
        raise HTTPException(422, "start must be strictly earlier than end")

    seq_row = (
        (
            await connection.execute(
                text(
                    """
                    SELECT id, sequence_key, snapshot_label, aoi_code, mainshock_event_id,
                           mainshock_origin_time, mainshock_magnitude, spatial_radius_km,
                           temporal_window_days, mc_threshold, candidate_aftershock_count,
                           eligible_aftershock_count, sequence_payload
                    FROM science.earthquake_sequences
                    WHERE id = :sid
                    """
                ),
                {"sid": sequence_id},
            )
        )
        .mappings()
        .first()
    )
    if seq_row is None:
        raise HTTPException(404, "Aftershock sequence not found")

    clauses = ["sequence_id = :sid"]
    params: dict[str, Any] = {"sid": sequence_id, "limit": limit + 1, "offset": offset}
    if eligibility == "eligible":
        clauses.append("eligibility_status = 'ELIGIBLE'")
    elif eligibility == "excluded":
        clauses.append("eligibility_status <> 'ELIGIBLE'")
    if min_magnitude is not None:
        clauses.append("magnitude >= :min_mag")
        params["min_mag"] = min_magnitude
    if start is not None:
        clauses.append("origin_time >= :start")
        params["start"] = start
    if end is not None:
        clauses.append("origin_time < :end")
        params["end"] = end

    total_matched = int(
        (
            await connection.execute(
                text(
                    "SELECT count(*) FROM science.earthquake_sequence_members WHERE "
                    + " AND ".join(clauses)
                ),
                params,
            )
        ).scalar_one()
    )

    rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT id, sequence_id, canonical_event_id, mainshock_event_id,
                           origin_time, elapsed_days, latitude, longitude,
                           depth_km, depth_fixed, magnitude, magnitude_type,
                           magnitude_family, distance_from_mainshock_km,
                           eligibility_status, exclusion_reason, source_rights
                    FROM science.earthquake_sequence_members
                    WHERE """
                    + " AND ".join(clauses)
                    + " ORDER BY origin_time ASC, canonical_event_id ASC LIMIT :limit OFFSET :offset"
                ),
                params,
            )
        )
        .mappings()
        .all()
    )
    pl = dict(seq_row["sequence_payload"])
    return {
        **EQ6_SCIENTIFIC_ENVELOPE,
        "sequence_id": str(sequence_id),
        "sequence_key": seq_row["sequence_key"],
        "snapshot_label": seq_row["snapshot_label"],
        "mainshock": {
            "canonical_event_id": seq_row["mainshock_event_id"],
            "origin_time": seq_row["mainshock_origin_time"],
            "latitude": pl.get("mainshock_latitude"),
            "longitude": pl.get("mainshock_longitude"),
            "magnitude": float(seq_row["mainshock_magnitude"]),
            "magnitude_type": pl.get("mainshock_magnitude_type"),
            "excluded_from_members": True,
        },
        "selection_parameters": {
            "spatial_radius_km": float(seq_row["spatial_radius_km"]),
            "temporal_window_days": float(seq_row["temporal_window_days"]),
            "mc_threshold": float(seq_row["mc_threshold"]),
            "distance_convention": "WGS84_HAVERSINE_KM",
        },
        "total_candidate_count": int(seq_row["candidate_aftershock_count"]),
        "total_eligible_count": int(seq_row["eligible_aftershock_count"]),
        "total_matched": total_matched,
        "returned_count": len(rows[:limit]),
        "next_offset": offset + limit
        if len(rows) > limit and offset + limit <= 10000
        else None,
        "members": [dict(r) for r in rows[:limit]],
        "source_scope": "LOCAL_RESEARCH_ONLY; PUBLIC_SERVING_FAIL_CLOSED_REQUIRED",
    }


@router.get("/aftershocks/sequences/{sequence_id}/observed-series")
async def aftershock_sequence_observed_series(
    connection: Database,
    sequence_id: UUID,
    bin_granularity: Literal["DAILY_1D", "SIX_HOUR_6H", "THREE_DAY_3D"] = "DAILY_1D",
) -> dict[str, Any]:
    """Return persisted observed aftershock histogram series (distinct from model fitted curves)."""
    row = (
        (
            await connection.execute(
                text(
                    """
                    SELECT id, sequence_id, sequence_key, snapshot_label,
                           mainshock_origin_time, magnitude_threshold, bin_granularity,
                           window_start_days, window_end_days, total_eligible_events,
                           bins_payload, input_checksum, output_checksum, created_at
                    FROM science.earthquake_observed_aftershock_series
                    WHERE sequence_id = :sid AND bin_granularity = :gran
                    """
                ),
                {"sid": sequence_id, "gran": bin_granularity},
            )
        )
        .mappings()
        .first()
    )
    if row is None:
        raise HTTPException(
            404, "Observed aftershock series not found for sequence/granularity"
        )
    return {
        **EQ6_SCIENTIFIC_ENVELOPE,
        "series_id": str(row["id"]),
        "sequence_id": str(row["sequence_id"]),
        "sequence_key": row["sequence_key"],
        "snapshot_label": row["snapshot_label"],
        "mainshock_origin_time": row["mainshock_origin_time"],
        "magnitude_threshold": float(row["magnitude_threshold"]),
        "bin_granularity": row["bin_granularity"],
        "window_start_days": float(row["window_start_days"]),
        "window_end_days": float(row["window_end_days"]),
        "total_eligible_events": int(row["total_eligible_events"]),
        "rate_unit": "events_per_day",
        "bins": row["bins_payload"],
        "input_checksum": row["input_checksum"],
        "output_checksum": row["output_checksum"],
        "is_observed_empirical_histogram": True,
        "model_comparison_note": (
            "Observed empirical rate (events/day) over verified eligible members; "
            "compare only against Omori/ETAS models fitted on the identical sequence_id and mc_threshold."
        ),
        "source_scope": "LOCAL_RESEARCH_ONLY; PUBLIC_SERVING_FAIL_CLOSED_REQUIRED",
    }


@router.get("/provenance/lineage")
async def earthquake_provenance_lineage(
    connection: Database,
    snapshot_label: str | None = Query(None, max_length=96),
) -> dict[str, Any]:
    """Return verified Snapshot -> Acquisition -> Source Revision -> Canonical -> Scientific Run lineage."""
    snap_clauses = ["1=1"]
    params: dict[str, Any] = {}
    if snapshot_label is not None:
        snap_clauses.append("rr.snapshot_label = :snap")
        params["snap"] = snapshot_label

    rec_runs = (
        (
            await connection.execute(
                text(
                    """
                    SELECT rr.id, rr.snapshot_label, rr.algorithm_version,
                           rr.input_checksum, rr.output_checksum,
                           rr.input_record_count, rr.canonical_event_count,
                           rr.created_at
                    FROM science.earthquake_reconciliation_runs rr
                    WHERE """
                    + " AND ".join(snap_clauses)
                    + " ORDER BY rr.snapshot_label ASC"
                ),
                params,
            )
        )
        .mappings()
        .all()
    )

    acq_rows = (
        (
            await connection.execute(
                text(
                    """
                    SELECT id, provider, product_id, aoi_key, window_start, window_end,
                           cutoff_at, retrieved_at, valid_count, raw_sha256,
                           normalized_sha256, license_ref, attribution, details
                    FROM science.earthquake_acquisition_runs
                    ORDER BY retrieved_at DESC, id
                    """
                )
            )
        )
        .mappings()
        .all()
    )

    items: list[dict[str, Any]] = []
    for rr in rec_runs:
        s_label = rr["snapshot_label"]
        linked_acqs = [
            {
                "acquisition_run_id": str(a["id"]),
                "provider": a["provider"],
                "product_id": a["product_id"],
                "valid_count": int(a["valid_count"]),
                "raw_sha256": a["raw_sha256"],
                "license_ref": a["license_ref"],
                "attribution": a["attribution"],
                "verified_at": a["retrieved_at"],
                "link_status": "VERIFIED_LINK",
                "redistribution_scope": (
                    "OPEN_CC_BY_4_0"
                    if a["provider"] == "emsc"
                    else "PUBLIC_DOMAIN_USGS_AUTHORED"
                ),
            }
            for a in acq_rows
            if isinstance(a["details"], dict)
            and a["details"].get("snapshot_label") == s_label
        ]
        # Explicit ISC fail-closed lineage disclosure (raw rows never persisted in DB!)
        isc_node = {
            "provider": "isc",
            "product_id": "isc-bulletin-text-v1",
            "link_status": "RIGHTS_RESTRICTED",
            "access_rights": "ACADEMIC_CITATION_REQUIRED",
            "redistribution_scope": "LOCAL_RESEARCH_ONLY; PUBLIC_SERVING_FAIL_CLOSED_REQUIRED",
            "attribution": "International Seismological Centre (ISC), https://doi.org/10.31905/D808B830",
            "note": "Raw ISC records are fail-closed excluded from DB; local derived canonical references remain LOCAL_RESEARCH_ONLY.",
        }

        analysis_ids = [
            str(r[0])
            for r in (
                await connection.execute(
                    text(
                        "SELECT id FROM science.earthquake_analysis_runs "
                        "WHERE snapshot_label = :s ORDER BY id"
                    ),
                    {"s": s_label},
                )
            ).all()
        ]
        clustering_ids = [
            str(r[0])
            for r in (
                await connection.execute(
                    text(
                        "SELECT id FROM science.earthquake_clustering_runs "
                        "WHERE snapshot_label = :s ORDER BY id"
                    ),
                    {"s": s_label},
                )
            ).all()
        ]
        sequence_ids = [
            str(r[0])
            for r in (
                await connection.execute(
                    text(
                        "SELECT id FROM science.earthquake_sequences "
                        "WHERE snapshot_label = :s ORDER BY id"
                    ),
                    {"s": s_label},
                )
            ).all()
        ]
        eval_ids = [
            str(r[0])
            for r in (
                await connection.execute(
                    text(
                        "SELECT id FROM science.earthquake_model_evaluations "
                        "WHERE snapshot_label = :s ORDER BY id"
                    ),
                    {"s": s_label},
                )
            ).all()
        ]
        items.append(
            {
                "snapshot_label": s_label,
                "reconciliation_run_id": str(rr["id"]),
                "reconciliation_algorithm_version": rr["algorithm_version"],
                "canonical_event_count": int(rr["canonical_event_count"]),
                "input_checksum": rr["input_checksum"],
                "output_checksum": rr["output_checksum"],
                "lineage_status": "VERIFIED_LINK"
                if linked_acqs
                else "MISSING_RELATION",
                "acquisition_runs": linked_acqs,
                "restricted_sources": [isc_node],
                "downstream_scientific_runs": {
                    "analysis_run_ids": analysis_ids,
                    "clustering_run_ids": clustering_ids,
                    "sequence_ids": sequence_ids,
                    "evaluation_ids": eval_ids,
                },
                "source_scope": "LOCAL_RESEARCH_ONLY; PUBLIC_SERVING_FAIL_CLOSED_REQUIRED",
            }
        )

    return {
        **EQ6_SCIENTIFIC_ENVELOPE,
        "count": len(items),
        "lineage": items,
        "link_policy": "STRICT_FK_AND_MANIFEST_IDENTITY_ONLY_NO_AOI_INFERENCE",
    }


# ---------------------------------------------------------------------------
# EQ-7 Machine-Readable Scientific Capability Matrix & Communication Contract
# ---------------------------------------------------------------------------


@router.get("/capabilities")
async def earthquake_capabilities() -> dict[str, Any]:
    """Machine-readable capability matrix and TR/EN scientific communication disclaimers for Codex EQ-8."""
    return {
        **EQ6_SCIENTIFIC_ENVELOPE,
        "module": "afet360_earthquake_backend",
        "phase": "EQ-7",
        "automatic_collection_enabled": False,
        "capabilities": {
            "earthquake_catalogue": {
                "status": "IMPLEMENTED_AND_VALIDATED",
                "snapshots": [
                    "eq2-aegean-v1",
                    "eq4-mugla-offshore-lowmag-v1",
                    "eq4-mugla-offshore-lowmag-v2",
                ],
                "default_frontend_snapshot": "eq4-mugla-offshore-lowmag-v2",
                "aegean_regional_snapshot": "eq2-aegean-v1",
            },
            "reconciliation": {
                "status": "IMPLEMENTED_AND_VALIDATED",
                "hypothesis": "EQ-H1=NOT_YET_PROVEN",
            },
            "active_faults": {
                "status": "IMPLEMENTED_AND_VALIDATED",
                "snapshot": "gem-gaf-db-harmonized-v1",
                "license": "CC-BY-SA-4.0",
            },
            "fault_proximity": {
                "status": "IMPLEMENTED_AND_VALIDATED",
                "geometry": "2D_SURFACE_TRACE_ONLY",
            },
            "mc_analysis": {
                "status": "IMPLEMENTED_AND_VALIDATED",
                "hypothesis": "EQ-H2=PARTIALLY_SUPPORTED",
            },
            "gutenberg_richter": {
                "status": "IMPLEMENTED_AND_VALIDATED",
                "estimators": ["AKI_UTSU", "TINTI_MULARGIA_DISCRETE"],
            },
            "dbscan": {"status": "IMPLEMENTED_AND_VALIDATED"},
            "exact_hdbscan": {
                "status": "IMPLEMENTED_AND_VALIDATED",
                "scope": "N <= 2500 (EXACT_PRIM_MST)",
            },
            "approximate_hdbscan": {
                "status": "RESEARCH_ONLY",
                "scope": "N > 2500 (APPROXIMATE_SPARSE_KNN_MST)",
            },
            "st_dbscan": {"status": "IMPLEMENTED_AND_VALIDATED"},
            "kde": {"status": "RESEARCH_ONLY", "unit": "events_per_km2_per_year"},
            "morans_i": {"status": "IMPLEMENTED_AND_VALIDATED"},
            "gardner_knopoff": {"status": "IMPLEMENTED_AND_VALIDATED"},
            "zaliapin_ben_zion": {"status": "RESEARCH_ONLY"},
            "reasenberg": {"status": "FEASIBILITY_ONLY"},
            "omori_utsu": {"status": "RESEARCH_ONLY"},
            "bath_law": {"status": "RESEARCH_ONLY", "mode": "DESCRIPTIVE_ONLY"},
            "poisson_baseline": {"status": "IMPLEMENTED_AND_VALIDATED"},
            "temporal_etas": {
                "status": "RESEARCH_ONLY",
                "evaluation": "CONDITIONAL_SEQUENTIAL_ONE_STEP_LIKELIHOOD",
            },
            "spatiotemporal_etas": {"status": "FEASIBILITY_ONLY"},
            "gmm": {
                "status": "RESEARCH_ONLY",
                "model": "Akkar_Sandikkaya_Bommer_2014_RJB",
                "mode": "ILLUSTRATIVE_REFERENCE_ROCK_SCENARIO",
            },
            "psha": {
                "status": "FEASIBILITY_ONLY",
                "eshm20_doi": "10.12686/eshm20-main-datasets",
                "efehr_portal": "BLOCKED_TLS_CHAIN",
            },
            "official_early_warning": {
                "status": "NOT_IMPLEMENTED",
                "official_early_warning": False,
            },
        },
        "source_gates": {
            "usgs_neic": "OPEN_PUBLIC_DOMAIN_NET_US_ONLY",
            "emsc": "OPEN_CC_BY_4_0",
            "isc": "ACADEMIC_CITATION_REQUIRED_BULLETIN_LAG_2023_2026",
            "gem_gaf_db": "OPEN_CC_BY_SA_4_0",
            "eshm20_doi": "METADATA_VERIFIED_CC_BY_4_0",
            "afad": "BLOCKED_RIGHTS_UNKNOWN",
            "koeri": "BLOCKED_NO_HTTPS",
            "mta": "BLOCKED_REDISTRIBUTION_RESTRICTED",
            "efehr_portal": "BLOCKED_TLS_CHAIN",
        },
        "eq_be3_numerical_hazard_source": {
            "efehr_services_ethz_rest": "VERIFIED_STRICT_TLS_CC_BY_4_0",
            "endpoints": [
                "/api/v1/earthquakes/hazard/products",
                "/api/v1/earthquakes/hazard/numerical-curves",
                "/api/v1/earthquakes/hazard/rasters",
            ],
        },
        "mandatory_disclaimers": {
            "tr": [
                "Bu modül yalnızca bilimsel araştırma amaçlıdır; resmî deprem erken uyarısı veya kesin deprem tahmini üretmez.",
                "Katalog tamlığı (Mc) mekânsal ve zamansal olarak değişkendir; ISC 2023–2026 bülten gecikmesi içerebilir.",
                "Aktif fay yakınlığı 2B yüzey izi mesafesidir ve tektonik nedensellik kanıtı değildir.",
                "ETAS ve Omori değerlendirmeleri retrospektif koşullu analizdir (as_of_eligible=false).",
                "GMM yer hareketi senaryoları referans kaya (Vs30=800 m/s) kestirimidir; ölçülmüş PGA veya bina hasar riski değildir.",
            ],
            "en": [
                "Research-only scientific module; does NOT provide official earthquake early warning or deterministic earthquake prediction.",
                "Catalogue completeness (Mc) varies in space and time; ISC records carry 2023-2026 reviewed bulletin lag.",
                "Active fault proximity is 2D surface-trace geodesic distance and is NOT proof of tectonic causation.",
                "ETAS and Omori evaluations are retrospective conditional analyses (as_of_eligible=false).",
                "GMM ground-motion scenarios are reference-rock (Vs30=800 m/s) estimates; NOT measured PGA or building risk.",
            ],
        },
    }
