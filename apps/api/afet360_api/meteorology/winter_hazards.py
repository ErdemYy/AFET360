"""MET-7 Türkiye Winter Weather, Snow, Blizzard, Freezing Rain, Fog, Visibility & Avalanche Handoff Engine.

Strict scientific boundaries enforced:
- Snowfall (SNOW) and snow depth (SNWD) are distinct physical variables; SNWD increments NEVER
  fabricate snowfall or Snow Water Equivalent (SWE) without measured snow density.
- Missing snow observations are NEVER zero-filled; stations without SNOW data are NOT snow-free.
- WMO 4677 (MW manual), WMO 4680 (AW automated), and NOAA AU present-weather code tables are
  strictly separated (e.g., MW 67 = freezing rain vs AW 67 = rain/snow mixed).
- Low visibility alone is NEVER sufficient proof of fog, blizzard, or mineral dust.
- Warm nose in a vertical profile is NEVER equivalent to verified ground freezing rain.
- Stull (2011) wet-bulb approximation enforces explicit T/RH validity bounds and pressure caveats.
- Avalanche handoff provides meteorological features only; NEVER computes avalanche susceptibility.
- MODEL_NOT_TRAINED, NOT_MODEL_READY, negative_label_count=0, official_warning=false preserved.
"""

from __future__ import annotations

import math
from datetime import date, datetime
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Field, FiniteFloat, StrictInt

from afet360_api.meteorology.convective_environments import FreezingLevelAnalysis
from afet360_api.science.common import Contract, Text

MET7_ENGINE_VERSION: str = "met7r.winter_atmosphere.v2"
MET7_SNOW_POLICY_VERSION: str = "met7r.snow_research_policy.v2"
MET7_VISIBILITY_POLICY_VERSION: str = "met7r.visibility_fog_policy.v2"
MET7_BLIZZARD_POLICY_VERSION: str = "met7r.blizzard_policy.v2"
MET7_FREEZING_RAIN_POLICY_VERSION: str = "met7r.freezing_rain_policy.v2"
MET7_AVALANCHE_HANDOFF_VERSION: str = "met7r.avalanche_handoff.v2"


# ---------------------------------------------------------------------------
# 1. Scientific Taxonomy (26 Distinct Winter & Atmospheric Concepts)
# ---------------------------------------------------------------------------


class WinterAtmosphereConcept(StrEnum):
    OBSERVED_SNOWFALL = "OBSERVED_SNOWFALL"
    SNOW_DEPTH = "SNOW_DEPTH"
    SNOW_WATER_EQUIVALENT = "SNOW_WATER_EQUIVALENT"
    SNOW_DENSITY = "SNOW_DENSITY"
    SNOW_COVER_FRACTION = "SNOW_COVER_FRACTION"
    SNOW_ACCUMULATION = "SNOW_ACCUMULATION"
    SNOW_DEPTH_CHANGE = "SNOW_DEPTH_CHANGE"
    HEAVY_SNOWFALL_EPISODE = "HEAVY_SNOWFALL_EPISODE"
    BLOWING_SNOW = "BLOWING_SNOW"
    DRIFTING_SNOW = "DRIFTING_SNOW"
    BLIZZARD = "BLIZZARD"
    FREEZING_RAIN = "FREEZING_RAIN"
    ICE_PELLETS = "ICE_PELLETS"
    SNOW_PELLETS = "SNOW_PELLETS"
    MIXED_PRECIPITATION = "MIXED_PRECIPITATION"
    FOG = "FOG"
    FREEZING_FOG = "FREEZING_FOG"
    LOW_VISIBILITY = "LOW_VISIBILITY"
    MINERAL_DUST = "MINERAL_DUST"
    DUST_TRANSPORT = "DUST_TRANSPORT"
    AEROSOL_OPTICAL_DEPTH = "AEROSOL_OPTICAL_DEPTH"
    SURFACE_PARTICULATE_CONCENTRATION = "SURFACE_PARTICULATE_CONCENTRATION"
    RESEARCH_WEATHER_ENVIRONMENT = "RESEARCH_WEATHER_ENVIRONMENT"
    OBSERVED_WEATHER_EVENT = "OBSERVED_WEATHER_EVENT"
    REPORTED_DISASTER_IMPACT = "REPORTED_DISASTER_IMPACT"
    OFFICIAL_WARNING = "OFFICIAL_WARNING"


class WinterConceptDefinition(Contract):
    concept: WinterAtmosphereConcept
    category: Literal[
        "SNOW_CRYOSPHERE",
        "WINTER_PRECIP_PHASE",
        "VISIBILITY_FOG",
        "DUST_AEROSOL",
        "EVIDENCE_DECISION",
    ]
    implies_verified_event: bool
    is_official_warning: bool = False
    scientific_boundary: Text


MET7_CONCEPT_REGISTRY: tuple[WinterConceptDefinition, ...] = (
    WinterConceptDefinition(
        concept=WinterAtmosphereConcept.OBSERVED_SNOWFALL,
        category="SNOW_CRYOSPHERE",
        implies_verified_event=True,
        scientific_boundary="New snow depth fallen over a defined period (e.g. 24h); distinct from SNWD and SWE.",
    ),
    WinterConceptDefinition(
        concept=WinterAtmosphereConcept.SNOW_DEPTH,
        category="SNOW_CRYOSPHERE",
        implies_verified_event=True,
        scientific_boundary="Total snowpack depth on ground at observation time (SNWD); NOT daily snowfall.",
    ),
    WinterConceptDefinition(
        concept=WinterAtmosphereConcept.SNOW_WATER_EQUIVALENT,
        category="SNOW_CRYOSPHERE",
        implies_verified_event=True,
        scientific_boundary="Liquid water mass per unit area in snowpack (mm); NEVER fabricated from depth without density.",
    ),
    WinterConceptDefinition(
        concept=WinterAtmosphereConcept.SNOW_DENSITY,
        category="SNOW_CRYOSPHERE",
        implies_verified_event=True,
        scientific_boundary="Bulk snow mass per unit volume (kg/m3); varies widely (~50-500 kg/m3) and cannot be assumed constant.",
    ),
    WinterConceptDefinition(
        concept=WinterAtmosphereConcept.SNOW_COVER_FRACTION,
        category="SNOW_CRYOSPHERE",
        implies_verified_event=False,
        scientific_boundary="Fractional area covered by snow (satellite/model); distinct from point depth.",
    ),
    WinterConceptDefinition(
        concept=WinterAtmosphereConcept.SNOW_ACCUMULATION,
        category="SNOW_CRYOSPHERE",
        implies_verified_event=True,
        scientific_boundary="Multi-hour or multi-day snow accumulation with explicit interval proof.",
    ),
    WinterConceptDefinition(
        concept=WinterAtmosphereConcept.SNOW_DEPTH_CHANGE,
        category="SNOW_CRYOSPHERE",
        implies_verified_event=False,
        scientific_boundary="Consecutive SNWD delta reflects snowfall, compaction, melt, sublimation, and wind redistribution.",
    ),
    WinterConceptDefinition(
        concept=WinterAtmosphereConcept.HEAVY_SNOWFALL_EPISODE,
        category="SNOW_CRYOSPHERE",
        implies_verified_event=False,
        scientific_boundary="Research episode exceeding versioned snowfall threshold; NOT an official MGM warning.",
    ),
    WinterConceptDefinition(
        concept=WinterAtmosphereConcept.BLOWING_SNOW,
        category="SNOW_CRYOSPHERE",
        implies_verified_event=True,
        scientific_boundary="Snow raised by wind to >=1.8 m reducing horizontal visibility (WMO 4677 38-39).",
    ),
    WinterConceptDefinition(
        concept=WinterAtmosphereConcept.DRIFTING_SNOW,
        category="SNOW_CRYOSPHERE",
        implies_verified_event=True,
        scientific_boundary="Snow moved by wind below eye level (<1.8 m; WMO 4677 36-37).",
    ),
    WinterConceptDefinition(
        concept=WinterAtmosphereConcept.BLIZZARD,
        category="SNOW_CRYOSPHERE",
        implies_verified_event=True,
        scientific_boundary="Sustained strong wind + falling/blowing snow + severely reduced visibility; never wind+cold alone.",
    ),
    WinterConceptDefinition(
        concept=WinterAtmosphereConcept.FREEZING_RAIN,
        category="WINTER_PRECIP_PHASE",
        implies_verified_event=True,
        scientific_boundary="Supercooled liquid rain freezing on contact with sub-freezing surfaces; warm nose alone is insufficient.",
    ),
    WinterConceptDefinition(
        concept=WinterAtmosphereConcept.ICE_PELLETS,
        category="WINTER_PRECIP_PHASE",
        implies_verified_event=True,
        scientific_boundary="Refrozen raindrops/melted snowflakes (sleet); requires deeper sub-freezing near-surface layer.",
    ),
    WinterConceptDefinition(
        concept=WinterAtmosphereConcept.SNOW_PELLETS,
        category="WINTER_PRECIP_PHASE",
        implies_verified_event=True,
        scientific_boundary="Graupel/soft hail formed by riming in convective clouds.",
    ),
    WinterConceptDefinition(
        concept=WinterAtmosphereConcept.MIXED_PRECIPITATION,
        category="WINTER_PRECIP_PHASE",
        implies_verified_event=True,
        scientific_boundary="Simultaneous rain and snow/drizzle (e.g., MW 68-69, AW 67); distinct from freezing rain.",
    ),
    WinterConceptDefinition(
        concept=WinterAtmosphereConcept.FOG,
        category="VISIBILITY_FOG",
        implies_verified_event=True,
        scientific_boundary="Suspended water droplets reducing horizontal visibility <1000 m with weather-code proof.",
    ),
    WinterConceptDefinition(
        concept=WinterAtmosphereConcept.FREEZING_FOG,
        category="VISIBILITY_FOG",
        implies_verified_event=True,
        scientific_boundary="Supercooled fog droplets depositing rime ice (MW 48-49, AW 35).",
    ),
    WinterConceptDefinition(
        concept=WinterAtmosphereConcept.LOW_VISIBILITY,
        category="VISIBILITY_FOG",
        implies_verified_event=True,
        scientific_boundary="Horizontal visibility below threshold; cause (fog, snow, rain, dust, smoke) NOT inferred from VIS alone.",
    ),
    WinterConceptDefinition(
        concept=WinterAtmosphereConcept.MINERAL_DUST,
        category="DUST_AEROSOL",
        implies_verified_event=False,
        scientific_boundary="Crustal/mineral aerosol particles; distinct from total aerosol optical depth and bulk PM10.",
    ),
    WinterConceptDefinition(
        concept=WinterAtmosphereConcept.DUST_TRANSPORT,
        category="DUST_AEROSOL",
        implies_verified_event=False,
        scientific_boundary="Long-range synoptic dust advection; source attribution (Sahara/Mesopotamia) requires trajectory proof.",
    ),
    WinterConceptDefinition(
        concept=WinterAtmosphereConcept.AEROSOL_OPTICAL_DEPTH,
        category="DUST_AEROSOL",
        implies_verified_event=False,
        scientific_boundary="Dimensionless column extinction integral; NOT directly convertible to surface ug/m3.",
    ),
    WinterConceptDefinition(
        concept=WinterAtmosphereConcept.SURFACE_PARTICULATE_CONCENTRATION,
        category="DUST_AEROSOL",
        implies_verified_event=True,
        scientific_boundary="Mass concentration (ug/m3, e.g., PM10/PM2.5); high PM10 alone does NOT prove Saharan dust.",
    ),
    WinterConceptDefinition(
        concept=WinterAtmosphereConcept.RESEARCH_WEATHER_ENVIRONMENT,
        category="EVIDENCE_DECISION",
        implies_verified_event=False,
        scientific_boundary="Atmospheric/thermodynamic conditions favorable to a hazard; NOT a confirmed event.",
    ),
    WinterConceptDefinition(
        concept=WinterAtmosphereConcept.OBSERVED_WEATHER_EVENT,
        category="EVIDENCE_DECISION",
        implies_verified_event=True,
        scientific_boundary="Direct station present-weather or instrument-confirmed phenomenon.",
    ),
    WinterConceptDefinition(
        concept=WinterAtmosphereConcept.REPORTED_DISASTER_IMPACT,
        category="EVIDENCE_DECISION",
        implies_verified_event=True,
        scientific_boundary="Verified societal, transport, or economic damage (MGM/AFAD catalog currently restricted).",
    ),
    WinterConceptDefinition(
        concept=WinterAtmosphereConcept.OFFICIAL_WARNING,
        category="EVIDENCE_DECISION",
        implies_verified_event=False,
        is_official_warning=True,
        scientific_boundary="Exclusively issued by MGM/AFAD; AFET360 never issues official winter/fog/dust warnings.",
    ),
)


