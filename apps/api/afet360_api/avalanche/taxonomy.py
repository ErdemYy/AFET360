"""AVALANCHE-0: 17-Concept Scientific Taxonomy & Cross-Hazard Handoff Registry.

Explicitly models all 17 scientific avalanche domains separately and registers
read-only reuse / handoff contracts with Meteorology (MET-1/MET-7), Drought (DROUGHT-6R),
Landslide (LS-3 / Phase 3C), Earthquake, and Flood modules with ZERO runtime changes
to other modules.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class AvalancheConceptDefinition(_StrictModel):
    concept_id: str
    display_name_en: str
    display_name_tr: str
    domain_group: Literal[
        "TERRAIN_AND_RELEASE",
        "SNOWPACK_STATE",
        "METEOROLOGICAL_FORCING",
        "DYNAMICS_AND_EVENTS",
        "EXPOSURE_AND_HAZARD",
    ]
    physical_definition: str
    cannot_directly_prove: tuple[str, ...]
    primary_phase: str


AVALANCHE_TAXONOMY_REGISTRY: tuple[AvalancheConceptDefinition, ...] = (
    AvalancheConceptDefinition(
        concept_id="avalanche_release_area",
        display_name_en="Avalanche Release Area (Potential Release Area / PRA)",
        display_name_tr="Çığ başlangıç alanı",
        domain_group="TERRAIN_AND_RELEASE",
        physical_definition=(
            "Topographically and land-cover delineated slope zone (typically 28-55 deg, "
            "open or sparsely forested) where slab or loose-snow failure can initiate."
        ),
        cannot_directly_prove=(
            "active_avalanche_release",
            "snowpack_instability",
            "runout_extent",
        ),
        primary_phase="AV-4",
    ),
    AvalancheConceptDefinition(
        concept_id="snow_cover",
        display_name_en="Snow Cover Extent & Fractional Snow Cover",
        display_name_tr="Kar örtüsü",
        domain_group="SNOWPACK_STATE",
        physical_definition=(
            "Binary presence or fractional area covered by snow observed via optical/SAR "
            "satellites (MODIS NDSI, Sentinel-2) or land-surface models."
        ),
        cannot_directly_prove=(
            "snow_depth",
            "snow_water_equivalent",
            "snowpack_stability",
        ),
        primary_phase="AV-3",
    ),
    AvalancheConceptDefinition(
        concept_id="snow_water_equivalent",
        display_name_en="Snow Water Equivalent (SWE)",
        display_name_tr="Kar su eşdeğeri",
        domain_group="SNOWPACK_STATE",
        physical_definition=(
            "Liquid water column depth (mm or kg/m2) obtained by completely melting the snowpack; "
            "represents bulk snow mass loading."
        ),
        cannot_directly_prove=(
            "snow_depth_without_density",
            "daily_snowpack_stability_from_monthly_reanalysis",
            "weak_layer_presence",
        ),
        primary_phase="AV-3",
    ),
    AvalancheConceptDefinition(
        concept_id="snow_depth",
        display_name_en="Total Snowpack Depth (HS / SNWD)",
        display_name_tr="Kar derinliği",
        domain_group="SNOWPACK_STATE",
        physical_definition=(
            "Total vertical thickness of snow on the ground at observation time (cm or m), "
            "distinct from new snowfall and SWE."
        ),
        cannot_directly_prove=(
            "new_snow_accumulation_without_density_and_settlement",
            "snow_water_equivalent",
            "internal_snowpack_stratigraphy",
        ),
        primary_phase="AV-3",
    ),
    AvalancheConceptDefinition(
        concept_id="new_snow_accumulation",
        display_name_en="New Snow Accumulation (HN24 / HN48 / HN72)",
        display_name_tr="Yeni kar birikimi",
        domain_group="METEOROLOGICAL_FORCING",
        physical_definition=(
            "Fresh snow depth or water-equivalent mass accumulated over a defined 24h/48h/72h "
            "storm loading interval."
        ),
        cannot_directly_prove=(
            "slab_release_without_slope_and_weak_layer",
            "official_avalanche_warning",
        ),
        primary_phase="AV-5",
    ),
    AvalancheConceptDefinition(
        concept_id="wind_transported_snow",
        display_name_en="Wind-Transported Snow (Drifting & Wind-Slab Environment)",
        display_name_tr="Rüzgârla taşınan kar",
        domain_group="METEOROLOGICAL_FORCING",
        physical_definition=(
            "Redistribution of loose surface snow from windward slopes to leeward deposition "
            "zones by sustained wind and gusts."
        ),
        cannot_directly_prove=(
            "verified_wind_slab_thickness",
            "verified_fracture_plane",
        ),
        primary_phase="AV-5",
    ),
    AvalancheConceptDefinition(
        concept_id="snowpack_stability",
        display_name_en="Snowpack Stratigraphy & Mechanical Stability",
        display_name_tr="Kar tabakası kararlılığı",
        domain_group="SNOWPACK_STATE",
        physical_definition=(
            "Internal layering (slab stiffness, weak layers such as depth hoar / surface hoar / "
            "faceted crystals, melt-freeze crusts) governing fracture initiation and propagation."
        ),
        cannot_directly_prove=(
            "can_be_inferred_from_monthly_swe_alone",
            "can_be_verified_without_profiles_or_physics_model",
        ),
        primary_phase="AV-5 / AV-8",
    ),
    AvalancheConceptDefinition(
        concept_id="temperature_freeze_thaw_cycle",
        display_name_en="Air/Snow Temperature & Freeze-Thaw Cycle",
        display_name_tr="Sıcaklık ve donma–erime döngüsü",
        domain_group="METEOROLOGICAL_FORCING",
        physical_definition=(
            "Thermal regime including rapid warming (e.g., Lodos / Foehn events), diurnal "
            "0 deg C crossings, and temperature gradients driving snow metamorphism."
        ),
        cannot_directly_prove=(
            "wet_snow_release_without_liquid_water_content",
            "exact_subdaily_cycle_count_from_daily_tmax_tmin",
        ),
        primary_phase="AV-5",
    ),
    AvalancheConceptDefinition(
        concept_id="rain_on_snow_interaction",
        display_name_en="Rain-on-Snow (RoS) Interaction",
        display_name_tr="Yağmur-kar etkileşimi",
        domain_group="METEOROLOGICAL_FORCING",
        physical_definition=(
            "Liquid precipitation falling onto an existing snowpack, adding mass load and "
            "percolating liquid water that weakens grain bonds and basal interfaces."
        ),
        cannot_directly_prove=(
            "liquid_phase_without_phase_or_wetbulb_evidence",
            "confirmed_wet_avalanche_event",
        ),
        primary_phase="AV-5",
    ),
    AvalancheConceptDefinition(
        concept_id="terrain_slope",
        display_name_en="Terrain Slope Angle",
        display_name_tr="Arazi eğimi",
        domain_group="TERRAIN_AND_RELEASE",
        physical_definition=(
            "Local surface inclination (degrees) derived from fine-scale DEM (e.g., 30 m GLO-30); "
            "primary geometric control on shear stress and slab release (typically 28-55 deg)."
        ),
        cannot_directly_prove=(
            "avalanche_occurrence_without_snowpack",
            "sub_30m_micro_terrain_convexity",
        ),
        primary_phase="AV-1 / AV-4",
    ),
    AvalancheConceptDefinition(
        concept_id="terrain_aspect",
        display_name_en="Terrain Aspect (Slope Orientation)",
        display_name_tr="Bakı",
        domain_group="TERRAIN_AND_RELEASE",
        physical_definition=(
            "Compass direction (0-360 deg) a slope faces, controlling solar radiation loading, "
            "snow metamorphism, and leeward wind-slab deposition."
        ),
        cannot_directly_prove=(
            "wind_loading_without_local_wind_direction",
            "radiation_balance_without_topographic_shading",
        ),
        primary_phase="AV-1 / AV-4",
    ),
    AvalancheConceptDefinition(
        concept_id="terrain_elevation",
        display_name_en="Terrain Elevation & Hypsometry",
        display_name_tr="Yükseklik",
        domain_group="TERRAIN_AND_RELEASE",
        physical_definition=(
            "Elevation above sea level (m a.s.l.), governing lapse-rate temperature, snowline "
            "altitude, rain-snow partitioning, and seasonal snowpack persistence."
        ),
        cannot_directly_prove=(
            "uniform_snow_depth_across_same_elevation",
            "station_representativeness_for_alpine_ridges",
        ),
        primary_phase="AV-1 / AV-4",
    ),
    AvalancheConceptDefinition(
        concept_id="avalanche_dynamics_runout",
        display_name_en="Avalanche Motion, Track & Runout Zone",
        display_name_tr="Çığ hareketi ve yayılım alanı",
        domain_group="DYNAMICS_AND_EVENTS",
        physical_definition=(
            "Downslope motion from release zone through track to deposition/runout zone, "
            "characterized by flow velocity, flow height, impact pressure, and alpha-beta runout."
        ),
        cannot_directly_prove=(
            "engineering_design_pressure_without_local_calibration",
            "exact_runout_from_static_susceptibility_alone",
        ),
        primary_phase="AV-6",
    ),
    AvalancheConceptDefinition(
        concept_id="historical_avalanche_events",
        display_name_en="Historical Avalanche Event Inventory",
        display_name_tr="Tarihsel çığ olayları",
        domain_group="DYNAMICS_AND_EVENTS",
        physical_definition=(
            "Documented past avalanche occurrences with provenance, temporal precision, "
            "spatial uncertainty, avalanche/trigger type, and verified evidence status."
        ),
        cannot_directly_prove=(
            "absence_of_record_equals_zero_hazard",
            "complete_unbiased_national_catalogue",
        ),
        primary_phase="AV-2",
    ),
    AvalancheConceptDefinition(
        concept_id="human_infrastructure_exposure",
        display_name_en="Human Settlement & Infrastructure Exposure",
        display_name_tr="İnsan ve altyapı maruziyeti",
        domain_group="EXPOSURE_AND_HAZARD",
        physical_definition=(
            "Spatial overlap of rural settlements, buildings, mountain highways/passes (e.g., "
            "Karabet Pass), power lines, and winter recreation zones with potential avalanche paths."
        ),
        cannot_directly_prove=(
            "actual_vulnerability_or_structural_resistance",
            "real_time_occupancy_or_traffic_volume",
        ),
        primary_phase="AV-7",
    ),
    AvalancheConceptDefinition(
        concept_id="avalanche_susceptibility",
        display_name_en="Static Avalanche Susceptibility",
        display_name_tr="Çığ duyarlılığı",
        domain_group="EXPOSURE_AND_HAZARD",
        physical_definition=(
            "Time-invariant spatial classification of where avalanches are physically more "
            "likely to initiate or travel based on terrain, forest cover, and snow climatology."
        ),
        cannot_directly_prove=(
            "current_daily_avalanche_danger",
            "active_avalanche_probability",
            "observed_event_detection",
        ),
        primary_phase="AV-4",
    ),
    AvalancheConceptDefinition(
        concept_id="dynamic_avalanche_hazard",
        display_name_en="Dynamic Avalanche Hazard",
        display_name_tr="Dinamik çığ tehlikesi",
        domain_group="EXPOSURE_AND_HAZARD",
        physical_definition=(
            "Spatiotemporally varying research hazard state integrating static terrain "
            "susceptibility with dynamic snow accumulation, wind, thermal, and stability drivers."
        ),
        cannot_directly_prove=(
            "official_avalanche_warning",
            "operational_public_safety_clearance",
        ),
        primary_phase="AV-5 / AV-8",
    ),
)

AVALANCHE_TAXONOMY_MAP: dict[str, AvalancheConceptDefinition] = {
    c.concept_id: c for c in AVALANCHE_TAXONOMY_REGISTRY
}


class AvalancheCrossHazardHandoff(_StrictModel):
    handoff_id: str
    source_module: str
    target_module: str
    direction: str
    contract_or_asset_ref: str
    runtime_status: Literal[
        "READONLY_REUSE_VERIFIED",
        "PARTIAL_PILOT_REUSE_ONLY",
        "DESIGN_ONLY_NOT_ACTIVE",
    ]
    reused_assets: tuple[str, ...]
    prohibited_uses: tuple[str, ...]
    zero_runtime_change_in_source_module: Literal[True] = True


AVALANCHE_CROSS_HAZARD_HANDOFFS: tuple[AvalancheCrossHazardHandoff, ...] = (
    AvalancheCrossHazardHandoff(
        handoff_id="met7_to_avalanche_winter_features",
        source_module="meteorology",
        target_module="avalanche",
        direction="meteorology(MET-7) -> avalanche",
        contract_or_asset_ref="AvalancheMeteorologicalFeatureHandoff (met7r.avalanche_handoff.v2)",
        runtime_status="READONLY_REUSE_VERIFIED",
        reused_assets=(
            "16-feature meteorological handoff schema (SNWD, wind, T24h change, freeze-thaw, rain-on-snow, snow transport env)",
            "59 Turkiye NOAA GHCN-Daily stations (SNWD in 43/59, SNOW 0/59 -> NULL)",
            "NOAA ISD hourly wind/weather pilot (7 stations, 2023-2024)",
        ),
        prohibited_uses=(
            "Do NOT fabricate SNOW, SWE, or snow density where GHCN reports NULL.",
            "Do NOT equate snow_transport_env_favorable with verified wind slab or fracture plane.",
            "Do NOT treat low-elevation synoptic/airport stations as representative of alpine ridges.",
        ),
    ),
    AvalancheCrossHazardHandoff(
        handoff_id="drought6r_to_avalanche_monthly_swe_context",
        source_module="drought",
        target_module="avalanche",
        direction="drought(DROUGHT-6R) -> avalanche",
        contract_or_asset_ref="ERA5-Land Group D Monthly Snow Archive (1989-2025, 8,258 land cells)",
        runtime_status="READONLY_REUSE_VERIFIED",
        reused_assets=(
            "ERA5-Land monthly sd (SWE), sde (snow depth), rsn (density), sf (snowfall), smlt (snowmelt), snowc",
            "Regional snow-climatology envelope for Eastern Anatolia, Eastern Black Sea, and Taurus screening",
        ),
        prohibited_uses=(
            "STRICTLY PROHIBITED: Monthly SWE/sde (~9 km) CANNOT be used as daily snowpack stability or snow stratigraphy measurement.",
            "Do NOT derive daily HN24 storm loading or weak-layer state from monthly ERA5-Land aggregates.",
        ),
    ),
    AvalancheCrossHazardHandoff(
        handoff_id="landslide_terrain_to_avalanche_dem",
        source_module="landslide_and_terrain",
        target_module="avalanche",
        direction="landslide(LS-3) + terrain(Phase 3C) -> avalanche",
        contract_or_asset_ref="Copernicus DEM GLO-30 Pilot Tiles & Terrain Pipeline",
        runtime_status="PARTIAL_PILOT_REUSE_ONLY",
        reused_assets=(
            "Eastern Black Sea / Rize GLO-30 DEM + WBM tiles (N40E040, N41E040) from LS-3",
            "Mugla GLO-30 DEM + slope/aspect/hillshade COG pipeline from Phase 3C",
        ),
        prohibited_uses=(
            "Do NOT claim national 81-province 30 m DEM coverage from Mugla + Rize pilots alone.",
            "Do NOT duplicate raw GLO-30 tiles already cached locally.",
        ),
    ),
    AvalancheCrossHazardHandoff(
        handoff_id="met1_to_avalanche_national_geography",
        source_module="meteorology",
        target_module="avalanche",
        direction="meteorology(MET-1) -> avalanche",
        contract_or_asset_ref="geoBoundaries ADM1 TUR (81 Provinces) & National Grid Crosswalks",
        runtime_status="READONLY_REUSE_VERIFIED",
        reused_assets=(
            "81-province administrative geometries (780,043.46 km2, SHA-256 verified)",
            "ERA5 0.25 deg (1,467 cells), ERA5-Land 0.10 deg (8,258 valid land cells), provisional 10 km EPSG:3035 crosswalks",
        ),
        prohibited_uses=(
            "Do NOT treat 10 km or 0.10 deg grids as avalanche release-zone spatial resolution.",
            "Do NOT assume uniform avalanche hazard across all 81 provinces.",
        ),
    ),
    AvalancheCrossHazardHandoff(
        handoff_id="earthquake_to_avalanche_seismic_trigger_design",
        source_module="earthquake",
        target_module="avalanche",
        direction="earthquake -> avalanche (future research)",
        contract_or_asset_ref="Seismic Avalanche Triggering Research Handoff (Design Only)",
        runtime_status="DESIGN_ONLY_NOT_ACTIVE",
        reused_assets=(
            "Future linkage between winter seismic shaking (PGA/PGV) and snow-covered steep slopes",
        ),
        prohibited_uses=(
            "Do NOT assert seismic avalanche causation without documented field/SAR co-seismic evidence.",
        ),
    ),
    AvalancheCrossHazardHandoff(
        handoff_id="avalanche_to_flood_snowmelt_damming_design",
        source_module="avalanche",
        target_module="flood",
        direction="avalanche -> flood (future research)",
        contract_or_asset_ref="Avalanche Valley Damming & Snowmelt Runoff Context (Design Only)",
        runtime_status="DESIGN_ONLY_NOT_ACTIVE",
        reused_assets=(
            "Future mountain snow-storage and valley-blocking avalanche deposit context",
        ),
        prohibited_uses=(
            "Do NOT feed unverified avalanche runout polygons into operational flood routing.",
        ),
    ),
)
