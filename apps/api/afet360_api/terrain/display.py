"""Bounded EPSG:3857 Terrarium DEM & thematic display tiles, elevation profile, and contours."""

from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path
from typing import Any, Literal

import numpy as np
import rasterio
from pyproj import CRS, Transformer
from rasterio.enums import Resampling
from rasterio.transform import Affine
from rasterio.warp import reproject

from .catalog import (
    ASPECT_NODATA,
    ELEVATION_NODATA,
    HILLSHADE_NODATA,
    SLOPE_NODATA,
    TARGET_SRID,
)
from .sampling import _sample_single_raster, resolve_safe_asset_path

DISPLAY_STYLE_VERSION = "terrain_display_v1"
MIN_TILE_ZOOM = 6
MAX_TILE_ZOOM = 13
TILE_SIZE = 256
MAX_PROFILE_SAMPLES = 200
MAX_PROFILE_DISTANCE_M = 300_000.0
WEB_MERCATOR_EXTENT = 20037508.342789244

DisplayLayer = Literal["dem-terrarium", "elevation", "slope", "aspect", "hillshade"]
VALID_DISPLAY_LAYERS: frozenset[str] = frozenset(
    {"dem-terrarium", "elevation", "slope", "aspect", "hillshade"}
)


def encode_png(image: np.ndarray[Any, Any]) -> bytes:
    """Encode an HxWx3 (RGB) or HxWx4 (RGBA) uint8 array as a lossless PNG."""
    if image.dtype != np.uint8 or image.ndim != 3 or image.shape[2] not in (3, 4):
        raise ValueError("Expected uint8 RGB or RGBA array.")
    height, width, channels = image.shape
    color_type = 2 if channels == 3 else 6

    raw_rows = bytearray()
    for r in range(height):
        raw_rows.append(0)  # Filter type 0 (None)
        raw_rows.extend(image[r].tobytes())
    compressed = zlib.compress(bytes(raw_rows), level=6)

    def _chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, color_type, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", compressed)
        + _chunk(b"IEND", b"")
    )


def encode_terrarium_rgb(
    elevation: np.ndarray[Any, Any], *, nodata: float = ELEVATION_NODATA
) -> np.ndarray[Any, Any]:
    """Encode elevation (meters) into MapLibre Terrarium RGB: h = R*256 + G + B/256 - 32768.

    NoData pixels outside the AOI are clamped to 0.0 m (R=128, G=0, B=0) as a flat mesh
    baseline so MapLibre 3D rendering does not produce artificial -9999 m cliffs.
    """
    z = elevation.astype(np.float64, copy=False)
    valid = np.isfinite(z) & (z != nodata)
    clean = np.where(valid, z, 0.0)
    shifted = np.clip(clean + 32768.0, 0.0, 65535.996)
    scaled = np.rint(shifted * 256.0).astype(np.uint32)
    rgb = np.empty((z.shape[0], z.shape[1], 3), dtype=np.uint8)
    rgb[:, :, 0] = ((scaled >> 16) & 0xFF).astype(np.uint8)
    rgb[:, :, 1] = ((scaled >> 8) & 0xFF).astype(np.uint8)
    rgb[:, :, 2] = (scaled & 0xFF).astype(np.uint8)
    return rgb


def decode_terrarium_rgb(rgb: np.ndarray[Any, Any]) -> np.ndarray[Any, Any]:
    """Decode Terrarium RGB uint8 array back to meters."""
    r = rgb[:, :, 0].astype(np.float64)
    g = rgb[:, :, 1].astype(np.float64)
    b = rgb[:, :, 2].astype(np.float64)
    return r * 256.0 + g + b / 256.0 - 32768.0


def _interpolate_ramp(
    values: np.ndarray[Any, Any],
    valid: np.ndarray[Any, Any],
    stops: list[tuple[float, tuple[int, int, int]]],
) -> np.ndarray[Any, Any]:
    h, w = values.shape
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    if not np.any(valid):
        return rgba
    xs = np.array([s[0] for s in stops], dtype=np.float64)
    rs = np.array([s[1][0] for s in stops], dtype=np.float64)
    gs = np.array([s[1][1] for s in stops], dtype=np.float64)
    bs = np.array([s[1][2] for s in stops], dtype=np.float64)
    v = np.clip(values[valid], xs[0], xs[-1])
    rgba[valid, 0] = np.rint(np.interp(v, xs, rs)).astype(np.uint8)
    rgba[valid, 1] = np.rint(np.interp(v, xs, gs)).astype(np.uint8)
    rgba[valid, 2] = np.rint(np.interp(v, xs, bs)).astype(np.uint8)
    rgba[valid, 3] = 255
    return rgba


