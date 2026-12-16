"""MET-3 National Climatology, ETCCDI Extreme Indices, WMO-No.1203 Readiness,
2021-2025 Evaluation Period, Station-Reanalysis Comparison, Crosswalk Aggregation,
and Drought/Avalanche Handoff Engine.

Scientific guardrails:
- baseline_frozen = False (1991-2020 research candidate, 10,958 days; 2021-2025 evaluation, 1,826 days).
- Zero leakage: 2021-2025 evaluation data MUST NEVER enter 1991-2020 baseline threshold fitting.
- ERA5_REANALYSIS_CLIMATOLOGY strictly separated from STATION_OBSERVED_CLIMATOLOGY.
- Missing precipitation days are NEVER zero-filled or counted as dry days (CDD).
- Station-ERA5 comparison is NEVER independent forecast validation (ERA5 assimilates synoptic observations).
- 10 km research grid remains provisional=True and generates zero new physical measurements.
"""

from __future__ import annotations

import calendar
import math
from datetime import date, timedelta
from enum import StrEnum
from typing import Annotated, Literal, Self

import numpy as np
from pydantic import Field, FiniteFloat, StrictInt, model_validator

from afet360_api.science.common import Contract, Text

BASELINE_START_DATE = date(1991, 1, 1)
BASELINE_END_DATE = date(2020, 12, 31)
BASELINE_TARGET_DAYS = (BASELINE_END_DATE - BASELINE_START_DATE).days + 1  # 10,958

EVALUATION_START_DATE = date(2021, 1, 1)
EVALUATION_END_DATE = date(2025, 12, 31)
EVALUATION_TARGET_DAYS = (EVALUATION_END_DATE - EVALUATION_START_DATE).days + 1  # 1,826
TOTAL_TARGET_DAYS = BASELINE_TARGET_DAYS + EVALUATION_TARGET_DAYS  # 12,784

DEFAULT_LEAP_DAY_METHOD_VERSION = "feb29_excluded_from_pool_uses_doy59_v2"
LEGACY_LEAP_DAY_METHOD_VERSION = "feb29_pooled_into_doy59_uses_doy59_v1"
ETCCDI_QUANTILE_METHOD: Literal["median_unbiased"] = "median_unbiased"  # Hyndman-Fan R8
NUMPY_DEFAULT_QUANTILE_METHOD: Literal["linear"] = "linear"  # Hyndman-Fan R7


class ClimatologyProductClass(StrEnum):
    ERA5_REANALYSIS_CLIMATOLOGY = "ERA5_REANALYSIS_CLIMATOLOGY"
    STATION_OBSERVED_CLIMATOLOGY = "STATION_OBSERVED_CLIMATOLOGY"


class EtccdiParityStatus(StrEnum):
    ETCCDI_EXACT = "ETCCDI_EXACT"
    ETCCDI_SPEC_ALIGNED = "ETCCDI_SPEC_ALIGNED"
    ETCCDI_BOOTSTRAP_PARITY = "ETCCDI_BOOTSTRAP_PARITY"
    BOOTSTRAP_REQUIRED_NOT_IMPLEMENTED = "BOOTSTRAP_REQUIRED_NOT_IMPLEMENTED"
    AFET360_RESEARCH_VARIANT = "AFET360_RESEARCH_VARIANT"


class PercentileAssessmentMode(StrEnum):
    OUT_OF_BASE_BASELINE_THRESHOLD = "OUT_OF_BASE_BASELINE_THRESHOLD"
    IN_BASE_ZHANG2005_BOOTSTRAP = "IN_BASE_ZHANG2005_BOOTSTRAP"
    IN_BASE_NON_BOOTSTRAP_EXPLORATORY = "IN_BASE_NON_BOOTSTRAP_EXPLORATORY"


class BootstrapStatus(StrEnum):
    NOT_APPLICABLE_OUT_OF_BASE = "NOT_APPLICABLE_OUT_OF_BASE"
    ZHANG2005_BOOTSTRAP_APPLIED = "ZHANG2005_BOOTSTRAP_APPLIED"
    BOOTSTRAP_REQUIRED_NOT_IMPLEMENTED = "BOOTSTRAP_REQUIRED_NOT_IMPLEMENTED"


class IndexCompletenessStatus(StrEnum):
    COMPLETE = "COMPLETE"
    PARTIAL = "PARTIAL"
    NOT_AVAILABLE = "NOT_AVAILABLE"


class NormalizedDailyGridRecord(Contract):
    """Normalized daily gridded record with K->C and m->mm conversion integrity."""

    dataset_id: Text
    dataset_revision: Text
    native_cell_id: Text
    observation_date: date
    daily_statistic: Literal[
        "daily_maximum", "daily_minimum", "daily_mean", "daily_sum"
    ]
    source_timezone: Literal["UTC"] = "UTC"
    sampling_frequency: Literal["1_hourly", "3_hourly", "6_hourly"] = "1_hourly"
    unit: Literal["degC", "mm", "m/s", "m"]
    value: FiniteFloat | None
    is_missing: bool
    source_valid_time_support: Text
    acquisition_asset_id: Text
    quality_status: Literal["VALID", "CONFLICT", "MISSING", "SUSPECT"]

    @model_validator(mode="after")
    def validate_missingness(self) -> Self:
        if self.is_missing and self.value is not None:
            raise ValueError(
                "Missing daily record must keep value=None (never zero-fill)"
            )
        if not self.is_missing and self.value is None:
            raise ValueError("Non-missing daily record requires a finite numeric value")
        return self


def normalize_era5_daily_temperature_k_to_c(kelvin: float | None) -> float | None:
    if kelvin is None or not math.isfinite(kelvin):
        return None
    return round(float(kelvin) - 273.15, 4)


def normalize_era5_daily_precip_m_to_mm(meters: float | None) -> float | None:
    if meters is None or not math.isfinite(meters):
        return None
    mm = float(meters) * 1000.0
    if -1e-4 <= mm < 0.0:
        return 0.0
    if mm < -1e-4:
        raise ValueError(
            f"Negative daily precipitation outside numerical artefact tolerance: {mm} mm"
        )
    return round(mm, 4)


def detect_tmax_tmin_conflict(tmax_c: float | None, tmin_c: float | None) -> bool:
    if tmax_c is None or tmin_c is None:
        return False
    return tmax_c < tmin_c


class StationClimatologyReadiness(Contract):
    """Separates WMO-No.1203-inspired variable-aware eligibility from AFET360 conservative research criteria."""

    station_uid: Text
    variable_id: Text
    baseline_period: Literal["1991-2020"] = "1991-2020"
    valid_day_count: Annotated[StrictInt, Field(ge=0)]
    eligible_day_count: Annotated[StrictInt, Field(ge=0)]
    complete_months_count: Annotated[StrictInt, Field(ge=0, le=360)]
    missing_months_count: Annotated[StrictInt, Field(ge=0, le=360)]
    complete_years_afet360_count: Annotated[StrictInt, Field(ge=0, le=30)]
    longest_consecutive_missing_days: Annotated[StrictInt, Field(ge=0)]
    max_consecutive_missing_years_any_month: Annotated[
        StrictInt, Field(ge=0, le=30)
    ] = 0
    leap_day_count: Annotated[StrictInt, Field(ge=0, le=8)]
    monthly_rule_applied: Literal[
        "WMO_NO1203_TEMP_11_5_RULE",
        "WMO_NO1203_PRCP_ZERO_MISSING_RULE",
    ] = "WMO_NO1203_TEMP_11_5_RULE"
    readiness_criteria_label: Literal["WMO_INSPIRED_RESEARCH_CRITERIA"] = (
        "WMO_INSPIRED_RESEARCH_CRITERIA"
    )
    wmo_no1203_eligible: bool
    afet360_conservative_eligible: bool
    homogenization_applied: Literal[False] = False
    baseline_frozen: Literal[False] = False
    station_history_evidence: Text


def _is_precipitation_variable(variable_id: str) -> bool:
    return variable_id.strip().upper() in {
        "PRCP",
        "PRECIPITATION",
        "TOTAL_PRECIPITATION",
        "TOTAL_PRECIPITATION_DAILY_SUM",
    }


