"""Scientific landslide taxonomy based on Varnes (1978), Cruden & Varnes (1996),
WP/WLI, and Hungr, Leroueil & Picarelli (2014).

All four dimensions (movement type, material class, activity state, trigger) are
modeled independently. Raw source terminology must be preserved separately, and
UNKNOWN must be used whenever provenance evidence is absent.
"""

from __future__ import annotations

from enum import StrEnum

from ..science.common import Contract


class MovementType(StrEnum):
    FALL = "FALL"
    TOPPLE = "TOPPLE"
    ROTATIONAL_SLIDE = "ROTATIONAL_SLIDE"
    TRANSLATIONAL_SLIDE = "TRANSLATIONAL_SLIDE"
    FLOW = "FLOW"
    DEBRIS_FLOW = "DEBRIS_FLOW"
    LATERAL_SPREAD = "LATERAL_SPREAD"
    COMPLEX = "COMPLEX"
    UNKNOWN = "UNKNOWN"


class MaterialClass(StrEnum):
    ROCK = "ROCK"
    DEBRIS = "DEBRIS"
    EARTH = "EARTH"
    UNKNOWN = "UNKNOWN"


class ActivityState(StrEnum):
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    REACTIVATED = "REACTIVATED"
    DORMANT = "DORMANT"
    STABILIZED = "STABILIZED"
    RELICT = "RELICT"
    UNKNOWN = "UNKNOWN"


class TriggerType(StrEnum):
    RAINFALL = "RAINFALL"
    EARTHQUAKE = "EARTHQUAKE"
    SNOWMELT = "SNOWMELT"
    HUMAN_ACTIVITY = "HUMAN_ACTIVITY"
    EROSION = "EROSION"
    MULTIPLE = "MULTIPLE"
    UNKNOWN = "UNKNOWN"


class TaxonomyTermSpec(Contract):
    code: str
    label_en: str
    label_tr: str
    definition_en: str
    literature_reference: str
    future_submodule_candidate: str | None = None


class LandslideTaxonomyCatalog(Contract):
    taxonomy_version: str = "landslide-taxonomy.v1"
    standard_references: tuple[str, ...] = (
        "Varnes (1978) Slope movement types and processes",
        "Cruden & Varnes (1996) Landslide Types and Processes, TRB Special Report 247 (WP/WLI)",
        "Hungr, Leroueil & Picarelli (2014) The Varnes classification of landslide types, an update, Landslides, DOI:10.1007/s10346-013-0436-y",
    )
    rules: tuple[str, ...] = (
        "Movement type, material class, activity state, and trigger are independent dimensions.",
        "Original raw provider terminology must be preserved verbatim in raw fields.",
        "No movement type, material, activity state, or trigger may be assigned without verifiable provenance evidence; default to UNKNOWN.",
        "Rockfall (FALL) and debris flow (DEBRIS_FLOW) are structured to support dedicated future submodules.",
    )
    movement_types: tuple[TaxonomyTermSpec, ...]
    material_classes: tuple[TaxonomyTermSpec, ...]
    activity_states: tuple[TaxonomyTermSpec, ...]
    trigger_types: tuple[TaxonomyTermSpec, ...]


