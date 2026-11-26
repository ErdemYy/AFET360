"""Phase 4A.4 ESA WorldCover 10 m categorical land cover acquisition, summaries, and land/sea mask."""

from __future__ import annotations

from datetime import UTC, datetime
import hashlib
from pathlib import Path
import time
from typing import Any
from urllib.parse import urlparse

import httpx
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.mask import mask as rasterio_mask
from rasterio.warp import calculate_default_transform, reproject
from shapely.geometry import mapping as shapely_mapping  # type: ignore[import-untyped]

from .catalog import (
    ALLOWED_WILDFIRE_HOSTS,
    AOI_CRS,
    PHASE_4A_BUDGET,
    WORLDCOVER_CLASSES,
    ResourceBudget,
)
from .grid import GridCell, MuglaSpatialContext
from .manifests import (
    AcquisitionManifest,
    deterministic_provenance_id,
    deterministic_revision_id,
    file_sha256,
    write_atomic_json,
)

TIFF_MAGICS = (b"II*\x00", b"MM\x00*", b"II+\x00", b"MM\x00+")
WORLDCOVER_2021_TILE_ID = "N36E027"
WORLDCOVER_2021_URL = (
    "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/"
    "ESA_WorldCover_10m_2021_v200_N36E027_Map.tif"
)
WORLDCOVER_LICENSE = "https://creativecommons.org/licenses/by/4.0/"
WORLDCOVER_ATTRIBUTION = (
    "© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) "
    "processed by ESA WorldCover consortium."
)


class LandCoverError(RuntimeError):
    """Raised when land cover download, validation, or categorical processing fails."""


def validate_tiff_magic(path: Path) -> None:
    if not path.is_file() or path.stat().st_size < 16:
        raise LandCoverError(f"Raster file missing or too small: {path}")
    magic = path.read_bytes()[:4]
    if magic not in TIFF_MAGICS:
        raise LandCoverError(f"File is not a valid TIFF/GeoTIFF (magic={magic!r}): {path}")


def download_worldcover_tile(
    *,
    dest_dir: Path,
    url: str = WORLDCOVER_2021_URL,
    tile_id: str = WORLDCOVER_2021_TILE_ID,
    budget: ResourceBudget = PHASE_4A_BUDGET,
) -> tuple[Path, str, int, bool]:
    """Bounded, TLS-verified streaming download of ESA WorldCover tile with magic-byte check."""
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_WILDFIRE_HOSTS:
        raise LandCoverError(f"URL not allowlisted: {url}")

    dest_dir.mkdir(parents=True, exist_ok=True)
    final_path = dest_dir / f"ESA_WorldCover_10m_2021_v200_{tile_id}_Map.tif"
    if final_path.is_file() and final_path.stat().st_size > 16:
        validate_tiff_magic(final_path)
        return final_path, file_sha256(final_path), final_path.stat().st_size, True

    last_err: Exception | None = None
    for attempt in range(1, budget.max_retries + 1):
        tmp_path = dest_dir / f"{final_path.name}.part.{attempt}"
        try:
            with httpx.Client(
                timeout=httpx.Timeout(connect=budget.connect_timeout_s, read=120.0, write=10.0, pool=10.0),
                follow_redirects=False,
                verify=True,
            ) as client:
                with client.stream("GET", url) as resp:
                    if resp.status_code != 200:
                        raise LandCoverError(f"WorldCover HTTP {resp.status_code}")
                    clen_hdr = resp.headers.get("content-length")
                    expected_len = int(clen_hdr) if clen_hdr else None
                    if expected_len is not None and expected_len > budget.max_single_download_bytes:
                        raise LandCoverError(
                            f"WorldCover size {expected_len} exceeds budget {budget.max_single_download_bytes}"
                        )
                    hasher = hashlib.sha256()
                    total = 0
                    magic = b""
                    with tmp_path.open("wb") as fh:
                        for chunk in resp.iter_bytes(chunk_size=262_144):
                            if not chunk:
                                continue
                            if len(magic) < 4:
                                magic += chunk[: 4 - len(magic)]
                                if len(magic) == 4 and magic not in TIFF_MAGICS:
                                    raise LandCoverError("Downloaded payload is not a valid TIFF")
                            total += len(chunk)
                            if total > budget.max_single_download_bytes:
                                raise LandCoverError("Download exceeded byte budget")
                            hasher.update(chunk)
                            fh.write(chunk)
                    if expected_len is not None and total != expected_len:
                        raise LandCoverError(f"Truncated download: {total} != {expected_len}")
                    if total < 16 or magic not in TIFF_MAGICS:
                        raise LandCoverError("Invalid TIFF header or truncated file")
            tmp_path.replace(final_path)
            return final_path, hasher.hexdigest(), total, False
        except Exception as exc:
            last_err = exc
            tmp_path.unlink(missing_ok=True)
            if attempt < budget.max_retries:
                time.sleep(min(2.0 * attempt, 6.0))
    raise LandCoverError(f"Failed downloading WorldCover tile after {budget.max_retries} attempts: {last_err}")


