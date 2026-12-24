"""DROUGHT-3: Reference Evapotranspiration (FAO-56 Penman-Monteith), Provider PEV,
Exploratory Thornthwaite PET, Climatic Water Balance (D = P - ET0), and
3-Parameter Log-Logistic Unbiased-PWM SPEI-1/3/6/9/12/24 Engine.

Pure Python / NumPy implementation (zero new runtime dependencies).
"""

from __future__ import annotations

import calendar
import hashlib
import inspect
import json
import math
from typing import Any, Literal, Mapping, Sequence

import numpy as np

from .meteorological_drought import (
    SPI_WINDOWS_MONTHS,
    TAIL_CLIP_EPS,
    _norm_ppf_np,
    classify_spi_severity,
)

SPEI_WINDOWS_MONTHS: tuple[int, ...] = SPI_WINDOWS_MONTHS

ET0_METHOD_FAO56_DAILY = "fao56_pm_daily_standard_v1.0"
ET0_METHOD_FAO56_MONTHLY_APPROX = "fao56_pm_monthly_approx_era5l_v1.0"
PET_METHOD_ERA5L_PEV = "era5l_provider_open_water_pev_v1.0"
PET_METHOD_THORNTHWAITE = "thornthwaite_1948_exploratory_v1.0"
PET_METHOD_HARGREAVES = "hargreaves_samani_1985_v1.0"

SPEI_METHOD_LOGLOGISTIC_PWM = "spei_loglogistic_unbiased_pwm_v1.0"
SPEI_BASELINE_FAO56_APPROX_ID = "ERA5_LAND_MONTHLY_SPEI_FAO56_APPROX_1991_2020_V1"
SPEI_BASELINE_FAO56_APPROX_V2_ID = "ERA5_LAND_MONTHLY_SPEI_FAO56_APPROX_1991_2020_V2"
SPEI_BASELINE_THORNTHWAITE_ID = "ERA5_LAND_MONTHLY_SPEI_THORNTHWAITE_1991_2020_V1"
SPEI_EPISODE_METHOD_VERSION = "mckee_1993_spei_negative_run_reaching_neg1_v1.0"

MethodReadinessStatus = Literal[
    "READY_RESEARCH",
    "INSUFFICIENT_INPUTS",
    "APPROXIMATE_METHOD",
    "NOT_AVAILABLE",
    "FAILED_QC",
]

ET0_METHOD_REGISTRY: tuple[dict[str, Any], ...] = (
    {
        "method_id": ET0_METHOD_FAO56_DAILY,
        "name": "FAO-56 Penman-Monteith Daily Standard",
        "time_step": "DAILY",
        "national_readiness": "INSUFFICIENT_INPUTS",
        "is_fao56_reference_et0": True,
        "required_inputs": [
            "daily_tmax",
            "daily_tmin",
            "daily_rh_or_ea",
            "daily_scalar_wind_2m",
            "daily_solar_radiation",
        ],
        "limitation": "MET-3 daily ERA5 national production is 0/105; available for daily point/pilot verification only.",
    },
    {
        "method_id": ET0_METHOD_FAO56_MONTHLY_APPROX,
        "name": "FAO-56 Penman-Monteith Monthly Approximation (ERA5-Land Group B)",
        "time_step": "MONTHLY_APPROX",
        "national_readiness": "APPROXIMATE_METHOD",
        "is_fao56_reference_et0": False,
        "required_inputs": [
            "monthly_mean_t2m",
            "monthly_mean_d2m",
            "monthly_mean_sp",
            "monthly_mean_u10_v10_vector",
            "monthly_mean_ssrd",
            "monthly_mean_str_or_rnl",
        ],
        "limitation": (
            "Uses monthly mean T2m (not mean daily Tmax/Tmin), monthly mean dewpoint, "
            "and monthly mean U/V vector magnitude (not mean scalar wind speed). "
            "Explicitly tagged APPROXIMATE_METHOD, never daily FAO-56 totals."
        ),
    },
    {
        "method_id": PET_METHOD_ERA5L_PEV,
        "name": "ECMWF ERA5-Land Provider-Defined Potential Evaporation (pev)",
        "time_step": "MONTHLY",
        "national_readiness": "READY_RESEARCH",
        "is_fao56_reference_et0": False,
        "required_inputs": ["era5_land_pev_00utc_repaired"],
        "limitation": (
            "Open-water / pan evaporation equivalent (parameter 228251), native upward flux negative; "
            "NOT FAO-56 reference grass crop ET0 and NOT standard ERA5 agricultural pev."
        ),
    },
    {
        "method_id": PET_METHOD_THORNTHWAITE,
        "name": "Thornthwaite (1948) Temperature-Based PET (Exploratory)",
        "time_step": "MONTHLY",
        "national_readiness": "APPROXIMATE_METHOD",
        "is_fao56_reference_et0": False,
        "required_inputs": ["monthly_mean_t2m", "latitude"],
        "limitation": "EXPLORATORY temperature-only PET; ignores humidity, wind, and radiation.",
    },
    {
        "method_id": PET_METHOD_HARGREAVES,
        "name": "Hargreaves-Samani (1985) Temperature-Range PET",
        "time_step": "MONTHLY",
        "national_readiness": "INSUFFICIENT_INPUTS",
        "is_fao56_reference_et0": False,
        "required_inputs": [
            "mean_daily_tmax",
            "mean_daily_tmin",
            "extraterrestrial_radiation",
        ],
        "limitation": "Requires mean daily Tmax and Tmin (not available in monthly averaged ERA5-Land).",
    },
)


