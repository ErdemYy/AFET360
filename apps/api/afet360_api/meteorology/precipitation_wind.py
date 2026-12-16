"""MET-5 Türkiye Extreme Precipitation, Multi-Duration Accumulation, Rainfall Episodes,
Sustained Wind & Gust QA, Circular Wind Direction Statistics, Compound Wind-Rainfall
Candidates, Extreme Value Theory (GEV/GPD) Adequacy Gates, and Cross-Hazard Handoffs.

Scientific guardrails:
- Strict separation between observed measurements, derived research episodes/candidates,
  verified meteorological storms, reported disaster impacts, and official warnings
  (`official_warning=False`, `verified_storm=False`).
- Missing precipitation days/intervals are NEVER zero-filled; multi-hour intervals are NEVER
  disaggregated by division to invent hourly measurements; overlapping intervals are NEVER summed.
- Wind direction uses true circular / U-V vector statistics (359° and 1° average to 0°, never 180°);
  calm wind is strictly separated and NEVER assigned fake North (0°).
- Sustained wind speed and wind gust are strictly separated; Beaufort mean-wind scale is never
  equated to measured gusts; irregular reporting gaps never fabricate continuous storm durations.
- GEV/GPD return levels are NEVER computed when adequacy gates fail (`INSUFFICIENT_DATA` / `NOT_VALIDATED`).
"""

from __future__ import annotations

import calendar
from datetime import UTC, date, datetime, timedelta
from enum import StrEnum
import hashlib
import math
from typing import Annotated, Literal

import numpy as np
from pydantic import Field, FiniteFloat, StrictInt

from afet360_api.meteorology.climatology_engine import (
    IndexCompletenessStatus,
    _annual_completeness_metrics,
)
from afet360_api.meteorology.station_normalization import (
    NormalizedStationObservation,
    PrecipitationAggregationStatus,
    aggregate_precipitation_intervals,
)
from afet360_api.meteorology.temperature_extremes import EpisodeBoundaryStatus
from afet360_api.science.common import Contract, DataOrigin, Text

# ---------------------------------------------------------------------------
# Section 14 — MET-5 Scientific Taxonomy (17 Distinct Concepts)
# ---------------------------------------------------------------------------


class PrecipitationWindConcept(StrEnum):
    OBSERVED_DAILY_PRECIPITATION = "OBSERVED_DAILY_PRECIPITATION"
    OBSERVED_ACCUMULATION_INTERVAL = "OBSERVED_ACCUMULATION_INTERVAL"
    HOURLY_PRECIPITATION = "HOURLY_PRECIPITATION"
    DAILY_PRECIPITATION_EXTREME = "DAILY_PRECIPITATION_EXTREME"
    MULTI_DAY_PRECIPITATION_EXTREME = "MULTI_DAY_PRECIPITATION_EXTREME"
    RAINFALL_RESEARCH_EPISODE = "RAINFALL_RESEARCH_EPISODE"
    DRY_SPELL = "DRY_SPELL"
    SUSTAINED_WIND_OBSERVATION = "SUSTAINED_WIND_OBSERVATION"
    WIND_GUST_OBSERVATION = "WIND_GUST_OBSERVATION"
    WIND_DIRECTION = "WIND_DIRECTION"
    SEVERE_WIND_THRESHOLD_EXCEEDANCE = "SEVERE_WIND_THRESHOLD_EXCEEDANCE"
    WIND_RESEARCH_EPISODE = "WIND_RESEARCH_EPISODE"
    COMPOUND_WIND_RAINFALL_EPISODE = "COMPOUND_WIND_RAINFALL_EPISODE"
    DERIVED_STORM_CANDIDATE = "DERIVED_STORM_CANDIDATE"
    VERIFIED_METEOROLOGICAL_STORM = "VERIFIED_METEOROLOGICAL_STORM"
    REPORTED_DISASTER_IMPACT = "REPORTED_DISASTER_IMPACT"
    OFFICIAL_WARNING = "OFFICIAL_WARNING"


class Met5ConceptEntry(Contract):
    concept_id: PrecipitationWindConcept
    label_en: Text
    label_tr: Text
    is_observed_measurement: bool
    is_derived_research_output: bool
    is_official_warning: bool
    scientific_boundary_note: Text


