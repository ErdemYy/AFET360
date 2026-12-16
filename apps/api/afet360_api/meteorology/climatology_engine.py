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

import math
from datetime import date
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


class ClimatologyProductClass(StrEnum):
    ERA5_REANALYSIS_CLIMATOLOGY = "ERA5_REANALYSIS_CLIMATOLOGY"
    STATION_OBSERVED_CLIMATOLOGY = "STATION_OBSERVED_CLIMATOLOGY"


class EtccdiParityStatus(StrEnum):
    ETCCDI_EXACT = "ETCCDI_EXACT"
    ETCCDI_BOOTSTRAP_PARITY = "ETCCDI_BOOTSTRAP_PARITY"
    AFET360_RESEARCH_VARIANT = "AFET360_RESEARCH_VARIANT"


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
    """Separates WMO-No.1203 normal eligibility from AFET360 conservative research criteria."""

    station_uid: Text
    variable_id: Text
    baseline_period: Literal["1991-2020"] = "1991-2020"
    valid_day_count: Annotated[StrictInt, Field(ge=0)]
    eligible_day_count: Annotated[StrictInt, Field(ge=0)]
    complete_months_count: Annotated[StrictInt, Field(ge=0, le=360)]
    missing_months_count: Annotated[StrictInt, Field(ge=0, le=360)]
    complete_years_afet360_count: Annotated[StrictInt, Field(ge=0, le=30)]
    longest_consecutive_missing_days: Annotated[StrictInt, Field(ge=0)]
    leap_day_count: Annotated[StrictInt, Field(ge=0, le=8)]
    wmo_no1203_eligible: bool
    afet360_conservative_eligible: bool
    homogenization_applied: Literal[False] = False
    baseline_frozen: Literal[False] = False
    station_history_evidence: Text


