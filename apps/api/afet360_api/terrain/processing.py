"""Scientific raster validation, mosaic, EPSG:32635 reprojection, terrain derivatives, and COG."""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
from pyproj import CRS, Transformer
from rasterio.enums import Resampling
from rasterio.features import geometry_mask
from rasterio.merge import merge as rio_merge
from rasterio.transform import Affine
from rasterio.warp import calculate_default_transform, reproject
from rasterio.windows import Window
from shapely.geometry import mapping  # type: ignore[import-untyped]
from shapely.geometry.base import BaseGeometry  # type: ignore[import-untyped]
from shapely.ops import transform as shp_transform  # type: ignore[import-untyped]

from .catalog import (
    ASPECT_NODATA,
    ELEVATION_NODATA,
    FLAT_SLOPE_THRESHOLD_DEG,
    HILLSHADE_NODATA,
    SLOPE_NODATA,
    TARGET_HORIZONTAL_CRS,
    TARGET_PIXEL_SIZE_M,
    TARGET_SRID,
)


class TerrainProcessingError(RuntimeError):
    """Raised when raster validation, CRS checks, or derivative processing fails."""


@dataclass(frozen=True)
class RasterMetadata:
    path: Path
    file_size_bytes: int
    file_sha256: str
    content_sha256: str
    driver: str
    band_count: int
    width: int
    height: int
    dtype: str
    crs: str
    transform: tuple[float, float, float, float, float, float]
    pixel_size_x: float
    pixel_size_y: float
    bounds: tuple[float, float, float, float]
    bounds_wgs84: tuple[float, float, float, float]
    nodata: float | None
    valid_pixel_count: int
    total_pixel_count: int
    valid_pixel_fraction: float
    nan_count: int
    inf_count: int
    is_tiled: bool
    block_shapes: tuple[tuple[int, int], ...]
    compression: str | None
    overviews: tuple[int, ...]
    vertical_datum: str | None
    tags: dict[str, str]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def compute_content_sha256(
    array: np.ndarray[Any, Any],
    transform: Affine,
    crs_str: str,
    nodata: float | None,
) -> str:
    """Deterministic scientific content hash independent of TIFF container bytes."""
    h = hashlib.sha256()
    header = (
        f"crs={crs_str}|dtype={array.dtype.str}|shape={array.shape}|"
        f"transform={tuple(round(float(v), 9) for v in transform[:6])}|nodata={nodata}"
    )
    h.update(header.encode("utf-8"))
    arr = np.ascontiguousarray(array)
    h.update(arr.tobytes())
    return h.hexdigest()


def _bounds_to_wgs84(
    bounds: tuple[float, float, float, float], src_crs: CRS
) -> tuple[float, float, float, float]:
    if src_crs.to_epsg() == 4326:
        return tuple(round(float(v), 7) for v in bounds)  # type: ignore[return-value]
    tf = Transformer.from_crs(src_crs, CRS.from_epsg(4326), always_xy=True)
    left, bottom, right, top = bounds
    xs = [left, right, right, left]
    ys = [bottom, bottom, top, top]
    lons, lats = tf.transform(xs, ys)
    return (
        round(float(min(lons)), 7),
        round(float(min(lats)), 7),
        round(float(max(lons)), 7),
        round(float(max(lats)), 7),
    )


