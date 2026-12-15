"""PostGIS-backed read-only FastAPI endpoints for FL-3R Spatiotemporal Analysis & Model Readiness.

Strictly separates `DESCRIPTIVE_SPATIOTEMPORAL_ANALYSIS` and `EXPLORATORY_CLUSTERING` from
`MODEL_OUTPUT` and `FORECAST`. Never uses `ST_PointOnSurface` on coarse polygons for point
clustering, never mixes EXACT_POINT and APPROXIMATE_POINT cohorts, and fails closed (503) when
PostGIS is unavailable.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone

from fastapi import APIRouter, Query

from .analysis import (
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


@analysis_router.get("/adequacy", response_model=FloodEnvelope)
async def get_fl3_data_adequacy(conn: FloodDatabase) -> FloodEnvelope:
    row = (
        await fetch_all(
            conn,
            """
            SELECT
                count(*) FILTER (WHERE is_production = TRUE AND is_synthetic = FALSE) AS total_real,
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
    unresolved_dups = int(
        await fetch_scalar(
            conn,
            """
            SELECT count(*)
            FROM flood.flood_event_duplicates d
            JOIN flood.flood_historical_events ea ON ea.id = d.event_id_a
            JOIN flood.flood_historical_events eb ON eb.id = d.event_id_b
            WHERE ea.is_production = TRUE AND ea.is_synthetic = FALSE
              AND eb.is_production = TRUE AND eb.is_synthetic = FALSE
              AND d.decision IN ('MANUAL_REVIEW', 'POSSIBLE_DUPLICATE')
              AND d.reviewed_at IS NULL
            """,
        )
    )
    total_src = int(row["total_real"])
    ambiguity_status = (
        "UNRESOLVED_MANUAL_REVIEW"
        if unresolved_dups > 0
        else ("RESOLVED" if total_src > 0 else "UNASSESSED")
    )
    confirmed_independent: int | None = None if unresolved_dups > 0 else total_src

    report = evaluate_data_adequacy(
        total_real_events=total_src,
        source_record_count=total_src,
        confirmed_independent_events=confirmed_independent,
        canonical_event_ambiguity_status=ambiguity_status,
        unresolved_duplicate_count=unresolved_dups,
        exact_geometry_events=int(row["exact_geom"]),
        cross_source_verified_events=int(row["cross_verified"]),
        verified_negative_labels=0,
        hydromet_covariates_aligned=False,
    )
    return FloodEnvelope(
        phase="FL-3R",
        capability_state=CapabilityState.PARTIAL,
        output_class=OutputClass.HISTORICAL_OBSERVATION,
        data_origin=DataOrigin.OBSERVED
        if report.source_record_count > 0
        else DataOrigin.METADATA_ONLY,
        generated_at=_now(),
        provenance={
            "data_source": "POSTGIS",
            "output_classification": report.output_class.value,
            "model_status": ModelReadinessState.MODEL_NOT_TRAINED.value,
        },
        limitations=[
            report.negative_label_policy,
            "Source record count is NOT equated to confirmed independent canonical flood events when unresolved MANUAL_REVIEW pairs exist.",
            "Model training is NOT performed unless all 5 pre-registered FL3-ADEQ-01..05 criteria pass.",
        ],
        data=asdict(report),
    )