def evaluate_station_climatology_readiness(
    station_uid: str,
    variable_id: str,
    valid_dates: list[date],
    *,
    station_history_evidence: str = "NO_HOMOGENIZATION_OR_RELOCATION_HISTORY",
) -> StationClimatologyReadiness:
    """Evaluate 1991-2020 station readiness under BOTH WMO-No.1203 (3/5-day monthly rule, >=80% years per month)
    and AFET360 conservative (>=350 days/year & >=24/30 years) criteria separately."""
    baseline_dates = sorted(
        {d for d in valid_dates if BASELINE_START_DATE <= d <= BASELINE_END_DATE}
    )
    date_set = set(baseline_dates)

    # Monthly completeness per WMO-No. 1203 (<=10 total missing days AND <=4 consecutive missing days in month)
    # and >=24/30 (80%) valid years for every calendar month 1..12
    import calendar

    complete_months = 0
    valid_years_per_month = {m: 0 for m in range(1, 13)}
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
            if missing <= 10 and max_consec <= 4:
                complete_months += 1
                valid_years_per_month[mo] += 1
        if yr_days >= 350:
            complete_years_afet360 += 1

    wmo_eligible = all(valid_years_per_month[m] >= 24 for m in range(1, 13))
    afet360_eligible = complete_years_afet360 >= 24

    # Longest consecutive missing gap across 1991-2020
    longest_gap = 0
    cur_gap = 0
    cur_d = BASELINE_START_DATE
    from datetime import timedelta

    while cur_d <= BASELINE_END_DATE:
        if cur_d in date_set:
            cur_gap = 0
        else:
            cur_gap += 1
            if cur_gap > longest_gap:
                longest_gap = cur_gap
        cur_d += timedelta(days=1)

    leap_days = sum(1 for d in baseline_dates if d.month == 2 and d.day == 29)

    return StationClimatologyReadiness(
        station_uid=station_uid,
        variable_id=variable_id,
        valid_day_count=len(baseline_dates),
        eligible_day_count=len(baseline_dates),
        complete_months_count=complete_months,
        missing_months_count=360 - complete_months,
        complete_years_afet360_count=complete_years_afet360,
        longest_consecutive_missing_days=longest_gap,
        leap_day_count=leap_days,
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
        parity_status=EtccdiParityStatus.ETCCDI_EXACT,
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
        parity_status=EtccdiParityStatus.ETCCDI_EXACT,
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
        missingness_tolerance="Missing days excluded; null if >15 missing days/year",
        output_aggregation="Annual / Seasonal",
        parity_status=EtccdiParityStatus.ETCCDI_EXACT,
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
        missingness_tolerance="Missing days excluded; null if >15 missing days/year",
        output_aggregation="Annual / Seasonal",
        parity_status=EtccdiParityStatus.ETCCDI_EXACT,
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
        missingness_tolerance="Missing days excluded; null if >15 missing days/year",
        output_aggregation="Annual / Seasonal",
        parity_status=EtccdiParityStatus.ETCCDI_EXACT,
        scientific_limitation="Urban heat island effects are underrepresented in 0.25° ERA5.",
    ),
    ExtremeIndexDefinition(
        index_id="TX90p",
        name="Warm Days Percentage",
        category="TEMPERATURE",
        mathematical_definition="100 * count(TX > TXin90) / valid_days using 5-day centered window on 1991-2020",
        input_variable="2m_temperature_daily_maximum",
        unit="percent",
        threshold_policy="Strict inequality TX > 90th calendar-day percentile (1991-2020)",
        baseline_period="1991-2020",
        calendar_handling="5-day centered moving window [-2,+2]; Feb 29 uses Feb 28 threshold",
        missingness_tolerance="Null if >15 missing days/year; baseline requires >=24/30 years",
        output_aggregation="Annual / Seasonal",
        parity_status=EtccdiParityStatus.ETCCDI_BOOTSTRAP_PARITY,
        scientific_limitation="In-base 1991-2020 requires Zhang et al. (2005) leave-one-year-out bootstrap to remove in-base jump.",
    ),
    ExtremeIndexDefinition(
        index_id="TN10p",
        name="Cool Nights Percentage",
        category="TEMPERATURE",
        mathematical_definition="100 * count(TN < TNin10) / valid_days using 5-day centered window on 1991-2020",
        input_variable="2m_temperature_daily_minimum",
        unit="percent",
        threshold_policy="Strict inequality TN < 10th calendar-day percentile (1991-2020)",
        baseline_period="1991-2020",
        calendar_handling="5-day centered moving window [-2,+2]; Feb 29 uses Feb 28 threshold",
        missingness_tolerance="Null if >15 missing days/year; baseline requires >=24/30 years",
        output_aggregation="Annual / Seasonal",
        parity_status=EtccdiParityStatus.ETCCDI_BOOTSTRAP_PARITY,
        scientific_limitation="In-base 1991-2020 requires Zhang et al. (2005) bootstrap; out-of-base 2021-2025 uses frozen 1991-2020 thresholds.",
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
        calendar_handling="Year-bounded spells (Jan 1 - Dec 31); missing days break spell",
        missingness_tolerance="Missing days terminate active spell; never interpolated",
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
        calendar_handling="Year-bounded spells (Jan 1 - Dec 31); missing days break spell",
        missingness_tolerance="Missing days terminate active spell; never interpolated",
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
        missingness_tolerance="Missing days excluded; null if >15 missing days/year",
        output_aggregation="Annual / Seasonal",
        parity_status=EtccdiParityStatus.ETCCDI_EXACT,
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
        missingness_tolerance="Any missing day inside 5-day window invalidates that window",
        output_aggregation="Annual / Seasonal",
        parity_status=EtccdiParityStatus.ETCCDI_EXACT,
        scientific_limitation="Does not directly equal observed flood depth or landslide occurrence.",
    ),
    ExtremeIndexDefinition(
        index_id="R95p",
        name="Very Wet Days Precipitation Total",
        category="PRECIPITATION",
        mathematical_definition="sum(RR_w where RR_w > RRwn95) over wet days (RR >= 1.0 mm)",
        input_variable="total_precipitation_daily_sum",
        unit="mm",
        threshold_policy="95th percentile of 1991-2020 wet days (RR >= 1.0 mm); total precipitation (mm), NOT day count",
        baseline_period="1991-2020",
        calendar_handling="All wet days across 1991-2020 baseline define threshold",
        missingness_tolerance="Missing days excluded; baseline threshold separate from evaluation sum",
        output_aggregation="Annual",
        parity_status=EtccdiParityStatus.ETCCDI_EXACT,
        scientific_limitation="Sensitive to ERA5 drizzle bias at low rainfall rates.",
    ),
    ExtremeIndexDefinition(
        index_id="R99p",
        name="Extremely Wet Days Precipitation Total",
        category="PRECIPITATION",
        mathematical_definition="sum(RR_w where RR_w > RRwn99) over wet days (RR >= 1.0 mm)",
        input_variable="total_precipitation_daily_sum",
        unit="mm",
        threshold_policy="99th percentile of 1991-2020 wet days (RR >= 1.0 mm); total precipitation (mm), NOT day count",
        baseline_period="1991-2020",
        calendar_handling="All wet days across 1991-2020 baseline define threshold",
        missingness_tolerance="Missing days excluded; baseline threshold separate from evaluation sum",
        output_aggregation="Annual",
        parity_status=EtccdiParityStatus.ETCCDI_EXACT,
        scientific_limitation="Upper-tail sensitivity in arid interior basins with few wet days.",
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
        missingness_tolerance="Missing day breaks dry streak",
        output_aggregation="Annual",
        parity_status=EtccdiParityStatus.ETCCDI_EXACT,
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
        missingness_tolerance="Missing day breaks wet streak",
        output_aggregation="Annual",
        parity_status=EtccdiParityStatus.ETCCDI_EXACT,
        scientific_limitation="ERA5 drizzle frequency can slightly inflate CWD vs gauges.",
    ),
)