MET5_CONCEPT_REGISTRY: tuple[Met5ConceptEntry, ...] = (
    Met5ConceptEntry(
        concept_id=PrecipitationWindConcept.OBSERVED_DAILY_PRECIPITATION,
        label_en="Observed Daily Precipitation",
        label_tr="Gözlenen Günlük Yağış",
        is_observed_measurement=True,
        is_derived_research_output=False,
        is_official_warning=False,
        scientific_boundary_note="GHCN-Daily 24h local observing-day accumulation; missing days never zero-filled.",
    ),
    Met5ConceptEntry(
        concept_id=PrecipitationWindConcept.OBSERVED_ACCUMULATION_INTERVAL,
        label_en="Observed Accumulation Interval",
        label_tr="Gözlenen Birikim Aralığı",
        is_observed_measurement=True,
        is_derived_research_output=False,
        is_official_warning=False,
        scientific_boundary_note="ISD AA1-AA4 interval accumulation with explicit start/end/duration; multi-hour totals never divided into fake hourly records.",
    ),
    Met5ConceptEntry(
        concept_id=PrecipitationWindConcept.HOURLY_PRECIPITATION,
        label_en="Hourly Precipitation",
        label_tr="Saatlik Yağış",
        is_observed_measurement=True,
        is_derived_research_output=False,
        is_official_warning=False,
        scientific_boundary_note="True 1-hour observed accumulation only; NOT_AVAILABLE when only 3h/6h/24h intervals exist.",
    ),
    Met5ConceptEntry(
        concept_id=PrecipitationWindConcept.DAILY_PRECIPITATION_EXTREME,
        label_en="Daily Precipitation Extreme",
        label_tr="Günlük Yağış Ekstremi",
        is_observed_measurement=False,
        is_derived_research_output=True,
        is_official_warning=False,
        scientific_boundary_note="Single-day extreme (Rx1day, >=50/100mm); not directly equivalent to observed flood depth.",
    ),
    Met5ConceptEntry(
        concept_id=PrecipitationWindConcept.MULTI_DAY_PRECIPITATION_EXTREME,
        label_en="Multi-Day Precipitation Extreme",
        label_tr="Çok Günlü Yağış Ekstremi",
        is_observed_measurement=False,
        is_derived_research_output=True,
        is_official_warning=False,
        scientific_boundary_note="Consecutive multi-day accumulation (48h, 72h, Rx5day); requires complete non-overlapping coverage.",
    ),
    Met5ConceptEntry(
        concept_id=PrecipitationWindConcept.RAINFALL_RESEARCH_EPISODE,
        label_en="Rainfall Research Episode",
        label_tr="Yağış Araştırma Epizodu",
        is_observed_measurement=False,
        is_derived_research_output=True,
        is_official_warning=False,
        scientific_boundary_note="Station-level wet spell/episode separating total accumulation from peak short-duration intensity.",
    ),
    Met5ConceptEntry(
        concept_id=PrecipitationWindConcept.DRY_SPELL,
        label_en="Dry Spell (CDD)",
        label_tr="Kurak Dönem (CDD)",
        is_observed_measurement=False,
        is_derived_research_output=True,
        is_official_warning=False,
        scientific_boundary_note="Consecutive days with RR < 1.0 mm; missing days break spells; not a full SPI/SPEI drought index.",
    ),
    Met5ConceptEntry(
        concept_id=PrecipitationWindConcept.SUSTAINED_WIND_OBSERVATION,
        label_en="Sustained Wind Observation",
        label_tr="Sürekli Rüzgâr Gözlemi",
        is_observed_measurement=True,
        is_derived_research_output=False,
        is_official_warning=False,
        scientific_boundary_note="ISD WND speed (m/s); averaging period not guaranteed 10-min WMO standard unless explicitly evidenced.",
    ),
    Met5ConceptEntry(
        concept_id=PrecipitationWindConcept.WIND_GUST_OBSERVATION,
        label_en="Wind Gust Observation",
        label_tr="Rüzgâr Hamlesi Gözlemi",
        is_observed_measurement=True,
        is_derived_research_output=False,
        is_official_warning=False,
        scientific_boundary_note="ISD OC1 peak gust (m/s); distinct from sustained wind and Beaufort mean-wind scale.",
    ),
    Met5ConceptEntry(
        concept_id=PrecipitationWindConcept.WIND_DIRECTION,
        label_en="Wind Direction",
        label_tr="Rüzgâr Yönü",
        is_observed_measurement=True,
        is_derived_research_output=False,
        is_official_warning=False,
        scientific_boundary_note="Circular variable (0-360°); calm/variable/unknown separated; aggregated via U/V circular statistics.",
    ),
    Met5ConceptEntry(
        concept_id=PrecipitationWindConcept.SEVERE_WIND_THRESHOLD_EXCEEDANCE,
        label_en="Severe Wind Threshold Exceedance",
        label_tr="Şiddetli Rüzgâr Eşik Aşımı",
        is_observed_measurement=False,
        is_derived_research_output=True,
        is_official_warning=False,
        scientific_boundary_note="Research threshold exceedance (15/20/25/30 m/s); not an official MGM storm warning.",
    ),
    Met5ConceptEntry(
        concept_id=PrecipitationWindConcept.WIND_RESEARCH_EPISODE,
        label_en="Wind Research Episode",
        label_tr="Rüzgâr Araştırma Epizodu",
        is_observed_measurement=False,
        is_derived_research_output=True,
        is_official_warning=False,
        scientific_boundary_note="Respects irregular reporting intervals; gaps never fabricated as continuous severe wind.",
    ),
    Met5ConceptEntry(
        concept_id=PrecipitationWindConcept.COMPOUND_WIND_RAINFALL_EPISODE,
        label_en="Compound Wind-Rainfall Candidate",
        label_tr="Bileşik Rüzgâr-Yağış Adayı",
        is_observed_measurement=False,
        is_derived_research_output=True,
        is_official_warning=False,
        scientific_boundary_note="Requires explicit temporal overlap; daily co-occurrence alone is not simultaneous convective proof.",
    ),
    Met5ConceptEntry(
        concept_id=PrecipitationWindConcept.DERIVED_STORM_CANDIDATE,
        label_en="Derived Storm Candidate",
        label_tr="Türetilmiş Fırtına Adayı",
        is_observed_measurement=False,
        is_derived_research_output=True,
        is_official_warning=False,
        scientific_boundary_note="Algorithmic candidate from station data; not a verified physical storm.",
    ),
    Met5ConceptEntry(
        concept_id=PrecipitationWindConcept.VERIFIED_METEOROLOGICAL_STORM,
        label_en="Verified Meteorological Storm",
        label_tr="Doğrulanmış Meteorolojik Fırtına",
        is_observed_measurement=False,
        is_derived_research_output=False,
        is_official_warning=False,
        scientific_boundary_note="Requires multi-source synoptic/radar/official confirmation; not claimed by MET-5 station engine.",
    ),
    Met5ConceptEntry(
        concept_id=PrecipitationWindConcept.REPORTED_DISASTER_IMPACT,
        label_en="Reported Disaster Impact",
        label_tr="Raporlanan Afet Etkisi",
        is_observed_measurement=False,
        is_derived_research_output=False,
        is_official_warning=False,
        scientific_boundary_note="Human/infrastructure loss recorded by AFAD/MGM; distinct from meteorological exceedance.",
    ),
    Met5ConceptEntry(
        concept_id=PrecipitationWindConcept.OFFICIAL_WARNING,
        label_en="Official Meteorological Warning",
        label_tr="Resmî Meteorolojik Uyarı",
        is_observed_measurement=False,
        is_derived_research_output=False,
        is_official_warning=True,
        scientific_boundary_note="Issued exclusively by MGM; AFET360 NEVER issues official warnings.",
    ),
)

# ---------------------------------------------------------------------------
# Section 15–16 — Precipitation Threshold Definitions & Daily Research Engine
# ---------------------------------------------------------------------------


class PrecipitationThresholdDefinition(Contract):
    definition_id: Text
    definition_version: Text
    threshold_mm: FiniteFloat
    comparison_operator: Literal["GE", "GT"] = "GE"
    unit: Literal["mm"] = "mm"
    accumulation_duration_hours: Annotated[StrictInt, Field(ge=1, le=120)]
    source_basis: Text
    research_purpose: Text
    official_warning_threshold: Literal[False] = False
    scientific_limitation: Text


MET5_PRECIPITATION_DEFINITIONS: tuple[PrecipitationThresholdDefinition, ...] = (
    PrecipitationThresholdDefinition(
        definition_id="prcp_daily_ge_10mm",
        definition_version="met5.prcp_daily_ge_10mm.v1",
        threshold_mm=10.0,
        accumulation_duration_hours=24,
        source_basis="ETCCDI R10mm research benchmark",
        research_purpose="Heavy precipitation day count (>=10 mm/day)",
        scientific_limitation="Fixed daily threshold has different climatological rarity in Rize vs Konya; NOT an MGM warning threshold.",
    ),
    PrecipitationThresholdDefinition(
        definition_id="prcp_daily_ge_20mm",
        definition_version="met5.prcp_daily_ge_20mm.v1",
        threshold_mm=20.0,
        accumulation_duration_hours=24,
        source_basis="ETCCDI R20mm research benchmark",
        research_purpose="Very heavy precipitation day count (>=20 mm/day)",
        scientific_limitation="Regional climate variability applies; NOT an official warning.",
    ),
    PrecipitationThresholdDefinition(
        definition_id="prcp_daily_ge_25mm",
        definition_version="met5.prcp_daily_ge_25mm.v1",
        threshold_mm=25.0,
        accumulation_duration_hours=24,
        source_basis="AFET360 hydrological research candidate",
        research_purpose="Moderate-to-heavy daily rainfall screening (>=25 mm/day)",
        scientific_limitation="Daily accumulation cannot distinguish 1-hour flash-flood downpour from 24-hour stratiform rain.",
    ),
    PrecipitationThresholdDefinition(
        definition_id="prcp_daily_ge_50mm",
        definition_version="met5.prcp_daily_ge_50mm.v1",
        threshold_mm=50.0,
        accumulation_duration_hours=24,
        source_basis="WMO/regional heavy-rainfall research benchmark",
        research_purpose="Severe daily rainfall exceedance count (>=50 mm/day)",
        scientific_limitation="Does not directly equal observed flood depth or landslide occurrence; NOT an MGM official warning.",
    ),
    PrecipitationThresholdDefinition(
        definition_id="prcp_daily_ge_100mm",
        definition_version="met5.prcp_daily_ge_100mm.v1",
        threshold_mm=100.0,
        accumulation_duration_hours=24,
        source_basis="WMO extreme daily rainfall research benchmark",
        research_purpose="Extreme daily rainfall exceedance count (>=100 mm/day)",
        scientific_limitation="Rare upper-tail event; station gauge catch under wind can underestimate true precipitation.",
    ),
)


