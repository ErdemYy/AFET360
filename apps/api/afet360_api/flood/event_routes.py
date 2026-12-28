"""PostGIS-backed read-only FastAPI endpoints for FL-2 National Historical Flood Event Catalog.

All routes query PostgreSQL/PostGIS (`flood.*` schema) directly.
Strictly separates real production events (`is_production=TRUE AND is_synthetic=FALSE`) from
synthetic test fixtures, preserves time/location uncertainty, and never fabricates records when
real historical data has not yet been acquired (honestly returning total=0).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse

from .contracts import (
    AuthorityStatus,
    CapabilityState,
    DataOrigin,
    FloodEnvelope,
    OutputClass,
)
from .event_contracts import (
    FloodEventType,
    SourceCategory,
    SourceIngestionStatus,
    VerificationStatus,
)
from .db_utils import (
    FloodDatabase,
    fetch_all as _fetch_all,
    fetch_scalar as _fetch_scalar,
    geojson_response as _geojson_response,
    parse_bbox as _parse_bbox,
)

event_router = APIRouter(tags=["flood-historical-events"])


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _event_lookup_clause(event_id: str) -> tuple[str, dict[str, Any]]:
    if event_id.isdigit():
        return "e.id = :eid_num", {"eid_num": int(event_id)}
    return "e.event_uid = :eid_uid", {"eid_uid": event_id}


# ---------------------------------------------------------------------------
# 1. Historical Event Statistics & GeoJSON (declared BEFORE /events/{event_id})
# ---------------------------------------------------------------------------


@event_router.get("/events/statistics", response_model=FloodEnvelope)
async def get_historical_event_statistics(conn: FloodDatabase) -> FloodEnvelope:
    counts = (
        await _fetch_all(
            conn,
            """
            SELECT
                count(*) FILTER (WHERE is_production = TRUE AND is_synthetic = FALSE) AS real_events,
                count(*) FILTER (WHERE is_synthetic = TRUE OR is_production = FALSE) AS synthetic_excluded
            FROM flood.flood_historical_events
            """,
        )
    )[0]
    by_type = await _fetch_all(
        conn,
        """
        SELECT event_type, count(*) AS count
        FROM flood.flood_historical_events
        WHERE is_production = TRUE AND is_synthetic = FALSE
        GROUP BY event_type
        ORDER BY event_type
        """,
    )
    by_verification = await _fetch_all(
        conn,
        """
        SELECT verification_status, count(*) AS count
        FROM flood.flood_historical_events
        WHERE is_production = TRUE AND is_synthetic = FALSE
        GROUP BY verification_status
        ORDER BY verification_status
        """,
    )
    by_spatial = await _fetch_all(
        conn,
        """
        SELECT spatial_precision, count(*) AS count
        FROM flood.flood_historical_events
        WHERE is_production = TRUE AND is_synthetic = FALSE
        GROUP BY spatial_precision
        ORDER BY spatial_precision
        """,
    )
    by_time = await _fetch_all(
        conn,
        """
        SELECT time_precision, count(*) AS count
        FROM flood.flood_historical_events
        WHERE is_production = TRUE AND is_synthetic = FALSE
        GROUP BY time_precision
        ORDER BY time_precision
        """,
    )
    by_geom_role = await _fetch_all(
        conn,
        """
        SELECT geometry_role, count(*) AS count
        FROM flood.flood_historical_events
        WHERE is_production = TRUE AND is_synthetic = FALSE
        GROUP BY geometry_role
        ORDER BY geometry_role
        """,
    )
    persisted_prod_source_records = int(
        await _fetch_scalar(
            conn,
            """
            SELECT count(*)
            FROM flood.flood_event_source_records sr
            JOIN flood.flood_historical_events e ON e.id = sr.event_id
            WHERE e.is_production = TRUE AND e.is_synthetic = FALSE
            """,
        )
    )
    dup_scope_row = (
        await _fetch_all(
            conn,
            """
            SELECT
                count(*) FILTER (
                    WHERE (ea.is_production = TRUE OR eb.is_production = TRUE)
                ) AS unresolved_total,
                count(*) FILTER (
                    WHERE (ea.is_production = TRUE AND eb.is_production = FALSE)
                       OR (ea.is_production = FALSE AND eb.is_production = TRUE)
                ) AS cross_scope_non_prod_links
            FROM flood.flood_event_duplicates d
            JOIN flood.flood_historical_events ea ON ea.id = d.event_id_a
            JOIN flood.flood_historical_events eb ON eb.id = d.event_id_b
            WHERE ea.is_synthetic = FALSE
              AND eb.is_synthetic = FALSE
              AND d.decision IN ('MANUAL_REVIEW', 'POSSIBLE_DUPLICATE')
              AND d.reviewed_at IS NULL
            """,
        )
    )[0]
    unresolved_dups = int(dup_scope_row["unresolved_total"])
    cross_scope_non_prod_links = int(dup_scope_row["cross_scope_non_prod_links"])
    cross_source_verified = int(
        await _fetch_scalar(
            conn,
            """
            SELECT count(*)
            FROM flood.flood_historical_events
            WHERE is_production = TRUE AND is_synthetic = FALSE
              AND verification_status = 'CROSS_SOURCE_VERIFIED'
            """,
        )
    )
    real_total = int(counts["real_events"])
    if real_total == 0:
        canonical_assessment_status = "UNASSESSED"
    elif unresolved_dups > 0:
        canonical_assessment_status = "UNRESOLVED_MANUAL_REVIEW"
    else:
        # Zero unresolved duplicate rows does NOT prove canonical independence without explicit verification!
        canonical_assessment_status = "UNVERIFIED_CANONICAL_INDEPENDENCE"
    canonical_count: int | None = None
    return FloodEnvelope(
        phase="FL-2",
        capability_state=CapabilityState.AVAILABLE
        if real_total > 0
        else CapabilityState.PARTIAL,
        output_class=OutputClass.HISTORICAL_OBSERVATION,
        data_origin=DataOrigin.OBSERVED if real_total > 0 else DataOrigin.METADATA_ONLY,
        generated_at=_now(),
        provenance={
            "data_source": "POSTGIS",
            "tables": [
                "flood.flood_historical_events",
                "flood.flood_event_source_records",
                "flood.flood_event_duplicates",
            ],
            "assessment_scope": "LIVE_POSTGIS_PRODUCTION_SCOPE",
            "synthetic_excluded": True,
        },
        limitations=[
            "Real historical flood event acquisition has not been committed to this database yet; persisted_historical_event_rows=0 reflects live production PostGIS state (distinct from offline acquired research inventory)."
            if real_total == 0
            else "Absence of unresolved duplicate rows does NOT prove canonical physical event independence without explicit human/cross-source verification.",
            "Cross-scope unresolved duplicate links involving non-production/license-blocked counterparts are reported only as aggregate counts (raw blocked payloads are never exposed).",
            "Historical observations are subject to reporting bias; absence of a record does not imply absence of flooding.",
            "Synthetic test fixtures are strictly excluded from production statistics.",
        ],
        data={
            "assessment_scope": "LIVE_POSTGIS_PRODUCTION_SCOPE",
            "total_real_events": real_total,
            "persisted_historical_event_rows": real_total,
            "persisted_production_source_records": persisted_prod_source_records,
            "source_record_count": persisted_prod_source_records,
            "candidate_event_count": real_total,
            "canonical_event_count": canonical_count,
            "confirmed_independent_physical_event_count": canonical_count,
            "unresolved_duplicate_count": unresolved_dups,
            "unresolved_duplicate_relations": unresolved_dups,
            "cross_scope_license_blocked_duplicate_links": cross_scope_non_prod_links,
            "cross_source_verified_count": cross_source_verified,
            "canonical_assessment_status": canonical_assessment_status,
            "canonical_event_ambiguity_status": canonical_assessment_status,
            "synthetic_records_excluded": int(counts["synthetic_excluded"]),
            "by_event_type": {r["event_type"]: int(r["count"]) for r in by_type},
            "by_verification_status": {
                r["verification_status"]: int(r["count"]) for r in by_verification
            },
            "by_spatial_precision": {
                r["spatial_precision"]: int(r["count"]) for r in by_spatial
            },
            "by_geometry_role": {
                r["geometry_role"]: int(r["count"]) for r in by_geom_role
            },
            "by_time_precision": {
                r["time_precision"]: int(r["count"]) for r in by_time
            },
        },
    )


@event_router.get("/events/geojson")
async def get_historical_events_geojson(
    conn: FloodDatabase,
    bbox: str | None = Query(default=None),
    event_type: FloodEventType | None = Query(default=None),
    verification_status: VerificationStatus | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> JSONResponse:
    parsed = _parse_bbox(bbox)
    clauses = [
        "e.is_production = TRUE",
        "e.is_synthetic = FALSE",
        "e.normalized_geometry IS NOT NULL",
    ]
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if event_type:
        clauses.append("e.event_type = :etype")
        params["etype"] = event_type.value
    if verification_status:
        clauses.append("e.verification_status = :vstatus")
        params["vstatus"] = verification_status.value
    if parsed:
        clauses.append(
            "ST_Intersects(e.normalized_geometry, ST_MakeEnvelope(:minx, :miny, :maxx, :maxy, 4326))"
        )
        params.update(
            {"minx": parsed[0], "miny": parsed[1], "maxx": parsed[2], "maxy": parsed[3]}
        )
    where = "WHERE " + " AND ".join(clauses)

    total = int(
        await _fetch_scalar(
            conn,
            f"SELECT count(*) FROM flood.flood_historical_events e {where}",
            params,
        )
    )
    rows = await _fetch_all(
        conn,
        f"""
        SELECT e.event_uid AS id, e.id AS numeric_id, e.event_name, e.event_type,
               e.trigger_cause_raw, e.classification_basis, e.classification_confidence,
               e.start_time, e.end_time, e.activation_time, e.source_last_updated_at,
               e.time_precision, e.time_confidence,
               e.spatial_precision, e.geometry_role, e.geometry_source, e.geometry_confidence,
               e.location_uncertainty_m, e.verification_status, e.severity,
               ST_AsGeoJSON(e.normalized_geometry, 5)::jsonb AS geometry
        FROM flood.flood_historical_events e
        {where}
        ORDER BY e.start_time DESC NULLS LAST, e.id DESC
        LIMIT :limit OFFSET :offset
        """,
        params,
    )
    features = [
        {
            "type": "Feature",
            "id": r["id"],
            "geometry": r["geometry"],
            "properties": {k: v for k, v in r.items() if k not in ("id", "geometry")},
        }
        for r in rows
    ]
    return _geojson_response(
        {
            "type": "FeatureCollection",
            "features": features,
            "metadata": {
                "layer": "historical_flood_events",
                "phase": "FL-2",
                "data_source": "POSTGIS",
                "table": "flood.flood_historical_events",
                "srid": 4326,
                "synthetic_excluded": True,
                "total": total,
                "limit": limit,
                "offset": offset,
                "rendering_contract": (
                    "Clients MUST style features distinctly by spatial_precision "
                    "(EXACT_POLYGON, EXACT_POINT, ADMIN_AREA, BASIN_AREA, APPROXIMATE_POINT)."
                ),
            },
        }
    )


# ---------------------------------------------------------------------------
# 2. Historical Event Catalog List, Detail, Sources, Impacts & Geometry
# ---------------------------------------------------------------------------


@event_router.get("/events", response_model=FloodEnvelope)
async def list_historical_events(
    conn: FloodDatabase,
    start_date: datetime | None = Query(default=None),
    end_date: datetime | None = Query(default=None),
    province_id: str | None = Query(default=None),
    basin_id: str | None = Query(default=None),
    river_id: int | None = Query(default=None),
    event_type: FloodEventType | None = Query(default=None),
    verification_status: VerificationStatus | None = Query(default=None),
    source_id: str | None = Query(default=None),
    severity: str | None = Query(default=None),
    bbox: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> FloodEnvelope:
    if start_date and end_date and end_date < start_date:
        raise HTTPException(
            status_code=422, detail="end_date cannot precede start_date"
        )
    parsed = _parse_bbox(bbox)
    clauses = ["e.is_production = TRUE", "e.is_synthetic = FALSE"]
    params: dict[str, Any] = {"limit": limit, "offset": offset}

    if start_date:
        clauses.append("(e.end_time >= :start_date OR e.start_time >= :start_date)")
        params["start_date"] = start_date
    if end_date:
        clauses.append("(e.start_time <= :end_date OR e.end_time <= :end_date)")
        params["end_date"] = end_date
    if event_type:
        clauses.append("e.event_type = :event_type")
        params["event_type"] = event_type.value
    if verification_status:
        clauses.append("e.verification_status = :verification_status")
        params["verification_status"] = verification_status.value
    if severity:
        clauses.append("e.severity = :severity")
        params["severity"] = severity
    if province_id:
        clauses.append(
            """EXISTS (
                SELECT 1 FROM flood.flood_event_provinces ep
                JOIN flood.flood_provinces p ON p.province_id = ep.province_id
                WHERE ep.event_id = e.id AND (p.province_id = :pid OR p.province_code = :pid)
            )"""
        )
        params["pid"] = province_id
    if basin_id:
        clauses.append(
            """EXISTS (
                SELECT 1 FROM flood.flood_event_basins eb
                WHERE eb.event_id = e.id
                  AND (eb.official_basin_code = :bid OR CAST(eb.hybas_id AS TEXT) = :bid)
            )"""
        )
        params["bid"] = basin_id
    if river_id is not None:
        clauses.append(
            "EXISTS (SELECT 1 FROM flood.flood_event_rivers er WHERE er.event_id = e.id AND er.hyriv_id = :rid)"
        )
        params["rid"] = river_id
    if source_id:
        clauses.append(
            "EXISTS (SELECT 1 FROM flood.flood_event_sources es WHERE es.event_id = e.id AND es.source_id = :sid)"
        )
        params["sid"] = source_id
    if parsed:
        clauses.append(
            "e.normalized_geometry IS NOT NULL AND ST_Intersects(e.normalized_geometry, ST_MakeEnvelope(:minx, :miny, :maxx, :maxy, 4326))"
        )
        params.update(
            {"minx": parsed[0], "miny": parsed[1], "maxx": parsed[2], "maxy": parsed[3]}
        )

    where = "WHERE " + " AND ".join(clauses)
    total = int(
        await _fetch_scalar(
            conn,
            f"SELECT count(*) FROM flood.flood_historical_events e {where}",
            params,
        )
    )
    rows = await _fetch_all(
        conn,
        f"""
        SELECT e.id, e.event_uid, e.source_event_id, e.event_name, e.event_type,
               e.event_subtype, e.trigger_cause_raw, e.classification_basis,
               e.classification_confidence, e.event_status, e.description,
               e.start_time, e.end_time, e.activation_time, e.source_last_updated_at,
               e.time_precision, e.time_zone, e.time_confidence,
               e.severity, e.severity_source, e.spatial_precision, e.geometry_role,
               e.geometry_source, e.geometry_confidence, e.location_description,
               e.location_uncertainty_m,
               (e.normalized_geometry IS NOT NULL) AS has_geometry,
               e.verification_status, e.is_synthetic, e.is_production,
               e.created_at, e.updated_at
        FROM flood.flood_historical_events e
        {where}
        ORDER BY e.start_time DESC NULLS LAST, e.id DESC
        LIMIT :limit OFFSET :offset
        """,
        params,
    )
    return FloodEnvelope(
        phase="FL-2",
        capability_state=CapabilityState.AVAILABLE
        if total > 0
        else CapabilityState.PARTIAL,
        output_class=OutputClass.HISTORICAL_OBSERVATION,
        data_origin=DataOrigin.OBSERVED if total > 0 else DataOrigin.METADATA_ONLY,
        generated_at=_now(),
        provenance={
            "data_source": "POSTGIS",
            "table": "flood.flood_historical_events",
            "synthetic_excluded": True,
        },
        limitations=[
            "Historical catalog only — never represents real-time flood forecasts or official warnings.",
            "Synthetic test fixtures (is_synthetic=true) are excluded from production queries.",
        ],
        data={"total": total, "limit": limit, "offset": offset, "items": rows},
    )


@event_router.get("/events/{event_id}", response_model=FloodEnvelope)
async def get_historical_event_detail(
    conn: FloodDatabase, event_id: str
) -> FloodEnvelope:
    clause, params = _event_lookup_clause(event_id)
    rows = await _fetch_all(
        conn,
        f"""
        SELECT e.id, e.event_uid, e.source_event_id, e.event_name, e.event_type,
               e.event_subtype, e.trigger_cause_raw, e.classification_basis,
               e.classification_confidence, e.event_status, e.description,
               e.start_time, e.end_time, e.activation_time, e.source_last_updated_at,
               e.time_precision, e.time_zone, e.time_confidence,
               e.severity, e.severity_source, e.spatial_precision, e.geometry_role,
               e.geometry_source, e.geometry_confidence, e.location_description,
               e.location_uncertainty_m,
               (e.normalized_geometry IS NOT NULL) AS has_geometry,
               e.verification_status, e.is_synthetic, e.is_production,
               e.created_at, e.updated_at
        FROM flood.flood_historical_events e
        WHERE {clause} AND e.is_production = TRUE AND e.is_synthetic = FALSE
        LIMIT 1
        """,
        params,
    )
    if not rows:
        raise HTTPException(status_code=404, detail="Historical flood event not found")
    ev = rows[0]
    eid = int(ev["id"])
    provinces = await _fetch_all(
        conn,
        """
        SELECT ep.province_id, p.province_code, p.province_name_tr, p.province_name_en,
               ep.relation_method, ep.spatial_precision, ep.overlap_area_km2,
               ep.confidence, ep.evidence_note
        FROM flood.flood_event_provinces ep
        JOIN flood.flood_provinces p ON p.province_id = ep.province_id
        WHERE ep.event_id = :eid
        ORDER BY p.province_code
        """,
        {"eid": eid},
    )
    basins = await _fetch_all(
        conn,
        """
        SELECT official_basin_code, hybas_id, authority_status,
               relation_method, overlap_area_km2, confidence, evidence_note
        FROM flood.flood_event_basins
        WHERE event_id = :eid
        ORDER BY official_basin_code NULLS LAST, hybas_id NULLS LAST
        """,
        {"eid": eid},
    )
    rivers = await _fetch_all(
        conn,
        """
        SELECT hyriv_id, relation_method, distance_m
        FROM flood.flood_event_rivers
        WHERE event_id = :eid
        ORDER BY distance_m NULLS LAST, hyriv_id
        """,
        {"eid": eid},
    )
    return FloodEnvelope(
        phase="FL-2",
        capability_state=CapabilityState.AVAILABLE,
        output_class=OutputClass.HISTORICAL_OBSERVATION,
        data_origin=DataOrigin.OBSERVED,
        generated_at=_now(),
        provenance={"data_source": "POSTGIS", "table": "flood.flood_historical_events"},
        limitations=[
            "Time and spatial precision fields indicate exact source uncertainty; do not treat coarse locations as exact flood footprints."
        ],
        data={
            **ev,
            "provinces": provinces,
            "basins": basins,
            "rivers": rivers,
        },
    )


@event_router.get("/events/{event_id}/sources", response_model=FloodEnvelope)
async def get_historical_event_sources(
    conn: FloodDatabase, event_id: str
) -> FloodEnvelope:
    clause, params = _event_lookup_clause(event_id)
    found = await _fetch_all(
        conn,
        f"SELECT id, event_uid FROM flood.flood_historical_events e WHERE {clause} AND e.is_production = TRUE AND e.is_synthetic = FALSE LIMIT 1",
        params,
    )
    if not found:
        raise HTTPException(status_code=404, detail="Historical flood event not found")
    eid = int(found[0]["id"])
    sources = await _fetch_all(
        conn,
        """
        SELECT es.source_id, ds.organization, ds.dataset_name, ds.category,
               es.source_event_id, es.source_url_or_ref, es.published_at,
               es.accessed_at, es.source_version, es.license, es.verification_status
        FROM flood.flood_event_sources es
        JOIN flood.flood_data_sources ds ON ds.source_id = es.source_id
        WHERE es.event_id = :eid
        ORDER BY es.source_id
        """,
        {"eid": eid},
    )
    evidence = await _fetch_all(
        conn,
        """
        SELECT source_id, evidence_type, evidence_ref, summary, confidence, created_at
        FROM flood.flood_event_evidence
        WHERE event_id = :eid
        ORDER BY id
        """,
        {"eid": eid},
    )
    return FloodEnvelope(
        phase="FL-2",
        capability_state=CapabilityState.AVAILABLE,
        output_class=OutputClass.HISTORICAL_OBSERVATION,
        data_origin=DataOrigin.OBSERVED,
        generated_at=_now(),
        provenance={"data_source": "POSTGIS", "table": "flood.flood_event_sources"},
        limitations=[
            "Original source metadata preserved without republishing copyrighted full texts."
        ],
        data={
            "event_uid": found[0]["event_uid"],
            "sources": sources,
            "evidence": evidence,
        },
    )


@event_router.get("/events/{event_id}/impacts", response_model=FloodEnvelope)
async def get_historical_event_impacts(
    conn: FloodDatabase, event_id: str
) -> FloodEnvelope:
    clause, params = _event_lookup_clause(event_id)
    found = await _fetch_all(
        conn,
        f"SELECT id, event_uid FROM flood.flood_historical_events e WHERE {clause} AND e.is_production = TRUE AND e.is_synthetic = FALSE LIMIT 1",
        params,
    )
    if not found:
        raise HTTPException(status_code=404, detail="Historical flood event not found")
    eid = int(found[0]["id"])
    impacts = await _fetch_all(
        conn,
        """
        SELECT source_id, metric_type, metric_value, explicit_zero_confirmed,
               unit, reported_period, verification_status, uncertainty_note,
               estimation_method
        FROM flood.flood_event_impacts
        WHERE event_id = :eid
        ORDER BY metric_type, source_id
        """,
        {"eid": eid},
    )
    return FloodEnvelope(
        phase="FL-2",
        capability_state=CapabilityState.AVAILABLE,
        output_class=OutputClass.HISTORICAL_OBSERVATION,
        data_origin=DataOrigin.OBSERVED,
        generated_at=_now(),
        provenance={"data_source": "POSTGIS", "table": "flood.flood_event_impacts"},
        limitations=[
            "NULL metric_value means unreported in source (never coerced to 0). Zero appears only when explicit_zero_confirmed=true.",
            "Conflicting figures across sources are preserved separately rather than merged into a single claim.",
        ],
        data={"event_uid": found[0]["event_uid"], "impacts": impacts},
    )


@event_router.get("/events/{event_id}/geometry")
async def get_historical_event_geometry(
    conn: FloodDatabase, event_id: str
) -> JSONResponse:
    clause, params = _event_lookup_clause(event_id)
    rows = await _fetch_all(
        conn,
        f"""
        SELECT e.event_uid, e.event_name, e.event_type, e.trigger_cause_raw,
               e.classification_basis, e.spatial_precision, e.geometry_role,
               e.geometry_source, e.geometry_confidence, e.location_description,
               e.location_uncertainty_m, e.start_time, e.activation_time,
               e.time_precision, e.verification_status,
               CASE WHEN e.normalized_geometry IS NOT NULL THEN ST_SRID(e.normalized_geometry) END AS srid,
               CASE WHEN e.normalized_geometry IS NOT NULL THEN ST_AsGeoJSON(e.normalized_geometry, 6)::jsonb END AS geometry
        FROM flood.flood_historical_events e
        WHERE {clause} AND e.is_production = TRUE AND e.is_synthetic = FALSE
        LIMIT 1
        """,
        params,
    )
    if not rows:
        raise HTTPException(status_code=404, detail="Historical flood event not found")
    row = rows[0]
    geom = row.pop("geometry")
    return _geojson_response(
        {
            "type": "Feature",
            "id": row["event_uid"],
            "geometry": geom,
            "properties": {**row, "data_source": "POSTGIS"},
        }
    )


# ---------------------------------------------------------------------------
# 3. Historical Data Sources Registry & Data Quality Report
# ---------------------------------------------------------------------------


@event_router.get("/sources", response_model=FloodEnvelope)
async def list_historical_data_sources(
    conn: FloodDatabase,
    category: SourceCategory | None = Query(default=None),
    ingestion_status: SourceIngestionStatus | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> FloodEnvelope:
    clauses: list[str] = []
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if category:
        clauses.append("category = :cat")
        params["cat"] = category.value
    if ingestion_status:
        clauses.append("ingestion_status = :ist")
        params["ist"] = ingestion_status.value
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""

    total = int(
        await _fetch_scalar(
            conn, f"SELECT count(*) FROM flood.flood_data_sources {where}", params
        )
    )
    rows = await _fetch_all(
        conn,
        f"""
        SELECT source_id, organization, dataset_name, category,
               geographic_coverage, temporal_coverage, event_types,
               spatial_precision, temporal_precision, access_method,
               license, redistribution, reliability, limitations,
               ingestion_status, reference_url, updated_at
        FROM flood.flood_data_sources
        {where}
        ORDER BY category, source_id
        LIMIT :limit OFFSET :offset
        """,
        params,
    )
    return FloodEnvelope(
        phase="FL-2",
        capability_state=CapabilityState.AVAILABLE
        if total > 0
        else CapabilityState.NOT_AVAILABLE,
        output_class=OutputClass.HISTORICAL_OBSERVATION,
        data_origin=DataOrigin.METADATA_ONLY,
        generated_at=_now(),
        provenance={
            "data_source": "POSTGIS",
            "table": "flood.flood_data_sources",
            "authority_status": AuthorityStatus.OFFICIAL_METADATA_ONLY,
        },
        limitations=[
            "Listing a source in the registry does not imply bulk data acquisition or redistribution rights."
        ],
        data={"total": total, "limit": limit, "offset": offset, "items": rows},
    )


@event_router.get("/data-quality", response_model=FloodEnvelope)
async def get_historical_data_quality(conn: FloodDatabase) -> FloodEnvelope:
    rule_summary = await _fetch_all(
        conn,
        """
        SELECT q.rule_code,
               count(*) FILTER (WHERE q.passed = TRUE) AS passed_count,
               count(*) FILTER (WHERE q.passed = FALSE) AS failed_count
        FROM flood.flood_event_quality_checks q
        JOIN flood.flood_historical_events e ON e.id = q.event_id
        WHERE e.is_production = TRUE AND e.is_synthetic = FALSE
        GROUP BY q.rule_code
        ORDER BY q.rule_code
        """,
    )
    dup_summary = await _fetch_all(
        conn,
        """
        SELECT d.decision, count(*) AS count
        FROM flood.flood_event_duplicates d
        JOIN flood.flood_historical_events ea ON ea.id = d.event_id_a
        JOIN flood.flood_historical_events eb ON eb.id = d.event_id_b
        WHERE ea.is_production = TRUE AND ea.is_synthetic = FALSE
          AND eb.is_production = TRUE AND eb.is_synthetic = FALSE
        GROUP BY d.decision
        ORDER BY d.decision
        """,
    )
    return FloodEnvelope(
        phase="FL-2",
        capability_state=CapabilityState.AVAILABLE,
        output_class=OutputClass.HISTORICAL_OBSERVATION,
        data_origin=DataOrigin.METADATA_ONLY,
        generated_at=_now(),
        provenance={
            "data_source": "POSTGIS",
            "tables": [
                "flood.flood_event_quality_checks",
                "flood.flood_event_duplicates",
            ],
        },
        limitations=[
            "Inclusion of an event in the catalog does not imply full cross-source verification.",
            "Synthetic test fixtures are excluded from production data-quality summaries.",
        ],
        data={
            "quality_rules": rule_summary,
            "deduplication_decisions": {
                r["decision"]: int(r["count"]) for r in dup_summary
            },
        },
    )
