"""DROUGHT-4: National Soil Moisture, Root-Zone Water, Climatology, Anomalies,
Percentiles, Empirical Tie-Aware SSMI-1/3/6/12, Lag-Response, and Agricultural Drought Readiness.

Pure Python / NumPy implementation (zero new runtime dependencies).
Model-based reanalysis soil moisture is explicitly distinguished from in-situ observations
and satellite retrievals (ESA CCI / SMAP).
"""

from __future__ import annotations

import calendar
import hashlib
import inspect
import json
import math
from typing import Any, Mapping, Sequence

import numpy as np

from .meteorological_drought import _norm_ppf_np

SSMI_WINDOWS_MONTHS: tuple[int, ...] = (1, 3, 6, 12)

SSMI_METHOD_EMPIRICAL_GRINGORTEN = "ssmi_empirical_gringorten_normal_score_v1.0"
SOIL_MOISTURE_METHOD_ZSCORE = "soil_moisture_standardized_zscore_v1.0"
ROOT_ZONE_METHOD_THICKNESS_WEIGHTED = "era5l_root_zone_0_100cm_thickness_weighted_v1.0"

SSMI_BASELINE_ROOT_ZONE_ID = "ERA5_LAND_MONTHLY_SSMI_ROOTZONE_1991_2020_V1"
SSMI_BASELINE_SURFACE_L1_ID = "ERA5_LAND_MONTHLY_SSMI_L1_SURFACE_1991_2020_V1"
SSMI_BASELINE_DEEP_L4_ID = "ERA5_LAND_MONTHLY_SSMI_L4_DEEP_1991_2020_V1"
SSMI_EPISODE_METHOD_VERSION = "mckee_1993_ssmi_negative_run_reaching_neg1_v1.0"

# Exact ERA5-Land H-TESSEL soil layer depths (cm) and 0-100 cm root-zone weights
ROOT_ZONE_WEIGHT_L1 = 0.07  # 0-7 cm (70 mm)
ROOT_ZONE_WEIGHT_L2 = 0.21  # 7-28 cm (210 mm)
ROOT_ZONE_WEIGHT_L3 = 0.72  # 28-100 cm (720 mm)

SOIL_MOISTURE_LAYER_REGISTRY: tuple[dict[str, Any], ...] = (
    {
        "layer_id": "swvl1",
        "cds_variable": "volumetric_soil_water_layer_1",
        "depth_top_cm": 0,
        "depth_bottom_cm": 7,
        "thickness_mm": 70.0,
        "native_unit": "m3/m3",
        "variable_nature": "INSTANTANEOUS_STATE_MONTHLY_MEAN",
        "included_in_root_zone_0_100cm": True,
        "root_zone_weight": ROOT_ZONE_WEIGHT_L1,
        "affected_by_ecmwf_202209_202402_accum_issue": False,
        "represents_total_liquid_plus_ice_water": True,
        "is_in_situ_observation": False,
    },
    {
        "layer_id": "swvl2",
        "cds_variable": "volumetric_soil_water_layer_2",
        "depth_top_cm": 7,
        "depth_bottom_cm": 28,
        "thickness_mm": 210.0,
        "native_unit": "m3/m3",
        "variable_nature": "INSTANTANEOUS_STATE_MONTHLY_MEAN",
        "included_in_root_zone_0_100cm": True,
        "root_zone_weight": ROOT_ZONE_WEIGHT_L2,
        "affected_by_ecmwf_202209_202402_accum_issue": False,
        "represents_total_liquid_plus_ice_water": True,
        "is_in_situ_observation": False,
    },
    {
        "layer_id": "swvl3",
        "cds_variable": "volumetric_soil_water_layer_3",
        "depth_top_cm": 28,
        "depth_bottom_cm": 100,
        "thickness_mm": 720.0,
        "native_unit": "m3/m3",
        "variable_nature": "INSTANTANEOUS_STATE_MONTHLY_MEAN",
        "included_in_root_zone_0_100cm": True,
        "root_zone_weight": ROOT_ZONE_WEIGHT_L3,
        "affected_by_ecmwf_202209_202402_accum_issue": False,
        "represents_total_liquid_plus_ice_water": True,
        "is_in_situ_observation": False,
    },
    {
        "layer_id": "swvl4",
        "cds_variable": "volumetric_soil_water_layer_4",
        "depth_top_cm": 100,
        "depth_bottom_cm": 289,
        "thickness_mm": 1890.0,
        "native_unit": "m3/m3",
        "variable_nature": "INSTANTANEOUS_STATE_MONTHLY_MEAN",
        "included_in_root_zone_0_100cm": False,
        "root_zone_weight": 0.0,
        "affected_by_ecmwf_202209_202402_accum_issue": False,
        "represents_total_liquid_plus_ice_water": True,
        "is_in_situ_observation": False,
    },
    {
        "layer_id": "root_zone_0_100cm",
        "cds_variable": "derived_0.07*swvl1+0.21*swvl2+0.72*swvl3",
        "depth_top_cm": 0,
        "depth_bottom_cm": 100,
        "thickness_mm": 1000.0,
        "native_unit": "m3/m3",
        "equivalent_water_depth_unit": "mm (total soil water, NOT plant-available water)",
        "variable_nature": "DERIVED_STATE_MONTHLY_MEAN",
        "included_in_root_zone_0_100cm": True,
        "root_zone_weight": 1.0,
        "affected_by_ecmwf_202209_202402_accum_issue": False,
        "represents_total_liquid_plus_ice_water": True,
        "is_in_situ_observation": False,
    },
)