def evaluate_station_climatology_readiness(
    station_uid: str,
    variable_id: str,
    valid_dates: list[date],
    *,
    eligible_dates: list[date] | None = None,
    station_history_evidence: str = "NO_HOMOGENIZATION_OR_RELOCATION_HISTORY",
) -> StationClimatologyReadiness:
    """Evaluate 1991-2020 station readiness under variable-aware WMO-No.1203-inspired criteria
    and AFET360 conservative (>=350 days/year & >=24/30 years) criteria separately.

    Variable-specific WMO-No.1203 (2017) monthly completeness:
    - Temperature (monthly mean): <=10 missing days AND <=4 consecutive missing days in month.
    - Precipitation (monthly total): 0 missing days in month (any unaccumulated missing day invalidates sum).
    - Requires >=24/30 (80%) complete years for EVERY calendar month 1..12.
    - Homogenization is NOT applied; criteria are labeled WMO_INSPIRED_RESEARCH_CRITERIA.
    """
    baseline_valid_dates = sorted(
        {d for d in valid_dates if BASELINE_START_DATE <= d <= BASELINE_END_DATE}
    )
    if eligible_dates is None:
        baseline_eligible_dates = baseline_valid_dates
    else:
        baseline_eligible_dates = sorted(
            {d for d in eligible_dates if BASELINE_START_DATE <= d <= BASELINE_END_DATE}
        )
    date_set = set(baseline_eligible_dates)

    is_precip = _is_precipitation_variable(variable_id)
    monthly_rule: Literal[
        "WMO_NO1203_TEMP_11_5_RULE", "WMO_NO1203_PRCP_ZERO_MISSING_RULE"
    ] = (
        "WMO_NO1203_PRCP_ZERO_MISSING_RULE"
        if is_precip
        else "WMO_NO1203_TEMP_11_5_RULE"
    )

    complete_months = 0
    valid_years_per_month: dict[int, int] = {m: 0 for m in range(1, 13)}
    consec_missing_years_cur: dict[int, int] = {m: 0 for m in range(1, 13)}
    consec_missing_years_max: dict[int, int] = {m: 0 for m in range(1, 13)}
    complete_years_afet360 = 0
    for yr in range(1991, 2021):
        yr_days = 0
        for mo in range(1, 13):
            ndays = calendar.monthrange(yr, mo)[1]
            missing = 0
            max_consec = 0
            cur_consec = 0
            for dy in range(1, ndays + 1):
                if date(yr, mo, dy) in date_set:
                    yr_days += 1
                    cur_consec = 0
                else:
                    missing += 1
                    cur_consec += 1
                    if cur_consec > max_consec:
                        max_consec = cur_consec
            month_complete = (
                missing == 0 if is_precip else (missing <= 10 and max_consec <= 4)
            )
            if month_complete:
                complete_months += 1
                valid_years_per_month[mo] += 1
                consec_missing_years_cur[mo] = 0
            else:
                consec_missing_years_cur[mo] += 1
                if consec_missing_years_cur[mo] > consec_missing_years_max[mo]:
                    consec_missing_years_max[mo] = consec_missing_years_cur[mo]
        if yr_days >= 350:
            complete_years_afet360 += 1

    wmo_eligible = all(valid_years_per_month[m] >= 24 for m in range(1, 13))
    afet360_eligible = complete_years_afet360 >= 24
    max_consec_missing_yrs = max(consec_missing_years_max.values())

    # Longest consecutive missing gap across 1991-2020 (using scientifically eligible dates)
    longest_gap = 0
    cur_gap = 0
    cur_d = BASELINE_START_DATE
    while cur_d <= BASELINE_END_DATE:
        if cur_d in date_set:
            cur_gap = 0
        else:
            cur_gap += 1
            if cur_gap > longest_gap:
                longest_gap = cur_gap
        cur_d += timedelta(days=1)

    leap_days = sum(1 for d in baseline_eligible_dates if d.month == 2 and d.day == 29)

    return StationClimatologyReadiness(
        station_uid=station_uid,
        variable_id=variable_id,
        valid_day_count=len(baseline_valid_dates),
        eligible_day_count=len(baseline_eligible_dates),
        complete_months_count=complete_months,
        missing_months_count=360 - complete_months,
        complete_years_afet360_count=complete_years_afet360,
        longest_consecutive_missing_days=longest_gap,
        max_consecutive_missing_years_any_month=max_consec_missing_yrs,
        leap_day_count=leap_days,
        monthly_rule_applied=monthly_rule,
        wmo_no1203_eligible=wmo_eligible,
        afet360_conservative_eligible=afet360_eligible,
        station_history_evidence=station_history_evidence,
    )


class ExtremeIndexDefinition(Contract):
    """Formal ETCCDI / WMO extreme index specification."""

    index_id: Text
    name: Text
    category: Literal["TEMPERATURE", "PRECIPITATION"]
    mathematical_definition: Text
    input_variable: Text
    unit: Text
    threshold_policy: Text
    baseline_period: Literal["1991-2020", "NONE_ABSOLUTE"]
    calendar_handling: Text
    missingness_tolerance: Text
    output_aggregation: Text
    parity_status: EtccdiParityStatus
    scientific_limitation: Text


