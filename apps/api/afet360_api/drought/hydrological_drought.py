"""DROUGHT-6: National Hydrological Drought, Snow Storage & Groundwater Research Module.

Implements strictly honest, provenance-tracked hydrological drought contracts
and scientific computations:
- 17-concept hydrological taxonomy (strictly separating runoff vs routed river
  discharge, SWE vs physical snow depth vs snowfall/snowmelt, surface water
  extent vs reservoir storage, GRACE TWS vs groundwater storage vs well levels).
- ERA5-Land Group D runoff (ro, sro, ssro) & snow (sd, sde, rsn, sf, smlt)
  with ECMWF DR2_ERA5L_ACCUMULATION_202209_202402 00:00 UTC repair enforcement.
- Runoff partition QA (ro ≈ sro + ssro) and runoff generation volume (m3).
- Standardized Runoff Index (SRI-1/3/6/12 + SRI-24 feasibility) via both
  Empirical Gringorten normal-score and Gamma-with-zero-probability (separate
  method_version, 1991-2020 reference, zero 2021-2025 leakage).
- Snow drought research & Warm vs Dry vs Compound snow drought classification.
- JRC Global Surface Water native 30m pixel-area accounting (reservoir storage
  volume = INSUFFICIENT_INPUTS).
- Exploratory unclosed water balance residual (P - E - R).
- Hydrological drought propagation, episode censoring, NSE/KGE helpers, and
  7 cross-hazard handoff contracts.

Immutable boundaries (Section 47):
- REVIEW_REQUIRED_WITH_LIMITATIONS
- MODEL_NOT_TRAINED / NOT_MODEL_READY
- official_drought_declaration = False
- operational_drought_declaration = False
- official_hydrological_drought_declaration = False
- reservoir_operation_forecast_active = False
- groundwater_prediction_active = False
- crop_yield_prediction_active = False
- crop_loss_estimation_active = False
- forecast_active = False
- attribution_claim = False
- global_system_baseline_frozen = False
"""

from __future__ import annotations

import hashlib
import inspect
import json
import math
from typing import Any

import numpy as np

DROUGHT6_PHASE_ID = "DROUGHT-6"
DROUGHT6_SCHEMA_REVISION = "dr_0007_hydrological_drought"
SRI_BASELINE_EMPIRICAL_ID = "ERA5_LAND_MONTHLY_SRI_1991_2020_EMPIRICAL_V1"
SRI_BASELINE_GAMMA_ID = "ERA5_LAND_MONTHLY_SRI_1991_2020_GAMMA_V1"
SRI_METHOD_EMPIRICAL_GRINGORTEN = "DR6_SRI_EMPIRICAL_GRINGORTEN_V1"
SRI_METHOD_GAMMA_ZERO_PROB = "DR6_SRI_GAMMA_ZERO_PROB_V1"
SRI_WINDOWS_MONTHS: tuple[int, ...] = (1, 3, 6, 12, 24)

IMMUTABLE_HYDROLOGICAL_STATUS: dict[str, Any] = {
    "phase": DROUGHT6_PHASE_ID,
    "status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
    "model_training_status": "MODEL_NOT_TRAINED",
    "model_readiness": "NOT_MODEL_READY",
    "official_drought_declaration": False,
    "operational_drought_declaration": False,
    "official_hydrological_drought_declaration": False,
    "reservoir_operation_forecast_active": False,
    "groundwater_prediction_active": False,
    "crop_yield_prediction_active": False,
    "crop_loss_estimation_active": False,
    "forecast_active": False,
    "attribution_claim": False,
    "global_system_baseline_frozen": False,
}

