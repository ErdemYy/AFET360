"""Phase 4A-R2 Muğla-AOI-only VNP13A1 NDVI/EVI extraction and 2018-2025 CMR inventory."""

from __future__ import annotations

from datetime import UTC, datetime
import gzip
import json
from pathlib import Path
import re
import time
import tracemalloc
from typing import Any
from urllib.parse import urlparse

import h5py
import httpx
import numpy as np
from pyproj import Transformer
from rasterio.features import rasterize
from rasterio.transform import from_bounds
from shapely.ops import transform as shapely_transform  # type: ignore[import-untyped]

from .cds_client import get_process_rss_bytes
from .earthdata_coverage import (
    CMR_GRANULES_URL,
    NASA_LICENSE,
    download_earthdata_granule,
)
from .grid import MuglaSpatialContext
from .manifests import (
    AcquisitionManifest,
    deterministic_provenance_id,
    deterministic_revision_id,
    file_sha256,
    write_atomic_bytes,
    write_atomic_json,
)

MODIS_SINUSOIDAL_PROJ = "+proj=sinu +R=6371007.181 +nadgrids=@null +wktext +no_defs"
VNP13A1_SCALE_FACTOR = 0.0001
VNP13A1_FILL_VALUES: tuple[int, ...] = (-15000, -13000)
VNP13A1_FILL_VALUE = -15000

# Official NASA VIIRS VNP13A1 v002 HDF5 '500 m 16 days pixel reliability' Legend Rank Keys
# Verified directly from HDF5 dataset attribute Legend (NOT MODIS MOD13A1 0..3 codes!):
VNP13A1_PIXEL_RELIABILITY_MAP: dict[int, str] = {
    -4: "water",
    -1: "nodata",
    0: "excellent",
    1: "good",
    2: "acceptable",
    3: "marginal",
    4: "pass",
    5: "questionable",
    6: "poor",
    7: "cloud_shadow",
    8: "snow_ice",
    9: "cloud",
    10: "estimated",
    11: "ltavg",
}

# Usable high-to-acceptable quality ranks for VIIRS VNP13A1 (Excellent=0, Good=1, Acceptable=2)
VNP13A1_HIGH_QUALITY_RANKS: tuple[int, ...] = (0, 1, 2)


def decode_vnp13a1_vi_quality_bits(vi_quality: np.ndarray) -> dict[str, int]:
    """Decode official 16-bit VNP13A1 v002 '500 m 16 days VI Quality' bitfield."""
    q = np.asarray(vi_quality, dtype=np.uint16)
    fill_mask = q == 65535
    valid = ~fill_mask
    modland = q & 0b11
    land_water = (q >> 11) & 0b111
    snow_ice_bit = (q >> 14) & 0b1
    shadow_bit = (q >> 15) & 0b1
    mixed_cloud_bit = (q >> 10) & 0b1
    adj_cloud_bit = (q >> 8) & 0b1
    return {
        "total_pixels": int(q.size),
        "fill_65535": int(np.sum(fill_mask)),
        "modland_00_good": int(np.sum(valid & (modland == 0))),
        "modland_01_check_other_qa": int(np.sum(valid & (modland == 1))),
        "modland_10_probably_cloudy": int(np.sum(valid & (modland == 2))),
        "modland_11_not_produced": int(np.sum(valid & (modland == 3))),
        "land_only_flag_001": int(np.sum(valid & (land_water == 1))),
        "coastline_flag_010": int(np.sum(valid & (land_water == 2))),
        "water_flags_000_011_101_111": int(np.sum(valid & np.isin(land_water, [0, 3, 5, 7]))),
        "possible_snow_ice_bit14_yes": int(np.sum(valid & (snow_ice_bit == 1))),
        "possible_shadow_bit15_yes": int(np.sum(valid & (shadow_bit == 1))),
        "mixed_clouds_bit10_yes": int(np.sum(valid & (mixed_cloud_bit == 1))),
        "adjacent_cloud_bit8_yes": int(np.sum(valid & (adj_cloud_bit == 1))),
    }


def _parse_struct_metadata_bounds(h5_file: h5py.File) -> tuple[float, float, float, float]:
    """Parse official UpperLeftPointMtrs / LowerRightMtrs from HDF-EOS StructMetadata.0."""
    raw = h5_file["HDFEOS INFORMATION"]["StructMetadata.0"][()]
    text = raw.decode("utf-8", errors="replace") if isinstance(raw, bytes) else str(raw)
    ul_m = re.search(r"UpperLeftPointMtrs=\(([-0-9.eE+]+),([-0-9.eE+]+)\)", text)
    lr_m = re.search(r"LowerRightMtrs=\(([-0-9.eE+]+),([-0-9.eE+]+)\)", text)
    if not ul_m or not lr_m:
        raise ValueError("Could not parse UpperLeftPointMtrs / LowerRightMtrs from StructMetadata.0")
    ulx, uly = float(ul_m.group(1)), float(ul_m.group(2))
    lrx, lry = float(lr_m.group(1)), float(lr_m.group(2))
    return ulx, lry, lrx, uly  # west, south, east, north in sinusoidal meters


