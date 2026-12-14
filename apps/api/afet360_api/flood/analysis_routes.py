"""PostGIS-backed read-only FastAPI endpoints for FL-3 Spatiotemporal Analysis & Model Readiness.

Strictly separates `DESCRIPTIVE_SPATIOTEMPORAL_ANALYSIS` and `EXPLORATORY_CLUSTERING` from
`MODEL_OUTPUT` and `FORECAST`. Never fabricates predictions or trained model metrics.
"""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone

from fastapi import APIRouter, Query

from .analysis import (
    AnalysisOutputClass,
    GeoEventPoint,
    ModelReadinessState,
    evaluate_data_adequacy,
    run_haversine_dbscan,
)
from .contracts import CapabilityState, DataOrigin, FloodEnvelope, OutputClass
from .db_utils import FloodDatabase, fetch_all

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
    report = evaluate_data_adequacy(
        total_real_events=int(row["total_real"]),
        exact_geometry_events=int(row["exact_geom"]),
        cross_source_verified_events=int(row["cross_verified"]),
        verified_negative_labels=0,
        hydromet_covariates_aligned=False,
    )
    return FloodEnvelope(
        phase="FL-3",
        capability_state=CapabilityState.PARTIAL,
        output_class=OutputClass.HISTORICAL_OBSERVATION,
        data_origin=DataOrigin.OBSERVED
        if report.total_real_events > 0
        else DataOrigin.METADATA_ONLY,
        generated_at=_now(),
        provenance={
            "data_source": "POSTGIS",
            "output_classification": report.output_class.value,
            "model_status": ModelReadinessState.MODEL_NOT_TRAINED.value,
        },
        limitations=[
            report.negative_label_policy,
            "Model training is NOT performed unless all pre-specified adequacy criteria pass.",
        ],
        data=asdict(report),
    )


@analysis_router.get("/spatiotemporal", response_model=FloodEnvelope)
async def get_fl3_spatiotemporal_analysis(
    conn: FloodDatabase,
    eps_km: float = Query(default=120.0, ge=10.0, le=500.0),
    min_samples: int = Query(default=3, ge=2, le=20),
) -> FloodEnvelope:
    rows = await fetch_all(
        conn,
        """
        SELECT
            e.event_uid,
            e.start_time,
            e.event_type,
            e.spatial_precision,
            ST_X(ST_PointOnSurface(e.normalized_geometry)) AS lon,
            ST_Y(ST_PointOnSurface(e.normalized_geometry)) AS lat
        FROM flood.flood_historical_events e
        WHERE e.is_production = TRUE
          AND e.is_synthetic = FALSE
          AND e.normalized_geometry IS NOT NULL
        ORDER BY e.start_time NULLS LAST, e.id
        LIMIT 2000
        """,
    )
    pts = [
        GeoEventPoint(
            event_uid=str(r["event_uid"]),
            lon=float(r["lon"]),
            lat=float(r["lat"]),
            start_time=r["start_time"],
            event_type=str(r["event_type"]),
            spatial_precision=str(r["spatial_precision"]),
        )
        for r in rows
        if r["lon"] is not None and r["lat"] is not None
    ]
    clustering = run_haversine_dbscan(pts, eps_km=eps_km, min_samples=min_samples)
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
    return FloodEnvelope(
        phase="FL-3",
        capability_state=CapabilityState.AVAILABLE if pts else CapabilityState.PARTIAL,
        output_class=OutputClass.HISTORICAL_OBSERVATION,
        data_origin=DataOrigin.OBSERVED if pts else DataOrigin.METADATA_ONLY,
        generated_at=_now(),
        provenance={
            "data_source": "POSTGIS",
            "output_classification": AnalysisOutputClass.EXPLORATORY_CLUSTERING.value,
            "model_status": ModelReadinessState.MODEL_NOT_TRAINED.value,
        },
        limitations=[
            clustering.disclaimer,
            "Zero events in a province or basin does NOT indicate zero flood hazard.",
        ],
        data={
            "output_classification": AnalysisOutputClass.DESCRIPTIVE_SPATIOTEMPORAL_ANALYSIS.value,
            "annual_counts": {str(r["year"]): int(r["count"]) for r in by_year},
            "monthly_seasonality": {
                f"{int(r['month']):02d}": int(r["count"]) for r in by_month
            },
            "exploratory_clustering": asdict(clustering),
        },
    )


@analysis_router.get("/model-status", response_model=FloodEnvelope)
async def get_fl3_model_status(conn: FloodDatabase) -> FloodEnvelope:
    # Touch DB to ensure PostGIS connectivity fail-closed contract
    await fetch_all(conn, "SELECT count(*) AS c FROM flood.flood_historical_events")
    return FloodEnvelope(
        phase="FL-3",
        capability_state=CapabilityState.NOT_AVAILABLE,
        output_class=OutputClass.SUSCEPTIBILITY,
        data_origin=DataOrigin.METADATA_ONLY,
        generated_at=_now(),
        provenance={
            "data_source": "POSTGIS",
            "output_classification": AnalysisOutputClass.DESCRIPTIVE_SPATIOTEMPORAL_ANALYSIS.value,
        },
        limitations=[
            "Supervised flood susceptibility or forecast model is MODEL_NOT_TRAINED in FL-3.",
            "No real-time forecast, water-level prediction, or public warning is produced.",
        ],
        data={
            "model_status": ModelReadinessState.MODEL_NOT_TRAINED.value,
            "trained_models": [],
            "forecast_active": False,
            "blocking_prerequisites": [
                "Verified negative labels / observation coverage mask (missing record != no flood)",
                "National-scale high-precision flood footprints (>= 300 independent events)",
                "Aligned historical hydrometeorological covariates (ERA5-Land, gauge precipitation & discharge)",
            ],
        },
    )