ELEVATION_STOPS: list[tuple[float, tuple[int, int, int]]] = [
    (-5.0, (36, 118, 114)),
    (0.0, (56, 152, 128)),
    (250.0, (108, 180, 116)),
    (600.0, (186, 206, 114)),
    (1100.0, (232, 202, 116)),
    (1650.0, (214, 146, 88)),
    (2200.0, (176, 98, 78)),
    (2700.0, (146, 108, 118)),
    (3050.0, (238, 243, 247)),
]

SLOPE_STOPS: list[tuple[float, tuple[int, int, int]]] = [
    (0.0, (34, 84, 116)),
    (8.0, (46, 138, 152)),
    (16.0, (92, 184, 136)),
    (25.0, (228, 198, 92)),
    (38.0, (236, 132, 68)),
    (55.0, (198, 54, 58)),
    (75.0, (132, 24, 54)),
]

ASPECT_STOPS: list[tuple[float, tuple[int, int, int]]] = [
    (0.0, (59, 130, 246)),    # N
    (45.0, (6, 182, 212)),    # NE
    (90.0, (16, 185, 129)),   # E
    (135.0, (132, 204, 22)),  # SE
    (180.0, (234, 179, 8)),   # S
    (225.0, (249, 115, 22)),  # SW
    (270.0, (239, 68, 68)),   # W
    (315.0, (168, 85, 247)),  # NW
    (360.0, (59, 130, 246)),  # N (cyclic wrap)
]


def colorize_elevation(
    arr: np.ndarray[Any, Any], *, nodata: float = ELEVATION_NODATA
) -> np.ndarray[Any, Any]:
    valid = np.isfinite(arr) & (arr != nodata)
    return _interpolate_ramp(arr.astype(np.float64, copy=False), valid, ELEVATION_STOPS)


def colorize_slope(
    arr: np.ndarray[Any, Any], *, nodata: float = SLOPE_NODATA
) -> np.ndarray[Any, Any]:
    valid = np.isfinite(arr) & (arr != nodata)
    return _interpolate_ramp(arr.astype(np.float64, copy=False), valid, SLOPE_STOPS)


def colorize_aspect(
    aspect_arr: np.ndarray[Any, Any],
    elev_arr: np.ndarray[Any, Any] | None = None,
    *,
    aspect_nodata: float = ASPECT_NODATA,
    elev_nodata: float = ELEVATION_NODATA,
) -> np.ndarray[Any, Any]:
    """Colorize cyclic aspect [0, 360) and paint flat AOI pixels neutral slate (never North)."""
    valid_dir = np.isfinite(aspect_arr) & (aspect_arr != aspect_nodata)
    rgba = _interpolate_ramp(
        np.mod(aspect_arr.astype(np.float64, copy=False), 360.0), valid_dir, ASPECT_STOPS
    )
    if elev_arr is not None:
        valid_elev = np.isfinite(elev_arr) & (elev_arr != elev_nodata)
        flat = valid_elev & (~valid_dir)
        rgba[flat, 0] = 123
        rgba[flat, 1] = 138
        rgba[flat, 2] = 151
        rgba[flat, 3] = 185
    return rgba


def colorize_hillshade(
    arr: np.ndarray[Any, Any], *, nodata: int = HILLSHADE_NODATA
) -> np.ndarray[Any, Any]:
    h, w = arr.shape
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    valid = arr != nodata
    rgba[valid, 0] = arr[valid]
    rgba[valid, 1] = arr[valid]
    rgba[valid, 2] = arr[valid]
    rgba[valid, 3] = 255
    return rgba


def tile_bounds_mercator(z: int, x: int, y: int) -> tuple[float, float, float, float]:
    n = 2**z
    tile_span = (2.0 * WEB_MERCATOR_EXTENT) / n
    minx = -WEB_MERCATOR_EXTENT + x * tile_span
    maxx = minx + tile_span
    maxy = WEB_MERCATOR_EXTENT - y * tile_span
    miny = maxy - tile_span
    return minx, miny, maxx, maxy


def tile_bounds_wgs84(z: int, x: int, y: int) -> tuple[float, float, float, float]:
    n = 2.0**z
    west = x / n * 360.0 - 180.0
    east = (x + 1) / n * 360.0 - 180.0
    north = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * y / n))))
    south = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * (y + 1) / n))))
    return west, south, east, north


