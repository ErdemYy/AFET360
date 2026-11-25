"""Bounded, read-only Terrain API exposing DEM metadata, raster assets, grid summaries, and point sampling."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import Response
from sqlalchemy import text

from .display import (
    DISPLAY_STYLE_VERSION,
    MAX_PROFILE_SAMPLES,
    MAX_TILE_ZOOM,
    MIN_TILE_ZOOM,
    VALID_DISPLAY_LAYERS,
    generate_contours_geojson,
    render_display_tile,
    sample_elevation_profile,
    tile_intersects_bounds,
)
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


@router.get("/display/manifest")
async def terrain_display_manifest(request: Request) -> dict[str, Any]:
    root = _storage_root(request)
    async with request.app.state.engine.connect() as conn:
        await conn.execute(text("SET LOCAL statement_timeout = '1500ms'"))
        ds_row = (
            await conn.execute(
                text("""
                    SELECT id, product_id, product_version, surface_type,
                           vertical_datum, vertical_crs, nominal_resolution_m,
                           license_ref, attribution
                    FROM science.raster_datasets
                    ORDER BY created_at DESC LIMIT 1
                """)
            )
        ).mappings().first()
        if ds_row is None:
            return {"status": "NOT_GENERATED", "layers": {}}

        assets = (
            await conn.execute(
                text("""
                    SELECT id, asset_role, object_ref, bounds_wgs84,
                           file_sha256, content_sha256, cog_valid
                    FROM science.raster_assets
                    WHERE raster_dataset_id = :ds_id
                """),
                {"ds_id": ds_row["id"]},
            )
        ).mappings().all()

    by_role = {str(a["asset_role"]): dict(a) for a in assets}
    required_roles = ("ELEVATION", "SLOPE", "ASPECT", "HILLSHADE")
    missing = [
        r for r in required_roles
        if r not in by_role or not _asset_present_on_disk(root, str(by_role[r]["object_ref"]))
    ]
    if missing:
        return {
            "status": "ASSET_MISSING",
            "dataset_id": str(ds_row["id"]),
            "missing_roles": missing,
            "layers": {},
        }

    bounds = by_role["ELEVATION"]["bounds_wgs84"]
    return {
        "status": "DISPLAY_READY",
        "dataset_id": str(ds_row["id"]),
        "product_id": ds_row["product_id"],
        "product_version": ds_row["product_version"],
        "surface_type": ds_row["surface_type"],
        "vertical_datum": ds_row["vertical_datum"],
        "vertical_crs": ds_row["vertical_crs"],
        "nominal_resolution_m": ds_row["nominal_resolution_m"],
        "style_version": DISPLAY_STYLE_VERSION,
        "tile_crs": "EPSG:3857",
        "min_zoom": MIN_TILE_ZOOM,
        "max_zoom": MAX_TILE_ZOOM,
        "bounds_wgs84": bounds,
        "encoding": "terrarium",
        "nodata_policy": {
            "dem_terrarium": "Out-of-AOI pixels clamped to 0.0 m mesh baseline (R=128,G=0,B=0); not scientific elevation.",
            "thematic_overlays": "RGBA transparent (alpha=0) for NoData; aspect flat pixels rendered neutral slate (#7b8a97).",
        },
        "license_ref": ds_row["license_ref"],
        "attribution": ds_row["attribution"],
        "layers": {
            "dem-terrarium": {
                "asset_id": str(by_role["ELEVATION"]["id"]),
                "tile_url": "/api/research/terrain/tiles/dem-terrarium/{z}/{x}/{y}.png",
                "encoding": "terrarium",
            },
            "elevation": {
                "asset_id": str(by_role["ELEVATION"]["id"]),
                "tile_url": "/api/research/terrain/tiles/elevation/{z}/{x}/{y}.png",
                "unit": "meters",
            },
            "slope": {
                "asset_id": str(by_role["SLOPE"]["id"]),
                "tile_url": "/api/research/terrain/tiles/slope/{z}/{x}/{y}.png",
                "unit": "degrees",
            },
            "aspect": {
                "asset_id": str(by_role["ASPECT"]["id"]),
                "tile_url": "/api/research/terrain/tiles/aspect/{z}/{x}/{y}.png",
                "unit": "degrees_grid_north_cw",
            },
            "hillshade": {
                "asset_id": str(by_role["HILLSHADE"]["id"]),
                "tile_url": "/api/research/terrain/tiles/hillshade/{z}/{x}/{y}.png",
                "azimuth_deg": 315.0,
                "altitude_deg": 45.0,
            },
        },
        "contours_url": "/api/research/terrain/contours",
        "profile_url": "/api/research/terrain/profile",
    }


@router.get("/tiles/{layer}/{z}/{x}/{y}.png")
async def get_terrain_tile(
    request: Request,
    layer: str,
    z: int,
    x: int,
    y: int,
) -> Response:
    if layer not in VALID_DISPLAY_LAYERS:
        raise HTTPException(status_code=404, detail="Unknown terrain display layer")
    if not (MIN_TILE_ZOOM <= z <= MAX_TILE_ZOOM):
        raise HTTPException(status_code=404, detail="Zoom out of bounded pilot range")

    root = _storage_root(request)
    async with request.app.state.engine.connect() as conn:
        await conn.execute(text("SET LOCAL statement_timeout = '1500ms'"))
        ds_row = (
            await conn.execute(
                text("SELECT id FROM science.raster_datasets ORDER BY created_at DESC LIMIT 1")
            )
        ).mappings().first()
        if ds_row is None:
            raise HTTPException(status_code=404, detail="No terrain dataset available")
        assets = (
            await conn.execute(
                text("""
                    SELECT asset_role, object_ref, bounds_wgs84
                    FROM science.raster_assets
                    WHERE raster_dataset_id = :ds_id
                      AND asset_role IN ('ELEVATION', 'SLOPE', 'ASPECT', 'HILLSHADE')
                """),
                {"ds_id": ds_row["id"]},
            )
        ).mappings().all()

    by_role = {str(a["asset_role"]): dict(a) for a in assets}
    if "ELEVATION" not in by_role:
        raise HTTPException(status_code=404, detail="Elevation asset missing")
    bounds_list = by_role["ELEVATION"]["bounds_wgs84"]
    bounds_tuple = (
        float(bounds_list[0]),
        float(bounds_list[1]),
        float(bounds_list[2]),
        float(bounds_list[3]),
    )
    if not tile_intersects_bounds(z, x, y, bounds_tuple):
        raise HTTPException(status_code=404, detail="Tile outside Muğla AOI bounds")

    try:
        asset_paths = {
            role: resolve_safe_asset_path(root, str(info["object_ref"]))
            for role, info in by_role.items()
        }
    except UnsafeObjectRefError as exc:
        raise HTTPException(status_code=500, detail="Invalid raster reference") from exc

    needed = {
        "dem-terrarium": ("ELEVATION",),
        "elevation": ("ELEVATION",),
        "slope": ("SLOPE",),
        "aspect": ("ASPECT", "ELEVATION"),
        "hillshade": ("HILLSHADE",),
    }[layer]
    if any(r not in asset_paths or not asset_paths[r].is_file() for r in needed):
        raise HTTPException(status_code=404, detail="Required raster asset missing on disk")

    png_bytes, cache_hit = render_display_tile(
        layer=layer,  # type: ignore[arg-type]
        z=z,
        x=x,
        y=y,
        storage_root=root,
        dataset_id=str(ds_row["id"]),
        asset_paths=asset_paths,
    )
    return Response(
        content=png_bytes,
        media_type="image/png",
        headers={
            "Cache-Control": "public, max-age=3600",
            "X-Terrain-Cache": "HIT" if cache_hit else "MISS",
        },
    )


@router.get("/profile")
async def get_elevation_profile(
    request: Request,
    start_lon: float = Query(..., ge=-180.0, le=180.0),
    start_lat: float = Query(..., ge=-90.0, le=90.0),
    end_lon: float = Query(..., ge=-180.0, le=180.0),
    end_lat: float = Query(..., ge=-90.0, le=90.0),
    samples: int = Query(default=80, ge=2, le=MAX_PROFILE_SAMPLES),
) -> dict[str, Any]:
    root = _storage_root(request)
    async with request.app.state.engine.connect() as conn:
        await conn.execute(text("SET LOCAL statement_timeout = '1500ms'"))
        ds_row = (
            await conn.execute(
                text("""
                    SELECT id, product_id, product_version, surface_type,
                           vertical_datum, license_ref, attribution
                    FROM science.raster_datasets ORDER BY created_at DESC LIMIT 1
                """)
            )
        ).mappings().first()
        if ds_row is None:
            raise HTTPException(status_code=404, detail="No terrain dataset available")
        assets = (
            await conn.execute(
                text("""
                    SELECT asset_role, object_ref
                    FROM science.raster_assets
                    WHERE raster_dataset_id = :ds_id
                      AND asset_role IN ('ELEVATION', 'SLOPE')
                """),
                {"ds_id": ds_row["id"]},
            )
        ).mappings().all()

    by_role = {str(a["asset_role"]): str(a["object_ref"]) for a in assets}
    if "ELEVATION" not in by_role or "SLOPE" not in by_role:
        raise HTTPException(status_code=404, detail="Required raster assets missing")
    try:
        elev_path = resolve_safe_asset_path(root, by_role["ELEVATION"])
        slope_path = resolve_safe_asset_path(root, by_role["SLOPE"])
    except UnsafeObjectRefError as exc:
        raise HTTPException(status_code=500, detail="Invalid raster reference") from exc
    if not elev_path.is_file() or not slope_path.is_file():
        raise HTTPException(status_code=404, detail="Raster assets missing on disk")

    try:
        profile = sample_elevation_profile(
            start_lon=start_lon,
            start_lat=start_lat,
            end_lon=end_lon,
            end_lat=end_lat,
            samples=samples,
            elevation_path=elev_path,
            slope_path=slope_path,
            vertical_datum=str(ds_row["vertical_datum"]),
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return {
        "dataset_id": str(ds_row["id"]),
        "product_id": ds_row["product_id"],
        "product_version": ds_row["product_version"],
        "surface_type": ds_row["surface_type"],
        "license_ref": ds_row["license_ref"],
        "attribution": ds_row["attribution"],
        **profile,
    }


@router.get("/contours")
async def get_terrain_contours(
    request: Request,
    interval_m: int = Query(default=200),
) -> dict[str, Any]:
    if interval_m not in (100, 200, 250):
        raise HTTPException(status_code=422, detail="interval_m must be 100, 200, or 250")
    root = _storage_root(request)
    async with request.app.state.engine.connect() as conn:
        await conn.execute(text("SET LOCAL statement_timeout = '1500ms'"))
        ds_row = (
            await conn.execute(
                text("SELECT id FROM science.raster_datasets ORDER BY created_at DESC LIMIT 1")
            )
        ).mappings().first()
        if ds_row is None:
            raise HTTPException(status_code=404, detail="No terrain dataset available")
        asset = (
            await conn.execute(
                text("""
                    SELECT object_ref FROM science.raster_assets
                    WHERE raster_dataset_id = :ds_id AND asset_role = 'ELEVATION'
                    LIMIT 1
                """),
                {"ds_id": ds_row["id"]},
            )
        ).mappings().first()

    if asset is None:
        raise HTTPException(status_code=404, detail="Elevation asset missing")
    try:
        elev_path = resolve_safe_asset_path(root, str(asset["object_ref"]))
    except UnsafeObjectRefError as exc:
        raise HTTPException(status_code=500, detail="Invalid raster reference") from exc
    if not elev_path.is_file():
        raise HTTPException(status_code=404, detail="Elevation asset missing on disk")

    return generate_contours_geojson(
        elevation_path=elev_path,
        storage_root=root,
        dataset_id=str(ds_row["id"]),
        interval_m=interval_m,
    )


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
