"""MET-4 / MET-4R Temperature Extremes, Heatwave, Cold-Wave, Frost/Ice Day, Tropical Night,
Compound Day/Night Heat, and EHF/Heat-Stress Feasibility Research Engine.

Scientific guardrails (MET-4R hardened):
- Strict input integrity: rejects conflicting duplicate dates, source revision conflicts,
  mixed entity identities, invalid QC records, and unsorted inputs without silent overwrite.
- Explicit 7-state day classification separating missing observation from missing baseline threshold.
- Explicit 5-state episode boundary censoring (`CONFIRMED`, `LEFT_CENSORED`, `RIGHT_CENSORED`,
  `INTERRUPTED_BY_MISSING_OBSERVATION`, `INTERRUPTED_BY_MISSING_THRESHOLD`).
- Frost/Ice/Tropical Night aligns strictly with MET-3R completeness (`<=15` missing days/yr AND `<=3`/mo):
  strict annual results are `None` when incomplete, with `raw_exploratory_*` kept separately.
- Compound day/night heat enforces Tmax >= Tmin physical consistency, matching definition duration,
  separate daytime & nighttime exceedances, and proper ERA5 vs GHCN provenance defaults.
- Deterministic composite `episode_id` incorporates entity, definition/version, source/revision,
  threshold version, cross-year policy, dates, and run identity.
- Official warnings, health/mortality claims, and crop damage claims are ALWAYS False.
"""

from __future__ import annotations

import calendar
from datetime import date, timedelta
from enum import StrEnum
import hashlib
from typing import Annotated, Literal

import numpy as np
from pydantic import Field, FiniteFloat, StrictInt

from afet360_api.meteorology.climatology_engine import (
    BASELINE_END_DATE,
    BASELINE_START_DATE,
    DEFAULT_LEAP_DAY_METHOD_VERSION,
    ETCCDI_QUANTILE_METHOD,
    IndexCompletenessStatus,
    _annual_completeness_metrics,
    _date_to_doy365,
)
from afet360_api.science.common import Contract, DataOrigin, Text

DEFAULT_THRESHOLD_VERSION = (
    f"1991_2020_{ETCCDI_QUANTILE_METHOD}_{DEFAULT_LEAP_DAY_METHOD_VERSION}"
)


class TemperatureHazardConcept(StrEnum):
    ABSOLUTE_TEMPERATURE_EXTREME = "ABSOLUTE_TEMPERATURE_EXTREME"
    PERCENTILE_TEMPERATURE_EXTREME = "PERCENTILE_TEMPERATURE_EXTREME"
    WARM_SPELL = "WARM_SPELL"
    COLD_SPELL = "COLD_SPELL"
    HEATWAVE_RESEARCH_EPISODE = "HEATWAVE_RESEARCH_EPISODE"
    COLD_WAVE_RESEARCH_EPISODE = "COLD_WAVE_RESEARCH_EPISODE"
    TROPICAL_NIGHT = "TROPICAL_NIGHT"
    FROST_DAY = "FROST_DAY"
    ICE_DAY = "ICE_DAY"
    COMPOUND_DAY_NIGHT_HEAT = "COMPOUND_DAY_NIGHT_HEAT"
    OBSERVED_TEMPERATURE = "OBSERVED_TEMPERATURE"
    DERIVED_METEOROLOGICAL_EPISODE = "DERIVED_METEOROLOGICAL_EPISODE"
    OFFICIAL_WARNING = "OFFICIAL_WARNING"


class EpisodeDayStatus(StrEnum):
    VALID_EXCEEDANCE = "VALID_EXCEEDANCE"
    VALID_NON_EXCEEDANCE = "VALID_NON_EXCEEDANCE"
    MISSING_OBSERVATION = "MISSING_OBSERVATION"
    MISSING_THRESHOLD = "MISSING_THRESHOLD"
    INSUFFICIENT_BASELINE_SUPPORT = "INSUFFICIENT_BASELINE_SUPPORT"
    OUTSIDE_EVALUATION_PERIOD = "OUTSIDE_EVALUATION_PERIOD"
    INVALID_SOURCE_QC = "INVALID_SOURCE_QC"


class EpisodeBoundaryStatus(StrEnum):
    CONFIRMED = "CONFIRMED"
    LEFT_CENSORED = "LEFT_CENSORED"
    RIGHT_CENSORED = "RIGHT_CENSORED"
    INTERRUPTED_BY_MISSING_OBSERVATION = "INTERRUPTED_BY_MISSING_OBSERVATION"
    INTERRUPTED_BY_MISSING_THRESHOLD = "INTERRUPTED_BY_MISSING_THRESHOLD"


class TemperatureConceptEntry(Contract):
    concept_id: TemperatureHazardConcept
    label_en: Text
    label_tr: Text
    is_observed_measurement: bool
    is_derived_episode: bool
    is_official_warning: bool
    scientific_boundary_note: Text


MET4_CONCEPT_REGISTRY: tuple[TemperatureConceptEntry, ...] = (
    TemperatureConceptEntry(
        concept_id=TemperatureHazardConcept.ABSOLUTE_TEMPERATURE_EXTREME,
        label_en="Absolute Temperature Extreme",
        label_tr="Mutlak Sıcaklık Ekstremi",
        is_observed_measurement=False,
        is_derived_episode=False,
        is_official_warning=False,
        scientific_boundary_note="Single-day or period absolute extremum (TXx, TNn); not a multi-day episode.",
    ),
    TemperatureConceptEntry(
        concept_id=TemperatureHazardConcept.PERCENTILE_TEMPERATURE_EXTREME,
        label_en="Percentile Temperature Extreme",
        label_tr="Yüzdelik Sıcaklık Ekstremi",
        is_observed_measurement=False,
        is_derived_episode=False,
        is_official_warning=False,
        scientific_boundary_note="Relative exceedance of local 1991-2020 calendar-day threshold (TX90p, TN90p, TN10p).",
    ),
    TemperatureConceptEntry(
        concept_id=TemperatureHazardConcept.WARM_SPELL,
        label_en="Warm Spell (WSDI)",
        label_tr="Sıcak Dönem (WSDI)",
        is_observed_measurement=False,
        is_derived_episode=True,
        is_official_warning=False,
        scientific_boundary_note="Year-bounded annual day count (>=6 consecutive TX > TX90p); WSDI days != physical disaster count.",
    ),
    TemperatureConceptEntry(
        concept_id=TemperatureHazardConcept.COLD_SPELL,
        label_en="Cold Spell (CSDI)",
        label_tr="Soğuk Dönem (CSDI)",
        is_observed_measurement=False,
        is_derived_episode=True,
        is_official_warning=False,
        scientific_boundary_note="Year-bounded annual day count (>=6 consecutive TN < TN10p); distinct from cross-year cold waves.",
    ),
    TemperatureConceptEntry(
        concept_id=TemperatureHazardConcept.HEATWAVE_RESEARCH_EPISODE,
        label_en="Heatwave Research Episode",
        label_tr="Sıcak Hava Dalgası Araştırma Epizodu",
        is_observed_measurement=False,
        is_derived_episode=True,
        is_official_warning=False,
        scientific_boundary_note="Multi-day threshold exceedance research episode (3/5/6-day definitions may overlap); not an official MGM warning.",
    ),
    TemperatureConceptEntry(
        concept_id=TemperatureHazardConcept.COLD_WAVE_RESEARCH_EPISODE,
        label_en="Cold-Wave Research Episode",
        label_tr="Soğuk Hava Dalgası Araştırma Epizodu",
        is_observed_measurement=False,
        is_derived_episode=True,
        is_official_warning=False,
        scientific_boundary_note="Multi-day cold deficit research episode supporting cross-year continuity; not an official warning.",
    ),
    TemperatureConceptEntry(
        concept_id=TemperatureHazardConcept.TROPICAL_NIGHT,
        label_en="Tropical Night (TR)",
        label_tr="Tropikal Gece (TR)",
        is_observed_measurement=False,
        is_derived_episode=False,
        is_official_warning=False,
        scientific_boundary_note="Strict inequality TN > 20.0 degC; not a direct health morbidity or mortality indicator.",
    ),
    TemperatureConceptEntry(
        concept_id=TemperatureHazardConcept.FROST_DAY,
        label_en="Frost Day (FD)",
        label_tr="Don Günü (FD)",
        is_observed_measurement=False,
        is_derived_episode=False,
        is_official_warning=False,
        scientific_boundary_note="2m air temperature TN < 0.0 degC; does not directly equal plant-surface frost or crop damage.",
    ),
    TemperatureConceptEntry(
        concept_id=TemperatureHazardConcept.ICE_DAY,
        label_en="Ice Day (ID)",
        label_tr="Buz Günü (ID)",
        is_observed_measurement=False,
        is_derived_episode=False,
        is_official_warning=False,
        scientific_boundary_note="2m air temperature TX < 0.0 degC; elevation-sensitive.",
    ),
    TemperatureConceptEntry(
        concept_id=TemperatureHazardConcept.COMPOUND_DAY_NIGHT_HEAT,
        label_en="Compound Day/Night Heat",
        label_tr="Bileşik Gündüz-Gece Sıcaklığı",
        is_observed_measurement=False,
        is_derived_episode=True,
        is_official_warning=False,
        scientific_boundary_note="Same-date simultaneous daytime TX exceedance and nighttime TN exceedance; observing-day uncertainty retained.",
    ),
    TemperatureConceptEntry(
        concept_id=TemperatureHazardConcept.OBSERVED_TEMPERATURE,
        label_en="Observed 2m Air Temperature",
        label_tr="Gözlenen 2 m Hava Sıcaklığı",
        is_observed_measurement=True,
        is_derived_episode=False,
        is_official_warning=False,
        scientific_boundary_note="Raw quality-controlled station Tmax/Tmin measurement.",
    ),
    TemperatureConceptEntry(
        concept_id=TemperatureHazardConcept.DERIVED_METEOROLOGICAL_EPISODE,
        label_en="Derived Meteorological Episode",
        label_tr="Türetilmiş Meteorolojik Epizot",
        is_observed_measurement=False,
        is_derived_episode=True,
        is_official_warning=False,
        scientific_boundary_note="Algorithmic episode derived from observations and explicit definition version.",
    ),
    TemperatureConceptEntry(
        concept_id=TemperatureHazardConcept.OFFICIAL_WARNING,
        label_en="Official Meteorological Warning",
        label_tr="Resmî Meteorolojik Uyarı",
        is_observed_measurement=False,
        is_derived_episode=False,
        is_official_warning=True,
        scientific_boundary_note="Issued solely by competent national authority (MGM); AFET360 NEVER issues official warnings.",
    ),
)


