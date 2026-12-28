"""LS-3 Read-only Landslide Terrain Conditioning Factors, Slope Units & Enrichment API routes.

Endpoints:
- GET /api/v1/landslide/terrain/overview
- GET /api/v1/landslide/terrain/assets
- GET /api/v1/landslide/terrain/assets/{asset_id}
- GET /api/v1/landslide/terrain/coverage
- GET /api/v1/landslide/terrain/factors
- GET /api/v1/landslide/terrain/quality
- GET /api/v1/landslide/terrain/slope-units
- GET /api/v1/landslide/terrain/slope-units/{unit_id}
- GET /api/v1/landslide/inventory/{record_id}/terrain

Strict scientific and security invariants:
- Strictly read-only, metadata-only (no fake raster tiles, no fake slope units, no fake terrain values).
- Absolute local filesystem paths are NEVER exposed via API.
- Synthetic fixtures (`data_origin = 'SYNTHETIC'`) and license-restricted sources are excluded.
- Out-of-coverage footprints never receive fabricated zero values.
- `MODEL_NOT_TRAINED`, `forecast_active=False`, `official_warning=False`, `negative_label_count=0`.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from ..science.common import DataOrigin
from .capabilities import SCIENTIFIC_BOUNDARIES
from .contracts import CapabilityState, LandslideConceptClass, LandslideEnvelope
from .geography_routes import LandslideDatabase, _parse_bbox
from .terrain_factors import TERRAIN_FACTOR_CATALOG

terrain_router = APIRouter(tags=["landslide-terrain-conditioning"])

MAX_TERRAIN_PAGE_LIMIT = 100
MAX_SLOPE_UNIT_PAGE_LIMIT = 100

_PERMITTED_SOURCE_SQL = (
    "sr.redistribution_eligible = TRUE "
    "AND sr.production_ingestion_eligible = TRUE "
    "AND sr.license_status IN ('OPEN_VERIFIED', 'OPEN_WITH_ATTRIBUTION')"
)


def _now() -> datetime:
    return datetime.now(UTC)


@terrain_router.get(
    "/terrain/overview",
    response_model=LandslideEnvelope,
)
async def get_landslide_terrain_overview() -> LandslideEnvelope:
    return LandslideEnvelope(
        phase="LS-3",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.RESEARCH_ONLY,
        generated_at=_now(),
        limitations=(
            "Copernicus DEM GLO-30 is a Digital Surface Model (DSM), NOT a bare-earth DTM; canopy and buildings affect slope and curvature.",
            "Rize Eastern Black Sea pilot (40.40-41.00 E, 40.80-41.20 N, EPSG:32637) is a regional pilot; national 90 m screening is planned only and NOT yet executed.",
            "TWI and SPI are topographic proxies, NOT observed soil moisture, river discharge, or landslide probability.",
            "SoilGrids 2.0 250 m predictions remain at native 250 m resolution and are NEVER converted into cohesion or friction angle.",
            "No ML model training or negative label generation is performed in LS-3 (MODEL_NOT_TRAINED, negative_label_count=0).",
        ),
        record_count=len(TERRAIN_FACTOR_CATALOG),
        data={
            "national_target_scope": "Türkiye (81 provinces, 4 UTM zones EPSG:32635-32638)",
            "active_pilot_id": "rize_ebs_pilot_v1",
            "active_pilot_bbox_wgs84": [40.40, 40.80, 41.00, 41.20],
            "active_pilot_processing_crs": "EPSG:32637",
            "dem_source": "Copernicus DEM GLO-30 Public (DSM, EGM2008)",
            "raster_tile_serving": "METADATA_ONLY_NO_LIVE_LANDSLIDE_TILE_SERVER",
            "factor_definition_count": len(TERRAIN_FACTOR_CATALOG),
            "r_slopeunits_available": False,
            "slope_unit_method": "WATERSHED_DIVIDE_VALLEY_SIDE_HALF_BASIN",
            "negative_label_count": 0,
            "model_training_performed": False,
        },
    )


@terrain_router.get(
    "/terrain/factors",
    response_model=LandslideEnvelope,
)
async def list_landslide_terrain_factors() -> LandslideEnvelope:
    items = [f.model_dump(mode="json") for f in TERRAIN_FACTOR_CATALOG]
    return LandslideEnvelope(
        phase="LS-3",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.AVAILABLE,
        generated_at=_now(),
        limitations=(
            "Static terrain and soil covariates are strictly separated from future event-dependent trigger covariates.",
            "Curvature sign conventions follow Zevenbergen & Thorne (1987); aspect is NaN on flat terrain (<0.01 deg).",
        ),
        record_count=len(items),
        data={"factors": items},
    )


@terrain_router.get(
    "/terrain/assets",
    response_model=LandslideEnvelope,
    responses={503: {"description": "Landslide database unavailable"}},
)
async def list_landslide_terrain_assets(
    conn: LandslideDatabase,
    factor_id: Annotated[str | None, Query()] = None,
    asset_role: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=MAX_TERRAIN_PAGE_LIMIT)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> LandslideEnvelope:
    where_clauses = [
        "a.data_origin <> 'SYNTHETIC'",
        _PERMITTED_SOURCE_SQL,
    ]
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if factor_id is not None:
        where_clauses.append("a.factor_id = :fid")
        params["fid"] = factor_id.strip()
    if asset_role is not None:
        where_clauses.append("a.asset_role = :arole")
        params["arole"] = asset_role.strip().upper()
    where_sql = " AND ".join(where_clauses)

    try:
        total = (
            await conn.execute(
                text(
                    f"""
                    SELECT count(*)::int
                    FROM landslide.landslide_terrain_assets a
                    JOIN landslide.landslide_source_registry sr ON sr.dataset_id = a.source_dataset_id
                    WHERE {where_sql}
                    """
                ),
                params,
            )
        ).scalar_one()
        rows = (
            (
                await conn.execute(
                    text(
                        f"""
                        SELECT
                            a.asset_id,
                            a.run_id,
                            a.source_dataset_id,
                            a.source_revision_id::text AS source_revision_id,
                            a.data_origin,
                            a.asset_role,
                            a.factor_id,
                            a.file_format,
                            a.logical_artifact_name,
                            a.sha256_digest,
                            a.parent_hashes_json,
                            a.algorithm_version,
                            a.source_crs,
                            a.processing_crs,
                            a.resolution_m,
                            a.extent_wgs84_json,
                            a.nodata_value,
                            a.unit,
                            a.scientific_classification,
                            a.license_text,
                            a.attribution,
                            a.byte_size,
                            a.created_at
                        FROM landslide.landslide_terrain_assets a
                        JOIN landslide.landslide_source_registry sr ON sr.dataset_id = a.source_dataset_id
                        WHERE {where_sql}
                        ORDER BY a.asset_id ASC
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
    populated = int(total) > 0
    return LandslideEnvelope(
        phase="LS-3",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.AVAILABLE
        if populated
        else CapabilityState.NOT_AVAILABLE,
        generated_at=_now(),
        limitations=(
            "Metadata-only asset registry; absolute local host paths are never exposed.",
            "Synthetic fixtures and license-restricted sources are excluded.",
        ),
        record_count=len(items),
        data={
            "database_status": "CONNECTED_POPULATED"
            if populated
            else "CONNECTED_EMPTY",
            "total_matching": int(total),
            "limit": limit,
            "offset": offset,
            "assets": items,
        },
    )


