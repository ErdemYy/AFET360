"""National Türkiye geographic scope, CRS strategy, spatial unit trade-offs,
and scored candidate pilot regions for AFET360 Landslide Intelligence (LS-0).

All pilot selections, spatial resolutions, and geographic holdout regions remain
CANDIDATE_PENDING_USER_APPROVAL in LS-0.
"""

from __future__ import annotations

from typing import Literal

from ..science.common import Contract

PILOT_SCORING_WEIGHTS: dict[str, float] = {
    "inventory_access": 0.25,
    "geological_diversity": 0.15,
    "rainfall_regime": 0.15,
    "seismic_trigger": 0.15,
    "data_quality": 0.15,
    "independent_validation": 0.15,
}


def compute_pilot_weighted_score(
    *,
    inventory_access: int,
    geological_diversity: int,
    rainfall_regime: int,
    seismic_trigger: int,
    data_quality: int,
    independent_validation: int,
) -> float:
    """Reproducible weighted formula for candidate pilot region ranking (1.00–5.00)."""
    return round(
        inventory_access * PILOT_SCORING_WEIGHTS["inventory_access"]
        + geological_diversity * PILOT_SCORING_WEIGHTS["geological_diversity"]
        + rainfall_regime * PILOT_SCORING_WEIGHTS["rainfall_regime"]
        + seismic_trigger * PILOT_SCORING_WEIGHTS["seismic_trigger"]
        + data_quality * PILOT_SCORING_WEIGHTS["data_quality"]
        + independent_validation * PILOT_SCORING_WEIGHTS["independent_validation"],
        2,
    )


class PilotRegionCandidate(Contract):
    candidate_id: str
    region_name_tr: str
    region_name_en: str
    representative_provinces: tuple[str, ...]
    dominant_triggers: tuple[str, ...]
    geological_setting: str
    inventory_access_score: int  # 1-5
    geological_diversity_score: int  # 1-5
    rainfall_regime_score: int  # 1-5
    seismic_trigger_score: int  # 1-5
    data_quality_score: int  # 1-5
    independent_validation_score: int  # 1-5
    weighted_total_score: float
    proposed_role: Literal[
        "PRIMARY_PILOT_CANDIDATE",
        "SECONDARY_PILOT_CANDIDATE",
        "GEOGRAPHIC_HOLDOUT_CANDIDATE",
        "SPECIALIZED_COSEISMIC_CANDIDATE",
        "CROSS_HAZARD_SYNERGY_CANDIDATE",
    ]
    approval_status: Literal["CANDIDATE_PENDING_USER_APPROVAL"] = (
        "CANDIDATE_PENDING_USER_APPROVAL"
    )
    scientific_notes: str


class SpatialUnitComparison(Contract):
    unit_type: str
    recommended_role: str
    scientific_strengths: str
    scientific_limitations: str
    estimated_national_unit_count: str


class NationalGeographyOverview(Contract):
    national_scope_provinces: Literal[81] = 81
    national_scope_note: str
    validated_model_coverage: Literal["NONE_LS0_FOUNDATION_ONLY"] = (
        "NONE_LS0_FOUNDATION_ONLY"
    )
    storage_and_exchange_crs: str = "EPSG:4326 (WGS84)"
    national_equal_area_crs_candidate: str = "EPSG:3035 (ETRS89-LAEA) or Türkiye Lambert Azimuthal Equal Area (for national density/area)"
    regional_metric_crs_strategy: str = (
        "Zone-specific UTM (EPSG:32635 / 32636 / 32637 / 32638) or TUREF TM zones (EPSG:5253–5259); "
        "single Muğla EPSG:32635 MUST NOT be applied across all of Türkiye."
    )
    mugla_5km_10km_grid_suitability: str = (
        "NOT_SUITABLE_FOR_LANDSLIDE_SUSCEPTIBILITY: 5 km and 10 km wildfire grids smooth hillslope gradients "
        "and cannot represent slope-scale instability; retained only for cross-hazard aggregation."
    )
    dsm_vs_dtm_policy: str = (
        "Copernicus DEM GLO-30 is a Digital Surface Model (DSM), not a bare-earth DTM; "
        "canopy and building elevation artifacts must be disclosed in every terrain derivative."
    )
    candidate_terrain_features: tuple[str, ...] = (
        "elevation_m",
        "slope_deg",
        "aspect_deg_circular",
        "plan_curvature",
        "profile_curvature",
        "twi",
        "spi",
        "tri",
        "tpi",
        "relative_relief",
        "drainage_distance_m",
        "drainage_density",
    )
    spatial_unit_options: tuple[SpatialUnitComparison, ...]
    pilot_region_candidates: tuple[PilotRegionCandidate, ...]
    geographic_holdout_proposal: str