def validate_raster_file(
    path: Path,
    *,
    expected_crs: str | None = None,
    vertical_datum_fallback: str | None = None,
) -> RasterMetadata:
    if not path.is_file() or path.stat().st_size == 0:
        raise TerrainProcessingError(f"Raster file missing or empty: {path}")
    file_size = path.stat().st_size
    file_digest = sha256_file(path)
    try:
        with rasterio.open(path) as ds:
            if ds.crs is None:
                raise TerrainProcessingError(f"Raster has no CRS: {path}")
            pyproj_crs = CRS.from_user_input(ds.crs)
            epsg = pyproj_crs.to_epsg()
            crs_str = f"EPSG:{epsg}" if epsg else pyproj_crs.to_string()
            if expected_crs and crs_str != expected_crs:
                raise TerrainProcessingError(
                    f"CRS mismatch for {path.name}: got {crs_str}, expected {expected_crs}"
                )
            if ds.count < 1 or ds.width <= 0 or ds.height <= 0:
                raise TerrainProcessingError(f"Invalid raster dimensions for {path.name}")
            data = ds.read(1)
            nodata = float(ds.nodata) if ds.nodata is not None else None
            total = int(data.size)
            if np.issubdtype(data.dtype, np.floating):
                nan_count = int(np.isnan(data).sum())
                inf_count = int(np.isinf(data).sum())
                valid_mask = np.isfinite(data)
                if nodata is not None and not math.isnan(nodata):
                    valid_mask &= data != nodata
            else:
                nan_count = 0
                inf_count = 0
                valid_mask = np.ones(data.shape, dtype=bool)
                if nodata is not None:
                    valid_mask &= data != nodata
            valid_count = int(valid_mask.sum())
            tags = {str(k): str(v) for k, v in ds.tags().items()}
            vdatum = tags.get("VERTICAL_DATUM") or vertical_datum_fallback
            content_digest = compute_content_sha256(data, ds.transform, crs_str, nodata)
            bounds = (
                float(ds.bounds.left),
                float(ds.bounds.bottom),
                float(ds.bounds.right),
                float(ds.bounds.top),
            )
            bounds_wgs84 = _bounds_to_wgs84(bounds, pyproj_crs)
            return RasterMetadata(
                path=path,
                file_size_bytes=file_size,
                file_sha256=file_digest,
                content_sha256=content_digest,
                driver=str(ds.driver),
                band_count=int(ds.count),
                width=int(ds.width),
                height=int(ds.height),
                dtype=str(ds.dtypes[0]),
                crs=crs_str,
                transform=tuple(float(v) for v in ds.transform[:6]),  # type: ignore[arg-type]
                pixel_size_x=abs(float(ds.transform.a)),
                pixel_size_y=abs(float(ds.transform.e)),
                bounds=bounds,
                bounds_wgs84=bounds_wgs84,
                nodata=nodata,
                valid_pixel_count=valid_count,
                total_pixel_count=total,
                valid_pixel_fraction=(valid_count / total) if total > 0 else 0.0,
                nan_count=nan_count,
                inf_count=inf_count,
                is_tiled=bool(ds.profile.get("tiled", False)),
                block_shapes=tuple((int(h), int(w)) for h, w in ds.block_shapes),
                compression=str(ds.compression.value) if ds.compression else None,
                overviews=tuple(int(o) for o in ds.overviews(1)),
                vertical_datum=vdatum,
                tags=tags,
            )
    except TerrainProcessingError:
        raise
    except Exception as exc:
        raise TerrainProcessingError(f"Failed to read raster {path.name}: {exc}") from exc


def build_mosaic(
    tile_paths: list[Path],
    output_path: Path,
    *,
    vertical_datum: str = "EGM2008",
    nodata: float = ELEVATION_NODATA,
) -> RasterMetadata:
    if not tile_paths:
        raise TerrainProcessingError("Cannot build mosaic from an empty tile list.")
    datasets = []
    try:
        ref_crs = None
        for p in tile_paths:
            ds = rasterio.open(p)
            datasets.append(ds)
            if ds.crs is None:
                raise TerrainProcessingError(f"Tile missing CRS: {p.name}")
            if ref_crs is None:
                ref_crs = ds.crs
            elif ds.crs != ref_crs:
                raise TerrainProcessingError(
                    f"Tile CRS mismatch in mosaic: {p.name} ({ds.crs} != {ref_crs})"
                )

        mosaic_arr, out_transform = rio_merge(datasets, nodata=nodata)
        arr = mosaic_arr[0].astype(np.float32, copy=False)
        # Convert any NaN from source into explicit float32 nodata; preserve valid 0.0 and negatives
        arr = np.where(np.isfinite(arr), arr, np.float32(nodata))

        profile = {
            "driver": "GTiff",
            "height": int(arr.shape[0]),
            "width": int(arr.shape[1]),
            "count": 1,
            "dtype": "float32",
            "crs": ref_crs,
            "transform": out_transform,
            "nodata": nodata,
            "tiled": True,
            "blockxsize": 256,
            "blockysize": 256,
            "compress": "deflate",
        }
        output_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = output_path.with_suffix(".tmp.tif")
        with rasterio.open(tmp_path, "w", **profile) as dst:
            dst.write(arr, 1)
            dst.update_tags(
                VERTICAL_DATUM=vertical_datum,
                SOURCE_TILE_COUNT=str(len(tile_paths)),
            )
        tmp_path.replace(output_path)
    finally:
        for ds in datasets:
            ds.close()
    return validate_raster_file(output_path, vertical_datum_fallback=vertical_datum)


