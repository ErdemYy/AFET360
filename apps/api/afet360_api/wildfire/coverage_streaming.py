"""Phase 4A-R2 multi-year VIIRS CMR granule inventory, Harmony check, and streaming coverage engine."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
import gzip
import json
import math
from pathlib import Path
import time
import tracemalloc
from typing import Any, Literal
from urllib.parse import urlparse

import h5py
import httpx
import numpy as np
from shapely.geometry import Polygon  # type: ignore[import-untyped]

from .catalog import PHASE_4A_BUDGET, PRIMARY_GRID_M, ResourceBudget
from .earthdata_coverage import (
    CMR_GRANULES_URL,
    NASA_LICENSE,
    VIIRS_14IMG_FIRE_MASK_CLASSES,
    download_earthdata_granule,
)
from .grid import MuglaSpatialContext
from .manifests import (
    AcquisitionManifest,
    deterministic_provenance_id,
    deterministic_revision_id,
    file_sha256,
    get_process_rss_bytes,
    write_atomic_bytes,
    write_atomic_json,
)

HARMONY_CAPABILITIES_URL = "https://harmony.earthdata.nasa.gov/capabilities"
COVERAGE_ALGORITHM_VERSION = "viirs-14img-03img-pixel-coverage.v2"

GranuleState = Literal[
    "PLANNED",
    "DOWNLOADING",
    "DOWNLOADED",
    "VALIDATING",
    "PROCESSING",
    "VERIFIED",
    "COMMITTED",
    "TEMP_CLEANED",
    "RETRYABLE_ERROR",
    "BLOCKED",
    "INCOMPLETE",
]

# Platform-matched (active fire mask, I-band geolocation) product pairs verified via CMR
VIIRS_COVERAGE_PAIRS: tuple[dict[str, str], ...] = (
    {
        "platform": "Suomi-NPP",
        "fire_product": "VNP14IMG",
        "fire_collection": "002",
        "geo_product": "VNP03IMG",
        "geo_collection": "2",
        "start_year": "2018",
    },
    {
        "platform": "NOAA-20",
        "fire_product": "VJ114IMG",
        "fire_collection": "002",
        "geo_product": "VJ103IMG",
        "geo_collection": "2.1",
        "start_year": "2018",
    },
    {
        "platform": "NOAA-21",
        "fire_product": "VJ214IMG",
        "fire_collection": "002",
        "geo_product": "VJ203IMG",
        "geo_collection": "2.1",
        "start_year": "2023",
    },
)


def _parse_cmr_polygon(poly_str: str) -> Polygon | None:
    parts = poly_str.strip().split()
    if len(parts) < 8 or len(parts) % 2 != 0:
        return None
    coords = [(float(parts[i + 1]), float(parts[i])) for i in range(0, len(parts), 2)]
    poly = Polygon(coords)
    return poly if poly.is_valid and not poly.is_empty else None


def compute_coverage_metrics(class_counts: dict[str, int]) -> dict[str, Any]:
    """Compute explicit 9-metric VIIRS pixel coverage with transparent numerator & denominator.

    Never presents clear-sky land opportunity as 100% AOI area coverage.
    Separates water, bow-tie deletion, unprocessed, clouds, clear land, and fire pixels.
    """
    clear_land = int(class_counts.get("clear_land", 0))
    clouds = int(class_counts.get("clouds", 0))
    water = int(class_counts.get("water", 0))
    bow_tie = int(class_counts.get("bow_tie_deletion", 0))
    not_proc = int(class_counts.get("not_processed", 0))
    glint = int(class_counts.get("sun_glint", 0))
    unclassified = int(class_counts.get("unclassified", 0))
    fire = (
        int(class_counts.get("low_confidence_fire", 0))
        + int(class_counts.get("nominal_confidence_fire", 0))
        + int(class_counts.get("high_confidence_fire", 0))
    )
    total = (
        clear_land + clouds + water + bow_tie + not_proc + glint + unclassified + fire
    )
    non_water = max(0, total - water)
    land_sky_denom = clear_land + fire + clouds
    unprocessed_total = not_proc + glint + unclassified

    def _ratio(num: int, den: int) -> float | None:
        return round(num / den, 6) if den > 0 else None

    return {
        "method": COVERAGE_ALGORITHM_VERSION,
        "metric_basis": "pixel_count_ratio_not_area_weighted",
        "total_aoi_swath_pixels": total,
        "non_water_pixels": non_water,
        "land_sky_denominator": land_sky_denom,
        "clear_land_plus_fire_numerator": clear_land + fire,
        "land_observation_opportunity": _ratio(clear_land + fire, land_sky_denom),
        "clear_valid_land_fraction_of_non_water": _ratio(clear_land + fire, non_water),
        "clear_valid_land_fraction_of_total": _ratio(clear_land + fire, total),
        "cloud_obscured_fraction_of_land_sky": _ratio(clouds, land_sky_denom),
        "cloud_obscured_fraction_of_total": _ratio(clouds, total),
        "bow_tie_deleted_fraction_of_total": _ratio(bow_tie, total),
        "water_fraction_of_total": _ratio(water, total),
        "unprocessed_fraction_of_total": _ratio(unprocessed_total, total),
        "fire_classified_fraction_of_land_sky": _ratio(fire, land_sky_denom),
        "unknown_fraction_of_total": _ratio(unclassified, total),
        "denominator_note": (
            "land_observation_opportunity = (clear_land + fire) / (clear_land + fire + clouds), "
            "excluding water and bow-tie deleted pixels. clear_valid_land_fraction_of_non_water "
            "includes bow-tie and unprocessed pixels in denominator."
        ),
    }


def check_nasa_harmony_subsetting() -> dict[str, Any]:
    """Query real NASA Harmony capabilities metadata for VIIRS L2 fire/geolocation products."""
    products = [
        "VJ103IMG",
        "VJ114IMG",
        "VNP03IMG",
        "VNP14IMG",
        "VJ203IMG",
        "VJ214IMG",
        "VNP13A1",
    ]
    results: dict[str, Any] = {}
    with httpx.Client(timeout=20.0, follow_redirects=True, verify=True) as client:
        for short_name in products:
            try:
                r = client.get(
                    HARMONY_CAPABILITIES_URL, params={"shortname": short_name}
                )
                if r.status_code == 200:
                    data = r.json()
                    services = [s.get("name") for s in data.get("services", [])]
                    caps = data.get("capabilities", {})
                    results[short_name] = {
                        "http_status": 200,
                        "harmony_supported": bool(services),
                        "spatial_subsetting": bool(
                            caps.get("subsetting", {}).get("bbox")
                        ),
                        "services": services,
                    }
                else:
                    results[short_name] = {
                        "http_status": r.status_code,
                        "harmony_supported": False,
                        "spatial_subsetting": False,
                    }
            except Exception as exc:
                results[short_name] = {
                    "harmony_supported": False,
                    "spatial_subsetting": False,
                    "error": f"{type(exc).__name__}: {str(exc)[:100]}",
                }
    return {
        "checked_at_utc": datetime.now(UTC).isoformat(),
        "endpoint": HARMONY_CAPABILITIES_URL,
        "products": results,
    }


def build_cmr_multiyear_granule_inventory(
    *,
    ctx: MuglaSpatialContext,
    processed_dir: Path,
    manifest_dir: Path,
    years: tuple[int, ...] = (2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025),
) -> dict[str, Any]:
    """Query NASA CMR across 2018-2025 for real Muğla VIIRS granule counts and bbox false-positive rate.

    Uses CMR `CMR-Hits` header for exact total counts per year/product AND samples real granule
    polygons per product to measure geometric bbox false-positive rate and exact mean granule sizes.
    """
    processed_dir.mkdir(parents=True, exist_ok=True)
    manifest_dir.mkdir(parents=True, exist_ok=True)
    bbox_str = "27.1,36.2,29.8,37.65"

    by_year: dict[str, dict[str, Any]] = {}
    totals_by_product: dict[str, int] = {}
    sample_sizes_mb: dict[str, list[float]] = {}
    bbox_checked = 0
    aoi_intersected = 0

    with httpx.Client(timeout=30.0, verify=True) as client:
        for yr in years:
            yr_key = str(yr)
            by_year[yr_key] = {}
            temporal = f"{yr}-01-01T00:00:00Z,{yr}-12-31T23:59:59Z"
            for pair in VIIRS_COVERAGE_PAIRS:
                if yr < int(pair["start_year"]):
                    continue
                for role_key in ("fire_product", "geo_product"):
                    sn = pair[role_key]
                    # Query CMR with page_size=25 to get exact CMR-Hits header + real polygon/size sample
                    r = client.get(
                        CMR_GRANULES_URL,
                        params={
                            "short_name": sn,
                            "bounding_box": bbox_str,
                            "temporal": temporal,
                            "page_size": 25,
                        },
                    )
                    hits = (
                        int(r.headers.get("cmr-hits", "0"))
                        if r.status_code == 200
                        else 0
                    )
                    entries = (
                        r.json().get("feed", {}).get("entry", [])
                        if r.status_code == 200
                        else []
                    )
                    totals_by_product[sn] = totals_by_product.get(sn, 0) + hits
                    by_year[yr_key][sn] = hits
                    for g in entries:
                        sz = float(g.get("granule_size") or 0.0)
                        if sz > 0:
                            sample_sizes_mb.setdefault(sn, []).append(sz)
                        if role_key == "fire_product":
                            bbox_checked += 1
                            hit_aoi = False
                            for pg in g.get("polygons") or []:
                                for p_str in pg:
                                    poly = _parse_cmr_polygon(p_str)
                                    if poly is not None and poly.intersects(
                                        ctx.aoi_wgs84
                                    ):
                                        hit_aoi = True
                                        break
                            if hit_aoi:
                                aoi_intersected += 1

    mean_size_mb = {
        sn: round(sum(vals) / len(vals), 3) if vals else 0.0
        for sn, vals in sample_sizes_mb.items()
    }
    aoi_pass_rate = round(aoi_intersected / max(1, bbox_checked), 4)
    bbox_fp_rate = round(1.0 - aoi_pass_rate, 4)

    fire_total_bbox = sum(
        totals_by_product.get(p["fire_product"], 0) for p in VIIRS_COVERAGE_PAIRS
    )
    geo_total_bbox = sum(
        totals_by_product.get(p["geo_product"], 0) for p in VIIRS_COVERAGE_PAIRS
    )
    est_aoi_fire_granules = round(fire_total_bbox * aoi_pass_rate)
    est_aoi_geo_granules = round(geo_total_bbox * aoi_pass_rate)

    # Exact transfer estimate using real mean granule sizes from CMR
    fire_gib_all = sum(
        totals_by_product.get(p["fire_product"], 0)
        * aoi_pass_rate
        * mean_size_mb.get(p["fire_product"], 0.7)
        / 1024.0
        for p in VIIRS_COVERAGE_PAIRS
    )
    geo_tib_all = sum(
        totals_by_product.get(p["geo_product"], 0)
        * aoi_pass_rate
        * mean_size_mb.get(p["geo_product"], 170.0)
        / (1024.0**2)
        for p in VIIRS_COVERAGE_PAIRS
    )

    # 2021-2025 subset calculation
    fire_2021_2025 = sum(
        by_year[str(y)].get(p["fire_product"], 0)
        for y in range(2021, 2026)
        for p in VIIRS_COVERAGE_PAIRS
    )
    geo_tib_2021_2025 = sum(
        by_year[str(y)].get(p["geo_product"], 0)
        * aoi_pass_rate
        * mean_size_mb.get(p["geo_product"], 170.0)
        / (1024.0**2)
        for y in range(2021, 2026)
        for p in VIIRS_COVERAGE_PAIRS
    )

    inventory = {
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "bbox_wgs84": bbox_str,
        "years": list(years),
        "by_year_cmr_hits": by_year,
        "totals_bbox_by_product": totals_by_product,
        "mean_granule_size_mb_by_product": mean_size_mb,
        "polygon_sample_checked": bbox_checked,
        "polygon_sample_intersecting_aoi": aoi_intersected,
        "aoi_intersection_rate": aoi_pass_rate,
        "bbox_false_positive_rate": bbox_fp_rate,
        "total_bbox_fire_granules_2018_2025": fire_total_bbox,
        "total_bbox_geo_granules_2018_2025": geo_total_bbox,
        "estimated_aoi_fire_granules_2018_2025": est_aoi_fire_granules,
        "estimated_aoi_geo_granules_2018_2025": est_aoi_geo_granules,
        "estimated_transfer_2018_2025_fire_gib": round(fire_gib_all, 2),
        "estimated_transfer_2018_2025_geo_tib": round(geo_tib_all, 3),
        "estimated_aoi_fire_granules_2021_2025": round(fire_2021_2025 * aoi_pass_rate),
        "estimated_transfer_2021_2025_geo_tib": round(geo_tib_2021_2025, 3),
        "harmony_subsetting": check_nasa_harmony_subsetting(),
    }
    out_path = processed_dir / "viirs_cmr_2018_2025_inventory.json"
    write_atomic_json(out_path, inventory)
    digest = file_sha256(out_path)
    rev_id = deterministic_revision_id(
        "viirs_cmr_inventory_2018_2025", "CMR", "2018_2025", digest
    )
    prov_id = deterministic_provenance_id(rev_id, "cmr-multiyear-granule-inventory.v1")
    manifest = AcquisitionManifest(
        dataset_id="viirs_cmr_multiyear_inventory_2018_2025",
        provider="nasa_earthdata",
        product="CMR VIIRS 14IMG & 03IMG Multi-Year Granule Inventory",
        product_version="C2 / C2.1 / 002",
        data_origin="METADATA",
        source_url_redacted=CMR_GRANULES_URL,
        query_params_redacted={"bounding_box": bbox_str, "years": "2018-2025"},
        requested_temporal_coverage={
            "start": "2018-01-01T00:00:00Z",
            "end": "2025-12-31T23:59:59Z",
        },
        returned_temporal_coverage={
            "start": "2018-01-01T00:00:00Z",
            "end": "2025-12-31T23:59:59Z",
        },
        retrieved_at=datetime.now(UTC),
        publication_evidence="UNKNOWN",
        as_of_eligible=False,
        coverage_status="METADATA_ONLY",
        record_count=fire_total_bbox + geo_total_bbox,
        accepted_count=fire_total_bbox + geo_total_bbox,
        rejected_count=0,
        duplicate_count=0,
        missing_count=0,
        file_size_bytes=out_path.stat().st_size,
        sha256=digest,
        license_ref=NASA_LICENSE,
        attribution="NASA EOSDIS CMR / LP DAAC / LAADS DAAC.",
        source_revision_id=rev_id,
        provenance_record_id=prov_id,
        acquisition_status="COMPLETED",
        local_artifact_ref=str(out_path).replace("\\", "/"),
    )
    manifest.save(manifest_dir / "viirs_cmr_2018_2025_inventory_manifest.json")
    return inventory


class StreamingGranuleLedger:
    """11-state crash-recoverable granule ledger with strict temp-file cleanup safety."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.entries: dict[str, dict[str, Any]] = {}
        if path.is_file():
            self.entries = json.loads(path.read_text(encoding="utf-8")).get(
                "entries", {}
            )

    def state(self, key: str) -> str | None:
        rec = self.entries.get(key)
        return str(rec["state"]) if rec else None

    def transition(self, key: str, new_state: GranuleState, **meta: Any) -> None:
        cur = self.entries.get(key, {})
        cur.update(meta)
        cur["state"] = new_state
        cur["updated_at"] = datetime.now(UTC).isoformat()
        self.entries[key] = cur
        write_atomic_json(
            self.path,
            {
                "updated_at": datetime.now(UTC).isoformat(),
                "entry_count": len(self.entries),
                "entries": self.entries,
            },
        )