# 17 distinct hydrological concepts (Section 10)
HYDROLOGICAL_CONCEPT_TAXONOMY: tuple[dict[str, Any], ...] = (
    {
        "concept_id": "total_runoff",
        "variable_id": "era5l_ro",
        "units": "mm/month (from m/day monthly mean)",
        "physical_type": "FLUX_ACCUMULATED",
        "source_provenance": "ERA5-Land Group D (00:00 UTC repaired 2022-09..2024-02)",
        "research_readiness": "READY_NATIONAL_444M",
    },
    {
        "concept_id": "surface_runoff",
        "variable_id": "era5l_sro",
        "units": "mm/month (from m/day monthly mean)",
        "physical_type": "FLUX_ACCUMULATED",
        "source_provenance": "ERA5-Land Group D (00:00 UTC repaired 2022-09..2024-02)",
        "research_readiness": "READY_NATIONAL_444M",
    },
    {
        "concept_id": "subsurface_runoff",
        "variable_id": "era5l_ssro",
        "units": "mm/month (from m/day monthly mean)",
        "physical_type": "FLUX_ACCUMULATED",
        "source_provenance": "ERA5-Land Group D (00:00 UTC repaired 2022-09..2024-02)",
        "research_readiness": "READY_NATIONAL_444M_NOT_GROUNDWATER_RECHARGE",
    },
    {
        "concept_id": "routed_river_discharge",
        "variable_id": "glofas_dis24",
        "units": "m3/s",
        "physical_type": "ROUTED_FLOW",
        "source_provenance": "GloFAS v4 Historical (EWDS cems-glofas-historical)",
        "research_readiness": "FEASIBILITY_OR_CONTROLLED_PILOT_NOT_DSI_GAUGE",
    },
    {
        "concept_id": "streamflow_drought",
        "variable_id": "ssi_1_3_6_12",
        "units": "standardized_z_score",
        "physical_type": "STANDARDIZED_INDEX",
        "source_provenance": "GloFAS v4 / Licensed Gauge Streamflow",
        "research_readiness": "DEPENDENT_ON_VERIFIED_STREAMFLOW_RECORD_LENGTH",
    },
    {
        "concept_id": "runoff_drought",
        "variable_id": "sri_1_3_6_12_24",
        "units": "standardized_z_score",
        "physical_type": "STANDARDIZED_INDEX",
        "source_provenance": "ERA5-Land Group D Total Runoff (1991-2020 reference)",
        "research_readiness": "READY_NATIONAL_81_PROVINCES_115_RESEARCH_BASINS",
    },
    {
        "concept_id": "snow_water_equivalent",
        "variable_id": "era5l_sd",
        "units": "mm w.e. (from m of water equivalent)",
        "physical_type": "STATE_VARIABLE",
        "source_provenance": "ERA5-Land Group D (state variable; never summed as flux)",
        "research_readiness": "READY_NATIONAL_444M",
    },
    {
        "concept_id": "physical_snow_depth",
        "variable_id": "era5l_sde",
        "units": "m",
        "physical_type": "STATE_VARIABLE",
        "source_provenance": "ERA5-Land Group D (distinct from SWE)",
        "research_readiness": "READY_NATIONAL_444M",
    },
    {
        "concept_id": "snow_cover",
        "variable_id": "era5l_snowc",
        "units": "percent (0-100) / fraction (0-1) explicit",
        "physical_type": "STATE_VARIABLE",
        "source_provenance": "Reused locally from DROUGHT-4 ERA5-Land Group C (0 B)",
        "research_readiness": "READY_NATIONAL_444M_LOCAL_REUSE",
    },
    {
        "concept_id": "snowfall",
        "variable_id": "era5l_sf",
        "units": "mm w.e./month",
        "physical_type": "FLUX_ACCUMULATED",
        "source_provenance": "ERA5-Land Group D (00:00 UTC repaired 2022-09..2024-02)",
        "research_readiness": "READY_NATIONAL_444M",
    },
    {
        "concept_id": "snowmelt",
        "variable_id": "era5l_smlt",
        "units": "mm w.e./month",
        "physical_type": "FLUX_ACCUMULATED",
        "source_provenance": "ERA5-Land Group D (00:00 UTC repaired 2022-09..2024-02)",
        "research_readiness": "READY_NATIONAL_444M",
    },
    {
        "concept_id": "surface_water_extent",
        "variable_id": "jrc_gsw_extent_occurrence",
        "units": "km2 (native pixel area)",
        "physical_type": "EXTENT",
        "source_provenance": "JRC Global Surface Water 30m COG (5 Türkiye lake/reservoir ROIs)",
        "research_readiness": "READY_5_TURKIYE_PILOT_ROIS",
    },
    {
        "concept_id": "reservoir_storage",
        "variable_id": "reservoir_volume_mcm",
        "units": "million m3",
        "physical_type": "STORAGE_VOLUME",
        "source_provenance": "Requires bathymetry / E-A-V curve / DSİ levels",
        "research_readiness": "INSUFFICIENT_INPUTS",
    },
    {
        "concept_id": "terrestrial_water_storage_anomaly",
        "variable_id": "grace_tws_anomaly_cm_we",
        "units": "cm w.e.",
        "physical_type": "TOTAL_STORAGE_ANOMALY",
        "source_provenance": "NASA GRACE / GRACE-FO Mascon (JPL/CSR/GSFC)",
        "research_readiness": "AUTH_REQUIRED_OR_COARSE_FEASIBILITY_ONLY",
    },
    {
        "concept_id": "groundwater_storage_anomaly",
        "variable_id": "gws_anomaly_cm_we",
        "units": "cm w.e.",
        "physical_type": "COMPONENT_STORAGE_ANOMALY",
        "source_provenance": "Requires harmonized TWS - SM - SWE - SW + uncertainty propagation",
        "research_readiness": "INSUFFICIENT_INPUTS_NOT_DERIVED_FROM_TWS_ALONE",
    },
    {
        "concept_id": "groundwater_level",
        "variable_id": "dsi_piezometer_depth_m",
        "units": "m below ground",
        "physical_type": "IN_SITU_WELL_LEVEL",
        "source_provenance": "DSİ Groundwater Monitoring Wells",
        "research_readiness": "NOT_ACQUIRED_LICENSE_REVIEW_REQUIRED",
    },
    {
        "concept_id": "hydrological_drought_propagation",
        "variable_id": "spi_spei_ssmi_swe_to_sri_lag",
        "units": "months_lag / pearson_r",
        "physical_type": "EXPLORATORY_PROPAGATION",
        "source_provenance": "Fixed-reference-lag comparison across DR2R/DR3R/DR4R/DR6",
        "research_readiness": "READY_EXPLORATORY_NO_CAUSAL_CLAIM",
    },
)

HYDROLOGICAL_SOURCE_REGISTRY: tuple[dict[str, Any], ...] = (
    {
        "source_id": "ERA5_LAND_GROUP_D_RUNOFF_SNOW",
        "provider": "Copernicus C3S / ECMWF CDS",
        "dataset_id": "reanalysis-era5-land-monthly-means",
        "license": "Copernicus C3S License",
        "access_status": "ACQUIRED_VERIFIED_WITH_00UTC_KNOWN_ISSUE_REPAIR",
        "temporal_coverage": "1989-01 to 2025-12 (444 months)",
        "spatial_resolution": "0.10 deg native ERA5-Land grid (71x196 Türkiye BBOX)",
    },
    {
        "source_id": "JRC_GLOBAL_SURFACE_WATER_V1_4",
        "provider": "European Commission JRC (via Planetary Computer STAC/COG)",
        "dataset_id": "jrc-gsw",
        "license": "Copernicus / JRC Open Data",
        "access_status": "ACQUIRED_5_TURKIYE_LAKE_RESERVOIR_ROIS_30M",
        "temporal_coverage": "1984-2020 multi-decade occurrence/seasonality/change epoch",
        "spatial_resolution": "30m EPSG:4326 native COG",
    },
    {
        "source_id": "GLOFAS_V4_HISTORICAL_DISCHARGE",
        "provider": "Copernicus CEMS / ECMWF EWDS",
        "dataset_id": "cems-glofas-historical",
        "license": "Copernicus CEMS Open License (EWDS terms acceptance required)",
        "access_status": "CATALOGUE_VERIFIED_EWDS_SEPARATE_AUTH_OR_TERMS_REQUIRED",
        "temporal_coverage": "1979-present (0.05 deg GloFAS v4 LISFLOOD routed discharge)",
        "spatial_resolution": "0.05 deg river network",
    },
    {
        "source_id": "DSI_STREAMFLOW_RESERVOIR_GROUNDWATER",
        "provider": "Devlet Su İşleri Genel Müdürlüğü (DSİ)",
        "dataset_id": "dsi_national_hydrometric_and_wells",
        "license": "Restricted / Official institutional permission required",
        "access_status": "NOT_ACQUIRED_LICENSE_REVIEW_REQUIRED",
        "temporal_coverage": "Institutional archive (not acquired)",
        "spatial_resolution": "In-situ gauge / well points",
    },
    {
        "source_id": "SYGM_OFFICIAL_25_BASINS",
        "provider": "Tarım ve Orman Bakanlığı Su Yönetimi Genel Müdürlüğü (SYGM)",
        "dataset_id": "sygm_25_river_basins_polygons",
        "license": "Official institutional GIS license required",
        "access_status": "OFFICIAL_BASIN_GEOMETRY_NOT_ACQUIRED",
        "temporal_coverage": "Static official boundary",
        "spatial_resolution": "Polygon (115 HydroBASINS EU L6 research subbasins kept separate)",
    },
    {
        "source_id": "NASA_GRACE_GRACE_FO_MASCON",
        "provider": "NASA JPL / UT CSR / NASA GSFC (PO.DAAC Earthdata)",
        "dataset_id": "TELLUS_GRAC-GRFO_MASCON_CRI_GRID_RL06.3_V4",
        "license": "NASA Open Data Policy (Earthdata Login required)",
        "access_status": "AUTH_REQUIRED",
        "temporal_coverage": "2002-04 to present (with 2017-07..2018-05 mission gap)",
        "spatial_resolution": "~300 km effective resolution (0.5 deg grid != native independence)",
    },
)

