"""MET-6 Severe Convective Storms, Tornado, Hail and Lightning Atmospheric Environment Research Engine.

Strict scientific boundaries enforced:
- Atmospheric environmental favorability is NEVER equivalent to verified tornado, hail,
  lightning, or severe storm occurrence.
- Geopotential (m^2/s^2) is explicitly converted to geopotential height (m) via g0 = 9.80665 m/s^2.
- Below-ground pressure levels (p > p_sfc or z_msl < terrain_elevation_m) are strictly excluded;
  1000 hPa is NEVER assumed to be the ground surface over Türkiye's mountainous terrain.
- True 0-6 km / 0-1 km AGL bulk shear is strictly separated from bulk_shear_10m_500hpa_proxy.
- Storm-Relative Helicity (SRH) is refused on sparse pressure-level profiles and never fabricated.
- Composite indices (CAPE*shear, SCP, STP, EHI) never substitute default missing values and are
  NEVER calibrated Türkiye tornado or hail probabilities.
- MODEL_NOT_TRAINED, NOT_MODEL_READY, negative_label_count=0, official_warning=false preserved.
"""

from __future__ import annotations

from datetime import datetime
import hashlib
import math
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Field, FiniteFloat, StrictInt

from afet360_api.science.common import Contract, Text

STANDARD_GRAVITY_MS2: float = 9.80665
MET6_ENGINE_VERSION: str = "met6r.convective_env.v2"
MET6R_SHEAR_POLICY_VERSION: str = "met6r.agl_shear_policy.v2"
MET6R_SRH_POLICY_VERSION: str = "met6r.srh_bunkers_policy.v2"
MET6R_FREEZING_POLICY_VERSION: str = "met6r.freezing_level_policy.v2"
MET6R_COMPOSITE_POLICY_VERSION: str = "met6r.composite_policy.v2"

# Versioned research policies for maximum vertical interpolation gap (m)
MAX_SHEAR_GAP_0_6KM_M: float = 1500.0
MAX_SHEAR_GAP_0_1KM_M: float = 600.0
MAX_NEAR_SURFACE_LOWER_BOUND_M: float = 150.0
MAX_SRH_GAP_0_1KM_M: float = 600.0
MAX_SRH_GAP_0_3KM_M: float = 1200.0
MAX_SRH_GAP_0_6KM_M: float = 1800.0
MIN_BUNKERS_SHEAR_MAGNITUDE_MS: float = 1.0
MAX_GEOPOTENTIAL_HEIGHT_CONSISTENCY_DIFF_M: float = 2.0
MAX_FREEZING_INTERPOLATION_GAP_M: float = 1500.0


# ---------------------------------------------------------------------------
# 1. Scientific Taxonomy (15 Distinct Concepts + Case Classification)
# ---------------------------------------------------------------------------


class ConvectiveConcept(StrEnum):
    ATMOSPHERIC_INSTABILITY = "ATMOSPHERIC_INSTABILITY"
    ATMOSPHERIC_MOISTURE = "ATMOSPHERIC_MOISTURE"
    CONVECTIVE_INHIBITION = "CONVECTIVE_INHIBITION"
    VERTICAL_WIND_SHEAR = "VERTICAL_WIND_SHEAR"
    CONVECTIVE_INITIATION = "CONVECTIVE_INITIATION"
    DEEP_CONVECTION = "DEEP_CONVECTION"
    SEVERE_CONVECTIVE_ENVIRONMENT = "SEVERE_CONVECTIVE_ENVIRONMENT"
    OBSERVED_THUNDERSTORM = "OBSERVED_THUNDERSTORM"
    OBSERVED_LIGHTNING = "OBSERVED_LIGHTNING"
    OBSERVED_HAIL = "OBSERVED_HAIL"
    OBSERVED_TORNADO = "OBSERVED_TORNADO"
    REPORTED_DAMAGE = "REPORTED_DAMAGE"
    RESEARCH_ENVIRONMENTAL_FAVORABILITY = "RESEARCH_ENVIRONMENTAL_FAVORABILITY"
    CALIBRATED_HAZARD_PROBABILITY = "CALIBRATED_HAZARD_PROBABILITY"
    OFFICIAL_WARNING = "OFFICIAL_WARNING"


class ConvectiveConceptDefinition(Contract):
    concept: ConvectiveConcept
    category: Literal["ENVIRONMENT", "OBSERVATION", "IMPACT", "MODEL_OR_DECISION"]
    implies_verified_event: bool
    is_official_warning: bool = False
    scientific_boundary: Text


MET6_CONCEPT_REGISTRY: tuple[ConvectiveConceptDefinition, ...] = (
    ConvectiveConceptDefinition(
        concept=ConvectiveConcept.ATMOSPHERIC_INSTABILITY,
        category="ENVIRONMENT",
        implies_verified_event=False,
        scientific_boundary="Buoyancy potential (e.g., CAPE > 0 J/kg); does NOT prove convective initiation or storm occurrence.",
    ),
    ConvectiveConceptDefinition(
        concept=ConvectiveConcept.ATMOSPHERIC_MOISTURE,
        category="ENVIRONMENT",
        implies_verified_event=False,
        scientific_boundary="Boundary-layer and column water vapor (dew point, RH, specific humidity); necessary ingredient, not a hazard event.",
    ),
    ConvectiveConceptDefinition(
        concept=ConvectiveConcept.CONVECTIVE_INHIBITION,
        category="ENVIRONMENT",
        implies_verified_event=False,
        scientific_boundary="Negative buoyancy barrier (CIN); high CIN suppresses weak lift but does not guarantee zero convection under strong forcing.",
    ),
    ConvectiveConceptDefinition(
        concept=ConvectiveConcept.VERTICAL_WIND_SHEAR,
        category="ENVIRONMENT",
        implies_verified_event=False,
        scientific_boundary="Vector wind difference across an atmospheric layer (m/s); favors storm organization only if deep convection initiates.",
    ),
    ConvectiveConceptDefinition(
        concept=ConvectiveConcept.CONVECTIVE_INITIATION,
        category="ENVIRONMENT",
        implies_verified_event=False,
        scientific_boundary="Lifting of parcels to the LFC; cannot be inferred solely from coarse reanalysis CAPE/CIN.",
    ),
    ConvectiveConceptDefinition(
        concept=ConvectiveConcept.DEEP_CONVECTION,
        category="ENVIRONMENT",
        implies_verified_event=False,
        scientific_boundary="Vigorous vertical convective clouds; requires radar, satellite, or station evidence rather than instability alone.",
    ),
    ConvectiveConceptDefinition(
        concept=ConvectiveConcept.SEVERE_CONVECTIVE_ENVIRONMENT,
        category="ENVIRONMENT",
        implies_verified_event=False,
        scientific_boundary="Co-location of instability, moisture, and shear favorable to organized storms; NOT a verified tornado or hail event.",
    ),
    ConvectiveConceptDefinition(
        concept=ConvectiveConcept.OBSERVED_THUNDERSTORM,
        category="OBSERVATION",
        implies_verified_event=True,
        scientific_boundary="Direct station present-weather, radar, or lightning-confirmed thunderstorm observation.",
    ),
    ConvectiveConceptDefinition(
        concept=ConvectiveConcept.OBSERVED_LIGHTNING,
        category="OBSERVATION",
        implies_verified_event=True,
        scientific_boundary="Direct optical (satellite) or radio-frequency (ground network) flash/stroke detection; NEVER fabricated from CAPE.",
    ),
    ConvectiveConceptDefinition(
        concept=ConvectiveConcept.OBSERVED_HAIL,
        category="OBSERVATION",
        implies_verified_event=True,
        scientific_boundary="Ground-verified hail occurrence/diameter; freezing-level height or CAPE does NOT yield hail diameter.",
    ),
    ConvectiveConceptDefinition(
        concept=ConvectiveConcept.OBSERVED_TORNADO,
        category="OBSERVATION",
        implies_verified_event=True,
        scientific_boundary="Verified land tornado or waterspout report with spatial/temporal provenance; distinct from F/EF/IF rating and environment.",
    ),
    ConvectiveConceptDefinition(
        concept=ConvectiveConcept.REPORTED_DAMAGE,
        category="IMPACT",
        implies_verified_event=True,
        scientific_boundary="Observed societal, agricultural, or structural damage; requires verified impact catalog (MET-2 blocked for MGM/AFAD/ESWD).",
    ),
    ConvectiveConceptDefinition(
        concept=ConvectiveConcept.RESEARCH_ENVIRONMENTAL_FAVORABILITY,
        category="MODEL_OR_DECISION",
        implies_verified_event=False,
        scientific_boundary="Uncalibrated research diagnostic combining atmospheric ingredients; NOT a national hazard probability.",
    ),
    ConvectiveConceptDefinition(
        concept=ConvectiveConcept.CALIBRATED_HAZARD_PROBABILITY,
        category="MODEL_OR_DECISION",
        implies_verified_event=False,
        scientific_boundary="Requires verified multi-year event + negative inventory and independent validation; currently NOT_MODEL_READY / MODEL_NOT_TRAINED.",
    ),
    ConvectiveConceptDefinition(
        concept=ConvectiveConcept.OFFICIAL_WARNING,
        category="MODEL_OR_DECISION",
        implies_verified_event=False,
        is_official_warning=True,
        scientific_boundary="Exclusively issued by MGM / AFAD; AFET360 never generates official severe storm warnings.",
    ),
)


class CaseStudyClassification(StrEnum):
    VERIFIED_EVENT_CASE = "VERIFIED_EVENT_CASE"
    REPORTED_EVENT_CASE = "REPORTED_EVENT_CASE"
    METEOROLOGICAL_EXTREME_CASE = "METEOROLOGICAL_EXTREME_CASE"
    ENVIRONMENT_ONLY_CASE = "ENVIRONMENT_ONLY_CASE"


# ---------------------------------------------------------------------------
# 2. Atmospheric Variable Registry (16+ Convective Variables)
# ---------------------------------------------------------------------------


class ConvectiveVariableSpec(Contract):
    variable_id: Text
    display_name: Text
    native_units: Text
    normalized_units: Text
    vertical_coordinate: Literal[
        "SINGLE_LEVEL_COLUMN",
        "SURFACE_2M",
        "SURFACE_10M",
        "SURFACE",
        "ISOBARIC_HPA",
        "HEIGHT_AGL_M",
        "HEIGHT_MSL_M",
        "CLOUD_TOP",
    ]
    physical_definition: Text
    source_derivation: Text
    scientific_restrictions: Text


