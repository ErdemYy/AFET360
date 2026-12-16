"""MET-0 capabilities, national geographic overview, climatology definitions,
forecast status, and model status providers (metadata-only, no fabricated outputs)."""

from typing import Literal

from afet360_api.science.common import Contract, Text

from .contracts import (
    ClimatologyIndexDefinition,
    GridCandidateComparison,
    NationalGeographyOverview,
)
from .source_registry import METEOROLOGY_SOURCES
from .taxonomy import (
    CROSS_HAZARD_RELATIONS,
    METEOROLOGICAL_CONCEPTS,
    METEOROLOGICAL_TAXONOMY,
    CapabilityStatus,
)
from .variable_registry import METEOROLOGY_VARIABLES


class MeteorologyCapabilitiesResponse(Contract):
    module: Literal["meteorology"] = "meteorology"
    phase: Literal["MET-0"] = "MET-0"
    roadmap_alignment: Literal["Phase 8 — Landslide & Weather Intelligence"] = (
        "Phase 8 — Landslide & Weather Intelligence"
    )
    mode: Literal["READ_ONLY_METADATA_FOUNDATION"] = "READ_ONLY_METADATA_FOUNDATION"
    existing_weather_pilot_preserved: Literal[True] = True
    existing_weather_namespace: Literal["/api/v1/weather/*"] = "/api/v1/weather/*"
    national_geographic_scope: Literal["TUR_81_PROVINCES"] = "TUR_81_PROVINCES"
    validated_model_scope: Literal["NONE_MODEL_NOT_TRAINED"] = "NONE_MODEL_NOT_TRAINED"
    automatic_collection_enabled: Literal[False] = False
    operational_research_forecast_active: Literal[False] = False
    official_warning_integration_active: Literal[False] = False
    model_training_status: Literal["MODEL_NOT_TRAINED"] = "MODEL_NOT_TRAINED"
    radar_and_lightning_capability: CapabilityStatus = CapabilityStatus.NOT_AVAILABLE
    tornado_and_hail_prediction_capability: CapabilityStatus = (
        CapabilityStatus.NOT_AVAILABLE
    )
    registered_hazard_types_count: int
    registered_concepts_count: int
    registered_sources_count: int
    registered_variables_count: int
    registered_cross_hazard_relations_count: int
    database_schema_status: Literal["DESIGN_ONLY_NO_MET0_MIGRATION"] = (
        "DESIGN_ONLY_NO_MET0_MIGRATION"
    )


class ForecastStatusResponse(Contract):
    operational_research_forecast_status: Literal["INACTIVE"] = "INACTIVE"
    ensemble_pipeline_status: Literal["NOT_IMPLEMENTED_PLANNED_MET_8"] = (
        "NOT_IMPLEMENTED_PLANNED_MET_8"
    )
    official_warning_integration_status: Literal["INACTIVE"] = "INACTIVE"
    strict_as_of_backtesting_status: Literal[
        "BLOCKED_PENDING_VERIFIED_ARCHIVE_PROVENANCE"
    ] = "BLOCKED_PENDING_VERIFIED_ARCHIVE_PROVENANCE"
    reanalysis_as_historical_forecast_allowed: Literal[False] = False
    live_weather_pilot_reference: Text = (
        "Existing Phase 2B Muğla 3-point Open-Meteo pilot remains separate at /api/v1/weather/* "
        "with as_of_eligible=False."
    )
    candidate_nwp_models: tuple[Text, ...] = (
        "ECMWF IFS / ENS Open Data (pending TLS/mirror verification)",
        "NOAA GFS 0.25 deg (AWS NODD metadata verified)",
        "NOAA GEFS 0.25/0.50 deg (AWS NODD documented)",
        "DWD ICON Global via Open-Meteo (non-commercial pilot only, no run-init timestamp)",
    )