@terrain_router.get(
    "/terrain/assets/{asset_id}",
    response_model=LandslideEnvelope,
    responses={503: {"description": "Landslide database unavailable"}},
)
async def get_landslide_terrain_asset(
    asset_id: str, conn: LandslideDatabase
) -> LandslideEnvelope:
    try:
        row = (
            (
                await conn.execute(
                    text(
                        f"""
                        SELECT
                            a.asset_id,
                            a.run_id,
                            a.source_dataset_id,
                            a.source_revision_id::text AS source_revision_id,
                            a.data_origin,
                            a.asset_role,
                            a.factor_id,
                            a.file_format,
                            a.logical_artifact_name,
                            a.sha256_digest,
                            a.parent_hashes_json,
                            a.algorithm_version,
                            a.source_crs,
                            a.processing_crs,
                            a.resolution_m,
                            a.extent_wgs84_json,
                            a.nodata_value,
                            a.unit,
                            a.scientific_classification,
                            a.license_text,
                            a.attribution,
                            a.byte_size,
                            a.created_at
                        FROM landslide.landslide_terrain_assets a
                        JOIN landslide.landslide_source_registry sr ON sr.dataset_id = a.source_dataset_id
                        WHERE a.asset_id = :aid
                          AND a.data_origin <> 'SYNTHETIC'
                          AND {_PERMITTED_SOURCE_SQL}
                        """
                    ),
                    {"aid": asset_id},
                )
            )
            .mappings()
            .first()
        )
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503, detail="Landslide database unavailable"
        ) from None

    if row is None:
        raise HTTPException(status_code=404, detail="Terrain asset not found")

    return LandslideEnvelope(
        phase="LS-3",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.AVAILABLE,
        generated_at=_now(),
        limitations=SCIENTIFIC_BOUNDARIES,
        record_count=1,
        data=dict(row),
    )


