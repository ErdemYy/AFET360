"""TSUNAMI-6: Coastal Population (WorldPop 2020 Read-Only Reuse) & Pilot OSM Exposure Pipeline.

- Reuses verified local WorldPop 2020 UN-adjusted constrained Turkey raster (0 B transfer)
  for mass-conserving coastal population research overlay on the 3 priority coastal pilots
  and coastal research buffers.
- Queries controlled small-bbox OSM Overpass (ODbL-1.0) for buildings, roads, settlements,
  and public infrastructure on the 3 pilot coastal strips (within <= 150 MiB TS6 budget).
- Preserves all scientific disclosures: NON_SCENARIO coastal overlay, NOT casualty/damage prediction.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time
from typing import Any
import urllib.parse

import rasterio
from rasterio.windows import from_bounds as window_from_bounds

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))

from afet360_api.tsunami.acquisition import (  # noqa: E402
    GIB,
    MIB,
    TsunamiBudgetLedger,
    compute_file_sha256,
    configure_cpu_thread_limits,
    download_streaming_verified,
    get_peak_os_rss_info,
)
from afet360_api.tsunami.exposure_engine import (  # noqa: E402
    EXPOSURE_DISCLOSURES,
    EXPOSURE_PRODUCT_CLASS,
    compute_mass_conserving_worldpop_sum,
    summarize_osm_elements_geodesic,
)

WORLDPOP_TIF = Path(
    r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV7\.local\research\avalanche\av7\raw\tur_ppp_2020_UNadj_constrained.tif"
)

TS6_DIR = ROOT / ".local" / "research" / "tsunami" / "ts6"
RAW_DIR = TS6_DIR / "raw"
ART_DIR = TS6_DIR / "artifacts"

TS6_LIMITS = {
    "ts6_exposure": 150 * MIB,
    "total_transfer": 150 * MIB,
    "new_disk": 1 * GIB,
}

# Focused coastal research pilot boxes (small ~3-4 km coastal strips for fast, budget-safe OSM Overpass)
EXPOSURE_PILOTS = (
    {
        "pilot_id": "sigacik_seferihisar_coastal_strip",
        "province_code": "TR-35",
        "name_tr": "Sığacık / Seferihisar Kıyı Şeridi (İzmir)",
        "bbox": (26.77, 38.17, 26.82, 38.21),  # lon_min, lat_min, lon_max, lat_max
    },
    {
        "pilot_id": "bodrum_marina_gumbet_coastal_strip",
        "province_code": "TR-48",
        "name_tr": "Bodrum Marina / Gümbet Kıyı Şeridi (Muğla)",
        "bbox": (27.40, 37.02, 27.45, 37.05),
    },
    {
        "pilot_id": "istanbul_yenikapi_coastal_strip",
        "province_code": "TR-34",
        "name_tr": "İstanbul Yenikapı Kıyı Şeridi",
        "bbox": (28.93, 40.99, 28.97, 41.01),
    },
)


def _write_json(path: Path, payload: Any) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    sha, size = compute_file_sha256(path)
    return {"path": str(path), "name": path.name, "sha256": sha, "file_bytes": size}


def main() -> None:
    t0 = time.perf_counter()
    configure_cpu_thread_limits(2)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    ART_DIR.mkdir(parents=True, exist_ok=True)
    ledger = TsunamiBudgetLedger(TS6_DIR / "budget_ledger_ts6.json", TS6_DIR, limits=TS6_LIMITS)

    print("=== TSUNAMI-6: Coastal Exposure Research Overlay Pipeline ===", flush=True)
    wp_sha, wp_bytes = compute_file_sha256(WORLDPOP_TIF)
    print(f"  Reused read-only WorldPop 2020 Turkey ({wp_bytes / MIB:.2f} MiB, 0 B transfer).", flush=True)

    pilot_summaries: list[dict[str, Any]] = []

    with rasterio.open(WORLDPOP_TIF) as wsrc:
        for pilot in EXPOSURE_PILOTS:
            pid = pilot["pilot_id"]
            lon_min, lat_min, lon_max, lat_max = pilot["bbox"]

            # 1. Mass-conserving WorldPop 2020 sum
            win = window_from_bounds(lon_min, lat_min, lon_max, lat_max, transform=wsrc.transform)
            arr = wsrc.read(1, window=win)
            wp_res = compute_mass_conserving_worldpop_sum(arr, nodata=wsrc.nodata)

            # 2. Controlled OSM Overpass query (buildings, highways, places, public infra)
            ql = (
                f"[out:json][timeout:45];"
                f"(way[\"building\"]({lat_min},{lon_min},{lat_max},{lon_max});"
                f"way[\"highway\"]({lat_min},{lon_min},{lat_max},{lon_max});"
                f"node[\"place\"]({lat_min},{lon_min},{lat_max},{lon_max});"
                f"nwr[\"amenity\"~\"hospital|clinic|school|fire_station|police|ferry_terminal\"]({lat_min},{lon_min},{lat_max},{lon_max});"
                f");out geom;"
            )
            url = "https://overpass-api.de/api/interpreter?data=" + urllib.parse.quote(ql)
            osm_path = RAW_DIR / f"osm_{pid}.json"
            osm_status = "ACQUIRED_VERIFIED"
            try:
                download_streaming_verified(
                    url, osm_path, "ts6_exposure", ledger, timeout_s=60.0, max_single_file_bytes=30 * MIB
                )
                osm_raw = json.loads(osm_path.read_text(encoding="utf-8"))
                osm_stats = summarize_osm_elements_geodesic(osm_raw.get("elements", []))
            except Exception as exc:
                osm_status = f"OVERPASS_UNAVAILABLE_OR_RATE_LIMITED: {type(exc).__name__}"
                osm_stats = {
                    "building_count": None,
                    "building_footprint_area_m2": None,
                    "road_segment_count": None,
                    "road_intersection_length_m": None,
                    "settlement_count": None,
                    "public_infrastructure_count": None,
                    "unique_osm_ids_enforced": True,
                    "building_damage_prediction_active": False,
                    "osm_license": "ODbL-1.0",
                }

            rec = {
                "pilot_id": pid,
                "province_code": pilot["province_code"],
                "name_tr": pilot["name_tr"],
                "bbox_wgs84": list(pilot["bbox"]),
                "product_class": EXPOSURE_PRODUCT_CLASS,
                "worldpop_sha256": wp_sha,
                **wp_res,
                "osm_status": osm_status,
                **osm_stats,
                "seasonal_tourist_occupancy_limitation_disclosed": True,
            }
            pilot_summaries.append(rec)
            print(
                f"  Pilot [{pid}]: pop={wp_res['population_research_overlay']} (WorldPop 2020), "
                f"buildings={osm_stats['building_count']}, roads_m={osm_stats['road_intersection_length_m']} ({osm_status})",
                flush=True,
            )

    art_records = [
        _write_json(ART_DIR / "ts6_exposure_pilot_summaries.json", pilot_summaries),
        _write_json(ART_DIR / "ts6_exposure_disclosures.json", EXPOSURE_DISCLOSURES),
    ]

    rss_info = get_peak_os_rss_info()
    elapsed_s = round(time.perf_counter() - t0, 2)
    master = {
        "schema_version": "ts6.master_manifest.v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": elapsed_s,
        "peak_os_rss_mib": rss_info["peak_os_rss_mib"],
        "peak_os_rss_measurement_status": rss_info["measurement_status"],
        "budget_summary": ledger.summary(),
        "worldpop_reused_sha256": wp_sha,
        "pilot_count": len(pilot_summaries),
        "artifacts": art_records,
    }
    master_rec = _write_json(ART_DIR / "ts6_master_artifact_manifest.json", master)
    print(
        f"TSUNAMI-6 DONE in {elapsed_s}s | Peak RSS={rss_info['peak_os_rss_mib']} MiB | "
        f"Transfer={ledger.summary()['total_transfer_mib']} MiB | Master SHA={master_rec['sha256']}",
        flush=True,
    )


if __name__ == "__main__":
    main()
