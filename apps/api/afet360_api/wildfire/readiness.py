"""Phase 4A.5 multi-year scientific data quality & model training readiness evaluator."""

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
) -> dict[str, Any]:
    """Compute reasoned Software Pipeline Readiness vs Scientific Training Readiness verdict.

    Never marks TRAINING_READY merely from high row counts.
    """
    years_viirs = sorted(thermal_inventory.get("by_year_inside_aoi", {}).keys())
    years_era5 = era5_summary.get("years_covered", [])
    pixel_cloud_acquired = bool(coverage_pilot.get("pixel_level_cloud_mask_acquired", False))
    as_of_forecast_count = int(historical_forecast_pilot.get("as_of_eligible_count", 0))

    blockers: list[dict[str, str]] = []
    if not pixel_cloud_acquired:
        blockers.append(
            {
                "gate": "OBSERVATION_COVERAGE_AND_CLOUD_MASK",
                "status": "BLOCKED_USER_ACTION",
                "reason": (
                    "VIIRS L2 cloud mask (CLDMSK_L2_VIIRS_*) and active fire/geolocation pixels "
                    "require a free NASA Earthdata Login token. Without pixel-level cloud/swath "
                    "proof, ObservationCoverage remains UNKNOWN and OBSERVED_NEGATIVE training "
                    "labels cannot be scientifically generated."
                ),
            }
        )
    if as_of_forecast_count == 0:
        blockers.append(
            {
                "gate": "HISTORICAL_AS_OF_FORECAST_PUBLICATION_EVIDENCE",
                "status": "BLOCKED_SCIENTIFIC_EVIDENCE",
                "reason": (
                    "ERA5 reanalysis is retrospective (as_of_eligible=false). Open-Meteo "
                    "Historical Forecast (2021-2025) and Previous Runs (2024-2025, 24/48/72h) "
                    "lack independent provider publication timestamps, so strict as-of NWP "
                    "evaluation (H5) cannot yet be executed without prospective logging or "
                    "verified archive publication metadata."
                ),
            }
        )

    # Software pipeline readiness vs Scientific training readiness (strictly separated!)
    software_pipeline_ready = (
        len(years_viirs) >= 8
        and len(years_era5) >= 8
        and worldcover_summary.get("primary_grid_count") == 229
        and worldcover_summary.get("sensitivity_grid_count") == 813
    )
    scientific_training_readiness = (
        "TRAINING_READY"
        if (software_pipeline_ready and not blockers)
        else "NOT_TRAINING_READY_BLOCKED_BY_COVERAGE_AND_AS_OF_GATES"
    )

    report = {
        "evaluated_at_utc": datetime.now(UTC).isoformat(),
        "software_pipeline_readiness": "READY" if software_pipeline_ready else "PARTIAL",
        "scientific_training_readiness": scientific_training_readiness,
        "retrospective_exploratory_readiness": (
            "READY_FOR_PHASE_4B_EVENT_GROUPING_AND_REANALYSIS_FWI_DESIGN"
            if software_pipeline_ready
            else "NOT_READY"
        ),
        "strict_as_of_supervised_training_readiness": "BLOCKED",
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
            "era5_reanalysis_years_covered": len(years_era5),
            "era5_overall_completeness_pct": era5_summary.get("overall_completeness_pct", 0.0),
            "historical_forecast_years_probed": sorted(
                historical_forecast_pilot.get("historical_forecast_stitched_2021_2025", {}).keys()
            ),
            "previous_runs_years_probed_24_48_72h": sorted(
                historical_forecast_pilot.get("previous_runs_24_48_72h_2024_2025", {}).keys()
            ),
            "as_of_eligible_records": as_of_forecast_count,
            "cmr_coverage_granules_matched": coverage_pilot.get("total_cmr_granules_matched", 0),
            "pixel_cloud_fire_mask_acquired": pixel_cloud_acquired,
            "effis_burned_area_pilot_status": effis_pilot.get("status"),
            "effis_burned_area_pilot_features": effis_pilot.get("feature_count", 0),
            "land_cover_acquired": worldcover_summary.get("primary_grid_count") == 229,
            "land_sea_mask_candidate_created": bool(
                worldcover_summary.get("land_sea_mask_candidate")
            ),
            "ndvi_evi_cmr_feasibility_verified": bool(
                coverage_pilot.get("ndvi_evi_feasibility")
            ),
            "negative_training_labels_generated": 0,
            "research_predictions_generated": 0,
            "fwi_computed": False,
            "models_trained": 0,
        },
        "blocking_scientific_gates": blockers,
        "scientific_integrity_warnings": [
            "Thermal detection counts are NOT independent fire event counts.",
            "ObservationCoverage remains UNKNOWN across all cells/dates until L2 pixel cloud/swath evidence is acquired.",
            "ESA WorldCover 2021 is static (reference year 2021) and NOT as-of eligible for 2018-2021.",
            "Copernicus DEM GLO-30 (Phase 3C) is a 2011-2015 DSM on EGM2008, not a bare-earth DTM.",
        ],
    }
    write_atomic_json(output_path, report)
    return report
