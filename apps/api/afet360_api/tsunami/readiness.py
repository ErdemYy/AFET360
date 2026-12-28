"""TSUNAMI-0: Honest Scientific Readiness, National Coastal Geography, Quality & Limitations Builders."""

from __future__ import annotations

from . import IMMUTABLE_TSUNAMI_STATUS
from .contracts import (
    CANONICAL_HISTORICAL_EVENT_FIELD_COUNT,
    CANONICAL_HISTORICAL_EVENT_FIELD_NAMES,
    TSUNAMI_CONTRACT_VERSION,
    TsunamiDataQualityRecord,
    TsunamiLimitationEntry,
)
from .method_registry import TSUNAMI_METHOD_REGISTRY
from .source_registry import TSUNAMI_SOURCE_REGISTRY
from .taxonomy import (
    TSUNAMI_CROSS_HAZARD_HANDOFFS,
    TSUNAMI_PRODUCT_SEPARATION_REGISTRY,
    TSUNAMI_TAXONOMY_REGISTRY,
)
from .variable_registry import TSUNAMI_VARIABLE_REGISTRY

# 28 coastal provinces of Turkiye derived from verified 81-province national administrative geography
# (geoBoundaries ADM1 TUR, reused read-only from MET-1; exact marine coastline polygons verified in TSUNAMI-1).
TURKIYE_COASTAL_PROVINCE_CODES: tuple[str, ...] = (
    "TR-01",  # Adana (Eastern Mediterranean)
    "TR-07",  # Antalya (Eastern Mediterranean)
    "TR-08",  # Artvin (Black Sea)
    "TR-09",  # Aydin (Aegean Sea)
    "TR-10",  # Balikesir (Marmara Sea & Aegean Sea)
    "TR-16",  # Bursa (Marmara Sea)
    "TR-17",  # Canakkale (Marmara Sea, Dardanelles & Aegean Sea)
    "TR-22",  # Edirne (Aegean Sea)
    "TR-28",  # Giresun (Black Sea)
    "TR-31",  # Hatay (Eastern Mediterranean)
    "TR-33",  # Mersin (Eastern Mediterranean)
    "TR-34",  # Istanbul (Black Sea, Bosphorus & Marmara Sea)
    "TR-35",  # Izmir (Aegean Sea)
    "TR-37",  # Kastamonu (Black Sea)
    "TR-39",  # Kirklareli (Black Sea)
    "TR-41",  # Kocaeli (Black Sea & Marmara Sea)
    "TR-48",  # Mugla (Aegean Sea & Eastern Mediterranean)
    "TR-52",  # Ordu (Black Sea)
    "TR-53",  # Rize (Black Sea)
    "TR-54",  # Sakarya (Black Sea)
    "TR-55",  # Samsun (Black Sea)
    "TR-57",  # Sinop (Black Sea)
    "TR-59",  # Tekirdag (Marmara Sea)
    "TR-61",  # Trabzon (Black Sea)
    "TR-67",  # Zonguldak (Black Sea)
    "TR-74",  # Bartin (Black Sea)
    "TR-77",  # Yalova (Marmara Sea)
    "TR-81",  # Duzce (Black Sea)
)


def build_tsunami_overview() -> dict[str, object]:
    """High-level honest overview of AFET360 TSUNAMI-0 scientific foundation."""
    return {
        "module": "tsunami",
        "title": "AFET360 Turkiye National Tsunami Research Module — TSUNAMI-0 Foundation",
        **IMMUTABLE_TSUNAMI_STATUS,
        "contract_version": TSUNAMI_CONTRACT_VERSION,
        "scope_summary": (
            "Scientific and technical foundation for Turkiye's national tsunami research module "
            "(TSUNAMI-0 + TSUNAMI-0R contract hardening): 26-concept taxonomy, 8 non-substitutable "
            "product classes, 23 fail-closed data sources with 10-state access accounting, 28 "
            "vertical-datum-guarded physical variables, 13 physical/numerical methods, canonical "
            f"{CANONICAL_HISTORICAL_EVENT_FIELD_COUNT}-field historical tsunami event contract, "
            "81-province & 7-coastal-system geography architecture (provisional 28-province coastal "
            "classification pending TSUNAMI-1 geometric verification), 4 read-only cross-hazard "
            "handoffs, and additive tsunami schema."
        ),
        "out_of_scope_in_ts0": [
            "National or regional numerical wave propagation simulation execution",
            "Live tsunami early warning or operational bulletins (sovereign KOERI-RETMC/AFAD/NEAMTWS mandate)",
            "Earthquake exact time/location prediction",
            "Machine learning training, probability calibration, or casualty/damage/loss estimation",
            "Bulk bathymetry/DEM/catalog acquisition (>20 MiB prohibited; TS0 metadata probes = 7,217 B)",
            "Frontend UI development (apps/web/ changes = 0)",
        ],
        "product_separation": [
            p.model_dump(mode="json") for p in TSUNAMI_PRODUCT_SEPARATION_REGISTRY
        ],
        "registry_counts": {
            "scientific_concepts": len(TSUNAMI_TAXONOMY_REGISTRY),
            "product_classes": len(TSUNAMI_PRODUCT_SEPARATION_REGISTRY),
            "data_sources": len(TSUNAMI_SOURCE_REGISTRY),
            "physical_variables": len(TSUNAMI_VARIABLE_REGISTRY),
            "scientific_methods": len(TSUNAMI_METHOD_REGISTRY),
            "cross_hazard_handoffs": len(TSUNAMI_CROSS_HAZARD_HANDOFFS),
        },
    }