CROSS_HAZARD_HYDROLOGICAL_HANDOFFS: tuple[dict[str, Any], ...] = (
    {
        "target_module": "FLOOD",
        "signals": [
            "antecedent_surface_runoff_sro",
            "spring_snowmelt_smlt",
            "swe_storage",
        ],
        "caveat": "Monthly reanalysis context only; NOT a flood routing or warning system.",
        "operational_use_allowed": False,
    },
    {
        "target_module": "LANDSLIDE",
        "signals": [
            "antecedent_subsurface_runoff_ssro",
            "snowmelt_infiltration_context",
        ],
        "caveat": "Hydrological context only; not pore-pressure or geotechnical stability.",
        "operational_use_allowed": False,
    },
    {
        "target_module": "METEOROLOGY",
        "signals": ["era5l_snowfall_sf", "era5l_swe_sd", "warm_vs_dry_snow_drought"],
        "caveat": "Reanalysis snow diagnostics; not MGM station snow depth observations.",
        "operational_use_allowed": False,
    },
    {
        "target_module": "WILDFIRE",
        "signals": ["sri_6_12_persistence", "spring_snow_deficit_summer_carryover"],
        "caveat": "Multi-season dryness persistence context; not wildfire ignition prediction.",
        "operational_use_allowed": False,
    },
    {
        "target_module": "AGRICULTURAL_DROUGHT",
        "signals": ["sri_3_6_basin_runoff", "snowmelt_irrigation_supply_context"],
        "caveat": "Runoff generation context; does not model irrigation withdrawals or crop yield.",
        "operational_use_allowed": False,
    },
    {
        "target_module": "FLASH_DROUGHT",
        "signals": ["sri_1_surface_runoff_drop", "exploratory_water_balance_residual"],
        "caveat": "Monthly cadence cannot resolve sub-monthly/pentad flash drought onset.",
        "operational_use_allowed": False,
    },
    {
        "target_module": "WATER_RESOURCES",
        "signals": [
            "115_hydrobasins_runoff_volume_m3",
            "jrc_5_lake_surface_extent_km2",
        ],
        "caveat": "Not routed outlet discharge, not reservoir storage volume, not DSİ operational decision.",
        "operational_use_allowed": False,
    },
)


def _norm_ppf_acklam(p: np.ndarray) -> np.ndarray:
    """High-precision inverse standard normal CDF (Acklam rational approximation)."""
    p = np.asarray(p, dtype=np.float64)
    a = (
        -3.969683028665376e01,
        2.209460984245205e02,
        -2.759285104469687e02,
        1.383577518672690e02,
        -3.066479806614716e01,
        2.506628277459239e00,
    )
    b = (
        -5.447609879822406e01,
        1.615858368580409e02,
        -1.556989798598866e02,
        6.680131188771972e01,
        -1.328068155288572e01,
    )
    c = (
        -7.784894002430293e-03,
        -3.223964580411365e-01,
        -2.400758277161838e00,
        -2.549732539343734e00,
        4.374664141464968e00,
        2.938163982698783e00,
    )
    d = (
        7.784695709041462e-03,
        3.224671290700398e-01,
        2.445134137142996e00,
        3.754408661907416e00,
    )
    plow = 0.02425
    phigh = 1.0 - plow
    out = np.full_like(p, np.nan, dtype=np.float64)

    low = (p > 0.0) & (p < plow)
    if np.any(low):
        q = np.sqrt(-2.0 * np.log(p[low]))
        out[low] = (
            ((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]
        ) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0)

    mid = (p >= plow) & (p <= phigh)
    if np.any(mid):
        q = p[mid] - 0.5
        r = q * q
        out[mid] = (
            (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q
        ) / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1.0)

    high = (p > phigh) & (p < 1.0)
    if np.any(high):
        q = np.sqrt(-2.0 * np.log(1.0 - p[high]))
        out[high] = -(
            ((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]
        ) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0)
    return out


def verify_runoff_partition(
    ro_mm: np.ndarray,
    sro_mm: np.ndarray,
    ssro_mm: np.ndarray,
    *,
    abs_tol_mm: float = 0.5,
    rel_tol: float = 0.05,
) -> dict[str, Any]:
    """Verify ro ≈ sro + ssro without auto-zeroing negative values."""
    ro = np.asarray(ro_mm, dtype=np.float64)
    sro = np.asarray(sro_mm, dtype=np.float64)
    ssro = np.asarray(ssro_mm, dtype=np.float64)
    valid = np.isfinite(ro) & np.isfinite(sro) & np.isfinite(ssro)
    n_valid = int(np.sum(valid))
    if n_valid == 0:
        return {"status": "NO_VALID_DATA", "valid_count": 0}

    diff = np.abs(ro[valid] - (sro[valid] + ssro[valid]))
    tol = np.maximum(abs_tol_mm, rel_tol * np.abs(ro[valid]))
    within = diff <= tol
    return {
        "status": "PASS" if bool(np.all(within)) else "PARTITION_RESIDUAL_EXCEEDED",
        "valid_count": n_valid,
        "within_tolerance_count": int(np.sum(within)),
        "within_tolerance_fraction": round(float(np.mean(within)), 6),
        "max_abs_diff_mm": round(float(np.max(diff)), 6),
        "mean_abs_diff_mm": round(float(np.mean(diff)), 6),
        "negative_ro_count": int(np.sum(ro[valid] < 0.0)),
        "negative_sro_count": int(np.sum(sro[valid] < 0.0)),
        "negative_ssro_count": int(np.sum(ssro[valid] < 0.0)),
        "negative_values_auto_zeroed": False,
    }