def compute_mugla_only_vnp13a1_stats(
    *,
    h5_path: Path,
    ctx: MuglaSpatialContext,
    processed_dir: Path,
    manifest_dir: Path,
) -> dict[str, Any]:
    """Extract Muğla-AOI-ONLY VNP13A1 NDVI/EVI statistics from existing h20v05 tile (no re-download)."""
    if not h5_path.is_file():
        raise FileNotFoundError(f"Existing VNP13A1 pilot tile not found: {h5_path}")

    with h5py.File(h5_path, "r") as f:
        west_m, south_m, east_m, north_m = _parse_struct_metadata_bounds(f)
        grid_root = f["HDFEOS"]["GRIDS"]["VIIRS_Grid_16Day_VI_500m"]["Data Fields"]
        ndvi_raw = np.asarray(grid_root["500 m 16 days NDVI"][:], dtype=np.int32)
        evi_raw = np.asarray(grid_root["500 m 16 days EVI"][:], dtype=np.int32)
        rel = np.asarray(grid_root["500 m 16 days pixel reliability"][:], dtype=np.int16)
        vi_qa = (
            np.asarray(grid_root["500 m 16 days VI Quality"][:], dtype=np.uint16)
            if "500 m 16 days VI Quality" in grid_root
            else None
        )

    h, w = ndvi_raw.shape
    sinu_transform = from_bounds(west_m, south_m, east_m, north_m, w, h)
    to_sinu = Transformer.from_crs("EPSG:4326", MODIS_SINUSOIDAL_PROJ, always_xy=True)
    aoi_sinu = shapely_transform(to_sinu.transform, ctx.aoi_wgs84)

    aoi_mask = rasterize(
        [(aoi_sinu, 1)],
        out_shape=(h, w),
        transform=sinu_transform,
        fill=0,
        dtype=np.uint8,
        all_touched=False,
    ).astype(bool)

    def _summarize(mask: np.ndarray) -> dict[str, Any]:
        sub_ndvi = ndvi_raw[mask]
        sub_evi = evi_raw[mask]
        sub_rel = rel[mask]
        r_vals, r_counts = np.unique(sub_rel, return_counts=True)
        rel_counts = {
            VNP13A1_PIXEL_RELIABILITY_MAP.get(int(v), f"code_{int(v)}"): int(c)
            for v, c in zip(r_vals, r_counts, strict=True)
        }
        not_fill_n = ~np.isin(sub_ndvi, list(VNP13A1_FILL_VALUES))
        not_fill_e = ~np.isin(sub_evi, list(VNP13A1_FILL_VALUES))
        # Rank 0 (Excellent) only AND Ranks 0..2 (Excellent/Good/Acceptable) reported separately
        exc_n = (sub_rel == 0) & (sub_ndvi >= -10000) & (sub_ndvi <= 10000) & not_fill_n
        exc_e = (sub_rel == 0) & (sub_evi >= -10000) & (sub_evi <= 10000) & not_fill_e
        hq_n = np.isin(sub_rel, list(VNP13A1_HIGH_QUALITY_RANKS)) & (sub_ndvi >= -10000) & (sub_ndvi <= 10000) & not_fill_n
        hq_e = np.isin(sub_rel, list(VNP13A1_HIGH_QUALITY_RANKS)) & (sub_evi >= -10000) & (sub_evi <= 10000) & not_fill_e
        ndvi_v = sub_ndvi[exc_n].astype(np.float64) * VNP13A1_SCALE_FACTOR
        evi_v = sub_evi[exc_e].astype(np.float64) * VNP13A1_SCALE_FACTOR
        ndvi_hq = sub_ndvi[hq_n].astype(np.float64) * VNP13A1_SCALE_FACTOR
        evi_hq = sub_evi[hq_e].astype(np.float64) * VNP13A1_SCALE_FACTOR
        out: dict[str, Any] = {
            "total_pixels": int(sub_ndvi.size),
            "pixel_reliability_counts": rel_counts,
            "good_quality_ndvi": {
                "rank_filter": "rank==0 (Excellent)",
                "count": int(ndvi_v.size),
                "min": round(float(np.min(ndvi_v)), 4) if ndvi_v.size else None,
                "max": round(float(np.max(ndvi_v)), 4) if ndvi_v.size else None,
                "mean": round(float(np.mean(ndvi_v)), 4) if ndvi_v.size else None,
                "median": round(float(np.median(ndvi_v)), 4) if ndvi_v.size else None,
            },
            "good_quality_evi": {
                "rank_filter": "rank==0 (Excellent)",
                "count": int(evi_v.size),
                "min": round(float(np.min(evi_v)), 4) if evi_v.size else None,
                "max": round(float(np.max(evi_v)), 4) if evi_v.size else None,
                "mean": round(float(np.mean(evi_v)), 4) if evi_v.size else None,
            },
            "high_quality_ranks_0_1_2_ndvi": {
                "rank_filter": "rank in {0:Excellent, 1:Good, 2:Acceptable}",
                "count": int(ndvi_hq.size),
                "mean": round(float(np.mean(ndvi_hq)), 4) if ndvi_hq.size else None,
                "median": round(float(np.median(ndvi_hq)), 4) if ndvi_hq.size else None,
            },
            "high_quality_ranks_0_1_2_evi": {
                "rank_filter": "rank in {0:Excellent, 1:Good, 2:Acceptable}",
                "count": int(evi_hq.size),
                "mean": round(float(np.mean(evi_hq)), 4) if evi_hq.size else None,
            },
        }
        if vi_qa is not None:
            out["vi_quality_bitfield"] = decode_vnp13a1_vi_quality_bits(vi_qa[mask])
        return out

    # Query 2018-2025 VNP13A1 multi-year CMR count for Muğla (h20v05)
    by_year_hits: dict[str, int] = {}
    with httpx.Client(timeout=25.0, verify=True) as client:
        for yr in range(2018, 2026):
            r = client.get(
                CMR_GRANULES_URL,
                params={
                    "short_name": "VNP13A1",
                    "bounding_box": "27.1,36.2,29.8,37.65",
                    "temporal": f"{yr}-01-01T00:00:00Z,{yr}-12-31T23:59:59Z",
                    "page_size": 1,
                },
            )
            by_year_hits[str(yr)] = int(r.headers.get("cmr-hits", "0")) if r.status_code == 200 else 0

    total_granules_8yr = sum(by_year_hits.values())
    est_8yr_gib = round(total_granules_8yr * 60.0 / 1024.0, 2)

    aoi_stats = _summarize(aoi_mask)
    report: dict[str, Any] = {
        "computed_at_utc": datetime.now(UTC).isoformat(),
        "source_file": h5_path.name,
        "source_sha256": file_sha256(h5_path),
        "product": "VNP13A1",
        "collection": "002",
        "tile_id": "h20v05",
        "composite_period_utc": {"start": "2022-05-17T00:00:00Z", "end": "2022-06-01T23:59:59Z"},
        "scale_factor": VNP13A1_SCALE_FACTOR,
        "fill_value": VNP13A1_FILL_VALUE,
        "audit_finding": (
            "Previous Phase 4A-R counts (1,316,970 good / 263,725 snow_ice) were for the ENTIRE "
            "2400x2400 h20v05 tile (Anatolia/Black Sea/Aegean), NOT Muğla AOI v1 alone. "
            "Muğla-AOI-only statistics are strictly separated below."
        ),
        "full_tile_h20v05_stats": _summarize(np.ones((h, w), dtype=bool)),
        "mugla_aoi_only_stats": aoi_stats,
        "multiyear_2018_2025_cmr_inventory": {
            "by_year_granules": by_year_hits,
            "total_granules_2018_2025": total_granules_8yr,
            "estimated_raw_transfer_gib": est_8yr_gib,
            "scientific_notes": [
                "Static 2021 WorldCover is strictly separated from time-varying 16-day NDVI/EVI.",
                "NDVI/EVI is NOT physical fuel moisture.",
                "16-day composite MUST NOT be used for forecast_issue_time < composite_end_time + publication_latency.",
            ],
        },
    }
    out_path = processed_dir / "vnp13a1_mugla_aoi_stats.json"
    write_atomic_json(out_path, report)
    digest = file_sha256(out_path)
    rev_id = deterministic_revision_id("vnp13a1_mugla_aoi_pilot", "VNP13A1", "2022-05-17", digest)
    prov_id = deterministic_provenance_id(rev_id, "vnp13a1-sinusoidal-aoi-clip.v1")
    manifest = AcquisitionManifest(
        dataset_id="vnp13a1_mugla_aoi_only_2022_05_17",
        provider="nasa_earthdata",
        product="VNP13A1 (Muğla AOI v1 clipped statistics)",
        product_version="002",
        data_origin="OBSERVED",
        source_url_redacted=CMR_GRANULES_URL,
        query_params_redacted={"tile": "h20v05", "aoi": "mugla-research:v1", "reused_existing_tile": True},
        requested_temporal_coverage={"start": "2022-05-17T00:00:00Z", "end": "2022-06-01T23:59:59Z"},
        returned_temporal_coverage={"start": "2022-05-17T00:00:00Z", "end": "2022-06-01T23:59:59Z"},
        retrieved_at=datetime.now(UTC),
        publication_evidence="UNKNOWN",
        as_of_eligible=False,
        coverage_status="SUFFICIENT",
        record_count=int(aoi_stats["total_pixels"]),
        accepted_count=int(aoi_stats["good_quality_ndvi"]["count"]),
        rejected_count=0,
        duplicate_count=0,
        missing_count=0,
        file_size_bytes=out_path.stat().st_size,
        sha256=digest,
        license_ref=NASA_LICENSE,
        attribution="NASA EOSDIS LP DAAC (VNP13A1 v002).",
        source_revision_id=rev_id,
        provenance_record_id=prov_id,
        acquisition_status="COMPLETED",
        local_artifact_ref=str(out_path).replace("\\", "/"),
    )
    manifest.save(manifest_dir / "vnp13a1_mugla_aoi_pilot_manifest.json")
    return report


