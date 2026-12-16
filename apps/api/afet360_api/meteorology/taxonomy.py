"""Meteorological hazard taxonomy, scientific concept separation, and cross-hazard contracts."""

from enum import StrEnum

from afet360_api.science.common import Contract, Text


class MeteorologicalHazardType(StrEnum):
    """Canonical AFET360 MET-0 meteorological hazard taxonomy (WMO/MGM/ESSL aligned)."""

    EXTREME_HEAT = "EXTREME_HEAT"
    HEATWAVE = "HEATWAVE"
    EXTREME_COLD = "EXTREME_COLD"
    COLD_WAVE = "COLD_WAVE"
    EXTREME_PRECIPITATION = "EXTREME_PRECIPITATION"
    SEVERE_WIND = "SEVERE_WIND"
    STORM = "STORM"
    SEVERE_CONVECTIVE_STORM = "SEVERE_CONVECTIVE_STORM"
    TORNADO = "TORNADO"
    WATERSPOUT = "WATERSPOUT"
    HAIL = "HAIL"
    LIGHTNING = "LIGHTNING"
    HEAVY_SNOW = "HEAVY_SNOW"
    BLIZZARD = "BLIZZARD"
    FREEZING_RAIN = "FREEZING_RAIN"
    FROST = "FROST"
    DUST_STORM = "DUST_STORM"
    DENSE_FOG = "DENSE_FOG"
    UNKNOWN = "UNKNOWN"


class MeteorologicalHazardFamily(StrEnum):
    THERMAL = "THERMAL"
    HYDRO_METEOROLOGICAL = "HYDRO_METEOROLOGICAL"
    WIND_AND_SYNOPTIC = "WIND_AND_SYNOPTIC"
    CONVECTIVE = "CONVECTIVE"
    WINTER_AND_CRYOSPHERIC = "WINTER_AND_CRYOSPHERIC"
    ATMOSPHERIC_PARTICULATE_AND_VISIBILITY = "ATMOSPHERIC_PARTICULATE_AND_VISIBILITY"
    UNCLASSIFIED = "UNCLASSIFIED"


class MeteorologicalConceptType(StrEnum):
    """Strict domain separation of meteorological data, event, and communication concepts."""

    STATION_OBSERVATION = "STATION_OBSERVATION"
    SATELLITE_OBSERVATION = "SATELLITE_OBSERVATION"
    RADAR_OBSERVATION = "RADAR_OBSERVATION"
    REANALYSIS = "REANALYSIS"
    CLIMATOLOGY = "CLIMATOLOGY"
    NUMERICAL_FORECAST = "NUMERICAL_FORECAST"
    ENSEMBLE_FORECAST = "ENSEMBLE_FORECAST"
    DERIVED_METEOROLOGICAL_INDEX = "DERIVED_METEOROLOGICAL_INDEX"
    EXTREME_WEATHER_EVENT = "EXTREME_WEATHER_EVENT"
    REPORTED_DISASTER_IMPACT = "REPORTED_DISASTER_IMPACT"
    RESEARCH_HAZARD_ASSESSMENT = "RESEARCH_HAZARD_ASSESSMENT"
    OFFICIAL_WARNING = "OFFICIAL_WARNING"
    RESEARCH_ADVISORY = "RESEARCH_ADVISORY"


class CapabilityStatus(StrEnum):
    ACTIVE_METADATA_ONLY = "ACTIVE_METADATA_ONLY"
    RESEARCH_ONLY = "RESEARCH_ONLY"
    NOT_AVAILABLE = "NOT_AVAILABLE"
    PLANNED = "PLANNED"


class CrossHazardEvidenceClass(StrEnum):
    PHYSICAL_COUPLING_HYPOTHESIS = "PHYSICAL_COUPLING_HYPOTHESIS"
    EMPIRICAL_CORRELATION = "EMPIRICAL_CORRELATION"
    TRIGGER_THRESHOLD_CANDIDATE = "TRIGGER_THRESHOLD_CANDIDATE"
    NOT_CAUSALLY_PROVEN = "NOT_CAUSALLY_PROVEN"


class HazardTaxonomyEntry(Contract):
    hazard_type: MeteorologicalHazardType
    family: MeteorologicalHazardFamily
    name_tr: Text
    name_en: Text
    wmo_reference: Text
    mgm_category_alignment: Text
    essl_eswd_alignment: Text
    physical_definition: str
    primary_variables: tuple[str, ...]
    capability_status: CapabilityStatus
    scientific_boundary_note: str


class MeteorologicalConceptDefinition(Contract):
    concept: MeteorologicalConceptType
    is_direct_measurement: bool
    is_official_authority_output: bool
    can_substitute_station_observation: bool
    can_prove_physical_impact: bool
    definition: str
    prohibited_conflations: tuple[str, ...]


class CrossHazardRelationContract(Contract):
    relation_id: Text
    source_meteorological_factor: Text
    target_hazard_domain: Text
    evidence_class: CrossHazardEvidenceClass
    physical_mechanism: str
    temporal_ordering: Text
    spatial_scope: Text
    source_provenance: Text
    confidence: Text
    scientific_limitation: str
    is_deterministic_causality: bool = False


