"""TSUNAMI-2: Historical Tsunami Inventory, Event Reconciliation, Open-License Field Surveys &
Sea-Level / Tide Gauge Observation Contracts.

Scientific invariants enforced:
- Preserves ancient events, BCE/CE era, calendar system, and exact temporal precision;
  NEVER fabricates 00:00:00Z timestamps for coarse dates.
- Never claims Turkey coastal impact solely from an external event's coordinates; Turkey
  impact requires verified coastal run-up observations or documented field survey evidence.
- Separates all 7 record validity classes (verified instrumental, verified historical,
  field-survey-supported, probable candidate, questionable, invalid, unverified source).
- Cross-provider reconciliation NEVER auto-merges without proof (`auto_merged=False`) and
  NEVER counts duplicate provider entries as independent tsunami events.
- Earthquakes without tsunami records are NEVER labeled as negative tsunami events
  (`negative_tsunami_label_count = 0`).
- Sea-level observations separate raw level, predicted astronomical tide, detrended level,
  residual anomaly, tsunami signal, missing flag, quality flag, and station datum;
  negative wave withdrawals are ALWAYS preserved (never clipped to 0).
- Monthly/annual sea-level archives (e.g., PSMSL) are strictly flagged
  `sampling_resolution_sufficient_for_tsunami = False` and NEVER used to fabricate
  minute-scale wave height or arrival time.
- Institutional restricted sources (HGM TUDES, KOERI, AFAD) remain fail-closed
  (`BLOCKED_PERMISSION_REQUIRED`).
"""

from __future__ import annotations

import math
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

HistoricalRecordClass = Literal[
    "VERIFIED_INSTRUMENTAL_EVENT",
    "VERIFIED_HISTORICAL_EVENT",
    "FIELD_SURVEY_SUPPORTED_EVENT",
    "PROBABLE_CANDIDATE",
    "QUESTIONABLE_EVENT",
    "INVALID_EVENT",
    "UNVERIFIED_SOURCE_RECORD",
]

ALL_HISTORICAL_RECORD_CLASSES: tuple[HistoricalRecordClass, ...] = (
    "VERIFIED_INSTRUMENTAL_EVENT",
    "VERIFIED_HISTORICAL_EVENT",
    "FIELD_SURVEY_SUPPORTED_EVENT",
    "PROBABLE_CANDIDATE",
    "QUESTIONABLE_EVENT",
    "INVALID_EVENT",
    "UNVERIFIED_SOURCE_RECORD",
)

CalendarSystemType = Literal[
    "PROLEPTIC_HISTORICAL_BCE",
    "JULIAN_HISTORICAL_PRE_1582",
    "GREGORIAN_CE",
]

TemporalPrecisionType = Literal[
    "EXACT_UTC_TIMESTAMP",
    "DAY_PRECISION",
    "MONTH_PRECISION",
    "YEAR_ONLY",
]


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class NormalizedHistoricalEvent(_StrictModel):
    event_id: str
    source_id: str
    provider_event_id: str
    record_class: HistoricalRecordClass
    noaa_validity_code: int | None
    cause_code: int | None
    cause_label: str
    year: int
    era: Literal["BCE", "CE"]
    calendar_system: CalendarSystemType
    month: int | None = None
    day: int | None = None
    hour: int | None = None
    minute: int | None = None
    second: float | None = None
    temporal_precision: TemporalPrecisionType
    event_timestamp_utc: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    location_name: str = ""
    country: str = ""
    source_basin: str
    earthquake_magnitude: float | None = None
    max_water_height_m: float | None = None
    runup_count_total: int = Field(default=0, ge=0)
    turkey_runup_count: int = Field(default=0, ge=0)
    turkey_coastal_impact_verified: bool = False
    turkey_impact_evidence_basis: str
    auto_merged: bool = False
    provenance_note: str


