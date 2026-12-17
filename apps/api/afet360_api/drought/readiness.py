"""DROUGHT-0: Honest Scientific Readiness, Geography Overview & Model Status Builders."""

from __future__ import annotations

from .contracts import (
    DROUGHT_CONTRACT_VERSION,
    DroughtDataQuality,
    DroughtReadiness,
)


def build_drought_readiness() -> DroughtReadiness:
    """Return honest, evidence-based DROUGHT-0 readiness (never claims MODEL_READY or baseline_frozen=true)."""
    return DroughtReadiness(
        baseline_frozen=False,
        ghcn_strict_wmo_prcp_baseline_eligible="0/59",
        era5_national_baseline_packages="0/105",
        era5_smoke_status="3/3",
        snwd_is_not_swe=True,
        met9_t2m_wind_not_precip_verification=True,
        blockers=(
            "ERA5 1991-2020 national climatology baseline_frozen=false (0/105 national packages; MET-3 daily smoke 3/3).",
            "GHCN-Daily 59 Turkiye stations have 0/59 strict WMO PRCP baseline eligibility (homogenization NOT_APPLIED).",
            "ERA5-Land soil moisture (swvl1..4), radiation, humidity, runoff, and SWE not yet acquired (deferred to DROUGHT-1/3/4/6).",
            "Satellite vegetation/thermal archives (MODIS NDVI/EVI/LST, SMAP, GRACE) not acquired in DROUGHT-0.",
            "Turkiye 25 hydrographic river basin geometries not yet ingested (feasibility only in DROUGHT-0).",
            "MGM/DSI official station, streamflow, reservoir, and groundwater archives are BLOCKED_PERMISSION_REQUIRED.",
            "No drought ML/statistical forecasting model trained (MODEL_NOT_TRAINED, NOT_MODEL_READY, forecast_active=false).",
        ),
    )


def build_drought_data_quality_assessments() -> tuple[DroughtDataQuality, ...]:
    """Static metadata quality register reflecting verified meteorology archive reuse and DROUGHT-0 blockers."""
    return (
        DroughtDataQuality(
            assessment_id="dr0_dq_ghcn_daily_59",
            source_dataset_id="noaa_ghcn_daily",
            source_revision="met3_59_stations_readonly",
            completeness_fraction=None,
            missing_months_count=0,
            spatial_coverage_turkiye_fraction=round(54.0 / 81.0, 4),
            homogenization_applied=False,
            baseline_eligible=False,
            quality_status="PARTIAL_WITH_LIMITATIONS",
            limitations=(
                "0/59 stations pass strict WMO-No.1203 PRCP 1991-2020 baseline eligibility.",
                "Covers 54/81 provinces unevenly; homogenization NOT_APPLIED.",
                "SNWD is snow depth (43/59 stations), NOT Snow Water Equivalent (SWE); SNOW is 0/59.",
            ),
        ),
        DroughtDataQuality(
            assessment_id="dr0_dq_isd_7_pilot",
            source_dataset_id="noaa_isd_global_hourly",
            source_revision="met1_7_stations_2023_2024",
            completeness_fraction=None,
            missing_months_count=0,
            spatial_coverage_turkiye_fraction=round(7.0 / 81.0, 4),
            homogenization_applied=False,
            baseline_eligible=False,
            quality_status="INSUFFICIENT_BLOCKED",
            limitations=(
                "Only 7 stations and 2 years (14 station-years); cannot support climatological drought baseline.",
                "MET-9R proved strong 12Z (99.1%) vs 00Z (34.5%; Siirt 0%) observation availability selection bias.",
            ),
        ),
        DroughtDataQuality(
            assessment_id="dr0_dq_era5_national",
            source_dataset_id="era5_single_levels_daily",
            source_revision="met3r_smoke_2_of_3",
            completeness_fraction=0.0,
            missing_months_count=420,
            spatial_coverage_turkiye_fraction=0.0,
            homogenization_applied=False,
            baseline_eligible=False,
            quality_status="NOT_ACQUIRED",
            limitations=(
                "Smoke gate 2/3 (tmax, tmin verified; prcp queued); national 105-package production 0/105.",
                "baseline_frozen=false strictly preserved.",
            ),
        ),
        DroughtDataQuality(
            assessment_id="dr0_dq_met9_nwp_boundary",
            source_dataset_id="ecmwf_seas5_c3s_seasonal",
            source_revision="not_acquired_dr0",
            completeness_fraction=0.0,
            missing_months_count=0,
            spatial_coverage_turkiye_fraction=0.0,
            homogenization_applied=False,
            baseline_eligible=False,
            quality_status="NOT_ACQUIRED",
            limitations=(
                "MET-9 verified short-range GFS/GEFS T2m and Wind only (NOT precipitation, NOT seasonal drought).",
                "Seasonal SEAS5 drought forecasting deferred to DROUGHT-9.",
            ),
        ),
    )