METEOROLOGICAL_TAXONOMY: tuple[HazardTaxonomyEntry, ...] = (
    HazardTaxonomyEntry(
        hazard_type=MeteorologicalHazardType.EXTREME_HEAT,
        family=MeteorologicalHazardFamily.THERMAL,
        name_tr="Aşırı Sıcak",
        name_en="Extreme Heat",
        wmo_reference="WMO-No. 1142 / ETCCDI TXx, TX90p",
        mgm_category_alignment="Yüksek Sıcaklık / Sıcaklık Ekstremi",
        essl_eswd_alignment="Not in core ESWD severe convective schema",
        physical_definition=(
            "Single-day or sub-daily 2 m air temperature exceeding local climatological "
            "upper percentiles (e.g., TX90p/TX95p) or regional high-temperature thresholds."
        ),
        primary_variables=(
            "temperature_2m",
            "daily_tmax",
            "relative_humidity_2m",
            "dew_point_2m",
        ),
        capability_status=CapabilityStatus.RESEARCH_ONLY,
        scientific_boundary_note=(
            "Thermal exceedance is not a direct human mortality or clinical health risk prediction."
        ),
    ),
    HazardTaxonomyEntry(
        hazard_type=MeteorologicalHazardType.HEATWAVE,
        family=MeteorologicalHazardFamily.THERMAL,
        name_tr="Sıcak Hava Dalgası",
        name_en="Heatwave",
        wmo_reference="WMO-No. 1142 / ETCCDI WSDI",
        mgm_category_alignment="Sıcak Hava Dalgası",
        essl_eswd_alignment="Not in core ESWD severe convective schema",
        physical_definition=(
            "Multi-day consecutive period (typically >=3 to >=6 days depending on index) "
            "with daily maximum and/or minimum temperatures above local calendar-day percentiles."
        ),
        primary_variables=(
            "daily_tmax",
            "daily_tmin",
            "temperature_2m",
            "relative_humidity_2m",
        ),
        capability_status=CapabilityStatus.RESEARCH_ONLY,
        scientific_boundary_note=(
            "Fixed absolute thresholds and local percentile definitions must remain separate; "
            "thresholds are not frozen in MET-0."
        ),
    ),
    HazardTaxonomyEntry(
        hazard_type=MeteorologicalHazardType.EXTREME_COLD,
        family=MeteorologicalHazardFamily.THERMAL,
        name_tr="Aşırı Soğuk",
        name_en="Extreme Cold",
        wmo_reference="WMO / ETCCDI TNn, TN10p",
        mgm_category_alignment="Aşırı Soğuk / Düşük Sıcaklık",
        essl_eswd_alignment="Not in core ESWD severe convective schema",
        physical_definition=(
            "Single-day or sub-daily 2 m minimum temperature falling below local lower "
            "climatological percentiles or severe sub-freezing thresholds."
        ),
        primary_variables=("temperature_2m", "daily_tmin", "wind_speed_10m"),
        capability_status=CapabilityStatus.RESEARCH_ONLY,
        scientific_boundary_note=(
            "Reanalysis grid-cell Tmin smooths nocturnal cold-air pooling in Anatolian valleys."
        ),
    ),
    HazardTaxonomyEntry(
        hazard_type=MeteorologicalHazardType.COLD_WAVE,
        family=MeteorologicalHazardFamily.THERMAL,
        name_tr="Soğuk Hava Dalgası",
        name_en="Cold Wave",
        wmo_reference="WMO / ETCCDI CSDI",
        mgm_category_alignment="Soğuk Hava Dalgası",
        essl_eswd_alignment="Not in core ESWD severe convective schema",
        physical_definition=(
            "Prolonged multi-day cold spell with daily minimum temperatures below local "
            "10th percentile (e.g., CSDI >=6 consecutive days) or steep synoptic cooling."
        ),
        primary_variables=(
            "daily_tmin",
            "daily_tmax",
            "temperature_2m",
            "mean_sea_level_pressure",
        ),
        capability_status=CapabilityStatus.RESEARCH_ONLY,
        scientific_boundary_note=(
            "Regional baseline differences between coastal Mediterranean and Eastern Anatolia "
            "prevent a single national absolute threshold."
        ),
    ),
    HazardTaxonomyEntry(
        hazard_type=MeteorologicalHazardType.EXTREME_PRECIPITATION,
        family=MeteorologicalHazardFamily.HYDRO_METEOROLOGICAL,
        name_tr="Aşırı / Şiddetli Yağış",
        name_en="Extreme Precipitation",
        wmo_reference="WMO / ETCCDI Rx1day, Rx5day, R95p, R99p",
        mgm_category_alignment="Şiddetli Yağış / Sağanak (Selden ayrı meteorolojik girdi)",
        essl_eswd_alignment="Heavy Rain",
        physical_definition=(
            "Short-duration (hourly) or multi-day liquid-equivalent precipitation accumulation "
            "exceeding extreme local percentiles or return-level candidates."
        ),
        primary_variables=(
            "precipitation",
            "convective_precipitation",
            "soil_moisture",
        ),
        capability_status=CapabilityStatus.RESEARCH_ONLY,
        scientific_boundary_note=(
            "Extreme precipitation is NOT observed flood water depth or confirmed landslide occurrence."
        ),
    ),
    HazardTaxonomyEntry(
        hazard_type=MeteorologicalHazardType.SEVERE_WIND,
        family=MeteorologicalHazardFamily.WIND_AND_SYNOPTIC,
        name_tr="Şiddetli Rüzgâr",
        name_en="Severe Wind",
        wmo_reference="WMO Beaufort Scale / Gust Thresholds",
        mgm_category_alignment="Kuvvetli Rüzgâr / Fırtına (Lodos, Poyraz, Karayel)",
        essl_eswd_alignment="Severe Wind",
        physical_definition=(
            "Sustained 10 m wind speed or 10 m wind gust exceeding severe thresholds "
            "(e.g., gusts >=25 m/s in ESSL convention or MGM regional wind warning tiers)."
        ),
        primary_variables=(
            "wind_speed_10m",
            "wind_gust_10m",
            "wind_direction_10m",
            "wind_u_10m",
            "wind_v_10m",
        ),
        capability_status=CapabilityStatus.RESEARCH_ONLY,
        scientific_boundary_note=(
            "High modeled wind speed or gust does not confirm structural damage without impact verification."
        ),
    ),
    HazardTaxonomyEntry(
        hazard_type=MeteorologicalHazardType.STORM,
        family=MeteorologicalHazardFamily.WIND_AND_SYNOPTIC,
        name_tr="Fırtına (Sinoptik / Ekstratropikal)",
        name_en="Synoptic / Extratropical Storm",
        wmo_reference="WMO Synoptic Cyclone / Storm Classification",
        mgm_category_alignment="Fırtına",
        essl_eswd_alignment="Severe Wind (synoptic subset)",
        physical_definition=(
            "Organised synoptic-scale cyclonic or frontal disturbance producing widespread "
            "gale-force winds, steep pressure gradients, and associated precipitation."
        ),
        primary_variables=(
            "mean_sea_level_pressure",
            "wind_speed_10m",
            "wind_gust_10m",
            "precipitation",
        ),
        capability_status=CapabilityStatus.RESEARCH_ONLY,
        scientific_boundary_note=(
            "Multi-district storm impact reports from a single cyclone must not be naively "
            "counted as independent physical storms."
        ),
    ),
    HazardTaxonomyEntry(
        hazard_type=MeteorologicalHazardType.SEVERE_CONVECTIVE_STORM,
        family=MeteorologicalHazardFamily.CONVECTIVE,
        name_tr="Şiddetli Konvektif Fırtına",
        name_en="Severe Convective Storm",
        wmo_reference="WMO Severe Local Storms",
        mgm_category_alignment="Gök Gürültülü Sağanak / Konvektif Fırtına",
        essl_eswd_alignment="Severe Convective Storm umbrella",
        physical_definition=(
            "Deep moist convection capable of producing large hail, damaging convective wind gusts, "
            "tornadoes, intense lightning, or localized flash-flood-inducing downpours."
        ),
        primary_variables=(
            "cape",
            "cin",
            "bulk_shear_10m_500hpa_proxy",
            "lifted_index",
            "convective_precipitation",
        ),
        capability_status=CapabilityStatus.NOT_AVAILABLE,
        scientific_boundary_note=(
            "High CAPE or deep-layer shear indicates favourable environment only; "
            "it does NOT prove storm initiation or severe weather occurrence."
        ),
    ),
    HazardTaxonomyEntry(
        hazard_type=MeteorologicalHazardType.TORNADO,
        family=MeteorologicalHazardFamily.CONVECTIVE,
        name_tr="Hortum (Kara)",
        name_en="Tornado",
        wmo_reference="WMO / Fujita & Enhanced Fujita / IF-Scale",
        mgm_category_alignment="Hortum",
        essl_eswd_alignment="Tornado (land)",
        physical_definition=(
            "Violently rotating column of air in contact with the land surface beneath a "
            "cumuliform cloud, confirmed by visual, damage-survey, or Doppler radar evidence."
        ),
        primary_variables=("cape", "cin", "bulk_shear_10m_500hpa_proxy"),
        capability_status=CapabilityStatus.NOT_AVAILABLE,
        scientific_boundary_note=(
            "No national Doppler radar feed or verified national tornado inventory is ingested; "
            "tornado prediction is strictly NOT_AVAILABLE."
        ),
    ),
    HazardTaxonomyEntry(
        hazard_type=MeteorologicalHazardType.WATERSPOUT,
        family=MeteorologicalHazardFamily.CONVECTIVE,
        name_tr="Su Hortumu",
        name_en="Waterspout",
        wmo_reference="WMO Marine Severe Weather",
        mgm_category_alignment="Su Hortumu (Hortum alt sınıfı)",
        essl_eswd_alignment="Tornado (over water / waterspout)",
        physical_definition=(
            "Rotating vortex column over coastal or open water (Aegean, Mediterranean, Black Sea, "
            "Marmara), tornadic or non-tornadic, distinct from land tornado impact classification."
        ),
        primary_variables=("temperature_2m", "cape", "wind_speed_10m"),
        capability_status=CapabilityStatus.NOT_AVAILABLE,
        scientific_boundary_note=(
            "Coastal reporting bias is severe; absence of reports does not imply zero occurrence."
        ),
    ),
    HazardTaxonomyEntry(
        hazard_type=MeteorologicalHazardType.HAIL,
        family=MeteorologicalHazardFamily.CONVECTIVE,
        name_tr="Dolu",
        name_en="Hail",
        wmo_reference="WMO Solid Precipitation / Large Hail (>=2 cm ESSL)",
        mgm_category_alignment="Dolu",
        essl_eswd_alignment="Large Hail (>=2 cm diameter)",
        physical_definition=(
            "Solid ice precipitation formed in deep convective updrafts; severe hail generally "
            "defined at >=2 cm diameter in ESSL/WMO research conventions."
        ),
        primary_variables=(
            "cape",
            "bulk_shear_10m_500hpa_proxy",
            "freezing_level_height",
            "convective_precipitation",
        ),
        capability_status=CapabilityStatus.NOT_AVAILABLE,
        scientific_boundary_note=(
            "Environmental proxies (CAPE, freezing level, shear) do not confirm hailstone diameter "
            "or ground impact without radar/hailpad/observer verification."
        ),
    ),
    HazardTaxonomyEntry(
        hazard_type=MeteorologicalHazardType.LIGHTNING,
        family=MeteorologicalHazardFamily.CONVECTIVE,
        name_tr="Yıldırım / Şimşek",
        name_en="Lightning",
        wmo_reference="WMO Atmospheric Electricity",
        mgm_category_alignment="Yıldırım",
        essl_eswd_alignment="Damaging Lightning",
        physical_definition=(
            "Cloud-to-ground (CG) or intra-cloud (IC) electrical discharges associated with "
            "electrified convective clouds."
        ),
        primary_variables=("cape", "convective_precipitation", "cloud_cover"),
        capability_status=CapabilityStatus.NOT_AVAILABLE,
        scientific_boundary_note=(
            "MGM lightning detection network and EUMETSAT MTG-LI data are not ingested in MET-0; "
            "lightning density capability is NOT_AVAILABLE."
        ),
    ),
    HazardTaxonomyEntry(
        hazard_type=MeteorologicalHazardType.HEAVY_SNOW,
        family=MeteorologicalHazardFamily.WINTER_AND_CRYOSPHERIC,
        name_tr="Yoğun Kar Yağışı",
        name_en="Heavy Snowfall",
        wmo_reference="WMO Solid Precipitation / Snowfall",
        mgm_category_alignment="Yoğun Kar",
        essl_eswd_alignment="Heavy Snowfall",
        physical_definition=(
            "High liquid-equivalent snowfall or rapid snow-depth accumulation over 6–24 h "
            "causing transport, infrastructure, or snow-load hazard."
        ),
        primary_variables=(
            "snowfall",
            "snow_depth",
            "snow_water_equivalent",
            "temperature_2m",
        ),
        capability_status=CapabilityStatus.RESEARCH_ONLY,
        scientific_boundary_note=(
            "Avalanche hazard is a separate future domain; snow accumulation alone does not "
            "constitute an avalanche stability model."
        ),
    ),
    HazardTaxonomyEntry(
        hazard_type=MeteorologicalHazardType.BLIZZARD,
        family=MeteorologicalHazardFamily.WINTER_AND_CRYOSPHERIC,
        name_tr="Tipi / Kar Fırtınası",
        name_en="Blizzard",
        wmo_reference="WMO Blizzard Definition (Snow + Wind + Low Visibility)",
        mgm_category_alignment="Tipi / Kar Fırtınası",
        essl_eswd_alignment="Heavy Snowfall / Severe Wind co-occurrence",
        physical_definition=(
            "Compound winter hazard combining falling or blowing snow, sustained strong winds, "
            "and severely reduced horizontal visibility over an extended duration."
        ),
        primary_variables=(
            "snowfall",
            "snow_depth",
            "wind_speed_10m",
            "wind_gust_10m",
            "visibility",
        ),
        capability_status=CapabilityStatus.RESEARCH_ONLY,
        scientific_boundary_note=(
            "Blizzard classification requires joint snow, wind, and visibility criteria; "
            "snowfall alone must never be labeled a blizzard."
        ),
    ),
    HazardTaxonomyEntry(
        hazard_type=MeteorologicalHazardType.FREEZING_RAIN,
        family=MeteorologicalHazardFamily.WINTER_AND_CRYOSPHERIC,
        name_tr="Dondurucu Yağmur / Buzlanma",
        name_en="Freezing Rain",
        wmo_reference="WMO Icing / Freezing Precipitation",
        mgm_category_alignment="Buzlanma ve Don / Dondurucu Yağış",
        essl_eswd_alignment="Icing / Freezing Rain",
        physical_definition=(
            "Supercooled liquid precipitation falling through a sub-freezing surface layer "
            "beneath an elevated warm melting layer aloft, freezing on contact with surfaces."
        ),
        primary_variables=("temperature_2m", "precipitation", "freezing_level_height"),
        capability_status=CapabilityStatus.NOT_AVAILABLE,
        scientific_boundary_note=(
            "Requires vertical atmospheric temperature profiles (pressure levels) to detect "
            "warm-nose inversions; surface 2 m temperature alone is insufficient."
        ),
    ),
    HazardTaxonomyEntry(
        hazard_type=MeteorologicalHazardType.FROST,
        family=MeteorologicalHazardFamily.WINTER_AND_CRYOSPHERIC,
        name_tr="Don / Zirai Don",
        name_en="Frost / Agricultural Frost",
        wmo_reference="WMO / ETCCDI Frost Days (FD, Tmin < 0 C)",
        mgm_category_alignment="Zirai Don (Hafif / Orta / Kuvvetli)",
        essl_eswd_alignment="Not in core ESWD severe convective schema",
        physical_definition=(
            "Sub-zero 2 m or surface-level temperature events (especially spring/autumn radiative "
            "frosts) affecting agriculture and infrastructure."
        ),
        primary_variables=(
            "daily_tmin",
            "temperature_2m",
            "dew_point_2m",
            "wind_speed_10m",
            "cloud_cover",
        ),
        capability_status=CapabilityStatus.RESEARCH_ONLY,
        scientific_boundary_note=(
            "Micro-scale radiative frost depends strongly on local terrain concavity and soil cover "
            "not resolved by 10–25 km grids."
        ),
    ),
    HazardTaxonomyEntry(
        hazard_type=MeteorologicalHazardType.DUST_STORM,
        family=MeteorologicalHazardFamily.ATMOSPHERIC_PARTICULATE_AND_VISIBILITY,
        name_tr="Toz Fırtınası / Toz Taşınımı",
        name_en="Dust Storm / Mineral Dust Transport",
        wmo_reference="WMO SDS-WAS (Sand and Dust Storm Warning Advisory and Assessment System)",
        mgm_category_alignment="Toz Taşınımı",
        essl_eswd_alignment="Not in core ESWD severe convective schema",
        physical_definition=(
            "Long-range Saharan/Arabian mineral dust advection or local dust deflation raising "
            "mineral dust concentration and reducing visibility."
        ),
        primary_variables=(
            "dust_concentration",
            "aerosol_optical_depth",
            "visibility",
            "wind_speed_10m",
        ),
        capability_status=CapabilityStatus.NOT_AVAILABLE,
        scientific_boundary_note=(
            "Mineral dust transport must not be conflated with general urban anthropogenic "
            "aerosol pollution (total PM2.5/PM10)."
        ),
    ),
    HazardTaxonomyEntry(
        hazard_type=MeteorologicalHazardType.DENSE_FOG,
        family=MeteorologicalHazardFamily.ATMOSPHERIC_PARTICULATE_AND_VISIBILITY,
        name_tr="Yoğun Sis",
        name_en="Dense Fog",
        wmo_reference="WMO Visibility < 1000 m (Dense Fog < 200 m)",
        mgm_category_alignment="Sis / Pus",
        essl_eswd_alignment="Not in core ESWD severe convective schema",
        physical_definition=(
            "Suspended microscopic water droplets near the surface reducing horizontal visibility "
            "below 1 km (and dense fog thresholds below 200 m)."
        ),
        primary_variables=(
            "visibility",
            "relative_humidity_2m",
            "dew_point_2m",
            "temperature_2m",
            "wind_speed_10m",
        ),
        capability_status=CapabilityStatus.NOT_AVAILABLE,
        scientific_boundary_note=(
            "Global reanalysis/NWP visibility parameterizations have high bias in narrow Turkish "
            "straits, coastal basins, and valleys."
        ),
    ),
    HazardTaxonomyEntry(
        hazard_type=MeteorologicalHazardType.UNKNOWN,
        family=MeteorologicalHazardFamily.UNCLASSIFIED,
        name_tr="Sınıflandırılmamış / Bilinmeyen",
        name_en="Unknown / Unclassified Meteorological Event",
        wmo_reference="AFET360 Fail-Closed Fallback",
        mgm_category_alignment="Diğer / Belirtilmemiş",
        essl_eswd_alignment="Unclassified",
        physical_definition=(
            "Fail-closed category for source reports whose physical hazard type cannot be "
            "unambiguously mapped without speculation."
        ),
        primary_variables=(),
        capability_status=CapabilityStatus.ACTIVE_METADATA_ONLY,
        scientific_boundary_note=(
            "Ambiguous reports remain UNKNOWN rather than being coerced into a specific hazard."
        ),
    ),
)