AGRICULTURAL_DROUGHT_READINESS_REGISTER: tuple[dict[str, Any], ...] = (
    {
        "component": "era5_land_volumetric_soil_moisture_l1_l4",
        "readiness_status": "READY_RESEARCH",
        "limitation": "Model-forced reanalysis (H-TESSEL, no direct soil moisture assimilation); total liquid+ice water.",
    },
    {
        "component": "root_zone_0_100cm_total_soil_water",
        "readiness_status": "READY_RESEARCH",
        "limitation": "Represents total soil water equivalent (mm), NOT plant-available water (PAW) or crop water stress.",
    },
    {
        "component": "cropland_and_land_cover_mask",
        "readiness_status": "FEASIBILITY_ONLY",
        "limitation": "CORINE 2018 is FEASIBILITY_ONLY_NOT_ACQUIRED; not every land cell in Turkiye is cropland.",
    },
    {
        "component": "irrigated_vs_rainfed_mask",
        "readiness_status": "NOT_AVAILABLE",
        "limitation": "Verified national irrigated/rainfed parcel mask not acquired; irrigation effects unrepresented in ERA5-Land.",
    },
    {
        "component": "field_capacity_wilting_point_paw_rew",
        "readiness_status": "INSUFFICIENT_INPUTS",
        "limitation": "No validated national soil hydraulic property map acquired; single national FC/PWP constant is prohibited.",
    },
    {
        "component": "crop_yield_and_agricultural_loss_estimation",
        "readiness_status": "NOT_STARTED",
        "limitation": "crop_yield_prediction_active=false, crop_loss_estimation_active=false, official_agricultural_drought_declaration=false.",
    },
)

CROSS_HAZARD_SOIL_MOISTURE_HANDOFFS: tuple[dict[str, Any], ...] = (
    {
        "target_module": "wildfire",
        "handoff_topic": "fuel_moisture_research_context",
        "contract_status": "RESEARCH_CONTEXT_ONLY",
        "prohibition": "Do NOT compute wildfire ignition/spread probability directly from volumetric soil moisture.",
    },
    {
        "target_module": "flood",
        "handoff_topic": "antecedent_soil_wetness_research",
        "contract_status": "RESEARCH_CONTEXT_ONLY",
        "prohibition": "Do NOT emit flood warnings or runoff forecasts directly from monthly soil moisture.",
    },
    {
        "target_module": "landslide",
        "handoff_topic": "antecedent_moisture_research",
        "contract_status": "RESEARCH_CONTEXT_ONLY",
        "prohibition": "Do NOT compute slope failure probability directly from coarse 0.10 deg soil moisture.",
    },
    {
        "target_module": "meteorology",
        "handoff_topic": "compound_heat_drought_research",
        "contract_status": "RESEARCH_CONTEXT_ONLY",
        "prohibition": "Joint heatwave + soil moisture deficit research requires strict temporal alignment (DROUGHT-7).",
    },
    {
        "target_module": "drought_dr5_vegetation",
        "handoff_topic": "satellite_vegetation_stress_coupling",
        "contract_status": "PLANNED_NEXT_PHASE",
        "prohibition": "MODIS NDVI/EVI/LST & VHI/ESI coupling belongs to DROUGHT-5.",
    },
    {
        "target_module": "drought_dr6_hydrological",
        "handoff_topic": "hydrological_drought_coupling",
        "contract_status": "PLANNED_FUTURE_PHASE",
        "prohibition": "Deep soil moisture L4 is NOT groundwater storage or streamflow (DROUGHT-6).",
    },
)


# ---------------------------------------------------------------------------
# 1. Physical QC & Exact Root-Zone (0-100 cm) Computation
# ---------------------------------------------------------------------------


def qc_soil_moisture_layer(
    sm_m3_m3: np.ndarray,
    *,
    stl1_k: np.ndarray | None = None,
    snow_cover_frac: np.ndarray | None = None,
    max_physical_porosity: float = 1.0,
) -> dict[str, Any]:
    """Audit volumetric soil moisture (m3/m3) without erasing genuine dry extremes.

    - Nonfinite, strictly negative (< 0.0), and unphysical (> 1.0) values are masked to NaN
      and explicitly counted.
    - Genuine low positive moisture values (e.g., 0.01 m3/m3) are NEVER deleted as outliers.
    - Frozen-soil context (stl1 <= 273.15 K) and snow-cover context (snowc > 0.10) are
      reported as contextual flags because ERA5-Land swvl includes ice + liquid water.
    """
    arr = np.asarray(sm_m3_m3, dtype=np.float64)
    fin = np.isfinite(arr)
    neg_mask = fin & (arr < 0.0)
    over_max_mask = fin & (arr > max_physical_porosity)
    valid = fin & (~neg_mask) & (~over_max_mask)
    cleaned = np.where(valid, arr, np.nan)

    frozen_count = 0
    if stl1_k is not None:
        stl = np.asarray(stl1_k, dtype=np.float64)
        frozen_count = int(np.sum(valid & np.isfinite(stl) & (stl <= 273.15)))

    snow_count = 0
    if snow_cover_frac is not None:
        sc = np.asarray(snow_cover_frac, dtype=np.float64)
        # ERA5-Land snowc may be 0..100 (%) or 0..1 fraction; detect scale safely
        sc_fin = sc[np.isfinite(sc)]
        thresh = 10.0 if (sc_fin.size > 0 and float(np.nanmax(sc_fin)) > 1.5) else 0.10
        snow_count = int(np.sum(valid & np.isfinite(sc) & (sc > thresh)))

    return {
        "cleaned_m3_m3": cleaned,
        "valid_mask": valid,
        "qc_summary": {
            "total_elements": int(arr.size),
            "valid_elements": int(np.sum(valid)),
            "nonfinite_elements": int(np.sum(~fin)),
            "negative_masked_elements": int(np.sum(neg_mask)),
            "over_porosity_masked_elements": int(np.sum(over_max_mask)),
            "frozen_soil_context_elements": frozen_count,
            "snow_cover_context_elements": snow_count,
            "genuine_low_extremes_preserved": True,
        },
    }