def tile_intersects_bounds(
    z: int, x: int, y: int, bounds_wgs84: tuple[float, float, float, float]
) -> bool:
    n = 2**z
    if not (0 <= x < n and 0 <= y < n):
        return False
    tw, ts, te, tn = tile_bounds_wgs84(z, x, y)
    bw, bs, be, bn = bounds_wgs84
    return not (te < bw or tw > be or tn < bs or ts > bn)


def _warp_cog_to_tile(
    cog_path: Path,
    z: int,
    x: int,
    y: int,
    *,
    resampling: Resampling,
    dst_dtype: Any,
    dst_nodata: float | int,
) -> np.ndarray[Any, Any]:
    minx, miny, maxx, maxy = tile_bounds_mercator(z, x, y)
    res_x = (maxx - minx) / TILE_SIZE
    res_y = (maxy - miny) / TILE_SIZE
    dst_transform = Affine(res_x, 0.0, minx, 0.0, -res_y, maxy)
    dst = np.full((TILE_SIZE, TILE_SIZE), dst_nodata, dtype=dst_dtype)
    with rasterio.open(cog_path) as src:
        reproject(
            source=rasterio.band(src, 1),
            destination=dst,
            src_transform=src.transform,
            src_crs=src.crs,
            src_nodata=src.nodata,
            dst_transform=dst_transform,
            dst_crs=CRS.from_epsg(3857),
            dst_nodata=dst_nodata,
            resampling=resampling,
        )
    return dst


def render_display_tile(
    *,
    layer: DisplayLayer,
    z: int,
    x: int,
    y: int,
    storage_root: Path,
    dataset_id: str,
    asset_paths: dict[str, Path],
) -> tuple[bytes, bool]:
    """Render (or serve from bounded disk cache) a lossless 256x256 PNG tile."""
    cache_rel = f"terrain/tiles/{dataset_id[:8]}/{DISPLAY_STYLE_VERSION}/{layer}/{z}/{x}/{y}.png"
    cache_path = resolve_safe_asset_path(storage_root, cache_rel)
    if cache_path.is_file() and cache_path.stat().st_size > 0:
        return cache_path.read_bytes(), True

    if layer == "dem-terrarium":
        arr = _warp_cog_to_tile(
            asset_paths["ELEVATION"],
            z,
            x,
            y,
            resampling=Resampling.bilinear,
            dst_dtype=np.float32,
            dst_nodata=ELEVATION_NODATA,
        )
        png = encode_png(encode_terrarium_rgb(arr, nodata=ELEVATION_NODATA))
    elif layer == "elevation":
        arr = _warp_cog_to_tile(
            asset_paths["ELEVATION"],
            z,
            x,
            y,
            resampling=Resampling.bilinear,
            dst_dtype=np.float32,
            dst_nodata=ELEVATION_NODATA,
        )
        png = encode_png(colorize_elevation(arr, nodata=ELEVATION_NODATA))
    elif layer == "slope":
        arr = _warp_cog_to_tile(
            asset_paths["SLOPE"],
            z,
            x,
            y,
            resampling=Resampling.bilinear,
            dst_dtype=np.float32,
            dst_nodata=SLOPE_NODATA,
        )
        png = encode_png(colorize_slope(arr, nodata=SLOPE_NODATA))
    elif layer == "aspect":
        asp = _warp_cog_to_tile(
            asset_paths["ASPECT"],
            z,
            x,
            y,
            resampling=Resampling.nearest,  # NEVER linearly interpolate aspect angles
            dst_dtype=np.float32,
            dst_nodata=ASPECT_NODATA,
        )
        elev = _warp_cog_to_tile(
            asset_paths["ELEVATION"],
            z,
            x,
            y,
            resampling=Resampling.nearest,
            dst_dtype=np.float32,
            dst_nodata=ELEVATION_NODATA,
        )
        png = encode_png(colorize_aspect(asp, elev))
    elif layer == "hillshade":
        hs = _warp_cog_to_tile(
            asset_paths["HILLSHADE"],
            z,
            x,
            y,
            resampling=Resampling.bilinear,
            dst_dtype=np.uint8,
            dst_nodata=HILLSHADE_NODATA,
        )
        png = encode_png(colorize_hillshade(hs))
    else:
        raise ValueError(f"Unsupported display layer: {layer}")

    cache_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = cache_path.with_suffix(".tmp.png")
    tmp_path.write_bytes(png)
    tmp_path.replace(cache_path)
    return png, False