MET6_CONVECTIVE_VARIABLE_REGISTRY: tuple[ConvectiveVariableSpec, ...] = (
    ConvectiveVariableSpec(
        variable_id="cape",
        display_name="Convective Available Potential Energy (CAPE)",
        native_units="J/kg",
        normalized_units="J/kg",
        vertical_coordinate="SINGLE_LEVEL_COLUMN",
        physical_definition="Vertical integral of positive buoyancy between LFC and EL for a specified parcel.",
        source_derivation="Model column diagnostic (parcel definition MUST be recorded: SB, ML, or MU).",
        scientific_restrictions="CAPE > 0 does not guarantee convective initiation, lightning, hail, or tornado.",
    ),
    ConvectiveVariableSpec(
        variable_id="cin",
        display_name="Convective Inhibition (CIN)",
        native_units="J/kg",
        normalized_units="J/kg",
        vertical_coordinate="SINGLE_LEVEL_COLUMN",
        physical_definition="Vertical integral of negative buoyancy below the LFC resisting parcel ascent.",
        source_derivation="Model column diagnostic (sign convention MUST be normalized explicitly).",
        scientific_restrictions="High CIN does not make convection impossible under strong synoptic or orographic forcing.",
    ),
    ConvectiveVariableSpec(
        variable_id="temperature_profile",
        display_name="Isobaric Air Temperature Profile",
        native_units="K or degC",
        normalized_units="degC",
        vertical_coordinate="ISOBARIC_HPA",
        physical_definition="Air temperature on pressure levels above local terrain.",
        source_derivation="Pressure-level reanalysis, NWP, or radiosonde sounding.",
        scientific_restrictions="Levels below surface pressure or terrain elevation MUST be excluded.",
    ),
    ConvectiveVariableSpec(
        variable_id="relative_humidity_profile",
        display_name="Isobaric Relative Humidity Profile",
        native_units="%",
        normalized_units="%",
        vertical_coordinate="ISOBARIC_HPA",
        physical_definition="Ratio of water vapor partial pressure to saturation vapor pressure on pressure levels.",
        source_derivation="Pressure-level reanalysis, NWP, or radiosonde.",
        scientific_restrictions="Missing humidity levels prevent thermodynamic CAPE/wet-bulb computation.",
    ),
    ConvectiveVariableSpec(
        variable_id="specific_humidity_profile",
        display_name="Isobaric Specific Humidity Profile",
        native_units="kg/kg",
        normalized_units="kg/kg",
        vertical_coordinate="ISOBARIC_HPA",
        physical_definition="Mass of water vapor per unit mass of moist air on pressure levels.",
        source_derivation="Pressure-level reanalysis or derived from T, RH, and p.",
        scientific_restrictions="Must not be fabricated when humidity observations are absent.",
    ),
    ConvectiveVariableSpec(
        variable_id="dew_point_2m",
        display_name="2m Dew Point Temperature",
        native_units="K or degC",
        normalized_units="degC",
        vertical_coordinate="SURFACE_2M",
        physical_definition="Temperature at 2 m AGL to which air must be cooled at constant pressure for saturation.",
        source_derivation="Surface reanalysis, NWP, or ISD station observation.",
        scientific_restrictions="Point station dew point has different spatial support than 0.25 deg grid mean.",
    ),
    ConvectiveVariableSpec(
        variable_id="surface_pressure",
        display_name="Surface Pressure",
        native_units="Pa or hPa",
        normalized_units="hPa",
        vertical_coordinate="SURFACE",
        physical_definition="Atmospheric pressure at local terrain/model surface.",
        source_derivation="Model surface field or station barometer.",
        scientific_restrictions="Required to exclude subterranean pressure levels over Anatolian highlands.",
    ),
    ConvectiveVariableSpec(
        variable_id="geopotential",
        display_name="Geopotential (Phi)",
        native_units="m2/s2",
        normalized_units="m2/s2",
        vertical_coordinate="ISOBARIC_HPA",
        physical_definition="Gravitational potential energy per unit mass relative to mean sea level.",
        source_derivation="ERA5 / ECMWF pressure-level product.",
        scientific_restrictions="NEVER equate directly to metres; MUST divide by g0 = 9.80665 m/s^2.",
    ),
    ConvectiveVariableSpec(
        variable_id="geopotential_height",
        display_name="Geopotential Height (Z)",
        native_units="gpm or m",
        normalized_units="m",
        vertical_coordinate="HEIGHT_MSL_M",
        physical_definition="Geopotential divided by standard gravity g0 = 9.80665 m/s^2 (MSL reference).",
        source_derivation="Direct NWP/radiosonde height or Phi / 9.80665.",
        scientific_restrictions="MSL height != AGL height; subtract local terrain elevation for AGL.",
    ),
    ConvectiveVariableSpec(
        variable_id="terrain_elevation",
        display_name="Terrain / Model Orography Elevation",
        native_units="m",
        normalized_units="m",
        vertical_coordinate="HEIGHT_MSL_M",
        physical_definition="Local ground height above mean sea level.",
        source_derivation="Model orography (surface geopotential / g0) or station elevation.",
        scientific_restrictions="Model orography smooths steep Turkish mountains relative to station elevation.",
    ),
    ConvectiveVariableSpec(
        variable_id="u_v_wind_profile",
        display_name="Isobaric Horizontal Wind Components (U, V)",
        native_units="m/s",
        normalized_units="m/s",
        vertical_coordinate="ISOBARIC_HPA",
        physical_definition="Zonal (eastward U) and meridional (northward V) wind components on pressure levels.",
        source_derivation="Pressure-level reanalysis/NWP or radiosonde wind speed & direction.",
        scientific_restrictions="Vector differences must be computed in (U, V) space, never scalar speed differences.",
    ),
    ConvectiveVariableSpec(
        variable_id="convective_precipitation",
        display_name="Convective Precipitation",
        native_units="m or mm",
        normalized_units="mm",
        vertical_coordinate="SURFACE",
        physical_definition="Parameterized convective component of model precipitation.",
        source_derivation="NWP/reanalysis cumulus parameterization.",
        scientific_restrictions="Model parameterization output; NOT an observed hail or severe storm report.",
    ),
    ConvectiveVariableSpec(
        variable_id="total_precipitation",
        display_name="Total Precipitation",
        native_units="m or mm",
        normalized_units="mm",
        vertical_coordinate="SURFACE",
        physical_definition="Sum of large-scale and convective precipitation over an accumulation interval.",
        source_derivation="Reanalysis, NWP, or gauge observation.",
        scientific_restrictions="Grid-box mean underestimates localized convective point extremes.",
    ),
    ConvectiveVariableSpec(
        variable_id="vertical_velocity",
        display_name="Pressure Vertical Velocity (Omega)",
        native_units="Pa/s",
        normalized_units="Pa/s",
        vertical_coordinate="ISOBARIC_HPA",
        physical_definition="Rate of pressure change following motion (negative omega = ascent).",
        source_derivation="Pressure-level reanalysis/NWP.",
        scientific_restrictions="Coarse-grid omega reflects synoptic ascent, not storm-scale convective updrafts.",
    ),
    ConvectiveVariableSpec(
        variable_id="freezing_level_height",
        display_name="0 degC Isotherm (Freezing Level) Height",
        native_units="m",
        normalized_units="m",
        vertical_coordinate="HEIGHT_AGL_M",
        physical_definition="Height(s) where dry-bulb air temperature crosses 0 degC above terrain.",
        source_derivation="Linear interpolation of above-ground temperature-height profile.",
        scientific_restrictions="Distinct from wet-bulb zero height; NOT a hail diameter predictor.",
    ),
    ConvectiveVariableSpec(
        variable_id="cloud_top_temperature",
        display_name="Satellite IR Cloud-Top Brightness Temperature",
        native_units="K or degC",
        normalized_units="degC",
        vertical_coordinate="CLOUD_TOP",
        physical_definition="Infrared brightness temperature near 10.8 um window channel.",
        source_derivation="EUMETSAT Meteosat MSG/MTG IR channel (metadata-only if unacquired).",
        scientific_restrictions="Cold cloud top != radar reflectivity and does NOT verify hail or tornado.",
    ),
    ConvectiveVariableSpec(
        variable_id="vertical_wind_shear_0_6km_agl",
        display_name="True 0-6 km AGL Deep-Layer Bulk Wind Shear",
        native_units="m/s",
        normalized_units="m/s",
        vertical_coordinate="HEIGHT_AGL_M",
        physical_definition="Magnitude of vector wind difference between near-surface (10 m AGL) and 6000 m AGL.",
        source_derivation="Vertical height-AGL interpolation across above-ground wind profile.",
        scientific_restrictions="Distinct from bulk_shear_10m_500hpa_proxy; requires valid height AGL bracketing.",
    ),
    ConvectiveVariableSpec(
        variable_id="bulk_shear_10m_500hpa_proxy",
        display_name="10m to 500 hPa Pressure-Level Bulk Shear Proxy",
        native_units="m/s",
        normalized_units="m/s",
        vertical_coordinate="ISOBARIC_HPA",
        physical_definition="Vector wind difference between 10 m AGL and 500 hPa isobaric surface.",
        source_derivation="10 m wind and 500 hPa wind.",
        scientific_restrictions="PROXY ONLY: 500 hPa height varies seasonally and over high Turkish terrain (~4-5.5 km AGL).",
    ),
    ConvectiveVariableSpec(
        variable_id="vertical_wind_shear_0_1km_agl",
        display_name="True 0-1 km AGL Low-Level Bulk Wind Shear",
        native_units="m/s",
        normalized_units="m/s",
        vertical_coordinate="HEIGHT_AGL_M",
        physical_definition="Magnitude of vector wind difference between 10 m AGL and 1000 m AGL.",
        source_derivation="High-resolution near-surface vertical wind profile.",
        scientific_restrictions="Refused if near-surface vertical resolution is too sparse (e.g. only 1000/850/500 hPa).",
    ),
    ConvectiveVariableSpec(
        variable_id="srh_0_1km_agl",
        display_name="0-1 km AGL Storm-Relative Helicity (SRH)",
        native_units="m2/s2",
        normalized_units="m2/s2",
        vertical_coordinate="HEIGHT_AGL_M",
        physical_definition="Streamwise vorticity integration over 0-1 km AGL relative to Bunkers storm motion.",
        source_derivation="High-resolution vertical wind profile + Bunkers right-mover storm motion.",
        scientific_restrictions="Refused on sparse pressure-level grids; computed SRH != observed physical storm helicity.",
    ),
    ConvectiveVariableSpec(
        variable_id="srh_0_3km_agl",
        display_name="0-3 km AGL Storm-Relative Helicity (SRH)",
        native_units="m2/s2",
        normalized_units="m2/s2",
        vertical_coordinate="HEIGHT_AGL_M",
        physical_definition="Streamwise vorticity integration over 0-3 km AGL relative to Bunkers storm motion.",
        source_derivation="High-resolution vertical wind profile + Bunkers right-mover storm motion.",
        scientific_restrictions="Refused on sparse pressure-level grids; sensitive to assumed storm motion vector.",
    ),
)


# ---------------------------------------------------------------------------
# 2b. Atmospheric Source Provenance (MET-6R Hardening)
# ---------------------------------------------------------------------------


class AtmosphericSourceProvenance(Contract):
    """Explicit atmospheric data provenance distinguishing reanalysis, seamless forecast, and single run."""

    provider_name: Text
    api_product: Text
    product_class: Literal[
        "SEAMLESS_HISTORICAL_FORECAST_SERIES",
        "SINGLE_FORECAST_RUN",
        "PREVIOUS_RUNS_LEAD_SERIES",
        "ERA5_REANALYSIS",
        "RADIOSONDE_OBSERVATION",
        "SYNTHETIC_ANALYTICAL",
        "UNKNOWN",
    ]
    requested_model: Text
    actual_model_identity: Text | None = None
    model_version: Text | None = None
    native_spatial_resolution: Text | None = None
    requested_latitude: FiniteFloat
    requested_longitude: FiniteFloat
    returned_latitude: FiniteFloat | None = None
    returned_longitude: FiniteFloat | None = None
    requested_elevation_m: FiniteFloat | None = None
    returned_elevation_m: FiniteFloat | None = None
    native_model_orography_m: FiniteFloat | None = None
    downscaling_configuration: Literal[
        "OPEN_METEO_90M_DEM_DEFAULT",
        "DISABLED_ELEVATION_NAN",
        "NATIVE_MODEL_GRID",
        "POINT_OBSERVATION",
        "UNKNOWN",
    ] = "UNKNOWN"
    cell_selection: Literal[
        "LAND_DEFAULT", "SEA", "NEAREST", "POINT_OBSERVATION", "UNKNOWN"
    ] = "UNKNOWN"
    vertical_coordinate: Literal[
        "ISOBARIC_HPA", "HYBRID_MODEL_LEVEL", "HEIGHT_AGL_M"
    ] = "ISOBARIC_HPA"
    forecast_initialized_at_utc: Text | None = None
    issue_time_utc: Text | None = None
    valid_time_utc: Text
    retrieved_at_utc: Text | None = None
    forecast_lead_hours: FiniteFloat | None = None
    source_revision: Text
    strict_as_of_eligible: bool = False
    independent_forecast_validation: bool = False
    provenance_note: Text


def build_open_meteo_historical_forecast_provenance(
    *,
    requested_latitude: float,
    requested_longitude: float,
    returned_latitude: float | None,
    returned_longitude: float | None,
    returned_elevation_m: float | None,
    valid_time_utc: str,
    retrieved_at_utc: str | None,
    source_revision: str,
    requested_model: str = "best_match",
    requested_elevation_m: float | None = None,
    elevation_nan_disabled: bool = False,
) -> AtmosphericSourceProvenance:
    """Build honest provenance for Open-Meteo Historical Forecast API (never claims single model or strict as-of)."""
    is_best_match = requested_model.strip().lower() in ("best_match", "", "auto")
    downscaling: Literal[
        "OPEN_METEO_90M_DEM_DEFAULT",
        "DISABLED_ELEVATION_NAN",
        "NATIVE_MODEL_GRID",
        "POINT_OBSERVATION",
        "UNKNOWN",
    ] = (
        "DISABLED_ELEVATION_NAN"
        if elevation_nan_disabled
        else "OPEN_METEO_90M_DEM_DEFAULT"
    )
    return AtmosphericSourceProvenance(
        provider_name="Open-Meteo",
        api_product="historical-forecast-api",
        product_class="SEAMLESS_HISTORICAL_FORECAST_SERIES",
        requested_model=requested_model,
        actual_model_identity="UNKNOWN_SEAMLESS_MULTI_MODEL_BEST_MATCH"
        if is_best_match
        else None,
        model_version=None,
        native_spatial_resolution=None,
        requested_latitude=requested_latitude,
        requested_longitude=requested_longitude,
        returned_latitude=returned_latitude,
        returned_longitude=returned_longitude,
        requested_elevation_m=requested_elevation_m,
        returned_elevation_m=returned_elevation_m,
        native_model_orography_m=returned_elevation_m
        if elevation_nan_disabled
        else None,
        downscaling_configuration=downscaling,
        cell_selection="LAND_DEFAULT",
        vertical_coordinate="ISOBARIC_HPA",
        forecast_initialized_at_utc=None,
        issue_time_utc=None,
        valid_time_utc=valid_time_utc,
        retrieved_at_utc=retrieved_at_utc,
        forecast_lead_hours=None,
        source_revision=source_revision,
        strict_as_of_eligible=False,
        independent_forecast_validation=False,
        provenance_note=(
            "Open-Meteo Historical Forecast API (seamless multi-model best_match, 90m DEM default). "
            "Distinct from ERA5, Single Runs & Previous Runs; strict_as_of_eligible=false."
        ),
    )


# ---------------------------------------------------------------------------
# 3. Geopotential & Vertical Profile Normalization Engine (MET-6R Hardened)
# ---------------------------------------------------------------------------


def geopotential_to_height_m(geopotential_m2_s2: float) -> float:
    """Convert geopotential (m^2/s^2) to geopotential height (m MSL) via standard gravity."""
    if not math.isfinite(geopotential_m2_s2):
        raise ValueError(f"Non-finite geopotential value: {geopotential_m2_s2}")
    return round(geopotential_m2_s2 / STANDARD_GRAVITY_MS2, 2)


def wind_speed_dir_to_uv(
    speed_ms: float, direction_from_deg: float
) -> tuple[float, float]:
    """Convert meteorological wind speed (m/s) and direction-from (deg) to (U, V) in m/s."""
    if not (math.isfinite(speed_ms) and math.isfinite(direction_from_deg)):
        raise ValueError("Non-finite wind speed or direction")
    if speed_ms < 0.0:
        raise ValueError(f"Negative wind speed: {speed_ms}")
    rad = math.radians(direction_from_deg)
    u = -speed_ms * math.sin(rad)
    v = -speed_ms * math.cos(rad)
    return (round(u, 4), round(v, 4))


def _validate_tz_aware_iso(ts: str) -> str:
    """Require timezone-aware ISO-8601 timestamp."""
    cleaned = ts.strip()
    if cleaned.endswith("Z"):
        cleaned_parse = cleaned[:-1] + "+00:00"
    else:
        cleaned_parse = cleaned
    try:
        dt = datetime.fromisoformat(cleaned_parse)
    except ValueError as exc:
        raise ValueError(f"Invalid ISO-8601 valid_time_utc: {ts}") from exc
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError(
            f"valid_time_utc must be timezone-aware (naive timestamp rejected): {ts}"
        )
    return ts


class RawPressureLevelPoint(Contract):
    """Input observation/model sample at one isobaric level."""

    pressure_hpa: Annotated[FiniteFloat, Field(gt=0.0, le=1100.0)]
    temperature_c: FiniteFloat | None = None
    relative_humidity_pct: FiniteFloat | None = None
    specific_humidity_kg_kg: FiniteFloat | None = None
    geopotential_m2_s2: FiniteFloat | None = None
    geopotential_height_m: FiniteFloat | None = None
    u_wind_ms: FiniteFloat | None = None
    v_wind_ms: FiniteFloat | None = None
    vertical_velocity_pa_s: FiniteFloat | None = None


class NormalizedProfileLevel(Contract):
    """Validated vertical profile level with explicit MSL/model-AGL/station-AGL separation."""

    pressure_hpa: FiniteFloat
    temperature_c: FiniteFloat | None = None
    relative_humidity_pct: FiniteFloat | None = None
    specific_humidity_kg_kg: FiniteFloat | None = None
    geopotential_height_msl_m: FiniteFloat
    height_agl_m: FiniteFloat
    model_relative_agl_m: FiniteFloat | None = None
    station_relative_estimated_agl_m: FiniteFloat | None = None
    u_wind_ms: FiniteFloat | None = None
    v_wind_ms: FiniteFloat | None = None
    vertical_velocity_pa_s: FiniteFloat | None = None
    below_ground_excluded: bool = False


