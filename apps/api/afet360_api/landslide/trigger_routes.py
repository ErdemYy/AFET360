"""LS-4 Read-only Dynamic Triggering Factors, Episode Evidence & Spatiotemporal Analysis API routes.

Endpoints (11 new; 34 existing LS-0..LS-3 preserved = 45 total):
- GET /api/v1/landslide/episodes
- GET /api/v1/landslide/episodes/{episode_id}
- GET /api/v1/landslide/episodes/{episode_id}/temporal-evidence
- GET /api/v1/landslide/episodes/{episode_id}/weather
- GET /api/v1/landslide/episodes/{episode_id}/antecedent-factors
- GET /api/v1/landslide/analysis/spatiotemporal
- GET /api/v1/landslide/analysis/episode-distribution
- GET /api/v1/landslide/analysis/terrain-associations
- GET /api/v1/landslide/analysis/trigger-associations
- GET /api/v1/landslide/analysis/readiness
- GET /api/v1/landslide/analysis/limitations

Strict scientific and security invariants:
- Offline acquisition manifests and live PostGIS rows remain strictly separated.
- YEAR-only episodes (Hopa_2012, Kaptanpasa_2015, Of_2020) are blocked from 24h/72h antecedent outputs.
- Retrospective reanalysis (Open-Meteo ERA5) always carries `as_of_eligible=False`, `is_station_observation=False`.
- `MODEL_NOT_TRAINED`, `forecast_active=False`, `official_warning=False`, `negative_label_count=0`.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from ..science.common import DataOrigin
from .capabilities import SCIENTIFIC_BOUNDARIES
from .contracts import CapabilityState, LandslideConceptClass, LandslideEnvelope
from .geography_routes import LandslideDatabase
from .spatiotemporal_analysis import (
    compute_episode_distribution_summary,
    evaluate_ls5_model_readiness,
)
from .trigger_episodes import EPISODE_BY_ID, EPISODE_TEMPORAL_REGISTRY

trigger_router = APIRouter(tags=["landslide-spatiotemporal-triggers"])

MAX_SERIES_LIMIT = 500

_PERMITTED_SOURCE_SQL = (
    "sr.redistribution_eligible = TRUE "
    "AND sr.production_ingestion_eligible = TRUE "
    "AND sr.license_status IN ('OPEN_VERIFIED', 'OPEN_WITH_ATTRIBUTION')"
)


def _now() -> datetime:
    return datetime.now(UTC)


@trigger_router.get("/episodes", response_model=LandslideEnvelope)
async def list_landslide_episodes() -> LandslideEnvelope:
    items = [ep.model_dump(mode="json") for ep in EPISODE_TEMPORAL_REGISTRY]
    return LandslideEnvelope(
        phase="LS-4",
        data_origin=DataOrigin.OBSERVED,
        concept_class=LandslideConceptClass.HISTORICAL_LANDSLIDE_OBSERVATION,
        capability_state=CapabilityState.RESEARCH_ONLY,
        generated_at=_now(),
        limitations=(
            "5/8 episodes have independently corroborated daily event windows; 3/8 remain YEAR precision only.",
            "10,206 footprints belong to ONLY 8 rainfall episodes; never treat footprints as independent storm events.",
        ),
        record_count=len(items),
        data={"episodes": items},
    )


@trigger_router.get("/episodes/{episode_id}", response_model=LandslideEnvelope)
async def get_landslide_episode(episode_id: str) -> LandslideEnvelope:
    ep = EPISODE_BY_ID.get(episode_id.strip().lower())
    if ep is None:
        raise HTTPException(status_code=404, detail="Rainfall episode not found")
    return LandslideEnvelope(
        phase="LS-4",
        data_origin=DataOrigin.OBSERVED,
        concept_class=LandslideConceptClass.HISTORICAL_LANDSLIDE_OBSERVATION,
        capability_state=CapabilityState.RESEARCH_ONLY,
        generated_at=_now(),
        limitations=SCIENTIFIC_BOUNDARIES,
        record_count=1,
        data=ep.model_dump(mode="json"),
    )


@trigger_router.get(
    "/episodes/{episode_id}/temporal-evidence", response_model=LandslideEnvelope
)
async def get_episode_temporal_evidence(episode_id: str) -> LandslideEnvelope:
    ep = EPISODE_BY_ID.get(episode_id.strip().lower())
    if ep is None:
        raise HTTPException(status_code=404, detail="Rainfall episode not found")
    return LandslideEnvelope(
        phase="LS-4",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.AVAILABLE
        if ep.antecedent_feature_eligible
        else CapabilityState.RESEARCH_ONLY,
        generated_at=_now(),
        limitations=(
            "Filename year alone is NEVER sufficient for daily/hourly antecedent feature windows.",
            "Individual landslide failure hour within a multi-day storm is unknown.",
        ),
        record_count=1,
        data={
            "episode_id": ep.episode_id,
            "date_precision": ep.date_precision.value,
            "antecedent_feature_eligible": ep.antecedent_feature_eligible,
            "source_reported_start_utc": ep.source_reported_start_utc.isoformat()
            if ep.source_reported_start_utc
            else None,
            "source_reported_end_utc": ep.source_reported_end_utc.isoformat()
            if ep.source_reported_end_utc
            else None,
            "reference_cutoff_utc": ep.reference_cutoff_utc.isoformat()
            if ep.reference_cutoff_utc
            else None,
            "source_timezone": ep.source_timezone,
            "evidence_doi": ep.evidence_doi,
            "evidence_urls": list(ep.evidence_urls),
            "evidence_classification": ep.evidence_classification,
            "temporal_uncertainty_note": ep.temporal_uncertainty_note,
            "observation_mapping_note": ep.observation_mapping_note,
        },
    )


@trigger_router.get(
    "/episodes/{episode_id}/weather",
    response_model=LandslideEnvelope,
    responses={503: {"description": "Landslide database unavailable"}},
)
async def get_episode_weather_series(
    episode_id: str,
    conn: LandslideDatabase,
    period_class: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=MAX_SERIES_LIMIT)] = 168,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> LandslideEnvelope:
    ep_key = episode_id.strip().lower()
    if ep_key not in EPISODE_BY_ID:
        raise HTTPException(status_code=404, detail="Rainfall episode not found")
    where_clauses = [
        "ts.episode_id = :eid",
        "a.data_origin <> 'SYNTHETIC'",
        _PERMITTED_SOURCE_SQL,
    ]
    params: dict[str, Any] = {"eid": ep_key, "limit": limit, "offset": offset}
    if period_class is not None:
        where_clauses.append("ts.period_class = :pclass")
        params["pclass"] = period_class.strip().upper()
    where_sql = " AND ".join(where_clauses)

    try:
        rows = (
            (
                await conn.execute(
                    text(
                        f"""
                        SELECT
                            ts.valid_time_utc,
                            ts.period_class,
                            ts.precipitation_mm,
                            ts.temperature_2m_c,
                            ts.snow_depth_m,
                            ts.soil_moisture_0_7cm,
                            ts.soil_moisture_7_28cm,
                            a.source_model,
                            a.native_spatial_resolution_deg,
                            a.is_station_observation,
                            a.as_of_eligible
                        FROM landslide.landslide_trigger_time_series ts
                        JOIN landslide.landslide_meteorological_assets a ON a.asset_id = ts.asset_id
                        JOIN landslide.landslide_source_registry sr ON sr.dataset_id = a.source_dataset_id
                        WHERE {where_sql}
                        ORDER BY ts.valid_time_utc ASC
                        LIMIT :limit OFFSET :offset
                        """
                    ),
                    params,
                )
            )
            .mappings()
            .all()
        )
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503, detail="Landslide database unavailable"
        ) from None

    items = [dict(r) for r in rows]
    populated = len(items) > 0
    return LandslideEnvelope(
        phase="LS-4",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.AVAILABLE
        if populated
        else CapabilityState.NOT_AVAILABLE,
        generated_at=_now(),
        limitations=(
            "Retrospective ERA5 reanalysis (~0.25 deg) via Open-Meteo is NOT direct station observation and NOT as_of_eligible.",
            "Missing hourly values remain NULL and are never zero-filled.",
        ),
        record_count=len(items),
        data={
            "episode_id": ep_key,
            "database_status": "CONNECTED_POPULATED"
            if populated
            else "CONNECTED_EMPTY",
            "series": items,
        },
    )


@trigger_router.get(
    "/episodes/{episode_id}/antecedent-factors",
    response_model=LandslideEnvelope,
    responses={503: {"description": "Landslide database unavailable"}},
)
async def get_episode_antecedent_factors(
    episode_id: str, conn: LandslideDatabase
) -> LandslideEnvelope:
    ep_key = episode_id.strip().lower()
    ep = EPISODE_BY_ID.get(ep_key)
    if ep is None:
        raise HTTPException(status_code=404, detail="Rainfall episode not found")
    if not ep.antecedent_feature_eligible:
        return LandslideEnvelope(
            phase="LS-4",
            data_origin=DataOrigin.DERIVED,
            concept_class=LandslideConceptClass.METADATA_FOUNDATION,
            capability_state=CapabilityState.NOT_AVAILABLE,
            generated_at=_now(),
            limitations=(
                f"Episode {ep.episode_id} has {ep.date_precision.value} precision only; 24h/72h event antecedent features are strictly blocked.",
            ),
            record_count=0,
            data={
                "episode_id": ep.episode_id,
                "status": "BLOCKED_INSUFFICIENT_TEMPORAL_PRECISION",
                "windows": [],
            },
        )
    try:
        rows = (
            (
                await conn.execute(
                    text(
                        f"""
                        SELECT
                            af.feature_id,
                            af.window_label,
                            af.reference_cutoff_utc,
                            af.window_start_utc,
                            af.window_end_utc,
                            af.expected_hours,
                            af.valid_hours,
                            af.missing_hours,
                            af.completeness_fraction,
                            af.precip_sum_mm,
                            af.max_hourly_precip_mm,
                            af.window_status,
                            af.as_of_eligible,
                            af.details_json
                        FROM landslide.landslide_antecedent_features af
                        JOIN landslide.landslide_meteorological_assets a ON a.asset_id = af.asset_id
                        JOIN landslide.landslide_source_registry sr ON sr.dataset_id = a.source_dataset_id
                        WHERE af.episode_id = :eid
                          AND af.data_origin <> 'SYNTHETIC'
                          AND a.data_origin <> 'SYNTHETIC'
                          AND {_PERMITTED_SOURCE_SQL}
                        ORDER BY af.window_label ASC
                        """
                    ),
                    {"eid": ep_key},
                )
            )
            .mappings()
            .all()
        )
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503, detail="Landslide database unavailable"
        ) from None

    items = [dict(r) for r in rows]
    populated = len(items) > 0
    return LandslideEnvelope(
        phase="LS-4",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.AVAILABLE
        if populated
        else CapabilityState.NOT_AVAILABLE,
        generated_at=_now(),
        limitations=(
            "Pre-event windows end strictly BEFORE reference_cutoff_utc; event_period is separated.",
            "Rainfall threshold exceedance is NOT a landslide probability prediction.",
        ),
        record_count=len(items),
        data={
            "episode_id": ep_key,
            "database_status": "CONNECTED_POPULATED"
            if populated
            else "CONNECTED_EMPTY",
            "windows": items,
        },
    )


@trigger_router.get("/analysis/spatiotemporal", response_model=LandslideEnvelope)
async def get_spatiotemporal_analysis() -> LandslideEnvelope:
    dist = compute_episode_distribution_summary()
    return LandslideEnvelope(
        phase="LS-4",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.RESEARCH_ONLY,
        generated_at=_now(),
        limitations=(
            "Descriptive historical analysis only; NOT physical landslide susceptibility or probability.",
            "10,206 footprints belong to ONLY 8 rainfall episodes; pseudo-replication is strictly prohibited.",
        ),
        record_count=len(EPISODE_TEMPORAL_REGISTRY),
        data={
            "analysis_scope": "Eastern Black Sea Zenodo 15017591 (8 episodes, 10,206 footprints)",
            "inferential_status": "EXPLORATORY_NOT_VALIDATED",
            "episode_distribution": dist,
            "earthquake_trigger_prep": {
                "earthquake_api_contract_aligned": True,
                "kahramanmaras_inventory_status": "LICENSE_REVIEW_REQUIRED",
                "synthetic_pga_pgv_generated": False,
                "coseismic_model_trained": False,
            },
        },
    )


@trigger_router.get("/analysis/episode-distribution", response_model=LandslideEnvelope)
async def get_episode_distribution() -> LandslideEnvelope:
    dist = compute_episode_distribution_summary()
    return LandslideEnvelope(
        phase="LS-4",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.AVAILABLE,
        generated_at=_now(),
        limitations=(
            "Dogankent_2020 accounts for 58.37% (5,957/10,206) of all footprints.",
            "Episode-balanced summaries are required to prevent single-event dominance.",
        ),
        record_count=len(EPISODE_TEMPORAL_REGISTRY),
        data=dist,
    )


@trigger_router.get("/analysis/terrain-associations", response_model=LandslideEnvelope)
async def get_terrain_associations() -> LandslideEnvelope:
    return LandslideEnvelope(
        phase="LS-4",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.RESEARCH_ONLY,
        generated_at=_now(),
        limitations=(
            "Pilot DEM coverage spans 1,211/10,206 footprints in Rize (Kaptanpasa_2015/2017 + 2 Of); 8,995 footprints are outside pilot DEM.",
            "1,209/1,211 (99.83%) Rize pilot footprints have < 4.0 area-weighted 30 m GLO-30 pixels.",
            "Exploratory descriptive associations only; classical p-values over dependent footprints are prohibited.",
        ),
        record_count=1,
        data={
            "status": "EXPLORATORY_PILOT_ONLY",
            "pilot_id": "rize_ebs_pilot_v1",
            "in_pilot_footprint_count": 1211,
            "out_of_pilot_footprint_count": 8995,
            "area_weighted_lt_4px_count": 1209,
            "candidate_slope_unit_count": 4430,
            "disconnected_slope_unit_count": 3998,
            "inferential_p_values_reported": False,
        },
    )


@trigger_router.get("/analysis/trigger-associations", response_model=LandslideEnvelope)
async def get_trigger_associations() -> LandslideEnvelope:
    return LandslideEnvelope(
        phase="LS-4",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.RESEARCH_ONLY,
        generated_at=_now(),
        limitations=(
            "Only 5 date-verified episodes exist (N=5); inferential rainfall threshold modeling is NOT_VALIDATED.",
            "Open-Meteo ERA5 (~0.25 deg) smooths local orographic rainfall extremes; MGM gauge data is PURCHASE_REQUIRED.",
            "Thousands of footprints sharing one ERA5 grid cell count as 1 meteorological sample, NOT independent observations.",
        ),
        record_count=5,
        data={
            "status": "EXPLORATORY_NOT_VALIDATED",
            "date_verified_episode_count": 5,
            "year_only_blocked_episode_count": 3,
            "independent_meteorological_episodes": 5,
            "as_of_eligible": False,
            "threshold_forecast_active": False,
        },
    )


@trigger_router.get("/analysis/readiness", response_model=LandslideEnvelope)
async def get_ls5_model_readiness() -> LandslideEnvelope:
    assessment = evaluate_ls5_model_readiness()
    return LandslideEnvelope(
        phase="LS-4",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.LANDSLIDE_SUSCEPTIBILITY,
        capability_state=CapabilityState.MODEL_NOT_TRAINED,
        generated_at=_now(),
        limitations=(
            "Proposed thresholds are NOT frozen without explicit user acceptance.",
            "MODEL_READY / MODEL_TRAINED is strictly prohibited while any readiness gate remains BLOCKED or PARTIAL.",
        ),
        record_count=len(assessment.dimensions),
        data=assessment.model_dump(mode="json"),
    )


@trigger_router.get("/analysis/limitations", response_model=LandslideEnvelope)
async def get_analysis_limitations() -> LandslideEnvelope:
    blockers = [
        {"source": "NASA_COOLR", "status": "ACCESS_UNREACHABLE_BLOCKED"},
        {"source": "KAHRAMANMARAS_INVENTORIES", "status": "LICENSE_REVIEW_REQUIRED"},
        {"source": "MTA_GEOLOGY_INVENTORY", "status": "PURCHASE_REQUIRED"},
        {"source": "AFAD_LANDSLIDE_CATALOG", "status": "LICENSE_REVIEW_REQUIRED"},
        {"source": "MGM_RAIN_GAUGES", "status": "PURCHASE_REQUIRED"},
        {"source": "EGMS_INSAR", "status": "NO_TURKEY_COVERAGE"},
        {"source": "GRASS_R_SLOPEUNITS", "status": "NOT_INSTALLED_IN_RUNTIME"},
    ]
    return LandslideEnvelope(
        phase="LS-4",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.AVAILABLE,
        generated_at=_now(),
        limitations=SCIENTIFIC_BOUNDARIES,
        record_count=len(blockers),
        data={
            "model_status": "MODEL_NOT_TRAINED",
            "forecast_active": False,
            "official_warning": False,
            "negative_label_count": 0,
            "confirmed_independent_event_count": None,
            "open_scientific_blockers": blockers,
        },
    )
