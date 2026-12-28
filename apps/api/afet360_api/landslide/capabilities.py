"""Capabilities, scientific readiness, cross-hazard contracts, and model status for LS-0."""

from __future__ import annotations

from ..science.common import Contract, EvidenceClassification, HazardType
from .contracts import (
    CapabilityState,
    CrossHazardEvidenceClass,
    CrossHazardRelationContract,
    LandslideCapabilityItem,
    LandslideConceptClass,
    LandslideModelStatus,
)
from .source_registry import LANDSLIDE_DATA_SOURCES


class ReadinessDimension(Contract):
    dimension_id: str
    title_tr: str
    state: CapabilityState
    summary: str
    blocking_items: tuple[str, ...]


class ScientificReadinessReport(Contract):
    phase: str = "LS-0"
    overall_status: CapabilityState = CapabilityState.RESEARCH_ONLY
    training_ready: bool = False
    forecast_active: bool = False
    official_warning_active: bool = False
    as_of_eligible: bool = False
    total_registered_sources: int
    production_eligible_sources: int
    license_blocked_sources: int
    auth_blocked_sources: int
    no_turkey_coverage_sources: int
    dimensions: tuple[ReadinessDimension, ...]
    cross_hazard_relations: tuple[CrossHazardRelationContract, ...]
    scientific_boundaries: tuple[str, ...]


LANDSLIDE_CAPABILITIES: tuple[LandslideCapabilityItem, ...] = (
    LandslideCapabilityItem(
        capability_id="landslide_taxonomy_and_contracts",
        title_tr="Bilimsel Heyelan Taksonomisi ve Sözleşmeler",
        title_en="Scientific Landslide Taxonomy & Contracts",
        state=CapabilityState.AVAILABLE,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        notes="Varnes (1978) / Cruden & Varnes (1996) / Hungr et al. (2014) 4 boyutlu sözleşme hazır.",
    ),
    LandslideCapabilityItem(
        capability_id="landslide_source_registry",
        title_tr="Ulusal ve Uluslararası Veri Kaynağı Sicili",
        title_en="National & International Data Source Registry",
        state=CapabilityState.AVAILABLE,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        notes="Fail-closed lisans ve erişim durumlarıyla 19+ kaynak kayıtlı; toplu indirme LS-0'da kapalı.",
    ),
    LandslideCapabilityItem(
        capability_id="landslide_historical_inventory",
        title_tr="Tarihsel Heyelan Envanteri (Ulusal)",
        title_en="National Historical Landslide Inventory",
        state=CapabilityState.LICENSE_REVIEW_REQUIRED,
        concept_class=LandslideConceptClass.LANDSLIDE_INVENTORY_GEOMETRY,
        evidence_classification=EvidenceClassification.OBSERVATION,
        notes="MTA ulusal envanteri satın alma/kurum izni gerektirir; açık akademik envanterler bölgeseldir (LS-2 kapsamı).",
    ),
    LandslideCapabilityItem(
        capability_id="landslide_terrain_conditioning",
        title_tr="Ulusal Arazi ve Şartlandırıcı Faktör Motoru",
        title_en="National Terrain & Conditioning Factor Engine",
        state=CapabilityState.NOT_AVAILABLE,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        notes="LS-3 kapsamında pilot onaylı DEM (Copernicus GLO-30 DSM) ve yamaç birimleri üretilecektir.",
    ),
    LandslideCapabilityItem(
        capability_id="landslide_susceptibility_modeling",
        title_tr="Heyelan Duyarlılık Modellemesi",
        title_en="Landslide Susceptibility Modeling",
        state=CapabilityState.MODEL_NOT_TRAINED,
        concept_class=LandslideConceptClass.LANDSLIDE_SUSCEPTIBILITY,
        evidence_classification=EvidenceClassification.RESEARCH_PREDICTION,
        notes="LS-0'da model eğitimi yasaktır. Duyarlılık haritası zamansal olasılık veya risk değildir.",
    ),
    LandslideCapabilityItem(
        capability_id="landslide_trigger_hazard_research",
        title_tr="Yağış ve Deprem Tetikleyici Araştırması",
        title_en="Rainfall & Earthquake Trigger Research",
        state=CapabilityState.NOT_AVAILABLE,
        concept_class=LandslideConceptClass.TRIGGERING_CONDITION,
        evidence_classification=EvidenceClassification.RESEARCH_ADVISORY,
        notes="LS-6 kapsamındadır; yağış eşiği aşımı kesin heyelan garantisi değildir.",
    ),
    LandslideCapabilityItem(
        capability_id="landslide_insar_deformation",
        title_tr="InSAR Yer Deformasyonu İzleme",
        title_en="InSAR Ground Deformation Monitoring",
        state=CapabilityState.NOT_AVAILABLE,
        concept_class=LandslideConceptClass.GROUND_DEFORMATION,
        evidence_classification=EvidenceClassification.OBSERVATION,
        notes="Copernicus EGMS Türkiye'yi kapsamaz; bağımsız Sentinel-1 PSI/SBAS işlemi gelecek araştırma adayıdır.",
    ),
    LandslideCapabilityItem(
        capability_id="landslide_research_forecast",
        title_tr="Araştırma Amaçlı Heyelan Öngörüsü",
        title_en="Research Landslide Forecast",
        state=CapabilityState.DISABLED,
        concept_class=LandslideConceptClass.RESEARCH_FORECAST,
        evidence_classification=EvidenceClassification.RESEARCH_PREDICTION,
        notes="Aktif değildir; tam envanter, zamansal doğrulama ve kalibrasyon kapıları açılmadan etkinleştirilmez.",
    ),
    LandslideCapabilityItem(
        capability_id="landslide_official_warning",
        title_tr="Resmî Heyelan Uyarısı",
        title_en="Official Landslide Warning",
        state=CapabilityState.DISABLED,
        concept_class=LandslideConceptClass.OFFICIAL_WARNING,
        evidence_classification=EvidenceClassification.OFFICIAL_ALERT,
        notes="AFET360 resmî uyarı üretmez; yetkili kurumlar AFAD ve MGM'dir.",
    ),
)

