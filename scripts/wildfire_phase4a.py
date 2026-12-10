"""CLI orchestrator for AFET360 Phase 4A multi-year wildfire scientific data acquisition."""

from __future__ import annotations

import argparse
from datetime import date
import json
from pathlib import Path
from typing import Any

from afet360_api.operational.firms_catalog import FirmsSourceId
from afet360_api.wildfire.cds_client import (
    run_cds_era5_land_monthly_acquisition,
    run_cds_pilot,
)
from afet360_api.wildfire.coverage_feasibility import (
    run_coverage_and_ndvi_pilot,
    run_effis_burned_area_pilot,
)
from afet360_api.wildfire.coverage_streaming import (
    build_cmr_multiyear_granule_inventory,
    build_exact_seasonal_pairing_inventory,
    run_contiguous_coverage_validation_blocks,
    run_streaming_coverage_pilot,
)
from afet360_api.wildfire.earthdata_coverage import run_authenticated_earthdata_pilots
from afet360_api.wildfire.gfs_pilot import (
    audit_gfs_daily_archive_availability,
    run_noaa_gfs_grib2_pilot,
    run_noaa_gfs_production_acquisition,
)
from afet360_api.wildfire.grid import load_mugla_context
from afet360_api.wildfire.land_cover import acquire_and_process_worldcover
from afet360_api.wildfire.meteorology_archive import (
    acquire_era5_multiyear_reanalysis,
    acquire_historical_forecast_pilot,
)
from afet360_api.wildfire.nwp_feasibility import run_historical_nwp_feasibility
from afet360_api.wildfire.readiness import evaluate_phase4a_readiness
from afet360_api.wildfire.thermal_archive import (
    STANDARD_ARCHIVE_WINDOWS,
    acquire_viirs_standard_archive,
)
from afet360_api.wildfire.vegetation_aoi import (
    audit_vnp13a1_tile_coverage_and_inventory,
    compute_mugla_only_vnp13a1_stats,
    run_vnp13a1_streaming_acquisition,
)


def _load_env(path: Path = Path(".env")) -> dict[str, str]:
    env: dict[str, str] = {}
    if not path.is_file():
        return env
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s and not s.startswith("#") and "=" in s:
            k, v = s.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def _is_configured(val: str | None) -> bool:
    if not val:
        return False
    low = val.lower()
    return not (low.startswith("replace") or low.startswith("your_") or low in {"changeme", "todo", "none"})