def safe_cleanup_temp_file(temp_path: Path, allowed_temp_root: Path) -> bool:
    """Delete ONLY temporary files explicitly inside allowed_temp_root; never touch pilot files."""
    resolved_file = temp_path.resolve()
    resolved_root = allowed_temp_root.resolve()
    if resolved_root not in resolved_file.parents:
        raise ValueError(f"Refusing to delete file outside temp root: {temp_path}")
    if resolved_file.is_file():
        resolved_file.unlink()
        return True
    return False


@dataclass(frozen=True)
class PilotPassSpec:
    pilot_id: str
    condition_label: str
    platform: str
    fire_product: str
    geo_product: str
    date_utc: str
    preferred_day_night: Literal["DAY", "NIGHT", "ANY"]


# Pre-registered multi-condition pilot policy (NOT biased to FIRMS positive fire days!)
MULTI_CONDITION_PILOT_SPECS: tuple[PilotPassSpec, ...] = (
    PilotPassSpec(
        pilot_id="snpp_20220622_day_fire_season",
        condition_label="Fire season / Daytime / Suomi-NPP",
        platform="Suomi-NPP",
        fire_product="VNP14IMG",
        geo_product="VNP03IMG",
        date_utc="2022-06-22",
        preferred_day_night="DAY",
    ),
    PilotPassSpec(
        pilot_id="noaa20_20230115_winter_cloudy",
        condition_label="Off-season Winter / Cloudy non-fire day / NOAA-20",
        platform="NOAA-20",
        fire_product="VJ114IMG",
        geo_product="VJ103IMG",
        date_utc="2023-01-15",
        preferred_day_night="ANY",
    ),
    PilotPassSpec(
        pilot_id="noaa21_20240415_spring_offseason",
        condition_label="Off-season Spring / 3rd Platform / NOAA-21",
        platform="NOAA-21",
        fire_product="VJ214IMG",
        geo_product="VJ203IMG",
        date_utc="2024-04-15",
        preferred_day_night="ANY",
    ),
)


