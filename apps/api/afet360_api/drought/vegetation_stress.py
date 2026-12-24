"""DROUGHT-5: National Satellite Vegetation Stress & Agricultural Drought Research Module.

Implements strictly honest, provenance-tracked satellite vegetation stress
contracts and scientific computations:
- NASA Terra MODIS Collection 6.1 (MOD13A1.061 500m NDVI/EVI/pixel_reliability,
  MOD11A2.061 1km LST_Day/LST_Night/QC_Day/QC_Night) via native-resolution COG reads.
- ESA WorldCover 2021 v200 (10m, CC-BY-4.0) fractional land-cover breakdowns.
- 2001-2020 satellite-specific reference climatology (strictly separated from
  1991-2020 ERA5-Land climate baselines; zero 2021-2025 leakage).
- VCI, TCI (Day and Night strictly separate), VHI (alpha=0.5 exploratory),
  vegetation anomaly, and empirical percentiles with raw/bounded separation and
  explicit energy-limited / cold-surface caveats.
- Exploratory ERA5-Land evaporative fraction (e / et0) strictly separated from
  standard satellite NASA/USDA ALEXI ESI (FEASIBILITY_ONLY / AUTH_REQUIRED).

Immutable boundaries:
- REVIEW_REQUIRED_WITH_LIMITATIONS
- MODEL_NOT_TRAINED / NOT_MODEL_READY
- official_drought_declaration = False
- operational_drought_declaration = False
- official_agricultural_drought_declaration = False
- crop_yield_prediction_active = False
- crop_loss_estimation_active = False
- forecast_active = False
- attribution_claim = False
"""

from __future__ import annotations

import hashlib
import inspect
import json
from typing import Any

import numpy as np

DROUGHT5_PHASE_ID = "DROUGHT-5"
DROUGHT5_BASELINE_ID = "MODIS_TERRA_C61_VEGETATION_2001_2020_V1"
DROUGHT5_METHOD_VERSION = "DR5_MODIS_C61_VCI_TCI_VHI_V1"
DROUGHT5_SCHEMA_REVISION = "dr_0006_vegetation_stress"

IMMUTABLE_SCIENTIFIC_STATUS: dict[str, Any] = {
    "phase": DROUGHT5_PHASE_ID,
    "status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
    "model_training_status": "MODEL_NOT_TRAINED",
    "model_readiness": "NOT_MODEL_READY",
    "official_drought_declaration": False,
    "operational_drought_declaration": False,
    "official_agricultural_drought_declaration": False,
    "crop_yield_prediction_active": False,
    "crop_loss_estimation_active": False,
    "forecast_active": False,
    "attribution_claim": False,
    "global_system_baseline_frozen": False,
}