class ModelStatusResponse(Contract):
    model_status: Literal["MODEL_NOT_TRAINED"] = "MODEL_NOT_TRAINED"
    model_ready: Literal[False] = False
    readiness_label: Literal["NOT_MODEL_READY"] = "NOT_MODEL_READY"
    extreme_value_models_fitted: Literal[False] = False
    calibration_completed: Literal[False] = False
    calibrated_probabilities_available: Literal[False] = False
    active_model_artifacts: tuple[Text, ...] = ()
    blocking_prerequisites: tuple[Text, ...] = (
        "MET-1 national geographic & meteorological data infrastructure not executed",
        "MET-2 verified historical severe weather inventory not ingested",
        "MET-3 1991-2020 climatology baseline not computed or user-frozen",
        "Independent Turkish station validation archive (MGM MEVBIS / NOAA GHCN-D+ISD) not assembled",
        "Strict as-of NWP archive provenance not verified for forecast backtesting",
    )


class ClimatologyDefinitionsResponse(Contract):
    candidate_normal_period: Literal["1991-2020"] = "1991-2020"
    wmo_reference: Text = (
        "WMO Guidelines on the Calculation of Climate Normals (WMO-No. 1203)"
    )
    baseline_frozen: Literal[False] = False
    thresholds_frozen: Literal[False] = False
    user_approval_required_before_freeze: Literal[True] = True
    fixed_vs_percentile_policy: str = (
        "Fixed absolute thresholds (e.g., Tmin < 0 C frost days) and local calendar-day "
        "percentile definitions (e.g., TX90p / WSDI) are strictly separated due to Turkiye's "
        "sharp coastal-inland and elevation climate gradients."
    )
    indices: tuple[ClimatologyIndexDefinition, ...]