def sample_elevation_profile(
    *,
    start_lon: float,
    start_lat: float,
    end_lon: float,
    end_lat: float,
    samples: int,
    elevation_path: Path,
    slope_path: Path,
    vertical_datum: str = "EGM2008",
) -> dict[str, Any]:
    """Sample a bounded straight-line elevation/slope transect in EPSG:32635."""
    if not (2 <= samples <= MAX_PROFILE_SAMPLES):
        raise ValueError(f"samples must be between 2 and {MAX_PROFILE_SAMPLES}")
    tf_to_utm = Transformer.from_crs(
        CRS.from_epsg(4326), CRS.from_epsg(TARGET_SRID), always_xy=True
    )
    tf_to_wgs = Transformer.from_crs(
        CRS.from_epsg(TARGET_SRID), CRS.from_epsg(4326), always_xy=True
    )
    x0, y0 = tf_to_utm.transform(start_lon, start_lat)
    x1, y1 = tf_to_utm.transform(end_lon, end_lat)
    total_dist = float(math.hypot(x1 - x0, y1 - y0))
    if total_dist > MAX_PROFILE_DISTANCE_M:
        raise ValueError(
            f"Profile transect {total_dist:.1f} m exceeds limit {MAX_PROFILE_DISTANCE_M:.0f} m"
        )

    points: list[dict[str, Any]] = []
    valid_elevs: list[float] = []
    for i in range(samples):
        frac = i / (samples - 1)
        px = x0 + (x1 - x0) * frac
        py = y0 + (y1 - y0) * frac
        lon, lat = tf_to_wgs.transform(px, py)
        e_status, elev = _sample_single_raster(
            elevation_path, px, py, default_nodata=ELEVATION_NODATA, method="bilinear"
        )
        _s_status, slope = _sample_single_raster(
            slope_path, px, py, default_nodata=SLOPE_NODATA, method="bilinear"
        )
        if elev is not None:
            valid_elevs.append(elev)
        points.append(
            {
                "index": i,
                "distance_m": round(total_dist * frac, 2),
                "longitude": round(float(lon), 6),
                "latitude": round(float(lat), 6),
                "elevation_m": elev,
                "slope_deg": slope,
                "status": e_status,
            }
        )

    return {
        "total_distance_m": round(total_dist, 2),
        "sample_count": samples,
        "valid_samples": len(valid_elevs),
        "min_elevation_m": round(min(valid_elevs), 3) if valid_elevs else None,
        "max_elevation_m": round(max(valid_elevs), 3) if valid_elevs else None,
        "elevation_gain_m": round(
            sum(
                max(0.0, valid_elevs[k] - valid_elevs[k - 1])
                for k in range(1, len(valid_elevs))
            ),
            2,
        )
        if len(valid_elevs) >= 2
        else None,
        "projected_crs": f"EPSG:{TARGET_SRID}",
        "vertical_datum": vertical_datum,
        "elevation_unit": "meters",
        "slope_unit": "degrees",
        "points": points,
    }