class TemperatureEpisodeDefinition(Contract):
    """Formal research definition for heatwave, cold-wave, or compound-heat episodes."""

    definition_id: Text
    definition_version: Text
    hazard_type: Literal["HEATWAVE", "COLD_WAVE", "COMPOUND_HEAT"]
    concept_id: TemperatureHazardConcept
    threshold_type: Literal[
        "CALENDAR_DAY_PERCENTILE",
        "ABSOLUTE_FIXED",
        "COMPOUND_PERCENTILE",
        "COMPOUND_MIXED",
    ]
    input_variables: tuple[Text, ...]
    min_duration_days: Annotated[StrictInt, Field(ge=1, le=30)]
    percentile_value: FiniteFloat | None = None
    absolute_threshold_c: FiniteFloat | None = None
    inequality: Literal["GT", "GE", "LT", "LE"]
    baseline_period: Literal["1991-2020", "NONE_ABSOLUTE"]
    cross_year_policy: Literal[
        "ALLOW_CROSS_YEAR_ASSIGN_START_YEAR", "SPLIT_AT_CALENDAR_YEAR"
    ]
    missing_day_policy: Literal["BREAK_EPISODE_NEVER_IMPUTE"] = (
        "BREAK_EPISODE_NEVER_IMPUTE"
    )
    quantile_method: Text = ETCCDI_QUANTILE_METHOD
    leap_day_method_version: Text = DEFAULT_LEAP_DAY_METHOD_VERSION
    official_warning: Literal[False] = False
    description_en: Text
    scientific_limitation: Text