class NormalizedVerticalProfile(Contract):
    """Normalized vertical atmospheric profile with full terrain/provenance/integrity metadata."""

    profile_id: Text
    processing_method_version: Text = MET6_ENGINE_VERSION
    source_dataset_id: Text
    source_revision: Text
    model_identity: Text = "UNKNOWN"
    entity_id: Text
    latitude: FiniteFloat
    longitude: FiniteFloat
    valid_time_utc: Text
    terrain_elevation_m: FiniteFloat
    station_elevation_msl_m: FiniteFloat | None = None
    requested_elevation_m: FiniteFloat | None = None
    api_returned_elevation_m: FiniteFloat | None = None
    model_terrain_elevation_m: FiniteFloat | None = None
    elevation_evidence_class: Literal[
        "VERIFIED_MODEL_OROGRAPHY",
        "API_RETURNED_DEM_ELEVATION_UNVERIFIED_OROGRAPHY",
        "STATION_ELEVATION_ONLY",
        "SYNTHETIC_ANALYTICAL",
        "UNKNOWN",
    ] = "UNKNOWN"
    elevation_uncertainty_m: FiniteFloat | None = None
    agl_classification: Literal[
        "MODEL_RELATIVE_AGL",
        "PARTIAL_RESEARCH_ESTIMATE",
        "STATION_RELATIVE_ESTIMATE",
        "SYNTHETIC_EXACT",
    ] = "PARTIAL_RESEARCH_ESTIMATE"
    surface_pressure_hpa: FiniteFloat | None = None
    surface_10m_u_ms: FiniteFloat | None = None
    surface_10m_v_ms: FiniteFloat | None = None
    surface_2m_temp_c: FiniteFloat | None = None
    surface_2m_dewpoint_c: FiniteFloat | None = None
    vertical_velocity_convention: Literal[
        "PRESSURE_OMEGA_PA_S_NEGATIVE_ASCENT", "NOT_APPLICABLE"
    ] = "NOT_APPLICABLE"
    total_input_levels: Annotated[StrictInt, Field(ge=0)]
    below_ground_excluded_count: Annotated[StrictInt, Field(ge=0)]
    above_ground_levels: tuple[NormalizedProfileLevel, ...]
    profile_integrity_status: Literal[
        "VALID", "PARTIAL_WITH_WARNINGS", "QUALITY_CONFLICT"
    ] = "VALID"
    quality_conflicts: tuple[Text, ...] = ()
    vertical_support_0_6km_agl: bool
    vertical_support_0_1km_agl: bool
    vertical_support_srh: bool
    is_synthetic: bool = False
    provenance: AtmosphericSourceProvenance | None = None
    vertical_quality_note: Text


def normalize_pressure_level_profile(
    *,
    source_dataset_id: str,
    source_revision: str,
    entity_id: str,
    latitude: float,
    longitude: float,
    valid_time_utc: str,
    terrain_elevation_m: float,
    raw_levels: list[RawPressureLevelPoint],
    surface_pressure_hpa: float | None = None,
    surface_10m_u_ms: float | None = None,
    surface_10m_v_ms: float | None = None,
    surface_2m_temp_c: float | None = None,
    surface_2m_dewpoint_c: float | None = None,
    station_elevation_msl_m: float | None = None,
    requested_elevation_m: float | None = None,
    api_returned_elevation_m: float | None = None,
    model_terrain_elevation_m: float | None = None,
    elevation_evidence_class: Literal[
        "VERIFIED_MODEL_OROGRAPHY",
        "API_RETURNED_DEM_ELEVATION_UNVERIFIED_OROGRAPHY",
        "STATION_ELEVATION_ONLY",
        "SYNTHETIC_ANALYTICAL",
        "UNKNOWN",
    ]
    | None = None,
    elevation_uncertainty_m: float | None = None,
    model_identity: str = "UNKNOWN",
    provenance: AtmosphericSourceProvenance | None = None,
    is_synthetic: bool = False,
) -> NormalizedVerticalProfile:
    """Normalize pressure levels, verify physical/monotonic integrity, and separate elevation evidence."""
    if not raw_levels:
        raise ValueError("Cannot normalize an empty pressure-level list")
    if not (math.isfinite(latitude) and -90.0 <= latitude <= 90.0):
        raise ValueError(f"Latitude out of valid bounds [-90, 90]: {latitude}")
    if not (math.isfinite(longitude) and -180.0 <= longitude <= 180.0):
        raise ValueError(f"Longitude out of valid bounds [-180, 180]: {longitude}")
    _validate_tz_aware_iso(valid_time_utc)
    if not math.isfinite(terrain_elevation_m):
        raise ValueError("Terrain elevation must be finite")
    if surface_pressure_hpa is not None and (
        not math.isfinite(surface_pressure_hpa)
        or not (300.0 <= surface_pressure_hpa <= 1100.0)
    ):
        raise ValueError(
            f"Surface pressure out of physical bounds [300, 1100] hPa: {surface_pressure_hpa}"
        )

    # Determine elevation evidence class & AGL classification honestly
    if elevation_evidence_class is None:
        if is_synthetic:
            resolved_elev_class: Literal[
                "VERIFIED_MODEL_OROGRAPHY",
                "API_RETURNED_DEM_ELEVATION_UNVERIFIED_OROGRAPHY",
                "STATION_ELEVATION_ONLY",
                "SYNTHETIC_ANALYTICAL",
                "UNKNOWN",
            ] = "SYNTHETIC_ANALYTICAL"
        elif model_terrain_elevation_m is not None:
            resolved_elev_class = "VERIFIED_MODEL_OROGRAPHY"
        elif api_returned_elevation_m is not None:
            resolved_elev_class = "API_RETURNED_DEM_ELEVATION_UNVERIFIED_OROGRAPHY"
        elif station_elevation_msl_m is not None:
            resolved_elev_class = "STATION_ELEVATION_ONLY"
        else:
            resolved_elev_class = "UNKNOWN"
    else:
        resolved_elev_class = elevation_evidence_class

    if resolved_elev_class == "SYNTHETIC_ANALYTICAL":
        agl_class: Literal[
            "MODEL_RELATIVE_AGL",
            "PARTIAL_RESEARCH_ESTIMATE",
            "STATION_RELATIVE_ESTIMATE",
            "SYNTHETIC_EXACT",
        ] = "SYNTHETIC_EXACT"
    elif resolved_elev_class == "VERIFIED_MODEL_OROGRAPHY":
        agl_class = "MODEL_RELATIVE_AGL"
    elif resolved_elev_class == "STATION_ELEVATION_ONLY":
        agl_class = "STATION_RELATIVE_ESTIMATE"
    else:
        agl_class = "PARTIAL_RESEARCH_ESTIMATE"

    seen_pressures: set[float] = set()
    above_ground: list[NormalizedProfileLevel] = []
    below_ground_excluded = 0
    conflicts: list[str] = []
    has_omega = False

    # Sort descending by pressure (surface -> top of atmosphere)
    sorted_raw = sorted(raw_levels, key=lambda x: x.pressure_hpa, reverse=True)
    prev_z_msl: float | None = None
    prev_p_hpa: float | None = None

    for lvl in sorted_raw:
        p_key = round(float(lvl.pressure_hpa), 3)
        if p_key in seen_pressures:
            raise ValueError(
                f"Duplicate pressure level {lvl.pressure_hpa} hPa in profile"
            )
        seen_pressures.add(p_key)

        if lvl.geopotential_height_m is not None and lvl.geopotential_m2_s2 is not None:
            z_from_phi = geopotential_to_height_m(float(lvl.geopotential_m2_s2))
            z_direct = float(lvl.geopotential_height_m)
            diff_m = abs(z_from_phi - z_direct)
            if diff_m > MAX_GEOPOTENTIAL_HEIGHT_CONSISTENCY_DIFF_M:
                raise ValueError(
                    f"Geopotential/height inconsistency at {lvl.pressure_hpa} hPa: "
                    f"Phi/g0={z_from_phi:.2f} m vs Z={z_direct:.2f} m (diff={diff_m:.2f} m)"
                )
            z_msl = z_direct
        elif lvl.geopotential_height_m is not None:
            z_msl = float(lvl.geopotential_height_m)
        elif lvl.geopotential_m2_s2 is not None:
            z_msl = geopotential_to_height_m(float(lvl.geopotential_m2_s2))
        else:
            raise ValueError(
                f"Pressure level {lvl.pressure_hpa} hPa lacks both geopotential and geopotential_height_m"
            )

        # Monotonic height check as pressure strictly decreases
        if prev_z_msl is not None and prev_p_hpa is not None:
            if abs(z_msl - prev_z_msl) <= 1e-3:
                conflicts.append(
                    f"DUPLICATE_GEOPOTENTIAL_HEIGHT: {prev_p_hpa:.1f}->{lvl.pressure_hpa:.1f} hPa both at {z_msl:.2f} m MSL"
                )
            elif z_msl < prev_z_msl:
                conflicts.append(
                    f"NON_MONOTONIC_HEIGHT_ORDER: {prev_p_hpa:.1f} hPa ({prev_z_msl:.2f} m) > {lvl.pressure_hpa:.1f} hPa ({z_msl:.2f} m)"
                )
        prev_z_msl = z_msl
        prev_p_hpa = float(lvl.pressure_hpa)

        # Physical humidity range checks (never silently drop!)
        if lvl.relative_humidity_pct is not None and not (
            0.0 <= lvl.relative_humidity_pct <= 105.0
        ):
            conflicts.append(
                f"RH_OUT_OF_PHYSICAL_BOUNDS: {lvl.pressure_hpa:.1f} hPa RH={lvl.relative_humidity_pct}%"
            )
        if lvl.specific_humidity_kg_kg is not None and not (
            0.0 <= lvl.specific_humidity_kg_kg <= 0.06
        ):
            conflicts.append(
                f"SPECIFIC_HUMIDITY_OUT_OF_BOUNDS: {lvl.pressure_hpa:.1f} hPa q={lvl.specific_humidity_kg_kg} kg/kg"
            )
        if lvl.vertical_velocity_pa_s is not None:
            has_omega = True

        z_agl = round(z_msl - terrain_elevation_m, 2)
        model_agl = (
            round(z_msl - model_terrain_elevation_m, 2)
            if model_terrain_elevation_m is not None
            else None
        )
        station_agl = (
            round(z_msl - station_elevation_msl_m, 2)
            if station_elevation_msl_m is not None
            else None
        )
        is_below_ground = z_agl < 0.0 or (
            surface_pressure_hpa is not None and lvl.pressure_hpa > surface_pressure_hpa
        )
        if is_below_ground:
            below_ground_excluded += 1
            continue

        above_ground.append(
            NormalizedProfileLevel(
                pressure_hpa=lvl.pressure_hpa,
                temperature_c=lvl.temperature_c,
                relative_humidity_pct=lvl.relative_humidity_pct,
                specific_humidity_kg_kg=lvl.specific_humidity_kg_kg,
                geopotential_height_msl_m=round(z_msl, 2),
                height_agl_m=z_agl,
                model_relative_agl_m=model_agl,
                station_relative_estimated_agl_m=station_agl,
                u_wind_ms=lvl.u_wind_ms,
                v_wind_ms=lvl.v_wind_ms,
                vertical_velocity_pa_s=lvl.vertical_velocity_pa_s,
                below_ground_excluded=False,
            )
        )

    has_height_conflict = any(
        c.startswith(("NON_MONOTONIC_HEIGHT_ORDER", "DUPLICATE_GEOPOTENTIAL_HEIGHT"))
        for c in conflicts
    )
    if conflicts:
        integrity_status: Literal[
            "VALID", "PARTIAL_WITH_WARNINGS", "QUALITY_CONFLICT"
        ] = "QUALITY_CONFLICT" if has_height_conflict else "PARTIAL_WITH_WARNINGS"
    else:
        integrity_status = "VALID"

    # Sort above-ground levels strictly by ascending height AGL
    above_ground.sort(key=lambda x: x.height_agl_m)

    wind_heights = [
        lvl.height_agl_m
        for lvl in above_ground
        if lvl.u_wind_ms is not None and lvl.v_wind_ms is not None
    ]
    has_sfc_wind = surface_10m_u_ms is not None and surface_10m_v_ms is not None
    effective_low = (
        10.0 if has_sfc_wind else (wind_heights[0] if wind_heights else 99999.0)
    )
    effective_high = wind_heights[-1] if wind_heights else 0.0

    # Strict near-surface & vertical gap gating (MET-6R)
    all_wind_z = ([10.0] if has_sfc_wind else []) + [
        h for h in wind_heights if (not has_sfc_wind or h > 11.0)
    ]

    def _max_gap_in_layer(z_pts: list[float], top_limit: float) -> float | None:
        if len(z_pts) < 2:
            return None
        # Include all points up to and including the first point >= top_limit
        relevant: list[float] = []
        for z in z_pts:
            relevant.append(z)
            if z >= top_limit:
                break
        if len(relevant) < 2 or relevant[-1] < top_limit:
            return None
        return max(relevant[i + 1] - relevant[i] for i in range(len(relevant) - 1))

    gap_0_6km = _max_gap_in_layer(all_wind_z, 6000.0)
    gap_0_1km = _max_gap_in_layer(all_wind_z, 1000.0)
    gap_0_3km = _max_gap_in_layer(all_wind_z, 3000.0)

    levels_up_to_6500 = [h for h in wind_heights if h <= 6500.0]
    levels_up_to_1500 = [h for h in wind_heights if h <= 1500.0]

    support_0_6km = (
        not has_height_conflict
        and effective_low <= MAX_NEAR_SURFACE_LOWER_BOUND_M
        and effective_high >= 6000.0
        and (len(levels_up_to_6500) + (1 if has_sfc_wind else 0)) >= 4
        and gap_0_6km is not None
        and gap_0_6km <= MAX_SHEAR_GAP_0_6KM_M
    )

    support_0_1km = (
        not has_height_conflict
        and effective_low <= MAX_NEAR_SURFACE_LOWER_BOUND_M
        and effective_high >= 1000.0
        and (len(levels_up_to_1500) + (1 if has_sfc_wind else 0)) >= 3
        and gap_0_1km is not None
        and gap_0_1km <= MAX_SHEAR_GAP_0_1KM_M
    )

    # Layer-specific SRH readiness check (0-500m, 0-3km, 5.5-6km support)
    has_0_500m = any(z <= 500.0 for z in all_wind_z) and (
        sum(1 for z in all_wind_z if z <= 600.0) >= 2
    )
    has_5500_6000m = effective_high >= 6000.0 and any(
        4200.0 <= z <= 6000.0 for z in all_wind_z
    )
    support_srh = (
        not has_height_conflict
        and support_0_6km
        and support_0_1km
        and has_0_500m
        and has_5500_6000m
        and gap_0_3km is not None
        and gap_0_3km <= MAX_SRH_GAP_0_3KM_M
        and gap_0_6km is not None
        and gap_0_6km <= MAX_SRH_GAP_0_6KM_M
        and (len(levels_up_to_6500) + (1 if has_sfc_wind else 0)) >= 8
    )

    raw_pid = (
        f"{source_dataset_id}|{source_revision}|{model_identity}|{entity_id}|"
        f"{latitude:.5f}|{longitude:.5f}|{valid_time_utc}|{MET6_ENGINE_VERSION}|{len(above_ground)}"
    ).encode("utf-8")
    profile_id = f"prof_{hashlib.sha256(raw_pid).hexdigest()[:16]}"

    note = (
        f"{len(above_ground)} above-ground, {below_ground_excluded} below-ground "
        f"(z_ref={terrain_elevation_m:.1f}m, {agl_class}, p_sfc={surface_pressure_hpa}). "
        f"Support: 0-6km={support_0_6km}, 0-1km={support_0_1km}, SRH={support_srh}. {integrity_status}."
    )

    return NormalizedVerticalProfile(
        profile_id=profile_id,
        processing_method_version=MET6_ENGINE_VERSION,
        source_dataset_id=source_dataset_id,
        source_revision=source_revision,
        model_identity=model_identity,
        entity_id=entity_id,
        latitude=latitude,
        longitude=longitude,
        valid_time_utc=valid_time_utc,
        terrain_elevation_m=round(terrain_elevation_m, 2),
        station_elevation_msl_m=round(station_elevation_msl_m, 2)
        if station_elevation_msl_m is not None
        else None,
        requested_elevation_m=round(requested_elevation_m, 2)
        if requested_elevation_m is not None
        else None,
        api_returned_elevation_m=round(api_returned_elevation_m, 2)
        if api_returned_elevation_m is not None
        else None,
        model_terrain_elevation_m=round(model_terrain_elevation_m, 2)
        if model_terrain_elevation_m is not None
        else None,
        elevation_evidence_class=resolved_elev_class,
        elevation_uncertainty_m=round(elevation_uncertainty_m, 2)
        if elevation_uncertainty_m is not None
        else None,
        agl_classification=agl_class,
        surface_pressure_hpa=surface_pressure_hpa,
        surface_10m_u_ms=surface_10m_u_ms,
        surface_10m_v_ms=surface_10m_v_ms,
        surface_2m_temp_c=surface_2m_temp_c,
        surface_2m_dewpoint_c=surface_2m_dewpoint_c,
        vertical_velocity_convention="PRESSURE_OMEGA_PA_S_NEGATIVE_ASCENT"
        if has_omega
        else "NOT_APPLICABLE",
        total_input_levels=len(raw_levels),
        below_ground_excluded_count=below_ground_excluded,
        above_ground_levels=tuple(above_ground),
        profile_integrity_status=integrity_status,
        quality_conflicts=tuple(conflicts),
        vertical_support_0_6km_agl=support_0_6km,
        vertical_support_0_1km_agl=support_0_1km,
        vertical_support_srh=support_srh,
        is_synthetic=is_synthetic,
        provenance=provenance,
        vertical_quality_note=note,
    )