class AnnualDailyPrecipitationSummary(Contract):
    """Comprehensive annual daily precipitation summary aligned with MET-3R completeness."""

    entity_id: Text
    year: Annotated[StrictInt, Field(ge=1900, le=2100)]
    expected_days: Annotated[StrictInt, Field(ge=365, le=366)]
    valid_days: Annotated[StrictInt, Field(ge=0, le=366)]
    missing_days: Annotated[StrictInt, Field(ge=0, le=366)]
    max_monthly_missing_days: Annotated[StrictInt, Field(ge=0, le=31)]
    strict_complete_months_zero_missing: Annotated[StrictInt, Field(ge=0, le=12)]
    completeness_status: IndexCompletenessStatus
    strict_annual_total_mm: FiniteFloat | None
    raw_exploratory_total_mm: FiniteFloat | None
    wet_day_count: Annotated[StrictInt, Field(ge=0)]
    sdii_mm_per_wet_day: FiniteFloat | None
    rx1day_mm: FiniteFloat | None
    rx5day_mm: FiniteFloat | None
    max_consecutive_wet_accum_mm: FiniteFloat | None
    exceedance_days_ge_10mm: Annotated[StrictInt, Field(ge=0)]
    exceedance_days_ge_20mm: Annotated[StrictInt, Field(ge=0)]
    exceedance_days_ge_25mm: Annotated[StrictInt, Field(ge=0)]
    exceedance_days_ge_50mm: Annotated[StrictInt, Field(ge=0)]
    exceedance_days_ge_100mm: Annotated[StrictInt, Field(ge=0)]
    seasonal_raw_totals_mm: dict[str, float | None]


def compute_daily_precipitation_research_summary(
    entity_id: str,
    year: int,
    prcp_by_date: dict[date, float],
    *,
    wet_day_threshold_mm: float = 1.0,
    max_annual_missing_days: int = 15,
    max_monthly_missing_days: int = 3,
) -> AnnualDailyPrecipitationSummary:
    """Compute annual/seasonal/monthly precipitation research metrics without zero-filling missing days."""
    exp_days = 366 if calendar.isleap(year) else 365
    yr_map = {
        d: float(v)
        for d, v in prcp_by_date.items()
        if d.year == year and np.isfinite(v) and v >= 0.0
    }
    dates_sorted = sorted(yr_map.keys())
    vals_arr = np.array([yr_map[d] for d in dates_sorted], dtype=np.float64)

    _, val_d, miss_d, mo_miss, status = _annual_completeness_metrics(
        year,
        dates_sorted,
        vals_arr,
        max_annual_missing_days=max_annual_missing_days,
        max_monthly_missing_days=max_monthly_missing_days,
    )

    # WMO-No.1203 strict 0-missing-day months
    strict_months = 0
    for mo in range(1, 13):
        nd = calendar.monthrange(year, mo)[1]
        if sum(1 for dy in range(1, nd + 1) if date(year, mo, dy) in yr_map) == nd:
            strict_months += 1

    raw_total = round(float(np.sum(vals_arr)), 4) if val_d > 0 else None
    strict_total = raw_total if status == IndexCompletenessStatus.COMPLETE else None
    wet_vals = vals_arr[vals_arr >= wet_day_threshold_mm]
    wet_cnt = int(len(wet_vals))
    sdii = round(float(np.mean(wet_vals)), 4) if wet_cnt > 0 else None
    rx1 = round(float(np.max(vals_arr)), 4) if val_d > 0 else None

    # Rx5day: 5 true consecutive calendar days
    rx5_best: float | None = None
    for i in range(len(dates_sorted) - 4):
        if (dates_sorted[i + 4] - dates_sorted[i]).days == 4:
            s = float(np.sum(vals_arr[i : i + 5]))
            if rx5_best is None or s > rx5_best:
                rx5_best = s
    rx5 = round(rx5_best, 4) if rx5_best is not None else None

    # Max consecutive wet-day accumulation (missing day or date gap breaks spell)
    max_wet_accum: float | None = None
    cur_accum = 0.0
    prev_d: date | None = None
    for dt in dates_sorted:
        v = yr_map[dt]
        if prev_d is not None and (dt - prev_d).days != 1:
            cur_accum = 0.0
        if v >= wet_day_threshold_mm:
            cur_accum += v
            if max_wet_accum is None or cur_accum > max_wet_accum:
                max_wet_accum = cur_accum
        else:
            cur_accum = 0.0
        prev_d = dt

    seasons = {
        "DJF_in_year": [12, 1, 2],
        "MAM": [3, 4, 5],
        "JJA": [6, 7, 8],
        "SON": [9, 10, 11],
    }
    seas_totals: dict[str, float | None] = {}
    for s_name, mos in seasons.items():
        s_vals = [v for d, v in yr_map.items() if d.month in mos]
        seas_totals[s_name] = round(sum(s_vals), 4) if s_vals else None

    return AnnualDailyPrecipitationSummary(
        entity_id=entity_id,
        year=year,
        expected_days=exp_days,
        valid_days=val_d,
        missing_days=miss_d,
        max_monthly_missing_days=mo_miss,
        strict_complete_months_zero_missing=strict_months,
        completeness_status=status,
        strict_annual_total_mm=strict_total,
        raw_exploratory_total_mm=raw_total,
        wet_day_count=wet_cnt,
        sdii_mm_per_wet_day=sdii,
        rx1day_mm=rx1,
        rx5day_mm=rx5,
        max_consecutive_wet_accum_mm=(
            round(max_wet_accum, 4) if max_wet_accum is not None else None
        ),
        exceedance_days_ge_10mm=int(np.sum(vals_arr >= 10.0)),
        exceedance_days_ge_20mm=int(np.sum(vals_arr >= 20.0)),
        exceedance_days_ge_25mm=int(np.sum(vals_arr >= 25.0)),
        exceedance_days_ge_50mm=int(np.sum(vals_arr >= 50.0)),
        exceedance_days_ge_100mm=int(np.sum(vals_arr >= 100.0)),
        seasonal_raw_totals_mm=seas_totals,
    )


# ---------------------------------------------------------------------------
# Section 17–18 — Multi-Duration Precipitation Engine (1h, 3h, 6h, 12h, 24h, 48h, 72h)
# ---------------------------------------------------------------------------

SUPPORTED_ACCUMULATION_DURATIONS_HOURS: tuple[int, ...] = (1, 3, 6, 12, 24, 48, 72)


class MultiDurationWindowResult(Contract):
    """Strict non-overlapping multi-duration precipitation window assessment."""

    entity_id: Text
    duration_hours: Annotated[StrictInt, Field(ge=1, le=72)]
    window_start_utc: Text | None = None
    window_end_utc: Text | None = None
    expected_duration_hours: FiniteFloat
    covered_duration_hours: FiniteFloat
    missing_interval_hours: FiniteFloat
    overlap_conflicts_count: Annotated[StrictInt, Field(ge=0)] = 0
    observed_accumulation_mm: FiniteFloat | None = None
    strict_complete_max_mm: FiniteFloat | None = None
    complete_windows_evaluated: Annotated[StrictInt, Field(ge=0)] = 0
    partial_windows_evaluated: Annotated[StrictInt, Field(ge=0)] = 0
    window_completeness: Literal[
        "COMPLETE", "PARTIAL", "CONFLICTING_OVERLAP", "NOT_AVAILABLE"
    ]
    measurement_resolution_hours: tuple[FiniteFloat, ...] = ()
    overlapping_windows_not_independent_events: Literal[True] = True
    note: Text