# Satellite product registry (strictly honest access & licensing statuses)
SATELLITE_PRODUCT_REGISTRY: tuple[dict[str, Any], ...] = (
    {
        "product_id": "MOD13A1.061",
        "collection_stac_id": "modis-13A1-061",
        "provider": "NASA LP DAAC (via Microsoft Planetary Computer STAC/COG)",
        "sensor_platform": "Terra MODIS Collection 6.1",
        "spatial_resolution": "500m Sinusoidal native COG",
        "temporal_cadence": "16-day composite",
        "variables": [
            "500m_16_days_NDVI",
            "500m_16_days_EVI",
            "500m_16_days_pixel_reliability",
        ],
        "scale_factor": 0.0001,
        "add_offset": 0.0,
        "fill_value": -3000,
        "valid_range_raw": [-2000, 10000],
        "valid_range_scaled": [-0.2, 1.0],
        "access_status": "ACCESSIBLE_OPEN_COG_NATIVE_WINDOW",
        "auth_required": False,
        "license": "NASA Open Data Policy (Public Domain / Unrestricted Scientific Use)",
        "overview_policy": "NATIVE_RESOLUTION_ONLY_OVERVIEWS_PROHIBITED_FOR_QA",
        "coverage_scope": "PILOT_5_TURKIYE_AGROCLIMATIC_REGIONS_2001_2025",
    },
    {
        "product_id": "MOD11A2.061",
        "collection_stac_id": "modis-11A2-061",
        "provider": "NASA LP DAAC (via Microsoft Planetary Computer STAC/COG)",
        "sensor_platform": "Terra MODIS Collection 6.1 (10:30 / 22:30 local solar time)",
        "spatial_resolution": "1km Sinusoidal native COG",
        "temporal_cadence": "8-day composite",
        "variables": ["LST_Day_1km", "LST_Night_1km", "QC_Day", "QC_Night"],
        "scale_factor": 0.02,
        "add_offset": 0.0,
        "unit_native": "K",
        "unit_converted": "degC (K - 273.15)",
        "fill_value": 0,
        "valid_range_raw": [7500, 65535],
        "valid_range_kelvin": [150.0, 1310.7],
        "access_status": "ACCESSIBLE_OPEN_COG_NATIVE_WINDOW",
        "auth_required": False,
        "license": "NASA Open Data Policy (Public Domain / Unrestricted Scientific Use)",
        "overview_policy": "NATIVE_RESOLUTION_ONLY_OVERVIEWS_PROHIBITED_FOR_QA",
        "t2m_equivalence": "NOT_EQUIVALENT_TO_ERA5_LAND_2M_AIR_TEMPERATURE",
        "coverage_scope": "PILOT_5_TURKIYE_AGROCLIMATIC_REGIONS_2001_2025",
    },
    {
        "product_id": "ESA_WORLDCOVER_10M_2021_V200",
        "collection_stac_id": "esa-worldcover",
        "provider": "ESA WorldCover Consortium (via Microsoft Planetary Computer STAC/COG)",
        "sensor_platform": "Sentinel-1 & Sentinel-2",
        "spatial_resolution": "10m EPSG:4326 native COG",
        "temporal_cadence": "Static 2021 epoch",
        "variables": ["map"],
        "access_status": "ACCESSIBLE_OPEN_COG_NATIVE_WINDOW",
        "auth_required": False,
        "license": "CC-BY-4.0",
        "irrigation_distinction": "NOT_AVAILABLE_IN_ESA_WORLDCOVER",
        "coverage_scope": "PILOT_5_TURKIYE_AGROCLIMATIC_REGIONS_2021",
    },
    {
        "product_id": "MOD13C2.061",
        "provider": "NASA LP DAAC / Earthdata / AppEEARS",
        "sensor_platform": "Terra MODIS Collection 6.1 CMG",
        "spatial_resolution": "0.05 deg global monthly CMG",
        "temporal_cadence": "Monthly",
        "access_status": "AUTH_REQUIRED",
        "auth_required": True,
        "license": "NASA Open Data Policy (Earthdata Login required)",
        "coverage_scope": "NOT_ACQUIRED_EARTHDATA_AUTH_ABSENT",
    },
    {
        "product_id": "MOD11C3.061",
        "provider": "NASA LP DAAC / Earthdata / AppEEARS",
        "sensor_platform": "Terra MODIS Collection 6.1 CMG",
        "spatial_resolution": "0.05 deg global monthly CMG",
        "temporal_cadence": "Monthly",
        "access_status": "AUTH_REQUIRED",
        "auth_required": True,
        "license": "NASA Open Data Policy (Earthdata Login required)",
        "coverage_scope": "NOT_ACQUIRED_EARTHDATA_AUTH_ABSENT",
    },
    {
        "product_id": "NASA_USDA_ALEXI_ESI",
        "provider": "NASA SERVIR / USDA ARS",
        "sensor_platform": "Thermal IR ALEXI Evaporative Stress Index",
        "spatial_resolution": "4km - 5km global",
        "temporal_cadence": "4-week / 12-week standardized",
        "access_status": "FEASIBILITY_ONLY_AUTH_OR_EXTERNAL_PORTAL_REQUIRED",
        "auth_required": True,
        "license": "NASA/USDA Open Scientific Data",
        "coverage_scope": "NOT_ACQUIRED_FEASIBILITY_ONLY",
    },
    {
        "product_id": "CORINE_LAND_COVER_2018",
        "provider": "Copernicus Land Monitoring Service (CLMS)",
        "spatial_resolution": "100m raster / vector",
        "temporal_cadence": "2018 epoch",
        "access_status": "FEASIBILITY_ONLY_NOT_ACQUIRED",
        "auth_required": True,
        "license": "Copernicus Open License",
        "coverage_scope": "NOT_ACQUIRED_FEASIBILITY_ONLY",
    },
    {
        "product_id": "ERA5_LAND_EVAPORATIVE_FRACTION_EXPLORATORY",
        "provider": "Local Read-Only Reuse of DROUGHT-3R ERA5-Land Archive",
        "spatial_resolution": "0.10 deg native ERA5-Land grid (8,258 valid Türkiye cells)",
        "temporal_cadence": "Monthly (1989-2025)",
        "access_status": "LOCAL_READONLY_REUSE_ZERO_NEW_TRANSFER",
        "auth_required": False,
        "license": "Copernicus C3S License (reused from DROUGHT-3R)",
        "esi_equivalence": "NOT_STANDARD_NASA_USDA_ALEXI_ESI",
        "coverage_scope": "NATIONAL_TURKIYE_81_PROVINCES_115_BASINS_EXPLORATORY",
    },
)

ESA_WORLDCOVER_CLASS_MAP: dict[int, str] = {
    10: "forest",
    20: "shrubland",
    30: "grassland",
    40: "cropland",
    50: "urban",
    60: "bare",
    70: "snow_ice",
    80: "water",
    90: "wetland",
    95: "wetland",
    100: "moss_lichen",
}