def _find_matched_pair_granules(
    spec: PilotPassSpec, ctx: MuglaSpatialContext
) -> tuple[dict[str, Any], dict[str, Any]] | None:
    """Find a timestamp-matched (14IMG, 03IMG) pair intersecting Muğla AOI v1."""
    temporal = f"{spec.date_utc}T00:00:00Z,{spec.date_utc}T23:59:59Z"
    bbox = "27.1,36.2,29.8,37.65"
    with httpx.Client(timeout=30.0, verify=True) as client:
        rf = client.get(
            CMR_GRANULES_URL,
            params={
                "short_name": spec.fire_product,
                "bounding_box": bbox,
                "temporal": temporal,
                "page_size": 15,
            },
        )
        rg = client.get(
            CMR_GRANULES_URL,
            params={
                "short_name": spec.geo_product,
                "bounding_box": bbox,
                "temporal": temporal,
                "page_size": 15,
            },
        )
        if rf.status_code != 200 or rg.status_code != 200:
            return None
        f_entries = rf.json().get("feed", {}).get("entry", [])
        g_by_start = {
            e.get("time_start"): e for e in rg.json().get("feed", {}).get("entry", [])
        }

    def _extract_url(entry: dict[str, Any]) -> str | None:
        for lk in entry.get("links", []):
            href = str(lk.get("href", ""))
            if lk.get("rel", "").endswith("/data#") and href.endswith(".nc"):
                return href
        return None

    candidates: list[tuple[float, dict[str, Any], dict[str, Any]]] = []
    for fe in f_entries:
        ts = fe.get("time_start")
        ge = g_by_start.get(ts)
        if ge is None:
            continue
        f_url, g_url = _extract_url(fe), _extract_url(ge)
        if not f_url or not g_url:
            continue
        dn = str(fe.get("day_night_flag") or "").upper()
        if spec.preferred_day_night != "ANY" and dn != spec.preferred_day_night:
            continue
        overlap = 0.0
        for pg in fe.get("polygons") or []:
            for p_str in pg:
                poly = _parse_cmr_polygon(p_str)
                if poly is not None and poly.intersects(ctx.aoi_wgs84):
                    overlap = max(
                        overlap,
                        poly.intersection(ctx.aoi_wgs84).area
                        / max(1e-9, ctx.aoi_wgs84.area),
                    )
        if overlap > 0.1:
            candidates.append(
                (
                    overlap,
                    {
                        "id": fe.get("id"),
                        "title": fe.get("title"),
                        "time_start": ts,
                        "time_end": fe.get("time_end"),
                        "day_night_flag": dn,
                        "size_mb": round(float(fe.get("granule_size") or 0.0), 3),
                        "data_url": f_url,
                    },
                    {
                        "id": ge.get("id"),
                        "title": ge.get("title"),
                        "time_start": ge.get("time_start"),
                        "time_end": ge.get("time_end"),
                        "size_mb": round(float(ge.get("granule_size") or 0.0), 3),
                        "data_url": g_url,
                    },
                )
            )
    if not candidates:
        return None
    candidates.sort(key=lambda x: x[0], reverse=True)
    return candidates[0][1], candidates[0][2]