def project_geometry(geom_wgs84: BaseGeometry, target_srid: int = TARGET_SRID) -> BaseGeometry:
    tf = Transformer.from_crs(
        CRS.from_epsg(4326), CRS.from_epsg(target_srid), always_xy=True
    )
    return shp_transform(tf.transform, geom_wgs84)


def reproject_to_metric_grid(
    src_path: Path,
    dst_path: Path,
    *,
    aoi_projected: BaseGeometry | None = None,
    target_srid: int = TARGET_SRID,
    pixel_size_m: float = TARGET_PIXEL_SIZE_M,
    buffer_pixels: int = 4,
    resampling: str = "bilinear",
    nodata: float = ELEVATION_NODATA,
    vertical_datum: str = "EGM2008",
) -> RasterMetadata:
    """Reproject DEM onto a deterministic EPSG:32635 pixel grid aligned to multiples of pixel_size_m."""
    resampling_map = {
        "bilinear": Resampling.bilinear,
        "nearest": Resampling.nearest,
        "cubic": Resampling.cubic,
    }
    if resampling not in resampling_map:
        raise TerrainProcessingError(f"Unsupported resampling method: {resampling}")

    dst_crs = CRS.from_epsg(target_srid)
    with rasterio.open(src_path) as src:
        if src.crs is None:
            raise TerrainProcessingError(f"Source raster missing CRS: {src_path}")
        if aoi_projected is not None:
            minx, miny, maxx, maxy = aoi_projected.bounds
            pad = buffer_pixels * pixel_size_m
            aligned_minx = math.floor((minx - pad) / pixel_size_m) * pixel_size_m
            aligned_miny = math.floor((miny - pad) / pixel_size_m) * pixel_size_m
            aligned_maxx = math.ceil((maxx + pad) / pixel_size_m) * pixel_size_m
            aligned_maxy = math.ceil((maxy + pad) / pixel_size_m) * pixel_size_m
            width = int(round((aligned_maxx - aligned_minx) / pixel_size_m))
            height = int(round((aligned_maxy - aligned_miny) / pixel_size_m))
            dst_transform = Affine(pixel_size_m, 0.0, aligned_minx, 0.0, -pixel_size_m, aligned_maxy)
        else:
            raw_tf, raw_w, raw_h = calculate_default_transform(
                src.crs, dst_crs, src.width, src.height, *src.bounds, resolution=pixel_size_m
            )
            aligned_minx = math.floor(raw_tf.c / pixel_size_m) * pixel_size_m
            aligned_maxy = math.ceil(raw_tf.f / pixel_size_m) * pixel_size_m
            width = int(raw_w)
            height = int(raw_h)
            dst_transform = Affine(pixel_size_m, 0.0, aligned_minx, 0.0, -pixel_size_m, aligned_maxy)

        if width <= 0 or height <= 0:
            raise TerrainProcessingError("Reprojected raster has non-positive dimensions.")

        dst_arr = np.full((height, width), np.float32(nodata), dtype=np.float32)
        reproject(
            source=rasterio.band(src, 1),
            destination=dst_arr,
            src_transform=src.transform,
            src_crs=src.crs,
            src_nodata=src.nodata,
            dst_transform=dst_transform,
            dst_crs=dst_crs,
            dst_nodata=nodata,
            resampling=resampling_map[resampling],
        )
        dst_arr = np.where(np.isfinite(dst_arr), dst_arr, np.float32(nodata))

    profile = {
        "driver": "GTiff",
        "height": height,
        "width": width,
        "count": 1,
        "dtype": "float32",
        "crs": dst_crs,
        "transform": dst_transform,
        "nodata": nodata,
        "tiled": True,
        "blockxsize": 256,
        "blockysize": 256,
        "compress": "deflate",
    }
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = dst_path.with_suffix(".tmp.tif")
    with rasterio.open(tmp_path, "w", **profile) as dst:
        dst.write(dst_arr, 1)
        dst.update_tags(
            VERTICAL_DATUM=vertical_datum,
            RESAMPLING=resampling,
            HORIZONTAL_CRS=f"EPSG:{target_srid}",
        )
    tmp_path.replace(dst_path)
    return validate_raster_file(
        dst_path, expected_crs=f"EPSG:{target_srid}", vertical_datum_fallback=vertical_datum
    )


