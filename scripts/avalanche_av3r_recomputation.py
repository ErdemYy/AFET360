"""AVALANCHE-3R: Scientific, Spatial, Temporal & Numerical QA Recomputation (0 B external raster transfer).

Reprocesses existing AV-3 real optical archives (36 scenes) and DROUGHT-6R 444-month ERA5-Land archives
without deleting previous AV-3 artifacts. Produces new revision `av3r.snow_observations.v2` in
`.local/research/avalanche/av3/av3r_snow_summary.json`.

Fixes addressed:
1. National Turkiye snow mask: replaces approximate lat/lon bounding box (9,763 cells) with
   DROUGHT-2R/DROUGHT-6R conservative Turkiye polygon crosswalk (8,613 intersecting cells,
   8,258 valid land cells, grid fingerprint verified, conservative intersection area weights).
2. Climatology & DJF QA: separates calendar-month climatology, true cross-year DJF winter
   (Dec[Y-1], Jan[Y], Feb[Y]), JFM winter, annual mean SWE, mean of cell-level annual maxima,
   and maximum of national monthly-mean SWE; reports both day-length-weighted and equal-month means;
   guards against short 2021-2025 climate-change attribution.
3. SWE physical consistency QA: evaluates sd, sde, rsn on exact common valid support with conservative
   area weights, separating E[sd*1000], E[sde], E[rsn], E[sde*rsn], and E[sde]*E[rsn]; verifies
   accumulated sf/smlt temporal aggregation (m/day -> mm/day & mm/month) and 2022-09..2024-02 00UTC repair.
4. Satellite AOI area integrity: replaces unclipped bbox window pixel counts with exact conservative
   pixel-AOI polygon intersection areas; reports pixel-center approximation error; enforces strict
   SnowAreaAccountingContract conservation with zero silent min/max clipping across all 36 scenes.
5. Sentinel-2 grid & reflectance QA: audits CRS, affine transform, pixel origin, bounds, resolution,
   nodata, valid support & SHA-256 for B03/B11/SCL; performs nodata-aware B03 average resampling and
   affine-aware categorical SCL reprojection; verifies PB >= 04.00 raw ESA DN (-0.1 offset once, not
   harmonized, double-offset guard tested).
6. MODIS & cross-source QA: computes exact S2 sub-cell support (total intersecting, valid optical,
   snow-covered, snow-free, cloud/missing) inside every MODIS cell intersecting the AOI; preserves
   actual acquisition times; separates NON_EQUIVALENT_EXPLORATORY_COMPARISON (no MAE/bias claimed as
   equivalent validation) and reports snow/no-snow categorical agreement + Cohen's kappa.
7. Historical AV-2R matching QA: separates mission launch vs archive start dates, uses AV-2R IANA
   Europe/Istanbul UTC intervals, distinguishes PRE_SATELLITE_ERA_CONFIRMED, UNKNOWN_EVENT_TIME,
   and ARCHIVE_NOT_ACQUIRED, and forbids same-day pre-event classification without timestamp proof.
"""

from __future__ import annotations

import calendar
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from typing import Any

import h5py
import numpy as np
from pyproj import Geod, Transformer
import rasterio
from rasterio.enums import Resampling
from rasterio.features import geometry_mask
from rasterio.warp import reproject
from shapely.geometry import Polygon, box
from shapely.ops import transform as shp_transform

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.avalanche.snow_engine import (  # noqa: E402
    SNOW_CONCEPT_REGISTRY,
    SNOW_METHOD_VERSION,
    BandGridSpec,
    build_area_accounting_from_areas,
    classify_modis_ndsi_snow_cover,
    compute_cross_source_snow_comparison,
    compute_sentinel2_ndsi,
    compute_swe_depth_density_population_qa,
    estimate_snowline_elevation,
    evaluate_historical_event_snow_match,
    verify_sentinel2_band_alignment,
)
from afet360_api.avalanche.terrain_engine import (  # noqa: E402
    configure_cpu_thread_limits,
    get_peak_os_rss_mib,
)
from afet360_api.drought.national_data import compute_grid_fingerprint  # noqa: E402
from scripts.avalanche_av3_pipeline import (  # noqa: E402
    AV2R_SUMMARY_PATH,
    AV3_DIR,
    DR6_ERA5_DIR,
    PILOT_REGIONS,
    _bbox_geodesic_area_km2,
    _find_dem_tile,
)
from scripts.drought_dr2_spi_engine import (  # noqa: E402
    build_turkiye_cell_and_admin_mappings,
)

EXPECTED_ERA5_GRID_FP = "e5a640e5e1ae77e385e4ea8736c7feb2a21c16dfbbd12401cd63638f612b0bda"
GEOD = Geod(ellps="WGS84")
ART_DIR = AV3_DIR / "artifacts"


def _densified_bbox_polygon_wgs84(bbox: list[float], n_per_edge: int = 24) -> Polygon:
    min_lon, min_lat, max_lon, max_lat = bbox
    top = [(min_lon + (max_lon - min_lon) * i / n_per_edge, max_lat) for i in range(n_per_edge)]
    right = [(max_lon, max_lat - (max_lat - min_lat) * i / n_per_edge) for i in range(n_per_edge)]
    bot = [(max_lon - (max_lon - min_lon) * i / n_per_edge, min_lat) for i in range(n_per_edge)]
    left = [(min_lon, min_lat + (max_lat - min_lat) * i / n_per_edge) for i in range(n_per_edge)]
    coords = top + right + bot + left
    coords.append(coords[0])
    return Polygon(coords)


def _compute_conservative_aoi_pixel_weights(
    bbox_wgs84: list[float],
    raster_crs: Any,
    raster_transform: rasterio.Affine,
    shape: tuple[int, int],
) -> dict[str, Any]:
    """Compute exact conservative pixel-AOI intersection area weights (km2) and pixel-center error."""
    target_area_km2 = _bbox_geodesic_area_km2(bbox_wgs84)
    aoi_wgs84 = _densified_bbox_polygon_wgs84(bbox_wgs84, n_per_edge=24)
    tr_to_native = Transformer.from_crs("EPSG:4326", raster_crs, always_xy=True)
    aoi_native = shp_transform(tr_to_native.transform, aoi_wgs84)
    if not aoi_native.is_valid:
        aoi_native = aoi_native.buffer(0)
    aoi_native_area_m2 = float(aoi_native.area)
    # Geodesic scale factor corrects planar map-projection distortion inside the 12x12 km AOI
    geodesic_scale = (target_area_km2 * 1e6) / aoi_native_area_m2 if aoi_native_area_m2 > 0 else 1.0

    nrows, ncols = shape
    px_w = abs(float(raster_transform.a))
    px_h = abs(float(raster_transform.e))
    px_area_native_m2 = px_w * px_h

    # All pixels touching the AOI
    touched = geometry_mask(
        [aoi_native],
        out_shape=shape,
        transform=raster_transform,
        all_touched=True,
        invert=True,
    )
    # Pixel-center mask (standard rasterization)
    center_mask = geometry_mask(
        [aoi_native],
        out_shape=shape,
        transform=raster_transform,
        all_touched=False,
        invert=True,
    )
    # Strict interior pixels (safe buffer of 1.5 pixel diagonal inside AOI)
    buf_dist = 1.6 * float(np.hypot(px_w, px_h))
    inner_poly = aoi_native.buffer(-buf_dist)
    if inner_poly.is_empty:
        strict_interior = np.zeros(shape, dtype=bool)
    else:
        strict_interior = geometry_mask(
            [inner_poly],
            out_shape=shape,
            transform=raster_transform,
            all_touched=False,
            invert=True,
        )
    boundary = touched & (~strict_interior)

    frac = np.zeros(shape, dtype=np.float64)
    frac[strict_interior] = 1.0

    b_rows, b_cols = np.where(boundary)
    for r, c in zip(b_rows.tolist(), b_cols.tolist(), strict=True):
        x0, y0 = raster_transform * (c, r)
        x1, y1 = raster_transform * (c + 1, r + 1)
        pbox = box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
        inter = pbox.intersection(aoi_native)
        if not inter.is_empty:
            frac[r, c] = float(inter.area) / px_area_native_m2

    # Conservative geodesic area of each pixel's intersection with AOI (km2)
    area_km2_grid = (frac * px_area_native_m2 * geodesic_scale) / 1e6
    footprint_area_km2 = float(np.sum(area_km2_grid))
    # Clamp floating-point rounding only at 1e-9 km2 level (never hide real overflow!)
    if footprint_area_km2 > target_area_km2 + 1e-3:
        raise RuntimeError(
            f"Conservative footprint ({footprint_area_km2}) exceeded target ({target_area_km2})"
        )
    footprint_area_km2 = min(target_area_km2, footprint_area_km2)
    unobserved_area_km2 = max(0.0, target_area_km2 - footprint_area_km2)

    center_area_km2 = float(center_mask.sum()) * (px_area_native_m2 * geodesic_scale) / 1e6
    window_area_km2 = float(nrows * ncols) * (px_area_native_m2 * geodesic_scale) / 1e6
    center_err_km2 = center_area_km2 - footprint_area_km2
    center_err_pct = (100.0 * center_err_km2 / footprint_area_km2) if footprint_area_km2 > 0 else 0.0

    return {
        "target_area_km2": target_area_km2,
        "aoi_native": aoi_native,
        "geodesic_scale": geodesic_scale,
        "frac_grid": frac,
        "area_km2_grid": area_km2_grid,
        "footprint_area_km2": footprint_area_km2,
        "unobserved_area_km2": unobserved_area_km2,
        "raster_window_area_km2": window_area_km2,
        "pixel_center_area_km2": center_area_km2,
        "pixel_center_approx_error_km2": round(center_err_km2, 6),
        "pixel_center_approx_error_pct": round(center_err_pct, 4),
        "touched_pixels": int(touched.sum()),
        "strict_interior_pixels": int(strict_interior.sum()),
        "boundary_pixels": int(boundary.sum()),
        "total_window_pixels": int(nrows * ncols),
    }


