"""AVALANCHE-1: Scientific Terrain Derivatives, Analytical Validation & Land-Cover Engine.

Enforces:
- Geodesic/metric local pixel spacing (NEVER treats EPSG:4326 degrees as meters;
  NEVER forces a single UTM zone across all of Turkiye).
- Nodata values are NEVER converted to 0 m elevation.
- Aspect is strictly NaN (NULL) on flat terrain (slope < 1e-6 deg).
- Explicit edge-halo masking prevents spurious boundary derivatives.
- Categorical WorldCover classes are NEVER bilinearly interpolated.
- Candidate terrain filter (28-55 deg + sensitivity bands 25-60 / 30-50 deg) is
  strictly labeled TERRAIN_RESEARCH_CANDIDATE_ONLY (NOT PRA / NOT active hazard).
"""

from __future__ import annotations

import ctypes
import math
import os
import sys
from typing import Any

import numpy as np
from pyproj import Geod

TERRAIN_METHOD_VERSION: str = "av1r.terrain_engine.horn1981_zt1987_riley1999.v2"
PRIMARY_CANDIDATE_SLOPE_BAND_DEG: tuple[float, float] = (28.0, 55.0)
SENSITIVITY_SLOPE_BANDS_DEG: dict[str, tuple[float, float]] = {
    "primary_28_55": (28.0, 55.0),
    "broad_25_60": (25.0, 60.0),
    "core_slab_30_50": (30.0, 50.0),
}

ESA_WORLDCOVER_CLASSES: dict[int, str] = {
    10: "Tree cover",
    20: "Shrubland",
    30: "Grassland",
    40: "Cropland",
    50: "Built-up",
    60: "Bare / sparse vegetation",
    70: "Snow and ice",
    80: "Permanent water bodies",
    90: "Herbaceous wetland",
    95: "Mangroves",
    100: "Moss and lichen",
}


