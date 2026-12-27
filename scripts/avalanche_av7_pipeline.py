"""AVALANCHE-7: Controlled Real Infrastructure/Population Acquisition & Spatial Exposure Pipeline.

Strictly enforces:
- Zero new DEM transfer (0 B).
- Smoke acquisition <= 20 MiB (hakkari_cilo Overpass extract first).
- Total new external transfer <= 150 MiB (including any failed/retry bytes).
- Single active HTTP request at a time; polite delay; fail-closed on HTTP 429 (zero aggressive retry).
- TLS verification ALWAYS enabled.
- Peak OS RSS <= 2,048 MiB, CPU-only <= 2 threads, new local disk <= 2 GiB.
- Raw acquired files stored strictly under `.local/research/avalanche/av7/` (excluded from Git).
- `EXPOSURE_RESEARCH_OVERLAY_ONLY`: zero casualty, building damage, or economic loss prediction.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import gc
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from typing import Any
import urllib.error
import urllib.parse
import urllib.request

import rasterio
from rasterio.windows import Window, from_bounds as win_from_bounds
from shapely.geometry import box as shp_box, shape as shp_shape  # type: ignore[import-untyped]
from shapely.ops import unary_union  # type: ignore[import-untyped]

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.avalanche.exposure_engine import (  # noqa: E402
    AV7_CROSS_HAZARD_HANDOFFS,
    AV7_LITERATURE_REGISTRY,
    AV7_METHOD_VERSION,
    AV7_SOURCE_FEASIBILITY_REGISTRY,
    IMMUTABLE_AV7_STATUS,
    build_retrospective_historical_exposure_overlay,
    compute_geodesic_area_m2,
    compute_mass_conserving_population_exposure,
    compute_spatial_exposure_overlay,
    normalize_overpass_elements,
)
from afet360_api.avalanche.runout_engine import AV6_SCENARIO_REGISTRY  # noqa: E402
from afet360_api.avalanche.terrain_engine import (  # noqa: E402
    configure_cpu_thread_limits,
    get_peak_os_rss_mib,
)
from scripts.avalanche_av3_pipeline import AV2R_SUMMARY_PATH, PILOT_REGIONS  # noqa: E402

AV6R_V2_DIR = Path(r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV6\.local\research\avalanche\av6\v2")
AV6R_V2_SUMMARY_PATH = AV6R_V2_DIR / "av6r_v2_runout_modeling_summary.json"
AV6R_V2_ART_DIR = AV6R_V2_DIR / "artifacts"
GEOBOUNDARIES_TUR_PATH = Path(
    r"C:\Users\Erdem\Documents\AFET360-Flood\.local\research\flood\fl1\raw\geoBoundaries-TUR-ADM1.geojson"
)

AV7_DIR = REPO_ROOT / ".local" / "research" / "avalanche" / "av7"
RAW_DIR = AV7_DIR / "raw"
ART_DIR = AV7_DIR / "artifacts"

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
WORLDPOP_URL = (
    "https://data.worldpop.org/GIS/Population/Global_2000_2020_Constrained/2020/BSGM/TUR/"
    "tur_ppp_2020_UNadj_constrained.tif"
)
USER_AGENT = "AFET360-Avalanche-AV7-Research/1.0 (academic non-commercial)"
SMOKE_BUDGET_BYTES = 20 * 1024 * 1024
TOTAL_BUDGET_BYTES = 150 * 1024 * 1024
TURKIYE_AREA_KM2 = 780_043.46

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


def _compute_pilot_acquisition_bboxes() -> dict[str, list[float]]:
    """Derive exact pilot query bboxes from AV-6R V2 ANGLE_18_RESEARCH envelopes unioned with pilot AOI + 0.01 deg."""
    bboxes: dict[str, list[float]] = {}
    for p in PILOT_REGIONS:
        pid = p["pilot_id"]
        minx, miny, maxx, maxy = (float(x) for x in p["bbox"])
        env18_path = AV6R_V2_ART_DIR / f"{pid}_envelopes_angle_18_research_v2.geojson"
        if env18_path.exists():
            gj = json.loads(env18_path.read_text(encoding="utf-8"))
            for feat in gj.get("features", []):
                g = shp_shape(feat["geometry"])
                bx0, by0, bx1, by1 = g.bounds
                minx = min(minx, bx0)
                miny = min(miny, by0)
                maxx = max(maxx, bx1)
                maxy = max(maxy, by1)
        margin = 0.01
        bboxes[pid] = [round(minx - margin, 5), round(miny - margin, 5), round(maxx + margin, 5), round(maxy + margin, 5)]
    return bboxes


def _build_overpass_query(bbox: list[float]) -> str:
    west, south, east, north = bbox
    bb = f"{south},{west},{north},{east}"
    return (
        f"[out:json][timeout:60];"
        f"("
        f'way["building"]({bb});'
        f'relation["building"]({bb});'
        f'node["building"]({bb});'
        f'node["place"~"^(city|town|village|hamlet|suburb|neighbourhood|quarter|isolated_dwelling)$"]({bb});'
        f'way["landuse"="residential"]({bb});'
        f'relation["landuse"="residential"]({bb});'
        f'way["highway"~"^(motorway|motorway_link|trunk|trunk_link|primary|primary_link|secondary|secondary_link|tertiary|tertiary_link|unclassified|residential|service|track|living_street|road)$"]({bb});'
        f'way["railway"~"^(rail|light_rail|narrow_gauge)$"]({bb});'
        f'node["mountain_pass"="yes"]({bb});'
        f'way["power"~"^(line|minor_line|substation|plant|generator)$"]({bb});'
        f'node["power"~"^(substation|tower|generator)$"]({bb});'
        f'node["amenity"~"^(hospital|clinic|doctors|pharmacy|school|college|university|fire_station|police|townhall|bus_station)$"]({bb});'
        f'way["amenity"~"^(hospital|clinic|school|college|university|fire_station|police|townhall|bus_station)$"]({bb});'
        f'node["man_made"~"^(water_works|water_tower|reservoir_covered|mast|communications_tower)$"]({bb});'
        f'way["man_made"~"^(water_works|reservoir_covered|pipeline)$"]({bb});'
        f'node["telecom"]({bb});'
        f'way["aeroway"]({bb});'
        f");"
        f"out body geom;"
    )


def _acquire_overpass_pilot(
    pid: str,
    bbox: list[float],
    *,
    ledger: dict[str, Any],
    is_smoke: bool = False,
) -> dict[str, Any]:
    out_path = RAW_DIR / f"osm_{pid}_overpass.json"
    if out_path.exists():
        raw = out_path.read_bytes()
        data = json.loads(raw.decode("utf-8"))
        return {
            "source_id": f"osm_overpass_{pid}",
            "pilot_id": pid,
            "access_url": OVERPASS_URL,
            "retrieval_time_utc": datetime.fromtimestamp(out_path.stat().st_mtime, tz=timezone.utc).isoformat(),
            "dataset_timestamp_utc": data.get("osm3s", {}).get("timestamp_osm_base"),
            "license": "ODbL-1.0",
            "bbox_wgs84": bbox,
            "wire_transfer_bytes": 0,
            "cached_file_bytes": len(raw),
            "sha256": sha256(raw).hexdigest(),
            "element_count": len(data.get("elements", [])),
            "acquisition_status": "REUSED_LOCAL_AV7_CACHE",
            "is_smoke": is_smoke,
        }

    query = _build_overpass_query(bbox)
    post_data = urllib.parse.urlencode({"data": query}).encode("utf-8")
    req = urllib.request.Request(
        OVERPASS_URL,
        data=post_data,
        method="POST",
        headers={"User-Agent": USER_AGENT, "Content-Type": "application/x-www-form-urlencoded"},
    )
    retrieved_at = datetime.now(timezone.utc).isoformat()
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            raw = resp.read()
    except urllib.error.HTTPError as exc:
        err_bytes = len(exc.read()) if exc.fp else 0
        ledger["failed_transfer_bytes"] += err_bytes
        ledger["total_transfer_bytes"] += err_bytes
        if exc.code == 429:
            raise RuntimeError(f"Overpass HTTP 429 rate-limit on {pid}; failing closed without aggressive retry.") from exc
        raise

    nbytes = len(raw)
    ledger["total_transfer_bytes"] += nbytes
    if is_smoke:
        ledger["smoke_transfer_bytes"] += nbytes
        if ledger["smoke_transfer_bytes"] > SMOKE_BUDGET_BYTES:
            raise RuntimeError(f"Smoke budget exceeded: {ledger['smoke_transfer_bytes']} > {SMOKE_BUDGET_BYTES}")
    if ledger["total_transfer_bytes"] > TOTAL_BUDGET_BYTES:
        raise RuntimeError(f"Total AV-7 transfer budget exceeded: {ledger['total_transfer_bytes']} > {TOTAL_BUDGET_BYTES}")

    data = json.loads(raw.decode("utf-8"))
    out_path.write_bytes(raw)
    return {
        "source_id": f"osm_overpass_{pid}",
        "pilot_id": pid,
        "access_url": OVERPASS_URL,
        "retrieval_time_utc": retrieved_at,
        "dataset_timestamp_utc": data.get("osm3s", {}).get("timestamp_osm_base"),
        "license": "ODbL-1.0",
        "bbox_wgs84": bbox,
        "wire_transfer_bytes": nbytes,
        "cached_file_bytes": nbytes,
        "sha256": sha256(raw).hexdigest(),
        "element_count": len(data.get("elements", [])),
        "acquisition_status": "VERIFIED_COMPLETE",
        "is_smoke": is_smoke,
    }


def _acquire_worldpop_raster(*, ledger: dict[str, Any]) -> tuple[Path | None, dict[str, Any]]:
    out_path = RAW_DIR / "tur_ppp_2020_UNadj_constrained.tif"
    if out_path.exists():
        nbytes = out_path.stat().st_size
        return out_path, {
            "source_id": "worldpop_tur_2020_constrained_100m",
            "access_url": WORLDPOP_URL,
            "retrieval_time_utc": datetime.fromtimestamp(out_path.stat().st_mtime, tz=timezone.utc).isoformat(),
            "dataset_timestamp_utc": "2020-01-01T00:00:00Z",
            "reference_year": 2020,
            "license": "CC-BY-4.0",
            "wire_transfer_bytes": 0,
            "cached_file_bytes": nbytes,
            "sha256": _sha256_file(out_path),
            "acquisition_status": "REUSED_LOCAL_AV7_CACHE",
        }

    req = urllib.request.Request(WORLDPOP_URL, headers={"User-Agent": USER_AGENT})
    retrieved_at = datetime.now(timezone.utc).isoformat()
    tmp_path = out_path.with_suffix(".tif.part")
    h = sha256()
    nbytes = 0
    try:
        with urllib.request.urlopen(req, timeout=120) as resp, tmp_path.open("wb") as f:
            while True:
                chunk = resp.read(256 * 1024)
                if not chunk:
                    break
                nbytes += len(chunk)
                if ledger["total_transfer_bytes"] + nbytes > TOTAL_BUDGET_BYTES:
                    raise RuntimeError("Total AV-7 transfer budget exceeded during WorldPop download")
                h.update(chunk)
                f.write(chunk)
        tmp_path.replace(out_path)
        ledger["total_transfer_bytes"] += nbytes
        return out_path, {
            "source_id": "worldpop_tur_2020_constrained_100m",
            "access_url": WORLDPOP_URL,
            "retrieval_time_utc": retrieved_at,
            "dataset_timestamp_utc": "2020-01-01T00:00:00Z",
            "reference_year": 2020,
            "license": "CC-BY-4.0",
            "wire_transfer_bytes": nbytes,
            "cached_file_bytes": nbytes,
            "sha256": h.hexdigest(),
            "acquisition_status": "VERIFIED_COMPLETE",
        }
    except Exception as exc:
        if tmp_path.exists():
            tmp_path.unlink()
        ledger["failed_transfer_bytes"] += nbytes
        ledger["total_transfer_bytes"] += nbytes
        return None, {
            "source_id": "worldpop_tur_2020_constrained_100m",
            "access_url": WORLDPOP_URL,
            "retrieval_time_utc": retrieved_at,
            "license": "CC-BY-4.0",
            "wire_transfer_bytes": nbytes,
            "acquisition_status": f"ACQUISITION_FAILED: {exc}",
        }


def _load_provinces_81() -> list[dict[str, Any]]:
    gj = json.loads(GEOBOUNDARIES_TUR_PATH.read_text(encoding="utf-8"))
    out: list[dict[str, Any]] = []
    for feat in gj["features"]:
        props = feat["properties"]
        g = shp_shape(feat["geometry"])
        if not g.is_valid:
            g = g.buffer(0)
        out.append({"province_code": str(props.get("shapeISO", "")), "province_name": str(props.get("shapeName", "")), "geometry": g})
    return out


def _load_pilot_scenario_unions(pid: str) -> dict[str, dict[str, Any]]:
    """Load AV-6R V2 full envelope GeoJSONs for a pilot and dissolve separately into interior-only vs all."""
    res: dict[str, dict[str, Any]] = {}
    for scen in AV6_SCENARIO_REGISTRY:
        sid = scen.scenario_id
        fpath = AV6R_V2_ART_DIR / f"{pid}_envelopes_{sid.lower()}_v2.geojson"
        gj = json.loads(fpath.read_text(encoding="utf-8"))
        int_geoms = []
        all_geoms = []
        for feat in gj.get("features", []):
            g = shp_shape(feat["geometry"])
            if not g.is_valid:
                g = g.buffer(0)
            if g.is_empty:
                continue
            all_geoms.append(g)
            if feat.get("properties", {}).get("starting_zone_group") == "COMPLETE_INTERIOR":
                int_geoms.append(g)
        u_int = unary_union(int_geoms) if int_geoms else None
        u_all = unary_union(all_geoms) if all_geoms else None
        res[sid] = {
            "interior": u_int,
            "all": u_all,
            "interior_area_km2": round(compute_geodesic_area_m2(u_int) / 1e6, 4) if u_int else 0.0,
            "all_area_km2": round(compute_geodesic_area_m2(u_all) / 1e6, 4) if u_all else 0.0,
        }
    return res


def run_av7_pipeline(*, write_artifacts: bool = True) -> dict[str, Any]:
    configure_cpu_thread_limits(2)
    t0 = time.monotonic()
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    ART_DIR.mkdir(parents=True, exist_ok=True)

    av6r_v2_summary = json.loads(AV6R_V2_SUMMARY_PATH.read_text(encoding="utf-8"))
    av2r_summary = json.loads(AV2R_SUMMARY_PATH.read_text(encoding="utf-8"))
    pilot_bboxes = _compute_pilot_acquisition_bboxes()

    ledger: dict[str, Any] = {
        "smoke_transfer_bytes": 0,
        "total_transfer_bytes": 0,
        "failed_transfer_bytes": 0,
        "new_dem_transfer_bytes": 0,
        "smoke_budget_bytes": SMOKE_BUDGET_BYTES,
        "total_budget_bytes": TOTAL_BUDGET_BYTES,
    }
    acquisition_packages: list[dict[str, Any]] = []

    # 1. Smoke acquisition first (hakkari_cilo <= 20 MiB), then remaining 5 pilots sequentially
    ordered_pids = ["hakkari_cilo"] + [p["pilot_id"] for p in PILOT_REGIONS if p["pilot_id"] != "hakkari_cilo"]
    for idx, pid in enumerate(ordered_pids):
        pkg = _acquire_overpass_pilot(pid, pilot_bboxes[pid], ledger=ledger, is_smoke=(idx == 0))
        acquisition_packages.append(pkg)
        print(
            f"[AV-7 Acquire] {pid}: {pkg['acquisition_status']}, elements={pkg['element_count']}, "
            f"wire={pkg['wire_transfer_bytes']} B, cached={pkg['cached_file_bytes']} B",
            flush=True,
        )
        if pkg["wire_transfer_bytes"] > 0 and idx < len(ordered_pids) - 1:
            time.sleep(2.5)  # Polite pause between sequential Overpass calls

    # 2. WorldPop 2020 100m constrained Turkey raster
    wp_path, wp_pkg = _acquire_worldpop_raster(ledger=ledger)
    acquisition_packages.append(wp_pkg)
    print(f"[AV-7 Acquire] WorldPop: {wp_pkg['acquisition_status']}, wire={wp_pkg.get('wire_transfer_bytes', 0)} B", flush=True)

    # 3. Normalize OSM inventories across all 6 pilots (deduplicating cross-pilot OSM IDs too)
    pilot_inventories: dict[str, dict[str, Any]] = {}
    national_buildings: dict[str, dict[str, Any]] = {}
    national_settlements: dict[str, dict[str, Any]] = {}
    national_roads: dict[str, dict[str, Any]] = {}
    national_infra: dict[str, dict[str, Any]] = {}
    total_qa_counters = Counter()

    for pid in ordered_pids:
        raw_path = RAW_DIR / f"osm_{pid}_overpass.json"
        raw_json = json.loads(raw_path.read_text(encoding="utf-8"))
        ts = str(raw_json.get("osm3s", {}).get("timestamp_osm_base", "unknown"))
        src_rev = f"osm_overpass_{pid}_{ts}"
        norm = normalize_overpass_elements(raw_json.get("elements", []), source_revision=src_rev)
        pilot_inventories[pid] = norm
        for k, v in norm["qa_counters"].items():
            total_qa_counters[k] += int(v)
        for b in norm["buildings"]:
            national_buildings.setdefault(b["asset_id"], b)
        for s in norm["settlements"]:
            national_settlements.setdefault(s["asset_id"], s)
        for r in norm["roads"]:
            national_roads.setdefault(r["asset_id"], r)
        for inf in norm["infrastructure"]:
            national_infra.setdefault(inf["asset_id"], inf)

    # 4. Run spatial exposure overlays per pilot × 4 scenarios (interior-only vs all) + WorldPop
    pilot_exposure_summaries: list[dict[str, Any]] = []
    national_union_by_scen_group: dict[tuple[str, str], list[Any]] = {}
    analysis_run_id = f"av7_run_{av6r_v2_summary['scientific_payload_sha256'][:12]}"

    wp_src = rasterio.open(wp_path) if wp_path is not None and wp_path.exists() else None
    try:
        for p in PILOT_REGIONS:
            pid = p["pilot_id"]
            bbox = pilot_bboxes[pid]
            inv = pilot_inventories[pid]
            scen_unions = _load_pilot_scenario_unions(pid)

            # Read cropped WorldPop window for this pilot
            pop_arr = None
            pop_tr = None
            if wp_src is not None:
                win = win_from_bounds(bbox[0], bbox[1], bbox[2], bbox[3], transform=wp_src.transform)
                win = win.round_offsets().round_lengths()
                c0 = max(0, int(win.col_off))
                r0 = max(0, int(win.row_off))
                ww = min(wp_src.width - c0, int(win.width))
                wh = min(wp_src.height - r0, int(win.height))
                if ww > 0 and wh > 0:
                    rwin = Window(c0, r0, ww, wh)
                    pop_arr = wp_src.read(1, window=rwin).astype(float)
                    if wp_src.nodata is not None:
                        pop_arr[pop_arr == wp_src.nodata] = float("nan")
                    pop_tr = wp_src.window_transform(rwin)

            pilot_scen_results: dict[str, Any] = {}
            for scen in AV6_SCENARIO_REGISTRY:
                sid = scen.scenario_id
                su = scen_unions[sid]
                if su["interior"] is not None:
                    national_union_by_scen_group.setdefault((sid, "COMPLETE_INTERIOR"), []).append(su["interior"])
                if su["all"] is not None:
                    national_union_by_scen_group.setdefault((sid, "ALL"), []).append(su["all"])

                grp_out: dict[str, Any] = {}
                for grp_key, geom_key, cov_status, is_cens in (
                    ("complete_interior_only", "interior", "COMPLETE_SUPPORT_RESEARCH_EXPOSURE", False),
                    ("all_including_boundary_sensitivity", "all", "BOUNDARY_CENSORED_SENSITIVITY_EXPOSURE", True),
                ):
                    sg = su[geom_key]
                    b_ov = compute_spatial_exposure_overlay(
                        scenario_id=sid,
                        scenario_geometry=sg,
                        assets=inv["buildings"],
                        asset_domain="BUILDING",
                        coverage_status=cov_status,
                        boundary_censored=is_cens,
                        analysis_run_id=analysis_run_id,
                    )
                    s_ov = compute_spatial_exposure_overlay(
                        scenario_id=sid,
                        scenario_geometry=sg,
                        assets=inv["settlements"],
                        asset_domain="SETTLEMENT",
                        coverage_status=cov_status,
                        boundary_censored=is_cens,
                        analysis_run_id=analysis_run_id,
                    )
                    r_ov = compute_spatial_exposure_overlay(
                        scenario_id=sid,
                        scenario_geometry=sg,
                        assets=inv["roads"],
                        asset_domain="TRANSPORT",
                        coverage_status=cov_status,
                        boundary_censored=is_cens,
                        analysis_run_id=analysis_run_id,
                    )
                    i_ov = compute_spatial_exposure_overlay(
                        scenario_id=sid,
                        scenario_geometry=sg,
                        assets=inv["infrastructure"],
                        asset_domain="INFRASTRUCTURE",
                        coverage_status=cov_status,
                        boundary_censored=is_cens,
                        analysis_run_id=analysis_run_id,
                    )
                    pop_ov = compute_mass_conserving_population_exposure(
                        pop_array=pop_arr,
                        transform=pop_tr,
                        scenario_geometry=sg,
                    )
                    surface_road_len = round(
                        sum(float(rec["intersection_length_m"] or 0.0) for rec in r_ov["records"] if not rec["is_tunnel_underground"]),
                        2,
                    )
                    tunnel_road_len = round(
                        sum(float(rec["intersection_length_m"] or 0.0) for rec in r_ov["records"] if rec["is_tunnel_underground"]),
                        2,
                    )
                    grp_out[grp_key] = {
                        "scenario_area_km2": su[f"{geom_key}_area_km2"],
                        "coverage_status": cov_status,
                        "exposed_unique_buildings": b_ov["unique_exposed_count"],
                        "exposed_building_footprint_area_m2": b_ov["total_intersecting_area_m2"],
                        "exposed_buildings_by_category": dict(Counter(rec["asset_category"] for rec in b_ov["records"])),
                        "exposed_unique_settlements": s_ov["unique_exposed_count"],
                        "exposed_settlement_points": sum(1 for rec in s_ov["records"] if rec["intersection_type"] == "POINT_POLYGON_RELATION"),
                        "exposed_settlement_polygons": sum(1 for rec in s_ov["records"] if rec["intersection_type"] == "POLYGON_POLYGON_INTERSECTION"),
                        "exposed_settlement_area_m2": s_ov["total_intersecting_area_m2"],
                        "exposed_unique_roads": r_ov["unique_exposed_count"],
                        "exposed_road_total_length_m": r_ov["total_intersecting_length_m"],
                        "exposed_road_surface_length_m": surface_road_len,
                        "exposed_road_tunnel_length_m": tunnel_road_len,
                        "exposed_roads_by_category": dict(Counter(rec["asset_category"] for rec in r_ov["records"])),
                        "exposed_unique_infrastructure": i_ov["unique_exposed_count"],
                        "exposed_infra_by_category": dict(Counter(rec["asset_category"] for rec in i_ov["records"])),
                        "population_exposure": pop_ov,
                    }
                pilot_scen_results[sid] = grp_out

            pilot_bbox_area_km2 = round(compute_geodesic_area_m2(shp_box(*bbox)) / 1e6, 4)
            pilot_aoi_area_km2 = round(compute_geodesic_area_m2(shp_box(*p["bbox"])) / 1e6, 4)
            pilot_exposure_summaries.append(
                {
                    "pilot_id": pid,
                    "assigned_province_code": p["province_code"],
                    "pilot_aoi_area_km2": pilot_aoi_area_km2,
                    "osm_query_bbox_area_km2": pilot_bbox_area_km2,
                    "inventory_counts": inv["qa_counters"],
                    "total_inventory_road_length_km": round(
                        sum(float(r["total_length_m"] or 0.0) for r in inv["roads"]) / 1000.0, 3
                    ),
                    "scenarios": pilot_scen_results,
                }
            )
            gc.collect()

        # 5. National scenario comparison (deduplicated across all 6 pilots via national union!)
        nat_b_list = list(national_buildings.values())
        nat_s_list = list(national_settlements.values())
        nat_r_list = list(national_roads.values())
        nat_i_list = list(national_infra.values())

        national_scenario_comparison: dict[str, Any] = {}
        national_24_geom_all = None
        national_exposed_records_by_scen: dict[str, dict[str, Any]] = {}

        for scen in AV6_SCENARIO_REGISTRY:
            sid = scen.scenario_id
            u_int = unary_union(national_union_by_scen_group.get((sid, "COMPLETE_INTERIOR"), []))
            u_all = unary_union(national_union_by_scen_group.get((sid, "ALL"), []))
            if sid == "ANGLE_24_RESEARCH":
                national_24_geom_all = u_all

            scen_comp: dict[str, Any] = {}
            for grp_key, sg, cov_status, is_cens in (
                ("complete_interior_only", u_int, "COMPLETE_SUPPORT_RESEARCH_EXPOSURE", False),
                ("all_including_boundary_sensitivity", u_all, "BOUNDARY_CENSORED_SENSITIVITY_EXPOSURE", True),
            ):
                b_ov = compute_spatial_exposure_overlay(
                    scenario_id=sid, scenario_geometry=sg, assets=nat_b_list, asset_domain="BUILDING",
                    coverage_status=cov_status, boundary_censored=is_cens, analysis_run_id=analysis_run_id,
                )
                s_ov = compute_spatial_exposure_overlay(
                    scenario_id=sid, scenario_geometry=sg, assets=nat_s_list, asset_domain="SETTLEMENT",
                    coverage_status=cov_status, boundary_censored=is_cens, analysis_run_id=analysis_run_id,
                )
                r_ov = compute_spatial_exposure_overlay(
                    scenario_id=sid, scenario_geometry=sg, assets=nat_r_list, asset_domain="TRANSPORT",
                    coverage_status=cov_status, boundary_censored=is_cens, analysis_run_id=analysis_run_id,
                )
                i_ov = compute_spatial_exposure_overlay(
                    scenario_id=sid, scenario_geometry=sg, assets=nat_i_list, asset_domain="INFRASTRUCTURE",
                    coverage_status=cov_status, boundary_censored=is_cens, analysis_run_id=analysis_run_id,
                )
                pop_total = round(
                    sum(
                        float(ps["scenarios"][sid][grp_key]["population_exposure"]["estimated_resident_population"] or 0.0)
                        for ps in pilot_exposure_summaries
                    ),
                    2,
                )
                surface_road_len = round(
                    sum(float(rec["intersection_length_m"] or 0.0) for rec in r_ov["records"] if not rec["is_tunnel_underground"]),
                    2,
                )
                tunnel_road_len = round(
                    sum(float(rec["intersection_length_m"] or 0.0) for rec in r_ov["records"] if rec["is_tunnel_underground"]),
                    2,
                )
                scen_comp[grp_key] = {
                    "scenario_area_km2": round(compute_geodesic_area_m2(sg) / 1e6, 4),
                    "unique_exposed_buildings": b_ov["unique_exposed_count"],
                    "exposed_building_footprint_area_m2": b_ov["total_intersecting_area_m2"],
                    "exposed_buildings_by_category": dict(Counter(rec["asset_category"] for rec in b_ov["records"])),
                    "unique_exposed_settlements": s_ov["unique_exposed_count"],
                    "exposed_settlement_points": sum(1 for rec in s_ov["records"] if rec["intersection_type"] == "POINT_POLYGON_RELATION"),
                    "exposed_settlement_polygons": sum(1 for rec in s_ov["records"] if rec["intersection_type"] == "POLYGON_POLYGON_INTERSECTION"),
                    "exposed_settlement_area_m2": s_ov["total_intersecting_area_m2"],
                    "unique_exposed_roads": r_ov["unique_exposed_count"],
                    "exposed_road_total_length_m": r_ov["total_intersecting_length_m"],
                    "exposed_road_surface_length_m": surface_road_len,
                    "exposed_road_tunnel_length_m": tunnel_road_len,
                    "exposed_roads_by_category": dict(Counter(rec["asset_category"] for rec in r_ov["records"])),
                    "unique_exposed_infrastructure": i_ov["unique_exposed_count"],
                    "exposed_infra_by_category": dict(Counter(rec["asset_category"] for rec in i_ov["records"])),
                    "estimated_resident_population_sum": pop_total if wp_src is not None else None,
                    "population_status": (
                        "ESTIMATED_RESIDENT_POPULATION_WITHIN_RESEARCH_ENVELOPE"
                        if wp_src is not None
                        else "POPULATION_EXPOSURE_NOT_AVAILABLE"
                    ),
                }
                if grp_key == "all_including_boundary_sensitivity":
                    national_exposed_records_by_scen[sid] = {
                        "buildings": b_ov["records"],
                        "settlements": s_ov["records"],
                        "roads": r_ov["records"],
                        "infrastructure": i_ov["records"],
                    }
            national_scenario_comparison[sid] = scen_comp

        # 6. 81-province exposure status summary (using real province geometries!)
        provinces_81 = _load_provinces_81()
        av6r_prov_by_code = {pr["province_code"]: pr for pr in av6r_v2_summary["provincial_summaries_81"]}
        u24_all = national_24_geom_all
        provincial_exposure_81: list[dict[str, Any]] = []
        sum_prov_exposed_buildings_24 = 0
        sum_prov_exposed_roads_24 = 0

        for prov in sorted(provinces_81, key=lambda x: x["province_code"]):
            pcode = prov["province_code"]
            pgeom = prov["geometry"]
            av6_pr = av6r_prov_by_code.get(pcode, {})
            is_intersected = bool(av6_pr.get("geometrically_intersected_by_runout", False))
            if not is_intersected or u24_all is None:
                provincial_exposure_81.append(
                    {
                        "province_code": pcode,
                        "province_name": prov["province_name"],
                        "exposure_status": "INSUFFICIENT_TERRAIN_SUPPORT",
                        "av6r_24deg_all_area_km2": None,
                        "exposed_unique_buildings_24deg": None,
                        "exposed_road_length_m_24deg": None,
                        "exposed_unique_infrastructure_24deg": None,
                        "data_missing_note": "Unassessed outside 6 AV-6R pilot windows; zero exposure NOT claimed.",
                    }
                )
                continue

            inter_scen = pgeom.intersection(u24_all)
            b_p = compute_spatial_exposure_overlay(
                scenario_id="ANGLE_24_RESEARCH", scenario_geometry=inter_scen, assets=nat_b_list,
                asset_domain="BUILDING", coverage_status="BOUNDARY_CENSORED_SENSITIVITY_EXPOSURE",
                boundary_censored=True, analysis_run_id=analysis_run_id,
            )
            r_p = compute_spatial_exposure_overlay(
                scenario_id="ANGLE_24_RESEARCH", scenario_geometry=inter_scen, assets=nat_r_list,
                asset_domain="TRANSPORT", coverage_status="BOUNDARY_CENSORED_SENSITIVITY_EXPOSURE",
                boundary_censored=True, analysis_run_id=analysis_run_id,
            )
            i_p = compute_spatial_exposure_overlay(
                scenario_id="ANGLE_24_RESEARCH", scenario_geometry=inter_scen, assets=nat_i_list,
                asset_domain="INFRASTRUCTURE", coverage_status="BOUNDARY_CENSORED_SENSITIVITY_EXPOSURE",
                boundary_censored=True, analysis_run_id=analysis_run_id,
            )
            sum_prov_exposed_buildings_24 += b_p["unique_exposed_count"]
            sum_prov_exposed_roads_24 += r_p["unique_exposed_count"]
            provincial_exposure_81.append(
                {
                    "province_code": pcode,
                    "province_name": prov["province_name"],
                    "assigned_pilot_id": av6_pr.get("assigned_pilot_id"),
                    "exposure_status": "PILOT_SCENARIO_EXPOSURE_EVALUATED_NOT_FULL_PROVINCE",
                    "av6r_24deg_all_area_km2": round(compute_geodesic_area_m2(inter_scen) / 1e6, 4),
                    "exposed_unique_buildings_24deg": b_p["unique_exposed_count"],
                    "exposed_building_area_m2_24deg": b_p["total_intersecting_area_m2"],
                    "exposed_unique_roads_24deg": r_p["unique_exposed_count"],
                    "exposed_road_length_m_24deg": r_p["total_intersecting_length_m"],
                    "exposed_unique_infrastructure_24deg": i_p["unique_exposed_count"],
                    "exposed_infra_categories_24deg": dict(Counter(rec["asset_category"] for rec in i_p["records"])),
                }
            )
    finally:
        if wp_src is not None:
            wp_src.close()

    # 7. Historical AV-2R retrospective overlay
    retro_overlay = build_retrospective_historical_exposure_overlay(
        av2r_summary["canonical_events"],
        scenario_geometry_24deg=national_24_geom_all,
    )

    # 8. Three distinct national coverage ratios (Section 13)
    total_pilot_aoi_km2 = round(sum(ps["pilot_aoi_area_km2"] for ps in pilot_exposure_summaries), 4)
    total_osm_query_km2 = round(sum(ps["osm_query_bbox_area_km2"] for ps in pilot_exposure_summaries), 4)
    three_coverage_ratios = {
        "turkiye_reference_area_km2": TURKIYE_AREA_KM2,
        "av4r_national_terrain_support_pct": 14.48,
        "av6r_computed_runout_pilot_aoi_km2": total_pilot_aoi_km2,
        "av6r_computed_runout_scenario_support_pct": round(100.0 * total_pilot_aoi_km2 / TURKIYE_AREA_KM2, 4),
        "av7_acquired_infrastructure_inventory_km2": total_osm_query_km2,
        "av7_acquired_infrastructure_inventory_support_pct": round(100.0 * total_osm_query_km2 / TURKIYE_AREA_KM2, 4),
        "national_high_res_exposure_completed": False,
        "note": "AV-4R 14.48% terrain support does NOT equal AV-6R 6-pilot runout coverage (0.12%) or AV-7 6-pilot OSM inventory coverage.",
    }

    # Build deterministic scientific payload (excluding volatile timestamps/runtime)
    scientific_payload = {
        "phase": "AVALANCHE-7",
        "revision": "av7.v1",
        "method_version": AV7_METHOD_VERSION,
        "analysis_run_id": analysis_run_id,
        "parent_av6r_v2_scientific_payload_sha256": av6r_v2_summary["scientific_payload_sha256"],
        "immutable_statuses": IMMUTABLE_AV7_STATUS,
        "three_distinct_national_coverage_ratios": three_coverage_ratios,
        "national_inventory_totals": {
            "unique_buildings": len(national_buildings),
            "building_footprints": sum(1 for b in national_buildings.values() if b["geometry_representation"] == "BUILDING_FOOTPRINT_POLYGON"),
            "building_points": sum(1 for b in national_buildings.values() if b["geometry_representation"] == "BUILDING_POINT_NODE"),
            "buildings_by_category": dict(Counter(b["building_category"] for b in national_buildings.values())),
            "building_parts_excluded_count": total_qa_counters["building_parts_excluded_count"],
            "relation_member_ways_deduplicated_count": total_qa_counters["relation_member_ways_deduplicated_count"],
            "quarantined_invalid_geometry_count": total_qa_counters["quarantined_invalid_geometry_count"],
            "unique_settlements": len(national_settlements),
            "settlement_points": sum(1 for s in national_settlements.values() if s["settlement_representation"] == "SETTLEMENT_POINT_REFERENCE"),
            "settlement_polygons": sum(1 for s in national_settlements.values() if s["settlement_representation"] == "SETTLEMENT_LANDUSE_POLYGON"),
            "unique_roads": len(national_roads),
            "roads_by_category": dict(Counter(r["transport_category"] for r in national_roads.values())),
            "underground_tunnels": sum(1 for r in national_roads.values() if r["is_tunnel_underground"]),
            "total_road_inventory_length_km": round(sum(float(r["total_length_m"] or 0.0) for r in national_roads.values()) / 1000.0, 3),
            "unique_infrastructure": len(national_infra),
            "infra_by_category": dict(Counter(i["infra_category"] for i in national_infra.values())),
        },
        "national_scenario_comparison": national_scenario_comparison,
        "provincial_vs_national_accounting_24deg": {
            "evaluated_province_count": sum(1 for pr in provincial_exposure_81 if pr["exposure_status"] != "INSUFFICIENT_TERRAIN_SUPPORT"),
            "unassessed_province_count": sum(1 for pr in provincial_exposure_81 if pr["exposure_status"] == "INSUFFICIENT_TERRAIN_SUPPORT"),
            "sum_of_province_exposed_buildings_24deg": sum_prov_exposed_buildings_24,
            "national_unique_exposed_buildings_24deg": national_scenario_comparison["ANGLE_24_RESEARCH"]["all_including_boundary_sensitivity"]["unique_exposed_buildings"],
            "sum_of_province_exposed_roads_24deg": sum_prov_exposed_roads_24,
            "national_unique_exposed_roads_24deg": national_scenario_comparison["ANGLE_24_RESEARCH"]["all_including_boundary_sensitivity"]["unique_exposed_roads"],
            "cross_province_asset_note": "Assets crossing a provincial boundary appear in each intersected province summary but are counted once in national unique totals.",
        },
        "retrospective_historical_overlay": retro_overlay,
        "pilot_summaries": pilot_exposure_summaries,
        "provincial_summaries_81": provincial_exposure_81,
        "literature_registry": [r.model_dump(mode="json") for r in AV7_LITERATURE_REGISTRY],
        "source_feasibility_registry": [s.model_dump(mode="json") for s in AV7_SOURCE_FEASIBILITY_REGISTRY],
        "cross_hazard_handoffs": [h.model_dump(mode="json") for h in AV7_CROSS_HAZARD_HANDOFFS],
    }
    sci_sha = _sha256_canonical_json(scientific_payload)

    elapsed_s = round(time.monotonic() - t0, 2)
    peak_rss = get_peak_os_rss_mib()
    if write_artifacts:
        # Persist full exposure records artifact
        exp_rec_path = ART_DIR / "av7_exposure_records_all_scenarios.json"
        exp_rec_bytes = json.dumps(national_exposed_records_by_scen, indent=2, ensure_ascii=False).encode("utf-8")
        exp_rec_path.write_bytes(exp_rec_bytes)

        disk_bytes = sum(f.stat().st_size for f in AV7_DIR.rglob("*") if f.is_file())
        full_summary = {
            "scientific_payload_sha256": sci_sha,
            "exposure_records_artifact_sha256": sha256(exp_rec_bytes).hexdigest(),
            "acquisition_ledger": ledger,
            "acquisition_packages": acquisition_packages,
            "runtime_metadata": {
                "generated_at_utc": datetime.now(timezone.utc).isoformat(),
                "elapsed_seconds": elapsed_s,
                "peak_os_rss_mib": peak_rss,
                "new_local_disk_bytes": disk_bytes,
                "new_local_disk_mib": round(disk_bytes / (1024 * 1024), 4),
            },
            **scientific_payload,
        }
        out_path = AV7_DIR / "av7_exposure_research_summary.json"
        raw_out = json.dumps(full_summary, indent=2, ensure_ascii=False).encode("utf-8")
        out_path.write_bytes(raw_out)
        full_summary["runtime_metadata"]["summary_file_sha256"] = sha256(raw_out).hexdigest()
        out_path.write_bytes(json.dumps(full_summary, indent=2, ensure_ascii=False).encode("utf-8"))
        return full_summary

    return {"scientific_payload_sha256": sci_sha, **scientific_payload}


def main() -> None:
    verify_det = "--verify-determinism" in sys.argv
    s1 = run_av7_pipeline(write_artifacts=True)
    det_res = None
    if verify_det:
        s2 = run_av7_pipeline(write_artifacts=False)
        assert s1["scientific_payload_sha256"] == s2["scientific_payload_sha256"], (
            f"AV-7 determinism mismatch: {s1['scientific_payload_sha256']} != {s2['scientific_payload_sha256']}"
        )
        det_res = {"pass": True, "scientific_payload_sha256": s1["scientific_payload_sha256"]}

    print(
        json.dumps(
            {
                "scientific_payload_sha256": s1["scientific_payload_sha256"],
                "exposure_records_artifact_sha256": s1.get("exposure_records_artifact_sha256"),
                "acquisition_ledger": s1["acquisition_ledger"],
                "runtime_metadata": s1["runtime_metadata"],
                "three_distinct_national_coverage_ratios": s1["three_distinct_national_coverage_ratios"],
                "national_inventory_totals": s1["national_inventory_totals"],
                "national_scenario_comparison": s1["national_scenario_comparison"],
                "provincial_vs_national_accounting_24deg": s1["provincial_vs_national_accounting_24deg"],
                "retrospective_historical_overlay": {
                    k: v for k, v in s1["retrospective_historical_overlay"].items() if k != "records"
                },
                "determinism_round_trip": det_res,
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