# ---------------------------------------------------------------------------
# 1. FAO-56 Penman-Monteith Core Physics
# ---------------------------------------------------------------------------


def saturation_vapour_pressure_kpa(temp_c: float | np.ndarray) -> Any:
    """FAO-56 Eq. 11: e^0(T) = 0.6108 * exp(17.27 * T / (T + 237.3)) [kPa]."""
    return 0.6108 * np.exp((17.27 * temp_c) / (temp_c + 237.3))


def slope_vapour_pressure_curve_kpa_c(temp_c: float | np.ndarray) -> Any:
    """FAO-56 Eq. 13: Delta = 4098 * e^0(T) / (T + 237.3)^2 [kPa/degC]."""
    es = saturation_vapour_pressure_kpa(temp_c)
    return (4098.0 * es) / ((temp_c + 237.3) ** 2)


def wind_10m_to_2m_fao56(u10_ms: float | np.ndarray) -> Any:
    """FAO-56 Eq. 47: u2 = u10 * 4.87 / ln(67.8 * 10 - 5.42) [m/s]."""
    factor = 4.87 / math.log(67.8 * 10.0 - 5.42)
    return u10_ms * factor


def psychrometric_constant_kpa_c(pressure_kpa: float | np.ndarray) -> Any:
    """FAO-56 Eq. 8: gamma = 0.000665 * P [kPa/degC]."""
    return 0.000665 * pressure_kpa


def extraterrestrial_radiation_mj_m2_day(lat_deg: float | np.ndarray, doy: int) -> Any:
    """FAO-56 Eq. 21-25: Daily extraterrestrial radiation Ra [MJ m^-2 day^-1]."""
    phi = np.deg2rad(lat_deg)
    dr = 1.0 + 0.033 * math.cos((2.0 * math.pi * doy) / 365.0)
    delta = 0.409 * math.sin(((2.0 * math.pi * doy) / 365.0) - 1.39)
    tan_prod = np.clip(-np.tan(phi) * math.tan(delta), -1.0, 1.0)
    ws = np.arccos(tan_prod)
    gsc = 0.0820
    ra = (
        (24.0 * 60.0 / math.pi)
        * gsc
        * dr
        * (
            ws * np.sin(phi) * math.sin(delta)
            + np.cos(phi) * np.cos(delta) * np.sin(ws)
        )
    )
    return np.maximum(0.0, ra)


def compute_fao56_et0_daily(
    *,
    tmax_c: float,
    tmin_c: float,
    ea_kpa: float | None = None,
    rh_max_pct: float | None = None,
    rh_min_pct: float | None = None,
    u2_ms: float | None = None,
    u10_ms: float | None = None,
    rs_mj_m2_day: float | None = None,
    sunshine_hours: float | None = None,
    lat_deg: float,
    elevation_m: float,
    doy: int,
    pressure_kpa: float | None = None,
    soil_heat_flux_mj_m2_day: float = 0.0,
) -> dict[str, Any]:
    """Standard Daily FAO-56 Penman-Monteith ET0 (mm/day) for point/worked-example QA."""
    if not (math.isfinite(tmax_c) and math.isfinite(tmin_c)) or tmax_c < tmin_c:
        return {"status": "INVALID_TEMPERATURE", "et0_mm_day": None}
    tmean = 0.5 * (tmax_c + tmin_c)
    es_max = float(saturation_vapour_pressure_kpa(tmax_c))
    es_min = float(saturation_vapour_pressure_kpa(tmin_c))
    es = 0.5 * (es_max + es_min)

    if ea_kpa is not None:
        ea = float(ea_kpa)
    elif rh_max_pct is not None and rh_min_pct is not None:
        ea = 0.5 * (es_min * (rh_max_pct / 100.0) + es_max * (rh_min_pct / 100.0))
    else:
        return {"status": "MISSING_HUMIDITY_INPUT", "et0_mm_day": None}

    if u2_ms is not None:
        u2 = float(u2_ms)
    elif u10_ms is not None:
        u2 = float(wind_10m_to_2m_fao56(u10_ms))
    else:
        return {"status": "MISSING_WIND_INPUT", "et0_mm_day": None}

    if u2 < 0.0 or ea < 0.0:
        return {"status": "INVALID_PHYSICAL_INPUT", "et0_mm_day": None}

    ra = float(extraterrestrial_radiation_mj_m2_day(lat_deg, doy))
    phi = math.radians(lat_deg)
    delta_s = 0.409 * math.sin(((2.0 * math.pi * doy) / 365.0) - 1.39)
    ws = math.acos(max(-1.0, min(1.0, -math.tan(phi) * math.tan(delta_s))))
    daylight_h = (24.0 / math.pi) * ws

    if rs_mj_m2_day is not None:
        rs = float(rs_mj_m2_day)
    elif sunshine_hours is not None:
        rs = (0.25 + 0.50 * (sunshine_hours / daylight_h)) * ra
    else:
        return {"status": "MISSING_RADIATION_INPUT", "et0_mm_day": None}

    rso = (0.75 + 2e-5 * elevation_m) * ra
    rns = (1.0 - 0.23) * rs
    sigma = 4.903e-9
    tmax_k4 = (tmax_c + 273.16) ** 4
    tmin_k4 = (tmin_c + 273.16) ** 4
    rs_rso = min(1.0, max(0.0, rs / rso)) if rso > 0 else 0.0
    rnl = (
        sigma
        * 0.5
        * (tmax_k4 + tmin_k4)
        * (0.34 - 0.14 * math.sqrt(max(0.0, ea)))
        * (1.35 * rs_rso - 0.35)
    )
    rn = rns - rnl

    p_kpa = (
        float(pressure_kpa)
        if pressure_kpa is not None
        else 101.3 * (((293.0 - 0.0065 * elevation_m) / 293.0) ** 5.26)
    )
    gamma = float(psychrometric_constant_kpa_c(p_kpa))
    delta = float(slope_vapour_pressure_curve_kpa_c(tmean))
    vpd = max(0.0, es - ea)
    et0 = (
        0.408 * delta * (rn - soil_heat_flux_mj_m2_day)
        + gamma * (900.0 / (tmean + 273.0)) * u2 * vpd
    ) / (delta + gamma * (1.0 + 0.34 * u2))

    return {
        "status": "VALID" if math.isfinite(et0) else "NONFINITE_OUTPUT",
        "method_id": ET0_METHOD_FAO56_DAILY,
        "et0_mm_day": round(et0, 4) if math.isfinite(et0) else None,
        "es_kpa": round(es, 4),
        "ea_kpa": round(ea, 4),
        "vpd_kpa": round(vpd, 4),
        "delta_kpa_c": round(delta, 5),
        "gamma_kpa_c": round(gamma, 5),
        "rn_mj_m2_day": round(rn, 4),
        "u2_ms": round(u2, 4),
        "ra_mj_m2_day": round(ra, 4),
    }