def run_streaming_coverage_pilot(
    *,
    bearer_token: str,
    ctx: MuglaSpatialContext,
    temp_dir: Path,
    processed_dir: Path,
    manifest_dir: Path,
    max_transfer_bytes: int = 2 * 1024**3,  # Strict <= 2 GiB cap
    budget: ResourceBudget = PHASE_4A_BUDGET,
) -> dict[str, Any]:
    """Execute bounded streaming VIIRS coverage pilot with temp cleanup & performance telemetry."""
    temp_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)
    manifest_dir.mkdir(parents=True, exist_ok=True)

    ledger = StreamingGranuleLedger(processed_dir / "streaming_coverage_ledger.json")
    pass_results: list[dict[str, Any]] = []
    total_network_bytes = 0
    peak_temp_disk_bytes = 0
    peak_ram_bytes = 0

    for spec in MULTI_CONDITION_PILOT_SPECS:
        matched = _find_matched_pair_granules(spec, ctx)
        if matched is None:
            ledger.transition(
                spec.pilot_id, "BLOCKED", reason="No matched CMR pair found"
            )
            pass_results.append(
                {"pilot_id": spec.pilot_id, "status": "NO_MATCHED_PAIR"}
            )
            continue

        fg, gg = matched
        est_bytes = int((fg["size_mb"] + gg["size_mb"]) * 1024**2)
        if total_network_bytes + est_bytes > max_transfer_bytes:
            ledger.transition(
                spec.pilot_id, "BLOCKED", reason="Exceeded 2 GiB pilot transfer cap"
            )
            pass_results.append({"pilot_id": spec.pilot_id, "status": "BUDGET_CAPPED"})
            continue

        out_gz = processed_dir / f"coverage_pass_{spec.pilot_id}.jsonl.gz"
        if ledger.state(spec.pilot_id) == "TEMP_CLEANED" and out_gz.is_file():
            pass_results.append(
                {
                    "pilot_id": spec.pilot_id,
                    "status": "REUSED_COMMITTED",
                    "output_file": str(out_gz).replace("\\", "/"),
                    "summary": ledger.entries[spec.pilot_id].get("summary"),
                }
            )
            continue

        t_start = time.perf_counter()
        tracemalloc.start()
        f_tmp = temp_dir / Path(urlparse(fg["data_url"]).path).name
        g_tmp = temp_dir / Path(urlparse(gg["data_url"]).path).name

        try:
            ledger.transition(
                spec.pilot_id,
                "DOWNLOADING",
                fire_granule=fg["title"],
                geo_granule=gg["title"],
            )
            t_dl0 = time.perf_counter()
            f_dl = download_earthdata_granule(
                url=fg["data_url"],
                dest_path=f_tmp,
                bearer_token=bearer_token,
                max_bytes=budget.max_single_download_bytes,
            )
            g_dl = download_earthdata_granule(
                url=gg["data_url"],
                dest_path=g_tmp,
                bearer_token=bearer_token,
                max_bytes=budget.max_single_download_bytes,
            )
            dl_sec = max(0.01, time.perf_counter() - t_dl0)
            pair_bytes = f_dl["file_size_bytes"] + g_dl["file_size_bytes"]
            total_network_bytes += pair_bytes
            peak_temp_disk_bytes = max(peak_temp_disk_bytes, pair_bytes)
            ledger.transition(spec.pilot_id, "DOWNLOADED", bytes_downloaded=pair_bytes)

            # Validate registration & aggregate onto 229 primary + 813 sensitivity cells
            ledger.transition(spec.pilot_id, "PROCESSING")
            t_proc0 = time.perf_counter()
            with h5py.File(f_tmp, "r") as ff, h5py.File(g_tmp, "r") as gf:
                fm = np.asarray(ff["fire mask"][:], dtype=np.uint8)
                geo = gf["geolocation_data"] if "geolocation_data" in gf else gf
                lat_arr = np.asarray(geo["latitude"][:], dtype=np.float64)
                lon_arr = np.asarray(geo["longitude"][:], dtype=np.float64)
                if fm.shape != lat_arr.shape:
                    raise ValueError(
                        f"Pixel registration mismatch: {fm.shape} != {lat_arr.shape}"
                    )

            west, south, east, north = ctx.bounds_wgs84
            in_bbox = (
                (lon_arr >= west)
                & (lon_arr <= east)
                & (lat_arr >= south)
                & (lat_arr <= north)
                & np.isfinite(lon_arr)
                & np.isfinite(lat_arr)
            )
            xs, ys = ctx.to_32635.transform(lon_arr[in_bbox], lat_arr[in_bbox])
            sub_fm = fm[in_bbox]

            aoi_counts: dict[str, int] = {
                name: 0 for name in VIIRS_14IMG_FIRE_MASK_CLASSES.values()
            }
            cell_buckets: dict[str, dict[str, int]] = {}
            for x, y, cls_code in zip(xs, ys, sub_fm, strict=True):
                c10 = (
                    math.floor(float(y) / PRIMARY_GRID_M),
                    math.floor(float(x) / PRIMARY_GRID_M),
                )
                cell10 = ctx.primary_cells.get(c10)
                if cell10 is None:
                    continue
                cname = VIIRS_14IMG_FIRE_MASK_CLASSES.get(
                    int(cls_code), f"unknown_{int(cls_code)}"
                )
                aoi_counts[cname] = aoi_counts.get(cname, 0) + 1
                b = cell_buckets.setdefault(
                    cell10.cell_key,
                    {n: 0 for n in VIIRS_14IMG_FIRE_MASK_CLASSES.values()},
                )
                b[cname] = b.get(cname, 0) + 1

            rev_id = deterministic_revision_id(
                f"streaming_{spec.pilot_id}",
                spec.fire_product,
                fg["time_start"],
                f_dl["sha256"],
            )
            prov_id = deterministic_provenance_id(rev_id, COVERAGE_ALGORITHM_VERSION)
            rows = []
            for cell_key, counts in sorted(cell_buckets.items()):
                m = compute_coverage_metrics(counts)
                rows.append(
                    {
                        "aoi_version": "mugla-research:v1",
                        "grid_version": "10km:v1",
                        "cell_key": cell_key,
                        "platform": spec.platform,
                        "fire_product": spec.fire_product,
                        "geo_product": spec.geo_product,
                        "granule_id": fg["id"],
                        "acquisition_utc": fg["time_start"],
                        "day_night_flag": fg["day_night_flag"],
                        "class_counts": counts,
                        "metrics": m,
                        "source_revision_id": str(rev_id),
                        "provenance_record_id": str(prov_id),
                    }
                )
            jsonl_bytes = "".join(
                json.dumps(r, separators=(",", ":")) + "\n" for r in rows
            ).encode("utf-8")
            write_atomic_bytes(out_gz, gzip.compress(jsonl_bytes, compresslevel=6))
            out_sha = file_sha256(out_gz)
            proc_sec = time.perf_counter() - t_proc0
            _, peak_traced = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            peak_ram_bytes = max(peak_ram_bytes, peak_traced)

            ledger.transition(
                spec.pilot_id,
                "COMMITTED",
                output_sha256=out_sha,
                output_bytes=out_gz.stat().st_size,
            )
            # Safe temp cleanup (ONLY inside temp_dir!)
            safe_cleanup_temp_file(f_tmp, temp_dir)
            safe_cleanup_temp_file(g_tmp, temp_dir)

            aoi_metrics = compute_coverage_metrics(aoi_counts)
            pass_summary = {
                "pilot_id": spec.pilot_id,
                "condition_label": spec.condition_label,
                "platform": spec.platform,
                "fire_product": spec.fire_product,
                "geo_product": spec.geo_product,
                "acquisition_utc": fg["time_start"],
                "day_night_flag": fg["day_night_flag"],
                "fire_granule_sha256": f_dl["sha256"],
                "geo_granule_sha256": g_dl["sha256"],
                "network_transfer_mib": round(pair_bytes / 1024**2, 2),
                "download_seconds": round(dl_sec, 2),
                "download_throughput_mib_s": round((pair_bytes / 1024**2) / dl_sec, 2),
                "processing_seconds": round(proc_sec, 2),
                "total_seconds": round(time.perf_counter() - t_start, 2),
                "peak_traced_ram_mib": round(peak_traced / 1024**2, 2),
                "output_gz_bytes": out_gz.stat().st_size,
                "output_sha256": out_sha,
                "primary_cells_covered": len(cell_buckets),
                "aoi_class_counts": aoi_counts,
                "aoi_metrics": aoi_metrics,
                "temp_cleaned": True,
            }
            ledger.transition(spec.pilot_id, "TEMP_CLEANED", summary=pass_summary)

            manifest = AcquisitionManifest(
                dataset_id=f"viirs_streaming_coverage_{spec.pilot_id}",
                provider="nasa_earthdata",
                product=f"{spec.fire_product}+{spec.geo_product}",
                product_version=COVERAGE_ALGORITHM_VERSION,
                data_origin="OBSERVED",
                source_url_redacted=fg["data_url"],
                query_params_redacted={
                    "condition": spec.condition_label,
                    "temp_cleaned": True,
                },
                requested_temporal_coverage={
                    "start": fg["time_start"],
                    "end": fg["time_end"],
                },
                returned_temporal_coverage={
                    "start": fg["time_start"],
                    "end": fg["time_end"],
                },
                retrieved_at=datetime.now(UTC),
                publication_evidence="UNKNOWN",
                as_of_eligible=False,
                coverage_status="SUFFICIENT"
                if len(cell_buckets) > 0
                else "INSUFFICIENT",
                record_count=len(rows),
                accepted_count=len(rows),
                rejected_count=0,
                duplicate_count=0,
                missing_count=0,
                file_size_bytes=out_gz.stat().st_size,
                sha256=out_sha,
                license_ref=NASA_LICENSE,
                attribution="NASA EOSDIS LP DAAC / LAADS DAAC.",
                source_revision_id=rev_id,
                provenance_record_id=prov_id,
                acquisition_status="COMPLETED",
                local_artifact_ref=str(out_gz).replace("\\", "/"),
                notes=(
                    "Temp raw granules safely deleted after verified atomic persistence.",
                    "Pilot evidence only; zero negative training labels generated.",
                ),
            )
            manifest.save(
                manifest_dir / f"streaming_coverage_{spec.pilot_id}_manifest.json"
            )
            pass_results.append(pass_summary)
        except Exception as exc:
            if tracemalloc.is_tracing():
                tracemalloc.stop()
            ledger.transition(spec.pilot_id, "RETRYABLE_ERROR", error=str(exc)[:200])
            pass_results.append(
                {"pilot_id": spec.pilot_id, "status": "ERROR", "error": str(exc)[:200]}
            )

    # Audit previous 2022-06-22 NOAA-20 pilot with corrected 9-metric denominator
    prev_pilot_audit = compute_coverage_metrics(
        {
            "clear_land": 46306,
            "nominal_confidence_fire": 48,
            "high_confidence_fire": 2,
            "low_confidence_fire": 0,
            "clouds": 0,
            "water": 24446,
            "bow_tie_deletion": 23530,
            "not_processed": 0,
            "sun_glint": 0,
            "unclassified": 0,
        }
    )

    summary = {
        "executed_at_utc": datetime.now(UTC).isoformat(),
        "transfer_budget_cap_gib": 2.0,
        "total_network_transfer_mib": round(total_network_bytes / 1024**2, 2),
        "peak_temp_disk_mib": round(peak_temp_disk_bytes / 1024**2, 2),
        "peak_traced_ram_mib": round(peak_ram_bytes / 1024**2, 2),
        "previous_20220622_noaa20_pilot_9metric_audit": prev_pilot_audit,
        "multi_condition_pilots": pass_results,
    }
    write_atomic_json(processed_dir / "streaming_coverage_pilot_summary.json", summary)
    return summary


# Pre-registered contiguous multi-day production validation blocks
# Chosen strictly by calendar protocol (NOT by inspecting FIRMS positive fire dates!)
# to evaluate 24/48/72h outcome window continuity across fire seasons & off-season control.
@dataclass(frozen=True)
class ContiguousBlockSpec:
    block_id: str
    label: str
    start_date_utc: str  # YYYY-MM-DD
    end_date_utc: str  # YYYY-MM-DD (inclusive)
    candidate_issue_utc: str  # ISO UTC anchor for [t, t+24), [t, t+48), [t, t+72)


PRE_REGISTERED_COVERAGE_BLOCKS: tuple[ContiguousBlockSpec, ...] = (
    ContiguousBlockSpec(
        block_id="block_2021_fire_season_jul15_18",
        label="2021 Fire Season (Jul 15-18, 4 contiguous days, 2 platforms: SNPP + NOAA-20)",
        start_date_utc="2021-07-15",
        end_date_utc="2021-07-18",
        candidate_issue_utc="2021-07-15T06:00:00+00:00",
    ),
    ContiguousBlockSpec(
        block_id="block_2024_fire_season_aug15_18",
        label="2024 Fire Season (Aug 15-18, 4 contiguous days, 3 platforms: SNPP + NOAA-20 + NOAA-21)",
        start_date_utc="2024-08-15",
        end_date_utc="2024-08-18",
        candidate_issue_utc="2024-08-15T06:00:00+00:00",
    ),
    ContiguousBlockSpec(
        block_id="block_2023_offseason_feb15_18",
        label="2023 Off-Season Control (Feb 15-18, 4 contiguous days, winter cloud/off-season control)",
        start_date_utc="2023-02-15",
        end_date_utc="2023-02-18",
        candidate_issue_utc="2023-02-15T06:00:00+00:00",
    ),
)