def warp_categorical_to_mugla_32635(
    *,
    raw_tif: Path,
    out_tif: Path,
    ctx: MuglaSpatialContext,
    target_resolution_m: float = 20.0,
) -> dict[str, Any]:
    """Warp categorical land cover to EPSG:32635 using STRICT nearest-neighbor resampling.

    Never uses bilinear/cubic interpolation on categorical class codes.
    """
    validate_tiff_magic(raw_tif)
    out_tif.parent.mkdir(parents=True, exist_ok=True)
    # Clip source window to Muğla WGS84 bounds + small buffer before warping to keep RAM low
    west, south, east, north = ctx.bounds_wgs84
    pad = 0.05
    with rasterio.open(raw_tif) as src:
        window = src.window(
            max(src.bounds.left, west - pad),
            max(src.bounds.bottom, south - pad),
            min(src.bounds.right, east + pad),
            min(src.bounds.top, north + pad),
        )
        src_data = src.read(1, window=window)
        src_transform = src.window_transform(window)
        src_bounds = rasterio.windows.bounds(window, src.transform)
        dst_transform, dst_width, dst_height = calculate_default_transform(
            src.crs,
            AOI_CRS,
            src_data.shape[1],
            src_data.shape[0],
            *src_bounds,
            resolution=target_resolution_m,
        )
        dst_arr = np.zeros((dst_height, dst_width), dtype=np.uint8)
        reproject(
            source=src_data,
            destination=dst_arr,
            src_transform=src_transform,
            src_crs=src.crs,
            dst_transform=dst_transform,
            dst_crs=AOI_CRS,
            resampling=Resampling.nearest,
            src_nodata=0,
            dst_nodata=0,
        )
        profile = {
            "driver": "GTiff",
            "height": dst_height,
            "width": dst_width,
            "count": 1,
            "dtype": "uint8",
            "crs": AOI_CRS,
            "transform": dst_transform,
            "nodata": 0,
            "tiled": True,
            "blockxsize": 256,
            "blockysize": 256,
            "compress": "DEFLATE",
        }
        tmp_out = out_tif.with_suffix(".tif.tmp")
        with rasterio.open(tmp_out, "w", **profile) as dst:
            dst.write(dst_arr, 1)
        tmp_out.replace(out_tif)

    return {
        "crs": AOI_CRS,
        "resampling": "nearest",
        "pixel_size_m": target_resolution_m,
        "width": dst_width,
        "height": dst_height,
        "nodata": 0,
        "sha256": file_sha256(out_tif),
        "file_size_bytes": out_tif.stat().st_size,
    }


def build_land_sea_mask_candidate(
    *,
    warped_land_cover_tif: Path,
    out_mask_tif: Path,
) -> dict[str, Any]:
    """Build separate versioned land/sea mask candidate from WorldCover 2021 class 80.

    Encoding: 1 = Land (valid non-water WorldCover class), 2 = Permanent Water (class 80),
    0 = NoData (NEVER reclassified as water).
    """
    validate_tiff_magic(warped_land_cover_tif)
    out_mask_tif.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(warped_land_cover_tif) as src:
        arr = src.read(1)
        mask_arr = np.zeros_like(arr, dtype=np.uint8)
        valid_codes = np.isin(arr, list(WORLDCOVER_CLASSES.keys()))
        is_water = arr == 80
        is_land = valid_codes & (~is_water)
        mask_arr[is_land] = 1
        mask_arr[is_water] = 2
        profile = src.profile.copy()
        profile.update(dtype="uint8", nodata=0, compress="DEFLATE")
        tmp_out = out_mask_tif.with_suffix(".tif.tmp")
        with rasterio.open(tmp_out, "w", **profile) as dst:
            dst.write(mask_arr, 1)
        tmp_out.replace(out_mask_tif)

    total_px = int(mask_arr.size)
    land_px = int(np.count_nonzero(mask_arr == 1))
    water_px = int(np.count_nonzero(mask_arr == 2))
    nodata_px = int(np.count_nonzero(mask_arr == 0))
    return {
        "asset_type": "LAND_SEA_MASK_CANDIDATE",
        "source_product": "ESA_WorldCover_10m_2021_v200",
        "reference_year": 2021,
        "water_class_code": 80,
        "encoding": {"0": "nodata_unclassified", "1": "land", "2": "permanent_water_class_80"},
        "nodata_never_classified_as_water": True,
        "total_pixels": total_px,
        "land_pixels": land_px,
        "water_pixels": water_px,
        "nodata_pixels": nodata_px,
        "sha256": file_sha256(out_mask_tif),
        "file_size_bytes": out_mask_tif.stat().st_size,
    }


