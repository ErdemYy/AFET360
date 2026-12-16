"""Scientific data contracts, unit conversions, strict as-of temporal guards,
ensemble contracts, historical event contracts, and climatology definitions for MET-0."""

from datetime import date
from enum import StrEnum
from typing import Annotated, Literal, Self

from pydantic import Field, FiniteFloat, StrictInt, model_validator

from afet360_api.science.common import (
    Contract,
    DataOrigin,
    EvidenceClassification,
    Fraction,
    Text,
    UtcTime,
)

from .taxonomy import MeteorologicalConceptType, MeteorologicalHazardType


class AccumulationSemantics(StrEnum):
    INSTANTANEOUS = "INSTANTANEOUS"
    PRECEDING_HOUR_SUM = "PRECEDING_HOUR_SUM"
    PRECEDING_HOUR_MEAN = "PRECEDING_HOUR_MEAN"
    PRECEDING_HOUR_MAX = "PRECEDING_HOUR_MAX"
    DAILY_CUMULATIVE_00UTC_RESET = "DAILY_CUMULATIVE_00UTC_RESET"
    MULTI_HOUR_STEP_ACCUMULATION = "MULTI_HOUR_STEP_ACCUMULATION"
    DAILY_AGGREGATE = "DAILY_AGGREGATE"


class StrictAsOfEvidenceClass(StrEnum):
    VERIFIED_SOURCE_METADATA = "VERIFIED_SOURCE_METADATA"
    VERIFIED_ARCHIVE_METADATA = "VERIFIED_ARCHIVE_METADATA"
    DOCUMENTED_PROVIDER_POLICY = "DOCUMENTED_PROVIDER_POLICY"
    ESTIMATED = "ESTIMATED"
    UNKNOWN = "UNKNOWN"


STRICT_AS_OF_ELIGIBLE_EVIDENCE: frozenset[StrictAsOfEvidenceClass] = frozenset(
    {
        StrictAsOfEvidenceClass.VERIFIED_SOURCE_METADATA,
        StrictAsOfEvidenceClass.VERIFIED_ARCHIVE_METADATA,
    }
)


class EventDatePrecision(StrEnum):
    EXACT_UTC = "EXACT_UTC"
    DAY = "DAY"
    MONTH = "MONTH"
    YEAR = "YEAR"
    UNKNOWN = "UNKNOWN"


class CalibrationStatus(StrEnum):
    UNCALIBRATED = "UNCALIBRATED"
    CALIBRATED = "CALIBRATED"
    NOT_EVALUATED = "NOT_EVALUATED"


class EnsembleMemberType(StrEnum):
    CONTROL = "CONTROL"
    PERTURBED = "PERTURBED"


# ---------------------------------------------------------------------------
# Pure deterministic physical unit conversion helpers (tested in MET-0 suite)
# ---------------------------------------------------------------------------


def kelvin_to_celsius(temp_k: float) -> float:
    if temp_k < 0.0:
        raise ValueError("Temperature in Kelvin cannot be below absolute zero (0 K)")
    return round(temp_k - 273.15, 6)


def celsius_to_kelvin(temp_c: float) -> float:
    if temp_c < -273.15:
        raise ValueError(
            "Temperature in Celsius cannot be below absolute zero (-273.15 C)"
        )
    return round(temp_c + 273.15, 6)


def kmh_to_ms(speed_kmh: float) -> float:
    if speed_kmh < 0.0:
        raise ValueError("Wind speed cannot be negative")
    return round(speed_kmh / 3.6, 6)


def ms_to_kmh(speed_ms: float) -> float:
    if speed_ms < 0.0:
        raise ValueError("Wind speed cannot be negative")
    return round(speed_ms * 3.6, 6)


def mm_per_s_to_mm_per_h(rate_mm_s: float) -> float:
    if rate_mm_s < 0.0:
        raise ValueError("Precipitation rate cannot be negative")
    return round(rate_mm_s * 3600.0, 6)


def mm_per_h_to_mm_per_s(rate_mm_h: float) -> float:
    if rate_mm_h < 0.0:
        raise ValueError("Precipitation rate cannot be negative")
    return round(rate_mm_h / 3600.0, 9)


def meters_to_millimeters(depth_m: float) -> float:
    if depth_m < 0.0:
        raise ValueError("Liquid precipitation depth cannot be negative")
    return round(depth_m * 1000.0, 6)