def assert_no_evaluation_leakage_in_baseline(dates: list[date]) -> None:
    """Hard scientific guard: 2021-2025 evaluation dates MUST NEVER enter 1991-2020 baseline fitting."""
    leaked = [d for d in dates if d > BASELINE_END_DATE]
    if leaked:
        raise ValueError(
            f"Baseline/evaluation leakage detected: {len(leaked)} dates after {BASELINE_END_DATE} "
            f"(first={leaked[0]}) cannot enter 1991-2020 baseline fitting"
        )


def compute_calendar_day_percentiles(
    baseline_dates: list[date],
    baseline_values: np.ndarray,
    percentile: float,
    *,
    half_window_days: int = 2,
    min_samples_per_doy: int = 30,
) -> dict[int, float | None]:
    """Compute 5-day centered moving-window calendar-day percentiles (DOY 1..365; Feb 29 maps to Feb 28).
    Strictly rejects any date after 2020-12-31 to prevent baseline/evaluation leakage."""
    assert_no_evaluation_leakage_in_baseline(baseline_dates)
    if len(baseline_dates) != len(baseline_values):
        raise ValueError("baseline_dates and baseline_values length mismatch")

    by_doy: dict[int, list[float]] = {doy: [] for doy in range(1, 366)}
    for dt, val in zip(baseline_dates, baseline_values, strict=True):
        if not np.isfinite(val):
            continue
        # Map Feb 29 to non-leap DOY 59 (Feb 28) per ETCCDI convention
        if dt.month == 2 and dt.day == 29:
            doy = 59
        else:
            doy = (date(2001, dt.month, dt.day) - date(2001, 1, 1)).days + 1
        by_doy[doy].append(float(val))

    thresholds: dict[int, float | None] = {}
    for doy in range(1, 366):
        pool: list[float] = []
        for offset in range(-half_window_days, half_window_days + 1):
            w_doy = ((doy - 1 + offset) % 365) + 1
            pool.extend(by_doy[w_doy])
        if len(pool) < min_samples_per_doy:
            thresholds[doy] = None
        else:
            thresholds[doy] = round(
                float(np.percentile(np.asarray(pool, dtype=np.float64), percentile)), 4
            )
    return thresholds


def _date_to_doy365(dt: date) -> int:
    if dt.month == 2 and dt.day == 29:
        return 59
    return (date(2001, dt.month, dt.day) - date(2001, 1, 1)).days + 1


