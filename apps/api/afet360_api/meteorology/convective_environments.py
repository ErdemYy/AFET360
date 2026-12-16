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

import hashlib
import math
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Field, FiniteFloat, StrictInt

from afet360_api.science.common import Contract, Text

STANDARD_GRAVITY_MS2: float = 9.80665
MET6_ENGINE_VERSION: str = "met6.convective_env.v1"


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
# 3. Geopotential & Vertical Profile Normalization Engine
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
    """Validated vertical profile level with explicit MSL/AGL separation and below-ground flag."""

    pressure_hpa: FiniteFloat
    temperature_c: FiniteFloat | None = None
    relative_humidity_pct: FiniteFloat | None = None
    specific_humidity_kg_kg: FiniteFloat | None = None
    geopotential_height_msl_m: FiniteFloat
    height_agl_m: FiniteFloat
    u_wind_ms: FiniteFloat | None = None
    v_wind_ms: FiniteFloat | None = None
    vertical_velocity_pa_s: FiniteFloat | None = None
    below_ground_excluded: bool = False


class NormalizedVerticalProfile(Contract):
    """Normalized vertical atmospheric profile for a single grid cell or sounding station and valid time."""

    profile_id: Text
    source_dataset_id: Text
    source_revision: Text
    entity_id: Text
    latitude: FiniteFloat
    longitude: FiniteFloat
    valid_time_utc: Text
    terrain_elevation_m: FiniteFloat
    surface_pressure_hpa: FiniteFloat | None = None
    surface_10m_u_ms: FiniteFloat | None = None
    surface_10m_v_ms: FiniteFloat | None = None
    surface_2m_temp_c: FiniteFloat | None = None
    surface_2m_dewpoint_c: FiniteFloat | None = None
    total_input_levels: Annotated[StrictInt, Field(ge=0)]
    below_ground_excluded_count: Annotated[StrictInt, Field(ge=0)]
    above_ground_levels: tuple[NormalizedProfileLevel, ...]
    vertical_support_0_6km_agl: bool
    vertical_support_0_1km_agl: bool
    vertical_support_srh: bool
    is_synthetic: bool = False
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
    is_synthetic: bool = False,
) -> NormalizedVerticalProfile:
    """Normalize pressure levels, convert geopotential -> height MSL/AGL, and exclude below-ground levels."""
    if not raw_levels:
        raise ValueError("Cannot normalize an empty pressure-level list")
    if not math.isfinite(terrain_elevation_m):
        raise ValueError("Terrain elevation must be finite")

    seen_pressures: set[float] = set()
    above_ground: list[NormalizedProfileLevel] = []
    below_ground_excluded = 0

    # Sort descending by pressure (surface -> top of atmosphere)
    for lvl in sorted(raw_levels, key=lambda x: x.pressure_hpa, reverse=True):
        p_key = round(float(lvl.pressure_hpa), 3)
        if p_key in seen_pressures:
            raise ValueError(
                f"Duplicate pressure level {lvl.pressure_hpa} hPa in profile"
            )
        seen_pressures.add(p_key)

        if lvl.geopotential_height_m is not None:
            z_msl = float(lvl.geopotential_height_m)
        elif lvl.geopotential_m2_s2 is not None:
            z_msl = geopotential_to_height_m(float(lvl.geopotential_m2_s2))
        else:
            raise ValueError(
                f"Pressure level {lvl.pressure_hpa} hPa lacks both geopotential and geopotential_height_m"
            )

        z_agl = round(z_msl - terrain_elevation_m, 2)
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
                u_wind_ms=lvl.u_wind_ms,
                v_wind_ms=lvl.v_wind_ms,
                vertical_velocity_pa_s=lvl.vertical_velocity_pa_s,
                below_ground_excluded=False,
            )
        )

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

    # 0-6 km AGL support requires bracketing 0..6000 m with at least 4 wind levels in/spanning 0-6.5 km
    levels_up_to_6500 = [h for h in wind_heights if h <= 6500.0]
    support_0_6km = (
        effective_low <= 500.0
        and effective_high >= 6000.0
        and (len(levels_up_to_6500) + (1 if has_sfc_wind else 0)) >= 4
    )

    # 0-1 km AGL support requires near-surface resolution: at least 2 above-ground wind levels <= 1500 m
    # and at least one level >= 1000 m (refuses sparse 1000/850/500 hPa grids!)
    levels_up_to_1500 = [h for h in wind_heights if h <= 1500.0]
    support_0_1km = (
        effective_low <= 150.0
        and effective_high >= 1000.0
        and (len(levels_up_to_1500) + (1 if has_sfc_wind else 0)) >= 3
    )

    # SRH requires dense vertical profile (>= 8 wind levels spanning 0..6000 m AGL)
    support_srh = (
        support_0_6km
        and support_0_1km
        and (len(levels_up_to_6500) + (1 if has_sfc_wind else 0)) >= 8
    )

    raw_pid = f"{source_dataset_id}|{source_revision}|{entity_id}|{valid_time_utc}|{len(above_ground)}".encode(
        "utf-8"
    )
    profile_id = f"prof_{hashlib.sha256(raw_pid).hexdigest()[:16]}"

    note = (
        f"{len(above_ground)} above-ground levels retained, {below_ground_excluded} below-ground levels excluded "
        f"(terrain={terrain_elevation_m:.1f} m MSL, p_sfc={surface_pressure_hpa} hPa). "
        f"Support: 0-6km={support_0_6km}, 0-1km={support_0_1km}, SRH={support_srh}."
    )

    return NormalizedVerticalProfile(
        profile_id=profile_id,
        source_dataset_id=source_dataset_id,
        source_revision=source_revision,
        entity_id=entity_id,
        latitude=latitude,
        longitude=longitude,
        valid_time_utc=valid_time_utc,
        terrain_elevation_m=round(terrain_elevation_m, 2),
        surface_pressure_hpa=surface_pressure_hpa,
        surface_10m_u_ms=surface_10m_u_ms,
        surface_10m_v_ms=surface_10m_v_ms,
        surface_2m_temp_c=surface_2m_temp_c,
        surface_2m_dewpoint_c=surface_2m_dewpoint_c,
        total_input_levels=len(raw_levels),
        below_ground_excluded_count=below_ground_excluded,
        above_ground_levels=tuple(above_ground),
        vertical_support_0_6km_agl=support_0_6km,
        vertical_support_0_1km_agl=support_0_1km,
        vertical_support_srh=support_srh,
        is_synthetic=is_synthetic,
        vertical_quality_note=note,
    )