def summarize_categorical_grid(
    warped_tif: Path,
    cells: dict[tuple[int, int], GridCell],
) -> list[dict[str, Any]]:
    """Compute exact categorical class fractions per grid cell (independent stats, NOT feature matrix)."""
    summaries: list[dict[str, Any]] = []
    known_codes = set(WORLDCOVER_CLASSES.keys())
    with rasterio.open(warped_tif) as src:
        for cell in sorted(cells.values(), key=lambda c: (c.row, c.col)):
            try:
                clipped, _ = rasterio_mask(
                    src,
                    [shapely_mapping(cell.clipped_geom_32635)],
                    crop=True,
                    nodata=0,
                    filled=True,
                )
            except ValueError:
                summaries.append(
                    {
                        "cell_key": cell.cell_key,
                        "total_pixels": 0,
                        "valid_pixels": 0,
                        "valid_land_cover_fraction": 0.0,
                        "fractions": {},
                    }
                )
                continue
            vals, counts = np.unique(clipped[0], return_counts=True)
            count_map = {int(v): int(c) for v, c in zip(vals, counts, strict=True)}
            # Pixels inside geometry bbox but outside polygon are filled with 0; count valid classes only
            valid_px = sum(c for k, c in count_map.items() if k in known_codes)
            total_nonzero = sum(c for k, c in count_map.items() if k != 0)
            denom = max(1, valid_px)
            fracs = {
                name: round(count_map.get(code, 0) / denom, 6) if valid_px > 0 else 0.0
                for code, (name, _) in WORLDCOVER_CLASSES.items()
            }
            summaries.append(
                {
                    "cell_key": cell.cell_key,
                    "valid_pixels": valid_px,
                    "unknown_nonzero_pixels": max(0, total_nonzero - valid_px),
                    "valid_land_cover_fraction": round(
                        valid_px / max(1, total_nonzero), 6
                    )
                    if total_nonzero > 0
                    else 0.0,
                    "forest_fraction": fracs["forest"],
                    "shrubland_fraction": fracs["shrubland"],
                    "grassland_fraction": fracs["grassland"],
                    "cropland_fraction": fracs["cropland"],
                    "built_up_fraction": fracs["built_up"],
                    "bare_ground_fraction": fracs["bare_ground"],
                    "water_fraction": fracs["water"],
                    "all_class_fractions": fracs,
                }
            )
    return summaries