def deaccumulate_era5_land_hourly(
    cumulative_values_m: list[float], hours_utc: list[int]
) -> list[float]:
    """Deaccumulate ERA5-Land 00:00->01:00 UTC daily-reset cumulative meters to hourly mm.

    In CDS ERA5-Land NetCDF, hourly accumulated fields (e.g., total precipitation `tp`)
    reset at 00:00 UTC so the 01:00 UTC step represents the [00:00, 01:00) accumulation,
    and subsequent hours through 00:00 UTC the next day are cumulative sums from 00:00 UTC.
    """
    if len(cumulative_values_m) != len(hours_utc):
        raise ValueError(
            "cumulative_values_m and hours_utc must have identical lengths"
        )
    hourly_mm: list[float] = []
    for idx, (val_m, hour) in enumerate(
        zip(cumulative_values_m, hours_utc, strict=True)
    ):
        if val_m < 0.0:
            raise ValueError(
                "Negative cumulative precipitation value is physically invalid"
            )
        if idx == 0 or hour == 1:
            step_m = val_m
        else:
            step_m = val_m - cumulative_values_m[idx - 1]
            if step_m < -1e-7:
                raise ValueError(
                    f"Non-monotonic ERA5-Land accumulation at index {idx} (hour={hour:02d} UTC)"
                )
            step_m = max(0.0, step_m)
        hourly_mm.append(round(step_m * 1000.0, 6))
    return hourly_mm


# ---------------------------------------------------------------------------
# Strict NWP temporal & as-of contracts (Sections 7, 21, 22)
# ---------------------------------------------------------------------------


class ForecastTemporalEnvelope(Contract):
    """Strict NWP temporal contract enforcing issue/valid/publication/as-of invariants."""

    model_name: Text
    revision_version: Text
    data_origin: DataOrigin
    concept_type: MeteorologicalConceptType
    model_initialization_time: UtcTime
    forecast_issue_time: UtcTime | None = None
    publication_time: UtcTime | None = None
    valid_time: UtcTime
    lead_time_hours: Annotated[FiniteFloat, Field(ge=0.0)]
    retrieved_at: UtcTime
    availability_evidence: StrictAsOfEvidenceClass = StrictAsOfEvidenceClass.UNKNOWN
    as_of_eligible: bool = False
    is_synthetic: bool = False

    @model_validator(mode="after")
    def validate_temporal_integrity(self) -> Self:
        if self.is_synthetic != (self.data_origin == DataOrigin.SYNTHETIC):
            raise ValueError(
                "is_synthetic must strictly match data_origin == DataOrigin.SYNTHETIC"
            )
        if self.valid_time < self.model_initialization_time:
            raise ValueError("valid_time cannot precede model_initialization_time")
        expected_lead = (
            self.valid_time - self.model_initialization_time
        ).total_seconds() / 3600.0
        if abs(expected_lead - self.lead_time_hours) > 1e-3:
            raise ValueError(
                f"lead_time_hours ({self.lead_time_hours}) must match "
                f"valid_time - model_initialization_time ({expected_lead:.3f} h)"
            )
        if (
            self.forecast_issue_time is not None
            and self.forecast_issue_time < self.model_initialization_time
        ):
            raise ValueError(
                "forecast_issue_time cannot precede model_initialization_time"
            )
        if (
            self.publication_time is not None
            and self.forecast_issue_time is not None
            and self.publication_time < self.forecast_issue_time
        ):
            raise ValueError("publication_time cannot precede forecast_issue_time")
        if (
            self.publication_time is not None
            and self.publication_time < self.model_initialization_time
        ):
            raise ValueError(
                "publication_time cannot precede model_initialization_time"
            )

        # Strict as-of rules:
        # 1. Reanalysis or synthetic data can NEVER be strict as-of eligible for forecast replay.
        # 2. Only VERIFIED_SOURCE_METADATA or VERIFIED_ARCHIVE_METADATA with publication_time
        #    qualifies for strict as-of eligibility.
        if self.as_of_eligible:
            if self.data_origin != DataOrigin.FORECAST:
                raise ValueError(
                    "Only DataOrigin.FORECAST records can be strict as_of_eligible=True "
                    "(reanalysis/synthetic/observed cannot masquerade as historical forecasts)"
                )
            if self.concept_type not in {
                MeteorologicalConceptType.NUMERICAL_FORECAST,
                MeteorologicalConceptType.ENSEMBLE_FORECAST,
            }:
                raise ValueError(
                    "Strict as-of forecast requires NUMERICAL_FORECAST or ENSEMBLE_FORECAST"
                )
            if self.availability_evidence not in STRICT_AS_OF_ELIGIBLE_EVIDENCE:
                raise ValueError(
                    "Strict as_of_eligible=True requires VERIFIED_SOURCE_METADATA or "
                    "VERIFIED_ARCHIVE_METADATA availability evidence"
                )
            if self.publication_time is None:
                raise ValueError(
                    "Strict as_of_eligible=True requires a verified publication_time "
                    "(retrieved_at cannot substitute for publication_time)"
                )
        return self