def main() -> None:
    parser = argparse.ArgumentParser(description="AFET360 Phase 4A Wildfire Data Acquisition CLI")
    parser.add_argument(
        "stage",
        choices=[
            "pilot",
            "thermal",
            "meteorology",
            "coverage",
            "landcover",
            "cds-pilot",
            "cds-era5-land-monthly",
            "earthdata-pilot",
            "nwp-probe",
            "cmr-inventory",
            "cmr-seasonal-pairing",
            "streaming-pilot",
            "coverage-blocks",
            "gfs-pilot",
            "gfs-availability",
            "gfs-production",
            "ndvi-aoi",
            "ndvi-inventory",
            "ndvi-streaming",
            "readiness",
            "all",
        ],
        help="Acquisition or evaluation stage to run",
    )
    parser.add_argument(
        "--base-dir",
        type=Path,
        default=Path(".local/research/wildfire"),
        help="Local scientific storage root (ignored by Git and Graphify)",
    )
    parser.add_argument(
        "--max-months",
        type=int,
        default=None,
        help="Optional max monthly chunks to acquire in one controlled CDS run",
    )
    parser.add_argument(
        "--max-wall-seconds",
        type=float,
        default=600.0,
        help="Optional wall-clock safety limit in seconds for long-running stages",
    )
    parser.add_argument(
        "--months",
        type=str,
        default=None,
        help="Optional comma-separated YYYY-MM list for targeted CDS monthly acquisition",
    )
    parser.add_argument(
        "--start-date",
        type=str,
        default="2021-07-01",
        help="Start date (YYYY-MM-DD) for GFS production acquisition",
    )
    parser.add_argument(
        "--end-date",
        type=str,
        default="2021-07-31",
        help="End date (YYYY-MM-DD) for GFS production acquisition",
    )
    parser.add_argument(
        "--max-granules",
        type=int,
        default=None,
        help="Optional max granules for controlled VNP13A1 streaming acquisition",
    )
    parser.add_argument(
        "--max-pairs-per-block",
        type=int,
        default=None,
        help="Optional max pairs per contiguous VIIRS coverage block",
    )
    args = parser.parse_args()

    env = _load_env()
    firms_key = env.get("NASA_FIRMS_MAP_KEY") or env.get("AFET360_NASA_FIRMS_MAP_KEY") or ""
    earthdata_token = env.get("EARTHDATA_TOKEN") or env.get("NASA_EARTHDATA_TOKEN") or ""
    earthdata_ok = _is_configured(earthdata_token)

    raw_root = args.base_dir / "raw"
    proc_root = args.base_dir / "processed"
    man_root = args.base_dir / "manifests"

    ctx = load_mugla_context()
    print(
        f"Loaded Muğla AOI v1: primary={len(ctx.primary_cells)} cells, "
        f"sensitivity={len(ctx.sensitivity_cells)} cells, bounds={ctx.bounds_wgs84}"
    )

    if args.stage == "pilot":
        # Small 10-day real pilot before full multi-year acquisition
        pilot_sources: dict[FirmsSourceId, tuple[date, date]] = {
            "VIIRS_SNPP_SP": (date(2022, 6, 18), date(2022, 6, 27)),
            "VIIRS_NOAA20_SP": (date(2022, 6, 18), date(2022, 6, 27)),
        }
        inv = acquire_viirs_standard_archive(
            map_key=firms_key,
            ctx=ctx,
            raw_dir=raw_root / "pilot_firms",
            processed_dir=proc_root / "pilot",
            manifest_dir=man_root / "pilot",
            sources=pilot_sources,
        )
        print("PILOT VIIRS:", json.dumps({
            "bbox": inv["total_detections_bbox"],
            "inside_aoi": inv["total_detections_inside_aoi"],
            "by_product": inv["by_product"],
        }))
        return

    if args.stage in {"thermal", "all"}:
        inv = acquire_viirs_standard_archive(
            map_key=firms_key,
            ctx=ctx,
            raw_dir=raw_root / "firms",
            processed_dir=proc_root / "firms",
            manifest_dir=man_root,
            sources=STANDARD_ARCHIVE_WINDOWS,
        )
        print("THERMAL DONE:", json.dumps({
            "total_bbox": inv["total_detections_bbox"],
            "inside_aoi": inv["total_detections_inside_aoi"],
            "unique_days_aoi": inv["unique_acquisition_days_inside_aoi"],
            "primary_cells": inv["primary_grid_cells_with_detections"],
            "sensitivity_cells": inv["sensitivity_grid_cells_with_detections"],
            "by_year_inside_aoi": inv["by_year_inside_aoi"],
            "failed_chunks": len(inv.get("failed_chunks", [])),
        }))

    if args.stage in {"meteorology", "all"}:
        era5 = acquire_era5_multiyear_reanalysis(
            ctx=ctx,
            raw_dir=raw_root / "era5",
            processed_dir=proc_root / "meteorology",
            manifest_dir=man_root,
        )
        hf = acquire_historical_forecast_pilot(
            processed_dir=proc_root / "meteorology",
            manifest_dir=man_root,
        )
        print("METEOROLOGY DONE:", json.dumps({
            "era5_native_points": era5["unique_native_points"],
            "era5_rows": era5["total_hourly_point_rows"],
            "era5_completeness_pct": era5["overall_completeness_pct"],
            "hf_years": sorted(hf["historical_forecast_stitched_2021_2025"].keys()),
            "pr_years": sorted(hf["previous_runs_24_48_72h_2024_2025"].keys()),
        }))

    if args.stage in {"coverage", "all"}:
        cov = run_coverage_and_ndvi_pilot(
            ctx=ctx,
            processed_dir=proc_root / "coverage",
            manifest_dir=man_root,
            earthdata_token_configured=earthdata_ok,
        )
        effis = run_effis_burned_area_pilot(
            processed_dir=proc_root / "coverage",
            manifest_dir=man_root,
        )
        print("COVERAGE DONE:", json.dumps({
            "cmr_granules": cov["total_cmr_granules_matched"],
            "pixel_gate": cov["pixel_download_gate"],
            "effis_status": effis["status"],
            "effis_features": effis["feature_count"],
        }))

    if args.stage in {"landcover", "all"}:
        wc = acquire_and_process_worldcover(
            ctx=ctx,
            raw_dir=raw_root / "worldcover",
            processed_dir=proc_root / "land_cover",
            manifest_dir=man_root,
        )
        print("LANDCOVER DONE:", json.dumps({
            "primary_cells": wc["primary_grid_count"],
            "sensitivity_cells": wc["sensitivity_grid_count"],
            "land_pixels": wc["land_sea_mask_candidate"]["land_pixels"],
            "water_pixels": wc["land_sea_mask_candidate"]["water_pixels"],
            "nodata_pixels": wc["land_sea_mask_candidate"]["nodata_pixels"],
        }))

    if args.stage == "cds-pilot":
        cds = run_cds_pilot(
            raw_dir=raw_root / "cds",
            processed_dir=proc_root / "meteorology",
            manifest_dir=man_root,
        )
        print("CDS PILOT DONE:", json.dumps({
            "datasets": {k: {"status": v["status"], "bytes": v["file_size_bytes"]} for k, v in cds["datasets"].items()},
            "comparison": cds.get("cds_vs_open_meteo_comparison"),
        }))
        return

    if args.stage == "cds-era5-land-monthly":
        parsed_months: list[tuple[int, int]] | None = None
        if args.months:
            parsed_months = [
                (int(tok.split("-")[0]), int(tok.split("-")[1]))
                for tok in args.months.split(",")
                if "-" in tok
            ]
        cds_m = run_cds_era5_land_monthly_acquisition(
            raw_dir=raw_root / "cds",
            processed_dir=proc_root / "meteorology",
            manifest_dir=man_root,
            months=parsed_months,
            max_months=args.max_months,
            max_wall_seconds=args.max_wall_seconds,
        )
        print("CDS ERA5-LAND MONTHLY DONE:", json.dumps({
            "completed_month_count": cds_m["completed_month_count"],
            "completed_this_run": cds_m["completed_this_run"],
            "pending_month_count": cds_m["pending_month_count"],
            "total_completed_mib": cds_m["total_completed_mib"],
            "mean_month_mib": cds_m["mean_month_mib"],
            "projected_96_month_gib": cds_m["projected_96_month_gib"],
            "mean_queue_and_download_seconds": cds_m["mean_queue_and_download_seconds"],
            "stop_reason": cds_m["stop_reason"],
        }))
        return

    if args.stage == "earthdata-pilot":
        ed = run_authenticated_earthdata_pilots(
            bearer_token=earthdata_token,
            ctx=ctx,
            raw_dir=raw_root / "earthdata",
            processed_dir=proc_root / "coverage",
            manifest_dir=man_root,
        )
        print("EARTHDATA PILOT DONE:", json.dumps({
            "auth_verified": ed["earthdata_auth_verified"],
            "downloads": {k: v.get("status") for k, v in ed["downloads"].items()},
            "has_ndvi": bool(ed.get("ndvi_evi_pilot_analysis")),
        }))
        return

    if args.stage == "nwp-probe":
        nwp = run_historical_nwp_feasibility(
            processed_dir=proc_root / "meteorology",
            manifest_dir=man_root,
        )
        print("NWP PROBE DONE:", json.dumps({
            "probes": {k: v.get("http_status") for k, v in nwp["probes"].items()},
            "modes": nwp["experiment_modes_readiness"],
        }))
        return

    if args.stage == "cmr-inventory":
        inv_cmr = build_cmr_multiyear_granule_inventory(
            ctx=ctx,
            processed_dir=proc_root / "coverage",
            manifest_dir=man_root,
        )
        print("CMR INVENTORY DONE:", json.dumps({
            "fire_bbox_2018_2025": inv_cmr["total_bbox_fire_granules_2018_2025"],
            "aoi_rate": inv_cmr["aoi_intersection_rate"],
            "est_aoi_fire": inv_cmr["estimated_aoi_fire_granules_2018_2025"],
            "est_geo_tib_2018_2025": inv_cmr["estimated_transfer_2018_2025_geo_tib"],
            "est_geo_tib_2021_2025": inv_cmr["estimated_transfer_2021_2025_geo_tib"],
        }))
        return

    if args.stage == "streaming-pilot":
        sp = run_streaming_coverage_pilot(
            bearer_token=earthdata_token,
            ctx=ctx,
            temp_dir=raw_root / "streaming_temp",
            processed_dir=proc_root / "coverage",
            manifest_dir=man_root,
        )
        print("STREAMING PILOT DONE:", json.dumps({
            "transfer_mib": sp["total_network_transfer_mib"],
            "peak_temp_disk_mib": sp["peak_temp_disk_mib"],
            "peak_ram_mib": sp["peak_traced_ram_mib"],
            "pilots": [p.get("pilot_id") for p in sp["multi_condition_pilots"]],
        }))
        return

    if args.stage == "gfs-pilot":
        gp = run_noaa_gfs_grib2_pilot(
            raw_dir=raw_root / "gfs",
            processed_dir=proc_root / "meteorology",
            manifest_dir=man_root,
        )
        print("GFS PILOT DONE:", json.dumps({
            "total_bytes": gp["total_grib2_bytes_downloaded"],
            "leads": {k: v.get("status") for k, v in gp["leads"].items()},
        }))
        return

    if args.stage == "ndvi-aoi":
        h5_existing = raw_root / "earthdata/VNP13A1/VNP13A1.A2022137.h20v05.002.2023039011910.h5"
        nv = compute_mugla_only_vnp13a1_stats(
            h5_path=h5_existing,
            ctx=ctx,
            processed_dir=proc_root / "vegetation",
            manifest_dir=man_root,
        )
        print("NDVI AOI DONE:", json.dumps({
            "mugla_total_px": nv["mugla_aoi_only_stats"]["total_pixels"],
            "mugla_rel_counts": nv["mugla_aoi_only_stats"]["pixel_reliability_counts"],
            "mugla_good_ndvi": nv["mugla_aoi_only_stats"]["good_quality_ndvi"],
            "mugla_hq_0_2_ndvi": nv["mugla_aoi_only_stats"]["high_quality_ranks_0_1_2_ndvi"],
            "granules_8yr": nv["multiyear_2018_2025_cmr_inventory"]["total_granules_2018_2025"],
        }))
        return

    if args.stage == "gfs-availability":
        ga = audit_gfs_daily_archive_availability(
            start_year=2021,
            end_year=2025,
            processed_dir=proc_root / "meteorology",
        )
        print("GFS AVAILABILITY DONE:", json.dumps({
            "expected_days": ga["total_expected_days"],
            "present_days": ga["total_present_days"],
            "missing_days": ga["total_missing_days"],
            "completeness_pct": ga["overall_completeness_pct"],
            "by_year": {k: {"present": v["present_days"], "missing": v["missing_days_count"]} for k, v in ga["by_year"].items()},
        }))
        return

    if args.stage == "gfs-production":
        gp_prod = run_noaa_gfs_production_acquisition(
            raw_dir=raw_root / "gfs",
            processed_dir=proc_root / "meteorology",
            manifest_dir=man_root,
            start_date=date.fromisoformat(args.start_date),
            end_date=date.fromisoformat(args.end_date),
            max_wall_seconds=args.max_wall_seconds,
        )
        print("GFS PRODUCTION DONE:", json.dumps({
            "completed_runs_total": gp_prod["completed_runs_total"],
            "completed_this_run": gp_prod["completed_this_run"],
            "network_mib_this_run": gp_prod["network_mib_this_run"],
            "total_derived_gz_mib": gp_prod["total_derived_gz_mib"],
            "proj_1826_gib": gp_prod["projected_2021_2025_all_days_1826_gib"],
            "proj_920_gib": gp_prod["projected_2021_2025_may_oct_920_gib"],
            "strict_as_of_eligible": gp_prod["strict_as_of_eligible_count"],
            "stop_reason": gp_prod["stop_reason"],
        }))
        return

    if args.stage == "ndvi-inventory":
        ni = audit_vnp13a1_tile_coverage_and_inventory(
            processed_dir=proc_root / "vegetation",
            start_year=2021,
            end_year=2025,
        )
        print("NDVI INVENTORY DONE:", json.dumps({
            "total_granules": ni["total_granules"],
            "unique_tiles": ni["unique_tiles_found"],
            "tile_counts": ni["tile_granule_counts"],
            "est_raw_gib": ni["total_estimated_raw_gib"],
            "fits_15_gib": ni["fits_within_15_gib_budget"],
        }))
        return

    if args.stage == "ndvi-streaming":
        inv_path = proc_root / "vegetation/vnp13a1_2021_2025_inventory.json"
        inv_data = (
            json.loads(inv_path.read_text(encoding="utf-8"))
            if inv_path.is_file()
            else audit_vnp13a1_tile_coverage_and_inventory(
                processed_dir=proc_root / "vegetation", start_year=2021, end_year=2025
            )
        )
        h5_existing = raw_root / "earthdata/VNP13A1/VNP13A1.A2022137.h20v05.002.2023039011910.h5"
        ns = run_vnp13a1_streaming_acquisition(
            bearer_token=earthdata_token,
            ctx=ctx,
            temp_dir=raw_root / "streaming_temp_ndvi",
            processed_dir=proc_root / "vegetation",
            manifest_dir=man_root,
            inventory=inv_data,
            existing_pilot_h5=h5_existing if h5_existing.is_file() else None,
            max_granules=args.max_granules,
            max_wall_seconds=args.max_wall_seconds,
        )
        print("NDVI STREAMING DONE:", json.dumps({
            "completed_total": ns["completed_granules_total"],
            "completed_this_run": ns["completed_this_run"],
            "pending": ns["pending_granules"],
            "total_network_gib": ns["total_network_gib"],
            "total_derived_mib": ns["total_derived_mib"],
            "temp_remaining": ns["temp_files_remaining"],
            "stop_reason": ns["stop_reason"],
        }))
        return

    if args.stage == "cmr-seasonal-pairing":
        sp_inv = build_exact_seasonal_pairing_inventory(
            ctx=ctx,
            processed_dir=proc_root / "coverage",
            manifest_dir=man_root,
        )
        print("CMR SEASONAL PAIRING DONE:", json.dumps({
            "may_oct_exact_totals": sp_inv["may_oct_2021_2025_exact_totals"],
            "offseason_control": {
                "pairs": sp_inv["offseason_control_feb15_28_2021_2025"]["matched_pairs_aoi"],
                "gib": sp_inv["offseason_control_feb15_28_2021_2025"]["total_transfer_gib"],
            },
        }))
        return

    if args.stage == "coverage-blocks":
        cb = run_contiguous_coverage_validation_blocks(
            bearer_token=earthdata_token,
            ctx=ctx,
            temp_dir=raw_root / "streaming_temp",
            processed_dir=proc_root / "coverage",
            manifest_dir=man_root,
            max_pairs_per_block=args.max_pairs_per_block,
            max_wall_seconds=args.max_wall_seconds,
        )
        print("COVERAGE BLOCKS DONE:", json.dumps({
            "total_transfer_gib": cb["total_network_transfer_gib"],
            "pairs_processed": cb["total_pairs_processed_this_run"],
            "throughput_mib_s": cb["measured_download_throughput_mib_s"],
            "peak_rss_mib": cb["peak_process_rss_mib"],
            "peak_traced_mib": cb["peak_traced_python_ram_mib"],
            "temp_remaining": cb["temp_files_remaining"],
            "stop_reason": cb["stop_reason"],
        }))
        return

    if args.stage in {"readiness", "all"}:
        def _load(p: Path) -> dict[str, Any]:
            return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}

        report = evaluate_phase4a_readiness(
            thermal_inventory=_load(proc_root / "firms/viirs_multiyear_inventory.json"),
            era5_summary=_load(proc_root / "meteorology/era5_multiyear_summary.json"),
            historical_forecast_pilot=_load(proc_root / "meteorology/historical_forecast_pilot.json"),
            coverage_pilot=_load(proc_root / "coverage/coverage_and_ndvi_cmr_pilot.json"),
            effis_pilot=_load(proc_root / "coverage/effis_burned_areas_pilot.json"),
            worldcover_summary=_load(proc_root / "land_cover/worldcover_2021_grid_summaries.json"),
            cds_pilot=_load(proc_root / "meteorology/cds_pilot_summary.json"),
            earthdata_pilot=_load(proc_root / "coverage/earthdata_authenticated_pilot.json"),
            nwp_feasibility=_load(proc_root / "meteorology/historical_nwp_feasibility.json"),
            cds_era5_land_monthly=_load(proc_root / "meteorology/cds_era5_land_monthly_summary.json"),
            gfs_production=_load(proc_root / "meteorology/noaa_gfs_production_summary.json"),
            ndvi_streaming=_load(proc_root / "vegetation/vnp13a1_streaming_summary.json"),
            coverage_blocks=_load(proc_root / "coverage/viirs_contiguous_blocks_summary.json"),
            output_path=proc_root / "phase4a_readiness_summary.json",
        )
        print("READINESS DONE:", json.dumps({
            "software_pipeline_readiness": report["software_pipeline_readiness"],
            "scientific_training_readiness": report["scientific_training_readiness"],
            "readiness_flags": report["readiness_flags"],
            "blocking_gates": [b["gate"] for b in report["blocking_scientific_gates"]],
        }))


if __name__ == "__main__":
    main()