def compute_runoff_generation_volume_m3(
    runoff_mm: float | np.ndarray,
    intersect_area_m2: float | np.ndarray,
) -> dict[str, Any]:
    """Compute runoff generation volume (m3) = (runoff_mm / 1000) * intersect_area_m2.

    Explicitly NOT routed outlet river discharge.
    """
    r = np.asarray(runoff_mm, dtype=np.float64)
    a = np.asarray(intersect_area_m2, dtype=np.float64)
    valid = np.isfinite(r) & np.isfinite(a) & (a >= 0.0)
    vol_m3 = float(np.sum((r[valid] / 1000.0) * a[valid])) if np.any(valid) else 0.0
    return {
        "runoff_generation_volume_m3": vol_m3,
        "runoff_generation_volume_mcm": round(vol_m3 / 1e6, 6),
        "is_routed_outlet_discharge": False,
        "transboundary_scope_note": "TURKIYE_CLIPPED_PORTION_NOT_FULL_TRANSBOUNDARY_CATCHMENT",
    }


def compute_rolling_runoff_sums(
    monthly_runoff_mm: np.ndarray,
    window_months: int,
) -> np.ndarray:
    """Compute rolling k-month runoff sums strictly preserving missing months as NaN."""
    arr = np.asarray(monthly_runoff_mm, dtype=np.float64)
    if window_months < 1:
        raise ValueError("window_months must be >= 1")
    if arr.ndim == 1:
        arr = arr[:, None]
        squeeze = True
    else:
        squeeze = False
    t_len, n_cells = arr.shape
    out = np.full((t_len, n_cells), np.nan, dtype=np.float64)
    for t in range(window_months - 1, t_len):
        win = arr[t - window_months + 1 : t + 1, :]
        ok = np.all(np.isfinite(win), axis=0)
        if np.any(ok):
            out[t, ok] = np.sum(win[:, ok], axis=0)
    return out[:, 0] if squeeze else out


def fit_and_eval_sri_empirical_1d(
    years: np.ndarray,
    months: np.ndarray,
    rolling_runoff_mm: np.ndarray,
    *,
    ref_start_year: int = 1991,
    ref_end_year: int = 2020,
    min_valid_years: int = 20,
) -> dict[str, Any]:
    """Fit 1991-2020 empirical Gringorten SRI (zero 2021-2025 leakage) and evaluate."""
    yrs = np.asarray(years, dtype=np.int32)
    mos = np.asarray(months, dtype=np.int32)
    vals = np.asarray(rolling_runoff_mm, dtype=np.float64)
    n_t = vals.size
    sri = np.full(n_t, np.nan, dtype=np.float64)
    statuses: list[str] = ["MISSING_INPUT"] * n_t
    ref_params: dict[int, dict[str, Any]] = {}

    for m in range(1, 13):
        ref_idx = (mos == m) & (yrs >= ref_start_year) & (yrs <= ref_end_year)
        ref_v = vals[ref_idx]
        valid_ref = np.sort(ref_v[np.isfinite(ref_v)])
        n_ref = int(valid_ref.size)
        if n_ref < min_valid_years:
            ref_params[m] = {"status": "INSUFFICIENT_SAMPLE", "n_ref": n_ref}
            for i in np.where(mos == m)[0]:
                statuses[int(i)] = "INSUFFICIENT_SAMPLE"
            continue
        if float(valid_ref[-1] - valid_ref[0]) <= 1e-12:
            ref_params[m] = {"status": "CONSTANT_SERIES", "n_ref": n_ref}
            for i in np.where(mos == m)[0]:
                statuses[int(i)] = "CONSTANT_SERIES"
            continue

        ref_params[m] = {
            "status": "VALID",
            "n_ref": n_ref,
            "zero_fraction": round(float(np.mean(valid_ref == 0.0)), 6),
            "ref_min": float(valid_ref[0]),
            "ref_max": float(valid_ref[-1]),
            "ref_sorted": valid_ref.tolist(),
        }
        for i in np.where(mos == m)[0]:
            v = float(vals[i])
            if not np.isfinite(v):
                statuses[int(i)] = "MISSING_INPUT"
                continue
            if v < valid_ref[0]:
                p = (0.5 - 0.44) / (n_ref + 0.12)
                statuses[int(i)] = "BELOW_REFERENCE_MIN"
            elif v > valid_ref[-1]:
                p = (n_ref + 0.5 - 0.44) / (n_ref + 0.12)
                statuses[int(i)] = "ABOVE_REFERENCE_MAX"
            else:
                less = float(np.sum(valid_ref < v))
                eq = float(np.sum(valid_ref == v))
                rank = less + 0.5 * (eq + 1.0) if eq > 0 else less + 0.5
                p = (rank - 0.44) / (n_ref + 0.12)
                statuses[int(i)] = "TIE" if eq > 1 else "IN_REFERENCE_SUPPORT"
            sri[i] = float(
                _norm_ppf_acklam(np.array([np.clip(p, 1e-6, 1.0 - 1e-6)]))[0]
            )

    return {
        "method_version": SRI_METHOD_EMPIRICAL_GRINGORTEN,
        "baseline_id": SRI_BASELINE_EMPIRICAL_ID,
        "sri_values": sri,
        "statuses": statuses,
        "ref_params": ref_params,
    }


def compute_sri_gamma_zero_prob_1d(
    ref_values: np.ndarray,
    eval_value: float,
    *,
    min_positive_samples: int = 10,
) -> dict[str, Any]:
    """Compute Gamma-with-zero-probability SRI (Shukla & Wood 2008) for a single value.

    Preserves zero runoff via mixed distribution H(x) = q + (1 - q) * G(x)
    where q = P(X == 0); never coerces zeros to negative or arbitrary epsilon.
    """
    ref = np.asarray(ref_values, dtype=np.float64)
    ref = ref[np.isfinite(ref)]
    if not np.isfinite(eval_value):
        return {"sri": None, "status": "MISSING_INPUT"}
    if eval_value < 0.0:
        return {"sri": None, "status": "NEGATIVE_RUNOFF_EXCLUDED_FROM_GAMMA"}
    n = int(ref.size)
    if n < 20:
        return {"sri": None, "status": "INSUFFICIENT_SAMPLE"}
    q = float(np.mean(ref == 0.0))
    pos = ref[ref > 0.0]
    if pos.size < min_positive_samples or float(np.std(pos)) <= 1e-12:
        return {"sri": None, "status": "DEGENERATE_OR_CONSTANT_SERIES"}

    mean_p = float(np.mean(pos))
    a_stat = math.log(mean_p) - float(np.mean(np.log(pos)))
    if a_stat <= 1e-12:
        return {"sri": None, "status": "DEGENERATE_GAMMA_SHAPE"}
    alpha = (1.0 + math.sqrt(1.0 + 4.0 * a_stat / 3.0)) / (4.0 * a_stat)
    beta = mean_p / alpha

    if eval_value == 0.0:
        h_val = q if q > 0.0 else 0.5 / (n + 1.0)
    else:
        # Regularized lower incomplete gamma via series/continued fraction
        x = eval_value / beta
        g_cdf = _regularized_gamma_p(alpha, x)
        h_val = q + (1.0 - q) * g_cdf

    h_clip = float(np.clip(h_val, 1e-6, 1.0 - 1e-6))
    z = float(_norm_ppf_acklam(np.array([h_clip]))[0])
    return {
        "sri": z,
        "method_version": SRI_METHOD_GAMMA_ZERO_PROB,
        "alpha": alpha,
        "beta": beta,
        "zero_prob_q": q,
        "status": "VALID_GAMMA_ZERO_PROB",
    }