def build_tsunami_geography_overview() -> dict[str, object]:
    """National 81-province & 7-coastal-system geography with strict coverage separation."""
    return {
        "country": "Turkiye",
        "national_admin_infrastructure_preserved": True,
        "admin_provinces_total": 81,
        "coastal_provinces_count": len(TURKIYE_COASTAL_PROVINCE_CODES),
        "coastal_province_classification_status": "PROVISIONAL_COASTAL_PROVINCE_CLASSIFICATION",
        "coastal_province_classification_note": (
            "Fixed 28-province list is provisional until verified against real marine coastline "
            "intersection geometry in TSUNAMI-1; discrepancies will be reported transparently."
        ),
        "interior_provinces_count": 81 - len(TURKIYE_COASTAL_PROVINCE_CODES),
        "coastal_province_codes": list(TURKIYE_COASTAL_PROVINCE_CODES),
        "admin_boundary_source": (
            "geoBoundaries ADM1 TUR (reused read-only from MET-1; coastal intersection geometry "
            "to be formally computed and audited in TSUNAMI-1)"
        ),
        "interior_provinces_assigned_zero_risk_or_safe": False,
        "interior_province_status": "NO_DIRECT_MARINE_COASTLINE_UNASSESSED_FOR_MARINE_EXPOSURE",
        "coverage_layers_strictly_separated": {
            "national_architectural_scope": "All 81 provinces and all 7 coastal/transboundary marine systems",
            "actual_bathymetry_coverage_ts0": "0% acquired (GEBCO/EMODnet verified reachable, deferred to TSUNAMI-1)",
            "actual_coastal_dem_coverage_ts0": "Partial local pilot reuse only (Mugla 6 tiles + Rize 2 tiles Copernicus GLO-30)",
            "high_resolution_pilot_coverage_ts0": "0% bare-earth coastal LiDAR / nearshore multibeam",
            "scientific_model_coverage_ts0": "0% (zero simulations executed in TSUNAMI-0)",
        },
        "coastal_and_source_systems": [
            {
                "system_id": "marmara_sea",
                "name_tr": "Marmara Denizi",
                "coastal_provinces": [
                    "TR-10",
                    "TR-16",
                    "TR-17",
                    "TR-34",
                    "TR-41",
                    "TR-59",
                    "TR-77",
                ],
                "primary_tsunami_mechanisms": [
                    "Submarine earthquakes along North Anatolian Fault (NAF) branches",
                    "Earthquake-triggered submarine landslides in Cinarcik, Central, and Tekirdag basins",
                ],
                "ts0_data_status": "DESIGN_ONLY_DEFERRED_TO_TS1",
            },
            {
                "system_id": "istanbul_strait_bosphorus",
                "name_tr": "İstanbul Boğazı",
                "coastal_provinces": ["TR-34"],
                "primary_tsunami_mechanisms": [
                    "Wave entry, channeling, and resonance from Marmara Sea or Black Sea tsunamis",
                    "Local submarine slope instability",
                ],
                "ts0_data_status": "DESIGN_ONLY_DEFERRED_TO_TS1_REQUIRES_HIGH_RES_BATHYMETRY",
            },
            {
                "system_id": "canakkale_strait_dardanelles",
                "name_tr": "Çanakkale Boğazı",
                "coastal_provinces": ["TR-17"],
                "primary_tsunami_mechanisms": [
                    "Wave propagation and strait funneling between Aegean Sea and Marmara Sea",
                    "Local NAF Ganos / Saros seismic sources",
                ],
                "ts0_data_status": "DESIGN_ONLY_DEFERRED_TO_TS1_REQUIRES_HIGH_RES_BATHYMETRY",
            },
            {
                "system_id": "aegean_sea",
                "name_tr": "Ege Denizi",
                "coastal_provinces": [
                    "TR-09",
                    "TR-10",
                    "TR-17",
                    "TR-22",
                    "TR-35",
                    "TR-48",
                ],
                "primary_tsunami_mechanisms": [
                    "Active normal/strike-slip submarine faults (e.g., 2020 Samos-Izmir, 2017 Bodrum-Kos, 1956 Amorgos)",
                    "Volcanic tsunami sources (Hellenic Volcanic Arc: Santorini, Kolumbo)",
                    "Meteotsunamis in enclosed bays",
                ],
                "ts0_data_status": "PARTIAL_LOCAL_DEM_PILOT_MUGLA_ONLY_BATHYMETRY_DEFERRED_TS1",
            },
            {
                "system_id": "eastern_mediterranean",
                "name_tr": "Doğu Akdeniz",
                "coastal_provinces": ["TR-01", "TR-07", "TR-31", "TR-33", "TR-48"],
                "primary_tsunami_mechanisms": [
                    "Hellenic Subduction Arc (e.g., AD 365 Crete, AD 1303 Rhodes)",
                    "Cyprus Arc & Florence Rise submarine earthquakes",
                    "Submarine landslides along Levantine/Antalya margins",
                ],
                "ts0_data_status": "PARTIAL_LOCAL_DEM_PILOT_MUGLA_ONLY_BATHYMETRY_DEFERRED_TS1",
            },
            {
                "system_id": "black_sea",
                "name_tr": "Karadeniz",
                "coastal_provinces": [
                    "TR-08",
                    "TR-28",
                    "TR-34",
                    "TR-37",
                    "TR-39",
                    "TR-41",
                    "TR-52",
                    "TR-53",
                    "TR-54",
                    "TR-55",
                    "TR-57",
                    "TR-61",
                    "TR-67",
                    "TR-74",
                    "TR-81",
                ],
                "primary_tsunami_mechanisms": [
                    "Thrust/reverse faults along Northern Anatolian & Caucasian/Crimean margins",
                    "Submarine landslides on steep Black Sea continental slope & canyons",
                    "Meteotsunamis",
                ],
                "ts0_data_status": "PARTIAL_LOCAL_DEM_PILOT_RIZE_ONLY_BATHYMETRY_DEFERRED_TS1",
            },
            {
                "system_id": "transboundary_tsunami_sources",
                "name_tr": "Sınır Ötesi Tsunami Kaynak Bölgeleri",
                "coastal_provinces": [],
                "primary_tsunami_mechanisms": [
                    "Hellenic Arc (Crete, Rhodes, Karpathos subduction trench)",
                    "Hellenic Volcanic Arc (Santorini, Kolumbo)",
                    "Cyprus Arc & Levantine Margin",
                    "Crimean / Caucasian / Bulgarian Black Sea margins",
                ],
                "ts0_data_status": "DESIGN_ONLY_DEFERRED_TO_TS1_TS2",
            },
        ],
    }