@terrain_router.get(
    "/terrain/coverage",
    response_model=LandslideEnvelope,
    responses={503: {"description": "Landslide database unavailable"}},
)
async def get_landslide_terrain_coverage(conn: LandslideDatabase) -> LandslideEnvelope:
    try:
        runs = (
            (
                await conn.execute(
                    text(
                        f"""
                        SELECT
                            r.run_id,
                            r.pilot_id,
                            r.source_dataset_id,
                            r.processing_crs,
                            r.target_resolution_m,
                            r.algorithm_version,
                            r.status,
                            r.wall_seconds,
                            r.peak_ram_mib,
                            r.processed_disk_mib,
                            r.created_at
                        FROM landslide.landslide_terrain_processing_runs r
                        JOIN landslide.landslide_source_registry sr ON sr.dataset_id = r.source_dataset_id
                        WHERE r.data_origin <> 'SYNTHETIC'
                          AND {_PERMITTED_SOURCE_SQL}
                        ORDER BY r.created_at DESC, r.run_id ASC
                        """
                    )
                )
            )
            .mappings()
            .all()
        )
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503, detail="Landslide database unavailable"
        ) from None

    items = [dict(r) for r in runs]
    populated = len(items) > 0
    return LandslideEnvelope(
        phase="LS-3",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.AVAILABLE
        if populated
        else CapabilityState.NOT_AVAILABLE,
        generated_at=_now(),
        limitations=(
            "Pilot DEM coverage covers Rize Eastern Black Sea only (40.40-41.00 E, 40.80-41.20 N).",
            "Regions outside pilot DEM coverage are NOT negative observations and are never zero-filled.",
        ),
        record_count=len(items),
        data={
            "database_status": "CONNECTED_POPULATED"
            if populated
            else "CONNECTED_EMPTY",
            "national_90m_executed": False,
            "processing_runs": items,
        },
    )