def compute_multi_duration_precipitation_windows(
    entity_id: str,
    observations: list[NormalizedStationObservation],
    *,
    durations_hours: tuple[int, ...] = SUPPORTED_ACCUMULATION_DURATIONS_HOURS,
) -> list[MultiDurationWindowResult]:
    """Evaluate 1h, 3h, 6h, 12h, 24h, 48h, 72h precipitation accumulations from ISD AA1-AA4 intervals.

    - Reuses MET-1R `aggregate_precipitation_intervals()` (never sums overlaps, never divides 3h->1h).
    - Only COMPLETE windows (covered == expected, 0 overlap conflicts) qualify for `strict_complete_max_mm`.
    """
    prcp_obs = [
        o
        for o in observations
        if o.variable_id == "precipitation"
        and o.scientific_eligible
        and o.value is not None
        and not o.is_multi_day_accumulation
        and o.observation_interval_start_utc is not None
        and o.observation_interval_end_utc is not None
    ]
    resolutions = tuple(
        sorted(
            {float(o.interval_hours) for o in prcp_obs if o.interval_hours is not None}
        )
    )

    # Candidate window end timestamps from observed interval ends
    end_times = sorted(
        {
            datetime.fromisoformat(o.observation_interval_end_utc).astimezone(UTC)
            for o in prcp_obs
            if o.observation_interval_end_utc is not None
        }
    )

    # Pre-index observations by end timestamp for bounded sliding window lookup
    obs_with_bounds = sorted(
        [
            (
                datetime.fromisoformat(o.observation_interval_start_utc).astimezone(
                    UTC
                ),
                datetime.fromisoformat(o.observation_interval_end_utc).astimezone(UTC),
                o,
            )
            for o in prcp_obs
            if o.observation_interval_start_utc and o.observation_interval_end_utc
        ],
        key=lambda x: x[1],
    )

    results: list[MultiDurationWindowResult] = []
    for dur_h in durations_hours:
        if not prcp_obs or not end_times:
            results.append(
                MultiDurationWindowResult(
                    entity_id=entity_id,
                    duration_hours=dur_h,
                    expected_duration_hours=float(dur_h),
                    covered_duration_hours=0.0,
                    missing_interval_hours=float(dur_h),
                    window_completeness="NOT_AVAILABLE",
                    measurement_resolution_hours=resolutions,
                    note="No eligible sub-daily precipitation intervals available.",
                )
            )
            continue

        # Cannot fabricate shorter duration than minimum observed native interval!
        if resolutions and dur_h < min(resolutions):
            results.append(
                MultiDurationWindowResult(
                    entity_id=entity_id,
                    duration_hours=dur_h,
                    expected_duration_hours=float(dur_h),
                    covered_duration_hours=0.0,
                    missing_interval_hours=float(dur_h),
                    window_completeness="NOT_AVAILABLE",
                    measurement_resolution_hours=resolutions,
                    note=(
                        f"Native minimum observed interval is {min(resolutions):g}h; "
                        f"cannot disaggregate to {dur_h}h without fabricating measurements."
                    ),
                )
            )
            continue

        complete_cnt = 0
        partial_cnt = 0
        overlap_cnt = 0
        best_complete_mm: float | None = None
        best_complete_win: tuple[str, str] | None = None
        best_any_mm: float | None = None
        best_any_cov = 0.0
        best_any_win: tuple[str, str] | None = None

        left = 0
        n_obs = len(obs_with_bounds)
        for we in end_times:
            ws = we - timedelta(hours=dur_h)
            while left < n_obs and obs_with_bounds[left][1] <= ws:
                left += 1
            sub: list[NormalizedStationObservation] = []
            idx = left
            while idx < n_obs and obs_with_bounds[idx][1] <= we:
                if obs_with_bounds[idx][0] >= ws:
                    sub.append(obs_with_bounds[idx][2])
                idx += 1
            if not sub:
                continue
            summ = aggregate_precipitation_intervals(
                sub, window_start_utc=ws, window_end_utc=we
            )
            if summ.status == PrecipitationAggregationStatus.COMPLETE:
                complete_cnt += 1
                if summ.total_mm is not None and (
                    best_complete_mm is None or summ.total_mm > best_complete_mm
                ):
                    best_complete_mm = summ.total_mm
                    best_complete_win = (summ.window_start_utc, summ.window_end_utc)
            elif summ.status == PrecipitationAggregationStatus.CONFLICTING_OVERLAP:
                overlap_cnt += 1
            elif summ.status in {
                PrecipitationAggregationStatus.PARTIAL,
                PrecipitationAggregationStatus.TRACE_ONLY,
            }:
                partial_cnt += 1
                if summ.total_mm is not None and (
                    best_any_mm is None or summ.total_mm > best_any_mm
                ):
                    best_any_mm = summ.total_mm
                    best_any_cov = summ.coverage_hours
                    best_any_win = (summ.window_start_utc, summ.window_end_utc)

        if complete_cnt > 0 and best_complete_win is not None:
            results.append(
                MultiDurationWindowResult(
                    entity_id=entity_id,
                    duration_hours=dur_h,
                    window_start_utc=best_complete_win[0],
                    window_end_utc=best_complete_win[1],
                    expected_duration_hours=float(dur_h),
                    covered_duration_hours=float(dur_h),
                    missing_interval_hours=0.0,
                    overlap_conflicts_count=overlap_cnt,
                    observed_accumulation_mm=best_complete_mm,
                    strict_complete_max_mm=best_complete_mm,
                    complete_windows_evaluated=complete_cnt,
                    partial_windows_evaluated=partial_cnt,
                    window_completeness="COMPLETE",
                    measurement_resolution_hours=resolutions,
                    note=f"Verified from {complete_cnt} complete non-overlapping {dur_h}h windows.",
                )
            )
        elif partial_cnt > 0 and best_any_win is not None:
            results.append(
                MultiDurationWindowResult(
                    entity_id=entity_id,
                    duration_hours=dur_h,
                    window_start_utc=best_any_win[0],
                    window_end_utc=best_any_win[1],
                    expected_duration_hours=float(dur_h),
                    covered_duration_hours=best_any_cov,
                    missing_interval_hours=round(max(0.0, dur_h - best_any_cov), 4),
                    overlap_conflicts_count=overlap_cnt,
                    observed_accumulation_mm=best_any_mm,
                    strict_complete_max_mm=None,
                    complete_windows_evaluated=0,
                    partial_windows_evaluated=partial_cnt,
                    window_completeness="PARTIAL",
                    measurement_resolution_hours=resolutions,
                    note="Partial coverage only; strict_complete_max_mm withheld.",
                )
            )
        else:
            results.append(
                MultiDurationWindowResult(
                    entity_id=entity_id,
                    duration_hours=dur_h,
                    expected_duration_hours=float(dur_h),
                    covered_duration_hours=0.0,
                    missing_interval_hours=float(dur_h),
                    overlap_conflicts_count=overlap_cnt,
                    window_completeness=(
                        "CONFLICTING_OVERLAP" if overlap_cnt > 0 else "NOT_AVAILABLE"
                    ),
                    measurement_resolution_hours=resolutions,
                    note="No complete non-overlapping window supported for this duration.",
                )
            )
    return results