def _regularized_gamma_p(a: float, x: float) -> float:
    """Compute regularized lower incomplete gamma P(a, x) cleanly without SciPy."""
    if x <= 0.0:
        return 0.0
    gln = math.lgamma(a)
    if x < a + 1.0:
        ap = a
        s = 1.0 / a
        delta = s
        for _ in range(300):
            ap += 1.0
            delta *= x / ap
            s += delta
            if abs(delta) < abs(s) * 1e-12:
                break
        return float(np.clip(s * math.exp(-x + a * math.log(x) - gln), 0.0, 1.0))
    # Lentz continued fraction for Q(a, x) = 1 - P(a, x)
    b = x + 1.0 - a
    c = 1.0 / 1e-30
    d = 1.0 / b
    h = d
    for i in range(1, 300):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < 1e-30:
            d = 1e-30
        c = b + an / c
        if abs(c) < 1e-30:
            c = 1e-30
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-12:
            break
    q_val = math.exp(-x + a * math.log(x) - gln) * h
    return float(np.clip(1.0 - q_val, 0.0, 1.0))


def classify_snow_drought_mechanism(
    swe_mm: float | None,
    swe_ref_mean_mm: float | None,
    precip_anom_pct: float | None,
    temp_anom_c: float | None,
    *,
    min_swe_climatology_mm: float = 10.0,
) -> dict[str, Any]:
    """Classify Warm vs Dry vs Compound snow drought with minimum SWE readiness gate.

    Never fabricates percent deficits when reference SWE normal < min_swe_climatology_mm.
    """
    if (
        swe_mm is None
        or swe_ref_mean_mm is None
        or not (np.isfinite(swe_mm) and np.isfinite(swe_ref_mean_mm))
    ):
        return {
            "swe_deficit_pct": None,
            "mechanism": "MISSING_INPUT",
            "snow_climatology_ready": False,
        }
    if swe_ref_mean_mm < min_swe_climatology_mm:
        return {
            "swe_deficit_pct": None,
            "mechanism": "INSUFFICIENT_SNOW_CLIMATOLOGY",
            "snow_climatology_ready": False,
        }
    deficit_pct = 100.0 * (swe_mm - swe_ref_mean_mm) / swe_ref_mean_mm
    if deficit_pct >= -20.0:
        return {
            "swe_deficit_pct": round(deficit_pct, 2),
            "mechanism": "NO_SNOW_DEFICIT",
            "snow_climatology_ready": True,
        }
    low_p = (
        precip_anom_pct is not None
        and np.isfinite(precip_anom_pct)
        and precip_anom_pct <= -15.0
    )
    warm_t = temp_anom_c is not None and np.isfinite(temp_anom_c) and temp_anom_c >= 1.0
    if low_p and warm_t:
        mech = "COMPOUND_DRY_AND_WARM_SNOW_DROUGHT"
    elif low_p:
        mech = "DRY_SNOW_DROUGHT_LOW_PRECIP"
    elif warm_t:
        mech = "WARM_SNOW_DROUGHT_WARM_TEMP"
    else:
        mech = "UNCERTAIN_MECHANISM"
    return {
        "swe_deficit_pct": round(deficit_pct, 2),
        "mechanism": mech,
        "snow_climatology_ready": True,
    }


def compute_jrc_surface_water_areas(
    occurrence_arr: np.ndarray,
    seasonality_arr: np.ndarray,
    *,
    center_lat_deg: float,
    res_deg_x: float,
    res_deg_y: float,
) -> dict[str, Any]:
    """Compute native-CRS JRC Global Surface Water area breakdown (km2).

    JRC occurrence codes:
    - 0: Not water (valid land observation)
    - 1..100: Water occurrence % (100 = permanent water, 1..99 = seasonal/ephemeral)
    - 255: No observation
    Reservoir storage volume is explicitly INSUFFICIENT_INPUTS (no bathymetry).
    """
    occ = np.asarray(occurrence_arr)
    sea = np.asarray(seasonality_arr)
    # Approximate local pixel area in km2 for EPSG:4326
    km_per_deg_lat = 111.132
    km_per_deg_lon = 111.320 * math.cos(math.radians(center_lat_deg))
    px_area_km2 = abs(res_deg_x) * km_per_deg_lon * abs(res_deg_y) * km_per_deg_lat

    total_px = int(occ.size)
    no_obs = occ == 255
    valid = ~no_obs
    water = valid & (occ >= 1) & (occ <= 100)
    permanent = valid & (occ >= 80) & (occ <= 100)
    seasonal = valid & (occ >= 1) & (occ < 80)
    non_water = valid & (occ == 0)

    return {
        "pixel_area_km2": round(px_area_km2, 8),
        "total_roi_area_km2": round(total_px * px_area_km2, 4),
        "valid_observation_area_km2": round(int(np.sum(valid)) * px_area_km2, 4),
        "no_observation_area_km2": round(int(np.sum(no_obs)) * px_area_km2, 4),
        "water_classified_area_km2": round(int(np.sum(water)) * px_area_km2, 4),
        "permanent_water_ge80pct_area_km2": round(
            int(np.sum(permanent)) * px_area_km2, 4
        ),
        "seasonal_water_1_79pct_area_km2": round(
            int(np.sum(seasonal)) * px_area_km2, 4
        ),
        "non_water_area_km2": round(int(np.sum(non_water)) * px_area_km2, 4),
        "mean_seasonality_months_on_water": (
            round(float(np.mean(sea[water & (sea <= 12)])), 2)
            if np.any(water & (sea <= 12))
            else None
        ),
        "reservoir_storage_volume_status": "INSUFFICIENT_INPUTS",
    }