MET4_EPISODE_DEFINITIONS: tuple[TemperatureEpisodeDefinition, ...] = (
    TemperatureEpisodeDefinition(
        definition_id="hw_tx90p_3d",
        definition_version="met4.hw_tx90p_3d.v1",
        hazard_type="HEATWAVE",
        concept_id=TemperatureHazardConcept.HEATWAVE_RESEARCH_EPISODE,
        threshold_type="CALENDAR_DAY_PERCENTILE",
        input_variables=("daily_tmax",),
        min_duration_days=3,
        percentile_value=90.0,
        inequality="GT",
        baseline_period="1991-2020",
        cross_year_policy="ALLOW_CROSS_YEAR_ASSIGN_START_YEAR",
        description_en=">=3 consecutive days with TX > local 1991-2020 calendar-day 90th percentile (R8).",
        scientific_limitation="Research definition sensitive to baseline completeness (>=24/30 distinct years); overlaps 5d/6d definitions; not an official warning.",
    ),
    TemperatureEpisodeDefinition(
        definition_id="hw_tx90p_5d",
        definition_version="met4.hw_tx90p_5d.v1",
        hazard_type="HEATWAVE",
        concept_id=TemperatureHazardConcept.HEATWAVE_RESEARCH_EPISODE,
        threshold_type="CALENDAR_DAY_PERCENTILE",
        input_variables=("daily_tmax",),
        min_duration_days=5,
        percentile_value=90.0,
        inequality="GT",
        baseline_period="1991-2020",
        cross_year_policy="ALLOW_CROSS_YEAR_ASSIGN_START_YEAR",
        description_en=">=5 consecutive days with TX > local 1991-2020 calendar-day 90th percentile (R8).",
        scientific_limitation="Research definition; missing days strictly break continuity; overlaps 3d/6d definitions.",
    ),
    TemperatureEpisodeDefinition(
        definition_id="hw_tx90p_6d",
        definition_version="met4.hw_tx90p_6d.v1",
        hazard_type="HEATWAVE",
        concept_id=TemperatureHazardConcept.HEATWAVE_RESEARCH_EPISODE,
        threshold_type="CALENDAR_DAY_PERCENTILE",
        input_variables=("daily_tmax",),
        min_duration_days=6,
        percentile_value=90.0,
        inequality="GT",
        baseline_period="1991-2020",
        cross_year_policy="ALLOW_CROSS_YEAR_ASSIGN_START_YEAR",
        description_en=">=6 consecutive days with TX > local 1991-2020 calendar-day 90th percentile (WSDI-aligned duration).",
        scientific_limitation="Distinct from year-bounded WSDI day count; not a confirmed health disaster.",
    ),
    TemperatureEpisodeDefinition(
        definition_id="hw_abs35c_3d",
        definition_version="met4.hw_abs35c_3d.v1",
        hazard_type="HEATWAVE",
        concept_id=TemperatureHazardConcept.HEATWAVE_RESEARCH_EPISODE,
        threshold_type="ABSOLUTE_FIXED",
        input_variables=("daily_tmax",),
        min_duration_days=3,
        absolute_threshold_c=35.0,
        inequality="GE",
        baseline_period="NONE_ABSOLUTE",
        cross_year_policy="ALLOW_CROSS_YEAR_ASSIGN_START_YEAR",
        description_en=">=3 consecutive days with TX >= 35.0 degC (fixed absolute threshold comparison).",
        scientific_limitation="Fixed 35 degC threshold ignores regional climate acclimatization across Türkiye.",
    ),
    TemperatureEpisodeDefinition(
        definition_id="cw_tn10p_3d",
        definition_version="met4.cw_tn10p_3d.v1",
        hazard_type="COLD_WAVE",
        concept_id=TemperatureHazardConcept.COLD_WAVE_RESEARCH_EPISODE,
        threshold_type="CALENDAR_DAY_PERCENTILE",
        input_variables=("daily_tmin",),
        min_duration_days=3,
        percentile_value=10.0,
        inequality="LT",
        baseline_period="1991-2020",
        cross_year_policy="ALLOW_CROSS_YEAR_ASSIGN_START_YEAR",
        description_en=">=3 consecutive days with TN < local 1991-2020 calendar-day 10th percentile (R8).",
        scientific_limitation="Cross-year winter episodes are preserved intact, distinct from year-bounded CSDI.",
    ),
    TemperatureEpisodeDefinition(
        definition_id="cw_tn10p_5d",
        definition_version="met4.cw_tn10p_5d.v1",
        hazard_type="COLD_WAVE",
        concept_id=TemperatureHazardConcept.COLD_WAVE_RESEARCH_EPISODE,
        threshold_type="CALENDAR_DAY_PERCENTILE",
        input_variables=("daily_tmin",),
        min_duration_days=5,
        percentile_value=10.0,
        inequality="LT",
        baseline_period="1991-2020",
        cross_year_policy="ALLOW_CROSS_YEAR_ASSIGN_START_YEAR",
        description_en=">=5 consecutive days with TN < local 1991-2020 calendar-day 10th percentile (R8).",
        scientific_limitation="Cross-year continuity preserved; missing days break spells.",
    ),
    TemperatureEpisodeDefinition(
        definition_id="cw_tn10p_6d",
        definition_version="met4.cw_tn10p_6d.v1",
        hazard_type="COLD_WAVE",
        concept_id=TemperatureHazardConcept.COLD_WAVE_RESEARCH_EPISODE,
        threshold_type="CALENDAR_DAY_PERCENTILE",
        input_variables=("daily_tmin",),
        min_duration_days=6,
        percentile_value=10.0,
        inequality="LT",
        baseline_period="1991-2020",
        cross_year_policy="ALLOW_CROSS_YEAR_ASSIGN_START_YEAR",
        description_en=">=6 consecutive days with TN < local 1991-2020 calendar-day 10th percentile (CSDI-aligned duration).",
        scientific_limitation="Distinct from year-bounded CSDI day count; not an official MGM cold-wave warning.",
    ),
    TemperatureEpisodeDefinition(
        definition_id="cw_abs0c_3d",
        definition_version="met4.cw_abs0c_3d.v1",
        hazard_type="COLD_WAVE",
        concept_id=TemperatureHazardConcept.COLD_WAVE_RESEARCH_EPISODE,
        threshold_type="ABSOLUTE_FIXED",
        input_variables=("daily_tmin",),
        min_duration_days=3,
        absolute_threshold_c=0.0,
        inequality="LT",
        baseline_period="NONE_ABSOLUTE",
        cross_year_policy="ALLOW_CROSS_YEAR_ASSIGN_START_YEAR",
        description_en=">=3 consecutive frost days with TN < 0.0 degC (fixed absolute threshold comparison).",
        scientific_limitation="2m air temperature below 0 degC does not directly measure plant-surface frost damage.",
    ),
    TemperatureEpisodeDefinition(
        definition_id="compound_tx90p_tn90p_3d",
        definition_version="met4.compound_tx90p_tn90p_3d.v1",
        hazard_type="COMPOUND_HEAT",
        concept_id=TemperatureHazardConcept.COMPOUND_DAY_NIGHT_HEAT,
        threshold_type="COMPOUND_PERCENTILE",
        input_variables=("daily_tmax", "daily_tmin"),
        min_duration_days=3,
        percentile_value=90.0,
        inequality="GT",
        baseline_period="1991-2020",
        cross_year_policy="ALLOW_CROSS_YEAR_ASSIGN_START_YEAR",
        description_en=">=3 consecutive same-date days with BOTH TX > TX90p AND TN > TN90p (Tmax >= Tmin).",
        scientific_limitation="Requires identical Tmax/Tmin dates and physical consistency; GHCN local observing-day uncertainty applies; not a health/mortality forecast.",
    ),
    TemperatureEpisodeDefinition(
        definition_id="compound_tx90p_tr20_3d",
        definition_version="met4.compound_tx90p_tr20_3d.v1",
        hazard_type="COMPOUND_HEAT",
        concept_id=TemperatureHazardConcept.COMPOUND_DAY_NIGHT_HEAT,
        threshold_type="COMPOUND_MIXED",
        input_variables=("daily_tmax", "daily_tmin"),
        min_duration_days=3,
        percentile_value=90.0,
        absolute_threshold_c=20.0,
        inequality="GT",
        baseline_period="1991-2020",
        cross_year_policy="ALLOW_CROSS_YEAR_ASSIGN_START_YEAR",
        description_en=">=3 consecutive same-date days with TX > TX90p AND TN > 20.0 degC (tropical night, Tmax >= Tmin).",
        scientific_limitation="Requires matched Tmax/Tmin dates; not a health risk or mortality metric.",
    ),
)


def _default_provenance_for_entity(
    entity_type: Literal["STATION", "ERA5_NATIVE_CELL"],
    source_dataset_id: str | None,
    source_revision: str | None,
) -> tuple[str, str]:
    """Prevent NOAA GHCN defaults from leaking onto ERA5 native grid entities."""
    if entity_type == "ERA5_NATIVE_CELL":
        return (
            source_dataset_id or "derived-era5-single-levels-daily-statistics",
            source_revision or "cds-era5-daily-10.24381/cds.4991cf48",
        )
    return (
        source_dataset_id or "noaa_ghcn_daily",
        source_revision or "noaa-ghcn-daily-s3",
    )


class SeriesIntegrityReport(Contract):
    """Input reconciliation summary for MET-4R temperature series before episode detection."""

    entity_id: Text
    total_input_rows: Annotated[StrictInt, Field(ge=0)]
    unique_valid_days: Annotated[StrictInt, Field(ge=0)]
    exact_duplicate_days: Annotated[StrictInt, Field(ge=0)]
    missing_value_days: Annotated[StrictInt, Field(ge=0)]
    outside_evaluation_days: Annotated[StrictInt, Field(ge=0)]


def validate_temperature_series_for_episodes(
    entity_id: str,
    dates: list[date],
    values: np.ndarray,
    *,
    entity_ids: list[str] | None = None,
    source_revisions: list[str] | None = None,
    qc_eligible_mask: list[bool] | None = None,
    require_sorted: bool = True,
    evaluation_start: date | None = None,
    evaluation_end: date | None = None,
) -> tuple[dict[date, float], SeriesIntegrityReport]:
    """Strictly validate temperature input series without silently overwriting conflicting duplicates."""
    if len(dates) != len(values):
        raise ValueError("dates and values length mismatch")
    if entity_ids is not None:
        if len(entity_ids) != len(dates):
            raise ValueError("entity_ids length mismatch")
        uniq_ent = {e for e in entity_ids if e}
        if len(uniq_ent) > 1:
            raise ValueError(
                f"Mixed entity identities in temperature series: {sorted(uniq_ent)}"
            )
    if source_revisions is not None:
        if len(source_revisions) != len(dates):
            raise ValueError("source_revisions length mismatch")
        uniq_rev = {r for r in source_revisions if r}
        if len(uniq_rev) > 1:
            raise ValueError(
                f"Source revision conflict in temperature series: {sorted(uniq_rev)}"
            )
    if qc_eligible_mask is not None:
        if len(qc_eligible_mask) != len(dates):
            raise ValueError("qc_eligible_mask length mismatch")
        invalid_qc = sum(1 for ok in qc_eligible_mask if not ok)
        if invalid_qc > 0:
            raise ValueError(
                f"Invalid source QC observations ({invalid_qc}) cannot enter episode detection"
            )
    if require_sorted and any(dates[i] > dates[i + 1] for i in range(len(dates) - 1)):
        raise ValueError(
            "Unsorted dates detected in temperature series; chronological order is required"
        )

    val_by_date: dict[date, float] = {}
    exact_dups = 0
    missing_vals = 0
    outside_eval = 0

    for dt, raw_v in zip(dates, values, strict=True):
        if evaluation_start is not None and dt < evaluation_start:
            outside_eval += 1
            continue
        if evaluation_end is not None and dt > evaluation_end:
            outside_eval += 1
            continue
        if not np.isfinite(raw_v):
            missing_vals += 1
            continue
        v = float(raw_v)
        if dt in val_by_date:
            prev = val_by_date[dt]
            if abs(prev - v) < 1e-6:
                exact_dups += 1
                continue
            raise ValueError(
                f"Conflicting duplicate date {dt} for {entity_id}: {prev} vs {v} (silent overwrite forbidden)"
            )
        val_by_date[dt] = v

    return (
        val_by_date,
        SeriesIntegrityReport(
            entity_id=entity_id,
            total_input_rows=len(dates),
            unique_valid_days=len(val_by_date),
            exact_duplicate_days=exact_dups,
            missing_value_days=missing_vals,
            outside_evaluation_days=outside_eval,
        ),
    )