# ---------------------------------------------------------------------------
# 2. GHCN-Daily SNOW & SNWD Normalization + Cross-Year Winter Season Semantics
# ---------------------------------------------------------------------------


class SnowResearchThresholdSpec(Contract):
    threshold_id: Text
    variable: Literal["SNOW_DAILY_CM", "SNWD_CM"]
    threshold_value: FiniteFloat
    unit: Literal["cm"] = "cm"
    accumulation_period: Text
    comparison_operator: Literal[">=", ">"] = ">="
    minimum_duration_days: Annotated[StrictInt, Field(ge=1)] = 1
    source_reference: Text
    method_version: Text = MET7_SNOW_POLICY_VERSION
    is_official_mgm_warning: bool = False
    scientific_limitation: Text


MET7_HEAVY_SNOWFALL_THRESHOLDS: tuple[SnowResearchThresholdSpec, ...] = (
    SnowResearchThresholdSpec(
        threshold_id="snow_24h_ge_5cm",
        variable="SNOW_DAILY_CM",
        threshold_value=5.0,
        accumulation_period="24h_daily",
        source_reference="AFET360 research threshold (light-moderate impact)",
        scientific_limitation="Research threshold only; NOT an official MGM warning criterion.",
    ),
    SnowResearchThresholdSpec(
        threshold_id="snow_24h_ge_10cm",
        variable="SNOW_DAILY_CM",
        threshold_value=10.0,
        accumulation_period="24h_daily",
        source_reference="AFET360 research threshold (moderate-heavy snowfall)",
        scientific_limitation="Research threshold only; NOT an official MGM warning criterion.",
    ),
    SnowResearchThresholdSpec(
        threshold_id="snow_24h_ge_20cm",
        variable="SNOW_DAILY_CM",
        threshold_value=20.0,
        accumulation_period="24h_daily",
        source_reference="AFET360 research threshold (heavy snowfall candidate)",
        scientific_limitation="Research threshold only; NOT an official MGM warning criterion.",
    ),
    SnowResearchThresholdSpec(
        threshold_id="snow_24h_ge_30cm",
        variable="SNOW_DAILY_CM",
        threshold_value=30.0,
        accumulation_period="24h_daily",
        source_reference="AFET360 research threshold (extreme snowfall candidate)",
        scientific_limitation="Research threshold only; NOT an official MGM warning criterion.",
    ),
)


class NormalizedGhcnSnowRecord(Contract):
    """Normalized NOAA GHCN-Daily SNOW or SNWD record (native unit = mm -> normalized cm)."""

    station_id: Text
    observation_date: date
    element: Literal["SNOW", "SNWD"]
    raw_value_mm: FiniteFloat | None = None
    value_cm: FiniteFloat | None = None
    measurement_flag: Text | None = None
    quality_flag: Text | None = None
    source_flag: Text | None = None
    record_status: Literal[
        "VALID_MEASURED",
        "VALID_ZERO",
        "TRACE_OBSERVATION",
        "MULTI_DAY_ACCUMULATION",
        "MISSING",
        "REJECTED_QUALITY_FLAG",
        "INVALID_NEGATIVE",
        "INVALID_NON_FINITE",
        "MALFORMED_NUMERIC",
    ]
    is_swe_or_liquid_precip: bool = False
    observation_day_uncertainty: bool = True
    source_revision: Text


def normalize_ghcn_snow_record(
    *,
    station_id: str,
    observation_date: date,
    element: Literal["SNOW", "SNWD"],
    raw_value_str: str | None,
    attributes_str: str | None = None,
    source_revision: str = "ghcn-daily-v3",
) -> NormalizedGhcnSnowRecord:
    """Normalize NOAA GHCN-Daily SNOW/SNWD (native mm -> cm) without crashing on malformed/NaN/Inf rows."""
    parts = (attributes_str or "").split(",")
    mflag = (parts[0].strip() if len(parts) > 0 else "") or None
    qflag = (parts[1].strip() if len(parts) > 1 else "") or None
    sflag = (parts[2].strip() if len(parts) > 2 else "") or None

    cleaned = (raw_value_str or "").strip()
    if not cleaned or cleaned in ("-9999", "-9999.0", "9999"):
        return NormalizedGhcnSnowRecord(
            station_id=station_id,
            observation_date=observation_date,
            element=element,
            measurement_flag=mflag,
            quality_flag=qflag,
            source_flag=sflag,
            record_status="MISSING",
            source_revision=source_revision,
        )

    try:
        raw_mm = float(cleaned)
    except ValueError:
        return NormalizedGhcnSnowRecord(
            station_id=station_id,
            observation_date=observation_date,
            element=element,
            measurement_flag=mflag,
            quality_flag=qflag,
            source_flag=sflag,
            record_status="MALFORMED_NUMERIC",
            source_revision=source_revision,
        )

    if not math.isfinite(raw_mm):
        return NormalizedGhcnSnowRecord(
            station_id=station_id,
            observation_date=observation_date,
            element=element,
            measurement_flag=mflag,
            quality_flag=qflag,
            source_flag=sflag,
            record_status="INVALID_NON_FINITE",
            source_revision=source_revision,
        )

    if raw_mm < 0.0:
        return NormalizedGhcnSnowRecord(
            station_id=station_id,
            observation_date=observation_date,
            element=element,
            raw_value_mm=raw_mm,
            measurement_flag=mflag,
            quality_flag=qflag,
            source_flag=sflag,
            record_status="INVALID_NEGATIVE",
            source_revision=source_revision,
        )

    if qflag is not None:
        return NormalizedGhcnSnowRecord(
            station_id=station_id,
            observation_date=observation_date,
            element=element,
            raw_value_mm=raw_mm,
            measurement_flag=mflag,
            quality_flag=qflag,
            source_flag=sflag,
            record_status="REJECTED_QUALITY_FLAG",
            source_revision=source_revision,
        )

    if mflag == "T":
        return NormalizedGhcnSnowRecord(
            station_id=station_id,
            observation_date=observation_date,
            element=element,
            raw_value_mm=raw_mm,
            value_cm=0.0,
            measurement_flag=mflag,
            quality_flag=qflag,
            source_flag=sflag,
            record_status="TRACE_OBSERVATION",
            source_revision=source_revision,
        )

    if mflag in ("A", "D", "L"):
        return NormalizedGhcnSnowRecord(
            station_id=station_id,
            observation_date=observation_date,
            element=element,
            raw_value_mm=raw_mm,
            value_cm=round(raw_mm / 10.0, 2),
            measurement_flag=mflag,
            quality_flag=qflag,
            source_flag=sflag,
            record_status="MULTI_DAY_ACCUMULATION",
            source_revision=source_revision,
        )

    val_cm = round(raw_mm / 10.0, 2)
    status: Literal["VALID_MEASURED", "VALID_ZERO"] = (
        "VALID_ZERO" if raw_mm == 0.0 else "VALID_MEASURED"
    )
    return NormalizedGhcnSnowRecord(
        station_id=station_id,
        observation_date=observation_date,
        element=element,
        raw_value_mm=raw_mm,
        value_cm=val_cm,
        measurement_flag=mflag,
        quality_flag=qflag,
        source_flag=sflag,
        record_status=status,
        source_revision=source_revision,
    )


class WinterSeasonAssignment(Contract):
    """Cross-year winter season assignment (Dec belongs to following winter year)."""

    observation_date: date
    season_scheme: Literal[
        "METEOROLOGICAL_DJF", "EXTENDED_COLD_NDJFM", "HYDROLOGICAL_OCT_MAY"
    ]
    season_label: Text | None = None
    season_year: StrictInt | None = None
    is_in_season: bool
    boundary_status: Literal["COMPLETE_WINDOW", "PARTIAL_BOUNDARY", "OUT_OF_SEASON"]
    method_version: Text = MET7_SNOW_POLICY_VERSION


def assign_winter_season(
    obs_date: date,
    *,
    scheme: Literal[
        "METEOROLOGICAL_DJF", "EXTENDED_COLD_NDJFM", "HYDROLOGICAL_OCT_MAY"
    ] = "METEOROLOGICAL_DJF",
    period_start_year: int = 2021,
    period_end_year: int = 2025,
) -> WinterSeasonAssignment:
    """Assign cross-year winter season without splitting Dec/Jan episodes."""
    m = obs_date.month
    y = obs_date.year
    if scheme == "METEOROLOGICAL_DJF":
        if m == 12:
            sy = y + 1
        elif m in (1, 2):
            sy = y
        else:
            return WinterSeasonAssignment(
                observation_date=obs_date,
                season_scheme=scheme,
                is_in_season=False,
                boundary_status="OUT_OF_SEASON",
            )
        prefix = "DJF"
    elif scheme == "EXTENDED_COLD_NDJFM":
        if m in (11, 12):
            sy = y + 1
        elif m in (1, 2, 3):
            sy = y
        else:
            return WinterSeasonAssignment(
                observation_date=obs_date,
                season_scheme=scheme,
                is_in_season=False,
                boundary_status="OUT_OF_SEASON",
            )
        prefix = "NDJFM"
    else:
        if m >= 10:
            sy = y + 1
        elif m <= 5:
            sy = y
        else:
            return WinterSeasonAssignment(
                observation_date=obs_date,
                season_scheme=scheme,
                is_in_season=False,
                boundary_status="OUT_OF_SEASON",
            )
        prefix = "HYDRO"

    # Boundary seasons (first Jan/Feb without prior Dec, or final Dec without next Jan/Feb) are PARTIAL
    is_partial = (sy == period_start_year) or (sy > period_end_year)
    return WinterSeasonAssignment(
        observation_date=obs_date,
        season_scheme=scheme,
        season_label=f"{prefix}_{sy}",
        season_year=sy,
        is_in_season=True,
        boundary_status="PARTIAL_BOUNDARY" if is_partial else "COMPLETE_WINDOW",
    )