def audit_vnp13a1_tile_coverage_and_inventory(
    *,
    processed_dir: Path,
    start_year: int = 2021,
    end_year: int = 2025,
) -> dict[str, Any]:
    """Enumerate all VNP13A1 granules in CMR intersecting Muğla bbox and verify Sinusoidal tile IDs."""
    processed_dir.mkdir(parents=True, exist_ok=True)
    bbox = "27.1,36.2,29.8,37.65"
    granules: list[dict[str, Any]] = []
    tile_counts: dict[str, int] = {}
    by_year: dict[str, dict[str, Any]] = {}

    with httpx.Client(timeout=30.0, verify=True) as client:
        for yr in range(start_year, end_year + 1):
            yr_granules: list[dict[str, Any]] = []
            page_num = 1
            while True:
                r = client.get(
                    CMR_GRANULES_URL,
                    params={
                        "short_name": "VNP13A1",
                        "bounding_box": bbox,
                        "temporal": f"{yr}-01-01T00:00:00Z,{yr}-12-31T23:59:59Z",
                        "page_size": 200,
                        "page_num": page_num,
                    },
                )
                if r.status_code != 200:
                    break
                entries = r.json().get("feed", {}).get("entry", [])
                if not entries:
                    break
                for e in entries:
                    title = str(e.get("title") or "")
                    m_tile = re.search(r"(h\d{2}v\d{2})", title)
                    tile_id = m_tile.group(1) if m_tile else "unknown"
                    tile_counts[tile_id] = tile_counts.get(tile_id, 0) + 1
                    data_url = None
                    for lk in e.get("links", []):
                        href = str(lk.get("href", ""))
                        if lk.get("rel", "").endswith("/data#") and href.endswith(".h5"):
                            data_url = href
                            break
                    sz_mb = round(float(e.get("granule_size") or 0.0), 3)
                    rec = {
                        "id": e.get("id"),
                        "title": title,
                        "tile_id": tile_id,
                        "year": yr,
                        "time_start": e.get("time_start"),
                        "time_end": e.get("time_end"),
                        "updated": e.get("updated"),
                        "size_mb": sz_mb,
                        "data_url": data_url,
                    }
                    yr_granules.append(rec)
                    granules.append(rec)
                if len(entries) < 200:
                    break
                page_num += 1

            yr_tiles: dict[str, int] = {}
            for g in yr_granules:
                yr_tiles[g["tile_id"]] = yr_tiles.get(g["tile_id"], 0) + 1
            by_year[str(yr)] = {
                "granule_count": len(yr_granules),
                "tiles": yr_tiles,
                "total_size_mb": round(sum(g["size_mb"] for g in yr_granules), 2),
            }

    total_mb = sum(g["size_mb"] for g in granules)
    report = {
        "audited_at_utc": datetime.now(UTC).isoformat(),
        "product": "VNP13A1",
        "collection": "002",
        "years": [start_year, end_year],
        "bbox_wgs84": bbox,
        "total_granules": len(granules),
        "unique_tiles_found": sorted(tile_counts.keys()),
        "tile_granule_counts": tile_counts,
        "total_estimated_raw_gib": round(total_mb / 1024.0, 3),
        "fits_within_15_gib_budget": (total_mb / 1024.0) <= 15.0,
        "by_year": by_year,
        "granules": granules,
    }
    write_atomic_json(processed_dir / f"vnp13a1_{start_year}_{end_year}_inventory.json", report)
    return report