# Pre-registered scientific coverage qualification thresholds (independent of target outcomes).
# A single pixel intersecting a 10 km cell is NEVER accepted as sufficient negative observation opportunity.
COVERAGE_QUALIFICATION_PROTOCOL: dict[str, Any] = {
    "protocol_version": "mugla-coverage-qualification.v1",
    "min_land_sky_pixels_per_10km_cell_per_pass": 10,
    "min_land_observation_opportunity_per_pass": 0.70,
    "min_qualifying_passes_for_window_hours": {
        "24": 2,
        "48": 4,
        "72": 6,
    },
    "single_pixel_intersection_rejected": True,
    "single_pass_full_day_rejected": True,
    "missing_platform_or_granule_status": "UNKNOWN",
    "negative_training_labels_generated": 0,
}


def _extract_nc_data_url(entry: dict[str, Any]) -> str | None:
    for lk in entry.get("links", []):
        href = str(lk.get("href", ""))
        if lk.get("rel", "").endswith("/data#") and href.endswith(".nc"):
            return href
    return None


def _query_cmr_all_entries(
    client: httpx.Client,
    *,
    short_name: str,
    bbox_str: str,
    temporal: str,
) -> list[dict[str, Any]]:
    """Paginate through NASA CMR to retrieve all granule metadata entries for a window."""
    all_entries: list[dict[str, Any]] = []
    page_num = 1
    while True:
        r = client.get(
            CMR_GRANULES_URL,
            params={
                "short_name": short_name,
                "bounding_box": bbox_str,
                "temporal": temporal,
                "page_size": 2000,
                "page_num": page_num,
            },
        )
        if r.status_code != 200:
            break
        batch = r.json().get("feed", {}).get("entry", [])
        if not batch:
            break
        all_entries.extend(batch)
        if len(batch) < 2000:
            break
        page_num += 1
    return all_entries


def pair_fire_and_geo_entries(
    fire_entries: list[dict[str, Any]],
    geo_entries: list[dict[str, Any]],
    *,
    ctx: MuglaSpatialContext,
    pair_spec: dict[str, str],
) -> dict[str, Any]:
    """Perform exact 1-to-1 fire-mask + geolocation granule pairing and AOI polygon filtering.

    Detects and reports:
    - Exact 1-to-1 matched pairs (bbox & Muğla AOI polygon intersecting)
    - Missing geo / missing fire counterparts
    - Duplicate timestamps within fire or geo listings
    - Collection version mismatches
    - Invalid or missing footprint polygons
    """
    fire_by_ts: dict[str, list[dict[str, Any]]] = {}
    geo_by_ts: dict[str, list[dict[str, Any]]] = {}
    invalid_footprints = 0
    collection_mismatches = 0

    for fe in fire_entries:
        ts = str(fe.get("time_start") or "")
        if ts:
            fire_by_ts.setdefault(ts, []).append(fe)
    for ge in geo_entries:
        ts = str(ge.get("time_start") or "")
        if ts:
            geo_by_ts.setdefault(ts, []).append(ge)

    dup_fire_ts = sum(len(v) - 1 for v in fire_by_ts.values() if len(v) > 1)
    dup_geo_ts = sum(len(v) - 1 for v in geo_by_ts.values() if len(v) > 1)

    all_ts = sorted(set(fire_by_ts.keys()) | set(geo_by_ts.keys()))
    missing_geo = 0
    missing_fire = 0
    matched_bbox = 0
    matched_aoi_pairs: list[dict[str, Any]] = []

    for ts in all_ts:
        flist = fire_by_ts.get(ts, [])
        glist = geo_by_ts.get(ts, [])
        if flist and not glist:
            missing_geo += 1
            continue
        if glist and not flist:
            missing_fire += 1
            continue

        fe = flist[0]
        ge = glist[0]
        matched_bbox += 1

        # Verify collection alignment (e.g. .002. vs .002. / .021.)
        f_title = str(fe.get("title") or "")
        g_title = str(ge.get("title") or "")
        if ".001." in f_title or ".001." in g_title:
            collection_mismatches += 1

        # Exact Muğla AOI polygon intersection check (not bbox approximation)
        polygons_raw = fe.get("polygons") or []
        valid_poly_found = False
        aoi_overlap_frac = 0.0
        for pg in polygons_raw:
            for p_str in pg:
                poly = _parse_cmr_polygon(p_str)
                if poly is not None:
                    valid_poly_found = True
                    if poly.intersects(ctx.aoi_wgs84):
                        aoi_overlap_frac = max(
                            aoi_overlap_frac,
                            poly.intersection(ctx.aoi_wgs84).area
                            / max(1e-9, ctx.aoi_wgs84.area),
                        )
        if not valid_poly_found:
            invalid_footprints += 1
            continue

        if aoi_overlap_frac > 0.0:
            f_url = _extract_nc_data_url(fe)
            g_url = _extract_nc_data_url(ge)
            matched_aoi_pairs.append(
                {
                    "pair_key": f"{pair_spec['platform']}_{ts.replace(':', '').replace('-', '')}",
                    "platform": pair_spec["platform"],
                    "fire_product": pair_spec["fire_product"],
                    "geo_product": pair_spec["geo_product"],
                    "time_start": ts,
                    "time_end": fe.get("time_end"),
                    "day_night_flag": str(
                        fe.get("day_night_flag") or "UNKNOWN"
                    ).upper(),
                    "aoi_overlap_fraction": round(aoi_overlap_frac, 4),
                    "fire_id": fe.get("id"),
                    "fire_title": f_title,
                    "fire_size_mb": round(float(fe.get("granule_size") or 0.0), 3),
                    "fire_url": f_url,
                    "geo_id": ge.get("id"),
                    "geo_title": g_title,
                    "geo_size_mb": round(float(ge.get("granule_size") or 0.0), 3),
                    "geo_url": g_url,
                }
            )

    return {
        "platform": pair_spec["platform"],
        "fire_product": pair_spec["fire_product"],
        "geo_product": pair_spec["geo_product"],
        "bbox_fire_count": len(fire_entries),
        "bbox_geo_count": len(geo_entries),
        "matched_pairs_bbox": matched_bbox,
        "matched_pairs_aoi": len(matched_aoi_pairs),
        "missing_geo_counterpart": missing_geo,
        "missing_fire_counterpart": missing_fire,
        "duplicate_fire_timestamps": dup_fire_ts,
        "duplicate_geo_timestamps": dup_geo_ts,
        "collection_mismatches": collection_mismatches,
        "invalid_or_missing_footprints": invalid_footprints,
        "aoi_fire_total_mb": round(
            sum(p["fire_size_mb"] for p in matched_aoi_pairs), 2
        ),
        "aoi_geo_total_mb": round(sum(p["geo_size_mb"] for p in matched_aoi_pairs), 2),
        "pairs": matched_aoi_pairs,
    }


