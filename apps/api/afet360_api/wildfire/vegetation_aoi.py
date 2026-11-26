"""Phase 4A-R2 Muğla-AOI-only VNP13A1 NDVI/EVI extraction and 2018-2025 CMR inventory."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
import re
from typing import Any

import h5py
import httpx
import numpy as np
from pyproj import Transformer
from rasterio.features import rasterize
from rasterio.transform import from_bounds
from shapely.ops import transform as shapely_transform  # type: ignore[import-untyped]

from .earthdata_coverage import CMR_GRANULES_URL, NASA_LICENSE
from .grid import MuglaSpatialContext
from .manifests import (
    AcquisitionManifest,
    deterministic_provenance_id,
    deterministic_revision_id,
    file_sha256,
    write_atomic_json,
)

MODIS_SINUSOIDAL_PROJ = "+proj=sinu +R=6371007.181 +nadgrids=@null +wktext +no_defs"
VNP13A1_SCALE_FACTOR = 0.0001
VNP13A1_FILL_VALUE = -15000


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

    rel_map = {
        -1: "fill_nodata",
        0: "good_data",
        1: "marginal_data",
        2: "snow_ice",
        3: "cloudy",
        -4: "water_or_fill",
    }

    def _summarize(mask: np.ndarray) -> dict[str, Any]:
        sub_ndvi = ndvi_raw[mask]
        sub_evi = evi_raw[mask]
        sub_rel = rel[mask]
        r_vals, r_counts = np.unique(sub_rel, return_counts=True)
        rel_counts = {rel_map.get(int(v), f"code_{int(v)}"): int(c) for v, c in zip(r_vals, r_counts, strict=True)}
        good_n = (sub_rel == 0) & (sub_ndvi >= -10000) & (sub_ndvi <= 10000) & (sub_ndvi != VNP13A1_FILL_VALUE)
        good_e = (sub_rel == 0) & (sub_evi >= -10000) & (sub_evi <= 10000) & (sub_evi != VNP13A1_FILL_VALUE)
        ndvi_v = sub_ndvi[good_n].astype(np.float64) * VNP13A1_SCALE_FACTOR
        evi_v = sub_evi[good_e].astype(np.float64) * VNP13A1_SCALE_FACTOR
        return {
            "total_pixels": int(sub_ndvi.size),
            "pixel_reliability_counts": rel_counts,
            "good_quality_ndvi": {
                "count": int(ndvi_v.size),
                "min": round(float(np.min(ndvi_v)), 4) if ndvi_v.size else None,
                "max": round(float(np.max(ndvi_v)), 4) if ndvi_v.size else None,
                "mean": round(float(np.mean(ndvi_v)), 4) if ndvi_v.size else None,
                "median": round(float(np.median(ndvi_v)), 4) if ndvi_v.size else None,
            },
            "good_quality_evi": {
                "count": int(evi_v.size),
                "min": round(float(np.min(evi_v)), 4) if evi_v.size else None,
                "max": round(float(np.max(evi_v)), 4) if evi_v.size else None,
                "mean": round(float(np.mean(evi_v)), 4) if evi_v.size else None,
            },
        }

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
