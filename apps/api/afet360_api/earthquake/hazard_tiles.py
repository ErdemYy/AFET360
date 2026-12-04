"""EQ-BE4 MapLibre Numerical Seismic Hazard Tile Renderer (EPSG:3857 Display PNG).

Strict scientific and security guarantees:
- Display-only Web Mercator (EPSG:3857) rendering of persisted native 0.1 deg WGS84
  ESHM20 Cloud-Optimized GeoTIFFs (COGs).
- Preserves native 0.1 deg scientific resolution via Resampling.nearest (never fabricates
  sub-grid physical precision).
- NoData cells are rendered 100% transparent RGBA(0,0,0,0) — NEVER filled with low-hazard colour.
- Strict zoom bounds (4..11), strict z/x/y coordinate validation, path-traversal protection
  against allowed hazard root, bounded PNG payload size.
- Reference-rock PSHA only (Vs30=800 m/s); NOT observed shaking, NOT building risk, NOT early warning.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.transform import from_bounds
from rasterio.warp import reproject

from afet360_api.earthquake.eshm20 import (
    SPATIAL_INTERPRETATION_DISCLAIMER,
    SourceAccessError,
)
from afet360_api.terrain.display import WEB_MERCATOR_EXTENT, encode_png

HAZARD_TILE_MIN_ZOOM = 4
HAZARD_TILE_MAX_ZOOM = 11
HAZARD_TILE_SIZE = 256
HAZARD_TILE_MAX_BYTES = 256 * 1024  # 256 KiB hard ceiling per PNG tile

# Perceptually uniform sequential scientific colour stops (t in [0, 1] -> RGB)
# Dark indigo -> violet -> magenta -> amber -> bright yellow (plasma-inspired, colourblind-friendly)
_COLOR_STOPS: tuple[tuple[float, tuple[int, int, int]], ...] = (
    (0.00, (24, 18, 86)),
    (0.25, (106, 23, 148)),
    (0.50, (186, 54, 122)),
    (0.75, (241, 129, 52)),
    (1.00, (252, 235, 92)),
)


def validate_tile_xyz(z: int, x: int, y: int, *, min_z: int = HAZARD_TILE_MIN_ZOOM, max_z: int = HAZARD_TILE_MAX_ZOOM) -> None:
    if not (min_z <= z <= max_z):
        raise ValueError(f"Zoom z={z} outside allowed range [{min_z}, {max_z}]")
    n = 1 << z
    if not (0 <= x < n and 0 <= y < n):
        raise ValueError(f"Tile coordinates (x={x}, y={y}) out of bounds for z={z} (0..{n - 1})")


def tile_bounds_3857(z: int, x: int, y: int) -> tuple[float, float, float, float]:
    """Return (minx, miny, maxx, maxy) in EPSG:3857 meters for XYZ tile."""
    n = float(1 << z)
    tile_span = (2.0 * WEB_MERCATOR_EXTENT) / n
    minx = -WEB_MERCATOR_EXTENT + x * tile_span
    maxx = minx + tile_span
    maxy = WEB_MERCATOR_EXTENT - y * tile_span
    miny = maxy - tile_span
    return (minx, miny, maxx, maxy)


def _transparent_png() -> bytes:
    rgba = np.zeros((HAZARD_TILE_SIZE, HAZARD_TILE_SIZE, 4), dtype=np.uint8)
    return encode_png(rgba)


def colorize_hazard_array(
    data: np.ndarray[Any, Any],
    *,
    vmin: float,
    vmax: float,
    nodata: float,
    alpha: int = 205,
) -> np.ndarray[Any, Any]:
    """Map float32 hazard values (g) to RGBA uint8; NoData -> RGBA(0,0,0,0) transparent."""
    h, w = data.shape
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    valid = np.isfinite(data) & (~np.isclose(data, nodata, rtol=1e-6)) & (data >= 0.0)
    if not np.any(valid):
        return rgba

    span = max(vmax - vmin, 1e-6)
    norm = np.clip((data[valid].astype(np.float64) - vmin) / span, 0.0, 1.0)

    stop_t = np.array([s[0] for s in _COLOR_STOPS], dtype=np.float64)
    stop_r = np.array([s[1][0] for s in _COLOR_STOPS], dtype=np.float64)
    stop_g = np.array([s[1][1] for s in _COLOR_STOPS], dtype=np.float64)
    stop_b = np.array([s[1][2] for s in _COLOR_STOPS], dtype=np.float64)

    r_vals = np.rint(np.interp(norm, stop_t, stop_r)).astype(np.uint8)
    g_vals = np.rint(np.interp(norm, stop_t, stop_g)).astype(np.uint8)
    b_vals = np.rint(np.interp(norm, stop_t, stop_b)).astype(np.uint8)

    rgba[valid, 0] = r_vals
    rgba[valid, 1] = g_vals
    rgba[valid, 2] = b_vals
    rgba[valid, 3] = np.uint8(alpha)
    return rgba


def render_hazard_cog_tile(
    raster_path: Path,
    *,
    allowed_root: Path,
    z: int,
    x: int,
    y: int,
    vmin: float,
    vmax: float,
    nodata: float = -9999.0,
) -> tuple[bytes, bool]:
    """Render a 256x256 EPSG:3857 RGBA PNG display tile from a verified local ESHM20 COG.

    Returns (png_bytes, has_valid_data). Never leaks raw paths; rejects path traversal.
    """
    validate_tile_xyz(z, x, y)
    resolved_root = allowed_root.resolve()
    resolved_target = raster_path.resolve()
    if resolved_root not in resolved_target.parents:
        raise SourceAccessError("Path traversal or out-of-root raster tile access rejected")
    if not resolved_target.is_file():
        raise SourceAccessError("Persisted hazard raster asset not found on local disk")

    minx, miny, maxx, maxy = tile_bounds_3857(z, x, y)
    dst_transform = from_bounds(minx, miny, maxx, maxy, HAZARD_TILE_SIZE, HAZARD_TILE_SIZE)
    dst_arr = np.full((HAZARD_TILE_SIZE, HAZARD_TILE_SIZE), nodata, dtype=np.float32)

    with rasterio.open(resolved_target, "r") as src:
        src_nodata = float(src.nodata) if src.nodata is not None else nodata
        reproject(
            source=rasterio.band(src, 1),
            destination=dst_arr,
            src_transform=src.transform,
            src_crs=src.crs,
            src_nodata=src_nodata,
            dst_transform=dst_transform,
            dst_crs="EPSG:3857",
            dst_nodata=nodata,
            resampling=Resampling.nearest,
        )

    valid_mask = np.isfinite(dst_arr) & (~np.isclose(dst_arr, nodata, rtol=1e-6)) & (dst_arr >= 0.0)
    if not np.any(valid_mask):
        return _transparent_png(), False

    rgba = colorize_hazard_array(dst_arr, vmin=vmin, vmax=vmax, nodata=nodata)
    png = encode_png(rgba)
    if len(png) > HAZARD_TILE_MAX_BYTES:
        raise ValueError(f"Rendered tile size {len(png)} exceeds hard limit {HAZARD_TILE_MAX_BYTES}")
    return png, True


def build_hazard_tilejson(
    *,
    raster_row: dict[str, Any],
    tile_url_template: str,
) -> dict[str, Any]:
    """Build MapLibre TileJSON 3.0.0 metadata for a persisted ESHM20 COG raster."""
    b = raster_row["bounds_wgs84"]
    bounds_list = [float(b["west"]), float(b["south"]), float(b["east"]), float(b["north"])]
    center_lon = round((bounds_list[0] + bounds_list[2]) / 2.0, 4)
    center_lat = round((bounds_list[1] + bounds_list[3]) / 2.0, 4)
    vmin = float(raster_row["min_value"])
    vmax = float(raster_row["max_value"])
    return {
        "tilejson": "3.0.0",
        "id": str(raster_row["id"]),
        "name": raster_row["product_key"],
        "scheme": "xyz",
        "tiles": [tile_url_template],
        "minzoom": HAZARD_TILE_MIN_ZOOM,
        "maxzoom": HAZARD_TILE_MAX_ZOOM,
        "bounds": bounds_list,
        "center": [center_lon, center_lat, 7],
        "attribution": raster_row["attribution"],
        "source_license": raster_row["source_license"],
        "source_revision": raster_row["source_revision"],
        "cog_sha256": raster_row["cog_sha256"],
        "intensity_measure_type": raster_row["intensity_measure_type"],
        "oscillator_period_s": raster_row.get("oscillator_period_s"),
        "unit": raster_row["unit"],
        "return_period_years_nominal": int(raster_row["return_period_years_nominal"]),
        "return_period_years_exact": float(raster_row["return_period_years_exact"]),
        "reference_site_condition": raster_row["reference_site_condition"],
        "reference_vs30_m_s": float(raster_row["reference_vs30_m_s"]),
        "native_resolution_deg": float(raster_row["native_resolution_deg"]),
        "display_projection": "EPSG:3857",
        "display_resampling": "nearest_preserves_native_0_1deg_cells",
        "nodata_value": float(raster_row["nodata_value"]),
        "nodata_rendering": "TRANSPARENT_RGBA_0_0_0_0_NOT_ZERO_HAZARD",
        "legend": {
            "unit": raster_row["unit"],
            "min_value": vmin,
            "max_value": vmax,
            "scale_note": (
                f"Per-product linear scale [{vmin:.4f}, {vmax:.4f}] {raster_row['unit']}; "
                "compare across IMTs or return periods using exact numerical values, not colour alone."
            ),
            "stops": [
                {
                    "fraction": frac,
                    "value_g": round(vmin + frac * max(vmax - vmin, 1e-6), 4),
                    "rgb": list(rgb),
                }
                for frac, rgb in _COLOR_STOPS
            ],
        },
        "disclaimer": SPATIAL_INTERPRETATION_DISCLAIMER,
        "research_only": True,
        "official_warning": False,
        "official_early_warning": False,
        "as_of_eligible": False,
        "deterministic_earthquake_prediction": False,
    }


def validate_mvt_xyz(z: int, x: int, y: int) -> int:
    """Validate MVT tile coordinates (z in 4..14) and return zoom-dependent feature cap."""
    validate_tile_xyz(z, x, y, min_z=4, max_z=14)
    if z <= 6:
        return 500
    if z <= 9:
        return 1500
    return 3000


def mvt_tile_zoom_note(z: int, returned: int, cap: int) -> str:
    if returned >= cap:
        return (
            f"Zoom z={z} feature cap ({cap}) reached; highest-magnitude events prioritized "
            "for display only. Use /canonical-events or /canonical-events/density for exact counts."
        )
    return f"All {returned} matching canonical events inside tile z={z} returned (cap={cap})."


def clamp_density_cell_deg(cell_size_deg: float) -> float:
    if not math.isfinite(cell_size_deg) or not (0.05 <= cell_size_deg <= 1.0):
        raise ValueError("cell_size_deg must be between 0.05 and 1.0 degrees")
    return round(cell_size_deg, 4)