class ElevationSensitivityPoint(Contract):
    """Sensitivity of below-ground exclusion, shear, and freezing level to terrain elevation assumptions."""

    assumed_elevation_m: FiniteFloat
    elevation_offset_from_ref_m: FiniteFloat
    below_ground_excluded_count: Annotated[StrictInt, Field(ge=0)]
    above_ground_level_count: Annotated[StrictInt, Field(ge=0)]
    shear_0_6km_ms: FiniteFloat | None = None
    shear_0_6km_status: Text
    lowest_freezing_agl_m: FiniteFloat | None = None


def run_elevation_sensitivity_analysis(
    *,
    source_dataset_id: str,
    source_revision: str,
    entity_id: str,
    latitude: float,
    longitude: float,
    valid_time_utc: str,
    reference_elevation_m: float,
    raw_levels: list[RawPressureLevelPoint],
    offsets_m: tuple[float, ...] = (-100.0, -50.0, 0.0, 50.0, 100.0),
    surface_pressure_hpa: float | None = None,
    surface_10m_u_ms: float | None = None,
    surface_10m_v_ms: float | None = None,
    surface_2m_temp_c: float | None = None,
    is_synthetic: bool = False,
) -> tuple[ElevationSensitivityPoint, ...]:
    """Evaluate how terrain-elevation uncertainty alters subterranean exclusion, shear, and freezing level."""
    results: list[ElevationSensitivityPoint] = []
    for offset in offsets_m:
        assumed = max(0.0, reference_elevation_m + offset)
        prof = normalize_pressure_level_profile(
            source_dataset_id=source_dataset_id,
            source_revision=source_revision,
            entity_id=entity_id,
            latitude=latitude,
            longitude=longitude,
            valid_time_utc=valid_time_utc,
            terrain_elevation_m=assumed,
            raw_levels=raw_levels,
            surface_pressure_hpa=surface_pressure_hpa,
            surface_10m_u_ms=surface_10m_u_ms,
            surface_10m_v_ms=surface_10m_v_ms,
            surface_2m_temp_c=surface_2m_temp_c,
            is_synthetic=is_synthetic,
        )
        sh = compute_agl_bulk_shear(prof, layer="0_6KM")
        fz = compute_freezing_level_analysis(prof)
        results.append(
            ElevationSensitivityPoint(
                assumed_elevation_m=round(assumed, 2),
                elevation_offset_from_ref_m=round(assumed - reference_elevation_m, 2),
                below_ground_excluded_count=prof.below_ground_excluded_count,
                above_ground_level_count=len(prof.above_ground_levels),
                shear_0_6km_ms=sh.shear_magnitude_ms,
                shear_0_6km_status=sh.status,
                lowest_freezing_agl_m=fz.lowest_crossing_agl_m,
            )
        )
    return tuple(results)


# ---------------------------------------------------------------------------
# 4. CAPE & CIN Normalization (MET-6R Strict Sign-Convention QA)
# ---------------------------------------------------------------------------


class CapeCinAssessment(Contract):
    """Parcel-explicit CAPE and CIN record — never coerces wrong-sign CIN to zero."""

    profile_id: Text
    parcel_definition: Literal[
        "SURFACE_BASED", "MIXED_LAYER", "MOST_UNSTABLE", "PROVIDER_UNSPECIFIED"
    ]
    cape_j_kg: FiniteFloat | None = None
    cin_signed_j_kg: FiniteFloat | None = None
    cin_magnitude_j_kg: FiniteFloat | None = None
    cin_source_convention: Literal[
        "NEGATIVE_J_PER_KG", "POSITIVE_MAGNITUDE_J_PER_KG", "NOT_AVAILABLE"
    ]
    cin_quality_status: Literal[
        "VALID",
        "VALID_ZERO",
        "UNKNOWN_MISSING",
        "SOURCE_CONVENTION_CONFLICT",
        "INVALID_INPUT",
        "UNASSESSED",
    ] = "UNASSESSED"
    availability_status: Literal[
        "AVAILABLE", "PARTIAL", "NOT_AVAILABLE", "SOURCE_CONVENTION_CONFLICT"
    ]
    composite_parcel_eligible: bool = True
    guarantees_convection: bool = False
    scientific_note: Text


def normalize_cape_cin_record(
    profile_id: str,
    *,
    cape_j_kg: float | None,
    cin_raw_j_kg: float | None,
    parcel_definition: Literal[
        "SURFACE_BASED", "MIXED_LAYER", "MOST_UNSTABLE", "PROVIDER_UNSPECIFIED"
    ],
    cin_source_convention: Literal[
        "NEGATIVE_J_PER_KG", "POSITIVE_MAGNITUDE_J_PER_KG", "NOT_AVAILABLE"
    ] = "NEGATIVE_J_PER_KG",
) -> CapeCinAssessment:
    """Normalize CAPE (>=0) and CIN sign conventions explicitly; never coerce sign conflicts to zero."""
    if cape_j_kg is not None and (not math.isfinite(cape_j_kg) or cape_j_kg < 0.0):
        raise ValueError(f"Invalid CAPE value: {cape_j_kg}")

    cin_signed: float | None = None
    cin_mag: float | None = None
    cin_quality: Literal[
        "VALID",
        "VALID_ZERO",
        "UNKNOWN_MISSING",
        "SOURCE_CONVENTION_CONFLICT",
        "INVALID_INPUT",
        "UNASSESSED",
    ] = "UNKNOWN_MISSING"
    has_conflict = False

    if cin_raw_j_kg is not None:
        if not math.isfinite(cin_raw_j_kg):
            raise ValueError(f"Invalid CIN value: {cin_raw_j_kg}")
        if cin_source_convention == "NEGATIVE_J_PER_KG":
            if cin_raw_j_kg > 0.0:
                # MET-6R: NEVER silently clamp positive CIN to 0 via min(0, value)!
                has_conflict = True
                cin_quality = "SOURCE_CONVENTION_CONFLICT"
            elif cin_raw_j_kg == 0.0:
                cin_signed = 0.0
                cin_mag = 0.0
                cin_quality = "VALID_ZERO"
            else:
                cin_signed = round(cin_raw_j_kg, 2)
                cin_mag = round(abs(cin_signed), 2)
                cin_quality = "VALID"
        elif cin_source_convention == "POSITIVE_MAGNITUDE_J_PER_KG":
            if cin_raw_j_kg < 0.0:
                has_conflict = True
                cin_quality = "SOURCE_CONVENTION_CONFLICT"
            elif cin_raw_j_kg == 0.0:
                cin_mag = 0.0
                cin_signed = 0.0
                cin_quality = "VALID_ZERO"
            else:
                cin_mag = round(cin_raw_j_kg, 2)
                cin_signed = round(-cin_mag, 2)
                cin_quality = "VALID"
        else:
            has_conflict = True
            cin_quality = "INVALID_INPUT"

    if has_conflict:
        status: Literal[
            "AVAILABLE", "PARTIAL", "NOT_AVAILABLE", "SOURCE_CONVENTION_CONFLICT"
        ] = "SOURCE_CONVENTION_CONFLICT"
    elif cape_j_kg is None and cin_mag is None:
        status = "NOT_AVAILABLE"
    elif cape_j_kg is not None and cin_mag is not None:
        status = "AVAILABLE"
    else:
        status = "PARTIAL"

    parcel_eligible = parcel_definition != "PROVIDER_UNSPECIFIED"

    return CapeCinAssessment(
        profile_id=profile_id,
        parcel_definition=parcel_definition,
        cape_j_kg=round(cape_j_kg, 2) if cape_j_kg is not None else None,
        cin_signed_j_kg=cin_signed,
        cin_magnitude_j_kg=cin_mag,
        cin_source_convention=cin_source_convention
        if cin_raw_j_kg is not None and not has_conflict
        else ("NOT_AVAILABLE" if cin_raw_j_kg is None else cin_source_convention),
        cin_quality_status=cin_quality,
        availability_status=status,
        composite_parcel_eligible=parcel_eligible,
        guarantees_convection=False,
        scientific_note=(
            f"Parcel={parcel_definition} (composite_eligible={parcel_eligible}); "
            f"cin_quality={cin_quality}. CIN=0 (VALID_ZERO) is strictly distinct from "
            "UNKNOWN_MISSING and SOURCE_CONVENTION_CONFLICT. CAPE > 0 does not guarantee convection."
        ),
    )


# ---------------------------------------------------------------------------
# 5. Deep-Layer (0-6 km AGL), Low-Level (0-1 km AGL) Shear & 10m-500hPa Proxy
# ---------------------------------------------------------------------------


def _interpolate_uv_at_height(
    points: list[tuple[float, float, float]], target_h: float
) -> tuple[float, float] | None:
    """Linearly interpolate (U, V) at target_h AGL from sorted (h_agl, u, v) points."""
    if not points:
        return None
    if target_h < points[0][0] or target_h > points[-1][0]:
        return None
    for idx in range(len(points)):
        h_i, u_i, v_i = points[idx]
        if abs(h_i - target_h) <= 1e-6:
            return (u_i, v_i)
        if idx + 1 < len(points):
            h_next, u_next, v_next = points[idx + 1]
            if h_i <= target_h <= h_next and h_next > h_i:
                w = (target_h - h_i) / (h_next - h_i)
                return (u_i + w * (u_next - u_i), v_i + w * (v_next - v_i))
    return None


def _build_sorted_wind_points(
    profile: NormalizedVerticalProfile,
) -> list[tuple[float, float, float]]:
    pts: list[tuple[float, float, float]] = []
    if profile.surface_10m_u_ms is not None and profile.surface_10m_v_ms is not None:
        pts.append(
            (10.0, float(profile.surface_10m_u_ms), float(profile.surface_10m_v_ms))
        )
    for lvl in profile.above_ground_levels:
        if lvl.u_wind_ms is not None and lvl.v_wind_ms is not None:
            if not pts or lvl.height_agl_m > pts[-1][0] + 1.0:
                pts.append(
                    (
                        float(lvl.height_agl_m),
                        float(lvl.u_wind_ms),
                        float(lvl.v_wind_ms),
                    )
                )
    pts.sort(key=lambda x: x[0])
    return pts


def _compute_max_gap_for_layer(
    pts: list[tuple[float, float, float]], upper_m: float
) -> float | None:
    if len(pts) < 2:
        return None
    relevant: list[float] = []
    for h, _, _ in pts:
        relevant.append(h)
        if h >= upper_m:
            break
    if len(relevant) < 2 or relevant[-1] < upper_m:
        return None
    return round(
        max(relevant[i + 1] - relevant[i] for i in range(len(relevant) - 1)), 2
    )


class WindShearResult(Contract):
    """Vertical wind shear result with explicit lower/upper bounds, gap policy, and terrain evidence."""

    profile_id: Text
    metric_id: Literal[
        "vertical_wind_shear_0_6km_agl",
        "vertical_wind_shear_0_1km_agl",
        "bulk_shear_10m_500hpa_proxy",
    ]
    metric_definition_version: Text = MET6R_SHEAR_POLICY_VERSION
    is_true_agl_shear: bool
    requested_lower_height_m: FiniteFloat
    requested_upper_height_m: FiniteFloat | None = None
    actual_lower_height_m: FiniteFloat | None = None
    actual_upper_height_m: FiniteFloat | None = None
    lower_bound_label: Text
    upper_bound_label: Text
    lower_interpolation_support: bool = False
    upper_interpolation_support: bool = False
    max_interpolation_gap_m: FiniteFloat | None = None
    max_allowed_gap_m: FiniteFloat | None = None
    actual_vertical_support_label: Text
    near_surface_wind_evidence: Literal[
        "SURFACE_10M_WIND_APPROXIMATION", "PRESSURE_LEVEL_ONLY_NO_10M_WIND", "NONE"
    ]
    model_terrain_evidence: Text
    shear_magnitude_ms: FiniteFloat | None = None
    shear_u_ms: FiniteFloat | None = None
    shear_v_ms: FiniteFloat | None = None
    supporting_level_count: Annotated[StrictInt, Field(ge=0)]
    status: Literal[
        "COMPUTED",
        "INSUFFICIENT_NEAR_SURFACE_SUPPORT",
        "EXCESSIVE_VERTICAL_GAP",
        "INSUFFICIENT_VERTICAL_RESOLUTION",
        "QUALITY_CONFLICT",
        "NOT_AVAILABLE",
    ]
    scientific_note: Text