CLIMATOLOGY_INDICES: tuple[ClimatologyIndexDefinition, ...] = (
    ClimatologyIndexDefinition(
        index_code="TXx",
        name_tr="En Yuksek Gunluk Maksimum Sicaklik",
        name_en="Monthly/Annual Maximum of Daily Maximum Temperature",
        standard_reference="ETCCDI (Zhang et al., 2011, DOI: 10.1002/wcc.147)",
        hazard_family="THERMAL",
        mathematical_definition="max(TX_ij) over all valid days i in month/year j.",
        percentile_baseline_method="Not percentile-based (block maximum).",
        calendar_rule="UTC calendar days; leap days included.",
        missingness_tolerance="ETCCDI rule: <=3 missing days/month or <=15 missing days/year.",
        fixed_vs_percentile="BLOCK_EXTREME",
        unit="degC",
    ),
    ClimatologyIndexDefinition(
        index_code="TNn",
        name_tr="En Dusuk Gunluk Minimum Sicaklik",
        name_en="Monthly/Annual Minimum of Daily Minimum Temperature",
        standard_reference="ETCCDI (Zhang et al., 2011)",
        hazard_family="THERMAL",
        mathematical_definition="min(TN_ij) over all valid days i in month/year j.",
        percentile_baseline_method="Not percentile-based (block minimum).",
        calendar_rule="UTC calendar days; leap days included.",
        missingness_tolerance="<=3 missing days/month or <=15 missing days/year.",
        fixed_vs_percentile="BLOCK_EXTREME",
        unit="degC",
    ),
    ClimatologyIndexDefinition(
        index_code="TX90p",
        name_tr="Sicak Gunler Yuzdesi",
        name_en="Percentage of Days with TX > 90th Percentile",
        standard_reference="ETCCDI (Zhang et al., 2005; 2011)",
        hazard_family="THERMAL",
        mathematical_definition="Percentage of days when daily Tmax > 90th percentile of centered 5-day calendar window over 1991-2020.",
        percentile_baseline_method="Bootstrapped 5-day moving window (Zhang et al., 2005) to eliminate in-base inhomogeneity.",
        calendar_rule="365-day calendar alignment; Feb 29 mapped to Feb 28/Mar 1 window.",
        missingness_tolerance=">=80% valid years per calendar day in baseline; <=10% missing in target period.",
        fixed_vs_percentile="LOCAL_PERCENTILE",
        unit="%",
    ),
    ClimatologyIndexDefinition(
        index_code="TN10p",
        name_tr="Soguk Geceler Yuzdesi",
        name_en="Percentage of Days with TN < 10th Percentile",
        standard_reference="ETCCDI (Zhang et al., 2005; 2011)",
        hazard_family="THERMAL",
        mathematical_definition="Percentage of days when daily Tmin < 10th percentile of centered 5-day calendar window over 1991-2020.",
        percentile_baseline_method="Bootstrapped 5-day moving window over 1991-2020.",
        calendar_rule="365-day calendar alignment.",
        missingness_tolerance=">=80% valid years in baseline; <=10% missing in target period.",
        fixed_vs_percentile="LOCAL_PERCENTILE",
        unit="%",
    ),
    ClimatologyIndexDefinition(
        index_code="WSDI",
        name_tr="Sicak Donem Sure Indeksi",
        name_en="Warm Spell Duration Index",
        standard_reference="ETCCDI (Zhang et al., 2011)",
        hazard_family="THERMAL",
        mathematical_definition="Annual count of days with at least 6 consecutive days when TX > 90th percentile (1991-2020).",
        percentile_baseline_method="Bootstrapped 5-day calendar window 90th percentile (1991-2020).",
        calendar_rule="Consecutive UTC calendar days; spells crossing year boundary handled per ETCCDI convention.",
        missingness_tolerance="<=15 missing days/year; missing day breaks consecutive streak unless documented.",
        fixed_vs_percentile="LOCAL_PERCENTILE",
        unit="days",
    ),
    ClimatologyIndexDefinition(
        index_code="CSDI",
        name_tr="Soguk Donem Sure Indeksi",
        name_en="Cold Spell Duration Index",
        standard_reference="ETCCDI (Zhang et al., 2011)",
        hazard_family="THERMAL",
        mathematical_definition="Annual count of days with at least 6 consecutive days when TN < 10th percentile (1991-2020).",
        percentile_baseline_method="Bootstrapped 5-day calendar window 10th percentile (1991-2020).",
        calendar_rule="Consecutive UTC calendar days.",
        missingness_tolerance="<=15 missing days/year.",
        fixed_vs_percentile="LOCAL_PERCENTILE",
        unit="days",
    ),
    ClimatologyIndexDefinition(
        index_code="Rx1day",
        name_tr="Maksimum 1 Gunluk Yagis",
        name_en="Maximum 1-Day Precipitation Amount",
        standard_reference="ETCCDI (Zhang et al., 2011)",
        hazard_family="HYDRO_METEOROLOGICAL",
        mathematical_definition="max(RR_ij) where RR_ij is daily liquid-equivalent precipitation in period j.",
        percentile_baseline_method="Block maximum (feeds GEV extreme value analysis).",
        calendar_rule="UTC 00:00-24:00 daily total (note synoptic 06-06 UTC offset when comparing stations).",
        missingness_tolerance="<=3 missing days/month or <=15 missing days/year.",
        fixed_vs_percentile="BLOCK_EXTREME",
        unit="mm",
    ),
    ClimatologyIndexDefinition(
        index_code="Rx5day",
        name_tr="Maksimum 5 Gunluk Ardisik Yagis",
        name_en="Maximum Consecutive 5-Day Precipitation Amount",
        standard_reference="ETCCDI (Zhang et al., 2011)",
        hazard_family="HYDRO_METEOROLOGICAL",
        mathematical_definition="max(RR_5day) over rolling 5-day precipitation sums in period j.",
        percentile_baseline_method="Block maximum (multi-day saturation indicator for flood/landslide coupling).",
        calendar_rule="Rolling 5 consecutive UTC days.",
        missingness_tolerance="Any missing day invalidates the overlapping 5-day window.",
        fixed_vs_percentile="BLOCK_EXTREME",
        unit="mm",
    ),
    ClimatologyIndexDefinition(
        index_code="R95p",
        name_tr="Cok Yagisli Gunler Toplami (>95. Yuzdelik)",
        name_en="Very Wet Days Precipitation Total",
        standard_reference="ETCCDI (Zhang et al., 2011)",
        hazard_family="HYDRO_METEOROLOGICAL",
        mathematical_definition="Annual sum of daily precipitation on wet days (RR >= 1.0 mm) exceeding 95th percentile of 1991-2020 wet days.",
        percentile_baseline_method="Empirical 95th percentile of wet days (RR >= 1.0 mm) over 1991-2020.",
        calendar_rule="Annual UTC calendar.",
        missingness_tolerance="<=15 missing days/year; >=80% baseline coverage.",
        fixed_vs_percentile="LOCAL_PERCENTILE",
        unit="mm",
    ),
    ClimatologyIndexDefinition(
        index_code="R99p",
        name_tr="Asiri Yagisli Gunler Toplami (>99. Yuzdelik)",
        name_en="Extremely Wet Days Precipitation Total",
        standard_reference="ETCCDI (Zhang et al., 2011)",
        hazard_family="HYDRO_METEOROLOGICAL",
        mathematical_definition="Annual sum of daily precipitation on wet days (RR >= 1.0 mm) exceeding 99th percentile of 1991-2020 wet days.",
        percentile_baseline_method="Empirical 99th percentile of wet days (RR >= 1.0 mm) over 1991-2020.",
        calendar_rule="Annual UTC calendar.",
        missingness_tolerance="<=15 missing days/year; >=80% baseline coverage.",
        fixed_vs_percentile="LOCAL_PERCENTILE",
        unit="mm",
    ),
    ClimatologyIndexDefinition(
        index_code="CDD",
        name_tr="Ardisik Kurak Gunler",
        name_en="Consecutive Dry Days",
        standard_reference="ETCCDI (Zhang et al., 2011)",
        hazard_family="HYDRO_METEOROLOGICAL",
        mathematical_definition="Maximum number of consecutive days with daily precipitation RR < 1.0 mm.",
        percentile_baseline_method="Fixed wet-day threshold (1.0 mm/day).",
        calendar_rule="Annual UTC calendar (cross-year spells documented).",
        missingness_tolerance="<=15 missing days/year; missing day breaks spell.",
        fixed_vs_percentile="DURATION_COUNT",
        unit="days",
    ),
    ClimatologyIndexDefinition(
        index_code="CWD",
        name_tr="Ardisik Yagisli Gunler",
        name_en="Consecutive Wet Days",
        standard_reference="ETCCDI (Zhang et al., 2011)",
        hazard_family="HYDRO_METEOROLOGICAL",
        mathematical_definition="Maximum number of consecutive days with daily precipitation RR >= 1.0 mm.",
        percentile_baseline_method="Fixed wet-day threshold (1.0 mm/day).",
        calendar_rule="Annual UTC calendar.",
        missingness_tolerance="<=15 missing days/year; missing day breaks spell.",
        fixed_vs_percentile="DURATION_COUNT",
        unit="days",
    ),
    ClimatologyIndexDefinition(
        index_code="FD",
        name_tr="Donlu Gunler",
        name_en="Frost Days",
        standard_reference="ETCCDI (Zhang et al., 2011; Erlat & Turkes, 2012)",
        hazard_family="WINTER_AND_CRYOSPHERIC",
        mathematical_definition="Annual count of days when daily minimum temperature TN < 0 degC.",
        percentile_baseline_method="Fixed absolute physical freezing threshold (0 degC).",
        calendar_rule="Annual UTC calendar (and spring agricultural season subset).",
        missingness_tolerance="<=15 missing days/year.",
        fixed_vs_percentile="FIXED_THRESHOLD",
        unit="days",
    ),
    ClimatologyIndexDefinition(
        index_code="ID",
        name_tr="Buzlu Gunler",
        name_en="Icing Days",
        standard_reference="ETCCDI (Zhang et al., 2011)",
        hazard_family="WINTER_AND_CRYOSPHERIC",
        mathematical_definition="Annual count of days when daily maximum temperature TX < 0 degC.",
        percentile_baseline_method="Fixed absolute threshold (0 degC).",
        calendar_rule="Annual UTC calendar.",
        missingness_tolerance="<=15 missing days/year.",
        fixed_vs_percentile="FIXED_THRESHOLD",
        unit="days",
    ),
    ClimatologyIndexDefinition(
        index_code="TR",
        name_tr="Tropikal Geceler",
        name_en="Tropical Nights",
        standard_reference="ETCCDI (Zhang et al., 2011)",
        hazard_family="THERMAL",
        mathematical_definition="Annual count of days when daily minimum temperature TN > 20 degC.",
        percentile_baseline_method="Fixed absolute threshold (20 degC); complements local TN90p.",
        calendar_rule="Annual UTC calendar.",
        missingness_tolerance="<=15 missing days/year.",
        fixed_vs_percentile="FIXED_THRESHOLD",
        unit="days",
    ),
    ClimatologyIndexDefinition(
        index_code="WIND_GUST_EXCEEDANCE",
        name_tr="Ruzgar Hamlesi Eşik Asimi",
        name_en="Daily Maximum Wind Gust Exceedance Count",
        standard_reference="WMO / ESSL Severe Wind Research Convention",
        hazard_family="WIND_AND_SYNOPTIC",
        mathematical_definition="Count of days when daily max 10 m wind gust exceeds candidate threshold (e.g., 17.2 m/s gale, 25 m/s severe, or local 98th percentile).",
        percentile_baseline_method="Both fixed Beaufort/ESSL tiers and local 1991-2020 98th percentile tracked separately.",
        calendar_rule="Annual/seasonal UTC calendar.",
        missingness_tolerance="<=15 missing days/year; note parameterized model gusts underestimate localized convective gusts.",
        fixed_vs_percentile="LOCAL_PERCENTILE",
        unit="days",
    ),
)