def slope_degrees_to_percent(slope_deg: float) -> float:
    return float(100.0 * math.tan(math.radians(slope_deg)))


def compute_slope_aspect_horn(
    elevation: np.ndarray[Any, Any],
    *,
    nodata: float = ELEVATION_NODATA,
    pixel_size_x: float = TARGET_PIXEL_SIZE_M,
    pixel_size_y: float = TARGET_PIXEL_SIZE_M,
    flat_slope_deg: float = FLAT_SLOPE_THRESHOLD_DEG,
) -> tuple[np.ndarray[Any, Any], np.ndarray[Any, Any], np.ndarray[Any, Any]]:
    """Compute Horn (1981) 3x3 slope (degrees), grid-north aspect [0, 360), and flat mask.

    Any pixel with a NoData/non-finite neighbor in its 3x3 kernel or on the 1-pixel outer border
    yields SLOPE_NODATA / ASPECT_NODATA. Flat pixels (slope < flat_slope_deg) yield valid slope
    and ASPECT_NODATA with flat_mask=True (never labeled 0/North).
    """
    z = elevation.astype(np.float64, copy=False)
    h, w = z.shape
    slope_out = np.full((h, w), np.float32(SLOPE_NODATA), dtype=np.float32)
    aspect_out = np.full((h, w), np.float32(ASPECT_NODATA), dtype=np.float32)
    flat_mask = np.zeros((h, w), dtype=bool)
    if h < 3 or w < 3:
        return slope_out, aspect_out, flat_mask

    valid = np.isfinite(z) & (z != nodata)

    a = z[:-2, :-2]
    b = z[:-2, 1:-1]
    c = z[:-2, 2:]
    d = z[1:-1, :-2]
    f = z[1:-1, 2:]
    g = z[2:, :-2]
    hv = z[2:, 1:-1]
    iv = z[2:, 2:]

    neigh_valid = (
        valid[:-2, :-2]
        & valid[:-2, 1:-1]
        & valid[:-2, 2:]
        & valid[1:-1, :-2]
        & valid[1:-1, 1:-1]
        & valid[1:-1, 2:]
        & valid[2:, :-2]
        & valid[2:, 1:-1]
        & valid[2:, 2:]
    )

    dz_dx = ((c + 2.0 * f + iv) - (a + 2.0 * d + g)) / (8.0 * pixel_size_x)
    dz_dy = ((a + 2.0 * b + c) - (g + 2.0 * hv + iv)) / (8.0 * pixel_size_y)

    grad = np.hypot(dz_dx, dz_dy)
    slope_deg = np.degrees(np.arctan(grad))

    inner_slope = np.where(neigh_valid, slope_deg, SLOPE_NODATA).astype(np.float32)
    slope_out[1:-1, 1:-1] = inner_slope

    is_flat = neigh_valid & (slope_deg < flat_slope_deg)
    flat_mask[1:-1, 1:-1] = is_flat

    # Downslope vector is (-dz_dx, -dz_dy) in (East, North) coordinates.
    # Clockwise azimuth from grid North: atan2(east, north) % 360.
    raw_aspect = np.degrees(np.arctan2(-dz_dx, -dz_dy)) % 360.0
    raw_aspect = np.where(raw_aspect >= 360.0 - 1e-6, 0.0, raw_aspect)
    has_dir = neigh_valid & (~is_flat)
    inner_aspect = np.where(has_dir, raw_aspect, ASPECT_NODATA).astype(np.float32)
    aspect_out[1:-1, 1:-1] = inner_aspect

    return slope_out, aspect_out, flat_mask