def run_vnp13a1_streaming_acquisition(
    *,
    bearer_token: str,
    ctx: MuglaSpatialContext,
    temp_dir: Path,
    processed_dir: Path,
    manifest_dir: Path,
    inventory: dict[str, Any],
    existing_pilot_h5: Path | None = None,
    max_granules: int | None = None,
    max_transfer_bytes: int = 15 * 1024**3,  # Strict <= 15 GiB cap
    max_wall_seconds: float | None = 600.0,
) -> dict[str, Any]:
    """Controlled streaming VNP13A1 acquisition & Muğla AOI + 229 primary grid aggregation.

    - Reuses existing pilot HDF5 if matched (never re-downloads verified pilot).
    - Downloads remaining granules to temp_dir, extracts Muğla AOI + 229 primary grid stats
      using official VNP13A1 v002 pixel reliability + VI Quality bitfield, and cleans ONLY own temp file.
    - Separates composite_start, composite_end, and publication_evidence (UNKNOWN / CMR updated only).
    - Never labels NDVI/EVI as fuel moisture; never uses future composites as historical as-of features.
    """
    temp_dir.mkdir(parents=True, exist_ok=True)
    out_dir = processed_dir / "vnp13a1_series"
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_dir.mkdir(parents=True, exist_ok=True)

    cp_path = out_dir / "vnp13a1_streaming_checkpoint.json"
    state: dict[str, Any] = (
        json.loads(cp_path.read_text(encoding="utf-8"))
        if cp_path.is_file()
        else {"granules": {}, "total_network_bytes": 0, "updated_at": None}
    )

    def _save_cp() -> None:
        state["updated_at"] = datetime.now(UTC).isoformat()
        write_atomic_json(cp_path, state)

    to_sinu = Transformer.from_crs("EPSG:4326", MODIS_SINUSOIDAL_PROJ, always_xy=True)
    aoi_sinu = shapely_transform(to_sinu.transform, ctx.aoi_wgs84)

    # Pre-cache primary cell geometries in MODIS Sinusoidal for fast per-granule rasterization
    primary_cell_list = sorted(ctx.primary_cells.values(), key=lambda c: c.cell_key)
    # Build cell index raster lazily per tile bounds (h20v05 bounds are constant across all h20v05 granules)
    cached_masks: dict[tuple[float, float, float, float, int, int], tuple[np.ndarray, np.ndarray]] = {}

    def _get_masks(west_m: float, south_m: float, east_m: float, north_m: float, h: int, w: int) -> tuple[np.ndarray, np.ndarray]:
        key = (round(west_m, 2), round(south_m, 2), round(east_m, 2), round(north_m, 2), h, w)
        if key in cached_masks:
            return cached_masks[key]
        sinu_tf = from_bounds(west_m, south_m, east_m, north_m, w, h)
        aoi_m = rasterize([(aoi_sinu, 1)], out_shape=(h, w), transform=sinu_tf, fill=0, dtype=np.uint8, all_touched=False).astype(bool)
        # Rasterize primary cell IDs (1..N) onto Sinusoidal grid for exact cell aggregation
        from shapely.geometry import box as shapely_box  # type: ignore[import-untyped]

        inv_tf = Transformer.from_crs("EPSG:32635", MODIS_SINUSOIDAL_PROJ, always_xy=True)
        shapes = []
        for idx, cell in enumerate(primary_cell_list, start=1):
            c_box_32635 = shapely_box(
                cell.col * 10000.0,
                cell.row * 10000.0,
                (cell.col + 1) * 10000.0,
                (cell.row + 1) * 10000.0,
            )
            shapes.append((shapely_transform(inv_tf.transform, c_box_32635), idx))
        cell_id_ras = rasterize(shapes, out_shape=(h, w), transform=sinu_tf, fill=0, dtype=np.int16, all_touched=False)
        cached_masks[key] = (aoi_m, cell_id_ras)
        return aoi_m, cell_id_ras

    t0 = time.perf_counter()
    bytes_this_run = 0
    granules_this_run = 0
    peak_rss_bytes = get_process_rss_bytes()
    peak_traced_bytes = 0
    stop_reason: str | None = None

    # Sort chronologically for reproducible series
    granule_list = sorted(inventory.get("granules", []), key=lambda g: (str(g.get("time_start")), str(g.get("tile_id"))))

    for g in granule_list:
        title = str(g["title"])
        out_gz = out_dir / f"{title}_mugla_summary.json.gz"
        if state["granules"].get(title, {}).get("status") == "COMPLETED" and out_gz.is_file():
            continue

        if max_granules is not None and granules_this_run >= max_granules:
            stop_reason = f"Reached max_granules={max_granules} limit for controlled run"
            break
        if max_wall_seconds is not None and (time.perf_counter() - t0) >= max_wall_seconds:
            stop_reason = f"Reached max_wall_seconds={max_wall_seconds}s safety limit"
            break
        est_bytes = int(float(g.get("size_mb", 60.0)) * 1024**2)
        if int(state.get("total_network_bytes", 0)) + est_bytes > max_transfer_bytes:
            stop_reason = f"Would exceed max_transfer_bytes={max_transfer_bytes} budget limit"
            break

        data_url = g.get("data_url")
        if not data_url:
            continue

        reused_existing = False
        tmp_path: Path | None = None
        if existing_pilot_h5 and existing_pilot_h5.is_file() and existing_pilot_h5.stem == title:
            h5_to_read = existing_pilot_h5
            reused_existing = True
            dl_bytes = 0
            src_sha = file_sha256(existing_pilot_h5)
            retrieved_at_iso = datetime.now(UTC).isoformat()
        else:
            fname = Path(urlparse(data_url).path).name
            tmp_path = temp_dir / fname
            try:
                dl = download_earthdata_granule(
                    url=data_url,
                    dest_path=tmp_path,
                    bearer_token=bearer_token,
                    max_bytes=250 * 1024**2,
                )
            except Exception as exc:
                state["granules"][title] = {
                    "status": "FAILED",
                    "error": f"{type(exc).__name__}: {str(exc)[:160]}",
                    "failed_at_utc": datetime.now(UTC).isoformat(),
                }
                _save_cp()
                continue
            h5_to_read = tmp_path
            dl_bytes = int(dl["file_size_bytes"])
            src_sha = str(dl["sha256"])
            retrieved_at_iso = datetime.now(UTC).isoformat()
            bytes_this_run += dl_bytes
            state["total_network_bytes"] = int(state.get("total_network_bytes", 0)) + dl_bytes

        tracemalloc.start()
        try:
            with h5py.File(h5_to_read, "r") as f:
                west_m, south_m, east_m, north_m = _parse_struct_metadata_bounds(f)
                grid_root = f["HDFEOS"]["GRIDS"]["VIIRS_Grid_16Day_VI_500m"]["Data Fields"]
                ndvi_raw = np.asarray(grid_root["500 m 16 days NDVI"][:], dtype=np.int32)
                evi_raw = np.asarray(grid_root["500 m 16 days EVI"][:], dtype=np.int32)
                rel = np.asarray(grid_root["500 m 16 days pixel reliability"][:], dtype=np.int16)
                vi_qa = (
                    np.asarray(grid_root["500 m 16 days VI Quality"][:], dtype=np.uint16)
                    if "500 m 16 days VI Quality" in grid_root
                    else None
                )

            h, w = ndvi_raw.shape
            aoi_mask, cell_id_ras = _get_masks(west_m, south_m, east_m, north_m, h, w)

            # AOI-level summary
            sub_ndvi = ndvi_raw[aoi_mask]
            sub_evi = evi_raw[aoi_mask]
            sub_rel = rel[aoi_mask]
            r_vals, r_counts = np.unique(sub_rel, return_counts=True)
            rel_counts = {
                VNP13A1_PIXEL_RELIABILITY_MAP.get(int(v), f"code_{int(v)}"): int(c)
                for v, c in zip(r_vals, r_counts, strict=True)
            }
            not_fill_n = ~np.isin(sub_ndvi, list(VNP13A1_FILL_VALUES))
            not_fill_e = ~np.isin(sub_evi, list(VNP13A1_FILL_VALUES))
            hq_n_mask = np.isin(sub_rel, list(VNP13A1_HIGH_QUALITY_RANKS)) & (sub_ndvi >= -10000) & (sub_ndvi <= 10000) & not_fill_n
            hq_e_mask = np.isin(sub_rel, list(VNP13A1_HIGH_QUALITY_RANKS)) & (sub_evi >= -10000) & (sub_evi <= 10000) & not_fill_e
            ndvi_hq = sub_ndvi[hq_n_mask].astype(np.float64) * VNP13A1_SCALE_FACTOR
            evi_hq = sub_evi[hq_e_mask].astype(np.float64) * VNP13A1_SCALE_FACTOR

            # Per-primary-cell summary (229 cells)
            cell_rows: list[dict[str, Any]] = []
            valid_hq_2d = (
                aoi_mask
                & np.isin(rel, list(VNP13A1_HIGH_QUALITY_RANKS))
                & (ndvi_raw >= -10000)
                & (ndvi_raw <= 10000)
                & ~np.isin(ndvi_raw, list(VNP13A1_FILL_VALUES))
            )
            for idx, cell in enumerate(primary_cell_list, start=1):
                c_mask = (cell_id_ras == idx) & aoi_mask
                total_c = int(np.sum(c_mask))
                if total_c == 0:
                    continue
                c_hq = c_mask & valid_hq_2d
                hq_c = int(np.sum(c_hq))
                ndvi_c = ndvi_raw[c_hq].astype(np.float64) * VNP13A1_SCALE_FACTOR if hq_c else np.array([])
                evi_c = evi_raw[c_hq].astype(np.float64) * VNP13A1_SCALE_FACTOR if hq_c else np.array([])
                cell_rows.append(
                    {
                        "cell_key": cell.cell_key,
                        "total_pixels": total_c,
                        "hq_rank_0_2_pixels": hq_c,
                        "hq_fraction": round(hq_c / total_c, 4),
                        "ndvi_mean": round(float(np.mean(ndvi_c)), 4) if hq_c else None,
                        "evi_mean": round(float(np.mean(evi_c)), 4) if hq_c else None,
                    }
                )

            rev_id = deterministic_revision_id("vnp13a1_mugla_series", "VNP13A1", title, src_sha)
            prov_id = deterministic_provenance_id(rev_id, "vnp13a1-mugla-qa-v002-streaming.v1")
            payload = {
                "product": "VNP13A1",
                "collection": "002",
                "granule_title": title,
                "granule_id": g.get("id"),
                "tile_id": g.get("tile_id"),
                "composite_start_utc": g.get("time_start"),
                "composite_end_utc": g.get("time_end"),
                "cmr_updated_utc": g.get("updated"),
                "publication_evidence": "UNKNOWN",
                "as_of_eligible": False,
                "retrieved_at_utc": retrieved_at_iso,
                "reused_existing_pilot": reused_existing,
                "source_sha256": src_sha,
                "source_revision_id": str(rev_id),
                "provenance_record_id": str(prov_id),
                "qa_schema": "VNP13A1 v002 official HDF5 rank keys (0=Excellent, 1=Good, 2=Acceptable, 8=Snow/Ice, 9=Cloud)",
                "aoi_total_pixels": int(sub_ndvi.size),
                "aoi_pixel_reliability_counts": rel_counts,
                "aoi_vi_quality_bitfield": decode_vnp13a1_vi_quality_bits(vi_qa[aoi_mask]) if vi_qa is not None else None,
                "aoi_hq_ndvi_count": int(ndvi_hq.size),
                "aoi_hq_ndvi_mean": round(float(np.mean(ndvi_hq)), 4) if ndvi_hq.size else None,
                "aoi_hq_evi_mean": round(float(np.mean(evi_hq)), 4) if evi_hq.size else None,
                "primary_cells_covered": len(cell_rows),
                "primary_cell_summaries": cell_rows,
            }
            write_atomic_bytes(out_gz, gzip.compress(json.dumps(payload, separators=(",", ":")).encode("utf-8"), compresslevel=6))
            derived_sha = file_sha256(out_gz)
            _, peak_traced = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            peak_traced_bytes = max(peak_traced_bytes, peak_traced)
            peak_rss_bytes = max(peak_rss_bytes, get_process_rss_bytes())

            state["granules"][title] = {
                "status": "COMPLETED",
                "tile_id": g.get("tile_id"),
                "composite_start_utc": g.get("time_start"),
                "composite_end_utc": g.get("time_end"),
                "network_bytes": dl_bytes,
                "reused_existing_pilot": reused_existing,
                "source_sha256": src_sha,
                "derived_gz_bytes": out_gz.stat().st_size,
                "derived_sha256": derived_sha,
                "aoi_hq_ndvi_mean": payload["aoi_hq_ndvi_mean"],
                "aoi_snow_ice_rank8_pixels": rel_counts.get("snow_ice", 0),
                "aoi_cloud_rank9_pixels": rel_counts.get("cloud", 0),
                "source_revision_id": str(rev_id),
                "provenance_record_id": str(prov_id),
            }
            _save_cp()
            granules_this_run += 1
        finally:
            if tracemalloc.is_tracing():
                tracemalloc.stop()
            # Clean ONLY our own temporary downloaded file inside temp_dir!
            if tmp_path is not None and tmp_path.is_file():
                resolved_file = tmp_path.resolve()
                resolved_root = temp_dir.resolve()
                if resolved_root in resolved_file.parents:
                    resolved_file.unlink()

    completed = [k for k, v in state["granules"].items() if v.get("status") == "COMPLETED"]
    failed = [k for k, v in state["granules"].items() if v.get("status") == "FAILED"]
    total_net = int(state.get("total_network_bytes", 0))
    total_derived = sum(int(v.get("derived_gz_bytes", 0)) for v in state["granules"].values() if v.get("status") == "COMPLETED")
    summary = {
        "updated_at_utc": datetime.now(UTC).isoformat(),
        "product": "VNP13A1",
        "collection": "002",
        "planned_granules": len(granule_list),
        "completed_granules_total": len(completed),
        "completed_this_run": granules_this_run,
        "failed_granules": len(failed),
        "pending_granules": max(0, len(granule_list) - len(completed)),
        "network_mib_this_run": round(bytes_this_run / (1024**2), 2),
        "total_network_gib": round(total_net / (1024**3), 3),
        "total_derived_mib": round(total_derived / (1024**2), 3),
        "temp_files_remaining": len(list(temp_dir.glob("*"))),
        "peak_process_rss_mib": round(peak_rss_bytes / (1024**2), 2),
        "peak_traced_python_ram_mib": round(peak_traced_bytes / (1024**2), 2),
        "stop_reason": stop_reason,
        "scientific_boundaries": [
            "NDVI/EVI is vegetation greenness index, NOT physical fuel moisture.",
            "Composite start, end, and publication_evidence=UNKNOWN are stored separately; as_of_eligible=False.",
            "Future composites (composite_end_utc > forecast_issue_time) must never be used as historical features.",
        ],
    }
    out_sum = processed_dir / "vnp13a1_streaming_summary.json"
    write_atomic_json(out_sum, summary)
    sum_sha = file_sha256(out_sum)
    rev_id = deterministic_revision_id("vnp13a1_streaming_summary", "VNP13A1", str(len(completed)), sum_sha)
    prov_id = deterministic_provenance_id(rev_id, "vnp13a1-streaming-summary.v1")
    manifest = AcquisitionManifest(
        dataset_id="vnp13a1_2021_2025_mugla_streaming_series",
        provider="nasa_earthdata",
        product="VNP13A1 v002 Muğla AOI & 10 km Grid Streaming Series",
        product_version="002",
        data_origin="OBSERVED",
        source_url_redacted=CMR_GRANULES_URL,
        query_params_redacted={"years": "2021-2025", "tile_verified": inventory.get("unique_tiles_found")},
        requested_temporal_coverage={"start": "2021-01-01T00:00:00Z", "end": "2025-12-31T23:59:59Z"},
        returned_temporal_coverage={"start": "2021-01-01T00:00:00Z", "end": "2025-12-31T23:59:59Z"},
        retrieved_at=datetime.now(UTC),
        publication_evidence="UNKNOWN",
        as_of_eligible=False,
        coverage_status="SUFFICIENT" if len(completed) == len(granule_list) and completed else "INSUFFICIENT",
        record_count=len(granule_list),
        accepted_count=len(completed),
        rejected_count=0,
        duplicate_count=0,
        missing_count=max(0, len(granule_list) - len(completed)),
        file_size_bytes=total_derived,
        sha256=sum_sha,
        license_ref=NASA_LICENSE,
        attribution="NASA EOSDIS LP DAAC (VNP13A1 v002).",
        source_revision_id=rev_id,
        provenance_record_id=prov_id,
        acquisition_status="COMPLETED" if len(completed) == len(granule_list) and completed else "PARTIAL",
        local_artifact_ref=str(out_sum).replace("\\", "/"),
    )
    manifest.save(manifest_dir / "vnp13a1_streaming_series_manifest.json")
    return summary