CROSS_HAZARD_RELATIONS: tuple[CrossHazardRelationContract, ...] = (
    CrossHazardRelationContract(
        relation_id="eq-to-landslide",
        upstream_hazard=HazardType.EARTHQUAKE,
        downstream_hazard=HazardType.LANDSLIDE,
        evidence_class=CrossHazardEvidenceClass.EMPIRICAL_CO_OCCURRENCE,
        mechanism="Coseismic ground shaking inertial loading and pore-pressure build-up on steep slopes",
        temporal_ordering="Earthquake origin_time <= coseismic/post-seismic landslide occurrence",
        spatial_scope="Near-fault and high-PGA shaking zones (e.g., 2023 Kahramanmaraş EAFZ)",
        confidence="UNASSESSED",
        source_provenance="USGS/AFAD earthquake catalog + Görüm et al. (2023/2026) inventory candidate",
        scientific_limitation="Spatial proximity to an earthquake epicenter is not proof of seismic causation without shaking/timing evidence.",
    ),
    CrossHazardRelationContract(
        relation_id="rainfall-to-landslide",
        upstream_hazard=HazardType.WEATHER,
        downstream_hazard=HazardType.LANDSLIDE,
        evidence_class=CrossHazardEvidenceClass.EMPIRICAL_CO_OCCURRENCE,
        mechanism="Intense or antecedent precipitation raising pore-water pressure and reducing effective shear strength",
        temporal_ordering="Antecedent + event precipitation window precedes slope failure",
        spatial_scope="Slope/catchment scale (e.g., Eastern Black Sea orographic rainfall belt)",
        confidence="UNASSESSED",
        source_provenance="ERA5-Land / GPM IMERG / MGM (pending license) + Çömert et al. (2025) candidate",
        scientific_limitation="Exceeding an empirical rainfall I-D threshold does not guarantee landslide initiation.",
    ),
    CrossHazardRelationContract(
        relation_id="wildfire-to-postfire-landslide",
        upstream_hazard=HazardType.WILDFIRE,
        downstream_hazard=HazardType.LANDSLIDE,
        evidence_class=CrossHazardEvidenceClass.HYPOTHESIS_ONLY,
        mechanism="Wildfire vegetation loss, root decay, and soil water repellency increasing post-fire runoff and debris-flow susceptibility",
        temporal_ordering="Burned area event precedes subsequent intense rainfall-driven slope instability (months to 3-5 years)",
        spatial_scope="Burned steep catchments (e.g., Muğla / Mediterranean synergy candidate)",
        confidence="UNASSESSED",
        source_provenance="EFFIS / VIIRS burned area + future post-fire landslide observations",
        scientific_limitation="Requires verified post-fire landslide observations; burned area alone does not prove slope failure.",
    ),
    CrossHazardRelationContract(
        relation_id="landslide-to-river-blockage-flood",
        upstream_hazard=HazardType.LANDSLIDE,
        downstream_hazard=HazardType.FLOOD,
        evidence_class=CrossHazardEvidenceClass.HYPOTHESIS_ONLY,
        mechanism="Valley-blocking landslide mass creating a temporary dam and potential outburst flood upon breach",
        temporal_ordering="Valley-floor landslide deposition precedes upstream impoundment and possible breach flood",
        spatial_scope="Steep confined river valleys (HydroBASINS / Flood module crosswalk)",
        confidence="UNASSESSED",
        source_provenance="Future Landslide footprint + Flood HydroRIVERS/DEM valley confinement analysis",
        scientific_limitation="Breach likelihood and flood hydrograph cannot be claimed without geotechnical dam-stability and hydraulic modeling.",
    ),
    CrossHazardRelationContract(
        relation_id="coastal-landslide-to-tsunami",
        upstream_hazard=HazardType.LANDSLIDE,
        downstream_hazard=HazardType.TSUNAMI,
        evidence_class=CrossHazardEvidenceClass.HYPOTHESIS_ONLY,
        mechanism="Subaerial or submarine coastal slope failure displacing water column",
        temporal_ordering="Rapid coastal/submarine mass failure precedes local wave generation",
        spatial_scope="Steep coastal margins (Black Sea, Marmara, Aegean, Mediterranean)",
        confidence="UNASSESSED",
        source_provenance="Future coastal slope inventory + bathymetric/tsunami research interface",
        scientific_limitation="Submarine bathymetry and hydrodynamic wave propagation are out of LS-0 scope.",
    ),
    CrossHazardRelationContract(
        relation_id="snowmelt-to-landslide",
        upstream_hazard=HazardType.WEATHER,
        downstream_hazard=HazardType.LANDSLIDE,
        evidence_class=CrossHazardEvidenceClass.HYPOTHESIS_ONLY,
        mechanism="Rapid spring snowpack melting supplying sustained infiltration into colluvium and weathered bedrock",
        temporal_ordering="Snowmelt + warming / rain-on-snow period precedes spring slope reactivation",
        spatial_scope="High-elevation Eastern Anatolia and Black Sea mountain belts",
        confidence="UNASSESSED",
        source_provenance="ERA5-Land snowmelt / snow depth + dated spring landslide records",
        scientific_limitation="Coarse 9 km snowmelt reanalysis does not resolve micro-topographic snowdrifts.",
    ),
)