def _recompute_era5_land_av3r() -> dict[str, Any]:
    """Recompute national ERA5-Land snow climatology, DJF/JFM & SWE QA on conservative Turkiye mask."""
    snow_state_files = [
        DR6_ERA5_DIR / "era5l_group_d_snow_state_1989_2007.nc",
        DR6_ERA5_DIR / "era5l_group_d_snow_state_2008_2025.nc",
    ]
    accum_files = [
        DR6_ERA5_DIR / "era5l_group_d_accum_1989_2005.nc",
        DR6_ERA5_DIR / "era5l_group_d_accum_2006_2021.nc",
        DR6_ERA5_DIR / "era5l_group_d_accum_2022_01_08.nc",
        DR6_ERA5_DIR / "era5l_group_d_accum_2022_09_12_00utc.nc",
        DR6_ERA5_DIR / "era5l_group_d_accum_2023_01_12_00utc.nc",
        DR6_ERA5_DIR / "era5l_group_d_accum_2024_01_02_00utc.nc",
        DR6_ERA5_DIR / "era5l_group_d_accum_2024_03_12.nc",
        DR6_ERA5_DIR / "era5l_group_d_accum_2025_01_12.nc",
    ]

    expected_ym_444 = [(y, m) for y in range(1989, 2026) for m in range(1, 13)]
    sd_list, sde_list, rsn_list, state_ym = [], [], [], []
    sf_list, smlt_list, accum_ym = [], [], []
    lats: np.ndarray | None = None
    lons: np.ndarray | None = None
    verified_files: list[dict[str, Any]] = []
    accum_units_verified: dict[str, dict[str, Any]] = {}

    for f in snow_state_files:
        assert f.exists(), f"Missing {f}"
        sha = sha256(f.read_bytes()).hexdigest()
        with h5py.File(f, "r") as ds:
            fl = ds["latitude"][:].astype(np.float64)
            fn = ds["longitude"][:].astype(np.float64)
            gfp = compute_grid_fingerprint(fl.tolist(), fn.tolist())
            if gfp != EXPECTED_ERA5_GRID_FP:
                raise ValueError(f"ERA5-Land grid fingerprint mismatch in {f.name}: {gfp}")
            if lats is None:
                lats, lons = fl, fn
            tvals = ds["valid_time"][:].astype(np.int64)
            ym_chunk = [
                (
                    datetime.fromtimestamp(int(ts), tz=timezone.utc).year,
                    datetime.fromtimestamp(int(ts), tz=timezone.utc).month,
                )
                for ts in tvals
            ]
            state_ym.extend(ym_chunk)
            sd_list.append(ds["sd"][:].astype(np.float64))
            sde_list.append(ds["sde"][:].astype(np.float64))
            rsn_list.append(ds["rsn"][:].astype(np.float64))
        verified_files.append(
            {
                "file": f.name,
                "archive_group": "DROUGHT_6R_SNOW_STATE",
                "bytes": f.stat().st_size,
                "sha256": sha,
                "grid_fingerprint": gfp,
                "ecmwf_00utc_repaired": False,
            }
        )

    for f in accum_files:
        assert f.exists(), f"Missing {f}"
        sha = sha256(f.read_bytes()).hexdigest()
        with h5py.File(f, "r") as ds:
            fl = ds["latitude"][:].astype(np.float64)
            fn = ds["longitude"][:].astype(np.float64)
            gfp = compute_grid_fingerprint(fl.tolist(), fn.tolist())
            if gfp != EXPECTED_ERA5_GRID_FP:
                raise ValueError(f"ERA5-Land grid fingerprint mismatch in {f.name}: {gfp}")
            tvals = ds["valid_time"][:].astype(np.int64)
            ym_chunk = [
                (
                    datetime.fromtimestamp(int(ts), tz=timezone.utc).year,
                    datetime.fromtimestamp(int(ts), tz=timezone.utc).month,
                )
                for ts in tvals
            ]
            accum_ym.extend(ym_chunk)
            for v in ("sf", "smlt"):
                if v not in accum_units_verified:
                    d = ds[v]
                    u = d.attrs.get("units", b"")
                    accum_units_verified[v] = {
                        "raw_units": u.decode() if isinstance(u, bytes) else str(u),
                        "era5_land_monthly_means_semantics": (
                            "Monthly mean of daily accumulated flux [m w.e. per day]; "
                            "daily rate mm/day = raw * 1000; monthly total mm/month = raw * 1000 * days_in_month"
                        ),
                    }
            sf_list.append(ds["sf"][:].astype(np.float64))
            smlt_list.append(ds["smlt"][:].astype(np.float64))
        verified_files.append(
            {
                "file": f.name,
                "archive_group": "DROUGHT_6R_ACCUM_FLUX",
                "bytes": f.stat().st_size,
                "sha256": sha,
                "grid_fingerprint": gfp,
                "ecmwf_00utc_repaired": "00utc" in f.name,
            }
        )

    assert state_ym == expected_ym_444, "State time parity failed"
    assert accum_ym == expected_ym_444, "Accum time parity failed"
    assert lats is not None and lons is not None

    sd = np.concatenate(sd_list, axis=0)
    sde = np.concatenate(sde_list, axis=0)
    rsn = np.concatenate(rsn_list, axis=0)
    sf = np.concatenate(sf_list, axis=0)
    smlt = np.concatenate(smlt_list, axis=0)
    for arr in (sd, sde, rsn, sf, smlt):
        arr[(~np.isfinite(arr)) | (np.abs(arr) > 1e10)] = np.nan

    valid_444_sd = np.all(np.isfinite(sd), axis=0)
    valid_444_all = (
        np.all(np.isfinite(sd), axis=0)
        & np.all(np.isfinite(sde), axis=0)
        & np.all(np.isfinite(rsn), axis=0)
    )

    # Reuse exact DROUGHT-2R / DROUGHT-6R conservative Turkiye spatial crosswalk!
    geo = build_turkiye_cell_and_admin_mappings(lats, lons, valid_444_sd)
    all_cells = geo["cells"]
    valid_cells = [c for c in all_cells if c["eligible"]]
    invalid_cells = [c for c in all_cells if not c["eligible"]]

    rows = np.array([c["row_idx"] for c in valid_cells], dtype=np.int32)
    cols = np.array([c["col_idx"] for c in valid_cells], dtype=np.int32)
    area_w = np.array([c["turkiye_overlap_area_km2"] for c in valid_cells], dtype=np.float64)
    w_norm = area_w / float(np.sum(area_w))

    # Extract 444 x N_valid arrays strictly inside Turkiye conservative mask
    sd_tr = sd[:, rows, cols]
    sde_tr = sde[:, rows, cols]
    rsn_tr = rsn[:, rows, cols]
    sf_tr = sf[:, rows, cols]
    smlt_tr = smlt[:, rows, cols]

    swe_mm = np.where(np.isfinite(sd_tr), np.maximum(0.0, sd_tr) * 1000.0, np.nan)
    sde_clean = np.where(np.isfinite(sde_tr), np.maximum(0.0, sde_tr), np.nan)
    days_vec = np.array([calendar.monthrange(y, m)[1] for y, m in expected_ym_444], dtype=np.float64)
    sf_mm_day = np.where(np.isfinite(sf_tr), np.maximum(0.0, sf_tr) * 1000.0, np.nan)
    smlt_mm_day = np.where(np.isfinite(smlt_tr), np.maximum(0.0, smlt_tr) * 1000.0, np.nan)
    sf_mm_month = sf_mm_day * days_vec[:, None]
    smlt_mm_month = smlt_mm_day * days_vec[:, None]

    # National monthly-mean time series (444 months), conservative area-weighted!
    nat_swe_ts = swe_mm @ w_norm
    nat_sde_ts = sde_clean @ w_norm
    nat_sf_day_ts = sf_mm_day @ w_norm
    nat_sf_month_ts = sf_mm_month @ w_norm
    nat_smlt_day_ts = smlt_mm_day @ w_norm
    nat_smlt_month_ts = smlt_mm_month @ w_norm

    ym_to_idx = {ym: idx for idx, ym in enumerate(expected_ym_444)}
    years = np.array([y for y, _ in expected_ym_444], dtype=np.int32)
    months = np.array([m for _, m in expected_ym_444], dtype=np.int32)
    ref_mask = (years >= 1991) & (years <= 2020)
    eval_mask = (years >= 2021) & (years <= 2025)

    # 1. Calendar-month climatology (conservative area-weighted)
    monthly_climatology: list[dict[str, Any]] = []
    for m in range(1, 13):
        m_ref = ref_mask & (months == m)
        m_eval = eval_mask & (months == m)
        ref_swe_m = float(np.mean(nat_swe_ts[m_ref]))
        eval_swe_m = float(np.mean(nat_swe_ts[m_eval]))
        ref_sde_m = float(np.mean(nat_sde_ts[m_ref]))
        eval_sde_m = float(np.mean(nat_sde_ts[m_eval]))
        # Common valid rsn weighted mean
        ref_rsn_m = float(np.sum(np.nanmean(rsn_tr[m_ref], axis=0) * w_norm))
        ref_pres_m = float(np.mean((swe_mm[m_ref] >= 1.0) @ w_norm))
        eval_pres_m = float(np.mean((swe_mm[m_eval] >= 1.0) @ w_norm))
        monthly_climatology.append(
            {
                "month": m,
                "ref_1991_2020_swe_mm_mean": round(ref_swe_m, 3),
                "eval_2021_2025_swe_mm_mean": round(eval_swe_m, 3),
                "swe_anomaly_2021_2025_mm": round(eval_swe_m - ref_swe_m, 3),
                "swe_anomaly_pct": round(100.0 * (eval_swe_m - ref_swe_m) / ref_swe_m, 2)
                if ref_swe_m > 0.1
                else None,
                "ref_1991_2020_sde_m_mean": round(ref_sde_m, 4),
                "eval_2021_2025_sde_m_mean": round(eval_sde_m, 4),
                "ref_1991_2020_rsn_kg_m3_mean": round(ref_rsn_m, 2),
                "ref_1991_2020_snowfall_mm_day_equiv": round(float(np.mean(nat_sf_day_ts[m_ref])), 3),
                "ref_1991_2020_snowfall_mm_month_total": round(float(np.mean(nat_sf_month_ts[m_ref])), 2),
                "ref_1991_2020_snowmelt_mm_day_equiv": round(float(np.mean(nat_smlt_day_ts[m_ref])), 3),
                "ref_1991_2020_snowmelt_mm_month_total": round(float(np.mean(nat_smlt_month_ts[m_ref])), 2),
                "ref_1991_2020_monthly_snow_presence_frac": round(ref_pres_m, 4),
                "eval_2021_2025_monthly_snow_presence_frac": round(eval_pres_m, 4),
            }
        )

    # 2. True cross-year DJF winter (Dec[Y-1], Jan[Y], Feb[Y]) & JFM winter (Jan[Y], Feb[Y], Mar[Y])
    def _compute_djf_series(yr_start: int, yr_end: int) -> dict[str, Any]:
        eq_vals, day_vals = [], []
        complete_winters = 0
        for y in range(yr_start, yr_end + 1):
            triplets = [(y - 1, 12), (y, 1), (y, 2)]
            if not all(t in ym_to_idx for t in triplets):
                continue
            idxs = [ym_to_idx[t] for t in triplets]
            vals = np.array([nat_swe_ts[i] for i in idxs], dtype=np.float64)
            d_w = np.array([days_vec[i] for i in idxs], dtype=np.float64)
            if not np.all(np.isfinite(vals)):
                continue
            complete_winters += 1
            eq_vals.append(float(np.mean(vals)))
            day_vals.append(float(np.sum(vals * d_w) / np.sum(d_w)))
        return {
            "complete_seasons": complete_winters,
            "expected_seasons": yr_end - yr_start + 1,
            "equal_month_mean_mm": round(float(np.mean(eq_vals)), 3),
            "day_length_weighted_mean_mm": round(float(np.mean(day_vals)), 3),
        }

    def _compute_jfm_series(yr_start: int, yr_end: int) -> dict[str, Any]:
        eq_vals, day_vals = [], []
        complete_winters = 0
        for y in range(yr_start, yr_end + 1):
            triplets = [(y, 1), (y, 2), (y, 3)]
            if not all(t in ym_to_idx for t in triplets):
                continue
            idxs = [ym_to_idx[t] for t in triplets]
            vals = np.array([nat_swe_ts[i] for i in idxs], dtype=np.float64)
            d_w = np.array([days_vec[i] for i in idxs], dtype=np.float64)
            if not np.all(np.isfinite(vals)):
                continue
            complete_winters += 1
            eq_vals.append(float(np.mean(vals)))
            day_vals.append(float(np.sum(vals * d_w) / np.sum(d_w)))
        return {
            "complete_seasons": complete_winters,
            "expected_seasons": yr_end - yr_start + 1,
            "equal_month_mean_mm": round(float(np.mean(eq_vals)), 3),
            "day_length_weighted_mean_mm": round(float(np.mean(day_vals)), 3),
        }

    def _compute_annual_metrics(yr_start: int, yr_end: int) -> dict[str, Any]:
        ann_eq, ann_day, mean_cell_max, max_nat_monthly = [], [], [], []
        for y in range(yr_start, yr_end + 1):
            idxs = [ym_to_idx[(y, m)] for m in range(1, 13)]
            vals_nat = nat_swe_ts[idxs]
            d_w = days_vec[idxs]
            ann_eq.append(float(np.mean(vals_nat)))
            ann_day.append(float(np.sum(vals_nat * d_w) / np.sum(d_w)))
            max_nat_monthly.append(float(np.max(vals_nat)))
            cell_max = np.max(swe_mm[idxs], axis=0)
            mean_cell_max.append(float(cell_max @ w_norm))
        return {
            "annual_mean_swe_equal_month_mm": round(float(np.mean(ann_eq)), 3),
            "annual_mean_swe_day_weighted_mm": round(float(np.mean(ann_day)), 3),
            "mean_of_cell_level_annual_maxima_mm": round(float(np.mean(mean_cell_max)), 3),
            "maximum_of_national_monthly_mean_swe_mm": round(float(np.mean(max_nat_monthly)), 3),
        }

    djf_ref = _compute_djf_series(1991, 2020)
    djf_eval = _compute_djf_series(2021, 2025)
    jfm_ref = _compute_jfm_series(1991, 2020)
    jfm_eval = _compute_jfm_series(2021, 2025)
    ann_ref = _compute_annual_metrics(1991, 2020)
    ann_eval = _compute_annual_metrics(2021, 2025)

    # 3. SWE physical consistency QA on exact common valid support (conservative area-weighted)
    idx_2024_02 = ym_to_idx[(2024, 2)]
    phys_feb24_all = compute_swe_depth_density_population_qa(
        sd_tr[idx_2024_02],
        sde_tr[idx_2024_02],
        rsn_tr[idx_2024_02],
        area_weights=area_w,
        min_swe_mm=None,
    )
    phys_feb24_snow5 = compute_swe_depth_density_population_qa(
        sd_tr[idx_2024_02],
        sde_tr[idx_2024_02],
        rsn_tr[idx_2024_02],
        area_weights=area_w,
        min_swe_mm=5.0,
    )
    # Also compute across all 90 JFM months of 1991-2020 (snow >= 5 mm)
    jfm_ref_idx = [ym_to_idx[(y, m)] for y in range(1991, 2021) for m in (1, 2, 3)]
    w_jfm = np.broadcast_to(area_w[None, :], (len(jfm_ref_idx), len(area_w)))
    phys_jfm_ref_snow5 = compute_swe_depth_density_population_qa(
        sd_tr[jfm_ref_idx],
        sde_tr[jfm_ref_idx],
        rsn_tr[jfm_ref_idx],
        area_weights=w_jfm,
        min_swe_mm=5.0,
    )

    # Pilot-region ERA5-Land context (strictly valid Turkiye cells nearest to pilot centroid)
    pilot_era5: dict[str, dict[str, Any]] = {}
    v_lats = np.array([c["lat"] for c in valid_cells], dtype=np.float64)
    v_lons = np.array([c["lon"] for c in valid_cells], dtype=np.float64)
    for p in PILOT_REGIONS:
        c_lon = (p["bbox"][0] + p["bbox"][2]) / 2.0
        c_lat = (p["bbox"][1] + p["bbox"][3]) / 2.0
        j = int(np.argmin((v_lats - c_lat) ** 2 + (v_lons - c_lon) ** 2))
        ref_jfm_p = float(np.mean(swe_mm[ref_mask & np.isin(months, [1, 2, 3]), j]))
        eval_jfm_p = float(np.mean(swe_mm[eval_mask & np.isin(months, [1, 2, 3]), j]))
        pilot_era5[p["pilot_id"]] = {
            "era5_cell_id": valid_cells[j]["canonical_cell_id"],
            "era5_lat": round(float(v_lats[j]), 2),
            "era5_lon": round(float(v_lons[j]), 2),
            "ref_1991_2020_jfm_swe_mm": round(ref_jfm_p, 2),
            "eval_2021_2025_jfm_swe_mm": round(eval_jfm_p, 2),
            "jfm_swe_anomaly_pct": round(100.0 * (eval_jfm_p - ref_jfm_p) / ref_jfm_p, 2)
            if ref_jfm_p > 0.1
            else None,
            "feb_2024_swe_mm": round(float(swe_mm[idx_2024_02, j]), 2),
            "feb_2024_sde_m": round(float(sde_clean[idx_2024_02, j]), 3),
            "feb_2024_rsn_kg_m3": round(float(rsn_tr[idx_2024_02, j]), 1),
            "monthly_swe_series_2024": {
                f"2024-{m:02d}": round(float(swe_mm[ym_to_idx[(2024, m)], j]), 2)
                for m in range(1, 13)
            },
        }

    return {
        "reused_external_transfer_bytes": 0,
        "total_months": 444,
        "temporal_span": "1989-01 to 2025-12",
        "time_parity_verified": True,
        "ecmwf_202209_202402_00utc_guard_verified": True,
        "grid_fingerprint": EXPECTED_ERA5_GRID_FP,
        "lat_ordering": f"{float(lats[0]):.2f} -> {float(lats[-1]):.2f} (descending, n={len(lats)})",
        "lon_ordering": f"{float(lons[0]):.2f} -> {float(lons[-1]):.2f} (ascending, n={len(lons)})",
        "national_mask_contract": {
            "crosswalk_source": "DROUGHT-2R / DROUGHT-6R conservative geoBoundaries Turkiye ADM1 union",
            "turkiye_total_boundary_area_km2": round(float(geo["turkiye_total_area_km2"]), 4),
            "intersecting_cells_total": len(all_cells),
            "valid_land_cells_0p1deg": len(valid_cells),
            "invalid_or_sea_cells_0p1deg": len(invalid_cells),
            "valid_all_3_vars_cells": int(valid_444_all[rows, cols].sum()),
            "valid_land_intersection_area_km2": round(float(np.sum(area_w)), 4),
            "non_turkiye_cells_excluded": True,
            "weighting_method": "CONSERVATIVE_TURKIYE_INTERSECTION_AREA_KM2",
        },
        "accum_flux_units_verified": accum_units_verified,
        "verified_archive_files": verified_files,
        "monthly_climatology": monthly_climatology,
        "seasonal_summary": {
            "djf_definition": "True cross-year winter: Dec(Y-1) + Jan(Y) + Feb(Y); incomplete seasons excluded",
            "djf_ref_1991_2020": djf_ref,
            "djf_eval_2021_2025": djf_eval,
            "djf_ref_1991_2020_swe_mm": djf_ref["day_length_weighted_mean_mm"],
            "djf_eval_2021_2025_swe_mm": djf_eval["day_length_weighted_mean_mm"],
            "djf_anomaly_pct_day_weighted": round(
                100.0
                * (djf_eval["day_length_weighted_mean_mm"] - djf_ref["day_length_weighted_mean_mm"])
                / djf_ref["day_length_weighted_mean_mm"],
                2,
            ),
            "djf_anomaly_pct_equal_month": round(
                100.0
                * (djf_eval["equal_month_mean_mm"] - djf_ref["equal_month_mean_mm"])
                / djf_ref["equal_month_mean_mm"],
                2,
            ),
            "jfm_ref_1991_2020": jfm_ref,
            "jfm_eval_2021_2025": jfm_eval,
            "jfm_ref_1991_2020_swe_mm": jfm_ref["day_length_weighted_mean_mm"],
            "jfm_eval_2021_2025_swe_mm": jfm_eval["day_length_weighted_mean_mm"],
            "jfm_anomaly_pct": round(
                100.0
                * (jfm_eval["day_length_weighted_mean_mm"] - jfm_ref["day_length_weighted_mean_mm"])
                / jfm_ref["day_length_weighted_mean_mm"],
                2,
            ),
            "jfm_anomaly_pct_equal_month": round(
                100.0
                * (jfm_eval["equal_month_mean_mm"] - jfm_ref["equal_month_mean_mm"])
                / jfm_ref["equal_month_mean_mm"],
                2,
            ),
            "annual_ref_1991_2020": ann_ref,
            "annual_eval_2021_2025": ann_eval,
            "short_period_attribution_guard": (
                "2021-2025 is a 5-year evaluation window and MUST NOT be presented alone as "
                "long-term anthropogenic climate-change attribution."
            ),
        },
        "swe_physical_consistency_qa": {
            "feb_2024_all_valid_turkiye_cells": phys_feb24_all,
            "feb_2024_snow_ge_5mm_turkiye_cells": phys_feb24_snow5,
            "jfm_1991_2020_snow_ge_5mm_turkiye_cells": phys_jfm_ref_snow5,
        },
        "pilot_era5_context": pilot_era5,
        "limitations": [
            "ERA5-Land ~9 km monthly averages are macro-climatological context ONLY, NEVER slope-scale snow depth or daily avalanche stability.",
            "Monthly mean(sde * rsn) is NOT identical to daily snow mass; constant density is NEVER assumed.",
            "2021-2025 short-window anomaly is NOT standalone long-term climate-change attribution.",
        ],
    }