def build_tsunami_events_readiness() -> dict[str, object]:
    """Readiness report for the canonical historical tsunami event contract (TSUNAMI-0R reconciled)."""
    return {
        "phase": "TSUNAMI-0R",
        "contract_version": TSUNAMI_CONTRACT_VERSION,
        "inventory_status": "SCHEMA_DEFINED_ZERO_EVENTS_INGESTED",
        "persisted_verified_events_count": 0,
        "training_positive_labels_count": 0,
        "negative_label_count": 0,
        "canonical_field_count": CANONICAL_HISTORICAL_EVENT_FIELD_COUNT,
        "canonical_fields": list(CANONICAL_HISTORICAL_EVENT_FIELD_NAMES),
        "canonical_minimum_fields": [
            "event_id",
            "source_record_ids",
            "event_time_utc",
            "temporal_precision",
            "location",
            "spatial_precision",
            "source_mechanism",
            "associated_earthquake_id",
            "earthquake_magnitude",
            "magnitude_type",
            "verification_status",
            "observed_wave_height_m",
            "observed_runup_m",
            "inundation_distance_m",
            "observation_station_id",
            "evidence_reference",
            "source_dataset_id",
            "dataset_revision",
            "uncertainty_metadata",
            "provenance",
        ],
        "strict_invariants": {
            "missing_observations_stay_null": True,
            "unique_non_empty_source_record_ids_required": True,
            "earthquake_magnitude_alone_proves_tsunami": False,
            "station_id_alone_proves_wave_measurement": False,
            "boolean_flag_alone_proves_tsunami_verification": False,
            "structured_verification_evidence_required_for_verified": True,
            "year_only_records_fabricate_day_or_hour": False,
            "month_only_preserves_year_and_month": True,
            "ancient_records_require_explicit_calendar_system": True,
            "negative_sea_level_anomaly_and_drawdown_preserved": True,
            "multi_source_records_auto_merged": False,
            "earthquakes_without_tsunami_record_are_negative_labels": False,
            "real_vs_synthetic_strictly_separated": True,
        },
        "planned_acquisition_phase": "TSUNAMI-2",
    }


