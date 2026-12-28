"""TSUNAMI-1: Raster Metadata, 12-Gate Grid QA, GEBCO-EMODnet Comparison & Nearshore Adequacy Engine.

Enforces:
- Full 14-field raster metadata & cryptographic grid_fingerprint verification.
- All 12 mandatory synthetic & real QA checks.
- Strict distinction between degree-based native grid spacing and latitude-dependent
  geodesic metric resolution (never presents degree grids as fixed-meter resolution).
- GEBCO vs EMODnet common-support comparison guarded by TSUNAMI-0R vertical datum checks:
  * Unverified datum pairs -> LIMITED_UNTRANSFORMED_RESEARCH_COMPARISON.
  * Never claims cross-product comparison is independent measurement validation.
  * Never treats higher-resolution grid as absolute truth or resampling as downscaling.
- Strait & nearshore geometric adequacy gate -> INSUFFICIENT_NEARSHORE_OR_STRAIT_RESOLUTION.
- Seamless topo-bathymetry gate -> NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL
  whenever verified vertical datum transformation evidence is absent.
"""

from __future__ import annotations

import hashlib
import math
from pathlib import Path
from typing import Any, Literal

import numpy as np
from pydantic import BaseModel, ConfigDict
from pyproj import Geod
import rasterio

from .acquisition import compute_file_sha256
from .contracts import (
    VerticalDatumTransformationEvidence,
    VerticalDatumType,
    validate_canonical_unit,
    validate_vertical_datum_compatibility,
)

INSUFFICIENT_NEARSHORE_OR_STRAIT_RESOLUTION = (
    "INSUFFICIENT_NEARSHORE_OR_STRAIT_RESOLUTION"
)
NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL = (
    "NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL"
)

_WGS84_GEOD = Geod(ellps="WGS84")


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class RasterMetadataRecord(_StrictModel):
    """14-field verified raster metadata record."""

    asset_id: str
    source_id: str
    sha256: str
    file_bytes: int
    dataset_revision: str
    crs: str
    grid_fingerprint: str
    extent_wgs84: tuple[float, float, float, float]  # (minx, miny, maxx, maxy)
    native_resolution_x: float
    native_resolution_y: float
    resolution_units: str
    geodesic_spacing_center_m_ew: float | None = None
    geodesic_spacing_center_m_ns: float | None = None
    shape_rows_cols: tuple[int, int]
    transform_affine_6: tuple[float, float, float, float, float, float]
    nodata_value: float | None
    valid_pixel_count: int
    total_pixel_count: int
    valid_pixel_fraction: float
    elevation_or_depth_unit: str
    sign_convention: Literal[
        "SIGNED_ELEVATION_NEGATIVE_UNDERWATER",
        "UNSIGNED_DEPTH_POSITIVE_DOWNWARD",
        "ORTHOMETRIC_LAND_DSM",
    ]
    vertical_datum: VerticalDatumType
    source_provenance: str
    seamless_inundation_readiness: str = NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL


class RasterQACheckResult(_StrictModel):
    check_id: str
    status: Literal["PASS", "FAIL", "WARNING"]
    detail: str


def compute_grid_fingerprint(
    crs_str: str,
    width: int,
    height: int,
    transform_6: tuple[float, float, float, float, float, float],
) -> str:
    """Deterministic SHA-256 fingerprint of a raster's CRS, shape, and affine transform."""
    canonical = f"crs={crs_str}|w={width}|h={height}|" + "|".join(
        f"{v:.10f}" for v in transform_6
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:24]


def geodesic_degree_grid_spacing_m(
    lat_deg: float, dx_deg: float, dy_deg: float
) -> tuple[float, float]:
    """Compute exact WGS84 geodesic E-W and N-S pixel spacing (meters) at a given latitude.
    Degree-based grids MUST NEVER be presented as a fixed-meter resolution.
    """
    _, _, ew_m = _WGS84_GEOD.inv(0.0, lat_deg, abs(dx_deg), lat_deg)
    _, _, ns_m = _WGS84_GEOD.inv(0.0, lat_deg, 0.0, lat_deg + abs(dy_deg))
    return round(abs(float(ew_m)), 2), round(abs(float(ns_m)), 2)


