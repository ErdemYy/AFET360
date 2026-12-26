"""DROUGHT-7 / 7R National Compound Drought, Flash Drought & Multi-Indicator Research Engine.

Strict scientific boundaries:
- Research-grade outputs ONLY; never operational/official drought declarations or flash
  drought warnings; never crop yield/loss estimation; never ML forecasting.
- Sign-normalized multi-indicator comparison with explicit agreement/disagreement matrix
  and correlated-indicator double-counting guard (SPI & SPEI share precipitation).
- NEVER silently reweights missing indicators into a full-coverage composite.
- Explicit hot_stress_status ('HOT' / 'NOT_HOT' / 'UNKNOWN') when temperature is missing.
- Compound episodes strictly reject duplicate/misordered/missing timeline steps and NEVER
  mark recovery_confirmed=True across missing data.
- Ford & Labosier (2017) pentad flash drought engine explicitly distinguishes original
  US 0-40 cm root-zone formulation from AFET360 0-7 cm and 0-100 cm adaptations; rejects
  duplicate/invalid/misordered dates, constant reference series, out-of-range percentiles,
  and non-consecutive pentad jumps; includes region_id in deterministic event IDs; supports
  exact persisted-parameter recomputation round-trip.
- EDDI and SESR explicitly marked NOT_AVAILABLE where required sub-monthly inputs are absent.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import inspect
import json
from typing import Any

import numpy as np

DROUGHT7_SCHEMA_REVISION = "dr_0008_compound_drought"
DROUGHT7_METHOD_VERSION = "DR7R_COMPOUND_FLASH_RESEARCH_V2"

IMMUTABLE_DR7_STATUS: dict[str, Any] = {
    "phase": "DROUGHT-7R",
    "status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
    "ml_status": "MODEL_NOT_TRAINED",
    "model_readiness": "NOT_MODEL_READY",
    "calibration_status": "NOT_CALIBRATED",
    "operational_drought_declaration": False,
    "official_drought_declaration": False,
    "official_agricultural_drought_declaration": False,
    "official_flash_drought_warning": False,
    "crop_loss_estimation_active": False,
    "crop_yield_prediction_active": False,
    "forecast_active": False,
    "attribution_claim": False,
    "global_system_baseline_frozen": False,
    "graphify_status": "NOT_RUN",
}

MULTI_INDICATOR_REGISTRY: list[dict[str, Any]] = [
    {
        "indicator_id": "SPI_V2",
        "domain": "METEOROLOGICAL",
        "source_phase": "DROUGHT-2R",
        "baseline_period": "1991-2020",
        "evaluation_period": "2021-2025",
        "sign_convention": "NEGATIVE_IS_DRY",
        "drought_threshold": -1.0,
        "spatial_coverage": "NATIONAL_8258_CELLS_81_PROVINCES_115_BASINS",
        "shared_input_group": "PRECIPITATION_ERA5L_REPAIRED",
    },
    {
        "indicator_id": "SPEI_V2",
        "domain": "METEOROLOGICAL_ATMOSPHERIC_DEMAND",
        "source_phase": "DROUGHT-3R",
        "baseline_period": "1991-2020",
        "evaluation_period": "2021-2025",
        "sign_convention": "NEGATIVE_IS_DRY",
        "drought_threshold": -1.0,
        "spatial_coverage": "NATIONAL_8258_CELLS_81_PROVINCES_115_BASINS",
        "shared_input_group": "PRECIPITATION_ERA5L_REPAIRED",
    },
    {
        "indicator_id": "SSMI_ROOTZONE_V2",
        "domain": "AGRICULTURAL_SOIL_MOISTURE",
        "source_phase": "DROUGHT-4R",
        "baseline_period": "1991-2020",
        "evaluation_period": "2021-2025",
        "sign_convention": "NEGATIVE_IS_DRY",
        "drought_threshold": -1.0,
        "spatial_coverage": "NATIONAL_8225_FIT_CELLS_81_PROVINCES_115_BASINS",
        "shared_input_group": "SOIL_MOISTURE_ERA5L_GROUP_C",
    },
    {
        "indicator_id": "SRI_V3_FULL_SPATIAL",
        "domain": "HYDROLOGICAL_RUNOFF",
        "source_phase": "DROUGHT-7R",
        "baseline_period": "1991-2020",
        "evaluation_period": "2021-2025",
        "sign_convention": "NEGATIVE_IS_DRY",
        "drought_threshold": -1.0,
        "spatial_coverage": "NATIONAL_8258_CELLS_81_PROVINCES_115_BASINS_ALL_5_WINDOWS",
        "shared_input_group": "RUNOFF_ERA5L_GROUP_D_REPAIRED",
    },
    {
        "indicator_id": "SWE_ANOMALY_V2",
        "domain": "SNOW_STORAGE",
        "source_phase": "DROUGHT-6R",
        "baseline_period": "1991-2020",
        "evaluation_period": "2021-2025",
        "sign_convention": "NEGATIVE_IS_DRY",
        "drought_threshold": -20.0,
        "spatial_coverage": "HIGH_SNOW_REGION_2355_CELLS_REF_MAR_SWE_GE_50MM",
        "shared_input_group": "SNOW_ERA5L_GROUP_D",
    },
    {
        "indicator_id": "MODIS_VHI_PILOT",
        "domain": "VEGETATION_STRESS_PILOT",
        "source_phase": "DROUGHT-5R",
        "baseline_period": "2001-2020",
        "evaluation_period": "2021-2025",
        "sign_convention": "LOW_VALUE_IS_STRESS_0_TO_100",
        "drought_threshold": 40.0,
        "spatial_coverage": "PILOT_5_REGIONS_NOT_NATIONAL_WALL_TO_WALL",
        "shared_input_group": "MODIS_C61_STAC_PILOT",
    },
    {
        "indicator_id": "T2M_ANOMALY_HEAT_CONTEXT",
        "domain": "THERMAL_HEAT_STRESS",
        "source_phase": "DROUGHT-1R_MET4R_CONTEXT",
        "baseline_period": "1991-2020",
        "evaluation_period": "2021-2025",
        "sign_convention": "POSITIVE_IS_HOT_STRESS",
        "drought_threshold": 1.5,
        "spatial_coverage": "NATIONAL_8258_CELLS_AND_KONYA_DAILY_PILOT",
        "shared_input_group": "TEMPERATURE_ERA5L",
    },
]

EDDI_SESR_READINESS_CONTRACTS: dict[str, dict[str, Any]] = {
    "EDDI": {
        "indicator_id": "EDDI",
        "full_name": "Evaporative Demand Drought Index (Hobbins et al., 2016)",
        "status": "EDDI_NOT_AVAILABLE",
        "reason": (
            "Requires sub-monthly (pentad/weekly) full FAO-56 Penman-Monteith daily "
            "radiation, wind, humidity, and temperature archives across 1991-2025; "
            "current daily pilot acquires soil moisture + T2m only."
        ),
        "monthly_substitution_allowed": False,
    },
    "SESR": {
        "indicator_id": "SESR",
        "full_name": "Standardized Evaporative Stress Ratio (Christian et al., 2019)",
        "status": "SESR_NOT_AVAILABLE",
        "reason": (
            "Requires pentad/weekly actual evapotranspiration (ET) and potential "
            "evapotranspiration (PET) ratio time series over 1991-2025; not acquired "
            "within DROUGHT-7/7R pilot budget."
        ),
        "monthly_substitution_allowed": False,
    },
}

CROSS_HAZARD_DR7_HANDOFFS: list[dict[str, Any]] = [
    {
        "target_module": "WILDFIRE",
        "contract_id": "DR7_TO_WILDFIRE_COMPOUND_FUEL_DRYNESS_V1",
        "handoff_status": "RESEARCH_CONTRACT_ONLY_NO_RUNTIME_COUPLING",
        "shared_fields": [
            "compound_state",
            "spei_3",
            "ssmi_rootzone_1",
            "t2m_anomaly_c",
            "flash_drought_pilot_flag",
        ],
        "prohibited_claims": [
            "live_fire_ignition_forecast",
            "operational_fwi_replacement",
        ],
    },
    {
        "target_module": "LANDSLIDE",
        "contract_id": "DR7_TO_LANDSLIDE_POST_DROUGHT_RECOVERY_V1",
        "handoff_status": "RESEARCH_CONTRACT_ONLY_NO_RUNTIME_COUPLING",
        "shared_fields": [
            "ssmi_rootzone_1",
            "sri_1",
            "drought_termination_flag",
            "post_drought_wetting_transition",
        ],
        "prohibited_claims": [
            "slope_failure_trigger_forecast",
            "operational_susceptibility_override",
        ],
    },
    {
        "target_module": "FLOOD",
        "contract_id": "DR7_TO_FLOOD_DROUGHT_TO_FLOOD_WHIPLASH_V1",
        "handoff_status": "RESEARCH_CONTRACT_ONLY_NO_RUNTIME_COUPLING",
        "shared_fields": [
            "spi_1",
            "spi_3",
            "sri_1",
            "compound_drought_termination_ym",
            "soil_crusting_antecedent_dryness_context",
        ],
        "prohibited_claims": [
            "operational_flood_routing",
            "dam_operation_guidance",
        ],
    },
    {
        "target_module": "METEOROLOGY",
        "contract_id": "DR7_TO_METEOROLOGY_HEATWAVE_DROUGHT_V1",
        "handoff_status": "RESEARCH_CONTRACT_ONLY_NO_RUNTIME_COUPLING",
        "shared_fields": [
            "compound_hot_dry_flag",
            "t2m_anomaly_c",
            "spei_1",
            "spi_1",
            "met4r_heatwave_alignment_context",
        ],
        "prohibited_claims": [
            "official_heatwave_warning",
            "anthropogenic_attribution_claim",
        ],
    },
]

FLASH_DROUGHT_ADAPTATION_METADATA: dict[str, dict[str, str]] = {
    "FORD_LABOSIER_2017_SURFACE_0_7CM": {
        "original_reference": "Ford & Labosier (2017), Agric. For. Meteorol. (US 0-40 cm root-zone)",
        "adaptation_status": "AFET360_SURFACE_0_7CM_ADAPTATION_NOT_IDENTICAL_TO_ORIGINAL_0_40CM",
        "depth_cm": "0-7",
    },
    "FORD_LABOSIER_2017_ROOTZONE_0_100CM": {
        "original_reference": "Ford & Labosier (2017), Agric. For. Meteorol. (US 0-40 cm root-zone)",
        "adaptation_status": "AFET360_ROOTZONE_0_100CM_ADAPTATION_NOT_IDENTICAL_TO_ORIGINAL_0_40CM",
        "depth_cm": "0-100",
    },
}


def normalize_indicator_sign(
    value: float | None,
    *,
    sign_convention: str,
) -> float | None:
    """Normalize an indicator to stress-positive scale (higher = drier/more stressed)."""
    if value is None or not np.isfinite(value):
        return None
    if sign_convention == "NEGATIVE_IS_DRY":
        return float(-value)
    if sign_convention == "POSITIVE_IS_HOT_STRESS":
        return float(value)
    if sign_convention == "LOW_VALUE_IS_STRESS_0_TO_100":
        return float((50.0 - value) / 15.0)
    raise ValueError(f"Unsupported sign_convention: {sign_convention}")


def safe_pearson_corr(x: np.ndarray, y: np.ndarray) -> float | None:
    """Compute Pearson r returning None (NULL) on constant, invalid, or <3 samples."""
    a = np.asarray(x, dtype=np.float64)
    b = np.asarray(y, dtype=np.float64)
    ok = np.isfinite(a) & np.isfinite(b)
    if int(np.sum(ok)) < 3:
        return None
    ax, by = a[ok], b[ok]
    if float(np.std(ax)) <= 1e-12 or float(np.std(by)) <= 1e-12:
        return None
    r = float(np.corrcoef(ax, by)[0, 1])
    return round(r, 4) if np.isfinite(r) else None


def evaluate_compound_drought_state(
    *,
    spi: float | None,
    spei: float | None,
    ssmi: float | None,
    sri: float | None,
    t2m_anom_c: float | None = None,
    drought_threshold: float = -1.0,
    heat_threshold_c: float = 1.5,
) -> dict[str, Any]:
    """Evaluate multi-indicator compound drought state with zero silent reweighting.

    Explicitly separates hot_stress_status ('HOT', 'NOT_HOT', 'UNKNOWN') when
    temperature anomaly is missing or non-finite.
    """
    core = {"spi": spi, "spei": spei, "ssmi": ssmi, "sri": sri}
    present = {k: float(v) for k, v in core.items() if v is not None and np.isfinite(v)}
    missing = [k for k in ("spi", "spei", "ssmi", "sri") if k not in present]

    dry_flags = {k: (v <= drought_threshold) for k, v in present.items()}
    dry_count = sum(1 for flag in dry_flags.values() if flag)

    met_dry = bool(dry_flags.get("spi", False) or dry_flags.get("spei", False))
    agri_dry = bool(dry_flags.get("ssmi", False))
    hydro_dry = bool(dry_flags.get("sri", False))
    active_domains = [
        d
        for d, flag in (
            ("METEOROLOGICAL", met_dry),
            ("AGRICULTURAL_SOIL_MOISTURE", agri_dry),
            ("HYDROLOGICAL_RUNOFF", hydro_dry),
        )
        if flag
    ]

    if t2m_anom_c is None or not np.isfinite(t2m_anom_c):
        hot_stress_status = "UNKNOWN"
        hot_flag = False
    elif t2m_anom_c >= heat_threshold_c:
        hot_stress_status = "HOT"
        hot_flag = True
    else:
        hot_stress_status = "NOT_HOT"
        hot_flag = False

    if missing:
        completeness = "INCOMPLETE_INDICATOR_SET"
        exploratory_composite = None
        state = "INCOMPLETE_INDICATOR_SET"
    else:
        completeness = "COMPLETE_4_CORE_INDICATORS"
        met_stress = -0.5 * (present["spi"] + present["spei"])
        agri_stress = -present["ssmi"]
        hydro_stress = -present["sri"]
        exploratory_composite = round(
            float((met_stress + agri_stress + hydro_stress) / 3.0), 4
        )
        if met_dry and agri_dry and hydro_dry:
            state = (
                "TRIPLE_COMPOUND_DROUGHT_HOT" if hot_flag else "TRIPLE_COMPOUND_DROUGHT"
            )
        elif len(active_domains) == 2:
            state = "DUAL_COMPOUND_DROUGHT_HOT" if hot_flag else "DUAL_COMPOUND_DROUGHT"
        elif len(active_domains) == 1:
            state = "SINGLE_DOMAIN_DROUGHT_HOT" if hot_flag else "SINGLE_DOMAIN_DROUGHT"
        else:
            state = "HOT_NON_DROUGHT" if hot_flag else "NO_DROUGHT"

    spi_spei_disagree = ("spi" in dry_flags and "spei" in dry_flags) and (
        dry_flags["spi"] != dry_flags["spei"]
    )

    return {
        "compound_state": state,
        "completeness_status": completeness,
        "missing_indicators": missing,
        "present_count": len(present),
        "dry_indicator_count": dry_count,
        "active_physical_domains": active_domains,
        "active_domain_count": len(active_domains),
        "hot_stress_status": hot_stress_status,
        "hot_stress_flag": hot_flag,
        "correlated_met_double_count_guarded": True,
        "spi_spei_disagreement": spi_spei_disagree,
        "exploratory_domain_balanced_stress_score": exploratory_composite,
        "silent_reweighting_applied": False,
        "is_official_drought_index": False,
    }


def _parse_ym_index(ym: str) -> int:
    parts = ym.split("-")
    if len(parts) != 2:
        raise ValueError(f"Invalid YYYY-MM format: {ym}")
    y, m = int(parts[0]), int(parts[1])
    if not (1 <= m <= 12):
        raise ValueError(f"Invalid calendar month in {ym}")
    return y * 12 + (m - 1)


def detect_compound_episodes_v2(
    ym_list: list[str],
    state_records: list[dict[str, Any]],
    *,
    dataset_revision: str,
    baseline_id: str,
    method_version: str,
    entity_id: str,
    window_months: int,
    min_domains: int = 2,
) -> list[dict[str, Any]]:
    """Detect compound drought episodes with strict timeline & missing-data QA.

    - Rejects duplicate or misordered YYYY-MM entries.
    - Detects missing calendar month jumps and treats them as INTERRUPTED_BY_MISSING_DATA.
    - NEVER produces recovery_confirmed=True when interrupted by missing/incomplete data.
    - Deterministic episode_id includes revision, baseline, method, entity, window, span.
    """
    if len(ym_list) != len(state_records):
        raise ValueError("ym_list and state_records length mismatch")
    if not ym_list:
        return []

    ym_indices = [_parse_ym_index(ym) for ym in ym_list]
    if len(set(ym_indices)) != len(ym_indices):
        raise ValueError("Duplicate YYYY-MM detected in compound episode timeline")
    if any(ym_indices[i] <= ym_indices[i - 1] for i in range(1, len(ym_indices))):
        raise ValueError("Misordered YYYY-MM detected in compound episode timeline")

    episodes: list[dict[str, Any]] = []
    n = len(ym_list)
    in_ep = False
    start_i = 0

    def _emit(end_i: int, reason: str) -> None:
        s_ym, e_ym = ym_list[start_i], ym_list[end_i]
        seg = state_records[start_i : end_i + 1]
        peak_dom = max(int(r["active_domain_count"]) for r in seg)
        scores = [
            float(r["exploratory_domain_balanced_stress_score"])
            for r in seg
            if r.get("exploratory_domain_balanced_stress_score") is not None
        ]
        left_c = start_i == 0
        right_c = reason == "END_OF_RECORD"
        interrupted = reason == "MISSING_DATA"
        rec_conf = reason == "RECOVERED_OBSERVED"

        if interrupted:
            censor_status = "INTERRUPTED_BY_MISSING_DATA"
            rec_status = "RECOVERY_UNCONFIRMED"
        elif right_c:
            censor_status = "RIGHT_CENSORED"
            rec_status = "RECOVERY_UNCONFIRMED"
        elif left_c:
            censor_status = "LEFT_CENSORED"
            rec_status = "RECOVERY_CONFIRMED" if rec_conf else "RECOVERY_UNCONFIRMED"
        else:
            censor_status = "CONFIRMED"
            rec_status = "RECOVERY_CONFIRMED"

        ep_key = (
            f"{dataset_revision}|{baseline_id}|{method_version}|"
            f"{entity_id}|W{window_months}|{s_ym}|{e_ym}"
        )
        episodes.append(
            {
                "episode_id": f"cmp_ep_{hashlib.sha256(ep_key.encode('utf-8')).hexdigest()[:16]}",
                "dataset_revision": dataset_revision,
                "baseline_id": baseline_id,
                "method_version": method_version,
                "entity_id": entity_id,
                "window_months": window_months,
                "start_ym": s_ym,
                "end_ym": e_ym,
                "duration_months": end_i - start_i + 1,
                "peak_active_domains": peak_dom,
                "peak_exploratory_stress": round(max(scores), 4) if scores else None,
                "censoring_status": censor_status,
                "recovery_status": rec_status,
                "left_censored": left_c,
                "right_censored": right_c,
                "interrupted_by_missing_data": interrupted,
                "recovery_confirmed": rec_conf,
            }
        )

    for i in range(n):
        # Calendar gap between i-1 and i interrupts an open episode!
        if i > 0 and (ym_indices[i] - ym_indices[i - 1]) > 1 and in_ep:
            _emit(i - 1, "MISSING_DATA")
            in_ep = False

        rec = state_records[i]
        is_complete = rec.get("completeness_status") == "COMPLETE_4_CORE_INDICATORS"
        if not is_complete:
            if in_ep:
                _emit(i - 1, "MISSING_DATA")
                in_ep = False
            continue

        if int(rec["active_domain_count"]) >= min_domains:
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


def compute_compound_sensitivity_analysis(
    spi: np.ndarray,
    spei: np.ndarray,
    ssmi: np.ndarray,
    sri: np.ndarray,
) -> dict[str, Any]:
    """Compare 4 weighting schemes to expose sensitivity to SPI/SPEI correlation."""
    a_spi = np.asarray(spi, dtype=np.float64)
    a_spei = np.asarray(spei, dtype=np.float64)
    a_ssmi = np.asarray(ssmi, dtype=np.float64)
    a_sri = np.asarray(sri, dtype=np.float64)
    ok = (
        np.isfinite(a_spi)
        & np.isfinite(a_spei)
        & np.isfinite(a_ssmi)
        & np.isfinite(a_sri)
    )
    if not np.any(ok):
        return {"status": "INSUFFICIENT_DATA", "valid_samples": 0}

    s1 = -a_spi[ok]
    s2 = -a_spei[ok]
    s3 = -a_ssmi[ok]
    s4 = -a_sri[ok]

    equal_4 = 0.25 * (s1 + s2 + s3 + s4)
    domain_3 = (0.5 * (s1 + s2) + s3 + s4) / 3.0
    no_spi = (s2 + s3 + s4) / 3.0
    no_spei = (s1 + s3 + s4) / 3.0

    return {
        "status": "COMPUTED",
        "valid_samples": int(np.sum(ok)),
        "mean_abs_diff_equal4_vs_domain3": round(
            float(np.mean(np.abs(equal_4 - domain_3))), 4
        ),
        "max_abs_diff_equal4_vs_domain3": round(
            float(np.max(np.abs(equal_4 - domain_3))), 4
        ),
        "mean_abs_diff_no_spi_vs_no_spei": round(
            float(np.mean(np.abs(no_spi - no_spei))), 4
        ),
        "corr_equal4_vs_domain3": safe_pearson_corr(equal_4, domain_3),
        "corr_no_spi_vs_no_spei": safe_pearson_corr(no_spi, no_spei),
        "pct_ge_1_equal4": round(float(100.0 * np.mean(equal_4 >= 1.0)), 2),
        "pct_ge_1_domain3": round(float(100.0 * np.mean(domain_3 >= 1.0)), 2),
        "pct_ge_1_no_spi": round(float(100.0 * np.mean(no_spi >= 1.0)), 2),
        "pct_ge_1_no_spei": round(float(100.0 * np.mean(no_spei >= 1.0)), 2),
    }


def _doy_to_pentad(year: int, month: int, day: int) -> int:
    """Map validated calendar date to 1..73 calendar pentad (Feb 29 -> pentad 12)."""
    d = dt.date(year, month, day)  # Raises ValueError on invalid calendar dates!
    is_leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
    doy = d.timetuple().tm_yday
    if is_leap and doy == 60:
        return 12
    adj_doy = doy - 1 if (is_leap and doy > 60) else doy
    return min(73, (adj_doy - 1) // 5 + 1)


def aggregate_daily_to_calendar_pentads(
    dates_ymd: list[tuple[int, int, int]],
    daily_values: np.ndarray,
) -> dict[str, Any]:
    """Aggregate daily series to 73 calendar pentads/year with strict QA.

    - Validates every (y, m, d) as a real calendar date.
    - Rejects duplicate calendar dates (prevents duplicate days from masking missing days).
    - Rejects misordered daily records.
    - Preserves full contiguous year span [min_year..max_year] so missing years never vanish.
    - ZERO gap interpolation or zero-filling: any incomplete/NaN pentad -> NaN.
    """
    vals = np.asarray(daily_values, dtype=np.float64)
    if vals.shape[0] != len(dates_ymd):
        raise ValueError("dates_ymd and daily_values length mismatch")
    if not dates_ymd:
        raise ValueError("dates_ymd cannot be empty")

    parsed_dates: list[dt.date] = [dt.date(y, m, d) for y, m, d in dates_ymd]
    if len(set(parsed_dates)) != len(parsed_dates):
        raise ValueError("Duplicate calendar date detected in daily input series")
    if any(parsed_dates[i] <= parsed_dates[i - 1] for i in range(1, len(parsed_dates))):
        raise ValueError("Misordered calendar dates detected in daily input series")

    buckets: dict[tuple[int, int], list[float]] = {}
    for d, v in zip(parsed_dates, vals.tolist(), strict=True):
        p = _doy_to_pentad(d.year, d.month, d.day)
        buckets.setdefault((d.year, p), []).append(float(v))

    min_y, max_y = parsed_dates[0].year, parsed_dates[-1].year
    out_years: list[int] = []
    out_pentads: list[int] = []
    out_vals: list[float] = []
    out_day_counts: list[int] = []

    for y in range(min_y, max_y + 1):
        is_leap = y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)
        for p in range(1, 74):
            expected_days = 6 if (is_leap and p == 12) else 5
            arr = buckets.get((y, p), [])
            out_years.append(y)
            out_pentads.append(p)
            out_day_counts.append(len(arr))
            if len(arr) != expected_days or not all(np.isfinite(x) for x in arr):
                out_vals.append(float("nan"))
            else:
                out_vals.append(float(np.mean(arr)))

    return {
        "years": np.array(out_years, dtype=np.int32),
        "pentads": np.array(out_pentads, dtype=np.int32),
        "values": np.array(out_vals, dtype=np.float64),
        "day_counts": np.array(out_day_counts, dtype=np.int32),
        "leap_year_policy": "FEB29_ABSORBED_INTO_PENTAD_12_6DAY_SUPPORT",
        "gap_interpolation_applied": False,
    }


def fit_and_eval_pentad_soil_moisture_percentiles(
    years: np.ndarray,
    pentads: np.ndarray,
    values: np.ndarray,
    *,
    ref_start_year: int = 1991,
    ref_end_year: int = 2020,
    min_ref_years: int = 20,
) -> dict[str, Any]:
    """Compute leakage-free Gringorten empirical percentiles per calendar pentad 1..73.

    - Rejects duplicate (year, pentad) pairs.
    - Rejects constant reference series (status='CONSTANT_SERIES', returns NaN).
    """
    yrs = np.asarray(years, dtype=np.int32)
    pts = np.asarray(pentads, dtype=np.int32)
    vals = np.asarray(values, dtype=np.float64)
    if not (yrs.size == pts.size == vals.size):
        raise ValueError("years, pentads, and values length mismatch")
    pairs = list(zip(yrs.tolist(), pts.tolist(), strict=True))
    if len(set(pairs)) != len(pairs):
        raise ValueError("Duplicate (year, pentad) sample detected")

    pct = np.full(vals.size, np.nan, dtype=np.float64)
    ref_params: dict[int, dict[str, Any]] = {}

    for p in range(1, 74):
        ref_v = vals[(pts == p) & (yrs >= ref_start_year) & (yrs <= ref_end_year)]
        ref_valid = np.sort(ref_v[np.isfinite(ref_v)])
        n_ref = int(ref_valid.size)
        if n_ref < min_ref_years:
            ref_params[p] = {"status": "INSUFFICIENT_SAMPLE", "n_ref": n_ref}
            continue
        if float(ref_valid[-1] - ref_valid[0]) <= 1e-12:
            ref_params[p] = {"status": "CONSTANT_SERIES", "n_ref": n_ref}
            continue
        ref_params[p] = {
            "status": "VALID",
            "n_ref": n_ref,
            "ref_min": float(ref_valid[0]),
            "ref_max": float(ref_valid[-1]),
            "ref_sorted": ref_valid.tolist(),
        }
        for i in np.where(pts == p)[0]:
            v = float(vals[i])
            if not np.isfinite(v):
                continue
            if v < ref_valid[0]:
                rank = 0.5
            elif v > ref_valid[-1]:
                rank = n_ref + 0.5
            else:
                less = float(np.sum(ref_valid < v))
                eq = float(np.sum(ref_valid == v))
                rank = less + 0.5 * (eq + 1.0) if eq > 0 else less + 0.5
            pct[i] = float(100.0 * (rank - 0.44) / (n_ref + 0.12))

    return {
        "percentiles": pct,
        "ref_params": ref_params,
        "ref_period": f"{ref_start_year}-{ref_end_year}",
        "plotting_position": "GRINGORTEN",
    }


def eval_pentad_percentiles_from_persisted_params(
    pentads: np.ndarray,
    values: np.ndarray,
    ref_params: dict[int, dict[str, Any]] | dict[str, dict[str, Any]],
) -> np.ndarray:
    """Recompute pentad empirical percentiles strictly from persisted ref_sorted params."""
    pts = np.asarray(pentads, dtype=np.int32)
    vals = np.asarray(values, dtype=np.float64)
    out = np.full(vals.size, np.nan, dtype=np.float64)
    params_any: dict[Any, dict[str, Any]] = dict(ref_params)
    for p in range(1, 74):
        pm = params_any.get(p) or params_any.get(str(p))
        if not pm or pm.get("status") != "VALID":
            continue
        ref_valid = np.asarray(pm["ref_sorted"], dtype=np.float64)
        n_ref = int(ref_valid.size)
        for i in np.where(pts == p)[0]:
            v = float(vals[i])
            if not np.isfinite(v):
                continue
            if v < ref_valid[0]:
                rank = 0.5
            elif v > ref_valid[-1]:
                rank = n_ref + 0.5
            else:
                less = float(np.sum(ref_valid < v))
                eq = float(np.sum(ref_valid == v))
                rank = less + 0.5 * (eq + 1.0) if eq > 0 else less + 0.5
            out[i] = float(100.0 * (rank - 0.44) / (n_ref + 0.12))
    return out


def detect_ford_labosier_flash_drought(
    years: np.ndarray,
    pentads: np.ndarray,
    percentiles: np.ndarray,
    *,
    depth_method_id: str,
    region_id: str = "KONYA_OVASI_DAILY_PILOT",
    onset_upper_pct: float = 40.0,
    drought_lower_pct: float = 20.0,
    max_onset_pentads: int = 4,
    min_sustained_pentads: int = 2,
    warm_season_pentads: tuple[int, int] = (19, 60),
    is_submonthly_input: bool = True,
) -> dict[str, Any]:
    """Detect AFET360 Ford & Labosier (2017) adapted pentad flash drought events.

    Hardened QA guards:
    - Rejects monthly input substitution.
    - Rejects percentiles outside [0, 100].
    - Enforces exact consecutive pentad step (+1) during rapid intensification & sustain.
    - Requires BOTH pre-onset and drought-onset pentad inside warm_season_pentads.
    - Includes region_id in deterministic event_id to prevent cross-region collisions.
    """
    if not is_submonthly_input:
        raise ValueError(
            "Flash drought detection strictly prohibits monthly input substitution."
        )
    if depth_method_id not in FLASH_DROUGHT_ADAPTATION_METADATA:
        raise ValueError(f"Unsupported depth_method_id: {depth_method_id}")

    yrs = np.asarray(years, dtype=np.int32)
    pts = np.asarray(pentads, dtype=np.int32)
    pct = np.asarray(percentiles, dtype=np.float64)
    finite_pct = pct[np.isfinite(pct)]
    if np.any((finite_pct < 0.0) | (finite_pct > 100.0)):
        raise ValueError("Percentiles must lie strictly within [0, 100]")

    p_idx = yrs * 73 + (pts - 1)
    n = pct.size
    events: list[dict[str, Any]] = []
    i = 0

    while i < n:
        if not np.isfinite(pct[i]) or pct[i] < onset_upper_pct:
            i += 1
            continue
        if not (warm_season_pentads[0] <= int(pts[i]) <= warm_season_pentads[1]):
            i += 1
            continue

        drop_idx: int | None = None
        for step in range(1, max_onset_pentads + 1):
            j = i + step
            if j >= n or not np.isfinite(pct[j]):
                break
            # Enforce exact consecutive calendar pentad continuity!
            if int(p_idx[j] - p_idx[j - 1]) != 1:
                break
            if not (warm_season_pentads[0] <= int(pts[j]) <= warm_season_pentads[1]):
                break
            if pct[j] <= drought_lower_pct:
                drop_idx = j
                break
        if drop_idx is None:
            i += 1
            continue

        end_idx = drop_idx
        censor_status = "CONFIRMED"
        recovery_confirmed = False
        while end_idx + 1 < n:
            if int(p_idx[end_idx + 1] - p_idx[end_idx]) != 1:
                censor_status = "INTERRUPTED_BY_MISSING_DATA"
                break
            nxt = pct[end_idx + 1]
            if not np.isfinite(nxt):
                censor_status = "INTERRUPTED_BY_MISSING_DATA"
                break
            if nxt <= drought_lower_pct:
                end_idx += 1
            else:
                recovery_confirmed = True
                break
        if end_idx + 1 == n and not recovery_confirmed and censor_status == "CONFIRMED":
            censor_status = "RIGHT_CENSORED"

        sustained = end_idx - drop_idx + 1
        if sustained >= min_sustained_pentads:
            onset_pentads = drop_idx - i
            ev_key = (
                f"{region_id}|{depth_method_id}|"
                f"{yrs[i]}-P{pts[i]:02d}|{yrs[drop_idx]}-P{pts[drop_idx]:02d}"
            )
            events.append(
                {
                    "event_id": f"fd_{hashlib.sha256(ev_key.encode('utf-8')).hexdigest()[:14]}",
                    "region_id": region_id,
                    "method_id": depth_method_id,
                    "adaptation_status": FLASH_DROUGHT_ADAPTATION_METADATA[
                        depth_method_id
                    ]["adaptation_status"],
                    "pre_onset_year": int(yrs[i]),
                    "pre_onset_pentad": int(pts[i]),
                    "pre_onset_pct": round(float(pct[i]), 2),
                    "drought_onset_year": int(yrs[drop_idx]),
                    "drought_onset_pentad": int(pts[drop_idx]),
                    "onset_speed_pentads": int(onset_pentads),
                    "end_year": int(yrs[end_idx]),
                    "end_pentad": int(pts[end_idx]),
                    "sustained_pentads": int(sustained),
                    "min_percentile": round(
                        float(np.nanmin(pct[drop_idx : end_idx + 1])), 2
                    ),
                    "censoring_status": censor_status,
                    "recovery_confirmed": recovery_confirmed,
                    "is_official_flash_drought_warning": False,
                }
            )
            i = end_idx + 1
        else:
            i += 1

    return {
        "region_id": region_id,
        "method_id": depth_method_id,
        "adaptation_metadata": FLASH_DROUGHT_ADAPTATION_METADATA[depth_method_id],
        "event_count": len(events),
        "events": events,
        "criteria": {
            "onset_upper_pct": onset_upper_pct,
            "drought_lower_pct": drought_lower_pct,
            "max_onset_pentads": max_onset_pentads,
            "min_sustained_pentads": min_sustained_pentads,
            "warm_season_pentads": list(warm_season_pentads),
            "warm_season_boundary_policy": "BOTH_PRE_ONSET_AND_DROUGHT_ONSET_WITHIN_WARM_SEASON",
        },
        "is_official_flash_drought_warning": False,
    }


def compute_dr7_method_fingerprint() -> dict[str, Any]:
    """Generate deterministic SHA-256 fingerprint of DROUGHT-7/7R method functions."""
    fns: list[Any] = [
        normalize_indicator_sign,
        safe_pearson_corr,
        evaluate_compound_drought_state,
        detect_compound_episodes_v2,
        compute_compound_sensitivity_analysis,
        aggregate_daily_to_calendar_pentads,
        fit_and_eval_pentad_soil_moisture_percentiles,
        eval_pentad_percentiles_from_persisted_params,
        detect_ford_labosier_flash_drought,
    ]
    payload = {
        "method_version": DROUGHT7_METHOD_VERSION,
        "schema_revision": DROUGHT7_SCHEMA_REVISION,
        "sources": {fn.__name__: inspect.getsource(fn) for fn in fns},
        "immutable_status": IMMUTABLE_DR7_STATUS,
    }
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return {
        "method_version": DROUGHT7_METHOD_VERSION,
        "method_artifact_sha256": hashlib.sha256(raw).hexdigest(),
        "function_count": len(fns),
    }