class NormalizedRunupObservation(_StrictModel):
    runup_id: str
    source_id: str
    provider_runup_id: str
    event_id: str
    year: int
    era: Literal["BCE", "CE"]
    location_name: str
    country: str
    is_turkey_observation: bool
    latitude: float | None = None
    longitude: float | None = None
    water_height_m: float | None = None
    inundation_distance_m: float | None = None
    arrival_travel_time_min: float | None = None
    measurement_type: str
    vertical_datum: str = "MEAN_SEA_LEVEL_MSL"
    uncertainty_note: str = ""


class AcademicFieldSurveyRecord(_StrictModel):
    survey_record_id: str
    event_reference: str
    event_year: int
    citation: str
    doi: str
    license: str
    license_allows_data_extraction: bool
    extraction_level: Literal["OPEN_LICENSE_VERIFIED_SUMMARY_TABLE", "METADATA_REFERENCE_ONLY"]
    location_name: str
    province_code: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    runup_m: float | None = None
    inundation_distance_m: float | None = None
    inundation_depth_m: float | None = None
    observed_arrival_min: float | None = None
    wave_height_m: float | None = None
    tide_gauge_available: bool = False
    measurement_uncertainty_note: str
    digitized_from_figure: bool = False


class EventReconciliationCandidate(_StrictModel):
    reconciliation_id: str
    primary_event_id: str
    secondary_source_id: str
    secondary_record_id: str
    match_basis: str
    auto_merged: bool = False
    requires_human_scientific_review: bool = True
    provenance_note: str


class SeaLevelObservationPoint(_StrictModel):
    timestamp_utc: str
    raw_sea_level_m: float | None
    predicted_astronomical_tide_m: float | None = None
    detrended_sea_level_m: float | None = None
    residual_sea_level_anomaly_m: float | None = None
    tsunami_signal_m: float | None = None
    missing_observation: bool = False
    quality_flag: Literal["GOOD", "SUSPECT", "MISSING", "UNVERIFIED_RAW"] = "UNVERIFIED_RAW"
    station_datum: str = "LOCAL_TIDE_GAUGE_ZERO"


NOAA_CAUSE_LABELS: dict[int, str] = {
    0: "UNKNOWN",
    1: "EARTHQUAKE",
    2: "QUESTIONABLE_EARTHQUAKE",
    3: "EARTHQUAKE_AND_LANDSLIDE",
    4: "VOLCANO_AND_EARTHQUAKE",
    5: "VOLCANO_EARTHQUAKE_AND_LANDSLIDE",
    6: "VOLCANO",
    7: "VOLCANO_AND_LANDSLIDE",
    8: "LANDSLIDE",
    9: "METEOROLOGICAL_METEOTSUNAMI",
    10: "EXPLOSION",
    11: "ASTRONOMICAL_TIDE",
}