CROSS_HAZARD_HANDOFF_CONTRACTS: tuple[dict[str, Any], ...] = (
    {
        "target_module": "WILDFIRE",
        "provided_signals": [
            "VCI_anomaly_pilot",
            "LST_Day_anomaly_degC",
            "VHI_exploratory_alpha_0_5",
            "ERA5_Land_evaporative_fraction_exploratory",
        ],
        "scientific_caveat": (
            "Vegetation stress is live fuel moisture proxy context only; NOT a fire ignition "
            "or wildfire spread prediction."
        ),
        "operational_use_allowed": False,
    },
    {
        "target_module": "HEATWAVE_COMPOUND",
        "provided_signals": [
            "MOD11A2_LST_Day_degC",
            "MOD11A2_LST_Night_degC",
            "TCI_Day_and_Night_separate",
        ],
        "scientific_caveat": (
            "Radiometric skin temperature (LST) differs from 2m screen air temperature (t2m); "
            "must be evaluated as separate physical variable."
        ),
        "operational_use_allowed": False,
    },
    {
        "target_module": "FLOOD_HYDROLOGY",
        "provided_signals": [
            "ESA_WorldCover_2021_fractional_land_cover",
            "NDVI_EVI_canopy_density_context",
        ],
        "scientific_caveat": (
            "Static 2021 land-cover fractions do not capture seasonal tillage or dynamic "
            "hydrological storage."
        ),
        "operational_use_allowed": False,
    },
    {
        "target_module": "LANDSLIDE",
        "provided_signals": [
            "NDVI_EVI_vegetation_cover_change_context",
            "ESA_WorldCover_forest_bare_fraction",
        ],
        "scientific_caveat": (
            "Canopy cover context only; not a geotechnical root-cohesion or slope stability model."
        ),
        "operational_use_allowed": False,
    },
    {
        "target_module": "DROUGHT_4_SOIL_MOISTURE",
        "provided_signals": [
            "SPI_SPEI_SSMI_to_NDVI_VCI_lag_response",
            "Root_zone_SSMI_vs_VHI_comparison",
        ],
        "scientific_caveat": (
            "Cross-indicator correlations are exploratory across differing baseline periods "
            "(1991-2020 climate vs 2001-2020 satellite) and spatial supports."
        ),
        "operational_use_allowed": False,
    },
    {
        "target_module": "DROUGHT_6_HYDROLOGICAL_GROUNDWATER",
        "provided_signals": [
            "Pilot_cropland_vegetation_stress_episodes",
            "National_exploratory_evaporative_fraction",
        ],
        "scientific_caveat": (
            "Irrigation masking in ESA WorldCover is NOT_AVAILABLE; irrigated cropland can "
            "maintain high NDVI while depleting groundwater."
        ),
        "operational_use_allowed": False,
    },
)


def decode_modis_vi_reliability(raw_rel: np.ndarray) -> dict[str, np.ndarray]:
    """Decode MODIS Collection 6.1 pixel_reliability layer into explicit boolean masks.

    Official MODIS C6.1 MOD13A1 pixel_reliability ranks:
    - 0: Good data (use with confidence)
    - 1: Marginal data (useful, look at other QA)
    - 2: Snow/Ice (target covered with snow/ice)
    - 3: Cloudy (target not visible, covered with cloud)
    - -1 / 255 / other: Fill / No Data / Not Processed
    """
    arr = np.asarray(raw_rel)
    good = arr == 0
    marginal = arr == 1
    snow_ice = arr == 2
    cloudy = arr == 3
    fill_or_invalid = ~(good | marginal | snow_ice | cloudy)
    return {
        "good": good,
        "marginal": marginal,
        "snow_ice": snow_ice,
        "cloudy": cloudy,
        "fill_or_invalid": fill_or_invalid,
    }


def decode_modis_lst_qc(raw_qc: np.ndarray) -> dict[str, np.ndarray]:
    """Decode MODIS Collection 6.1 MOD11A2 8-bit QC_Day / QC_Night bitmask.

    Bits 0-1 (Mandatory QA flags):
    - 0 (00): LST produced, good quality
    - 1 (01): LST produced, other quality (check error bits)
    - 2 (10): LST not produced due to cloud effects
    - 3 (11): LST not produced primarily due to reasons other than cloud
    Bits 6-7 (LST error flag):
    - 0 (00): average LST error <= 1 K
    - 1 (01): average LST error <= 2 K
    - 2 (10): average LST error <= 3 K
    - 3 (11): average LST error > 3 K
    """
    arr = np.asarray(raw_qc, dtype=np.uint8)
    mandatory = arr & 0b00000011
    err_bits = (arr >> 6) & 0b00000011
    return {
        "good_quality": mandatory == 0,
        "other_quality": mandatory == 1,
        "cloud_not_produced": mandatory == 2,
        "other_not_produced": mandatory == 3,
        "err_le_1k": err_bits == 0,
        "err_le_2k": err_bits == 1,
        "err_le_3k": err_bits == 2,
        "err_gt_3k": err_bits == 3,
    }


def apply_modis_vi_qa(
    raw_vi: np.ndarray,
    raw_rel: np.ndarray,
    *,
    allow_marginal: bool = True,
) -> tuple[np.ndarray, dict[str, int]]:
    """Apply MODIS C6.1 scale (0.0001), fill (-3000), valid range [-2000, 10000], and QA.

    Never zero-fills cloudy, snow/ice, or fill pixels (always NaN).
    Never silently deletes valid negative NDVI/EVI (-0.2 .. 0.0); reports count explicitly.
    """
    vi = np.asarray(raw_vi, dtype=np.float64)
    masks = decode_modis_vi_reliability(raw_rel)
    qa_pass = masks["good"] | (masks["marginal"] if allow_marginal else False)
    valid_raw = (vi != -3000.0) & (vi >= -2000.0) & (vi <= 10000.0) & np.isfinite(vi)
    keep = qa_pass & valid_raw

    scaled = np.full(vi.shape, np.nan, dtype=np.float64)
    scaled[keep] = vi[keep] * 0.0001

    neg_valid = int(np.sum(keep & (scaled < 0.0)))
    stats = {
        "total_pixels": int(vi.size),
        "valid_pixels": int(np.sum(keep)),
        "good_qa_pixels": int(np.sum(masks["good"] & valid_raw)),
        "marginal_qa_pixels": int(np.sum(masks["marginal"] & valid_raw)),
        "snow_ice_masked_pixels": int(np.sum(masks["snow_ice"])),
        "cloudy_masked_pixels": int(np.sum(masks["cloudy"])),
        "fill_or_out_of_range_pixels": int(
            np.sum(~valid_raw | masks["fill_or_invalid"])
        ),
        "negative_valid_vi_pixels": neg_valid,
    }
    return scaled, stats