MET3_ETCCDI_INDEX_REGISTRY: tuple[ExtremeIndexDefinition, ...] = (
    ExtremeIndexDefinition(
        index_id="TXx",
        name="Annual/Seasonal Maximum of Daily Maximum Temperature",
        category="TEMPERATURE",
        mathematical_definition="max(TX_ij) over period",
        input_variable="2m_temperature_daily_maximum",
        unit="degC",
        threshold_policy="Absolute extremum (no threshold)",
        baseline_period="NONE_ABSOLUTE",
        calendar_handling="Gregorian UTC calendar including Feb 29",
        missingness_tolerance="Null if >15 missing days in year or >3 in month",
        output_aggregation="Annual / Seasonal",
        parity_status=EtccdiParityStatus.ETCCDI_SPEC_ALIGNED,
        scientific_limitation="Point station vs 0.25° grid-cell average support differs.",
    ),
    ExtremeIndexDefinition(
        index_id="TNn",
        name="Annual/Seasonal Minimum of Daily Minimum Temperature",
        category="TEMPERATURE",
        mathematical_definition="min(TN_ij) over period",
        input_variable="2m_temperature_daily_minimum",
        unit="degC",
        threshold_policy="Absolute extremum (no threshold)",
        baseline_period="NONE_ABSOLUTE",
        calendar_handling="Gregorian UTC calendar including Feb 29",
        missingness_tolerance="Null if >15 missing days in year or >3 in month",
        output_aggregation="Annual / Seasonal",
        parity_status=EtccdiParityStatus.ETCCDI_SPEC_ALIGNED,
        scientific_limitation="Orographic cold-air pooling is smoothed at 0.25° resolution.",
    ),
    ExtremeIndexDefinition(
        index_id="FD",
        name="Frost Days",
        category="TEMPERATURE",
        mathematical_definition="count(TN < 0.0 degC)",
        input_variable="2m_temperature_daily_minimum",
        unit="days",
        threshold_policy="Strict inequality TN < 0.0 degC",
        baseline_period="NONE_ABSOLUTE",
        calendar_handling="Gregorian UTC calendar",
        missingness_tolerance="Missing days excluded; null if >15 missing days/year or >3/month",
        output_aggregation="Annual / Seasonal",
        parity_status=EtccdiParityStatus.ETCCDI_SPEC_ALIGNED,
        scientific_limitation="Does not measure surface ground/grass frost directly.",
    ),
    ExtremeIndexDefinition(
        index_id="ID",
        name="Icing Days",
        category="TEMPERATURE",
        mathematical_definition="count(TX < 0.0 degC)",
        input_variable="2m_temperature_daily_maximum",
        unit="days",
        threshold_policy="Strict inequality TX < 0.0 degC",
        baseline_period="NONE_ABSOLUTE",
        calendar_handling="Gregorian UTC calendar",
        missingness_tolerance="Missing days excluded; null if >15 missing days/year or >3/month",
        output_aggregation="Annual / Seasonal",
        parity_status=EtccdiParityStatus.ETCCDI_SPEC_ALIGNED,
        scientific_limitation="Sensitive to elevation mismatch between station and model orography.",
    ),
    ExtremeIndexDefinition(
        index_id="TR",
        name="Tropical Nights",
        category="TEMPERATURE",
        mathematical_definition="count(TN > 20.0 degC)",
        input_variable="2m_temperature_daily_minimum",
        unit="days",
        threshold_policy="Strict inequality TN > 20.0 degC",
        baseline_period="NONE_ABSOLUTE",
        calendar_handling="Gregorian UTC calendar",
        missingness_tolerance="Missing days excluded; null if >15 missing days/year or >3/month",
        output_aggregation="Annual / Seasonal",
        parity_status=EtccdiParityStatus.ETCCDI_SPEC_ALIGNED,
        scientific_limitation="Urban heat island effects are underrepresented in 0.25° ERA5.",
    ),
    ExtremeIndexDefinition(
        index_id="TX90p",
        name="Warm Days Percentage",
        category="TEMPERATURE",
        mathematical_definition="100 * count(TX > TXin90) / valid_days using 5-day centered window on 1991-2020 (Hyndman-Fan R8)",
        input_variable="2m_temperature_daily_maximum",
        unit="percent",
        threshold_policy="Strict inequality TX > 90th calendar-day percentile (1991-2020, >=24 distinct baseline years)",
        baseline_period="1991-2020",
        calendar_handling="5-day centered moving window [-2,+2]; Feb 29 excluded from baseline pool and uses Feb 28 threshold (v2)",
        missingness_tolerance="Null if >15 missing days/year or >3/month; baseline requires >=24/30 distinct years per DOY",
        output_aggregation="Annual / Seasonal",
        parity_status=EtccdiParityStatus.AFET360_RESEARCH_VARIANT,
        scientific_limitation="External RClimDex/climdex.pcic bit-parity not certified; in-base 1991-2020 requires Zhang et al. (2005) bootstrap.",
    ),
    ExtremeIndexDefinition(
        index_id="TN10p",
        name="Cool Nights Percentage",
        category="TEMPERATURE",
        mathematical_definition="100 * count(TN < TNin10) / valid_days using 5-day centered window on 1991-2020 (Hyndman-Fan R8)",
        input_variable="2m_temperature_daily_minimum",
        unit="percent",
        threshold_policy="Strict inequality TN < 10th calendar-day percentile (1991-2020, >=24 distinct baseline years)",
        baseline_period="1991-2020",
        calendar_handling="5-day centered moving window [-2,+2]; Feb 29 excluded from baseline pool and uses Feb 28 threshold (v2)",
        missingness_tolerance="Null if >15 missing days/year or >3/month; baseline requires >=24/30 distinct years per DOY",
        output_aggregation="Annual / Seasonal",
        parity_status=EtccdiParityStatus.AFET360_RESEARCH_VARIANT,
        scientific_limitation="External RClimDex/climdex.pcic bit-parity not certified; in-base 1991-2020 requires Zhang et al. (2005) bootstrap.",
    ),
    ExtremeIndexDefinition(
        index_id="WSDI",
        name="Warm Spell Duration Index",
        category="TEMPERATURE",
        mathematical_definition="Annual count of days in spells of >=6 consecutive days with TX > TXin90",
        input_variable="2m_temperature_daily_maximum",
        unit="days",
        threshold_policy=">=6 consecutive days with TX > 90th calendar-day percentile",
        baseline_period="1991-2020",
        calendar_handling="Year-bounded spells (Jan 1 - Dec 31); missing days or date gaps break spell",
        missingness_tolerance="Missing days terminate active spell; null if >15 missing days/year or >3/month",
        output_aggregation="Annual",
        parity_status=EtccdiParityStatus.AFET360_RESEARCH_VARIANT,
        scientific_limitation="Not an official MGM heatwave warning or confirmed health disaster.",
    ),
    ExtremeIndexDefinition(
        index_id="CSDI",
        name="Cold Spell Duration Index",
        category="TEMPERATURE",
        mathematical_definition="Annual count of days in spells of >=6 consecutive days with TN < TNin10",
        input_variable="2m_temperature_daily_minimum",
        unit="days",
        threshold_policy=">=6 consecutive days with TN < 10th calendar-day percentile",
        baseline_period="1991-2020",
        calendar_handling="Year-bounded spells (Jan 1 - Dec 31); missing days or date gaps break spell",
        missingness_tolerance="Missing days terminate active spell; null if >15 missing days/year or >3/month",
        output_aggregation="Annual",
        parity_status=EtccdiParityStatus.AFET360_RESEARCH_VARIANT,
        scientific_limitation="Not an official MGM cold-wave warning or confirmed disaster.",
    ),
    ExtremeIndexDefinition(
        index_id="Rx1day",
        name="Maximum 1-Day Precipitation Amount",
        category="PRECIPITATION",
        mathematical_definition="max(RR_ij) over period",
        input_variable="total_precipitation_daily_sum",
        unit="mm",
        threshold_policy="Absolute maximum daily sum",
        baseline_period="NONE_ABSOLUTE",
        calendar_handling="UTC daily accumulation window",
        missingness_tolerance="Missing days excluded; null if >15 missing days/year or >3/month",
        output_aggregation="Annual / Seasonal",
        parity_status=EtccdiParityStatus.ETCCDI_SPEC_ALIGNED,
        scientific_limitation="Convective sub-grid extremes are underestimated by 0.25° ERA5.",
    ),
    ExtremeIndexDefinition(
        index_id="Rx5day",
        name="Maximum Consecutive 5-Day Precipitation Amount",
        category="PRECIPITATION",
        mathematical_definition="max(sum of 5 consecutive valid calendar days RR)",
        input_variable="total_precipitation_daily_sum",
        unit="mm",
        threshold_policy="Requires 5 true consecutive calendar days without missing values",
        baseline_period="NONE_ABSOLUTE",
        calendar_handling="Consecutive UTC dates within period; missing day invalidates 5-day window",
        missingness_tolerance="Any missing day inside 5-day window invalidates that window; null if >15 missing days/year or >3/month",
        output_aggregation="Annual / Seasonal",
        parity_status=EtccdiParityStatus.ETCCDI_SPEC_ALIGNED,
        scientific_limitation="Does not directly equal observed flood depth or landslide occurrence.",
    ),
    ExtremeIndexDefinition(
        index_id="R95p",
        name="Very Wet Days Precipitation Total",
        category="PRECIPITATION",
        mathematical_definition="sum(RR_w where RR_w > RRwn95) over wet days (RR >= 1.0 mm)",
        input_variable="total_precipitation_daily_sum",
        unit="mm",
        threshold_policy="95th percentile of 1991-2020 wet days (RR >= 1.0 mm, Hyndman-Fan R8); total precipitation (mm), NOT day count",
        baseline_period="1991-2020",
        calendar_handling="All wet days across 1991-2020 baseline define threshold",
        missingness_tolerance="Missing days excluded; null if >15 missing days/year or >3/month",
        output_aggregation="Annual",
        parity_status=EtccdiParityStatus.AFET360_RESEARCH_VARIANT,
        scientific_limitation="Sensitive to quantile estimator (R8 vs R7) and ERA5 drizzle bias at low rainfall rates.",
    ),
    ExtremeIndexDefinition(
        index_id="R99p",
        name="Extremely Wet Days Precipitation Total",
        category="PRECIPITATION",
        mathematical_definition="sum(RR_w where RR_w > RRwn99) over wet days (RR >= 1.0 mm)",
        input_variable="total_precipitation_daily_sum",
        unit="mm",
        threshold_policy="99th percentile of 1991-2020 wet days (RR >= 1.0 mm, Hyndman-Fan R8); total precipitation (mm), NOT day count",
        baseline_period="1991-2020",
        calendar_handling="All wet days across 1991-2020 baseline define threshold",
        missingness_tolerance="Missing days excluded; null if >15 missing days/year or >3/month",
        output_aggregation="Annual",
        parity_status=EtccdiParityStatus.AFET360_RESEARCH_VARIANT,
        scientific_limitation="Upper-tail sensitivity in arid interior basins with few wet days; R8 vs R7 quantile sensitivity.",
    ),
    ExtremeIndexDefinition(
        index_id="CDD",
        name="Consecutive Dry Days",
        category="PRECIPITATION",
        mathematical_definition="max consecutive days with RR < 1.0 mm",
        input_variable="total_precipitation_daily_sum",
        unit="days",
        threshold_policy="Dry day RR < 1.0 mm; missing days BREAK spell (never treated as dry)",
        baseline_period="NONE_ABSOLUTE",
        calendar_handling="Annual (Jan 1 - Dec 31); missing days terminate streak",
        missingness_tolerance="Missing day breaks dry streak; null if >15 missing days/year or >3/month",
        output_aggregation="Annual",
        parity_status=EtccdiParityStatus.ETCCDI_SPEC_ALIGNED,
        scientific_limitation="Meteorological dry spell only; not a full SPI/SPEI drought index.",
    ),
    ExtremeIndexDefinition(
        index_id="CWD",
        name="Consecutive Wet Days",
        category="PRECIPITATION",
        mathematical_definition="max consecutive days with RR >= 1.0 mm",
        input_variable="total_precipitation_daily_sum",
        unit="days",
        threshold_policy="Wet day RR >= 1.0 mm; missing days break spell",
        baseline_period="NONE_ABSOLUTE",
        calendar_handling="Annual (Jan 1 - Dec 31); missing days terminate streak",
        missingness_tolerance="Missing day breaks wet streak; null if >15 missing days/year or >3/month",
        output_aggregation="Annual",
        parity_status=EtccdiParityStatus.ETCCDI_SPEC_ALIGNED,
        scientific_limitation="ERA5 drizzle frequency can slightly inflate CWD vs gauges.",
    ),
)