METEOROLOGICAL_CONCEPTS: tuple[MeteorologicalConceptDefinition, ...] = (
    MeteorologicalConceptDefinition(
        concept=MeteorologicalConceptType.STATION_OBSERVATION,
        is_direct_measurement=True,
        is_official_authority_output=False,
        can_substitute_station_observation=True,
        can_prove_physical_impact=False,
        definition="In-situ instrumental measurement at a geolocated meteorological station (e.g., MGM, NOAA ISD/GHCN-D).",
        prohibited_conflations=(
            "REANALYSIS",
            "NUMERICAL_FORECAST",
            "REPORTED_DISASTER_IMPACT",
        ),
    ),
    MeteorologicalConceptDefinition(
        concept=MeteorologicalConceptType.SATELLITE_OBSERVATION,
        is_direct_measurement=True,
        is_official_authority_output=False,
        can_substitute_station_observation=False,
        can_prove_physical_impact=False,
        definition="Remote-sensing radiometric or retrieval product from geostationary/polar satellites (e.g., Meteosat/MTG, GPM IMERG, MODIS).",
        prohibited_conflations=(
            "STATION_OBSERVATION",
            "RADAR_OBSERVATION",
            "REPORTED_DISASTER_IMPACT",
        ),
    ),
    MeteorologicalConceptDefinition(
        concept=MeteorologicalConceptType.RADAR_OBSERVATION,
        is_direct_measurement=True,
        is_official_authority_output=False,
        can_substitute_station_observation=False,
        can_prove_physical_impact=False,
        definition="Ground-based weather radar reflectivity / Doppler velocity observation (currently NOT_AVAILABLE in AFET360).",
        prohibited_conflations=(
            "STATION_OBSERVATION",
            "NUMERICAL_FORECAST",
            "EXTREME_WEATHER_EVENT",
        ),
    ),
    MeteorologicalConceptDefinition(
        concept=MeteorologicalConceptType.REANALYSIS,
        is_direct_measurement=False,
        is_official_authority_output=False,
        can_substitute_station_observation=False,
        can_prove_physical_impact=False,
        definition="Retrospective data-assimilation gridded reconstruction (e.g., ERA5, ERA5-Land); NOT a station measurement and NOT an as-of historical forecast.",
        prohibited_conflations=(
            "STATION_OBSERVATION",
            "NUMERICAL_FORECAST",
            "OFFICIAL_WARNING",
        ),
    ),
    MeteorologicalConceptDefinition(
        concept=MeteorologicalConceptType.CLIMATOLOGY,
        is_direct_measurement=False,
        is_official_authority_output=False,
        can_substitute_station_observation=False,
        can_prove_physical_impact=False,
        definition="Multi-decadal statistical baseline (candidate 1991-2020 WMO normal period) and percentile distributions.",
        prohibited_conflations=(
            "NUMERICAL_FORECAST",
            "EXTREME_WEATHER_EVENT",
            "OFFICIAL_WARNING",
        ),
    ),
    MeteorologicalConceptDefinition(
        concept=MeteorologicalConceptType.NUMERICAL_FORECAST,
        is_direct_measurement=False,
        is_official_authority_output=False,
        can_substitute_station_observation=False,
        can_prove_physical_impact=False,
        definition="Deterministic Numerical Weather Prediction (NWP) output from a specific model run (e.g., IFS, GFS, ICON) with explicit init/valid/lead times.",
        prohibited_conflations=(
            "STATION_OBSERVATION",
            "REANALYSIS",
            "OFFICIAL_WARNING",
        ),
    ),
    MeteorologicalConceptDefinition(
        concept=MeteorologicalConceptType.ENSEMBLE_FORECAST,
        is_direct_measurement=False,
        is_official_authority_output=False,
        can_substitute_station_observation=False,
        can_prove_physical_impact=False,
        definition="Multi-member NWP forecast suite capturing initial-condition and model uncertainty; raw exceedance fraction is not automatically calibrated probability.",
        prohibited_conflations=(
            "OFFICIAL_WARNING",
            "STATION_OBSERVATION",
            "RESEARCH_HAZARD_ASSESSMENT",
        ),
    ),
    MeteorologicalConceptDefinition(
        concept=MeteorologicalConceptType.DERIVED_METEOROLOGICAL_INDEX,
        is_direct_measurement=False,
        is_official_authority_output=False,
        can_substitute_station_observation=False,
        can_prove_physical_impact=False,
        definition="Computed indicator (e.g., ETCCDI indices, Heat Index, CAPE-shear composite, EFI); a physical proxy, not a confirmed hazard impact.",
        prohibited_conflations=(
            "EXTREME_WEATHER_EVENT",
            "REPORTED_DISASTER_IMPACT",
            "OFFICIAL_WARNING",
        ),
    ),
    MeteorologicalConceptDefinition(
        concept=MeteorologicalConceptType.EXTREME_WEATHER_EVENT,
        is_direct_measurement=False,
        is_official_authority_output=False,
        can_substitute_station_observation=False,
        can_prove_physical_impact=False,
        definition="Canonical physical meteorological episode reconciled from observations or verified reports with explicit occurrence window and coverage caveats.",
        prohibited_conflations=(
            "DERIVED_METEOROLOGICAL_INDEX",
            "OFFICIAL_WARNING",
            "NUMERICAL_FORECAST",
        ),
    ),
    MeteorologicalConceptDefinition(
        concept=MeteorologicalConceptType.REPORTED_DISASTER_IMPACT,
        is_direct_measurement=False,
        is_official_authority_output=False,
        can_substitute_station_observation=False,
        can_prove_physical_impact=True,
        definition="Documented human, agricultural, or infrastructure impact reported by authorities or verified databases; subject to reporting bias.",
        prohibited_conflations=(
            "STATION_OBSERVATION",
            "DERIVED_METEOROLOGICAL_INDEX",
            "NUMERICAL_FORECAST",
        ),
    ),
    MeteorologicalConceptDefinition(
        concept=MeteorologicalConceptType.RESEARCH_HAZARD_ASSESSMENT,
        is_direct_measurement=False,
        is_official_authority_output=False,
        can_substitute_station_observation=False,
        can_prove_physical_impact=False,
        definition="Experimental academic hazard probability, anomaly, or return-level estimate carrying explicit model version, uncertainty, and validation gates.",
        prohibited_conflations=(
            "OFFICIAL_WARNING",
            "REPORTED_DISASTER_IMPACT",
            "STATION_OBSERVATION",
        ),
    ),
    MeteorologicalConceptDefinition(
        concept=MeteorologicalConceptType.OFFICIAL_WARNING,
        is_direct_measurement=False,
        is_official_authority_output=True,
        can_substitute_station_observation=False,
        can_prove_physical_impact=False,
        definition="Legally authoritative public weather warning issued exclusively by MGM (MeteoUYARI) or AFAD. AFET360 never fabricates official warnings.",
        prohibited_conflations=(
            "RESEARCH_ADVISORY",
            "RESEARCH_HAZARD_ASSESSMENT",
            "NUMERICAL_FORECAST",
        ),
    ),
    MeteorologicalConceptDefinition(
        concept=MeteorologicalConceptType.RESEARCH_ADVISORY,
        is_direct_measurement=False,
        is_official_authority_output=False,
        can_substitute_station_observation=False,
        can_prove_physical_impact=False,
        definition="Non-operational experimental research notification clearly separated from official warnings and inactive in MET-0.",
        prohibited_conflations=("OFFICIAL_WARNING", "REPORTED_DISASTER_IMPACT"),
    ),
)