# Official NASA AppEEARS VNP13A1.002 verified layer contract (probed HTTP 200 on 2026-12-06)
APPEEARS_API_BASE = "https://appeears.earthdatacloud.nasa.gov/api"
APPEEARS_VNP13A1_PRODUCT = "VNP13A1.002"
APPEEARS_VNP13A1_REQUIRED_LAYERS: tuple[str, ...] = (
    "500_m_16_days_NDVI",
    "500_m_16_days_EVI",
    "500_m_16_days_pixel_reliability",
    "500_m_16_days_VI_Quality",
)


def check_appeears_auth_status(bearer_token: str) -> dict[str, Any]:
    """Check whether a supplied token is accepted by NASA AppEEARS /api/task (redacted, fail-fast)."""
    if not bearer_token.strip():
        return {"authenticated": False, "http_status": None, "reason": "NO_TOKEN_PROVIDED"}
    with httpx.Client(timeout=20.0, verify=True) as client:
        resp = client.get(
            f"{APPEEARS_API_BASE}/task",
            headers={"Authorization": f"Bearer {bearer_token.strip()}"},
            params={"limit": 1},
        )
    if resp.status_code == 200:
        return {"authenticated": True, "http_status": 200, "reason": "OK"}
    return {
        "authenticated": False,
        "http_status": resp.status_code,
        "reason": "APPEEARS_REQUIRES_DEDICATED_LOGIN_TOKEN_NOT_EDL_JWT"
        if resp.status_code in {401, 403}
        else f"HTTP_{resp.status_code}",
    }