@terrain_router.get(
    "/terrain/quality",
    response_model=LandslideEnvelope,
    responses={503: {"description": "Landslide database unavailable"}},
)
async def get_landslide_terrain_quality(conn: LandslideDatabase) -> LandslideEnvelope:
    try:
        rows = (
            (
                await conn.execute(
                    text(
                        f"""
                        SELECT
                            q.quality_id,
                            q.run_id,
                            q.source_dataset_id,
                            q.source_revision_id::text AS source_revision_id,
                            q.check_name,
                            q.status,
                            q.details_json,
                            q.assessed_at
                        FROM landslide.landslide_terrain_quality q
                        JOIN landslide.landslide_source_registry sr ON sr.dataset_id = q.source_dataset_id
                        WHERE {_PERMITTED_SOURCE_SQL}
                        ORDER BY q.assessed_at DESC, q.quality_id ASC
                        """
                    )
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
        phase="LS-3",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.AVAILABLE
        if populated
        else CapabilityState.NOT_AVAILABLE,
        generated_at=_now(),
        limitations=(
            "Synthetic surface verification tests prove mathematical algorithm correctness only, NOT field-level terrain accuracy.",
            "NOT_VALIDATED indicates missing upstream buffer or unverified coverage.",
        ),
        record_count=len(items),
        data={
            "database_status": "CONNECTED_POPULATED"
            if populated
            else "CONNECTED_EMPTY",
            "quality_checks": items,
        },
    )


@terrain_router.get(
    "/terrain/slope-units",
    response_model=LandslideEnvelope,
    responses={503: {"description": "Landslide database unavailable"}},
)
async def list_landslide_slope_units(
    conn: LandslideDatabase,
    pilot_id: Annotated[str | None, Query()] = None,
    bbox: Annotated[
        str | None, Query(description="minLon,minLat,maxLon,maxLat")
    ] = None,
    limit: Annotated[int, Query(ge=1, le=MAX_SLOPE_UNIT_PAGE_LIMIT)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> LandslideEnvelope:
    parsed_bbox = _parse_bbox(bbox)
    where_clauses = [
        "su.data_origin <> 'SYNTHETIC'",
        "run.data_origin <> 'SYNTHETIC'",
        _PERMITTED_SOURCE_SQL,
        "NOT ST_IsEmpty(su.geom)",
        "ST_IsValid(su.geom)",
    ]
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if pilot_id is not None:
        where_clauses.append("su.pilot_id = :pilot_id")
        params["pilot_id"] = pilot_id.strip()
    if parsed_bbox is not None:
        where_clauses.append(
            "ST_Intersects(su.geom, ST_MakeEnvelope(:minx, :miny, :maxx, :maxy, 4326))"
        )
        params.update(
            {
                "minx": parsed_bbox[0],
                "miny": parsed_bbox[1],
                "maxx": parsed_bbox[2],
                "maxy": parsed_bbox[3],
            }
        )
    where_sql = " AND ".join(where_clauses)

    try:
        total = (
            await conn.execute(
                text(
                    f"""
                    SELECT count(*)::int
                    FROM landslide.landslide_slope_units su
                    JOIN landslide.landslide_terrain_processing_runs run ON run.run_id = su.run_id
                    JOIN landslide.landslide_source_registry sr ON sr.dataset_id = run.source_dataset_id
                    WHERE {where_sql}
                    """
                ),
                params,
            )
        ).scalar_one()
        rows = (
            (
                await conn.execute(
                    text(
                        f"""
                        SELECT
                            su.unit_id,
                            su.run_id,
                            su.pilot_id,
                            su.delineation_method,
                            su.area_km2,
                            su.pixel_count,
                            su.elevation_min_m,
                            su.elevation_mean_m,
                            su.elevation_max_m,
                            su.relief_m,
                            su.slope_mean_deg,
                            su.slope_std_deg,
                            su.slope_max_deg,
                            su.aspect_circular_mean_deg,
                            su.aspect_circular_variance,
                            ST_AsGeoJSON(su.geom, 6) AS geom_json
                        FROM landslide.landslide_slope_units su
                        JOIN landslide.landslide_terrain_processing_runs run ON run.run_id = su.run_id
                        JOIN landslide.landslide_source_registry sr ON sr.dataset_id = run.source_dataset_id
                        WHERE {where_sql}
                        ORDER BY su.unit_id ASC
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

    units = [
        {
            **{k: v for k, v in dict(r).items() if k != "geom_json"},
            "geometry": json.loads(r["geom_json"]),
        }
        for r in rows
    ]
    populated = int(total) > 0
    return LandslideEnvelope(
        phase="LS-3",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.AVAILABLE
        if populated
        else CapabilityState.NOT_AVAILABLE,
        generated_at=_now(),
        limitations=(
            "Slope units are watershed/divide-based valley-side facets (documented alternative because GRASS r.slopeunits is unavailable in this runtime).",
            "Simple square grids and administrative provinces are never labeled as slope units.",
        ),
        record_count=len(units),
        data={
            "database_status": "CONNECTED_POPULATED"
            if populated
            else "CONNECTED_EMPTY",
            "total_matching": int(total),
            "limit": limit,
            "offset": offset,
            "slope_units": units,
        },
    )


@terrain_router.get(
    "/terrain/slope-units/{unit_id}",
    response_model=LandslideEnvelope,
    responses={503: {"description": "Landslide database unavailable"}},
)
async def get_landslide_slope_unit(
    unit_id: str, conn: LandslideDatabase
) -> LandslideEnvelope:
    try:
        row = (
            (
                await conn.execute(
                    text(
                        f"""
                        SELECT
                            su.unit_id,
                            su.run_id,
                            su.pilot_id,
                            su.delineation_method,
                            su.area_km2,
                            su.pixel_count,
                            su.elevation_min_m,
                            su.elevation_mean_m,
                            su.elevation_max_m,
                            su.relief_m,
                            su.slope_mean_deg,
                            su.slope_std_deg,
                            su.slope_max_deg,
                            su.aspect_circular_mean_deg,
                            su.aspect_circular_variance,
                            su.provenance_json,
                            ST_AsGeoJSON(su.geom, 6) AS geom_json
                        FROM landslide.landslide_slope_units su
                        JOIN landslide.landslide_terrain_processing_runs run ON run.run_id = su.run_id
                        JOIN landslide.landslide_source_registry sr ON sr.dataset_id = run.source_dataset_id
                        WHERE su.unit_id = :uid
                          AND su.data_origin <> 'SYNTHETIC'
                          AND run.data_origin <> 'SYNTHETIC'
                          AND {_PERMITTED_SOURCE_SQL}
                          AND NOT ST_IsEmpty(su.geom)
                          AND ST_IsValid(su.geom)
                        """
                    ),
                    {"uid": unit_id},
                )
            )
            .mappings()
            .first()
        )
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503, detail="Landslide database unavailable"
        ) from None

    if row is None:
        raise HTTPException(status_code=404, detail="Slope unit not found")

    item = {
        **{k: v for k, v in dict(row).items() if k != "geom_json"},
        "geometry": json.loads(row["geom_json"]),
    }
    return LandslideEnvelope(
        phase="LS-3",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.AVAILABLE,
        generated_at=_now(),
        limitations=SCIENTIFIC_BOUNDARIES,
        record_count=1,
        data=item,
    )


@terrain_router.get(
    "/inventory/{record_id}/terrain",
    response_model=LandslideEnvelope,
    responses={503: {"description": "Landslide database unavailable"}},
)
async def get_inventory_record_terrain_features(
    record_id: str, conn: LandslideDatabase
) -> LandslideEnvelope:
    try:
        row = (
            (
                await conn.execute(
                    text(
                        f"""
                        SELECT
                            tf.feature_id,
                            tf.record_id,
                            tf.run_id,
                            tf.coverage_status,
                            tf.terrain_coverage_fraction,
                            tf.valid_pixel_count,
                            tf.insufficient_pixel_support,
                            tf.elevation_mean_m,
                            tf.slope_mean_deg,
                            tf.aspect_circular_mean_deg,
                            tf.aspect_circular_variance,
                            tf.plan_curvature_mean,
                            tf.profile_curvature_mean,
                            tf.tri_mean_m,
                            tf.tpi_mean_m,
                            tf.relative_relief_mean_m,
                            tf.twi_mean,
                            tf.spi_mean,
                            tf.drainage_distance_mean_m,
                            tf.soilgrids_sampling_method,
                            tf.soilgrids_native_resolution_m,
                            tf.soilgrids_features_json
                        FROM landslide.landslide_inventory_terrain_features tf
                        JOIN landslide.landslide_inventory_records r ON r.record_id = tf.record_id
                        JOIN landslide.landslide_source_registry sr ON sr.dataset_id = r.source_dataset_id
                        JOIN landslide.landslide_terrain_processing_runs run ON run.run_id = tf.run_id
                        JOIN landslide.landslide_source_registry tsr ON tsr.dataset_id = run.source_dataset_id
                        WHERE tf.record_id = :rid
                          AND tf.data_origin <> 'SYNTHETIC'
                          AND r.data_origin <> 'SYNTHETIC'
                          AND run.data_origin <> 'SYNTHETIC'
                          AND {_PERMITTED_SOURCE_SQL}
                          AND tsr.redistribution_eligible = TRUE
                          AND tsr.production_ingestion_eligible = TRUE
                          AND tsr.license_status IN ('OPEN_VERIFIED', 'OPEN_WITH_ATTRIBUTION')
                        ORDER BY tf.created_at DESC
                        LIMIT 1
                        """
                    ),
                    {"rid": record_id},
                )
            )
            .mappings()
            .first()
        )
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503, detail="Landslide database unavailable"
        ) from None

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Terrain enrichment features not found for inventory record",
        )

    return LandslideEnvelope(
        phase="LS-3",
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.AVAILABLE,
        generated_at=_now(),
        limitations=(
            "Footprints with valid_pixel_count < 4 are flagged insufficient_pixel_support=True.",
            "SoilGrids 2.0 values are sampled at native 250 m resolution (never resampled to 30 m).",
            "Out-of-coverage records are never zero-filled.",
        ),
        record_count=1,
        data=dict(row),
    )