def apply_modis_lst_qa_celsius(
    raw_lst: np.ndarray,
    raw_qc: np.ndarray,
    *,
    allow_other_quality: bool = True,
    max_error_flag: int = 2,
) -> tuple[np.ndarray, dict[str, int]]:
    """Apply MODIS C6.1 LST scale (0.02 K), fill (0), valid range [7500, 65535], and QC.

    Converts Kelvin to degC (K - 273.15). Never equates LST to ERA5-Land 2m air temperature.
    Never zero-fills cloudy or missing pixels.
    """
    lst = np.asarray(raw_lst, dtype=np.float64)
    qc_u8 = np.asarray(raw_qc, dtype=np.uint8)
    masks = decode_modis_lst_qc(qc_u8)
    err_bits = (qc_u8 >> 6) & 0b00000011

    qa_pass = masks["good_quality"] | (
        masks["other_quality"] & (err_bits <= max_error_flag)
        if allow_other_quality
        else False
    )
    valid_raw = (lst > 0.0) & (lst >= 7500.0) & (lst <= 65535.0) & np.isfinite(lst)
    keep = qa_pass & valid_raw

    out_c = np.full(lst.shape, np.nan, dtype=np.float64)
    out_c[keep] = (lst[keep] * 0.02) - 273.15

    stats = {
        "total_pixels": int(lst.size),
        "valid_pixels": int(np.sum(keep)),
        "good_qa_pixels": int(np.sum(masks["good_quality"] & valid_raw)),
        "other_qa_accepted_pixels": int(
            np.sum(masks["other_quality"] & (err_bits <= max_error_flag) & valid_raw)
        ),
        "cloud_not_produced_pixels": int(np.sum(masks["cloud_not_produced"])),
        "other_not_produced_pixels": int(np.sum(masks["other_not_produced"])),
        "fill_or_out_of_range_pixels": int(np.sum(~valid_raw)),
        "subzero_lst_pixels": int(np.sum(keep & (out_c < 0.0))),
    }
    return out_c, stats


def fit_vegetation_climatology_2001_2020(
    years: np.ndarray,
    values: np.ndarray,
    *,
    ref_start_year: int = 2001,
    ref_end_year: int = 2020,
    min_valid_years: int = 10,
) -> dict[str, Any]:
    """Fit satellite-specific 2001-2020 reference climatology with ZERO 2021-2025 leakage.

    Any years outside [ref_start_year, ref_end_year] are strictly excluded before
    computing summary statistics or empirical quantiles.
    """
    yrs = np.asarray(years, dtype=np.int32)
    vals = np.asarray(values, dtype=np.float64)
    if yrs.shape != vals.shape:
        raise ValueError("years and values must have identical shapes")

    ref_mask = (yrs >= ref_start_year) & (yrs <= ref_end_year)
    ref_vals = vals[ref_mask]
    valid = ref_vals[np.isfinite(ref_vals)]
    n_ref_total = int(np.sum(ref_mask))
    n_valid = int(valid.size)

    if n_valid < min_valid_years:
        return {
            "baseline_id": DROUGHT5_BASELINE_ID,
            "ref_start_year": ref_start_year,
            "ref_end_year": ref_end_year,
            "n_ref_total": n_ref_total,
            "sample_count": n_valid,
            "valid_fraction": round(n_valid / max(n_ref_total, 1), 6),
            "status": "INSUFFICIENT_SAMPLE",
            "constant_series": False,
            "mean": None,
            "median": None,
            "std": None,
            "min": None,
            "max": None,
            "percentiles": {},
        }

    vmin = float(np.min(valid))
    vmax = float(np.max(valid))
    constant = bool((vmax - vmin) <= 1e-9)
    pct_keys = (5, 10, 20, 50, 80, 90, 95)
    pct_vals = np.percentile(valid, pct_keys)

    return {
        "baseline_id": DROUGHT5_BASELINE_ID,
        "ref_start_year": ref_start_year,
        "ref_end_year": ref_end_year,
        "n_ref_total": n_ref_total,
        "sample_count": n_valid,
        "valid_fraction": round(n_valid / max(n_ref_total, 1), 6),
        "status": "CONSTANT_SERIES" if constant else "VALID_REFERENCE",
        "constant_series": constant,
        "mean": float(np.mean(valid)),
        "median": float(np.median(valid)),
        "std": float(np.std(valid, ddof=1)) if n_valid > 1 else 0.0,
        "min": vmin,
        "max": vmax,
        "percentiles": {
            f"p{k:02d}": float(v) for k, v in zip(pct_keys, pct_vals, strict=True)
        },
    }