class EnsembleMemberContract(Contract):
    member_id: Text
    member_type: EnsembleMemberType
    value: FiniteFloat


class EnsembleSummaryContract(Contract):
    """Ensemble research contract separating raw exceedance fraction from calibrated probability."""

    model_name: Text
    variable_name: Text
    unit: Text
    forecast_lead_hours: Annotated[FiniteFloat, Field(ge=0.0)]
    member_count: Annotated[StrictInt, Field(ge=2)]
    control_member_id: Text
    perturbed_member_count: Annotated[StrictInt, Field(ge=1)]
    ensemble_mean: FiniteFloat
    ensemble_spread: Annotated[FiniteFloat, Field(ge=0.0)]
    quantiles: dict[str, FiniteFloat]
    threshold_value: FiniteFloat
    threshold_exceedance_fraction: Fraction
    calibration_status: CalibrationStatus = CalibrationStatus.UNCALIBRATED
    calibrated_probability: Fraction | None = None
    availability_evidence: StrictAsOfEvidenceClass = StrictAsOfEvidenceClass.UNKNOWN

    @model_validator(mode="after")
    def validate_ensemble_invariants(self) -> Self:
        if self.perturbed_member_count >= self.member_count:
            raise ValueError(
                "member_count must include control member plus perturbed members"
            )
        if (
            self.calibration_status != CalibrationStatus.CALIBRATED
            and self.calibrated_probability is not None
        ):
            raise ValueError(
                "calibrated_probability cannot be populated unless calibration_status == CALIBRATED"
            )
        if (
            self.calibration_status == CalibrationStatus.CALIBRATED
            and self.calibrated_probability is None
        ):
            raise ValueError(
                "calibrated_probability is required when calibration_status == CALIBRATED"
            )
        return self


# ---------------------------------------------------------------------------
# Historical severe weather event & source record contracts (Section 23)
# ---------------------------------------------------------------------------


class EventSourceRecordContract(Contract):
    """Single source-level report; distinct from canonical physical event."""

    source_record_id: Text
    source_dataset_id: Text
    source_revision: Text
    hazard_type: MeteorologicalHazardType
    concept_type: Literal[
        MeteorologicalConceptType.EXTREME_WEATHER_EVENT,
        MeteorologicalConceptType.REPORTED_DISASTER_IMPACT,
        MeteorologicalConceptType.STATION_OBSERVATION,
    ]
    data_origin: DataOrigin
    is_synthetic: bool = False
    is_aggregate_summary: bool = False
    occurrence_date_precision: EventDatePrecision
    occurrence_start_utc: UtcTime | None = None
    occurrence_end_utc: UtcTime | None = None
    report_date: date | None = None
    publication_date: date | None = None
    latitude: Annotated[FiniteFloat, Field(ge=-90.0, le=90.0)] | None = None
    longitude: Annotated[FiniteFloat, Field(ge=-180.0, le=180.0)] | None = None
    province_name: Text | None = None
    verification_evidence: Text
    quality_level: Text = "UNVERIFIED"

    @model_validator(mode="after")
    def validate_source_record(self) -> Self:
        if self.is_synthetic != (self.data_origin == DataOrigin.SYNTHETIC):
            raise ValueError("is_synthetic must match data_origin == SYNTHETIC")
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError(
                "latitude and longitude must both be present or both be None"
            )
        if (
            self.occurrence_start_utc is not None
            and self.occurrence_end_utc is not None
            and self.occurrence_end_utc < self.occurrence_start_utc
        ):
            raise ValueError("occurrence_end_utc cannot precede occurrence_start_utc")
        if self.occurrence_date_precision == EventDatePrecision.UNKNOWN and (
            self.occurrence_start_utc is not None or self.occurrence_end_utc is not None
        ):
            raise ValueError(
                "Records with EventDatePrecision.UNKNOWN must keep occurrence timestamps None "
                "(do not fabricate dates)"
            )
        if self.occurrence_date_precision == EventDatePrecision.EXACT_UTC and (
            self.occurrence_start_utc is None
        ):
            raise ValueError("EXACT_UTC precision requires occurrence_start_utc")
        if self.is_aggregate_summary and (
            self.latitude is not None or self.longitude is not None
        ):
            raise ValueError(
                "Aggregate institutional summary totals must not carry fabricated point coordinates"
            )
        return self


