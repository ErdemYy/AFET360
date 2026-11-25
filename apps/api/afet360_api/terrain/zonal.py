"""Grid zonal topographic statistics (elevation, slope, circular aspect) for 10 km & 5 km grids."""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from uuid import UUID

import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds
from shapely.geometry import mapping  # type: ignore[import-untyped]
from shapely.geometry.base import BaseGeometry  # type: ignore[import-untyped]

from .catalog import (
    ASPECT_NODATA,
    ASPECT_RELIABLE_R_THRESHOLD,
    ELEVATION_NODATA,
    FLAT_SLOPE_THRESHOLD_DEG,
    SLOPE_NODATA,
)

SECTORS_8 = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")


@dataclass(frozen=True)
class CircularAspectStats:
    valid_directional_count: int
    circular_mean_deg: float | None
    mean_resultant_length: float | None
    mean_sin: float | None
    mean_cos: float | None
    dominant_sector: str | None
    reliable: bool


@dataclass(frozen=True)
class CellTerrainSummary:
    cell_id: UUID
    expected_pixel_count: int
    valid_elevation_pixels: int
    nodata_elevation_pixels: int
    valid_elevation_fraction: float
    valid_slope_pixels: int
    valid_slope_fraction: float
    valid_aspect_pixels: int
    flat_pixel_count: int
    undefined_aspect_pixels: int
    valid_aspect_fraction: float
    elev_min_m: float | None
    elev_max_m: float | None
    elev_mean_m: float | None
    elev_median_m: float | None
    elev_std_m: float | None
    elev_range_m: float | None
    elev_p10_m: float | None
    elev_p90_m: float | None
    slope_min_deg: float | None
    slope_max_deg: float | None
    slope_mean_deg: float | None
    slope_median_deg: float | None
    slope_std_deg: float | None
    slope_p90_deg: float | None
    flat_pixel_fraction: float | None
    aspect_circular_mean_deg: float | None
    aspect_mean_resultant_length: float | None
    aspect_mean_sin: float | None
    aspect_mean_cos: float | None
    aspect_dominant_sector: str | None
    quality_status: str
    inclusion_policy: str
    details: dict[str, Any]