class TemperatureEpisodeRecord(Contract):
    """Single detected heatwave, cold-wave, or compound day/night heat research episode."""

    episode_id: Text
    entity_id: Text
    entity_type: Literal["STATION", "ERA5_NATIVE_CELL"]
    hazard_type: Literal["HEATWAVE", "COLD_WAVE", "COMPOUND_HEAT"]
    definition_id: Text
    definition_version: Text
    threshold_version: Text = DEFAULT_THRESHOLD_VERSION
    cross_year_policy: Text = "ALLOW_CROSS_YEAR_ASSIGN_START_YEAR"
    analysis_run_id: Text = "canonical"
    start_date: date
    end_date: date
    assigned_year: Annotated[StrictInt, Field(ge=1900, le=2100)]
    duration_days: Annotated[StrictInt, Field(ge=1)]
    crosses_calendar_year: bool
    peak_temperature_c: FiniteFloat
    mean_temperature_c: FiniteFloat
    max_threshold_exceedance_c: FiniteFloat
    cumulative_exceedance_c: FiniteFloat
    secondary_peak_tmin_c: FiniteFloat | None = None
    secondary_mean_tmin_c: FiniteFloat | None = None
    secondary_max_exceedance_c: FiniteFloat | None = None
    secondary_cumulative_exceedance_c: FiniteFloat | None = None
    baseline_period: Literal["1991-2020", "NONE_ABSOLUTE"]
    baseline_support_min_years: Annotated[StrictInt, Field(ge=0, le=30)] = 0
    missing_days_adjacent_before: Annotated[StrictInt, Field(ge=0)] = 0
    missing_days_adjacent_after: Annotated[StrictInt, Field(ge=0)] = 0
    start_boundary_status: EpisodeBoundaryStatus = EpisodeBoundaryStatus.CONFIRMED
    end_boundary_status: EpisodeBoundaryStatus = EpisodeBoundaryStatus.CONFIRMED
    continuity_unverified_by_missing_neighbor: bool = False
    observation_day_alignment_note: Text = "GHCN local observing day (no verified UTC timestamp); missing days strictly break episodes."
    source_dataset_id: Text = "noaa_ghcn_daily"
    source_revision: Text = "noaa-ghcn-daily-s3"
    data_origin: DataOrigin = DataOrigin.DERIVED
    is_synthetic: bool = False
    official_warning: Literal[False] = False
    health_impact_or_mortality_claim: Literal[False] = False


def _make_episode_id(
    entity_id: str,
    definition_id: str,
    start_d: date,
    end_d: date,
    *,
    entity_type: str = "STATION",
    definition_version: str = "",
    source_dataset_id: str = "noaa_ghcn_daily",
    source_revision: str = "noaa-ghcn-daily-s3",
    threshold_version: str = DEFAULT_THRESHOLD_VERSION,
    cross_year_policy: str = "ALLOW_CROSS_YEAR_ASSIGN_START_YEAR",
    analysis_run_id: str = "canonical",
) -> str:
    """Stable composite SHA-256 episode identity preventing collisions across versions, methods, and policies."""
    raw = "|".join(
        [
            entity_id,
            entity_type,
            definition_id,
            definition_version,
            source_dataset_id,
            source_revision,
            threshold_version,
            cross_year_policy,
            start_d.isoformat(),
            end_d.isoformat(),
            analysis_run_id,
        ]
    ).encode("utf-8")
    return f"ep_{definition_id}_{hashlib.sha256(raw).hexdigest()[:16]}"


def _classify_boundary(
    neighbor_date: date,
    *,
    is_start: bool,
    window_start: date,
    window_end: date,
    val_by_date: dict[date, float],
    definition: TemperatureEpisodeDefinition,
    thresholds_by_doy: dict[int, float | None] | None,
) -> EpisodeBoundaryStatus:
    """Classify episode boundary into CONFIRMED, LEFT/RIGHT_CENSORED, MISSING_OBSERVATION, or MISSING_THRESHOLD."""
    if is_start and neighbor_date < window_start:
        return EpisodeBoundaryStatus.LEFT_CENSORED
    if not is_start and neighbor_date > window_end:
        return EpisodeBoundaryStatus.RIGHT_CENSORED
    if neighbor_date not in val_by_date:
        return EpisodeBoundaryStatus.INTERRUPTED_BY_MISSING_OBSERVATION
    if definition.threshold_type != "ABSOLUTE_FIXED":
        th = (
            thresholds_by_doy.get(_date_to_doy365(neighbor_date))
            if thresholds_by_doy is not None
            else None
        )
        if th is None:
            return EpisodeBoundaryStatus.INTERRUPTED_BY_MISSING_THRESHOLD
    return EpisodeBoundaryStatus.CONFIRMED