def get_peak_os_rss_mib() -> float:
    """Return actual OS peak resident set size in MiB (Windows psapi / POSIX rusage)."""
    if sys.platform == "win32":

        class _PROCESS_MEMORY_COUNTERS(ctypes.Structure):
            _fields_ = [
                ("cb", ctypes.c_ulong),
                ("PageFaultCount", ctypes.c_ulong),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        counters = _PROCESS_MEMORY_COUNTERS()
        counters.cb = ctypes.sizeof(counters)
        windll = getattr(ctypes, "windll", None)
        if windll is not None:
            windll.kernel32.GetCurrentProcess.restype = ctypes.c_void_p
            windll.psapi.GetProcessMemoryInfo.argtypes = [
                ctypes.c_void_p,
                ctypes.POINTER(_PROCESS_MEMORY_COUNTERS),
                ctypes.c_ulong,
            ]
            windll.psapi.GetProcessMemoryInfo.restype = ctypes.c_int
            handle = windll.kernel32.GetCurrentProcess()
            if windll.psapi.GetProcessMemoryInfo(
                handle, ctypes.byref(counters), counters.cb
            ):
                return float(round(int(counters.PeakWorkingSetSize) / (1024 * 1024), 2))
        return 0.0
    import resource

    usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # Linux reports KiB, macOS reports bytes
    divisor = (1024 * 1024) if sys.platform == "darwin" else 1024
    return round(usage / divisor, 2)


def geodesic_pixel_spacings_m(
    latitudes_deg: np.ndarray,
    dlon_deg: float,
    dlat_deg: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Compute exact WGS84 geodesic dx_m(lat) and dy_m(lat) per row for geographic DEMs."""
    geod = Geod(ellps="WGS84")
    lats = np.asarray(latitudes_deg, dtype=np.float64)
    n = lats.shape[0]
    lons0 = np.zeros(n, dtype=np.float64)
    lons1 = np.full(n, abs(dlon_deg), dtype=np.float64)
    _, _, dx_m = geod.inv(lons0, lats, lons1, lats)
    half_dlat = abs(dlat_deg) * 0.5
    _, _, dy_m = geod.inv(
        lons0,
        np.clip(lats - half_dlat, -89.999, 89.999),
        lons0,
        np.clip(lats + half_dlat, -89.999, 89.999),
    )
    return dx_m.astype(np.float64), dy_m.astype(np.float64)


def compute_terrain_derivatives_block(
    elevation: np.ndarray,
    dx_m: float | np.ndarray,
    dy_m: float | np.ndarray,
    *,
    nodata: float | None = None,
    flat_slope_tol_deg: float = 1e-6,
) -> dict[str, np.ndarray]:
    """Compute 8 physical terrain research layers on a 2D elevation array.

    Methods:
    - Slope & Aspect: Horn (1981) 3x3 weighted finite difference.
    - Profile & Plan Curvature: Zevenbergen & Thorne (1987) 3x3 quadratic surface (m^-1).
    - TRI: Riley et al. (1999) 3x3 RMS elevation difference (m).
    - Local Relief: 3x3 max - min elevation range (m).
    - Validity Mask: uint8 (1=valid interior, 2=edge-halo masked, 0=nodata/invalid).

    Returns float32 arrays (uint8 for validity_mask) with NaN on invalid/edge pixels.
    """
    z = np.asarray(elevation, dtype=np.float64)
    if z.ndim != 2 or z.shape[0] < 3 or z.shape[1] < 3:
        raise ValueError(
            f"Elevation block must be 2D with shape >= (3,3), got {z.shape}"
        )

    valid_z = np.isfinite(z)
    if nodata is not None and math.isfinite(nodata):
        valid_z &= z != nodata
    z_clean = np.where(valid_z, z, np.nan)

    nrows, ncols = z_clean.shape
    slope = np.full((nrows, ncols), np.nan, dtype=np.float32)
    aspect = np.full((nrows, ncols), np.nan, dtype=np.float32)
    prof_curv = np.full((nrows, ncols), np.nan, dtype=np.float32)
    plan_curv = np.full((nrows, ncols), np.nan, dtype=np.float32)
    tri = np.full((nrows, ncols), np.nan, dtype=np.float32)
    relief = np.full((nrows, ncols), np.nan, dtype=np.float32)
    validity_mask = np.zeros((nrows, ncols), dtype=np.uint8)
    validity_mask[valid_z] = 2  # edge pixels start as edge-halo masked (2)

    # 3x3 neighborhood views (interior [1:-1, 1:-1])
    z1 = z_clean[:-2, :-2]
    z2 = z_clean[:-2, 1:-1]
    z3 = z_clean[:-2, 2:]
    z4 = z_clean[1:-1, :-2]
    z5 = z_clean[1:-1, 1:-1]
    z6 = z_clean[1:-1, 2:]
    z7 = z_clean[2:, :-2]
    z8 = z_clean[2:, 1:-1]
    z9 = z_clean[2:, 2:]

    nbr_valid = (
        np.isfinite(z1)
        & np.isfinite(z2)
        & np.isfinite(z3)
        & np.isfinite(z4)
        & np.isfinite(z5)
        & np.isfinite(z6)
        & np.isfinite(z7)
        & np.isfinite(z8)
        & np.isfinite(z9)
    )

    if np.ndim(dx_m) == 0:
        dx = np.full((nrows - 2, 1), float(dx_m), dtype=np.float64)
    else:
        dx = np.asarray(dx_m, dtype=np.float64)[1:-1, np.newaxis]
    if np.ndim(dy_m) == 0:
        dy = np.full((nrows - 2, 1), float(dy_m), dtype=np.float64)
    else:
        dy = np.asarray(dy_m, dtype=np.float64)[1:-1, np.newaxis]

    if np.any(dx <= 0) or np.any(dy <= 0):
        raise ValueError("dx_m and dy_m must be strictly positive metric distances")

    # Horn (1981) first derivatives (x increases East, y increases North so row index increases South)
    dz_dx = ((z3 + 2.0 * z6 + z9) - (z1 + 2.0 * z4 + z7)) / (8.0 * dx)
    dz_dy = ((z1 + 2.0 * z2 + z3) - (z7 + 2.0 * z8 + z9)) / (8.0 * dy)

    grad_sq = dz_dx * dz_dx + dz_dy * dz_dy
    grad = np.sqrt(grad_sq)
    slope_int = np.degrees(np.arctan(grad))

    # Aspect clockwise from North: North=0, East=90, South=180, West=270
    # Downslope vector is (-dz_dx, -dz_dy) in (East, North) coordinates
    aspect_rad = np.arctan2(-dz_dx, -dz_dy)
    aspect_int = np.degrees(aspect_rad) % 360.0
    # Flat terrain MUST remain NaN (NULL), never fabricated 0 deg!
    aspect_int = np.where(slope_int < flat_slope_tol_deg, np.nan, aspect_int)

    # Zevenbergen & Thorne (1987) curvature coefficients using local metric spacing
    # D = ((z4 + z6)/2 - z5) / dx^2, E = ((z2 + z8)/2 - z5) / dy^2
    # F = (-z1 + z3 + z7 - z9) / (4*dx*dy)
    # G = (z6 - z4) / (2*dx), H = (z2 - z8) / (2*dy)
    d_coef = ((z4 + z6) * 0.5 - z5) / (dx * dx)
    e_coef = ((z2 + z8) * 0.5 - z5) / (dy * dy)
    f_coef = (-z1 + z3 + z7 - z9) / (4.0 * dx * dy)
    g_coef = (z6 - z4) / (2.0 * dx)
    h_coef = (z2 - z8) / (2.0 * dy)
    p_sq = g_coef * g_coef + h_coef * h_coef

    with np.errstate(divide="ignore", invalid="ignore"):
        # Flat surfaces (p_sq <= 1e-12) have mathematically undefined directional
        # profile and plan curvature -> strictly NaN (NULL), NEVER fabricated 0.0!
        prof_int = np.where(
            p_sq > 1e-12,
            -2.0
            * (
                d_coef * g_coef * g_coef
                + e_coef * h_coef * h_coef
                + f_coef * g_coef * h_coef
            )
            / (p_sq * np.power(1.0 + p_sq, 1.5)),
            np.nan,
        )
        plan_int = np.where(
            p_sq > 1e-12,
            2.0
            * (
                d_coef * h_coef * h_coef
                + e_coef * g_coef * g_coef
                - f_coef * g_coef * h_coef
            )
            / np.power(p_sq, 1.5),
            np.nan,
        )

    # Riley et al. (1999) TRI: sqrt(sum((zi - z5)^2)) across 8 neighbors
    tri_int = np.sqrt(
        (z1 - z5) ** 2
        + (z2 - z5) ** 2
        + (z3 - z5) ** 2
        + (z4 - z5) ** 2
        + (z6 - z5) ** 2
        + (z7 - z5) ** 2
        + (z8 - z5) ** 2
        + (z9 - z5) ** 2
    )

    # 3x3 Local Relief (max - min) without allocating a 9x stack
    z_max = np.fmax(z1, z2)
    z_min = np.fmin(z1, z2)
    for zn in (z3, z4, z5, z6, z7, z8, z9):
        np.fmax(z_max, zn, out=z_max)
        np.fmin(z_min, zn, out=z_min)
    relief_int = z_max - z_min

    # Mask invalid neighborhoods strictly as NaN
    slope[1:-1, 1:-1] = np.where(nbr_valid, slope_int, np.nan).astype(np.float32)
    aspect[1:-1, 1:-1] = np.where(nbr_valid, aspect_int, np.nan).astype(np.float32)
    prof_curv[1:-1, 1:-1] = np.where(nbr_valid, prof_int, np.nan).astype(np.float32)
    plan_curv[1:-1, 1:-1] = np.where(nbr_valid, plan_int, np.nan).astype(np.float32)
    tri[1:-1, 1:-1] = np.where(nbr_valid, tri_int, np.nan).astype(np.float32)
    relief[1:-1, 1:-1] = np.where(nbr_valid, relief_int, np.nan).astype(np.float32)
    validity_mask[1:-1, 1:-1] = np.where(nbr_valid, 1, 0).astype(np.uint8)

    return {
        "elevation_m": z_clean.astype(np.float32),
        "slope_deg": slope,
        "aspect_deg": aspect,
        "profile_curvature_m_inv": prof_curv,
        "plan_curvature_m_inv": plan_curv,
        "tri_m": tri,
        "local_relief_m": relief,
        "validity_mask": validity_mask,
    }


def run_analytical_numerical_validation() -> dict[str, Any]:
    """Run all 8 synthetic analytical terrain QA tests (strictly fixture-only, never real data)."""
    results: dict[str, Any] = {
        "method_version": TERRAIN_METHOD_VERSION,
        "is_synthetic_test_fixture_only": True,
        "external_gdaldem_cli_comparison": "NOT_RUN_GDALDEM_CLI_NOT_INSTALLED",
        "tests": {},
    }
    dx = 30.0
    dy = 30.0
    n = 15
    xs = np.arange(n, dtype=np.float64) * dx
    ys = (n - 1 - np.arange(n, dtype=np.float64)) * dy  # North up
    xx, yy = np.meshgrid(xs, ys)

    # 1. Flat surface (slope=0, aspect=NaN, directional curvatures=NaN)
    flat = np.full((n, n), 1500.0, dtype=np.float64)
    out_flat = compute_terrain_derivatives_block(flat, dx, dy)
    inner = (slice(1, -1), slice(1, -1))
    results["tests"]["flat_surface"] = {
        "max_slope_abs_err_deg": float(np.max(np.abs(out_flat["slope_deg"][inner]))),
        "aspect_all_nan": bool(np.all(np.isnan(out_flat["aspect_deg"][inner]))),
        "profile_curvature_all_nan": bool(
            np.all(np.isnan(out_flat["profile_curvature_m_inv"][inner]))
        ),
        "plan_curvature_all_nan": bool(
            np.all(np.isnan(out_flat["plan_curvature_m_inv"][inner]))
        ),
        "max_tri_m": float(np.max(np.abs(out_flat["tri_m"][inner]))),
        "max_relief_m": float(np.max(np.abs(out_flat["local_relief_m"][inner]))),
        "passed": bool(
            np.max(np.abs(out_flat["slope_deg"][inner])) < 1e-6
            and np.all(np.isnan(out_flat["aspect_deg"][inner]))
            and np.all(np.isnan(out_flat["profile_curvature_m_inv"][inner]))
            and np.all(np.isnan(out_flat["plan_curvature_m_inv"][inner]))
            and np.max(np.abs(out_flat["tri_m"][inner])) < 1e-6
        ),
    }

    # 2. Constant tilted plane (35 deg rising East -> facing West = 270 deg)
    target_slope = 35.0
    plane = 1000.0 + math.tan(math.radians(target_slope)) * xx
    out_plane = compute_terrain_derivatives_block(plane, dx, dy)
    slope_err = float(np.max(np.abs(out_plane["slope_deg"][inner] - target_slope)))
    aspect_err = float(np.max(np.abs(out_plane["aspect_deg"][inner] - 270.0)))
    results["tests"]["constant_tilted_plane_35deg"] = {
        "expected_slope_deg": target_slope,
        "max_slope_abs_err_deg": slope_err,
        "expected_aspect_deg": 270.0,
        "max_aspect_abs_err_deg": aspect_err,
        "passed": bool(slope_err < 1e-4 and aspect_err < 1e-4),
    }

    # 3. Known 8 directional slopes (N, NE, E, SE, S, SW, W, NW)
    dir_checks: dict[str, float] = {}
    dir_ok = True
    for name, expected_az in [
        ("N", 0.0),
        ("NE", 45.0),
        ("E", 90.0),
        ("SE", 135.0),
        ("S", 180.0),
        ("SW", 225.0),
        ("W", 270.0),
        ("NW", 315.0),
    ]:
        # Downslope direction is expected_az -> upslope is expected_az + 180
        az_rad = math.radians(expected_az)
        z_dir = 1000.0 - 0.5 * (math.sin(az_rad) * xx + math.cos(az_rad) * yy)
        out_d = compute_terrain_derivatives_block(z_dir, dx, dy)
        got = float(out_d["aspect_deg"][7, 7])
        diff = abs(((got - expected_az + 180.0) % 360.0) - 180.0)
        dir_checks[name] = round(diff, 6)
        if diff > 1e-4:
            dir_ok = False
    results["tests"]["directional_slopes_8_compass"] = {
        "max_angular_err_by_dir_deg": dir_checks,
        "passed": dir_ok,
    }

    # 4. Concave bowl: z = a * ((x-x0)^2 + (y-y0)^2) -> exact analytical curvature verification (m^-1)
    a = 1e-4
    x0, y0 = xs[7], ys[7]
    bowl = 1500.0 + a * ((xx - x0) ** 2 + (yy - y0) ** 2)
    out_bowl = compute_terrain_derivatives_block(bowl, dx, dy)
    bowl_prof = float(out_bowl["profile_curvature_m_inv"][4, 4])
    bowl_plan = float(out_bowl["plan_curvature_m_inv"][4, 4])
    rx = float(xx[4, 4] - x0)
    ry = float(yy[4, 4] - y0)
    p2_bowl = (2.0 * a * rx) ** 2 + (2.0 * a * ry) ** 2
    expected_bowl_prof = -2.0 * a / ((1.0 + p2_bowl) ** 1.5)
    expected_bowl_plan = 2.0 * a / math.sqrt(p2_bowl)
    bowl_prof_err = abs(bowl_prof - expected_bowl_prof)
    bowl_plan_err = abs(bowl_plan - expected_bowl_plan)
    results["tests"]["concave_bowl"] = {
        "sample_profile_curvature_m_inv": bowl_prof,
        "expected_profile_curvature_m_inv": expected_bowl_prof,
        "profile_abs_err_m_inv": bowl_prof_err,
        "sample_plan_curvature_m_inv": bowl_plan,
        "expected_plan_curvature_m_inv": expected_bowl_plan,
        "plan_abs_err_m_inv": bowl_plan_err,
        "is_negative_concave": bool(bowl_prof < 0.0),
        "passed": bool(
            bowl_prof < 0.0 and bowl_prof_err < 1e-6 and bowl_plan_err < 1e-6
        ),
    }

    # 5. Convex dome: z = -a * ((x-x0)^2 + (y-y0)^2) -> exact analytical curvature verification (m^-1)
    dome = 2500.0 - a * ((xx - x0) ** 2 + (yy - y0) ** 2)
    out_dome = compute_terrain_derivatives_block(dome, dx, dy)
    dome_prof = float(out_dome["profile_curvature_m_inv"][4, 4])
    dome_plan = float(out_dome["plan_curvature_m_inv"][4, 4])
    expected_dome_prof = 2.0 * a / ((1.0 + p2_bowl) ** 1.5)
    expected_dome_plan = -2.0 * a / math.sqrt(p2_bowl)
    dome_prof_err = abs(dome_prof - expected_dome_prof)
    dome_plan_err = abs(dome_plan - expected_dome_plan)
    results["tests"]["convex_dome"] = {
        "sample_profile_curvature_m_inv": dome_prof,
        "expected_profile_curvature_m_inv": expected_dome_prof,
        "profile_abs_err_m_inv": dome_prof_err,
        "sample_plan_curvature_m_inv": dome_plan,
        "expected_plan_curvature_m_inv": expected_dome_plan,
        "plan_abs_err_m_inv": dome_plan_err,
        "is_positive_convex": bool(dome_prof > 0.0),
        "passed": bool(
            dome_prof > 0.0 and dome_prof_err < 1e-6 and dome_plan_err < 1e-6
        ),
    }

    # 6. Nodata gap propagation (nodata NEVER converted to 0 m)
    gap = plane.copy()
    gap[7, 7] = -9999.0
    out_gap = compute_terrain_derivatives_block(gap, dx, dy, nodata=-9999.0)
    nan_count_3x3 = int(np.sum(np.isnan(out_gap["slope_deg"][6:9, 6:9])))
    results["tests"]["nodata_gap_propagation"] = {
        "center_elevation_is_nan": bool(np.isnan(out_gap["elevation_m"][7, 7])),
        "affected_3x3_slope_nan_count": nan_count_3x3,
        "passed": bool(np.isnan(out_gap["elevation_m"][7, 7]) and nan_count_3x3 == 9),
    }

    # 7. Tile boundary edge-halo mask
    edge_top_val = int(np.unique(out_plane["validity_mask"][0, :])[0])
    edge_slope_nan = bool(np.all(np.isnan(out_plane["slope_deg"][0, :])))
    results["tests"]["tile_boundary_edge_mask"] = {
        "edge_mask_code": edge_top_val,
        "edge_slope_all_nan": edge_slope_nan,
        "passed": bool(edge_top_val == 2 and edge_slope_nan),
    }

    # 8. Different CRS parity (geographic EPSG:4326 geodesic spacing at 38.5N vs projected metric)
    lat0 = 38.5
    dlat = 1.0 / 3600.0
    dlon = 1.0 / 3600.0
    lats = lat0 + (n - 1 - np.arange(n, dtype=np.float64)) * dlat
    dx_geo, dy_geo = geodesic_pixel_spacings_m(lats, dlon, dlat)
    # Build identical 35-deg East-rising physical slope using local geodesic meters
    z_geo = 1000.0 + math.tan(math.radians(35.0)) * (
        np.arange(n, dtype=np.float64)[np.newaxis, :] * dx_geo[:, np.newaxis]
    )
    out_geo = compute_terrain_derivatives_block(z_geo, dx_geo, dy_geo)
    geo_slope_err = float(np.max(np.abs(out_geo["slope_deg"][inner] - 35.0)))
    results["tests"]["crs_geographic_vs_metric_parity"] = {
        "latitude_deg": lat0,
        "mean_dx_m": round(float(np.mean(dx_geo)), 3),
        "mean_dy_m": round(float(np.mean(dy_geo)), 3),
        "max_slope_abs_err_deg": geo_slope_err,
        "passed": bool(geo_slope_err < 1e-3),
    }

    # 9. Hyperbolic paraboloid (saddle): z = a * ((x-x0)^2 - (y-y0)^2)
    saddle = 1800.0 + a * ((xx - x0) ** 2 - (yy - y0) ** 2)
    out_saddle = compute_terrain_derivatives_block(saddle, dx, dy)
    # Along x-axis (y == y0, x != x0): upward concave in x (prof < 0), downward convex in y (plan < 0)
    sad_prof_x = float(out_saddle["profile_curvature_m_inv"][7, 4])
    sad_prof_y = float(out_saddle["profile_curvature_m_inv"][4, 7])
    results["tests"]["hyperbolic_saddle_units_and_signs"] = {
        "profile_curv_along_x_m_inv": sad_prof_x,
        "profile_curv_along_y_m_inv": sad_prof_y,
        "opposite_signs_verified": bool(sad_prof_x < 0.0 and sad_prof_y > 0.0),
        "passed": bool(sad_prof_x < 0.0 and sad_prof_y > 0.0),
    }

    # 10. Independent scalar reference implementation parity check (Horn 1981 + Z&T 1987 + Riley 1999)
    complex_dem = (
        1500.0
        + 0.42 * xx
        - 0.31 * yy
        + 1.5e-4 * (xx - x0) ** 2
        - 0.8e-4 * (yy - y0) ** 2
        + 0.5e-4 * (xx - x0) * (yy - y0)
    )
    out_vec = compute_terrain_derivatives_block(complex_dem, dx, dy)
    ref = compute_reference_horn_zt_pixel(complex_dem[4:7, 4:7], dx, dy)
    vec_vs_ref_errs = {
        "slope_deg": abs(float(out_vec["slope_deg"][5, 5]) - ref["slope_deg"]),
        "aspect_deg": abs(float(out_vec["aspect_deg"][5, 5]) - ref["aspect_deg"]),
        "profile_curvature_m_inv": abs(
            float(out_vec["profile_curvature_m_inv"][5, 5])
            - ref["profile_curvature_m_inv"]
        ),
        "plan_curvature_m_inv": abs(
            float(out_vec["plan_curvature_m_inv"][5, 5]) - ref["plan_curvature_m_inv"]
        ),
        "tri_m": abs(float(out_vec["tri_m"][5, 5]) - ref["tri_m"]),
        "local_relief_m": abs(
            float(out_vec["local_relief_m"][5, 5]) - ref["local_relief_m"]
        ),
    }
    results["tests"]["independent_scalar_reference_parity"] = {
        "max_abs_err_by_metric": {k: round(v, 8) for k, v in vec_vs_ref_errs.items()},
        "passed": bool(all(v < 1e-4 for v in vec_vs_ref_errs.values())),
    }

    # 11. Empty / all-nodata sample NULL guard (NEVER fabricate 0.0)
    all_nd = np.full((n, n), -9999.0, dtype=np.float64)
    out_nd = compute_terrain_derivatives_block(all_nd, dx, dy, nodata=-9999.0)
    mean_empty = compute_safe_masked_area_weighted_mean(
        out_nd["slope_deg"],
        np.ones((n, n), dtype=np.float64),
        out_nd["validity_mask"] == 1,
    )
    results["tests"]["empty_sample_null_guard"] = {
        "valid_interior_count": int(np.sum(out_nd["validity_mask"] == 1)),
        "area_weighted_mean_is_none": mean_empty is None,
        "passed": bool(
            int(np.sum(out_nd["validity_mask"] == 1)) == 0 and mean_empty is None
        ),
    }

    # 12. Identical numerator/denominator mask invariance check
    areas_unit = np.ones((n, n), dtype=np.float64)
    # 35 deg tilted plane with nodata hole -> interior mask excludes 9 pixels around hole
    mean_with_hole = compute_safe_masked_area_weighted_mean(
        out_gap["slope_deg"], areas_unit, out_gap["validity_mask"] == 1
    )
    hole_err = (
        abs(mean_with_hole - target_slope) if mean_with_hole is not None else 999.0
    )
    results["tests"]["identical_mask_numerator_denominator_check"] = {
        "expected_mean_slope_deg": target_slope,
        "computed_mean_slope_deg": round(mean_with_hole, 6)
        if mean_with_hole is not None
        else None,
        "abs_err_deg": round(hole_err, 6),
        "passed": bool(hole_err < 1e-4),
    }

    results["all_passed"] = all(t["passed"] for t in results["tests"].values())
    return results


def compute_safe_masked_area_weighted_mean(
    values: np.ndarray,
    areas: np.ndarray,
    valid_mask: np.ndarray,
) -> float | None:
    """Compute area-weighted mean using the exact same finite & valid mask for numerator and denominator.

    Returns None (NULL) when no valid positive-area samples exist (never fabricates 0.0).
    """
    mask = (
        np.asarray(valid_mask, dtype=bool)
        & np.isfinite(values)
        & np.isfinite(areas)
        & (areas > 0.0)
    )
    if not np.any(mask):
        return None
    w = np.asarray(areas, dtype=np.float64)[mask]
    v = np.asarray(values, dtype=np.float64)[mask]
    denom = float(np.sum(w, dtype=np.float64))
    if denom <= 0.0:
        return None
    return float(np.sum(v * w, dtype=np.float64) / denom)


def compute_reference_horn_zt_pixel(
    w3: np.ndarray, dx_m: float, dy_m: float
) -> dict[str, float]:
    """Independent scalar reference implementation of Horn (1981), Z&T (1987), Riley (1999) on a 3x3 window."""
    if w3.shape != (3, 3):
        raise ValueError("Expected 3x3 window")
    z1, z2, z3 = float(w3[0, 0]), float(w3[0, 1]), float(w3[0, 2])
    z4, z5, z6 = float(w3[1, 0]), float(w3[1, 1]), float(w3[1, 2])
    z7, z8, z9 = float(w3[2, 0]), float(w3[2, 1]), float(w3[2, 2])

    dz_dx = ((z3 + 2.0 * z6 + z9) - (z1 + 2.0 * z4 + z7)) / (8.0 * dx_m)
    dz_dy = ((z1 + 2.0 * z2 + z3) - (z7 + 2.0 * z8 + z9)) / (8.0 * dy_m)
    slope_deg = math.degrees(math.atan(math.hypot(dz_dx, dz_dy)))
    aspect_deg = (
        math.nan
        if slope_deg < 1e-6
        else (math.degrees(math.atan2(-dz_dx, -dz_dy)) % 360.0)
    )

    d_c = ((z4 + z6) * 0.5 - z5) / (dx_m * dx_m)
    e_c = ((z2 + z8) * 0.5 - z5) / (dy_m * dy_m)
    f_c = (-z1 + z3 + z7 - z9) / (4.0 * dx_m * dy_m)
    g_c = (z6 - z4) / (2.0 * dx_m)
    h_c = (z2 - z8) / (2.0 * dy_m)
    p2 = g_c * g_c + h_c * h_c
    if p2 > 1e-12:
        prof = (
            -2.0
            * (d_c * g_c * g_c + e_c * h_c * h_c + f_c * g_c * h_c)
            / (p2 * ((1.0 + p2) ** 1.5))
        )
        plan = (
            2.0
            * (d_c * h_c * h_c + e_c * g_c * g_c - f_c * g_c * h_c)
            / (p2**1.5)
        )
    else:
        prof = math.nan
        plan = math.nan

    tri = math.sqrt(sum((zi - z5) ** 2 for zi in (z1, z2, z3, z4, z6, z7, z8, z9)))
    relief = max(z1, z2, z3, z4, z5, z6, z7, z8, z9) - min(
        z1, z2, z3, z4, z5, z6, z7, z8, z9
    )
    return {
        "slope_deg": slope_deg,
        "aspect_deg": aspect_deg,
        "profile_curvature_m_inv": prof,
        "plan_curvature_m_inv": plan,
        "tri_m": tri,
        "local_relief_m": relief,
    }


def configure_cpu_thread_limits(max_threads: int = 2) -> None:
    """Enforce CPU-only <= 2 thread budget for BLAS/OpenMP/GDAL."""
    val = str(max_threads)
    os.environ["OMP_NUM_THREADS"] = val
    os.environ["OPENBLAS_NUM_THREADS"] = val
    os.environ["MKL_NUM_THREADS"] = val
    os.environ["NUMEXPR_NUM_THREADS"] = val
    os.environ["GDAL_NUM_THREADS"] = val