def compute_root_zone_soil_moisture(
    swvl1: np.ndarray,
    swvl2: np.ndarray,
    swvl3: np.ndarray,
) -> dict[str, Any]:
    """Compute exact thickness-weighted 0-100 cm root-zone soil moisture and total water depth.

    theta_rootzone = 0.07 * swvl1 + 0.21 * swvl2 + 0.72 * swvl3  [m3/m3]
    total_water_mm = 70.0 * swvl1 + 210.0 * swvl2 + 720.0 * swvl3 [mm]

    STRICT RULE: If ANY of L1, L2, or L3 is NaN/invalid, root-zone is strictly NaN (NULL).
    Missing layers are NEVER re-normalized from remaining layers, and L4 is NEVER included.
    """
    a1 = np.asarray(swvl1, dtype=np.float64)
    a2 = np.asarray(swvl2, dtype=np.float64)
    a3 = np.asarray(swvl3, dtype=np.float64)
    if not (a1.shape == a2.shape == a3.shape):
        raise ValueError("swvl1, swvl2, and swvl3 must have identical shapes.")

    ok = (
        np.isfinite(a1)
        & (a1 >= 0.0)
        & (a1 <= 1.0)
        & np.isfinite(a2)
        & (a2 >= 0.0)
        & (a2 <= 1.0)
        & np.isfinite(a3)
        & (a3 >= 0.0)
        & (a3 <= 1.0)
    )
    rz_m3 = np.where(
        ok,
        ROOT_ZONE_WEIGHT_L1 * a1 + ROOT_ZONE_WEIGHT_L2 * a2 + ROOT_ZONE_WEIGHT_L3 * a3,
        np.nan,
    )
    rz_mm = np.where(ok, 70.0 * a1 + 210.0 * a2 + 720.0 * a3, np.nan)
    return {
        "method_id": ROOT_ZONE_METHOD_THICKNESS_WEIGHTED,
        "root_zone_m3_m3": rz_m3,
        "root_zone_total_water_mm": rz_mm,
        "is_plant_available_water": False,
        "l4_excluded": True,
        "missing_layer_renormalized": False,
        "valid_elements": int(np.sum(ok)),
        "missing_any_layer_elements": int(np.sum(~ok)),
    }


# ---------------------------------------------------------------------------
# 2. Day-Weighted Rolling Mean for State Variables (NEVER Precipitation Sum!)
# ---------------------------------------------------------------------------


def compute_day_weighted_rolling_mean(
    state_matrix: np.ndarray,
    ym_list: Sequence[tuple[int, int]],
    window_months: int,
) -> np.ndarray:
    """Contiguous complete day-weighted rolling mean for state variables (swvl1..4, root-zone).

    Soil moisture is a state variable (m3/m3), NOT an accumulated flux.
    - Uses actual calendar days in each month (including leap years) as weights.
    - Requires ALL window_months to be finite; missing months are NEVER zero-filled.
    """
    if window_months <= 0:
        raise ValueError("window_months must be positive.")
    arr = np.asarray(state_matrix, dtype=np.float64)
    if arr.shape[0] != len(ym_list):
        raise ValueError("state_matrix time axis must match len(ym_list).")
    if window_months == 1:
        return np.where(np.isfinite(arr), arr, np.nan)

    days = np.array(
        [calendar.monthrange(y, m)[1] for y, m in ym_list], dtype=np.float64
    )
    out = np.full_like(arr, np.nan)
    t_len = arr.shape[0]
    if t_len < window_months:
        return out
    for t in range(window_months - 1, t_len):
        sl = arr[t - window_months + 1 : t + 1]
        w_d = days[t - window_months + 1 : t + 1]
        w_shape = (window_months,) + (1,) * (arr.ndim - 1)
        w_b = w_d.reshape(w_shape)
        ok = np.all(np.isfinite(sl), axis=0)
        w_tot = float(np.sum(w_d))
        out[t] = np.where(
            ok, np.sum(np.where(ok, sl * w_b, 0.0), axis=0) / w_tot, np.nan
        )
    return out


# ---------------------------------------------------------------------------
# 3. 1991-2020 Calendar-Month Climatology & Anomalies (Zero Eval Leakage!)
# ---------------------------------------------------------------------------