def _detect_single_variable_episodes(
    entity_id: str,
    dates: list[date],
    values: np.ndarray,
    *,
    definition: TemperatureEpisodeDefinition,
    thresholds_by_doy: dict[int, float | None] | None = None,
    baseline_support_min_years: int = 0,
    entity_type: Literal["STATION", "ERA5_NATIVE_CELL"] = "STATION",
    source_dataset_id: str | None = None,
    source_revision: str | None = None,
    threshold_version: str = DEFAULT_THRESHOLD_VERSION,
    analysis_run_id: str = "canonical",
    data_origin: DataOrigin = DataOrigin.DERIVED,
    is_synthetic: bool = False,
    entity_ids: list[str] | None = None,
    source_revisions: list[str] | None = None,
    qc_eligible_mask: list[bool] | None = None,
    evaluation_start: date | None = None,
    evaluation_end: date | None = None,
) -> list[TemperatureEpisodeRecord]:
    """MET-4R hardened gap-aware episode detector with input integrity and 5-state boundary censoring."""
    src_ds, src_rev = _default_provenance_for_entity(
        entity_type, source_dataset_id, source_revision
    )
    if not dates:
        return []

    val_by_date, _ = validate_temperature_series_for_episodes(
        entity_id,
        dates,
        values,
        entity_ids=entity_ids,
        source_revisions=source_revisions,
        qc_eligible_mask=qc_eligible_mask,
        require_sorted=True,
        evaluation_start=evaluation_start,
        evaluation_end=evaluation_end,
    )
    sorted_dates = sorted(val_by_date.keys())
    if not sorted_dates:
        return []

    win_start = evaluation_start or sorted_dates[0]
    win_end = evaluation_end or sorted_dates[-1]

    episodes: list[TemperatureEpisodeRecord] = []
    run_items: list[tuple[date, float, float]] = []

    def _flush() -> None:
        if len(run_items) < definition.min_duration_days:
            return
        start_d = run_items[0][0]
        end_d = run_items[-1][0]
        vals = [x[1] for x in run_items]
        if definition.hazard_type == "HEATWAVE":
            peak = max(vals)
            exceeds = [v - th for _, v, th in run_items]
        else:
            peak = min(vals)
            exceeds = [th - v for _, v, th in run_items]

        start_b = _classify_boundary(
            start_d - timedelta(days=1),
            is_start=True,
            window_start=win_start,
            window_end=win_end,
            val_by_date=val_by_date,
            definition=definition,
            thresholds_by_doy=thresholds_by_doy,
        )
        end_b = _classify_boundary(
            end_d + timedelta(days=1),
            is_start=False,
            window_start=win_start,
            window_end=win_end,
            val_by_date=val_by_date,
            definition=definition,
            thresholds_by_doy=thresholds_by_doy,
        )
        miss_before = 0 if start_b == EpisodeBoundaryStatus.CONFIRMED else 1
        miss_after = 0 if end_b == EpisodeBoundaryStatus.CONFIRMED else 1

        episodes.append(
            TemperatureEpisodeRecord(
                episode_id=_make_episode_id(
                    entity_id,
                    definition.definition_id,
                    start_d,
                    end_d,
                    entity_type=entity_type,
                    definition_version=definition.definition_version,
                    source_dataset_id=src_ds,
                    source_revision=src_rev,
                    threshold_version=threshold_version,
                    cross_year_policy=definition.cross_year_policy,
                    analysis_run_id=analysis_run_id,
                ),
                entity_id=entity_id,
                entity_type=entity_type,
                hazard_type=definition.hazard_type,
                definition_id=definition.definition_id,
                definition_version=definition.definition_version,
                threshold_version=threshold_version,
                cross_year_policy=definition.cross_year_policy,
                analysis_run_id=analysis_run_id,
                start_date=start_d,
                end_date=end_d,
                assigned_year=start_d.year,
                duration_days=len(run_items),
                crosses_calendar_year=(start_d.year != end_d.year),
                peak_temperature_c=round(peak, 4),
                mean_temperature_c=round(float(np.mean(vals)), 4),
                max_threshold_exceedance_c=round(max(exceeds), 4),
                cumulative_exceedance_c=round(sum(exceeds), 4),
                baseline_period=definition.baseline_period,
                baseline_support_min_years=baseline_support_min_years,
                missing_days_adjacent_before=miss_before,
                missing_days_adjacent_after=miss_after,
                start_boundary_status=start_b,
                end_boundary_status=end_b,
                continuity_unverified_by_missing_neighbor=(
                    start_b != EpisodeBoundaryStatus.CONFIRMED
                    or end_b != EpisodeBoundaryStatus.CONFIRMED
                ),
                source_dataset_id=src_ds,
                source_revision=src_rev,
                data_origin=data_origin,
                is_synthetic=is_synthetic,
            )
        )

    prev_dt: date | None = None
    for dt in sorted_dates:
        v = val_by_date[dt]
        if prev_dt is not None:
            if (dt - prev_dt).days != 1:
                _flush()
                run_items = []
            elif (
                definition.cross_year_policy == "SPLIT_AT_CALENDAR_YEAR"
                and dt.year != prev_dt.year
            ):
                _flush()
                run_items = []

        if definition.threshold_type == "ABSOLUTE_FIXED":
            th = definition.absolute_threshold_c
        else:
            th = (
                thresholds_by_doy.get(_date_to_doy365(dt))
                if thresholds_by_doy is not None
                else None
            )

        if th is None:
            _flush()
            run_items = []
            prev_dt = dt
            continue

        hit = (
            (v > th)
            if definition.inequality == "GT"
            else (v >= th)
            if definition.inequality == "GE"
            else (v < th)
            if definition.inequality == "LT"
            else (v <= th)
        )
        if hit:
            run_items.append((dt, v, th))
        else:
            _flush()
            run_items = []
        prev_dt = dt

    _flush()
    return episodes


def detect_heatwave_episodes(
    entity_id: str,
    dates: list[date],
    tmax: np.ndarray,
    *,
    tx90_thresholds: dict[int, float | None] | None = None,
    min_duration_days: Literal[3, 5, 6] = 3,
    use_absolute_35c: bool = False,
    baseline_support_min_years: int = 0,
    entity_type: Literal["STATION", "ERA5_NATIVE_CELL"] = "STATION",
    source_dataset_id: str | None = None,
    source_revision: str | None = None,
    threshold_version: str = DEFAULT_THRESHOLD_VERSION,
    analysis_run_id: str = "canonical",
    data_origin: DataOrigin = DataOrigin.DERIVED,
    is_synthetic: bool = False,
    entity_ids: list[str] | None = None,
    source_revisions: list[str] | None = None,
    qc_eligible_mask: list[bool] | None = None,
    evaluation_start: date | None = None,
    evaluation_end: date | None = None,
) -> list[TemperatureEpisodeRecord]:
    """Detect heatwave research episodes (3/5/6-day TX90p or 3-day >=35°C) with MET-4R QA."""
    def_id = "hw_abs35c_3d" if use_absolute_35c else f"hw_tx90p_{min_duration_days}d"
    definition = next(d for d in MET4_EPISODE_DEFINITIONS if d.definition_id == def_id)
    return _detect_single_variable_episodes(
        entity_id,
        dates,
        tmax,
        definition=definition,
        thresholds_by_doy=tx90_thresholds,
        baseline_support_min_years=baseline_support_min_years,
        entity_type=entity_type,
        source_dataset_id=source_dataset_id,
        source_revision=source_revision,
        threshold_version=threshold_version,
        analysis_run_id=analysis_run_id,
        data_origin=data_origin,
        is_synthetic=is_synthetic,
        entity_ids=entity_ids,
        source_revisions=source_revisions,
        qc_eligible_mask=qc_eligible_mask,
        evaluation_start=evaluation_start,
        evaluation_end=evaluation_end,
    )


def detect_cold_wave_episodes(
    entity_id: str,
    dates: list[date],
    tmin: np.ndarray,
    *,
    tn10_thresholds: dict[int, float | None] | None = None,
    min_duration_days: Literal[3, 5, 6] = 3,
    use_absolute_0c: bool = False,
    cross_year_policy: Literal[
        "ALLOW_CROSS_YEAR_ASSIGN_START_YEAR", "SPLIT_AT_CALENDAR_YEAR"
    ] = "ALLOW_CROSS_YEAR_ASSIGN_START_YEAR",
    baseline_support_min_years: int = 0,
    entity_type: Literal["STATION", "ERA5_NATIVE_CELL"] = "STATION",
    source_dataset_id: str | None = None,
    source_revision: str | None = None,
    threshold_version: str = DEFAULT_THRESHOLD_VERSION,
    analysis_run_id: str = "canonical",
    data_origin: DataOrigin = DataOrigin.DERIVED,
    is_synthetic: bool = False,
    entity_ids: list[str] | None = None,
    source_revisions: list[str] | None = None,
    qc_eligible_mask: list[bool] | None = None,
    evaluation_start: date | None = None,
    evaluation_end: date | None = None,
) -> list[TemperatureEpisodeRecord]:
    """Detect cold-wave research episodes (3/5/6-day TN10p or 3-day <0°C) with explicit cross-year policy."""
    def_id = "cw_abs0c_3d" if use_absolute_0c else f"cw_tn10p_{min_duration_days}d"
    base_def = next(d for d in MET4_EPISODE_DEFINITIONS if d.definition_id == def_id)
    definition = base_def.model_copy(update={"cross_year_policy": cross_year_policy})
    return _detect_single_variable_episodes(
        entity_id,
        dates,
        tmin,
        definition=definition,
        thresholds_by_doy=tn10_thresholds,
        baseline_support_min_years=baseline_support_min_years,
        entity_type=entity_type,
        source_dataset_id=source_dataset_id,
        source_revision=source_revision,
        threshold_version=threshold_version,
        analysis_run_id=analysis_run_id,
        data_origin=data_origin,
        is_synthetic=is_synthetic,
        entity_ids=entity_ids,
        source_revisions=source_revisions,
        qc_eligible_mask=qc_eligible_mask,
        evaluation_start=evaluation_start,
        evaluation_end=evaluation_end,
    )