SPATIAL_UNIT_OPTIONS: tuple[SpatialUnitComparison, ...] = (
    SpatialUnitComparison(
        unit_type="REGULAR_RASTER_30M",
        recommended_role="Primary terrain derivative base & pilot pixel-scale benchmark",
        scientific_strengths="Directly matches Copernicus DEM GLO-30 (~30 m) and Landsat; simple raster alignment.",
        scientific_limitations="Severe spatial autocorrelation and raster-overlap leakage if pixels from the same landslide polygon are split randomly; ~870M pixels nationally.",
        estimated_national_unit_count="~8.7 × 10^8 cells (~783,562 km² at 30 m)",
    ),
    SpatialUnitComparison(
        unit_type="REGULAR_RASTER_90M",
        recommended_role="National screening & memory-bounded exploratory baseline",
        scientific_strengths="9× lower storage and compute cost than 30 m; feasible on CPU-only hardware.",
        scientific_limitations="Smooths steep incised valleys, road cuts, and shallow landslide scarps.",
        estimated_national_unit_count="~9.7 × 10^7 cells (~783,562 km² at 90 m)",
    ),
    SpatialUnitComparison(
        unit_type="SLOPE_UNITS",
        recommended_role="Recommended primary scientific modeling unit for LS-5 susceptibility (Alvioli et al., 2016)",
        scientific_strengths="Geomorphologically meaningful drainage-to-divide hillslopes; reduces pixel-level autocorrelation and matches physical slope failure geometry.",
        scientific_limitations="Requires DEM preprocessing and parameter optimization (e.g., r.slopeunits); sensitive to DEM artifacts.",
        estimated_national_unit_count="~3 × 10^5 – 1.5 × 10^6 slope units nationally (scale-dependent)",
    ),
    SpatialUnitComparison(
        unit_type="CATCHMENTS_HYDROBASINS",
        recommended_role="Hydrological aggregation, rainfall-trigger analysis, and Flood cross-hazard linkage",
        scientific_strengths="Aligns with HydroBASINS/SYGM river basins and landslide-dammed river blockage research.",
        scientific_limitations="Too coarse for intra-basin slope susceptibility mapping.",
        estimated_national_unit_count="~25 SYGM basins / ~2,500–10,000 sub-catchments",
    ),
    SpatialUnitComparison(
        unit_type="ADMINISTRATIVE_UNITS",
        recommended_role="Summary reporting, İRAP alignment, and exposure statistics only",
        scientific_strengths="Matches 81 provinces and 973 districts for public-sector governance.",
        scientific_limitations="Arbitrary boundaries with zero geomorphological meaning; never valid as a physical susceptibility modeling unit.",
        estimated_national_unit_count="81 provinces / 973 districts",
    ),
    SpatialUnitComparison(
        unit_type="EVENT_FOOTPRINTS",
        recommended_role="Canonical historical inventory representation and polygon-level validation",
        scientific_strengths="Preserves true landslide geometry, area-frequency statistics, and source-to-runout extent.",
        scientific_limitations="Unavailable for point-only catalogs (e.g., NASA COOLR, media reports).",
        estimated_national_unit_count="Inventory-dependent (tens of thousands nationally once licensed)",
    ),
)