def compute_exploratory_water_balance_residual(
    precip_mm: np.ndarray,
    actual_evap_positive_mm: np.ndarray,
    runoff_mm: np.ndarray,
) -> dict[str, Any]:
    """Compute P - E - R strictly labeled EXPLORATORY_UNCLOSED_WATER_BALANCE."""
    p = np.asarray(precip_mm, dtype=np.float64)
    e = np.asarray(actual_evap_positive_mm, dtype=np.float64)
    r = np.asarray(runoff_mm, dtype=np.float64)
    valid = np.isfinite(p) & np.isfinite(e) & np.isfinite(r)
    if not np.any(valid):
        return {
            "status": "EXPLORATORY_UNCLOSED_WATER_BALANCE",
            "valid_count": 0,
            "is_groundwater_recharge": False,
        }
    res = p[valid] - e[valid] - r[valid]
    return {
        "status": "EXPLORATORY_UNCLOSED_WATER_BALANCE",
        "valid_count": int(np.sum(valid)),
        "mean_residual_mm": round(float(np.mean(res)), 4),
        "std_residual_mm": round(float(np.std(res)), 4),
        "is_groundwater_recharge": False,
    }


def compute_nse(obs: np.ndarray, sim: np.ndarray) -> float | None:
    """Nash-Sutcliffe Efficiency (NSE = 1 - sum((sim-obs)^2) / sum((obs-mean(obs))^2))."""
    o = np.asarray(obs, dtype=np.float64)
    s = np.asarray(sim, dtype=np.float64)
    m = np.isfinite(o) & np.isfinite(s)
    if int(np.sum(m)) < 3:
        return None
    ov, sv = o[m], s[m]
    denom = float(np.sum((ov - np.mean(ov)) ** 2))
    if denom <= 1e-12:
        return None
    return float(1.0 - float(np.sum((sv - ov) ** 2)) / denom)


def compute_kge(obs: np.ndarray, sim: np.ndarray) -> float | None:
    """Kling-Gupta Efficiency (KGE 2009: 1 - sqrt((r-1)^2 + (alpha-1)^2 + (beta-1)^2))."""
    o = np.asarray(obs, dtype=np.float64)
    s = np.asarray(sim, dtype=np.float64)
    m = np.isfinite(o) & np.isfinite(s)
    if int(np.sum(m)) < 3:
        return None
    ov, sv = o[m], s[m]
    so, ss = float(np.std(ov)), float(np.std(sv))
    mo, ms = float(np.mean(ov)), float(np.mean(sv))
    if so <= 1e-12 or ss <= 1e-12 or abs(mo) <= 1e-12:
        return None
    r = float(np.corrcoef(ov, sv)[0, 1])
    alpha = ss / so
    beta = ms / mo
    return float(
        1.0 - math.sqrt((r - 1.0) ** 2 + (alpha - 1.0) ** 2 + (beta - 1.0) ** 2)
    )


def compute_dr6_method_fingerprint() -> dict[str, str]:
    fns = (
        verify_runoff_partition,
        compute_runoff_generation_volume_m3,
        compute_rolling_runoff_sums,
        fit_and_eval_sri_empirical_1d,
        compute_sri_gamma_zero_prob_1d,
        classify_snow_drought_mechanism,
        compute_jrc_surface_water_areas,
        compute_exploratory_water_balance_residual,
        compute_nse,
        compute_kge,
    )
    payload = {
        "phase": DROUGHT6_PHASE_ID,
        "sri_empirical_method": SRI_METHOD_EMPIRICAL_GRINGORTEN,
        "sri_gamma_method": SRI_METHOD_GAMMA_ZERO_PROB,
        "sources": {fn.__name__: inspect.getsource(fn) for fn in fns},
    }
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return {
        "phase": DROUGHT6_PHASE_ID,
        "method_artifact_sha256": hashlib.sha256(raw).hexdigest(),
    }


# ---------------------------------------------------------------------------
# DROUGHT-6R: Hardened Episode Censoring, Snow Drought V2, JRC Geodesic V2,
# and Vectorized/Persisted-Parameter SRI Fit & Recompute Helpers
# ---------------------------------------------------------------------------


def detect_sri_episodes_v2(
    ym_list: list[str],
    sri: np.ndarray,
    *,
    source_revision: str,
    baseline_id: str,
    method_version: str,
    window_months: int,
    entity_id: str,
    threshold: float = -1.0,
) -> list[dict[str, Any]]:
    """Detect threshold-based SRI drought episodes with strict missing-data handling.

    A missing/NaN observation NEVER produces recovery_confirmed=True; instead it
    closes the segment with status='INTERRUPTED_BY_MISSING_DATA' and
    recovery_status='RECOVERY_UNCONFIRMED'.
    """
    arr = np.asarray(sri, dtype=np.float64)
    n = len(arr)
    episodes: list[dict[str, Any]] = []
    in_ep = False
    start_i = 0

    def _emit(end_i: int, reason: str) -> None:
        seg = arr[start_i : end_i + 1]
        left_c = start_i == 0
        right_c = reason == "END_OF_RECORD"
        interrupted = reason == "MISSING_DATA"
        recovery_conf = reason == "RECOVERED_OBSERVED"
        if interrupted:
            censor_status = "INTERRUPTED_BY_MISSING_DATA"
            rec_status = "RECOVERY_UNCONFIRMED"
        elif right_c:
            censor_status = "RIGHT_CENSORED"
            rec_status = "RECOVERY_UNCONFIRMED"
        elif left_c:
            censor_status = "LEFT_CENSORED"
            rec_status = (
                "RECOVERY_CONFIRMED" if recovery_conf else "RECOVERY_UNCONFIRMED"
            )
        else:
            censor_status = "CONFIRMED"
            rec_status = "RECOVERY_CONFIRMED"

        s_ym, e_ym = ym_list[start_i], ym_list[end_i]
        ep_key = f"{source_revision}|{baseline_id}|{method_version}|W{window_months}|{entity_id}|{s_ym}|{e_ym}"
        ep_id = hashlib.sha256(ep_key.encode("utf-8")).hexdigest()[:16]
        episodes.append(
            {
                "episode_id": f"sri_ep_{ep_id}",
                "definition_type": "THRESHOLD_BELOW_SRI",
                "threshold": threshold,
                "entity_id": entity_id,
                "window_months": window_months,
                "baseline_id": baseline_id,
                "method_version": method_version,
                "start_ym": s_ym,
                "end_ym": e_ym,
                "duration_months": int(end_i - start_i + 1),
                "min_sri": round(float(np.nanmin(seg)), 4),
                "cumulative_severity": round(float(np.nansum(np.abs(seg))), 4),
                "status": censor_status,
                "recovery_status": rec_status,
                "left_censored": left_c,
                "right_censored": right_c,
                "interrupted_by_missing_data": interrupted,
                "recovery_confirmed": recovery_conf,
            }
        )

    for i in range(n):
        v = float(arr[i])
        if not np.isfinite(v):
            if in_ep:
                _emit(i - 1, "MISSING_DATA")
                in_ep = False
            continue
        if v <= threshold:
            if not in_ep:
                in_ep = True
                start_i = i
        else:
            if in_ep:
                _emit(i - 1, "RECOVERED_OBSERVED")
                in_ep = False
    if in_ep:
        _emit(n - 1, "END_OF_RECORD")
    return episodes