def build_tsunami_model_readiness() -> dict[str, object]:
    """Honest model readiness status enforcing all TSUNAMI-0 scientific boundaries."""
    return {
        **IMMUTABLE_TSUNAMI_STATUS,
        "source_deformation_engine_status": "DESIGN_ONLY_TS0_NOT_EXECUTED",
        "wave_propagation_engine_status": "DESIGN_ONLY_TS0_NOT_EXECUTED",
        "inundation_engine_status": "DESIGN_ONLY_TS0_NOT_EXECUTED",
        "travel_time_approximation_status": "DESIGN_ONLY_TS0_NOT_EARLY_WARNING",
        "critical_blockers": [
            "Regional bathymetry (GEBCO 15 arc-sec / EMODnet ~115 m) not yet acquired (planned TSUNAMI-1).",
            "Seamless vertical-datum reconciliation (MSL vs LAT vs EGM2008 vs TUDKA-99) not yet executed (planned TSUNAMI-1).",
            "High-resolution bare-earth coastal LiDAR DTM and harbor bathymetry are not openly available nationally.",
            "Canonical historical tsunami catalog (NOAA NCEI + audited open academic surveys) not yet ingested (planned TSUNAMI-2).",
            "Submarine landslide inventory and marine geotechnical parameters for Marmara/Black Sea are unavailable.",
            "No hydrodynamic solver (GeoClaw/COMCOT) has been executed or validated against 2020 Samos / 2017 Bodrum observations.",
        ],
    }


def build_tsunami_data_quality() -> tuple[TsunamiDataQualityRecord, ...]:
    """Honest data quality assessment across all tsunami data domains in TSUNAMI-0."""
    return (
        TsunamiDataQualityRecord(
            dimension="Bathymetry (GEBCO / EMODnet / ETOPO)",
            status="NOT_ACQUIRED_TS0",
            current_evidence="Official portals verified HTTP 200 (TLS verify=True); 0 B bulk rasters downloaded.",
            blocking_gap="Global/regional grids (~115-450 m) cannot resolve harbors, breakwaters, or Bosphorus/Dardanelles micro-bathymetry.",
        ),
        TsunamiDataQualityRecord(
            dimension="Coastal Topography & Vertical Datums",
            status="PARTIAL_REUSE_READONLY",
            current_evidence="6 Mugla + 2 Rize Copernicus GLO-30 tiles exist locally; EGM2008 orthometric DSM.",
            blocking_gap="DSM includes building/tree height bias; national coastal tiles & MSL/LAT/EGM2008 datum alignment deferred to TSUNAMI-1.",
        ),
        TsunamiDataQualityRecord(
            dimension="Historical Tsunami Inventory",
            status="NOT_ACQUIRED_TS0",
            current_evidence="NOAA NCEI REST API v1 verified HTTP 200 (7,030 B probe); canonical 20-field contract enforced.",
            blocking_gap="KOERI/AFAD institutional portals fail-closed; academic catalogs require per-paper license audit in TSUNAMI-2.",
        ),
        TsunamiDataQualityRecord(
            dimension="Tide Gauge & Sea-Level Observations",
            status="BLOCKED_LICENSE_OR_AUTH",
            current_evidence="IOC SLSMF, PSMSL, UHSLC verified HTTP 200; TUDES portal HTTP 200 (institutional restricted); CMEMS requires account; NOAA DART HTTP 404 & 0 Med buoys.",
            blocking_gap="No Mediterranean/Black Sea DART buoys exist; TUDES raw bulk archives require HGM protocol.",
        ),
        TsunamiDataQualityRecord(
            dimension="Coastal Exposure (OSM / WorldPop / GHSL / WorldCover)",
            status="PARTIAL_REUSE_READONLY",
            current_evidence="WorldPop 2020 TUR (19.56 MiB) & partial OSM/WorldCover pilots reusable read-only from AFET360.",
            blocking_gap="Residential population misses seasonal coastal tourism peaks; zero structural fragility/vulnerability data.",
        ),
    )