def compute_agl_bulk_shear(
    profile: NormalizedVerticalProfile,
    *,
    layer: Literal["0_6KM", "0_1KM"],
) -> WindShearResult:
    """Compute 0-6 km or 0-1 km AGL vector bulk shear with strict near-surface and gap gating."""
    pts = _build_sorted_wind_points(profile)
    has_10m = (
        profile.surface_10m_u_ms is not None and profile.surface_10m_v_ms is not None
    )
    near_sfc_evidence: Literal[
        "SURFACE_10M_WIND_APPROXIMATION", "PRESSURE_LEVEL_ONLY_NO_10M_WIND", "NONE"
    ] = (
        "SURFACE_10M_WIND_APPROXIMATION"
        if has_10m
        else ("PRESSURE_LEVEL_ONLY_NO_10M_WIND" if pts else "NONE")
    )

    if layer == "0_6KM":
        metric_id: Literal[
            "vertical_wind_shear_0_6km_agl", "vertical_wind_shear_0_1km_agl"
        ] = "vertical_wind_shear_0_6km_agl"
        upper_m = 6000.0
        max_gap_allowed = MAX_SHEAR_GAP_0_6KM_M
        supported = profile.vertical_support_0_6km_agl
        upper_label = "6000 m AGL"
    else:
        metric_id = "vertical_wind_shear_0_1km_agl"
        upper_m = 1000.0
        max_gap_allowed = MAX_SHEAR_GAP_0_1KM_M
        supported = profile.vertical_support_0_1km_agl
        upper_label = "1000 m AGL"

    actual_low = pts[0][0] if pts else None
    actual_high = pts[-1][0] if pts else None
    lower_ok = actual_low is not None and actual_low <= MAX_NEAR_SURFACE_LOWER_BOUND_M
    upper_ok = actual_high is not None and actual_high >= upper_m
    max_gap = _compute_max_gap_for_layer(pts, upper_m)

    if profile.profile_integrity_status == "QUALITY_CONFLICT":
        return WindShearResult(
            profile_id=profile.profile_id,
            metric_id=metric_id,
            is_true_agl_shear=True,
            requested_lower_height_m=0.0,
            requested_upper_height_m=upper_m,
            actual_lower_height_m=actual_low,
            actual_upper_height_m=actual_high,
            lower_bound_label=f"{actual_low:.0f} m AGL"
            if actual_low is not None
            else "NONE",
            upper_bound_label=upper_label,
            lower_interpolation_support=lower_ok,
            upper_interpolation_support=upper_ok,
            max_interpolation_gap_m=max_gap,
            max_allowed_gap_m=max_gap_allowed,
            actual_vertical_support_label="QUALITY_CONFLICT",
            near_surface_wind_evidence=near_sfc_evidence,
            model_terrain_evidence=profile.elevation_evidence_class,
            supporting_level_count=len(pts),
            status="QUALITY_CONFLICT",
            scientific_note="Refusing shear computation on profile with vertical height ordering conflict.",
        )

    if not lower_ok:
        return WindShearResult(
            profile_id=profile.profile_id,
            metric_id=metric_id,
            is_true_agl_shear=True,
            requested_lower_height_m=0.0,
            requested_upper_height_m=upper_m,
            actual_lower_height_m=actual_low,
            actual_upper_height_m=actual_high,
            lower_bound_label=f"{actual_low:.0f} m AGL (TOO HIGH)"
            if actual_low is not None
            else "NONE",
            upper_bound_label=upper_label,
            lower_interpolation_support=False,
            upper_interpolation_support=upper_ok,
            max_interpolation_gap_m=max_gap,
            max_allowed_gap_m=max_gap_allowed,
            actual_vertical_support_label=f"{actual_low:.0f}-{actual_high:.0f} m AGL"
            if actual_low is not None and actual_high is not None
            else "NONE",
            near_surface_wind_evidence=near_sfc_evidence,
            model_terrain_evidence=profile.elevation_evidence_class,
            supporting_level_count=len(pts),
            status="INSUFFICIENT_NEAR_SURFACE_SUPPORT",
            scientific_note=(
                f"Lowest available wind is at {actual_low} m AGL (> {MAX_NEAR_SURFACE_LOWER_BOUND_M:.0f} m threshold); "
                f"refusing to label elevated-base shear as 0-{upper_m / 1000:.0f} km AGL shear."
            ),
        )

    if max_gap is not None and max_gap > max_gap_allowed:
        return WindShearResult(
            profile_id=profile.profile_id,
            metric_id=metric_id,
            is_true_agl_shear=True,
            requested_lower_height_m=0.0,
            requested_upper_height_m=upper_m,
            actual_lower_height_m=actual_low,
            actual_upper_height_m=upper_m if upper_ok else actual_high,
            lower_bound_label=f"{actual_low:.0f} m AGL",
            upper_bound_label=upper_label,
            lower_interpolation_support=lower_ok,
            upper_interpolation_support=upper_ok,
            max_interpolation_gap_m=max_gap,
            max_allowed_gap_m=max_gap_allowed,
            actual_vertical_support_label=f"{actual_low:.0f}-{upper_m:.0f} m AGL (max_gap={max_gap:.0f} m > {max_gap_allowed:.0f} m)",
            near_surface_wind_evidence=near_sfc_evidence,
            model_terrain_evidence=profile.elevation_evidence_class,
            supporting_level_count=len(pts),
            status="EXCESSIVE_VERTICAL_GAP",
            scientific_note=(
                f"Maximum vertical interpolation gap ({max_gap:.1f} m) exceeds versioned policy "
                f"limit ({max_gap_allowed:.1f} m) for {layer} AGL shear."
            ),
        )

    if not supported or len(pts) < 2 or not upper_ok:
        return WindShearResult(
            profile_id=profile.profile_id,
            metric_id=metric_id,
            is_true_agl_shear=True,
            requested_lower_height_m=0.0,
            requested_upper_height_m=upper_m,
            actual_lower_height_m=actual_low,
            actual_upper_height_m=actual_high,
            lower_bound_label=f"{actual_low:.0f} m AGL"
            if actual_low is not None
            else "NONE",
            upper_bound_label=upper_label,
            lower_interpolation_support=lower_ok,
            upper_interpolation_support=upper_ok,
            max_interpolation_gap_m=max_gap,
            max_allowed_gap_m=max_gap_allowed,
            actual_vertical_support_label=f"{actual_low:.0f}-{actual_high:.0f} m AGL"
            if actual_low is not None and actual_high is not None
            else "NONE",
            near_surface_wind_evidence=near_sfc_evidence,
            model_terrain_evidence=profile.elevation_evidence_class,
            supporting_level_count=len(pts),
            status="INSUFFICIENT_VERTICAL_RESOLUTION",
            scientific_note=(
                f"Vertical resolution or AGL bracketing insufficient for true {layer} AGL shear; "
                "refusing to substitute 500 hPa proxy under an AGL metric name."
            ),
        )

    assert actual_low is not None
    low_h = 10.0 if actual_low <= 10.0 else actual_low
    uv_low = _interpolate_uv_at_height(pts, low_h)
    uv_high = _interpolate_uv_at_height(pts, upper_m)
    if uv_low is None or uv_high is None:
        return WindShearResult(
            profile_id=profile.profile_id,
            metric_id=metric_id,
            is_true_agl_shear=True,
            requested_lower_height_m=0.0,
            requested_upper_height_m=upper_m,
            actual_lower_height_m=low_h,
            actual_upper_height_m=actual_high,
            lower_bound_label=f"{low_h:.0f} m AGL",
            upper_bound_label=upper_label,
            lower_interpolation_support=uv_low is not None,
            upper_interpolation_support=uv_high is not None,
            max_interpolation_gap_m=max_gap,
            max_allowed_gap_m=max_gap_allowed,
            actual_vertical_support_label=f"{low_h:.0f}-{actual_high:.0f} m AGL",
            near_surface_wind_evidence=near_sfc_evidence,
            model_terrain_evidence=profile.elevation_evidence_class,
            supporting_level_count=len(pts),
            status="NOT_AVAILABLE",
            scientific_note="Target AGL layer endpoints not bracketed by above-ground wind profile.",
        )

    du = uv_high[0] - uv_low[0]
    dv = uv_high[1] - uv_low[1]
    mag = math.hypot(du, dv)
    lower_desc = (
        "10 m AGL (near-surface approximation)" if has_10m else f"{low_h:.0f} m AGL"
    )
    return WindShearResult(
        profile_id=profile.profile_id,
        metric_id=metric_id,
        is_true_agl_shear=True,
        requested_lower_height_m=0.0,
        requested_upper_height_m=upper_m,
        actual_lower_height_m=low_h,
        actual_upper_height_m=upper_m,
        lower_bound_label=lower_desc,
        upper_bound_label=upper_label,
        lower_interpolation_support=True,
        upper_interpolation_support=True,
        max_interpolation_gap_m=max_gap,
        max_allowed_gap_m=max_gap_allowed,
        actual_vertical_support_label=f"{low_h:.0f} m to {upper_m:.0f} m AGL (agl_class={profile.agl_classification})",
        near_surface_wind_evidence=near_sfc_evidence,
        model_terrain_evidence=profile.elevation_evidence_class,
        shear_magnitude_ms=round(mag, 3),
        shear_u_ms=round(du, 3),
        shear_v_ms=round(dv, 3),
        supporting_level_count=len(pts),
        status="COMPUTED",
        scientific_note=(
            f"Height-interpolated {low_h:.0f}-{upper_m:.0f} m AGL bulk wind shear "
            f"(near-surface approximation: {near_sfc_evidence}, terrain_evidence={profile.elevation_evidence_class}, "
            f"max_gap={max_gap} m <= {max_gap_allowed:.0f} m)."
        ),
    )


def compute_pressure_level_shear_proxy_10m_500hpa(
    profile: NormalizedVerticalProfile,
) -> WindShearResult:
    """Compute explicitly labeled 10m-to-500hPa pressure-level shear proxy (NEVER true 0-6 km AGL)."""
    lvl_500 = next(
        (
            lvl
            for lvl in profile.above_ground_levels
            if abs(lvl.pressure_hpa - 500.0) <= 1.0
            and lvl.u_wind_ms is not None
            and lvl.v_wind_ms is not None
        ),
        None,
    )
    has_10m = (
        profile.surface_10m_u_ms is not None and profile.surface_10m_v_ms is not None
    )
    if (
        not has_10m
        or lvl_500 is None
        or lvl_500.u_wind_ms is None
        or lvl_500.v_wind_ms is None
    ):
        return WindShearResult(
            profile_id=profile.profile_id,
            metric_id="bulk_shear_10m_500hpa_proxy",
            is_true_agl_shear=False,
            requested_lower_height_m=10.0,
            requested_upper_height_m=None,
            actual_lower_height_m=10.0 if has_10m else None,
            actual_upper_height_m=lvl_500.height_agl_m if lvl_500 is not None else None,
            lower_bound_label="10 m AGL",
            upper_bound_label="500 hPa isobaric",
            lower_interpolation_support=has_10m,
            upper_interpolation_support=lvl_500 is not None,
            max_interpolation_gap_m=None,
            max_allowed_gap_m=None,
            actual_vertical_support_label="10 m AGL to 500 hPa (missing endpoint)",
            near_surface_wind_evidence="SURFACE_10M_WIND_APPROXIMATION"
            if has_10m
            else "NONE",
            model_terrain_evidence=profile.elevation_evidence_class,
            supporting_level_count=0,
            status="NOT_AVAILABLE",
            scientific_note="10 m surface wind or 500 hPa wind missing.",
        )

    assert profile.surface_10m_u_ms is not None and profile.surface_10m_v_ms is not None
    du = float(lvl_500.u_wind_ms) - float(profile.surface_10m_u_ms)
    dv = float(lvl_500.v_wind_ms) - float(profile.surface_10m_v_ms)
    mag = math.hypot(du, dv)
    return WindShearResult(
        profile_id=profile.profile_id,
        metric_id="bulk_shear_10m_500hpa_proxy",
        is_true_agl_shear=False,
        requested_lower_height_m=10.0,
        requested_upper_height_m=None,
        actual_lower_height_m=10.0,
        actual_upper_height_m=lvl_500.height_agl_m,
        lower_bound_label="10 m AGL (near-surface approximation)",
        upper_bound_label=f"500 hPa (~{lvl_500.height_agl_m:.0f} m AGL)",
        lower_interpolation_support=True,
        upper_interpolation_support=True,
        max_interpolation_gap_m=None,
        max_allowed_gap_m=None,
        actual_vertical_support_label=f"10 m AGL to 500 hPa (~{lvl_500.height_agl_m:.0f} m AGL)",
        near_surface_wind_evidence="SURFACE_10M_WIND_APPROXIMATION",
        model_terrain_evidence=profile.elevation_evidence_class,
        shear_magnitude_ms=round(mag, 3),
        shear_u_ms=round(du, 3),
        shear_v_ms=round(dv, 3),
        supporting_level_count=2,
        status="COMPUTED",
        scientific_note=(
            "PROXY ONLY (bulk_shear_10m_500hpa_proxy): 500 hPa height varies by season and "
            "terrain elevation; do NOT equate to true vertical_wind_shear_0_6km_agl."
        ),
    )


# ---------------------------------------------------------------------------
# 6. Freezing-Level (0 degC Isotherm) & Thermal-Layer Engine (MET-6R + MET-7)
# ---------------------------------------------------------------------------


class FreezingLevelStatus(StrEnum):
    SURFACE_BELOW_FREEZING = "SURFACE_BELOW_FREEZING"
    SAMPLED_COLUMN_BELOW_FREEZING_SURFACE_UNKNOWN = (
        "SAMPLED_COLUMN_BELOW_FREEZING_SURFACE_UNKNOWN"
    )
    NO_FREEZING_CROSSING = "NO_FREEZING_CROSSING"
    SINGLE_CROSSING = "SINGLE_CROSSING"
    MULTIPLE_CROSSINGS = "MULTIPLE_CROSSINGS"
    ZERO_TEMPERATURE_LAYER = "ZERO_TEMPERATURE_LAYER"
    MISSING_VERTICAL_SUPPORT = "MISSING_VERTICAL_SUPPORT"


