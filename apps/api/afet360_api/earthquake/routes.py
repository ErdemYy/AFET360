"""Read-only EQ-1 earthquake source & catalogue foundation API routes.

Preserves all 5 Phase 2D /api/v1/earthquakes/* endpoints unchanged in
operational/earthquake_routes.py. Adds read-only provider readiness, research AOI,
provider event catalogue, detail, revision history, and provenance endpoints.
No analytics, no predictions, no operational early warning claims.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal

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