def evaluate_appeears_scientific_parity(
    *,
    reference_summary: dict[str, Any],
    candidate_summary: dict[str, Any],
    mean_tolerance: float = 1e-4,
    pixel_count_tolerance: int = 0,
) -> dict[str, Any]:
    """Verify strict scientific parity between AppEEARS subset and full-granule HDF5 outputs."""
    checks: dict[str, bool] = {}
    ref_ndvi = reference_summary.get("aoi_hq_ndvi_mean")
    cand_ndvi = candidate_summary.get("aoi_hq_ndvi_mean")
    ndvi_delta = (
        abs(float(ref_ndvi) - float(cand_ndvi))
        if ref_ndvi is not None and cand_ndvi is not None
        else None
    )
    ref_evi = reference_summary.get("aoi_hq_evi_mean")
    cand_evi = candidate_summary.get("aoi_hq_evi_mean")
    evi_delta = (
        abs(float(ref_evi) - float(cand_evi))
        if ref_evi is not None and cand_evi is not None
        else None
    )
    ref_px = int(reference_summary.get("aoi_hq_ndvi_count", -1))
    cand_px = int(candidate_summary.get("aoi_hq_ndvi_count", -2))
    px_delta = abs(ref_px - cand_px)

    checks["projection_native_sinusoidal"] = (
        candidate_summary.get("projection", "native") == "native"
    )
    checks["resampling_none"] = candidate_summary.get("resampling", "none") == "none"
    checks["ndvi_mean_within_tolerance"] = (
        ndvi_delta is not None and ndvi_delta <= mean_tolerance
    )
    checks["evi_mean_within_tolerance"] = (
        evi_delta is not None and evi_delta <= mean_tolerance
    )
    checks["hq_pixel_count_within_tolerance"] = px_delta <= pixel_count_tolerance
    checks["composite_window_match"] = (
        reference_summary.get("composite_start_utc") == candidate_summary.get("composite_start_utc")
        and reference_summary.get("composite_end_utc") == candidate_summary.get("composite_end_utc")
    )
    return {
        "parity_passed": all(checks.values()),
        "checks": checks,
        "ndvi_mean_delta": round(ndvi_delta, 6) if ndvi_delta is not None else None,
        "evi_mean_delta": round(evi_delta, 6) if evi_delta is not None else None,
        "hq_pixel_count_delta": px_delta,
    }