def compute_fao56_et0_monthly_approx_matrix(
    *,
    t2m_c: np.ndarray,
    d2m_c: np.ndarray,
    sp_pa: np.ndarray,
    u10_ms: np.ndarray,
    v10_ms: np.ndarray,
    ssrd_j_m2_day: np.ndarray,
    str_net_j_m2_day: np.ndarray,
    ym_list: Sequence[tuple[int, int]],
) -> dict[str, Any]:
    """Vectorized Monthly-Approximation FAO-56 ET0 (mm/month) from ERA5-Land Group B.

    EXPLICITLY tagged APPROXIMATE_METHOD:
    - Uses monthly mean T2m (not mean daily Tmax/Tmin),
    - Uses monthly mean dewpoint Tdew for ea,
    - Uses monthly vector wind norm sqrt(u10^2 + v10^2) (NOT mean scalar wind speed),
    - Uses FAO-56 reference grass albedo (0.23) on ERA5-Land ssrd + net thermal str,
    - Sets monthly soil heat flux G = 0.0 (avoiding future-month lookahead so strict-as-of is preserved).
    """
    t_len, n_cells = t2m_c.shape
    days_vec = np.array(
        [calendar.monthrange(y, m)[1] for y, m in ym_list], dtype=np.float64
    )[:, None]

    finite_all = (
        np.isfinite(t2m_c)
        & np.isfinite(d2m_c)
        & np.isfinite(sp_pa)
        & np.isfinite(u10_ms)
        & np.isfinite(v10_ms)
        & np.isfinite(ssrd_j_m2_day)
        & np.isfinite(str_net_j_m2_day)
    )
    nonfinite_input_count = int(np.sum(~finite_all))
    invalid_pressure_mask = finite_all & (sp_pa <= 0.0)
    invalid_radiation_mask = finite_all & (ssrd_j_m2_day < 0.0)
    # Physical violation: dewpoint exceeding air temperature by > 0.5 C
    dewpoint_gt_t2m_mask = finite_all & ((d2m_c - t2m_c) > 0.5)
    minor_dewpoint_cap_mask = finite_all & (d2m_c > t2m_c) & ((d2m_c - t2m_c) <= 0.5)

    valid = (
        finite_all
        & (~invalid_pressure_mask)
        & (~invalid_radiation_mask)
        & (~dewpoint_gt_t2m_mask)
    )

    es = saturation_vapour_pressure_kpa(np.where(valid, t2m_c, 15.0))
    ea = np.minimum(es, saturation_vapour_pressure_kpa(np.where(valid, d2m_c, 10.0)))
    vpd = np.maximum(0.0, es - ea)
    delta = slope_vapour_pressure_curve_kpa_c(np.where(valid, t2m_c, 15.0))
    p_kpa = np.where(valid, sp_pa, 101325.0) / 1000.0
    gamma = psychrometric_constant_kpa_c(p_kpa)

    # Monthly mean vector magnitude -> 2m (explicitly NOT scalar mean wind speed!)
    u10_vec_norm = np.sqrt(
        np.where(valid, u10_ms, 0.0) ** 2 + np.where(valid, v10_ms, 0.0) ** 2
    )
    u2 = wind_10m_to_2m_fao56(u10_vec_norm)

    # Convert ERA5-Land J/m^2/day -> MJ/m^2/day; apply FAO-56 reference grass albedo 0.23
    rs_mj = np.where(valid, ssrd_j_m2_day, 0.0) / 1e6
    rns_ref = (1.0 - 0.23) * rs_mj
    # ERA5-Land str is net thermal downward (normally negative -> outgoing longwave); Rn = Rns + str_mj
    str_mj = np.where(valid, str_net_j_m2_day, 0.0) / 1e6
    rn_ref = rns_ref + str_mj

    et0_day = (
        0.408 * delta * rn_ref
        + gamma * (900.0 / (np.where(valid, t2m_c, 15.0) + 273.0)) * u2 * vpd
    ) / (delta + gamma * (1.0 + 0.34 * u2))

    neg_mask = valid & np.isfinite(et0_day) & (et0_day < 0.0)
    neg_count = int(np.sum(neg_mask))
    # Mask negative/nonfinite ET0 to NaN so physically invalid values never silently enter D = P - ET0
    phys_ok = valid & np.isfinite(et0_day) & (et0_day >= 0.0)
    et0_mm_month = np.where(phys_ok, et0_day * days_vec, np.nan)
    return {
        "method_id": ET0_METHOD_FAO56_MONTHLY_APPROX,
        "readiness_status": "APPROXIMATE_METHOD",
        "soil_heat_flux_policy": "G=0_NO_FUTURE_MONTH_LOOKAHEAD_NOT_ALONE_STRICT_AS_OF",
        "strict_as_of_requires_provider_publication_provenance": True,
        "et0_mm_month": et0_mm_month,
        "vpd_kpa": np.where(phys_ok, vpd, np.nan),
        "negative_et0_cell_months": neg_count,
        "qc_flags": {
            "nonfinite_input_cell_months": nonfinite_input_count,
            "invalid_pressure_cell_months": int(np.sum(invalid_pressure_mask)),
            "invalid_radiation_cell_months": int(np.sum(invalid_radiation_mask)),
            "dewpoint_gt_t2m_masked_cell_months": int(np.sum(dewpoint_gt_t2m_mask)),
            "minor_dewpoint_cap_cell_months": int(np.sum(minor_dewpoint_cap_mask)),
            "negative_et0_masked_cell_months": neg_count,
        },
        "valid_cell_months": int(np.sum(np.isfinite(et0_mm_month))),
    }


