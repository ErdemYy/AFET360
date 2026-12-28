"""TSUNAMI-0: Scientific Concept Taxonomy, 8-Class Product Separation & Cross-Hazard Handoffs.

Defines 26 canonical tsunami scientific concepts, 8 strictly non-substitutable product classes,
and 4 read-only cross-hazard handoff contracts (Earthquake, Landslide, Flood, Meteorology)
with zero runtime modifications to other hazard modules.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


TsunamiProductClass = Literal[
    "HISTORICAL_EVENT_AND_OBSERVATION",
    "STATIC_COASTAL_SUSCEPTIBILITY",
    "PHYSICS_BASED_RESEARCH_SCENARIO",
    "REALTIME_EVENT_DETECTION",
    "OBSERVATIONAL_WAVE_CONFIRMATION",
    "CALIBRATED_PROBABILISTIC_FORECAST",
    "OFFICIAL_AUTHORITY_WARNING",
    "EXPOSURE_RESEARCH",
]


class TsunamiConceptDefinition(_StrictModel):
    concept_id: str
    term_en: str
    term_tr: str
    category: Literal[
        "SOURCE_AND_GENESIS",
        "TOPOGRAPHY_AND_BATHYMETRY",
        "WAVE_PROPAGATION_AND_METRICS",
        "INUNDATION_AND_IMPACT",
        "OBSERVATION_AND_SIMULATION",
        "RISK_AND_GOVERNANCE",
    ]
    definition: str
    cannot_directly_prove: tuple[str, ...]
    product_class: TsunamiProductClass


class TsunamiProductSeparationRecord(_StrictModel):
    product_class: TsunamiProductClass
    title_tr: str
    title_en: str
    scientific_meaning: str
    prohibited_substitutions: tuple[str, ...]
    active_in_ts0: Literal[False] = False
    official_warning_allowed: Literal[False] = False


class TsunamiCrossHazardHandoff(_StrictModel):
    handoff_id: str
    source_module: Literal["earthquake", "landslide", "flood", "meteorology"]
    target_module: Literal["tsunami"] = "tsunami"
    access_mode: Literal["READ_ONLY_CONTRACT"] = "READ_ONLY_CONTRACT"
    runtime_modification_to_source: Literal[False] = False
    shared_inputs: tuple[str, ...]
    scientific_boundary: str
    known_data_gaps: tuple[str, ...]
    runtime_status: Literal["CONTRACT_DEFINED_TS0_READONLY"] = (
        "CONTRACT_DEFINED_TS0_READONLY"
    )


TSUNAMI_PRODUCT_SEPARATION_REGISTRY: tuple[TsunamiProductSeparationRecord, ...] = (
    TsunamiProductSeparationRecord(
        product_class="HISTORICAL_EVENT_AND_OBSERVATION",
        title_tr="Tarihsel Olay ve Gözlem",
        title_en="Historical Event and Observation",
        scientific_meaning=(
            "Documented past tsunami occurrences, tide gauge records, and field run-up/inundation "
            "measurements with explicit temporal/spatial precision and provenance."
        ),
        prohibited_substitutions=(
            "Cannot be presented as complete hazard probability or absence-of-record proof of safety.",
            "Earthquake magnitude alone is not a verified historical tsunami observation.",
        ),
    ),
    TsunamiProductSeparationRecord(
        product_class="STATIC_COASTAL_SUSCEPTIBILITY",
        title_tr="Statik Kıyı Duyarlılığı",
        title_en="Static Coastal Susceptibility",
        scientific_meaning=(
            "Time-invariant topographic and bathymetric screening of low-lying coastal geometry "
            "relative to sea level without hydrodynamic wave propagation or event probability."
        ),
        prohibited_substitutions=(
            "Cannot replace hydrodynamic wave propagation, inundation modeling, or official hazard zones.",
            "Does not represent event occurrence probability or arrival time.",
        ),
    ),
    TsunamiProductSeparationRecord(
        product_class="PHYSICS_BASED_RESEARCH_SCENARIO",
        title_tr="Fizik Tabanlı Araştırma Senaryosu",
        title_en="Physics-Based Research Scenario",
        scientific_meaning=(
            "Conditional numerical simulation (e.g., Okada + shallow water equations) under "
            "explicitly assumed fault/landslide source parameters, bathymetry, and friction."
        ),
        prohibited_substitutions=(
            "Cannot be presented as an operational early warning, real-time forecast, or official evacuation map.",
            "Not a calibrated probabilistic hazard curve.",
        ),
    ),
    TsunamiProductSeparationRecord(
        product_class="REALTIME_EVENT_DETECTION",
        title_tr="Gerçek Zamanlı Olay Tespiti",
        title_en="Real-Time Event Detection",
        scientific_meaning=(
            "Automated or analyst-reviewed detection of an already initiated seismic or sea-level "
            "anomaly from live instrument feeds."
        ),
        prohibited_substitutions=(
            "Seismic detection alone does not confirm tsunami wave generation.",
            "Cannot replace sovereign official tsunami bulletins (KOERI/AFAD/NEAMTWS).",
        ),
    ),
    TsunamiProductSeparationRecord(
        product_class="OBSERVATIONAL_WAVE_CONFIRMATION",
        title_tr="Gözlemsel Dalga Doğrulaması",
        title_en="Observational Wave Confirmation",
        scientific_meaning=(
            "Direct instrumental confirmation of a propagating tsunami wave via coastal tide gauges "
            "(TUDES/IOC) or deep-ocean bottom pressure recorders (DART)."
        ),
        prohibited_substitutions=(
            "Single-station tide gauge amplitude does not equal maximum coastal run-up elsewhere.",
            "Absence of a gauge record in an uninstrumented basin does not disprove a tsunami.",
        ),
    ),
    TsunamiProductSeparationRecord(
        product_class="CALIBRATED_PROBABILISTIC_FORECAST",
        title_tr="Kalibre Edilmiş Olasılık Tahmini",
        title_en="Calibrated Probabilistic Forecast",
        scientific_meaning=(
            "Probabilistic Tsunami Hazard Assessment (PTHA) or calibrated exceedance probabilities "
            "verified against independent observations with full epistemic/aleatory uncertainty."
        ),
        prohibited_substitutions=(
            "Unverified scenario ensembles or heuristic indices cannot be labeled calibrated probabilities.",
            "Cannot predict the exact time or location of a future earthquake.",
        ),
    ),
    TsunamiProductSeparationRecord(
        product_class="OFFICIAL_AUTHORITY_WARNING",
        title_tr="Yetkili Kurum Tarafından Yayımlanan Resmî Uyarı",
        title_en="Official Authority Tsunami Warning",
        scientific_meaning=(
            "Sovereign public alert or tsunami bulletin issued exclusively by mandated authorities "
            "(AFAD, KOERI-RETMC / UNESCO IOC NEAMTWS)."
        ),
        prohibited_substitutions=(
            "AFET360 research outputs NEVER substitute for, alter, or impersonate official warnings.",
        ),
    ),
    TsunamiProductSeparationRecord(
        product_class="EXPOSURE_RESEARCH",
        title_tr="Maruziyet Araştırması",
        title_en="Coastal Exposure Research",
        scientific_meaning=(
            "Spatial overlay of population, buildings, roads, and coastal infrastructure against "
            "documented coastal elevation bands or conditional research scenarios."
        ),
        prohibited_substitutions=(
            "Exposure count is NOT structural vulnerability, building damage, casualty prediction, "
            "or economic loss estimation.",
        ),
    ),
)

TSUNAMI_TAXONOMY_REGISTRY: tuple[TsunamiConceptDefinition, ...] = (
    TsunamiConceptDefinition(
        concept_id="tsunami_source",
        term_en="Tsunami source",
        term_tr="Tsunami kaynağı",
        category="SOURCE_AND_GENESIS",
        definition=(
            "Physical geophysical or atmospheric mechanism (submarine earthquake, submarine landslide, "
            "volcanic eruption/collapse, or atmospheric pressure disturbance) capable of displacing "
            "a water column and generating long-period gravity waves."
        ),
        cannot_directly_prove=(
            "Existence of a potential source zone does not prove tsunami occurrence or timing.",
        ),
        product_class="PHYSICS_BASED_RESEARCH_SCENARIO",
    ),
    TsunamiConceptDefinition(
        concept_id="historical_tsunami_event",
        term_en="Historical tsunami event",
        term_tr="Tarihsel tsunami olayı",
        category="OBSERVATION_AND_SIMULATION",
        definition=(
            "Documented past tsunami event supported by instrumental sea-level recordings, field "
            "geological/paleotsunami deposits, or audited historical archives with explicit provenance."
        ),
        cannot_directly_prove=(
            "Catalog completeness across centuries or absence of hazard in unrecorded coastal segments.",
        ),
        product_class="HISTORICAL_EVENT_AND_OBSERVATION",
    ),
    TsunamiConceptDefinition(
        concept_id="submarine_earthquake",
        term_en="Submarine earthquake",
        term_tr="Denizaltı depremi",
        category="SOURCE_AND_GENESIS",
        definition=(
            "Tectonic earthquake whose epicenter or fault rupture lies beneath or intersects a "
            "marine water body."
        ),
        cannot_directly_prove=(
            "Submarine location or high magnitude alone does not prove tsunami generation "
            "(e.g., pure strike-slip or deep ruptures may produce negligible vertical displacement).",
        ),
        product_class="REALTIME_EVENT_DETECTION",
    ),
    TsunamiConceptDefinition(
        concept_id="tsunamigenic_earthquake",
        term_en="Tsunamigenic earthquake",
        term_tr="Tsunamijenik deprem",
        category="SOURCE_AND_GENESIS",
        definition=(
            "Earthquake that generates a measurable tsunami either directly through coseismic "
            "seafloor deformation or indirectly by triggering a submarine slope failure."
        ),
        cannot_directly_prove=(
            "Uniform coastal wave height across all azimuths without bathymetric propagation modeling.",
        ),
        product_class="HISTORICAL_EVENT_AND_OBSERVATION",
    ),
    TsunamiConceptDefinition(
        concept_id="submarine_landslide",
        term_en="Submarine landslide",
        term_tr="Denizaltı heyelanı",
        category="SOURCE_AND_GENESIS",
        definition=(
            "Downslope mass movement of marine sediments or rock on continental slopes, canyon walls, "
            "or basin margins (critical in the Sea of Marmara and Black Sea) capable of generating "
            "localized high-amplitude, shorter-period tsunami waves."
        ),
        cannot_directly_prove=(
            "Submarine landslide tsunamis cannot be parameterized solely by earthquake Okada equations.",
        ),
        product_class="PHYSICS_BASED_RESEARCH_SCENARIO",
    ),
    TsunamiConceptDefinition(
        concept_id="volcanic_tsunami",
        term_en="Volcanic tsunami",
        term_tr="Volkanik tsunami",
        category="SOURCE_AND_GENESIS",
        definition=(
            "Tsunami generated by submarine volcanic eruptions, caldera collapse, pyroclastic flows "
            "entering the sea, or volcanic flank failure (e.g., Hellenic Volcanic Arc / Santorini / Kolumbo "
            "affecting the Aegean and Eastern Mediterranean)."
        ),
        cannot_directly_prove=(
            "Volcanic unrest alone does not establish eruption timing or tsunami generation.",
        ),
        product_class="PHYSICS_BASED_RESEARCH_SCENARIO",
    ),
    TsunamiConceptDefinition(
        concept_id="meteotsunami",
        term_en="Meteotsunami",
        term_tr="Meteotsunami",
        category="SOURCE_AND_GENESIS",
        definition=(
            "Tsunami-like long-period sea-level oscillation generated by rapidly moving atmospheric "
            "pressure disturbances or squall lines amplified via Proudman/Greenspan and harbor resonance."
        ),
        cannot_directly_prove=(
            "Strictly distinct from seismic tsunamis and ordinary wind-driven storm surge; must never "
            "be merged into seismic tsunami catalogs.",
        ),
        product_class="HISTORICAL_EVENT_AND_OBSERVATION",
    ),
    TsunamiConceptDefinition(
        concept_id="initial_sea_surface_displacement",
        term_en="Initial sea surface displacement",
        term_tr="Başlangıç su yüzeyi yer değiştirmesi",
        category="SOURCE_AND_GENESIS",
        definition=(
            "Initial vertical perturbation of the sea surface transferred from coseismic seafloor "
            "deformation (often filtered for water-depth attenuation) or landslide displacement."
        ),
        cannot_directly_prove=(
            "Near-shore wave amplification, shoaling, or inland run-up height.",
        ),
        product_class="PHYSICS_BASED_RESEARCH_SCENARIO",
    ),
    TsunamiConceptDefinition(
        concept_id="bathymetry",
        term_en="Bathymetry",
        term_tr="Batimetri",
        category="TOPOGRAPHY_AND_BATHYMETRY",
        definition=(
            "Measurement and gridded representation of underwater seafloor elevation/depth relative "
            "to an explicitly documented vertical datum."
        ),
        cannot_directly_prove=(
            "Coarse global bathymetry (~15 arc-sec) cannot resolve harbor entrances, breakwaters, "
            "or nearshore coastal inundation dynamics.",
        ),
        product_class="STATIC_COASTAL_SUSCEPTIBILITY",
    ),
    TsunamiConceptDefinition(
        concept_id="coastal_topography",
        term_en="Coastal topography",
        term_tr="Kıyı topografyası",
        category="TOPOGRAPHY_AND_BATHYMETRY",
        definition=(
            "Elevation and surface geometry of the coastal land zone relative to an explicitly "
            "documented vertical datum (orthometric/geoid vs ellipsoidal strictly separated)."
        ),
        cannot_directly_prove=(
            "Global 30 m DSM includes vegetation/buildings and cannot replace bare-earth coastal LiDAR DTM.",
        ),
        product_class="STATIC_COASTAL_SUSCEPTIBILITY",
    ),
    TsunamiConceptDefinition(
        concept_id="wave_propagation",
        term_en="Wave propagation",
        term_tr="Dalga yayılımı",
        category="WAVE_PROPAGATION_AND_METRICS",
        definition=(
            "Spatial and temporal evolution of tsunami wave trains across varying water depths "
            "governed by refraction, shoaling, reflection, diffraction, and dispersion."
        ),
        cannot_directly_prove=(
            "Deep-water linear propagation does not resolve nonlinear coastal breaking or overland flow.",
        ),
        product_class="PHYSICS_BASED_RESEARCH_SCENARIO",
    ),
    TsunamiConceptDefinition(
        concept_id="wave_arrival_time",
        term_en="Wave arrival time",
        term_tr="Dalga ulaşma zamanı",
        category="WAVE_PROPAGATION_AND_METRICS",
        definition=(
            "Elapsed time from source origin to the arrival of the first detectable tsunami wave "
            "front at a coastal point or gauge."
        ),
        cannot_directly_prove=(
            "Simplified bathymetry travel-time approximation is NOT a validated operational arrival "
            "prediction and NOT the time of maximum wave height (later waves are often larger).",
        ),
        product_class="PHYSICS_BASED_RESEARCH_SCENARIO",
    ),
    TsunamiConceptDefinition(
        concept_id="wave_amplitude",
        term_en="Wave amplitude",
        term_tr="Dalga genliği",
        category="WAVE_PROPAGATION_AND_METRICS",
        definition=(
            "Maximum vertical displacement of the sea surface above still water level (crest amplitude) "
            "or below still water level (trough amplitude) at a given point."
        ),
        cannot_directly_prove=(
            "Strictly distinct from trough-to-crest wave height, inland run-up height, and flow depth.",
        ),
        product_class="OBSERVATIONAL_WAVE_CONFIRMATION",
    ),
    TsunamiConceptDefinition(
        concept_id="wave_period",
        term_en="Wave period",
        term_tr="Dalga periyodu",
        category="WAVE_PROPAGATION_AND_METRICS",
        definition=(
            "Time interval between successive tsunami wave crests (typically minutes to tens of minutes "
            "for seismic tsunamis, shorter for submarine landslides)."
        ),
        cannot_directly_prove=(
            "Period alone does not determine coastal resonance without local shelf/harbor geometry.",
        ),
        product_class="OBSERVATIONAL_WAVE_CONFIRMATION",
    ),
    TsunamiConceptDefinition(
        concept_id="maximum_water_elevation",
        term_en="Maximum water elevation",
        term_tr="Maksimum su seviyesi yüksekliği",
        category="WAVE_PROPAGATION_AND_METRICS",
        definition=(
            "Peak water surface elevation reached during a tsunami event relative to a documented "
            "vertical sea-level datum (e.g., MSL or tide level at event time)."
        ),
        cannot_directly_prove=(
            "Not equivalent to local overland inundation depth (which subtracts ground elevation).",
        ),
        product_class="PHYSICS_BASED_RESEARCH_SCENARIO",
    ),
    TsunamiConceptDefinition(
        concept_id="runup_height",
        term_en="Run-up height",
        term_tr="Tırmanma yüksekliği (Run-up)",
        category="INUNDATION_AND_IMPACT",
        definition=(
            "Maximum topographic elevation above the reference sea-level datum reached by water "
            "at the furthest inland point of tsunami penetration."
        ),
        cannot_directly_prove=(
            "Run-up height is NOT offshore wave amplitude and NOT uniform along neighboring coastlines.",
        ),
        product_class="HISTORICAL_EVENT_AND_OBSERVATION",
    ),
    TsunamiConceptDefinition(
        concept_id="inundation_depth",
        term_en="Inundation depth",
        term_tr="Su basma derinliği",
        category="INUNDATION_AND_IMPACT",
        definition=(
            "Vertical thickness of tsunami water column above the local ground surface at a flooded "
            "inland location."
        ),
        cannot_directly_prove=(
            "Inundation depth alone does not determine structural collapse without flow velocity, "
            "debris load, and building engineering fragility.",
        ),
        product_class="PHYSICS_BASED_RESEARCH_SCENARIO",
    ),
    TsunamiConceptDefinition(
        concept_id="inundation_extent",
        term_en="Inundation extent",
        term_tr="Su basma yayılım alanı",
        category="INUNDATION_AND_IMPACT",
        definition=(
            "Horizontal inland distance and spatial polygon flooded by tsunami water from the "
            "reference shoreline."
        ),
        cannot_directly_prove=(
            "Bathtub elevation contours are NOT physically validated hydrodynamic inundation extents.",
        ),
        product_class="PHYSICS_BASED_RESEARCH_SCENARIO",
    ),
    TsunamiConceptDefinition(
        concept_id="flow_velocity",
        term_en="Flow velocity",
        term_tr="Akış hızı",
        category="INUNDATION_AND_IMPACT",
        definition=(
            "Depth-averaged horizontal speed and direction of overland or nearshore tsunami current "
            "(m/s), critical for hydrodynamic drag and scour."
        ),
        cannot_directly_prove=(
            "Requires high-resolution nonlinear hydrodynamic simulation with roughness; cannot be "
            "inferred from static elevation alone.",
        ),
        product_class="PHYSICS_BASED_RESEARCH_SCENARIO",
    ),
    TsunamiConceptDefinition(
        concept_id="coastal_exposure",
        term_en="Coastal exposure",
        term_tr="Kıyı maruziyeti",
        category="RISK_AND_GOVERNANCE",
        definition=(
            "Presence and inventory of people, buildings, roads, ports, and critical infrastructure "
            "located in coastal zones potentially reachable by tsunami waves."
        ),
        cannot_directly_prove=(
            "Exposure count does NOT equal vulnerability, casualty count, or economic damage.",
        ),
        product_class="EXPOSURE_RESEARCH",
    ),
    TsunamiConceptDefinition(
        concept_id="coastal_vulnerability",
        term_en="Coastal vulnerability",
        term_tr="Kıyı kırılganlığı",
        category="RISK_AND_GOVERNANCE",
        definition=(
            "Susceptibility of exposed structures, infrastructure, or populations to physical damage "
            "or harm under given hydrodynamic loading (fragility functions, building materials, warning access)."
        ),
        cannot_directly_prove=(
            "Cannot be assumed from OSM building footprints alone without structural engineering data.",
        ),
        product_class="EXPOSURE_RESEARCH",
    ),
    TsunamiConceptDefinition(
        concept_id="tsunami_hazard",
        term_en="Tsunami hazard",
        term_tr="Tsunami tehlikesi",
        category="RISK_AND_GOVERNANCE",
        definition=(
            "Physical tsunami intensity metrics (wave height, run-up, inundation depth, velocity) "
            "and their conditional or probabilistic exceedance characteristics over a spatial domain."
        ),
        cannot_directly_prove=(
            "Hazard alone is NOT risk (which requires exposure and vulnerability) and NOT an official "
            "statutory hazard zone.",
        ),
        product_class="CALIBRATED_PROBABILISTIC_FORECAST",
    ),
    TsunamiConceptDefinition(
        concept_id="tsunami_risk",
        term_en="Tsunami risk",
        term_tr="Tsunami riski",
        category="RISK_AND_GOVERNANCE",
        definition=(
            "Potential adverse consequences (casualties, structural damage, economic disruption) "
            "arising from the interaction of tsunami hazard, coastal exposure, and vulnerability."
        ),
        cannot_directly_prove=(
            "NOT computed in TSUNAMI-0; requires validated hazard, exposure, and calibrated fragility models.",
        ),
        product_class="CALIBRATED_PROBABILISTIC_FORECAST",
    ),
    TsunamiConceptDefinition(
        concept_id="tide_gauge_observation",
        term_en="Tide gauge observation",
        term_tr="Mareograf (gelgit ölçer) gözlemi",
        category="OBSERVATION_AND_SIMULATION",
        definition=(
            "Time-series measurement of coastal sea level recorded by a fixed tide gauge station "
            "(e.g., TUDES, IOC Sea Level Station Monitoring Facility) relative to station datum."
        ),
        cannot_directly_prove=(
            "Raw sea-level series includes astronomical tide and meteorological surge; de-tiding "
            "and QC are required to isolate tsunami residuals.",
        ),
        product_class="OBSERVATIONAL_WAVE_CONFIRMATION",
    ),
    TsunamiConceptDefinition(
        concept_id="scenario_based_simulation",
        term_en="Scenario-based simulation",
        term_tr="Senaryo tabanlı simülasyon",
        category="OBSERVATION_AND_SIMULATION",
        definition=(
            "Deterministic numerical modeling of a specified hypothetical or historical tsunami source "
            "to study wave propagation and coastal response under explicit boundary assumptions."
        ),
        cannot_directly_prove=(
            "Does not represent the worst-case event, calibrated occurrence probability, or official warning.",
        ),
        product_class="PHYSICS_BASED_RESEARCH_SCENARIO",
    ),
    TsunamiConceptDefinition(
        concept_id="official_tsunami_bulletin",
        term_en="Official tsunami bulletin",
        term_tr="Resmî tsunami bülteni",
        category="RISK_AND_GOVERNANCE",
        definition=(
            "Authoritative operational tsunami information, advisory, watch, or warning message "
            "issued by mandated national/regional centers (KOERI-RETMC, AFAD, UNESCO IOC NEAMTWS)."
        ),
        cannot_directly_prove=(
            "AFET360 NEVER issues official tsunami bulletins; any future ingestion must preserve "
            "sovereign authority, verbatim text, and strict separation from research outputs.",
        ),
        product_class="OFFICIAL_AUTHORITY_WARNING",
    ),
)

TSUNAMI_TAXONOMY_MAP: dict[str, TsunamiConceptDefinition] = {
    c.concept_id: c for c in TSUNAMI_TAXONOMY_REGISTRY
}

TSUNAMI_CROSS_HAZARD_HANDOFFS: tuple[TsunamiCrossHazardHandoff, ...] = (
    TsunamiCrossHazardHandoff(
        handoff_id="earthquake_to_tsunami_readonly",
        source_module="earthquake",
        shared_inputs=(
            "USGS ComCat & AFAD earthquake catalog metadata (event origin UTC, hypocenter, depth, magnitude_type)",
            "Focal mechanism / moment tensor fields (strike, dip, rake, Mw) when available from Global CMT/USGS",
            "Immutable SourceRevision and ProvenanceRecord contracts",
        ),
        scientific_boundary=(
            "Earthquake catalog entries provide candidate seismic source context ONLY; earthquake "
            "magnitude alone NEVER proves tsunami occurrence, and earthquakes without tsunami records "
            "are NEVER treated as verified negative training labels."
        ),
        known_data_gaps=(
            "AFAD bulk catalog redistribution remains subject to institutional terms review.",
            "Historical pre-instrumental earthquakes lack focal mechanism parameters (strike/dip/rake).",
        ),
    ),
    TsunamiCrossHazardHandoff(
        handoff_id="landslide_to_tsunami_readonly",
        source_module="landslide",
        shared_inputs=(
            "Subaerial and coastal slope instability conceptual contracts and provenance patterns",
            "Submarine landslide tsunamigenic research interface specification",
        ),
        scientific_boundary=(
            "Subaerial landslide susceptibility inventories CANNOT be extrapolated underwater; "
            "submarine landslide tsunamigenesis (e.g., Marmara trough canyons, Black Sea shelf) "
            "requires high-resolution multibeam bathymetry and marine geotechnical data."
        ),
        known_data_gaps=(
            "No national open high-resolution multibeam submarine landslide inventory exists in AFET360.",
            "Submarine sediment shear strength and failure volume parameters are currently unavailable.",
        ),
    ),
    TsunamiCrossHazardHandoff(
        handoff_id="flood_to_tsunami_readonly",
        source_module="flood",
        shared_inputs=(
            "Coastal flood and DEM vertical-datum handling contracts",
            "Geometric exposure overlay contracts (population, buildings, roads, critical infrastructure)",
            "Copernicus DEM GLO-30 and OSM/WorldPop read-only reuse patterns",
        ),
        scientific_boundary=(
            "Fluvial/pluvial flood inundation and static coastal bathtub contours are NOT physically "
            "equivalent to transient hydrodynamic tsunami wave run-up and overland flow velocity."
        ),
        known_data_gaps=(
            "Copernicus DEM GLO-30 (30 m DSM) includes canopy/building height bias and is insufficient "
            "for bare-earth local coastal tsunami inundation engineering.",
        ),
    ),
    TsunamiCrossHazardHandoff(
        handoff_id="meteorology_to_tsunami_readonly",
        source_module="meteorology",
        shared_inputs=(
            "Atmospheric surface pressure and wind forcing contracts (ERA5 / NWP metadata)",
            "Meteotsunami research boundary and sea-level anomaly context",
        ),
        scientific_boundary=(
            "Meteorological storm surge and atmospheric meteotsunamis are strictly separated from "
            "seismic/landslide/volcanic tsunamis; storm surge MUST NEVER be classified as a seismic tsunami."
        ),
        known_data_gaps=(
            "Hourly ERA5 (0.25 deg) is too coarse in time and space to resolve high-frequency (minute-scale) "
            "atmospheric pressure jumps that drive meteotsunamis.",
        ),
    ),
)