MOVEMENT_TYPE_SPECS: tuple[TaxonomyTermSpec, ...] = (
    TaxonomyTermSpec(
        code=MovementType.FALL,
        label_en="Fall",
        label_tr="Düşme (Kaya/Moloz Düşmesi)",
        definition_en="Detachment of soil, rock, or debris from a steep slope with descent mostly through the air by falling, bouncing, or rolling.",
        literature_reference="Hungr et al. (2014), DOI:10.1007/s10346-013-0436-y",
        future_submodule_candidate="rockfall_submodule",
    ),
    TaxonomyTermSpec(
        code=MovementType.TOPPLE,
        label_en="Topple",
        label_tr="Devrilme",
        definition_en="Forward rotation of a unit or units about a pivotal point below or low in the unit under gravity and forces exerted by adjacent units or fluids.",
        literature_reference="Hungr et al. (2014), DOI:10.1007/s10346-013-0436-y",
    ),
    TaxonomyTermSpec(
        code=MovementType.ROTATIONAL_SLIDE,
        label_en="Rotational Slide",
        label_tr="Dairesel Kayma",
        definition_en="Sliding on a surface of rupture that is curved concavely upward with rotational movement about an axis parallel to the slope.",
        literature_reference="Cruden & Varnes (1996); Hungr et al. (2014)",
    ),
    TaxonomyTermSpec(
        code=MovementType.TRANSLATIONAL_SLIDE,
        label_en="Translational Slide",
        label_tr="Düzlemsel Kayma",
        definition_en="Downslope sliding of a mass along a roughly planar or gently undulating surface of rupture with little rotational tilting.",
        literature_reference="Cruden & Varnes (1996); Hungr et al. (2014)",
    ),
    TaxonomyTermSpec(
        code=MovementType.FLOW,
        label_en="Flow",
        label_tr="Akma",
        definition_en="Spatially continuous movement in which surfaces of shear are short-lived and closely spaced, resembling a viscous fluid (excluding channelized debris flows modeled separately).",
        literature_reference="Hungr et al. (2014), DOI:10.1007/s10346-013-0436-y",
    ),
    TaxonomyTermSpec(
        code=MovementType.DEBRIS_FLOW,
        label_en="Debris Flow",
        label_tr="Moloz Akması",
        definition_en="Very rapid to extremely rapid surging flow of saturated debris in a steep channel with strong entrainment of material and water.",
        literature_reference="Hungr et al. (2014), DOI:10.1007/s10346-013-0436-y",
        future_submodule_candidate="debris_flow_submodule",
    ),
    TaxonomyTermSpec(
        code=MovementType.LATERAL_SPREAD,
        label_en="Lateral Spread",
        label_tr="Yanal Yayılma",
        definition_en="Extension of a cohesive soil or rock mass combined with general subsidence of fractured mass into softer underlying material.",
        literature_reference="Cruden & Varnes (1996); Hungr et al. (2014)",
    ),
    TaxonomyTermSpec(
        code=MovementType.COMPLEX,
        label_en="Complex",
        label_tr="Karmaşık Hareket",
        definition_en="Combination of two or more principal movement types occurring sequentially or simultaneously within the same slope failure.",
        literature_reference="Cruden & Varnes (1996)",
    ),
    TaxonomyTermSpec(
        code=MovementType.UNKNOWN,
        label_en="Unknown",
        label_tr="Bilinmiyor",
        definition_en="Movement mechanism not documented or unverifiable in the source record.",
        literature_reference="AFET360 Provenance Policy",
    ),
)

MATERIAL_CLASS_SPECS: tuple[TaxonomyTermSpec, ...] = (
    TaxonomyTermSpec(
        code=MaterialClass.ROCK,
        label_en="Rock",
        label_tr="Kaya",
        definition_en="Hard or firm intact or jointed bedrock mass prior to initiation of movement.",
        literature_reference="Hungr et al. (2014)",
    ),
    TaxonomyTermSpec(
        code=MaterialClass.DEBRIS,
        label_en="Debris",
        label_tr="Moloz / Kaba Taneli Zemin",
        definition_en="Unsorted coarse-grained engineering soil containing a significant proportion (typically 20-80%) of particles larger than 2 mm.",
        literature_reference="Cruden & Varnes (1996); Hungr et al. (2014)",
    ),
    TaxonomyTermSpec(
        code=MaterialClass.EARTH,
        label_en="Earth",
        label_tr="Toprak / İnce Taneli Zemin",
        definition_en="Fine-grained cohesive or non-cohesive soil (clay, silt, sand) with at least ~80% of particles smaller than 2 mm.",
        literature_reference="Cruden & Varnes (1996); Hungr et al. (2014)",
    ),
    TaxonomyTermSpec(
        code=MaterialClass.UNKNOWN,
        label_en="Unknown",
        label_tr="Bilinmiyor",
        definition_en="Material composition not specified or unverifiable in the source record.",
        literature_reference="AFET360 Provenance Policy",
    ),
)