def compute_thornthwaite_pet_monthly_matrix(
    *,
    t2m_c: np.ndarray,
    lat_deg_vec: np.ndarray,
    ym_list: Sequence[tuple[int, int]],
    reference_start_year: int = 1991,
    reference_end_year: int = 2020,
) -> dict[str, Any]:
    """Exploratory Thornthwaite (1948) PET (mm/month) with heat index I fitted strictly on 1991-2020."""
    t_len, n_cells = t2m_c.shape
    years = np.array([y for y, _ in ym_list], dtype=np.int32)
    months = np.array([m for _, m in ym_list], dtype=np.int32)

    # Reference 1991-2020 monthly mean temperature climatology (12, N) -> leakage-free heat index I
    t_clim = np.zeros((12, n_cells), dtype=np.float64)
    for m in range(1, 13):
        idx = (
            (months == m)
            & (years >= reference_start_year)
            & (years <= reference_end_year)
        )
        with np.errstate(all="ignore"):
            t_clim[m - 1] = np.nanmean(t2m_c[idx], axis=0)

    heat_i = np.sum((np.maximum(0.0, t_clim) / 5.0) ** 1.514, axis=0)
    a_exp = 6.75e-7 * (heat_i**3) - 7.71e-5 * (heat_i**2) + 1.792e-2 * heat_i + 0.49239

    # Mid-month day-of-year daylight correction factor (N/12)*(days/30)
    mid_doys = [15, 46, 74, 105, 135, 166, 196, 227, 258, 288, 319, 349]
    phi = np.deg2rad(lat_deg_vec)
    pet_out = np.full((t_len, n_cells), np.nan, dtype=np.float64)
    for ti, (yr, mo) in enumerate(ym_list):
        doy = mid_doys[mo - 1]
        days = calendar.monthrange(yr, mo)[1]
        delta = 0.409 * math.sin(((2.0 * math.pi * doy) / 365.0) - 1.39)
        ws = np.arccos(np.clip(-np.tan(phi) * math.tan(delta), -1.0, 1.0))
        daylight_h = (24.0 / math.pi) * ws
        k_corr = (daylight_h / 12.0) * (days / 30.0)

        t_row = t2m_c[ti]
        ok = np.isfinite(t_row) & np.isfinite(heat_i) & (heat_i > 0.0)
        raw_pet = np.where(
            ok & (t_row > 0.0),
            16.0
            * k_corr
            * ((10.0 * np.maximum(0.0, t_row) / np.where(ok, heat_i, 1.0)) ** a_exp),
            np.where(ok, 0.0, np.nan),
        )
        pet_out[ti] = raw_pet

    return {
        "method_id": PET_METHOD_THORNTHWAITE,
        "readiness_status": "APPROXIMATE_METHOD",
        "is_exploratory": True,
        "pet_mm_month": pet_out,
        "valid_cell_months": int(np.sum(np.isfinite(pet_out))),
    }


def convert_era5_land_evap_to_positive_mm_month(
    raw_m_day: np.ndarray,
    ym_list: Sequence[tuple[int, int]],
) -> np.ndarray:
    """Convert ECMWF ERA5-Land e / pev (m/day, upward negative) -> positive upward depth (mm/month)."""
    days_vec = np.array(
        [calendar.monthrange(y, m)[1] for y, m in ym_list], dtype=np.float64
    )[:, None]
    return np.where(np.isfinite(raw_m_day), -raw_m_day * days_vec * 1000.0, np.nan)


# ---------------------------------------------------------------------------
# 2. Climatic Water Balance D = P - ET0 (Negative Values Valid, Never Clipped!)
# ---------------------------------------------------------------------------


def compute_climatic_water_balance(
    precip_mm_month: np.ndarray,
    et0_mm_month: np.ndarray,
) -> np.ndarray:
    """D = P - ET0 (mm/month). Missing P or ET0 yields NaN; negative D is preserved."""
    if precip_mm_month.shape != et0_mm_month.shape:
        raise ValueError("precip_mm_month and et0_mm_month must have identical shapes.")
    valid = (
        np.isfinite(precip_mm_month)
        & (precip_mm_month >= 0.0)
        & np.isfinite(et0_mm_month)
    )
    return np.where(valid, precip_mm_month - et0_mm_month, np.nan)