SCIENTIFIC_BOUNDARIES: tuple[str, ...] = (
    "A landslide susceptibility map is NOT a temporal probability or hazard forecast.",
    "A terrain slope map is NOT a landslide risk map.",
    "InSAR ground deformation alone is NOT a verified landslide.",
    "Exceeding a rainfall threshold does NOT guarantee landslide occurrence.",
    "Spatial proximity after an earthquake is NOT proof of seismic causation.",
    "Missing inventory records NEVER represent verified negative (no-landslide) observations.",
    "AFET360 does NOT issue building-scale or parcel-scale engineering safety certifications.",
    "AFET360 does NOT issue official warnings; AFAD and MGM remain the sole official authorities.",
)


def get_landslide_capabilities() -> tuple[LandslideCapabilityItem, ...]:
    return LANDSLIDE_CAPABILITIES


def get_landslide_model_status() -> LandslideModelStatus:
    return LandslideModelStatus(
        blocking_prerequisites=(
            "User approval of LS-0 foundation, pilot regions, spatial unit, and resolution",
            "LS-1 National geography & geological foundation",
            "LS-2 Licensed historical landslide inventory acquisition & deduplication",
            "LS-3 Terrain & conditioning factor pipeline (Copernicus DEM GLO-30 DSM + slope units)",
            "LS-4 Spatiotemporal bias & coverage analysis",
            "Preregistered spatial block CV & geographic holdout validation protocol freeze",
        ),
        limitations=SCIENTIFIC_BOUNDARIES,
    )