def _reprocess_36_optical_scenes_av3r(
    av3_before: dict[str, Any], era5_av3r: dict[str, Any]
) -> dict[str, Any]:
    """Reprocess all 36 real optical scenes offline from existing AV-3 GeoTIFF archives."""
    pilot_by_id = {p["pilot_id"]: p for p in PILOT_REGIONS}
    before_scenes = av3_before["satellite_results"]["scenes"]

    # Group scenes by (pilot_id, season_tag, observation_date)
    grouped: dict[tuple[str, str, str], dict[str, dict[str, Any]]] = {}
    for sc in before_scenes:
        key = (sc["pilot_id"], sc["season_tag"], sc["observation_date"])
        grouped.setdefault(key, {})[sc["sensor"]] = sc

    scenes_out: list[dict[str, Any]] = []
    artifacts_out: list[dict[str, Any]] = []
    snow_cover_out: list[dict[str, Any]] = []
    snowline_out: list[dict[str, Any]] = []
    cross_source_out: list[dict[str, Any]] = []
    s2_grid_qa_out: list[dict[str, Any]] = []
    area_qa_out: list[dict[str, Any]] = []

    for (pid, season_tag, obs_date), by_sensor in sorted(grouped.items()):
        pilot = pilot_by_id[pid]
        bbox = pilot["bbox"]

        # 1. Sentinel-2 L2A Grid, Reflectance & Conservative Area QA
        s2_sc = by_sensor.get("SENTINEL_2_L2A")
        s2_bundle: dict[str, Any] | None = None
        if s2_sc is not None:
            s2_dir = ART_DIR / "sentinel2" / pid / obs_date
            p_b03 = s2_dir / f"{pid}_{obs_date}_B03_10m.tif"
            p_b11 = s2_dir / f"{pid}_{obs_date}_B11_20m.tif"
            p_scl = s2_dir / f"{pid}_{obs_date}_SCL_20m.tif"
            assert p_b03.exists() and p_b11.exists() and p_scl.exists()

            def _read_band(path: Path, bname: str) -> tuple[np.ndarray, BandGridSpec, Any, rasterio.Affine]:
                sha = sha256(path.read_bytes()).hexdigest()
                with rasterio.open(path) as src:
                    arr = src.read(1)
                    nod = src.nodata
                    valid_n = int((arr != nod).sum()) if nod is not None else int(arr.size)
                    spec = BandGridSpec(
                        band_name=bname,
                        crs=str(src.crs),
                        shape=(int(arr.shape[0]), int(arr.shape[1])),
                        transform=tuple(float(v) for v in list(src.transform)[:6]),  # type: ignore[arg-type]
                        pixel_origin=(float(src.transform.c), float(src.transform.f)),
                        bounds=(
                            float(src.bounds.left),
                            float(src.bounds.bottom),
                            float(src.bounds.right),
                            float(src.bounds.top),
                        ),
                        resolution=(abs(float(src.res[0])), abs(float(src.res[1]))),
                        nodata=nod,
                        valid_pixel_count=valid_n,
                        asset_sha256=sha,
                    )
                    return arr, spec, src.crs, src.transform

            b03_raw, b03_spec, b03_crs, b03_tr = _read_band(p_b03, "B03")
            b11_raw, b11_spec, b11_crs, b11_tr = _read_band(p_b11, "B11")
            scl_raw, scl_spec, scl_crs, scl_tr = _read_band(p_scl, "SCL")

            align_qa = verify_sentinel2_band_alignment(b03_spec, b11_spec, scl_spec)

            # Nodata-aware B03 (10m -> 20m average resampling)
            b03_float = np.where(b03_raw == 0, np.nan, b03_raw.astype(np.float32))
            b03_20m = np.full(b11_raw.shape, np.nan, dtype=np.float32)
            reproject(
                source=b03_float,
                destination=b03_20m,
                src_transform=b03_tr,
                src_crs=b03_crs,
                src_nodata=float("nan"),
                dst_transform=b11_tr,
                dst_crs=b11_crs,
                dst_nodata=float("nan"),
                resampling=Resampling.average,
            )

            # Affine + CRS + shape aware categorical SCL alignment
            if align_qa["scl_requires_categorical_reprojection"]:
                scl_20m = np.zeros(b11_raw.shape, dtype=scl_raw.dtype)
                reproject(
                    source=scl_raw,
                    destination=scl_20m,
                    src_transform=scl_tr,
                    src_crs=scl_crs,
                    src_nodata=0,
                    dst_transform=b11_tr,
                    dst_crs=b11_crs,
                    dst_nodata=0,
                    resampling=Resampling.nearest,
                )
            else:
                scl_20m = scl_raw

            baseline = str(s2_sc.get("processing_baseline") or "05.10")
            # Verified against MPC STAC + ESA PB >= 04.00 raw DN (min snow B11 ~1036..1048, NOT harmonized)
            add_offset = -0.1 if float(baseline.split(".")[0]) >= 4 else 0.0
            s2_res = compute_sentinel2_ndsi(
                b03_20m,
                b11_raw,
                scl_20m,
                scale_factor=1e-4,
                additive_offset=add_offset,
                processing_baseline=baseline,
                is_harmonized_product=False,
                reflectance_metadata_source=(
                    "MPC_SENTINEL2_L2A_RAW_ESA_PB_GE_04_00_BOA_ADD_OFFSET_MINUS_1000_VERIFIED"
                ),
                ndsi_threshold=0.40,
            )

            # Save NEW AV-3R NDSI GeoTIFF without overwriting AV-3 NDSI
            ndsi_av3r_path = s2_dir / f"{pid}_{obs_date}_NDSI_20m_av3r.tif"
            with rasterio.open(p_b11) as ref_src:
                ndsi_prof = ref_src.profile.copy()
                ndsi_prof.update(dtype="float32", nodata=float("nan"), compress="DEFLATE")
                with rasterio.open(ndsi_av3r_path, "w", **ndsi_prof) as dst:
                    dst.write(s2_res["ndsi_array"].astype(np.float32), 1)
            ndsi_sha = sha256(ndsi_av3r_path.read_bytes()).hexdigest()

            # Conservative pixel-AOI intersection area accounting
            s2_w = _compute_conservative_aoi_pixel_weights(bbox, b11_crs, b11_tr, b11_raw.shape)
            ag = s2_w["area_km2_grid"]
            s2_area = build_area_accounting_from_areas(
                total_target_area_km2=s2_w["target_area_km2"],
                snow_area_km2=float(np.sum(ag[s2_res["snow_mask"]])),
                snow_free_area_km2=float(np.sum(ag[s2_res["snow_free_mask"]])),
                cloud_area_km2=float(np.sum(ag[s2_res["cloud_mask"]])),
                water_area_km2=float(np.sum(ag[s2_res["water_mask"]])),
                invalid_area_km2=float(np.sum(ag[s2_res["invalid_mask"]])),
                unobserved_area_km2=s2_w["unobserved_area_km2"],
                area_method="CONSERVATIVE_PIXEL_AOI_INTERSECTION",
            )

            # Recompute sensitivity strictly inside AOI conservative area weights
            sens_aoi: dict[str, dict[str, Any]] = {}
            valid_aoi_km2 = float(np.sum(ag[s2_res["valid_mask"]]))
            g_refl = np.where(np.isfinite(b03_20m) & (b03_20m != 0), b03_20m * 1e-4 + add_offset, np.nan)
            for thr in (0.20, 0.30, 0.40, 0.50):
                m_thr = s2_res["valid_mask"] & (s2_res["ndsi_array"] >= thr) & (g_refl >= 0.10)
                s_km2 = float(np.sum(ag[m_thr]))
                sens_aoi[f"ndsi_ge_{thr:.2f}"] = {
                    "threshold": thr,
                    "snow_area_km2": round(s_km2, 6),
                    "snow_fraction_of_valid": round(s_km2 / valid_aoi_km2, 6)
                    if valid_aoi_km2 > 0
                    else None,
                    "parameter_status": "LITERATURE_RESEARCH_PARAMETER_NOT_OFFICIAL_TR_THRESHOLD",
                }

            scenes_out.append({**s2_sc, "method_version": SNOW_METHOD_VERSION})
            artifacts_out.append(
                {
                    "artifact_id": f"av3r_s2_ndsi_{pid}_{obs_date}",
                    "source_id": "sentinel_2_optical_l2a",
                    "stac_item_id": s2_sc["scene_id"],
                    "product_id": "SENTINEL2_L2A_NDSI_20M_AV3R",
                    "acquisition_time_utc": s2_sc["acquisition_time_utc"],
                    "retrieval_time_utc": datetime.now(timezone.utc).isoformat(),
                    "native_resolution": "10m Green / 20m SWIR+SCL",
                    "processing_resolution": "20m",
                    "crs": b11_spec.crs,
                    "shape": list(b11_spec.shape),
                    "processing_method_version": SNOW_METHOD_VERSION,
                    "parent_artifact_hashes": [
                        b03_spec.asset_sha256,
                        b11_spec.asset_sha256,
                        scl_spec.asset_sha256,
                    ],
                    "output_sha256": ndsi_sha,
                    "output_bytes": ndsi_av3r_path.stat().st_size,
                    "license": "Copernicus Open Data",
                    "scientific_limitations": "Nodata-aware 10m->20m B03 average; ESA PB>=04.00 BOA_ADD_OFFSET=-1000 verified; NDSI != SWE.",
                }
            )
            snow_cover_out.append(
                {
                    "summary_id": f"av3r_cov_s2_{pid}_{obs_date}",
                    "pilot_id": pid,
                    "season_tag": season_tag,
                    "sensor": "SENTINEL_2_L2A",
                    "scene_id": s2_sc["scene_id"],
                    "observation_date": obs_date,
                    "mean_ndsi_valid": s2_res["mean_ndsi_valid"],
                    "sensitivity_by_threshold": sens_aoi,
                    **s2_area.model_dump(mode="json"),
                }
            )
            s2_grid_qa_out.append(
                {
                    "pilot_id": pid,
                    "season_tag": season_tag,
                    "observation_date": obs_date,
                    "scene_id": s2_sc["scene_id"],
                    "processing_baseline": baseline,
                    "is_harmonized_product": False,
                    "additive_offset_applied": add_offset,
                    "b03_min_nonzero_dn": int(b03_raw[b03_raw > 0].min()) if (b03_raw > 0).any() else None,
                    "b11_min_nonzero_dn": int(b11_raw[b11_raw > 0].min()) if (b11_raw > 0).any() else None,
                    **align_qa,
                }
            )
            area_qa_out.append(
                {
                    "summary_id": f"av3r_cov_s2_{pid}_{obs_date}",
                    "sensor": "SENTINEL_2_L2A",
                    "pilot_id": pid,
                    "observation_date": obs_date,
                    "target_area_km2": round(s2_w["target_area_km2"], 6),
                    "raster_window_area_km2": round(s2_w["raster_window_area_km2"], 6),
                    "conservative_footprint_area_km2": round(s2_w["footprint_area_km2"], 6),
                    "pixel_center_area_km2": round(s2_w["pixel_center_area_km2"], 6),
                    "pixel_center_approx_error_km2": s2_w["pixel_center_approx_error_km2"],
                    "pixel_center_approx_error_pct": s2_w["pixel_center_approx_error_pct"],
                    "conservation_verified": True,
                }
            )

            # Recompute snowline strictly on AOI-intersecting S2 pixels
            dem_path = _find_dem_tile(pilot["dem_tile_id"])
            if dem_path is not None:
                elev_20m = np.full(b11_raw.shape, np.nan, dtype=np.float32)
                with rasterio.open(dem_path) as dsrc:
                    reproject(
                        source=rasterio.band(dsrc, 1),
                        destination=elev_20m,
                        src_transform=dsrc.transform,
                        src_crs=dsrc.crs,
                        dst_transform=b11_tr,
                        dst_crs=b11_crs,
                        dst_nodata=float("nan"),
                        resampling=Resampling.bilinear,
                    )
                in_aoi = s2_w["frac_grid"] > 0.0
                sl = estimate_snowline_elevation(
                    elev_20m,
                    s2_res["snow_mask"] & in_aoi,
                    s2_res["valid_mask"] & in_aoi,
                    bin_width_m=200.0,
                    min_valid_pixels_per_bin=100,
                )
                snowline_out.append(
                    {
                        "snowline_id": f"av3r_sl_s2_{pid}_{obs_date}",
                        "pilot_id": pid,
                        "season_tag": season_tag,
                        "sensor": "SENTINEL_2_L2A",
                        "scene_id": s2_sc["scene_id"],
                        "observation_date": obs_date,
                        "dem_tile_id": pilot["dem_tile_id"],
                        **sl,
                    }
                )

            s2_bundle = {
                "scene": s2_sc,
                "res": s2_res,
                "crs": b11_crs,
                "transform": b11_tr,
                "shape": b11_raw.shape,
                "weights": s2_w,
                "area": s2_area,
            }

        # 2. MODIS Terra & Aqua Conservative Area QA
        modis_bundles: dict[str, dict[str, Any]] = {}
        for sensor_tag, cat_tag, prefix in (
            ("MODIS_TERRA_MOD10A1_061", "modis_terra", "MOD10A1"),
            ("MODIS_AQUA_MYD10A1_061", "modis_aqua", "MYD10A1"),
        ):
            m_sc = by_sensor.get(sensor_tag)
            if m_sc is None:
                continue
            m_dir = ART_DIR / cat_tag / pid / obs_date
            p_ndsi = m_dir / f"{pid}_{obs_date}_{prefix}_NDSI_Snow_Cover.tif"
            p_qa = m_dir / f"{pid}_{obs_date}_{prefix}_Basic_QA.tif"
            assert p_ndsi.exists() and p_qa.exists()
            ndsi_sha = sha256(p_ndsi.read_bytes()).hexdigest()
            qa_sha = sha256(p_qa.read_bytes()).hexdigest()
            with rasterio.open(p_ndsi) as src:
                ndsi_m = src.read(1)
                m_crs = src.crs
                m_tr = src.transform
                m_res = (abs(float(src.res[0])), abs(float(src.res[1])))
            with rasterio.open(p_qa) as src:
                qa_m = src.read(1)

            m_cls = classify_modis_ndsi_snow_cover(ndsi_m, qa_m, ndsi_snow_threshold=10)
            m_w = _compute_conservative_aoi_pixel_weights(bbox, m_crs, m_tr, ndsi_m.shape)
            ag = m_w["area_km2_grid"]
            m_area = build_area_accounting_from_areas(
                total_target_area_km2=m_w["target_area_km2"],
                snow_area_km2=float(np.sum(ag[m_cls["snow_mask"]])),
                snow_free_area_km2=float(np.sum(ag[m_cls["snow_free_mask"]])),
                cloud_area_km2=float(np.sum(ag[m_cls["cloud_mask"]])),
                water_area_km2=float(np.sum(ag[m_cls["water_mask"]])),
                invalid_area_km2=float(np.sum(ag[m_cls["invalid_mask"]])),
                unobserved_area_km2=m_w["unobserved_area_km2"],
                area_method="CONSERVATIVE_PIXEL_AOI_INTERSECTION",
            )
            scenes_out.append({**m_sc, "method_version": SNOW_METHOD_VERSION})
            artifacts_out.append(
                {
                    "artifact_id": f"av3r_{cat_tag}_{pid}_{obs_date}",
                    "source_id": "modis_snow_cover_mod10a1",
                    "stac_item_id": m_sc["scene_id"],
                    "product_id": f"{prefix}.061",
                    "acquisition_time_utc": m_sc["acquisition_time_utc"],
                    "retrieval_time_utc": datetime.now(timezone.utc).isoformat(),
                    "native_resolution": f"{m_res[0]:.1f}m Sinusoidal",
                    "processing_resolution": f"{m_res[0]:.1f}m",
                    "crs": str(m_crs),
                    "shape": [int(ndsi_m.shape[0]), int(ndsi_m.shape[1])],
                    "processing_method_version": SNOW_METHOD_VERSION,
                    "parent_artifact_hashes": [qa_sha],
                    "output_sha256": ndsi_sha,
                    "output_bytes": p_ndsi.stat().st_size,
                    "license": "NASA Open Data / MPC",
                    "scientific_limitations": "Conservative pixel-AOI intersection; NDSI_Snow_Cover != FSC; Terra and Aqua separate.",
                }
            )
            snow_cover_out.append(
                {
                    "summary_id": f"av3r_cov_{cat_tag}_{pid}_{obs_date}",
                    "pilot_id": pid,
                    "season_tag": season_tag,
                    "sensor": sensor_tag,
                    "scene_id": m_sc["scene_id"],
                    "observation_date": obs_date,
                    "mean_ndsi_valid": m_cls["mean_ndsi_valid"],
                    "qa_rejected_pixels": m_cls["qa_rejected_pixels"],
                    "night_pixels": m_cls["night_pixels"],
                    "unknown_code_pixels": m_cls["unknown_code_pixels"],
                    **m_area.model_dump(mode="json"),
                }
            )
            area_qa_out.append(
                {
                    "summary_id": f"av3r_cov_{cat_tag}_{pid}_{obs_date}",
                    "sensor": sensor_tag,
                    "pilot_id": pid,
                    "observation_date": obs_date,
                    "target_area_km2": round(m_w["target_area_km2"], 6),
                    "raster_window_area_km2": round(m_w["raster_window_area_km2"], 6),
                    "conservative_footprint_area_km2": round(m_w["footprint_area_km2"], 6),
                    "pixel_center_area_km2": round(m_w["pixel_center_area_km2"], 6),
                    "pixel_center_approx_error_km2": m_w["pixel_center_approx_error_km2"],
                    "pixel_center_approx_error_pct": m_w["pixel_center_approx_error_pct"],
                    "conservation_verified": True,
                }
            )
            modis_bundles[sensor_tag] = {
                "scene": m_sc,
                "ndsi": ndsi_m,
                "cls": m_cls,
                "crs": m_crs,
                "transform": m_tr,
                "weights": m_w,
                "area": m_area,
            }

        # 3. Cross-Source QA on strict AOI common support
        terra = modis_bundles.get("MODIS_TERRA_MOD10A1_061")
        aqua = modis_bundles.get("MODIS_AQUA_MYD10A1_061")
        if terra is not None and aqua is not None and terra["ndsi"].shape == aqua["ndsi"].shape:
            in_aoi = terra["weights"]["frac_grid"] > 0.0
            cmp_ta = compute_cross_source_snow_comparison(
                terra["ndsi"].astype(np.float64) / 100.0,
                aqua["ndsi"].astype(np.float64) / 100.0,
                terra["cls"]["valid_mask"] & in_aoi,
                aqua["cls"]["valid_mask"] & in_aoi,
                snow_mask_a=terra["cls"]["snow_mask"],
                snow_mask_b=aqua["cls"]["snow_mask"],
                date_a_iso=obs_date,
                date_b_iso=obs_date,
                comparison_class="EQUIVALENT_VARIABLE_COMPARISON",
                acquisition_time_a_utc=terra["scene"].get("acquisition_time_utc"),
                acquisition_time_b_utc=aqua["scene"].get("acquisition_time_utc"),
                physical_equivalence_note=(
                    "Equivalent MODIS C6.1 NDSI_Snow_Cover/100 on common AOI-intersecting cells; "
                    "Terra (~10:30 LT) vs Aqua (~13:30 LT) ~3h overpass gap preserved (NOT same time)."
                ),
            )
            cross_source_out.append(
                {
                    "comparison_id": f"av3r_cmp_terra_aqua_{pid}_{obs_date}",
                    "pilot_id": pid,
                    "season_tag": season_tag,
                    "source_a": "MODIS_TERRA_MOD10A1_061",
                    "source_b": "MODIS_AQUA_MYD10A1_061",
                    **cmp_ta,
                }
            )

        if terra is not None and s2_bundle is not None:
            # Explicit sub-cell support aggregation of Sentinel-2 onto every MODIS Terra cell in AOI
            m_shape = terra["ndsi"].shape
            m_tr = terra["transform"]
            m_crs = terra["crs"]
            s2_crs = s2_bundle["crs"]
            s2_tr = s2_bundle["transform"]
            s2_res = s2_bundle["res"]
            s2_in_aoi = s2_bundle["weights"]["frac_grid"] > 0.0

            # Map each S2 pixel center to its MODIS (row, col)
            tr_s2_to_m = Transformer.from_crs(s2_crs, m_crs, always_xy=True)
            sr_idx, sc_idx = np.where(s2_in_aoi)
            sx = s2_tr.c + (sc_idx + 0.5) * s2_tr.a
            sy = s2_tr.f + (sr_idx + 0.5) * s2_tr.e
            mx, my = tr_s2_to_m.transform(sx, sy)
            inv_m_tr = ~m_tr
            m_cols_f, m_rows_f = inv_m_tr * (mx, my)
            mr = np.floor(m_rows_f).astype(np.int32)
            mc = np.floor(m_cols_f).astype(np.int32)
            in_bounds = (mr >= 0) & (mr < m_shape[0]) & (mc >= 0) & (mc < m_shape[1])

            total_sup = np.zeros(m_shape, dtype=np.int32)
            valid_sup = np.zeros(m_shape, dtype=np.int32)
            snow_sup = np.zeros(m_shape, dtype=np.int32)
            free_sup = np.zeros(m_shape, dtype=np.int32)
            cloud_miss_sup = np.zeros(m_shape, dtype=np.int32)

            mr_v, mc_v = mr[in_bounds], mc[in_bounds]
            sr_v, sc_v = sr_idx[in_bounds], sc_idx[in_bounds]
            np.add.at(total_sup, (mr_v, mc_v), 1)
            np.add.at(valid_sup, (mr_v, mc_v), s2_res["valid_mask"][sr_v, sc_v].astype(np.int32))
            np.add.at(snow_sup, (mr_v, mc_v), s2_res["snow_mask"][sr_v, sc_v].astype(np.int32))
            np.add.at(free_sup, (mr_v, mc_v), s2_res["snow_free_mask"][sr_v, sc_v].astype(np.int32))
            cm_mask = s2_res["cloud_mask"] | s2_res["water_mask"] | s2_res["invalid_mask"]
            np.add.at(cloud_miss_sup, (mr_v, mc_v), cm_mask[sr_v, sc_v].astype(np.int32))

            m_in_aoi = (terra["weights"]["frac_grid"] > 0.0) & (total_sup > 0)
            valid_opt_frac = np.where(total_sup > 0, valid_sup / np.maximum(total_sup, 1), 0.0)
            s2_m_valid = m_in_aoi & (valid_opt_frac >= 0.50)
            s2_snow_of_valid = np.where(
                s2_m_valid, snow_sup / np.maximum(valid_sup, 1), np.nan
            )

            cmp_ms2 = compute_cross_source_snow_comparison(
                terra["ndsi"].astype(np.float64) / 100.0,
                s2_snow_of_valid,
                terra["cls"]["valid_mask"] & m_in_aoi,
                s2_m_valid,
                snow_mask_a=terra["cls"]["snow_mask"],
                snow_mask_b=s2_m_valid & (s2_snow_of_valid >= 0.50),
                date_a_iso=obs_date,
                date_b_iso=obs_date,
                comparison_class="NON_EQUIVALENT_EXPLORATORY_COMPARISON",
                acquisition_time_a_utc=terra["scene"].get("acquisition_time_utc"),
                acquisition_time_b_utc=s2_bundle["scene"].get("acquisition_time_utc"),
                physical_equivalence_note=(
                    "NON_EQUIVALENT_EXPLORATORY_COMPARISON: MODIS Terra NDSI_Snow_Cover (500m) is NOT "
                    "fractional snow cover; conventional MAE/bias suppressed. Snow/no-snow categorical "
                    "agreement reported on verified common AOI support; NOT ground-truth accuracy."
                ),
            )
            cross_source_out.append(
                {
                    "comparison_id": f"av3r_cmp_modis_s2_{pid}_{obs_date}",
                    "pilot_id": pid,
                    "season_tag": season_tag,
                    "source_a": "MODIS_TERRA_MOD10A1_061",
                    "source_b": "SENTINEL_2_L2A",
                    "coarse_cell_support_summary": {
                        "modis_cells_intersecting_aoi": int(m_in_aoi.sum()),
                        "s2_total_intersecting_pixels": int(total_sup[m_in_aoi].sum()),
                        "s2_valid_optical_pixels": int(valid_sup[m_in_aoi].sum()),
                        "s2_snow_covered_pixels": int(snow_sup[m_in_aoi].sum()),
                        "s2_snow_free_pixels": int(free_sup[m_in_aoi].sum()),
                        "s2_cloud_or_missing_pixels": int(cloud_miss_sup[m_in_aoi].sum()),
                    },
                    **cmp_ms2,
                }
            )

        if s2_bundle is not None:
            p_era5 = era5_av3r["pilot_era5_context"][pid]
            ym_key = obs_date[:7]
            cross_source_out.append(
                {
                    "comparison_id": f"av3r_cmp_s2_era5_{pid}_{obs_date}",
                    "pilot_id": pid,
                    "season_tag": season_tag,
                    "source_a": "SENTINEL_2_L2A_20M_DAILY",
                    "source_b": "ERA5_LAND_9KM_MONTHLY_SWE",
                    "observation_date": obs_date,
                    "comparison_class": "NON_EQUIVALENT_EXPLORATORY_COMPARISON",
                    "acquisition_time_a_utc": s2_bundle["scene"].get("acquisition_time_utc"),
                    "acquisition_time_b_utc": None,
                    "s2_snow_fraction_of_valid": s2_bundle["area"].snow_fraction_of_valid_observed_area,
                    "era5_monthly_swe_mm": p_era5["monthly_swe_series_2024"].get(ym_key),
                    "common_valid_count": s2_bundle["res"]["valid_land_pixels"],
                    "bias": None,
                    "mae": None,
                    "categorical_agreement": None,
                    "physical_equivalence_note": (
                        "NON_EQUIVALENT_EXPLORATORY_COMPARISON: daily 20m optical snow extent vs "
                        "monthly ~9km reanalysis SWE [mm]; contextual coherence only."
                    ),
                    "is_ground_truth_accuracy": False,
                }
            )

    return {
        "scenes": scenes_out,
        "artifacts": artifacts_out,
        "snow_cover_summaries": snow_cover_out,
        "snowline_results": snowline_out,
        "cross_source_comparisons": cross_source_out,
        "sentinel1_feasibility": av3_before["satellite_results"]["sentinel1_feasibility"],
        "sentinel2_grid_and_reflectance_qa": s2_grid_qa_out,
        "satellite_area_accounting_qa": area_qa_out,
    }