CROSS_HAZARD_RELATIONS: tuple[CrossHazardRelationContract, ...] = (
    CrossHazardRelationContract(
        relation_id="met-to-flood-extreme-precip",
        source_meteorological_factor="EXTREME_PRECIPITATION (Rx1day, hourly intensity, multi-day accumulation)",
        target_hazard_domain="FLOOD",
        evidence_class=CrossHazardEvidenceClass.TRIGGER_THRESHOLD_CANDIDATE,
        physical_mechanism="Intense or prolonged rainfall increases surface runoff and river discharge depending on basin saturation and routing.",
        temporal_ordering="meteorological_precipitation_precedes_or_coincides_with_hydrological_peak",
        spatial_scope="Türkiye 81 provinces / HydroBASINS catchment scale (research contract only)",
        source_provenance="AFET360 Flood FL-0..FL-3 + MET-0 shared precipitation contract",
        confidence="MEDIUM_PHYSICAL_PRIOR_NOT_LOCALLY_CALIBRATED",
        scientific_limitation="Precipitation alone cannot be converted directly into flood water depth without hydraulic routing and antecedent soil moisture.",
    ),
    CrossHazardRelationContract(
        relation_id="met-to-landslide-antecedent-rain",
        source_meteorological_factor="Antecedent precipitation (1/3/7/14/30-day windows) + snowmelt",
        target_hazard_domain="LANDSLIDE",
        evidence_class=CrossHazardEvidenceClass.TRIGGER_THRESHOLD_CANDIDATE,
        physical_mechanism="Prolonged rainfall elevates pore-water pressure in susceptible slopes, lowering shear strength.",
        temporal_ordering="antecedent_precipitation_window_precedes_slope_failure",
        spatial_scope="Türkiye national susceptibility & Eastern Black Sea pilot (LS-4 contract)",
        source_provenance="AFET360 Landslide LS-4 + MET-0 shared precipitation contract",
        confidence="MEDIUM_PHYSICAL_PRIOR_NOT_LOCALLY_CALIBRATED",
        scientific_limitation="Rainfall intensity-duration thresholds require local lithology, slope geometry, and verified event dates; not deterministic failure probability.",
    ),
    CrossHazardRelationContract(
        relation_id="met-to-wildfire-heat-dryness",
        source_meteorological_factor="EXTREME_HEAT / HEATWAVE + low relative humidity + high VPD",
        target_hazard_domain="WILDFIRE",
        evidence_class=CrossHazardEvidenceClass.PHYSICAL_COUPLING_HYPOTHESIS,
        physical_mechanism="Sustained heat and atmospheric dryness reduce dead and live fuel moisture content, elevating fire weather danger.",
        temporal_ordering="multi_day_heat_and_dryness_precedes_elevated_fire_danger",
        spatial_scope="Muğla pilot (Phase 4A) & future Türkiye expansion",
        source_provenance="AFET360 Wildfire Phase 4A + MET-0 thermal/moisture contract",
        confidence="HIGH_PHYSICAL_MECHANISM_NON_DETERMINISTIC_IGNITION",
        scientific_limitation="High fire weather danger does not guarantee ignition; human/lightning ignition sources and fuel continuity remain separate factors.",
    ),
    CrossHazardRelationContract(
        relation_id="met-to-wildfire-wind-spread",
        source_meteorological_factor="SEVERE_WIND / wind gusts + low relative humidity",
        target_hazard_domain="WILDFIRE",
        evidence_class=CrossHazardEvidenceClass.PHYSICAL_COUPLING_HYPOTHESIS,
        physical_mechanism="Strong surface winds accelerate flame-front oxygen supply, spotting distance, and rate of spread.",
        temporal_ordering="concurrent_wind_and_active_fire_propagation",
        spatial_scope="Muğla pilot (Phase 4A/5) & future Türkiye expansion",
        source_provenance="AFET360 Wildfire Phase 4A/5 + MET-0 wind contract",
        confidence="HIGH_PHYSICAL_MECHANISM_CONDITIONAL_ON_ACTIVE_FIRE",
        scientific_limitation="Wind speed alone does not imply wildfire occurrence or burned area without active ignition and fuel/terrain simulation.",
    ),
    CrossHazardRelationContract(
        relation_id="met-to-avalanche-snow-accumulation",
        source_meteorological_factor="HEAVY_SNOW + wind loading + rapid warming",
        target_hazard_domain="AVALANCHE_FUTURE_DOMAIN",
        evidence_class=CrossHazardEvidenceClass.NOT_CAUSALLY_PROVEN,
        physical_mechanism="Rapid snowpack loading and wind-slab formation on steep alpine terrain may destabilize weak snow layers.",
        temporal_ordering="snow_accumulation_and_wind_transport_precedes_slab_instability",
        spatial_scope="Eastern Anatolia / Black Sea alpine zones (future domain)",
        source_provenance="MET-0 future domain interface specification",
        confidence="LOW_WITHOUT_SNOWPACK_STRATIGRAPHY",
        scientific_limitation="Avalanche domain is outside MET-0; snowpack stratigraphy, aspect, and slope angle data are not modeled here.",
    ),
    CrossHazardRelationContract(
        relation_id="met-to-hydro-snowmelt",
        source_meteorological_factor="Snow water equivalent depletion + spring warming / rain-on-snow",
        target_hazard_domain="FLOOD_AND_LANDSLIDE",
        evidence_class=CrossHazardEvidenceClass.PHYSICAL_COUPLING_HYPOTHESIS,
        physical_mechanism="Rapid snowmelt or rain-on-snow releases stored water into catchments and hillslopes.",
        temporal_ordering="warming_and_snowmelt_precedes_runoff_and_pore_pressure_rise",
        spatial_scope="High-elevation basins of Türkiye (future coupled research)",
        source_provenance="MET-0 / Flood / Landslide shared interface",
        confidence="LOW_IN_MET0_NO_SNOWMELT_MODEL_ACTIVE",
        scientific_limitation="Reanalysis SWE has coarse elevation representation in complex Turkish mountain basins.",
    ),
    CrossHazardRelationContract(
        relation_id="met-to-drought-precip-deficit",
        source_meteorological_factor="Persistent precipitation deficit (CDD) + elevated evapotranspiration",
        target_hazard_domain="DROUGHT_FUTURE_DOMAIN",
        evidence_class=CrossHazardEvidenceClass.PHYSICAL_COUPLING_HYPOTHESIS,
        physical_mechanism="Multi-month precipitation deficit and high evaporative demand drive meteorological, agricultural, and hydrological drought.",
        temporal_ordering="multi_month_deficit_precedes_drought_impacts",
        spatial_scope="Türkiye national agricultural and river basins (future domain)",
        source_provenance="MET-0 climatology interface for future Drought domain",
        confidence="MEDIUM_CLIMATOLOGICAL_COUPLING",
        scientific_limitation="Drought is a separate future hazard domain requiring SPI/SPEI and hydrological storage indicators.",
    ),
    CrossHazardRelationContract(
        relation_id="met-to-coastal-flood-wind-pressure",
        source_meteorological_factor="STORM low sea-level pressure + onshore SEVERE_WIND",
        target_hazard_domain="COASTAL_FLOOD_FUTURE_DOMAIN",
        evidence_class=CrossHazardEvidenceClass.NOT_CAUSALLY_PROVEN,
        physical_mechanism="Inverse barometer effect and wind setup can elevate coastal sea levels during intense marine cyclones.",
        temporal_ordering="synoptic_storm_passage_coincides_with_surge_setup",
        spatial_scope="Türkiye coastal zones (Black Sea, Marmara, Aegean, Mediterranean)",
        source_provenance="MET-0 future domain interface specification",
        confidence="LOW_WITHOUT_HYDRODYNAMIC_SURGE_MODEL",
        scientific_limitation="Coastal flood is a separate future domain requiring bathymetry, tide, and wave-surge modeling.",
    ),
)