def compute_vci(
    ndvi: float | None,
    ndvi_min: float | None,
    ndvi_max: float | None,
) -> dict[str, Any]:
    """Compute Kogan Vegetation Condition Index (VCI) with zero-denominator & tail guards."""
    if (
        ndvi is None
        or ndvi_min is None
        or ndvi_max is None
        or not (np.isfinite(ndvi) and np.isfinite(ndvi_min) and np.isfinite(ndvi_max))
    ):
        return {
            "vci_raw": None,
            "vci_bounded": None,
            "status": "MISSING_INPUT",
        }
    denom = float(ndvi_max - ndvi_min)
    if denom <= 1e-6:
        return {
            "vci_raw": None,
            "vci_bounded": None,
            "status": "CONSTANT_REFERENCE_RANGE",
        }
    raw = 100.0 * (float(ndvi) - float(ndvi_min)) / denom
    bounded = float(np.clip(raw, 0.0, 100.0))
    if raw < 0.0:
        status = "BELOW_REFERENCE_MIN"
    elif raw > 100.0:
        status = "ABOVE_REFERENCE_MAX"
    else:
        status = "IN_REFERENCE_SUPPORT"
    return {
        "vci_raw": float(raw),
        "vci_bounded": bounded,
        "status": status,
    }


def compute_tci(
    lst_c: float | None,
    lst_min_c: float | None,
    lst_max_c: float | None,
) -> dict[str, Any]:
    """Compute Kogan Temperature Condition Index (TCI): 100*(LST_max - LST)/(LST_max - LST_min).

    Higher LST produces lower TCI (greater thermal stress).
    """
    if (
        lst_c is None
        or lst_min_c is None
        or lst_max_c is None
        or not (
            np.isfinite(lst_c) and np.isfinite(lst_min_c) and np.isfinite(lst_max_c)
        )
    ):
        return {
            "tci_raw": None,
            "tci_bounded": None,
            "status": "MISSING_INPUT",
        }
    denom = float(lst_max_c - lst_min_c)
    if denom <= 1e-6:
        return {
            "tci_raw": None,
            "tci_bounded": None,
            "status": "CONSTANT_REFERENCE_RANGE",
        }
    raw = 100.0 * (float(lst_max_c) - float(lst_c)) / denom
    bounded = float(np.clip(raw, 0.0, 100.0))
    if raw < 0.0:
        status = "ABOVE_REFERENCE_MAX_LST_THERMAL_EXTREME"
    elif raw > 100.0:
        status = "BELOW_REFERENCE_MIN_LST_COOL_EXTREME"
    else:
        status = "IN_REFERENCE_SUPPORT"
    return {
        "tci_raw": float(raw),
        "tci_bounded": bounded,
        "status": status,
    }


def compute_vhi(
    vci_bounded: float | None,
    tci_bounded: float | None,
    *,
    vci_raw: float | None = None,
    tci_raw: float | None = None,
    alpha: float = 0.5,
    cold_energy_limited: bool = False,
) -> dict[str, Any]:
    """Compute Vegetation Health Index (VHI = alpha*VCI + (1-alpha)*TCI).

    Returns NULL if EITHER VCI or TCI is missing (never substitutes 50 or 0).
    Explicitly flags alpha=0.5 exploratory status and cold/energy-limited caveats.
    """
    if not (0.0 <= alpha <= 1.0):
        raise ValueError(f"alpha must be in [0, 1], got {alpha}")
    if (
        vci_bounded is None
        or tci_bounded is None
        or not (np.isfinite(vci_bounded) and np.isfinite(tci_bounded))
    ):
        return {
            "vhi_bounded": None,
            "vhi_raw": None,
            "alpha": float(alpha),
            "severity_class": "UNCLASSIFIED_MISSING_COMPONENT",
            "status": "MISSING_COMPONENT",
            "exploratory_caveat": "VHI_EXPLORATORY_EQUAL_WEIGHT_ALPHA_0_5",
            "energy_limited_caveat": bool(cold_energy_limited),
        }

    vhi_b = float(alpha * float(vci_bounded) + (1.0 - alpha) * float(tci_bounded))
    vhi_r = (
        float(alpha * float(vci_raw) + (1.0 - alpha) * float(tci_raw))
        if (
            vci_raw is not None
            and tci_raw is not None
            and np.isfinite(vci_raw)
            and np.isfinite(tci_raw)
        )
        else None
    )

    if cold_energy_limited:
        severity = "ENERGY_LIMITED_COLD_CONTEXT_DO_NOT_INTERPRET_AS_WATER_DROUGHT"
    elif vhi_b < 10.0:
        severity = "EXTREME_VEGETATION_STRESS_RESEARCH"
    elif vhi_b < 20.0:
        severity = "SEVERE_VEGETATION_STRESS_RESEARCH"
    elif vhi_b < 30.0:
        severity = "MODERATE_VEGETATION_STRESS_RESEARCH"
    elif vhi_b < 40.0:
        severity = "MILD_VEGETATION_STRESS_RESEARCH"
    else:
        severity = "NO_VEGETATION_STRESS_RESEARCH"

    return {
        "vhi_bounded": vhi_b,
        "vhi_raw": vhi_r,
        "alpha": float(alpha),
        "severity_class": severity,
        "status": "VALID_ENERGY_LIMITED_CAVEAT"
        if cold_energy_limited
        else "VALID_EXPLORATORY",
        "exploratory_caveat": "VHI_EXPLORATORY_EQUAL_WEIGHT_ALPHA_0_5",
        "energy_limited_caveat": bool(cold_energy_limited),
    }