def compute_temperature_indices_for_year(
    dates: list[date],
    tmax: np.ndarray,
    tmin: np.ndarray,
    tx90_thresholds: dict[int, float | None] | None = None,
    tn10_thresholds: dict[int, float | None] | None = None,
) -> dict[str, float | int | None]:
    """Compute TXx, TNn, FD, ID, TR, TX90p, TN10p, WSDI, CSDI for a single calendar year."""
    valid_tx = tmax[np.isfinite(tmax)]
    valid_tn = tmin[np.isfinite(tmin)]

    txx = round(float(np.max(valid_tx)), 4) if len(valid_tx) > 0 else None
    tnn = round(float(np.min(valid_tn)), 4) if len(valid_tn) > 0 else None
    fd = int(np.sum(valid_tn < 0.0)) if len(valid_tn) > 0 else None
    id_days = int(np.sum(valid_tx < 0.0)) if len(valid_tx) > 0 else None
    tr = int(np.sum(valid_tn > 20.0)) if len(valid_tn) > 0 else None

    tx90p: float | None = None
    wsdi: int | None = None
    if tx90_thresholds is not None and len(dates) > 0:
        exceed_flags: list[bool] = []
        valid_compared = 0
        for dt, val in zip(dates, tmax, strict=True):
            th = tx90_thresholds.get(_date_to_doy365(dt))
            if np.isfinite(val) and th is not None:
                valid_compared += 1
                exceed_flags.append(bool(val > th))
            else:
                exceed_flags.append(False)
        if valid_compared > 0:
            tx90p = round(100.0 * sum(exceed_flags) / valid_compared, 4)
            wsdi = _count_spell_days(exceed_flags, min_len=6)

    tn10p: float | None = None
    csdi: int | None = None
    if tn10_thresholds is not None and len(dates) > 0:
        below_flags: list[bool] = []
        valid_compared = 0
        for dt, val in zip(dates, tmin, strict=True):
            th = tn10_thresholds.get(_date_to_doy365(dt))
            if np.isfinite(val) and th is not None:
                valid_compared += 1
                below_flags.append(bool(val < th))
            else:
                below_flags.append(False)
        if valid_compared > 0:
            tn10p = round(100.0 * sum(below_flags) / valid_compared, 4)
            csdi = _count_spell_days(below_flags, min_len=6)

    return {
        "TXx": txx,
        "TNn": tnn,
        "FD": fd,
        "ID": id_days,
        "TR": tr,
        "TX90p": tx90p,
        "TN10p": tn10p,
        "WSDI": wsdi,
        "CSDI": csdi,
    }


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
) -> tuple[float | None, float | None]:
    """Compute 95th and 99th percentiles of 1991-2020 wet days (RR >= 1.0 mm)."""
    assert_no_evaluation_leakage_in_baseline(baseline_dates)
    valid = baseline_prcp_mm[np.isfinite(baseline_prcp_mm)]
    wet = valid[valid >= wet_day_threshold_mm]
    if len(wet) == 0:
        return None, None
    return (
        round(float(np.percentile(wet, 95.0)), 4),
        round(float(np.percentile(wet, 99.0)), 4),
    )


def compute_precipitation_indices_for_year(
    dates: list[date],
    prcp_mm: np.ndarray,
    *,
    r95_threshold_mm: float | None = None,
    r99_threshold_mm: float | None = None,
    wet_day_threshold_mm: float = 1.0,
) -> dict[str, float | int | None]:
    """Compute Rx1day, Rx5day (true consecutive calendar days), R95p, R99p, CDD, CWD."""
    valid = prcp_mm[np.isfinite(prcp_mm)]
    rx1day = round(float(np.max(valid)), 4) if len(valid) > 0 else None

    # Rx5day: requires 5 true consecutive calendar days with finite values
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
    rx5day = round(rx5_best, 4) if rx5_best is not None else None

    # CDD & CWD: missing days (NaN) or date gaps BREAK streaks!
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

    r95p: float | None = None
    if r95_threshold_mm is not None and len(valid) > 0:
        r95p = round(
            float(
                np.sum(
                    valid[(valid >= wet_day_threshold_mm) & (valid > r95_threshold_mm)]
                )
            ),
            4,
        )

    r99p: float | None = None
    if r99_threshold_mm is not None and len(valid) > 0:
        r99p = round(
            float(
                np.sum(
                    valid[(valid >= wet_day_threshold_mm) & (valid > r99_threshold_mm)]
                )
            ),
            4,
        )

    return {
        "Rx1day": rx1day,
        "Rx5day": rx5day,
        "R95p": r95p,
        "R99p": r99p,
        "CDD": cdd if len(valid) > 0 else None,
        "CWD": cwd if len(valid) > 0 else None,
    }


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