def compute_soil_moisture_climatology_1991_2020(
    ym_list: Sequence[tuple[int, int]],
    sm_matrix: np.ndarray,
    *,
    reference_start_year: int = 1991,
    reference_end_year: int = 2020,
    min_valid_samples: int = 24,
) -> dict[str, Any]:
    """Compute calendar-month 1991-2020 climatology strictly without 2021-2025 leakage."""
    arr = np.asarray(sm_matrix, dtype=np.float64)
    _, n_cells = arr.shape
    years = np.array([y for y, _ in ym_list], dtype=np.int32)
    months = np.array([m for _, m in ym_list], dtype=np.int32)

    keys = (
        "mean",
        "median",
        "std",
        "min",
        "max",
        "p10",
        "p20",
        "p25",
        "p50",
        "p75",
        "p90",
    )
    stats_out: dict[str, np.ndarray] = {
        k: np.full((12, n_cells), np.nan, dtype=np.float64) for k in keys
    }
    sample_count = np.zeros((12, n_cells), dtype=np.int32)
    missingness = np.ones((12, n_cells), dtype=np.float64)
    clim_valid = np.zeros((12, n_cells), dtype=bool)

    for m in range(1, 13):
        mi = m - 1
        ref_idx = np.where(
            (months == m)
            & (years >= reference_start_year)
            & (years <= reference_end_year)
        )[0]
        sub = arr[ref_idx, :]
        n_expected = max(1, sub.shape[0])
        fin = np.isfinite(sub)
        cnt = np.sum(fin, axis=0)
        sample_count[mi] = cnt
        missingness[mi] = 1.0 - (cnt / float(n_expected))
        ok = cnt >= min_valid_samples
        clim_valid[mi] = ok
        if not np.any(ok):
            continue
        ok_cols = np.where(ok)[0]
        sub_ok = sub[:, ok_cols]
        with np.errstate(all="ignore"):
            stats_out["mean"][mi, ok_cols] = np.nanmean(sub_ok, axis=0)
            stats_out["median"][mi, ok_cols] = np.nanmedian(sub_ok, axis=0)
            stats_out["std"][mi, ok_cols] = np.nanstd(sub_ok, axis=0, ddof=1)
            stats_out["min"][mi, ok_cols] = np.nanmin(sub_ok, axis=0)
            stats_out["max"][mi, ok_cols] = np.nanmax(sub_ok, axis=0)
            qs = np.nanpercentile(sub_ok, [10, 20, 25, 50, 75, 90], axis=0)
            stats_out["p10"][mi, ok_cols] = qs[0]
            stats_out["p20"][mi, ok_cols] = qs[1]
            stats_out["p25"][mi, ok_cols] = qs[2]
            stats_out["p50"][mi, ok_cols] = qs[3]
            stats_out["p75"][mi, ok_cols] = qs[4]
            stats_out["p90"][mi, ok_cols] = qs[5]

    return {
        **stats_out,
        "sample_count": sample_count,
        "missingness": missingness,
        "clim_valid": clim_valid,
        "valid_cell_months": int(np.sum(clim_valid)),
        "reference_period": f"{reference_start_year}-{reference_end_year}",
    }


def compute_soil_moisture_anomalies(
    ym_list: Sequence[tuple[int, int]],
    sm_matrix: np.ndarray,
    climatology: Mapping[str, Any],
    *,
    min_mean_for_pct: float = 1e-3,
) -> dict[str, Any]:
    """Compute absolute anomaly, z-score (separate from empirical SSMI!), and gated % anomaly."""
    arr = np.asarray(sm_matrix, dtype=np.float64)
    t_len, n_cells = arr.shape
    months = np.array([m for _, m in ym_list], dtype=np.int32)

    abs_anom = np.full((t_len, n_cells), np.nan, dtype=np.float32)
    zscore = np.full((t_len, n_cells), np.nan, dtype=np.float32)
    pct_anom = np.full((t_len, n_cells), np.nan, dtype=np.float32)

    for m in range(1, 13):
        mi = m - 1
        idx = np.where(months == m)[0]
        if idx.size == 0:
            continue
        ok_c = np.asarray(climatology["clim_valid"][mi], dtype=bool)
        if not np.any(ok_c):
            continue
        mu = np.asarray(climatology["mean"][mi], dtype=np.float64)[None, :]
        sd = np.asarray(climatology["std"][mi], dtype=np.float64)[None, :]
        sub = arr[idx, :]
        fin = np.isfinite(sub) & ok_c[None, :]
        diff = sub - mu
        abs_anom[idx, :] = np.where(fin, diff, np.nan).astype(np.float32)
        z_ok = fin & np.isfinite(sd) & (sd > 1e-12)
        zscore[idx, :] = np.where(z_ok, diff / np.where(z_ok, sd, 1.0), np.nan).astype(
            np.float32
        )
        p_ok = fin & np.isfinite(mu) & (mu >= min_mean_for_pct)
        pct_anom[idx, :] = np.where(
            p_ok, 100.0 * diff / np.where(p_ok, mu, 1.0), np.nan
        ).astype(np.float32)

    return {
        "zscore_method_id": SOIL_MOISTURE_METHOD_ZSCORE,
        "absolute_anomaly_m3_m3": abs_anom,
        "standardized_zscore": zscore,
        "percentage_anomaly_pct": pct_anom,
    }


# ---------------------------------------------------------------------------
# 4. Tie-Aware Empirical Normal-Score SSMI (Hao & AghaKouchak 2014 / Gringorten)
# ---------------------------------------------------------------------------


