"""CLI orchestrator for AFET360 Phase 4A multi-year wildfire scientific data acquisition."""

from __future__ import annotations

import argparse
from datetime import date
import json
from pathlib import Path
from typing import Any

from afet360_api.operational.firms_catalog import FirmsSourceId
from afet360_api.wildfire.cds_client import run_cds_pilot
from afet360_api.wildfire.coverage_feasibility import (
    run_coverage_and_ndvi_pilot,
    run_effis_burned_area_pilot,
)
from afet360_api.wildfire.coverage_streaming import (
    build_cmr_multiyear_granule_inventory,
    run_streaming_coverage_pilot,
)
from afet360_api.wildfire.earthdata_coverage import run_authenticated_earthdata_pilots
from afet360_api.wildfire.gfs_pilot import run_noaa_gfs_grib2_pilot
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
from afet360_api.wildfire.vegetation_aoi import compute_mugla_only_vnp13a1_stats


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
            "earthdata-pilot",
            "nwp-probe",
            "cmr-inventory",
            "streaming-pilot",
            "gfs-pilot",
            "ndvi-aoi",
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
            "mugla_good_ndvi": nv["mugla_aoi_only_stats"]["good_quality_ndvi"],
            "granules_8yr": nv["multiyear_2018_2025_cmr_inventory"]["total_granules_2018_2025"],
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