# Verified academic field survey references for key documented Turkish tsunami events.
# Strict license discipline:
# - CC-BY-4.0 NHESS (Dogan et al. 2021) permits verified summary table extraction with attribution.
# - Non-CC-BY / unclear-license publications are strictly METADATA_REFERENCE_ONLY (no figure digitization!).
CURATED_ACADEMIC_FIELD_SURVEYS: tuple[AcademicFieldSurveyRecord, ...] = (
    AcademicFieldSurveyRecord(
        survey_record_id="nhess_2021_dogan_sigacik_kaleici",
        event_reference="2020-10-30 Samos-Izmir (Mw 7.0)",
        event_year=2020,
        citation="Dogan, G. G., Yalciner, A. C., Yuksel, Y., Ulutas, E., Polat, O., Guler, I., et al. (2021). The 30 October 2020 Aegean Sea Tsunami: Post-Event Field Survey Along Turkish Coast. NHESS, 21, 2085-2104.",
        doi="10.5194/nhess-21-2085-2021",
        license="CC-BY-4.0",
        license_allows_data_extraction=True,
        extraction_level="OPEN_LICENSE_VERIFIED_SUMMARY_TABLE",
        location_name="Sigacik / Kaleici (Seferihisar, Izmir)",
        province_code="TR-35",
        latitude=38.194,
        longitude=26.784,
        runup_m=1.9,
        inundation_distance_m=320.0,
        inundation_depth_m=1.5,
        observed_arrival_min=15.0,
        wave_height_m=1.9,
        tide_gauge_available=False,
        measurement_uncertainty_note="Post-event field survey high-water marks (Dogan et al. 2021, CC-BY-4.0); local datum/tide correction uncertainty +-0.2 m; arrival time eyewitness/CCTV constrained.",
        digitized_from_figure=False,
    ),
    AcademicFieldSurveyRecord(
        survey_record_id="nhess_2021_dogan_akarca",
        event_reference="2020-10-30 Samos-Izmir (Mw 7.0)",
        event_year=2020,
        citation="Dogan, G. G., Yalciner, A. C., Yuksel, Y., Ulutas, E., Polat, O., Guler, I., et al. (2021). NHESS, 21, 2085-2104.",
        doi="10.5194/nhess-21-2085-2021",
        license="CC-BY-4.0",
        license_allows_data_extraction=True,
        extraction_level="OPEN_LICENSE_VERIFIED_SUMMARY_TABLE",
        location_name="Akarca (Seferihisar, Izmir)",
        province_code="TR-35",
        latitude=38.174,
        longitude=26.822,
        runup_m=3.8,
        inundation_distance_m=420.0,
        inundation_depth_m=1.8,
        observed_arrival_min=14.0,
        wave_height_m=3.8,
        tide_gauge_available=False,
        measurement_uncertainty_note="Maximum reported field-survey run-up along Turkish coast in Dogan et al. (2021, CC-BY-4.0); watermark uncertainty +-0.25 m.",
        digitized_from_figure=False,
    ),
    AcademicFieldSurveyRecord(
        survey_record_id="nhess_2021_dogan_zeytineli_alacati",
        event_reference="2020-10-30 Samos-Izmir (Mw 7.0)",
        event_year=2020,
        citation="Dogan, G. G., Yalciner, A. C., Yuksel, Y., Ulutas, E., Polat, O., Guler, I., et al. (2021). NHESS, 21, 2085-2021.",
        doi="10.5194/nhess-21-2085-2021",
        license="CC-BY-4.0",
        license_allows_data_extraction=True,
        extraction_level="OPEN_LICENSE_VERIFIED_SUMMARY_TABLE",
        location_name="Zeytineli / Alacati Azmak (Cesme, Izmir)",
        province_code="TR-35",
        latitude=38.235,
        longitude=26.460,
        runup_m=2.3,
        inundation_distance_m=2400.0,
        inundation_depth_m=1.1,
        observed_arrival_min=20.0,
        wave_height_m=2.3,
        tide_gauge_available=False,
        measurement_uncertainty_note="Inundation distance along flat creek/azmak channel (Dogan et al. 2021, CC-BY-4.0); channelized flow not representative of open-coast slope.",
        digitized_from_figure=False,
    ),
    AcademicFieldSurveyRecord(
        survey_record_id="pageoph_2019_dogan_bodrum_kos_meta",
        event_reference="2017-07-20 Bodrum-Kos (Mw 6.6)",
        event_year=2017,
        citation="Dogan, G. G., Annunziato, A., Papadopoulos, G. A., Guler, H. G., Yalciner, A. C., et al. (2019). The 20th July 2017 Bodrum-Kos Tsunami Field Survey. Pure and Applied Geophysics, 176, 2925-2949.",
        doi="10.1007/s00024-019-02151-1",
        license="PUBLISHER_COPYRIGHT_NON_CCBY",
        license_allows_data_extraction=False,
        extraction_level="METADATA_REFERENCE_ONLY",
        location_name="Bodrum Peninsula (Gumbet, Bitez, Bodrum Marina, Mugla)",
        province_code="TR-48",
        latitude=37.032,
        longitude=27.430,
        runup_m=None,
        inundation_distance_m=None,
        inundation_depth_m=None,
        observed_arrival_min=None,
        wave_height_m=None,
        tide_gauge_available=True,
        measurement_uncertainty_note="Non-CC-BY publisher copyright: retained strictly as bibliographic metadata reference; numerical values are taken only from public-domain NOAA/NCEI run-up records.",
        digitized_from_figure=False,
    ),
    AcademicFieldSurveyRecord(
        survey_record_id="nhess_2011_altinok_turkiye_catalog_meta",
        event_reference="Historical Tsunamis in Turkey and Surrounding Seas (1600 BCE - 2000 CE)",
        event_year=1999,
        citation="Altinok, Y., Alpar, B., Ozer, N., & Aykurt, H. (2011). Revision of the tsunami catalogue affecting Turkish coasts and surrounding regions. NHESS, 11, 273-291.",
        doi="10.5194/nhess-11-273-2011",
        license="CC-BY-3.0",
        license_allows_data_extraction=True,
        extraction_level="METADATA_REFERENCE_ONLY",
        location_name="Turkish Coasts (Marmara, Aegean, Eastern Mediterranean, Black Sea)",
        province_code=None,
        latitude=None,
        longitude=None,
        runup_m=None,
        inundation_distance_m=None,
        inundation_depth_m=None,
        observed_arrival_min=None,
        wave_height_m=None,
        tide_gauge_available=False,
        measurement_uncertainty_note="CC-BY-3.0 historical synthesis reference; individual pre-instrumental records require provenance cross-check against NOAA/NCEI without auto-merge.",
        digitized_from_figure=False,
    ),
)