def assert_no_evaluation_leakage_in_baseline(
    dates: list[date],
    *,
    require_sorted: bool = True,
    require_unique: bool = True,
) -> None:
    """Hard scientific guard for 1991-2020 baseline fitting.

    Enforces:
    - Strict lower bound: rejects any date before 1991-01-01.
    - Strict upper bound: rejects any date after 2020-12-31 (prevents 2021-2025 leakage).
    - Optional duplicate-date rejection (default True).
    - Optional unsorted-date rejection (default True).
    """
    pre_baseline = [d for d in dates if d < BASELINE_START_DATE]
    if pre_baseline:
        raise ValueError(
            f"Baseline lower-bound violation: {len(pre_baseline)} dates before {BASELINE_START_DATE} "
            f"(first={pre_baseline[0]}) cannot enter 1991-2020 baseline fitting"
        )
    leaked = [d for d in dates if d > BASELINE_END_DATE]
    if leaked:
        raise ValueError(
            f"Baseline/evaluation leakage detected: {len(leaked)} dates after {BASELINE_END_DATE} "
            f"(first={leaked[0]}) cannot enter 1991-2020 baseline fitting"
        )
    if require_unique and len(set(dates)) != len(dates):
        raise ValueError(
            "Duplicate dates detected in 1991-2020 baseline series; resolve duplicates before threshold fitting"
        )
    if require_sorted and any(dates[i] > dates[i + 1] for i in range(len(dates) - 1)):
        raise ValueError(
            "Unsorted dates detected in 1991-2020 baseline series; chronological ordering is required"
        )


def validate_baseline_series(
    dates: list[date],
    values: np.ndarray,
    *,
    entity_ids: list[str] | None = None,
    qc_eligible_mask: list[bool] | None = None,
) -> tuple[list[date], np.ndarray]:
    """Validate single-entity identity, date bounds, duplicates/conflicts, sorting, and source QC.

    Returns cleaned (dates, values) for 1991-2020 baseline fitting where non-QC-eligible entries
    are rejected if passed directly without filtering.
    """
    if len(dates) != len(values):
        raise ValueError("baseline dates and values length mismatch")
    if entity_ids is not None:
        if len(entity_ids) != len(dates):
            raise ValueError("entity_ids length mismatch")
        unique_entities = {e for e in entity_ids if e}
        if len(unique_entities) > 1:
            raise ValueError(
                f"Mixed station/grid identities in baseline fitting: {sorted(unique_entities)}"
            )
    if qc_eligible_mask is not None:
        if len(qc_eligible_mask) != len(dates):
            raise ValueError("qc_eligible_mask length mismatch")
        invalid_qc_count = sum(1 for ok in qc_eligible_mask if not ok)
        if invalid_qc_count > 0:
            raise ValueError(
                f"Invalid source QC records ({invalid_qc_count}) cannot enter baseline threshold fitting"
            )

    # Check duplicate dates with conflicting vs exact values explicitly
    seen: dict[date, float | None] = {}
    for dt, raw_val in zip(dates, values, strict=True):
        val = float(raw_val) if np.isfinite(raw_val) else None
        if dt in seen:
            prev = seen[dt]
            if prev != val:
                raise ValueError(
                    f"Conflicting duplicate date {dt} in baseline series: {prev} vs {val}"
                )
            raise ValueError(
                f"Duplicate date {dt} detected in baseline series; deduplicate before fitting"
            )
        seen[dt] = val

    assert_no_evaluation_leakage_in_baseline(
        dates, require_sorted=True, require_unique=True
    )
    return dates, np.asarray(values, dtype=np.float64)


class CalendarDayThresholdDetail(Contract):
    """Per-DOY scientific QA metadata for 5-day moving-window calendar-day percentiles."""

    doy: Annotated[StrictInt, Field(ge=1, le=365)]
    threshold: FiniteFloat | None
    distinct_baseline_years: Annotated[StrictInt, Field(ge=0, le=30)]
    center_day_distinct_years: Annotated[StrictInt, Field(ge=0, le=30)]
    expected_observations: Annotated[StrictInt, Field(ge=1)]
    valid_observations: Annotated[StrictInt, Field(ge=0)]
    pooled_sample_count: Annotated[StrictInt, Field(ge=0)]
    calendar_window_coverage: Annotated[FiniteFloat, Field(ge=0.0, le=1.0)]
    missingness_fraction: Annotated[FiniteFloat, Field(ge=0.0, le=1.0)]
    quantile_method: Literal["median_unbiased", "linear", "weibull"]
    leap_day_method_version: Text
    min_distinct_years_required: Annotated[StrictInt, Field(ge=1, le=30)]
    eligible: bool


class CalendarDayPercentileSuite(Contract):
    """Complete 365-DOY percentile suite with QA metadata and method provenance."""

    percentile: FiniteFloat
    quantile_method: Literal["median_unbiased", "linear", "weibull"]
    leap_day_method_version: Text
    half_window_days: Annotated[StrictInt, Field(ge=0, le=15)]
    min_distinct_years: Annotated[StrictInt, Field(ge=1, le=30)]
    min_samples_per_doy: Annotated[StrictInt, Field(ge=1)]
    eligible_doy_count: Annotated[StrictInt, Field(ge=0, le=365)]
    thresholds: dict[int, float | None]
    details: dict[int, CalendarDayThresholdDetail]


def compare_quantile_estimators(
    samples: np.ndarray,
    percentile: float,
) -> dict[str, float | None]:
    """Compare Hyndman-Fan R7 ('linear', NumPy default), R8 ('median_unbiased', ETCCDI/RClimDex),
    and R6 ('weibull') on the same finite sample."""
    finite = np.asarray(samples, dtype=np.float64)
    finite = finite[np.isfinite(finite)]
    if len(finite) == 0:
        return {
            "linear_r7": None,
            "median_unbiased_r8": None,
            "weibull_r6": None,
            "r8_minus_r7": None,
        }
    r7 = float(np.percentile(finite, percentile, method="linear"))
    r8 = float(np.percentile(finite, percentile, method="median_unbiased"))
    r6 = float(np.percentile(finite, percentile, method="weibull"))
    return {
        "linear_r7": round(r7, 4),
        "median_unbiased_r8": round(r8, 4),
        "weibull_r6": round(r6, 4),
        "r8_minus_r7": round(r8 - r7, 4),
    }


def compute_calendar_day_percentiles_detailed(
    baseline_dates: list[date],
    baseline_values: np.ndarray,
    percentile: float,
    *,
    half_window_days: int = 2,
    min_distinct_years: int = 24,
    min_samples_per_doy: int = 30,
    quantile_method: Literal[
        "median_unbiased", "linear", "weibull"
    ] = ETCCDI_QUANTILE_METHOD,
    leap_day_policy: Literal[
        "exclude_feb29_from_pool", "pool_feb29_into_doy59"
    ] = "exclude_feb29_from_pool",
    entity_ids: list[str] | None = None,
    qc_eligible_mask: list[bool] | None = None,
) -> CalendarDayPercentileSuite:
    """Compute 5-day centered moving-window calendar-day percentiles (DOY 1..365) with full QA metadata.

    Enforces:
    - Strict 1991-01-01..2020-12-31 baseline bounds, unique sorted dates, single entity, valid QC.
    - Distinct baseline year support (`distinct_baseline_years >= min_distinct_years`, default 24/30)
      distinct from pooled sample count.
    - Explicit Hyndman-Fan quantile estimator (`median_unbiased` = R8 by default, matching Zhang et al. 2005).
    - Explicit leap-day handling policy (`exclude_feb29_from_pool` default per ETCCDI/climdex.pcic).
    """
    validated_dates, validated_vals = validate_baseline_series(
        baseline_dates,
        np.asarray(baseline_values, dtype=np.float64),
        entity_ids=entity_ids,
        qc_eligible_mask=qc_eligible_mask,
    )
    leap_version = (
        DEFAULT_LEAP_DAY_METHOD_VERSION
        if leap_day_policy == "exclude_feb29_from_pool"
        else LEGACY_LEAP_DAY_METHOD_VERSION
    )

    by_doy: dict[int, list[tuple[int, float]]] = {doy: [] for doy in range(1, 366)}
    for dt, val in zip(validated_dates, validated_vals, strict=True):
        if not np.isfinite(val):
            continue
        if dt.month == 2 and dt.day == 29:
            if leap_day_policy == "exclude_feb29_from_pool":
                continue
            doy = 59
        else:
            doy = (date(2001, dt.month, dt.day) - date(2001, 1, 1)).days + 1
        by_doy[doy].append((dt.year, float(val)))

    window_width = 2 * half_window_days + 1
    expected_base = 30 * window_width  # 150 for 5-day window across 30 years
    thresholds: dict[int, float | None] = {}
    details: dict[int, CalendarDayThresholdDetail] = {}
    eligible_doy_count = 0

    for doy in range(1, 366):
        pool_vals: list[float] = []
        pool_years: set[int] = set()
        for offset in range(-half_window_days, half_window_days + 1):
            w_doy = ((doy - 1 + offset) % 365) + 1
            for yr, v in by_doy[w_doy]:
                pool_vals.append(v)
                pool_years.add(yr)

        center_years = {yr for yr, _ in by_doy[doy]}
        expected_obs = expected_base
        if (
            leap_day_policy == "pool_feb29_into_doy59"
            and abs(doy - 59) <= half_window_days
        ):
            expected_obs += 8  # 8 leap years in 1991-2020 (1992..2020)

        pooled_count = len(pool_vals)
        distinct_yrs = len(pool_years)
        coverage = round(min(1.0, pooled_count / max(1, expected_obs)), 4)
        missingness = round(max(0.0, 1.0 - coverage), 4)
        is_eligible = (
            distinct_yrs >= min_distinct_years and pooled_count >= min_samples_per_doy
        )
        if is_eligible:
            th = round(
                float(
                    np.percentile(
                        np.asarray(pool_vals, dtype=np.float64),
                        percentile,
                        method=quantile_method,
                    )
                ),
                4,
            )
            eligible_doy_count += 1
        else:
            th = None

        thresholds[doy] = th
        details[doy] = CalendarDayThresholdDetail(
            doy=doy,
            threshold=th,
            distinct_baseline_years=distinct_yrs,
            center_day_distinct_years=len(center_years),
            expected_observations=expected_obs,
            valid_observations=len(by_doy[doy]),
            pooled_sample_count=pooled_count,
            calendar_window_coverage=coverage,
            missingness_fraction=missingness,
            quantile_method=quantile_method,
            leap_day_method_version=leap_version,
            min_distinct_years_required=min_distinct_years,
            eligible=is_eligible,
        )

    return CalendarDayPercentileSuite(
        percentile=percentile,
        quantile_method=quantile_method,
        leap_day_method_version=leap_version,
        half_window_days=half_window_days,
        min_distinct_years=min_distinct_years,
        min_samples_per_doy=min_samples_per_doy,
        eligible_doy_count=eligible_doy_count,
        thresholds=thresholds,
        details=details,
    )