class SnowDepthChangeRecord(Contract):
    """Consecutive SNWD change — NEVER equated to new snowfall or SWE."""

    station_id: Text
    start_date: date
    end_date: date
    delta_days: Annotated[StrictInt, Field(ge=1)]
    start_depth_cm: FiniteFloat
    end_depth_cm: FiniteFloat
    depth_change_cm: FiniteFloat
    direction: Literal["INCREASE", "DECREASE", "UNCHANGED"]
    implies_snowfall_or_swe: bool = False
    implies_pure_melt: bool = False
    scientific_note: Text = (
        "Observed SNWD delta reflects snowfall, compaction, melt, sublimation, and drift; "
        "NOT equivalent to daily snowfall, SWE, or meltwater volume."
    )


def compute_snow_depth_changes(
    records: list[NormalizedGhcnSnowRecord],
) -> tuple[SnowDepthChangeRecord, ...]:
    """Compute strictly consecutive 1-day SNWD changes enforcing single station, revision & duplicate safety."""
    if not records:
        return ()
    station_ids = {r.station_id for r in records}
    if len(station_ids) > 1:
        raise ValueError(
            f"compute_snow_depth_changes requires a single station_id; received mixed stations: {sorted(station_ids)}"
        )
    revisions = {r.source_revision for r in records}
    if len(revisions) > 1:
        raise ValueError(
            f"compute_snow_depth_changes requires compatible source_revision; received mixed revisions: {sorted(revisions)}"
        )

    by_date: dict[date, list[NormalizedGhcnSnowRecord]] = {}
    for r in records:
        if (
            r.element == "SNWD"
            and r.record_status in ("VALID_MEASURED", "VALID_ZERO")
            and r.value_cm is not None
            and math.isfinite(r.value_cm)
            and r.value_cm >= 0.0
        ):
            by_date.setdefault(r.observation_date, []).append(r)

    # Deduplicate exact duplicates; exclude dates with conflicting duplicate values!
    valid: list[NormalizedGhcnSnowRecord] = []
    for obs_d in sorted(by_date.keys()):
        day_recs = by_date[obs_d]
        distinct_vals = {rec.value_cm for rec in day_recs}
        if len(distinct_vals) > 1:
            # Conflicting duplicate on same station-day -> excluded from consecutive diffs
            continue
        valid.append(day_recs[0])

    out: list[SnowDepthChangeRecord] = []
    for i in range(len(valid) - 1):
        a, b = valid[i], valid[i + 1]
        dd = (b.observation_date - a.observation_date).days
        if dd != 1:
            continue
        assert a.value_cm is not None and b.value_cm is not None
        diff = round(b.value_cm - a.value_cm, 2)
        direction: Literal["INCREASE", "DECREASE", "UNCHANGED"] = (
            "INCREASE" if diff > 0 else ("DECREASE" if diff < 0 else "UNCHANGED")
        )
        out.append(
            SnowDepthChangeRecord(
                station_id=a.station_id,
                start_date=a.observation_date,
                end_date=b.observation_date,
                delta_days=1,
                start_depth_cm=a.value_cm,
                end_depth_cm=b.value_cm,
                depth_change_cm=diff,
                direction=direction,
            )
        )
    return tuple(out)


class SnowReportingBiasSummary(Contract):
    """Explicit reporting-bias audit distinguishing event-only reporting from complete zero/nonzero coverage."""

    period_label: Text
    expected_station_days: Annotated[StrictInt, Field(ge=0)]
    reported_station_days: Annotated[StrictInt, Field(ge=0)]
    unique_valid_station_days: Annotated[StrictInt, Field(ge=0)]
    measured_zero_days: Annotated[StrictInt, Field(ge=0)]
    positive_snow_depth_days: Annotated[StrictInt, Field(ge=0)]
    trace_records: Annotated[StrictInt, Field(ge=0)]
    missing_days: Annotated[StrictInt, Field(ge=0)]
    rejected_records: Annotated[StrictInt, Field(ge=0)]
    duplicate_records: Annotated[StrictInt, Field(ge=0)]
    snow_covered_fraction_among_observed: FiniteFloat | None = None
    full_period_snow_cover_fraction_eligible: bool = False
    reporting_bias_status: Literal[
        "COMPLETE_ZERO_AND_POSITIVE_REPORTING",
        "EVENT_ONLY_REPORTING_BIAS_SUSPECTED",
        "SPARSE_INCOMPLETE_REPORTING",
        "NOT_AVAILABLE",
    ]
    scientific_note: Text


def evaluate_snow_reporting_bias(
    *,
    period_label: str,
    expected_station_days: int,
    unique_valid_station_days: int,
    measured_zero_days: int,
    positive_snow_depth_days: int,
    trace_records: int,
    rejected_records: int,
    duplicate_records: int,
) -> SnowReportingBiasSummary:
    """Assess SNWD reporting completeness and event-only reporting bias."""
    reported = unique_valid_station_days + trace_records + rejected_records
    missing = max(0, expected_station_days - reported)
    if unique_valid_station_days == 0:
        return SnowReportingBiasSummary(
            period_label=period_label,
            expected_station_days=expected_station_days,
            reported_station_days=reported,
            unique_valid_station_days=0,
            measured_zero_days=0,
            positive_snow_depth_days=0,
            trace_records=trace_records,
            missing_days=missing,
            rejected_records=rejected_records,
            duplicate_records=duplicate_records,
            snow_covered_fraction_among_observed=None,
            full_period_snow_cover_fraction_eligible=False,
            reporting_bias_status="NOT_AVAILABLE",
            scientific_note="No valid SNWD records available in period.",
        )

    frac_obs = round(positive_snow_depth_days / unique_valid_station_days, 4)
    completeness = (
        unique_valid_station_days / expected_station_days
        if expected_station_days > 0
        else 0.0
    )
    if measured_zero_days == 0 and missing > 0:
        bias_status: Literal[
            "COMPLETE_ZERO_AND_POSITIVE_REPORTING",
            "EVENT_ONLY_REPORTING_BIAS_SUSPECTED",
            "SPARSE_INCOMPLETE_REPORTING",
            "NOT_AVAILABLE",
        ] = "EVENT_ONLY_REPORTING_BIAS_SUSPECTED"
        eligible = False
        note = (
            "Zero measured_zero_days alongside missing days indicates event-only/seasonal reporting bias; "
            "100% positive among reported days does NOT mean continuous snow cover!"
        )
    elif completeness >= 0.80:
        bias_status = "COMPLETE_ZERO_AND_POSITIVE_REPORTING"
        eligible = True
        note = "High completeness with both zero and positive SNWD reports."
    else:
        bias_status = "SPARSE_INCOMPLETE_REPORTING"
        eligible = False
        note = "Incomplete reporting (<80% expected days); missing days are NEVER assumed snow-free."

    return SnowReportingBiasSummary(
        period_label=period_label,
        expected_station_days=expected_station_days,
        reported_station_days=reported,
        unique_valid_station_days=unique_valid_station_days,
        measured_zero_days=measured_zero_days,
        positive_snow_depth_days=positive_snow_depth_days,
        trace_records=trace_records,
        missing_days=missing,
        rejected_records=rejected_records,
        duplicate_records=duplicate_records,
        snow_covered_fraction_among_observed=frac_obs,
        full_period_snow_cover_fraction_eligible=eligible,
        reporting_bias_status=bias_status,
        scientific_note=note,
    )


# ---------------------------------------------------------------------------
# 3. ISD Present-Weather Parser (Separate WMO 4677 MW / WMO 4680 AW / AU Tables)
# ---------------------------------------------------------------------------

# WMO Code Table 4677 (Manual Present Weather: MW1..MW4)
WMO_4677_MW_TABLE: dict[str, tuple[str, str]] = {
    "04": ("HAZE_SMOKE", "Visibility reduced by smoke"),
    "05": ("HAZE_DRY", "Dry haze"),
    "06": (
        "MINERAL_DUST_SUSPENSION",
        "Widespread dust in suspension, not raised by wind",
    ),
    "07": ("BLOWING_DUST_OR_SAND", "Dust or sand raised by wind at or near station"),
    "08": ("DUST_WHIRLS", "Well-developed dust or sand whirl(s)"),
    "09": ("DUST_STORM_DISTANT", "Duststorm or sandstorm within sight or in past hour"),
    "10": ("MIST", "Mist (visibility >= 1000 m)"),
    "11": ("SHALLOW_FOG", "Patches of shallow fog or ice fog"),
    "12": ("SHALLOW_FOG", "More or less continuous shallow fog or ice fog"),
    "24": ("RECENT_FREEZING_PRECIP", "Freezing drizzle or freezing rain in past hour"),
    "28": ("RECENT_FOG", "Fog or ice fog in past hour"),
    "30": ("DUST_STORM", "Slight or moderate duststorm or sandstorm, decreased"),
    "31": ("DUST_STORM", "Slight or moderate duststorm or sandstorm, no change"),
    "32": ("DUST_STORM", "Slight or moderate duststorm or sandstorm, increased"),
    "33": ("SEVERE_DUST_STORM", "Severe duststorm or sandstorm, decreased"),
    "34": ("SEVERE_DUST_STORM", "Severe duststorm or sandstorm, no change"),
    "35": ("SEVERE_DUST_STORM", "Severe duststorm or sandstorm, increased"),
    "36": ("DRIFTING_SNOW", "Slight or moderate drifting snow, low"),
    "37": ("DRIFTING_SNOW", "Heavy drifting snow, low"),
    "38": ("BLOWING_SNOW", "Slight or moderate blowing snow, high"),
    "39": ("BLOWING_SNOW", "Heavy blowing snow, high"),
    "40": ("FOG_DISTANCE", "Fog or ice fog at a distance"),
    "41": ("FOG", "Fog or ice fog in patches"),
    "42": ("FOG", "Fog or ice fog, sky visible, thinning"),
    "43": ("FOG", "Fog or ice fog, sky invisible, thinning"),
    "44": ("FOG", "Fog or ice fog, sky visible, no change"),
    "45": ("FOG", "Fog or ice fog, sky invisible, no change"),
    "46": ("FOG", "Fog or ice fog, sky visible, thickening"),
    "47": ("FOG", "Fog or ice fog, sky invisible, thickening"),
    "48": ("FREEZING_FOG", "Fog, depositing rime, sky visible"),
    "49": ("FREEZING_FOG", "Fog, depositing rime, sky invisible"),
    "56": ("FREEZING_DRIZZLE", "Drizzle, freezing, slight"),
    "57": ("FREEZING_DRIZZLE", "Drizzle, freezing, moderate or heavy"),
    "66": ("FREEZING_RAIN", "Rain, freezing, slight"),
    "67": ("FREEZING_RAIN", "Rain, freezing, moderate or heavy"),
    "68": ("MIXED_RAIN_SNOW", "Rain or drizzle and snow, slight"),
    "69": ("MIXED_RAIN_SNOW", "Rain or drizzle and snow, moderate or heavy"),
    "70": ("SNOWFALL", "Intermittent fall of snowflakes, slight"),
    "71": ("SNOWFALL", "Continuous fall of snowflakes, slight"),
    "72": ("SNOWFALL", "Intermittent fall of snowflakes, moderate"),
    "73": ("SNOWFALL", "Continuous fall of snowflakes, moderate"),
    "74": ("SNOWFALL", "Intermittent fall of snowflakes, heavy"),
    "75": ("SNOWFALL", "Continuous fall of snowflakes, heavy"),
    "77": ("SNOW_GRAINS", "Snow grains"),
    "79": ("ICE_PELLETS", "Ice pellets"),
    "83": ("MIXED_RAIN_SNOW_SHOWER", "Shower(s) of rain and snow mixed, slight"),
    "84": (
        "MIXED_RAIN_SNOW_SHOWER",
        "Shower(s) of rain and snow mixed, moderate/heavy",
    ),
    "85": ("SNOW_SHOWER", "Snow shower(s), slight"),
    "86": ("SNOW_SHOWER", "Snow shower(s), moderate or heavy"),
    "87": ("SNOW_PELLETS", "Shower(s) of snow pellets or small hail, slight"),
    "88": ("SNOW_PELLETS", "Shower(s) of snow pellets or small hail, moderate/heavy"),
    "98": (
        "THUNDERSTORM_WITH_DUST",
        "Thunderstorm combined with duststorm or sandstorm",
    ),
}