class CompoundHeatAssessment(Contract):
    """Same-date aligned compound day/night heat analysis with physical consistency and separate day/night severity."""

    entity_id: Text
    entity_type: Literal["STATION", "ERA5_NATIVE_CELL"] = "STATION"
    source_dataset_id: Text = "noaa_ghcn_daily"
    source_revision: Text = "noaa-ghcn-daily-s3"
    matched_valid_days: Annotated[StrictInt, Field(ge=0)]
    tmax_lt_tmin_conflict_days: Annotated[StrictInt, Field(ge=0)] = 0
    unmatched_tx_only_days: Annotated[StrictInt, Field(ge=0)]
    unmatched_tn_only_days: Annotated[StrictInt, Field(ge=0)]
    compound_tx90p_tn90p_days: Annotated[StrictInt, Field(ge=0)]
    compound_tx90p_tr20_days: Annotated[StrictInt, Field(ge=0)]
    episodes_tx90p_tn90p: tuple[TemperatureEpisodeRecord, ...]
    episodes_tx90p_tr20: tuple[TemperatureEpisodeRecord, ...]
    observation_day_alignment_uncertainty: Text = (
        "GHCN-Daily TMAX and TMIN may reflect distinct local observing-day reset windows; "
        "same calendar-date alignment and Tmax >= Tmin physical consistency are enforced."
    )
    health_impact_or_mortality_claim: Literal[False] = False


def detect_compound_day_night_heat(
    entity_id: str,
    tx_by_date: dict[date, float],
    tn_by_date: dict[date, float],
    *,
    tx90_thresholds: dict[int, float | None] | None = None,
    tn90_thresholds: dict[int, float | None] | None = None,
    min_duration_days: int = 3,
    baseline_support_min_years: int = 0,
    entity_type: Literal["STATION", "ERA5_NATIVE_CELL"] = "STATION",
    source_dataset_id: str | None = None,
    source_revision: str | None = None,
    threshold_version: str = DEFAULT_THRESHOLD_VERSION,
    analysis_run_id: str = "canonical",
    is_synthetic: bool = False,
) -> CompoundHeatAssessment:
    """Detect compound day/night heat strictly on matched same-date finite Tmax >= Tmin pairs."""
    if min_duration_days != 3:
        raise ValueError(
            "Registered compound heat definitions (`compound_tx90p_tn90p_3d`, `compound_tx90p_tr20_3d`) "
            f"require min_duration_days=3; got {min_duration_days}"
        )
    src_ds, src_rev = _default_provenance_for_entity(
        entity_type, source_dataset_id, source_revision
    )

    finite_tx = {d: float(v) for d, v in tx_by_date.items() if np.isfinite(v)}
    finite_tn = {d: float(v) for d, v in tn_by_date.items() if np.isfinite(v)}
    common_dates = sorted(set(finite_tx.keys()) & set(finite_tn.keys()))
    tx_only = len(set(finite_tx.keys()) - set(finite_tn.keys()))
    tn_only = len(set(finite_tn.keys()) - set(finite_tx.keys()))

    # Physical consistency check: Tmax >= Tmin on matched calendar date
    conflict_days = 0
    consistent_dates: list[date] = []
    for dt in common_dates:
        if finite_tx[dt] < finite_tn[dt]:
            conflict_days += 1
        else:
            consistent_dates.append(dt)
    consistent_set = set(consistent_dates)
    win_start = consistent_dates[0] if consistent_dates else date(2021, 1, 1)
    win_end = consistent_dates[-1] if consistent_dates else date(2025, 12, 31)

    def _collect(
        def_id: str, mode: Literal["BOTH_P90", "TX90_TR20"]
    ) -> tuple[int, list[TemperatureEpisodeRecord]]:
        definition = next(
            d for d in MET4_EPISODE_DEFINITIONS if d.definition_id == def_id
        )
        hit_days = 0
        eps: list[TemperatureEpisodeRecord] = []
        run: list[
            tuple[date, float, float, float, float]
        ] = []  # (date, tx, tn, tx_th, tn_th)

        def _flush_c() -> None:
            if len(run) < definition.min_duration_days:
                return
            s_d, e_d = run[0][0], run[-1][0]
            txs = [x[1] for x in run]
            tns = [x[2] for x in run]
            tx_exs = [x[1] - x[3] for x in run]
            tn_exs = [x[2] - x[4] for x in run]

            prev_n = s_d - timedelta(days=1)
            next_n = e_d + timedelta(days=1)
            sb = (
                EpisodeBoundaryStatus.LEFT_CENSORED
                if prev_n < win_start
                else (
                    EpisodeBoundaryStatus.CONFIRMED
                    if prev_n in consistent_set
                    else EpisodeBoundaryStatus.INTERRUPTED_BY_MISSING_OBSERVATION
                )
            )
            eb = (
                EpisodeBoundaryStatus.RIGHT_CENSORED
                if next_n > win_end
                else (
                    EpisodeBoundaryStatus.CONFIRMED
                    if next_n in consistent_set
                    else EpisodeBoundaryStatus.INTERRUPTED_BY_MISSING_OBSERVATION
                )
            )
            mb = 0 if sb == EpisodeBoundaryStatus.CONFIRMED else 1
            ma = 0 if eb == EpisodeBoundaryStatus.CONFIRMED else 1
            eps.append(
                TemperatureEpisodeRecord(
                    episode_id=_make_episode_id(
                        entity_id,
                        def_id,
                        s_d,
                        e_d,
                        entity_type=entity_type,
                        definition_version=definition.definition_version,
                        source_dataset_id=src_ds,
                        source_revision=src_rev,
                        threshold_version=threshold_version,
                        cross_year_policy=definition.cross_year_policy,
                        analysis_run_id=analysis_run_id,
                    ),
                    entity_id=entity_id,
                    entity_type=entity_type,
                    hazard_type="COMPOUND_HEAT",
                    definition_id=def_id,
                    definition_version=definition.definition_version,
                    threshold_version=threshold_version,
                    cross_year_policy=definition.cross_year_policy,
                    analysis_run_id=analysis_run_id,
                    start_date=s_d,
                    end_date=e_d,
                    assigned_year=s_d.year,
                    duration_days=len(run),
                    crosses_calendar_year=(s_d.year != e_d.year),
                    peak_temperature_c=round(max(txs), 4),
                    mean_temperature_c=round(float(np.mean(txs)), 4),
                    max_threshold_exceedance_c=round(max(tx_exs), 4),
                    cumulative_exceedance_c=round(sum(tx_exs), 4),
                    secondary_peak_tmin_c=round(max(tns), 4),
                    secondary_mean_tmin_c=round(float(np.mean(tns)), 4),
                    secondary_max_exceedance_c=round(max(tn_exs), 4),
                    secondary_cumulative_exceedance_c=round(sum(tn_exs), 4),
                    baseline_period="1991-2020",
                    baseline_support_min_years=baseline_support_min_years,
                    missing_days_adjacent_before=mb,
                    missing_days_adjacent_after=ma,
                    start_boundary_status=sb,
                    end_boundary_status=eb,
                    continuity_unverified_by_missing_neighbor=(
                        sb != EpisodeBoundaryStatus.CONFIRMED
                        or eb != EpisodeBoundaryStatus.CONFIRMED
                    ),
                    source_dataset_id=src_ds,
                    source_revision=src_rev,
                    is_synthetic=is_synthetic,
                )
            )

        prev_d: date | None = None
        for dt in consistent_dates:
            if prev_d is not None and (dt - prev_d).days != 1:
                _flush_c()
                run = []
            doy = _date_to_doy365(dt)
            tx_th = tx90_thresholds.get(doy) if tx90_thresholds is not None else None
            if tx_th is None:
                _flush_c()
                run = []
                prev_d = dt
                continue
            tx_v = finite_tx[dt]
            tn_v = finite_tn[dt]
            if mode == "BOTH_P90":
                tn_th = (
                    tn90_thresholds.get(doy) if tn90_thresholds is not None else None
                )
                hit = tn_th is not None and (tx_v > tx_th) and (tn_v > tn_th)
            else:
                tn_th = 20.0
                hit = (tx_v > tx_th) and (tn_v > 20.0)
            if hit and tn_th is not None:
                hit_days += 1
                run.append((dt, tx_v, tn_v, tx_th, tn_th))
            else:
                _flush_c()
                run = []
            prev_d = dt
        _flush_c()
        return hit_days, eps

    c_p90_days, c_p90_eps = _collect("compound_tx90p_tn90p_3d", "BOTH_P90")
    c_tr_days, c_tr_eps = _collect("compound_tx90p_tr20_3d", "TX90_TR20")
    return CompoundHeatAssessment(
        entity_id=entity_id,
        entity_type=entity_type,
        source_dataset_id=src_ds,
        source_revision=src_rev,
        matched_valid_days=len(consistent_dates),
        tmax_lt_tmin_conflict_days=conflict_days,
        unmatched_tx_only_days=tx_only,
        unmatched_tn_only_days=tn_only,
        compound_tx90p_tn90p_days=c_p90_days,
        compound_tx90p_tr20_days=c_tr_days,
        episodes_tx90p_tn90p=tuple(c_p90_eps),
        episodes_tx90p_tr20=tuple(c_tr_eps),
    )