def compute_calendar_day_percentiles(
    baseline_dates: list[date],
    baseline_values: np.ndarray,
    percentile: float,
    *,
    half_window_days: int = 2,
    min_distinct_years: int = 24,
    min_samples_per_doy: int = 30,
    quantile_method: Literal[
        "median_unbiased", "linear", "weibull"
    ] = ETCCDI_QUANTILE_METHOD,
    leap_day_policy: Literal[
        "exclude_feb29_from_pool", "pool_feb29_into_doy59"
    ] = "exclude_feb29_from_pool",
) -> dict[int, float | None]:
    """Compute 5-day centered moving-window calendar-day percentiles (DOY 1..365).
    Enforces 1991-2020 bounds, distinct-year support (>=24/30 by default), and Hyndman-Fan R8."""
    suite = compute_calendar_day_percentiles_detailed(
        baseline_dates,
        baseline_values,
        percentile,
        half_window_days=half_window_days,
        min_distinct_years=min_distinct_years,
        min_samples_per_doy=min_samples_per_doy,
        quantile_method=quantile_method,
        leap_day_policy=leap_day_policy,
    )
    return suite.thresholds


def evaluate_percentile_assessment_mode(
    target_year: int,
    *,
    bootstrap_applied: bool = False,
) -> tuple[PercentileAssessmentMode, BootstrapStatus]:
    """Explicitly classify out-of-base vs in-base bootstrap vs non-bootstrap exploratory assessment."""
    if target_year > BASELINE_END_DATE.year:
        return (
            PercentileAssessmentMode.OUT_OF_BASE_BASELINE_THRESHOLD,
            BootstrapStatus.NOT_APPLICABLE_OUT_OF_BASE,
        )
    if BASELINE_START_DATE.year <= target_year <= BASELINE_END_DATE.year:
        if bootstrap_applied:
            return (
                PercentileAssessmentMode.IN_BASE_ZHANG2005_BOOTSTRAP,
                BootstrapStatus.ZHANG2005_BOOTSTRAP_APPLIED,
            )
        return (
            PercentileAssessmentMode.IN_BASE_NON_BOOTSTRAP_EXPLORATORY,
            BootstrapStatus.BOOTSTRAP_REQUIRED_NOT_IMPLEMENTED,
        )
    return (
        PercentileAssessmentMode.OUT_OF_BASE_BASELINE_THRESHOLD,
        BootstrapStatus.NOT_APPLICABLE_OUT_OF_BASE,
    )


class InBaseBootstrapYearResult(Contract):
    """Zhang et al. (2005) leave-one-year-out bootstrap exceedance result for a single baseline year."""

    year: Annotated[StrictInt, Field(ge=1991, le=2020)]
    percentile: FiniteFloat
    direction: Literal["ABOVE", "BELOW"]
    bootstrapped_exceedance_pct: FiniteFloat | None
    non_bootstrap_exceedance_pct: FiniteFloat | None
    valid_days: Annotated[StrictInt, Field(ge=0)]
    bootstrap_replicates: Annotated[StrictInt, Field(ge=0)]
    assessment_mode: PercentileAssessmentMode = (
        PercentileAssessmentMode.IN_BASE_ZHANG2005_BOOTSTRAP
    )
    bootstrap_status: BootstrapStatus = BootstrapStatus.ZHANG2005_BOOTSTRAP_APPLIED
    quantile_method: Literal["median_unbiased", "linear", "weibull"] = (
        ETCCDI_QUANTILE_METHOD
    )


def compute_in_base_zhang2005_bootstrap(
    baseline_dates: list[date],
    baseline_values: np.ndarray,
    percentile: float,
    *,
    direction: Literal["ABOVE", "BELOW"] = "ABOVE",
    half_window_days: int = 2,
    min_distinct_years: int = 24,
    quantile_method: Literal[
        "median_unbiased", "linear", "weibull"
    ] = ETCCDI_QUANTILE_METHOD,
) -> dict[int, InBaseBootstrapYearResult]:
    """Zhang et al. (2005) leave-one-year-out replacement bootstrap for 1991-2020 in-base percentiles.

    For each in-base year `y` in the N available baseline years:
    - Form (N - 1) bootstrap N-year samples by removing year `y` and duplicating one other year `y' != y`.
    - Estimate the 5-day calendar-day threshold for each replicate using `quantile_method` (R8 default).
    - Compute year `y` exceedance rate against each replicate and average across all (N - 1) replicates.
    This eliminates the artificial discontinuity at the base-period boundary documented by Zhang et al. (2005).
    """
    validated_dates, validated_vals = validate_baseline_series(
        baseline_dates, np.asarray(baseline_values, dtype=np.float64)
    )

    # Organize values by year and DOY (excluding Feb 29 from baseline pool per ETCCDI v2)
    year_doy_vals: dict[int, dict[int, float]] = {}
    for dt, val in zip(validated_dates, validated_vals, strict=True):
        if not np.isfinite(val):
            continue
        if dt.month == 2 and dt.day == 29:
            continue
        doy = (date(2001, dt.month, dt.day) - date(2001, 1, 1)).days + 1
        year_doy_vals.setdefault(dt.year, {})[doy] = float(val)

    years = sorted(year_doy_vals.keys())
    if len(years) < min_distinct_years:
        return {
            yr: InBaseBootstrapYearResult(
                year=yr,
                percentile=percentile,
                direction=direction,
                bootstrapped_exceedance_pct=None,
                non_bootstrap_exceedance_pct=None,
                valid_days=len(year_doy_vals[yr]),
                bootstrap_replicates=0,
                assessment_mode=PercentileAssessmentMode.IN_BASE_NON_BOOTSTRAP_EXPLORATORY,
                bootstrap_status=BootstrapStatus.BOOTSTRAP_REQUIRED_NOT_IMPLEMENTED,
                quantile_method=quantile_method,
            )
            for yr in years
        }

    # Build dense [num_years, 365] matrix with NaN for missing days
    n_yrs = len(years)
    mat = np.full((n_yrs, 365), np.nan, dtype=np.float64)
    for yi, yr in enumerate(years):
        for doy, v in year_doy_vals[yr].items():
            mat[yi, doy - 1] = v

    # Pre-build wrapped 5-day window slices for every DOY (0..364)
    win_indices = [
        [(d + off) % 365 for off in range(-half_window_days, half_window_days + 1)]
        for d in range(365)
    ]

    # Non-bootstrap baseline thresholds across all n_yrs for comparison
    full_thresholds = np.full(365, np.nan, dtype=np.float64)
    for d in range(365):
        sub = mat[:, win_indices[d]]
        valid_years_d = int(np.sum(np.any(np.isfinite(sub), axis=1)))
        finite_pool = sub[np.isfinite(sub)]
        if valid_years_d >= min_distinct_years and len(finite_pool) >= 30:
            full_thresholds[d] = float(
                np.percentile(finite_pool, percentile, method=quantile_method)
            )

    results: dict[int, InBaseBootstrapYearResult] = {}
    for yi, yr in enumerate(years):
        row = mat[yi]
        valid_mask = np.isfinite(row) & np.isfinite(full_thresholds)
        valid_days = int(np.sum(valid_mask))
        if valid_days == 0:
            results[yr] = InBaseBootstrapYearResult(
                year=yr,
                percentile=percentile,
                direction=direction,
                bootstrapped_exceedance_pct=None,
                non_bootstrap_exceedance_pct=None,
                valid_days=0,
                bootstrap_replicates=0,
                quantile_method=quantile_method,
            )
            continue

        if direction == "ABOVE":
            non_boot_rate = (
                100.0
                * float(np.sum(row[valid_mask] > full_thresholds[valid_mask]))
                / valid_days
            )
        else:
            non_boot_rate = (
                100.0
                * float(np.sum(row[valid_mask] < full_thresholds[valid_mask]))
                / valid_days
            )

        other_indices = [j for j in range(n_yrs) if j != yi]
        # Base pool excluding target year yi
        base_without_yi = mat[other_indices]  # shape (n_yrs - 1, 365)

        rep_rates: list[float] = []
        for rep_idx in other_indices:
            # Replace year yi with a duplicate of year rep_idx
            rep_mat = np.vstack([base_without_yi, mat[rep_idx : rep_idx + 1]])
            rep_exceed = 0
            rep_compared = 0
            for d in range(365):
                if not np.isfinite(row[d]):
                    continue
                sub = rep_mat[:, win_indices[d]]
                finite_pool = sub[np.isfinite(sub)]
                if len(finite_pool) < 30:
                    continue
                th = float(
                    np.percentile(finite_pool, percentile, method=quantile_method)
                )
                rep_compared += 1
                if (direction == "ABOVE" and row[d] > th) or (
                    direction == "BELOW" and row[d] < th
                ):
                    rep_exceed += 1
            if rep_compared > 0:
                rep_rates.append(100.0 * rep_exceed / rep_compared)

        boot_pct = round(float(np.mean(rep_rates)), 4) if rep_rates else None
        results[yr] = InBaseBootstrapYearResult(
            year=yr,
            percentile=percentile,
            direction=direction,
            bootstrapped_exceedance_pct=boot_pct,
            non_bootstrap_exceedance_pct=round(non_boot_rate, 4),
            valid_days=valid_days,
            bootstrap_replicates=len(rep_rates),
            quantile_method=quantile_method,
        )
    return results