# WMO Code Table 4680 (Automated Present Weather: AW1..AW4) — STRICTLY SEPARATE FROM 4677!
WMO_4680_AW_TABLE: dict[str, tuple[str, str]] = {
    "04": ("HAZE_OR_SMOKE_AUTO", "Haze or smoke, or dust in suspension (vis >= 1 km)"),
    "05": ("HAZE_OR_SMOKE_AUTO", "Haze or smoke, or dust in suspension (vis < 1 km)"),
    "10": ("MIST", "Mist"),
    "20": ("RECENT_FOG", "Fog in past hour"),
    "22": (
        "RECENT_DRIZZLE_OR_SNOW_GRAINS",
        "Drizzle (not freezing) or snow grains in past hour",
    ),
    "23": ("RECENT_RAIN", "Rain (not freezing) in past hour"),
    "24": ("RECENT_SNOW", "Snow in past hour (WMO 4680)"),
    "25": ("RECENT_FREEZING_PRECIP", "Freezing drizzle or freezing rain in past hour"),
    "27": ("BLOWING_OR_DRIFTING_SNOW_OR_SAND", "Blowing or drifting snow or sand"),
    "28": ("BLOWING_DUST_OR_SAND", "Blowing or drifting snow or sand, vis >= 1 km"),
    "29": ("BLOWING_DUST_OR_SAND", "Blowing or drifting snow or sand, vis < 1 km"),
    "30": ("FOG", "Fog"),
    "31": ("FOG", "Fog or ice fog in patches"),
    "32": ("FOG", "Fog or ice fog, thinning"),
    "33": ("FOG", "Fog or ice fog, no appreciable change"),
    "34": ("FOG", "Fog or ice fog, thickening"),
    "35": ("FREEZING_FOG", "Fog, depositing rime"),
    "54": ("FREEZING_DRIZZLE", "Drizzle, freezing, slight"),
    "55": ("FREEZING_DRIZZLE", "Drizzle, freezing, moderate"),
    "56": ("FREEZING_DRIZZLE", "Drizzle, freezing, heavy"),
    "64": ("FREEZING_RAIN", "Rain, freezing, slight"),
    "65": ("FREEZING_RAIN", "Rain, freezing, moderate"),
    "66": ("FREEZING_RAIN", "Rain, freezing, heavy"),
    "67": (
        "MIXED_RAIN_SNOW",
        "Rain (or drizzle) and snow, slight (WMO 4680 != MW 67!)",
    ),
    "68": ("MIXED_RAIN_SNOW", "Rain (or drizzle) and snow, moderate or heavy"),
    "71": ("SNOWFALL", "Snow, slight"),
    "72": ("SNOWFALL", "Snow, moderate"),
    "73": ("SNOWFALL", "Snow, heavy"),
    "74": ("ICE_PELLETS", "Ice pellets, slight"),
    "75": ("ICE_PELLETS", "Ice pellets, moderate"),
    "76": ("ICE_PELLETS", "Ice pellets, heavy"),
    "77": ("SNOW_GRAINS", "Snow grains"),
    "85": ("SNOW_SHOWER", "Snow shower(s) or intermittent snow, slight"),
    "86": ("SNOW_SHOWER", "Snow shower(s) or intermittent snow, moderate"),
    "87": ("SNOW_SHOWER", "Snow shower(s) or intermittent snow, heavy"),
}


class ParsedPresentWeatherRecord(Contract):
    """Code-system-explicit ISD present-weather record with QC eligibility, AU structure & spatial relation."""

    station_id: Text
    observation_time_utc: Text
    raw_field_name: Text
    raw_weather_code: Text
    code_system: Literal["WMO_4677_MANUAL_MW", "WMO_4680_AUTOMATED_AW", "NOAA_ISD_AU"]
    source_report_type: Text = "UNKNOWN"
    provider_qc_flag: Text | None = None
    scientific_eligibility: Literal[
        "ELIGIBLE",
        "UNASSESSED_QC",
        "REJECTED_QUALITY_FLAG",
        "UNSUPPORTED_FIELD_STRUCTURE",
        "MALFORMED_FIELD",
    ] = "ELIGIBLE"
    temporal_qualifier: Literal[
        "PRESENT_WEATHER", "RECENT_OR_PAST_WEATHER", "UNKNOWN"
    ] = "PRESENT_WEATHER"
    spatial_relation_to_station: Literal[
        "AT_STATION", "IN_VICINITY_OR_DISTANCE", "UNKNOWN"
    ] = "AT_STATION"
    normalized_phenomenon: Text
    code_description: Text
    is_unknown_code: bool = False
    source_revision: Text = "noaa-isd-global-hourly"


_ISD_PASS_QC = frozenset({"0", "1", "4", "5"})
_ISD_REJECT_QC = frozenset({"2", "3", "6", "7"})


def parse_isd_present_weather_field(
    *,
    station_id: str,
    observation_time_utc: str,
    raw_field_name: str,
    raw_value: str,
    source_report_type: str = "UNKNOWN",
    source_revision: str = "noaa-isd-global-hourly",
) -> ParsedPresentWeatherRecord:
    """Parse ISD MW/AW/AU present-weather field enforcing QC eligibility, AU compound guard, and spatial relation."""
    if raw_field_name.startswith("AU"):
        return ParsedPresentWeatherRecord(
            station_id=station_id,
            observation_time_utc=observation_time_utc,
            raw_field_name=raw_field_name,
            raw_weather_code=raw_value.strip()[:32] or "EMPTY",
            code_system="NOAA_ISD_AU",
            source_report_type=source_report_type,
            scientific_eligibility="UNSUPPORTED_FIELD_STRUCTURE",
            temporal_qualifier="UNKNOWN",
            spatial_relation_to_station="UNKNOWN",
            normalized_phenomenon="UNSUPPORTED_AU_COMPOUND_FIELD",
            code_description="NOAA ISD AU compound field (intensity,desc,precip,obsc,other,comb,qc) not parsed as 2-digit WMO.",
            is_unknown_code=True,
            source_revision=source_revision,
        )

    parts = [p.strip() for p in raw_value.split(",")]
    if not parts or not parts[0]:
        return ParsedPresentWeatherRecord(
            station_id=station_id,
            observation_time_utc=observation_time_utc,
            raw_field_name=raw_field_name,
            raw_weather_code="EMPTY",
            code_system="WMO_4677_MANUAL_MW"
            if raw_field_name.startswith("MW")
            else "WMO_4680_AUTOMATED_AW",
            source_report_type=source_report_type,
            scientific_eligibility="MALFORMED_FIELD",
            temporal_qualifier="UNKNOWN",
            spatial_relation_to_station="UNKNOWN",
            normalized_phenomenon="MALFORMED_WEATHER_FIELD",
            code_description="Empty or malformed present-weather field.",
            is_unknown_code=True,
            source_revision=source_revision,
        )

    raw_code = parts[0].zfill(2) if parts[0].isdigit() else parts[0]
    qc_flag = (parts[1] if len(parts) > 1 else "") or None

    if qc_flag in _ISD_REJECT_QC:
        eligibility: Literal[
            "ELIGIBLE",
            "UNASSESSED_QC",
            "REJECTED_QUALITY_FLAG",
            "UNSUPPORTED_FIELD_STRUCTURE",
            "MALFORMED_FIELD",
        ] = "REJECTED_QUALITY_FLAG"
    elif qc_flag in _ISD_PASS_QC:
        eligibility = "ELIGIBLE"
    else:
        eligibility = "UNASSESSED_QC"

    if raw_field_name.startswith("MW"):
        code_sys: Literal[
            "WMO_4677_MANUAL_MW", "WMO_4680_AUTOMATED_AW", "NOAA_ISD_AU"
        ] = "WMO_4677_MANUAL_MW"
        entry = WMO_4677_MW_TABLE.get(raw_code)
    elif raw_field_name.startswith("AW"):
        code_sys = "WMO_4680_AUTOMATED_AW"
        entry = WMO_4680_AW_TABLE.get(raw_code)
    else:
        raise ValueError(
            f"Unsupported ISD present-weather field name: {raw_field_name}"
        )

    if entry is None:
        return ParsedPresentWeatherRecord(
            station_id=station_id,
            observation_time_utc=observation_time_utc,
            raw_field_name=raw_field_name,
            raw_weather_code=raw_code,
            code_system=code_sys,
            source_report_type=source_report_type,
            provider_qc_flag=qc_flag,
            scientific_eligibility=eligibility,
            temporal_qualifier="UNKNOWN",
            spatial_relation_to_station="UNKNOWN",
            normalized_phenomenon="UNKNOWN_OR_UNMAPPED_WEATHER_CODE",
            code_description=f"Unmapped or non-winter/non-obscuration code {raw_code} in {code_sys}",
            is_unknown_code=True,
            source_revision=source_revision,
        )

    phenom = entry[0]
    temp_qual: Literal["PRESENT_WEATHER", "RECENT_OR_PAST_WEATHER", "UNKNOWN"] = (
        "RECENT_OR_PAST_WEATHER" if phenom.startswith("RECENT_") else "PRESENT_WEATHER"
    )
    spatial_rel: Literal["AT_STATION", "IN_VICINITY_OR_DISTANCE", "UNKNOWN"] = (
        "IN_VICINITY_OR_DISTANCE"
        if phenom in ("FOG_DISTANCE", "DUST_STORM_DISTANT")
        else "AT_STATION"
    )

    return ParsedPresentWeatherRecord(
        station_id=station_id,
        observation_time_utc=observation_time_utc,
        raw_field_name=raw_field_name,
        raw_weather_code=raw_code,
        code_system=code_sys,
        source_report_type=source_report_type,
        provider_qc_flag=qc_flag,
        scientific_eligibility=eligibility,
        temporal_qualifier=temp_qual,
        spatial_relation_to_station=spatial_rel,
        normalized_phenomenon=phenom,
        code_description=entry[1],
        is_unknown_code=False,
        source_revision=source_revision,
    )