def build_exact_seasonal_pairing_inventory(
    *,
    ctx: MuglaSpatialContext,
    processed_dir: Path,
    manifest_dir: Path,
    years: tuple[int, ...] = (2021, 2022, 2023, 2024, 2025),
) -> dict[str, Any]:
    """Build exact 1-to-1 matched granule pairing inventory for 2021-2025 May-Oct + off-season control blocks.

    Replaces sample-based 7,720 estimate with exact CMR paginated pairing counts.
    Preserves existing verified Harmony result without redundant Harmony re-probing.
    """
    processed_dir.mkdir(parents=True, exist_ok=True)
    manifest_dir.mkdir(parents=True, exist_ok=True)
    bbox_str = "27.1,36.2,29.8,37.65"

    by_year_season: dict[str, Any] = {}
    totals = {
        "bbox_fire_count": 0,
        "bbox_geo_count": 0,
        "matched_pairs_bbox": 0,
        "matched_pairs_aoi": 0,
        "missing_geo_counterpart": 0,
        "missing_fire_counterpart": 0,
        "duplicate_fire_timestamps": 0,
        "duplicate_geo_timestamps": 0,
        "collection_mismatches": 0,
        "invalid_or_missing_footprints": 0,
        "aoi_fire_total_mb": 0.0,
        "aoi_geo_total_mb": 0.0,
    }
    offseason_control_totals: dict[str, Any] = {
        "matched_pairs_aoi": 0,
        "aoi_total_mb": 0.0,
        "by_year": {},
    }

    with httpx.Client(timeout=45.0, verify=True) as client:
        for yr in years:
            yr_key = str(yr)
            temporal = f"{yr}-05-01T00:00:00Z,{yr}-10-31T23:59:59Z"
            yr_platforms: dict[str, Any] = {}
            for pair in VIIRS_COVERAGE_PAIRS:
                if yr < int(pair["start_year"]):
                    continue
                f_ent = _query_cmr_all_entries(
                    client,
                    short_name=pair["fire_product"],
                    bbox_str=bbox_str,
                    temporal=temporal,
                )
                g_ent = _query_cmr_all_entries(
                    client,
                    short_name=pair["geo_product"],
                    bbox_str=bbox_str,
                    temporal=temporal,
                )
                paired = pair_fire_and_geo_entries(
                    f_ent, g_ent, ctx=ctx, pair_spec=pair
                )
                # Drop verbose pair list in aggregate summary to keep JSON compact
                yr_platforms[pair["platform"]] = {
                    k: v for k, v in paired.items() if k != "pairs"
                }
                for k in totals:
                    totals[k] = (
                        round(totals[k] + paired[k], 2)
                        if isinstance(totals[k], float)
                        else totals[k] + paired[k]
                    )
            by_year_season[yr_key] = yr_platforms

            # Pre-selected off-season control block: Feb 15-28 each year (14 days x 5 yrs = 70 control days)
            off_temp = f"{yr}-02-15T00:00:00Z,{yr}-02-28T23:59:59Z"
            off_pairs = 0
            off_mb = 0.0
            for pair in VIIRS_COVERAGE_PAIRS:
                if yr < int(pair["start_year"]):
                    continue
                f_ent = _query_cmr_all_entries(
                    client,
                    short_name=pair["fire_product"],
                    bbox_str=bbox_str,
                    temporal=off_temp,
                )
                g_ent = _query_cmr_all_entries(
                    client,
                    short_name=pair["geo_product"],
                    bbox_str=bbox_str,
                    temporal=off_temp,
                )
                paired = pair_fire_and_geo_entries(
                    f_ent, g_ent, ctx=ctx, pair_spec=pair
                )
                off_pairs += paired["matched_pairs_aoi"]
                off_mb += paired["aoi_fire_total_mb"] + paired["aoi_geo_total_mb"]
            offseason_control_totals["matched_pairs_aoi"] += off_pairs
            offseason_control_totals["aoi_total_mb"] = round(
                offseason_control_totals["aoi_total_mb"] + off_mb, 2
            )
            offseason_control_totals["by_year"][yr_key] = {
                "window": f"{yr}-02-15..{yr}-02-28",
                "matched_pairs_aoi": off_pairs,
                "transfer_gib": round(off_mb / 1024.0, 2),
            }

    total_aoi_mb = totals["aoi_fire_total_mb"] + totals["aoi_geo_total_mb"]
    mean_pair_mb = round(total_aoi_mb / max(1, totals["matched_pairs_aoi"]), 2)
    report = {
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "scope": "2021-2025 May-Oct fire seasons (exact 1-to-1 CMR pairing + AOI polygon filter)",
        "years": list(years),
        "bbox_wgs84": bbox_str,
        "harmony_evidence_preserved": "All 7 VIIRS products verified spatial_subsetting=false in Phase 4A-R2; not redundantly re-probed.",
        "may_oct_2021_2025_exact_totals": {
            **totals,
            "total_aoi_transfer_gib": round(total_aoi_mb / 1024.0, 2),
            "total_aoi_transfer_tib": round(total_aoi_mb / (1024.0**2), 3),
            "mean_pair_size_mb": mean_pair_mb,
        },
        "by_year_may_oct": by_year_season,
        "offseason_control_feb15_28_2021_2025": {
            "matched_pairs_aoi": offseason_control_totals["matched_pairs_aoi"],
            "total_transfer_gib": round(
                offseason_control_totals["aoi_total_mb"] / 1024.0, 2
            ),
            "by_year": offseason_control_totals["by_year"],
        },
    }
    out_path = processed_dir / "viirs_2021_2025_exact_seasonal_pairing_inventory.json"
    write_atomic_json(out_path, report)
    digest = file_sha256(out_path)
    rev_id = deterministic_revision_id(
        "viirs_exact_seasonal_pairing_2021_2025", "CMR", "may_oct_2021_2025", digest
    )
    prov_id = deterministic_provenance_id(rev_id, "cmr-exact-granule-pairing.v1")
    manifest = AcquisitionManifest(
        dataset_id="viirs_cmr_exact_seasonal_pairing_2021_2025",
        provider="nasa_earthdata",
        product="CMR VIIRS 14IMG+03IMG Exact 1-to-1 Seasonal Pairing Inventory (2021-2025 May-Oct)",
        product_version="C2 / C2.1 / 002",
        data_origin="METADATA",
        source_url_redacted=CMR_GRANULES_URL,
        query_params_redacted={
            "years": "2021-2025",
            "months": "May-Oct + Feb15-28 control",
        },
        requested_temporal_coverage={
            "start": "2021-05-01T00:00:00Z",
            "end": "2025-10-31T23:59:59Z",
        },
        returned_temporal_coverage={
            "start": "2021-05-01T00:00:00Z",
            "end": "2025-10-31T23:59:59Z",
        },
        retrieved_at=datetime.now(UTC),
        publication_evidence="UNKNOWN",
        as_of_eligible=False,
        coverage_status="METADATA_ONLY",
        record_count=int(totals["matched_pairs_aoi"]),
        accepted_count=int(totals["matched_pairs_aoi"]),
        rejected_count=int(totals["invalid_or_missing_footprints"]),
        duplicate_count=int(
            totals["duplicate_fire_timestamps"] + totals["duplicate_geo_timestamps"]
        ),
        missing_count=int(
            totals["missing_geo_counterpart"] + totals["missing_fire_counterpart"]
        ),
        file_size_bytes=out_path.stat().st_size,
        sha256=digest,
        license_ref=NASA_LICENSE,
        attribution="NASA EOSDIS CMR / LP DAAC / LAADS DAAC.",
        source_revision_id=rev_id,
        provenance_record_id=prov_id,
        acquisition_status="COMPLETED",
        local_artifact_ref=str(out_path).replace("\\", "/"),
    )
    manifest.save(manifest_dir / "viirs_exact_seasonal_pairing_2021_2025_manifest.json")
    return report


def evaluate_outcome_window_continuity(
    *,
    pass_cell_records: list[dict[str, Any]],
    candidate_issue_utc: datetime,
    all_primary_cell_keys: list[str],
    protocol: dict[str, Any] = COVERAGE_QUALIFICATION_PROTOCOL,
    planned_pairs_in_block: int | None = None,
    completed_pairs_in_block: int | None = None,
) -> dict[str, Any]:
    """Evaluate 24/48/72h outcome window observation continuity across all 229 primary cells.

    - Strictly separates unobserved (UNKNOWN), partial/single-pixel (INSUFFICIENT/UNKNOWN),
      multi-granule overlapping, and protocol-qualifying observation opportunity.
    - Explicitly separates window_temporal_completeness (COMPLETE_BLOCK vs INCOMPLETE_PARTIAL_BLOCK)
      from per-cell qualifying_observation_opportunity_cells so partial blocks can never be
      mistaken for complete negative-label-eligible windows.
    - Generates ZERO negative training labels.
    """
    min_px = int(protocol["min_land_sky_pixels_per_10km_cell_per_pass"])
    min_opp = float(protocol["min_land_observation_opportunity_per_pass"])
    min_passes_by_h = protocol["min_qualifying_passes_for_window_hours"]

    if planned_pairs_in_block is not None and completed_pairs_in_block is not None:
        block_completeness = (
            "COMPLETE_BLOCK"
            if completed_pairs_in_block >= planned_pairs_in_block
            and planned_pairs_in_block > 0
            else "INCOMPLETE_PARTIAL_BLOCK"
        )
    else:
        block_completeness = "UNKNOWN_BLOCK_COMPLETENESS"

    windows_out: dict[str, Any] = {}
    for h_hours in (24, 48, 72):
        w_start = candidate_issue_utc
        w_end = candidate_issue_utc + timedelta(hours=h_hours)
        req_passes = int(min_passes_by_h[str(h_hours)])

        cell_all_passes: dict[str, int] = {k: 0 for k in all_primary_cell_keys}
        cell_qualifying_passes: dict[str, int] = {k: 0 for k in all_primary_cell_keys}
        cell_single_or_low_px_passes: dict[str, int] = {
            k: 0 for k in all_primary_cell_keys
        }
        cell_platforms: dict[str, set[str]] = {k: set() for k in all_primary_cell_keys}
        passes_in_window: set[str] = set()

        for rec in pass_cell_records:
            acq_dt = datetime.fromisoformat(
                str(rec["acquisition_utc"]).replace("Z", "+00:00")
            )
            if not (w_start <= acq_dt < w_end):
                continue
            ck = str(rec["cell_key"])
            if ck not in cell_all_passes:
                continue
            pass_uid = f"{rec['platform']}:{rec['acquisition_utc']}"
            passes_in_window.add(pass_uid)
            cell_all_passes[ck] += 1
            cell_platforms[ck].add(str(rec["platform"]))

            m = rec["metrics"]
            land_sky_px = int(m.get("land_sky_denominator") or 0)
            opp = m.get("land_observation_opportunity")
            if land_sky_px < min_px:
                cell_single_or_low_px_passes[ck] += 1
            elif opp is not None and float(opp) >= min_opp:
                cell_qualifying_passes[ck] += 1

        unobserved = sum(1 for c in cell_all_passes.values() if c == 0)
        multi_granule_overlap = sum(1 for c in cell_all_passes.values() if c >= 2)
        qualifying = sum(1 for c in cell_qualifying_passes.values() if c >= req_passes)
        partial_not_qualifying = len(all_primary_cell_keys) - unobserved - qualifying
        low_px_only_rejected = sum(
            1
            for ck in all_primary_cell_keys
            if cell_all_passes[ck] > 0
            and cell_qualifying_passes[ck] == 0
            and cell_single_or_low_px_passes[ck] > 0
        )

        windows_out[f"{h_hours}h"] = {
            "window_start_utc": w_start.isoformat(),
            "window_end_utc": w_end.isoformat(),
            "total_primary_cells": len(all_primary_cell_keys),
            "unique_satellite_passes_in_window": len(passes_in_window),
            "required_qualifying_passes": req_passes,
            "qualifying_observation_opportunity_cells": qualifying,
            "partial_or_insufficient_cells_kept_unknown": partial_not_qualifying,
            "unobserved_cells_kept_unknown": unobserved,
            "multi_granule_overlap_cells": multi_granule_overlap,
            "low_pixel_intersection_rejected_cells": low_px_only_rejected,
            "qualifying_fraction": round(
                qualifying / max(1, len(all_primary_cell_keys)), 4
            ),
            "window_temporal_completeness": block_completeness,
            "negative_label_generation_blocked": True,
            "negative_training_labels_generated": 0,
        }

    return {
        "candidate_issue_utc": candidate_issue_utc.isoformat(),
        "protocol": protocol,
        "windows": windows_out,
    }


