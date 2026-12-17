"""DROUGHT-0: Strictly typed scientific contracts, SPI/SPEI adequacy guards,
flash drought definition family, compound heat-drought contracts, and finite/missingness validators.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
import math
from typing import Literal, Sequence

from pydantic import BaseModel, ConfigDict, Field, field_validator

DROUGHT_CONTRACT_VERSION = "drought0.contracts.v1"

SPI_CANDIDATE_WINDOWS_MONTHS: tuple[int, ...] = (1, 3, 6, 9, 12, 24)
SPEI_CANDIDATE_WINDOWS_MONTHS: tuple[int, ...] = (1, 3, 6, 9, 12, 24)

DroughtHazardType = Literal[
    "meteorological_drought",
    "agricultural_drought",
    "hydrological_drought",
    "ecological_drought",
    "socioeconomic_drought",
    "flash_drought",
    "snow_storage_deficit",
    "compound_heat_drought",
    "atmospheric_water_demand",
    "soil_moisture_drought",
    "surface_water_drought",
    "groundwater_drought",
]

DroughtTemporalResolution = Literal[
    "HOURLY",
    "DAILY",
    "PENTAD_5D",
    "DEKAD_10D",
    "COMPOSITE_8D",
    "COMPOSITE_16D",
    "MONTHLY",
    "MULTI_MONTH_ROLLING",
    "SEASONAL",
    "ANNUAL",
]

DroughtSpatialSupport = Literal[
    "POINT_STATION",
    "NATIVE_METEOROLOGICAL_GRID",
    "NATIVE_SOIL_MOISTURE_GRID",
    "NATIVE_SATELLITE_GRID",
    "HYDROGRAPHIC_BASIN",
    "SUB_BASIN_CATCHMENT",
    "PROVINCE_ADMIN_81",
    "PROVISIONAL_10KM_RESEARCH_GRID",
    "EQUAL_AREA_RESEARCH_GRID",
    "RESERVOIR_POLYGON",
]

DroughtLicenseStatus = Literal[
    "OPEN_VERIFIED",
    "NON_COMMERCIAL_FREE_VERIFIED",
    "AUTH_AND_TERMS_REQUIRED",
    "RESTRICTED_PERMISSION_REQUIRED",
    "UNVERIFIED_FAIL_CLOSED",
]

DroughtAccessStatus = Literal[
    "REUSED_LOCAL_METEOROLOGY_ARCHIVE",
    "METADATA_VERIFIED_NOT_ACQUIRED",
    "AUTH_REQUIRED_NOT_ACQUIRED",
    "PERMISSION_REQUIRED_BLOCKED",
    "PARTIAL_TURKIYE_COVERAGE_CONDITIONAL",
    "FEASIBILITY_ONLY_NOT_ACQUIRED",
]

DroughtSeverityCategory = Literal[
    "NO_DROUGHT",
    "ABNORMALLY_DRY_CANDIDATE",
    "MODERATE_RESEARCH_CANDIDATE",
    "SEVERE_RESEARCH_CANDIDATE",
    "EXTREME_RESEARCH_CANDIDATE",
    "EXCEPTIONAL_RESEARCH_CANDIDATE",
    "UNCLASSIFIED_INSUFFICIENT_BASELINE",
]


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


def _check_finite_optional(value: float | None, field_name: str) -> float | None:
    if value is not None and not math.isfinite(value):
        raise ValueError(
            f"{field_name} must be finite (NaN/Inf rejected); use None for missing."
        )
    return value


def _ensure_utc(dt: datetime | None, field_name: str) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError(
            f"{field_name} must be timezone-aware UTC (naive timestamp rejected)."
        )
    return dt.astimezone(timezone.utc)


class DroughtTaxonomyConcept(_StrictModel):
    hazard_type: DroughtHazardType
    display_name: str
    physical_definition: str
    spatial_scale: str
    temporal_scale: str
    data_requirements: tuple[str, ...]
    measurement_approach: str
    uncertainty_sources: str
    threshold_methodology: str
    turkiye_applicability: str
    event_vs_index_distinction: str
    official_declaration_boundary: str
    cannot_directly_prove: tuple[str, ...]


class DroughtVariableDefinition(_StrictModel):
    variable_id: str
    display_name: str
    canonical_unit: str
    physical_quantity: str
    temporal_aggregation: str
    vertical_level_or_depth: str
    measurement_basis: str
    valid_min: float | None = None
    valid_max: float | None = None
    missing_value_policy: str = "NULL_NONE_ONLY_NO_NAN_INF"
    non_equivalence_guard: str
    turkiye_availability_note: str


class DroughtSourceDefinition(_StrictModel):
    source_id: str
    category: Literal[
        "METEOROLOGICAL",
        "SOIL_MOISTURE",
        "VEGETATION_AGRICULTURAL",
        "HYDROLOGICAL",
        "MONITORING_FORECASTING",
    ]
    official_provider: str
    product_name: str
    data_version: str
    temporal_coverage: str
    turkiye_geographic_coverage: str
    covers_all_turkiye_verified: bool
    native_resolution: str
    variables: tuple[str, ...]
    data_license: str
    license_status: DroughtLicenseStatus
    api_terms_summary: str
    commercial_redistribution_status: str
    authentication_requirement: str
    acquisition_permission: Literal[
        "ALLOWED_CONTROLLED_RESEARCH",
        "ALLOWED_AFTER_USER_APPROVAL_AND_AUTH",
        "BLOCKED_PERMISSION_REQUIRED",
        "REUSE_LOCAL_READONLY_ONLY",
    ]
    production_ingestion_eligible: bool = False
    update_frequency: str
    provenance_notes: str
    qc_notes: str
    missing_value_convention: str
    access_status: DroughtAccessStatus
    upstream_methodology_and_license_note: str | None = None


class DroughtIndicatorDefinition(_StrictModel):
    indicator_id: str
    display_name: str
    hazard_types: tuple[DroughtHazardType, ...]
    candidate_windows_months: tuple[int, ...] = ()
    primary_literature: str
    source_url_or_doi: str
    literature_access_level: Literal["FULL_TEXT", "ABSTRACT", "METADATA"]
    mathematical_definition: str
    required_variables: tuple[str, ...]
    reference_period_requirement: str
    distribution_assumptions: str
    data_completeness_requirement: str
    calibration_requirement: str
    known_limitations: tuple[str, ...]
    computation_implemented_in_dr0: bool = False
    official_declaration_allowed: bool = False


class DroughtBaselineReference(_StrictModel):
    baseline_id: str
    source_dataset_id: str
    source_revision: str
    variable_id: str
    reference_period_start: date
    reference_period_end: date
    fitting_period_start: date
    fitting_period_end: date
    evaluation_period_start: date | None = None
    evaluation_period_end: date | None = None
    distinct_complete_years: int
    required_min_years: int = 30
    calendar_month_completeness_verified: bool = False
    baseline_frozen: bool = False
    is_synthetic: bool = False
    method_version: str = DROUGHT_CONTRACT_VERSION
    provenance_note: str

    @field_validator("distinct_complete_years", "required_min_years")
    @classmethod
    def _non_negative(cls, v: int) -> int:
        if v < 0:
            raise ValueError("Year counts must be non-negative.")
        return v


class DroughtObservation(_StrictModel):
    observation_id: str
    source_dataset_id: str
    source_revision: str
    variable_id: str
    unit: str
    value: float | None
    observation_time_utc: datetime
    availability_time_utc: datetime | None = None
    temporal_resolution: DroughtTemporalResolution
    spatial_support: DroughtSpatialSupport
    native_grid_id: str | None = None
    station_id: str | None = None
    spatial_aggregation_method: str | None = None
    temporal_accumulation_window_days: int | None = None
    qc_status: Literal["VALID", "SUSPECT", "MISSING", "UNVERIFIED"] = "UNVERIFIED"
    missingness_fraction: float | None = None
    is_synthetic: bool = False
    uncertainty_note: str | None = None
    provenance_uri: str | None = None

    @field_validator("value", "missingness_fraction")
    @classmethod
    def _finite_vals(cls, v: float | None) -> float | None:
        return _check_finite_optional(v, "numeric observation field")

    @field_validator("observation_time_utc", "availability_time_utc")
    @classmethod
    def _utc_vals(cls, v: datetime | None) -> datetime | None:
        return _ensure_utc(v, "timestamp")


class DroughtSeverityClassification(_StrictModel):
    scheme_id: str
    indicator_id: str
    category: DroughtSeverityCategory
    lower_bound_inclusive: float | None = None
    upper_bound_exclusive: float | None = None
    is_official_national_declaration: Literal[False] = False
    scientific_note: str


class DroughtIndexResult(_StrictModel):
    result_id: str
    indicator_id: str
    hazard_type: DroughtHazardType
    source_dataset_id: str
    source_revision: str
    reference_period: str
    fitting_period: str
    evaluation_period: str
    native_grid_id: str | None = None
    station_id: str | None = None
    spatial_support: DroughtSpatialSupport
    spatial_aggregation_method: str
    temporal_resolution: DroughtTemporalResolution
    temporal_accumulation_window_months: int | None = None
    valid_time_utc: datetime
    availability_time_utc: datetime | None = None
    value: float | None
    severity_category: DroughtSeverityCategory
    qc_status: Literal["VALID", "WITHHELD_INSUFFICIENT_BASELINE", "PARTIAL", "REJECTED"]
    missingness_fraction: float | None = None
    parameter_artifact_id: str | None = None
    baseline_frozen: bool = False
    is_synthetic: bool = False
    official_drought_declaration: Literal[False] = False
    uncertainty_note: str
    method_version: str = DROUGHT_CONTRACT_VERSION
    provenance_note: str

    @field_validator("value", "missingness_fraction")
    @classmethod
    def _finite_vals(cls, v: float | None) -> float | None:
        return _check_finite_optional(v, "index numeric field")

    @field_validator("valid_time_utc", "availability_time_utc")
    @classmethod
    def _utc_vals(cls, v: datetime | None) -> datetime | None:
        return _ensure_utc(v, "timestamp")


class DroughtEpisode(_StrictModel):
    episode_id: str
    hazard_type: DroughtHazardType
    indicator_id: str
    spatial_support: DroughtSpatialSupport
    entity_id: str
    onset_time_utc: datetime
    termination_time_utc: datetime | None = None
    duration_days: int | None = None
    peak_intensity_value: float | None = None
    cumulative_deficit_value: float | None = None
    boundary_censored: bool = False
    is_synthetic: bool = False
    official_drought_declaration: Literal[False] = False
    provenance_note: str

    @field_validator("peak_intensity_value", "cumulative_deficit_value")
    @classmethod
    def _finite_vals(cls, v: float | None) -> float | None:
        return _check_finite_optional(v, "episode numeric field")

    @field_validator("onset_time_utc", "termination_time_utc")
    @classmethod
    def _utc_vals(cls, v: datetime | None) -> datetime | None:
        return _ensure_utc(v, "episode timestamp")


class DroughtDataQuality(_StrictModel):
    assessment_id: str
    source_dataset_id: str
    source_revision: str
    completeness_fraction: float | None = None
    missing_months_count: int = 0
    zero_value_fraction: float | None = None
    spatial_coverage_turkiye_fraction: float | None = None
    homogenization_applied: bool = False
    baseline_eligible: bool = False
    quality_status: Literal[
        "ADEQUATE", "PARTIAL_WITH_LIMITATIONS", "INSUFFICIENT_BLOCKED", "NOT_ACQUIRED"
    ]
    limitations: tuple[str, ...]
    evaluated_at_utc: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    @field_validator(
        "completeness_fraction",
        "zero_value_fraction",
        "spatial_coverage_turkiye_fraction",
    )
    @classmethod
    def _finite_frac(cls, v: float | None) -> float | None:
        val = _check_finite_optional(v, "quality fraction")
        if val is not None and not (0.0 <= val <= 1.0):
            raise ValueError("Quality fraction must be within [0, 1].")
        return val


class DroughtCrossHazardHandoff(_StrictModel):
    handoff_id: str
    source_module: str
    target_module: str
    direction: str
    allowed_inputs: tuple[str, ...]
    prohibited_direct_conversions: tuple[str, ...]
    temporal_alignment_requirement: str
    spatial_alignment_requirement: str
    uncertainty_propagation_requirement: str
    runtime_status: Literal["DESIGN_CONTRACT_ONLY", "READONLY_ARCHIVE_REUSE"]


class DroughtReadiness(_StrictModel):
    module_status: Literal["FOUNDATION_ONLY"] = "FOUNDATION_ONLY"
    model_status: Literal["MODEL_NOT_TRAINED"] = "MODEL_NOT_TRAINED"
    readiness_status: Literal["NOT_MODEL_READY"] = "NOT_MODEL_READY"
    baseline_frozen: bool = False
    operational_drought_declaration: Literal[False] = False
    official_drought_declaration: Literal[False] = False
    forecast_active: Literal[False] = False
    ghcn_strict_wmo_prcp_baseline_eligible: str = "0/59"
    era5_national_baseline_packages: str = "0/105"
    era5_smoke_status: str = "2/3"
    snwd_is_not_swe: bool = True
    met9_t2m_wind_not_precip_verification: bool = True
    blockers: tuple[str, ...]
    evaluated_at_utc: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    method_version: str = DROUGHT_CONTRACT_VERSION


# ---------------------------------------------------------------------------
# SPI / SPEI Adequacy & Fitting/Evaluation Separation Contracts (Section 10)
# ---------------------------------------------------------------------------


class StandardizedIndexAdequacyCheck(_StrictModel):
    indicator_family: Literal["SPI", "SPEI"]
    window_months: int
    computation_allowed: bool
    baseline_frozen: bool
    distinct_baseline_years: int
    min_calendar_month_samples: int
    missing_month_fraction: float
    zero_precip_fraction: float | None = None
    pet_method_provenance: str | None = None
    distribution_family: str
    blocking_reasons: tuple[str, ...]
    scientific_note: str


def evaluate_spi_adequacy(
    *,
    window_months: int,
    baseline_frozen: bool,
    distinct_baseline_years: int,
    min_calendar_month_samples: int,
    missing_month_fraction: float,
    zero_precip_fraction: float,
    distribution_family: str = "GAMMA_MIXED_ZERO_PROBABILITY",
    min_required_years: int = 30,
    max_missing_month_fraction: float = 0.05,
) -> StandardizedIndexAdequacyCheck:
    """Gate SPI computation strictly on baseline completeness and calendar-month sample adequacy.

    Calendar year count alone NEVER proves adequacy; missing months, zero-precipitation
    mass, and unfrozen baseline must close computation.
    """
    if window_months not in SPI_CANDIDATE_WINDOWS_MONTHS:
        raise ValueError(
            f"Unsupported SPI window {window_months}; allowed: {SPI_CANDIDATE_WINDOWS_MONTHS}."
        )
    if not math.isfinite(missing_month_fraction) or not (
        0.0 <= missing_month_fraction <= 1.0
    ):
        raise ValueError("missing_month_fraction must be finite and in [0, 1].")
    if not math.isfinite(zero_precip_fraction) or not (
        0.0 <= zero_precip_fraction <= 1.0
    ):
        raise ValueError("zero_precip_fraction must be finite and in [0, 1].")

    reasons: list[str] = []
    if not baseline_frozen:
        reasons.append("Reference climatology baseline_frozen=false.")
    if distinct_baseline_years < min_required_years:
        reasons.append(
            f"Distinct baseline years ({distinct_baseline_years}) < required {min_required_years}."
        )
    if min_calendar_month_samples < min_required_years:
        reasons.append(
            f"Calendar-month specific sample count ({min_calendar_month_samples}) < required {min_required_years} "
            "(calendar year span alone is insufficient)."
        )
    if missing_month_fraction > max_missing_month_fraction:
        reasons.append(
            f"Missing month fraction ({missing_month_fraction:.3f}) exceeds cap ({max_missing_month_fraction:.3f})."
        )
    if zero_precip_fraction > 0.50:
        reasons.append(
            f"High zero-precipitation probability ({zero_precip_fraction:.2f} > 0.50) degrades SPI lower-tail identifiability."
        )

    return StandardizedIndexAdequacyCheck(
        indicator_family="SPI",
        window_months=window_months,
        computation_allowed=len(reasons) == 0,
        baseline_frozen=baseline_frozen,
        distinct_baseline_years=distinct_baseline_years,
        min_calendar_month_samples=min_calendar_month_samples,
        missing_month_fraction=missing_month_fraction,
        zero_precip_fraction=zero_precip_fraction,
        distribution_family=distribution_family,
        blocking_reasons=tuple(reasons),
        scientific_note=(
            "SPI adequacy satisfied for calendar-month-specific fitting."
            if not reasons
            else "SPI computation CLOSED until baseline completeness and frozen reference requirements are satisfied."
        ),
    )


def evaluate_spei_adequacy(
    *,
    window_months: int,
    baseline_frozen: bool,
    distinct_baseline_years: int,
    min_calendar_month_samples: int,
    missing_month_fraction: float,
    pet_method_provenance: str | None,
    supports_negative_water_balance: bool = True,
    distribution_family: str = "LOG_LOGISTIC_3PARAM_UNBIASED_PWM",
    min_required_years: int = 30,
    max_missing_month_fraction: float = 0.05,
) -> StandardizedIndexAdequacyCheck:
    """Gate SPEI computation on frozen baseline, PET/ET0 provenance, negative D=P-PET support, and completeness."""
    if window_months not in SPEI_CANDIDATE_WINDOWS_MONTHS:
        raise ValueError(
            f"Unsupported SPEI window {window_months}; allowed: {SPEI_CANDIDATE_WINDOWS_MONTHS}."
        )
    if not math.isfinite(missing_month_fraction) or not (
        0.0 <= missing_month_fraction <= 1.0
    ):
        raise ValueError("missing_month_fraction must be finite and in [0, 1].")

    reasons: list[str] = []
    if not baseline_frozen:
        reasons.append("Reference climatology baseline_frozen=false.")
    if not pet_method_provenance or not pet_method_provenance.strip():
        reasons.append(
            "Missing PET/ET0 method provenance (FAO-56 PM vs Hargreaves vs Thornthwaite must be explicit)."
        )
    if not supports_negative_water_balance:
        reasons.append(
            "Selected distribution does not support negative climatic water balance (D = P - PET < 0)."
        )
    if distinct_baseline_years < min_required_years:
        reasons.append(
            f"Distinct baseline years ({distinct_baseline_years}) < required {min_required_years}."
        )
    if min_calendar_month_samples < min_required_years:
        reasons.append(
            f"Calendar-month specific sample count ({min_calendar_month_samples}) < required {min_required_years}."
        )
    if missing_month_fraction > max_missing_month_fraction:
        reasons.append(
            f"Missing month fraction ({missing_month_fraction:.3f}) exceeds cap ({max_missing_month_fraction:.3f})."
        )

    return StandardizedIndexAdequacyCheck(
        indicator_family="SPEI",
        window_months=window_months,
        computation_allowed=len(reasons) == 0,
        baseline_frozen=baseline_frozen,
        distinct_baseline_years=distinct_baseline_years,
        min_calendar_month_samples=min_calendar_month_samples,
        missing_month_fraction=missing_month_fraction,
        pet_method_provenance=pet_method_provenance,
        distribution_family=distribution_family,
        blocking_reasons=tuple(reasons),
        scientific_note=(
            "SPEI adequacy satisfied with explicit PET provenance and non-stationarity trend caveat."
            if not reasons
            else "SPEI computation CLOSED until frozen baseline, PET provenance, and completeness gates are met."
        ),
    )


def validate_fitting_vs_evaluation_separation(
    fitting_start: date,
    fitting_end: date,
    evaluation_start: date,
    evaluation_end: date,
) -> tuple[bool, str]:
    """Prevent fitting standardized drought indices on the entire period and claiming out-of-sample skill."""
    if fitting_start > fitting_end:
        return False, "INVALID_FITTING_PERIOD_ORDER"
    if evaluation_start > evaluation_end:
        return False, "INVALID_EVALUATION_PERIOD_ORDER"
    if evaluation_start <= fitting_end and evaluation_end >= fitting_start:
        return (
            False,
            "FITTING_EVALUATION_OVERLAP_LEAKAGE: Standardized index parameters must not be fit on the evaluation period.",
        )
    return True, "SEPARATE_FITTING_AND_EVALUATION_PERIODS"


# ---------------------------------------------------------------------------
# Flash Drought & Compound Heat-Drought Contracts (Section 11)
# ---------------------------------------------------------------------------


class FlashDroughtDefinitionFamily(_StrictModel):
    """Multi-definition flash drought contract (no single universal literature definition)."""

    definition_id: str
    literature_reference: str
    soil_moisture_percentile_drop_criterion: str
    intensification_rate_window_days: int
    initial_condition_criterion: str
    minimum_duration_days: int
    temperature_anomaly_context: str
    atmospheric_water_demand_context: str
    aet_pet_context: str
    single_universal_definition_exists: Literal[False] = False
    hot_dry_day_alone_sufficient: Literal[False] = False


class CompoundHeatDroughtContract(_StrictModel):
    """Contract linking a heatwave episode and a drought indicator with explicit overlap & alignment."""

    compound_event_id: str
    heatwave_episode_id: str
    drought_indicator_id: str
    temporal_overlap_start_utc: datetime
    temporal_overlap_end_utc: datetime
    spatial_overlap_entity_id: str
    spatial_support: DroughtSpatialSupport
    baseline_period_aligned: bool
    heatwave_baseline_id: str
    drought_baseline_id: str
    uncertainty_note: str
    is_synthetic: bool = False
    verified_flash_drought_claim_allowed: Literal[False] = False

    @field_validator("temporal_overlap_start_utc", "temporal_overlap_end_utc")
    @classmethod
    def _utc_vals(cls, v: datetime) -> datetime:
        out = _ensure_utc(v, "compound overlap timestamp")
        assert out is not None
        return out


FLASH_DROUGHT_DEFINITION_FAMILY: tuple[FlashDroughtDefinitionFamily, ...] = (
    FlashDroughtDefinitionFamily(
        definition_id="ford_labosier_2017_soil_moisture",
        literature_reference="Ford & Labosier (2017), Agric. Forest Meteorol. 247:414-423",
        soil_moisture_percentile_drop_criterion="Root-zone soil moisture drops from >=40th to <=20th percentile",
        intensification_rate_window_days=20,
        initial_condition_criterion="Initial soil moisture >= 40th percentile (non-drought start)",
        minimum_duration_days=20,
        temperature_anomaly_context="Tracked as diagnostic co-driver, not standalone proof",
        atmospheric_water_demand_context="VPD / evaporative demand tracked alongside SM drop",
        aet_pet_context="Optional evaporative stress context",
    ),
    FlashDroughtDefinitionFamily(
        definition_id="christian_et_al_2019_sesr",
        literature_reference="Christian et al. (2019), J. Hydrometeorol. 20(5):833-846",
        soil_moisture_percentile_drop_criterion="Standardized Evaporative Stress Ratio (SESR = ET/PET) rapid decline",
        intensification_rate_window_days=30,
        initial_condition_criterion="SESR decline across >=5 pentads reaching <=20th percentile",
        minimum_duration_days=30,
        temperature_anomaly_context="Diagnostic compound heat context",
        atmospheric_water_demand_context="PET / VPD surge drives rapid ET/PET collapse",
        aet_pet_context="Primary indicator is standardized AET/PET ratio (SESR)",
    ),
    FlashDroughtDefinitionFamily(
        definition_id="pendergrass_et_al_2020_eddi",
        literature_reference="Pendergrass et al. (2020), Nature Climate Change 10:191-199",
        soil_moisture_percentile_drop_criterion="EDDI >= 50% increase in 2 weeks sustained for >=2 additional weeks",
        intensification_rate_window_days=14,
        initial_condition_criterion="Rapid onset of extreme atmospheric evaporative demand",
        minimum_duration_days=28,
        temperature_anomaly_context="Co-tracked with Tmax/Tmin anomaly",
        atmospheric_water_demand_context="Primary driver: Evaporative Demand Drought Index (EDDI)",
        aet_pet_context="PET/ET0 demand-side; requires soil moisture confirmation for agricultural impact",
    ),
)


def validate_sequence_finite(
    values: Sequence[float | None], name: str = "series"
) -> None:
    """Reject NaN or Inf anywhere in a numeric sequence; None is permitted as explicit missingness."""
    for idx, v in enumerate(values):
        if v is not None and not math.isfinite(v):
            raise ValueError(
                f"Non-finite value ({v}) at index {idx} in {name}; NaN/Inf rejected, use None for missing."
            )
