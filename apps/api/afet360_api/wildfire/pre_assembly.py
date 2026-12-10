"""WF-4A local archive freeze manifest and WF-4B VIIRS-independent feature staging pre-assembly.

Scientific boundaries enforced:
- Never overwrites verified local scientific archive files.
- Never labels staging tables as model-ready final training datasets.
- Never generates negative labels or fills unknown VIIRS coverage as zero.
- Preserves GFS strict_as_of=0, ERA5 retrospective reanalysis status, WorldCover 2021
  post-publication static proxy limits, and VNP13A1 16-day composite / 8-day rolling cadence.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
from rasterio.mask import mask as rasterio_mask

from .grid import MUGLA_REFERENCE_SHA256, load_mugla_context

ARCHIVE_MANIFEST_SCHEMA_VERSION = "wf4a.local_scientific_archive_manifest.v1"
STAGING_MANIFEST_SCHEMA_VERSION = "wf4b.pre_assembly_staging_manifest.v1"
STAGING_TABLE_SCHEMA_VERSION = "wf4b.pre_assembly_staging_table.v1"
FROZEN_FEATURE_REGISTRY_VERSION = "wf-4b-prep.features.v1"


def _sha256_file(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1048576), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_json_gz(path: Path, payload: dict[str, Any]) -> tuple[int, str]:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(payload, sort_keys=True, ensure_ascii=False) + "\n").encode(
        "utf-8"
    )
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("wb") as raw_handle:
        with gzip.GzipFile(
            filename="", mode="wb", fileobj=raw_handle, compresslevel=6, mtime=0
        ) as gz_handle:
            gz_handle.write(raw)
    tmp.replace(path)
    return path.stat().st_size, _sha256_file(path)


def _write_json_atomic(path: Path, payload: dict[str, Any]) -> tuple[int, str]:
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = (
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    ).encode("utf-8")
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(encoded)
    tmp.replace(path)
    return path.stat().st_size, _sha256_file(path)


def _dir_inventory(paths: list[Path], base: Path) -> dict[str, Any]:
    total_bytes = sum(p.stat().st_size for p in paths if p.is_file())
    # Deterministic roll-up digest of sorted (relative_path, size, sha256)
    lines: list[str] = []
    for p in sorted(paths):
        if p.is_file():
            rel = p.relative_to(base).as_posix()
            lines.append(f"{rel}|{p.stat().st_size}|{_sha256_file(p)}")
    rollup = sha256("\n".join(lines).encode("utf-8")).hexdigest()
    return {
        "file_count": len(lines),
        "total_bytes": total_bytes,
        "inventory_rollup_sha256": rollup,
    }


def build_local_scientific_archive_manifest(
    *,
    wildfire_root: Path = Path(".local/research/wildfire"),
    terrain_root: Path = Path(".local/terrain"),
    output_path: Path | None = None,
) -> dict[str, Any]:
    """Generate an immutable logical manifest of all verified local scientific sources."""
    now_utc = datetime.now(UTC).isoformat()

    firms_files = sorted((wildfire_root / "processed/firms").glob("*"))
    effis_file = wildfire_root / "processed/coverage/effis_burned_areas_pilot.json"
    om_files = sorted(
        (wildfire_root / "processed/meteorology").glob("era5_mugla_hourly_*.jsonl.gz")
    )
    cds_files = sorted(
        (wildfire_root / "raw/cds/era5_land_monthly").glob("era5_land_mugla_*.nc")
    )
    gfs_files = sorted(
        (wildfire_root / "processed/meteorology/gfs_production").glob(
            "gfs_mugla_*.jsonl.gz"
        )
    )
    vnp_files = sorted(
        (wildfire_root / "processed/vegetation/vnp13a1_series").glob(
            "*_mugla_summary.json.gz"
        )
    )
    wc_files = sorted((wildfire_root / "processed/land_cover").glob("*"))
    dem_cogs = sorted((terrain_root / "processed/mugla-v1").glob("*.cog.tif"))
    viirs_pilot_files = sorted(
        (wildfire_root / "processed/coverage").glob("*contiguous*.json")
    ) + sorted((wildfire_root / "processed/coverage").glob("*streaming*.json"))

    sources: list[dict[str, Any]] = [
        {
            "source_id": "nasa_firms_viirs_sp",
            "source_product": "NASA FIRMS VIIRS 375m Standard Archive (S-NPP, NOAA-20, NOAA-21)",
            "version": "Collection 2 (SP)",
            "temporal_coverage": "2018-01-01 to 2025-12-31 (1,360/1,360 windows)",
            "aoi": "mugla-research:v1 (OSM TR-48 rel 223136 v78, EPSG:32635)",
            "file_inventory": _dir_inventory(firms_files, wildfire_root),
            "schema_version": "wf4a.firms_thermal.v1",
            "units": {"frp": "MW", "bright_ti4": "K", "bright_ti5": "K"},
            "feature_eligibility": {
                "viirs_independent": False,
                "eligible_for_retrospective_explanatory": True,
                "eligible_for_strict_as_of": False,
                "note": "Past thermal features require VIIRS observation coverage ledger to distinguish 0 detections from NO_OBSERVATION_OPPORTUNITY.",
            },
            "source_availability": "LOCAL_COMPLETE",
            "source_rights": "NASA Open Data (EOSDIS/LANCE FIRMS); attribution required.",
            "limitations": [
                "Thermal detections are NOT independent physical fire ignitions or burned area.",
                "Area API omits published_at; as_of_eligible=false.",
                "Empty detection window is NOT negative label proof.",
            ],
        },
        {
            "source_id": "copernicus_effis_burned_areas",
            "source_product": "Copernicus EFFIS MODIS/VIIRS Burned Area Polygons (WFS ms:modis.ba.poly)",
            "version": "EFFIS WFS snapshot 2026-11-26",
            "temporal_coverage": "2018-2025 Mugla burned area cross-check (156/156 polygons)",
            "aoi": "mugla-research:v1",
            "file_inventory": _dir_inventory(
                [effis_file] if effis_file.is_file() else [], wildfire_root
            ),
            "schema_version": "wf4a.effis_cross_check.v1",
            "units": {"area_ha": "ha"},
            "feature_eligibility": {
                "viirs_independent": True,
                "eligible_for_retrospective_explanatory": False,
                "eligible_for_strict_as_of": False,
                "note": "Independent cross-check / event-level audit only; NOT a model input feature.",
            },
            "source_availability": "LOCAL_COMPLETE",
            "source_rights": "Copernicus Emergency Management Service (CC BY 4.0); attribution required.",
            "limitations": [
                "Post-event polygon mapping; never used as predictor feature.",
                "as_of_eligible=false.",
            ],
        },
        {
            "source_id": "open_meteo_era5_reanalysis",
            "source_product": "Open-Meteo Archive API ERA5 Reanalysis (0.25 deg native grid)",
            "version": "ERA5 hourly UTC (40/40 batches, 47 native points)",
            "temporal_coverage": "2018-01-01T00:00Z to 2025-12-31T23:00Z (3,296,016 hourly point-rows, 0 missing)",
            "aoi": "mugla-research:v1 (47 unique 0.25 deg native pixels)",
            "file_inventory": _dir_inventory(om_files, wildfire_root),
            "schema_version": "wf4a.open_meteo_era5_hourly.v1",
            "units": {
                "temperature_2m": "degC",
                "relative_humidity_2m": "%",
                "dew_point_2m": "degC",
                "wind_speed_10m": "km/h (normalized to m/s in features)",
                "precipitation": "mm",
                "soil_moisture_0_to_7cm": "m3/m3",
                "shortwave_radiation": "W/m2",
            },
            "feature_eligibility": {
                "viirs_independent": True,
                "eligible_for_retrospective_explanatory": True,
                "eligible_for_strict_as_of": False,
                "feature_count": 14,
            },
            "source_availability": "LOCAL_COMPLETE",
            "source_rights": "CC BY 4.0 (Open-Meteo / Copernicus C3S ERA5); attribution required.",
            "limitations": [
                "Retrospective reanalysis (~5-day lag); strictly NOT operational forecast (as_of_eligible=false).",
                "0.25 deg (~28 km) coarser than 10 km/5 km grid cells; spatially shared support.",
                "Kept strictly separate from CDS ERA5-Land (1.9264 degC DEM lapse-rate difference proven).",
            ],
        },
        {
            "source_id": "cds_era5_land_reanalysis",
            "source_product": "Copernicus CDS ERA5-Land Hourly (0.1 deg native grid)",
            "version": "CDS API v2 (73/96 months: 60/60 primary 2021-2025 + 3/3 2020-Q4 warmup + 10 historical)",
            "temporal_coverage": "Primary+warmup: 2020-10-01 to 2025-12-31 (63/63 months, 100%); historical: 2018-01..09, 2020-02 (optional 23 months 2018-10..2020-09 not required for 2021-2025 primary study)",
            "aoi": "mugla-research:v1 bbox [36.0..38.0N, 27.0..30.0E]",
            "file_inventory": _dir_inventory(cds_files, wildfire_root),
            "schema_version": "wf4a.cds_era5_land_monthly_nc.v1",
            "units": {
                "t2m": "K (converted to degC)",
                "d2m": "K",
                "u10": "m/s",
                "v10": "m/s",
                "tp": "m cumulative (00:00->01:00 UTC reset, converted to mm)",
                "ssrd": "J/m2 cumulative (00:00->01:00 UTC reset, converted to W/m2)",
                "swvl1": "m3/m3",
            },
            "feature_eligibility": {
                "viirs_independent": True,
                "eligible_for_retrospective_explanatory": True,
                "eligible_for_strict_as_of": False,
                "feature_count": 3,
            },
            "source_availability": "LOCAL_PRIMARY_AND_WARMUP_COMPLETE",
            "source_rights": "Copernicus C3S Licence (free & open with attribution).",
            "limitations": [
                "Retrospective reanalysis; as_of_eligible=false.",
                "Cumulative tp and ssrd require 00:00->01:00 UTC deaccumulation.",
                "23 historical months (2018-10..2020-09) absent; optional for 2021-2025 primary study.",
            ],
        },
        {
            "source_id": "noaa_gfs_0p25_archive",
            "source_product": "NOAA GFS 0.25 deg Deterministic Forecast Archive (AWS Open Data GRIB2 byte-range)",
            "version": "NCEP GFS v16 + pre-v16 fallback (Option G1: 990/990 days, 00Z leads f012/f030/f054/f078)",
            "temporal_coverage": "2021-2025 May-Oct (920 days) + Feb 15-28 control (70 days) = 990/990 days",
            "aoi": "mugla-research:v1 [27.0..30.0E, 36.0..38.0N] (8x12 = 96 grid cells)",
            "file_inventory": _dir_inventory(gfs_files, wildfire_root),
            "schema_version": "wf4a.gfs_0p25_production.v1",
            "units": {
                "t2m": "degC",
                "rh2m": "%",
                "u10": "m/s",
                "v10": "m/s",
                "apcp": "mm",
            },
            "feature_eligibility": {
                "viirs_independent": True,
                "eligible_for_retrospective_explanatory": True,
                "eligible_for_strict_as_of": False,
                "strict_as_of_eligible_count": 0,
                "feature_count": 2,
            },
            "source_availability": "LOCAL_COMPLETE",
            "source_rights": "NOAA Open Data (Public Domain / US Government work).",
            "limitations": [
                "strict_as_of_eligible=0/990: AWS S3 Last-Modified is archive metadata, NOT original publication proof.",
                "Retrospective archived forecast readiness != operational strict-as-of forecast readiness.",
                "Covers Option G1 seasonal+control windows (990/1,826 days), not non-target winter months.",
            ],
        },
        {
            "source_id": "nasa_vnp13a1_v002",
            "source_product": "NASA VIIRS/S-NPP VNP13A1 v002 Vegetation Indices (500 m, 16-day composite on 8-day rolling step)",
            "version": "Collection 002, tile h20v05, native Sinusoidal (20 HDF5 + 212 AppEEARS, 4-granule 0.0-delta parity)",
            "temporal_coverage": "2020-12-18 to 2025-12-27 (232 unique composites: 2 pre-2021 cross-boundary + 230/230 exact 2021-2025 46/yr schedule)",
            "aoi": "mugla-research:v1 (82,703 native Sinusoidal pixels, 229 primary cells)",
            "file_inventory": _dir_inventory(vnp_files, wildfire_root),
            "schema_version": "wf4a.vnp13a1_aoi_summary.v1",
            "units": {
                "ndvi": "dimensionless [-0.2, 1.0]",
                "evi": "dimensionless [-0.2, 1.0]",
                "obs_age": "days",
            },
            "feature_eligibility": {
                "viirs_independent": True,
                "eligible_for_retrospective_explanatory": True,
                "eligible_for_strict_as_of": False,
                "feature_count": 6,
                "note": "vnp13a1_ndvi_seasonal_anomaly climatology must be fit on training split only.",
            },
            "source_availability": "LOCAL_COMPLETE",
            "source_rights": "NASA LP DAAC Open Data; citation required.",
            "limitations": [
                "16-day composite window (8-day rolling cadence); composite_end_utc <= forecast_issue_time required to prevent future leakage.",
                "publication_evidence=UNKNOWN; as_of_eligible=false.",
                "NDVI/EVI measures canopy greenness, NOT physical fuel moisture.",
                "4-granule HDF5-vs-AppEEARS parity (0.0 delta) validated on 2021113..2021137; 212 AppEEARS granules use identical native Sinusoidal no-resampling contract.",
            ],
        },
        {
            "source_id": "esa_worldcover_2021_v200",
            "source_product": "ESA WorldCover 10 m 2021 v200 (tile N36E027)",
            "version": "v200 (published 2022-10-01Z)",
            "temporal_coverage": "Static 2021 reference map (1,042/1,042 cells: 229 primary + 813 sensitivity)",
            "aoi": "mugla-research:v1 (EPSG:32635 nearest-neighbor)",
            "file_inventory": _dir_inventory(wc_files, wildfire_root),
            "schema_version": "wf4a.worldcover_grid_summaries.v1",
            "units": {"class_fraction": "fraction [0, 1]"},
            "feature_eligibility": {
                "viirs_independent": True,
                "eligible_for_retrospective_explanatory": True,
                "eligible_for_strict_as_of": False,
                "feature_count": 7,
                "note": "STATIC_PROXY_POST_PUBLICATION_ONLY: blocked in strict-as-of before 2022-10-01Z; retrospective proxy for 2021-2025.",
            },
            "source_availability": "LOCAL_COMPLETE",
            "source_rights": "CC BY 4.0 (ESA WorldCover consortium).",
            "limitations": [
                "Static 2021 proxy; cannot capture post-2021 burn-scar land-cover transitions.",
                "Not valid as as-of prior knowledge before 2022-10-01Z.",
                "Land cover class fractions are NOT physical fuel load measurements.",
            ],
        },
        {
            "source_id": "copernicus_dem_glo30_dsm",
            "source_product": "Copernicus DEM GLO-30 Public DSM (6 Mugla tiles -> 4 EPSG:32635 30 m COGs)",
            "version": "GLO-30 Public (2011-2015 acquisition, EGM2008)",
            "temporal_coverage": "Static physical topography (published prior to 2018-2025 study period; 1,042/1,042 cells)",
            "aoi": "mugla-research:v1 (EPSG:32635 30 m)",
            "file_inventory": _dir_inventory(dem_cogs, terrain_root),
            "schema_version": "phase3c.terrain_cog.v1",
            "units": {
                "elevation": "m (EGM2008)",
                "slope": "deg",
                "aspect_northness_eastness": "dimensionless [-1, 1]",
            },
            "feature_eligibility": {
                "viirs_independent": True,
                "eligible_for_retrospective_explanatory": True,
                "eligible_for_strict_as_of": True,
                "feature_count": 7,
            },
            "source_availability": "LOCAL_COMPLETE",
            "source_rights": "Copernicus DEM Licence (free & open, attribution required).",
            "limitations": [
                "Digital Surface Model (DSM), NOT bare-earth DTM (includes canopy/structures).",
                "EGM2008 vertical datum.",
            ],
        },
        {
            "source_id": "nasa_viirs_l2_swath_coverage",
            "source_product": "NASA VIIRS L2 Active Fire & Geolocation Swath Coverage (VNP14IMG/VNP03IMG, VJ114IMG/VJ103IMG)",
            "version": "Collection 2 (Local pilot: 14 contiguous pairs; Global pkg-04..pkg-31: Google Colab IN_PROGRESS)",
            "temporal_coverage": "Local pilot: 2021-07-15..18 (14 pairs); Global 2021-2025 (8,193 pairs) IN_PROGRESS in Google Colab",
            "aoi": "mugla-research:v1 (EPSG:32635)",
            "file_inventory": _dir_inventory(viirs_pilot_files, wildfire_root),
            "schema_version": "wf4a.viirs_coverage_pilot.v1",
            "units": {
                "coverage_fraction": "fraction [0, 1]",
                "valid_pixel_count": "count",
            },
            "feature_eligibility": {
                "viirs_independent": False,
                "eligible_for_retrospective_explanatory": False,
                "eligible_for_strict_as_of": False,
                "blocked_reason": "BLOCKED_VIIRS: Global pkg-04..pkg-31 Colab acquisition IN_PROGRESS.",
            },
            "source_availability": "LOCAL_PILOT_ONLY_GLOBAL_IN_PROGRESS",
            "source_rights": "NASA EOSDIS / LAADS DAAC Open Data; Earthdata Login required.",
            "limitations": [
                "Global completion count is NOT yet finalized; must not be fabricated.",
                "Negative label generation remains BLOCKED (negative_label_count = 0).",
                "Unknown coverage is NEVER negative.",
            ],
        },
    ]

    manifest: dict[str, Any] = {
        "schema_version": ARCHIVE_MANIFEST_SCHEMA_VERSION,
        "generated_at_utc": now_utc,
        "aoi_reference_sha256": MUGLA_REFERENCE_SHA256,
        "primary_study_period": "2021-01-01 to 2025-12-31",
        "warmup_period": "2020-10-01 to 2020-12-31",
        "wf_4a_local_recovery_status": "ACCEPTED/CLOSED — PRIMARY_PERIOD_COMPLETED",
        "global_wf_4a_status": "IN_PROGRESS — WAITING_FOR_VIIRS",
        "training_readiness": "NOT_TRAINING_READY",
        "negative_label_count": 0,
        "source_count": len(sources),
        "sources": sources,
    }

    if output_path is not None:
        size, digest = _write_json_atomic(output_path, manifest)
        manifest["manifest_file_bytes"] = size
        manifest["manifest_file_sha256"] = digest
    return manifest


def build_static_terrain_staging(
    *,
    terrain_processed_dir: Path = Path(".local/terrain/processed/mugla-v1"),
    aoi_path: Path = Path(".local/phase-2-def/mugla-reference.geojson"),
    output_path: Path = Path(
        ".local/research/wildfire/staging/staging_terrain_features_v1.json.gz"
    ),
) -> dict[str, Any]:
    """Pre-assemble 7 static Copernicus DEM GLO-30 features for all 1,042 grid cells."""
    ctx = load_mugla_context(aoi_path)
    elev_path = terrain_processed_dir / "elevation.cog.tif"
    slope_path = terrain_processed_dir / "slope.cog.tif"
    aspect_path = terrain_processed_dir / "aspect.cog.tif"

    rows: list[dict[str, Any]] = []
    missing_counts: dict[str, int] = {
        "dem_elevation_mean_m": 0,
        "dem_elevation_std_m": 0,
        "dem_slope_mean_deg": 0,
        "dem_slope_p90_deg": 0,
        "dem_aspect_northness": 0,
        "dem_aspect_eastness": 0,
        "dem_valid_land_fraction": 0,
    }

    with (
        rasterio.open(elev_path) as src_e,
        rasterio.open(slope_path) as src_s,
        rasterio.open(aspect_path) as src_a,
    ):
        e_nodata = src_e.nodata
        s_nodata = src_s.nodata
        a_nodata = src_a.nodata
        for grid_label, cell_map in (
            ("primary_10km", ctx.primary_cells),
            ("sensitivity_5km", ctx.sensitivity_cells),
        ):
            for cell in sorted(cell_map.values(), key=lambda c: c.cell_key):
                geom = [cell.clipped_geom_32635.__geo_interface__]
                try:
                    e_arr, _ = rasterio_mask(src_e, geom, crop=True, filled=False)
                    s_arr, _ = rasterio_mask(src_s, geom, crop=True, filled=False)
                    a_arr, _ = rasterio_mask(src_a, geom, crop=True, filled=False)
                except ValueError:
                    e_valid = np.array([], dtype=np.float64)
                    s_valid = np.array([], dtype=np.float64)
                    a_valid = np.array([], dtype=np.float64)
                    total_in_poly = 0
                else:
                    e_band = e_arr[0]
                    total_in_poly = int(np.sum(~e_band.mask))
                    e_data = np.asarray(e_band.compressed(), dtype=np.float64)
                    if e_nodata is not None:
                        e_data = e_data[e_data != e_nodata]
                    e_valid = e_data[np.isfinite(e_data)]

                    s_data = np.asarray(s_arr[0].compressed(), dtype=np.float64)
                    if s_nodata is not None:
                        s_data = s_data[s_data != s_nodata]
                    s_valid = s_data[np.isfinite(s_data)]

                    a_data = np.asarray(a_arr[0].compressed(), dtype=np.float64)
                    if a_nodata is not None:
                        a_data = a_data[a_data != a_nodata]
                    a_valid = a_data[np.isfinite(a_data) & (a_data >= 0.0)]

                elev_mean = (
                    round(float(np.mean(e_valid)), 4) if e_valid.size > 0 else None
                )
                elev_std = (
                    round(float(np.std(e_valid)), 4) if e_valid.size >= 2 else None
                )
                slope_mean = (
                    round(float(np.mean(s_valid)), 4) if s_valid.size > 0 else None
                )
                slope_p90 = (
                    round(float(np.percentile(s_valid, 90)), 4)
                    if s_valid.size > 0
                    else None
                )
                if a_valid.size > 0:
                    rad = np.deg2rad(a_valid)
                    northness: float | None = round(float(np.mean(np.cos(rad))), 6)
                    eastness: float | None = round(float(np.mean(np.sin(rad))), 6)
                else:
                    northness = None
                    eastness = None
                valid_frac: float | None = (
                    round(min(1.0, float(e_valid.size) / float(total_in_poly)), 6)
                    if total_in_poly > 0
                    else None
                )

                rec = {
                    "grid_id": grid_label,
                    "cell_id": cell.cell_key,
                    "resolution_m": cell.resolution_m,
                    "dem_elevation_mean_m": elev_mean,
                    "dem_elevation_std_m": elev_std,
                    "dem_slope_mean_deg": slope_mean,
                    "dem_slope_p90_deg": slope_p90,
                    "dem_aspect_northness": northness,
                    "dem_aspect_eastness": eastness,
                    "dem_valid_land_fraction": valid_frac,
                }
                for col in missing_counts:
                    if rec[col] is None:
                        missing_counts[col] += 1
                rows.append(rec)

    payload: dict[str, Any] = {
        "schema_version": STAGING_TABLE_SCHEMA_VERSION,
        "artifact_role": "WF_4B_PRE_ASSEMBLY_STAGING_TABLE",
        "is_model_ready_final_dataset": False,
        "negative_label_generation_blocked": True,
        "feature_registry_version": FROZEN_FEATURE_REGISTRY_VERSION,
        "feature_group": "TOPOGRAPHY",
        "source_dataset": "copernicus_dem_glo30_dsm",
        "leakage_class": "STRICT_AS_OF_SAFE",
        "time_coverage": "static (2011-2015 DSM, EGM2008)",
        "row_count": len(rows),
        "primary_cell_count": len(ctx.primary_cells),
        "sensitivity_cell_count": len(ctx.sensitivity_cells),
        "feature_columns": list(missing_counts.keys()),
        "missing_counts": missing_counts,
        "rows": rows,
    }
    size, digest = _write_json_gz(output_path, payload)
    return {
        "artifact_name": output_path.name,
        "path": output_path.as_posix(),
        "schema_version": STAGING_TABLE_SCHEMA_VERSION,
        "feature_group": "TOPOGRAPHY",
        "features_covered": list(missing_counts.keys()),
        "row_count": len(rows),
        "time_coverage": payload["time_coverage"],
        "missing_counts": missing_counts,
        "size_bytes": size,
        "sha256": digest,
        "is_model_ready_final_dataset": False,
    }


def build_static_land_cover_staging(
    *,
    worldcover_summary_path: Path = Path(
        ".local/research/wildfire/processed/land_cover/worldcover_2021_grid_summaries.json"
    ),
    output_path: Path = Path(
        ".local/research/wildfire/staging/staging_land_cover_features_v1.json.gz"
    ),
) -> dict[str, Any]:
    """Pre-assemble 7 static ESA WorldCover 2021 v200 features for all 1,042 grid cells."""
    wc = json.loads(worldcover_summary_path.read_text(encoding="utf-8"))
    key_map = {
        "wc2021_tree_cover_frac": "forest",
        "wc2021_shrubland_frac": "shrubland",
        "wc2021_grassland_frac": "grassland",
        "wc2021_cropland_frac": "cropland",
        "wc2021_built_up_frac": "built_up",
        "wc2021_bare_ground_frac": "bare_ground",
        "wc2021_water_frac": "water",
    }
    missing_counts = {k: 0 for k in key_map}
    rows: list[dict[str, Any]] = []

    for grid_label, list_key, res_m in (
        ("primary_10km", "primary_grid_summaries", 10000),
        ("sensitivity_5km", "sensitivity_grid_summaries", 5000),
    ):
        for item in wc[list_key]:
            fracs = item.get("all_class_fractions", {})
            rec: dict[str, Any] = {
                "grid_id": grid_label,
                "cell_id": item["cell_key"],
                "resolution_m": res_m,
            }
            for feat_id, src_key in key_map.items():
                val = fracs.get(src_key)
                if val is None:
                    missing_counts[feat_id] += 1
                    rec[feat_id] = None
                else:
                    rec[feat_id] = round(float(val), 6)
            rows.append(rec)

    payload: dict[str, Any] = {
        "schema_version": STAGING_TABLE_SCHEMA_VERSION,
        "artifact_role": "WF_4B_PRE_ASSEMBLY_STAGING_TABLE",
        "is_model_ready_final_dataset": False,
        "negative_label_generation_blocked": True,
        "feature_registry_version": FROZEN_FEATURE_REGISTRY_VERSION,
        "feature_group": "LAND_COVER",
        "source_dataset": "esa_worldcover_2021_v200",
        "leakage_class": "STATIC_PROXY_POST_PUBLICATION_ONLY",
        "publication_utc": "2022-10-01T00:00:00Z",
        "time_coverage": "static 2021 reference proxy (published 2022-10-01Z)",
        "row_count": len(rows),
        "feature_columns": list(key_map.keys()),
        "missing_counts": missing_counts,
        "rows": rows,
    }
    size, digest = _write_json_gz(output_path, payload)
    return {
        "artifact_name": output_path.name,
        "path": output_path.as_posix(),
        "schema_version": STAGING_TABLE_SCHEMA_VERSION,
        "feature_group": "LAND_COVER",
        "features_covered": list(key_map.keys()),
        "row_count": len(rows),
        "time_coverage": payload["time_coverage"],
        "missing_counts": missing_counts,
        "size_bytes": size,
        "sha256": digest,
        "is_model_ready_final_dataset": False,
    }


def build_calendar_staging(
    *,
    start_date: date = date(2021, 1, 1),
    end_date: date = date(2025, 12, 31),
    output_path: Path = Path(
        ".local/research/wildfire/staging/staging_calendar_features_2021_2025_v1.json.gz"
    ),
) -> dict[str, Any]:
    """Pre-assemble 2 deterministic calendar features for 2021-2025 daily 00Z issue times."""
    rows: list[dict[str, Any]] = []
    cur = start_date
    while cur <= end_date:
        doy = cur.timetuple().tm_yday
        days_in_year = (
            366
            if (cur.year % 4 == 0 and (cur.year % 100 != 0 or cur.year % 400 == 0))
            else 365
        )
        angle = 2.0 * math.pi * float(doy) / float(days_in_year)
        rows.append(
            {
                "forecast_issue_time_utc": f"{cur.isoformat()}T00:00:00Z",
                "day_of_year": doy,
                "season_doy_sin": round(math.sin(angle), 8),
                "season_doy_cos": round(math.cos(angle), 8),
            }
        )
        cur += timedelta(days=1)

    payload: dict[str, Any] = {
        "schema_version": STAGING_TABLE_SCHEMA_VERSION,
        "artifact_role": "WF_4B_PRE_ASSEMBLY_STAGING_TABLE",
        "is_model_ready_final_dataset": False,
        "negative_label_generation_blocked": True,
        "feature_registry_version": FROZEN_FEATURE_REGISTRY_VERSION,
        "feature_group": "SEASONALITY",
        "source_dataset": "deterministic_calendar",
        "leakage_class": "STRICT_AS_OF_SAFE",
        "time_coverage": f"{start_date.isoformat()} to {end_date.isoformat()} ({len(rows)} daily UTC issue dates)",
        "row_count": len(rows),
        "feature_columns": ["season_doy_sin", "season_doy_cos"],
        "missing_counts": {"season_doy_sin": 0, "season_doy_cos": 0},
        "rows": rows,
    }
    size, digest = _write_json_gz(output_path, payload)
    return {
        "artifact_name": output_path.name,
        "path": output_path.as_posix(),
        "schema_version": STAGING_TABLE_SCHEMA_VERSION,
        "feature_group": "SEASONALITY",
        "features_covered": ["season_doy_sin", "season_doy_cos"],
        "row_count": len(rows),
        "time_coverage": payload["time_coverage"],
        "missing_counts": payload["missing_counts"],
        "size_bytes": size,
        "sha256": digest,
        "is_model_ready_final_dataset": False,
    }


def build_vegetation_vnp13a1_staging(
    *,
    vnp_series_dir: Path = Path(
        ".local/research/wildfire/processed/vegetation/vnp13a1_series"
    ),
    output_path: Path = Path(
        ".local/research/wildfire/staging/staging_vegetation_vnp13a1_2021_2025_v1.json.gz"
    ),
) -> dict[str, Any]:
    """Pre-assemble validated VNP13A1 v002 composite staging table across all 232 composites."""
    files = sorted(vnp_series_dir.glob("*_mugla_summary.json.gz"))
    composites: list[dict[str, Any]] = []
    for path in files:
        with gzip.open(path, "rt", encoding="utf-8") as handle:
            composites.append(json.load(handle))
    composites.sort(key=lambda item: str(item["composite_start_utc"]))

    prev_ndvi_by_cell: dict[str, float] = {}
    rows: list[dict[str, Any]] = []
    missing_counts = {
        "vnp13a1_ndvi_latest": 0,
        "vnp13a1_evi_latest": 0,
        "vnp13a1_ndvi_delta_prev": 0,
        "vnp13a1_veg_quality_fraction": 0,
    }

    for comp in composites:
        start_utc = str(comp["composite_start_utc"])
        end_utc = str(comp["composite_end_utc"])
        granule = str(comp["granule_title"])
        cell_map = comp.get("primary_cell_summaries", {})
        # primary_cell_summaries may be a dict or list
        if isinstance(cell_map, dict):
            iterable = list(cell_map.items())
        else:
            iterable = [(str(c.get("cell_key", "")), c) for c in cell_map]
        for cell_id, stats in sorted(iterable, key=lambda pair: pair[0]):
            ndvi = stats.get("ndvi_mean")
            evi = stats.get("evi_mean")
            q_frac_raw = stats.get("hq_fraction")
            if q_frac_raw is not None:
                q_frac: float | None = round(min(1.0, max(0.0, float(q_frac_raw))), 6)
            else:
                total_px = stats.get("total_pixels") or 0
                hq_px = stats.get("hq_rank_0_2_pixels") or 0
                q_frac = (
                    round(min(1.0, float(hq_px) / float(total_px)), 6)
                    if total_px > 0
                    else None
                )
            delta: float | None = None
            if ndvi is not None:
                ndvi_f = float(ndvi)
                if cell_id in prev_ndvi_by_cell:
                    delta = round(ndvi_f - prev_ndvi_by_cell[cell_id], 6)
                prev_ndvi_by_cell[cell_id] = ndvi_f
            else:
                missing_counts["vnp13a1_ndvi_latest"] += 1
            if evi is None:
                missing_counts["vnp13a1_evi_latest"] += 1
            if delta is None:
                missing_counts["vnp13a1_ndvi_delta_prev"] += 1
            if q_frac is None:
                missing_counts["vnp13a1_veg_quality_fraction"] += 1

            rows.append(
                {
                    "grid_id": "primary_10km",
                    "cell_id": cell_id,
                    "granule_title": granule,
                    "composite_start_utc": start_utc,
                    "composite_end_utc": end_utc,
                    "vnp13a1_ndvi_latest": round(float(ndvi), 6)
                    if ndvi is not None
                    else None,
                    "vnp13a1_evi_latest": round(float(evi), 6)
                    if evi is not None
                    else None,
                    "vnp13a1_ndvi_delta_prev": delta,
                    "vnp13a1_veg_quality_fraction": q_frac,
                }
            )

    first_start = (
        str(composites[0]["composite_start_utc"])[:10] if composites else "NONE"
    )
    last_start = (
        str(composites[-1]["composite_start_utc"])[:10] if composites else "NONE"
    )
    payload: dict[str, Any] = {
        "schema_version": STAGING_TABLE_SCHEMA_VERSION,
        "artifact_role": "WF_4B_PRE_ASSEMBLY_STAGING_TABLE",
        "is_model_ready_final_dataset": False,
        "negative_label_generation_blocked": True,
        "feature_registry_version": FROZEN_FEATURE_REGISTRY_VERSION,
        "feature_group": "VEGETATION",
        "source_dataset": "nasa_vnp13a1_v002",
        "leakage_class": "FORECAST_REQUIRES_PUBLICATION_PROOF",
        "as_of_eligible": False,
        "product_cadence": "16-day composite window on 8-day rolling step (46/year)",
        "composite_count": len(composites),
        "time_coverage": f"{first_start} to {last_start} ({len(composites)} unique composites)",
        "row_count": len(rows),
        "feature_columns": [
            "vnp13a1_ndvi_latest",
            "vnp13a1_evi_latest",
            "vnp13a1_ndvi_delta_prev",
            "vnp13a1_veg_quality_fraction",
            "vnp13a1_obs_age_days (computed at issue_time from composite_end_utc)",
            "vnp13a1_ndvi_seasonal_anomaly (DEFERRED_TO_TRAINING_SPLIT_FIT)",
        ],
        "missing_counts": missing_counts,
        "rows": rows,
    }
    size, digest = _write_json_gz(output_path, payload)
    return {
        "artifact_name": output_path.name,
        "path": output_path.as_posix(),
        "schema_version": STAGING_TABLE_SCHEMA_VERSION,
        "feature_group": "VEGETATION",
        "features_covered": [
            "vnp13a1_ndvi_latest",
            "vnp13a1_evi_latest",
            "vnp13a1_ndvi_delta_prev",
            "vnp13a1_veg_quality_fraction",
            "vnp13a1_obs_age_days",
        ],
        "deferred_split_fit_features": ["vnp13a1_ndvi_seasonal_anomaly"],
        "composite_count": len(composites),
        "row_count": len(rows),
        "time_coverage": payload["time_coverage"],
        "missing_counts": missing_counts,
        "size_bytes": size,
        "sha256": digest,
        "is_model_ready_final_dataset": False,
    }


def build_gfs_archived_forecast_staging(
    *,
    gfs_dir: Path = Path(
        ".local/research/wildfire/processed/meteorology/gfs_production"
    ),
    output_path: Path = Path(
        ".local/research/wildfire/staging/staging_gfs_0p25_2021_2025_v1.json.gz"
    ),
) -> dict[str, Any]:
    """Pre-assemble validated NOAA GFS 0.25 deg archived forecast staging table (strict_as_of=0)."""
    files = sorted(gfs_dir.glob("gfs_mugla_*.jsonl.gz"))
    rows: list[dict[str, Any]] = []
    strict_as_of_true = 0
    missing_t2m = 0
    missing_apcp = 0

    for path in files:
        by_lead: dict[int, dict[str, Any]] = {}
        init_utc = ""
        with gzip.open(path, "rt", encoding="utf-8") as handle:
            for line in handle:
                rec = json.loads(line)
                if rec.get("strict_as_of_eligible") is True:
                    strict_as_of_true += 1
                init_utc = str(rec.get("initialization_utc", init_utc))
                lead = int(rec["lead_hours"])
                slot = by_lead.setdefault(
                    lead,
                    {
                        "initialization_utc": init_utc,
                        "lead_hours": lead,
                        "valid_time_utc": rec.get("valid_time_utc"),
                        "strict_as_of_eligible": False,
                        "gfs_t2m_aoi_mean_degC": None,
                        "gfs_apcp_aoi_mean_mm": None,
                        "valid_cells": rec.get("valid_cells"),
                    },
                )
                if rec.get("variable") == "t2m":
                    slot["gfs_t2m_aoi_mean_degC"] = rec.get("mean")
                elif rec.get("variable") == "apcp":
                    slot["gfs_apcp_aoi_mean_mm"] = rec.get("mean")
        for lead in sorted(by_lead):
            row = by_lead[lead]
            if row["gfs_t2m_aoi_mean_degC"] is None:
                missing_t2m += 1
            if row["gfs_apcp_aoi_mean_mm"] is None:
                missing_apcp += 1
            rows.append(row)

    first_init = str(rows[0]["initialization_utc"])[:10] if rows else "NONE"
    last_init = str(rows[-1]["initialization_utc"])[:10] if rows else "NONE"
    payload: dict[str, Any] = {
        "schema_version": STAGING_TABLE_SCHEMA_VERSION,
        "artifact_role": "WF_4B_PRE_ASSEMBLY_STAGING_TABLE",
        "is_model_ready_final_dataset": False,
        "negative_label_generation_blocked": True,
        "feature_registry_version": FROZEN_FEATURE_REGISTRY_VERSION,
        "feature_group": "METEOROLOGY (ARCHIVED_GFS)",
        "source_dataset": "noaa_gfs_0p25_archive",
        "data_class": "ARCHIVED_FORECAST_NO_PUB_PROOF",
        "leakage_class": "FORECAST_REQUIRES_PUBLICATION_PROOF",
        "strict_as_of_eligible_count": strict_as_of_true,
        "run_count": len(files),
        "row_count": len(rows),
        "time_coverage": f"{first_init} to {last_init} ({len(files)} runs, Option G1 May-Oct + Feb 15-28)",
        "feature_columns": ["gfs_t2m_lead_point", "gfs_apcp_interval_sum"],
        "missing_counts": {
            "gfs_t2m_aoi_mean_degC": missing_t2m,
            "gfs_apcp_aoi_mean_mm": missing_apcp,
        },
        "rows": rows,
    }
    size, digest = _write_json_gz(output_path, payload)
    return {
        "artifact_name": output_path.name,
        "path": output_path.as_posix(),
        "schema_version": STAGING_TABLE_SCHEMA_VERSION,
        "feature_group": "METEOROLOGY (ARCHIVED_GFS)",
        "features_covered": ["gfs_t2m_lead_point", "gfs_apcp_interval_sum"],
        "run_count": len(files),
        "row_count": len(rows),
        "strict_as_of_eligible_count": strict_as_of_true,
        "time_coverage": payload["time_coverage"],
        "missing_counts": payload["missing_counts"],
        "size_bytes": size,
        "sha256": digest,
        "is_model_ready_final_dataset": False,
    }


def build_meteorology_reanalysis_staging_indices(
    *,
    wildfire_root: Path = Path(".local/research/wildfire"),
    staging_dir: Path = Path(".local/research/wildfire/staging"),
) -> list[dict[str, Any]]:
    """Pre-assemble validated staging index artifacts for Open-Meteo ERA5 and CDS ERA5-Land."""
    results: list[dict[str, Any]] = []

    # 1. Open-Meteo ERA5 (14 features, 40/40 batches, 2018-2025)
    om_summary = json.loads(
        (wildfire_root / "processed/meteorology/era5_multiyear_summary.json").read_text(
            encoding="utf-8"
        )
    )
    om_files = sorted(
        (wildfire_root / "processed/meteorology").glob("era5_mugla_hourly_*.jsonl.gz")
    )
    om_rows = [
        {
            "filename": p.name,
            "size_bytes": p.stat().st_size,
            "sha256": _sha256_file(p),
        }
        for p in om_files
    ]
    om_features = [
        "era5_t2m_mean_24h",
        "era5_t2m_max_24h",
        "era5_rh2m_min_24h",
        "era5_d2m_mean_24h",
        "era5_u10_mean_24h",
        "era5_v10_mean_24h",
        "era5_wind_speed_mean_24h",
        "era5_precip_sum_24h",
        "era5_precip_sum_72h",
        "era5_precip_sum_7d",
        "era5_precip_sum_14d",
        "era5_precip_sum_30d",
        "era5_soil_moisture_mean_7d",
        "era5_ssrd_mean_24h",
    ]
    om_payload = {
        "schema_version": STAGING_TABLE_SCHEMA_VERSION,
        "artifact_role": "WF_4B_PRE_ASSEMBLY_STAGING_INDEX",
        "is_model_ready_final_dataset": False,
        "negative_label_generation_blocked": True,
        "feature_registry_version": FROZEN_FEATURE_REGISTRY_VERSION,
        "feature_group": "METEOROLOGY (OPEN_METEO_ERA5)",
        "source_dataset": "open_meteo_era5_reanalysis",
        "leakage_class": "RETROSPECTIVE_REANALYSIS_ONLY",
        "as_of_eligible": False,
        "time_coverage": "2018-01-01T00:00Z to 2025-12-31T23:00Z (40/40 batches, 100%)",
        "total_hourly_point_rows": om_summary.get("total_hourly_point_rows"),
        "total_missing_variable_values": om_summary.get(
            "total_missing_variable_values", 0
        ),
        "feature_columns": om_features,
        "max_required_history_hours": 720,
        "row_count": len(om_rows),
        "annual_shards": om_rows,
    }
    om_out = staging_dir / "staging_meteorology_openmeteo_era5_index_v1.json.gz"
    om_size, om_sha = _write_json_gz(om_out, om_payload)
    results.append(
        {
            "artifact_name": om_out.name,
            "path": om_out.as_posix(),
            "schema_version": STAGING_TABLE_SCHEMA_VERSION,
            "feature_group": "METEOROLOGY (OPEN_METEO_ERA5)",
            "features_covered": om_features,
            "row_count": om_summary.get("total_hourly_point_rows"),
            "shard_count": len(om_rows),
            "time_coverage": om_payload["time_coverage"],
            "missing_counts": {
                "missing_variable_values": om_summary.get(
                    "total_missing_variable_values", 0
                )
            },
            "size_bytes": om_size,
            "sha256": om_sha,
            "is_model_ready_final_dataset": False,
        }
    )

    # 2. CDS ERA5-Land (3 features, 63/63 primary+warmup + 10 historical = 73/96 months)
    cds_cp = json.loads(
        (
            wildfire_root
            / "raw/cds/era5_land_monthly/cds_era5_land_monthly_checkpoint.json"
        ).read_text(encoding="utf-8")
    )
    cds_months = cds_cp.get("months", {})
    cds_rows = []
    for mk in sorted(cds_months):
        mv = cds_months[mk]
        cds_rows.append(
            {
                "month": mk,
                "status": mv.get("status"),
                "file_count": len(mv.get("files", [])),
                "file_size_bytes": mv.get("file_size_bytes"),
                "month_sha256": mv.get("sha256"),
                "source_revision_id": mv.get("source_revision_id"),
            }
        )
    cds_features = [
        "era5_land_t2m_mean_24h",
        "era5_land_tp_sum_24h",
        "era5_land_ssrd_mean_24h",
    ]
    cds_payload = {
        "schema_version": STAGING_TABLE_SCHEMA_VERSION,
        "artifact_role": "WF_4B_PRE_ASSEMBLY_STAGING_INDEX",
        "is_model_ready_final_dataset": False,
        "negative_label_generation_blocked": True,
        "feature_registry_version": FROZEN_FEATURE_REGISTRY_VERSION,
        "feature_group": "METEOROLOGY (CDS_ERA5_LAND)",
        "source_dataset": "cds_era5_land_reanalysis",
        "leakage_class": "RETROSPECTIVE_REANALYSIS_ONLY",
        "as_of_eligible": False,
        "time_coverage": "Primary 2021-2025 (60/60) + Warm-up 2020-10..12 (3/3) + 10 historical = 73/96 months",
        "optional_missing_historical_months": 23,
        "deaccumulation_policy": "00:00->01:00 UTC reset verified for tp and ssrd",
        "feature_columns": cds_features,
        "max_required_history_hours": 24,
        "row_count": len(cds_rows),
        "months": cds_rows,
    }
    cds_out = staging_dir / "staging_meteorology_cds_era5_land_index_v1.json.gz"
    cds_size, cds_sha = _write_json_gz(cds_out, cds_payload)
    results.append(
        {
            "artifact_name": cds_out.name,
            "path": cds_out.as_posix(),
            "schema_version": STAGING_TABLE_SCHEMA_VERSION,
            "feature_group": "METEOROLOGY (CDS_ERA5_LAND)",
            "features_covered": cds_features,
            "row_count": len(cds_rows),
            "time_coverage": cds_payload["time_coverage"],
            "missing_counts": {
                "missing_primary_months": 0,
                "missing_warmup_months": 0,
                "optional_missing_historical_months_2018_10_to_2020_09": 23,
            },
            "size_bytes": cds_size,
            "sha256": cds_sha,
            "is_model_ready_final_dataset": False,
        }
    )
    return results


def run_wf4b_pre_assembly_staging(
    *,
    wildfire_root: Path = Path(".local/research/wildfire"),
    terrain_root: Path = Path(".local/terrain"),
    aoi_path: Path = Path(".local/phase-2-def/mugla-reference.geojson"),
) -> dict[str, Any]:
    """Run local archive freeze manifest + all VIIRS-independent staging pre-assemblies."""
    staging_dir = wildfire_root / "staging"
    manifest_out = wildfire_root / "manifests/local_scientific_archive_manifest_v1.json"

    archive_manifest = build_local_scientific_archive_manifest(
        wildfire_root=wildfire_root,
        terrain_root=terrain_root,
        output_path=manifest_out,
    )
    artifacts: list[dict[str, Any]] = [
        build_static_terrain_staging(
            terrain_processed_dir=terrain_root / "processed/mugla-v1",
            aoi_path=aoi_path,
            output_path=staging_dir / "staging_terrain_features_v1.json.gz",
        ),
        build_static_land_cover_staging(
            worldcover_summary_path=wildfire_root
            / "processed/land_cover/worldcover_2021_grid_summaries.json",
            output_path=staging_dir / "staging_land_cover_features_v1.json.gz",
        ),
        build_calendar_staging(
            output_path=staging_dir / "staging_calendar_features_2021_2025_v1.json.gz",
        ),
        build_vegetation_vnp13a1_staging(
            vnp_series_dir=wildfire_root / "processed/vegetation/vnp13a1_series",
            output_path=staging_dir / "staging_vegetation_vnp13a1_2021_2025_v1.json.gz",
        ),
        build_gfs_archived_forecast_staging(
            gfs_dir=wildfire_root / "processed/meteorology/gfs_production",
            output_path=staging_dir / "staging_gfs_0p25_2021_2025_v1.json.gz",
        ),
        *build_meteorology_reanalysis_staging_indices(
            wildfire_root=wildfire_root,
            staging_dir=staging_dir,
        ),
    ]

    staging_manifest: dict[str, Any] = {
        "schema_version": STAGING_MANIFEST_SCHEMA_VERSION,
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "is_model_ready_final_dataset": False,
        "negative_label_generation_blocked": True,
        "global_wf_4a_status": "IN_PROGRESS — WAITING_FOR_VIIRS",
        "feature_registry_version": FROZEN_FEATURE_REGISTRY_VERSION,
        "archive_manifest_path": manifest_out.as_posix(),
        "archive_manifest_sha256": archive_manifest["manifest_file_sha256"],
        "viirs_independent_features_total": 41,
        "viirs_independent_direct_staged": 40,
        "viirs_independent_deferred_split_fit": 1,
        "viirs_dependent_features_blocked": 5,
        "artifact_count": len(artifacts),
        "artifacts": artifacts,
    }
    sm_path = staging_dir / "staging_manifest_v1.json"
    sm_size, sm_sha = _write_json_atomic(sm_path, staging_manifest)
    staging_manifest["staging_manifest_bytes"] = sm_size
    staging_manifest["staging_manifest_sha256"] = sm_sha
    return staging_manifest
