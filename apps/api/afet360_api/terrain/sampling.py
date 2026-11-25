"""Safe raster object path resolution and coordinate point sampling."""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import numpy as np
import rasterio
from pyproj import CRS, Transformer
from rasterio.windows import Window

from .catalog import (
    ASPECT_NODATA,
    ELEVATION_NODATA,
    SLOPE_NODATA,
    TARGET_SRID,
)

SampleStatus = Literal[
    "AVAILABLE",
    "NO_DATA",
    "OUTSIDE_AOI",
    "OUTSIDE_RASTER",
    "ASSET_MISSING",
]


class UnsafeObjectRefError(ValueError):
    """Raised when a raster object reference attempts path traversal or symlink escape."""


def resolve_safe_asset_path(storage_root: Path, object_ref: str) -> Path:
    """Resolve a relative raster object reference strictly inside storage_root."""
    if (
        not object_ref
        or object_ref.startswith("/")
        or object_ref.startswith("\\")
        or ".." in object_ref.split("/")
        or ".." in object_ref.split("\\")
        or ":" in object_ref
        or "\\" in object_ref
    ):
        raise UnsafeObjectRefError(f"Unsafe raster object_ref: {object_ref!r}")
    root_resolved = storage_root.resolve()
    candidate = (root_resolved / object_ref).resolve()
    try:
        candidate.relative_to(root_resolved)
    except ValueError as exc:
        raise UnsafeObjectRefError("Resolved raster path escapes storage root.") from exc
    return candidate


@dataclass(frozen=True)
class PointSampleResult:
    status: SampleStatus
    longitude: float
    latitude: float
    projected_x: float
    projected_y: float
    projected_crs: str
    vertical_datum: str
    method: Literal["nearest", "bilinear"]
    elevation_m: float | None
    slope_deg: float | None
    aspect_deg: float | None
    aspect_method: str
    disclaimer: str


def _sample_single_raster(
    path: Path,
    x: float,
    y: float,
    *,
    default_nodata: float,
    method: Literal["nearest", "bilinear"],
) -> tuple[str, float | None]:
    if not path.is_file():
        return "ASSET_MISSING", None
    with rasterio.open(path) as ds:
        b = ds.bounds
        if not (b.left <= x <= b.right and b.bottom <= y <= b.top):
            return "OUTSIDE_RASTER", None
        nodata = float(ds.nodata) if ds.nodata is not None else default_nodata
        row_f, col_f = ds.index(x, y, op=lambda v: v)
        # Pixel center coordinates in raster index space: center of pixel (r,c) is at (r+0.5, c+0.5)
        r_nearest = int(math.floor(row_f))
        c_nearest = int(math.floor(col_f))
        if not (0 <= r_nearest < ds.height and 0 <= c_nearest < ds.width):
            return "OUTSIDE_RASTER", None

        if method == "nearest":
            val = float(ds.read(1, window=Window(c_nearest, r_nearest, 1, 1))[0, 0])
            if not math.isfinite(val) or val == nodata:
                return "NO_DATA", None
            return "AVAILABLE", round(val, 4)

        # Bilinear interpolation over 2x2 neighborhood around pixel-center fractional coordinates
        rc = row_f - 0.5
        cc = col_f - 0.5
        r0 = int(math.floor(rc))
        c0 = int(math.floor(cc))
        r1 = r0 + 1
        c1 = c0 + 1
        if r0 < 0 or c0 < 0 or r1 >= ds.height or c1 >= ds.width:
            # Fallback to nearest at raster rim
            val = float(ds.read(1, window=Window(c_nearest, r_nearest, 1, 1))[0, 0])
            if not math.isfinite(val) or val == nodata:
                return "NO_DATA", None
            return "AVAILABLE", round(val, 4)

        patch = ds.read(1, window=Window(c0, r0, 2, 2)).astype(np.float64)
        if not np.isfinite(patch).all() or (patch == nodata).any():
            return "NO_DATA", None
        dr = rc - r0
        dc = cc - c0
        val = float(
            patch[0, 0] * (1.0 - dr) * (1.0 - dc)
            + patch[0, 1] * (1.0 - dr) * dc
            + patch[1, 0] * dr * (1.0 - dc)
            + patch[1, 1] * dr * dc
        )
        return "AVAILABLE", round(val, 4)


def sample_terrain_point(
    *,
    longitude: float,
    latitude: float,
    elevation_path: Path,
    slope_path: Path,
    aspect_path: Path,
    inside_aoi: bool,
    method: Literal["nearest", "bilinear"] = "nearest",
    target_srid: int = TARGET_SRID,
    vertical_datum: str = "EGM2008",
) -> PointSampleResult:
    if not (-180.0 <= longitude <= 180.0 and -90.0 <= latitude <= 90.0):
        raise ValueError("Invalid WGS84 coordinates.")
    tf = Transformer.from_crs(
        CRS.from_epsg(4326), CRS.from_epsg(target_srid), always_xy=True
    )
    px, py = tf.transform(longitude, latitude)
    crs_str = f"EPSG:{target_srid}"
    disclaimer = (
        "30 m DSM raster pixel sample (EGM2008 orthometric height); "
        "not a geodetic field survey or engineering elevation benchmark."
    )

    if not inside_aoi:
        return PointSampleResult(
            status="OUTSIDE_AOI",
            longitude=longitude,
            latitude=latitude,
            projected_x=round(float(px), 3),
            projected_y=round(float(py), 3),
            projected_crs=crs_str,
            vertical_datum=vertical_datum,
            method=method,
            elevation_m=None,
            slope_deg=None,
            aspect_deg=None,
            aspect_method="nearest_only",
            disclaimer=disclaimer,
        )

    elev_status, elev_val = _sample_single_raster(
        elevation_path, float(px), float(py), default_nodata=ELEVATION_NODATA, method=method
    )
    if elev_status != "AVAILABLE":
        return PointSampleResult(
            status=elev_status,  # type: ignore[arg-type]
            longitude=longitude,
            latitude=latitude,
            projected_x=round(float(px), 3),
            projected_y=round(float(py), 3),
            projected_crs=crs_str,
            vertical_datum=vertical_datum,
            method=method,
            elevation_m=None,
            slope_deg=None,
            aspect_deg=None,
            aspect_method="nearest_only",
            disclaimer=disclaimer,
        )

    _slope_status, slope_val = _sample_single_raster(
        slope_path, float(px), float(py), default_nodata=SLOPE_NODATA, method=method
    )
    # NEVER linearly interpolate aspect angles across the 359/0 discontinuity!
    _aspect_status, aspect_val = _sample_single_raster(
        aspect_path, float(px), float(py), default_nodata=ASPECT_NODATA, method="nearest"
    )
    return PointSampleResult(
        status="AVAILABLE",
        longitude=longitude,
        latitude=latitude,
        projected_x=round(float(px), 3),
        projected_y=round(float(py), 3),
        projected_crs=crs_str,
        vertical_datum=vertical_datum,
        method=method,
        elevation_m=elev_val,
        slope_deg=slope_val,
        aspect_deg=aspect_val,
        aspect_method="nearest_only",
        disclaimer=disclaimer,
    )