def get_scientific_readiness() -> ScientificReadinessReport:
    sources = LANDSLIDE_DATA_SOURCES
    eligible = sum(1 for s in sources if s.production_ingestion_eligible)
    license_blocked = sum(
        1
        for s in sources
        if s.acquisition_status.value
        in {"LICENSE_REVIEW_REQUIRED", "PURCHASE_REQUIRED"}
    )
    auth_blocked = sum(
        1 for s in sources if s.acquisition_status.value == "AUTH_REQUIRED"
    )
    no_tr = sum(1 for s in sources if s.turkey_coverage == "NONE")

    dimensions = (
        ReadinessDimension(
            dimension_id="scientific_contracts_and_taxonomy",
            title_tr="Bilimsel Sözleşmeler ve Taksonomi",
            state=CapabilityState.AVAILABLE,
            summary="LS-0 taksonomi, kavram ayrımı ve salt okunur sözleşmeler hazır.",
            blocking_items=(),
        ),
        ReadinessDimension(
            dimension_id="national_inventory_access",
            title_tr="Ulusal Heyelan Envanteri Erişimi",
            state=CapabilityState.PURCHASE_REQUIRED,
            summary="MTA ulusal envanteri kurumsal izin/satın alma gerektirir; açık akademik envanterler bölgeseldir.",
            blocking_items=(
                "MTA 1:25.000 heyelan envanteri kurumsal lisans / temin kararı",
                "AFAD envanterleri için yeniden dağıtım ve veri paylaşım izni",
                "Akademik bölgesel envanterlerin (Doğu Karadeniz, Kahramanmaraş) LS-2 depo lisans teyidi",
            ),
        ),
        ReadinessDimension(
            dimension_id="geological_and_soil_layers",
            title_tr="Ulusal Jeoloji ve Toprak Katmanları",
            state=CapabilityState.PARTIAL,
            summary="SoilGrids 2.0 (250 m, CC BY 4.0) erişilebilir; MTA ulusal jeoloji veri tabanı lisans/satın alma engellidir.",
            blocking_items=(
                "MTA Türkiye Jeoloji Veri Tabanı lisans/erişim onayı",
                "SoilGrids 2.0'ın geoteknik parametre (c', phi') yerine geçemeyeceği sınırının korunması",
            ),
        ),
        ReadinessDimension(
            dimension_id="terrain_and_slope_units",
            title_tr="Ulusal DEM ve Yamaç Birimleri",
            state=CapabilityState.NOT_AVAILABLE,
            summary="Copernicus DEM GLO-30 (DSM) erişilebilir ve Muğla'da kanıtlanmıştır; ulusal/pilot LS-3 üretimi henüz başlamadı.",
            blocking_items=(
                "Pilot bölge, çözünürlük (30 m vs 90 m) ve yamaç birimi stratejisinin kullanıcı onayı",
            ),
        ),
        ReadinessDimension(
            dimension_id="insar_ground_deformation",
            title_tr="InSAR Deformasyon Kapsamı",
            state=CapabilityState.NO_TURKEY_COVERAGE,
            summary="Copernicus EGMS Türkiye'yi kapsamaz; bağımsız Sentinel-1 işlem hattı henüz kurulmadı.",
            blocking_items=(
                "EGMS Türkiye kapsamı yok",
                "Bağımsız Sentinel-1 PSI/SBAS işlem bütçesi ve pilot kapsam kararı",
            ),
        ),
        ReadinessDimension(
            dimension_id="modeling_and_validation",
            title_tr="Duyarlılık / Tetikleyici Modelleme ve Doğrulama",
            state=CapabilityState.MODEL_NOT_TRAINED,
            summary="LS-0 kapsamında model eğitimi yapılmaz; ön-kayıtlı doğrulama eşikleri kullanıcı onayı bekler.",
            blocking_items=(
                "LS-2..LS-4 gerçek veri hazırlığı tamamlanmadan model eğitimi başlatılamaz",
                "Coğrafi holdout ve yeterlilik eşiklerinin kullanıcı tarafından onaylanması",
            ),
        ),
    )

    return ScientificReadinessReport(
        total_registered_sources=len(sources),
        production_eligible_sources=eligible,
        license_blocked_sources=license_blocked,
        auth_blocked_sources=auth_blocked,
        no_turkey_coverage_sources=no_tr,
        dimensions=dimensions,
        cross_hazard_relations=CROSS_HAZARD_RELATIONS,
        scientific_boundaries=SCIENTIFIC_BOUNDARIES,
    )