def compute_rolling_water_balance_sums(
    water_balance: np.ndarray,
    window_months: int,
) -> np.ndarray:
    """Contiguous complete rolling sums of D = P - ET0 (negative values valid; NaN never zero-filled)."""
    if window_months <= 0:
        raise ValueError("window_months must be positive.")
    arr = np.asarray(water_balance, dtype=np.float64)
    if window_months == 1:
        return np.where(np.isfinite(arr), arr, np.nan)
    out = np.full_like(arr, np.nan)
    t_len = arr.shape[0]
    if t_len < window_months:
        return out
    for t in range(window_months - 1, t_len):
        sl = arr[t - window_months + 1 : t + 1]
        ok = np.all(np.isfinite(sl), axis=0)
        out[t] = np.where(ok, np.sum(np.where(ok, sl, 0.0), axis=0), np.nan)
    return out


# ---------------------------------------------------------------------------
# 3. 3-Parameter Log-Logistic Unbiased-PWM SPEI Engine
#    (Vicente-Serrano et al. 2010; Begueria et al. 2014)
# ---------------------------------------------------------------------------


def fit_loglogistic_pwm_scalar(
    values: Sequence[float | None],
    *,
    min_valid_samples: int = 24,
) -> dict[str, Any]:
    """Fit 3-parameter Generalized Logistic / Log-Logistic via unbiased PWM (Hosking 1990 / Begueria 2014).

    Uses L-moments (l1 = w0, l2 = w0 - 2*w1, l3 = w0 - 6*w1 + 6*w2) with kappa = -l3/l2 in (-1, 1).
    Algebraically identical to Vicente-Serrano (2010) 3-param Log-Logistic when kappa < 0,
    and also handles symmetric (kappa = 0) and left-skewed (kappa > 0) water balance series.
    """
    clean = sorted(
        float(v) for v in values if v is not None and math.isfinite(float(v))
    )
    n = len(clean)
    if n < min_valid_samples:
        return {
            "status": "INSUFFICIENT_REFERENCE_SAMPLES",
            "fit_valid": False,
            "n_total": n,
            "xi": None,
            "alpha": None,
            "kappa": None,
            "beta": None,
            "gamma": None,
        }
    if clean[-1] - clean[0] <= 1e-12:
        return {
            "status": "CONSTANT_SERIES",
            "fit_valid": False,
            "n_total": n,
            "xi": None,
            "alpha": None,
            "kappa": None,
            "beta": None,
            "gamma": None,
        }
    w0 = sum(clean) / n
    w1 = sum(((n - 1 - i) / (n - 1)) * clean[i] for i in range(n)) / n
    w2 = (
        sum(
            (((n - 1 - i) * (n - 2 - i)) / ((n - 1) * (n - 2))) * clean[i]
            for i in range(n)
        )
        / n
    )
    l1 = w0
    l2 = w0 - 2.0 * w1
    l3 = w0 - 6.0 * w1 + 6.0 * w2
    if not math.isfinite(l2) or l2 <= 1e-12:
        return {
            "status": "DEGENERATE_L2_SCALE",
            "fit_valid": False,
            "n_total": n,
            "xi": None,
            "alpha": None,
            "kappa": None,
            "beta": None,
            "gamma": None,
        }
    kappa = -l3 / l2
    if not math.isfinite(kappa) or abs(kappa) >= 0.999:
        return {
            "status": "INVALID_KAPPA_SUPPORT",
            "fit_valid": False,
            "n_total": n,
            "xi": None,
            "alpha": None,
            "kappa": None,
            "beta": None,
            "gamma": None,
        }
    if abs(kappa) < 1e-7:
        alpha = l2
        xi = l1
        beta_equiv = None
        gamma_bound = None
    else:
        pi_k = math.pi * kappa
        g_ratio = pi_k / math.sin(pi_k)
        alpha = l2 / g_ratio
        xi = l1 - alpha * ((1.0 - g_ratio) / kappa)
        beta_equiv = -1.0 / kappa if kappa < 0.0 else None
        gamma_bound = xi + (alpha / kappa)

    if not (math.isfinite(alpha) and alpha > 0.0 and math.isfinite(xi)):
        return {
            "status": "INVALID_GLO_PARAMS",
            "fit_valid": False,
            "n_total": n,
            "xi": None,
            "alpha": None,
            "kappa": None,
            "beta": None,
            "gamma": None,
        }
    return {
        "status": "CONVERGED",
        "fit_valid": True,
        "n_total": n,
        "xi": xi,
        "alpha": alpha,
        "kappa": kappa,
        "beta": beta_equiv,
        "gamma": gamma_bound,
        "estimator": "UNBIASED_PWM_GLO_BEGUERIA_2014",
    }