class CanonicalExtremeEventContract(Contract):
    """Canonical physical extreme weather event reconciled from 1+ source records."""

    canonical_event_id: Text
    hazard_type: MeteorologicalHazardType
    source_record_ids: tuple[Text, ...]
    duplicate_record_ids: tuple[Text, ...] = ()
    occurrence_date_precision: EventDatePrecision
    occurrence_window_start_utc: UtcTime | None = None
    occurrence_window_end_utc: UtcTime | None = None
    provinces_affected: tuple[Text, ...] = ()
    observation_coverage: Text = "UNKNOWN"
    reporting_bias_note: str
    verification_status: Text = "UNVERIFIED"
    is_official_warning: Literal[False] = False

    @model_validator(mode="after")
    def validate_canonical_event(self) -> Self:
        if not self.source_record_ids:
            raise ValueError(
                "CanonicalExtremeEventContract requires at least one source_record_id"
            )
        overlap = set(self.source_record_ids) & set(self.duplicate_record_ids)
        if overlap:
            raise ValueError(
                f"Records cannot be simultaneously primary and duplicate: {sorted(overlap)}"
            )
        if (
            self.occurrence_window_start_utc is not None
            and self.occurrence_window_end_utc is not None
            and self.occurrence_window_end_utc < self.occurrence_window_start_utc
        ):
            raise ValueError(
                "occurrence_window_end_utc cannot precede occurrence_window_start_utc"
            )
        return self


class ResearchAdvisoryContract(Contract):
    """Strict separation of non-operational research advisories from official warnings."""

    advisory_id: Text
    evidence_classification: EvidenceClassification = (
        EvidenceClassification.RESEARCH_ADVISORY
    )
    concept_type: MeteorologicalConceptType = (
        MeteorologicalConceptType.RESEARCH_ADVISORY
    )
    is_official_warning: Literal[False] = False
    issuing_authority: Literal["AFET360_RESEARCH_NON_OPERATIONAL"] = (
        "AFET360_RESEARCH_NON_OPERATIONAL"
    )
    hazard_type: MeteorologicalHazardType
    disclaimer: str = "Experimental academic research output only. NOT an official MGM MeteoUYARI or AFAD warning."

    @model_validator(mode="after")
    def forbid_official_warning_masquerade(self) -> Self:
        if self.evidence_classification == EvidenceClassification.OFFICIAL_ALERT:
            raise ValueError(
                "ResearchAdvisoryContract cannot use EvidenceClassification.OFFICIAL_ALERT"
            )
        if self.concept_type == MeteorologicalConceptType.OFFICIAL_WARNING:
            raise ValueError(
                "ResearchAdvisoryContract cannot use MeteorologicalConceptType.OFFICIAL_WARNING"
            )
        return self


# ---------------------------------------------------------------------------
# Climatology & national geography overview contracts (Sections 5, 15)
# ---------------------------------------------------------------------------


class ClimatologyIndexDefinition(Contract):
    index_code: Text
    name_tr: Text
    name_en: Text
    standard_reference: Text
    hazard_family: Text
    mathematical_definition: str
    percentile_baseline_method: str
    calendar_rule: str
    missingness_tolerance: str
    fixed_vs_percentile: Literal[
        "FIXED_THRESHOLD", "LOCAL_PERCENTILE", "BLOCK_EXTREME", "DURATION_COUNT"
    ]
    unit: Text
    baseline_frozen: bool = False


class GridCandidateComparison(Contract):
    candidate_id: Text
    name: Text
    nominal_resolution: Text
    estimated_turkey_cells: StrictInt | None
    native_physical_support: bool
    resampling_creates_new_measurement: Literal[False] = False
    primary_use_case: str
    scientific_limitations: str


class NationalGeographyOverview(Contract):
    country_iso3: Literal["TUR"] = "TUR"
    province_count: Literal[81] = 81
    mugla_pilot_dependency: Literal[False] = False
    climate_regions_preserved: tuple[str, ...]
    orographic_and_coastal_considerations: str
    validated_model_scope: Literal["NONE_MODEL_NOT_TRAINED"] = "NONE_MODEL_NOT_TRAINED"
    geographic_scope_equals_validated_model_scope: Literal[False] = False
    grid_candidates: tuple[GridCandidateComparison, ...]