ACTIVITY_STATE_SPECS: tuple[TaxonomyTermSpec, ...] = (
    TaxonomyTermSpec(
        code=ActivityState.ACTIVE,
        label_en="Active",
        label_tr="Aktif",
        definition_en="Landslide currently moving at the time of observation.",
        literature_reference="Cruden & Varnes (1996), WP/WLI",
    ),
    TaxonomyTermSpec(
        code=ActivityState.SUSPENDED,
        label_en="Suspended",
        label_tr="Askıda (Mevsimsel Durgun)",
        definition_en="Landslide that has moved within the last annual cycle of seasons but is not moving at the time of observation.",
        literature_reference="Cruden & Varnes (1996), WP/WLI",
    ),
    TaxonomyTermSpec(
        code=ActivityState.REACTIVATED,
        label_en="Reactivated",
        label_tr="Yeniden Aktifleşmiş",
        definition_en="Landslide that is active again after having been inactive.",
        literature_reference="Cruden & Varnes (1996), WP/WLI",
    ),
    TaxonomyTermSpec(
        code=ActivityState.DORMANT,
        label_en="Dormant",
        label_tr="Pasif / Uyuyan",
        definition_en="Inactive landslide whose causes of movement apparently remain and which can be reactivated.",
        literature_reference="Cruden & Varnes (1996), WP/WLI",
    ),
    TaxonomyTermSpec(
        code=ActivityState.STABILIZED,
        label_en="Stabilized",
        label_tr="Stabilize Edilmiş",
        definition_en="Inactive landslide protected from its original causes of movement by remedial engineering or natural stabilization.",
        literature_reference="Cruden & Varnes (1996), WP/WLI",
    ),
    TaxonomyTermSpec(
        code=ActivityState.RELICT,
        label_en="Relict",
        label_tr="Relikt / Fosil",
        definition_en="Inactive landslide developed under climatic or geomorphological conditions considerably different from those at present.",
        literature_reference="Cruden & Varnes (1996), WP/WLI",
    ),
    TaxonomyTermSpec(
        code=ActivityState.UNKNOWN,
        label_en="Unknown",
        label_tr="Bilinmiyor",
        definition_en="Activity state not documented or unverifiable from source evidence.",
        literature_reference="AFET360 Provenance Policy",
    ),
)

TRIGGER_TYPE_SPECS: tuple[TaxonomyTermSpec, ...] = (
    TaxonomyTermSpec(
        code=TriggerType.RAINFALL,
        label_en="Rainfall",
        label_tr="Yağış",
        definition_en="Intense or prolonged precipitation increasing pore-water pressure or reducing matric suction.",
        literature_reference="Guzzetti et al. (2008), DOI:10.1007/s10346-007-0112-1",
    ),
    TaxonomyTermSpec(
        code=TriggerType.EARTHQUAKE,
        label_en="Earthquake",
        label_tr="Deprem (Sismik Sarsıntı)",
        definition_en="Coseismic ground shaking inducing inertial loading or liquefaction.",
        literature_reference="Jibson (2011), DOI:10.1016/j.enggeo.2010.09.017",
    ),
    TaxonomyTermSpec(
        code=TriggerType.SNOWMELT,
        label_en="Snowmelt",
        label_tr="Kar Erimesi",
        definition_en="Rapid snowpack melting supplying sustained infiltration and groundwater recharge.",
        literature_reference="Guzzetti et al. (2008); Turkish mountain hydro-geomorphology",
    ),
    TaxonomyTermSpec(
        code=TriggerType.HUMAN_ACTIVITY,
        label_en="Human Activity",
        label_tr="İnsan Etkisi (Yol/Kazı/Dolgu)",
        definition_en="Slope undercutting, road construction, excavation, quarrying, surcharge loading, or drainage alteration.",
        literature_reference="Tanyaş et al. (2022), DOI:10.1007/s11069-021-05199-2",
    ),
    TaxonomyTermSpec(
        code=TriggerType.EROSION,
        label_en="Erosion",
        label_tr="Erozyon / Topuk Oyulması",
        definition_en="Fluvial, coastal, or gully erosion removing lateral or toe support from a slope.",
        literature_reference="Cruden & Varnes (1996)",
    ),
    TaxonomyTermSpec(
        code=TriggerType.MULTIPLE,
        label_en="Multiple / Compound",
        label_tr="Çoklu / Bileşik Tetikleyici",
        definition_en="Documented combination of two or more distinct triggers (e.g., rain-on-snow or road cut plus intense rainfall).",
        literature_reference="AFET360 Multi-Trigger Policy",
    ),
    TaxonomyTermSpec(
        code=TriggerType.UNKNOWN,
        label_en="Unknown",
        label_tr="Bilinmiyor",
        definition_en="Trigger mechanism not established with verifiable evidence.",
        literature_reference="AFET360 Provenance Policy",
    ),
)


def get_landslide_taxonomy() -> LandslideTaxonomyCatalog:
    return LandslideTaxonomyCatalog(
        movement_types=MOVEMENT_TYPE_SPECS,
        material_classes=MATERIAL_CLASS_SPECS,
        activity_states=ACTIVITY_STATE_SPECS,
        trigger_types=TRIGGER_TYPE_SPECS,
    )