def eval_loglogistic_spei_scalar(
    x: float | None,
    params: Mapping[str, Any],
    *,
    tail_clip_eps: float = TAIL_CLIP_EPS,
) -> dict[str, Any]:
    """Evaluate 3-parameter GLO / Log-Logistic CDF & standard normal SPEI with strict support check."""
    if x is None or not math.isfinite(float(x)):
        return {
            "spei": None,
            "status": "MISSING_INPUT",
            "out_of_support": False,
            "was_clipped": False,
        }
    if not params.get("fit_valid"):
        return {
            "spei": None,
            "status": "WITHHELD_INVALID_FIT",
            "out_of_support": False,
            "was_clipped": False,
        }
    xi = float(params["xi"])
    alpha = float(params["alpha"])
    kappa = float(params["kappa"])
    xv = float(x)

    if abs(kappa) < 1e-7:
        y = (xv - xi) / alpha
    else:
        arg = 1.0 - kappa * ((xv - xi) / alpha)
        if arg <= 0.0:
            return {
                "spei": None,
                "status": "OUT_OF_DISTRIBUTION_SUPPORT",
                "out_of_support": True,
                "was_clipped": False,
            }
        y = -math.log(arg) / kappa

    if -y > 700.0:
        f_raw = 0.0
    elif -y < -700.0:
        f_raw = 1.0
    else:
        f_raw = 1.0 / (1.0 + math.exp(-y))
    was_clipped = f_raw <= tail_clip_eps or f_raw >= (1.0 - tail_clip_eps)
    f_clip = max(tail_clip_eps, min(1.0 - tail_clip_eps, f_raw))
    spei_val = float(_norm_ppf_np(np.array([f_clip]))[0])
    return {
        "spei": spei_val,
        "status": "VALID",
        "out_of_support": False,
        "unclipped_f": f_raw,
        "was_clipped": was_clipped,
        "severity": classify_spi_severity(spei_val),
    }


def fit_loglogistic_pwm_matrix_vectorized(
    ym_list: Sequence[tuple[int, int]],
    rolling_d_matrix: np.ndarray,
    *,
    reference_start_year: int = 1991,
    reference_end_year: int = 2020,
    min_valid_samples: int = 24,
) -> dict[str, Any]:
    """Vectorized 12-calendar-month GLO/Log-Logistic unbiased-PWM fit strictly on 1991-2020."""
    _, n_cells = rolling_d_matrix.shape
    years = np.array([y for y, _ in ym_list], dtype=np.int32)
    months = np.array([m for _, m in ym_list], dtype=np.int32)

    xi_arr = np.full((12, n_cells), np.nan, dtype=np.float64)
    alpha_arr = np.full((12, n_cells), np.nan, dtype=np.float64)
    kappa_arr = np.full((12, n_cells), np.nan, dtype=np.float64)
    n_total_arr = np.zeros((12, n_cells), dtype=np.int32)
    fit_valid = np.zeros((12, n_cells), dtype=bool)

    for m in range(1, 13):
        mi = m - 1
        ref_idx = np.where(
            (months == m)
            & (years >= reference_start_year)
            & (years <= reference_end_year)
        )[0]
        sub = rolling_d_matrix[ref_idx, :]
        n_rows = sub.shape[0]
        valid_m = np.isfinite(sub)
        n_tot = np.sum(valid_m, axis=0)
        n_total_arr[mi] = n_tot

        full_ok = n_tot == n_rows
        if np.any(full_ok) and n_rows >= min_valid_samples:
            cols_f = np.where(full_ok)[0]
            s_full = np.sort(sub[:, cols_f], axis=0)
            spread = s_full[-1, :] - s_full[0, :]
            i_vec = np.arange(n_rows, dtype=np.float64)[:, None]
            c1 = (n_rows - 1.0 - i_vec) / (n_rows - 1.0)
            c2 = ((n_rows - 1.0 - i_vec) * (n_rows - 2.0 - i_vec)) / (
                (n_rows - 1.0) * (n_rows - 2.0)
            )
            w0 = np.mean(s_full, axis=0)
            w1 = np.mean(c1 * s_full, axis=0)
            w2 = np.mean(c2 * s_full, axis=0)
            l1 = w0
            l2 = w0 - 2.0 * w1
            l3 = w0 - 6.0 * w1 + 6.0 * w2

            l2_ok = (spread > 1e-12) & np.isfinite(l2) & (l2 > 1e-12)
            kappa = np.where(l2_ok, -l3 / np.where(l2_ok, l2, 1.0), np.nan)
            k_ok = l2_ok & np.isfinite(kappa) & (np.abs(kappa) < 0.999)

            near_zero = k_ok & (np.abs(kappa) < 1e-7)
            non_zero = k_ok & (~near_zero)
            pi_k = np.where(non_zero, math.pi * kappa, 1.0)
            g_ratio = np.where(non_zero, pi_k / np.sin(pi_k), 1.0)
            alpha = np.where(near_zero, l2, np.where(non_zero, l2 / g_ratio, np.nan))
            xi = np.where(
                near_zero,
                l1,
                np.where(
                    non_zero,
                    l1 - alpha * ((1.0 - g_ratio) / np.where(non_zero, kappa, 1.0)),
                    np.nan,
                ),
            )
            all_ok = k_ok & np.isfinite(alpha) & (alpha > 0.0) & np.isfinite(xi)

            xi_arr[mi, cols_f] = np.where(all_ok, xi, np.nan)
            alpha_arr[mi, cols_f] = np.where(all_ok, alpha, np.nan)
            kappa_arr[mi, cols_f] = np.where(all_ok, kappa, np.nan)
            fit_valid[mi, cols_f] = all_ok

        part_cols = np.where((~full_ok) & (n_tot >= min_valid_samples))[0]
        for ci in part_cols.tolist():
            res = fit_loglogistic_pwm_scalar(
                [float(v) if math.isfinite(float(v)) else None for v in sub[:, ci]],
                min_valid_samples=min_valid_samples,
            )
            if res["fit_valid"]:
                xi_arr[mi, ci] = float(res["xi"])
                alpha_arr[mi, ci] = float(res["alpha"])
                kappa_arr[mi, ci] = float(res["kappa"])
                fit_valid[mi, ci] = True

    return {
        "xi": xi_arr,
        "alpha": alpha_arr,
        "kappa": kappa_arr,
        "n_total": n_total_arr,
        "fit_valid": fit_valid,
        "successful_fits": int(np.sum(fit_valid)),
        "failed_fits": int(fit_valid.size - np.sum(fit_valid)),
    }