def compute_slope_aspect_windowed(
    elevation: np.ndarray[Any, Any],
    *,
    nodata: float = ELEVATION_NODATA,
    pixel_size_x: float = TARGET_PIXEL_SIZE_M,
    pixel_size_y: float = TARGET_PIXEL_SIZE_M,
    flat_slope_deg: float = FLAT_SLOPE_THRESHOLD_DEG,
    block_size: int = 512,
) -> tuple[np.ndarray[Any, Any], np.ndarray[Any, Any], np.ndarray[Any, Any]]:
    """Windowed Horn slope/aspect with 1-pixel halo; mathematically identical to full-array."""
    h, w = elevation.shape
    slope_out = np.full((h, w), np.float32(SLOPE_NODATA), dtype=np.float32)
    aspect_out = np.full((h, w), np.float32(ASPECT_NODATA), dtype=np.float32)
    flat_out = np.zeros((h, w), dtype=bool)

    for r0 in range(0, h, block_size):
        r1 = min(r0 + block_size, h)
        hr0 = max(r0 - 1, 0)
        hr1 = min(r1 + 1, h)
        for c0 in range(0, w, block_size):
            c1 = min(c0 + block_size, w)
            hc0 = max(c0 - 1, 0)
            hc1 = min(c1 + 1, w)
            sub_s, sub_a, sub_f = compute_slope_aspect_horn(
                elevation[hr0:hr1, hc0:hc1],
                nodata=nodata,
                pixel_size_x=pixel_size_x,
                pixel_size_y=pixel_size_y,
                flat_slope_deg=flat_slope_deg,
            )
            dr0 = r0 - hr0
            dc0 = c0 - hc0
            dr1 = dr0 + (r1 - r0)
            dc1 = dc0 + (c1 - c0)
            slope_out[r0:r1, c0:c1] = sub_s[dr0:dr1, dc0:dc1]
            aspect_out[r0:r1, c0:c1] = sub_a[dr0:dr1, dc0:dc1]
            flat_out[r0:r1, c0:c1] = sub_f[dr0:dr1, dc0:dc1]

    return slope_out, aspect_out, flat_out


def compute_hillshade(
    elevation: np.ndarray[Any, Any],
    *,
    nodata: float = ELEVATION_NODATA,
    pixel_size_x: float = TARGET_PIXEL_SIZE_M,
    pixel_size_y: float = TARGET_PIXEL_SIZE_M,
    azimuth_deg: float = 315.0,
    altitude_deg: float = 45.0,
    z_factor: float = 1.0,
) -> np.ndarray[Any, Any]:
    """Compute Horn hillshade scaled to uint8 [1..255], reserving 0 exclusively for NoData."""
    z = elevation.astype(np.float64, copy=False)
    h, w = z.shape
    out = np.full((h, w), np.uint8(HILLSHADE_NODATA), dtype=np.uint8)
    if h < 3 or w < 3:
        return out

    valid = np.isfinite(z) & (z != nodata)
    a = z[:-2, :-2]
    b = z[:-2, 1:-1]
    c = z[:-2, 2:]
    d = z[1:-1, :-2]
    f = z[1:-1, 2:]
    g = z[2:, :-2]
    hv = z[2:, 1:-1]
    iv = z[2:, 2:]

    neigh_valid = (
        valid[:-2, :-2]
        & valid[:-2, 1:-1]
        & valid[:-2, 2:]
        & valid[1:-1, :-2]
        & valid[1:-1, 1:-1]
        & valid[1:-1, 2:]
        & valid[2:, :-2]
        & valid[2:, 1:-1]
        & valid[2:, 2:]
    )

    dz_dx = z_factor * ((c + 2.0 * f + iv) - (a + 2.0 * d + g)) / (8.0 * pixel_size_x)
    dz_dy = z_factor * ((a + 2.0 * b + c) - (g + 2.0 * hv + iv)) / (8.0 * pixel_size_y)

    slope_rad = np.arctan(np.hypot(dz_dx, dz_dy))
    aspect_rad = np.arctan2(-dz_dx, -dz_dy)
    zenith_rad = math.radians(90.0 - altitude_deg)
    az_rad = math.radians(azimuth_deg)

    shaded = (
        math.cos(zenith_rad) * np.cos(slope_rad)
        + math.sin(zenith_rad) * np.sin(slope_rad) * np.cos(az_rad - aspect_rad)
    )
    scaled = np.rint(np.clip(shaded, 0.0, 1.0) * 254.0).astype(np.uint8) + np.uint8(1)
    out[1:-1, 1:-1] = np.where(neigh_valid, scaled, np.uint8(HILLSHADE_NODATA))
    return out