# ---------------------------------------------------------------------------
# Section 19 — Rainfall Episode Research
# ---------------------------------------------------------------------------


class RainfallEpisodeRecord(Contract):
    """Station-level daily rainfall research episode separating total and peak daily accumulation."""

    episode_id: Text
    entity_id: Text
    definition_id: Text
    definition_version: Text
    start_date: date
    end_date: date
    duration_days: Annotated[StrictInt, Field(ge=1)]
    total_precipitation_mm: FiniteFloat
    peak_daily_accumulation_mm: FiniteFloat
    mean_daily_intensity_mm_per_day: FiniteFloat
    start_boundary_status: EpisodeBoundaryStatus
    end_boundary_status: EpisodeBoundaryStatus
    source_dataset_id: Text = "noaa_ghcn_daily"
    source_revision: Text = "noaa-ghcn-daily-s3"
    data_origin: DataOrigin = DataOrigin.DERIVED
    is_synthetic: bool = False
    verified_storm: Literal[False] = False
    official_warning: Literal[False] = False


def detect_daily_rainfall_episodes(
    entity_id: str,
    prcp_by_date: dict[date, float],
    *,
    wet_day_threshold_mm: float = 1.0,
    min_total_mm: float = 25.0,
    min_duration_days: int = 1,
    source_dataset_id: str = "noaa_ghcn_daily",
    source_revision: str = "noaa-ghcn-daily-s3",
    is_synthetic: bool = False,
) -> list[RainfallEpisodeRecord]:
    """Identify consecutive wet-day rainfall research episodes with strict missing-day breaking & censoring."""
    finite_map = {
        d: float(v) for d, v in prcp_by_date.items() if np.isfinite(v) and v >= 0.0
    }
    sorted_dates = sorted(finite_map.keys())
    if not sorted_dates:
        return []
    win_start, win_end = sorted_dates[0], sorted_dates[-1]
    def_id = f"rain_ep_wet{int(wet_day_threshold_mm)}mm_tot{int(min_total_mm)}mm"
    def_ver = f"met5.{def_id}.v1"

    episodes: list[RainfallEpisodeRecord] = []
    run: list[tuple[date, float]] = []

    def _flush() -> None:
        if len(run) < min_duration_days:
            return
        total = sum(v for _, v in run)
        if total < min_total_mm:
            return
        s_d, e_d = run[0][0], run[-1][0]
        peak = max(v for _, v in run)
        prev_n = s_d - timedelta(days=1)
        next_n = e_d + timedelta(days=1)
        sb = (
            EpisodeBoundaryStatus.LEFT_CENSORED
            if prev_n < win_start
            else (
                EpisodeBoundaryStatus.CONFIRMED
                if prev_n in finite_map
                else EpisodeBoundaryStatus.INTERRUPTED_BY_MISSING_OBSERVATION
            )
        )
        eb = (
            EpisodeBoundaryStatus.RIGHT_CENSORED
            if next_n > win_end
            else (
                EpisodeBoundaryStatus.CONFIRMED
                if next_n in finite_map
                else EpisodeBoundaryStatus.INTERRUPTED_BY_MISSING_OBSERVATION
            )
        )
        raw_id = f"{entity_id}|{def_ver}|{source_revision}|{s_d.isoformat()}|{e_d.isoformat()}".encode(
            "utf-8"
        )
        episodes.append(
            RainfallEpisodeRecord(
                episode_id=f"rep_{hashlib.sha256(raw_id).hexdigest()[:16]}",
                entity_id=entity_id,
                definition_id=def_id,
                definition_version=def_ver,
                start_date=s_d,
                end_date=e_d,
                duration_days=len(run),
                total_precipitation_mm=round(total, 4),
                peak_daily_accumulation_mm=round(peak, 4),
                mean_daily_intensity_mm_per_day=round(total / len(run), 4),
                start_boundary_status=sb,
                end_boundary_status=eb,
                source_dataset_id=source_dataset_id,
                source_revision=source_revision,
                is_synthetic=is_synthetic,
            )
        )

    prev_d: date | None = None
    for dt in sorted_dates:
        if prev_d is not None and (dt - prev_d).days != 1:
            _flush()
            run = []
        v = finite_map[dt]
        if v >= wet_day_threshold_mm:
            run.append((dt, v))
        else:
            _flush()
            run = []
        prev_d = dt
    _flush()
    return episodes


# ---------------------------------------------------------------------------
# Section 20–24 — Wind QA, Circular Direction Stats, Thresholds & Irregular Episodes
# ---------------------------------------------------------------------------


def ms_to_kmh(speed_ms: float) -> float:
    return round(float(speed_ms) * 3.6, 4)


def kmh_to_ms(speed_kmh: float) -> float:
    return round(float(speed_kmh) / 3.6, 4)


class WindThresholdDefinition(Contract):
    definition_id: Text
    definition_version: Text
    variable_kind: Literal["SUSTAINED_WIND", "WIND_GUST"]
    threshold_ms: FiniteFloat
    threshold_kmh: FiniteFloat
    comparison_operator: Literal["GE", "GT"] = "GE"
    source_basis: Text
    official_warning_threshold: Literal[False] = False
    beaufort_equated_to_gust: Literal[False] = False
    scientific_limitation: Text


MET5_WIND_DEFINITIONS: tuple[WindThresholdDefinition, ...] = (
    WindThresholdDefinition(
        definition_id="wind_sustained_ge_15ms",
        definition_version="met5.wind_sustained_ge_15ms.v1",
        variable_kind="SUSTAINED_WIND",
        threshold_ms=15.0,
        threshold_kmh=54.0,
        source_basis="Near-gale / strong wind research benchmark (Beaufort 7 approx 13.9-17.1 m/s mean wind)",
        scientific_limitation="ISD averaging period is not guaranteed 10-min WMO standard; irregular reporting can miss peak sustained winds.",
    ),
    WindThresholdDefinition(
        definition_id="wind_sustained_ge_20ms",
        definition_version="met5.wind_sustained_ge_20ms.v1",
        variable_kind="SUSTAINED_WIND",
        threshold_ms=20.0,
        threshold_kmh=72.0,
        source_basis="Gale / severe sustained wind research benchmark (Beaufort 8-9)",
        scientific_limitation="Research definition only; NOT an official MGM storm warning.",
    ),
    WindThresholdDefinition(
        definition_id="wind_sustained_ge_25ms",
        definition_version="met5.wind_sustained_ge_25ms.v1",
        variable_kind="SUSTAINED_WIND",
        threshold_ms=25.0,
        threshold_kmh=90.0,
        source_basis="Storm-force sustained wind research benchmark (Beaufort 10)",
        scientific_limitation="Station exposure/anemometer height metadata is not verified in ISD catalog.",
    ),
    WindThresholdDefinition(
        definition_id="wind_sustained_ge_30ms",
        definition_version="met5.wind_sustained_ge_30ms.v1",
        variable_kind="SUSTAINED_WIND",
        threshold_ms=30.0,
        threshold_kmh=108.0,
        source_basis="Violent storm sustained wind research benchmark (Beaufort 11)",
        scientific_limitation="Requires manual QC verification on extreme synoptic outliers.",
    ),
    WindThresholdDefinition(
        definition_id="wind_gust_ge_15ms",
        definition_version="met5.wind_gust_ge_15ms.v1",
        variable_kind="WIND_GUST",
        threshold_ms=15.0,
        threshold_kmh=54.0,
        source_basis="Moderate wind gust research benchmark (OC1)",
        scientific_limitation="Gust measurement duration is shorter than mean wind; NEVER equated to Beaufort mean-wind scale.",
    ),
    WindThresholdDefinition(
        definition_id="wind_gust_ge_20ms",
        definition_version="met5.wind_gust_ge_20ms.v1",
        variable_kind="WIND_GUST",
        threshold_ms=20.0,
        threshold_kmh=72.0,
        source_basis="Strong wind gust research benchmark (OC1)",
        scientific_limitation="OC1 gust reporting is intermittent across stations; counts are not directly comparable across differing report frequencies.",
    ),
    WindThresholdDefinition(
        definition_id="wind_gust_ge_25ms",
        definition_version="met5.wind_gust_ge_25ms.v1",
        variable_kind="WIND_GUST",
        threshold_ms=25.0,
        threshold_kmh=90.0,
        source_basis="Severe wind gust research benchmark (OC1)",
        scientific_limitation="Not an official MGM storm warning or confirmed damage event.",
    ),
    WindThresholdDefinition(
        definition_id="wind_gust_ge_30ms",
        definition_version="met5.wind_gust_ge_30ms.v1",
        variable_kind="WIND_GUST",
        threshold_ms=30.0,
        threshold_kmh=108.0,
        source_basis="Extreme wind gust research benchmark (OC1)",
        scientific_limitation="Not an official warning; maximum observed gust is a lower bound on true continuous daily maximum.",
    ),
)