def deduplicate_observation_phenomena(
    records: list[ParsedPresentWeatherRecord],
) -> tuple[ParsedPresentWeatherRecord, ...]:
    """Deduplicate identical phenomena reported across MW1/MW2/AW1 for the same station and timestamp."""
    seen: set[tuple[str, str, str]] = set()
    unique: list[ParsedPresentWeatherRecord] = []
    for rec in records:
        if rec.scientific_eligibility != "ELIGIBLE":
            continue
        key = (rec.station_id, rec.observation_time_utc, rec.normalized_phenomenon)
        if key not in seen:
            seen.add(key)
            unique.append(rec)
    return tuple(unique)


# ---------------------------------------------------------------------------
# 4. Visibility Scientific QA & Fog Engine + Irregular Episode Support
# ---------------------------------------------------------------------------

LOW_VISIBILITY_RESEARCH_THRESHOLDS_M: tuple[int, ...] = (1000, 500, 200, 50)


class VisibilityQualityRecord(Contract):
    """ISD VIS mandatory section record with explicit cap evidence, QC eligibility, and variability."""

    station_id: Text
    observation_time_utc: Text
    visibility_m: Annotated[StrictInt, Field(ge=0)] | None = None
    known_sensor_cap_m: Annotated[StrictInt, Field(gt=0)] | None = None
    cap_evidence: Literal["PROVIDER_DOCUMENTED_CAP", "UNVERIFIED_NO_CAP_METADATA"] = (
        "UNVERIFIED_NO_CAP_METADATA"
    )
    right_censored_lower_bound_m: Annotated[StrictInt, Field(ge=0)] | None = None
    quality_flag: Text | None = None
    variability_flag: Text | None = None
    variability_qc_flag: Text | None = None
    scientific_eligibility: Literal[
        "ELIGIBLE",
        "ELIGIBLE_RIGHT_CENSORED",
        "UNASSESSED_QC",
        "REJECTED_QUALITY_FLAG",
        "MISSING_SENTINEL",
        "INVALID_FORMAT",
    ] = "ELIGIBLE"
    status: Literal[
        "VALID_MEASURED",
        "RIGHT_CENSORED_SENSOR_CAP",
        "UNASSESSED_QC",
        "MISSING_SENTINEL",
        "REJECTED_QUALITY_FLAG",
        "INVALID_FORMAT",
    ]
    below_1000m: bool = False
    below_500m: bool = False
    below_200m: bool = False
    below_50m: bool = False
    cause_inferred_from_visibility: bool = False
    policy_version: Text = MET7_VISIBILITY_POLICY_VERSION


def normalize_isd_visibility(
    *,
    station_id: str,
    observation_time_utc: str,
    raw_vis: str | None,
    known_sensor_cap_m: int | None = None,
) -> VisibilityQualityRecord:
    """Parse ISD VIS mandatory field (dist,qc,var,var_qc) without assuming an undocumented 30 km cap."""
    cleaned = (raw_vis or "").strip()
    if not cleaned:
        return VisibilityQualityRecord(
            station_id=station_id,
            observation_time_utc=observation_time_utc,
            scientific_eligibility="MISSING_SENTINEL",
            status="MISSING_SENTINEL",
        )
    parts = [p.strip() for p in cleaned.split(",")]
    dist_s = parts[0] if len(parts) > 0 else ""
    qc = (parts[1] if len(parts) > 1 else "") or None
    var = (parts[2] if len(parts) > 2 else "") or None
    var_qc = (parts[3] if len(parts) > 3 else "") or None

    if dist_s == "999999" or not dist_s.isdigit():
        st: Literal["MISSING_SENTINEL", "INVALID_FORMAT"] = (
            "MISSING_SENTINEL" if dist_s == "999999" else "INVALID_FORMAT"
        )
        return VisibilityQualityRecord(
            station_id=station_id,
            observation_time_utc=observation_time_utc,
            quality_flag=qc,
            variability_flag=var,
            variability_qc_flag=var_qc,
            scientific_eligibility=st,
            status=st,
        )
    if qc in _ISD_REJECT_QC:
        return VisibilityQualityRecord(
            station_id=station_id,
            observation_time_utc=observation_time_utc,
            quality_flag=qc,
            variability_flag=var,
            variability_qc_flag=var_qc,
            scientific_eligibility="REJECTED_QUALITY_FLAG",
            status="REJECTED_QUALITY_FLAG",
        )

    vis_m = int(dist_s)
    if qc not in _ISD_PASS_QC:
        return VisibilityQualityRecord(
            station_id=station_id,
            observation_time_utc=observation_time_utc,
            visibility_m=vis_m,
            known_sensor_cap_m=known_sensor_cap_m,
            cap_evidence="PROVIDER_DOCUMENTED_CAP"
            if known_sensor_cap_m is not None
            else "UNVERIFIED_NO_CAP_METADATA",
            quality_flag=qc,
            variability_flag=var,
            variability_qc_flag=var_qc,
            scientific_eligibility="UNASSESSED_QC",
            status="UNASSESSED_QC",
            below_1000m=vis_m < 1000,
            below_500m=vis_m < 500,
            below_200m=vis_m < 200,
            below_50m=vis_m < 50,
        )

    is_capped = known_sensor_cap_m is not None and vis_m >= known_sensor_cap_m
    return VisibilityQualityRecord(
        station_id=station_id,
        observation_time_utc=observation_time_utc,
        visibility_m=vis_m,
        known_sensor_cap_m=known_sensor_cap_m,
        cap_evidence="PROVIDER_DOCUMENTED_CAP"
        if known_sensor_cap_m is not None
        else "UNVERIFIED_NO_CAP_METADATA",
        right_censored_lower_bound_m=known_sensor_cap_m if is_capped else None,
        quality_flag=qc,
        variability_flag=var,
        variability_qc_flag=var_qc,
        scientific_eligibility="ELIGIBLE_RIGHT_CENSORED" if is_capped else "ELIGIBLE",
        status="RIGHT_CENSORED_SENSOR_CAP" if is_capped else "VALID_MEASURED",
        below_1000m=vis_m < 1000,
        below_500m=vis_m < 500,
        below_200m=vis_m < 200,
        below_50m=vis_m < 50,
    )


class FogClassificationResult(Contract):
    """Strict separation between observed fog/freezing fog, mist, low visibility, and thermodynamic environment."""

    station_id: Text
    observation_time_utc: Text
    classification: Literal[
        "OBSERVED_FREEZING_FOG",
        "OBSERVED_FOG_PRESENT_WEATHER",
        "OBSERVED_SHALLOW_FOG",
        "OBSERVED_FOG_IN_DISTANCE",
        "OBSERVED_MIST",
        "LOW_VISIBILITY_NON_FOG_CAUSE",
        "LOW_VISIBILITY_UNKNOWN_CAUSE",
        "THERMODYNAMIC_FOG_FAVORABLE_ENVIRONMENT",
        "NO_FOG_EVIDENCE",
        "PHYSICAL_QC_CONFLICT_TD_GT_T",
    ]
    visibility_m: StrictInt | None = None
    temp_2m_c: FiniteFloat | None = None
    dewpoint_2m_c: FiniteFloat | None = None
    dewpoint_depression_c: FiniteFloat | None = None
    present_weather_phenomenon: Text | None = None
    is_observed_fog_event: bool
    scientific_note: Text


def classify_fog_and_visibility(
    *,
    station_id: str,
    observation_time_utc: str,
    visibility_m: int | None,
    temp_2m_c: float | None,
    dewpoint_2m_c: float | None,
    present_weather_phenomenon: str | None = None,
    td_gt_t_tolerance_c: float = 0.2,
) -> FogClassificationResult:
    """Classify fog evidence without conflating dew-point depression or precipitation/dust low visibility with fog."""
    dpd: float | None = None
    if temp_2m_c is not None and dewpoint_2m_c is not None:
        if dewpoint_2m_c > temp_2m_c + td_gt_t_tolerance_c:
            return FogClassificationResult(
                station_id=station_id,
                observation_time_utc=observation_time_utc,
                classification="PHYSICAL_QC_CONFLICT_TD_GT_T",
                visibility_m=visibility_m,
                temp_2m_c=temp_2m_c,
                dewpoint_2m_c=dewpoint_2m_c,
                dewpoint_depression_c=round(temp_2m_c - dewpoint_2m_c, 2),
                present_weather_phenomenon=present_weather_phenomenon,
                is_observed_fog_event=False,
                scientific_note=f"Dew point ({dewpoint_2m_c} C) exceeds air temperature ({temp_2m_c} C) beyond sensor tolerance.",
            )
        dpd = round(max(0.0, temp_2m_c - dewpoint_2m_c), 2)

    pw = (present_weather_phenomenon or "").upper()
    if pw == "FREEZING_FOG":
        return FogClassificationResult(
            station_id=station_id,
            observation_time_utc=observation_time_utc,
            classification="OBSERVED_FREEZING_FOG",
            visibility_m=visibility_m,
            temp_2m_c=temp_2m_c,
            dewpoint_2m_c=dewpoint_2m_c,
            dewpoint_depression_c=dpd,
            present_weather_phenomenon=pw,
            is_observed_fog_event=True,
            scientific_note="Direct station present-weather freezing fog report.",
        )
    if pw == "FOG":
        return FogClassificationResult(
            station_id=station_id,
            observation_time_utc=observation_time_utc,
            classification="OBSERVED_FOG_PRESENT_WEATHER",
            visibility_m=visibility_m,
            temp_2m_c=temp_2m_c,
            dewpoint_2m_c=dewpoint_2m_c,
            dewpoint_depression_c=dpd,
            present_weather_phenomenon=pw,
            is_observed_fog_event=True,
            scientific_note="Direct at-station present-weather fog report.",
        )
    if pw == "SHALLOW_FOG":
        return FogClassificationResult(
            station_id=station_id,
            observation_time_utc=observation_time_utc,
            classification="OBSERVED_SHALLOW_FOG",
            visibility_m=visibility_m,
            temp_2m_c=temp_2m_c,
            dewpoint_2m_c=dewpoint_2m_c,
            dewpoint_depression_c=dpd,
            present_weather_phenomenon=pw,
            is_observed_fog_event=True,
            scientific_note="Observed shallow fog (distinct from deep/obscuring fog).",
        )
    if pw == "FOG_DISTANCE":
        return FogClassificationResult(
            station_id=station_id,
            observation_time_utc=observation_time_utc,
            classification="OBSERVED_FOG_IN_DISTANCE",
            visibility_m=visibility_m,
            temp_2m_c=temp_2m_c,
            dewpoint_2m_c=dewpoint_2m_c,
            dewpoint_depression_c=dpd,
            present_weather_phenomenon=pw,
            is_observed_fog_event=False,
            scientific_note="Fog observed at a distance (MW 40); NOT equated to at-station fog.",
        )
    if pw == "MIST":
        return FogClassificationResult(
            station_id=station_id,
            observation_time_utc=observation_time_utc,
            classification="OBSERVED_MIST",
            visibility_m=visibility_m,
            temp_2m_c=temp_2m_c,
            dewpoint_2m_c=dewpoint_2m_c,
            dewpoint_depression_c=dpd,
            present_weather_phenomenon=pw,
            is_observed_fog_event=False,
            scientific_note="Observed mist (distinct from <1000 m fog).",
        )
    if visibility_m is not None and visibility_m < 1000:
        if any(
            k in pw
            for k in ("SNOW", "RAIN", "DUST", "SAND", "SMOKE", "HAZE", "DRIZZLE")
        ):
            return FogClassificationResult(
                station_id=station_id,
                observation_time_utc=observation_time_utc,
                classification="LOW_VISIBILITY_NON_FOG_CAUSE",
                visibility_m=visibility_m,
                temp_2m_c=temp_2m_c,
                dewpoint_2m_c=dewpoint_2m_c,
                dewpoint_depression_c=dpd,
                present_weather_phenomenon=pw,
                is_observed_fog_event=False,
                scientific_note=f"Low visibility ({visibility_m} m) attributed to non-fog weather ({pw}); NOT classified as fog.",
            )
        return FogClassificationResult(
            station_id=station_id,
            observation_time_utc=observation_time_utc,
            classification="LOW_VISIBILITY_UNKNOWN_CAUSE",
            visibility_m=visibility_m,
            temp_2m_c=temp_2m_c,
            dewpoint_2m_c=dewpoint_2m_c,
            dewpoint_depression_c=dpd,
            present_weather_phenomenon=pw or None,
            is_observed_fog_event=False,
            scientific_note=f"Visibility {visibility_m} m < 1000 m without fog weather code; cause NOT inferred as fog.",
        )
    if dpd is not None and dpd <= 2.0:
        return FogClassificationResult(
            station_id=station_id,
            observation_time_utc=observation_time_utc,
            classification="THERMODYNAMIC_FOG_FAVORABLE_ENVIRONMENT",
            visibility_m=visibility_m,
            temp_2m_c=temp_2m_c,
            dewpoint_2m_c=dewpoint_2m_c,
            dewpoint_depression_c=dpd,
            present_weather_phenomenon=pw or None,
            is_observed_fog_event=False,
            scientific_note="Small dew-point depression (T-Td <= 2 C) is fog-favorable environment only, NOT observed fog.",
        )
    return FogClassificationResult(
        station_id=station_id,
        observation_time_utc=observation_time_utc,
        classification="NO_FOG_EVIDENCE",
        visibility_m=visibility_m,
        temp_2m_c=temp_2m_c,
        dewpoint_2m_c=dewpoint_2m_c,
        dewpoint_depression_c=dpd,
        present_weather_phenomenon=pw or None,
        is_observed_fog_event=False,
        scientific_note="No fog observation or low-visibility evidence.",
    )