class FreezingCrossing(Contract):
    """Single 0 degC dry-bulb crossing with explicit direction and interpolation gap."""

    height_agl_m: FiniteFloat
    height_msl_m: FiniteFloat
    direction: Literal["WARM_TO_COLD", "COLD_TO_WARM", "EXACT_ZERO_LEVEL"]
    interpolation_gap_m: FiniteFloat
    large_gap_warning: bool = False


class ZeroTemperatureLayer(Contract):
    """Interval contract for consecutive 0 degC isothermal levels (never double-counted as crossings)."""

    bottom_agl_m: FiniteFloat
    top_agl_m: FiniteFloat
    bottom_msl_m: FiniteFloat
    top_msl_m: FiniteFloat
    thickness_m: FiniteFloat
    level_count: Annotated[StrictInt, Field(ge=2)]


class ThermalLayerSegment(Contract):
    """Ordered warm/cold/isothermal vertical segment preserved for MET-7 freezing-rain analysis."""

    layer_index: Annotated[StrictInt, Field(ge=0)]
    layer_type: Literal["WARM_ABOVE_ZERO", "COLD_BELOW_ZERO", "ISOTHERMAL_ZERO"]
    bottom_agl_m: FiniteFloat
    top_agl_m: FiniteFloat
    depth_m: FiniteFloat
    max_temp_c: FiniteFloat
    min_temp_c: FiniteFloat


class FreezingLevelAnalysis(Contract):
    """0 degC dry-bulb isotherm height & thermal-layer analysis (distinct from wet-bulb zero & hail size)."""

    profile_id: Text
    policy_version: Text = MET6R_FREEZING_POLICY_VERSION
    status: FreezingLevelStatus
    surface_temperature_available: bool
    lowest_sampled_height_agl_m: FiniteFloat | None = None
    crossing_heights_agl_m: tuple[FiniteFloat, ...]
    crossing_heights_msl_m: tuple[FiniteFloat, ...]
    crossings: tuple[FreezingCrossing, ...] = ()
    zero_temperature_layers: tuple[ZeroTemperatureLayer, ...] = ()
    thermal_layers: tuple[ThermalLayerSegment, ...] = ()
    lowest_crossing_agl_m: FiniteFloat | None = None
    lowest_crossing_msl_m: FiniteFloat | None = None
    max_crossing_interpolation_gap_m: FiniteFloat | None = None
    large_interpolation_gap_flagged: bool = False
    below_ground_excluded_count: Annotated[StrictInt, Field(ge=0)]
    is_wet_bulb_zero: bool = False
    is_hail_size_predictor: bool = False
    scientific_note: Text


def compute_freezing_level_analysis(
    profile: NormalizedVerticalProfile,
) -> FreezingLevelAnalysis:
    """Find 0 degC crossings, zero-temperature layers, and full warm/cold layer ordering."""
    t_pts: list[tuple[float, float]] = []
    surface_temp_avail = profile.surface_2m_temp_c is not None
    if profile.surface_2m_temp_c is not None:
        t_pts.append((2.0, float(profile.surface_2m_temp_c)))
    for lvl in profile.above_ground_levels:
        if lvl.temperature_c is not None:
            if not t_pts or lvl.height_agl_m > t_pts[-1][0] + 1.0:
                t_pts.append((float(lvl.height_agl_m), float(lvl.temperature_c)))

    if len(t_pts) < 2:
        return FreezingLevelAnalysis(
            profile_id=profile.profile_id,
            status=FreezingLevelStatus.MISSING_VERTICAL_SUPPORT,
            surface_temperature_available=surface_temp_avail,
            lowest_sampled_height_agl_m=t_pts[0][0] if t_pts else None,
            crossing_heights_agl_m=(),
            crossing_heights_msl_m=(),
            below_ground_excluded_count=profile.below_ground_excluded_count,
            scientific_note="Fewer than 2 above-ground temperature levels available.",
        )

    eps = 1e-9
    crossings: list[FreezingCrossing] = []
    zero_layers: list[ZeroTemperatureLayer] = []
    # Build expanded profile nodes including interpolated 0 degC points for exact thermal-layer segmentation
    seg_nodes: list[tuple[float, float]] = [t_pts[0]]

    # Group consecutive exact-zero runs so they are NOT double-counted as independent crossings
    i = 0
    while i < len(t_pts):
        h_i, t_i = t_pts[i]
        if abs(t_i) <= eps:
            run_start = i
            while i + 1 < len(t_pts) and abs(t_pts[i + 1][1]) <= eps:
                i += 1
            run_end = i
            if run_end > run_start:
                b_agl = round(t_pts[run_start][0], 1)
                t_agl = round(t_pts[run_end][0], 1)
                zero_layers.append(
                    ZeroTemperatureLayer(
                        bottom_agl_m=b_agl,
                        top_agl_m=t_agl,
                        bottom_msl_m=round(b_agl + profile.terrain_elevation_m, 1),
                        top_msl_m=round(t_agl + profile.terrain_elevation_m, 1),
                        thickness_m=round(t_agl - b_agl, 1),
                        level_count=run_end - run_start + 1,
                    )
                )
            else:
                h_c = round(h_i, 1)
                crossings.append(
                    FreezingCrossing(
                        height_agl_m=h_c,
                        height_msl_m=round(h_c + profile.terrain_elevation_m, 1),
                        direction="EXACT_ZERO_LEVEL",
                        interpolation_gap_m=0.0,
                        large_gap_warning=False,
                    )
                )
            if run_end + 1 < len(t_pts):
                seg_nodes.append(t_pts[run_end + 1])
            i = run_end + 1
            continue

        if i + 1 < len(t_pts):
            h_next, t_next = t_pts[i + 1]
            if (t_i > eps and t_next < -eps) or (t_i < -eps and t_next > eps):
                gap = round(h_next - h_i, 1)
                frac = (0.0 - t_i) / (t_next - t_i)
                h_cross = round(h_i + frac * (h_next - h_i), 1)
                direction: Literal[
                    "WARM_TO_COLD", "COLD_TO_WARM", "EXACT_ZERO_LEVEL"
                ] = "WARM_TO_COLD" if t_i > 0.0 else "COLD_TO_WARM"
                crossings.append(
                    FreezingCrossing(
                        height_agl_m=h_cross,
                        height_msl_m=round(h_cross + profile.terrain_elevation_m, 1),
                        direction=direction,
                        interpolation_gap_m=gap,
                        large_gap_warning=gap > MAX_FREEZING_INTERPOLATION_GAP_M,
                    )
                )
                seg_nodes.append((h_cross, 0.0))
            seg_nodes.append((h_next, t_next))
        i += 1

    # Construct ordered thermal layers from seg_nodes
    thermal_layers: list[ThermalLayerSegment] = []
    if len(seg_nodes) >= 2:
        cur_type: (
            Literal["WARM_ABOVE_ZERO", "COLD_BELOW_ZERO", "ISOTHERMAL_ZERO"] | None
        ) = None
        cur_bot = seg_nodes[0][0]
        cur_top = seg_nodes[0][0]
        cur_temps: list[float] = [seg_nodes[0][1]]

        for idx in range(len(seg_nodes) - 1):
            h1, t1 = seg_nodes[idx]
            h2, t2 = seg_nodes[idx + 1]
            if h2 <= h1:
                continue
            mid_t = 0.5 * (t1 + t2)
            if abs(t1) <= eps and abs(t2) <= eps:
                seg_t: Literal[
                    "WARM_ABOVE_ZERO", "COLD_BELOW_ZERO", "ISOTHERMAL_ZERO"
                ] = "ISOTHERMAL_ZERO"
            elif mid_t > eps:
                seg_t = "WARM_ABOVE_ZERO"
            else:
                seg_t = "COLD_BELOW_ZERO"

            if cur_type is None:
                cur_type = seg_t
                cur_bot = h1
                cur_top = h2
                cur_temps = [t1, t2]
            elif seg_t == cur_type:
                cur_top = h2
                cur_temps.extend([t1, t2])
            else:
                thermal_layers.append(
                    ThermalLayerSegment(
                        layer_index=len(thermal_layers),
                        layer_type=cur_type,
                        bottom_agl_m=round(cur_bot, 1),
                        top_agl_m=round(cur_top, 1),
                        depth_m=round(cur_top - cur_bot, 1),
                        max_temp_c=round(max(cur_temps), 2),
                        min_temp_c=round(min(cur_temps), 2),
                    )
                )
                cur_type = seg_t
                cur_bot = h1
                cur_top = h2
                cur_temps = [t1, t2]

        if cur_type is not None and cur_top > cur_bot:
            thermal_layers.append(
                ThermalLayerSegment(
                    layer_index=len(thermal_layers),
                    layer_type=cur_type,
                    bottom_agl_m=round(cur_bot, 1),
                    top_agl_m=round(cur_top, 1),
                    depth_m=round(cur_top - cur_bot, 1),
                    max_temp_c=round(max(cur_temps), 2),
                    min_temp_c=round(min(cur_temps), 2),
                )
            )

    crossings_agl = [c.height_agl_m for c in crossings]
    crossings_msl = [c.height_msl_m for c in crossings]
    max_gap = max(c.interpolation_gap_m for c in crossings) if crossings else None
    large_gap_flag = any(c.large_gap_warning for c in crossings)

    if zero_layers and not crossings:
        status = FreezingLevelStatus.ZERO_TEMPERATURE_LAYER
        note = (
            f"{len(zero_layers)} consecutive 0 degC isothermal layer(s) detected; "
            "recorded as interval contract rather than multiple independent crossings."
        )
    elif not crossings and not zero_layers:
        if t_pts[0][1] < 0.0:
            if surface_temp_avail:
                status = FreezingLevelStatus.SURFACE_BELOW_FREEZING
                note = "Entire sampled above-ground column including 2 m surface is below 0 degC."
            else:
                status = (
                    FreezingLevelStatus.SAMPLED_COLUMN_BELOW_FREEZING_SURFACE_UNKNOWN
                )
                note = (
                    f"Sampled pressure levels (starting at {t_pts[0][0]:.0f} m AGL) are below 0 degC, "
                    "but 2 m surface temperature is missing; cannot claim definite surface-below-freezing."
                )
        else:
            status = FreezingLevelStatus.NO_FREEZING_CROSSING
            note = (
                "Entire sampled vertical column is above 0 degC (no freezing crossing)."
            )
    elif len(crossings) == 1 and not zero_layers:
        status = FreezingLevelStatus.SINGLE_CROSSING
        note = (
            f"Single 0 degC dry-bulb crossing ({crossings[0].direction}) identified; "
            "distinct from wet-bulb zero height and NOT a hail-size predictor."
        )
    else:
        status = FreezingLevelStatus.MULTIPLE_CROSSINGS
        note = (
            f"Multiple 0 degC features detected ({len(crossings)} crossings, {len(zero_layers)} isothermal zero layers); "
            "ordered warm/cold thermal layers preserved for MET-7 freezing-rain research."
        )

    lowest_agl = (
        crossings_agl[0]
        if crossings_agl
        else (zero_layers[0].bottom_agl_m if zero_layers else None)
    )
    lowest_msl = (
        crossings_msl[0]
        if crossings_msl
        else (zero_layers[0].bottom_msl_m if zero_layers else None)
    )

    return FreezingLevelAnalysis(
        profile_id=profile.profile_id,
        status=status,
        surface_temperature_available=surface_temp_avail,
        lowest_sampled_height_agl_m=round(t_pts[0][0], 1),
        crossing_heights_agl_m=tuple(crossings_agl),
        crossing_heights_msl_m=tuple(crossings_msl),
        crossings=tuple(crossings),
        zero_temperature_layers=tuple(zero_layers),
        thermal_layers=tuple(thermal_layers),
        lowest_crossing_agl_m=lowest_agl,
        lowest_crossing_msl_m=lowest_msl,
        max_crossing_interpolation_gap_m=max_gap,
        large_interpolation_gap_flagged=large_gap_flag,
        below_ground_excluded_count=profile.below_ground_excluded_count,
        is_wet_bulb_zero=False,
        is_hail_size_predictor=False,
        scientific_note=note,
    )


# ---------------------------------------------------------------------------
# 7. Storm-Relative Helicity (0-1 km & 0-3 km AGL) with Bunkers Motion (MET-6R)
# ---------------------------------------------------------------------------


def _height_weighted_mean_uv(
    pts: list[tuple[float, float, float]],
) -> tuple[float, float]:
    """Trapezoidal height-weighted mean wind over [z_0, z_N]."""
    total_dz = pts[-1][0] - pts[0][0]
    if total_dz <= 0.0:
        return (pts[0][1], pts[0][2])
    acc_u = 0.0
    acc_v = 0.0
    for i in range(len(pts) - 1):
        z1, u1, v1 = pts[i]
        z2, u2, v2 = pts[i + 1]
        dz = z2 - z1
        acc_u += 0.5 * (u1 + u2) * dz
        acc_v += 0.5 * (v1 + v2) * dz
    return (acc_u / total_dz, acc_v / total_dz)


class SrhAnalysisResult(Contract):
    """Storm-Relative Helicity diagnostic with layer-specific resolution, height-weighted Bunkers, and degeneracy guard."""

    profile_id: Text
    policy_version: Text = MET6R_SRH_POLICY_VERSION
    depth_label: Literal["0_1KM_AGL", "0_3KM_AGL"]
    srh_m2_s2: FiniteFloat | None = None
    bunkers_rm_u_ms: FiniteFloat | None = None
    bunkers_rm_v_ms: FiniteFloat | None = None
    bunkers_mean_u_height_weighted_ms: FiniteFloat | None = None
    bunkers_mean_v_height_weighted_ms: FiniteFloat | None = None
    bunkers_mean_u_arithmetic_ms: FiniteFloat | None = None
    bunkers_mean_v_arithmetic_ms: FiniteFloat | None = None
    bunkers_0_6km_shear_mag_ms: FiniteFloat | None = None
    bunkers_motion_method: Literal[
        "BUNKERS_2000_HEIGHT_WEIGHTED_RIGHT_MOVER",
        "UNDEFINED_NEAR_ZERO_SHEAR_FALLBACK_DISABLED",
        "NOT_COMPUTED",
    ] = "NOT_COMPUTED"
    layer_supporting_level_count: Annotated[StrictInt, Field(ge=0)] = 0
    lowest_supported_height_m: FiniteFloat | None = None
    highest_supported_height_m: FiniteFloat | None = None
    layer_max_vertical_gap_m: FiniteFloat | None = None
    has_near_surface_support: bool = False
    has_0_500m_support: bool = False
    has_5500_6000m_support: bool = False
    hodograph_interpolation_support: bool = False
    status: Literal[
        "COMPUTED_WITH_BUNKERS_ESTIMATE",
        "BUNKERS_DEGENERATE_LOW_SHEAR",
        "INSUFFICIENT_VERTICAL_RESOLUTION",
        "QUALITY_CONFLICT",
        "NOT_AVAILABLE",
    ]
    storm_motion_verified_observed: bool = False
    scientific_note: Text