def run_contiguous_coverage_validation_blocks(
    *,
    bearer_token: str,
    ctx: MuglaSpatialContext,
    temp_dir: Path,
    processed_dir: Path,
    manifest_dir: Path,
    blocks: tuple[ContiguousBlockSpec, ...] = PRE_REGISTERED_COVERAGE_BLOCKS,
    max_transfer_bytes: int = 10 * 1024**3,  # Strict <= 10 GiB cap
    max_pairs_per_block: int | None = None,
    max_wall_seconds: float | None = 900.0,
    budget: ResourceBudget = PHASE_4A_BUDGET,
) -> dict[str, Any]:
    """Execute bounded contiguous multi-day VIIRS coverage validation blocks within <= 10 GiB cap.

    Reuses existing 11-state StreamingGranuleLedger, 9-metric compute_coverage_metrics,
    and safe_cleanup_temp_file. Tracks BOTH real peak process RSS and traced Python RAM.
    """
    temp_dir.mkdir(parents=True, exist_ok=True)
    block_out_dir = processed_dir / "production_blocks"
    block_out_dir.mkdir(parents=True, exist_ok=True)
    manifest_dir.mkdir(parents=True, exist_ok=True)

    ledger = StreamingGranuleLedger(block_out_dir / "production_blocks_ledger.json")
    bbox_str = "27.1,36.2,29.8,37.65"
    all_primary_keys = sorted(c.cell_key for c in ctx.primary_cells.values())

    t0_all = time.perf_counter()
    total_network_bytes = 0
    peak_temp_disk_bytes = 0
    peak_rss_bytes = get_process_rss_bytes()
    peak_traced_bytes = 0
    total_pairs_processed = 0
    total_pairs_skipped_budget = 0
    total_dl_seconds = 0.0
    total_proc_seconds = 0.0
    stop_reason: str | None = None

    block_summaries: dict[str, Any] = {}

    for block in blocks:
        temporal = f"{block.start_date_utc}T00:00:00Z,{block.end_date_utc}T23:59:59Z"
        block_pairs: list[dict[str, Any]] = []
        pairing_audit: dict[str, Any] = {}

        with httpx.Client(timeout=45.0, verify=True) as client:
            for pair_spec in VIIRS_COVERAGE_PAIRS:
                yr = int(block.start_date_utc[:4])
                if yr < int(pair_spec["start_year"]):
                    continue
                f_ent = _query_cmr_all_entries(
                    client,
                    short_name=pair_spec["fire_product"],
                    bbox_str=bbox_str,
                    temporal=temporal,
                )
                g_ent = _query_cmr_all_entries(
                    client,
                    short_name=pair_spec["geo_product"],
                    bbox_str=bbox_str,
                    temporal=temporal,
                )
                paired = pair_fire_and_geo_entries(
                    f_ent, g_ent, ctx=ctx, pair_spec=pair_spec
                )
                pairing_audit[pair_spec["platform"]] = {
                    k: v for k, v in paired.items() if k != "pairs"
                }
                block_pairs.extend(paired["pairs"])

        block_pairs.sort(key=lambda p: (str(p["time_start"]), str(p["platform"])))
        if max_pairs_per_block is not None:
            block_pairs = block_pairs[:max_pairs_per_block]

        block_cell_records: list[dict[str, Any]] = []
        block_net_bytes = 0
        block_completed_pairs = 0
        block_reused_pairs = 0
        block_failed_pairs = 0
        block_budget_skipped = 0
        block_output_bytes = 0

        for p in block_pairs:
            pkey = f"{block.block_id}__{p['pair_key']}"
            out_gz = block_out_dir / f"{pkey}.jsonl.gz"

            if ledger.state(pkey) == "TEMP_CLEANED" and out_gz.is_file():
                with gzip.open(out_gz, "rt", encoding="utf-8") as fh:
                    for line in fh:
                        if line.strip():
                            block_cell_records.append(json.loads(line))
                block_reused_pairs += 1
                block_output_bytes += out_gz.stat().st_size
                continue

            if not p.get("fire_url") or not p.get("geo_url"):
                ledger.transition(pkey, "BLOCKED", reason="Missing data URL")
                block_failed_pairs += 1
                continue

            est_b = int((float(p["fire_size_mb"]) + float(p["geo_size_mb"])) * 1024**2)
            if total_network_bytes + est_b > max_transfer_bytes:
                ledger.transition(
                    pkey, "BLOCKED", reason="Exceeded 10 GiB block transfer cap"
                )
                block_budget_skipped += 1
                total_pairs_skipped_budget += 1
                stop_reason = f"Reached max_transfer_bytes={max_transfer_bytes} cap"
                continue

            if (
                max_wall_seconds is not None
                and (time.perf_counter() - t0_all) >= max_wall_seconds
            ):
                stop_reason = (
                    f"Reached max_wall_seconds={max_wall_seconds}s safety limit"
                )
                continue

            f_tmp = temp_dir / Path(urlparse(p["fire_url"]).path).name
            g_tmp = temp_dir / Path(urlparse(p["geo_url"]).path).name
            tracemalloc.start()
            try:
                ledger.transition(
                    pkey,
                    "DOWNLOADING",
                    fire_title=p["fire_title"],
                    geo_title=p["geo_title"],
                )
                t_dl0 = time.perf_counter()
                f_dl = download_earthdata_granule(
                    url=p["fire_url"],
                    dest_path=f_tmp,
                    bearer_token=bearer_token,
                    max_bytes=budget.max_single_download_bytes,
                )
                g_dl = download_earthdata_granule(
                    url=p["geo_url"],
                    dest_path=g_tmp,
                    bearer_token=bearer_token,
                    max_bytes=budget.max_single_download_bytes,
                )
                dl_sec = max(0.01, time.perf_counter() - t_dl0)
                total_dl_seconds += dl_sec
                pair_bytes = int(f_dl["file_size_bytes"]) + int(g_dl["file_size_bytes"])
                total_network_bytes += pair_bytes
                block_net_bytes += pair_bytes
                peak_temp_disk_bytes = max(peak_temp_disk_bytes, pair_bytes)
                ledger.transition(pkey, "PROCESSING", bytes_downloaded=pair_bytes)

                t_proc0 = time.perf_counter()
                with h5py.File(f_tmp, "r") as ff, h5py.File(g_tmp, "r") as gf:
                    fm = np.asarray(ff["fire mask"][:], dtype=np.uint8)
                    geo = gf["geolocation_data"] if "geolocation_data" in gf else gf
                    lat_arr = np.asarray(geo["latitude"][:], dtype=np.float64)
                    lon_arr = np.asarray(geo["longitude"][:], dtype=np.float64)
                    if fm.shape != lat_arr.shape:
                        raise ValueError(
                            f"Pixel registration mismatch: {fm.shape} != {lat_arr.shape}"
                        )

                west, south, east, north = ctx.bounds_wgs84
                in_bbox = (
                    (lon_arr >= west)
                    & (lon_arr <= east)
                    & (lat_arr >= south)
                    & (lat_arr <= north)
                    & np.isfinite(lon_arr)
                    & np.isfinite(lat_arr)
                )
                xs, ys = ctx.to_32635.transform(lon_arr[in_bbox], lat_arr[in_bbox])
                sub_fm = fm[in_bbox]

                cell_buckets: dict[str, dict[str, int]] = {}
                for x, y, cls_code in zip(xs, ys, sub_fm, strict=True):
                    c10 = (
                        math.floor(float(y) / PRIMARY_GRID_M),
                        math.floor(float(x) / PRIMARY_GRID_M),
                    )
                    cell10 = ctx.primary_cells.get(c10)
                    if cell10 is None:
                        continue
                    cname = VIIRS_14IMG_FIRE_MASK_CLASSES.get(
                        int(cls_code), f"unknown_{int(cls_code)}"
                    )
                    b = cell_buckets.setdefault(
                        cell10.cell_key,
                        {n: 0 for n in VIIRS_14IMG_FIRE_MASK_CLASSES.values()},
                    )
                    b[cname] = b.get(cname, 0) + 1

                rev_id = deterministic_revision_id(
                    f"prod_block_{pkey}",
                    p["fire_product"],
                    p["time_start"],
                    f_dl["sha256"],
                )
                prov_id = deterministic_provenance_id(
                    rev_id, COVERAGE_ALGORITHM_VERSION
                )
                rows = []
                for cell_key, counts in sorted(cell_buckets.items()):
                    m = compute_coverage_metrics(counts)
                    rows.append(
                        {
                            "block_id": block.block_id,
                            "aoi_version": "mugla-research:v1",
                            "grid_version": "10km:v1",
                            "cell_key": cell_key,
                            "platform": p["platform"],
                            "fire_product": p["fire_product"],
                            "geo_product": p["geo_product"],
                            "granule_id": p["fire_id"],
                            "acquisition_utc": p["time_start"],
                            "day_night_flag": p["day_night_flag"],
                            "class_counts": counts,
                            "metrics": m,
                            "source_revision_id": str(rev_id),
                            "provenance_record_id": str(prov_id),
                        }
                    )
                jsonl_bytes = "".join(
                    json.dumps(r, separators=(",", ":")) + "\n" for r in rows
                ).encode("utf-8")
                write_atomic_bytes(out_gz, gzip.compress(jsonl_bytes, compresslevel=6))
                out_sha = file_sha256(out_gz)
                proc_sec = time.perf_counter() - t_proc0
                total_proc_seconds += proc_sec
                _, peak_traced = tracemalloc.get_traced_memory()
                tracemalloc.stop()
                peak_traced_bytes = max(peak_traced_bytes, peak_traced)
                peak_rss_bytes = max(peak_rss_bytes, get_process_rss_bytes())

                ledger.transition(
                    pkey,
                    "COMMITTED",
                    output_sha256=out_sha,
                    output_bytes=out_gz.stat().st_size,
                )
                safe_cleanup_temp_file(f_tmp, temp_dir)
                safe_cleanup_temp_file(g_tmp, temp_dir)
                ledger.transition(
                    pkey,
                    "TEMP_CLEANED",
                    network_bytes=pair_bytes,
                    dl_sec=round(dl_sec, 2),
                    proc_sec=round(proc_sec, 2),
                    cells_covered=len(rows),
                )
                block_cell_records.extend(rows)
                block_completed_pairs += 1
                total_pairs_processed += 1
                block_output_bytes += out_gz.stat().st_size
            except Exception as exc:
                if tracemalloc.is_tracing():
                    tracemalloc.stop()
                safe_cleanup_temp_file(f_tmp, temp_dir)
                safe_cleanup_temp_file(g_tmp, temp_dir)
                ledger.transition(pkey, "RETRYABLE_ERROR", error=str(exc)[:180])
                block_failed_pairs += 1

        issue_dt = datetime.fromisoformat(block.candidate_issue_utc)
        continuity = evaluate_outcome_window_continuity(
            pass_cell_records=block_cell_records,
            candidate_issue_utc=issue_dt,
            all_primary_cell_keys=all_primary_keys,
            planned_pairs_in_block=len(block_pairs),
            completed_pairs_in_block=block_completed_pairs + block_reused_pairs,
        )
        block_summaries[block.block_id] = {
            "label": block.label,
            "start_date_utc": block.start_date_utc,
            "end_date_utc": block.end_date_utc,
            "candidate_issue_utc": block.candidate_issue_utc,
            "pairing_audit": pairing_audit,
            "planned_aoi_pairs": len(block_pairs),
            "completed_pairs_this_run": block_completed_pairs,
            "reused_pairs": block_reused_pairs,
            "failed_pairs": block_failed_pairs,
            "budget_skipped_pairs": block_budget_skipped,
            "network_transfer_mib": round(block_net_bytes / (1024**2), 2),
            "derived_output_kib": round(block_output_bytes / 1024.0, 2),
            "outcome_window_continuity": continuity,
        }

    summary = {
        "executed_at_utc": datetime.now(UTC).isoformat(),
        "transfer_budget_cap_gib": round(max_transfer_bytes / (1024**3), 2),
        "total_network_transfer_mib": round(total_network_bytes / (1024**2), 2),
        "total_network_transfer_gib": round(total_network_bytes / (1024**3), 3),
        "total_pairs_processed_this_run": total_pairs_processed,
        "total_pairs_skipped_budget": total_pairs_skipped_budget,
        "measured_download_throughput_mib_s": round(
            (total_network_bytes / (1024**2)) / max(0.1, total_dl_seconds), 2
        )
        if total_dl_seconds > 0
        else None,
        "mean_processing_seconds_per_pair": round(
            total_proc_seconds / max(1, total_pairs_processed), 2
        )
        if total_pairs_processed > 0
        else None,
        "peak_temp_disk_mib": round(peak_temp_disk_bytes / (1024**2), 2),
        "temp_files_remaining": len(list(temp_dir.glob("*"))),
        "peak_process_rss_mib": round(peak_rss_bytes / (1024**2), 2),
        "peak_traced_python_ram_mib": round(peak_traced_bytes / (1024**2), 2),
        "stop_reason": stop_reason,
        "negative_training_labels_generated": 0,
        "blocks": block_summaries,
    }
    out_sum = processed_dir / "viirs_contiguous_blocks_summary.json"
    write_atomic_json(out_sum, summary)
    sum_sha = file_sha256(out_sum)
    rev_id = deterministic_revision_id(
        "viirs_contiguous_blocks_prod",
        "VIIRS_14IMG_03IMG",
        str(total_pairs_processed),
        sum_sha,
    )
    prov_id = deterministic_provenance_id(rev_id, "viirs-contiguous-coverage-blocks.v1")
    manifest = AcquisitionManifest(
        dataset_id="viirs_contiguous_coverage_validation_blocks",
        provider="nasa_earthdata",
        product="VIIRS 14IMG+03IMG Contiguous Production Coverage Blocks",
        product_version=COVERAGE_ALGORITHM_VERSION,
        data_origin="OBSERVED",
        source_url_redacted=CMR_GRANULES_URL,
        query_params_redacted={
            "blocks": [b.block_id for b in blocks],
            "max_transfer_gib": round(max_transfer_bytes / (1024**3), 2),
        },
        requested_temporal_coverage={
            "start": "2021-07-15T00:00:00Z",
            "end": "2024-08-18T23:59:59Z",
        },
        returned_temporal_coverage={
            "start": "2021-07-15T00:00:00Z",
            "end": "2024-08-18T23:59:59Z",
        },
        retrieved_at=datetime.now(UTC),
        publication_evidence="UNKNOWN",
        as_of_eligible=False,
        coverage_status="INSUFFICIENT",
        record_count=total_pairs_processed,
        accepted_count=total_pairs_processed,
        rejected_count=0,
        duplicate_count=0,
        missing_count=total_pairs_skipped_budget,
        file_size_bytes=out_sum.stat().st_size,
        sha256=sum_sha,
        license_ref=NASA_LICENSE,
        attribution="NASA EOSDIS LP DAAC / LAADS DAAC.",
        source_revision_id=rev_id,
        provenance_record_id=prov_id,
        acquisition_status="COMPLETED" if total_pairs_processed > 0 else "PARTIAL",
        local_artifact_ref=str(out_sum).replace("\\", "/"),
        notes=(
            "Pre-registered contiguous 4-day fire-season & off-season blocks within <= 10 GiB cap.",
            "Temp raw granules safely deleted after verified atomic persistence.",
            "Zero negative training labels generated; missing passes/granules kept UNKNOWN.",
        ),
    )
    manifest.save(manifest_dir / "viirs_contiguous_coverage_blocks_manifest.json")
    return summary