class FogEpisodeTemporalSummary(Contract):
    """Irregular-observation temporal support for fog reports (never assumes continuity between point SYNOP/METAR)."""

    station_id: Text
    source_revision: Text = "noaa-isd-global-hourly"
    report_count: Annotated[StrictInt, Field(ge=1)]
    duplicate_timestamp_count: Annotated[StrictInt, Field(ge=0)] = 0
    start_time_utc: Text
    end_time_utc: Text
    report_span_hours: FiniteFloat = 0.0
    max_inter_report_gap_hours: FiniteFloat | None = None
    temporal_support_class: Literal[
        "INDIVIDUAL_OBSERVED_FOG_REPORT",
        "VERIFIED_CONTINUOUS_FOG_INTERVAL",
        "IRREGULAR_FOG_OBSERVATION_SEQUENCE",
        "FOG_CONTINUITY_UNKNOWN",
    ]
    supported_continuous_duration_hours: FiniteFloat | None = None
    scientific_note: Text


def evaluate_irregular_fog_episode(
    station_id: str,
    fog_timestamps_utc: list[datetime],
    *,
    source_revision: str = "noaa-isd-global-hourly",
    max_continuous_gap_hours: float = 1.5,
    continuous_measurement_support_verified: bool = False,
) -> FogEpisodeTemporalSummary:
    """Assess fog episode continuity: point SYNOP/METAR gaps alone NEVER prove continuous fog duration."""
    if not fog_timestamps_utc:
        raise ValueError("fog_timestamps_utc cannot be empty")
    for dt in fog_timestamps_utc:
        if dt.tzinfo is None or dt.utcoffset() is None:
            raise ValueError(
                f"fog_timestamps_utc requires timezone-aware UTC datetimes; received naive: {dt}"
            )
    sorted_all = sorted(fog_timestamps_utc)
    unique_ts: list[datetime] = []
    for dt in sorted_all:
        if not unique_ts or dt != unique_ts[-1]:
            unique_ts.append(dt)
    dup_count = len(sorted_all) - len(unique_ts)

    if len(unique_ts) == 1:
        return FogEpisodeTemporalSummary(
            station_id=station_id,
            source_revision=source_revision,
            report_count=1,
            duplicate_timestamp_count=dup_count,
            start_time_utc=unique_ts[0].isoformat(),
            end_time_utc=unique_ts[0].isoformat(),
            report_span_hours=0.0,
            temporal_support_class="INDIVIDUAL_OBSERVED_FOG_REPORT",
            supported_continuous_duration_hours=None,
            scientific_note="Single unique fog report; continuous duration cannot be inferred.",
        )

    gaps = [
        (unique_ts[i + 1] - unique_ts[i]).total_seconds() / 3600.0
        for i in range(len(unique_ts) - 1)
    ]
    max_gap = round(max(gaps), 2)
    span_h = round((unique_ts[-1] - unique_ts[0]).total_seconds() / 3600.0, 2)

    if continuous_measurement_support_verified and max_gap <= max_continuous_gap_hours:
        return FogEpisodeTemporalSummary(
            station_id=station_id,
            source_revision=source_revision,
            report_count=len(unique_ts),
            duplicate_timestamp_count=dup_count,
            start_time_utc=unique_ts[0].isoformat(),
            end_time_utc=unique_ts[-1].isoformat(),
            report_span_hours=span_h,
            max_inter_report_gap_hours=max_gap,
            temporal_support_class="VERIFIED_CONTINUOUS_FOG_INTERVAL",
            supported_continuous_duration_hours=span_h,
            scientific_note="Continuous measurement support verified across entire interval.",
        )
    if max_gap <= max_continuous_gap_hours:
        return FogEpisodeTemporalSummary(
            station_id=station_id,
            source_revision=source_revision,
            report_count=len(unique_ts),
            duplicate_timestamp_count=dup_count,
            start_time_utc=unique_ts[0].isoformat(),
            end_time_utc=unique_ts[-1].isoformat(),
            report_span_hours=span_h,
            max_inter_report_gap_hours=max_gap,
            temporal_support_class="FOG_CONTINUITY_UNKNOWN",
            supported_continuous_duration_hours=None,
            scientific_note=(
                f"Point reports span {span_h} h (max_gap={max_gap} h), but continuous between-report "
                "measurement support is NOT verified; duration remains NULL."
            ),
        )
    return FogEpisodeTemporalSummary(
        station_id=station_id,
        source_revision=source_revision,
        report_count=len(unique_ts),
        duplicate_timestamp_count=dup_count,
        start_time_utc=unique_ts[0].isoformat(),
        end_time_utc=unique_ts[-1].isoformat(),
        report_span_hours=span_h,
        max_inter_report_gap_hours=max_gap,
        temporal_support_class="IRREGULAR_FOG_OBSERVATION_SEQUENCE",
        supported_continuous_duration_hours=None,
        scientific_note=f"Max gap ({max_gap} h) exceeds {max_continuous_gap_hours} h; continuous duration NOT claimed.",
    )


# ---------------------------------------------------------------------------
# 5. Blizzard / Blowing Snow, Wet-Bulb & Freezing Rain Profile Engine
# ---------------------------------------------------------------------------


class BlizzardEvidenceAssessment(Contract):
    """Evidence-class blizzard assessment (never fabricates blizzard from wind+cold alone)."""

    station_id: Text
    observation_time_utc: Text
    evidence_class: Literal[
        "VERIFIED_BLIZZARD",
        "BLIZZARD_CANDIDATE",
        "BLIZZARD_FAVORABLE_CONDITIONS",
        "OBSERVED_BLOWING_SNOW",
        "OBSERVED_DRIFTING_SNOW",
        "NO_BLIZZARD_EVIDENCE",
    ]
    has_snow_or_blowing_snow: bool
    wind_speed_ms: FiniteFloat | None = None
    wind_gust_ms: FiniteFloat | None = None
    visibility_m: StrictInt | None = None
    temp_2m_c: FiniteFloat | None = None
    continuous_duration_hours: FiniteFloat | None = None
    is_official_mgm_threshold: bool = False
    policy_version: Text = MET7_BLIZZARD_POLICY_VERSION
    scientific_note: Text


