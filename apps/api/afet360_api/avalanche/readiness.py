"""AVALANCHE-0: Honest Scientific Readiness, Geography, Events, Quality & Limitations Builders."""

from __future__ import annotations

from . import IMMUTABLE_AVALANCHE_STATUS
from .contracts import (
    AVALANCHE_CONTRACT_VERSION,
    AVALANCHE_PRODUCT_SEPARATION_REGISTRY,
    AvalancheDataQualityRecord,
    AvalancheLimitationEntry,
)
from .method_registry import AVALANCHE_METHOD_REGISTRY
from .source_registry import AVALANCHE_SOURCE_REGISTRY
from .taxonomy import AVALANCHE_CROSS_HAZARD_HANDOFFS, AVALANCHE_TAXONOMY_REGISTRY
from .variable_registry import AVALANCHE_VARIABLE_REGISTRY


def build_avalanche_overview() -> dict[str, object]:
    """High-level honest overview of AFET360 AVALANCHE-0 scientific foundation."""
    return {
        "module": "avalanche",
        "title": "AFET360 Turkiye National Avalanche Research Module — AVALANCHE-0 Foundation",
        **IMMUTABLE_AVALANCHE_STATUS,
        "contract_version": AVALANCHE_CONTRACT_VERSION,
        "scope_summary": (
            "Scientific foundation, 17-concept taxonomy, fail-closed data source registry, "
            "physical variable & method registries, 81-province + alpine-domain geographic design, "
            "canonical 10-field historical event contract, and additive database schema (av_0001_foundation)."
        ),
        "out_of_scope_in_av0": [
            "Live avalanche forecasting or nowcasting",
            "Operational public avalanche warnings (sovereign AFAD/MGM mandate)",
            "Machine learning model training or calibration",
            "Bulk raster, DEM, SAR, or CDS acquisition (>20 MiB prohibited; AV-0 transfer = 0 B)",
            "Frontend UI development (apps/web/ changes = 0)",
        ],
        "product_separation": [
            p.model_dump(mode="json") for p in AVALANCHE_PRODUCT_SEPARATION_REGISTRY
        ],
        "registry_counts": {
            "scientific_concepts": len(AVALANCHE_TAXONOMY_REGISTRY),
            "data_sources": len(AVALANCHE_SOURCE_REGISTRY),
            "physical_variables": len(AVALANCHE_VARIABLE_REGISTRY),
            "scientific_methods": len(AVALANCHE_METHOD_REGISTRY),
            "cross_hazard_handoffs": len(AVALANCHE_CROSS_HAZARD_HANDOFFS),
        },
    }