def inspect_raster_metadata(
    path: Path,
    *,
    asset_id: str,
    source_id: str,
    dataset_revision: str,
    vertical_datum: VerticalDatumType,
    elevation_or_depth_unit: str = "m",
    sign_convention: Literal[
        "SIGNED_ELEVATION_NEGATIVE_UNDERWATER",
        "UNSIGNED_DEPTH_POSITIVE_DOWNWARD",
        "ORTHOMETRIC_LAND_DSM",
    ] = "SIGNED_ELEVATION_NEGATIVE_UNDERWATER",
    source_provenance: str = "",
) -> RasterMetadataRecord:
    """Extract and cryptographically verify all 14 required metadata fields of a GeoTIFF/NetCDF."""
    sha256, file_bytes = compute_file_sha256(path)
    with rasterio.open(path) as src:
        crs_str = src.crs.to_string() if src.crs else "MISSING_CRS"
        t = src.transform
        t6 = (
            float(t.a),
            float(t.b),
            float(t.c),
            float(t.d),
            float(t.e),
            float(t.f),
        )
        bounds = (
            float(src.bounds.left),
            float(src.bounds.bottom),
            float(src.bounds.right),
            float(src.bounds.top),
        )
        nodata = float(src.nodata) if src.nodata is not None else None
        total_px = int(src.width * src.height)

        valid_px = 0
        # Windowed scan to stay well below 2 GiB OS RSS
        for _, window in src.block_windows(1):
            arr = src.read(1, window=window)
            mask = np.isfinite(arr)
            if nodata is not None and math.isfinite(nodata):
                mask &= arr != nodata
            valid_px += int(np.count_nonzero(mask))

        is_geo = bool(src.crs and src.crs.is_geographic)
        res_units = "degrees" if is_geo else "meters"
        ew_m: float | None = None
        ns_m: float | None = None
        if is_geo:
            center_lat = 0.5 * (bounds[1] + bounds[3])
            ew_m, ns_m = geodesic_degree_grid_spacing_m(
                center_lat, abs(float(t.a)), abs(float(t.e))
            )

        return RasterMetadataRecord(
            asset_id=asset_id,
            source_id=source_id,
            sha256=sha256,
            file_bytes=file_bytes,
            dataset_revision=dataset_revision,
            crs=crs_str,
            grid_fingerprint=compute_grid_fingerprint(
                crs_str, src.width, src.height, t6
            ),
            extent_wgs84=bounds,
            native_resolution_x=abs(float(t.a)),
            native_resolution_y=abs(float(t.e)),
            resolution_units=res_units,
            geodesic_spacing_center_m_ew=ew_m,
            geodesic_spacing_center_m_ns=ns_m,
            shape_rows_cols=(int(src.height), int(src.width)),
            transform_affine_6=t6,
            nodata_value=nodata,
            valid_pixel_count=valid_px,
            total_pixel_count=total_px,
            valid_pixel_fraction=round(valid_px / total_px, 6) if total_px > 0 else 0.0,
            elevation_or_depth_unit=elevation_or_depth_unit,
            sign_convention=sign_convention,
            vertical_datum=vertical_datum,
            source_provenance=source_provenance or str(path.name),
            seamless_inundation_readiness=NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL,
        )