def compute_srh_analysis(
    profile: NormalizedVerticalProfile,
    *,
    depth: Literal["0_1KM_AGL", "0_3KM_AGL"],
) -> SrhAnalysisResult:
    """Compute 0-1 km or 0-3 km AGL SRH with layer-specific resolution gating & Bunkers degeneracy guard."""
    pts = _build_sorted_wind_points(profile)
    top_m = 1000.0 if depth == "0_1KM_AGL" else 3000.0
    max_layer_gap_allowed = (
        MAX_SRH_GAP_0_1KM_M if depth == "0_1KM_AGL" else MAX_SRH_GAP_0_3KM_M
    )
    min_layer_levels = 3 if depth == "0_1KM_AGL" else 5

    lowest_h = pts[0][0] if pts else None
    highest_h = pts[-1][0] if pts else None
    has_near_sfc = lowest_h is not None and lowest_h <= 50.0
    has_0_500m = sum(1 for h, _, _ in pts if h <= 600.0) >= 2 and (
        lowest_h is not None and lowest_h <= 500.0
    )
    has_5500_6000m = (
        highest_h is not None
        and highest_h >= 6000.0
        and any(4200.0 <= h <= 6000.0 for h, _, _ in pts)
    )
    layer_levels_cnt = sum(1 for h, _, _ in pts if h <= top_m + 500.0)
    layer_gap = _compute_max_gap_for_layer(pts, top_m)
    gap_0_6km = _compute_max_gap_for_layer(pts, 6000.0)

    if profile.profile_integrity_status == "QUALITY_CONFLICT":
        return SrhAnalysisResult(
            profile_id=profile.profile_id,
            depth_label=depth,
            layer_supporting_level_count=layer_levels_cnt,
            lowest_supported_height_m=lowest_h,
            highest_supported_height_m=highest_h,
            layer_max_vertical_gap_m=layer_gap,
            has_near_surface_support=has_near_sfc,
            has_0_500m_support=has_0_500m,
            has_5500_6000m_support=has_5500_6000m,
            hodograph_interpolation_support=False,
            status="QUALITY_CONFLICT",
            storm_motion_verified_observed=False,
            scientific_note="Refusing SRH on profile with vertical height ordering conflict.",
        )

    layer_supported = (
        profile.vertical_support_srh
        and has_near_sfc
        and has_0_500m
        and has_5500_6000m
        and layer_levels_cnt >= min_layer_levels
        and layer_gap is not None
        and layer_gap <= max_layer_gap_allowed
        and gap_0_6km is not None
        and gap_0_6km <= MAX_SRH_GAP_0_6KM_M
    )
    if not layer_supported:
        return SrhAnalysisResult(
            profile_id=profile.profile_id,
            depth_label=depth,
            layer_supporting_level_count=layer_levels_cnt,
            lowest_supported_height_m=lowest_h,
            highest_supported_height_m=highest_h,
            layer_max_vertical_gap_m=layer_gap,
            has_near_surface_support=has_near_sfc,
            has_0_500m_support=has_0_500m,
            has_5500_6000m_support=has_5500_6000m,
            hodograph_interpolation_support=False,
            status="INSUFFICIENT_VERTICAL_RESOLUTION",
            storm_motion_verified_observed=False,
            scientific_note=(
                f"Layer-specific vertical support insufficient for {depth} SRH "
                f"(layer_levels={layer_levels_cnt}, layer_max_gap={layer_gap} m, "
                f"near_sfc={has_near_sfc}, 0-500m={has_0_500m}, 5.5-6km={has_5500_6000m}). "
                "Refusing to fabricate hodograph or SRH from sparse levels."
            ),
        )

    # Resample on uniform 250 m grid from lowest point (<=50m) to 6000 m AGL
    z_grid = [float(z) for z in range(250, 6001, 250)]
    z_grid = [pts[0][0]] + [z for z in z_grid if z > pts[0][0]]
    uv_grid: list[tuple[float, float, float]] = []
    for z in z_grid:
        uv = _interpolate_uv_at_height(pts, z)
        if uv is None:
            return SrhAnalysisResult(
                profile_id=profile.profile_id,
                depth_label=depth,
                layer_supporting_level_count=layer_levels_cnt,
                lowest_supported_height_m=lowest_h,
                highest_supported_height_m=highest_h,
                layer_max_vertical_gap_m=layer_gap,
                has_near_surface_support=has_near_sfc,
                has_0_500m_support=has_0_500m,
                has_5500_6000m_support=has_5500_6000m,
                hodograph_interpolation_support=False,
                status="NOT_AVAILABLE",
                storm_motion_verified_observed=False,
                scientific_note="Unable to bracket 0-6 km AGL grid for Bunkers storm motion.",
            )
        uv_grid.append((z, uv[0], uv[1]))

    # Compare height-weighted trapezoidal mean (primary MET-6R) vs arithmetic mean
    hw_mean_u, hw_mean_v = _height_weighted_mean_uv(uv_grid)
    arith_mean_u = sum(p[1] for p in uv_grid) / len(uv_grid)
    arith_mean_v = sum(p[2] for p in uv_grid) / len(uv_grid)

    low_layer = [p for p in uv_grid if p[0] <= 500.0]
    high_layer = [p for p in uv_grid if p[0] >= 5500.0]
    u_low, v_low = _height_weighted_mean_uv(low_layer)
    u_high, v_high = _height_weighted_mean_uv(high_layer)
    shr_u = u_high - u_low
    shr_v = v_high - v_low
    shr_mag = math.hypot(shr_u, shr_v)

    if shr_mag < MIN_BUNKERS_SHEAR_MAGNITUDE_MS:
        # MET-6R: NEVER silently substitute mean wind as a valid Bunkers right-mover!
        return SrhAnalysisResult(
            profile_id=profile.profile_id,
            depth_label=depth,
            srh_m2_s2=None,
            bunkers_rm_u_ms=None,
            bunkers_rm_v_ms=None,
            bunkers_mean_u_height_weighted_ms=round(hw_mean_u, 3),
            bunkers_mean_v_height_weighted_ms=round(hw_mean_v, 3),
            bunkers_mean_u_arithmetic_ms=round(arith_mean_u, 3),
            bunkers_mean_v_arithmetic_ms=round(arith_mean_v, 3),
            bunkers_0_6km_shear_mag_ms=round(shr_mag, 3),
            bunkers_motion_method="UNDEFINED_NEAR_ZERO_SHEAR_FALLBACK_DISABLED",
            layer_supporting_level_count=layer_levels_cnt,
            lowest_supported_height_m=lowest_h,
            highest_supported_height_m=highest_h,
            layer_max_vertical_gap_m=layer_gap,
            has_near_surface_support=has_near_sfc,
            has_0_500m_support=has_0_500m,
            has_5500_6000m_support=has_5500_6000m,
            hodograph_interpolation_support=True,
            status="BUNKERS_DEGENERATE_LOW_SHEAR",
            storm_motion_verified_observed=False,
            scientific_note=(
                f"0-500m to 5.5-6km shear magnitude ({shr_mag:.3f} m/s) is below "
                f"{MIN_BUNKERS_SHEAR_MAGNITUDE_MS:.1f} m/s; Bunkers right-mover direction is "
                "mathematically degenerate. Refusing silent fallback to mean wind."
            ),
        )

    # Right-moving deviation (7.5 m/s to the right of shear vector in Northern Hemisphere)
    dev = 7.5
    cx = hw_mean_u + dev * (shr_v / shr_mag)
    cy = hw_mean_v - dev * (shr_u / shr_mag)

    layer_pts = [p for p in uv_grid if p[0] <= top_m]
    if layer_pts[-1][0] < top_m:
        uv_top = _interpolate_uv_at_height(pts, top_m)
        if uv_top is not None:
            layer_pts.append((top_m, uv_top[0], uv_top[1]))

    # Exact discrete SRH integral: sum((u_{i+1}-cx)*(v_i-cy) - (u_i-cx)*(v_{i+1}-cy))
    # Positive for clockwise-turning (veering) hodograph in Northern Hemisphere.
    srh = 0.0
    for idx in range(len(layer_pts) - 1):
        _, u1, v1 = layer_pts[idx]
        _, u2, v2 = layer_pts[idx + 1]
        srh += (u2 - cx) * (v1 - cy) - (u1 - cx) * (v2 - cy)

    return SrhAnalysisResult(
        profile_id=profile.profile_id,
        depth_label=depth,
        srh_m2_s2=round(srh, 2),
        bunkers_rm_u_ms=round(cx, 3),
        bunkers_rm_v_ms=round(cy, 3),
        bunkers_mean_u_height_weighted_ms=round(hw_mean_u, 3),
        bunkers_mean_v_height_weighted_ms=round(hw_mean_v, 3),
        bunkers_mean_u_arithmetic_ms=round(arith_mean_u, 3),
        bunkers_mean_v_arithmetic_ms=round(arith_mean_v, 3),
        bunkers_0_6km_shear_mag_ms=round(shr_mag, 3),
        bunkers_motion_method="BUNKERS_2000_HEIGHT_WEIGHTED_RIGHT_MOVER",
        layer_supporting_level_count=layer_levels_cnt,
        lowest_supported_height_m=lowest_h,
        highest_supported_height_m=highest_h,
        layer_max_vertical_gap_m=layer_gap,
        has_near_surface_support=has_near_sfc,
        has_0_500m_support=has_0_500m,
        has_5500_6000m_support=has_5500_6000m,
        hodograph_interpolation_support=True,
        status="COMPUTED_WITH_BUNKERS_ESTIMATE",
        storm_motion_verified_observed=False,
        scientific_note=(
            "Computed via height-weighted Bunkers et al. (2000) right-moving storm motion estimate; "
            "distinct from radar-observed storm motion and NOT a confirmed mesocyclone observation."
        ),
    )


# ---------------------------------------------------------------------------
# 8. Convective Composite Parameters Feasibility (MET-6R Strict Semantics)
# ---------------------------------------------------------------------------


class ConvectiveCompositeAssessment(Contract):
    """Research-only composite ingredient assessment; separates effective vs fixed-layer proxies."""

    profile_id: Text
    policy_version: Text = MET6R_COMPOSITE_POLICY_VERSION
    source_dataset_id: Text = "UNKNOWN"
    source_revision: Text = "UNKNOWN"
    parcel_definition: Literal[
        "SURFACE_BASED", "MIXED_LAYER", "MOST_UNSTABLE", "PROVIDER_UNSPECIFIED"
    ] = "PROVIDER_UNSPECIFIED"
    shear_layer_type: Literal["FIXED_0_6KM_AGL", "EFFECTIVE_BULK_SHEAR"] = (
        "FIXED_0_6KM_AGL"
    )
    srh_layer_type: Literal["FIXED_LAYER_SRH", "EFFECTIVE_SRH"] = "FIXED_LAYER_SRH"
    unit_convention: Text = (
        "CAPE[J/kg], CIN_mag[J/kg], Shear[m/s], SRH[m2/s2], LCL[m AGL]"
    )
    cape_x_shear_m3_s3: FiniteFloat | None = None
    cape_x_shear_status: Literal[
        "AFET360_EXPLORATORY_PROXY", "COMPUTED_RESEARCH_PROXY", "NOT_AVAILABLE"
    ]
    scp_value: FiniteFloat | None = None
    scp_status: Literal[
        "AFET360_EXPLORATORY_PROXY",
        "COMPUTED_RESEARCH_ONLY",
        "NOT_ELIGIBLE_UNSPECIFIED_PARCEL",
        "NOT_AVAILABLE",
    ]
    stp_value: FiniteFloat | None = None
    stp_status: Literal[
        "AFET360_EXPLORATORY_PROXY",
        "COMPUTED_RESEARCH_ONLY",
        "NOT_ELIGIBLE_UNSPECIFIED_PARCEL",
        "NOT_AVAILABLE",
    ]
    ehi_0_1km_value: FiniteFloat | None = None
    ehi_status: Literal[
        "AFET360_EXPLORATORY_PROXY",
        "COMPUTED_RESEARCH_ONLY",
        "NOT_ELIGIBLE_UNSPECIFIED_PARCEL",
        "NOT_AVAILABLE",
    ]
    missing_inputs: tuple[Text, ...]
    calibrated_for_turkiye: bool = False
    tornado_probability: None = None
    hail_size_cm: None = None
    official_warning: bool = False
    scientific_note: Text