class FrostAndIceSeasonSummary(Contract):
    """Annual frost (TN < 0°C), ice (TX < 0°C), tropical night (TN > 20°C) aligned with MET-3R completeness."""

    entity_id: Text
    year: Annotated[StrictInt, Field(ge=1900, le=2100)]
    expected_days: Annotated[StrictInt, Field(ge=365, le=366)]
    valid_tmin_days: Annotated[StrictInt, Field(ge=0, le=366)]
    valid_tmax_days: Annotated[StrictInt, Field(ge=0, le=366)]
    missing_tmin_days: Annotated[StrictInt, Field(ge=0, le=366)]
    missing_tmax_days: Annotated[StrictInt, Field(ge=0, le=366)]
    max_monthly_missing_tmin_days: Annotated[StrictInt, Field(ge=0, le=31)]
    max_monthly_missing_tmax_days: Annotated[StrictInt, Field(ge=0, le=31)]
    frost_days_fd: Annotated[StrictInt, Field(ge=0)] | None
    ice_days_id: Annotated[StrictInt, Field(ge=0)] | None
    tropical_nights_tr: Annotated[StrictInt, Field(ge=0)] | None
    raw_exploratory_fd: Annotated[StrictInt, Field(ge=0)] | None = None
    raw_exploratory_id: Annotated[StrictInt, Field(ge=0)] | None = None
    raw_exploratory_tr: Annotated[StrictInt, Field(ge=0)] | None = None
    result_eligible_tmin: bool
    result_eligible_tmax: bool
    last_spring_frost_date: date | None = None
    first_autumn_frost_date: date | None = None
    frost_free_span_days: Annotated[StrictInt, Field(ge=0)] | None = None
    missing_days_in_frost_free_span: Annotated[StrictInt, Field(ge=0)] = 0
    frost_free_span_verified: bool = False
    completeness_status_tmin: IndexCompletenessStatus
    completeness_status_tmax: IndexCompletenessStatus
    season_boundary_methodology_note: Text = (
        "Candidate research season split (Jan 1-Jun 30 spring / Jul 1-Dec 31 autumn); "
        "NOT a universal agricultural season definition across all Turkish climate zones."
    )
    surface_crop_damage_claim: Literal[False] = False
    health_impact_or_mortality_claim: Literal[False] = False


def compute_frost_and_ice_season_summary(
    entity_id: str,
    year: int,
    tx_by_date: dict[date, float],
    tn_by_date: dict[date, float],
    *,
    max_annual_missing_days: int = 15,
    max_monthly_missing_days: int = 3,
    enforce_completeness: bool = True,
) -> FrostAndIceSeasonSummary:
    """Compute FD (TN < 0°C), ID (TX < 0°C), TR (TN > 20°C), and frost-free span aligned with MET-3R completeness."""
    exp_days = 366 if calendar.isleap(year) else 365
    tn_yr = {
        d: float(v) for d, v in tn_by_date.items() if d.year == year and np.isfinite(v)
    }
    tx_yr = {
        d: float(v) for d, v in tx_by_date.items() if d.year == year and np.isfinite(v)
    }

    tn_dates_sorted = sorted(tn_yr.keys())
    tx_dates_sorted = sorted(tx_yr.keys())
    _, val_tn, miss_tn, mo_miss_tn, st_tn = _annual_completeness_metrics(
        year,
        tn_dates_sorted,
        np.array([tn_yr[d] for d in tn_dates_sorted], dtype=np.float64),
        max_annual_missing_days=max_annual_missing_days,
        max_monthly_missing_days=max_monthly_missing_days,
    )
    _, val_tx, miss_tx, mo_miss_tx, st_tx = _annual_completeness_metrics(
        year,
        tx_dates_sorted,
        np.array([tx_yr[d] for d in tx_dates_sorted], dtype=np.float64),
        max_annual_missing_days=max_annual_missing_days,
        max_monthly_missing_days=max_monthly_missing_days,
    )

    frost_dates = sorted(d for d, v in tn_yr.items() if v < 0.0)
    raw_fd = len(frost_dates) if val_tn > 0 else None
    raw_tr = sum(1 for v in tn_yr.values() if v > 20.0) if val_tn > 0 else None
    raw_id = sum(1 for v in tx_yr.values() if v < 0.0) if val_tx > 0 else None

    elig_tn = st_tn == IndexCompletenessStatus.COMPLETE
    elig_tx = st_tx == IndexCompletenessStatus.COMPLETE

    strict_fd = raw_fd if (not enforce_completeness or elig_tn) else None
    strict_tr = raw_tr if (not enforce_completeness or elig_tn) else None
    strict_id = raw_id if (not enforce_completeness or elig_tx) else None

    spring_frosts = [d for d in frost_dates if d.month <= 6]
    autumn_frosts = [d for d in frost_dates if d.month >= 7]
    last_spring = spring_frosts[-1] if spring_frosts else None
    first_autumn = autumn_frosts[0] if autumn_frosts else None

    frost_free_span: int | None = None
    miss_in_span = 0
    span_verified = False
    if (
        last_spring is not None
        and first_autumn is not None
        and first_autumn > last_spring
    ):
        span_days = (first_autumn - last_spring).days - 1
        cur = last_spring + timedelta(days=1)
        while cur < first_autumn:
            if cur not in tn_yr:
                miss_in_span += 1
            cur += timedelta(days=1)
        span_verified = miss_in_span == 0
        frost_free_span = span_days if span_verified else None

    return FrostAndIceSeasonSummary(
        entity_id=entity_id,
        year=year,
        expected_days=exp_days,
        valid_tmin_days=val_tn,
        valid_tmax_days=val_tx,
        missing_tmin_days=miss_tn,
        missing_tmax_days=miss_tx,
        max_monthly_missing_tmin_days=mo_miss_tn,
        max_monthly_missing_tmax_days=mo_miss_tx,
        frost_days_fd=strict_fd,
        ice_days_id=strict_id,
        tropical_nights_tr=strict_tr,
        raw_exploratory_fd=raw_fd,
        raw_exploratory_id=raw_id,
        raw_exploratory_tr=raw_tr,
        result_eligible_tmin=elig_tn,
        result_eligible_tmax=elig_tx,
        last_spring_frost_date=last_spring,
        first_autumn_frost_date=first_autumn,
        frost_free_span_days=frost_free_span,
        missing_days_in_frost_free_span=miss_in_span,
        frost_free_span_verified=span_verified,
        completeness_status_tmin=st_tn,
        completeness_status_tmax=st_tx,
    )