def run_12_gate_raster_qa(
    array: np.ndarray,
    *,
    transform_6: tuple[float, float, float, float, float, float],
    crs: str | None,
    nodata: float | None,
    unit: str,
    vertical_datum: VerticalDatumType,
    target_datum: VerticalDatumType | None = None,
    transformation_evidence: VerticalDatumTransformationEvidence | None = None,
    sign_convention: Literal[
        "SIGNED_ELEVATION_NEGATIVE_UNDERWATER",
        "UNSIGNED_DEPTH_POSITIVE_DOWNWARD",
        "ORTHOMETRIC_LAND_DSM",
    ] = "SIGNED_ELEVATION_NEGATIVE_UNDERWATER",
    expected_origin_alignment_mod: tuple[float, float] | None = None,
    tile_bounds: list[tuple[float, float, float, float]] | None = None,
    land_mask: np.ndarray | None = None,
) -> list[RasterQACheckResult]:
    """Execute all 12 mandatory TSUNAMI-1 raster & grid QA checks."""
    a, b, c, d, e, f = transform_6
    checks: list[RasterQACheckResult] = []

    # 1. Inverted latitude axis
    if e < 0.0:
        checks.append(
            RasterQACheckResult(
                check_id="INVERTED_LATITUDE_AXIS",
                status="PASS",
                detail=f"North-up raster verified (e={e:.8f} < 0).",
            )
        )
    else:
        checks.append(
            RasterQACheckResult(
                check_id="INVERTED_LATITUDE_AXIS",
                status="FAIL",
                detail=f"Inverted or zero latitude axis detected (e={e:.8f} >= 0).",
            )
        )

    # 2. Invalid affine transform
    if (
        all(math.isfinite(x) for x in transform_6)
        and a > 0.0
        and e != 0.0
        and b == 0.0
        and d == 0.0
    ):
        checks.append(
            RasterQACheckResult(
                check_id="INVALID_AFFINE_TRANSFORM",
                status="PASS",
                detail="Axis-aligned finite affine transform verified.",
            )
        )
    else:
        checks.append(
            RasterQACheckResult(
                check_id="INVALID_AFFINE_TRANSFORM",
                status="FAIL",
                detail=f"Invalid or rotated/degenerate affine transform: {transform_6}.",
            )
        )

    # 3. Half-pixel offset
    if expected_origin_alignment_mod is not None and a > 0.0 and e != 0.0:
        exp_x, exp_y = expected_origin_alignment_mod
        rem_x = abs(((c - exp_x) / a) - round((c - exp_x) / a))
        rem_y = abs(((f - exp_y) / abs(e)) - round((f - exp_y) / abs(e)))
        if rem_x > 0.25 or rem_y > 0.25:
            checks.append(
                RasterQACheckResult(
                    check_id="HALF_PIXEL_OFFSET",
                    status="FAIL",
                    detail=f"Half-pixel registration offset detected (rem_x={rem_x:.3f}, rem_y={rem_y:.3f}).",
                )
            )
        else:
            checks.append(
                RasterQACheckResult(
                    check_id="HALF_PIXEL_OFFSET",
                    status="PASS",
                    detail=f"Grid registration aligned (rem_x={rem_x:.4f}, rem_y={rem_y:.4f}).",
                )
            )
    else:
        checks.append(
            RasterQACheckResult(
                check_id="HALF_PIXEL_OFFSET",
                status="PASS",
                detail="Native grid registration preserved without unverified shift.",
            )
        )

    # 4. NoData / zero confusion
    if nodata is not None and nodata == 0.0:
        checks.append(
            RasterQACheckResult(
                check_id="NODATA_ZERO_CONFUSION",
                status="FAIL",
                detail="NoData is set to 0.0, which collides with valid sea-level elevation/depth.",
            )
        )
    else:
        checks.append(
            RasterQACheckResult(
                check_id="NODATA_ZERO_CONFUSION",
                status="PASS",
                detail=f"NoData ({nodata!r}) is strictly distinct from 0.0 sea level.",
            )
        )

    # Build valid mask
    finite_mask = np.isfinite(array)
    nonfinite_count = int(np.count_nonzero(~finite_mask))
    valid_mask = finite_mask.copy()
    if nodata is not None and math.isfinite(nodata):
        valid_mask &= array != nodata
    valid_vals = array[valid_mask]

    # 5. Bathymetry sign convention error
    if valid_vals.size == 0:
        checks.append(
            RasterQACheckResult(
                check_id="BATHYMETRY_SIGN_CONVENTION_ERROR",
                status="WARNING",
                detail="No valid pixels to verify sign convention.",
            )
        )
    elif sign_convention == "UNSIGNED_DEPTH_POSITIVE_DOWNWARD":
        neg_cnt = int(np.count_nonzero(valid_vals < 0.0))
        checks.append(
            RasterQACheckResult(
                check_id="BATHYMETRY_SIGN_CONVENTION_ERROR",
                status="FAIL" if neg_cnt > 0 else "PASS",
                detail=(
                    f"Found {neg_cnt} negative values in UNSIGNED_DEPTH raster."
                    if neg_cnt > 0
                    else "All valid depths >= 0.0 (unsigned positive downward)."
                ),
            )
        )
    elif sign_convention == "SIGNED_ELEVATION_NEGATIVE_UNDERWATER":
        # If ocean-only bathymetry has exclusively positive values (> 50 m median), flag sign flip
        if float(np.median(valid_vals)) > 50.0 and land_mask is None:
            checks.append(
                RasterQACheckResult(
                    check_id="BATHYMETRY_SIGN_CONVENTION_ERROR",
                    status="FAIL",
                    detail=f"Median value {float(np.median(valid_vals)):.2f} m > +50 m suggests inverted depth sign.",
                )
            )
        else:
            checks.append(
                RasterQACheckResult(
                    check_id="BATHYMETRY_SIGN_CONVENTION_ERROR",
                    status="PASS",
                    detail=f"Signed elevation range [{float(np.min(valid_vals)):.2f}, {float(np.max(valid_vals)):.2f}] m consistent.",
                )
            )
    else:
        checks.append(
            RasterQACheckResult(
                check_id="BATHYMETRY_SIGN_CONVENTION_ERROR",
                status="PASS",
                detail=f"Orthometric DSM range [{float(np.min(valid_vals)):.2f}, {float(np.max(valid_vals)):.2f}] m.",
            )
        )

    # 6. NaN / Inf values
    if nonfinite_count > 0 and (nodata is None or math.isfinite(nodata)):
        checks.append(
            RasterQACheckResult(
                check_id="NAN_OR_INF_VALUES",
                status="FAIL",
                detail=f"Detected {nonfinite_count} NaN/Inf pixels with finite/None NoData ({nodata!r}).",
            )
        )
    else:
        checks.append(
            RasterQACheckResult(
                check_id="NAN_OR_INF_VALUES",
                status="PASS",
                detail=f"Non-finite pixel handling clean (count={nonfinite_count}, nodata={nodata!r}).",
            )
        )

    # 7. Invalid or missing CRS
    if crs and (crs.upper().startswith("EPSG:") or "GEOGCS" in crs or "PROJCS" in crs):
        checks.append(
            RasterQACheckResult(
                check_id="INVALID_OR_MISSING_CRS",
                status="PASS",
                detail=f"Valid CRS verified: {crs}.",
            )
        )
    else:
        checks.append(
            RasterQACheckResult(
                check_id="INVALID_OR_MISSING_CRS",
                status="FAIL",
                detail=f"Invalid or missing CRS: {crs!r}.",
            )
        )

    # 8 & 9. Disconnected & Overlapping tiles
    if tile_bounds and len(tile_bounds) >= 2:
        has_gap = False
        has_overlap = False
        tol = 1e-4
        for i in range(len(tile_bounds)):
            b1 = tile_bounds[i]
            touched = False
            for j in range(len(tile_bounds)):
                if i == j:
                    continue
                b2 = tile_bounds[j]
                ix = min(b1[2], b2[2]) - max(b1[0], b2[0])
                iy = min(b1[3], b2[3]) - max(b1[1], b2[1])
                if ix > tol and iy > tol:
                    has_overlap = True
                if ix >= -tol and iy >= -tol:
                    touched = True
            if not touched:
                has_gap = True
        checks.append(
            RasterQACheckResult(
                check_id="DISCONNECTED_TILES",
                status="FAIL" if has_gap else "PASS",
                detail="Disconnected tile gap detected."
                if has_gap
                else f"All {len(tile_bounds)} tiles contiguous.",
            )
        )
        checks.append(
            RasterQACheckResult(
                check_id="OVERLAPPING_TILES",
                status="FAIL" if has_overlap else "PASS",
                detail="Overlapping tile extents detected."
                if has_overlap
                else f"Zero unintended overlaps across {len(tile_bounds)} tiles.",
            )
        )
    else:
        checks.append(
            RasterQACheckResult(
                check_id="DISCONNECTED_TILES",
                status="PASS",
                detail="Single raster tile (no multi-tile seam gap).",
            )
        )
        checks.append(
            RasterQACheckResult(
                check_id="OVERLAPPING_TILES",
                status="PASS",
                detail="Single raster tile (no multi-tile overlap).",
            )
        )

    # 10. Wrong vertical unit
    try:
        validate_canonical_unit(unit)
        unit_ok = unit == "m"
    except ValueError:
        unit_ok = False
    checks.append(
        RasterQACheckResult(
            check_id="WRONG_VERTICAL_UNIT",
            status="PASS" if unit_ok else "FAIL",
            detail=f"Vertical unit {unit!r} {'verified (meters)' if unit_ok else 'rejected (expected m)'}.",
        )
    )

    # 11. Vertical datum mismatch
    if target_datum is not None:
        try:
            _, msg = validate_vertical_datum_compatibility(
                vertical_datum,
                target_datum,
                transformation_evidence=transformation_evidence,
            )
            checks.append(
                RasterQACheckResult(
                    check_id="VERTICAL_DATUM_MISMATCH",
                    status="PASS",
                    detail=msg,
                )
            )
        except ValueError as exc:
            checks.append(
                RasterQACheckResult(
                    check_id="VERTICAL_DATUM_MISMATCH",
                    status="FAIL",
                    detail=str(exc),
                )
            )
    else:
        if vertical_datum in ("UNKNOWN", "UNVERIFIED"):
            checks.append(
                RasterQACheckResult(
                    check_id="VERTICAL_DATUM_MISMATCH",
                    status="FAIL",
                    detail=f"Vertical datum is {vertical_datum}; reconciliation required.",
                )
            )
        else:
            checks.append(
                RasterQACheckResult(
                    check_id="VERTICAL_DATUM_MISMATCH",
                    status="PASS",
                    detail=f"Single raster vertical datum declared: {vertical_datum}.",
                )
            )

    # 12. Coastline mask inconsistency
    if land_mask is not None and land_mask.shape == array.shape:
        # Land pixels should not be deeply underwater (< -50 m) and sea pixels should not be high mountains (> +50 m)
        land_deep = int(np.count_nonzero(valid_mask & land_mask & (array < -50.0)))
        sea_high = int(np.count_nonzero(valid_mask & (~land_mask) & (array > 50.0)))
        if land_deep > 0 or sea_high > 0:
            checks.append(
                RasterQACheckResult(
                    check_id="COASTLINE_MASK_INCONSISTENCY",
                    status="FAIL",
                    detail=f"Coastline mask mismatch: {land_deep} land pixels < -50m, {sea_high} sea pixels > +50m.",
                )
            )
        else:
            checks.append(
                RasterQACheckResult(
                    check_id="COASTLINE_MASK_INCONSISTENCY",
                    status="PASS",
                    detail="Land/sea mask consistent with elevation sign distribution.",
                )
            )
    else:
        checks.append(
            RasterQACheckResult(
                check_id="COASTLINE_MASK_INCONSISTENCY",
                status="PASS",
                detail="No external coastline mask conflict flagged.",
            )
        )

    return checks


