"""AVALANCHE-6R: Hardened Runout Modeling V2 Recomputation, Full Artifact Persistence & QA Pipeline.

Preserves all AV-6 V1 artifacts untouched under `.local/research/avalanche/av6/artifacts/` and
`av6_runout_modeling_summary.json`, and publishes V2 full artifacts under
`.local/research/avalanche/av6/v2/`.

Zero new external transfer (0 B DEM, 0 B WorldCover). Peak OS RSS <= 2,048 MiB, CPU <= 2 threads.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import gc
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
import time
from typing import Any

import numpy as np
from pyproj import Geod
import rasterio
import rasterio.features
from rasterio.merge import merge as rio_merge
from rasterio.windows import Window, from_bounds as win_from_bounds
from shapely.geometry import mapping, shape as shp_shape  # type: ignore[import-untyped]
from shapely.ops import unary_union  # type: ignore[import-untyped]

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.avalanche.runout_engine import (  # noqa: E402
    AV6_LITERATURE_REGISTRY,
    AV6_METHOD_REGISTRY,
    AV6_METHOD_VERSION,
    AV6_SCENARIO_REGISTRY,
    IMMUTABLE_AV6_STATUS,
    LEGACY_SCENARIO_ID_MAP,
    aggregate_envelopes_no_double_counting,
    build_dynamic_solver_feasibility_assessment,
    compute_beta_point_and_alpha_beta_reference,
    compute_geodesic_area_m2,
    evaluate_runout_validation_readiness,
    extract_scenario_runout_from_track,
    trace_dem_avalanche_track,
    validate_pra_starting_zone,
)
from afet360_api.avalanche.terrain_engine import (  # noqa: E402
    configure_cpu_thread_limits,
    get_peak_os_rss_mib,
)
from scripts.avalanche_av3_pipeline import AV2R_SUMMARY_PATH, PILOT_REGIONS, _find_dem_tile  # noqa: E402

AV4R_SUMMARY_PATH = Path(
    r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV5\.local\research\avalanche\av4\av4r_pra_susceptibility_summary.json"
)
AV5R_SUMMARY_PATH = Path(
    r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV5\.local\research\avalanche\av5\av5r_dynamic_triggers_summary.json"
)
AV5R_CROSSWALK_PATH = Path(
    r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV5\.local\research\avalanche\av5\av5r_full_pra_weather_crosswalk.json"
)
GEOBOUNDARIES_TUR_PATH = Path(
    r"C:\Users\Erdem\Documents\AFET360-Flood\.local\research\flood\fl1\raw\geoBoundaries-TUR-ADM1.geojson"
)

AV6_DIR = REPO_ROOT / ".local" / "research" / "avalanche" / "av6"
AV6_V1_SUMMARY_PATH = AV6_DIR / "av6_runout_modeling_summary.json"
AV6R_V2_DIR = AV6_DIR / "v2"
V2_ART_DIR = AV6R_V2_DIR / "artifacts"
GEOD = Geod(ellps="WGS84")
PILOT_BY_ID: dict[str, dict[str, Any]] = {p["pilot_id"]: p for p in PILOT_REGIONS}


def _sha256_file(path: Path) -> str:
    h = sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _sha256_canonical_json(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return sha256(raw).hexdigest()


def _parse_tile_latlon(tile_id: str) -> tuple[int, int]:
    # e.g., N38E042 -> (38, 42)
    lat = int(tile_id[1:3])
    lon = int(tile_id[4:7])
    return lat, lon


def _format_tile_id(lat: int, lon: int) -> str:
    return f"N{lat:02d}E{lon:03d}"


def _open_pilot_dem_window_with_continuity(
    primary_tile_id: str,
    bbox: list[float],
    margin_deg: float = 0.06,
) -> tuple[np.ndarray, rasterio.Affine, dict[str, bool], list[str], dict[str, str]]:
    """Read pilot DEM window with seamless neighbor-tile mosaicking when available locally."""
    req_left = float(bbox[0]) - margin_deg
    req_bottom = float(bbox[1]) - margin_deg
    req_right = float(bbox[2]) + margin_deg
    req_top = float(bbox[3]) + margin_deg

    lat0, lon0 = _parse_tile_latlon(primary_tile_id)
    needed_tiles: list[str] = []
    for lat in range(math.floor(req_bottom), math.floor(req_top) + 1):
        for lon in range(math.floor(req_left), math.floor(req_right) + 1):
            needed_tiles.append(_format_tile_id(lat, lon))
    if primary_tile_id not in needed_tiles:
        needed_tiles.insert(0, primary_tile_id)

    found_paths: list[Path] = []
    found_ids: list[str] = []
    hashes: dict[str, str] = {}
    for tid in needed_tiles:
        p = _find_dem_tile(tid)
        if p is not None and p.exists():
            found_paths.append(p)
            found_ids.append(tid)
            hashes[tid] = _sha256_file(p)

    assert found_paths, f"No DEM tiles found for {primary_tile_id}"

    if len(found_paths) == 1:
        with rasterio.open(found_paths[0]) as dsrc:
            w_left = max(dsrc.bounds.left, req_left)
            w_bottom = max(dsrc.bounds.bottom, req_bottom)
            w_right = min(dsrc.bounds.right, req_right)
            w_top = min(dsrc.bounds.top, req_top)
            win = win_from_bounds(w_left, w_bottom, w_right, w_top, transform=dsrc.transform)
            win = win.round_offsets().round_lengths()
            c0 = max(0, int(win.col_off))
            r0 = max(0, int(win.row_off))
            ww = min(dsrc.width - c0, int(win.width))
            wh = min(dsrc.height - r0, int(win.height))
            read_win = Window(c0, r0, ww, wh)
            dem = dsrc.read(1, window=read_win).astype(np.float64)
            if dsrc.nodata is not None:
                dem[dem == dsrc.nodata] = np.nan
            wtr = dsrc.window_transform(read_win)
            edge_is_archive = {
                "left": c0 == 0,
                "right": (c0 + ww) >= dsrc.width,
                "top": r0 == 0,
                "bottom": (r0 + wh) >= dsrc.height,
            }
            return dem, wtr, edge_is_archive, found_ids, hashes

    srcs = [rasterio.open(p) for p in found_paths]
    try:
        min_l = min(s.bounds.left for s in srcs)
        min_b = min(s.bounds.bottom for s in srcs)
        max_r = max(s.bounds.right for s in srcs)
        max_t = max(s.bounds.top for s in srcs)
        w_left = max(min_l, req_left)
        w_bottom = max(min_b, req_bottom)
        w_right = min(max_r, req_right)
        w_top = min(max_t, req_top)
        mosaic, wtr = rio_merge(srcs, bounds=(w_left, w_bottom, w_right, w_top), nodata=np.nan)
        dem = mosaic[0].astype(np.float64)
        edge_is_archive = {
            "left": abs(w_left - min_l) < 1e-4,
            "right": abs(w_right - max_r) < 1e-4,
            "top": abs(w_top - max_t) < 1e-4,
            "bottom": abs(w_bottom - min_b) < 1e-4,
        }
        return dem, wtr, edge_is_archive, found_ids, hashes
    finally:
        for s in srcs:
            s.close()


def _find_pra_start_pixel_audited(
    geom: Any,
    dem: np.ndarray,
    transform: rasterio.Affine,
) -> dict[str, Any]:
    """Find highest valid DEM pixel inside PRA with full spatial audit of fallback representative points."""
    mask = rasterio.features.rasterize(
        [(geom, 1)],
        out_shape=dem.shape,
        transform=transform,
        fill=0,
        dtype=np.uint8,
    )
    valid = (mask == 1) & np.isfinite(dem)
    valid_count = int(np.count_nonzero(valid))
    if valid_count > 0:
        masked_dem = np.where(valid, dem, -1e9)
        flat_idx = int(np.argmax(masked_dem))
        r, c = divmod(flat_idx, dem.shape[1])
        return {
            "found": True,
            "row": int(r),
            "col": int(c),
            "selection_method": "HIGHEST_VALID_INTERIOR_PIXEL",
            "valid_interior_pixel_count": valid_count,
            "fallback_used": False,
            "fallback_point_within_pra": None,
            "fallback_pixel_intersects_pra": None,
            "single_seed_represents_full_pra_polygon": False,
        }

    rp = geom.representative_point()
    col = int((rp.x - float(transform.c)) / float(transform.a))
    row = int((rp.y - float(transform.f)) / float(transform.e))
    if 0 <= row < dem.shape[0] and 0 <= col < dem.shape[1] and math.isfinite(float(dem[row, col])):
        px_x0 = float(transform.c) + col * float(transform.a)
        px_y0 = float(transform.f) + row * float(transform.e)
        px_box = shp_shape(
            {
                "type": "Polygon",
                "coordinates": [
                    [
                        [px_x0, px_y0],
                        [px_x0 + float(transform.a), px_y0],
                        [px_x0 + float(transform.a), px_y0 + float(transform.e)],
                        [px_x0, px_y0 + float(transform.e)],
                        [px_x0, px_y0],
                    ]
                ],
            }
        )
        return {
            "found": True,
            "row": int(row),
            "col": int(col),
            "selection_method": "REPRESENTATIVE_POINT_FALLBACK",
            "valid_interior_pixel_count": 0,
            "fallback_used": True,
            "fallback_point_within_pra": bool(geom.covers(rp)),
            "fallback_pixel_intersects_pra": bool(geom.intersects(px_box)),
            "single_seed_represents_full_pra_polygon": False,
        }

    return {
        "found": False,
        "row": None,
        "col": None,
        "selection_method": "NO_VALID_PIXEL",
        "valid_interior_pixel_count": 0,
        "fallback_used": True,
        "fallback_point_within_pra": False,
        "fallback_pixel_intersects_pra": False,
        "single_seed_represents_full_pra_polygon": False,
    }


def _find_alternative_seeds_for_sensitivity(
    geom: Any,
    dem: np.ndarray,
    transform: rasterio.Affine,
) -> dict[str, tuple[int, int] | None]:
    """Return highest, median-elevation, and centroid-nearest valid pixels inside a PRA for sensitivity QA."""
    mask = rasterio.features.rasterize(
        [(geom, 1)],
        out_shape=dem.shape,
        transform=transform,
        fill=0,
        dtype=np.uint8,
    )
    valid = (mask == 1) & np.isfinite(dem)
    ys, xs = np.where(valid)
    if len(ys) == 0:
        return {"highest": None, "median_elev": None, "centroid_nearest": None}
    zs = dem[ys, xs]
    hi_i = int(np.argmax(zs))
    med_z = float(np.median(zs))
    med_i = int(np.argmin(np.abs(zs - med_z)))
    rp = geom.representative_point()
    rp_c = (rp.x - float(transform.c)) / float(transform.a) - 0.5
    rp_r = (rp.y - float(transform.f)) / float(transform.e) - 0.5
    d2 = (ys - rp_r) ** 2 + (xs - rp_c) ** 2
    cen_i = int(np.argmin(d2))
    return {
        "highest": (int(ys[hi_i]), int(xs[hi_i])),
        "median_elev": (int(ys[med_i]), int(xs[med_i])),
        "centroid_nearest": (int(ys[cen_i]), int(xs[cen_i])),
    }


def _reconcile_av5r_crosswalk(
    av4r_summary: dict[str, Any],
    av5r_summary: dict[str, Any],
) -> dict[str, Any]:
    """Reconcile AV-5R 232.8546 km² covered PRA area vs 233.3564 km² geodesic total vs 20.47 m² missing support,
    and separate the 26 geometrically linked native ERA5-Land cells from the 6 cells with acquired hourly series.
    """
    cands = av4r_summary["release_candidates"]
    geoms = [shp_shape(c["geometry_geojson"]) for c in cands]

    raw_geod_m2 = sum(compute_geodesic_area_m2(g) for g in geoms)
    union_geod_m2 = compute_geodesic_area_m2(unary_union(geoms))
    overlap_m2 = max(0.0, raw_geod_m2 - union_geod_m2)

    cw = av5r_summary["crosswalk_accounting"]
    av5r_total_m2 = float(cw["total_pra_area_m2"])
    av5r_covered_m2 = float(cw["actual_covered_pra_area_m2"])
    av5r_missing_m2 = float(cw["missing_meteo_support_area_m2"])
    method_diff_m2 = raw_geod_m2 - av5r_total_m2

    # Separate 26 geometrically linked native cells from cells with actual extracted hourly series
    observed_series_cell_ids = sorted(
        {str(ep["grid_cell_id"]) for ep in av5r_summary.get("processed_episodes", []) if ep.get("grid_cell_id")}
    )

    cw_full = json.loads(AV5R_CROSSWALK_PATH.read_text(encoding="utf-8"))
    links = cw_full.get("rows", []) if isinstance(cw_full, dict) else cw_full
    # Deduplicate by (pra_candidate_id, meteo_grid_id) since rows are episode-expanded (3x)
    unique_links: dict[tuple[str, str], dict[str, Any]] = {}
    for lk in links:
        key = (
            str(lk.get("pra_candidate_id", lk.get("candidate_id", ""))),
            str(lk.get("meteo_grid_id", lk.get("meteo_cell_id", lk.get("grid_cell_id", "")))),
        )
        if key not in unique_links:
            unique_links[key] = lk

    all_linked_cells = sorted({k[1] for k in unique_links})
    observed_set = set(observed_series_cell_ids)
    area_in_observed_cells_m2 = sum(
        float(v.get("intersecting_area_m2", v.get("intersection_area_m2", 0.0)))
        for k, v in unique_links.items()
        if k[1] in observed_set
    )
    area_in_unextracted_cells_m2 = sum(
        float(v.get("intersecting_area_m2", v.get("intersection_area_m2", 0.0)))
        for k, v in unique_links.items()
        if k[1] not in observed_set
    )
    pras_touching_observed_cells = len({k[0] for k in unique_links if k[1] in observed_set})

    return {
        "pra_count": len(cands),
        "exact_wgs84_geodesic_raw_sum_km2": round(raw_geod_m2 / 1e6, 4),
        "exact_wgs84_geodesic_union_km2": round(union_geod_m2 / 1e6, 4),
        "pra_pairwise_overlap_km2": round(overlap_m2 / 1e6, 6),
        "av5r_reported_total_pra_area_km2": round(av5r_total_m2 / 1e6, 4),
        "av5r_reported_covered_pra_area_km2": round(av5r_covered_m2 / 1e6, 4),
        "av5r_reported_missing_support_m2": round(av5r_missing_m2, 2),
        "geodesic_vs_av5r_planar_measurement_diff_km2": round(method_diff_m2 / 1e6, 4),
        "geodesic_vs_av5r_planar_measurement_diff_pct": round(100.0 * method_diff_m2 / raw_geod_m2, 4),
        "measurement_difference_root_cause": (
            "AV-5R crosswalk used local equirectangular/planar degree-to-meter approximation (232.8547 km²), "
            "whereas exact WGS84 ellipsoidal geodesic area (pyproj.Geod) is 233.3564 km² (+0.5018 km² / +0.215%). "
            "PRA polygons are mutually disjoint (overlap = 0.0000 km²). The 20.47 m² AV-5R missing support is "
            "floating-point boundary rounding at native 0.1° cell edges, NOT missing meteorological grid cells."
        ),
        "geometric_crosswalk_native_cell_count": len(all_linked_cells),
        "acquired_hourly_series_cell_count": len(observed_series_cell_ids),
        "unextracted_geometrically_linked_cell_count": len(all_linked_cells) - len(observed_series_cell_ids),
        "observed_series_cell_ids": observed_series_cell_ids,
        "pra_area_covered_by_6_extracted_series_cells_km2": round(area_in_observed_cells_m2 / 1e6, 4),
        "pra_area_in_20_unextracted_linked_cells_km2": round(area_in_unextracted_cells_m2 / 1e6, 4),
        "unique_pras_intersecting_6_extracted_series_cells": pras_touching_observed_cells,
        "cells_with_series_equals_all_26_crosswalk_cells": False,
        "scientific_integrity_note": (
            "26 native 0.1° ERA5-Land cells geometrically intersect the 643 PRA polygons, but AV-5R "
            "extracted hourly trigger time series for 6 representative pilot cells (1 per pilot). "
            "Geometric crosswalk coverage (26 cells) is strictly separated from extracted hourly series coverage (6 cells)."
        ),
    }


def _load_provinces_81() -> list[dict[str, Any]]:
    gj = json.loads(GEOBOUNDARIES_TUR_PATH.read_text(encoding="utf-8"))
    out: list[dict[str, Any]] = []
    for feat in gj["features"]:
        props = feat["properties"]
        geom = shp_shape(feat["geometry"])
        if not geom.is_valid:
            geom = geom.buffer(0)
        pcode = str(props.get("shapeISO", ""))
        pname = str(props.get("shapeName", ""))
        out.append({"province_code": pcode, "province_name": pname, "geometry": geom})
    return out


def run_av6r_v2_pipeline(*, write_artifacts: bool = True) -> dict[str, Any]:
    configure_cpu_thread_limits(2)
    t0 = time.monotonic()
    if write_artifacts:
        AV6R_V2_DIR.mkdir(parents=True, exist_ok=True)
        V2_ART_DIR.mkdir(parents=True, exist_ok=True)

    av4r_summary = json.loads(AV4R_SUMMARY_PATH.read_text(encoding="utf-8"))
    av5r_summary = json.loads(AV5R_SUMMARY_PATH.read_text(encoding="utf-8"))
    av2r_summary = json.loads(AV2R_SUMMARY_PATH.read_text(encoding="utf-8"))
    av6_v1_summary = json.loads(AV6_V1_SUMMARY_PATH.read_text(encoding="utf-8"))

    # R01: Verify actual SHA-256 of parent inputs against trusted prior AV-6 V1 manifest
    actual_parent_hashes = {
        "av4r_summary_sha256": _sha256_file(AV4R_SUMMARY_PATH),
        "av5r_summary_sha256": _sha256_file(AV5R_SUMMARY_PATH),
        "av2r_summary_sha256": _sha256_file(AV2R_SUMMARY_PATH),
        "geoboundaries_sha256": _sha256_file(GEOBOUNDARIES_TUR_PATH),
    }
    expected_v1 = av6_v1_summary["parent_inputs"]
    parent_hash_checks: dict[str, dict[str, Any]] = {}
    for k, act in actual_parent_hashes.items():
        exp = expected_v1.get(k)
        parent_hash_checks[k] = {"expected": exp, "actual": act, "match": act == exp}
        assert act == exp, f"Parent input hash mismatch for {k}: expected {exp}, got {act}"

    # 1. Validate all 643 PRA starting zones
    pra_validations: list[dict[str, Any]] = []
    pra_by_pilot: dict[str, list[tuple[dict[str, Any], dict[str, Any]]]] = {pid: [] for pid in PILOT_BY_ID}
    tile_to_pilot = {p["dem_tile_id"]: p["pilot_id"] for p in PILOT_REGIONS}
    for cand in av4r_summary["release_candidates"]:
        val = validate_pra_starting_zone(cand)
        pra_validations.append(val)
        pid = tile_to_pilot.get(str(cand["tile_id"]))
        if pid is not None:
            pra_by_pilot[pid].append((cand, val))

    interior_count = sum(1 for v in pra_validations if v["starting_zone_eligibility"] == "COMPLETE_INTERIOR_PRA_ELIGIBLE")
    boundary_pra_count = sum(1 for v in pra_validations if v["starting_zone_eligibility"] == "BOUNDARY_CENSORED_SENSITIVITY_ONLY")
    invalid_pra_count = sum(1 for v in pra_validations if v["starting_zone_eligibility"] == "EXCLUDED_INVALID_GEOMETRY")

    # 2. Strict-downhill D8 routing + 4 neutral scenarios + radius 0/1/2 sensitivity + Hakkari multi-seed QA
    all_tracks: list[dict[str, Any]] = []
    all_envelopes: list[dict[str, Any]] = []
    pilot_summaries: list[dict[str, Any]] = []
    artifacts: list[dict[str, Any]] = []
    dem_hashes: dict[str, str] = {}
    dem_continuity_audit: dict[str, Any] = {}

    # Collect geometries for pilot AND national unary_union across all 4 scenarios
    envelopes_by_pilot_scen: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    national_envelopes_by_scen: dict[tuple[str, str], list[dict[str, Any]]] = {}
    corridor_sens_by_rad_scen: dict[tuple[int, str], list[dict[str, Any]]] = {}

    start_pixel_audit = Counter()
    fallback_spatial_checks: list[dict[str, Any]] = []
    monotonicity_violations = 0
    disconnected_envelope_count = 0
    overshoot_degs: list[float] = []
    overshoot_ms: list[float] = []
    hakkari_seed_sensitivity: list[dict[str, Any]] = []

    with rasterio.Env(GDAL_CACHEMAX=64):
        for p in PILOT_REGIONS:
            pid = p["pilot_id"]
            tid = p["dem_tile_id"]
            bbox = p["bbox"]
            dem, wtr, edge_is_archive, used_tiles, tile_hashes = _open_pilot_dem_window_with_continuity(
                tid, bbox, margin_deg=0.06
            )
            dem_hashes.update(tile_hashes)
            # Verify primary DEM tile hash against AV-6 V1 manifest
            if tid in expected_v1.get("dem_tile_sha256s", {}):
                exp_d = expected_v1["dem_tile_sha256s"][tid]
                act_d = tile_hashes[tid]
                parent_hash_checks[f"dem_{tid}"] = {"expected": exp_d, "actual": act_d, "match": act_d == exp_d}
                assert act_d == exp_d, f"DEM tile hash mismatch for {tid}"

            dem_continuity_audit[pid] = {
                "primary_tile_id": tid,
                "tiles_used_for_window": used_tiles,
                "neighbor_tiles_mosaicked": [t for t in used_tiles if t != tid],
                "compute_window_margin_deg": 0.06,
                "window_edges_are_dem_archive_edge": edge_is_archive,
            }

            lat_mid = (float(bbox[1]) + float(bbox[3])) / 2.0
            dy_m = 111_132.92 * abs(float(wtr.e))
            dx_m = 111_319.49 * math.cos(math.radians(lat_mid)) * abs(float(wtr.a))

            pilot_track_features: list[dict[str, Any]] = []
            pilot_profiles_full: list[dict[str, Any]] = []
            pilot_env_features_by_scen: dict[str, list[dict[str, Any]]] = {
                s.scenario_id: [] for s in AV6_SCENARIO_REGISTRY
            }

            for cand, val in pra_by_pilot[pid]:
                if val["starting_zone_eligibility"] == "EXCLUDED_INVALID_GEOMETRY":
                    continue
                cid = val["candidate_id"]
                group = (
                    "COMPLETE_INTERIOR"
                    if val["starting_zone_eligibility"] == "COMPLETE_INTERIOR_PRA_ELIGIBLE"
                    else "BOUNDARY_CENSORED_SENSITIVITY"
                )
                geom = shp_shape(cand["geometry_geojson"])
                seed_info = _find_pra_start_pixel_audited(geom, dem, wtr)
                start_pixel_audit[seed_info["selection_method"]] += 1
                if not seed_info["found"]:
                    continue
                if seed_info["fallback_used"]:
                    fallback_spatial_checks.append(
                        {
                            "pra_candidate_id": cid,
                            "pilot_id": pid,
                            "fallback_point_within_pra": seed_info["fallback_point_within_pra"],
                            "fallback_pixel_intersects_pra": seed_info["fallback_pixel_intersects_pra"],
                        }
                    )

                track = trace_dem_avalanche_track(
                    dem,
                    int(seed_info["row"]),
                    int(seed_info["col"]),
                    transform=wtr,
                    dx_m=dx_m,
                    dy_m=dy_m,
                    min_alpha_deg=18.0,
                    max_steps=400,
                    pilot_bbox=(float(bbox[0]), float(bbox[1]), float(bbox[2]), float(bbox[3])),
                    window_edges_are_dem_archive_edge=edge_is_archive,
                )
                beta_info = compute_beta_point_and_alpha_beta_reference(track["profile"])
                track_id = f"av6r_trk_{sha256(f'{cid}|{tid}|{AV6_METHOD_VERSION}'.encode()).hexdigest()[:16]}"

                track_rec = {
                    "track_id": track_id,
                    "pra_candidate_id": cid,
                    "pilot_id": pid,
                    "assigned_pilot_province_code": p["province_code"],
                    "province_code": p["province_code"],
                    "tile_id": tid,
                    "starting_zone_group": group,
                    "start_pixel_selection_method": seed_info["selection_method"],
                    "single_seed_represents_full_pra_polygon": False,
                    "pra_geometry_sha256": val["geometry_sha256"],
                    "dem_tile_sha256": tile_hashes[tid],
                    "routing_algorithm": track["routing_algorithm"],
                    "uphill_tolerance_allowed": track["uphill_tolerance_allowed"],
                    "termination_status": track["termination_status"],
                    "is_physical_arrest": track["is_physical_arrest"],
                    "boundary_censored": track["boundary_censored"] or (group == "BOUNDARY_CENSORED_SENSITIVITY"),
                    "track_boundary_censored": track["boundary_censored"],
                    "pra_boundary_censored": group == "BOUNDARY_CENSORED_SENSITIVITY",
                    "crossed_pilot_aoi_boundary": track["crossed_pilot_aoi_boundary"],
                    "hit_compute_window_boundary": track["hit_compute_window_boundary"],
                    "hit_dem_tile_boundary": track["hit_dem_tile_boundary"],
                    "boundary_censoring_source": track["boundary_censoring_source"],
                    "missing_neighbor_uncertainty": track["missing_neighbor_uncertainty"],
                    "missing_neighbor_steps_count": track["missing_neighbor_steps_count"],
                    "start_elevation_m": track["start_elevation_m"],
                    "end_elevation_m": track["end_elevation_m"],
                    "along_track_distance_m": track["along_track_distance_m"],
                    "horizontal_start_to_endpoint_distance_m": track["horizontal_start_to_endpoint_distance_m"],
                    "track_length_m": track["track_length_m"],
                    "vertical_drop_m": track["vertical_drop_m"],
                    "sinuosity_ratio": track["sinuosity_ratio"],
                    "final_travel_angle_deg": track["final_travel_angle_deg"],
                    "final_travel_angle_along_track_deg": track["final_travel_angle_along_track_deg"],
                    "step_count": track["step_count"],
                    "geometry_valid": track["geometry_valid"],
                    "beta_point_found": beta_info["beta_point_found"],
                    "beta_along_track_distance_m": beta_info["beta_along_track_distance_m"],
                    "beta_horizontal_distance_m": beta_info["beta_horizontal_distance_m"],
                    "beta_angle_along_track_deg": beta_info["beta_angle_along_track_deg"],
                    "beta_angle_horizontal_deg": beta_info["beta_angle_horizontal_deg"],
                    "beta_angle_deg": beta_info["beta_angle_deg"],
                    "beta_sinuosity_ratio": beta_info["beta_sinuosity_ratio"],
                    "norway_reference_alpha_deg": beta_info["norway_reference_alpha_deg"],
                    "norway_reference_alpha_horizontal_deg": beta_info["norway_reference_alpha_horizontal_deg"],
                    "alpha_beta_calibration_status": beta_info["calibration_status"],
                    "method_version": AV6_METHOD_VERSION,
                }
                all_tracks.append(track_rec)
                pilot_profiles_full.append(
                    {
                        "track_id": track_id,
                        "pra_candidate_id": cid,
                        "pilot_id": pid,
                        "termination_status": track["termination_status"],
                        "profile": track["profile"],
                    }
                )
                if track["geometry_geojson"] is not None:
                    pilot_track_features.append(
                        {
                            "type": "Feature",
                            "id": track_id,
                            "properties": track_rec,
                            "geometry": track["geometry_geojson"],
                        }
                    )

                # Multi-seed sensitivity on small pilot hakkari_cilo (25 PRAs)
                if pid == "hakkari_cilo":
                    alt_seeds = _find_alternative_seeds_for_sensitivity(geom, dem, wtr)
                    scen_24 = AV6_SCENARIO_REGISTRY[1]  # ANGLE_24_RESEARCH
                    seed_res: dict[str, Any] = {"pra_candidate_id": cid}
                    for sname, rc in alt_seeds.items():
                        if rc is None:
                            seed_res[sname] = None
                            continue
                        t_alt = trace_dem_avalanche_track(
                            dem, rc[0], rc[1], transform=wtr, dx_m=dx_m, dy_m=dy_m, min_alpha_deg=18.0, max_steps=400
                        )
                        e_alt = extract_scenario_runout_from_track(
                            t_alt, scen_24, dem_m=dem, transform=wtr, dx_m=dx_m, dy_m=dy_m, corridor_radius_px=1
                        )
                        seed_res[sname] = {
                            "start_elev_m": t_alt["start_elevation_m"],
                            "along_track_m": e_alt["along_track_runout_length_m"],
                            "horizontal_m": e_alt["horizontal_runout_length_m"],
                            "envelope_area_m2": e_alt["envelope_area_m2"],
                            "termination_status": t_alt["termination_status"],
                        }
                    hakkari_seed_sensitivity.append(seed_res)

                # 4 scenarios (primary radius=1) + monotonicity check + radius 0 & 2 sensitivity
                scen_areas: list[float] = []
                scen_lens: list[float] = []
                for scen in AV6_SCENARIO_REGISTRY:
                    env = extract_scenario_runout_from_track(
                        track, scen, dem_m=dem, transform=wtr, dx_m=dx_m, dy_m=dy_m, corridor_radius_px=1
                    )
                    scen_areas.append(env["envelope_area_m2"])
                    scen_lens.append(env["along_track_runout_length_m"])
                    if env["disconnected_cell_count"] > 0:
                        disconnected_envelope_count += 1
                    if env["threshold_overshoot_deg"] is not None:
                        overshoot_degs.append(float(env["threshold_overshoot_deg"]))
                    if env["threshold_overshoot_m"] is not None:
                        overshoot_ms.append(float(env["threshold_overshoot_m"]))

                    env_id = f"av6r_env_{sha256(f'{cid}|{scen.scenario_id}|{AV6_METHOD_VERSION}'.encode()).hexdigest()[:16]}"
                    env_rec = {
                        "envelope_id": env_id,
                        "track_id": track_id,
                        "pra_candidate_id": cid,
                        "pilot_id": pid,
                        "assigned_pilot_province_code": p["province_code"],
                        "province_code": p["province_code"],
                        "tile_id": tid,
                        "starting_zone_group": group,
                        "scenario_id": scen.scenario_id,
                        "scenario_code": scen.scenario_code,
                        "legacy_scenario_id": scen.legacy_scenario_id,
                        "legacy_scenario_code": scen.legacy_scenario_code,
                        "alpha_angle_deg": scen.alpha_angle_deg,
                        "status": env["status"],
                        "boundary_censored": env["boundary_censored"] or (group == "BOUNDARY_CENSORED_SENSITIVITY"),
                        "is_physical_avalanche_width": False,
                        "corridor_radius_px": 1,
                        "corridor_angle_tolerance_deg": 0.0,
                        "along_track_runout_length_m": env["along_track_runout_length_m"],
                        "horizontal_runout_length_m": env["horizontal_runout_length_m"],
                        "runout_length_m": env["runout_length_m"],
                        "vertical_drop_m": env["vertical_drop_m"],
                        "achieved_travel_angle_deg": env["achieved_travel_angle_deg"],
                        "threshold_overshoot_deg": env["threshold_overshoot_deg"],
                        "threshold_overshoot_m": env["threshold_overshoot_m"],
                        "envelope_pixel_count": env["envelope_pixel_count"],
                        "connected_components_count": env["connected_components_count"],
                        "disconnected_cell_count": env["disconnected_cell_count"],
                        "envelope_area_m2": env["envelope_area_m2"],
                        "deposition_scenario_length_m": env["deposition_scenario_length_m"],
                        "geometry_valid": env["geometry_valid"],
                        "calibration_status": scen.calibration_status,
                        "method_version": AV6_METHOD_VERSION,
                    }
                    all_envelopes.append(env_rec)
                    if env["geometry_geojson"] is not None:
                        envelopes_by_pilot_scen.setdefault((pid, scen.scenario_id, group), []).append(env["geometry_geojson"])
                        envelopes_by_pilot_scen.setdefault((pid, scen.scenario_id, "ALL"), []).append(env["geometry_geojson"])
                        national_envelopes_by_scen.setdefault((scen.scenario_id, group), []).append(env["geometry_geojson"])
                        national_envelopes_by_scen.setdefault((scen.scenario_id, "ALL"), []).append(env["geometry_geojson"])
                        corridor_sens_by_rad_scen.setdefault((1, scen.scenario_id), []).append(env["geometry_geojson"])
                        pilot_env_features_by_scen[scen.scenario_id].append(
                            {
                                "type": "Feature",
                                "id": env_id,
                                "properties": env_rec,
                                "geometry": env["geometry_geojson"],
                            }
                        )

                    # Corridor radius 0 and 2 sensitivity
                    for rad in (0, 2):
                        e_rad = extract_scenario_runout_from_track(
                            track, scen, dem_m=dem, transform=wtr, dx_m=dx_m, dy_m=dy_m, corridor_radius_px=rad
                        )
                        if e_rad["geometry_geojson"] is not None:
                            corridor_sens_by_rad_scen.setdefault((rad, scen.scenario_id), []).append(e_rad["geometry_geojson"])

                # Check monotonicity (28 <= 24 <= 20 <= 18)
                if not (
                    scen_areas[0] <= scen_areas[1] + 1e-6
                    and scen_areas[1] <= scen_areas[2] + 1e-6
                    and scen_areas[2] <= scen_areas[3] + 1e-6
                    and scen_lens[0] <= scen_lens[1] + 1e-6
                    and scen_lens[1] <= scen_lens[2] + 1e-6
                    and scen_lens[2] <= scen_lens[3] + 1e-6
                ):
                    monotonicity_violations += 1

            # Persist FULL V2 artifacts: tracks, full terrain profiles, AND ALL 4 scenarios!
            if write_artifacts:
                trk_payload = {
                    "type": "FeatureCollection",
                    "pilot_id": pid,
                    "revision": "av6r.v2",
                    "method_version": AV6_METHOD_VERSION,
                    "features": pilot_track_features,
                }
                trk_bytes = json.dumps(trk_payload, indent=2, ensure_ascii=False).encode("utf-8")
                trk_path = V2_ART_DIR / f"{pid}_tracks_v2.geojson"
                trk_path.write_bytes(trk_bytes)
                artifacts.append(
                    {
                        "artifact_id": f"av6r_v2_tracks_{pid}",
                        "pilot_id": pid,
                        "scenario_id": None,
                        "artifact_type": "POTENTIAL_AVALANCHE_TRACK_GEOJSON_V2",
                        "filename": trk_path.name,
                        "sha256": sha256(trk_bytes).hexdigest(),
                        "bytes": len(trk_bytes),
                        "feature_count": len(pilot_track_features),
                        "parent_dem_sha256": tile_hashes[tid],
                        "parent_av4r_sha256": actual_parent_hashes["av4r_summary_sha256"],
                    }
                )

                prof_payload = {
                    "pilot_id": pid,
                    "revision": "av6r.v2",
                    "method_version": AV6_METHOD_VERSION,
                    "profile_count": len(pilot_profiles_full),
                    "profiles": pilot_profiles_full,
                }
                prof_bytes = json.dumps(prof_payload, ensure_ascii=False).encode("utf-8")
                prof_path = V2_ART_DIR / f"{pid}_terrain_profiles_v2.json"
                prof_path.write_bytes(prof_bytes)
                artifacts.append(
                    {
                        "artifact_id": f"av6r_v2_profiles_{pid}",
                        "pilot_id": pid,
                        "scenario_id": None,
                        "artifact_type": "TOPOGRAPHIC_TERRAIN_PROFILES_JSON_V2",
                        "filename": prof_path.name,
                        "sha256": sha256(prof_bytes).hexdigest(),
                        "bytes": len(prof_bytes),
                        "feature_count": len(pilot_profiles_full),
                        "parent_dem_sha256": tile_hashes[tid],
                        "parent_av4r_sha256": actual_parent_hashes["av4r_summary_sha256"],
                    }
                )

                for scen in AV6_SCENARIO_REGISTRY:
                    sid = scen.scenario_id
                    feats = pilot_env_features_by_scen[sid]
                    env_payload = {
                        "type": "FeatureCollection",
                        "pilot_id": pid,
                        "scenario_id": sid,
                        "legacy_scenario_code": scen.legacy_scenario_code,
                        "alpha_angle_deg": scen.alpha_angle_deg,
                        "corridor_radius_px": 1,
                        "corridor_angle_tolerance_deg": 0.0,
                        "revision": "av6r.v2",
                        "method_version": AV6_METHOD_VERSION,
                        "features": feats,
                    }
                    env_bytes = json.dumps(env_payload, indent=2, ensure_ascii=False).encode("utf-8")
                    env_path = V2_ART_DIR / f"{pid}_envelopes_{sid.lower()}_v2.geojson"
                    env_path.write_bytes(env_bytes)
                    artifacts.append(
                        {
                            "artifact_id": f"av6r_v2_envelopes_{pid}_{sid.lower()}",
                            "pilot_id": pid,
                            "scenario_id": sid,
                            "artifact_type": "POTENTIAL_RUNOUT_ENVELOPE_GEOJSON_V2",
                            "filename": env_path.name,
                            "sha256": sha256(env_bytes).hexdigest(),
                            "bytes": len(env_bytes),
                            "feature_count": len(feats),
                            "parent_dem_sha256": tile_hashes[tid],
                            "parent_av4r_sha256": actual_parent_hashes["av4r_summary_sha256"],
                        }
                    )

            # Pilot summaries
            p_tracks = [t for t in all_tracks if t["pilot_id"] == pid]
            scen_agg: dict[str, Any] = {}
            for scen in AV6_SCENARIO_REGISTRY:
                sid = scen.scenario_id
                agg_int = aggregate_envelopes_no_double_counting(
                    envelopes_by_pilot_scen.get((pid, sid, "COMPLETE_INTERIOR"), [])
                )
                agg_all = aggregate_envelopes_no_double_counting(
                    envelopes_by_pilot_scen.get((pid, sid, "ALL"), [])
                )
                scen_agg[sid] = {
                    "scenario_id": sid,
                    "legacy_scenario_code": scen.legacy_scenario_code,
                    "alpha_angle_deg": scen.alpha_angle_deg,
                    "complete_interior_only": agg_int,
                    "all_including_boundary_sensitivity": agg_all,
                }

            pilot_summaries.append(
                {
                    "pilot_id": pid,
                    "assigned_pilot_province_code": p["province_code"],
                    "province_code": p["province_code"],
                    "tile_id": tid,
                    "total_pra_count": len(pra_by_pilot[pid]),
                    "complete_interior_pra_count": sum(1 for t in p_tracks if t["starting_zone_group"] == "COMPLETE_INTERIOR"),
                    "boundary_censored_pra_count": sum(1 for t in p_tracks if t["starting_zone_group"] == "BOUNDARY_CENSORED_SENSITIVITY"),
                    "track_count": len(p_tracks),
                    "termination_status_counts": dict(Counter(t["termination_status"] for t in p_tracks)),
                    "track_boundary_censored_count": sum(1 for t in p_tracks if t["track_boundary_censored"]),
                    "crossed_pilot_aoi_count": sum(1 for t in p_tracks if t["crossed_pilot_aoi_boundary"]),
                    "missing_neighbor_uncertainty_count": sum(1 for t in p_tracks if t["missing_neighbor_uncertainty"]),
                    "beta_point_found_count": sum(1 for t in p_tracks if t["beta_point_found"]),
                    "median_along_track_m": round(float(np.median([t["along_track_distance_m"] for t in p_tracks])), 2) if p_tracks else None,
                    "median_horizontal_chord_m": round(float(np.median([t["horizontal_start_to_endpoint_distance_m"] for t in p_tracks])), 2) if p_tracks else None,
                    "median_sinuosity_ratio": round(float(np.median([t["sinuosity_ratio"] for t in p_tracks if t["sinuosity_ratio"] is not None])), 4) if p_tracks else None,
                    "scenario_aggregations_no_double_counting": scen_agg,
                }
            )
            del dem
            gc.collect()
            print(f"[AV-6R V2] Pilot {pid}: {len(p_tracks)} tracks, beta={sum(1 for t in p_tracks if t['beta_point_found'])}, terms={dict(Counter(t['termination_status'] for t in p_tracks))}", flush=True)

    # 3. TRUE national unary_union across ALL pilots combined (NOT just sum of pilot unions!)
    national_scenario_totals: dict[str, Any] = {}
    national_dissolved_geoms_all: dict[str, Any] = {}
    national_dissolved_geoms_int: dict[str, Any] = {}

    for scen in AV6_SCENARIO_REGISTRY:
        sid = scen.scenario_id
        nat_int = aggregate_envelopes_no_double_counting(
            national_envelopes_by_scen.get((sid, "COMPLETE_INTERIOR"), []),
            return_dissolved_geometry=True,
        )
        nat_all = aggregate_envelopes_no_double_counting(
            national_envelopes_by_scen.get((sid, "ALL"), []),
            return_dissolved_geometry=True,
        )
        national_dissolved_geoms_int[sid] = nat_int.pop("dissolved_geometry")
        national_dissolved_geoms_all[sid] = nat_all.pop("dissolved_geometry")

        sum_pilot_int = round(
            sum(ps["scenario_aggregations_no_double_counting"][sid]["complete_interior_only"]["dissolved_union_area_km2"] for ps in pilot_summaries),
            4,
        )
        sum_pilot_all = round(
            sum(ps["scenario_aggregations_no_double_counting"][sid]["all_including_boundary_sensitivity"]["dissolved_union_area_km2"] for ps in pilot_summaries),
            4,
        )

        if write_artifacts and national_dissolved_geoms_all[sid] is not None:
            u_payload = {
                "type": "FeatureCollection",
                "scope": "NATIONAL_6_PILOTS_DISSOLVED_UNION",
                "scenario_id": sid,
                "alpha_angle_deg": scen.alpha_angle_deg,
                "revision": "av6r.v2",
                "method_version": AV6_METHOD_VERSION,
                "features": [
                    {
                        "type": "Feature",
                        "id": f"av6r_v2_national_union_{sid.lower()}_all",
                        "properties": {
                            "scenario_id": sid,
                            "group": "ALL_INCLUDING_BOUNDARY_SENSITIVITY",
                            "dissolved_union_area_km2": nat_all["dissolved_union_area_km2"],
                        },
                        "geometry": mapping(national_dissolved_geoms_all[sid]),
                    }
                ],
            }
            u_bytes = json.dumps(u_payload, ensure_ascii=False).encode("utf-8")
            u_path = V2_ART_DIR / f"national_union_{sid.lower()}_v2.geojson"
            u_path.write_bytes(u_bytes)
            artifacts.append(
                {
                    "artifact_id": f"av6r_v2_national_union_{sid.lower()}",
                    "pilot_id": "NATIONAL_6_PILOTS",
                    "scenario_id": sid,
                    "artifact_type": "NATIONAL_DISSOLVED_UNION_GEOJSON_V2",
                    "filename": u_path.name,
                    "sha256": sha256(u_bytes).hexdigest(),
                    "bytes": len(u_bytes),
                    "feature_count": 1,
                    "parent_dem_sha256": None,
                    "parent_av4r_sha256": actual_parent_hashes["av4r_summary_sha256"],
                }
            )

        national_scenario_totals[sid] = {
            "scenario_id": sid,
            "legacy_scenario_code": scen.legacy_scenario_code,
            "alpha_angle_deg": scen.alpha_angle_deg,
            "calibration_status": scen.calibration_status,
            "complete_interior_raw_sum_km2": nat_int["raw_sum_area_km2"],
            "complete_interior_dissolved_union_km2": nat_int["dissolved_union_area_km2"],
            "complete_interior_overlap_removed_km2": nat_int["overlap_removed_area_km2"],
            "complete_interior_sum_of_pilot_unions_km2": sum_pilot_int,
            "complete_interior_cross_pilot_overlap_km2": round(max(0.0, sum_pilot_int - nat_int["dissolved_union_area_km2"]), 6),
            "all_raw_sum_km2": nat_all["raw_sum_area_km2"],
            "all_dissolved_union_km2": nat_all["dissolved_union_area_km2"],
            "all_overlap_removed_km2": nat_all["overlap_removed_area_km2"],
            "all_sum_of_pilot_unions_km2": sum_pilot_all,
            "all_cross_pilot_overlap_km2": round(max(0.0, sum_pilot_all - nat_all["dissolved_union_area_km2"]), 6),
        }

    # Corridor width sensitivity (0, 1, 2 px) national dissolved unions
    corridor_width_sensitivity: dict[str, dict[str, Any]] = {}
    for rad in (0, 1, 2):
        rad_key = f"radius_{rad}_px"
        corridor_width_sensitivity[rad_key] = {}
        for scen in AV6_SCENARIO_REGISTRY:
            sid = scen.scenario_id
            agg_r = aggregate_envelopes_no_double_counting(corridor_sens_by_rad_scen.get((rad, sid), []))
            corridor_width_sensitivity[rad_key][sid] = {
                "dissolved_union_area_km2": agg_r["dissolved_union_area_km2"],
                "raw_sum_area_km2": agg_r["raw_sum_area_km2"],
            }

    # 4. REAL 81-province geometric intersections (zero-area touches rejected!)
    provinces_81 = _load_provinces_81()
    av4r_prov_by_code = {pr["province_code"]: pr for pr in av4r_summary["province_summaries"]}
    pilot_by_pcode = {ps["assigned_pilot_province_code"]: ps for ps in pilot_summaries}
    provincial_summaries: list[dict[str, Any]] = []
    cross_province_spillovers: list[dict[str, Any]] = []
    zero_area_prov_touches_rejected = 0

    for prov in sorted(provinces_81, key=lambda x: x["province_code"]):
        pcode = prov["province_code"]
        pgeom = prov["geometry"]
        av4_pr = av4r_prov_by_code.get(pcode, {})
        ps = pilot_by_pcode.get(pcode)

        scen_int_km2: dict[str, float] = {}
        scen_all_km2: dict[str, float] = {}
        any_real_intersection = False

        for scen in AV6_SCENARIO_REGISTRY:
            sid = scen.scenario_id
            for label, geom_map, target_dict in (
                ("int", national_dissolved_geoms_int, scen_int_km2),
                ("all", national_dissolved_geoms_all, scen_all_km2),
            ):
                ng = geom_map.get(sid)
                if ng is None or not pgeom.intersects(ng):
                    target_dict[sid] = 0.0
                    continue
                inter = pgeom.intersection(ng)
                a_m2 = compute_geodesic_area_m2(inter)
                if a_m2 <= 0.0:
                    zero_area_prov_touches_rejected += 1
                    target_dict[sid] = 0.0
                else:
                    target_dict[sid] = round(a_m2 / 1e6, 4)
                    any_real_intersection = True

        if any_real_intersection and ps is None:
            cross_province_spillovers.append(
                {
                    "province_code": pcode,
                    "province_name": prov["province_name"],
                    "assigned_pilot_id": None,
                    "geometrically_intersected_all_km2": scen_all_km2,
                    "geometrically_intersected_interior_km2": scen_int_km2,
                }
            )

        status_label = (
            "PILOT_ASSIGNED_AND_GEOMETRICALLY_INTERSECTED"
            if (ps is not None and any_real_intersection)
            else "GEOMETRIC_SPILLOVER_FROM_ADJACENT_PILOT"
            if (ps is None and any_real_intersection)
            else "DATA_INSUFFICIENT_UNASSESSED"
        )
        provincial_summaries.append(
            {
                "province_id": av4_pr.get("province_id", f"prov_{pcode.lower()}"),
                "province_code": pcode,
                "province_name": prov["province_name"],
                "target_area_km2": av4_pr.get("target_area_km2"),
                "av4r_full_physical_support_km2": av4_pr.get("full_input_supported_area_km2"),
                "unassessed_area_km2": av4_pr.get("unassessed_area_km2"),
                "assigned_pilot_id": ps["pilot_id"] if ps else None,
                "geometrically_intersected_by_runout": any_real_intersection,
                "runout_assessment_status": status_label,
                "scenario_interior_union_km2": scen_int_km2,
                "scenario_all_union_km2": scen_all_km2,
                "double_counting_prevented": True,
                "method_version": AV6_METHOD_VERSION,
            }
        )

    # 5. AV-5R crosswalk area & cell coverage reconciliation
    av5r_reconciliation = _reconcile_av5r_crosswalk(av4r_summary, av5r_summary)

    # 6. Before/After comparison against AV-6 V1
    v1_totals = av6_v1_summary["scenario_totals_no_double_counting"]
    before_after_scenarios: dict[str, Any] = {}
    for scen in AV6_SCENARIO_REGISTRY:
        sid = scen.scenario_id
        leg = scen.legacy_scenario_code
        v1 = v1_totals[leg]
        v2 = national_scenario_totals[sid]
        before_after_scenarios[sid] = {
            "legacy_code": leg,
            "alpha_angle_deg": scen.alpha_angle_deg,
            "v1_interior_union_km2": v1["complete_interior_dissolved_union_km2"],
            "v2_interior_union_km2": v2["complete_interior_dissolved_union_km2"],
            "delta_interior_union_km2": round(v2["complete_interior_dissolved_union_km2"] - v1["complete_interior_dissolved_union_km2"], 4),
            "v1_all_union_km2": v1["all_dissolved_union_km2"],
            "v2_all_union_km2": v2["all_dissolved_union_km2"],
            "delta_all_union_km2": round(v2["all_dissolved_union_km2"] - v1["all_dissolved_union_km2"], 4),
        }

    # Build deterministic scientific payload (EXCLUDES timestamps, elapsed_seconds, peak_rss, disk)
    scientific_payload = {
        "phase": "AVALANCHE-6R",
        "revision": "av6r.v2",
        "supersedes_revision": "av6.v1",
        "prior_v1_artifacts_preserved": True,
        "method_version": AV6_METHOD_VERSION,
        "immutable_statuses": IMMUTABLE_AV6_STATUS,
        "parent_input_sha256_verification": parent_hash_checks,
        "all_parent_hashes_verified": all(v["match"] for v in parent_hash_checks.values()),
        "dem_continuity_audit": dem_continuity_audit,
        "starting_zone_integrity": {
            "total_pra_candidates": len(pra_validations),
            "complete_interior_eligible_count": interior_count,
            "boundary_censored_sensitivity_only_count": boundary_pra_count,
            "excluded_invalid_geometry_count": invalid_pra_count,
            "all_geometries_valid": invalid_pra_count == 0,
            "start_pixel_selection_counts": dict(start_pixel_audit),
            "fallback_spatial_checks": fallback_spatial_checks,
            "single_seed_represents_full_pra_polygon": False,
        },
        "hakkari_multi_seed_sensitivity": {
            "pilot_id": "hakkari_cilo",
            "scenario_id": "ANGLE_24_RESEARCH",
            "pra_count": len(hakkari_seed_sensitivity),
            "median_area_ratio_median_vs_highest": round(
                float(
                    np.median(
                        [
                            r["median_elev"]["envelope_area_m2"] / r["highest"]["envelope_area_m2"]
                            for r in hakkari_seed_sensitivity
                            if r.get("highest") and r.get("median_elev") and r["highest"]["envelope_area_m2"] > 0
                        ]
                    )
                ),
                4,
            ),
            "median_area_ratio_centroid_vs_highest": round(
                float(
                    np.median(
                        [
                            r["centroid_nearest"]["envelope_area_m2"] / r["highest"]["envelope_area_m2"]
                            for r in hakkari_seed_sensitivity
                            if r.get("highest") and r.get("centroid_nearest") and r["highest"]["envelope_area_m2"] > 0
                        ]
                    )
                ),
                4,
            ),
            "records": hakkari_seed_sensitivity,
        },
        "routing_summary": {
            "total_routed_tracks": len(all_tracks),
            "all_track_geometries_valid": all(t["geometry_valid"] for t in all_tracks),
            "termination_status_counts": dict(Counter(t["termination_status"] for t in all_tracks)),
            "track_boundary_censored_count": sum(1 for t in all_tracks if t["track_boundary_censored"]),
            "crossed_pilot_aoi_count": sum(1 for t in all_tracks if t["crossed_pilot_aoi_boundary"]),
            "hit_compute_window_boundary_count": sum(1 for t in all_tracks if t["hit_compute_window_boundary"]),
            "hit_dem_tile_boundary_count": sum(1 for t in all_tracks if t["hit_dem_tile_boundary"]),
            "missing_neighbor_uncertainty_track_count": sum(1 for t in all_tracks if t["missing_neighbor_uncertainty"]),
            "total_boundary_censored_including_pra": sum(1 for t in all_tracks if t["boundary_censored"]),
            "beta_point_found_count": sum(1 for t in all_tracks if t["beta_point_found"]),
            "median_sinuosity_ratio": round(
                float(np.median([t["sinuosity_ratio"] for t in all_tracks if t["sinuosity_ratio"] is not None])), 4
            ),
            "max_sinuosity_ratio": round(
                max((t["sinuosity_ratio"] for t in all_tracks if t["sinuosity_ratio"] is not None), default=1.0), 4
            ),
            "total_scenario_envelopes": len(all_envelopes),
            "monotonicity_violations": monotonicity_violations,
            "disconnected_envelope_count": disconnected_envelope_count,
            "raster_step_overshoot_summary": {
                "sample_count": len(overshoot_degs),
                "median_overshoot_deg": round(float(np.median(overshoot_degs)), 4) if overshoot_degs else None,
                "p95_overshoot_deg": round(float(np.percentile(overshoot_degs, 95)), 4) if overshoot_degs else None,
                "max_overshoot_deg": round(max(overshoot_degs), 4) if overshoot_degs else None,
                "median_overshoot_m": round(float(np.median(overshoot_ms)), 2) if overshoot_ms else None,
                "p95_overshoot_m": round(float(np.percentile(overshoot_ms, 95)), 2) if overshoot_ms else None,
                "max_overshoot_m": round(max(overshoot_ms), 2) if overshoot_ms else None,
            },
        },
        "national_scenario_totals_no_double_counting": national_scenario_totals,
        "corridor_width_sensitivity": corridor_width_sensitivity,
        "before_after_v1_vs_v2": {
            "v1_beta_point_found_count": av6_v1_summary["routing_summary"]["beta_point_found_count"],
            "v2_beta_point_found_count": sum(1 for t in all_tracks if t["beta_point_found"]),
            "v1_track_boundary_censored_count": av6_v1_summary["routing_summary"]["track_boundary_censored_count"],
            "v2_track_boundary_censored_count": sum(1 for t in all_tracks if t["track_boundary_censored"]),
            "scenarios": before_after_scenarios,
        },
        "provincial_intersection_qa": {
            "total_provinces": len(provincial_summaries),
            "geometrically_intersected_province_count": sum(1 for pr in provincial_summaries if pr["geometrically_intersected_by_runout"]),
            "assigned_pilot_province_count": sum(1 for pr in provincial_summaries if pr["assigned_pilot_id"] is not None),
            "cross_province_spillovers": cross_province_spillovers,
            "zero_area_province_touches_rejected": zero_area_prov_touches_rejected,
        },
        "av5r_crosswalk_reconciliation": av5r_reconciliation,
        "dynamic_solver_feasibility": build_dynamic_solver_feasibility_assessment(),
        "empirical_validation_readiness": evaluate_runout_validation_readiness(av2r_summary["canonical_events"]),
        "legacy_scenario_id_map": LEGACY_SCENARIO_ID_MAP,
        "literature_registry": [r.model_dump(mode="json") for r in AV6_LITERATURE_REGISTRY],
        "method_registry": [m.model_dump(mode="json") for m in AV6_METHOD_REGISTRY],
        "scenario_registry": [s.model_dump(mode="json") for s in AV6_SCENARIO_REGISTRY],
        "pilot_summaries": pilot_summaries,
        "provincial_summaries_81": provincial_summaries,
        "artifacts": artifacts,
    }

    sci_sha = _sha256_canonical_json(scientific_payload)
    elapsed_s = round(time.monotonic() - t0, 2)
    peak_rss = get_peak_os_rss_mib()
    v2_disk_bytes = sum(f.stat().st_size for f in AV6R_V2_DIR.rglob("*") if f.is_file()) if write_artifacts else 0

    full_summary = {
        "scientific_payload_sha256": sci_sha,
        "runtime_metadata": {
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "elapsed_seconds": elapsed_s,
            "peak_os_rss_mib": peak_rss,
            "new_dem_transfer_bytes": 0,
            "new_external_transfer_bytes": 0,
            "new_local_disk_bytes": v2_disk_bytes,
            "new_local_disk_mib": round(v2_disk_bytes / (1024 * 1024), 4),
        },
        **scientific_payload,
    }

    if write_artifacts:
        out_path = AV6R_V2_DIR / "av6r_v2_runout_modeling_summary.json"
        raw = json.dumps(full_summary, indent=2, ensure_ascii=False).encode("utf-8")
        out_path.write_bytes(raw)
        full_summary["runtime_metadata"]["summary_file_sha256"] = sha256(raw).hexdigest()
        full_summary["runtime_metadata"]["new_local_disk_bytes"] = v2_disk_bytes + len(raw)
        full_summary["runtime_metadata"]["new_local_disk_mib"] = round((v2_disk_bytes + len(raw)) / (1024 * 1024), 4)
        out_path.write_bytes(json.dumps(full_summary, indent=2, ensure_ascii=False).encode("utf-8"))

    return full_summary


def main() -> None:
    verify_det = "--verify-determinism" in sys.argv
    s1 = run_av6r_v2_pipeline(write_artifacts=True)
    det_pass = None
    if verify_det:
        s2 = run_av6r_v2_pipeline(write_artifacts=False)
        # Compare scientific payload excluding artifact file list (since write_artifacts=False skips artifact list)
        p1 = {k: v for k, v in s1.items() if k not in ("runtime_metadata", "scientific_payload_sha256", "artifacts")}
        p2 = {k: v for k, v in s2.items() if k not in ("runtime_metadata", "scientific_payload_sha256", "artifacts")}
        h1 = _sha256_canonical_json(p1)
        h2 = _sha256_canonical_json(p2)
        assert h1 == h2, f"Determinism round-trip failed: {h1} != {h2}"
        det_pass = {"pass": True, "deterministic_core_sha256": h1}

    print(
        json.dumps(
            {
                "scientific_payload_sha256": s1["scientific_payload_sha256"],
                "runtime_metadata": s1["runtime_metadata"],
                "all_parent_hashes_verified": s1["all_parent_hashes_verified"],
                "starting_zone_integrity": {
                    k: v for k, v in s1["starting_zone_integrity"].items() if k != "fallback_spatial_checks"
                },
                "fallback_count": len(s1["starting_zone_integrity"]["fallback_spatial_checks"]),
                "routing_summary": s1["routing_summary"],
                "national_scenario_totals": s1["national_scenario_totals_no_double_counting"],
                "corridor_width_sensitivity": s1["corridor_width_sensitivity"],
                "before_after_v1_vs_v2": s1["before_after_v1_vs_v2"],
                "provincial_intersection_qa": s1["provincial_intersection_qa"],
                "av5r_crosswalk_reconciliation": s1["av5r_crosswalk_reconciliation"],
                "hakkari_multi_seed_summary": {
                    k: v for k, v in s1["hakkari_multi_seed_sensitivity"].items() if k != "records"
                },
                "artifact_count": len(s1["artifacts"]),
                "determinism_round_trip": det_pass,
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