def classify_snow_drought_mechanism_v2(
    swe_mm: float | None,
    swe_ref_mean_mm: float | None,
    total_precip_anom_pct: float | None,
    temp_2m_anom_c: float | None,
    *,
    min_swe_climatology_mm: float = 10.0,
) -> dict[str, Any]:
    """Classify snow drought using BOTH total precipitation and 2m temperature anomalies.

    Returns INSUFFICIENT_INPUTS if total_precip_anom_pct or temp_2m_anom_c is missing.
    Never uses snowfall deficit alone as proof of low total precipitation.
    """
    if (
        swe_mm is None
        or swe_ref_mean_mm is None
        or not (np.isfinite(swe_mm) and np.isfinite(swe_ref_mean_mm))
    ):
        return {
            "swe_deficit_pct": None,
            "mechanism": "INSUFFICIENT_INPUTS",
            "snow_climatology_ready": False,
        }
    if swe_ref_mean_mm < min_swe_climatology_mm:
        return {
            "swe_deficit_pct": None,
            "mechanism": "INSUFFICIENT_INPUTS",
            "snow_climatology_ready": False,
        }
    deficit_pct = 100.0 * (swe_mm - swe_ref_mean_mm) / swe_ref_mean_mm
    if deficit_pct >= -20.0:
        return {
            "swe_deficit_pct": round(deficit_pct, 2),
            "mechanism": "NO_SNOW_DEFICIT",
            "snow_climatology_ready": True,
        }
    if (
        total_precip_anom_pct is None
        or temp_2m_anom_c is None
        or not (np.isfinite(total_precip_anom_pct) and np.isfinite(temp_2m_anom_c))
    ):
        return {
            "swe_deficit_pct": round(deficit_pct, 2),
            "mechanism": "INSUFFICIENT_INPUTS",
            "snow_climatology_ready": True,
        }

    low_p = total_precip_anom_pct <= -15.0
    warm_t = temp_2m_anom_c >= 0.8
    if low_p and warm_t:
        mech = "COMPOUND_SNOW_DROUGHT_RESEARCH"
    elif low_p:
        mech = "DRY_SNOW_DROUGHT_RESEARCH"
    elif warm_t:
        mech = "WARM_SNOW_DROUGHT_RESEARCH"
    else:
        mech = "AMBIGUOUS_MECHANISM"
    return {
        "swe_deficit_pct": round(deficit_pct, 2),
        "mechanism": mech,
        "snow_climatology_ready": True,
    }


def compute_jrc_surface_water_areas_v2(
    occurrence_arr: np.ndarray,
    seasonality_arr: np.ndarray,
    change_arr: np.ndarray,
    *,
    bbox: list[float],
) -> dict[str, Any]:
    """Compute geodesic equal-area JRC GSW breakdown without mislabeling occurrence.

    Strictly separates historical_detected_water_footprint_area,
    high_occurrence_water_area (>=80%), low_to_moderate_occurrence_water_area (1-79%),
    seasonality_month_count (from seasonality layer only), and occurrence_change_indicator.
    """
    occ = np.asarray(occurrence_arr)
    sea = np.asarray(seasonality_arr)
    chg = np.asarray(change_arr)
    parity_ok = (occ.shape == sea.shape) and (occ.shape == chg.shape)
    if not parity_ok:
        raise ValueError(
            f"JRC layer grid parity mismatch: occ={occ.shape}, sea={sea.shape}, chg={chg.shape}"
        )

    nrows, ncols = occ.shape
    min_lon, min_lat, max_lon, max_lat = bbox
    lat_edges = np.linspace(max_lat, min_lat, nrows + 1)
    dlon_rad = math.radians((max_lon - min_lon) / max(ncols, 1))
    # Exact authalic WGS84 ellipsoid zone area per row (km2 per pixel in row r)
    r_earth_km = 6371.0072
    row_px_area_km2 = (
        (r_earth_km**2)
        * abs(dlon_rad)
        * np.abs(np.sin(np.radians(lat_edges[:-1])) - np.sin(np.radians(lat_edges[1:])))
    )
    area_grid = np.broadcast_to(row_px_area_km2[:, None], (nrows, ncols))

    no_obs = occ == 255
    valid = ~no_obs
    detected = valid & (occ >= 1) & (occ <= 100)
    high_occ = valid & (occ >= 80) & (occ <= 100)
    low_mod_occ = valid & (occ >= 1) & (occ < 80)
    non_water = valid & (occ == 0)

    valid_sea = detected & (sea >= 1) & (sea <= 12)
    # JRC change layer: 0..200 represents -100%..+100% (value - 100), 253/254/255 = nodata/no-water
    valid_chg = detected & (chg <= 200)

    return {
        "layer_grid_parity_verified": True,
        "shape": [int(nrows), int(ncols)],
        "area_method": "WGS84_AUTHALIC_LATITUDE_BAND_EQUAL_AREA",
        "total_roi_area_km2": round(float(np.sum(area_grid)), 4),
        "valid_observation_area_km2": round(float(np.sum(area_grid[valid])), 4),
        "no_observation_area_km2": round(float(np.sum(area_grid[no_obs])), 4),
        "historical_detected_water_footprint_area_km2": round(
            float(np.sum(area_grid[detected])), 4
        ),
        "high_occurrence_water_area_km2": round(float(np.sum(area_grid[high_occ])), 4),
        "low_to_moderate_occurrence_water_area_km2": round(
            float(np.sum(area_grid[low_mod_occ])), 4
        ),
        "non_water_valid_area_km2": round(float(np.sum(area_grid[non_water])), 4),
        "seasonality_month_count_mean": (
            round(float(np.mean(sea[valid_sea])), 2) if np.any(valid_sea) else None
        ),
        "occurrence_change_indicator_mean_pct": (
            round(float(np.mean(chg[valid_chg].astype(np.float64) - 100.0)), 2)
            if np.any(valid_chg)
            else None
        ),
        "monthly_time_series_available": False,
        "current_lake_area_available": False,
        "reservoir_storage_volume_status": "INSUFFICIENT_INPUTS",
    }