def build_avalanche_geography_overview() -> dict[str, object]:
    """81-province national framework with explicit mountain research domains & no-data separation."""
    return {
        "country": "Turkiye",
        "national_admin_infrastructure_preserved": True,
        "admin_provinces_reused_readonly": 81,
        "admin_boundary_source": "geoBoundaries ADM1 TUR (reused read-only from MET-1; 780,043.46 km2)",
        "uniform_national_hazard_assumed": False,
        "low_risk_separated_from_no_data": True,
        "domain_status_taxonomy": [
            "HIGH_PRIORITY_ALPINE_RESEARCH",
            "MODERATE_MOUNTAIN_RESEARCH",
            "LOW_PHYSICAL_SUSCEPTIBILITY_CLIMATE_TERRAIN",
            "DATA_INSUFFICIENT_UNASSESSED",
        ],
        "priority_mountain_research_domains": [
            {
                "domain_id": "eastern_anatolia_highlands",
                "name_tr": "Doğu Anadolu Dağlık Kuşağı",
                "representative_provinces": [
                    "Bitlis",
                    "Hakkari",
                    "Van",
                    "Mus",
                    "Bingol",
                    "Erzurum",
                    "Tunceli",
                    "Agri",
                    "Kars",
                    "Erzincan",
                    "Sirnak",
                ],
                "research_priority": "HIGH_PRIORITY_ALPINE_RESEARCH",
                "scientific_rationale": (
                    "Accounts for the overwhelming majority (~80%+) of documented Turkish avalanche "
                    "fatalities and village/highway impacts (e.g., Bahcesaray/Karabet Pass, Bitlis, "
                    "Hakkari) driven by continental deep snowpacks, persistent weak layers, and steep valleys."
                ),
                "av0_terrain_coverage_status": "NOT_ACQUIRED_DEFERRED_TO_AV1",
            },
            {
                "domain_id": "eastern_black_sea_pontic_kackars",
                "name_tr": "Doğu Karadeniz ve Kaçkar Dağları",
                "representative_provinces": [
                    "Trabzon",
                    "Rize",
                    "Artvin",
                    "Bayburt",
                    "Gumushane",
                    "Giresun",
                ],
                "research_priority": "HIGH_PRIORITY_ALPINE_RESEARCH",
                "scientific_rationale": (
                    "Maritime-influenced heavy orographic snowfall on very steep coastal-to-alpine "
                    "relief (e.g., 1993 Uzengili/Bayburt, 1981 Yaylaonu/Trabzon, Uzungol); strong "
                    "forest-canopy and rain-on-snow / wet-avalanche interactions."
                ),
                "av0_terrain_coverage_status": "PARTIAL_PILOT_REUSE_RIZE_2_TILES_LS3",
            },
            {
                "domain_id": "taurus_mountain_belt",
                "name_tr": "Toros Dağları Kuşağı (Batı, Orta ve Doğu Toroslar)",
                "representative_provinces": [
                    "Antalya",
                    "Isparta",
                    "Konya",
                    "Mersin",
                    "Adana",
                    "Nigde",
                    "Kayseri",
                    "Kahramanmaras",
                    "Adiyaman",
                ],
                "research_priority": "MODERATE_MOUNTAIN_RESEARCH",
                "scientific_rationale": (
                    "High-elevation karstic alpine ridges (>2,000-3,700 m, e.g., Aladaglar, Bolkar, "
                    "Davraz, Beydaglari) with Mediterranean storm snow loading, rapid warming, and "
                    "winter-recreation/pass exposure."
                ),
                "av0_terrain_coverage_status": "NOT_ACQUIRED_DEFERRED_TO_AV1",
            },
            {
                "domain_id": "other_mountain_massifs",
                "name_tr": "Diğer Dağlık Kütleler (Uludağ, Erciyes, Ilgaz, Küre, Munzur vb.)",
                "representative_provinces": [
                    "Bursa",
                    "Kastamonu",
                    "Cankiri",
                    "Bolu",
                    "Sivas",
                    "Malatya",
                    "Elazig",
                ],
                "research_priority": "MODERATE_MOUNTAIN_RESEARCH",
                "scientific_rationale": (
                    "Localized alpine massifs and winter-tourism/mountain-pass corridors requiring "
                    "elevation- and slope-based physical screening rather than blanket provincial labels."
                ),
                "av0_terrain_coverage_status": "NOT_ACQUIRED_DEFERRED_TO_AV1",
            },
        ],
        "coarse_grid_resolution_warning": (
            "Reused ERA5 (0.25 deg), ERA5-Land (0.10 deg), and provisional 10 km grids are "
            "macro-climatological overlays ONLY and are NOT avalanche release-zone resolutions."
        ),
    }


def build_avalanche_events_readiness() -> dict[str, object]:
    """Readiness report for the canonical 10-field historical avalanche event inventory."""
    return {
        "phase": "AVALANCHE-0",
        "inventory_status": "SCHEMA_DEFINED_ZERO_EVENTS_INGESTED",
        "persisted_verified_events_count": 0,
        "training_positive_labels_count": 0,
        "negative_label_count": 0,
        "canonical_required_fields": [
            "event_id",
            "source_record_id",
            "source_revision",
            "event_time_precision",
            "geometry_type",
            "location_uncertainty",
            "avalanche_type",
            "trigger_type",
            "documented_impacts",
            "evidence_status",
        ],
        "strict_invariants": {
            "missing_date_or_coordinate_fabrication_prohibited": True,
            "unverified_events_excluded_from_training": True,
            "absence_of_record_is_negative_sample": False,
            "real_vs_synthetic_strictly_separated": True,
        },
        "primary_inventory_blockers": [
            "AFAD TABB historical avalanche records are BLOCKED_PERMISSION_REQUIRED for bulk ingestion.",
            "Academic Turkish avalanche case studies require per-paper license clearance and schema harmonization in AV-2.",
            "Severe reporting bias toward fatal settlement/highway avalanches; uninhabited alpine events under-reported.",
        ],
        "planned_acquisition_phase": "AV-2",
    }


