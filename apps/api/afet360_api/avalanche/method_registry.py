"""AVALANCHE-0: Scientific Methods & International Standards Registry.

Explicitly documents peer-reviewed methods and enforces that foreign operational
warning thresholds (e.g., EAWS Alpine thresholds) are NEVER adopted as validated
official Turkish thresholds.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class AvalancheMethodDefinition(_StrictModel):
    method_id: str
    display_name: str
    product_class: Literal[
        "STATIC_AVALANCHE_SUSCEPTIBILITY",
        "DYNAMIC_AVALANCHE_HAZARD",
        "OBSERVED_EVENT_DETECTION",
        "AVALANCHE_DYNAMICS_RUNOUT",
        "SCIENTIFIC_FRAMEWORK_REFERENCE",
    ]
    primary_literature: str
    source_url_or_doi: str
    implementation_status: Literal[
        "DESIGN_ONLY_AV0",
        "PLANNED_AV3_AV6",
        "PLANNED_AV4",
        "PLANNED_AV5",
        "PLANNED_AV6",
        "DATA_BLOCKED_NEEDS_STRATIGRAPHY",
    ]
    turkiye_calibration_status: Literal["NOT_CALIBRATED"] = "NOT_CALIBRATED"
    foreign_threshold_prohibited_as_official_tr: Literal[True] = True
    official_warning_allowed: Literal[False] = False
    scientific_scope_and_limits: str


AVALANCHE_METHOD_REGISTRY: tuple[AvalancheMethodDefinition, ...] = (
    AvalancheMethodDefinition(
        method_id="automated_pra_delineation_buhler2018",
        display_name="Automated Potential Release Area (PRA) Delineation (OBIA / Terrain-Forest)",
        product_class="STATIC_AVALANCHE_SUSCEPTIBILITY",
        primary_literature="Buhler et al. (2018), NHESS; Sykes et al. (2022), NHESS",
        source_url_or_doi="https://doi.org/10.5194/nhess-18-3235-2018",
        implementation_status="PLANNED_AV4",
        scientific_scope_and_limits=(
            "Identifies candidate slab release terrain (28-55 deg slope, curvature, roughness, "
            "forest canopy exclusion) from DEM. Static terrain propensity ONLY; not active hazard."
        ),
    ),
    AvalancheMethodDefinition(
        method_id="static_susceptibility_mcda_fr",
        display_name="Static GIS Susceptibility (Frequency Ratio / Transparent Multi-Criteria)",
        product_class="STATIC_AVALANCHE_SUSCEPTIBILITY",
        primary_literature="Varol (2022), CRST; Ozsahin & Kaymaz (2014); Avsin & Caki (2021)",
        source_url_or_doi="https://doi.org/10.1016/j.coldregions.2021.103439",
        implementation_status="PLANNED_AV4",
        scientific_scope_and_limits=(
            "Maps relative static susceptibility across mountain domains; requires out-of-region "
            "spatial validation and must never be presented as calibrated release probability."
        ),
    ),
    AvalancheMethodDefinition(
        method_id="dynamic_meteorological_trigger_screening",
        display_name="Dynamic Meteorological Trigger Screening (HN24/72, Wind, Rapid Warming, RoS)",
        product_class="DYNAMIC_AVALANCHE_HAZARD",
        primary_literature="Schweizer et al. (2003), Rev. Geophys.; McClung & Schaerer (2006)",
        source_url_or_doi="https://doi.org/10.1029/2002RG000123",
        implementation_status="PLANNED_AV5",
        scientific_scope_and_limits=(
            "Evaluates storm loading, wind-transport environment, rapid warming, and rain-on-snow "
            "using MET-7 handoff and hourly ERA5-Land; cannot replace snowpack stratigraphy."
        ),
    ),
    AvalancheMethodDefinition(
        method_id="physics_snowpack_stratigraphy_lehning2002",
        display_name="1D Physics-Based Snowpack Stratigraphy & Stability (SNOWPACK Concept)",
        product_class="DYNAMIC_AVALANCHE_HAZARD",
        primary_literature="Bartelt & Lehning (2002), CRST; Lehning et al. (2002), CRST",
        source_url_or_doi="https://doi.org/10.1016/S0165-232X(02)00074-5",
        implementation_status="DATA_BLOCKED_NEEDS_STRATIGRAPHY",
        scientific_scope_and_limits=(
            "Blocked in AV-0 due to lack of high-altitude hourly radiation/snow-station forcing "
            "and field snow-profile validation in Turkiye."
        ),
    ),
    AvalancheMethodDefinition(
        method_id="dense_flow_runout_voellmy_avaframe_ramms",
        display_name="Avalanche Dynamics & Runout Modeling (Voellmy-Salm / AvaFrame com1DFA / RAMMS)",
        product_class="AVALANCHE_DYNAMICS_RUNOUT",
        primary_literature="Christen et al. (2010), CRST; Aydin et al. (2014), NHESS",
        source_url_or_doi="https://doi.org/10.1016/j.coldregions.2010.04.005",
        implementation_status="PLANNED_AV6",
        scientific_scope_and_limits=(
            "Simulates scenario runout, flow height, and velocity along candidate paths; open-source "
            "AvaFrame (com1DFA) is preferred for reproducible research; friction parameters (mu, xi) "
            "require back-calculation against verified Turkish events (e.g., Uzengili, Yaylaonu, Bahcesaray)."
        ),
    ),
    AvalancheMethodDefinition(
        method_id="sentinel1_sar_wet_snow_and_debris_detection",
        display_name="Sentinel-1 C-Band SAR Wet-Snow & Avalanche Debris Detection",
        product_class="OBSERVED_EVENT_DETECTION",
        primary_literature="Eckerstorfer et al. (2015), TCD; Eckerstorfer et al. (2017), CRST",
        source_url_or_doi="https://doi.org/10.1016/j.coldregions.2017.08.004",
        implementation_status="PLANNED_AV3_AV6",
        scientific_scope_and_limits=(
            "Detects wet snowpack onset and large rough avalanche debris deposits under cloud cover; "
            "strictly limited by 6-12 day revisit, radar shadow/layover in steep valleys, and dry-snow transparency."
        ),
    ),
    AvalancheMethodDefinition(
        method_id="eaws_scientific_reference_framework",
        display_name="EAWS Scientific Standards (Danger Scale, Matrix & 5 Avalanche Problems — Reference Only)",
        product_class="SCIENTIFIC_FRAMEWORK_REFERENCE",
        primary_literature="European Avalanche Warning Services (EAWS) Standards",
        source_url_or_doi="https://www.avalanches.org/standards/avalanche-problems/",
        implementation_status="DESIGN_ONLY_AV0",
        scientific_scope_and_limits=(
            "Used strictly as international scientific taxonomy reference (New Snow, Wind-Drifted Snow, "
            "Persistent Weak Layers, Wet Snow, Gliding Snow). Foreign EAWS danger levels and thresholds "
            "are NEVER used as validated official Turkish warning thresholds."
        ),
    ),
)

AVALANCHE_METHOD_MAP: dict[str, AvalancheMethodDefinition] = {
    m.method_id: m for m in AVALANCHE_METHOD_REGISTRY
}
