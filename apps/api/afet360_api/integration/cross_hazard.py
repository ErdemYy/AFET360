"""Canonical Cross-Hazard Data Contract Registry for AFET360 (INTEGRATION-01).

Every linkage defines source variables, units, temporal/spatial support, provenance,
QC requirements, data latency, uncertainty, and honest model readiness.
Co-occurrence or physical coupling contracts are NEVER presented as causal proof.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class CrossHazardContract:
    link_id: str
    source_hazard: str
    target_hazard: str
    relationship_type: str
    source_variables: tuple[str, ...]
    units: dict[str, str]
    temporal_support: str
    spatial_support: str
    provenance: str
    qc_requirements: str
    data_latency: str
    uncertainty_notes: str
    model_readiness: str
    causal_claim_prohibited: bool = True
    official_warning: bool = False
    forecast_active: bool = False

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["source_variables"] = list(self.source_variables)
        return data


CROSS_HAZARD_CONTRACTS: tuple[CrossHazardContract, ...] = (
    CrossHazardContract(
        link_id="XH-01-MET-TO-FLOOD",
        source_hazard="meteorology",
        target_hazard="flood",
        relationship_type="HYDROMETEOROLOGICAL_FORCING_CONTRACT",
        source_variables=(
            "precipitation_mm",
            "rx1day_mm",
            "rx5day_mm",
            "soil_moisture_top",
        ),
        units={
            "precipitation_mm": "mm",
            "rx1day_mm": "mm/24h",
            "rx5day_mm": "mm/120h",
            "soil_moisture_top": "m3/m3",
        },
        temporal_support="hourly / daily UTC accumulation (no forecast-issue substitution for retrieved_at)",
        spatial_support="Native ERA5 0.25 deg / ERA5-Land 0.10 deg mapped via conservative basin crosswalk (HydroBASINS L6/L8)",
        provenance="meteorology.* (GHCN-Daily / ERA5 / Open-Meteo NWP pilot) -> flood.*",
        qc_requirements="Unit normalization, de-accumulation reset check (00:00 UTC), completeness >= 90%, non-synthetic",
        data_latency="Reanalysis T+5d..T+90d; NWP pilot research-only (as_of_eligible=false)",
        uncertainty_notes="Convective sub-grid rainfall extremes underestimated in 0.25 deg reanalysis; basin routing uncalibrated",
        model_readiness="MODEL_NOT_TRAINED",
    ),
    CrossHazardContract(
        link_id="XH-02-MET-TO-LANDSLIDE",
        source_hazard="meteorology",
        target_hazard="landslide",
        relationship_type="RAINFALL_TRIGGER_CONTRACT",
        source_variables=(
            "precipitation_24h_mm",
            "precipitation_72h_mm",
            "antecedent_rain_14d_mm",
            "freeze_thaw_cycles",
        ),
        units={
            "precipitation_24h_mm": "mm",
            "precipitation_72h_mm": "mm",
            "antecedent_rain_14d_mm": "mm",
            "freeze_thaw_cycles": "count",
        },
        temporal_support="hourly / 24h / 72h / 14d antecedent UTC windows",
        spatial_support="Native meteorological grid intersected with national slope units & Eastern Black Sea pilot AOI",
        provenance="meteorology.* -> landslide.spatiotemporal_triggers",
        qc_requirements="Strict event-time vs antecedent-window separation; no post-event leakage; non-synthetic",
        data_latency="Historical reanalysis only; live automated triggering DISABLED",
        uncertainty_notes="Sparse rain-gauge density in steep topography; I-D thresholds are literature candidates, not nationally calibrated",
        model_readiness="NOT_CALIBRATED",
    ),
    CrossHazardContract(
        link_id="XH-03-MET-TO-WILDFIRE",
        source_hazard="meteorology",
        target_hazard="wildfire",
        relationship_type="FIRE_WEATHER_FORCING_CONTRACT",
        source_variables=(
            "t2m_c",
            "rh2m_pct",
            "wind_speed_10m_ms",
            "precipitation_24h_mm",
            "vpd_kpa",
        ),
        units={
            "t2m_c": "degC",
            "rh2m_pct": "%",
            "wind_speed_10m_ms": "m/s",
            "precipitation_24h_mm": "mm",
            "vpd_kpa": "kPa",
        },
        temporal_support="hourly UTC aligned to 24h/48h/72h research horizons",
        spatial_support="Native ERA5 0.25 deg & ERA5-Land 0.10 deg mapped to Mugla 10 km / 5 km research grids",
        provenance="meteorology.* -> wildfire (isolated Kaggle VIIRS pipeline; separate checkpoint)",
        qc_requirements="Separate ERA5 vs ERA5-Land revisions (1.93 C DEM lapse difference); strict as_of_eligible=false",
        data_latency="Wildfire historical acquisition ongoing in isolated pipeline (WAITING_FOR_VIIRS)",
        uncertainty_notes="High fire-weather danger does not guarantee ignition; VIIRS cloud/swath negative labels pending",
        model_readiness="NOT_MODEL_READY",
    ),
    CrossHazardContract(
        link_id="XH-04-MET-TO-AVALANCHE",
        source_hazard="meteorology",
        target_hazard="avalanche",
        relationship_type="SNOWPACK_AND_STORM_LOADING_CONTRACT",
        source_variables=(
            "snowfall_mm_we",
            "snow_depth_m",
            "t2m_c",
            "wind_speed_10m_ms",
            "wind_dir_deg",
            "rain_on_snow_flag",
        ),
        units={
            "snowfall_mm_we": "mm w.e.",
            "snow_depth_m": "m",
            "t2m_c": "degC",
            "wind_speed_10m_ms": "m/s",
            "wind_dir_deg": "deg",
            "rain_on_snow_flag": "bool",
        },
        temporal_support="daily / 72h storm-loading UTC windows (Nov-Apr winter seasons)",
        spatial_support="ERA5-Land 0.10 deg downscaled reference -> Avalanche Eastern Anatolia pilot AOI (NOT national coverage)",
        provenance="meteorology.* -> avalanche.avalanche_dynamic_triggers",
        qc_requirements="Elevation-band temperature caveat; pilot-only scope disclosure; no synthetic backfill",
        data_latency="Historical reanalysis; operational avalanche bulletin NOT_ACTIVE",
        uncertainty_notes="No operational snowpack stratigraphy profiles (SNOPRO/SNOWPACK uncalibrated); wind-slab drift unresolved at 0.10 deg",
        model_readiness="NOT_CALIBRATED",
    ),
    CrossHazardContract(
        link_id="XH-05-DROUGHT-TO-WILDFIRE",
        source_hazard="drought",
        target_hazard="wildfire",
        relationship_type="FUEL_ARIDITY_PRECONDITIONING_CONTRACT",
        source_variables=("spi_3_v2", "spei_3_v2", "ssmi_v2", "vhi_day_bounded"),
        units={
            "spi_3_v2": "z-score",
            "spei_3_v2": "z-score",
            "ssmi_v2": "z-score",
            "vhi_day_bounded": "0..100",
        },
        temporal_support="monthly (1991-2020 reference, 2021-2025 evaluation); active V2 revisions only",
        spatial_support="Drought 0.10 deg national grid intersected conservatively with wildfire research grid",
        provenance="drought.* (SPI V2, SPEI V2, SSMI V2, VHI V1) -> wildfire (isolated pipeline)",
        qc_requirements="Active V2 revisions strictly enforced; superseded V1 artifacts quarantined; energy-limited VHI caveat preserved",
        data_latency="Monthly retrospective; live seasonal wildfire risk NOT_ACTIVE",
        uncertainty_notes="Drought preconditions live/dead fuel moisture but does not cause ignition; correlation is not causation",
        model_readiness="NOT_MODEL_READY",
    ),
    CrossHazardContract(
        link_id="XH-06-DROUGHT-TO-FLOOD",
        source_hazard="drought",
        target_hazard="flood",
        relationship_type="ANTECEDENT_SOIL_DEFICIT_AND_WHIPLASH_CONTRACT",
        source_variables=("ssmi_v2", "sri_v3", "compound_drought_v2_class"),
        units={
            "ssmi_v2": "z-score",
            "sri_v3": "z-score",
            "compound_drought_v2_class": "category",
        },
        temporal_support="monthly antecedent state paired with subsequent daily/event flood windows",
        spatial_support="Drought 0.10 deg grid & research basin summaries -> Flood HydroBASINS L6/L8",
        provenance="drought.* (SSMI V2, SRI V3, Compound V2) -> flood.*",
        qc_requirements="Active revisions only (SSMI V2, SRI V3, Compound V2); superseded SRI V1/V2 excluded",
        data_latency="Monthly retrospective",
        uncertainty_notes="Hydrophobic crusting / drought-to-flood whiplash requires local infiltration measurements not available nationally",
        model_readiness="MODEL_NOT_TRAINED",
    ),
    CrossHazardContract(
        link_id="XH-07-DROUGHT-TO-LANDSLIDE",
        source_hazard="drought",
        target_hazard="landslide",
        relationship_type="DESICCATION_CRACKING_PRECONDITIONING_CONTRACT",
        source_variables=("ssmi_v2", "spei_6_v2", "compound_drought_v2_class"),
        units={
            "ssmi_v2": "z-score",
            "spei_6_v2": "z-score",
            "compound_drought_v2_class": "category",
        },
        temporal_support="monthly antecedent moisture state prior to intense rainfall windows",
        spatial_support="Drought 0.10 deg grid -> Landslide province / slope-unit research summaries",
        provenance="drought.* -> landslide.*",
        qc_requirements="Active V2 revisions only; non-synthetic; explicit separation from rainfall trigger",
        data_latency="Monthly retrospective",
        uncertainty_notes="Clay desiccation cracking sensitivity depends on local lithology (MTA 1:25k license-blocked)",
        model_readiness="MODEL_NOT_TRAINED",
    ),
    CrossHazardContract(
        link_id="XH-08-EARTHQUAKE-TO-TSUNAMI",
        source_hazard="earthquake",
        target_hazard="tsunami",
        relationship_type="COSEISMIC_SOURCE_COUPLING_CONTRACT",
        source_variables=(
            "mw",
            "hypocenter_depth_km",
            "strike_deg",
            "dip_deg",
            "rake_deg",
            "rupture_length_km",
            "slip_m",
        ),
        units={
            "mw": "Mw",
            "hypocenter_depth_km": "km",
            "strike_deg": "deg",
            "dip_deg": "deg",
            "rake_deg": "deg",
            "rupture_length_km": "km",
            "slip_m": "m",
        },
        temporal_support="event-based UTC origin time (historical catalog & scenario catalog)",
        spatial_support="Offshore/coastal active fault zones (Aegean, Eastern Mediterranean, Marmara, Black Sea) in WGS84",
        provenance="science.* (Earthquake frozen PR #7 catalog/faults) -> tsunami.tsunami_fault_scenarios (Okada/Tanioka-Satake/Kajiura)",
        qc_requirements="Magnitude scale homogenization (Mw); focal mechanism provenance; scenario vs historical separation",
        data_latency="Historical & deterministic scenario research only; live EEW/TEWS DISABLED",
        uncertainty_notes="Submarine fault dip/slip heterogeneity and nonlinear near-shore shoaling cause large runup uncertainty",
        model_readiness="NOT_CALIBRATED",
    ),
    CrossHazardContract(
        link_id="XH-09-EARTHQUAKE-TO-LANDSLIDE",
        source_hazard="earthquake",
        target_hazard="landslide",
        relationship_type="COSEISMIC_SLOPE_SHAKING_CONTRACT",
        source_variables=("pga_g", "pgv_cm_s", "mw", "epicentral_distance_km"),
        units={
            "pga_g": "g",
            "pgv_cm_s": "cm/s",
            "mw": "Mw",
            "epicentral_distance_km": "km",
        },
        temporal_support="event-based UTC origin time + post-seismic weakening window",
        spatial_support="ESHM20 / GMPE ground-motion fields (WGS84) intersected with Landslide 30 m terrain slope units",
        provenance="science.* (Earthquake ESHM20 / catalog) -> landslide.*",
        qc_requirements="Distinguish probabilistic ESHM20 hazard from single-event ShakeMap; no building/site engineering claims",
        data_latency="Static probabilistic / historical event research",
        uncertainty_notes="Vs30 site amplification and pore-water pressure state at rupture time are unmeasured at national scale",
        model_readiness="MODEL_NOT_TRAINED",
    ),
    CrossHazardContract(
        link_id="XH-10-LANDSLIDE-TO-TSUNAMI",
        source_hazard="landslide",
        target_hazard="tsunami",
        relationship_type="SUBMARINE_OR_COASTAL_MASS_FAILURE_HYPOTHESIS",
        source_variables=(
            "slope_failure_volume_m3",
            "coastal_slope_deg",
            "bathymetric_scar_flag",
        ),
        units={
            "slope_failure_volume_m3": "m3",
            "coastal_slope_deg": "deg",
            "bathymetric_scar_flag": "bool",
        },
        temporal_support="scenario / historical case study only",
        spatial_support="Marmara Sea / Black Sea / Eastern Mediterranean steep coastal & submarine slopes",
        provenance="landslide.* + tsunami.tsunami_source_characterization (non-seismic source gate)",
        qc_requirements="Explicitly labeled HYPOTHESIS_RESEARCH_ONLY; high-resolution multibeam bathymetry required",
        data_latency="Static scenario research only",
        uncertainty_notes="Submarine landslide volume, rheology, and coupling efficiency are unconstrained without multibeam sonar",
        model_readiness="NOT_MODEL_READY",
    ),
    CrossHazardContract(
        link_id="XH-11-SNOWMELT-TO-FLOOD",
        source_hazard="avalanche",
        target_hazard="flood",
        relationship_type="SNOW_STORAGE_AND_MELT_RUNOFF_CONTRACT",
        source_variables=(
            "swe_mm",
            "snow_depth_m",
            "snowmelt_mm_day",
            "rain_on_snow_mm",
        ),
        units={
            "swe_mm": "mm w.e.",
            "snow_depth_m": "m",
            "snowmelt_mm_day": "mm/day",
            "rain_on_snow_mm": "mm/day",
        },
        temporal_support="daily / seasonal spring melt (Mar-Jun) UTC",
        spatial_support="Eastern Anatolia & Black Sea mountain basins (ERA5-Land 0.10 deg + Copernicus DEM 30 m elevation bands -> HydroBASINS L6/L8)",
        provenance="avalanche.* + meteorology.* -> flood.*",
        qc_requirements="Separate snow storage estimate from observed gauge discharge; DSİ discharge observations license-gated",
        data_latency="Historical reanalysis only",
        uncertainty_notes="SWE estimates from reanalysis have known bias in complex alpine terrain; reservoir operations unmodeled",
        model_readiness="MODEL_NOT_TRAINED",
    ),
)


def list_cross_hazard_contracts(
    source_hazard: str | None = None,
    target_hazard: str | None = None,
) -> list[dict[str, object]]:
    items = []
    for c in CROSS_HAZARD_CONTRACTS:
        if source_hazard and c.source_hazard != source_hazard:
            continue
        if target_hazard and c.target_hazard != target_hazard:
            continue
        items.append(c.to_dict())
    return items