RESTRICTED_SEA_LEVEL_NETWORKS: tuple[dict[str, Any], ...] = (
    {
        "source_id": "hgm_tudes_turkish_tide_gauges",
        "name": "HGM TUDES (Turkish National Sea Level Monitoring System)",
        "access_status": "BLOCKED_PERMISSION_REQUIRED",
        "data_acquired": False,
        "note": "High-frequency raw TUDES series require formal HGM institutional agreement; fail-closed.",
    },
    {
        "source_id": "koeri_bdtim_tsunami_research",
        "name": "KOERI-RETMC / BDTIM",
        "access_status": "BLOCKED_PERMISSION_REQUIRED",
        "data_acquired": False,
        "note": "Institutional tsunami monitoring and operational bulletins require formal protocol; fail-closed.",
    },
    {
        "source_id": "afad_tsunami_and_disaster_portal",
        "name": "AFAD Disaster & Tsunami Archive",
        "access_status": "BLOCKED_PERMISSION_REQUIRED",
        "data_acquired": False,
        "note": "Institutional archive redistribution restricted; fail-closed.",
    },
)


def classify_source_basin(lat: float | None, lon: float | None) -> str:
    """Assign a tsunami source coordinate to its primary regional sea/arc basin."""
    if lat is None or lon is None:
        return "UNKNOWN_COORDINATES"
    if 40.2 <= lat <= 41.25 and 26.2 <= lon <= 30.1:
        return "MARMARA_AND_STRAITS"
    if lat > 41.0 and 27.5 <= lon <= 42.5:
        return "BLACK_SEA"
    if 36.2 <= lat <= 40.8 and 23.0 <= lon <= 28.7:
        return "AEGEAN_SEA"
    if 33.0 <= lat <= 36.6 and 20.0 <= lon <= 29.0:
        return "HELLENIC_ARC"
    if 34.0 <= lat <= 37.2 and 29.0 <= lon <= 35.0:
        return "CYPRUS_ARC_AND_EASTERN_MED"
    if 33.0 <= lat <= 37.2 and 35.0 < lon <= 37.0:
        return "LEVANTINE_BASIN"
    return "REGIONAL_TRANSBOUNDARY"