def _date_to_doy365(dt: date) -> int:
    if dt.month == 2 and dt.day == 29:
        return 59
    return (date(2001, dt.month, dt.day) - date(2001, 1, 1)).days + 1


def _annual_completeness_metrics(
    year: int,
    dates: list[date],
    values: np.ndarray,
    *,
    max_annual_missing_days: int = 15,
    max_monthly_missing_days: int = 3,
) -> tuple[int, int, int, int, IndexCompletenessStatus]:
    """Compute (expected_days, valid_days, missing_days, max_monthly_missing, status) for a calendar year."""
    expected_days = 366 if calendar.isleap(year) else 365
    valid_date_set = {
        dt
        for dt, val in zip(dates, values, strict=True)
        if dt.year == year and np.isfinite(val)
    }
    valid_days = len(valid_date_set)
    missing_days = expected_days - valid_days
    if valid_days == 0:
        return (
            expected_days,
            0,
            expected_days,
            31,
            IndexCompletenessStatus.NOT_AVAILABLE,
        )

    max_mo_miss = 0
    for mo in range(1, 13):
        ndays = calendar.monthrange(year, mo)[1]
        present = sum(
            1 for dy in range(1, ndays + 1) if date(year, mo, dy) in valid_date_set
        )
        mo_miss = ndays - present
        if mo_miss > max_mo_miss:
            max_mo_miss = mo_miss

    if (
        missing_days <= max_annual_missing_days
        and max_mo_miss <= max_monthly_missing_days
    ):
        status = IndexCompletenessStatus.COMPLETE
    else:
        status = IndexCompletenessStatus.PARTIAL
    return expected_days, valid_days, missing_days, max_mo_miss, status


class AnnualIndexComputationResult(Contract):
    """Per-index scientific QA result enforcing Registry missingness and provenance metadata."""

    index_id: Text
    year: Annotated[StrictInt, Field(ge=1900, le=2100)]
    value: FiniteFloat | StrictInt | None
    raw_exploratory_value: FiniteFloat | StrictInt | None = None
    expected_days: Annotated[StrictInt, Field(ge=1, le=366)]
    valid_days: Annotated[StrictInt, Field(ge=0, le=366)]
    missing_days: Annotated[StrictInt, Field(ge=0, le=366)]
    max_monthly_missing_days: Annotated[StrictInt, Field(ge=0, le=31)]
    quality_eligible_days: Annotated[StrictInt, Field(ge=0, le=366)]
    threshold_supported_days: Annotated[StrictInt, Field(ge=0, le=366)]
    computation_scope: Literal["ANNUAL", "SEASONAL", "MONTHLY"] = "ANNUAL"
    completeness_status: IndexCompletenessStatus
    leap_day_method_version: Text = DEFAULT_LEAP_DAY_METHOD_VERSION
    assessment_mode: Text = "ABSOLUTE_NO_BASELINE"
    bootstrap_status: Text = "NOT_APPLICABLE"


def _count_date_aware_spell_days(
    dates: list[date],
    values: np.ndarray,
    thresholds: dict[int, float | None],
    *,
    direction: Literal["ABOVE", "BELOW"],
    min_len: int = 6,
) -> tuple[int, int, int]:
    """Count spell days strictly breaking on missing values, missing thresholds, OR calendar date gaps.

    Returns (exceed_count, valid_compared, spell_days).
    """
    exceed_count = 0
    valid_compared = 0
    total_spell_days = 0
    run = 0
    prev_dt: date | None = None

    for dt, val in zip(dates, values, strict=True):
        if prev_dt is not None and (dt - prev_dt).days != 1:
            if run >= min_len:
                total_spell_days += run
            run = 0
        th = thresholds.get(_date_to_doy365(dt))
        if np.isfinite(val) and th is not None:
            valid_compared += 1
            hit = bool(val > th) if direction == "ABOVE" else bool(val < th)
            if hit:
                exceed_count += 1
                run += 1
            else:
                if run >= min_len:
                    total_spell_days += run
                run = 0
        else:
            if run >= min_len:
                total_spell_days += run
            run = 0
        prev_dt = dt

    if run >= min_len:
        total_spell_days += run
    return exceed_count, valid_compared, total_spell_days