def build_avalanche_model_readiness() -> dict[str, object]:
    """Honest model readiness status enforcing MODEL_NOT_TRAINED and NOT_MODEL_READY."""
    return {
        **IMMUTABLE_AVALANCHE_STATUS,
        "susceptibility_model_status": "NOT_BUILT_PLANNED_AV4",
        "dynamic_hazard_model_status": "NOT_BUILT_PLANNED_AV5_AV8",
        "runout_simulation_status": "NOT_BUILT_PLANNED_AV6",
        "snowpack_stability_model_status": "DATA_BLOCKED_NO_STRATIGRAPHY",
        "foreign_threshold_transfer_permitted": False,
        "critical_blockers": [
            "National mountain 30 m Copernicus DEM GLO-30 tiles not yet acquired (deferred to AV-1).",
            "Verified Turkiye historical avalanche event inventory not yet ingested (deferred to AV-2).",
            "Daily satellite snow cover (MODIS/Sentinel-2) and Sentinel-1 SAR archives not acquired (deferred to AV-3).",
            "High-altitude meteorological stations (MGM >2,000 m), measured SWE, snow density, and snowpack stratigraphy unavailable.",
            "Monthly ERA5-Land SWE (DROUGHT-6R) cannot substitute for daily snowpack stability or weak-layer state.",
            "No spatial/temporal holdout validation or probability calibration has been performed (NOT_CALIBRATED).",
        ],
    }


def build_avalanche_data_quality() -> tuple[AvalancheDataQualityRecord, ...]:
    """Honest data quality register across reused AFET360 assets and unacquired avalanche sources."""
    return (
        AvalancheDataQualityRecord(
            assessment_id="av0_dq_met7_handoff_ghcn_isd",
            source_id="noaa_ghcn_isd_turkiye_met_reuse",
            source_revision="met7r_readonly_reuse",
            spatial_coverage_turkiye="59 GHCN stations (54/81 provinces); 7 ISD pilot stations",
            temporal_resolution="Daily (GHCN) / Hourly (ISD 2023-2024)",
            quality_status="REUSED_WITH_LIMITATIONS",
            suitable_for_daily_snowpack_stability=False,
            limitations=(
                "GHCN SNOW (new snowfall) is 0/59 stations in Turkiye (remains NULL).",
                "GHCN SNWD (snow depth) present in 43/59 stations; zero measured SWE or snow density.",
                "Low-elevation valley/airport bias; does not represent >2,000 m alpine release zones.",
            ),
        ),
        AvalancheDataQualityRecord(
            assessment_id="av0_dq_dr6r_monthly_swe",
            source_id="era5_land_reanalysis",
            source_revision="dr6r_monthly_1989_2025_readonly",
            spatial_coverage_turkiye="8,258 valid land cells at 0.10 deg (~9 km)",
            temporal_resolution="Monthly (444 months)",
            quality_status="REUSED_WITH_LIMITATIONS",
            suitable_for_daily_snowpack_stability=False,
            limitations=(
                "Monthly ERA5-Land SWE/sde/rsn is macro-climatological context ONLY.",
                "Strictly prohibited as daily snowpack stability, storm loading (HN24), or weak-layer stratigraphy.",
                "Single-layer bulk snow scheme at ~9 km smooths alpine ridges and aspect differences.",
            ),
        ),
        AvalancheDataQualityRecord(
            assessment_id="av0_dq_landslide_terrain_pilots",
            source_id="afet360_landslide_terrain_archive",
            source_revision="ls3_rize_and_phase3c_mugla_readonly",
            spatial_coverage_turkiye="Pilot only: Mugla (6 tiles) + Rize/Eastern Black Sea (2 tiles)",
            temporal_resolution="Static 30 m DSM",
            quality_status="PARTIAL_PILOT_ONLY",
            suitable_for_daily_snowpack_stability=False,
            limitations=(
                "Does not cover Eastern Anatolia or Taurus Mountains yet (deferred to AV-1).",
                "Copernicus GLO-30 is a DSM (includes canopy height), not bare-earth DTM.",
            ),
        ),
        AvalancheDataQualityRecord(
            assessment_id="av0_dq_afad_mgm_blocked",
            source_id="afad_tabb_avalanche_inventory",
            source_revision="not_acquired_av0",
            spatial_coverage_turkiye="National institutional archive (unacquired)",
            temporal_resolution="Event-based (variable precision)",
            quality_status="BLOCKED_PERMISSION_REQUIRED",
            suitable_for_daily_snowpack_stability=False,
            limitations=(
                "AFAD TABB and MGM official station archives require institutional permission/protocol.",
                "0 bytes transferred in AV-0; fail-closed governance enforced.",
            ),
        ),
        AvalancheDataQualityRecord(
            assessment_id="av0_dq_satellite_snow_sar_unacquired",
            source_id="modis_snow_cover_mod10a1",
            source_revision="not_acquired_av0",
            spatial_coverage_turkiye="National coverage feasible via NASA/Copernicus (unacquired in AV-0)",
            temporal_resolution="Daily (MODIS) / 5-12 day (Sentinel-2/1)",
            quality_status="NOT_ACQUIRED_AV0",
            suitable_for_daily_snowpack_stability=False,
            limitations=(
                "MODIS/Sentinel-1/Sentinel-2 acquisition deferred to AV-3/AV-6 to respect AV-0 <=20 MiB budget.",
            ),
        ),
    )