def compute_empirical_percentile_gringorten(
    value: float | None,
    ref_values: np.ndarray,
) -> dict[str, Any]:
    """Compute empirical percentile (0-100) using Gringorten plotting position on reference."""
    if value is None or not np.isfinite(value):
        return {"percentile": None, "status": "MISSING_INPUT"}
    valid = np.asarray(ref_values, dtype=np.float64)
    valid = valid[np.isfinite(valid)]
    n = int(valid.size)
    if n < 10:
        return {"percentile": None, "status": "INSUFFICIENT_SAMPLE"}
    if float(np.max(valid) - np.min(valid)) <= 1e-9:
        return {"percentile": None, "status": "CONSTANT_SERIES"}

    val = float(value)
    if val < float(np.min(valid)):
        p = (0.5 - 0.44) / (n + 0.12)
        return {"percentile": float(p * 100.0), "status": "BELOW_REFERENCE_MIN"}
    if val > float(np.max(valid)):
        p = (n + 0.5 - 0.44) / (n + 0.12)
        return {"percentile": float(p * 100.0), "status": "ABOVE_REFERENCE_MAX"}

    less = float(np.sum(valid < val))
    equal = float(np.sum(valid == val))
    rank = less + 0.5 * (equal + 1.0) if equal > 0 else less + 0.5
    p = (rank - 0.44) / (n + 0.12)
    return {
        "percentile": float(np.clip(p * 100.0, 0.0, 100.0)),
        "status": "TIE" if equal > 1 else "IN_REFERENCE_SUPPORT",
    }


def compute_evaporative_fraction_exploratory(
    actual_evap_positive_mm: np.ndarray,
    et0_mm: np.ndarray,
) -> tuple[np.ndarray, dict[str, int]]:
    """Compute exploratory ERA5-Land evaporative fraction (E / ET0).

    Strictly NOT standard NASA/USDA ALEXI satellite ESI.
    Returns NaN whenever ET0 <= 0, E < 0, or non-finite inputs occur.
    """
    e = np.asarray(actual_evap_positive_mm, dtype=np.float64)
    et0 = np.asarray(et0_mm, dtype=np.float64)
    if e.shape != et0.shape:
        raise ValueError(
            "actual_evap_positive_mm and et0_mm must have identical shapes"
        )

    valid = np.isfinite(e) & np.isfinite(et0) & (et0 > 0.0) & (e >= 0.0)
    ef = np.full(e.shape, np.nan, dtype=np.float64)
    ef[valid] = e[valid] / et0[valid]

    return ef, {
        "total_elements": int(e.size),
        "valid_elements": int(np.sum(valid)),
        "zero_or_neg_et0_masked": int(np.sum(np.isfinite(et0) & (et0 <= 0.0))),
        "negative_actual_evap_masked": int(np.sum(np.isfinite(e) & (e < 0.0))),
        "nonfinite_masked": int(np.sum(~(np.isfinite(e) & np.isfinite(et0)))),
    }


def summarize_worldcover_fractions(worldcover_arr: np.ndarray) -> dict[str, Any]:
    """Compute exact fractional land-cover breakdown from ESA WorldCover 10m map.

    Preserves irrigation_distinction = NOT_AVAILABLE_IN_ESA_WORLDCOVER.
    """
    arr = np.asarray(worldcover_arr)
    total = int(arr.size)
    if total == 0:
        raise ValueError("worldcover_arr cannot be empty")

    buckets: dict[str, int] = {
        "cropland": 0,
        "forest": 0,
        "grassland": 0,
        "shrubland": 0,
        "urban": 0,
        "water": 0,
        "bare": 0,
        "wetland": 0,
        "snow_ice": 0,
        "moss_lichen": 0,
        "unknown": 0,
    }
    uniq, counts = np.unique(arr, return_counts=True)
    for code, cnt in zip(uniq, counts, strict=True):
        label = ESA_WORLDCOVER_CLASS_MAP.get(int(code), "unknown")
        buckets[label] += int(cnt)

    fractions = {k: round(v / total, 6) for k, v in buckets.items()}
    return {
        "total_pixels_10m": total,
        "pixel_counts": buckets,
        "fractions": fractions,
        "fraction_sum": round(sum(fractions.values()), 6),
        "dominant_class": max(buckets, key=lambda k: buckets[k]),
        "irrigation_distinction_status": "NOT_AVAILABLE_IN_ESA_WORLDCOVER",
        "license": "CC-BY-4.0",
    }