def apply_aoi_mask(
    array: np.ndarray[Any, Any],
    transform: Affine,
    aoi_projected: BaseGeometry,
    *,
    nodata: float | int,
    all_touched: bool = False,
) -> np.ndarray[Any, Any]:
    """Mask pixels outside AOI (PIXEL_CENTER_IN_CLIPPED when all_touched=False)."""
    outside = geometry_mask(
        [mapping(aoi_projected)],
        out_shape=array.shape,
        transform=transform,
        invert=False,
        all_touched=all_touched,
    )
    masked = array.copy()
    masked[outside] = nodata
    return masked


def write_cog(
    array: np.ndarray[Any, Any],
    *,
    output_path: Path,
    crs: str | CRS,
    transform: Affine,
    nodata: float | int,
    overview_resampling: str = "average",
    tags: dict[str, str] | None = None,
) -> RasterMetadata:
    """Write a validated Cloud Optimized GeoTIFF (tiled, DEFLATE lossless, overviews)."""
    resampling_map = {
        "average": Resampling.average,
        "nearest": Resampling.nearest,
        "bilinear": Resampling.bilinear,
    }
    if overview_resampling not in resampling_map:
        raise TerrainProcessingError(f"Unsupported overview resampling: {overview_resampling}")

    h, w = array.shape
    output_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = output_path.with_suffix(".tmp.cog.tif")

    # Use GDAL's native COG driver (built into GDAL 3.12 bundled with rasterio 1.5.2)
    profile: dict[str, Any] = {
        "driver": "COG",
        "height": int(h),
        "width": int(w),
        "count": 1,
        "dtype": str(array.dtype),
        "crs": crs,
        "transform": transform,
        "nodata": nodata,
        "compress": "DEFLATE",
        "blocksize": 256,
        "overview_resampling": overview_resampling.upper(),
        "overviews": "AUTO",
    }
    if np.issubdtype(array.dtype, np.floating):
        profile["predictor"] = "YES"

    with rasterio.open(tmp_path, "w", **profile) as dst:
        dst.write(array, 1)
        if tags:
            dst.update_tags(**tags)

    tmp_path.replace(output_path)
    return validate_raster_file(
        output_path,
        vertical_datum_fallback=(tags or {}).get("VERTICAL_DATUM"),
    )


def validate_cog(path: Path) -> tuple[bool, list[str]]:
    """Perform structural Cloud Optimized GeoTIFF validation."""
    issues: list[str] = []
    if not path.is_file() or path.stat().st_size == 0:
        return False, ["File missing or empty"]
    try:
        with rasterio.open(path) as ds:
            if ds.driver != "GTiff":
                issues.append(f"Unexpected driver: {ds.driver}")
            if not ds.profile.get("tiled", False):
                issues.append("GeoTIFF is not internally tiled")
            if ds.compression is None:
                issues.append("GeoTIFF has no compression")
            if ds.crs is None:
                issues.append("GeoTIFF missing CRS")
            structure = ds.tags(ns="IMAGE_STRUCTURE")
            if structure.get("LAYOUT") != "COG":
                issues.append(f"IMAGE_STRUCTURE LAYOUT is not COG: {structure.get('LAYOUT')}")
            if max(ds.width, ds.height) > 512 and not ds.overviews(1):
                issues.append("Large COG is missing internal overviews")
            # Sample a small top-left window to confirm readable data blocks
            sample = ds.read(1, window=Window(0, 0, min(ds.width, 64), min(ds.height, 64)))
            if np.issubdtype(sample.dtype, np.floating) and np.isinf(sample).any():
                issues.append("Raster contains infinite values")
    except Exception as exc:
        issues.append(f"Failed to open/validate COG: {exc}")
    return len(issues) == 0, issues