def evaluate_blizzard_evidence(
    *,
    station_id: str,
    observation_time_utc: str,
    present_weather_phenomenon: str | None,
    wind_speed_ms: float | None,
    wind_gust_ms: float | None = None,
    visibility_m: int | None = None,
    temp_2m_c: float | None = None,
    continuous_duration_hours: float | None = None,
    continuous_coincident_support_verified: bool = False,
) -> BlizzardEvidenceAssessment:
    """Classify blowing snow / blizzard evidence requiring verified coincident snow+wind+vis duration."""
    pw = (present_weather_phenomenon or "").upper()
    is_blowing = pw == "BLOWING_SNOW"
    is_drifting = pw == "DRIFTING_SNOW"
    is_snow = pw in ("SNOWFALL", "SNOW_SHOWER", "BLOWING_SNOW", "DRIFTING_SNOW")
    strong_wind = (wind_speed_ms is not None and wind_speed_ms >= 15.6) or (
        wind_gust_ms is not None and wind_gust_ms >= 15.6
    )
    severe_vis = visibility_m is not None and visibility_m <= 400

    # Never infer blizzard from strong wind + cold alone without snow/blowing snow!
    if not is_snow:
        return BlizzardEvidenceAssessment(
            station_id=station_id,
            observation_time_utc=observation_time_utc,
            evidence_class="NO_BLIZZARD_EVIDENCE",
            has_snow_or_blowing_snow=False,
            wind_speed_ms=wind_speed_ms,
            wind_gust_ms=wind_gust_ms,
            visibility_m=visibility_m,
            temp_2m_c=temp_2m_c,
            continuous_duration_hours=continuous_duration_hours,
            scientific_note="No snowfall or blowing-snow evidence; wind and cold alone NEVER constitute blizzard.",
        )

    if (
        strong_wind
        and severe_vis
        and continuous_coincident_support_verified
        and continuous_duration_hours is not None
        and continuous_duration_hours >= 3.0
    ):
        ev_class: Literal[
            "VERIFIED_BLIZZARD",
            "BLIZZARD_CANDIDATE",
            "BLIZZARD_FAVORABLE_CONDITIONS",
            "OBSERVED_BLOWING_SNOW",
            "OBSERVED_DRIFTING_SNOW",
            "NO_BLIZZARD_EVIDENCE",
        ] = "VERIFIED_BLIZZARD"
        note = "Verified coincident snow + wind >=15.6 m/s + vis <=400 m >=3 h (research NWS-like def; NOT MGM warning)."
    elif strong_wind and severe_vis:
        ev_class = "BLIZZARD_CANDIDATE"
        note = "Snow + strong wind + <=400 m visibility; coincident continuous >=3 h support NOT verified."
    elif strong_wind and (visibility_m is not None and visibility_m <= 1000):
        ev_class = "BLIZZARD_FAVORABLE_CONDITIONS"
        note = "Snow + strong wind + <=1000 m visibility; research favorable conditions only."
    elif is_blowing:
        ev_class = "OBSERVED_BLOWING_SNOW"
        note = "Observed blowing snow present-weather report."
    elif is_drifting:
        ev_class = "OBSERVED_DRIFTING_SNOW"
        note = "Observed low drifting snow present-weather report."
    else:
        ev_class = "NO_BLIZZARD_EVIDENCE"
        note = "Snowfall without strong wind or severe visibility reduction."

    return BlizzardEvidenceAssessment(
        station_id=station_id,
        observation_time_utc=observation_time_utc,
        evidence_class=ev_class,
        has_snow_or_blowing_snow=True,
        wind_speed_ms=wind_speed_ms,
        wind_gust_ms=wind_gust_ms,
        visibility_m=visibility_m,
        temp_2m_c=temp_2m_c,
        continuous_duration_hours=continuous_duration_hours,
        scientific_note=note,
    )


class WetBulbEstimate(Contract):
    """Stull (2011) empirical wet-bulb temperature with explicit validity domain and pressure caveat."""

    temperature_c: FiniteFloat
    relative_humidity_pct: FiniteFloat
    wet_bulb_c: FiniteFloat | None = None
    status: Literal["COMPUTED_EMPIRICAL_APPROXIMATION", "NOT_VALIDATED_OUT_OF_RANGE"]
    method_name: Text = "Stull_2011_JAMC_empirical"
    valid_temp_range_c: Text = "[-20.0, 50.0]"
    valid_rh_range_pct: Text = "[5.0, 99.0]"
    pressure_assumption: Text = "Standard sea-level pressure (~1013.25 hPa); highland pressure bias not corrected."
    is_dry_bulb_zero_equivalent: bool = False


def compute_stull_wet_bulb_c(
    temperature_c: float, relative_humidity_pct: float
) -> WetBulbEstimate:
    """Compute Stull (2011) wet-bulb temperature strictly inside its validated T/RH domain."""
    if not (math.isfinite(temperature_c) and math.isfinite(relative_humidity_pct)):
        raise ValueError("Temperature and RH must be finite")
    if not (-20.0 <= temperature_c <= 50.0 and 5.0 <= relative_humidity_pct <= 99.0):
        return WetBulbEstimate(
            temperature_c=temperature_c,
            relative_humidity_pct=relative_humidity_pct,
            wet_bulb_c=None,
            status="NOT_VALIDATED_OUT_OF_RANGE",
        )
    t = temperature_c
    rh = relative_humidity_pct
    tw = (
        t * math.atan(0.151977 * math.sqrt(rh + 8.313659))
        + math.atan(t + rh)
        - math.atan(rh - 1.676331)
        + 0.00391838 * (rh**1.5) * math.atan(0.023101 * rh)
        - 4.686035
    )
    return WetBulbEstimate(
        temperature_c=round(t, 2),
        relative_humidity_pct=round(rh, 2),
        wet_bulb_c=round(tw, 2),
        status="COMPUTED_EMPIRICAL_APPROXIMATION",
    )


class FreezingRainProfileAssessment(Contract):
    """Freezing-rain vertical thermal profile assessment reusing MET-6R thermal_layers."""

    profile_id: Text
    classification: Literal[
        "OBSERVED_FREEZING_RAIN",
        "OBSERVED_FREEZING_DRIZZLE",
        "OBSERVED_ICE_PELLETS",
        "RAIN_SNOW_MIXED_OBSERVATION",
        "FREEZING_RAIN_FAVORABLE_THERMAL_PROFILE",
        "INSUFFICIENT_VERTICAL_SUPPORT",
        "UNKNOWN_PRECIPITATION_PHASE",
    ]
    surface_temp_c: FiniteFloat | None = None
    surface_wet_bulb_c: FiniteFloat | None = None
    has_elevated_warm_nose: bool = False
    warm_nose_depth_m: FiniteFloat | None = None
    warm_nose_max_temp_c: FiniteFloat | None = None
    near_surface_cold_depth_m: FiniteFloat | None = None
    near_surface_min_temp_c: FiniteFloat | None = None
    precipitation_evidence: bool = False
    is_verified_ground_freezing_rain: bool = False
    policy_version: Text = MET7_FREEZING_RAIN_POLICY_VERSION
    scientific_note: Text


def evaluate_freezing_rain_profile(
    freezing_analysis: FreezingLevelAnalysis,
    *,
    surface_temp_c: float | None,
    surface_wet_bulb_c: float | None = None,
    precipitation_evidence: bool = False,
    observed_present_weather: str | None = None,
) -> FreezingRainProfileAssessment:
    """Assess freezing-rain thermal profile from MET-6R thermal_layers without equating warm nose to verified event."""
    pw = (observed_present_weather or "").upper()
    layers = freezing_analysis.thermal_layers

    has_warm_nose = False
    warm_depth: float | None = None
    warm_max_t: float | None = None
    cold_depth: float | None = None
    cold_min_t: float | None = None

    if len(layers) >= 2 and layers[0].layer_type == "COLD_BELOW_ZERO":
        cold_depth = layers[0].depth_m
        cold_min_t = layers[0].min_temp_c
        for seg in layers[1:]:
            if seg.layer_type == "WARM_ABOVE_ZERO":
                has_warm_nose = True
                warm_depth = seg.depth_m
                warm_max_t = seg.max_temp_c
                break

    if pw == "FREEZING_RAIN":
        return FreezingRainProfileAssessment(
            profile_id=freezing_analysis.profile_id,
            classification="OBSERVED_FREEZING_RAIN",
            surface_temp_c=surface_temp_c,
            surface_wet_bulb_c=surface_wet_bulb_c,
            has_elevated_warm_nose=has_warm_nose,
            warm_nose_depth_m=warm_depth,
            warm_nose_max_temp_c=warm_max_t,
            near_surface_cold_depth_m=cold_depth,
            near_surface_min_temp_c=cold_min_t,
            precipitation_evidence=True,
            is_verified_ground_freezing_rain=True,
            scientific_note="Direct station present-weather freezing rain observation.",
        )
    if pw == "FREEZING_DRIZZLE":
        return FreezingRainProfileAssessment(
            profile_id=freezing_analysis.profile_id,
            classification="OBSERVED_FREEZING_DRIZZLE",
            surface_temp_c=surface_temp_c,
            surface_wet_bulb_c=surface_wet_bulb_c,
            has_elevated_warm_nose=has_warm_nose,
            warm_nose_depth_m=warm_depth,
            warm_nose_max_temp_c=warm_max_t,
            near_surface_cold_depth_m=cold_depth,
            near_surface_min_temp_c=cold_min_t,
            precipitation_evidence=True,
            is_verified_ground_freezing_rain=True,
            scientific_note="Direct station present-weather freezing drizzle observation.",
        )
    if pw == "ICE_PELLETS":
        return FreezingRainProfileAssessment(
            profile_id=freezing_analysis.profile_id,
            classification="OBSERVED_ICE_PELLETS",
            surface_temp_c=surface_temp_c,
            surface_wet_bulb_c=surface_wet_bulb_c,
            has_elevated_warm_nose=has_warm_nose,
            warm_nose_depth_m=warm_depth,
            warm_nose_max_temp_c=warm_max_t,
            near_surface_cold_depth_m=cold_depth,
            near_surface_min_temp_c=cold_min_t,
            precipitation_evidence=True,
            is_verified_ground_freezing_rain=False,
            scientific_note="Observed ice pellets (sleet), distinct from freezing rain.",
        )
    if pw in ("MIXED_RAIN_SNOW", "MIXED_RAIN_SNOW_SHOWER"):
        return FreezingRainProfileAssessment(
            profile_id=freezing_analysis.profile_id,
            classification="RAIN_SNOW_MIXED_OBSERVATION",
            surface_temp_c=surface_temp_c,
            surface_wet_bulb_c=surface_wet_bulb_c,
            has_elevated_warm_nose=has_warm_nose,
            warm_nose_depth_m=warm_depth,
            warm_nose_max_temp_c=warm_max_t,
            near_surface_cold_depth_m=cold_depth,
            near_surface_min_temp_c=cold_min_t,
            precipitation_evidence=True,
            is_verified_ground_freezing_rain=False,
            scientific_note="Observed rain/snow mixed precipitation.",
        )
    if not layers:
        return FreezingRainProfileAssessment(
            profile_id=freezing_analysis.profile_id,
            classification="INSUFFICIENT_VERTICAL_SUPPORT",
            surface_temp_c=surface_temp_c,
            surface_wet_bulb_c=surface_wet_bulb_c,
            precipitation_evidence=precipitation_evidence,
            scientific_note="Insufficient vertical thermal profile support for phase analysis.",
        )
    if has_warm_nose and (surface_temp_c is not None and surface_temp_c <= 0.0):
        return FreezingRainProfileAssessment(
            profile_id=freezing_analysis.profile_id,
            classification="FREEZING_RAIN_FAVORABLE_THERMAL_PROFILE",
            surface_temp_c=surface_temp_c,
            surface_wet_bulb_c=surface_wet_bulb_c,
            has_elevated_warm_nose=True,
            warm_nose_depth_m=warm_depth,
            warm_nose_max_temp_c=warm_max_t,
            near_surface_cold_depth_m=cold_depth,
            near_surface_min_temp_c=cold_min_t,
            precipitation_evidence=precipitation_evidence,
            is_verified_ground_freezing_rain=False,
            scientific_note=(
                "Elevated warm nose over sub-freezing near-surface layer detected; "
                "research environment ONLY, NOT verified ground freezing rain."
            ),
        )
    return FreezingRainProfileAssessment(
        profile_id=freezing_analysis.profile_id,
        classification="UNKNOWN_PRECIPITATION_PHASE",
        surface_temp_c=surface_temp_c,
        surface_wet_bulb_c=surface_wet_bulb_c,
        has_elevated_warm_nose=has_warm_nose,
        warm_nose_depth_m=warm_depth,
        warm_nose_max_temp_c=warm_max_t,
        near_surface_cold_depth_m=cold_depth,
        near_surface_min_temp_c=cold_min_t,
        precipitation_evidence=precipitation_evidence,
        scientific_note="Precipitation phase not validated from profile alone.",
    )