def acquire_and_process_worldcover(
    *,
    ctx: MuglaSpatialContext,
    raw_dir: Path,
    processed_dir: Path,
    manifest_dir: Path,
    budget: ResourceBudget = PHASE_4A_BUDGET,
) -> dict[str, Any]:
    """Run end-to-end bounded WorldCover 2021 v200 acquisition, nearest-neighbor warp, and summaries."""
    raw_tif, raw_sha, raw_bytes, reused = download_worldcover_tile(
        dest_dir=raw_dir, budget=budget
    )
    warped_tif = processed_dir / "worldcover_2021_v200_mugla_32635.tif"
    warp_meta = warp_categorical_to_mugla_32635(
        raw_tif=raw_tif, out_tif=warped_tif, ctx=ctx, target_resolution_m=20.0
    )
    mask_tif = processed_dir / "land_sea_mask_candidate_worldcover_2021_v200.tif"
    mask_meta = build_land_sea_mask_candidate(
        warped_land_cover_tif=warped_tif, out_mask_tif=mask_tif
    )

    primary_stats = summarize_categorical_grid(warped_tif, ctx.primary_cells)
    sensitivity_stats = summarize_categorical_grid(warped_tif, ctx.sensitivity_cells)

    summary_payload = {
        "asset_role": "VERSIONED_LAND_COVER_GRID_STATISTICS",
        "is_training_feature_matrix": False,
        "source_product": "ESA_WorldCover_10m_2021_v200",
        "reference_year": 2021,
        "temporal_suitability_note": (
            "ESA WorldCover 2021 v200 represents 2021 land cover (published Oct 2022). "
            "It MUST NOT be treated as as-of known in 2018-2021."
        ),
        "scientific_boundaries": [
            "Land cover fractions are NOT physical fuel load or fuel moisture measurements.",
            "No synthetic fuel model classes are fabricated.",
            "Categorical raster warped strictly via nearest-neighbor (Resampling.nearest).",
        ],
        "legend": {str(k): {"key": v[0], "label": v[1]} for k, v in WORLDCOVER_CLASSES.items()},
        "raw_tile": {
            "tile_id": WORLDCOVER_2021_TILE_ID,
            "file_size_bytes": raw_bytes,
            "sha256": raw_sha,
            "reused_existing": reused,
        },
        "warped_raster": warp_meta,
        "land_sea_mask_candidate": mask_meta,
        "primary_grid_count": len(primary_stats),
        "sensitivity_grid_count": len(sensitivity_stats),
        "primary_grid_summaries": primary_stats,
        "sensitivity_grid_summaries": sensitivity_stats,
    }
    stats_path = processed_dir / "worldcover_2021_grid_summaries.json"
    write_atomic_json(stats_path, summary_payload)

    # Save immutable manifest for WorldCover land cover
    rev_id = deterministic_revision_id(
        "esa_worldcover_2021_v200", WORLDCOVER_2021_TILE_ID, "2021", raw_sha
    )
    prov_id = deterministic_provenance_id(rev_id, "worldcover-nearest-neighbor-zonal.v1")
    manifest = AcquisitionManifest(
        dataset_id="esa_worldcover_2021_v200_mugla",
        provider="esa_worldcover",
        product="ESA_WorldCover_10m_2021_v200",
        product_version="v200",
        data_origin="STATIC_ASSET",
        source_url_redacted=WORLDCOVER_2021_URL,
        query_params_redacted={"tile_id": WORLDCOVER_2021_TILE_ID, "resampling": "nearest"},
        requested_temporal_coverage={"start": "2021-01-01", "end": "2021-12-31"},
        returned_temporal_coverage={"start": "2021-01-01", "end": "2021-12-31"},
        retrieved_at=datetime.now(UTC),
        publication_evidence="DOCUMENTED_PROVIDER_POLICY",
        as_of_eligible=False,
        coverage_status="SUFFICIENT",
        record_count=len(primary_stats) + len(sensitivity_stats),
        accepted_count=len(primary_stats) + len(sensitivity_stats),
        rejected_count=0,
        duplicate_count=0,
        missing_count=0,
        file_size_bytes=raw_bytes,
        sha256=raw_sha,
        license_ref=WORLDCOVER_LICENSE,
        attribution=WORLDCOVER_ATTRIBUTION,
        source_revision_id=rev_id,
        provenance_record_id=prov_id,
        acquisition_status="COMPLETED",
        local_artifact_ref=str(warped_tif).replace("\\", "/"),
        notes=(
            "Reference year 2021 static map; not as-of eligible for 2018-2021.",
            "Categorical resampling strictly nearest-neighbor.",
            "Separate versioned land/sea mask candidate derived from class 80 (NoData excluded).",
        ),
    )
    manifest.save(manifest_dir / "esa_worldcover_2021_manifest.json")

    # Separate immutable manifest for Land/Sea Mask Candidate
    mask_rev_id = deterministic_revision_id(
        "mugla_land_sea_mask_candidate", "worldcover_2021_class80", "2021", mask_meta["sha256"]
    )
    mask_prov_id = deterministic_provenance_id(mask_rev_id, "land-sea-mask-derivation.v1")
    mask_manifest = AcquisitionManifest(
        dataset_id="mugla_land_sea_mask_candidate_v1",
        provider="esa_worldcover",
        product="Land/Sea Mask Candidate (from ESA WorldCover 2021 v200 class 80)",
        product_version="v1.0-worldcover-2021",
        data_origin="STATIC_ASSET",
        source_url_redacted=WORLDCOVER_2021_URL,
        query_params_redacted={"water_class_code": 80, "nodata_code": 0},
        requested_temporal_coverage={"start": "2021-01-01", "end": "2021-12-31"},
        returned_temporal_coverage={"start": "2021-01-01", "end": "2021-12-31"},
        retrieved_at=datetime.now(UTC),
        publication_evidence="DOCUMENTED_PROVIDER_POLICY",
        as_of_eligible=False,
        coverage_status="SUFFICIENT",
        record_count=mask_meta["total_pixels"],
        accepted_count=mask_meta["land_pixels"] + mask_meta["water_pixels"],
        rejected_count=0,
        duplicate_count=0,
        missing_count=mask_meta["nodata_pixels"],
        file_size_bytes=mask_meta["file_size_bytes"],
        sha256=mask_meta["sha256"],
        license_ref=WORLDCOVER_LICENSE,
        attribution=WORLDCOVER_ATTRIBUTION,
        source_revision_id=mask_rev_id,
        provenance_record_id=mask_prov_id,
        acquisition_status="COMPLETED",
        local_artifact_ref=str(mask_tif).replace("\\", "/"),
        notes=(
            "Separate versioned land/sea mask candidate; existing AOI and grid cells are NOT modified.",
            "NoData pixels (0) are never classified as water.",
        ),
    )
    mask_manifest.save(manifest_dir / "land_sea_mask_candidate_manifest.json")
    return summary_payload