def build_tsunami_limitations() -> tuple[TsunamiLimitationEntry, ...]:
    """Structured scientific limitations register for TSUNAMI-0."""
    return (
        TsunamiLimitationEntry(
            limitation_id="TS0-LIM-001",
            severity="CRITICAL",
            category="BATHYMETRY_AND_DATUMS",
            summary="No bathymetry acquired in TSUNAMI-0; coarse global grids cannot resolve coastal inundation.",
            scientific_impact=(
                "GEBCO (~450 m) and EMODnet (~115 m) cannot resolve Turkish Straits, harbors, or "
                "overland flow. Vertical datum differences (MSL vs LAT vs EGM2008 vs TUDKA-99) "
                "can introduce systematic inundation errors if mixed."
            ),
            mitigation_phase="TSUNAMI-1 (bathymetry acquisition + explicit vertical datum reconciliation)",
        ),
        TsunamiLimitationEntry(
            limitation_id="TS0-LIM-002",
            severity="CRITICAL",
            category="SUBMARINE_LANDSLIDES",
            summary="Submarine landslide tsunamigenic sources (Marmara Sea & Black Sea) lack open geotechnical data.",
            scientific_impact=(
                "Earthquake-only Okada models can severely underestimate local tsunami hazard in "
                "basins where strike-slip earthquakes trigger submarine canyon slope failures."
            ),
            mitigation_phase="TSUNAMI-3 / Future marine geological collaboration",
        ),
        TsunamiLimitationEntry(
            limitation_id="TS0-LIM-003",
            severity="CRITICAL",
            category="OBSERVATIONAL_NETWORK",
            summary="Zero NOAA DART deep-ocean buoys exist in Mediterranean/Marmara/Black Sea; TUDES bulk archive is restricted.",
            scientific_impact=(
                "Near-field tsunamis in Marmara or Aegean can reach coastlines in 5-25 minutes; "
                "AFET360 has zero operational real-time wave confirmation or warning authority."
            ),
            mitigation_phase="TSUNAMI-2 (historical IOC/PSMSL research ingestion; sovereign warning remains KOERI/AFAD)",
        ),
        TsunamiLimitationEntry(
            limitation_id="TS0-LIM-004",
            severity="HIGH",
            category="HISTORICAL_CATALOG_COMPLETENESS",
            summary="Historical tsunami records are sparse, temporally imprecise, and suffer reporting bias.",
            scientific_impact=(
                "Pre-instrumental catalogs lack exact timestamps and uniform run-up surveys; "
                "absence of a historical tsunami record for an earthquake is NEVER a negative label."
            ),
            mitigation_phase="TSUNAMI-2 (NOAA NCEI + audited open-access field survey inventory)",
        ),
        TsunamiLimitationEntry(
            limitation_id="TS0-LIM-005",
            severity="HIGH",
            category="COASTAL_DSM_BIAS",
            summary="Copernicus DEM GLO-30 is a 30 m Digital Surface Model (DSM), not bare-earth coastal LiDAR DTM.",
            scientific_impact=(
                "Coastal buildings and vegetation elevate DSM pixels artificially, distorting modeled "
                "inundation pathways unless bare-earth coastal DTM is obtained."
            ),
            mitigation_phase="TSUNAMI-1 / TSUNAMI-5 (explicit DSM bias disclosure & pilot sensitivity)",
        ),
        TsunamiLimitationEntry(
            limitation_id="TS0-LIM-006",
            severity="HIGH",
            category="MODEL_AND_WARNING_BOUNDARY",
            summary="Zero hydrodynamic simulations executed; travel-time approximation is not early warning.",
            scientific_impact=(
                "MODEL_NOT_TRAINED, NOT_MODEL_READY, NOT_CALIBRATED. AFET360 cannot predict exact "
                "future earthquake times/locations and never issues official warnings or evacuation zones."
            ),
            mitigation_phase="TSUNAMI-4 / TSUNAMI-5 (scenario research & NTHMP/Samos/Bodrum validation)",
        ),
    )