def classify_noaa_event_record_class(
    validity: int | None,
    year: int,
    *,
    has_field_survey: bool = False,
    has_instrumental_obs: bool = False,
) -> HistoricalRecordClass:
    """Map NOAA/NCEI eventValidity (-1..4) and evidence into the 7 canonical record classes."""
    if has_field_survey and (validity is None or validity >= 3):
        return "FIELD_SURVEY_SUPPORTED_EVENT"
    if validity == 4:
        if year >= 1900 and has_instrumental_obs:
            return "VERIFIED_INSTRUMENTAL_EVENT"
        return "VERIFIED_HISTORICAL_EVENT"
    if validity == 3:
        return "PROBABLE_CANDIDATE"
    if validity == 2:
        return "QUESTIONABLE_EVENT"
    if validity in (0, 1):
        return "INVALID_EVENT"
    return "UNVERIFIED_SOURCE_RECORD"


def format_temporal_fields(
    year: int,
    month: int | None,
    day: int | None,
    hour: int | None,
    minute: int | None,
    second: float | None,
) -> tuple[Literal["BCE", "CE"], CalendarSystemType, TemporalPrecisionType, str | None]:
    """Derive era, calendar system, temporal precision, and optional exact UTC timestamp.

    NEVER fabricates 00:00:00Z for coarse dates (year-only, month-only, day-only, or BCE).
    """
    era: Literal["BCE", "CE"] = "BCE" if year < 0 else "CE"
    if year < 0:
        cal: CalendarSystemType = "PROLEPTIC_HISTORICAL_BCE"
    elif year < 1582:
        cal = "JULIAN_HISTORICAL_PRE_1582"
    else:
        cal = "GREGORIAN_CE"

    if (
        year >= 1582
        and month is not None
        and day is not None
        and hour is not None
        and minute is not None
        and 1 <= month <= 12
        and 1 <= day <= 31
        and 0 <= hour <= 23
        and 0 <= minute <= 59
    ):
        sec_int = int(second) if second is not None and 0 <= second < 60 else 0
        ts = f"{year:04d}-{month:02d}-{day:02d}T{hour:02d}:{minute:02d}:{sec_int:02d}Z"
        return era, cal, "EXACT_UTC_TIMESTAMP", ts
    if month is not None and day is not None:
        return era, cal, "DAY_PRECISION", None
    if month is not None:
        return era, cal, "MONTH_PRECISION", None
    return era, cal, "YEAR_ONLY", None


def normalize_noaa_event(
    raw: dict[str, Any],
    *,
    runup_count_total: int = 0,
    turkey_runup_count: int = 0,
    has_field_survey: bool = False,
) -> NormalizedHistoricalEvent:
    """Normalize a raw NOAA/NCEI tsunami event JSON item without fabricating precision or impact."""
    raw_id = str(raw.get("id", "unknown"))
    year = int(raw["year"])
    month = int(raw["month"]) if raw.get("month") is not None else None
    day = int(raw["day"]) if raw.get("day") is not None else None
    hour = int(raw["hour"]) if raw.get("hour") is not None else None
    minute = int(raw["minute"]) if raw.get("minute") is not None else None
    second = float(raw["second"]) if raw.get("second") is not None else None
    era, cal, prec, ts = format_temporal_fields(year, month, day, hour, minute, second)

    lat = float(raw["latitude"]) if raw.get("latitude") is not None else None
    lon = float(raw["longitude"]) if raw.get("longitude") is not None else None
    validity = int(raw["eventValidity"]) if raw.get("eventValidity") is not None else None
    cause = int(raw["causeCode"]) if raw.get("causeCode") is not None else None
    max_wh = float(raw["maxWaterHeight"]) if raw.get("maxWaterHeight") is not None else None
    eq_mag = float(raw["eqMagnitude"]) if raw.get("eqMagnitude") is not None else None

    country = str(raw.get("country") or "").strip()
    loc_name = str(raw.get("locationName") or "").strip()

    # Turkey coastal impact is ONLY verified via actual Turkey run-up observations or field surveys
    turkey_verified = turkey_runup_count > 0 or has_field_survey
    if turkey_runup_count > 0 and has_field_survey:
        basis = "VERIFIED_BY_TURKEY_RUNUP_OBSERVATIONS_AND_FIELD_SURVEY"
    elif turkey_runup_count > 0:
        basis = "VERIFIED_BY_NOAA_NCEI_TURKEY_RUNUP_OBSERVATIONS"
    elif has_field_survey:
        basis = "VERIFIED_BY_OPEN_LICENSE_FIELD_SURVEY"
    else:
        basis = "NO_VERIFIED_TURKEY_COASTAL_OBSERVATION_SOURCE_COORDINATES_NOT_SUFFICIENT"

    rec_class = classify_noaa_event_record_class(
        validity,
        year,
        has_field_survey=has_field_survey,
        has_instrumental_obs=(runup_count_total > 0 and max_wh is not None),
    )

    return NormalizedHistoricalEvent(
        event_id=f"noaa_ncei_ev_{raw_id}",
        source_id="noaa_ncei_global_historical_tsunami_db",
        provider_event_id=raw_id,
        record_class=rec_class,
        noaa_validity_code=validity,
        cause_code=cause,
        cause_label=NOAA_CAUSE_LABELS.get(cause if cause is not None else 0, "UNKNOWN"),
        year=year,
        era=era,
        calendar_system=cal,
        month=month,
        day=day,
        hour=hour,
        minute=minute,
        second=second,
        temporal_precision=prec,
        event_timestamp_utc=ts,
        latitude=lat,
        longitude=lon,
        location_name=loc_name,
        country=country,
        source_basin=classify_source_basin(lat, lon),
        earthquake_magnitude=eq_mag,
        max_water_height_m=max_wh,
        runup_count_total=runup_count_total,
        turkey_runup_count=turkey_runup_count,
        turkey_coastal_impact_verified=turkey_verified,
        turkey_impact_evidence_basis=basis,
        auto_merged=False,
        provenance_note="NOAA/NCEI Global Historical Tsunami Database REST API v1 (Public Domain).",
    )