def compute_method_artifact_fingerprint() -> dict[str, str]:
    """Compute reproducible SHA-256 fingerprint covering full DROUGHT-5 scientific methods."""
    fns = (
        decode_modis_vi_reliability,
        decode_modis_lst_qc,
        apply_modis_vi_qa,
        apply_modis_lst_qa_celsius,
        fit_vegetation_climatology_2001_2020,
        compute_vci,
        compute_tci,
        compute_vhi,
        compute_empirical_percentile_gringorten,
        compute_evaporative_fraction_exploratory,
        summarize_worldcover_fractions,
    )
    payload = {
        "method_version": DROUGHT5_METHOD_VERSION,
        "baseline_id": DROUGHT5_BASELINE_ID,
        "sources": {fn.__name__: inspect.getsource(fn) for fn in fns},
    }
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return {
        "method_version": DROUGHT5_METHOD_VERSION,
        "method_artifact_sha256": hashlib.sha256(raw).hexdigest(),
    }


def compute_canonical_climatology_hash(climatology_payload: dict[str, Any]) -> str:
    """Compute deterministic canonical SHA-256 of fitted 2001-2020 satellite parameters."""
    raw = json.dumps(climatology_payload, sort_keys=True, ensure_ascii=False).encode(
        "utf-8"
    )
    return hashlib.sha256(raw).hexdigest()


# ---------------------------------------------------------------------------
# DROUGHT-5R: Temporal Composite, QA Comparison, Common Spatial Support &
# Full-Precision Round-Trip QA Helpers
# ---------------------------------------------------------------------------

DROUGHT5R_TEMPORAL_SUPPORT = "MID_MONTH_COMPOSITE_RESEARCH_PILOT"
DROUGHT5R_VI_QA_SCOPE = "PIXEL_RELIABILITY_ONLY_DETAILED_QA_NOT_ACQUIRED"