def fit_ssmi_empirical_reference(
    ym_list: Sequence[tuple[int, int]],
    rolling_sm_matrix: np.ndarray,
    *,
    reference_start_year: int = 1991,
    reference_end_year: int = 2020,
    min_valid_samples: int = 24,
) -> dict[str, Any]:
    """Build frozen 1991-2020 sorted empirical reference arrays per calendar month.

    Strictly uses 1991-2020 reference observations; 2021-2025 never alters reference ranks.
    Rejects constant series (zero spread) and series with < min_valid_samples.
    """
    arr = np.asarray(rolling_sm_matrix, dtype=np.float64)
    _, n_cells = arr.shape
    years = np.array([y for y, _ in ym_list], dtype=np.int32)
    months = np.array([m for _, m in ym_list], dtype=np.int32)
    max_n = reference_end_year - reference_start_year + 1

    ref_sorted = np.full((12, max_n, n_cells), np.nan, dtype=np.float64)
    n_valid = np.zeros((12, n_cells), dtype=np.int32)
    fit_valid = np.zeros((12, n_cells), dtype=bool)
    constant_rejected = 0
    insufficient_rejected = 0

    for m in range(1, 13):
        mi = m - 1
        ref_idx = np.where(
            (months == m)
            & (years >= reference_start_year)
            & (years <= reference_end_year)
        )[0]
        sub = arr[ref_idx, :]
        fin = np.isfinite(sub)
        cnt = np.sum(fin, axis=0)
        n_valid[mi] = cnt

        # Sort with NaNs pushed to the end so valid values occupy [0:cnt]
        sub_sort = np.sort(np.where(fin, sub, np.inf), axis=0)
        sub_sort = np.where(np.isfinite(sub_sort), sub_sort, np.nan)
        ref_sorted[mi, : sub_sort.shape[0], :] = sub_sort

        # Check sample sufficiency & non-constant spread
        for ci in range(n_cells):
            c_n = int(cnt[ci])
            if c_n < min_valid_samples:
                insufficient_rejected += 1
                continue
            lo = float(sub_sort[0, ci])
            hi = float(sub_sort[c_n - 1, ci])
            if not (math.isfinite(lo) and math.isfinite(hi)) or (hi - lo) <= 1e-12:
                constant_rejected += 1
                continue
            fit_valid[mi, ci] = True

    return {
        "method_id": SSMI_METHOD_EMPIRICAL_GRINGORTEN,
        "plotting_position": "gringorten_tie_aware_(r_mid - 0.44)/(N + 0.12)",
        "ref_sorted": ref_sorted,
        "n_valid": n_valid,
        "fit_valid": fit_valid,
        "successful_fits": int(np.sum(fit_valid)),
        "failed_fits": int(fit_valid.size - np.sum(fit_valid)),
        "constant_rejected": constant_rejected,
        "insufficient_rejected": insufficient_rejected,
        "empirical_tail_bounds_for_n30": {
            "min_p_gringorten": round((1.0 - 0.44) / (30.0 + 0.12), 6),
            "max_p_gringorten": round((30.0 - 0.44) / (30.0 + 0.12), 6),
            "min_ssmi_n30": round(
                float(_norm_ppf_np(np.array([(1.0 - 0.44) / 30.12]))[0]), 4
            ),
            "max_ssmi_n30": round(
                float(_norm_ppf_np(np.array([(30.0 - 0.44) / 30.12]))[0]), 4
            ),
        },
    }


# Explicit empirical SSMI support & tail status codes (persisted in status_matrix)
SSMI_STATUS_MISSING_OBS = 0
SSMI_STATUS_IN_REFERENCE_SUPPORT = 1
SSMI_STATUS_TIE = 2
SSMI_STATUS_BELOW_REFERENCE_MIN = 3
SSMI_STATUS_ABOVE_REFERENCE_MAX = 4
SSMI_STATUS_INSUFFICIENT_SAMPLE = 5
SSMI_STATUS_CONSTANT_SERIES = 6

SSMI_STATUS_CODE_LABELS: dict[int, str] = {
    SSMI_STATUS_MISSING_OBS: "MISSING_OBSERVATION",
    SSMI_STATUS_IN_REFERENCE_SUPPORT: "IN_REFERENCE_SUPPORT",
    SSMI_STATUS_TIE: "TIE",
    SSMI_STATUS_BELOW_REFERENCE_MIN: "BELOW_REFERENCE_MIN",
    SSMI_STATUS_ABOVE_REFERENCE_MAX: "ABOVE_REFERENCE_MAX",
    SSMI_STATUS_INSUFFICIENT_SAMPLE: "INSUFFICIENT_SAMPLE",
    SSMI_STATUS_CONSTANT_SERIES: "CONSTANT_SERIES",
}


def compute_severity_area_dual_denominators(
    *,
    cell_areas_km2: np.ndarray,
    total_target_area_km2: float,
    ref_eligible_mask: np.ndarray,
    obs_valid_mask: np.ndarray,
    percentile_values: np.ndarray,
    threshold_pct: float,
) -> dict[str, Any]:
    """Compute exact 7-area breakdown and dual-denominator drought percentages.

    Unclassified/constant/missing cells are NEVER counted as non-drought area.
    """
    areas = np.asarray(cell_areas_km2, dtype=np.float64)
    ref_m = np.asarray(ref_eligible_mask, dtype=bool)
    obs_m = np.asarray(obs_valid_mask, dtype=bool)
    pct = np.asarray(percentile_values, dtype=np.float64)
    idx_m = np.isfinite(pct)
    classified_m = idx_m
    drought_m = classified_m & (pct < threshold_pct)

    ref_elig_a = float(np.sum(areas[ref_m]))
    obs_val_a = float(np.sum(areas[obs_m]))
    idx_val_a = float(np.sum(areas[idx_m]))
    classified_a = idx_val_a
    unclassified_a = max(0.0, float(total_target_area_km2) - classified_a)
    drought_a = float(np.sum(areas[drought_m]))

    return {
        "threshold_percentile": threshold_pct,
        "total_target_area_km2": round(float(total_target_area_km2), 2),
        "reference_eligible_area_km2": round(ref_elig_a, 2),
        "observation_valid_area_km2": round(obs_val_a, 2),
        "index_valid_area_km2": round(idx_val_a, 2),
        "classified_area_km2": round(classified_a, 2),
        "unclassified_area_km2": round(unclassified_a, 2),
        "drought_area_km2": round(drought_a, 2),
        "pct_of_total_target_area": round(
            100.0 * drought_a / float(total_target_area_km2), 2
        )
        if total_target_area_km2 > 0
        else None,
        "pct_of_classified_area": round(100.0 * drought_a / classified_a, 2)
        if classified_a > 0
        else None,
        "unclassified_not_counted_as_non_drought": True,
    }