def derive_mugla_terrain_rasters(
    *,
    mosaic_path: Path,
    aoi_wgs84: BaseGeometry,
    output_dir: Path,
    temp_dir: Path,
    target_srid: int = TARGET_SRID,
    pixel_size_m: float = TARGET_PIXEL_SIZE_M,
    vertical_datum: str = "EGM2008",
    source_label: str = "COP-DEM_GLO-30-DGED",
) -> dict[str, RasterMetadata]:
    """Run full buffered EPSG:32635 reprojection, Horn derivatives, AOI masking, and COG export."""
    output_dir.mkdir(parents=True, exist_ok=True)
    temp_dir.mkdir(parents=True, exist_ok=True)
    aoi_proj = project_geometry(aoi_wgs84, target_srid=target_srid)

    buffered_path = temp_dir / "elevation_buffered_32635.tif"
    reproject_to_metric_grid(
        mosaic_path,
        buffered_path,
        aoi_projected=aoi_proj,
        target_srid=target_srid,
        pixel_size_m=pixel_size_m,
        buffer_pixels=4,
        resampling="bilinear",
        nodata=ELEVATION_NODATA,
        vertical_datum=vertical_datum,
    )

    with rasterio.open(buffered_path) as ds:
        elev_buf = ds.read(1)
        tf = ds.transform
        px = abs(float(tf.a))
        py = abs(float(tf.e))

    # Compute derivatives on buffered raster BEFORE AOI masking (no artificial boundary cliffs!)
    slope_buf, aspect_buf, _flat_mask = compute_slope_aspect_windowed(
        elev_buf,
        nodata=ELEVATION_NODATA,
        pixel_size_x=px,
        pixel_size_y=py,
        flat_slope_deg=FLAT_SLOPE_THRESHOLD_DEG,
        block_size=512,
    )
    hillshade_buf = compute_hillshade(
        elev_buf,
        nodata=ELEVATION_NODATA,
        pixel_size_x=px,
        pixel_size_y=py,
        azimuth_deg=315.0,
        altitude_deg=45.0,
        z_factor=1.0,
    )

    # Apply AOI mask (PIXEL_CENTER_IN_CLIPPED) after derivative computation
    elev_masked = apply_aoi_mask(elev_buf, tf, aoi_proj, nodata=ELEVATION_NODATA, all_touched=False)
    slope_masked = apply_aoi_mask(slope_buf, tf, aoi_proj, nodata=SLOPE_NODATA, all_touched=False)
    aspect_masked = apply_aoi_mask(aspect_buf, tf, aoi_proj, nodata=ASPECT_NODATA, all_touched=False)
    hillshade_masked = apply_aoi_mask(
        hillshade_buf, tf, aoi_proj, nodata=HILLSHADE_NODATA, all_touched=False
    )

    common_tags = {
        "SOURCE_PRODUCT": source_label,
        "HORIZONTAL_CRS": f"EPSG:{target_srid}",
        "VERTICAL_DATUM": vertical_datum,
        "MASK_POLICY": "PIXEL_CENTER_IN_CLIPPED",
    }

    crs_str = TARGET_HORIZONTAL_CRS if target_srid == TARGET_SRID else f"EPSG:{target_srid}"
    elev_meta = write_cog(
        elev_masked,
        output_path=output_dir / "elevation.cog.tif",
        crs=crs_str,
        transform=tf,
        nodata=ELEVATION_NODATA,
        overview_resampling="average",
        tags={**common_tags, "LAYER": "ELEVATION", "UNIT": "meters"},
    )
    slope_meta = write_cog(
        slope_masked,
        output_path=output_dir / "slope.cog.tif",
        crs=crs_str,
        transform=tf,
        nodata=SLOPE_NODATA,
        overview_resampling="average",
        tags={**common_tags, "LAYER": "SLOPE", "UNIT": "degrees", "ALGORITHM": "HORN_1981"},
    )
    aspect_meta = write_cog(
        aspect_masked,
        output_path=output_dir / "aspect.cog.tif",
        crs=crs_str,
        transform=tf,
        nodata=ASPECT_NODATA,
        overview_resampling="nearest",  # NEVER linearly average aspect angles!
        tags={
            **common_tags,
            "LAYER": "ASPECT",
            "UNIT": "degrees_grid_north_cw",
            "ALGORITHM": "HORN_1981",
            "FLAT_THRESHOLD_DEG": str(FLAT_SLOPE_THRESHOLD_DEG),
        },
    )
    hillshade_meta = write_cog(
        hillshade_masked,
        output_path=output_dir / "hillshade.cog.tif",
        crs=crs_str,
        transform=tf,
        nodata=HILLSHADE_NODATA,
        overview_resampling="average",
        tags={
            **common_tags,
            "LAYER": "HILLSHADE",
            "UNIT": "uint8_1_255",
            "AZIMUTH_DEG": "315.0",
            "ALTITUDE_DEG": "45.0",
            "Z_FACTOR": "1.0",
        },
    )
    return {
        "ELEVATION": elev_meta,
        "SLOPE": slope_meta,
        "ASPECT": aspect_meta,
        "HILLSHADE": hillshade_meta,
    }