# ---------------------------------------------------------------------------
# 6. Avalanche Cross-Hazard Feature Handoff, Rain-on-Snow & Freeze-Thaw
# ---------------------------------------------------------------------------


class RainOnSnowAndFreezeThawCheck(Contract):
    """Strict meteorological check for rain-on-snow candidates and daily freeze-thaw conditions."""

    entity_id: Text
    observation_date: date
    snowpack_depth_cm: FiniteFloat | None = None
    precipitation_mm: FiniteFloat | None = None
    precipitation_phase_known: bool = False
    tmax_c: FiniteFloat | None = None
    tmin_c: FiniteFloat | None = None
    rain_on_snow_status: Literal[
        "RAIN_ON_SNOW_CANDIDATE_VERIFIED_LIQUID",
        "PRECIP_ON_SNOW_PHASE_UNKNOWN",
        "NOT_APPLICABLE_NO_SNOWPACK",
        "INSUFFICIENT_DATA",
    ]
    freeze_thaw_favorable_day: bool | None = None
    actual_freeze_thaw_cycle_count: None = None
    snowpack_temp_measured: bool = False
    scientific_note: Text


def evaluate_rain_on_snow_and_freeze_thaw(
    *,
    entity_id: str,
    observation_date: date,
    snowpack_depth_cm: float | None,
    precipitation_mm: float | None,
    precipitation_phase_is_liquid: bool | None,
    tmax_c: float | None,
    tmin_c: float | None,
) -> RainOnSnowAndFreezeThawCheck:
    """Evaluate rain-on-snow & freeze-thaw without equating total precip to rain or Tmax/Tmin to cycle count."""
    ft_fav: bool | None = None
    if tmax_c is not None and tmin_c is not None:
        ft_fav = (tmax_c > 0.0) and (tmin_c < 0.0)

    if snowpack_depth_cm is None or precipitation_mm is None:
        ros_status: Literal[
            "RAIN_ON_SNOW_CANDIDATE_VERIFIED_LIQUID",
            "PRECIP_ON_SNOW_PHASE_UNKNOWN",
            "NOT_APPLICABLE_NO_SNOWPACK",
            "INSUFFICIENT_DATA",
        ] = "INSUFFICIENT_DATA"
    elif snowpack_depth_cm <= 0.0:
        ros_status = "NOT_APPLICABLE_NO_SNOWPACK"
    elif precipitation_mm > 0.0 and precipitation_phase_is_liquid is True:
        ros_status = "RAIN_ON_SNOW_CANDIDATE_VERIFIED_LIQUID"
    elif precipitation_mm > 0.0:
        ros_status = "PRECIP_ON_SNOW_PHASE_UNKNOWN"
    else:
        ros_status = "NOT_APPLICABLE_NO_SNOWPACK"

    return RainOnSnowAndFreezeThawCheck(
        entity_id=entity_id,
        observation_date=observation_date,
        snowpack_depth_cm=snowpack_depth_cm,
        precipitation_mm=precipitation_mm,
        precipitation_phase_known=precipitation_phase_is_liquid is not None,
        tmax_c=tmax_c,
        tmin_c=tmin_c,
        rain_on_snow_status=ros_status,
        freeze_thaw_favorable_day=ft_fav,
        scientific_note=(
            "Total precip without phase proof is NOT assumed liquid rain; daily Tmax>0 & Tmin<0 "
            "is a research condition only (2m air T != snowpack T; actual cycle count = NULL)."
        ),
    )


class AvalancheMeteorologicalFeatureHandoff(Contract):
    """Cross-hazard meteorological feature contract for future Türkiye Avalanche Module."""

    entity_id: Text
    valid_date: date
    handoff_version: Text = MET7_AVALANCHE_HANDOFF_VERSION
    new_snowfall_depth_cm: FiniteFloat | None = None
    snow_depth_cm: FiniteFloat | None = None
    snow_water_equivalent_mm: FiniteFloat | None = None
    snow_density_kg_m3: FiniteFloat | None = None
    snowfall_24h_cm: FiniteFloat | None = None
    snowfall_48h_cm: FiniteFloat | None = None
    snowfall_72h_cm: FiniteFloat | None = None
    recent_wind_speed_ms: FiniteFloat | None = None
    recent_wind_direction_deg: FiniteFloat | None = None
    recent_wind_gust_ms: FiniteFloat | None = None
    temp_24h_change_c: FiniteFloat | None = None
    freeze_thaw_favorable_day: bool | None = None
    rain_on_snow_status: Text = "INSUFFICIENT_DATA"
    rapid_warming_flag: bool | None = None
    snow_transport_env_favorable: bool | None = None
    temporal_completeness_ratio: FiniteFloat | None = None
    terrain_elevation_m: FiniteFloat | None = None
    source_spatial_support: Literal["POINT_STATION", "GRID_CELL_MODEL"] = (
        "POINT_STATION"
    )
    avalanche_susceptibility_score: None = None
    snowpack_stability_verified: bool = False
    official_warning: bool = False
    scientific_note: Text = (
        "Meteorological handoff only: SWE/density remain NULL unless directly measured; "
        "wind transport indicator != wind slab or avalanche fracture observation."
    )


# ---------------------------------------------------------------------------
# 7. Winter & Atmospheric Hazard Scientific Readiness (6 Separate Contracts)
# ---------------------------------------------------------------------------


class WinterHazardReadinessRecord(Contract):
    """Per-hazard scientific readiness preserving MODEL_NOT_TRAINED / NOT_MODEL_READY / negative_label_count=0."""

    hazard: Literal[
        "HEAVY_SNOWFALL",
        "BLIZZARD",
        "FREEZING_RAIN",
        "FOG_LOW_VISIBILITY",
        "ATMOSPHERIC_DUST",
        "AVALANCHE_METEOROLOGICAL_HANDOFF",
    ]
    readiness_status: Literal[
        "PARTIAL_OBSERVATION_RESEARCH_ONLY",
        "ENVIRONMENT_AND_STATION_PILOT_ONLY",
        "METADATA_AND_STATION_OBSERVATION_ONLY",
        "FEATURE_CONTRACT_HANDOFF_ONLY",
    ]
    model_status: Literal["MODEL_NOT_TRAINED"] = "MODEL_NOT_TRAINED"
    ml_readiness: Literal["NOT_MODEL_READY"] = "NOT_MODEL_READY"
    negative_label_count: Literal[0] = 0
    official_warning: bool = False
    available_dimensions: tuple[Text, ...]
    missing_or_blocked_dimensions: tuple[Text, ...]
    scientific_limitation: Text


def evaluate_winter_hazard_readiness() -> tuple[WinterHazardReadinessRecord, ...]:
    """Return honest per-hazard scientific readiness for MET-7."""
    return (
        WinterHazardReadinessRecord(
            hazard="HEAVY_SNOWFALL",
            readiness_status="PARTIAL_OBSERVATION_RESEARCH_ONLY",
            available_dimensions=(
                "GHCN-Daily 43/59 stations real SNWD archive (27,490 clean records)",
                "GHCN SNOW/SNWD unit & QC normalization engine + cross-year DJF semantics",
                "Versioned 5/10/20/30 cm research thresholds",
            ),
            missing_or_blocked_dimensions=(
                "GHCN-Daily SNOW (daily new snowfall) is 0/59 stations in Türkiye archive",
                "National SWE & snow density observations",
                "MGM national snow-gauge network (restricted)",
            ),
            scientific_limitation="SNWD cannot be converted into daily new snowfall or SWE without density/compaction data.",
        ),
        WinterHazardReadinessRecord(
            hazard="BLIZZARD",
            readiness_status="ENVIRONMENT_AND_STATION_PILOT_ONLY",
            available_dimensions=(
                "ISD 7-station (14 station-year) VIS, wind, gust, temperature & MW/AW parser",
                "Evidence-class separation (blowing/drifting/candidate/verified)",
            ),
            missing_or_blocked_dimensions=(
                "0 observed MW 36-39 blowing/drifting snow reports in 2023-2024 7-station archive",
                "Continuous multi-hour high-frequency duration proof over mountain passes",
            ),
            scientific_limitation="Strong wind + cold without snow/blowing snow NEVER constitutes a blizzard.",
        ),
        WinterHazardReadinessRecord(
            hazard="FREEZING_RAIN",
            readiness_status="ENVIRONMENT_AND_STATION_PILOT_ONLY",
            available_dimensions=(
                "MET-6R thermal-layer warm-nose vertical profile engine (reused)",
                "ISD WMO 4677 MW 66 real freezing-rain reports (Kütahya 2023-03-13)",
                "Stull (2011) bounded wet-bulb approximation",
            ),
            missing_or_blocked_dimensions=(
                "High-resolution wet-bulb vertical profiles & Bourgouin validation dataset",
                "Independent national icing/glaze impact catalog",
            ),
            scientific_limitation="Warm nose alone != verified ground freezing rain; precipitation phase classification NOT_VALIDATED.",
        ),
        WinterHazardReadinessRecord(
            hazard="FOG_LOW_VISIBILITY",
            readiness_status="PARTIAL_OBSERVATION_RESEARCH_ONLY",
            available_dimensions=(
                "ISD 54,464 valid VIS records (715 < 1000 m), 576 fog & 104 freezing-fog reports",
                "Dew-point depression (T-Td) & irregular-episode temporal support",
            ),
            missing_or_blocked_dimensions=(
                "Continuous sub-hourly visibility series for daily fog duration",
                "National highway/aviation fog impact catalog",
            ),
            scientific_limitation="Low visibility alone does not prove fog; T-Td <= 2 C is environment only.",
        ),
        WinterHazardReadinessRecord(
            hazard="ATMOSPHERIC_DUST",
            readiness_status="METADATA_AND_STATION_OBSERVATION_ONLY",
            available_dimensions=(
                "14 real ISD WMO 4677 dust reports (MW 06/07 at station 17098199999)",
                "CAMS EAC4 / Global / European AQ source & dust variable registry + ADS adapter",
            ),
            missing_or_blocked_dimensions=(
                "Copernicus ADS credentials (~/.adsapirc / ADS_API_KEY) -> AUTH_REQUIRED",
                "Trajectory / source-attribution proof for Sahara vs Mesopotamia",
            ),
            scientific_limitation="Total AOD != mineral dust AOD; PM10 != Saharan dust proof; kg/m2 != ug/m3.",
        ),
        WinterHazardReadinessRecord(
            hazard="AVALANCHE_METEOROLOGICAL_HANDOFF",
            readiness_status="FEATURE_CONTRACT_HANDOFF_ONLY",
            available_dimensions=(
                "16-feature AvalancheMeteorologicalFeatureHandoff contract",
                "Rain-on-snow & freeze-thaw meteorological guardrails",
            ),
            missing_or_blocked_dimensions=(
                "Measured SWE, snow density, snowpack stratigraphy & stability tests",
                "High-elevation mountain-pass meteorological network & avalanche inventory",
            ),
            scientific_limitation="Produces meteorological handoff features ONLY; zero avalanche susceptibility or stability scoring.",
        ),
    )
