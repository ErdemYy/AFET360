"""LS-2R SoilGrids 2.0 pilot raster mask, unit, alignment, and quantile validation.

Enforces AFET360 scientific integrity rules for SoilGrids 2.0:
- Never modifies raw SoilGrids GeoTIFF files.
- Never treats `clay + sand + silt == 0` alone as a verified land/water mask when raster
  `nodata` is None; explicitly separates:
    * `valid_soil_pixel_count`
    * `water_pixel_count` (ONLY populated when an independent land/water mask is supplied)
    * `unknown_nodata_pixel_count` (explicit raster nodata / NaN)
    * `unresolved_zero_coded_pixel_count` (zero-coded pixels without independent mask proof)
- Validates CRS, affine transform, pixel dimensions, native resolution, extent, unit,
  scale factor, physical valid range, quantile ordering (`Q0.05 <= Q0.95` and statistical
  semantics vs `mean`), and texture closure (`clay + sand + silt ~= 100%`) strictly over
  valid soil pixels.
- Explicitly prohibits converting SoilGrids estimates into measured cohesion, friction
  angle, or slope stability parameters.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Literal

import numpy as np
import rasterio
from pydantic import Field

from ..science.common import Contract

SOILGRIDS_PROPERTIES: dict[str, dict[str, Any]] = {
    "clay": {
        "raw_unit": "g/kg",
        "scale_factor": 0.1,
        "converted_unit": "%",
        "valid_min_converted": 0.0,
        "valid_max_converted": 100.0,
    },
    "sand": {
        "raw_unit": "g/kg",
        "scale_factor": 0.1,
        "converted_unit": "%",
        "valid_min_converted": 0.0,
        "valid_max_converted": 100.0,
    },
    "silt": {
        "raw_unit": "g/kg",
        "scale_factor": 0.1,
        "converted_unit": "%",
        "valid_min_converted": 0.0,
        "valid_max_converted": 100.0,
    },
    "bdod": {
        "raw_unit": "cg/cm3",
        "scale_factor": 0.01,
        "converted_unit": "g/cm3",
        "valid_min_converted": 0.0,
        "valid_max_converted": 2.65,
    },
}

SOILGRIDS_DEPTHS: tuple[str, ...] = ("0-5cm", "30-60cm")
SOILGRIDS_STATS: tuple[str, ...] = ("mean", "Q0.05", "Q0.95")


class SoilGridsRasterAudit(Contract):
    filename: str
    property_name: str
    depth_interval: str
    statistic: str
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    crs: str
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    native_resolution_x: float = Field(gt=0.0)
    native_resolution_y: float = Field(gt=0.0)
    affine_transform: tuple[float, float, float, float, float, float]
    extent_wgs84: tuple[float, float, float, float]
    dtype: str
    declared_nodata: float | None
    raw_unit: str
    scale_factor: float = Field(gt=0.0)
    converted_unit: str
    total_pixels: int = Field(gt=0)
    valid_soil_pixel_count: int = Field(ge=0)
    water_pixel_count: int = Field(ge=0)
    unknown_nodata_pixel_count: int = Field(ge=0)
    unresolved_zero_coded_pixel_count: int = Field(ge=0)
    valid_min_converted: float | None = None
    valid_max_converted: float | None = None
    valid_mean_converted: float | None = None
    range_valid: bool


class SoilGridsQuantileCheck(Contract):
    property_name: str
    depth_interval: str
    valid_pixel_count: int = Field(ge=0)
    q05_le_q95_count: int = Field(ge=0)
    q05_le_mean_count: int = Field(ge=0)
    mean_le_q95_count: int = Field(ge=0)
    quantile_order_valid: bool
    statistical_semantics_note: str


class SoilGridsTextureClosureCheck(Contract):
    depth_interval: str
    valid_soil_pixel_count: int = Field(ge=0)
    unresolved_zero_coded_pixel_count: int = Field(ge=0)
    water_pixel_count: int = Field(ge=0)
    unknown_nodata_pixel_count: int = Field(ge=0)
    sum_pct_min: float | None = None
    sum_pct_mean: float | None = None
    sum_pct_max: float | None = None
    closure_within_tolerance: bool


class SoilGridsPilotValidationReport(Contract):
    raster_count: int = Field(ge=0)
    grid_aligned: bool
    alignment_violations: tuple[str, ...] = ()
    independent_land_water_mask_used: bool
    mask_source: str | None = None
    pixel_classification_policy: str
    geotechnical_conversion_prohibited: Literal[True] = True
    geotechnical_boundary_note: str = (
        "SoilGrids 2.0 250 m predictions are statistical soil covariates only; "
        "never convert into measured cohesion, friction angle, or slope stability parameters."
    )
    rasters: tuple[SoilGridsRasterAudit, ...]
    quantile_checks: tuple[SoilGridsQuantileCheck, ...]
    texture_closure_checks: tuple[SoilGridsTextureClosureCheck, ...]


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def validate_soilgrids_pilot_directory(
    sg_dir: Path,
    *,
    independent_water_mask: np.ndarray | None = None,
    mask_source: str | None = None,
) -> SoilGridsPilotValidationReport:
    """Audit the 24 SoilGrids 2.0 pilot GeoTIFFs without mutating any source files.

    When `independent_water_mask` (boolean array of shape `(height, width)` where True
    means confirmed water from an external source such as Copernicus DEM GLO-30 sea mask)
    is omitted, zero-coded pixels (`clay+sand+silt == 0` with `nodata=None`) are classified
    as `unresolved_zero_coded_pixel_count` rather than falsely claiming confirmed water.
    """
    loaded: dict[tuple[str, str, str], dict[str, Any]] = {}
    alignment_violations: list[str] = []
    ref_grid: tuple[str, int, int, tuple[float, ...]] | None = None

    for prop in SOILGRIDS_PROPERTIES:
        for depth in SOILGRIDS_DEPTHS:
            for stat in SOILGRIDS_STATS:
                fname = f"{prop}_{depth}_{stat}.tif"
                fpath = sg_dir / fname
                if not fpath.exists():
                    alignment_violations.append(f"missing_raster:{fname}")
                    continue
                with rasterio.open(fpath) as ds:
                    arr = ds.read(1)
                    crs_str = str(ds.crs) if ds.crs else "UNKNOWN"
                    tf = tuple(round(float(x), 12) for x in ds.transform[:6])
                    bounds = (
                        float(ds.bounds.left),
                        float(ds.bounds.bottom),
                        float(ds.bounds.right),
                        float(ds.bounds.top),
                    )
                    res = (float(ds.res[0]), float(ds.res[1]))
                    grid_sig = (crs_str, int(ds.width), int(ds.height), tf)
                    if ref_grid is None:
                        ref_grid = grid_sig
                    elif grid_sig != ref_grid:
                        alignment_violations.append(f"grid_mismatch:{fname}")

                    loaded[(prop, depth, stat)] = {
                        "path": fpath,
                        "filename": fname,
                        "sha256": _file_sha256(fpath),
                        "crs": crs_str,
                        "width": int(ds.width),
                        "height": int(ds.height),
                        "res": res,
                        "transform": tf,
                        "bounds": bounds,
                        "dtype": str(ds.dtypes[0]),
                        "nodata": float(ds.nodata) if ds.nodata is not None else None,
                        "arr": arr,
                    }

    if independent_water_mask is not None and ref_grid is not None:
        expected_shape = (ref_grid[2], ref_grid[1])
        if independent_water_mask.shape != expected_shape:
            raise ValueError(
                f"independent_water_mask shape {independent_water_mask.shape} != {expected_shape}"
            )

    # Build per-depth pixel classification masks
    depth_masks: dict[str, dict[str, np.ndarray]] = {}
    for depth in SOILGRIDS_DEPTHS:
        keys = [
            ("clay", depth, "mean"),
            ("sand", depth, "mean"),
            ("silt", depth, "mean"),
            ("bdod", depth, "mean"),
        ]
        if not all(k in loaded for k in keys):
            continue
        c_arr = loaded[("clay", depth, "mean")]["arr"]
        sa_arr = loaded[("sand", depth, "mean")]["arr"]
        si_arr = loaded[("silt", depth, "mean")]["arr"]
        b_arr = loaded[("bdod", depth, "mean")]["arr"]

        explicit_nodata = np.zeros(c_arr.shape, dtype=bool)
        for k in keys:
            nd = loaded[k]["nodata"]
            arr = loaded[k]["arr"]
            if nd is not None:
                explicit_nodata |= arr == nd
            if np.issubdtype(arr.dtype, np.floating):
                explicit_nodata |= ~np.isfinite(arr)

        tex_sum = (
            c_arr.astype(np.int64) + sa_arr.astype(np.int64) + si_arr.astype(np.int64)
        )
        zero_coded = (~explicit_nodata) & (tex_sum == 0) & (b_arr == 0)

        if independent_water_mask is not None:
            water_mask = zero_coded & independent_water_mask.astype(bool)
            unresolved_zero = zero_coded & (~water_mask)
        else:
            water_mask = np.zeros(c_arr.shape, dtype=bool)
            unresolved_zero = zero_coded

        valid_soil = (~explicit_nodata) & (~zero_coded)
        depth_masks[depth] = {
            "valid_soil": valid_soil,
            "water": water_mask,
            "unknown_nodata": explicit_nodata,
            "unresolved_zero": unresolved_zero,
        }

    raster_audits: list[SoilGridsRasterAudit] = []
    for prop, meta in SOILGRIDS_PROPERTIES.items():
        scale = float(meta["scale_factor"])
        vmin_allowed = float(meta["valid_min_converted"])
        vmax_allowed = float(meta["valid_max_converted"])
        for depth in SOILGRIDS_DEPTHS:
            masks = depth_masks.get(depth)
            for stat in SOILGRIDS_STATS:
                item = loaded.get((prop, depth, stat))
                if item is None or masks is None:
                    continue
                arr = item["arr"]
                valid_mask = masks["valid_soil"]
                total_px = int(arr.size)
                valid_cnt = int(valid_mask.sum())
                water_cnt = int(masks["water"].sum())
                nodata_cnt = int(masks["unknown_nodata"].sum())
                unresolved_cnt = int(masks["unresolved_zero"].sum())

                v_min: float | None = None
                v_max: float | None = None
                v_mean: float | None = None
                if valid_cnt > 0:
                    vals = arr[valid_mask].astype(np.float64) * scale
                    v_min = round(float(vals.min()), 4)
                    v_max = round(float(vals.max()), 4)
                    v_mean = round(float(vals.mean()), 4)
                    range_ok = (v_min >= vmin_allowed) and (v_max <= vmax_allowed)
                else:
                    range_ok = False

                raster_audits.append(
                    SoilGridsRasterAudit(
                        filename=item["filename"],
                        property_name=prop,
                        depth_interval=depth,
                        statistic=stat,
                        sha256=item["sha256"],
                        crs=item["crs"],
                        width=item["width"],
                        height=item["height"],
                        native_resolution_x=item["res"][0],
                        native_resolution_y=item["res"][1],
                        affine_transform=item["transform"],
                        extent_wgs84=item["bounds"],
                        dtype=item["dtype"],
                        declared_nodata=item["nodata"],
                        raw_unit=str(meta["raw_unit"]),
                        scale_factor=scale,
                        converted_unit=str(meta["converted_unit"]),
                        total_pixels=total_px,
                        valid_soil_pixel_count=valid_cnt,
                        water_pixel_count=water_cnt,
                        unknown_nodata_pixel_count=nodata_cnt,
                        unresolved_zero_coded_pixel_count=unresolved_cnt,
                        valid_min_converted=v_min,
                        valid_max_converted=v_max,
                        valid_mean_converted=v_mean,
                        range_valid=range_ok,
                    )
                )

    quantile_checks: list[SoilGridsQuantileCheck] = []
    for prop in SOILGRIDS_PROPERTIES:
        for depth in SOILGRIDS_DEPTHS:
            masks = depth_masks.get(depth)
            k05 = (prop, depth, "Q0.05")
            km = (prop, depth, "mean")
            k95 = (prop, depth, "Q0.95")
            if masks is None or not all(k in loaded for k in (k05, km, k95)):
                continue
            vm = masks["valid_soil"]
            vcnt = int(vm.sum())
            q05 = loaded[k05]["arr"][vm]
            mean = loaded[km]["arr"][vm]
            q95 = loaded[k95]["arr"][vm]
            q05_le_q95 = int((q05 <= q95).sum())
            q05_le_mean = int((q05 <= mean).sum())
            mean_le_q95 = int((mean <= q95).sum())
            quantile_checks.append(
                SoilGridsQuantileCheck(
                    property_name=prop,
                    depth_interval=depth,
                    valid_pixel_count=vcnt,
                    q05_le_q95_count=q05_le_q95,
                    q05_le_mean_count=q05_le_mean,
                    mean_le_q95_count=mean_le_q95,
                    quantile_order_valid=(vcnt > 0 and q05_le_q95 == vcnt),
                    statistical_semantics_note=(
                        "Strict invariant: Q0.05 <= Q0.95 on all valid soil pixels. "
                        "Mean is evaluated separately because skewed SoilGrids quantile "
                        "forest distributions can have mean near tail bounds."
                    ),
                )
            )

    texture_checks: list[SoilGridsTextureClosureCheck] = []
    for depth in SOILGRIDS_DEPTHS:
        masks = depth_masks.get(depth)
        keys = [
            ("clay", depth, "mean"),
            ("sand", depth, "mean"),
            ("silt", depth, "mean"),
        ]
        if masks is None or not all(k in loaded for k in keys):
            continue
        vm = masks["valid_soil"]
        vcnt = int(vm.sum())
        s_min: float | None = None
        s_mean: float | None = None
        s_max: float | None = None
        if vcnt > 0:
            s = (
                loaded[("clay", depth, "mean")]["arr"][vm].astype(np.float64)
                + loaded[("sand", depth, "mean")]["arr"][vm].astype(np.float64)
                + loaded[("silt", depth, "mean")]["arr"][vm].astype(np.float64)
            ) * 0.1
            s_min = round(float(s.min()), 3)
            s_mean = round(float(s.mean()), 3)
            s_max = round(float(s.max()), 3)
            ok = (99.0 <= s_min) and (s_max <= 101.0)
        else:
            ok = False

        texture_checks.append(
            SoilGridsTextureClosureCheck(
                depth_interval=depth,
                valid_soil_pixel_count=vcnt,
                unresolved_zero_coded_pixel_count=int(masks["unresolved_zero"].sum()),
                water_pixel_count=int(masks["water"].sum()),
                unknown_nodata_pixel_count=int(masks["unknown_nodata"].sum()),
                sum_pct_min=s_min,
                sum_pct_mean=s_mean,
                sum_pct_max=s_max,
                closure_within_tolerance=ok,
            )
        )

    policy_desc = (
        f"Independent land/water mask applied ({mask_source}); remaining zero-coded pixels marked unresolved."
        if independent_water_mask is not None
        else "No independent land/water mask supplied; zero-coded pixels (clay+sand+silt==0, bdod==0 with nodata=None) are classified as unresolved_zero_coded_pixel_count rather than assumed water."
    )

    return SoilGridsPilotValidationReport(
        raster_count=len(raster_audits),
        grid_aligned=len(alignment_violations) == 0,
        alignment_violations=tuple(alignment_violations),
        independent_land_water_mask_used=independent_water_mask is not None,
        mask_source=mask_source,
        pixel_classification_policy=policy_desc,
        rasters=tuple(raster_audits),
        quantile_checks=tuple(quantile_checks),
        texture_closure_checks=tuple(texture_checks),
    )