def compute_temperature_indices_detailed(
    year: int,
    dates: list[date],
    tmax: np.ndarray,
    tmin: np.ndarray,
    *,
    tx90_thresholds: dict[int, float | None] | None = None,
    tn10_thresholds: dict[int, float | None] | None = None,
    bootstrap_applied: bool = False,
    leap_day_method_version: str = DEFAULT_LEAP_DAY_METHOD_VERSION,
    max_annual_missing_days: int = 15,
    max_monthly_missing_days: int = 3,
    enforce_completeness: bool = True,
) -> dict[str, AnnualIndexComputationResult]:
    """Compute TXx, TNn, FD, ID, TR, TX90p, TN10p, WSDI, CSDI with strict missingness & provenance QA."""
    tx_exp, tx_val, tx_miss, tx_mo_miss, tx_status = _annual_completeness_metrics(
        year,
        dates,
        tmax,
        max_annual_missing_days=max_annual_missing_days,
        max_monthly_missing_days=max_monthly_missing_days,
    )
    tn_exp, tn_val, tn_miss, tn_mo_miss, tn_status = _annual_completeness_metrics(
        year,
        dates,
        tmin,
        max_annual_missing_days=max_annual_missing_days,
        max_monthly_missing_days=max_monthly_missing_days,
    )

    valid_tx = tmax[np.isfinite(tmax)]
    valid_tn = tmin[np.isfinite(tmin)]

    raw_txx = round(float(np.max(valid_tx)), 4) if len(valid_tx) > 0 else None
    raw_tnn = round(float(np.min(valid_tn)), 4) if len(valid_tn) > 0 else None
    raw_fd = int(np.sum(valid_tn < 0.0)) if len(valid_tn) > 0 else None
    raw_id = int(np.sum(valid_tx < 0.0)) if len(valid_tx) > 0 else None
    raw_tr = int(np.sum(valid_tn > 20.0)) if len(valid_tn) > 0 else None

    def _pack_abs(
        idx: str,
        raw_v: float | int | None,
        exp_d: int,
        val_d: int,
        miss_d: int,
        mo_miss: int,
        st: IndexCompletenessStatus,
    ) -> AnnualIndexComputationResult:
        out_v = (
            raw_v
            if (not enforce_completeness or st == IndexCompletenessStatus.COMPLETE)
            else None
        )
        return AnnualIndexComputationResult(
            index_id=idx,
            year=year,
            value=out_v,
            raw_exploratory_value=raw_v,
            expected_days=exp_d,
            valid_days=val_d,
            missing_days=miss_d,
            max_monthly_missing_days=mo_miss,
            quality_eligible_days=val_d,
            threshold_supported_days=val_d,
            completeness_status=st,
            leap_day_method_version=leap_day_method_version,
        )

    out: dict[str, AnnualIndexComputationResult] = {
        "TXx": _pack_abs(
            "TXx", raw_txx, tx_exp, tx_val, tx_miss, tx_mo_miss, tx_status
        ),
        "TNn": _pack_abs(
            "TNn", raw_tnn, tn_exp, tn_val, tn_miss, tn_mo_miss, tn_status
        ),
        "FD": _pack_abs("FD", raw_fd, tn_exp, tn_val, tn_miss, tn_mo_miss, tn_status),
        "ID": _pack_abs("ID", raw_id, tx_exp, tx_val, tx_miss, tx_mo_miss, tx_status),
        "TR": _pack_abs("TR", raw_tr, tn_exp, tn_val, tn_miss, tn_mo_miss, tn_status),
    }

    assess_mode, boot_status = evaluate_percentile_assessment_mode(
        year, bootstrap_applied=bootstrap_applied
    )

    # TX90p & WSDI
    tx_exceed = 0
    tx_supported = 0
    raw_tx90p: float | None = None
    raw_wsdi: int | None = None
    if tx90_thresholds is not None and len(dates) > 0:
        tx_exceed, tx_supported, raw_wsdi_val = _count_date_aware_spell_days(
            dates, tmax, tx90_thresholds, direction="ABOVE", min_len=6
        )
        if tx_supported > 0:
            raw_tx90p = round(100.0 * tx_exceed / tx_supported, 4)
            raw_wsdi = raw_wsdi_val

    tx_pct_status = (
        IndexCompletenessStatus.NOT_AVAILABLE
        if tx_supported == 0
        else (
            IndexCompletenessStatus.COMPLETE
            if (
                tx_status == IndexCompletenessStatus.COMPLETE
                and tx_supported >= tx_exp - max_annual_missing_days
            )
            else IndexCompletenessStatus.PARTIAL
        )
    )
    for idx, raw_v in (("TX90p", raw_tx90p), ("WSDI", raw_wsdi)):
        out_v = (
            raw_v
            if (
                not enforce_completeness
                or tx_pct_status == IndexCompletenessStatus.COMPLETE
            )
            else None
        )
        out[idx] = AnnualIndexComputationResult(
            index_id=idx,
            year=year,
            value=out_v,
            raw_exploratory_value=raw_v,
            expected_days=tx_exp,
            valid_days=tx_val,
            missing_days=tx_miss,
            max_monthly_missing_days=tx_mo_miss,
            quality_eligible_days=tx_val,
            threshold_supported_days=tx_supported,
            completeness_status=tx_pct_status,
            leap_day_method_version=leap_day_method_version,
            assessment_mode=assess_mode.value,
            bootstrap_status=boot_status.value,
        )

    # TN10p & CSDI
    tn_below = 0
    tn_supported = 0
    raw_tn10p: float | None = None
    raw_csdi: int | None = None
    if tn10_thresholds is not None and len(dates) > 0:
        tn_below, tn_supported, raw_csdi_val = _count_date_aware_spell_days(
            dates, tmin, tn10_thresholds, direction="BELOW", min_len=6
        )
        if tn_supported > 0:
            raw_tn10p = round(100.0 * tn_below / tn_supported, 4)
            raw_csdi = raw_csdi_val

    tn_pct_status = (
        IndexCompletenessStatus.NOT_AVAILABLE
        if tn_supported == 0
        else (
            IndexCompletenessStatus.COMPLETE
            if (
                tn_status == IndexCompletenessStatus.COMPLETE
                and tn_supported >= tn_exp - max_annual_missing_days
            )
            else IndexCompletenessStatus.PARTIAL
        )
    )
    for idx, raw_v in (("TN10p", raw_tn10p), ("CSDI", raw_csdi)):
        out_v = (
            raw_v
            if (
                not enforce_completeness
                or tn_pct_status == IndexCompletenessStatus.COMPLETE
            )
            else None
        )
        out[idx] = AnnualIndexComputationResult(
            index_id=idx,
            year=year,
            value=out_v,
            raw_exploratory_value=raw_v,
            expected_days=tn_exp,
            valid_days=tn_val,
            missing_days=tn_miss,
            max_monthly_missing_days=tn_mo_miss,
            quality_eligible_days=tn_val,
            threshold_supported_days=tn_supported,
            completeness_status=tn_pct_status,
            leap_day_method_version=leap_day_method_version,
            assessment_mode=assess_mode.value,
            bootstrap_status=boot_status.value,
        )

    return out


def compute_temperature_indices_for_year(
    dates: list[date],
    tmax: np.ndarray,
    tmin: np.ndarray,
    tx90_thresholds: dict[int, float | None] | None = None,
    tn10_thresholds: dict[int, float | None] | None = None,
    *,
    enforce_completeness: bool = False,
) -> dict[str, float | int | None]:
    """Compute TXx, TNn, FD, ID, TR, TX90p, TN10p, WSDI, CSDI for a single calendar year.

    Date gaps and missing values strictly terminate WSDI/CSDI spells.
    Set `enforce_completeness=True` (or use `compute_temperature_indices_detailed`) to null out
    incomplete years (>15 missing days/year or >3/month).
    """
    yr = dates[0].year if dates else 2024
    detailed = compute_temperature_indices_detailed(
        yr,
        dates,
        tmax,
        tmin,
        tx90_thresholds=tx90_thresholds,
        tn10_thresholds=tn10_thresholds,
        enforce_completeness=enforce_completeness,
    )
    return {k: v.value for k, v in detailed.items()}


def _count_spell_days(flags: list[bool], *, min_len: int = 6) -> int:
    total = 0
    run = 0
    for f in flags:
        if f:
            run += 1
        else:
            if run >= min_len:
                total += run
            run = 0
    if run >= min_len:
        total += run
    return total


def compute_wet_day_percentiles(
    baseline_dates: list[date],
    baseline_prcp_mm: np.ndarray,
    *,
    wet_day_threshold_mm: float = 1.0,
    quantile_method: Literal[
        "median_unbiased", "linear", "weibull"
    ] = ETCCDI_QUANTILE_METHOD,
) -> tuple[float | None, float | None]:
    """Compute 95th and 99th percentiles of 1991-2020 wet days (RR >= 1.0 mm) using Hyndman-Fan R8 default."""
    assert_no_evaluation_leakage_in_baseline(baseline_dates)
    valid = baseline_prcp_mm[np.isfinite(baseline_prcp_mm)]
    wet = valid[valid >= wet_day_threshold_mm]
    if len(wet) == 0:
        return None, None
    return (
        round(float(np.percentile(wet, 95.0, method=quantile_method)), 4),
        round(float(np.percentile(wet, 99.0, method=quantile_method)), 4),
    )


def compute_precipitation_indices_detailed(
    year: int,
    dates: list[date],
    prcp_mm: np.ndarray,
    *,
    r95_threshold_mm: float | None = None,
    r99_threshold_mm: float | None = None,
    wet_day_threshold_mm: float = 1.0,
    max_annual_missing_days: int = 15,
    max_monthly_missing_days: int = 3,
    enforce_completeness: bool = True,
) -> dict[str, AnnualIndexComputationResult]:
    """Compute Rx1day, Rx5day, R95p, R99p, CDD, CWD with strict missingness & provenance QA."""
    exp_d, val_d, miss_d, mo_miss, status = _annual_completeness_metrics(
        year,
        dates,
        prcp_mm,
        max_annual_missing_days=max_annual_missing_days,
        max_monthly_missing_days=max_monthly_missing_days,
    )
    valid = prcp_mm[np.isfinite(prcp_mm)]
    raw_rx1 = round(float(np.max(valid)), 4) if len(valid) > 0 else None

    rx5_best: float | None = None
    n = len(dates)
    for i in range(n - 4):
        if (dates[i + 4] - dates[i]).days != 4:
            continue
        window = prcp_mm[i : i + 5]
        if np.all(np.isfinite(window)):
            s = float(np.sum(window))
            if rx5_best is None or s > rx5_best:
                rx5_best = s
    raw_rx5 = round(rx5_best, 4) if rx5_best is not None else None

    cdd = 0
    cwd = 0
    cur_dry = 0
    cur_wet = 0
    prev_d: date | None = None
    for dt, val in zip(dates, prcp_mm, strict=True):
        if prev_d is not None and (dt - prev_d).days != 1:
            cur_dry = 0
            cur_wet = 0
        if not np.isfinite(val):
            cur_dry = 0
            cur_wet = 0
        elif val < wet_day_threshold_mm:
            cur_dry += 1
            cur_wet = 0
            if cur_dry > cdd:
                cdd = cur_dry
        else:
            cur_wet += 1
            cur_dry = 0
            if cur_wet > cwd:
                cwd = cur_wet
        prev_d = dt

    raw_cdd: int | None = cdd if len(valid) > 0 else None
    raw_cwd: int | None = cwd if len(valid) > 0 else None

    raw_r95: float | None = None
    if r95_threshold_mm is not None and len(valid) > 0:
        raw_r95 = round(
            float(
                np.sum(
                    valid[(valid >= wet_day_threshold_mm) & (valid > r95_threshold_mm)]
                )
            ),
            4,
        )

    raw_r99: float | None = None
    if r99_threshold_mm is not None and len(valid) > 0:
        raw_r99 = round(
            float(
                np.sum(
                    valid[(valid >= wet_day_threshold_mm) & (valid > r99_threshold_mm)]
                )
            ),
            4,
        )

    out: dict[str, AnnualIndexComputationResult] = {}
    for idx, raw_v, has_th in (
        ("Rx1day", raw_rx1, True),
        ("Rx5day", raw_rx5, True),
        ("R95p", raw_r95, r95_threshold_mm is not None),
        ("R99p", raw_r99, r99_threshold_mm is not None),
        ("CDD", raw_cdd, True),
        ("CWD", raw_cwd, True),
    ):
        idx_status = (
            IndexCompletenessStatus.NOT_AVAILABLE
            if (not has_th or raw_v is None)
            else status
        )
        out_v = (
            raw_v
            if (
                not enforce_completeness
                or idx_status == IndexCompletenessStatus.COMPLETE
            )
            else None
        )
        out[idx] = AnnualIndexComputationResult(
            index_id=idx,
            year=year,
            value=out_v,
            raw_exploratory_value=raw_v,
            expected_days=exp_d,
            valid_days=val_d,
            missing_days=miss_d,
            max_monthly_missing_days=mo_miss,
            quality_eligible_days=val_d,
            threshold_supported_days=val_d if has_th else 0,
            completeness_status=idx_status,
            assessment_mode=(
                "OUT_OF_BASE_WET_DAY_THRESHOLD"
                if idx in {"R95p", "R99p"} and year > BASELINE_END_DATE.year
                else "ABSOLUTE_NO_BASELINE"
            ),
        )
    return out