def eval_spei_from_fitted_parameters_matrix(
    ym_list: Sequence[tuple[int, int]],
    rolling_d_matrix: np.ndarray,
    fitted_params: Mapping[str, Any],
    *,
    reference_start_year: int = 1991,
    reference_end_year: int = 2020,
    eval_start_year: int = 2021,
    eval_end_year: int = 2025,
    tail_clip_eps: float = TAIL_CLIP_EPS,
) -> dict[str, Any]:
    """Evaluate GLO/Log-Logistic SPEI strictly from reusable reference fitted_params."""
    t_len, n_cells = rolling_d_matrix.shape
    spei_out = np.full((t_len, n_cells), np.nan, dtype=np.float32)
    years = np.array([y for y, _ in ym_list], dtype=np.int32)
    months = np.array([m for _, m in ym_list], dtype=np.int32)

    lower_clipped = 0
    upper_clipped = 0
    out_of_support = 0
    ref_lower_oos = 0
    ref_upper_oos = 0
    eval_lower_oos = 0
    eval_upper_oos = 0
    missing_input_count = 0
    failed_fit_withheld = 0
    oos_full_mask = np.zeros((t_len, n_cells), dtype=bool)

    for m in range(1, 13):
        mi = m - 1
        ok_fit = np.asarray(fitted_params["fit_valid"][mi], dtype=bool)
        app_idx = np.where((months == m) & (years >= reference_start_year))[0]
        if app_idx.size == 0:
            continue
        if np.any(~ok_fit):
            sub_bad = rolling_d_matrix[app_idx][:, ~ok_fit]
            failed_fit_withheld += int(np.sum(np.isfinite(sub_bad)))
            missing_input_count += int(np.sum(~np.isfinite(sub_bad)))
        if not np.any(ok_fit):
            continue
        sub_x = rolling_d_matrix[app_idx][:, ok_fit]
        xi = np.asarray(fitted_params["xi"][mi][ok_fit], dtype=np.float64)[None, :]
        al = np.asarray(fitted_params["alpha"][mi][ok_fit], dtype=np.float64)[None, :]
        ka = np.asarray(fitted_params["kappa"][mi][ok_fit], dtype=np.float64)[None, :]

        fin_x = np.isfinite(sub_x)
        missing_input_count += int(np.sum(~fin_x))
        near_zero = np.abs(ka) < 1e-7
        arg = 1.0 - ka * ((sub_x - xi) / al)
        oos_mask = fin_x & (~near_zero) & (arg <= 0.0)
        out_of_support += int(np.sum(oos_mask))

        # GLO support: kappa < 0 -> lower bound xi + alpha/kappa; kappa > 0 -> upper bound xi + alpha/kappa
        lower_oos_m = oos_mask & (ka < 0.0)
        upper_oos_m = oos_mask & (ka > 0.0)
        app_yrs = years[app_idx][:, None]
        is_ref_m = (app_yrs >= reference_start_year) & (app_yrs <= reference_end_year)
        is_eval_m = (app_yrs >= eval_start_year) & (app_yrs <= eval_end_year)
        ref_lower_oos += int(np.sum(lower_oos_m & is_ref_m))
        ref_upper_oos += int(np.sum(upper_oos_m & is_ref_m))
        eval_lower_oos += int(np.sum(lower_oos_m & is_eval_m))
        eval_upper_oos += int(np.sum(upper_oos_m & is_eval_m))

        in_sup = fin_x & (near_zero | (arg > 0.0))
        y_val = np.where(
            near_zero,
            (sub_x - xi) / al,
            -np.log(np.where(in_sup & (~near_zero), arg, 1.0))
            / np.where(~near_zero, ka, 1.0),
        )
        with np.errstate(over="ignore"):
            f_raw = np.where(
                -y_val > 700.0,
                0.0,
                np.where(
                    -y_val < -700.0,
                    1.0,
                    1.0 / (1.0 + np.exp(np.clip(-y_val, -700.0, 700.0))),
                ),
            )
        low_m = in_sup & (f_raw <= tail_clip_eps)
        high_m = in_sup & (f_raw >= (1.0 - tail_clip_eps))
        lower_clipped += int(np.sum(low_m))
        upper_clipped += int(np.sum(high_m))

        f_clip = np.clip(
            np.where(in_sup, f_raw, 0.5), tail_clip_eps, 1.0 - tail_clip_eps
        )
        spei_sub = np.where(in_sup, _norm_ppf_np(f_clip), np.nan).astype(np.float32)

        cols = np.where(ok_fit)[0]
        spei_out[np.ix_(app_idx, cols)] = spei_sub
        oos_full_mask[np.ix_(app_idx, cols)] = oos_mask

    ref_rows = (years >= reference_start_year) & (years <= reference_end_year)
    eval_rows = (years >= eval_start_year) & (years <= eval_end_year)
    return {
        "spei_matrix": spei_out,
        "oos_mask": oos_full_mask,
        "valid_reference_spei_values": int(np.sum(np.isfinite(spei_out[ref_rows, :]))),
        "valid_evaluation_spei_values": int(
            np.sum(np.isfinite(spei_out[eval_rows, :]))
        ),
        "lower_tail_clipped": lower_clipped,
        "upper_tail_clipped": upper_clipped,
        "clipped_probabilities": lower_clipped + upper_clipped,
        "out_of_support_count": out_of_support,
        "ref_lower_out_of_support": ref_lower_oos,
        "ref_upper_out_of_support": ref_upper_oos,
        "eval_lower_out_of_support": eval_lower_oos,
        "eval_upper_out_of_support": eval_upper_oos,
        "missing_input_count": missing_input_count,
        "failed_fit_withheld_count": failed_fit_withheld,
    }