def build_avalanche_limitations() -> tuple[AvalancheLimitationEntry, ...]:
    """Structured scientific limitations register for AVALANCHE-0."""
    return (
        AvalancheLimitationEntry(
            limitation_id="AV0-LIM-001",
            category="SNOWPACK_PHYSICS",
            severity="CRITICAL",
            title="Absence of Snowpack Stratigraphy & Weak-Layer Observations",
            description=(
                "No national snow-profile, weak-layer (depth hoar, surface hoar, facets), or "
                "stability-test (ECT/PST) dataset exists in AFET360. Monthly ERA5-Land SWE cannot "
                "measure daily snowpack stability."
            ),
            mitigation_phase="AV-3 / AV-5 / AV-8",
        ),
        AvalancheLimitationEntry(
            limitation_id="AV0-LIM-002",
            category="METEOROLOGICAL_OBSERVATIONS",
            severity="CRITICAL",
            title="High-Altitude Station Sparsity & MGM Access Gate",
            description=(
                "Reused NOAA GHCN-Daily/ISD stations sit primarily in valleys/airports and lack "
                "SNOW (0/59), SWE, and density. MGM high-altitude station data is BLOCKED_PERMISSION_REQUIRED."
            ),
            mitigation_phase="AV-5 (institutional protocol + hourly ERA5-Land lapse-rate evaluation)",
        ),
        AvalancheLimitationEntry(
            limitation_id="AV0-LIM-003",
            category="HISTORICAL_INVENTORY",
            severity="CRITICAL",
            title="Incomplete & Biased Historical Avalanche Inventory",
            description=(
                "AFAD TABB bulk ingestion is blocked pending permission; Turkish records heavily "
                "over-represent fatal village/highway events (~87% in buildings historically) while "
                "uninhabited mountain releases go unrecorded. Absence of record is NEVER a negative sample."
            ),
            mitigation_phase="AV-2",
        ),
        AvalancheLimitationEntry(
            limitation_id="AV0-LIM-004",
            category="TERRAIN_RESOLUTION",
            severity="HIGH",
            title="30 m DSM Smoothing & Partial National DEM Coverage",
            description=(
                "Only Mugla and Rize pilot GLO-30 tiles exist locally. Even at 30 m, Copernicus DEM "
                "is a DSM (includes trees) that smooths narrow gullies, cornices, and micro-convexities."
            ),
            mitigation_phase="AV-1 / AV-4",
        ),
        AvalancheLimitationEntry(
            limitation_id="AV0-LIM-005",
            category="REMOTE_SENSING",
            severity="HIGH",
            title="Cloud Cover (Optical) & SAR Layover/Shadow in Steep Alpine Terrain",
            description=(
                "MODIS/Sentinel-2 are obstructed by winter storm clouds; Sentinel-1 C-band SAR "
                "suffers geometric layover/shadow in steep Turkish valleys and limited dry-snow sensitivity."
            ),
            mitigation_phase="AV-3 / AV-6",
        ),
        AvalancheLimitationEntry(
            limitation_id="AV0-LIM-006",
            category="THRESHOLDS_AND_STANDARDS",
            severity="HIGH",
            title="Foreign Avalanche Warning Thresholds Not Validated for Turkiye",
            description=(
                "EAWS (European Alpine) danger matrices and empirical snowfall/wind thresholds are "
                "scientific references ONLY and must NEVER be presented as validated official Turkish thresholds."
            ),
            mitigation_phase="AV-5 / AV-8",
        ),
        AvalancheLimitationEntry(
            limitation_id="AV0-LIM-007",
            category="INSTITUTIONAL_BOUNDARY",
            severity="CRITICAL",
            title="Strict Separation from Sovereign Official Avalanche Warnings",
            description=(
                "AFET360 is an independent scientific research platform. Official public avalanche "
                "warnings belong solely to AFAD, MGM, and Governorships (official_avalanche_warning=false)."
            ),
            mitigation_phase="Permanent Platform Invariant",
        ),
    )