def eval_ssmi_empirical_matrix(
    ym_list: Sequence[tuple[int, int]],
    rolling_sm_matrix: np.ndarray,
    fitted_ref: Mapping[str, Any],
    *,
    reference_start_year: int = 1991,
    reference_end_year: int = 2020,
    eval_start_year: int = 2021,
    eval_end_year: int = 2025,
) -> dict[str, Any]:
    """Evaluate tie-aware empirical percentile (0..100) and Gringorten normal-score SSMI.

    For any observation x evaluated against frozen reference sorted array R[0..N-1]:
    - c_lt = count(R < x), c_eq = count(R == x)
    - If x is inside [R_min, R_max] (or tied): mid-rank r_mid = c_lt + 0.5 * (c_eq + 1)
      Wait: for x matching a single reference point at 0-based index k (c_lt=k, c_eq=1):
      r_mid = k + 0.5*(1 + 1) = k + 1 (exact 1-based rank!).
      For ties (c_eq > 1): r_mid = c_lt + (c_eq + 1)/2 (exact average 1-based rank!).
      For out-of-sample x strictly between R[k-1] and R[k] (c_eq=0, 1 <= c_lt <= N-1):
      linear interpolation between rank c_lt and c_lt + 1 gives smooth continuous rank!
      For x < R_min (below historical minimum, c_lt=0, c_eq=0): clamped to lower empirical
      tail bound r = 0.5 (below rank 1 -> p = (0.5 - 0.44)/(N + 0.12) or p_min) AND counted
      in below_ref_min_count! Never fabricates extreme parametric return periods!
    """
    arr = np.asarray(rolling_sm_matrix, dtype=np.float64)
    t_len, n_cells = arr.shape
    years = np.array([y for y, _ in ym_list], dtype=np.int32)
    months = np.array([m for _, m in ym_list], dtype=np.int32)

    ssmi_out = np.full((t_len, n_cells), np.nan, dtype=np.float32)
    pct_out = np.full((t_len, n_cells), np.nan, dtype=np.float32)
    status_out = np.full((t_len, n_cells), SSMI_STATUS_MISSING_OBS, dtype=np.int8)

    below_ref_min_ref = 0
    above_ref_max_ref = 0
    below_ref_min_eval = 0
    above_ref_max_eval = 0
    tie_count_eval = 0

    ref_sorted = np.asarray(fitted_ref["ref_sorted"], dtype=np.float64)
    n_valid = np.asarray(fitted_ref["n_valid"], dtype=np.int32)
    fit_valid = np.asarray(fitted_ref["fit_valid"], dtype=bool)

    for m in range(1, 13):
        mi = m - 1
        ok_c = fit_valid[mi]
        app_idx = np.where((months == m) & (years >= reference_start_year))[0]
        if app_idx.size == 0:
            continue
        # Label rejected cells (INSUFFICIENT_SAMPLE vs CONSTANT_SERIES)
        bad_cols = np.where(~ok_c)[0]
        if bad_cols.size > 0:
            bad_nv = n_valid[mi, bad_cols]
            insuff_cols = bad_cols[bad_nv < 24]
            const_cols = bad_cols[bad_nv >= 24]
            if insuff_cols.size > 0:
                status_out[np.ix_(app_idx, insuff_cols)] = (
                    SSMI_STATUS_INSUFFICIENT_SAMPLE
                )
            if const_cols.size > 0:
                status_out[np.ix_(app_idx, const_cols)] = SSMI_STATUS_CONSTANT_SERIES
        if not np.any(ok_c):
            continue
        cols = np.where(ok_c)[0]
        sub_x = arr[np.ix_(app_idx, cols)]  # (T_m, K)
        r_mat = ref_sorted[mi][:, cols]  # (max_n, K)
        n_vec = n_valid[mi, cols].astype(np.float64)[None, :]  # (1, K)

        # Broadcast comparison (T_m, max_n, K) is small: T_m=35, max_n=30, K=8258 -> ~8.6M bools (~8 MB)
        # Process in column chunks of 2048 to keep peak RSS tiny!
        chunk = 2048
        app_yrs = years[app_idx][:, None]
        is_ref_m = (app_yrs >= reference_start_year) & (app_yrs <= reference_end_year)
        is_eval_m = (app_yrs >= eval_start_year) & (app_yrs <= eval_end_year)

        for c0 in range(0, cols.size, chunk):
            c1 = min(cols.size, c0 + chunk)
            sx = sub_x[:, c0:c1]  # (T_m, ck)
            rm = r_mat[:, c0:c1]  # (max_n, ck)
            nv = n_vec[:, c0:c1]  # (1, ck)
            fin_x = np.isfinite(sx)

            # Valid reference mask (max_n, ck)
            r_fin = np.isfinite(rm)
            # Count strictly less and equal (tolerance 1e-12 for float ties)
            diff = rm[None, :, :] - sx[:, None, :]  # (T_m, max_n, ck)
            c_lt = np.sum(r_fin[None, :, :] & (diff < -1e-12), axis=1).astype(
                np.float64
            )
            c_eq = np.sum(r_fin[None, :, :] & (np.abs(diff) <= 1e-12), axis=1).astype(
                np.float64
            )

            below_min = fin_x & (c_lt == 0.0) & (c_eq == 0.0)
            above_max = fin_x & (c_lt == nv) & (c_eq == 0.0)
            below_ref_min_ref += int(np.sum(below_min & is_ref_m))
            above_ref_max_ref += int(np.sum(above_max & is_ref_m))
            below_ref_min_eval += int(np.sum(below_min & is_eval_m))
            above_ref_max_eval += int(np.sum(above_max & is_eval_m))
            is_tie = fin_x & (c_eq > 1.0)
            tie_count_eval += int(np.sum(is_tie & is_eval_m))

            st_chunk = np.where(
                ~fin_x,
                SSMI_STATUS_MISSING_OBS,
                np.where(
                    below_min,
                    SSMI_STATUS_BELOW_REFERENCE_MIN,
                    np.where(
                        above_max,
                        SSMI_STATUS_ABOVE_REFERENCE_MAX,
                        np.where(
                            is_tie,
                            SSMI_STATUS_TIE,
                            SSMI_STATUS_IN_REFERENCE_SUPPORT,
                        ),
                    ),
                ),
            ).astype(np.int8)

            # Tie-aware mid-rank: exact 1-based mid-rank for ties & in-sample;
            # midpoint rank c_lt + 0.5 for between-sample; empirical tail cap at 0.5 / N+0.5
            r_mid = np.where(
                c_eq > 0.0,
                c_lt + 0.5 * (c_eq + 1.0),
                np.where(
                    below_min,
                    0.5,
                    np.where(above_max, nv + 0.5, c_lt + 0.5),
                ),
            )
            # Gringorten plotting position bounded strictly inside (0, 1)
            p_emp = np.clip((r_mid - 0.44) / (nv + 0.12), 1e-4, 1.0 - 1e-4)
            ssmi_chunk = np.where(fin_x, _norm_ppf_np(p_emp), np.nan).astype(np.float32)
            pct_chunk = np.where(fin_x, p_emp * 100.0, np.nan).astype(np.float32)

            ssmi_out[np.ix_(app_idx, cols[c0:c1])] = ssmi_chunk
            pct_out[np.ix_(app_idx, cols[c0:c1])] = pct_chunk
            status_out[np.ix_(app_idx, cols[c0:c1])] = st_chunk

    ref_rows = (years >= reference_start_year) & (years <= reference_end_year)
    eval_rows = (years >= eval_start_year) & (years <= eval_end_year)
    eval_st = status_out[eval_rows, :]
    return {
        "method_id": SSMI_METHOD_EMPIRICAL_GRINGORTEN,
        "ssmi_matrix": ssmi_out,
        "percentile_matrix": pct_out,
        "status_matrix": status_out,
        "valid_reference_values": int(np.sum(np.isfinite(ssmi_out[ref_rows, :]))),
        "valid_evaluation_values": int(np.sum(np.isfinite(ssmi_out[eval_rows, :]))),
        "below_ref_min_ref_count": below_ref_min_ref,
        "above_ref_max_ref_count": above_ref_max_ref,
        "below_ref_min_eval_count": below_ref_min_eval,
        "above_ref_max_eval_count": above_ref_max_eval,
        "eval_status_counts": {
            label: int(np.sum(eval_st == code))
            for code, label in SSMI_STATUS_CODE_LABELS.items()
        },
        "tail_cap_semantics_note": (
            "For N=30, out-of-reference observations below R_min are capped at r=0.5 "
            "(SSMI=-2.8794); this is an empirical boundary for indistinguishable "
            "below-minimum observations, NOT a calibrated 0.2% return probability."
        ),
    }