PILOT_REGION_CANDIDATES: tuple[PilotRegionCandidate, ...] = (
    PilotRegionCandidate(
        candidate_id="pilot-eastern-black-sea",
        region_name_tr="Doğu Karadeniz",
        region_name_en="Eastern Black Sea",
        representative_provinces=("Rize", "Trabzon", "Artvin", "Giresun", "Ordu"),
        dominant_triggers=("RAINFALL", "HUMAN_ACTIVITY", "SNOWMELT"),
        geological_setting="Volkanik-sedimanter yay kompleksi, kalın ayrışma zonu, yüksek rölyef ve yoğun orografik yağış",
        inventory_access_score=5,
        geological_diversity_score=4,
        rainfall_regime_score=5,
        seismic_trigger_score=2,
        data_quality_score=4,
        independent_validation_score=5,
        weighted_total_score=compute_pilot_weighted_score(
            inventory_access=5,
            geological_diversity=4,
            rainfall_regime=5,
            seismic_trigger=2,
            data_quality=4,
            independent_validation=5,
        ),
        proposed_role="PRIMARY_PILOT_CANDIDATE",
        scientific_notes="Çömert et al. (2025) açık yağış tetiklemeli olay envanteri ve Türkiye'nin en yüksek ölümcül heyelan yoğunluğu (Görüm & Fidan, 2021).",
    ),
    PilotRegionCandidate(
        candidate_id="pilot-eastern-anatolia-eafz",
        region_name_tr="Doğu Anadolu / DAFZ (Kahramanmaraş–Malatya–Adıyaman–Hatay)",
        region_name_en="Eastern Anatolia / East Anatolian Fault Zone",
        representative_provinces=(
            "Kahramanmaraş",
            "Malatya",
            "Adıyaman",
            "Hatay",
            "Elazığ",
        ),
        dominant_triggers=("EARTHQUAKE", "SNOWMELT", "RAINFALL"),
        geological_setting="Doğu Anadolu Fay Zonu, karbonat/ofiyolit/fliş birimleri, yüksek sismisite ve kar erimesi",
        inventory_access_score=5,
        geological_diversity_score=5,
        rainfall_regime_score=3,
        seismic_trigger_score=5,
        data_quality_score=4,
        independent_validation_score=5,
        weighted_total_score=4.55,
        proposed_role="SPECIALIZED_COSEISMIC_CANDIDATE",
        scientific_notes="Görüm et al. (2023/2026) 6 Şubat 2023 eş-sismik heyelan envanteri ile deprem-tetiklemeli heyelan araştırması için benzersiz doğrulama olanağı.",
    ),
    PilotRegionCandidate(
        candidate_id="pilot-western-black-sea",
        region_name_tr="Batı Karadeniz",
        region_name_en="Western Black Sea",
        representative_provinces=(
            "Bartın",
            "Kastamonu",
            "Zonguldak",
            "Sinop",
            "Karabük",
        ),
        dominant_triggers=("RAINFALL", "EROSION", "HUMAN_ACTIVITY"),
        geological_setting="Kretase-Eosen fliş, kiltaşı-marn ardalanması, Kuzey Anadolu Fay Zonu kuzey kuşağı",
        inventory_access_score=3,
        geological_diversity_score=4,
        rainfall_regime_score=4,
        seismic_trigger_score=3,
        data_quality_score=4,
        independent_validation_score=5,
        weighted_total_score=compute_pilot_weighted_score(
            inventory_access=3,
            geological_diversity=4,
            rainfall_regime=4,
            seismic_trigger=3,
            data_quality=4,
            independent_validation=5,
        ),
        proposed_role="GEOGRAPHIC_HOLDOUT_CANDIDATE",
        scientific_notes="Doğu Karadeniz yağış modellerinin bağımsız coğrafi transfer (geographic holdout) testi için güçlü aday; Flood modülü Batı Karadeniz havzalarıyla çapraz afet uyumu.",
    ),
    PilotRegionCandidate(
        candidate_id="pilot-marmara",
        region_name_tr="Marmara",
        region_name_en="Marmara",
        representative_provinces=("İstanbul", "Kocaeli", "Sakarya", "Bursa", "Yalova"),
        dominant_triggers=("EARTHQUAKE", "RAINFALL", "HUMAN_ACTIVITY"),
        geological_setting="Neojen killi-marnlı zeminler (Çekmece/Avcılar), KAFZ sismik kuşağı, yoğun kentsel maruziyet",
        inventory_access_score=4,
        geological_diversity_score=4,
        rainfall_regime_score=3,
        seismic_trigger_score=5,
        data_quality_score=4,
        independent_validation_score=4,
        weighted_total_score=4.00,
        proposed_role="SECONDARY_PILOT_CANDIDATE",
        scientific_notes="Duman et al. (2005/2006) literatürü, İBB DEZİM bölgesel verileri ve yüksek kentsel nüfus maruziyeti.",
    ),
    PilotRegionCandidate(
        candidate_id="pilot-mediterranean",
        region_name_tr="Akdeniz (Toros Kuşağı)",
        region_name_en="Mediterranean (Taurus Belt)",
        representative_provinces=("Antalya", "Mersin", "Adana", "Isparta"),
        dominant_triggers=("RAINFALL", "EROSION", "HUMAN_ACTIVITY"),
        geological_setting="Karstik kireçtaşı, ofiyolitik melanj, dik yamaçlı kaya düşmesi ve moloz akması kuşakları",
        inventory_access_score=2,
        geological_diversity_score=4,
        rainfall_regime_score=3,
        seismic_trigger_score=3,
        data_quality_score=3,
        independent_validation_score=3,
        weighted_total_score=compute_pilot_weighted_score(
            inventory_access=2,
            geological_diversity=4,
            rainfall_regime=3,
            seismic_trigger=3,
            data_quality=3,
            independent_validation=3,
        ),
        proposed_role="SECONDARY_PILOT_CANDIDATE",
        scientific_notes="Kaya düşmesi (FALL) alt modülü ve karstik yamaç stabilitesi için ileride değerli; açık envanter kapsamı şu an sınırlı.",
    ),
    PilotRegionCandidate(
        candidate_id="pilot-mugla-aegean",
        region_name_tr="Muğla ve Ege",
        region_name_en="Muğla and Aegean",
        representative_provinces=("Muğla", "İzmir", "Aydın", "Manisa"),
        dominant_triggers=("RAINFALL", "EARTHQUAKE", "HUMAN_ACTIVITY"),
        geological_setting="Menderes Masifi metamorfikleri, Neojen graben kenarları, yüksek orman yangını sonrası yamaç duyarlılığı",
        inventory_access_score=2,
        geological_diversity_score=3,
        rainfall_regime_score=3,
        seismic_trigger_score=4,
        data_quality_score=5,
        independent_validation_score=3,
        weighted_total_score=3.20,
        proposed_role="CROSS_HAZARD_SYNERGY_CANDIDATE",
        scientific_notes="Phase 3C/4A Muğla DEM, WorldCover ve ERA5-Land varlıklarıyla yangın sonrası yamaç duraysızlığı (wildfire→landslide) araştırması için ideal; ancak ulusal heyelan pilotu yalnız Muğla'ya indirgenemez.",
    ),
)


def get_national_geography_overview() -> NationalGeographyOverview:
    return NationalGeographyOverview(
        national_scope_note=(
            "Final target coverage is all 81 provinces of Türkiye. However, national geographic "
            "design scope is strictly distinct from nationally validated model coverage, which is "
            "NONE in LS-0 pending licensed national inventory access and independent holdout validation."
        ),
        spatial_unit_options=SPATIAL_UNIT_OPTIONS,
        pilot_region_candidates=PILOT_REGION_CANDIDATES,
        geographic_holdout_proposal=(
            "Candidate independent geographic holdout: Western Black Sea (Bartın–Kastamonu–Sinop–Zonguldak) "
            "for rainfall-induced susceptibility trained on Eastern Black Sea, plus held-out fault segments "
            "or Marmara for seismic-trigger transferability. Pending explicit user approval."
        ),
    )