def compute_et0_method_artifact_fingerprint(
    *,
    method_id: str,
    grid_fingerprint: str,
    input_provenance: Mapping[str, str],
) -> dict[str, Any]:
    """Compute genuine reproducible ET0 method artifact descriptor + SHA-256 over code, constants, units, and inputs."""
    impl_src = inspect.getsource(compute_fao56_et0_monthly_approx_matrix)
    impl_sha = hashlib.sha256(impl_src.encode("utf-8")).hexdigest()
    descriptor = {
        "method_id": method_id,
        "method_version": "1.0-dr3r",
        "readiness_status": "APPROXIMATE_METHOD",
        "implementation_code_sha256": impl_sha,
        "formulas_and_constants": {
            "reference_grass_albedo": 0.23,
            "wind_10m_to_2m_log_factor": round(float(wind_10m_to_2m_fao56(1.0)), 8),
            "psychrometric_coeff": 0.000665,
            "penman_monteith_cn_monthly_daily": 900.0,
            "penman_monteith_cd": 0.34,
            "soil_heat_flux_g_mj_m2_day": 0.0,
            "dewpoint_gt_t2m_mask_threshold_c": 0.5,
            "negative_et0_policy": "MASKED_TO_NAN",
        },
        "unit_conversions": {
            "t2m": "K -> C (-273.15)",
            "d2m": "K -> C (-273.15)",
            "sp": "Pa -> kPa (/1000.0)",
            "ssrd_str": "J/m2/day -> MJ/m2/day (/1e6)",
            "et0": "mm/day * days_in_month -> mm/month",
        },
        "grid_fingerprint": grid_fingerprint,
        "input_provenance_sha256": dict(sorted(input_provenance.items())),
    }
    canonical = json.dumps(descriptor, sort_keys=True, separators=(",", ":")).encode(
        "utf-8"
    )
    return {
        "descriptor": descriptor,
        "et0_method_artifact_sha256": hashlib.sha256(canonical).hexdigest(),
    }


def compute_true_spei_parameter_artifact_sha256(
    window_params: Mapping[int, Mapping[str, Any]],
    *,
    cell_ids: Sequence[str],
    reference_input_manifest_sha256: Mapping[str, str],
    et0_method_id: str,
    grid_fingerprint: str,
    method_version: str = SPEI_METHOD_LOGLOGISTIC_PWM,
) -> str:
    """Deterministic SHA-256 strictly over reference-only SPEI GLO/Log-Logistic parameter arrays."""
    h = hashlib.sha256()
    header = json.dumps(
        {
            "cell_ids": list(cell_ids),
            "et0_method_id": et0_method_id,
            "grid_fingerprint": grid_fingerprint,
            "method_version": method_version,
            "reference_input_manifest_sha256": dict(
                sorted(reference_input_manifest_sha256.items())
            ),
            "windows": sorted(int(w) for w in window_params.keys()),
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    h.update(header)
    for w in sorted(int(k) for k in window_params.keys()):
        p = window_params[w]
        for key in ("xi", "alpha", "kappa", "n_total", "fit_valid"):
            arr = np.ascontiguousarray(p[key])
            h.update(f"|w={w}:{key}:{arr.dtype}:{arr.shape}|".encode("utf-8"))
            h.update(arr.tobytes())
    return h.hexdigest()


# ---------------------------------------------------------------------------
# 4. SPI vs SPEI Comparison Metrics
# ---------------------------------------------------------------------------


def compare_spi_vs_spei(
    spi_vals: np.ndarray,
    spei_vals: np.ndarray,
) -> dict[str, Any]:
    """Compute Pearson r, Spearman rho, drought class agreement, and SPEI - SPI divergence."""
    mask = np.isfinite(spi_vals) & np.isfinite(spei_vals)
    n = int(np.sum(mask))
    if n < 12:
        return {"status": "INSUFFICIENT_COMMON_SAMPLES", "common_samples": n}
    x = spi_vals[mask].astype(np.float64)
    y = spei_vals[mask].astype(np.float64)
    pearson_r = (
        float(np.corrcoef(x, y)[0, 1])
        if np.std(x) > 1e-12 and np.std(y) > 1e-12
        else None
    )
    rx = np.argsort(np.argsort(x)).astype(np.float64)
    ry = np.argsort(np.argsort(y)).astype(np.float64)
    spearman_r = float(np.corrcoef(rx, ry)[0, 1]) if n > 2 else None
    diff = y - x  # SPEI - SPI (negative means SPEI drier due to evaporative demand)
    # Dry-state agreement (both <= -1.0 or both > -1.0)
    dry_agree = float(np.mean((x <= -1.0) == (y <= -1.0)))
    return {
        "status": "COMPARED",
        "common_samples": n,
        "pearson_r": round(pearson_r, 4) if pearson_r is not None else None,
        "spearman_r": round(spearman_r, 4) if spearman_r is not None else None,
        "mean_spei_minus_spi": round(float(np.mean(diff)), 4),
        "std_spei_minus_spi": round(float(np.std(diff)), 4),
        "dry_threshold_agreement_fraction": round(dry_agree, 4),
        "spei_drier_fraction": round(float(np.mean(diff < -0.25)), 4),
    }