@analysis_router.get("/spatiotemporal", response_model=FloodEnvelope)
async def get_fl3_spatiotemporal_analysis(
    conn: FloodDatabase,
    eps_km: float = Query(default=120.0, ge=10.0, le=500.0),
    min_samples: int = Query(default=3, ge=2, le=20),
) -> FloodEnvelope:
    # NEVER convert coarse polygons via ST_PointOnSurface into point-clustering coordinates!
    rows = await fetch_all(
        conn,
        """
        SELECT
            e.event_uid,
            e.start_time,
            e.event_type,
            e.spatial_precision,
            e.geometry_role,
            CASE
                WHEN e.normalized_geometry IS NOT NULL
                 AND GeometryType(e.normalized_geometry) = 'POINT'
                 AND e.spatial_precision IN ('EXACT_POINT', 'APPROXIMATE_POINT')
                THEN ST_X(e.normalized_geometry)
                ELSE NULL
            END AS lon,
            CASE
                WHEN e.normalized_geometry IS NOT NULL
                 AND GeometryType(e.normalized_geometry) = 'POINT'
                 AND e.spatial_precision IN ('EXACT_POINT', 'APPROXIMATE_POINT')
                THEN ST_Y(e.normalized_geometry)
                ELSE NULL
            END AS lat
        FROM flood.flood_historical_events e
        WHERE e.is_production = TRUE
          AND e.is_synthetic = FALSE
        ORDER BY e.start_time NULLS LAST, e.id
        LIMIT 2000
        """,
    )
    unresolved_dups = int(
        await fetch_scalar(
            conn,
            """
            SELECT count(*)
            FROM flood.flood_event_duplicates d
            JOIN flood.flood_historical_events ea ON ea.id = d.event_id_a
            JOIN flood.flood_historical_events eb ON eb.id = d.event_id_b
            WHERE ea.is_production = TRUE AND ea.is_synthetic = FALSE
              AND eb.is_production = TRUE AND eb.is_synthetic = FALSE
              AND d.decision IN ('MANUAL_REVIEW', 'POSSIBLE_DUPLICATE')
              AND d.reviewed_at IS NULL
            """,
        )
    )
    pts = [
        GeoEventPoint(
            event_uid=str(r["event_uid"]),
            lon=float(r["lon"]) if r["lon"] is not None else 0.0,
            lat=float(r["lat"]) if r["lat"] is not None else 0.0,
            start_time=r["start_time"],
            event_type=str(r["event_type"]),
            spatial_precision=str(r["spatial_precision"] or "UNKNOWN"),
            geometry_role=str(r["geometry_role"] or "UNKNOWN"),
        )
        for r in rows
    ]
    clustering_bundle = run_precision_aware_point_clustering(
        pts, eps_km=eps_km, min_samples=min_samples
    )
    exact_cohort = clustering_bundle["exact_point_cohort"]
    approx_cohort = clustering_bundle["approximate_point_cohort"]

    # Combined point-clustering eligibility across the two isolated point cohorts
    eligible_total = exact_cohort.eligible_count + approx_cohort.eligible_count
    excluded_total = len(rows) - eligible_total
    exclusion_breakdown: Counter[str] = Counter()
    for r in rows:
        sp = str(r["spatial_precision"] or "UNKNOWN")
        if sp not in ("EXACT_POINT", "APPROXIMATE_POINT"):
            exclusion_breakdown[f"{sp}_EXCLUDED_FROM_POINT_CLUSTERING"] += 1

    by_year = await fetch_all(
        conn,
        """
        SELECT EXTRACT(YEAR FROM start_time)::int AS year, count(*) AS count
        FROM flood.flood_historical_events
        WHERE is_production = TRUE AND is_synthetic = FALSE AND start_time IS NOT NULL
        GROUP BY 1 ORDER BY 1
        """,
    )
    by_month = await fetch_all(
        conn,
        """
        SELECT EXTRACT(MONTH FROM start_time)::int AS month, count(*) AS count
        FROM flood.flood_historical_events
        WHERE is_production = TRUE AND is_synthetic = FALSE AND start_time IS NOT NULL
        GROUP BY 1 ORDER BY 1
        """,
    )
    total_src = len(rows)
    canonical_status = (
        "UNRESOLVED_MANUAL_REVIEW"
        if unresolved_dups > 0
        else ("RESOLVED" if total_src > 0 else "UNASSESSED")
    )
    limitations = [
        "Coarse regional polygons (COARSE_REGION, BASIN_AREA, ADMIN_AREA, ACTIVATION_AOI) are strictly excluded from point clustering; ST_PointOnSurface does NOT upgrade spatial precision.",
        "EXACT_POINT and APPROXIMATE_POINT cohorts are never mixed.",
        "Zero events in a province or basin does NOT indicate zero flood hazard.",
        "Descriptive spatiotemporal summaries are NOT flood probabilities, forecasts, or physical flood hotspots.",
    ]
    return FloodEnvelope(
        phase="FL-3R",
        capability_state=CapabilityState.AVAILABLE
        if total_src > 0
        else CapabilityState.PARTIAL,
        output_class=OutputClass.HISTORICAL_OBSERVATION,
        data_origin=DataOrigin.OBSERVED if total_src > 0 else DataOrigin.METADATA_ONLY,
        generated_at=_now(),
        provenance={
            "data_source": "POSTGIS",
            "table": "flood.flood_historical_events",
            "output_classification": AnalysisOutputClass.DESCRIPTIVE_SPATIOTEMPORAL_ANALYSIS.value,
            "model_status": ModelReadinessState.MODEL_NOT_TRAINED.value,
        },
        limitations=limitations,
        data={
            "output_classification": AnalysisOutputClass.DESCRIPTIVE_SPATIOTEMPORAL_ANALYSIS.value,
            "analysis_status": clustering_bundle["analysis_status"],
            "status_reason": clustering_bundle["status_reason"],
            "precision_filter": clustering_bundle["precision_filter"],
            "spatial_precision_distribution": clustering_bundle[
                "spatial_precision_distribution"
            ],
            "eligible_count": eligible_total,
            "excluded_count": excluded_total,
            "exclusion_reasons": dict(sorted(exclusion_breakdown.items())),
            "source_record_count": total_src,
            "canonical_event_status": {
                "ambiguity_status": canonical_status,
                "unresolved_duplicate_count": unresolved_dups,
                "confirmed_independent_physical_event_count": None
                if unresolved_dups > 0
                else total_src,
            },
            "source_provenance": {
                "data_source": "POSTGIS",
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
                "deterministic_sort_key": "event_uid,lon,lat",
            },
            "annual_counts": {str(r["year"]): int(r["count"]) for r in by_year},
            "monthly_seasonality": {
                f"{int(r['month']):02d}": int(r["count"]) for r in by_month
            },
            "exploratory_clustering": {
                "analysis_status": clustering_bundle["analysis_status"],
                "status_reason": clustering_bundle["status_reason"],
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
            "output_classification": AnalysisOutputClass.DESCRIPTIVE_SPATIOTEMPORAL_ANALYSIS.value,
        },
        limitations=[
            "Supervised flood susceptibility or forecast model is MODEL_NOT_TRAINED in FL-3R.",
            "No real-time forecast, water-level prediction, or public warning is produced.",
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