def compute_precipitation_indices_for_year(
    dates: list[date],
    prcp_mm: np.ndarray,
    *,
    r95_threshold_mm: float | None = None,
    r99_threshold_mm: float | None = None,
    wet_day_threshold_mm: float = 1.0,
    enforce_completeness: bool = False,
) -> dict[str, float | int | None]:
    """Compute Rx1day, Rx5day (true consecutive calendar days), R95p, R99p, CDD, CWD."""
    yr = dates[0].year if dates else 2024
    detailed = compute_precipitation_indices_detailed(
        yr,
        dates,
        prcp_mm,
        r95_threshold_mm=r95_threshold_mm,
        r99_threshold_mm=r99_threshold_mm,
        wet_day_threshold_mm=wet_day_threshold_mm,
        enforce_completeness=enforce_completeness,
    )
    return {k: v.value for k, v in detailed.items()}


class StationReanalysisComparisonMetrics(Contract):
    """Comparison metrics between point station and native ERA5 grid cell."""

    station_uid: Text
    variable_id: Text
    matched_sample_size: Annotated[StrictInt, Field(ge=0)]
    bias_era5_minus_station: FiniteFloat | None
    mae: FiniteFloat | None
    rmse: FiniteFloat | None
    median_abs_error: FiniteFloat | None
    p90_diff_era5_minus_station: FiniteFloat | None
    completeness_fraction: Annotated[FiniteFloat, Field(ge=0.0, le=1.0)]
    is_independent_forecast_validation: Literal[False] = False
    spatial_support_note: Text = "Point station observation vs 0.25° ERA5 grid-cell average; day-boundary uncertainty applies."


def compute_station_reanalysis_metrics(
    station_uid: str,
    variable_id: str,
    station_vals: np.ndarray,
    era5_vals: np.ndarray,
    total_expected_days: int,
) -> StationReanalysisComparisonMetrics:
    mask = np.isfinite(station_vals) & np.isfinite(era5_vals)
    s = station_vals[mask]
    e = era5_vals[mask]
    n = int(len(s))
    comp = round(min(1.0, n / max(1, total_expected_days)), 4)
    if n == 0:
        return StationReanalysisComparisonMetrics(
            station_uid=station_uid,
            variable_id=variable_id,
            matched_sample_size=0,
            bias_era5_minus_station=None,
            mae=None,
            rmse=None,
            median_abs_error=None,
            p90_diff_era5_minus_station=None,
            completeness_fraction=0.0,
        )
    diff = e - s
    return StationReanalysisComparisonMetrics(
        station_uid=station_uid,
        variable_id=variable_id,
        matched_sample_size=n,
        bias_era5_minus_station=round(float(np.mean(diff)), 4),
        mae=round(float(np.mean(np.abs(diff))), 4),
        rmse=round(float(np.sqrt(np.mean(diff**2))), 4),
        median_abs_error=round(float(np.median(np.abs(diff))), 4),
        p90_diff_era5_minus_station=round(
            float(np.percentile(e, 90.0) - np.percentile(s, 90.0)), 4
        ),
        completeness_fraction=comp,
    )


class RegionalCrosswalkSummary(Contract):
    """Area-weighted province or provisional 10 km research grid summary."""

    target_id: Text
    target_type: Literal["PROVINCE_ADM1", "PROVISIONAL_10KM_GRID"]
    aggregation_method: Literal["AREA_WEIGHTED_MEAN"] = "AREA_WEIGHTED_MEAN"
    valid_contributing_cells: Annotated[StrictInt, Field(ge=0)]
    total_intersecting_cells: Annotated[StrictInt, Field(ge=1)]
    coverage_fraction: Annotated[FiniteFloat, Field(ge=0.0, le=1.0)]
    area_weighted_mean: FiniteFloat | None
    cell_max: FiniteFloat | None
    cell_min: FiniteFloat | None
    generates_new_physical_resolution: Literal[False] = False


def aggregate_area_weighted_summary(
    target_id: str,
    target_type: Literal["PROVINCE_ADM1", "PROVISIONAL_10KM_GRID"],
    cell_values: list[float | None],
    area_weights: list[float],
) -> RegionalCrosswalkSummary:
    if len(cell_values) != len(area_weights) or not cell_values:
        raise ValueError(
            "cell_values and area_weights must be non-empty and equal length"
        )
    total_weight = sum(w for w in area_weights if w > 0.0)
    valid_pairs = [
        (v, w)
        for v, w in zip(cell_values, area_weights, strict=True)
        if v is not None and math.isfinite(v) and w > 0.0
    ]
    if not valid_pairs or total_weight <= 0.0:
        return RegionalCrosswalkSummary(
            target_id=target_id,
            target_type=target_type,
            valid_contributing_cells=0,
            total_intersecting_cells=len(cell_values),
            coverage_fraction=0.0,
            area_weighted_mean=None,
            cell_max=None,
            cell_min=None,
        )
    valid_weight = sum(w for _, w in valid_pairs)
    weighted_mean = sum(v * w for v, w in valid_pairs) / valid_weight
    vals_only = [v for v, _ in valid_pairs]
    return RegionalCrosswalkSummary(
        target_id=target_id,
        target_type=target_type,
        valid_contributing_cells=len(valid_pairs),
        total_intersecting_cells=len(cell_values),
        coverage_fraction=round(min(1.0, valid_weight / total_weight), 4),
        area_weighted_mean=round(weighted_mean, 4),
        cell_max=round(max(vals_only), 4),
        cell_min=round(min(vals_only), 4),
    )


class CrossHazardDomainHandoff(Contract):
    """Drought & Avalanche meteorological handoff metadata (no active hazard models in MET-3)."""

    target_domain: Literal["DROUGHT", "AVALANCHE"]
    available_met3_variables: tuple[Text, ...]
    missing_future_variables: tuple[Text, ...]
    hazard_model_active: Literal[False] = False
    notes: Text


MET3_CROSS_HAZARD_HANDOFFS: tuple[CrossHazardDomainHandoff, ...] = (
    CrossHazardDomainHandoff(
        target_domain="DROUGHT",
        available_met3_variables=(
            "2m_temperature_daily_maximum",
            "2m_temperature_daily_minimum",
            "total_precipitation_daily_sum",
            "CDD",
        ),
        missing_future_variables=(
            "potential_evapotranspiration",
            "soil_moisture_multi_layer",
            "spi_spei_fitted_parameters",
        ),
        notes="MET-3 provides daily precipitation, temperature, and CDD baseline; SPI/SPEI fitting is deferred to future Drought domain.",
    ),
    CrossHazardDomainHandoff(
        target_domain="AVALANCHE",
        available_met3_variables=(
            "2m_temperature_daily_maximum",
            "2m_temperature_daily_minimum",
            "total_precipitation_daily_sum",
            "FD",
            "ID",
        ),
        missing_future_variables=(
            "snowfall_daily_sum",
            "snow_depth_daily",
            "wind_gust_daily_max",
            "snowpack_stratigraphy",
        ),
        notes="MET-3 provides freeze-thaw and precipitation context; snowfall, snow depth, and avalanche hazard modeling are deferred to MET-7 / Avalanche domain.",
    ),
)