class HeatStressFeasibilityRecord(Contract):
    """Feasibility & scientific boundary assessment for EHF, Heat Index, Apparent Temp, and UTCI."""

    metric_id: Literal["EHF", "HEAT_INDEX", "APPARENT_TEMPERATURE", "UTCI"]
    validation_status: Literal[
        "FEASIBLE_IF_BASELINE_COMPLETE",
        "NOT_VALIDATED",
        "NOT_AVAILABLE_MISSING_VARIABLES",
    ]
    required_variables: tuple[Text, ...]
    available_in_ghcn_archive: tuple[Text, ...]
    missing_variables: tuple[Text, ...]
    health_risk_model_active: Literal[False] = False
    scientific_note: Text


def evaluate_ehf_and_heat_stress_feasibility(
    *,
    baseline_distinct_years_tmean: int = 0,
    has_30d_prior_acclimatization: bool = False,
) -> tuple[HeatStressFeasibilityRecord, ...]:
    """Assess EHF (Nairn & Fawcett 2015) and multi-variable heat stress metrics without fabricating missing inputs."""
    ehf_ready = baseline_distinct_years_tmean >= 24 and has_30d_prior_acclimatization
    return (
        HeatStressFeasibilityRecord(
            metric_id="EHF",
            validation_status=(
                "FEASIBLE_IF_BASELINE_COMPLETE" if ehf_ready else "NOT_VALIDATED"
            ),
            required_variables=(
                "daily_tmax",
                "daily_tmin",
                "1991_2020_tmean_95th_percentile",
                "30_day_prior_acclimatization_window",
            ),
            available_in_ghcn_archive=("daily_tmax", "daily_tmin"),
            missing_variables=(
                ()
                if ehf_ready
                else ("complete_1991_2020_tmean_baseline_or_30d_acclimatization",)
            ),
            scientific_note=(
                "Excess Heat Factor (Nairn & Fawcett, 2015) requires 3-day mean (Tmax+Tmin)/2, "
                "1991-2020 T95 norm, and continuous 30-day prior acclimatization window; kept NOT_VALIDATED where incomplete."
            ),
        ),
        HeatStressFeasibilityRecord(
            metric_id="HEAT_INDEX",
            validation_status="NOT_AVAILABLE_MISSING_VARIABLES",
            required_variables=("air_temperature_2m", "relative_humidity_2m"),
            available_in_ghcn_archive=("daily_tmax", "daily_tmin"),
            missing_variables=("relative_humidity_2m",),
            scientific_note="Relative humidity is absent in GHCN-Daily; NEVER fabricated from Tmax/Tmin.",
        ),
        HeatStressFeasibilityRecord(
            metric_id="APPARENT_TEMPERATURE",
            validation_status="NOT_AVAILABLE_MISSING_VARIABLES",
            required_variables=(
                "air_temperature_2m",
                "relative_humidity_or_vapor_pressure",
                "wind_speed_10m",
            ),
            available_in_ghcn_archive=("daily_tmax", "daily_tmin"),
            missing_variables=("relative_humidity_or_vapor_pressure", "wind_speed_10m"),
            scientific_note="Humidity and wind speed are absent in GHCN-Daily; NEVER fabricated.",
        ),
        HeatStressFeasibilityRecord(
            metric_id="UTCI",
            validation_status="NOT_AVAILABLE_MISSING_VARIABLES",
            required_variables=(
                "air_temperature_2m",
                "mean_radiant_temperature",
                "wind_speed_10m",
                "water_vapor_pressure_2m",
            ),
            available_in_ghcn_archive=("daily_tmax", "daily_tmin"),
            missing_variables=(
                "mean_radiant_temperature",
                "wind_speed_10m",
                "water_vapor_pressure_2m",
            ),
            scientific_note="UTCI requires radiation, wind, and humidity; unavailable in MET-4 and NOT a health risk model.",
        ),
    )


class DefinitionComparisonSummary(Contract):
    """Multi-definition sensitivity comparison on the same station/grid series."""

    definition_id: Text
    threshold_type: Text
    eligible_sample_count: Annotated[StrictInt, Field(ge=0)]
    episode_count: Annotated[StrictInt, Field(ge=0)]
    duration_min_days: Annotated[StrictInt, Field(ge=0)] | None = None
    duration_median_days: FiniteFloat | None = None
    duration_max_days: Annotated[StrictInt, Field(ge=0)] | None = None
    peak_temperature_max_or_min_c: FiniteFloat | None = None
    mean_cumulative_exceedance_c: FiniteFloat | None = None
    missingness_fraction: Annotated[FiniteFloat, Field(ge=0.0, le=1.0)]
    high_episode_count_not_automatic_disaster_risk: Literal[True] = True


def compare_episode_definitions(
    episodes_by_definition: dict[str, list[TemperatureEpisodeRecord]],
    *,
    eligible_sample_count: int,
    missingness_fraction: float,
) -> list[DefinitionComparisonSummary]:
    """Compare absolute vs local percentile episode definitions on identical sample coverage."""
    def_lookup = {d.definition_id: d for d in MET4_EPISODE_DEFINITIONS}
    summaries: list[DefinitionComparisonSummary] = []
    for def_id, eps in episodes_by_definition.items():
        d_obj = def_lookup.get(def_id)
        t_type = d_obj.threshold_type if d_obj is not None else "UNKNOWN"
        if not eps:
            summaries.append(
                DefinitionComparisonSummary(
                    definition_id=def_id,
                    threshold_type=t_type,
                    eligible_sample_count=eligible_sample_count,
                    episode_count=0,
                    missingness_fraction=round(
                        min(1.0, max(0.0, missingness_fraction)), 4
                    ),
                )
            )
            continue
        durs = [e.duration_days for e in eps]
        cum_ex = [e.cumulative_exceedance_c for e in eps]
        peaks = [e.peak_temperature_c for e in eps]
        is_cold = d_obj is not None and d_obj.hazard_type == "COLD_WAVE"
        summaries.append(
            DefinitionComparisonSummary(
                definition_id=def_id,
                threshold_type=t_type,
                eligible_sample_count=eligible_sample_count,
                episode_count=len(eps),
                duration_min_days=min(durs),
                duration_median_days=round(float(np.median(durs)), 2),
                duration_max_days=max(durs),
                peak_temperature_max_or_min_c=round(
                    min(peaks) if is_cold else max(peaks), 4
                ),
                mean_cumulative_exceedance_c=round(float(np.mean(cum_ex)), 4),
                missingness_fraction=round(min(1.0, max(0.0, missingness_fraction)), 4),
            )
        )
    return summaries


__all__ = [
    "BASELINE_END_DATE",
    "BASELINE_START_DATE",
    "DEFAULT_THRESHOLD_VERSION",
    "CompoundHeatAssessment",
    "DefinitionComparisonSummary",
    "EpisodeBoundaryStatus",
    "EpisodeDayStatus",
    "FrostAndIceSeasonSummary",
    "HeatStressFeasibilityRecord",
    "MET4_CONCEPT_REGISTRY",
    "MET4_EPISODE_DEFINITIONS",
    "SeriesIntegrityReport",
    "TemperatureConceptEntry",
    "TemperatureEpisodeDefinition",
    "TemperatureEpisodeRecord",
    "TemperatureHazardConcept",
    "compare_episode_definitions",
    "compute_frost_and_ice_season_summary",
    "detect_cold_wave_episodes",
    "detect_compound_day_night_heat",
    "detect_heatwave_episodes",
    "evaluate_ehf_and_heat_stress_feasibility",
    "validate_temperature_series_for_episodes",
]