def eval_sri_empirical_from_persisted_params(
    months: np.ndarray,
    rolling_runoff_mm: np.ndarray,
    ref_params: dict[int, dict[str, Any]] | dict[str, dict[str, Any]],
) -> np.ndarray:
    """Recompute empirical Gringorten SRI strictly from persisted ref_sorted parameters."""
    mos = np.asarray(months, dtype=np.int32)
    vals = np.asarray(rolling_runoff_mm, dtype=np.float64)
    out = np.full(vals.size, np.nan, dtype=np.float64)
    params_any: dict[Any, dict[str, Any]] = dict(ref_params)
    for m in range(1, 13):
        pm = params_any.get(m) or params_any.get(str(m))
        if not pm or pm.get("status") != "VALID":
            continue
        ref_sorted = np.asarray(pm["ref_sorted"], dtype=np.float64)
        n_ref = int(ref_sorted.size)
        for i in np.where(mos == m)[0]:
            v = float(vals[i])
            if not np.isfinite(v):
                continue
            if v < ref_sorted[0]:
                p = (0.5 - 0.44) / (n_ref + 0.12)
            elif v > ref_sorted[-1]:
                p = (n_ref + 0.5 - 0.44) / (n_ref + 0.12)
            else:
                less = float(np.sum(ref_sorted < v))
                eq = float(np.sum(ref_sorted == v))
                rank = less + 0.5 * (eq + 1.0) if eq > 0 else less + 0.5
                p = (rank - 0.44) / (n_ref + 0.12)
            out[i] = float(
                _norm_ppf_acklam(np.array([np.clip(p, 1e-6, 1.0 - 1e-6)]))[0]
            )
    return out


def fit_and_eval_sri_gamma_zero_prob_series(
    years: np.ndarray,
    months: np.ndarray,
    rolling_runoff_mm: np.ndarray,
    *,
    ref_start_year: int = 1991,
    ref_end_year: int = 2020,
) -> dict[str, Any]:
    """Fit 1991-2020 calendar-month Gamma-with-zero-probability params & evaluate full series."""
    yrs = np.asarray(years, dtype=np.int32)
    mos = np.asarray(months, dtype=np.int32)
    vals = np.asarray(rolling_runoff_mm, dtype=np.float64)
    sri = np.full(vals.size, np.nan, dtype=np.float64)
    params_by_month: dict[int, dict[str, Any]] = {}
    statuses: list[str] = ["MISSING_INPUT"] * vals.size

    for m in range(1, 13):
        ref_v = vals[(mos == m) & (yrs >= ref_start_year) & (yrs <= ref_end_year)]
        ref_v = ref_v[np.isfinite(ref_v)]
        if ref_v.size < 20:
            params_by_month[m] = {
                "status": "INSUFFICIENT_SAMPLE",
                "n_ref": int(ref_v.size),
            }
            continue
        q = float(np.mean(ref_v == 0.0))
        pos = ref_v[ref_v > 0.0]
        if pos.size < 10 or float(np.std(pos)) <= 1e-12:
            params_by_month[m] = {"status": "DEGENERATE_OR_CONSTANT_SERIES", "q": q}
            continue
        mean_p = float(np.mean(pos))
        a_stat = math.log(mean_p) - float(np.mean(np.log(pos)))
        if a_stat <= 1e-12:
            params_by_month[m] = {"status": "DEGENERATE_GAMMA_SHAPE", "q": q}
            continue
        alpha = (1.0 + math.sqrt(1.0 + 4.0 * a_stat / 3.0)) / (4.0 * a_stat)
        beta = mean_p / alpha
        params_by_month[m] = {
            "status": "VALID",
            "n_ref": int(ref_v.size),
            "alpha": alpha,
            "beta": beta,
            "q": q,
        }
        for i in np.where(mos == m)[0]:
            v = float(vals[i])
            if not np.isfinite(v):
                statuses[int(i)] = "MISSING_INPUT"
                continue
            if v < 0.0:
                statuses[int(i)] = "NEGATIVE_RUNOFF_EXCLUDED_FROM_GAMMA"
                continue
            if v == 0.0:
                h_val = q if q > 0.0 else 0.5 / (ref_v.size + 1.0)
            else:
                h_val = q + (1.0 - q) * _regularized_gamma_p(alpha, v / beta)
            h_clip = float(np.clip(h_val, 1e-6, 1.0 - 1e-6))
            sri[i] = float(_norm_ppf_acklam(np.array([h_clip]))[0])
            statuses[int(i)] = "VALID_GAMMA_ZERO_PROB"

    return {
        "method_version": SRI_METHOD_GAMMA_ZERO_PROB,
        "baseline_id": SRI_BASELINE_GAMMA_ID,
        "sri_values": sri,
        "statuses": statuses,
        "params_by_month": params_by_month,
    }


def eval_sri_gamma_from_persisted_params(
    months: np.ndarray,
    rolling_runoff_mm: np.ndarray,
    params_by_month: dict[int, dict[str, Any]] | dict[str, dict[str, Any]],
) -> np.ndarray:
    """Recompute Gamma-with-zero-probability SRI strictly from persisted alpha/beta/q."""
    mos = np.asarray(months, dtype=np.int32)
    vals = np.asarray(rolling_runoff_mm, dtype=np.float64)
    out = np.full(vals.size, np.nan, dtype=np.float64)
    params_any: dict[Any, dict[str, Any]] = dict(params_by_month)
    for m in range(1, 13):
        pm = params_any.get(m) or params_any.get(str(m))
        if not pm or pm.get("status") != "VALID":
            continue
        alpha = float(pm["alpha"])
        beta = float(pm["beta"])
        q = float(pm["q"])
        n_ref = int(pm["n_ref"])
        for i in np.where(mos == m)[0]:
            v = float(vals[i])
            if not np.isfinite(v) or v < 0.0:
                continue
            h_val = (
                (q if q > 0.0 else 0.5 / (n_ref + 1.0))
                if v == 0.0
                else (q + (1.0 - q) * _regularized_gamma_p(alpha, v / beta))
            )
            out[i] = float(
                _norm_ppf_acklam(np.array([np.clip(h_val, 1e-6, 1.0 - 1e-6)]))[0]
            )
    return out