def build_drought_geography_overview() -> dict[str, object]:
    """Read-only geographic & hydrological scope overview (reuses 81 provinces, no bulk basin download in DR-0)."""
    return {
        "country": "Turkiye",
        "admin_provinces_reused_readonly": 81,
        "admin_boundary_source": "geoBoundaries ADM1 TUR (reused read-only from Meteorology MET-1; 780,043.46 km2)",
        "hydrographic_basins_turkiye_count": 25,
        "hydrographic_basin_geometry_status": "FEASIBILITY_ONLY_NOT_INGESTED_IN_DR0",
        "hydrographic_basin_candidate_open_sources": [
            {
                "source_id": "hydrosheds_hydrobasins_v1c",
                "provider": "WWF / HydroSHEDS (Lehner & Grill 2013)",
                "license": "Free for academic/non-commercial research (commercial requires permission)",
                "coverage": "Global nested sub-basins (Levels 4-8 cover Turkiye's 25 major basins)",
            },
            {
                "source_id": "eea_ecrins_catchments",
                "provider": "European Environment Agency (EEA)",
                "license": "EEA Open Reuse (verify exact eastern Turkiye coverage before acquisition)",
                "coverage": "Conditional over eastern Turkiye; verify in DROUGHT-1",
            },
            {
                "source_id": "turkiye_official_25_havza_tarim_orman",
                "provider": "T.C. Tarim ve Orman Bakanligi / Su Yonetimi Genel Mudurlugu (SYGM)",
                "license": "Institutional terms verification required before ingestion",
                "coverage": "Authoritative 25 Turkish hydrographic basins",
            },
        ],
        "spatial_stratification_dimensions": [
            "25 Turkiye hydrographic basins (Firat-Dicle, Kizilirmak, Sakarya, Konya Closed Basin, Gediz, Buyuk Menderes, Seyhan, Ceyhan, etc.)",
            "81 administrative provinces (read-only reuse from Meteorology)",
            "Agricultural regions & land-use classes (CORINE Land Cover 211 non-irrigated vs 212 permanently irrigated)",
            "Snow-storage mountain zones & elevation bands (Eastern Anatolia, Taurus, Pontic ranges)",
            "Native meteorological grids (ERA5 0.25 deg, ERA5-Land 0.10 deg)",
            "Native soil-moisture grids (ERA5-Land 0.10 deg, SMAP 9 km, ESA CCI 0.25 deg)",
            "Native satellite grids (MODIS 250m/1km/0.05deg, Sentinel-2 10m, Landsat 30m)",
            "Equal-area research grids (EPSG:3035 / provisional 10 km grid — NOT declared final drought resolution)",
        ],
        "provisional_10km_grid_is_final_drought_resolution": False,
        "resampling_increases_true_resolution": False,
        "method_version": DROUGHT_CONTRACT_VERSION,
    }