GRID_CANDIDATES: tuple[GridCandidateComparison, ...] = (
    GridCandidateComparison(
        candidate_id="native_era5_025deg",
        name="Native ERA5 / GFS / IFS 0.25 deg Grid",
        nominal_resolution="0.25 deg x 0.25 deg (~27.8 km x 21.3 km at 40N)",
        estimated_turkey_cells=1350,
        native_physical_support=True,
        primary_use_case="Primary national climatology (1991-2020), synoptic storm analysis, and NWP verification without artificial downscaling.",
        scientific_limitations="Smooths steep Black Sea/Taurus orography and narrow coastal microclimates.",
    ),
    GridCandidateComparison(
        candidate_id="native_era5_land_01deg",
        name="Native ERA5-Land 0.1 deg Grid",
        nominal_resolution="0.1 deg x 0.1 deg (~11.1 km x 8.5 km at 40N)",
        estimated_turkey_cells=8400,
        native_physical_support=True,
        primary_use_case="Land-surface thermal, snow, soil moisture, and precipitation research over Turkiye land area.",
        scientific_limitations="Land-only (no marine/waterspout cells); no CAPE/gust/MSLP; higher storage volume.",
    ),
    GridCandidateComparison(
        candidate_id="research_grid_25km",
        name="25 km Equal-Area National Research Grid (LAEA / Metric)",
        nominal_resolution="25 km x 25 km (625 km2/cell)",
        estimated_turkey_cells=1255,
        native_physical_support=False,
        primary_use_case="Equal-area national aggregation closely matching native ERA5/GFS information content.",
        scientific_limitations="Requires conservative remapping from native lat/lon grids; does not add physical resolution.",
    ),
    GridCandidateComparison(
        candidate_id="research_grid_10km",
        name="10 km National Research Grid (Cross-Hazard Interface)",
        nominal_resolution="10 km x 10 km (100 km2/cell)",
        estimated_turkey_cells=7835,
        native_physical_support=False,
        primary_use_case="Aligned with ERA5-Land (~9-11 km) and GPM IMERG (~10 km) for cross-hazard flood/landslide/wildfire interfaces.",
        scientific_limitations="Resampling 0.25 deg ERA5/GFS onto 10 km does NOT create new physical measurements.",
    ),
    GridCandidateComparison(
        candidate_id="regional_grid_5km",
        name="5 km Regional High-Orography Research Grid",
        nominal_resolution="5 km x 5 km (25 km2/cell)",
        estimated_turkey_cells=31340,
        native_physical_support=False,
        primary_use_case="Targeted regional case studies only when paired with DEM/station or convection-permitting inputs.",
        scientific_limitations="High storage/compute cost; unjustified for raw 0.25 deg reanalysis without downscaling validation.",
    ),
    GridCandidateComparison(
        candidate_id="administrative_summaries",
        name="Provincial / District Administrative Summaries (81 Provinces)",
        nominal_resolution="81 provinces / 973 districts",
        estimated_turkey_cells=81,
        native_physical_support=False,
        primary_use_case="Institutional reporting comparison (MGM/AFAD) and user-facing regional dashboards.",
        scientific_limitations="Areal averaging masks extreme sub-provincial elevation and coastal-inland gradients (e.g., Antalya coast vs Taurus peaks).",
    ),
    GridCandidateComparison(
        candidate_id="station_observations",
        name="In-Situ Station Observation Points (MGM / NOAA ISD & GHCN-D)",
        nominal_resolution="Point measurements (irregular network)",
        estimated_turkey_cells=None,
        native_physical_support=True,
        primary_use_case="Mandatory independent ground truth for reanalysis bias assessment and NWP forecast verification.",
        scientific_limitations="Open NOAA subset is sparse; full MGM AWS archive requires formal MEVBIS acquisition.",
    ),
)


