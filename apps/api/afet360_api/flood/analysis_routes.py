"""PostGIS-backed read-only FastAPI endpoints for FL-3R-FINAL-QA Spatiotemporal Analysis & Model Readiness.

Hardened scientific invariants:
- Missing coordinates remain `None` (NEVER coerced to `0.0` sentinel!).
- `ST_PointOnSurface` is NEVER used to upgrade coarse polygons into point-clustering coordinates.
- Canonical event accounting distinguishes `persisted_historical_event_rows`,
  `persisted_production_source_records`, `unresolved_duplicate_relations`, and
  `cross_scope_license_blocked_duplicate_links` (aggregate count only; no blocked payload leaks).
- Zero unresolved duplicate rows does NOT prove canonical independence (`confirmed_independent_events = None`).
- Truncation (`LIMIT 2000`) is accounted explicitly (`total_records_in_requested_scope == analyzed_records + unanalyzed_records`).
- Temporal aggregates (`annual_counts`, `monthly_seasonality`, `missing_event_time_count`) and
  precision/clustering metrics share the exact same analyzed scope.
- Database unavailable fails closed with HTTP `503`.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone

from fastapi import APIRouter, Query

from .analysis import (
    ANALYSIS_ROW_LIMIT,
    PREREGISTERED_BASELINE_EPS_KM,
    PREREGISTERED_BASELINE_MIN_SAMPLES,
    AnalysisOutputClass,
    GeoEventPoint,
    ModelReadinessState,
    evaluate_data_adequacy,
    run_precision_aware_point_clustering,
)
from .contracts import CapabilityState, DataOrigin, FloodEnvelope, OutputClass
from .db_utils import FloodDatabase, fetch_all, fetch_scalar

analysis_router = APIRouter(prefix="/analysis", tags=["flood-analysis"])


def _now() -> datetime:
    return datetime.now(timezone.utc)


async def _fetch_canonical_scope_counts(conn: FloodDatabase) -> dict[str, int]:
    """Fetch separated event rows, persisted production source records, and cross-scope duplicate counts."""
    ev_row = (
        await fetch_all(
            conn,
            """
            SELECT
                count(*) FILTER (WHERE is_production = TRUE AND is_synthetic = FALSE) AS persisted_event_rows,
                count(*) FILTER (
                    WHERE is_production = TRUE AND is_synthetic = FALSE
                      AND spatial_precision IN ('EXACT_POLYGON', 'EXACT_POINT')
                ) AS exact_geom,
                count(*) FILTER (
                    WHERE is_production = TRUE AND is_synthetic = FALSE
                      AND verification_status = 'CROSS_SOURCE_VERIFIED'
                ) AS cross_verified
            FROM flood.flood_historical_events
            """,
        )
    )[0]
    persisted_prod_source_records = int(
        await fetch_scalar(
            conn,
            """
            SELECT count(*)
            FROM flood.flood_event_source_records sr
            JOIN flood.flood_historical_events e ON e.id = sr.event_id
            WHERE e.is_production = TRUE AND e.is_synthetic = FALSE
            """,
        )
    )
    dup_row = (
        await fetch_all(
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
    return {
        "persisted_event_rows": int(ev_row["persisted_event_rows"]),
        "persisted_prod_source_records": persisted_prod_source_records,
        "exact_geom": int(ev_row["exact_geom"]),
        "cross_verified": int(ev_row["cross_verified"]),
        "unresolved_dups": int(dup_row["unresolved_total"]),
        "cross_scope_non_prod_links": int(dup_row["cross_scope_non_prod_links"]),
    }


def _canonical_status_from_counts(
    persisted_event_rows: int,
    unresolved_dups: int,
    cross_scope_non_prod_links: int,
) -> str:
    if persisted_event_rows == 0:
        return "UNASSESSED"
    if unresolved_dups > 0 or cross_scope_non_prod_links > 0:
        return "UNRESOLVED_MANUAL_REVIEW"
    # Zero unresolved duplicate rows NEVER proves canonical independence without explicit verification!
    return "UNVERIFIED_CANONICAL_INDEPENDENCE"


@analysis_router.get("/adequacy", response_model=FloodEnvelope)
async def get_fl3_data_adequacy(conn: FloodDatabase) -> FloodEnvelope:
    c = await _fetch_canonical_scope_counts(conn)
    canonical_status = _canonical_status_from_counts(
        c["persisted_event_rows"],
        c["unresolved_dups"],
        c["cross_scope_non_prod_links"],
    )
    report = evaluate_data_adequacy(
        total_real_events=c["persisted_event_rows"],
        persisted_historical_event_rows=c["persisted_event_rows"],
        persisted_production_source_records=c["persisted_prod_source_records"],
        source_record_count=c["persisted_prod_source_records"],
        confirmed_independent_events=None,
        canonical_event_ambiguity_status=canonical_status,
        unresolved_duplicate_count=c["unresolved_dups"],
        cross_scope_license_blocked_duplicate_links=c["cross_scope_non_prod_links"],
        exact_geometry_events=c["exact_geom"],
        cross_source_verified_events=c["cross_verified"],
        verified_negative_labels=0,
        hydromet_covariates_aligned=False,
        assessment_scope="LIVE_POSTGIS_PRODUCTION_SCOPE",
    )
    return FloodEnvelope(
        phase="FL-3R",
        capability_state=CapabilityState.PARTIAL,
        output_class=OutputClass.HISTORICAL_OBSERVATION,
        data_origin=DataOrigin.OBSERVED
        if report.persisted_historical_event_rows > 0
        else DataOrigin.METADATA_ONLY,
        generated_at=_now(),
        provenance={
            "data_source": "POSTGIS",
            "assessment_scope": "LIVE_POSTGIS_PRODUCTION_SCOPE",
            "output_classification": report.output_class.value,
            "model_status": ModelReadinessState.MODEL_NOT_TRAINED.value,
        },
        limitations=[
            report.negative_label_policy,
            "Assessment scope is LIVE_POSTGIS_PRODUCTION_SCOPE (distinct from offline acquired research inventory where license-blocked DFO records reside).",
            "Absence of unresolved duplicate rows does NOT prove canonical physical event independence without explicit verification.",
            "Model training is NOT performed unless all 5 pre-registered FL3-ADEQ-01..05 criteria pass.",
        ],
        data=asdict(report),
    )


@analysis_router.get("/spatiotemporal", response_model=FloodEnvelope)
async def get_fl3_spatiotemporal_analysis(
    conn: FloodDatabase,
    eps_km: float = Query(default=PREREGISTERED_BASELINE_EPS_KM, ge=10.0, le=500.0),
    min_samples: int = Query(default=PREREGISTERED_BASELINE_MIN_SAMPLES, ge=2, le=20),
) -> FloodEnvelope:
    c = await _fetch_canonical_scope_counts(conn)
    total_scope_count = c["persisted_event_rows"]
    row_limit = ANALYSIS_ROW_LIMIT

    # NEVER convert coarse polygons via ST_PointOnSurface and NEVER coerce NULL coords to 0.0!
    rows = await fetch_all(
        conn,
        """
        SELECT
            e.event_uid,
            e.start_time,
            e.event_type,
            e.spatial_precision,
            e.geometry_role,
            (e.normalized_geometry IS NOT NULL) AS has_geometry,
            CASE
                WHEN e.normalized_geometry IS NOT NULL THEN ST_IsEmpty(e.normalized_geometry)
                ELSE FALSE
            END AS is_empty_geometry,
            CASE
                WHEN e.normalized_geometry IS NOT NULL THEN UPPER(GeometryType(e.normalized_geometry))
                ELSE NULL
            END AS geometry_type,
            CASE
                WHEN e.normalized_geometry IS NOT NULL
                 AND NOT ST_IsEmpty(e.normalized_geometry)
                 AND UPPER(GeometryType(e.normalized_geometry)) = 'POINT'
                THEN ST_X(e.normalized_geometry)
                ELSE NULL
            END AS lon,
            CASE
                WHEN e.normalized_geometry IS NOT NULL
                 AND NOT ST_IsEmpty(e.normalized_geometry)
                 AND UPPER(GeometryType(e.normalized_geometry)) = 'POINT'
                THEN ST_Y(e.normalized_geometry)
                ELSE NULL
            END AS lat
        FROM flood.flood_historical_events e
        WHERE e.is_production = TRUE
          AND e.is_synthetic = FALSE
        ORDER BY e.start_time NULLS LAST, e.id
        LIMIT :row_limit
        """,
        {"row_limit": row_limit},
    )

    returned_records = len(rows)
    analyzed_records = returned_records
    unanalyzed_records = max(total_scope_count - analyzed_records, 0)
    is_truncated = total_scope_count > row_limit

    pts = [
        GeoEventPoint(
            event_uid=str(r["event_uid"]),
            lon=float(r["lon"]) if r["lon"] is not None else None,
            lat=float(r["lat"]) if r["lat"] is not None else None,
            start_time=r["start_time"],
            event_type=str(r["event_type"]),
            spatial_precision=str(r["spatial_precision"] or "UNKNOWN"),
            geometry_role=str(r["geometry_role"] or "UNKNOWN"),
            geometry_type=str(r["geometry_type"]) if r["geometry_type"] else None,
            has_geometry=bool(r["has_geometry"]),
            is_empty_geometry=bool(r["is_empty_geometry"]),
        )
        for r in rows
    ]
    clustering_bundle = run_precision_aware_point_clustering(
        pts, eps_km=eps_km, min_samples=min_samples
    )
    scope_acc = clustering_bundle["scope_accounting"]
    exact_cohort = clustering_bundle["exact_point_cohort"]
    approx_cohort = clustering_bundle["approximate_point_cohort"]

    # Temporal aggregates computed over the EXACT SAME analyzed `rows` scope!
    annual_counts: Counter[str] = Counter()
    monthly_counts: Counter[str] = Counter()
    missing_event_time_count = 0
    for r in rows:
        st = r["start_time"]
        if st is not None:
            annual_counts[str(st.year)] += 1
            monthly_counts[f"{st.month:02d}"] += 1
        else:
            missing_event_time_count += 1
    temporal_analyzed_records = analyzed_records - missing_event_time_count

    canonical_status = _canonical_status_from_counts(
        total_scope_count,
        c["unresolved_dups"],
        c["cross_scope_non_prod_links"],
    )
    analysis_scope_label = (
        "LIVE_POSTGIS_PRODUCTION_SCOPE_TRUNCATED"
        if is_truncated
        else "LIVE_POSTGIS_PRODUCTION_SCOPE_COMPLETE"
    )
    limitations = [
        "Missing coordinates, NULL/empty geometry, non-point geometry with point precision, non-finite coordinates, and coarse polygons are fail-closed excluded (never coerced to 0.0).",
        "EXACT_POINT and APPROXIMATE_POINT cohorts are strictly separated and never mixed.",
        "Zero unresolved duplicate rows does NOT prove canonical physical event independence without explicit verification.",
        "Zero events in a province or basin does NOT indicate zero flood hazard.",
        "Descriptive spatiotemporal summaries and approximate activation centroids are NOT physical flood hotspots, probabilities, or forecasts.",
    ]
    if is_truncated:
        limitations.append(
            f"TRUNCATED_SCOPE: {total_scope_count} production event rows exist; only the first {analyzed_records} rows were analyzed (unanalyzed={unanalyzed_records})."
        )
    if clustering_bundle["override_warning"]:
        limitations.append(clustering_bundle["override_warning"])

    return FloodEnvelope(
        phase="FL-3R",
        capability_state=CapabilityState.AVAILABLE
        if total_scope_count > 0
        else CapabilityState.PARTIAL,
        output_class=OutputClass.HISTORICAL_OBSERVATION,
        data_origin=DataOrigin.OBSERVED
        if total_scope_count > 0
        else DataOrigin.METADATA_ONLY,
        generated_at=_now(),
        provenance={
            "data_source": "POSTGIS",
            "tables": [
                "flood.flood_historical_events",
                "flood.flood_event_source_records",
                "flood.flood_event_duplicates",
            ],
            "assessment_scope": analysis_scope_label,
            "output_classification": AnalysisOutputClass.DESCRIPTIVE_SPATIOTEMPORAL_ANALYSIS.value,
            "model_status": ModelReadinessState.MODEL_NOT_TRAINED.value,
        },
        limitations=limitations,
        data={
            "output_classification": AnalysisOutputClass.DESCRIPTIVE_SPATIOTEMPORAL_ANALYSIS.value,
            "analysis_status": clustering_bundle["analysis_status"],
            "status_reason": clustering_bundle["status_reason"],
            "precision_filter": clustering_bundle["precision_filter"],
            "spatial_precision_distribution": scope_acc[
                "spatial_precision_distribution"
            ],
            # Scope & pagination accounting invariants
            "analysis_scope": analysis_scope_label,
            "total_records_in_requested_scope": total_scope_count,
            "returned_records": returned_records,
            "analyzed_records": analyzed_records,
            "unanalyzed_records": unanalyzed_records,
            "is_truncated": is_truncated,
            "analysis_row_limit": row_limit,
            "eligible_count": scope_acc["eligible_count"],
            "excluded_count": scope_acc["excluded_count"],
            "exclusion_reasons": scope_acc["exclusion_reasons"],
            # Canonical & source accounting (separated from event row count!)
            "persisted_historical_event_rows": total_scope_count,
            "persisted_production_source_records": c["persisted_prod_source_records"],
            "source_record_count": c["persisted_prod_source_records"],
            "canonical_event_status": {
                "assessment_scope": "LIVE_POSTGIS_PRODUCTION_SCOPE",
                "canonical_assessment_status": canonical_status,
                "ambiguity_status": canonical_status,
                "unresolved_duplicate_count": c["unresolved_dups"],
                "cross_scope_license_blocked_duplicate_links": c[
                    "cross_scope_non_prod_links"
                ],
                "confirmed_independent_physical_event_count": None,
            },
            "source_provenance": {
                "data_source": "POSTGIS",
                "assessment_scope": analysis_scope_label,
                "synthetic_excluded": True,
                "official_basin_geometry_status": "NOT_AVAILABLE",
            },
            "relation_semantics": {
                "provinces": "COARSE_REGION_INTERSECTION_CANDIDATE for coarse polygons; ADMIN_CODE_VERIFIED / POSTGIS_ST_INTERSECTS only for verified footprints",
                "basins": "HYDROBASINS_L6_CANDIDATE_INTERSECTION alternative only; authoritative SYGM 25 basin polygons NOT_AVAILABLE",
            },
            "analysis_limitations": limitations,
            "deterministic_result_metadata": {
                "algorithm": "HAVERSINE_DBSCAN_PRECISION_AWARE",
                "eps_km": eps_km,
                "min_samples": min_samples,
                "preregistered_baseline": clustering_bundle["preregistered_baseline"],
                "exploratory_parameter_override": clustering_bundle[
                    "exploratory_parameter_override"
                ],
                "override_warning": clustering_bundle["override_warning"],
                "deterministic_sort_key": "event_uid,lon,lat",
            },
            "temporal_scope": {
                "analyzed_records": analyzed_records,
                "temporal_analyzed_records": temporal_analyzed_records,
                "missing_event_time_count": missing_event_time_count,
            },
            "annual_counts": dict(sorted(annual_counts.items())),
            "monthly_seasonality": dict(sorted(monthly_counts.items())),
            "exploratory_clustering": {
                "analysis_status": clustering_bundle["analysis_status"],
                "status_reason": clustering_bundle["status_reason"],
                "preregistered_baseline": clustering_bundle["preregistered_baseline"],
                "exploratory_parameter_override": clustering_bundle[
                    "exploratory_parameter_override"
                ],
                "override_warning": clustering_bundle["override_warning"],
                "exact_point_cohort": asdict(exact_cohort),
                "approximate_point_cohort": asdict(approx_cohort),
                "superseded_legacy_artifact_note": clustering_bundle[
                    "superseded_legacy_artifact_note"
                ],
            },
        },
    )


@analysis_router.get("/model-status", response_model=FloodEnvelope)
async def get_fl3_model_status(conn: FloodDatabase) -> FloodEnvelope:
    await fetch_all(conn, "SELECT count(*) AS c FROM flood.flood_historical_events")
    return FloodEnvelope(
        phase="FL-3R",
        capability_state=CapabilityState.NOT_AVAILABLE,
        output_class=OutputClass.SUSCEPTIBILITY,
        data_origin=DataOrigin.METADATA_ONLY,
        generated_at=_now(),
        provenance={
            "data_source": "POSTGIS",
            "assessment_scope": "LIVE_POSTGIS_PRODUCTION_SCOPE",
            "output_classification": AnalysisOutputClass.DESCRIPTIVE_SPATIOTEMPORAL_ANALYSIS.value,
        },
        limitations=[
            "Supervised flood susceptibility or forecast model is MODEL_NOT_TRAINED in FL-3R.",
            "No real-time forecast, water-level prediction, or public warning is produced.",
            "Exploratory parameter overrides (e.g., min_samples < 3) NEVER alter model readiness.",
        ],
        data={
            "model_status": ModelReadinessState.MODEL_NOT_TRAINED.value,
            "trained_models": [],
            "forecast_active": False,
            "blocking_prerequisites": [
                "Confirmed independent canonical event count (>= 300; unresolved MANUAL_REVIEW pairs resolved)",
                "Verified negative labels / observation coverage mask (missing record != no flood)",
                "National-scale high-precision flood footprints (>= 50% EXACT_POLYGON / EXACT_POINT)",
                "Cross-source verification rate >= 25% and resolved source license review (DFO v0.9.0)",
                "Aligned historical hydrometeorological covariates (ERA5-Land, gauge precipitation & discharge)",
            ],
        },
    )