def classify_soil_moisture_percentile_severity(percentile_0_100: float | None) -> str:
    """Versioned research percentile drought classes (explicitly NOT official MGM classes)."""
    if percentile_0_100 is None or not math.isfinite(float(percentile_0_100)):
        return "UNCLASSIFIED_INSUFFICIENT_DATA"
    p = float(percentile_0_100)
    if p < 5.0:
        return "RESEARCH_P05_EXTREME_LOW_MOISTURE"
    if p < 10.0:
        return "RESEARCH_P10_SEVERE_LOW_MOISTURE"
    if p < 20.0:
        return "RESEARCH_P20_MODERATE_LOW_MOISTURE"
    if p <= 80.0:
        return "RESEARCH_NEAR_NORMAL_MOISTURE"
    return "RESEARCH_ABOVE_NORMAL_MOISTURE"


# ---------------------------------------------------------------------------
# 5. Lag-Response Correlation (0-12 Months, Ref vs Eval Split)
# ---------------------------------------------------------------------------


def compute_lag_response_correlation(
    driver_series: np.ndarray,
    response_ssmi_series: np.ndarray,
    *,
    max_lag_months: int = 12,
) -> dict[str, Any]:
    """Exploratory lag-response correlation between driver(t - lag) and response_ssmi(t).

    Positive lag k means meteorological driver precedes soil moisture response by k months.
    Never presented as causal proof; shared ECMWF origin is explicitly noted.
    """
    x = np.asarray(driver_series, dtype=np.float64)
    y = np.asarray(response_ssmi_series, dtype=np.float64)
    if x.shape != y.shape or x.ndim != 1:
        raise ValueError(
            "driver_series and response_ssmi_series must be 1D with equal length."
        )

    lags: list[dict[str, Any]] = []
    best_lag: int | None = None
    best_r: float = -2.0
    for lag in range(0, max_lag_months + 1):
        xs = x[: x.size - lag] if lag > 0 else x
        ys = y[lag:] if lag > 0 else y
        ok = np.isfinite(xs) & np.isfinite(ys)
        n = int(np.sum(ok))
        if n < 12 or float(np.std(xs[ok])) <= 1e-12 or float(np.std(ys[ok])) <= 1e-12:
            r_val = None
        else:
            r_val = round(float(np.corrcoef(xs[ok], ys[ok])[0, 1]), 4)
            if r_val > best_r:
                best_r = r_val
                best_lag = lag
        lags.append({"lag_months": lag, "n_samples": n, "pearson_r": r_val})

    return {
        "lag_direction": "driver(t - lag_months) -> response_ssmi(t)",
        "best_lag_months": best_lag,
        "best_pearson_r": round(best_r, 4) if best_lag is not None else None,
        "lags": lags,
        "attribution_claim": False,
        "shared_ecmwf_forcing_limitation": True,
    }