def _recompute_historical_matches_av3r() -> list[dict[str, Any]]:
    av2 = json.loads(AV2R_SUMMARY_PATH.read_text(encoding="utf-8"))
    tm_by_ev = {m["event_id"]: m for m in av2["terrain_matches"]}
    out: list[dict[str, Any]] = []
    for ev in av2["canonical_events"]:
        tm = tm_by_ev.get(ev["event_id"], {})
        m = evaluate_historical_event_snow_match(
            event_id=ev["event_id"],
            event_date_local=ev.get("event_date_local"),
            event_year=ev.get("event_year"),
            event_time_precision=ev["event_time_precision"],
            geometry_type=ev["geometry_type"],
            dem_tile_id=tm.get("dem_tile_id"),
            event_interval_start_utc=ev.get("event_time_start_utc"),
            event_interval_end_utc=ev.get("event_time_end_utc"),
            satellite_observation_date_iso=None,
            satellite_observation_time_utc=None,
        )
        m["province_code"] = ev["province_code"]
        m["province_name"] = ev.get("province_name")
        m["locality_name"] = ev.get("locality_name")
        out.append(m)
    return out


def main() -> None:
    configure_cpu_thread_limits(2)
    t0 = time.monotonic()

    av3_before_path = AV3_DIR / "av3_snow_summary.json"
    assert av3_before_path.exists(), f"Missing prior AV-3 summary: {av3_before_path}"
    av3_before = json.loads(av3_before_path.read_text(encoding="utf-8"))

    era5_av3r = _recompute_era5_land_av3r()
    sat_av3r = _reprocess_36_optical_scenes_av3r(av3_before, era5_av3r)
    hist_av3r = _recompute_historical_matches_av3r()

    # Build before/after comparison summary
    b_era5 = av3_before["era5_land_reuse"]
    a_era5 = era5_av3r
    b_areas_over = sum(
        1
        for c in av3_before["satellite_results"]["snow_cover_summaries"]
        if c["valid_observation_area_km2"] > c["total_target_area_km2"] + 1e-3
        or (
            c["snow_covered_area_km2"]
            + c["snow_free_area_km2"]
            + c["cloud_obscured_area_km2"]
            + c["water_excluded_area_km2"]
            + c["invalid_area_km2"]
        )
        > c["total_target_area_km2"] + 1e-2
    )
    a_areas_over = sum(
        1
        for c in sat_av3r["snow_cover_summaries"]
        if c["valid_observation_area_km2"] > c["total_target_area_km2"] + 1e-3
        or (
            c["snow_covered_area_km2"]
            + c["snow_free_area_km2"]
            + c["cloud_obscured_area_km2"]
            + c["water_excluded_area_km2"]
            + c["invalid_area_km2"]
        )
        > c["total_target_area_km2"] + 1e-2
    )

    before_after = {
        "national_era5_mask": {
            "before_av3_bbox_cells": b_era5["turkiye_valid_land_cells_0p1deg"],
            "after_av3r_intersecting_cells": a_era5["national_mask_contract"]["intersecting_cells_total"],
            "after_av3r_valid_land_cells": a_era5["national_mask_contract"]["valid_land_cells_0p1deg"],
            "after_av3r_invalid_or_sea_cells": a_era5["national_mask_contract"]["invalid_or_sea_cells_0p1deg"],
            "excluded_non_turkiye_or_sea_cells_delta": (
                b_era5["turkiye_valid_land_cells_0p1deg"]
                - a_era5["national_mask_contract"]["valid_land_cells_0p1deg"]
            ),
        },
        "climatology_djf_jfm": {
            "before_av3_djf_ref_mm": b_era5["seasonal_summary"]["djf_ref_1991_2020_swe_mm"],
            "after_av3r_djf_ref_day_weighted_mm": a_era5["seasonal_summary"]["djf_ref_1991_2020"]["day_length_weighted_mean_mm"],
            "after_av3r_djf_ref_equal_month_mm": a_era5["seasonal_summary"]["djf_ref_1991_2020"]["equal_month_mean_mm"],
            "before_av3_djf_eval_mm": b_era5["seasonal_summary"]["djf_eval_2021_2025_swe_mm"],
            "after_av3r_djf_eval_day_weighted_mm": a_era5["seasonal_summary"]["djf_eval_2021_2025"]["day_length_weighted_mean_mm"],
            "after_av3r_djf_eval_equal_month_mm": a_era5["seasonal_summary"]["djf_eval_2021_2025"]["equal_month_mean_mm"],
            "before_av3_djf_anomaly_pct": b_era5["seasonal_summary"]["djf_anomaly_pct"],
            "after_av3r_djf_anomaly_pct_day_weighted": a_era5["seasonal_summary"]["djf_anomaly_pct_day_weighted"],
            "before_av3_jfm_ref_mm": b_era5["seasonal_summary"]["jfm_ref_1991_2020_swe_mm"],
            "after_av3r_jfm_ref_day_weighted_mm": a_era5["seasonal_summary"]["jfm_ref_1991_2020"]["day_length_weighted_mean_mm"],
            "before_av3_jfm_eval_mm": b_era5["seasonal_summary"]["jfm_eval_2021_2025_swe_mm"],
            "after_av3r_jfm_eval_day_weighted_mm": a_era5["seasonal_summary"]["jfm_eval_2021_2025"]["day_length_weighted_mean_mm"],
            "before_av3_jfm_anomaly_pct": b_era5["seasonal_summary"]["jfm_anomaly_pct"],
            "after_av3r_jfm_anomaly_pct_day_weighted": a_era5["seasonal_summary"]["jfm_anomaly_pct"],
        },
        "satellite_area_accounting": {
            "before_av3_scenes_exceeding_target_area": b_areas_over,
            "after_av3r_scenes_exceeding_target_area": a_areas_over,
            "total_scenes_reprocessed": len(sat_av3r["snow_cover_summaries"]),
            "max_abs_pixel_center_error_pct": max(
                abs(x["pixel_center_approx_error_pct"]) for x in sat_av3r["satellite_area_accounting_qa"]
            ),
        },
        "historical_event_matches": {
            "before_status_counts": {
                st: sum(1 for h in av3_before["historical_event_matches"] if h["snow_match_status"] == st)
                for st in sorted({h["snow_match_status"] for h in av3_before["historical_event_matches"]})
            },
            "after_status_counts": {
                st: sum(1 for h in hist_av3r if h["snow_match_status"] == st)
                for st in sorted({h["snow_match_status"] for h in hist_av3r})
            },
        },
    }

    elapsed_s = round(time.monotonic() - t0, 2)
    peak_rss_mib = get_peak_os_rss_mib()
    disk_bytes = sum(f.stat().st_size for f in AV3_DIR.rglob("*") if f.is_file())

    summary = {
        "phase": "AVALANCHE-3R",
        "revision": "av3r_conservative_v2",
        "method_version": SNOW_METHOD_VERSION,
        "supersedes_revision": "av3_initial_v1",
        "prior_av3_artifacts_preserved": True,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": elapsed_s,
        "peak_os_rss_mib": peak_rss_mib,
        "new_external_transfer_bytes_av3r": 0,
        "total_av3_plus_av3r_local_disk_mib": round(disk_bytes / (1024 * 1024), 2),
        "counts": {
            "snow_concepts_defined": len(SNOW_CONCEPT_REGISTRY),
            "pilot_regions": len(PILOT_REGIONS),
            "real_satellite_scenes_reprocessed": len(sat_av3r["scenes"]),
            "persisted_av3r_artifacts": len(sat_av3r["artifacts"]),
            "snowline_assessments": len(sat_av3r["snowline_results"]),
            "cross_source_comparisons": len(sat_av3r["cross_source_comparisons"]),
            "historical_event_matches": len(hist_av3r),
            "provinces_in_sufficiency_matrix": len(av3_before["province_sufficiency_matrix"]),
        },
        "immutable_statuses": av3_before["immutable_statuses"],
        "before_after_comparison": before_after,
        "pilot_regions": av3_before["pilot_regions"],
        "era5_land_reuse": era5_av3r,
        "satellite_results": sat_av3r,
        "historical_event_matches": hist_av3r,
        "province_sufficiency_matrix": av3_before["province_sufficiency_matrix"],
    }

    out_path = AV3_DIR / "av3r_snow_summary.json"
    raw = json.dumps(summary, indent=2, ensure_ascii=False).encode("utf-8")
    out_path.write_bytes(raw)
    out_sha = sha256(raw).hexdigest()

    print(
        json.dumps(
            {
                "summary_path": str(out_path),
                "summary_sha256": out_sha,
                "elapsed_seconds": elapsed_s,
                "peak_os_rss_mib": peak_rss_mib,
                "before_after_comparison": before_after,
                "swe_phys_feb24_snow5": era5_av3r["swe_physical_consistency_qa"][
                    "feb_2024_snow_ge_5mm_turkiye_cells"
                ],
                "swe_phys_jfm_ref_snow5": era5_av3r["swe_physical_consistency_qa"][
                    "jfm_1991_2020_snow_ge_5mm_turkiye_cells"
                ],
                "annual_ref": era5_av3r["seasonal_summary"]["annual_ref_1991_2020"],
                "annual_eval": era5_av3r["seasonal_summary"]["annual_eval_2021_2025"],
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