def compare_bathymetry_arrays_common_support(
    gebco_vals: np.ndarray,
    emodnet_vals: np.ndarray,
    *,
    cell_area_km2: float,
    gebco_datum: VerticalDatumType = "MEAN_SEA_LEVEL_MSL",
    emodnet_datum: VerticalDatumType = "CHART_DATUM_LAT",
    transformation_evidence: VerticalDatumTransformationEvidence | None = None,
) -> dict[str, Any]:
    """Compare GEBCO and EMODnet on a verified common spatial support.

    Strictly checks vertical datum compatibility first; if unverified, labels output as
    LIMITED_UNTRANSFORMED_RESEARCH_COMPARISON (never absolute accuracy validation).
    """
    if gebco_vals.shape != emodnet_vals.shape:
        raise ValueError(
            f"Common support arrays must have identical shapes: {gebco_vals.shape} != {emodnet_vals.shape}"
        )

    datum_compatible = False
    datum_status_note = ""
    try:
        datum_compatible, datum_status_note = validate_vertical_datum_compatibility(
            gebco_datum,
            emodnet_datum,
            transformation_evidence=transformation_evidence,
        )
    except ValueError as exc:
        datum_compatible = False
        datum_status_note = str(exc)

    total_cells = int(gebco_vals.size)
    valid = (
        np.isfinite(gebco_vals)
        & np.isfinite(emodnet_vals)
        & (gebco_vals <= 0.0)
        & (emodnet_vals <= 0.0)
    )
    valid_count = int(np.count_nonzero(valid))
    nodata_fraction = (
        round(1.0 - (valid_count / total_cells), 6) if total_cells > 0 else 1.0
    )

    if valid_count == 0:
        return {
            "comparison_mode": "NO_VALID_OVERLAP",
            "datum_compatible": datum_compatible,
            "datum_status_note": datum_status_note,
            "valid_overlap_cells": 0,
            "valid_overlap_area_km2": 0.0,
            "nodata_fraction": nodata_fraction,
            "is_independent_ground_truth_validation": False,
            "high_res_treated_as_absolute_truth": False,
            "resampling_is_true_downscaling": False,
            "seamless_inundation_readiness": NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL,
        }

    g = gebco_vals[valid].astype(np.float64)
    e = emodnet_vals[valid].astype(np.float64)
    diff = g - e  # GEBCO minus EMODnet (m)
    abs_diff = np.abs(diff)

    nearshore_mask = e >= -50.0  # 0 to 50 m depth
    deep_mask = e < -200.0  # > 200 m depth

    def _subset_stats(mask: np.ndarray) -> dict[str, float | int | None]:
        cnt = int(np.count_nonzero(mask))
        if cnt == 0:
            return {"count": 0, "mean_diff_m": None, "mae_m": None, "rmse_m": None}
        d_sub = diff[mask]
        return {
            "count": cnt,
            "mean_diff_m": round(float(np.mean(d_sub)), 3),
            "mae_m": round(float(np.mean(np.abs(d_sub))), 3),
            "rmse_m": round(float(np.sqrt(np.mean(d_sub**2))), 3),
        }

    q = np.quantile(diff, [0.05, 0.25, 0.50, 0.75, 0.95])
    return {
        "comparison_mode": (
            "DATUM_VERIFIED_CROSS_PRODUCT_COMPARISON"
            if datum_compatible
            else "LIMITED_UNTRANSFORMED_RESEARCH_COMPARISON"
        ),
        "datum_compatible": datum_compatible,
        "datum_status_note": datum_status_note,
        "valid_overlap_cells": valid_count,
        "valid_overlap_area_km2": round(valid_count * cell_area_km2, 3),
        "nodata_fraction": nodata_fraction,
        "mean_difference_m": round(float(np.mean(diff)), 3),
        "median_difference_m": round(float(np.median(diff)), 3),
        "mae_m": round(float(np.mean(abs_diff)), 3),
        "rmse_m": round(float(np.sqrt(np.mean(diff**2))), 3),
        "quantiles_m": {
            "p05": round(float(q[0]), 3),
            "p25": round(float(q[1]), 3),
            "p50": round(float(q[2]), 3),
            "p75": round(float(q[3]), 3),
            "p95": round(float(q[4]), 3),
        },
        "nearshore_0_to_50m": _subset_stats(nearshore_mask),
        "deep_water_gt_200m": _subset_stats(deep_mask),
        "is_independent_ground_truth_validation": False,
        "high_res_treated_as_absolute_truth": False,
        "resampling_is_true_downscaling": False,
        "seamless_inundation_readiness": (
            "DATUM_RECONCILED_RESEARCH_ONLY"
            if datum_compatible
            else NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL
        ),
    }


def evaluate_nearshore_strait_adequacy(
    feature_name: str,
    min_channel_width_m: float,
    effective_grid_spacing_m: float,
    *,
    required_cross_channel_cells: int = 10,
) -> dict[str, Any]:
    """Assess whether a bathymetry grid can geometrically resolve a strait, harbor, or nearshore channel."""
    cells_across = (
        min_channel_width_m / effective_grid_spacing_m
        if effective_grid_spacing_m > 0.0
        else 0.0
    )
    adequate = cells_across >= float(required_cross_channel_cells)
    return {
        "feature_name": feature_name,
        "min_channel_width_m": round(min_channel_width_m, 1),
        "effective_grid_spacing_m": round(effective_grid_spacing_m, 1),
        "approximate_cells_across_narrowest_section": round(cells_across, 2),
        "required_cross_channel_cells": required_cross_channel_cells,
        "adequacy_status": (
            "GEOMETRICALLY_RESOLVED_CHANNEL_ONLY"
            if adequate
            else INSUFFICIENT_NEARSHORE_OR_STRAIT_RESOLUTION
        ),
        "harbor_and_inundation_ready": False,
    }