def generate_contours_geojson(
    *,
    elevation_path: Path,
    storage_root: Path,
    dataset_id: str,
    interval_m: int = 200,
) -> dict[str, Any]:
    """Generate (or load cached) real elevation contour LineStrings via marching squares."""
    if interval_m not in (100, 200, 250):
        raise ValueError("interval_m must be 100, 200, or 250")
    cache_rel = f"terrain/tiles/{dataset_id[:8]}/{DISPLAY_STYLE_VERSION}/contours_{interval_m}m.geojson"
    cache_path = resolve_safe_asset_path(storage_root, cache_rel)
    if cache_path.is_file() and cache_path.stat().st_size > 0:
        import json

        return json.loads(cache_path.read_text(encoding="utf-8"))  # type: ignore[no-any-return]

    with rasterio.open(elevation_path) as ds:
        # Read a downsampled ~300 m overview grid for compact, smooth web contours
        step = max(1, int(round(300.0 / max(abs(ds.transform.a), 1.0))))
        out_h = max(2, ds.height // step)
        out_w = max(2, ds.width // step)
        arr = ds.read(
            1, out_shape=(out_h, out_w), resampling=Resampling.average
        ).astype(np.float64)
        nodata = float(ds.nodata) if ds.nodata is not None else ELEVATION_NODATA
        scale_x = ds.width / out_w
        scale_y = ds.height / out_h
        tf = ds.transform @ Affine.scale(scale_x, scale_y)
        src_crs = ds.crs

    valid = np.isfinite(arr) & (arr != nodata)
    if not np.any(valid):
        return {"type": "FeatureCollection", "features": []}

    z_max = float(np.max(arr[valid]))
    levels = [lvl for lvl in range(interval_m, int(z_max) + 1, interval_m)]
    tf_wgs = Transformer.from_crs(src_crs, CRS.from_epsg(4326), always_xy=True)

    # Marching squares segment extraction per level (fast vectorized edge crossing)
    features: list[dict[str, Any]] = []
    v00 = valid[:-1, :-1]
    v10 = valid[:-1, 1:]
    v11 = valid[1:, 1:]
    v01 = valid[1:, :-1]
    cell_valid = v00 & v10 & v11 & v01

    z00 = arr[:-1, :-1]
    z10 = arr[:-1, 1:]
    z11 = arr[1:, 1:]
    z01 = arr[1:, :-1]

    for lvl in levels:
        b0 = z00 >= lvl
        b1 = z10 >= lvl
        b2 = z11 >= lvl
        b3 = z01 >= lvl
        code = (
            b0.astype(np.uint8)
            | (b1.astype(np.uint8) << 1)
            | (b2.astype(np.uint8) << 2)
            | (b3.astype(np.uint8) << 3)
        )
        active = cell_valid & (code != 0) & (code != 15)
        rows, cols = np.nonzero(active)
        if rows.size == 0:
            continue

        segs: list[list[list[float]]] = []
        for r, c in zip(rows.tolist(), cols.tolist(), strict=True):
            cval = int(code[r, c])
            vals = (float(z00[r, c]), float(z10[r, c]), float(z11[r, c]), float(z01[r, c]))
            pts: list[tuple[float, float]] = []

            def _interp(va: float, vb: float) -> float:
                denom = vb - va
                return 0.5 if abs(denom) < 1e-9 else max(0.0, min(1.0, (lvl - va) / denom))

            # Edges: 0=top(0-1), 1=right(1-2), 2=bottom(3-2), 3=left(0-3)
            if (vals[0] >= lvl) != (vals[1] >= lvl):
                t = _interp(vals[0], vals[1])
                pts.append((c + 0.5 + t, r + 0.5))
            if (vals[1] >= lvl) != (vals[2] >= lvl):
                t = _interp(vals[1], vals[2])
                pts.append((c + 1.5, r + 0.5 + t))
            if (vals[3] >= lvl) != (vals[2] >= lvl):
                t = _interp(vals[3], vals[2])
                pts.append((c + 0.5 + t, r + 1.5))
            if (vals[0] >= lvl) != (vals[3] >= lvl):
                t = _interp(vals[0], vals[3])
                pts.append((c + 0.5, r + 0.5 + t))

            if len(pts) >= 2:
                pairs = [(pts[0], pts[1])] if len(pts) < 4 else [(pts[0], pts[1]), (pts[2], pts[3])]
                for p_a, p_b in pairs:
                    xa, ya = tf @ p_a
                    xb, yb = tf @ p_b
                    la, pha = tf_wgs.transform(xa, ya)
                    lb, phb = tf_wgs.transform(xb, yb)
                    segs.append(
                        [
                            [round(float(la), 5), round(float(pha), 5)],
                            [round(float(lb), 5), round(float(phb), 5)],
                        ]
                    )
            if cval == 0:
                continue

        if segs:
            features.append(
                {
                    "type": "Feature",
                    "id": f"contour-{lvl}",
                    "properties": {
                        "elevation_m": lvl,
                        "interval_m": interval_m,
                        "major": lvl % (interval_m * 2) == 0,
                    },
                    "geometry": {"type": "MultiLineString", "coordinates": segs},
                }
            )

    fc = {
        "type": "FeatureCollection",
        "properties": {
            "interval_m": interval_m,
            "vertical_datum": "EGM2008",
            "source_resolution_m": round(30.0 * step, 1),
            "note": "Derived display contours from Muğla 30 m DSM COG; simplified for interactive rendering.",
        },
        "features": features,
    }
    import json

    cache_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = cache_path.with_suffix(".tmp.geojson")
    tmp_path.write_text(json.dumps(fc, separators=(",", ":")), encoding="utf-8")
    tmp_path.replace(cache_path)
    return fc