def aspect_sector_8(deg: float) -> str:
    idx = int(((deg + 22.5) % 360.0) // 45.0)
    return SECTORS_8[idx % 8]


def compute_circular_aspect_stats(
    aspect_degrees: np.ndarray[Any, Any],
    *,
    reliable_r_threshold: float = ASPECT_RELIABLE_R_THRESHOLD,
) -> CircularAspectStats:
    """Compute circular mean, resultant length R, mean sin/cos, and sector for directional aspects."""
    n = int(aspect_degrees.size)
    if n == 0:
        return CircularAspectStats(
            valid_directional_count=0,
            circular_mean_deg=None,
            mean_resultant_length=None,
            mean_sin=None,
            mean_cos=None,
            dominant_sector=None,
            reliable=False,
        )
    rad = np.radians(aspect_degrees.astype(np.float64))
    mean_sin = float(np.mean(np.sin(rad)))
    mean_cos = float(np.mean(np.cos(rad)))
    r_len = float(min(1.0, math.hypot(mean_sin, mean_cos)))
    if r_len < 1e-12:
        return CircularAspectStats(
            valid_directional_count=n,
            circular_mean_deg=None,
            mean_resultant_length=0.0,
            mean_sin=0.0,
            mean_cos=0.0,
            dominant_sector=None,
            reliable=False,
        )
    mean_deg = float(math.degrees(math.atan2(mean_sin, mean_cos)) % 360.0)
    if mean_deg >= 360.0 - 1e-12:
        mean_deg = 0.0
    reliable = r_len >= reliable_r_threshold
    return CircularAspectStats(
        valid_directional_count=n,
        circular_mean_deg=round(mean_deg, 6),
        mean_resultant_length=round(r_len, 6),
        mean_sin=round(mean_sin, 6),
        mean_cos=round(mean_cos, 6),
        dominant_sector=aspect_sector_8(mean_deg) if reliable else None,
        reliable=reliable,
    )


def summarize_grid_cells(
    *,
    cells: list[tuple[UUID, BaseGeometry]],
    elevation_path: Path,
    slope_path: Path,
    aspect_path: Path,
    flat_slope_deg: float = FLAT_SLOPE_THRESHOLD_DEG,
) -> list[CellTerrainSummary]:
    """Compute windowed zonal terrain statistics for each clipped EPSG:32635 cell geometry."""
    results: list[CellTerrainSummary] = []
    with (
        rasterio.open(elevation_path) as ds_elev,
        rasterio.open(slope_path) as ds_slope,
        rasterio.open(aspect_path) as ds_aspect,
    ):
        if ds_elev.transform != ds_slope.transform or ds_elev.transform != ds_aspect.transform:
            raise ValueError("Elevation, slope, and aspect rasters must share exact grid alignment.")
        if ds_elev.shape != ds_slope.shape or ds_elev.shape != ds_aspect.shape:
            raise ValueError("Elevation, slope, and aspect rasters must share exact dimensions.")

        elev_nodata = float(ds_elev.nodata) if ds_elev.nodata is not None else ELEVATION_NODATA
        slope_nodata = float(ds_slope.nodata) if ds_slope.nodata is not None else SLOPE_NODATA
        aspect_nodata = float(ds_aspect.nodata) if ds_aspect.nodata is not None else ASPECT_NODATA
        full_bounds = ds_elev.bounds

        for cell_id, clipped_geom in cells:
            minx, miny, maxx, maxy = clipped_geom.bounds
            ix0 = max(minx, full_bounds.left)
            iy0 = max(miny, full_bounds.bottom)
            ix1 = min(maxx, full_bounds.right)
            iy1 = min(maxy, full_bounds.top)

            if ix0 >= ix1 or iy0 >= iy1:
                results.append(_empty_cell_summary(cell_id))
                continue

            win = from_bounds(ix0, iy0, ix1, iy1, transform=ds_elev.transform)
            win = win.round_offsets().round_lengths()
            col_off = max(0, int(win.col_off))
            row_off = max(0, int(win.row_off))
            width = min(ds_elev.width - col_off, int(win.width) + 1)
            height = min(ds_elev.height - row_off, int(win.height) + 1)
            if width <= 0 or height <= 0:
                results.append(_empty_cell_summary(cell_id))
                continue

            bounded_win = rasterio.windows.Window(col_off, row_off, width, height)
            win_tf = ds_elev.window_transform(bounded_win)
            inside = geometry_mask(
                [mapping(clipped_geom)],
                out_shape=(height, width),
                transform=win_tf,
                invert=True,
                all_touched=False,
            )
            expected_px = int(inside.sum())
            if expected_px == 0:
                results.append(_empty_cell_summary(cell_id))
                continue

            elev_sub = ds_elev.read(1, window=bounded_win)
            slope_sub = ds_slope.read(1, window=bounded_win)
            aspect_sub = ds_aspect.read(1, window=bounded_win)

            elev_vals = elev_sub[inside]
            slope_vals = slope_sub[inside]
            aspect_vals = aspect_sub[inside]

            elev_valid_mask = np.isfinite(elev_vals) & (elev_vals != elev_nodata)
            valid_elev = elev_vals[elev_valid_mask].astype(np.float64)
            n_elev = int(valid_elev.size)
            n_nodata_elev = expected_px - n_elev
            elev_frac = n_elev / expected_px

            slope_valid_mask = np.isfinite(slope_vals) & (slope_vals != slope_nodata)
            valid_slope = slope_vals[slope_valid_mask].astype(np.float64)
            n_slope = int(valid_slope.size)
            slope_frac = n_slope / expected_px

            flat_mask = slope_valid_mask & (slope_vals < flat_slope_deg)
            n_flat = int(flat_mask.sum())

            aspect_valid_mask = np.isfinite(aspect_vals) & (aspect_vals != aspect_nodata)
            valid_aspect = aspect_vals[aspect_valid_mask].astype(np.float64)
            n_aspect = int(valid_aspect.size)
            n_undef_aspect = expected_px - n_aspect
            aspect_frac = n_aspect / expected_px

            circ = compute_circular_aspect_stats(valid_aspect)

            if n_elev == 0:
                quality_status = "NO_VALID_PIXELS"
            elif elev_frac >= 0.999999:
                quality_status = "AVAILABLE"
            else:
                quality_status = "PARTIAL"

            results.append(
                CellTerrainSummary(
                    cell_id=cell_id,
                    expected_pixel_count=expected_px,
                    valid_elevation_pixels=n_elev,
                    nodata_elevation_pixels=n_nodata_elev,
                    valid_elevation_fraction=round(elev_frac, 6),
                    valid_slope_pixels=n_slope,
                    valid_slope_fraction=round(slope_frac, 6),
                    valid_aspect_pixels=n_aspect,
                    flat_pixel_count=n_flat,
                    undefined_aspect_pixels=n_undef_aspect,
                    valid_aspect_fraction=round(aspect_frac, 6),
                    elev_min_m=round(float(np.min(valid_elev)), 4) if n_elev else None,
                    elev_max_m=round(float(np.max(valid_elev)), 4) if n_elev else None,
                    elev_mean_m=round(float(np.mean(valid_elev)), 4) if n_elev else None,
                    elev_median_m=round(float(np.median(valid_elev)), 4) if n_elev else None,
                    elev_std_m=round(float(np.std(valid_elev, ddof=0)), 4) if n_elev else None,
                    elev_range_m=round(float(np.max(valid_elev) - np.min(valid_elev)), 4)
                    if n_elev
                    else None,
                    elev_p10_m=round(float(np.percentile(valid_elev, 10)), 4) if n_elev else None,
                    elev_p90_m=round(float(np.percentile(valid_elev, 90)), 4) if n_elev else None,
                    slope_min_deg=round(float(np.min(valid_slope)), 4) if n_slope else None,
                    slope_max_deg=round(float(np.max(valid_slope)), 4) if n_slope else None,
                    slope_mean_deg=round(float(np.mean(valid_slope)), 4) if n_slope else None,
                    slope_median_deg=round(float(np.median(valid_slope)), 4) if n_slope else None,
                    slope_std_deg=round(float(np.std(valid_slope, ddof=0)), 4) if n_slope else None,
                    slope_p90_deg=round(float(np.percentile(valid_slope, 90)), 4) if n_slope else None,
                    flat_pixel_fraction=round(n_flat / n_slope, 6) if n_slope else None,
                    aspect_circular_mean_deg=circ.circular_mean_deg,
                    aspect_mean_resultant_length=circ.mean_resultant_length,
                    aspect_mean_sin=circ.mean_sin,
                    aspect_mean_cos=circ.mean_cos,
                    aspect_dominant_sector=circ.dominant_sector,
                    quality_status=quality_status,
                    inclusion_policy="PIXEL_CENTER_IN_CLIPPED",
                    details={
                        "std_method": "population_ddof_0",
                        "flat_slope_threshold_deg": flat_slope_deg,
                        "aspect_reference": "UTM_35N_GRID_NORTH_CW",
                        "aspect_reliable_direction": circ.reliable,
                        "aspect_reliable_r_threshold": ASPECT_RELIABLE_R_THRESHOLD,
                    },
                )
            )
    return results


def _empty_cell_summary(cell_id: UUID) -> CellTerrainSummary:
    return CellTerrainSummary(
        cell_id=cell_id,
        expected_pixel_count=0,
        valid_elevation_pixels=0,
        nodata_elevation_pixels=0,
        valid_elevation_fraction=0.0,
        valid_slope_pixels=0,
        valid_slope_fraction=0.0,
        valid_aspect_pixels=0,
        flat_pixel_count=0,
        undefined_aspect_pixels=0,
        valid_aspect_fraction=0.0,
        elev_min_m=None,
        elev_max_m=None,
        elev_mean_m=None,
        elev_median_m=None,
        elev_std_m=None,
        elev_range_m=None,
        elev_p10_m=None,
        elev_p90_m=None,
        slope_min_deg=None,
        slope_max_deg=None,
        slope_mean_deg=None,
        slope_median_deg=None,
        slope_std_deg=None,
        slope_p90_deg=None,
        flat_pixel_fraction=None,
        aspect_circular_mean_deg=None,
        aspect_mean_resultant_length=None,
        aspect_mean_sin=None,
        aspect_mean_cos=None,
        aspect_dominant_sector=None,
        quality_status="NO_VALID_PIXELS",
        inclusion_policy="PIXEL_CENTER_IN_CLIPPED",
        details={
            "std_method": "population_ddof_0",
            "flat_slope_threshold_deg": FLAT_SLOPE_THRESHOLD_DEG,
            "aspect_reference": "UTM_35N_GRID_NORTH_CW",
            "aspect_reliable_direction": False,
            "aspect_reliable_r_threshold": ASPECT_RELIABLE_R_THRESHOLD,
        },
    )


def verify_parent_child_consistency(
    parent_summaries: dict[UUID, CellTerrainSummary],
    child_summaries: dict[UUID, CellTerrainSummary],
    child_to_parent: dict[UUID, UUID | None],
) -> dict[str, Any]:
    """Compare pixel-weighted child elevation means against parent 10 km elevation means."""
    grouped: dict[UUID, list[CellTerrainSummary]] = {}
    for cid, pid in child_to_parent.items():
        if pid is not None and cid in child_summaries:
            grouped.setdefault(pid, []).append(child_summaries[cid])

    diffs: list[float] = []
    pixel_deltas: list[int] = []
    for pid, parent in parent_summaries.items():
        children = grouped.get(pid, [])
        if not children or parent.elev_mean_m is None:
            continue
        tot_px = sum(c.valid_elevation_pixels for c in children)
        if tot_px == 0:
            continue
        weighted_mean = (
            sum(
                (c.elev_mean_m or 0.0) * c.valid_elevation_pixels
                for c in children
                if c.elev_mean_m is not None
            )
            / tot_px
        )
        diffs.append(abs(parent.elev_mean_m - weighted_mean))
        pixel_deltas.append(abs(parent.valid_elevation_pixels - tot_px))

    return {
        "compared_parents": len(diffs),
        "max_mean_elevation_diff_m": round(max(diffs), 6) if diffs else 0.0,
        "mean_elevation_diff_m": round(sum(diffs) / len(diffs), 6) if diffs else 0.0,
        "max_pixel_count_delta": max(pixel_deltas) if pixel_deltas else 0,
    }
