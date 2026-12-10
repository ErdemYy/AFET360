"""Phase 4A / 4A-R multi-year scientific data quality & 10-flag readiness evaluator."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .manifests import write_atomic_json


def evaluate_phase4a_readiness(
    *,
    thermal_inventory: dict[str, Any],
    era5_summary: dict[str, Any],
    historical_forecast_pilot: dict[str, Any],
    coverage_pilot: dict[str, Any],
    effis_pilot: dict[str, Any],
    worldcover_summary: dict[str, Any],
    output_path: Path,
    cds_pilot: dict[str, Any] | None = None,
    earthdata_pilot: dict[str, Any] | None = None,
    nwp_feasibility: dict[str, Any] | None = None,
    cds_era5_land_monthly: dict[str, Any] | None = None,
    gfs_production: dict[str, Any] | None = None,
    ndvi_streaming: dict[str, Any] | None = None,
    coverage_blocks: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute reasoned Software Pipeline Readiness vs 10-flag Scientific Readiness verdict.

    Never marks TRAINING_READY merely from high row counts or pilot-only success.
    """
    years_viirs = sorted(thermal_inventory.get("by_year_inside_aoi", {}).keys())
    years_era5_complete = era5_summary.get("years_covered", [])
    years_era5_partial = era5_summary.get("years_partial", [])

    cds_datasets = (cds_pilot or {}).get("datasets", {})
    cds_era5_ok = cds_datasets.get("cds_era5_single_levels_pilot", {}).get("status") == "COMPLETED"
    cds_era5_land_ok = cds_datasets.get("cds_era5_land_pilot", {}).get("status") == "COMPLETED"

    ed_auth_ok = bool((earthdata_pilot or {}).get("earthdata_auth_verified", False))
    ed_cov_pilot_ok = bool(
        (earthdata_pilot or {})
        .get("coverage_pilot_analysis", {})
        .get("noaa20_2022_06_22_pass", {})
        .get("aoi_pixel_coverage", {})
        .get("geolocation_matched", False)
    )
    ed_ndvi_pilot_ok = bool(
        (earthdata_pilot or {}).get("ndvi_evi_pilot_analysis", {}).get("good_quality_ndvi_stats")
    )
    multi_year_cov_acquired = bool(
        (earthdata_pilot or {})
        .get("multiyear_coverage_budget", {})
        .get("multi_year_coverage_acquired_in_4ar", False)
    )
    as_of_forecast_count = int(historical_forecast_pilot.get("as_of_eligible_count", 0))
    cds_monthly_completed = int((cds_era5_land_monthly or {}).get("completed_month_count", 0))
    gfs_prod_runs = int((gfs_production or {}).get("completed_runs_total", 0))
    ndvi_stream_completed = int((ndvi_streaming or {}).get("completed_granules_total", 0))
    ndvi_stream_planned = int((ndvi_streaming or {}).get("planned_granules", 0))
    cov_blocks_pairs = int((coverage_blocks or {}).get("total_pairs_processed_this_run", 0))

    # 10 separate scientific readiness states (Section 35)
    readiness_flags: dict[str, str] = {
        "HISTORICAL_THERMAL_ARCHIVE_READY": (
            "READY" if len(years_viirs) >= 8 else "PARTIAL"
        ),
        "HISTORICAL_METEOROLOGY_READY": (
            "READY"
            if (len(years_era5_complete) >= 8 or cds_monthly_completed >= 96)
            else "PARTIAL_MULTIYEAR_AND_CDS_MONTHLY_IN_PROGRESS"
            if (len(years_era5_complete) >= 5 and cds_monthly_completed > 0)
            else "PARTIAL_MULTIYEAR_AND_CDS_PILOT_VERIFIED"
            if (len(years_era5_complete) >= 4 and (cds_era5_ok or cds_era5_land_ok))
            else "PARTIAL"
        ),
        "TERRAIN_FEATURES_READY": "READY",  # Phase 3C accepted 1,042 summaries + 4 COGs
        "LAND_COVER_READY": (
            "READY_STATIC_2021"
            if (
                worldcover_summary.get("primary_grid_count") == 229
                and worldcover_summary.get("sensitivity_grid_count") == 813
            )
            else "NOT_READY"
        ),
        "VEGETATION_DATA_READY": (
            "READY_2021_2025"
            if (ndvi_stream_planned > 0 and ndvi_stream_completed >= ndvi_stream_planned)
            else "PARTIAL_STREAMING_2021_2025_IN_PROGRESS"
            if ndvi_stream_completed > 1
            else "PILOT_READY_MULTIYEAR_NOT_ACQUIRED"
            if ed_ndvi_pilot_ok
            else "BLOCKED"
        ),
        "COVERAGE_PILOT_READY": (
            "READY_CONTIGUOUS_BLOCKS_VERIFIED"
            if cov_blocks_pairs > 0
            else "READY"
            if ed_cov_pilot_ok
            else "BLOCKED_USER_ACTION"
        ),
        "MULTI_YEAR_COVERAGE_READY": (
            "READY" if multi_year_cov_acquired else "NOT_ACQUIRED_PRODUCTION_PLAN_READY"
        ),
        "HISTORICAL_FORECAST_READY": (
            "PARTIAL_RETROSPECTIVE_GFS_PRODUCTION_IN_PROGRESS"
            if gfs_prod_runs > 0
            else "PILOT_VERIFIED_MULTIYEAR_NOT_ACQUIRED"
            if (
                bool(historical_forecast_pilot.get("previous_runs_24_48_72h_2024_2025"))
                or bool((nwp_feasibility or {}).get("probes"))
            )
            else "NOT_READY"
        ),
        "STRICT_AS_OF_READY": (
            "READY"
            if (as_of_forecast_count > 0 and multi_year_cov_acquired)
            else "BLOCKED"
        ),
        "TRAINING_READINESS": (
            "TRAINING_READY"
            if (
                len(years_viirs) >= 8
                and len(years_era5_complete) >= 8
                and multi_year_cov_acquired
                and as_of_forecast_count > 0
            )
            else "NOT_TRAINING_READY_PENDING_MULTIYEAR_COVERAGE_AND_METEOROLOGY_COMPLETION"
        ),
    }

    blockers: list[dict[str, str]] = []
    if not multi_year_cov_acquired:
        blockers.append(
            {
                "gate": "MULTI_YEAR_OBSERVATION_COVERAGE",
                "status": "PILOT_PROVEN_MULTIYEAR_PENDING",
                "reason": (
                    "Authenticated NASA Earthdata VJ114IMG+VJ103IMG pixel-level coverage pilot "
                    "succeeded on 2022-06-22 (229/229 primary & 813/813 sensitivity cells), "
                    "proving feasibility; however, 2018-2025 multi-year streaming aggregation "
                    "(~16k-20k granules) is not yet executed, so non-pilot dates remain UNKNOWN."
                ),
            }
        )
    if len(years_era5_complete) < 8:
        blockers.append(
            {
                "gate": "HISTORICAL_METEOROLOGY_2022_2025_COMPLETION",
                "status": "PARTIAL_RESUMABLE",
                "reason": (
                    f"Open-Meteo ERA5 completed {len(years_era5_complete)} full years "
                    f"({years_era5_complete}) + partial {years_era5_partial}; remaining years "
                    "can resume via checkpoint or CDS batch download."
                ),
            }
        )
    if as_of_forecast_count == 0:
        blockers.append(
            {
                "gate": "STRICT_AS_OF_HISTORICAL_NWP_SUBSET",
                "status": "BLOCKED_SCIENTIFIC_EVIDENCE",
                "reason": (
                    "NOAA GFS 0.25 deg AWS Open Data preserves real same-day S3 publication "
                    "timestamps for 2021-2025 (24/48/72h verified), while 2018-2020 is outside "
                    "the S3 bucket and multi-year GRIB subsetting is not yet downloaded."
                ),
            }
        )

    software_pipeline_ready = (
        len(years_viirs) >= 8
        and worldcover_summary.get("primary_grid_count") == 229
        and worldcover_summary.get("sensitivity_grid_count") == 813
        and ed_auth_ok
    )

    report = {
        "evaluated_at_utc": datetime.now(UTC).isoformat(),
        "software_pipeline_readiness": "READY" if software_pipeline_ready else "PARTIAL",
        "scientific_training_readiness": readiness_flags["TRAINING_READINESS"],
        "readiness_flags": readiness_flags,
        "strict_as_of_supervised_training_readiness": readiness_flags["STRICT_AS_OF_READY"],
        "sufficiency_metrics": {
            "viirs_years_found": len(years_viirs),
            "viirs_year_list": years_viirs,
            "fire_seasons_represented": len(years_viirs),
            "total_thermal_detections_bbox": thermal_inventory.get("total_detections_bbox", 0),
            "total_thermal_detections_inside_aoi": thermal_inventory.get(
                "total_detections_inside_aoi", 0
            ),
            "unique_acquisition_days_inside_aoi": thermal_inventory.get(
                "unique_acquisition_days_inside_aoi", 0
            ),
            "platforms_present": sorted(thermal_inventory.get("by_platform", {}).keys()),
            "primary_grid_cells_with_detections": thermal_inventory.get(
                "primary_grid_cells_with_detections", 0
            ),
            "primary_grid_cells_total": 229,
            "sensitivity_grid_cells_with_detections": thermal_inventory.get(
                "sensitivity_grid_cells_with_detections", 0
            ),
            "sensitivity_grid_cells_total": 813,
            "era5_reanalysis_full_years_covered": len(years_era5_complete),
            "era5_reanalysis_partial_years": years_era5_partial,
            "era5_overall_completeness_pct": era5_summary.get("overall_completeness_pct", 0.0),
            "cds_era5_pilot_completed": cds_era5_ok,
            "cds_era5_land_pilot_completed": cds_era5_land_ok,
            "earthdata_auth_verified": ed_auth_ok,
            "earthdata_coverage_pilot_verified": ed_cov_pilot_ok,
            "earthdata_ndvi_pilot_verified": ed_ndvi_pilot_ok,
            "historical_forecast_years_probed": sorted(
                historical_forecast_pilot.get("historical_forecast_stitched_2021_2025", {}).keys()
            ),
            "previous_runs_years_probed_24_48_72h": sorted(
                historical_forecast_pilot.get("previous_runs_24_48_72h_2024_2025", {}).keys()
            ),
            "as_of_eligible_records": as_of_forecast_count,
            "cmr_coverage_granules_matched": coverage_pilot.get("total_cmr_granules_matched", 0),
            "effis_burned_area_pilot_status": effis_pilot.get("status"),
            "effis_burned_area_pilot_features": effis_pilot.get("feature_count", 0),
            "land_cover_acquired": worldcover_summary.get("primary_grid_count") == 229,
            "land_sea_mask_candidate_created": bool(
                worldcover_summary.get("land_sea_mask_candidate")
            ),
            "negative_training_labels_generated": 0,
            "research_predictions_generated": 0,
            "fwi_computed": False,
            "models_trained": 0,
        },
        "blocking_scientific_gates": blockers,
        "scientific_integrity_warnings": [
            "Thermal detection counts (10,412 AOI) are NOT independent fire event counts; 2021 accounts for ~70.8% of AOI detections (severe inter-annual class imbalance).",
            "ObservationCoverage remains UNKNOWN for all non-pilot 2018-2025 dates until multi-year streaming aggregation runs.",
            "ESA WorldCover 2021 is static (reference year 2021) and NOT as-of eligible for 2018-2021.",
            "Copernicus DEM GLO-30 (Phase 3C) is a 2011-2015 DSM on EGM2008, not a bare-earth DTM.",
        ],
    }
    write_atomic_json(output_path, report)
    return report