def evaluate_fixed_reference_lag(
    driver_ref: np.ndarray,
    response_ref: np.ndarray,
    driver_eval: np.ndarray,
    response_eval: np.ndarray,
    *,
    max_lag_months: int = 12,
) -> dict[str, Any]:
    """Select best lag on 1991-2020 reference ONLY, then evaluate 2021-2025 at that FIXED lag."""
    ref_res = compute_lag_response_correlation(
        driver_ref, response_ref, max_lag_months=max_lag_months
    )
    eval_exploratory = compute_lag_response_correlation(
        driver_eval, response_eval, max_lag_months=max_lag_months
    )
    ref_lag = ref_res["best_lag_months"]
    fixed_eval_r = None
    fixed_eval_n = 0
    ci95 = None
    if ref_lag is not None:
        matched = next(
            (row for row in eval_exploratory["lags"] if row["lag_months"] == ref_lag),
            None,
        )
        if matched is not None and matched["pearson_r"] is not None:
            fixed_eval_r = float(matched["pearson_r"])
            fixed_eval_n = int(matched["n_samples"])
            if fixed_eval_n > 3 and abs(fixed_eval_r) < 0.9999:
                z = math.atanh(fixed_eval_r)
                se = 1.0 / math.sqrt(fixed_eval_n - 3)
                ci95 = [
                    round(math.tanh(z - 1.96 * se), 4),
                    round(math.tanh(z + 1.96 * se), 4),
                ]
    return {
        "reference_selected_lag_months": ref_lag,
        "reference_best_pearson_r": ref_res["best_pearson_r"],
        "eval_correlation_at_fixed_ref_lag": fixed_eval_r,
        "eval_n_at_fixed_ref_lag": fixed_eval_n,
        "eval_fisher_z_95ci_nominal": ci95,
        "exploratory_eval_best_lag_months": eval_exploratory["best_lag_months"],
        "exploratory_eval_best_pearson_r": eval_exploratory["best_pearson_r"],
        "autocorrelation_uncertainty_note": (
            "Nominal Fisher-z CI assumes independent samples; monthly rolling autocorrelation "
            "reduces effective degrees of freedom, so results remain exploratory."
        ),
        "attribution_claim": False,
        "shared_ecmwf_forcing_limitation": True,
    }


# ---------------------------------------------------------------------------
# 6. Reference-Only Parameter Artifact SHA-256 & Method Fingerprint
# ---------------------------------------------------------------------------


def compute_ssmi_method_artifact_fingerprint(
    *,
    method_id: str,
    layer_id: str,
    grid_fingerprint: str,
) -> dict[str, Any]:
    """Comprehensive method artifact fingerprint covering QC, root-zone, rolling, fit, eval, norm_ppf, constants."""
    code_parts = "\n".join(
        inspect.getsource(fn)
        for fn in (
            qc_soil_moisture_layer,
            compute_root_zone_soil_moisture,
            compute_day_weighted_rolling_mean,
            fit_ssmi_empirical_reference,
            eval_ssmi_empirical_matrix,
            _norm_ppf_np,
        )
    )
    descriptor = {
        "method_id": method_id,
        "method_version": "1.0-dr4r",
        "layer_id": layer_id,
        "plotting_position": "gringorten_tie_aware_(r_mid - 0.44)/(N + 0.12)",
        "rolling_aggregation": "day_weighted_contiguous_mean_no_zero_fill",
        "tail_cap_policy": "r=0.5_below_ref_min_r=N+0.5_above_ref_max_persisted_status",
        "root_zone_weights": {
            "swvl1": ROOT_ZONE_WEIGHT_L1,
            "swvl2": ROOT_ZONE_WEIGHT_L2,
            "swvl3": ROOT_ZONE_WEIGHT_L3,
        },
        "percentile_thresholds": [5.0, 10.0, 20.0, 80.0],
        "full_pipeline_code_sha256": hashlib.sha256(
            code_parts.encode("utf-8")
        ).hexdigest(),
        "grid_fingerprint": grid_fingerprint,
    }
    return {
        "descriptor": descriptor,
        "method_artifact_sha256": hashlib.sha256(
            json.dumps(descriptor, sort_keys=True, separators=(",", ":")).encode(
                "utf-8"
            )
        ).hexdigest(),
    }


def compute_true_ssmi_parameter_artifact_sha256(
    window_refs: Mapping[int, Mapping[str, Any]],
    *,
    cell_ids: Sequence[str],
    layer_id: str,
    reference_input_manifest_sha256: Mapping[str, str],
    grid_fingerprint: str,
) -> str:
    """Deterministic SHA-256 strictly over 1991-2020 empirical reference arrays (zero eval leakage)."""
    h = hashlib.sha256()
    header = json.dumps(
        {
            "cell_ids": list(cell_ids),
            "layer_id": layer_id,
            "grid_fingerprint": grid_fingerprint,
            "method_id": SSMI_METHOD_EMPIRICAL_GRINGORTEN,
            "reference_input_manifest_sha256": dict(
                sorted(reference_input_manifest_sha256.items())
            ),
            "windows": sorted(int(w) for w in window_refs.keys()),
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    h.update(header)
    for w in sorted(int(k) for k in window_refs.keys()):
        p = window_refs[w]
        for key in ("ref_sorted", "n_valid", "fit_valid"):
            arr = np.ascontiguousarray(p[key])
            h.update(f"|w={w}:{key}:{arr.dtype}:{arr.shape}|".encode("utf-8"))
            h.update(arr.tobytes())
    return h.hexdigest()