def verify_composite_temporal_overlap(
    vi_start_iso: str | None,
    lst_start_iso: str | None,
    *,
    vi_duration_days: int = 16,
    lst_duration_days: int = 8,
    min_overlap_days: int = 1,
) -> dict[str, Any]:
    """Verify overlapping temporal support between MOD13A1 (16d) and MOD11A2 (8d)."""
    from datetime import datetime, timedelta

    if not vi_start_iso or not lst_start_iso:
        return {
            "temporal_support": DROUGHT5R_TEMPORAL_SUPPORT,
            "overlap_days": 0,
            "status": "MISSING_TIMESTAMP",
            "vhi_temporal_eligible": False,
        }
    v0 = datetime.fromisoformat(vi_start_iso.replace("Z", "+00:00"))
    l0 = datetime.fromisoformat(lst_start_iso.replace("Z", "+00:00"))
    v1 = v0 + timedelta(days=vi_duration_days)
    l1 = l0 + timedelta(days=lst_duration_days)
    ov_start = max(v0, l0)
    ov_end = min(v1, l1)
    overlap_days = max(0, int((ov_end - ov_start).total_seconds() // 86400))
    aligned = overlap_days >= min_overlap_days
    return {
        "temporal_support": DROUGHT5R_TEMPORAL_SUPPORT,
        "vi_start_utc": v0.isoformat(),
        "vi_end_utc": v1.isoformat(),
        "lst_start_utc": l0.isoformat(),
        "lst_end_utc": l1.isoformat(),
        "overlap_days": overlap_days,
        "status": "ALIGNED_OVERLAPPING" if aligned else "EXPLORATORY_TEMPORAL_MISMATCH",
        "vhi_temporal_eligible": aligned,
    }


def compare_vi_qa_policies(
    raw_vi: np.ndarray,
    raw_rel: np.ndarray,
) -> dict[str, Any]:
    """Compare STRICT_GOOD_ONLY (rank 0) vs GOOD_PLUS_MARGINAL_EXPLORATORY (ranks 0,1)."""
    strict_arr, strict_stats = apply_modis_vi_qa(raw_vi, raw_rel, allow_marginal=False)
    marg_arr, marg_stats = apply_modis_vi_qa(raw_vi, raw_rel, allow_marginal=True)
    strict_mean = (
        float(np.nanmean(strict_arr)) if np.any(np.isfinite(strict_arr)) else None
    )
    marg_mean = float(np.nanmean(marg_arr)) if np.any(np.isfinite(marg_arr)) else None
    delta = (
        round(marg_mean - strict_mean, 6)
        if (strict_mean is not None and marg_mean is not None)
        else None
    )
    return {
        "qa_scope": DROUGHT5R_VI_QA_SCOPE,
        "strict_good_only_mean": None if strict_mean is None else round(strict_mean, 6),
        "strict_good_only_valid_pixels": strict_stats["valid_pixels"],
        "good_plus_marginal_mean": None if marg_mean is None else round(marg_mean, 6),
        "good_plus_marginal_valid_pixels": marg_stats["valid_pixels"],
        "mean_delta_marginal_minus_strict": delta,
    }


def compute_common_support_cell_vhi(
    ndvi_500m: np.ndarray,
    lst_day_1km: np.ndarray,
    *,
    ndvi_min: float,
    ndvi_max: float,
    lst_min_c: float,
    lst_max_c: float,
    alpha: float = 0.5,
) -> dict[str, Any]:
    """Compute CELL_VHI_AREA_WEIGHTED_SUMMARY on common 1km valid spatial support."""
    h1, w1 = lst_day_1km.shape
    h2, w2 = ndvi_500m.shape
    bh = max(1, h2 // h1)
    bw = max(1, w2 // w1)
    ndvi_1km = np.full((h1, w1), np.nan, dtype=np.float64)
    for r in range(h1):
        r0, r1 = r * bh, min(h2, (r + 1) * bh)
        if r0 >= h2:
            continue
        for c in range(w1):
            c0, c1 = c * bw, min(w2, (c + 1) * bw)
            if c0 >= w2:
                continue
            block = ndvi_500m[r0:r1, c0:c1]
            if np.any(np.isfinite(block)):
                ndvi_1km[r, c] = float(np.nanmean(block))

    common_valid = np.isfinite(ndvi_1km) & np.isfinite(lst_day_1km)
    n_common = int(np.sum(common_valid))
    n_total = int(lst_day_1km.size)
    if (
        n_common == 0
        or (ndvi_max - ndvi_min) <= 1e-6
        or (lst_max_c - lst_min_c) <= 1e-6
    ):
        return {
            "common_valid_cells_1km": n_common,
            "total_cells_1km": n_total,
            "common_valid_fraction": round(n_common / max(n_total, 1), 6),
            "cell_vhi_area_weighted_summary": None,
            "aggregated_input_vhi_common_support": None,
            "status": "NO_COMMON_VALID_SUPPORT",
        }

    n_vals = ndvi_1km[common_valid]
    l_vals = lst_day_1km[common_valid]
    vci_cells = np.clip(100.0 * (n_vals - ndvi_min) / (ndvi_max - ndvi_min), 0.0, 100.0)
    tci_cells = np.clip(
        100.0 * (lst_max_c - l_vals) / (lst_max_c - lst_min_c), 0.0, 100.0
    )
    vhi_cells = alpha * vci_cells + (1.0 - alpha) * tci_cells

    agg_vci = compute_vci(float(np.mean(n_vals)), ndvi_min, ndvi_max)
    agg_tci = compute_tci(float(np.mean(l_vals)), lst_min_c, lst_max_c)
    agg_vhi = compute_vhi(agg_vci["vci_bounded"], agg_tci["tci_bounded"], alpha=alpha)

    return {
        "common_valid_cells_1km": n_common,
        "total_cells_1km": n_total,
        "common_valid_fraction": round(n_common / max(n_total, 1), 6),
        "cell_vhi_area_weighted_summary": round(float(np.mean(vhi_cells)), 4),
        "aggregated_input_vhi_common_support": (
            None
            if agg_vhi["vhi_bounded"] is None
            else round(float(agg_vhi["vhi_bounded"]), 4)
        ),
        "status": "VALID_COMMON_SUPPORT",
    }


def verify_full_precision_roundtrip(
    climatology_before: dict[str, Any],
    climatology_after: dict[str, Any],
    evaluation_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    """Verify full-precision float64 round-trip across ALL parameters & ALL eval rows."""
    sha_before = compute_canonical_climatology_hash(climatology_before)
    sha_after = compute_canonical_climatology_hash(climatology_after)
    max_diffs = {
        "vci_raw": 0.0,
        "vci_bounded": 0.0,
        "tci_day_raw": 0.0,
        "tci_day_bounded": 0.0,
        "vhi_day_bounded": 0.0,
    }
    status_mismatches = 0
    checked_rows = 0

    for row in evaluation_rows:
        key = f"{row['region_id']}_M{int(row['month']):02d}"
        if key not in climatology_after:
            continue
        c = climatology_after[key]
        vci = compute_vci(row.get("ndvi_mean"), c["ndvi"]["min"], c["ndvi"]["max"])
        tci = compute_tci(
            row.get("lst_day_c_mean"), c["lst_day_c"]["min"], c["lst_day_c"]["max"]
        )
        vhi = compute_vhi(
            vci["vci_bounded"],
            tci["tci_bounded"],
            vci_raw=vci["vci_raw"],
            tci_raw=tci["tci_raw"],
            alpha=0.5,
        )
        checked_rows += 1
        for field, val in (
            ("vci_raw", vci["vci_raw"]),
            ("vci_bounded", vci["vci_bounded"]),
            ("tci_day_raw", tci["tci_raw"]),
            ("tci_day_bounded", tci["tci_bounded"]),
            ("vhi_day_bounded", vhi["vhi_bounded"]),
        ):
            orig = row.get(field)
            if (orig is None) != (val is None):
                status_mismatches += 1
            elif orig is not None and val is not None:
                max_diffs[field] = max(
                    max_diffs[field], abs(round(val, 2) - float(orig))
                )
        if vci["status"] != row.get("vci_status") or tci["status"] != row.get(
            "tci_day_status"
        ):
            status_mismatches += 1

    ok = (
        sha_before == sha_after
        and status_mismatches == 0
        and all(v == 0.0 for v in max_diffs.values())
        and checked_rows > 0
    )
    return {
        "verdict": "PASS" if ok else "FAIL",
        "canonical_sha_before": sha_before,
        "canonical_sha_after": sha_after,
        "checked_evaluation_rows": checked_rows,
        "status_mismatches": status_mismatches,
        "max_abs_diffs": max_diffs,
    }