def get_meteorology_capabilities() -> MeteorologyCapabilitiesResponse:
    return MeteorologyCapabilitiesResponse(
        registered_hazard_types_count=len(METEOROLOGICAL_TAXONOMY),
        registered_concepts_count=len(METEOROLOGICAL_CONCEPTS),
        registered_sources_count=len(METEOROLOGY_SOURCES),
        registered_variables_count=len(METEOROLOGY_VARIABLES),
        registered_cross_hazard_relations_count=len(CROSS_HAZARD_RELATIONS),
    )


def get_geography_overview() -> NationalGeographyOverview:
    return NationalGeographyOverview(
        climate_regions_preserved=(
            "Black Sea (temperate humid / intense orographic precipitation)",
            "Marmara (transitional Mediterranean-Black Sea / wind corridors)",
            "Aegean (Mediterranean coastal / inland graben thermal regimes)",
            "Mediterranean (hot dry summer / coastal convective & waterspout corridor)",
            "Central Anatolia (semi-arid continental plateau / radiative frost & convective hail)",
            "Eastern Anatolia (high-elevation continental / severe cold, heavy snow, blizzards)",
            "Southeastern Anatolia (semi-arid steppe / extreme heat >45-50 C & mineral dust transport)",
        ),
        orographic_and_coastal_considerations=(
            "Turkiye spans sea level to >5,000 m elevation with sharp Pontic (Kuzey Anadolu) "
            "and Taurus (Toros) coastal mountain barriers. Resampling coarse 0.25 deg reanalysis "
            "to finer grids does not create new physical measurements; elevation lapse-rate "
            "effects and coastal-inland contrasts must remain explicit in all research products."
        ),
        grid_candidates=GRID_CANDIDATES,
    )


def get_climatology_definitions() -> ClimatologyDefinitionsResponse:
    return ClimatologyDefinitionsResponse(indices=CLIMATOLOGY_INDICES)


def get_forecast_status() -> ForecastStatusResponse:
    return ForecastStatusResponse()


def get_model_status() -> ModelStatusResponse:
    return ModelStatusResponse()
