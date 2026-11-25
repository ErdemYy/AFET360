"""Bounded, read-only Terrain API exposing DEM metadata, raster assets, grid summaries, and point sampling."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request
from sqlalchemy import text

from .sampling import UnsafeObjectRefError, resolve_safe_asset_path, sample_terrain_point

router = APIRouter(prefix="/api/v1/terrain", tags=["terrain"])

MAX_LIMIT = 100
MAX_OFFSET = 10_000
STORAGE_ROOT = Path(__file__).resolve().parents[4] / ".local"


def _storage_root(request: Request) -> Path:
    override = getattr(request.app.state, "terrain_storage_root", None)
    if isinstance(override, Path):
        return override
    return STORAGE_ROOT


def _asset_present_on_disk(storage_root: Path, object_ref: str) -> bool:
    try:
        path = resolve_safe_asset_path(storage_root, object_ref)
        return path.is_file() and path.stat().st_size > 0
    except UnsafeObjectRefError:
        return False


@router.get("/status")
async def terrain_status(request: Request) -> dict[str, Any]:
    root = _storage_root(request)
    async with request.app.state.engine.connect() as conn:
        await conn.execute(text("SET LOCAL statement_timeout = '1500ms'"))
        ds_count = (await conn.execute(text("SELECT count(*) FROM science.raster_datasets"))).scalar_one()
        assets = (
            await conn.execute(
                text(
                    "SELECT id, asset_role, object_ref, cog_valid, quality_status "
                    "FROM science.raster_assets"
                )
            )
        ).mappings().all()
        summary_count = (
            await conn.execute(text("SELECT count(*) FROM science.grid_terrain_summaries"))
        ).scalar_one()

    present_assets = sum(1 for a in assets if _asset_present_on_disk(root, str(a["object_ref"])))
    missing_assets = len(assets) - present_assets

    if ds_count == 0:
        status = "NOT_GENERATED"
    elif missing_assets > 0:
        status = "ASSET_MISSING"
    else:
        status = "TERRAIN_AVAILABLE"

    return {
        "status": status,
        "datasets": int(ds_count),
        "assets": len(assets),
        "assets_present_on_disk": present_assets,
        "assets_missing_on_disk": missing_assets,
        "grid_summaries": int(summary_count),
        "automatic_collection_enabled": False,
        "surface_type": "DSM",
        "vertical_datum": "EGM2008",
        "processing_crs": "EPSG:32635",
        "scientific_use": "INPUT_COVARIATES_ONLY",
    }


@router.get("/datasets")
async def list_datasets(
    request: Request,
    limit: int = Query(default=20, ge=1, le=MAX_LIMIT),
    offset: int = Query(default=0, ge=0, le=MAX_OFFSET),
) -> dict[str, Any]:
    async with request.app.state.engine.connect() as conn:
        await conn.execute(text("SET LOCAL statement_timeout = '1500ms'"))
        total = (await conn.execute(text("SELECT count(*) FROM science.raster_datasets"))).scalar_one()
        rows = (
            await conn.execute(
                text("""
                    SELECT id, source_dataset_id, source_revision_id, provenance_id,
                           provider, product_id, product_version, surface_type,
                           horizontal_crs, vertical_datum, vertical_crs,
                           nominal_resolution_m, elevation_unit, acquisition_period,
                           license_ref, attribution, details, created_at
                    FROM science.raster_datasets
                    ORDER BY created_at DESC, id
                    LIMIT :limit OFFSET :offset
                """),
                {"limit": limit, "offset": offset},
            )
        ).mappings().all()
    return {
        "total": int(total),
        "limit": limit,
        "offset": offset,
        "items": [_serialize_dataset(dict(r)) for r in rows],
    }


@router.get("/datasets/{dataset_id}")
async def get_dataset(request: Request, dataset_id: UUID) -> dict[str, Any]:
    async with request.app.state.engine.connect() as conn:
        await conn.execute(text("SET LOCAL statement_timeout = '1500ms'"))
        row = (
            await conn.execute(
                text("""
                    SELECT id, source_dataset_id, source_revision_id, provenance_id,
                           provider, product_id, product_version, surface_type,
                           horizontal_crs, vertical_datum, vertical_crs,
                           nominal_resolution_m, elevation_unit, acquisition_period,
                           license_ref, attribution, details, created_at
                    FROM science.raster_datasets WHERE id = :id
                """),
                {"id": dataset_id},
            )
        ).mappings().first()
    if row is None:
        raise HTTPException(status_code=404, detail="Terrain dataset not found")
    return _serialize_dataset(dict(row))


@router.get("/assets")
async def list_assets(
    request: Request,
    dataset_id: UUID | None = None,
    asset_role: str | None = None,
    limit: int = Query(default=20, ge=1, le=MAX_LIMIT),
    offset: int = Query(default=0, ge=0, le=MAX_OFFSET),
) -> dict[str, Any]:
    root = _storage_root(request)
    clauses = ["1=1"]
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if dataset_id is not None:
        clauses.append("raster_dataset_id = :dataset_id")
        params["dataset_id"] = dataset_id
    if asset_role is not None:
        clauses.append("asset_role = :asset_role")
        params["asset_role"] = asset_role
    where_sql = " AND ".join(clauses)

    async with request.app.state.engine.connect() as conn:
        await conn.execute(text("SET LOCAL statement_timeout = '1500ms'"))
        total = (
            await conn.execute(
                text(f"SELECT count(*) FROM science.raster_assets WHERE {where_sql}"),
                params,
            )
        ).scalar_one()
        rows = (
            await conn.execute(
                text(f"""
                    SELECT id, raster_dataset_id, region_id, source_revision_id, provenance_id,
                           asset_role, object_ref, file_sha256, content_sha256, file_size_bytes,
                           driver, is_cog, cog_valid, horizontal_crs, vertical_datum,
                           width, height, band_count, dtype, pixel_size_x, pixel_size_y,
                           nodata, unit, bounds_wgs84, transform, algorithm, algorithm_version,
                           resampling, valid_pixel_count, total_pixel_count, valid_pixel_fraction,
                           quality_status, created_at
                    FROM science.raster_assets
                    WHERE {where_sql}
                    ORDER BY asset_role, id
                    LIMIT :limit OFFSET :offset
                """),
                params,
            )
        ).mappings().all()
    return {
        "total": int(total),
        "limit": limit,
        "offset": offset,
        "items": [_serialize_asset(dict(r), root) for r in rows],
    }


@router.get("/assets/{asset_id}")
async def get_asset(request: Request, asset_id: UUID) -> dict[str, Any]:
    root = _storage_root(request)
    async with request.app.state.engine.connect() as conn:
        await conn.execute(text("SET LOCAL statement_timeout = '1500ms'"))
        row = (
            await conn.execute(
                text("""
                    SELECT id, raster_dataset_id, region_id, source_revision_id, provenance_id,
                           asset_role, object_ref, file_sha256, content_sha256, file_size_bytes,
                           driver, is_cog, cog_valid, horizontal_crs, vertical_datum,
                           width, height, band_count, dtype, pixel_size_x, pixel_size_y,
                           nodata, unit, bounds_wgs84, transform, algorithm, algorithm_version,
                           resampling, valid_pixel_count, total_pixel_count, valid_pixel_fraction,
                           quality_status, manifest, created_at
                    FROM science.raster_assets WHERE id = :id
                """),
                {"id": asset_id},
            )
        ).mappings().first()
    if row is None:
        raise HTTPException(status_code=404, detail="Raster asset not found")
    return _serialize_asset(dict(row), root, include_manifest=True)


@router.get("/grids/{grid_id}/summaries")
async def list_grid_summaries(
    request: Request,
    grid_id: UUID,
    quality_status: Literal["AVAILABLE", "PARTIAL", "NO_VALID_PIXELS"] | None = None,
    limit: int = Query(default=50, ge=1, le=MAX_LIMIT),
    offset: int = Query(default=0, ge=0, le=MAX_OFFSET),
) -> dict[str, Any]:
    async with request.app.state.engine.connect() as conn:
        await conn.execute(text("SET LOCAL statement_timeout = '1500ms'"))
        grid_exists = (
            await conn.execute(
                text("SELECT EXISTS (SELECT 1 FROM science.grid_manifests WHERE grid_id = :gid)"),
                {"gid": grid_id},
            )
        ).scalar_one()
        if not grid_exists:
            raise HTTPException(status_code=404, detail="Grid not found")

        clauses = ["s.grid_id = :gid"]
        params: dict[str, Any] = {"gid": grid_id, "limit": limit, "offset": offset}
        if quality_status is not None:
            clauses.append("s.quality_status = :qs")
            params["qs"] = quality_status
        where_sql = " AND ".join(clauses)

        total = (
            await conn.execute(
                text(f"SELECT count(*) FROM science.grid_terrain_summaries s WHERE {where_sql}"),
                params,
            )
        ).scalar_one()
        rows = (
            await conn.execute(
                text(f"""
                    SELECT s.*, d.product_id, d.product_version, d.surface_type,
                           d.vertical_datum, d.license_ref, d.attribution
                    FROM science.grid_terrain_summaries s
                    JOIN science.raster_datasets d ON d.id = s.raster_dataset_id
                    WHERE {where_sql}
                    ORDER BY s.cell_id
                    LIMIT :limit OFFSET :offset
                """),
                params,
            )
        ).mappings().all()

    return {
        "grid_id": str(grid_id),
        "total": int(total),
        "limit": limit,
        "offset": offset,
        "items": [_serialize_summary(dict(r)) for r in rows],
    }


@router.get("/grids/{grid_id}/cells/{cell_id}")
async def get_cell_terrain_summary(
    request: Request, grid_id: UUID, cell_id: UUID
) -> dict[str, Any]:
    async with request.app.state.engine.connect() as conn:
        await conn.execute(text("SET LOCAL statement_timeout = '1500ms'"))
        row = (
            await conn.execute(
                text("""
                    SELECT s.*, d.product_id, d.product_version, d.surface_type,
                           d.vertical_datum, d.license_ref, d.attribution
                    FROM science.grid_terrain_summaries s
                    JOIN science.raster_datasets d ON d.id = s.raster_dataset_id
                    WHERE s.grid_id = :gid AND s.cell_id = :cid
                    ORDER BY s.computed_at DESC
                    LIMIT 1
                """),
                {"gid": grid_id, "cid": cell_id},
            )
        ).mappings().first()
    if row is None:
        raise HTTPException(status_code=404, detail="Grid cell terrain summary not found")
    return _serialize_summary(dict(row))


@router.get("/sample")
async def sample_point(
    request: Request,
    longitude: float = Query(..., ge=-180.0, le=180.0),
    latitude: float = Query(..., ge=-90.0, le=90.0),
    method: Literal["nearest", "bilinear"] = Query(default="nearest"),
    dataset_id: UUID | None = None,
) -> dict[str, Any]:
    root = _storage_root(request)
    async with request.app.state.engine.connect() as conn:
        await conn.execute(text("SET LOCAL statement_timeout = '1500ms'"))
        if dataset_id is not None:
            ds_row = (
                await conn.execute(
                    text("""
                        SELECT id, product_id, product_version, surface_type,
                               vertical_datum, license_ref, attribution
                        FROM science.raster_datasets WHERE id = :id
                    """),
                    {"id": dataset_id},
                )
            ).mappings().first()
        else:
            ds_row = (
                await conn.execute(
                    text("""
                        SELECT id, product_id, product_version, surface_type,
                               vertical_datum, license_ref, attribution
                        FROM science.raster_datasets
                        ORDER BY created_at DESC LIMIT 1
                    """)
                )
            ).mappings().first()

        if ds_row is None:
            raise HTTPException(status_code=404, detail="No terrain dataset available")

        asset_rows = (
            await conn.execute(
                text("""
                    SELECT asset_role, object_ref, region_id
                    FROM science.raster_assets
                    WHERE raster_dataset_id = :ds_id
                      AND asset_role IN ('ELEVATION', 'SLOPE', 'ASPECT')
                """),
                {"ds_id": ds_row["id"]},
            )
        ).mappings().all()

        if len(asset_rows) < 3:
            raise HTTPException(status_code=404, detail="Required terrain assets not found")

        region_id = asset_rows[0]["region_id"]
        inside_aoi = bool(
            (
                await conn.execute(
                    text("""
                        SELECT ST_Covers(
                            geometry,
                            ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)
                        )
                        FROM science.spatial_regions
                        WHERE id = :rid
                    """),
                    {"lon": longitude, "lat": latitude, "rid": region_id},
                )
            ).scalar_one()
        )

    by_role = {str(r["asset_role"]): str(r["object_ref"]) for r in asset_rows}
    try:
        elev_path = resolve_safe_asset_path(root, by_role["ELEVATION"])
        slope_path = resolve_safe_asset_path(root, by_role["SLOPE"])
        aspect_path = resolve_safe_asset_path(root, by_role["ASPECT"])
    except UnsafeObjectRefError as exc:
        raise HTTPException(status_code=500, detail="Invalid raster asset reference") from exc

    res = sample_terrain_point(
        longitude=longitude,
        latitude=latitude,
        elevation_path=elev_path,
        slope_path=slope_path,
        aspect_path=aspect_path,
        inside_aoi=inside_aoi,
        method=method,
        vertical_datum=str(ds_row["vertical_datum"]),
    )
    return {
        "status": res.status,
        "dataset_id": str(ds_row["id"]),
        "product_id": ds_row["product_id"],
        "product_version": ds_row["product_version"],
        "surface_type": ds_row["surface_type"],
        "longitude": res.longitude,
        "latitude": res.latitude,
        "projected_x": res.projected_x,
        "projected_y": res.projected_y,
        "projected_crs": res.projected_crs,
        "vertical_datum": res.vertical_datum,
        "method": res.method,
        "aspect_method": res.aspect_method,
        "elevation_m": res.elevation_m,
        "slope_deg": res.slope_deg,
        "aspect_deg": res.aspect_deg,
        "elevation_unit": "meters",
        "slope_unit": "degrees",
        "aspect_unit": "degrees_grid_north_cw",
        "license_ref": ds_row["license_ref"],
        "attribution": ds_row["attribution"],
        "disclaimer": res.disclaimer,
    }


def _serialize_dataset(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": str(row["id"]),
        "source_dataset_id": str(row["source_dataset_id"]),
        "source_revision_id": str(row["source_revision_id"]),
        "provenance_id": str(row["provenance_id"]),
        "provider": row["provider"],
        "product_id": row["product_id"],
        "product_version": row["product_version"],
        "surface_type": row["surface_type"],
        "horizontal_crs": row["horizontal_crs"],
        "vertical_datum": row["vertical_datum"],
        "vertical_crs": row["vertical_crs"],
        "nominal_resolution_m": row["nominal_resolution_m"],
        "elevation_unit": row["elevation_unit"],
        "acquisition_period": row["acquisition_period"],
        "license_ref": row["license_ref"],
        "attribution": row["attribution"],
        "limitations": (row["details"] or {}).get("limitations", []),
        "as_of_eligible": False,
        "created_at": row["created_at"].isoformat(),
    }


def _serialize_asset(
    row: dict[str, Any], root: Path, *, include_manifest: bool = False
) -> dict[str, Any]:
    present = _asset_present_on_disk(root, str(row["object_ref"]))
    status = row["quality_status"] if present else "ASSET_MISSING"
    out: dict[str, Any] = {
        "id": str(row["id"]),
        "raster_dataset_id": str(row["raster_dataset_id"]),
        "region_id": str(row["region_id"]),
        "source_revision_id": str(row["source_revision_id"]),
        "provenance_id": str(row["provenance_id"]),
        "asset_role": row["asset_role"],
        "file_sha256": row["file_sha256"],
        "content_sha256": row["content_sha256"],
        "file_size_bytes": row["file_size_bytes"],
        "driver": row["driver"],
        "is_cog": row["is_cog"],
        "cog_valid": row["cog_valid"],
        "horizontal_crs": row["horizontal_crs"],
        "vertical_datum": row["vertical_datum"],
        "width": row["width"],
        "height": row["height"],
        "band_count": row["band_count"],
        "dtype": row["dtype"],
        "pixel_size_x": row["pixel_size_x"],
        "pixel_size_y": row["pixel_size_y"],
        "nodata": row["nodata"],
        "unit": row["unit"],
        "bounds_wgs84": row["bounds_wgs84"],
        "algorithm": row["algorithm"],
        "algorithm_version": row["algorithm_version"],
        "resampling": row["resampling"],
        "valid_pixel_count": row["valid_pixel_count"],
        "total_pixel_count": row["total_pixel_count"],
        "valid_pixel_fraction": row["valid_pixel_fraction"],
        "present_on_disk": present,
        "quality_status": status,
        "created_at": row["created_at"].isoformat(),
    }
    if include_manifest:
        out["manifest"] = row.get("manifest")
    return out


def _serialize_summary(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "grid_id": str(row["grid_id"]),
        "cell_id": str(row["cell_id"]),
        "raster_dataset_id": str(row["raster_dataset_id"]),
        "algorithm_version": row["algorithm_version"],
        "source_revision_id": str(row["source_revision_id"]),
        "provenance_id": str(row["provenance_id"]),
        "product_id": row["product_id"],
        "product_version": row["product_version"],
        "surface_type": row["surface_type"],
        "vertical_datum": row["vertical_datum"],
        "quality_status": row["quality_status"],
        "inclusion_policy": row["inclusion_policy"],
        "coverage": {
            "expected_pixel_count": row["expected_pixel_count"],
            "valid_elevation_pixels": row["valid_elevation_pixels"],
            "nodata_elevation_pixels": row["nodata_elevation_pixels"],
            "valid_elevation_fraction": row["valid_elevation_fraction"],
            "valid_slope_pixels": row["valid_slope_pixels"],
            "valid_slope_fraction": row["valid_slope_fraction"],
            "valid_aspect_pixels": row["valid_aspect_pixels"],
            "flat_pixel_count": row["flat_pixel_count"],
            "undefined_aspect_pixels": row["undefined_aspect_pixels"],
            "valid_aspect_fraction": row["valid_aspect_fraction"],
        },
        "elevation_m": {
            "min": row["elev_min_m"],
            "max": row["elev_max_m"],
            "mean": row["elev_mean_m"],
            "median": row["elev_median_m"],
            "std": row["elev_std_m"],
            "range": row["elev_range_m"],
            "p10": row["elev_p10_m"],
            "p90": row["elev_p90_m"],
        },
        "slope_deg": {
            "min": row["slope_min_deg"],
            "max": row["slope_max_deg"],
            "mean": row["slope_mean_deg"],
            "median": row["slope_median_deg"],
            "std": row["slope_std_deg"],
            "p90": row["slope_p90_deg"],
            "flat_pixel_fraction": row["flat_pixel_fraction"],
        },
        "aspect_deg": {
            "circular_mean": row["aspect_circular_mean_deg"],
            "mean_resultant_length": row["aspect_mean_resultant_length"],
            "mean_sin": row["aspect_mean_sin"],
            "mean_cos": row["aspect_mean_cos"],
            "dominant_sector": row["aspect_dominant_sector"],
            "reliable_direction": (row["details"] or {}).get("aspect_reliable_direction", False),
        },
        "license_ref": row["license_ref"],
        "attribution": row["attribution"],
        "computed_at": row["computed_at"].isoformat(),
    }