def evaluate_convective_composites(
    profile_id: str,
    *,
    cape_j_kg: float | None,
    cin_magnitude_j_kg: float | None,
    shear_0_6km_ms: float | None,
    srh_0_3km_m2_s2: float | None,
    srh_0_1km_m2_s2: float | None,
    lcl_height_agl_m: float | None = None,
    parcel_definition: Literal[
        "SURFACE_BASED", "MIXED_LAYER", "MOST_UNSTABLE", "PROVIDER_UNSPECIFIED"
    ] = "MIXED_LAYER",
    shear_layer_type: Literal["FIXED_0_6KM_AGL", "EFFECTIVE_BULK_SHEAR"] = (
        "FIXED_0_6KM_AGL"
    ),
    srh_layer_type: Literal["FIXED_LAYER_SRH", "EFFECTIVE_SRH"] = "FIXED_LAYER_SRH",
    source_dataset_id: str = "UNKNOWN",
    source_revision: str = "UNKNOWN",
) -> ConvectiveCompositeAssessment:
    """Evaluate convective composites strictly enforcing finite physical inputs, parcel type, and fixed vs effective layer separation."""
    # Validate finite physical bounds for all provided inputs
    for name, val, allow_neg in (
        ("cape_j_kg", cape_j_kg, False),
        ("cin_magnitude_j_kg", cin_magnitude_j_kg, False),
        ("shear_0_6km_ms", shear_0_6km_ms, False),
        ("srh_0_3km_m2_s2", srh_0_3km_m2_s2, True),
        ("srh_0_1km_m2_s2", srh_0_1km_m2_s2, True),
        ("lcl_height_agl_m", lcl_height_agl_m, False),
    ):
        if val is not None:
            if not math.isfinite(val):
                raise ValueError(f"Non-finite composite input {name}: {val}")
            if not allow_neg and val < 0.0:
                raise ValueError(f"Physically invalid negative {name}: {val}")

    missing: list[str] = []
    if cape_j_kg is None:
        missing.append("cape_j_kg")
    if shear_0_6km_ms is None:
        missing.append("vertical_wind_shear_0_6km_agl")
    if srh_0_3km_m2_s2 is None:
        missing.append("srh_0_3km_agl")
    if srh_0_1km_m2_s2 is None:
        missing.append("srh_0_1km_agl")
    if lcl_height_agl_m is None:
        missing.append("lcl_height_agl_m")
    if cin_magnitude_j_kg is None:
        missing.append("cin_magnitude_j_kg")

    parcel_unspecified = parcel_definition == "PROVIDER_UNSPECIFIED"
    is_effective = (
        shear_layer_type == "EFFECTIVE_BULK_SHEAR" and srh_layer_type == "EFFECTIVE_SRH"
    )

    # 1. CAPE * Shear (exploratory research proxy)
    cxs: float | None = None
    cxs_status: Literal[
        "AFET360_EXPLORATORY_PROXY", "COMPUTED_RESEARCH_PROXY", "NOT_AVAILABLE"
    ] = "NOT_AVAILABLE"
    if cape_j_kg is not None and shear_0_6km_ms is not None:
        cxs = round(cape_j_kg * shear_0_6km_ms, 2)
        cxs_status = "AFET360_EXPLORATORY_PROXY"

    # 2. SCP: canonical Thompson et al. requires MU parcel & effective-layer; fixed-layer is AFET360_EXPLORATORY_PROXY
    scp: float | None = None
    scp_status: Literal[
        "AFET360_EXPLORATORY_PROXY",
        "COMPUTED_RESEARCH_ONLY",
        "NOT_ELIGIBLE_UNSPECIFIED_PARCEL",
        "NOT_AVAILABLE",
    ] = "NOT_AVAILABLE"
    if parcel_unspecified:
        scp_status = "NOT_ELIGIBLE_UNSPECIFIED_PARCEL"
    elif (
        cape_j_kg is not None
        and srh_0_3km_m2_s2 is not None
        and shear_0_6km_ms is not None
    ):
        scp = round(
            (cape_j_kg / 1000.0) * (srh_0_3km_m2_s2 / 50.0) * (shear_0_6km_ms / 20.0), 3
        )
        scp_status = (
            "COMPUTED_RESEARCH_ONLY"
            if (is_effective and parcel_definition == "MOST_UNSTABLE")
            else "AFET360_EXPLORATORY_PROXY"
        )

    # 3. STP: requires explicit SB/ML parcel + LCL + SRH + Shear + CIN
    stp: float | None = None
    stp_status: Literal[
        "AFET360_EXPLORATORY_PROXY",
        "COMPUTED_RESEARCH_ONLY",
        "NOT_ELIGIBLE_UNSPECIFIED_PARCEL",
        "NOT_AVAILABLE",
    ] = "NOT_AVAILABLE"
    if parcel_unspecified:
        stp_status = "NOT_ELIGIBLE_UNSPECIFIED_PARCEL"
    elif (
        cape_j_kg is not None
        and lcl_height_agl_m is not None
        and srh_0_1km_m2_s2 is not None
        and shear_0_6km_ms is not None
        and cin_magnitude_j_kg is not None
    ):
        lcl_term = max(0.0, min(1.0, (2000.0 - lcl_height_agl_m) / 1000.0))
        shr_term = 0.0 if shear_0_6km_ms < 12.5 else min(1.5, shear_0_6km_ms / 20.0)
        cin_term = max(0.0, min(1.0, (200.0 - cin_magnitude_j_kg) / 150.0))
        stp = round(
            (cape_j_kg / 1500.0)
            * lcl_term
            * (srh_0_1km_m2_s2 / 150.0)
            * shr_term
            * cin_term,
            3,
        )
        stp_status = (
            "COMPUTED_RESEARCH_ONLY"
            if (is_effective and parcel_definition == "MIXED_LAYER")
            else "AFET360_EXPLORATORY_PROXY"
        )

    # 4. EHI (0-1 km) = (CAPE * SRH_0_1) / 160000
    ehi: float | None = None
    ehi_status: Literal[
        "AFET360_EXPLORATORY_PROXY",
        "COMPUTED_RESEARCH_ONLY",
        "NOT_ELIGIBLE_UNSPECIFIED_PARCEL",
        "NOT_AVAILABLE",
    ] = "NOT_AVAILABLE"
    if parcel_unspecified:
        ehi_status = "NOT_ELIGIBLE_UNSPECIFIED_PARCEL"
    elif cape_j_kg is not None and srh_0_1km_m2_s2 is not None:
        ehi = round((cape_j_kg * srh_0_1km_m2_s2) / 160000.0, 3)
        ehi_status = "AFET360_EXPLORATORY_PROXY"

    return ConvectiveCompositeAssessment(
        profile_id=profile_id,
        source_dataset_id=source_dataset_id,
        source_revision=source_revision,
        parcel_definition=parcel_definition,
        shear_layer_type=shear_layer_type,
        srh_layer_type=srh_layer_type,
        cape_x_shear_m3_s3=cxs,
        cape_x_shear_status=cxs_status,
        scp_value=scp,
        scp_status=scp_status,
        stp_value=stp,
        stp_status=stp_status,
        ehi_0_1km_value=ehi,
        ehi_status=ehi_status,
        missing_inputs=tuple(missing),
        calibrated_for_turkiye=False,
        tornado_probability=None,
        hail_size_cm=None,
        official_warning=False,
        scientific_note=(
            f"Parcel={parcel_definition}, shear={shear_layer_type}, srh={srh_layer_type}. "
            "Fixed-layer formulations are tagged AFET360_EXPLORATORY_PROXY and never equated "
            "to Thompson effective-layer SCP/STP or calibrated Türkiye tornado/hail probability."
        ),
    )


# ---------------------------------------------------------------------------
# 9. Lightning, Radar, Satellite & Hazard Readiness Registries
# ---------------------------------------------------------------------------


class RemoteSensingSourceRecord(Contract):
    source_id: Text
    modality: Literal[
        "LIGHTNING_OPTICAL", "LIGHTNING_GROUND", "WEATHER_RADAR", "SATELLITE_IR"
    ]
    provider: Text
    turkiye_coverage: Literal[
        "FULL_TURKIYE",
        "PARTIAL_SOUTHERN_TURKIYE_ONLY",
        "DISCONTINUOUS_LEO_ORBIT",
        "OUT_OF_COVERAGE_AMERICAS",
    ]
    temporal_coverage: Text
    access_status: Literal[
        "OPEN_METADATA_ONLY_UNACQUIRED",
        "AUTH_OR_REGISTRATION_REQUIRED",
        "BLOCKED_ACCESS_LICENSE",
        "NOT_APPLICABLE_OUT_OF_COVERAGE",
    ]
    license_note: Text
    scientific_caveat: Text


MET6_REMOTE_SENSING_REGISTRY: tuple[RemoteSensingSourceRecord, ...] = (
    RemoteSensingSourceRecord(
        source_id="eumetsat_mtg_li",
        modality="LIGHTNING_OPTICAL",
        provider="EUMETSAT",
        turkiye_coverage="FULL_TURKIYE",
        temporal_coverage="Operational L2 release late 2024 - present (0 deg GEO disc)",
        access_status="AUTH_OR_REGISTRATION_REQUIRED",
        license_note="EUMETSAT Data Store registration & data policy required.",
        scientific_caveat="Detects total optical flashes (IC+CG); short operational archive (late 2024+) cannot yet form multi-decade climatology.",
    ),
    RemoteSensingSourceRecord(
        source_id="nasa_iss_lis",
        modality="LIGHTNING_OPTICAL",
        provider="NASA GHRC",
        turkiye_coverage="DISCONTINUOUS_LEO_ORBIT",
        temporal_coverage="2017-03 to 2023-11 (inclination 51.6 deg -> covers Türkiye lat 36-42N intermittently)",
        access_status="AUTH_OR_REGISTRATION_REQUIRED",
        license_note="NASA Earthdata open science registration required.",
        scientific_caveat="Low-Earth orbit (~90 s view per overpass); cannot provide continuous event-by-event lightning verification.",
    ),
    RemoteSensingSourceRecord(
        source_id="nasa_trmm_lis",
        modality="LIGHTNING_OPTICAL",
        provider="NASA GHRC",
        turkiye_coverage="PARTIAL_SOUTHERN_TURKIYE_ONLY",
        temporal_coverage="1998-01 to 2015-04 (inclination 35 deg -> max ~38N coverage)",
        access_status="AUTH_OR_REGISTRATION_REQUIRED",
        license_note="NASA Earthdata open science registration required.",
        scientific_caveat="Covers ONLY southern Türkiye (~36-38N); northern/central/Black Sea Türkiye are outside TRMM-LIS footprint.",
    ),
    RemoteSensingSourceRecord(
        source_id="noaa_goes_glm",
        modality="LIGHTNING_OPTICAL",
        provider="NOAA NESDIS",
        turkiye_coverage="OUT_OF_COVERAGE_AMERICAS",
        temporal_coverage="2017 - present (Americas / Western Hemisphere)",
        access_status="NOT_APPLICABLE_OUT_OF_COVERAGE",
        license_note="NOAA open data (NOT geographically applicable to Türkiye).",
        scientific_caveat="Geostationary over Americas (-75.2W / -137.2W); ZERO coverage of Türkiye.",
    ),
    RemoteSensingSourceRecord(
        source_id="mgm_national_radar_and_lightning",
        modality="WEATHER_RADAR",
        provider="MGM (Turkish State Meteorological Service)",
        turkiye_coverage="FULL_TURKIYE",
        temporal_coverage="Operational national radar & lightning network",
        access_status="BLOCKED_ACCESS_LICENSE",
        license_note="No open public bulk API or redistribution license; access restriction strictly respected.",
        scientific_caveat="Blocks direct radar reflectivity and ground CG lightning verification in open AFET360 backend.",
    ),
    RemoteSensingSourceRecord(
        source_id="eumetsat_msg_mtg_ir",
        modality="SATELLITE_IR",
        provider="EUMETSAT",
        turkiye_coverage="FULL_TURKIYE",
        temporal_coverage="MSG SEVIRI (2004+) / MTG FCI (2024+)",
        access_status="OPEN_METADATA_ONLY_UNACQUIRED",
        license_note="EUMETSAT Data Store registration required; bulk rasters exceed 50 MiB MET-6 pilot cap.",
        scientific_caveat="IR brightness temperature != radar reflectivity and does NOT verify hail or tornado.",
    ),
)


class ConvectiveHazardReadinessRecord(Contract):
    """Per-hazard scientific readiness preserving MODEL_NOT_TRAINED / NOT_MODEL_READY / negative_label_count=0."""

    hazard: Literal["TORNADO", "HAIL", "LIGHTNING", "SEVERE_CONVECTIVE_STORM"]
    readiness_status: Literal["ENVIRONMENT_RESEARCH_ONLY", "METADATA_ONLY_BLOCKED"]
    model_status: Literal["MODEL_NOT_TRAINED"] = "MODEL_NOT_TRAINED"
    ml_readiness: Literal["NOT_MODEL_READY"] = "NOT_MODEL_READY"
    negative_label_count: Literal[0] = 0
    official_warning: bool = False
    verified_event_inventory_available: bool = False
    available_dimensions: tuple[Text, ...]
    missing_or_blocked_dimensions: tuple[Text, ...]
    scientific_limitation: Text


def evaluate_convective_hazard_readiness() -> tuple[
    ConvectiveHazardReadinessRecord, ...
]:
    """Return honest per-hazard scientific readiness for MET-6 convective research."""
    return (
        ConvectiveHazardReadinessRecord(
            hazard="TORNADO",
            readiness_status="ENVIRONMENT_RESEARCH_ONLY",
            available_dimensions=(
                "TornadoEventContract schema (MET-2)",
                "Open-source instability & vertical shear environment engine",
                "Freezing level & composite feasibility diagnostics",
            ),
            missing_or_blocked_dimensions=(
                "Verified national tornado & waterspout catalog (ESWD/MGM/academic access restricted)",
                "High-resolution near-surface 0-1 km wind profiles & radar storm motion",
                "Independent negative event inventory (negative_label_count=0)",
            ),
            scientific_limitation=(
                "Waterspout vs land tornado environments differ; atmospheric favorability is NOT "
                "verified tornado occurrence or F/EF/IF intensity."
            ),
        ),
        ConvectiveHazardReadinessRecord(
            hazard="HAIL",
            readiness_status="ENVIRONMENT_RESEARCH_ONLY",
            available_dimensions=(
                "Thermodynamic instability (CAPE/CIN) & deep-layer shear engine",
                "0 degC dry-bulb freezing-level crossing analysis",
            ),
            missing_or_blocked_dimensions=(
                "Verified ground hail occurrence & diameter catalog (ESWD/MGM restricted)",
                "Wet-bulb zero & storm microphysics observations",
                "Independent validation dataset (hail-size prediction strictly disabled -> NULL)",
            ),
            scientific_limitation=(
                "CAPE and freezing-level height alone cannot predict hail diameter; hail_size_cm remains NULL."
            ),
        ),
        ConvectiveHazardReadinessRecord(
            hazard="LIGHTNING",
            readiness_status="METADATA_ONLY_BLOCKED",
            available_dimensions=(
                "Remote-sensing coverage & access registry (MTG-LI, ISS-LIS, TRMM-LIS, MGM)",
                "Atmospheric instability environment context",
            ),
            missing_or_blocked_dimensions=(
                "Actual flash/stroke detection archive (MTG-LI/NASA Earthdata auth + MGM license restricted)",
                "Detection efficiency calibration & continuous multi-year density",
            ),
            scientific_limitation=(
                "Actual lightning count and density remain NULL; CAPE is NEVER used to fabricate lightning detections."
            ),
        ),
        ConvectiveHazardReadinessRecord(
            hazard="SEVERE_CONVECTIVE_STORM",
            readiness_status="ENVIRONMENT_RESEARCH_ONLY",
            available_dimensions=(
                "MET-1 ISD 7-station surface colocation observations",
                "Open-source atmospheric vertical profile pilot engine",
                "MET-5R precipitation & wind-gust extreme case anchoring",
            ),
            missing_or_blocked_dimensions=(
                "National weather radar reflectivity (MGM restricted)",
                "Satellite IR cloud-top raster archive (unacquired under 50 MiB pilot cap)",
                "Verified multi-hazard severe storm impact catalog",
            ),
            scientific_limitation=(
                "Point station measurements and coarse model grid cells have distinct spatial support "
                "and do NOT constitute operational forecast validation."
            ),
        ),
    )