class CircularWindDirectionStats(Contract):
    """True circular / U-V vector wind direction statistics separating calm, variable, and unknown."""

    entity_id: Text
    valid_direction_count: Annotated[StrictInt, Field(ge=0)]
    calm_count: Annotated[StrictInt, Field(ge=0)]
    variable_direction_count: Annotated[StrictInt, Field(ge=0)]
    unknown_direction_count: Annotated[StrictInt, Field(ge=0)]
    unit_circular_mean_deg: FiniteFloat | None = None
    resultant_vector_length_r: Annotated[FiniteFloat, Field(ge=0.0, le=1.0)] | None = (
        None
    )
    vector_mean_direction_deg: FiniteFloat | None = None
    vector_mean_speed_ms: FiniteFloat | None = None
    scalar_mean_speed_ms: FiniteFloat | None = None
    sector_8_counts: dict[str, int]
    calm_assigned_fake_north: Literal[False] = False


_SECTORS_8 = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")


def _deg_to_sector8(deg: float) -> str:
    idx = int(((deg % 360.0) + 22.5) // 45.0) % 8
    return _SECTORS_8[idx]


def compute_circular_wind_direction_stats(
    entity_id: str,
    speed_dir_records: list[tuple[float | None, float | None, str | None]],
) -> CircularWindDirectionStats:
    """Compute circular mean direction, resultant length R, and U/V vector vs scalar mean speed.

    Each tuple is `(speed_ms, direction_deg, condition_code)` where `condition_code` may be
    `'CALM'`/`'C'`, `'V'` (variable), or normal. Calm winds are NEVER assigned 0° North.
    """
    calm_cnt = 0
    var_cnt = 0
    unk_cnt = 0
    valid_dirs: list[float] = []
    valid_pairs: list[tuple[float, float]] = []
    sectors = {s: 0 for s in _SECTORS_8}

    for spd, deg, cond in speed_dir_records:
        c = (cond or "").strip().upper()
        if c in {"C", "CALM"} or (spd is not None and spd == 0.0):
            calm_cnt += 1
            continue
        if c == "V":
            var_cnt += 1
            continue
        if deg is None or not math.isfinite(deg) or not (0.0 <= deg <= 360.0):
            unk_cnt += 1
            continue
        norm_deg = deg % 360.0
        valid_dirs.append(norm_deg)
        sectors[_deg_to_sector8(norm_deg)] += 1
        if spd is not None and math.isfinite(spd) and spd > 0.0:
            valid_pairs.append((spd, norm_deg))

    if not valid_dirs:
        return CircularWindDirectionStats(
            entity_id=entity_id,
            valid_direction_count=0,
            calm_count=calm_cnt,
            variable_direction_count=var_cnt,
            unknown_direction_count=unk_cnt,
            sector_8_counts=sectors,
        )

    rads = np.deg2rad(np.asarray(valid_dirs, dtype=np.float64))
    sin_mean = float(np.mean(np.sin(rads)))
    cos_mean = float(np.mean(np.cos(rads)))
    r_len = math.hypot(sin_mean, cos_mean)
    circ_mean_deg = (math.degrees(math.atan2(sin_mean, cos_mean)) + 360.0) % 360.0

    vec_dir_deg: float | None = None
    vec_mag: float | None = None
    scalar_mean: float | None = None
    if valid_pairs:
        spds = np.asarray([p[0] for p in valid_pairs], dtype=np.float64)
        p_rads = np.deg2rad(np.asarray([p[1] for p in valid_pairs], dtype=np.float64))
        # Meteorological convention: u = -speed * sin(dir), v = -speed * cos(dir)
        u_mean = float(np.mean(-spds * np.sin(p_rads)))
        v_mean = float(np.mean(-spds * np.cos(p_rads)))
        vec_mag = round(math.hypot(u_mean, v_mean), 4)
        vec_dir_deg = round(
            (math.degrees(math.atan2(-u_mean, -v_mean)) + 360.0) % 360.0, 2
        )
        scalar_mean = round(float(np.mean(spds)), 4)

    return CircularWindDirectionStats(
        entity_id=entity_id,
        valid_direction_count=len(valid_dirs),
        calm_count=calm_cnt,
        variable_direction_count=var_cnt,
        unknown_direction_count=unk_cnt,
        unit_circular_mean_deg=round(circ_mean_deg, 2),
        resultant_vector_length_r=round(min(1.0, r_len), 4),
        vector_mean_direction_deg=vec_dir_deg,
        vector_mean_speed_ms=vec_mag,
        scalar_mean_speed_ms=scalar_mean,
        sector_8_counts=sectors,
    )


class WindEpisodeContinuityStatus(StrEnum):
    OBSERVED_EXCEEDANCE = "OBSERVED_EXCEEDANCE"
    VERIFIED_CONTINUOUS_INTERVAL = "VERIFIED_CONTINUOUS_INTERVAL"
    IRREGULAR_EXCEEDANCE_SEQUENCE = "IRREGULAR_EXCEEDANCE_SEQUENCE"
    UNKNOWN_DURATION = "UNKNOWN_DURATION"
    MISSING_OBSERVATION_INTERVAL = "MISSING_OBSERVATION_INTERVAL"


class WindStationSummary(Contract):
    """ISD station wind & gust research summary respecting irregular reporting intervals."""

    entity_id: Text
    valid_wind_observations: Annotated[StrictInt, Field(ge=0)]
    valid_gust_observations: Annotated[StrictInt, Field(ge=0)]
    gust_lt_sustained_conflict_count: Annotated[StrictInt, Field(ge=0)]
    max_observed_wind_ms: FiniteFloat | None = None
    max_observed_wind_kmh: FiniteFloat | None = None
    max_observed_gust_ms: FiniteFloat | None = None
    max_observed_gust_kmh: FiniteFloat | None = None
    wind_exceedances_by_threshold: dict[str, int]
    gust_exceedances_by_threshold: dict[str, int]
    irregular_wind_sequences_ge_15ms: Annotated[StrictInt, Field(ge=0)] = 0
    verified_continuous_wind_episodes_ge_15ms: Annotated[StrictInt, Field(ge=0)] = 0
    circular_direction: CircularWindDirectionStats
    irregular_reporting_caveat: Text = (
        "Irregular SYNOP/METAR reporting intervals mean observed maxima are lower bounds; "
        "multi-hour gaps are never treated as continuous severe wind episodes."
    )


def analyze_station_wind_and_gusts(
    entity_id: str,
    observations: list[NormalizedStationObservation],
    *,
    max_continuous_gap_hours: float = 1.5,
) -> WindStationSummary:
    """Analyze ISD sustained wind, gusts, conflicts, circular direction, and irregular exceedance sequences."""
    spd_by_ts: dict[datetime, tuple[float, str | None]] = {}
    dir_by_ts: dict[datetime, tuple[float | None, str | None]] = {}
    gust_by_ts: dict[datetime, float] = {}

    for o in observations:
        if not o.actual_observation_timestamp_utc:
            continue
        ts = datetime.fromisoformat(o.actual_observation_timestamp_utc).astimezone(UTC)
        if (
            o.variable_id == "wind_speed_10m"
            and o.scientific_eligible
            and o.value is not None
        ):
            spd_by_ts[ts] = (float(o.value), o.measurement_condition)
        elif o.variable_id == "wind_direction_10m":
            if o.measurement_condition == "CALM":
                dir_by_ts[ts] = (None, "CALM")
            elif o.scientific_eligible and o.value is not None:
                dir_by_ts[ts] = (float(o.value), o.measurement_condition)
            else:
                dir_by_ts[ts] = (None, o.measurement_condition)
        elif (
            o.variable_id == "wind_gust_10m"
            and o.scientific_eligible
            and o.value is not None
        ):
            gust_by_ts[ts] = float(o.value)

    gust_lt_sustained = 0
    for ts, g_val in gust_by_ts.items():
        if ts in spd_by_ts and g_val < spd_by_ts[ts][0]:
            gust_lt_sustained += 1

    spds = [v for v, _ in spd_by_ts.values()]
    gusts = list(gust_by_ts.values())
    max_w = round(max(spds), 4) if spds else None
    max_g = round(max(gusts), 4) if gusts else None

    wind_exc = {
        f"ge_{th}ms": sum(1 for v in spds if v >= th) for th in (15, 20, 25, 30)
    }
    gust_exc = {
        f"ge_{th}ms": sum(1 for v in gusts if v >= th) for th in (15, 20, 25, 30)
    }

    # Irregular vs verified continuous >=15 m/s sustained wind sequences
    sorted_ts = sorted(spd_by_ts.keys())
    verified_cont = 0
    irregular_seq = 0
    cur_run: list[datetime] = []
    for ts in sorted_ts:
        val, _ = spd_by_ts[ts]
        if val >= 15.0:
            if (
                cur_run
                and (ts - cur_run[-1]).total_seconds() / 3600.0
                <= max_continuous_gap_hours
            ):
                cur_run.append(ts)
            else:
                if len(cur_run) >= 2:
                    verified_cont += 1
                elif len(cur_run) == 1:
                    irregular_seq += 1
                cur_run = [ts]
        else:
            if len(cur_run) >= 2:
                verified_cont += 1
            elif len(cur_run) == 1:
                irregular_seq += 1
            cur_run = []
    if len(cur_run) >= 2:
        verified_cont += 1
    elif len(cur_run) == 1:
        irregular_seq += 1

    # Pair speed and direction by exact timestamp for circular statistics
    all_ts = sorted(set(spd_by_ts.keys()) | set(dir_by_ts.keys()))
    pair_list: list[tuple[float | None, float | None, str | None]] = []
    for ts in all_ts:
        s_val = spd_by_ts[ts][0] if ts in spd_by_ts else None
        s_cond = spd_by_ts[ts][1] if ts in spd_by_ts else None
        d_val = dir_by_ts[ts][0] if ts in dir_by_ts else None
        d_cond = dir_by_ts[ts][1] if ts in dir_by_ts else s_cond
        pair_list.append((s_val, d_val, d_cond))

    circ = compute_circular_wind_direction_stats(entity_id, pair_list)

    return WindStationSummary(
        entity_id=entity_id,
        valid_wind_observations=len(spds),
        valid_gust_observations=len(gusts),
        gust_lt_sustained_conflict_count=gust_lt_sustained,
        max_observed_wind_ms=max_w,
        max_observed_wind_kmh=ms_to_kmh(max_w) if max_w is not None else None,
        max_observed_gust_ms=max_g,
        max_observed_gust_kmh=ms_to_kmh(max_g) if max_g is not None else None,
        wind_exceedances_by_threshold=wind_exc,
        gust_exceedances_by_threshold=gust_exc,
        irregular_wind_sequences_ge_15ms=irregular_seq,
        verified_continuous_wind_episodes_ge_15ms=verified_cont,
        circular_direction=circ,
    )


# ---------------------------------------------------------------------------
# Section 25 — Compound Wind–Rainfall Research Candidates
# ---------------------------------------------------------------------------


class CompoundWindRainfallCandidate(Contract):
    """Exact-overlap compound wind/gust + precipitation candidate (never a verified storm)."""

    candidate_id: Text
    entity_id: Text
    overlap_start_utc: Text
    overlap_end_utc: Text
    overlap_hours: FiniteFloat
    precipitation_mm: FiniteFloat
    precipitation_interval_hours: FiniteFloat
    max_overlapping_wind_ms: FiniteFloat | None = None
    max_overlapping_gust_ms: FiniteFloat | None = None
    temporal_alignment_class: Literal[
        "TRUE_SUBDAILY_INTERVAL_OVERLAP", "DAILY_COOCCURRENCE_ONLY"
    ]
    verified_storm: Literal[False] = False
    official_warning: Literal[False] = False
    scientific_note: Text = "Compound observation candidate only; daily co-occurrence is not simultaneous convective storm proof."


def detect_compound_wind_rainfall_candidates(
    entity_id: str,
    observations: list[NormalizedStationObservation],
    *,
    min_precip_mm: float = 10.0,
    min_wind_or_gust_ms: float = 15.0,
) -> list[CompoundWindRainfallCandidate]:
    """Match precipitation intervals with overlapping wind/gust observations at the same station."""
    prcp_intervals = [
        o
        for o in observations
        if o.variable_id == "precipitation"
        and o.scientific_eligible
        and o.value is not None
        and o.value >= min_precip_mm
        and o.observation_interval_start_utc is not None
        and o.observation_interval_end_utc is not None
    ]
    wind_pts: list[tuple[datetime, float]] = []
    gust_pts: list[tuple[datetime, float]] = []
    for o in observations:
        if (
            not o.scientific_eligible
            or o.value is None
            or not o.actual_observation_timestamp_utc
        ):
            continue
        ts = datetime.fromisoformat(o.actual_observation_timestamp_utc).astimezone(UTC)
        if o.variable_id == "wind_speed_10m":
            wind_pts.append((ts, float(o.value)))
        elif o.variable_id == "wind_gust_10m":
            gust_pts.append((ts, float(o.value)))

    candidates: list[CompoundWindRainfallCandidate] = []
    for po in prcp_intervals:
        assert po.observation_interval_start_utc is not None
        assert po.observation_interval_end_utc is not None
        assert po.value is not None
        ws = datetime.fromisoformat(po.observation_interval_start_utc).astimezone(UTC)
        we = datetime.fromisoformat(po.observation_interval_end_utc).astimezone(UTC)
        dur_h = round((we - ws).total_seconds() / 3600.0, 4)

        ov_w = [v for ts, v in wind_pts if ws <= ts <= we]
        ov_g = [v for ts, v in gust_pts if ws <= ts <= we]
        max_w = max(ov_w) if ov_w else None
        max_g = max(ov_g) if ov_g else None

        if (max_w is not None and max_w >= min_wind_or_gust_ms) or (
            max_g is not None and max_g >= min_wind_or_gust_ms
        ):
            raw_id = f"{entity_id}|{ws.isoformat()}|{we.isoformat()}|{po.value}".encode(
                "utf-8"
            )
            candidates.append(
                CompoundWindRainfallCandidate(
                    candidate_id=f"cwr_{hashlib.sha256(raw_id).hexdigest()[:14]}",
                    entity_id=entity_id,
                    overlap_start_utc=ws.isoformat(),
                    overlap_end_utc=we.isoformat(),
                    overlap_hours=dur_h,
                    precipitation_mm=round(float(po.value), 4),
                    precipitation_interval_hours=dur_h,
                    max_overlapping_wind_ms=round(max_w, 4)
                    if max_w is not None
                    else None,
                    max_overlapping_gust_ms=round(max_g, 4)
                    if max_g is not None
                    else None,
                    temporal_alignment_class=(
                        "TRUE_SUBDAILY_INTERVAL_OVERLAP"
                        if dur_h < 24.0
                        else "DAILY_COOCCURRENCE_ONLY"
                    ),
                )
            )
    return candidates


# ---------------------------------------------------------------------------
# Section 26 — Extreme Value Theory (GEV / GPD) Adequacy Gate
# ---------------------------------------------------------------------------


class ExtremeValueReadinessRecord(Contract):
    """GEV/GPD adequacy assessment — blocks return-level estimation when data is inadequate."""

    entity_id: Text
    variable_id: Text
    method: Literal["GEV_BLOCK_MAXIMA", "GPD_PEAKS_OVER_THRESHOLD"]
    complete_eligible_years: Annotated[StrictInt, Field(ge=0)]
    min_years_required: Annotated[StrictInt, Field(ge=1)]
    declustered_exceedance_count: Annotated[StrictInt, Field(ge=0)] = 0
    homogenization_applied: bool = False
    readiness_status: Literal[
        "ADEQUATE_SYNTHETIC_ONLY", "INSUFFICIENT_DATA", "NOT_VALIDATED"
    ]
    return_levels_computed: bool = False
    blocking_reasons: tuple[Text, ...]
    is_synthetic_fixture: bool = False


def evaluate_extreme_value_readiness(
    entity_id: str,
    variable_id: str,
    *,
    method: Literal["GEV_BLOCK_MAXIMA", "GPD_PEAKS_OVER_THRESHOLD"],
    complete_eligible_years: int,
    declustered_exceedance_count: int = 0,
    homogenization_applied: bool = False,
    min_years_required: int = 24,
    min_exceedances_required: int = 30,
    is_synthetic_fixture: bool = False,
) -> ExtremeValueReadinessRecord:
    """Strictly enforce EVT adequacy gates so 10/50/100-year return levels are never fabricated."""
    reasons: list[str] = []
    if complete_eligible_years < min_years_required:
        reasons.append(
            f"Only {complete_eligible_years} complete eligible years (< {min_years_required} required)"
        )
    if (
        method == "GPD_PEAKS_OVER_THRESHOLD"
        and declustered_exceedance_count < min_exceedances_required
    ):
        reasons.append(
            f"Only {declustered_exceedance_count} declustered exceedances (< {min_exceedances_required} required)"
        )
    if not homogenization_applied and not is_synthetic_fixture:
        reasons.append("Station homogenization and relocation history not verified")

    if reasons:
        status: Literal[
            "ADEQUATE_SYNTHETIC_ONLY", "INSUFFICIENT_DATA", "NOT_VALIDATED"
        ] = (
            "INSUFFICIENT_DATA"
            if complete_eligible_years < min_years_required
            else "NOT_VALIDATED"
        )
    else:
        status = "ADEQUATE_SYNTHETIC_ONLY" if is_synthetic_fixture else "NOT_VALIDATED"

    return ExtremeValueReadinessRecord(
        entity_id=entity_id,
        variable_id=variable_id,
        method=method,
        complete_eligible_years=complete_eligible_years,
        min_years_required=min_years_required,
        declustered_exceedance_count=declustered_exceedance_count,
        homogenization_applied=homogenization_applied,
        readiness_status=status,
        return_levels_computed=False,
        blocking_reasons=tuple(reasons),
        is_synthetic_fixture=is_synthetic_fixture,
    )


# ---------------------------------------------------------------------------
# Section 29 — Cross-Hazard Handoff Contracts (Flood, Landslide, Wildfire)
# ---------------------------------------------------------------------------


class Met5CrossHazardHandoff(Contract):
    target_domain: Literal["FLOOD", "LANDSLIDE", "WILDFIRE"]
    provided_meteorological_inputs: tuple[Text, ...]
    required_domain_inputs_not_in_met5: tuple[Text, ...]
    direct_physical_impact_claim: Literal[False] = False
    scientific_boundary_note: Text


MET5_CROSS_HAZARD_HANDOFFS: tuple[Met5CrossHazardHandoff, ...] = (
    Met5CrossHazardHandoff(
        target_domain="FLOOD",
        provided_meteorological_inputs=(
            "daily_precipitation_extreme_rx1day",
            "multi_day_accumulation_rx5day_48h_72h",
            "supported_short_duration_rainfall_windows",
            "coverage_and_missingness_uncertainty",
        ),
        required_domain_inputs_not_in_met5=(
            "basin_hydrological_routing",
            "soil_saturation_and_runoff_curve",
            "hydraulic_channel_geometry",
        ),
        scientific_boundary_note="Heavy rainfall indices do NOT directly equal physical flood depth or inundation extent.",
    ),
    Met5CrossHazardHandoff(
        target_domain="LANDSLIDE",
        provided_meteorological_inputs=(
            "antecedent_rainfall_multi_day_windows",
            "rainfall_episode_total_and_peak_intensity",
            "strict_temporal_cutoff_provenance",
        ),
        required_domain_inputs_not_in_met5=(
            "slope_lithology_and_geotechnical_conditioning",
            "pore_water_pressure_measurements",
            "verified_landslide_inventory",
        ),
        scientific_boundary_note="Rainfall episodes provide meteorological trigger context only; NOT landslide occurrence probability.",
    ),
    Met5CrossHazardHandoff(
        target_domain="WILDFIRE",
        provided_meteorological_inputs=(
            "sustained_wind_speed_10m",
            "wind_gust_10m_oc1",
            "circular_wind_direction_and_rose",
            "meteorological_station_coverage_metadata",
        ),
        required_domain_inputs_not_in_met5=(
            "fuel_moisture_and_ndvi_load",
            "ignition_source_and_terrain_aspect",
            "verified_fire_spread_simulation",
        ),
        scientific_boundary_note="Wind observations are NOT validated fire-spread predictions.",
    ),
)