# ---------------------------------------------------------------------------
# 4. CAPE & CIN Normalization
# ---------------------------------------------------------------------------


class CapeCinAssessment(Contract):
    """Parcel-explicit CAPE and CIN record — never fabricates missing values or storm occurrence."""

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
    availability_status: Literal["AVAILABLE", "PARTIAL", "NOT_AVAILABLE"]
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
    """Normalize CAPE (>=0) and CIN sign conventions explicitly without fabricating missing values."""
    if cape_j_kg is not None and (not math.isfinite(cape_j_kg) or cape_j_kg < 0.0):
        raise ValueError(f"Invalid CAPE value: {cape_j_kg}")

    cin_signed: float | None = None
    cin_mag: float | None = None
    if cin_raw_j_kg is not None:
        if not math.isfinite(cin_raw_j_kg):
            raise ValueError(f"Invalid CIN value: {cin_raw_j_kg}")
        if cin_source_convention == "NEGATIVE_J_PER_KG":
            cin_signed = round(min(0.0, cin_raw_j_kg), 2)
            cin_mag = round(abs(cin_signed), 2)
        elif cin_source_convention == "POSITIVE_MAGNITUDE_J_PER_KG":
            if cin_raw_j_kg < 0.0:
                raise ValueError(
                    "POSITIVE_MAGNITUDE_J_PER_KG convention received negative CIN value"
                )
            cin_mag = round(cin_raw_j_kg, 2)
            cin_signed = round(-cin_mag, 2)
        else:
            raise ValueError("cin_raw_j_kg supplied with NOT_AVAILABLE convention")

    if cape_j_kg is None and cin_mag is None:
        status: Literal["AVAILABLE", "PARTIAL", "NOT_AVAILABLE"] = "NOT_AVAILABLE"
    elif cape_j_kg is not None and cin_mag is not None:
        status = "AVAILABLE"
    else:
        status = "PARTIAL"

    return CapeCinAssessment(
        profile_id=profile_id,
        parcel_definition=parcel_definition,
        cape_j_kg=round(cape_j_kg, 2) if cape_j_kg is not None else None,
        cin_signed_j_kg=cin_signed,
        cin_magnitude_j_kg=cin_mag,
        cin_source_convention=cin_source_convention
        if cin_mag is not None
        else "NOT_AVAILABLE",
        availability_status=status,
        guarantees_convection=False,
        scientific_note=(
            f"Parcel={parcel_definition}; CAPE > 0 does not guarantee convective initiation or severe weather, "
            "and high CIN does not preclude convection under strong forcing."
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


class WindShearResult(Contract):
    """Vertical wind shear result strictly separating true AGL bulk shear from pressure-level proxy."""

    profile_id: Text
    metric_id: Literal[
        "vertical_wind_shear_0_6km_agl",
        "vertical_wind_shear_0_1km_agl",
        "bulk_shear_10m_500hpa_proxy",
    ]
    is_true_agl_shear: bool
    lower_bound_label: Text
    upper_bound_label: Text
    shear_magnitude_ms: FiniteFloat | None = None
    shear_u_ms: FiniteFloat | None = None
    shear_v_ms: FiniteFloat | None = None
    supporting_level_count: Annotated[StrictInt, Field(ge=0)]
    status: Literal["COMPUTED", "INSUFFICIENT_VERTICAL_RESOLUTION", "NOT_AVAILABLE"]
    scientific_note: Text


def compute_agl_bulk_shear(
    profile: NormalizedVerticalProfile,
    *,
    layer: Literal["0_6KM", "0_1KM"],
) -> WindShearResult:
    """Compute true 0-6 km or 0-1 km AGL vector bulk shear with strict vertical-resolution gating."""
    pts = _build_sorted_wind_points(profile)
    if layer == "0_6KM":
        metric_id: Literal[
            "vertical_wind_shear_0_6km_agl", "vertical_wind_shear_0_1km_agl"
        ] = "vertical_wind_shear_0_6km_agl"
        upper_m = 6000.0
        supported = profile.vertical_support_0_6km_agl
        upper_label = "6000 m AGL"
    else:
        metric_id = "vertical_wind_shear_0_1km_agl"
        upper_m = 1000.0
        supported = profile.vertical_support_0_1km_agl
        upper_label = "1000 m AGL"

    if not supported or len(pts) < 2:
        return WindShearResult(
            profile_id=profile.profile_id,
            metric_id=metric_id,
            is_true_agl_shear=True,
            lower_bound_label="10 m AGL (near-surface)",
            upper_bound_label=upper_label,
            supporting_level_count=len(pts),
            status="INSUFFICIENT_VERTICAL_RESOLUTION",
            scientific_note=(
                f"Vertical resolution or AGL bracketing insufficient for true {layer} AGL shear; "
                "refusing to substitute 500 hPa proxy under an AGL metric name."
            ),
        )

    low_h = 10.0 if pts[0][0] <= 10.0 else pts[0][0]
    uv_low = _interpolate_uv_at_height(pts, low_h)
    uv_high = _interpolate_uv_at_height(pts, upper_m)
    if uv_low is None or uv_high is None:
        return WindShearResult(
            profile_id=profile.profile_id,
            metric_id=metric_id,
            is_true_agl_shear=True,
            lower_bound_label=f"{low_h:.0f} m AGL",
            upper_bound_label=upper_label,
            supporting_level_count=len(pts),
            status="NOT_AVAILABLE",
            scientific_note="Target AGL layer endpoints not bracketed by above-ground wind profile.",
        )

    du = uv_high[0] - uv_low[0]
    dv = uv_high[1] - uv_low[1]
    mag = math.hypot(du, dv)
    return WindShearResult(
        profile_id=profile.profile_id,
        metric_id=metric_id,
        is_true_agl_shear=True,
        lower_bound_label=f"{low_h:.0f} m AGL",
        upper_bound_label=upper_label,
        shear_magnitude_ms=round(mag, 3),
        shear_u_ms=round(du, 3),
        shear_v_ms=round(dv, 3),
        supporting_level_count=len(pts),
        status="COMPUTED",
        scientific_note=f"True height-interpolated {layer} AGL vector bulk wind shear.",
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
    if (
        profile.surface_10m_u_ms is None
        or profile.surface_10m_v_ms is None
        or lvl_500 is None
        or lvl_500.u_wind_ms is None
        or lvl_500.v_wind_ms is None
    ):
        return WindShearResult(
            profile_id=profile.profile_id,
            metric_id="bulk_shear_10m_500hpa_proxy",
            is_true_agl_shear=False,
            lower_bound_label="10 m AGL",
            upper_bound_label="500 hPa isobaric",
            supporting_level_count=0,
            status="NOT_AVAILABLE",
            scientific_note="10 m surface wind or 500 hPa wind missing.",
        )

    du = float(lvl_500.u_wind_ms) - float(profile.surface_10m_u_ms)
    dv = float(lvl_500.v_wind_ms) - float(profile.surface_10m_v_ms)
    mag = math.hypot(du, dv)
    return WindShearResult(
        profile_id=profile.profile_id,
        metric_id="bulk_shear_10m_500hpa_proxy",
        is_true_agl_shear=False,
        lower_bound_label="10 m AGL",
        upper_bound_label=f"500 hPa (~{lvl_500.height_agl_m:.0f} m AGL)",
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
# 6. Freezing-Level (0 degC Isotherm) Engine
# ---------------------------------------------------------------------------


class FreezingLevelStatus(StrEnum):
    SURFACE_BELOW_FREEZING = "SURFACE_BELOW_FREEZING"
    NO_FREEZING_CROSSING = "NO_FREEZING_CROSSING"
    SINGLE_CROSSING = "SINGLE_CROSSING"
    MULTIPLE_CROSSINGS = "MULTIPLE_CROSSINGS"
    MISSING_VERTICAL_SUPPORT = "MISSING_VERTICAL_SUPPORT"


class FreezingLevelAnalysis(Contract):
    """0 degC dry-bulb isotherm height analysis (distinct from wet-bulb zero & hail size)."""

    profile_id: Text
    status: FreezingLevelStatus
    crossing_heights_agl_m: tuple[FiniteFloat, ...]
    crossing_heights_msl_m: tuple[FiniteFloat, ...]
    lowest_crossing_agl_m: FiniteFloat | None = None
    lowest_crossing_msl_m: FiniteFloat | None = None
    below_ground_excluded_count: Annotated[StrictInt, Field(ge=0)]
    is_wet_bulb_zero: bool = False
    is_hail_size_predictor: bool = False
    scientific_note: Text


def compute_freezing_level_analysis(
    profile: NormalizedVerticalProfile,
) -> FreezingLevelAnalysis:
    """Find 0 degC crossing(s) strictly across above-ground temperature-height levels."""
    t_pts: list[tuple[float, float]] = []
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
            crossing_heights_agl_m=(),
            crossing_heights_msl_m=(),
            below_ground_excluded_count=profile.below_ground_excluded_count,
            scientific_note="Fewer than 2 above-ground temperature levels available.",
        )

    crossings_agl: list[float] = []
    for idx in range(len(t_pts) - 1):
        h1, t1 = t_pts[idx]
        h2, t2 = t_pts[idx + 1]
        if abs(t1) <= 1e-9:
            crossings_agl.append(round(h1, 1))
        elif (t1 > 0.0 and t2 < 0.0) or (t1 < 0.0 and t2 > 0.0):
            frac = (0.0 - t1) / (t2 - t1)
            h_cross = h1 + frac * (h2 - h1)
            crossings_agl.append(round(h_cross, 1))
        elif idx == len(t_pts) - 2 and abs(t2) <= 1e-9:
            crossings_agl.append(round(h2, 1))

    crossings_msl = [round(h + profile.terrain_elevation_m, 1) for h in crossings_agl]

    if not crossings_agl:
        if t_pts[0][1] < 0.0:
            status = FreezingLevelStatus.SURFACE_BELOW_FREEZING
            note = "Entire sampled above-ground column is below 0 degC (surface already below freezing)."
        else:
            status = FreezingLevelStatus.NO_FREEZING_CROSSING
            note = "No 0 degC crossing found within the sampled vertical range."
    elif len(crossings_agl) == 1:
        status = FreezingLevelStatus.SINGLE_CROSSING
        note = "Single 0 degC dry-bulb isotherm crossing identified; distinct from wet-bulb zero height and NOT a hail-size predictor."
    else:
        status = FreezingLevelStatus.MULTIPLE_CROSSINGS
        note = "Multiple 0 degC crossings detected (elevated warm nose / inversion); distinct from wet-bulb zero height."

    return FreezingLevelAnalysis(
        profile_id=profile.profile_id,
        status=status,
        crossing_heights_agl_m=tuple(crossings_agl),
        crossing_heights_msl_m=tuple(crossings_msl),
        lowest_crossing_agl_m=crossings_agl[0] if crossings_agl else None,
        lowest_crossing_msl_m=crossings_msl[0] if crossings_msl else None,
        below_ground_excluded_count=profile.below_ground_excluded_count,
        is_wet_bulb_zero=False,
        is_hail_size_predictor=False,
        scientific_note=note,
    )


# ---------------------------------------------------------------------------
# 7. Storm-Relative Helicity (0-1 km & 0-3 km AGL) with Bunkers Motion
# ---------------------------------------------------------------------------


class SrhAnalysisResult(Contract):
    """Storm-Relative Helicity diagnostic with explicit Bunkers storm motion and resolution gating."""

    profile_id: Text
    depth_label: Literal["0_1KM_AGL", "0_3KM_AGL"]
    srh_m2_s2: FiniteFloat | None = None
    bunkers_rm_u_ms: FiniteFloat | None = None
    bunkers_rm_v_ms: FiniteFloat | None = None
    status: Literal[
        "COMPUTED_WITH_BUNKERS_ESTIMATE",
        "INSUFFICIENT_VERTICAL_RESOLUTION",
        "NOT_AVAILABLE",
    ]
    storm_motion_verified_observed: bool = False
    scientific_note: Text


def compute_srh_analysis(
    profile: NormalizedVerticalProfile,
    *,
    depth: Literal["0_1KM_AGL", "0_3KM_AGL"],
) -> SrhAnalysisResult:
    """Compute 0-1 km or 0-3 km AGL SRH using Bunkers right-mover storm motion when resolution suffices."""
    if not profile.vertical_support_srh:
        return SrhAnalysisResult(
            profile_id=profile.profile_id,
            depth_label=depth,
            status="INSUFFICIENT_VERTICAL_RESOLUTION",
            storm_motion_verified_observed=False,
            scientific_note=(
                "Sparse vertical profile (< 8 wind levels over 0-6 km AGL); refusing to fabricate "
                "hodograph or SRH from coarse pressure levels."
            ),
        )

    pts = _build_sorted_wind_points(profile)
    # Resample on uniform 250 m grid from 0/10 m to 6000 m AGL
    z_grid = [float(z) for z in range(250, 6001, 250)]
    z_grid = [pts[0][0]] + [z for z in z_grid if z > pts[0][0]]
    uv_grid: list[tuple[float, float, float]] = []
    for z in z_grid:
        uv = _interpolate_uv_at_height(pts, z)
        if uv is None:
            return SrhAnalysisResult(
                profile_id=profile.profile_id,
                depth_label=depth,
                status="NOT_AVAILABLE",
                storm_motion_verified_observed=False,
                scientific_note="Unable to bracket 0-6 km AGL grid for Bunkers storm motion.",
            )
        uv_grid.append((z, uv[0], uv[1]))

    # Bunkers et al. (2000) non-pressure-weighted 0-6 km mean wind & 0-500m to 5.5-6km shear
    mean_u = sum(p[1] for p in uv_grid) / len(uv_grid)
    mean_v = sum(p[2] for p in uv_grid) / len(uv_grid)
    low_layer = [p for p in uv_grid if p[0] <= 500.0]
    high_layer = [p for p in uv_grid if p[0] >= 5500.0]
    u_low = sum(p[1] for p in low_layer) / len(low_layer)
    v_low = sum(p[2] for p in low_layer) / len(low_layer)
    u_high = sum(p[1] for p in high_layer) / len(high_layer)
    v_high = sum(p[2] for p in high_layer) / len(high_layer)
    shr_u = u_high - u_low
    shr_v = v_high - v_low
    shr_mag = math.hypot(shr_u, shr_v)
    if shr_mag < 1e-6:
        cx, cy = mean_u, mean_v
    else:
        # Right-moving deviation (7.5 m/s to the right of shear vector in Northern Hemisphere)
        dev = 7.5
        cx = mean_u + dev * (shr_v / shr_mag)
        cy = mean_v - dev * (shr_u / shr_mag)

    top_m = 1000.0 if depth == "0_1KM_AGL" else 3000.0
    layer_pts = [p for p in uv_grid if p[0] <= top_m]
    if layer_pts[-1][0] < top_m:
        uv_top = _interpolate_uv_at_height(pts, top_m)
        if uv_top is not None:
            layer_pts.append((top_m, uv_top[0], uv_top[1]))

    # Standard discrete SRH integral: sum((u_{i+1}-cx)*(v_i-cy) - (u_i-cx)*(v_{i+1}-cy))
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
        status="COMPUTED_WITH_BUNKERS_ESTIMATE",
        storm_motion_verified_observed=False,
        scientific_note=(
            "Computed using Bunkers et al. (2000) right-moving storm motion estimate; "
            "NOT a radar-verified storm motion or confirmed mesocyclone observation."
        ),
    )


# ---------------------------------------------------------------------------
# 8. Convective Composite Parameters Feasibility (No Fake Defaults!)
# ---------------------------------------------------------------------------


class ConvectiveCompositeAssessment(Contract):
    """Research-only composite ingredient assessment; NEVER a calibrated Türkiye tornado/hail probability."""

    profile_id: Text
    cape_x_shear_m3_s3: FiniteFloat | None = None
    cape_x_shear_status: Literal["COMPUTED_RESEARCH_PROXY", "NOT_AVAILABLE"]
    scp_value: FiniteFloat | None = None
    scp_status: Literal["COMPUTED_RESEARCH_ONLY", "NOT_AVAILABLE"]
    stp_value: FiniteFloat | None = None
    stp_status: Literal["COMPUTED_RESEARCH_ONLY", "NOT_AVAILABLE"]
    ehi_0_1km_value: FiniteFloat | None = None
    ehi_status: Literal["COMPUTED_RESEARCH_ONLY", "NOT_AVAILABLE"]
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
) -> ConvectiveCompositeAssessment:
    """Evaluate CAPE*shear, SCP, STP, and EHI strictly when all real inputs exist; never invent defaults."""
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

    # 1. CAPE * Shear (research proxy)
    cxs: float | None = None
    cxs_status: Literal["COMPUTED_RESEARCH_PROXY", "NOT_AVAILABLE"] = "NOT_AVAILABLE"
    if cape_j_kg is not None and shear_0_6km_ms is not None:
        cxs = round(cape_j_kg * shear_0_6km_ms, 2)
        cxs_status = "COMPUTED_RESEARCH_PROXY"

    # 2. Supercell Composite Parameter (SCP = (CAPE/1000)*(SRH_0_3/50)*(Shear_0_6/20))
    scp: float | None = None
    scp_status: Literal["COMPUTED_RESEARCH_ONLY", "NOT_AVAILABLE"] = "NOT_AVAILABLE"
    if (
        cape_j_kg is not None
        and srh_0_3km_m2_s2 is not None
        and shear_0_6km_ms is not None
    ):
        scp = round(
            (cape_j_kg / 1000.0) * (srh_0_3km_m2_s2 / 50.0) * (shear_0_6km_ms / 20.0), 3
        )
        scp_status = "COMPUTED_RESEARCH_ONLY"

    # 3. Significant Tornado Parameter (fixed-layer research formula — requires CAPE, LCL, SRH_0_1, Shear_0_6, CIN)
    stp: float | None = None
    stp_status: Literal["COMPUTED_RESEARCH_ONLY", "NOT_AVAILABLE"] = "NOT_AVAILABLE"
    if (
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
        stp_status = "COMPUTED_RESEARCH_ONLY"

    # 4. Energy-Helicity Index (0-1 km) = (CAPE * SRH_0_1) / 160000
    ehi: float | None = None
    ehi_status: Literal["COMPUTED_RESEARCH_ONLY", "NOT_AVAILABLE"] = "NOT_AVAILABLE"
    if cape_j_kg is not None and srh_0_1km_m2_s2 is not None:
        ehi = round((cape_j_kg * srh_0_1km_m2_s2) / 160000.0, 3)
        ehi_status = "COMPUTED_RESEARCH_ONLY"

    return ConvectiveCompositeAssessment(
        profile_id=profile_id,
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
            "Composite parameters are uncalibrated research diagnostics originating primarily from "
            "US Great Plains climatologies; NEVER interpret as calibrated Türkiye tornado/hail probability."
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