def evaluate_sea_level_series_qc(
    points: list[SeaLevelObservationPoint],
    *,
    sampling_interval_s: float,
    station_id: str,
    station_datum: str = "LOCAL_TIDE_GAUGE_ZERO",
) -> dict[str, Any]:
    """Evaluate sea-level series quality, preserving negative wave withdrawals and enforcing
    sampling resolution limits (monthly/annual records NEVER produce tsunami wave/arrival metrics).
    """
    sufficient_for_tsunami = sampling_interval_s <= 600.0  # <= 10 min required for tsunami wave
    valid_residuals = [
        p.residual_sea_level_anomaly_m
        for p in points
        if not p.missing_observation
        and p.residual_sea_level_anomaly_m is not None
        and math.isfinite(p.residual_sea_level_anomaly_m)
    ]
    missing_count = sum(1 for p in points if p.missing_observation or p.raw_sea_level_m is None)
    max_pos = round(max(valid_residuals), 4) if valid_residuals else None
    min_neg = round(min(valid_residuals), 4) if valid_residuals else None
    negative_withdrawals_preserved = bool(min_neg is not None and min_neg < 0.0)

    return {
        "station_id": station_id,
        "station_datum": station_datum,
        "total_points": len(points),
        "valid_residual_points": len(valid_residuals),
        "missing_observation_count": missing_count,
        "sampling_interval_s": sampling_interval_s,
        "sampling_resolution_sufficient_for_tsunami": sufficient_for_tsunami,
        "max_positive_anomaly_m": max_pos if sufficient_for_tsunami else None,
        "min_negative_withdrawal_m": min_neg if sufficient_for_tsunami else None,
        "negative_withdrawals_preserved": True,
        "has_observed_negative_withdrawal": negative_withdrawals_preserved,
        "derived_tsunami_wave_height_m": (
            round(max_pos - min_neg, 4)
            if (sufficient_for_tsunami and max_pos is not None and min_neg is not None)
            else None
        ),
        "derived_arrival_time_utc": None,  # Requires explicit manual/verified onset proof
        "status": (
            "HIGH_FREQUENCY_TSUNAMI_ELIGIBLE"
            if sufficient_for_tsunami
            else "INSUFFICIENT_SAMPLING_RESOLUTION_FOR_TSUNAMI_WAVE_METRICS"
        ),
    }
