"""TSUNAMI-5: Coastal Inundation Readiness & Connected Coastal DSM Screening Pipeline.

Enforces INUNDATION_MODEL_BLOCKED_INPUTS for physical inundation (no merged topo-bathymetry,
no bare-earth LiDAR DTM, no nonlinear wetting/drying solver) and runs hydraulically-connected
low-elevation coastal screening on real Copernicus DEM GLO-30 tiles at 3 priority pilot sites:
1. Sigacik / Seferihisar (Izmir) — 2020 Samos-Izmir pilot coast
2. Bodrum Peninsula (Mugla) — 2017 Bodrum-Kos pilot coast
3. Istanbul Yenikapi / Marmara coastal strip

Zero external transfer (0 B); reuses verified TS1/TS1R Copernicus DEM GLO-30 tiles.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time
from typing import Any

import numpy as np
import rasterio
from rasterio.windows import from_bounds as window_from_bounds

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))

from afet360_api.tsunami.acquisition import (  # noqa: E402
    compute_file_sha256,
    configure_cpu_thread_limits,
    get_peak_os_rss_info,
)
from afet360_api.tsunami.inundation_engine import (  # noqa: E402
    INUNDATION_MODEL_BLOCKED_INPUTS,
    compute_hydraulically_connected_coastal_screening,
    evaluate_inundation_model_readiness,
)
from afet360_api.tsunami.raster_qa import geodesic_degree_grid_spacing_m  # noqa: E402

DEM_SEARCH_DIRS = (
    Path(r"C:\Users\Erdem\Documents\AFET360-Tsunami-TS1\.local\research\tsunami\ts1\raw\copernicus_dem"),
    Path(r"C:\Users\Erdem\Documents\AFET360\.local\terrain\raw"),
)

TS5_DIR = ROOT / ".local" / "research" / "tsunami" / "ts5"
ART_DIR = TS5_DIR / "artifacts"

PILOT_COASTS = (
    {
        "pilot_coast_id": "sigacik_seferihisar_izmir",
        "province_code": "TR-35",
        "tile_name": "Copernicus_DSM_COG_10_N38_00_E026_00_DEM.tif",
        "bbox": (26.74, 38.14, 26.86, 38.23),
    },
    {
        "pilot_coast_id": "bodrum_peninsula_mugla",
        "province_code": "TR-48",
        "tile_name": "Copernicus_DSM_COG_10_N37_00_E027_00_DEM.tif",
        "bbox": (27.36, 37.00, 27.48, 37.08),
    },
    {
        "pilot_coast_id": "istanbul_marmara_yenikapi",
        "province_code": "TR-34",
        "tile_name": "Copernicus_DSM_COG_10_N40_00_E028_00_DEM.tif",
        "bbox": (28.86, 40.95, 29.00, 41.03),
    },
)


def _find_dem_tile(tile_name: str) -> Path | None:
    for d in DEM_SEARCH_DIRS:
        p = d / tile_name
        if p.exists() and p.stat().st_size > 0:
            return p
    return None


def _write_json(path: Path, payload: Any) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    sha, size = compute_file_sha256(path)
    return {"path": str(path), "name": path.name, "sha256": sha, "file_bytes": size}


def main() -> None:
    t0 = time.perf_counter()
    configure_cpu_thread_limits(2)
    ART_DIR.mkdir(parents=True, exist_ok=True)
    print("=== TSUNAMI-5: Coastal Inundation Readiness & Connected Screening ===", flush=True)

    readiness = evaluate_inundation_model_readiness()
    print(f"  Physical inundation model status: {readiness['inundation_model_status']}", flush=True)

    screening_runs: list[dict[str, Any]] = []
    for pilot in PILOT_COASTS:
        tile_path = _find_dem_tile(pilot["tile_name"])
        if tile_path is None:
            continue
        tile_sha, _ = compute_file_sha256(tile_path)
        lon_min, lat_min, lon_max, lat_max = pilot["bbox"]
        with rasterio.open(tile_path) as src:
            # Clamp bbox to tile bounds
            b = src.bounds
            c_lon_min = max(lon_min, b.left)
            c_lat_min = max(lat_min, b.bottom)
            c_lon_max = min(lon_max, b.right)
            c_lat_max = min(lat_max, b.top)
            win = window_from_bounds(c_lon_min, c_lat_min, c_lon_max, c_lat_max, transform=src.transform)
            arr = src.read(1, window=win).astype(np.float64)
            dx_deg = abs(float(src.transform.a))
            dy_deg = abs(float(src.transform.e))
        center_lat = 0.5 * (c_lat_min + c_lat_max)
        ew_m, ns_m = geodesic_degree_grid_spacing_m(center_lat, dx_deg, dy_deg)
        cell_area_km2 = (ew_m * ns_m) / 1_000_000.0

        for thresh in (1.0, 2.0, 3.0, 5.0):
            res = compute_hydraulically_connected_coastal_screening(
                arr, threshold_m=thresh, cell_area_km2=cell_area_km2
            )
            screening_runs.append(
                {
                    "screening_id": f"{pilot['pilot_coast_id']}_dsm_{int(thresh)}m",
                    "pilot_coast_id": pilot["pilot_coast_id"],
                    "province_code": pilot["province_code"],
                    "dem_tile_name": pilot["tile_name"],
                    "dem_tile_sha256": tile_sha,
                    **res,
                }
            )
        print(
            f"  Pilot [{pilot['pilot_coast_id']}]: 4 thresholds (1/2/3/5 m) screened; "
            f"5 m connected={screening_runs[-1]['connected_low_land_area_km2']} km^2, "
            f"excluded_disconnected={screening_runs[-1]['excluded_disconnected_inland_low_area_km2']} km^2",
            flush=True,
        )

    art_records = [
        _write_json(ART_DIR / "ts5_inundation_readiness.json", readiness),
        _write_json(ART_DIR / "ts5_connected_screening_runs.json", screening_runs),
    ]

    rss_info = get_peak_os_rss_info()
    elapsed_s = round(time.perf_counter() - t0, 2)
    master = {
        "schema_version": "ts5.master_manifest.v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": elapsed_s,
        "peak_os_rss_mib": rss_info["peak_os_rss_mib"],
        "peak_os_rss_measurement_status": rss_info["measurement_status"],
        "external_transfer_bytes": 0,
        "physical_inundation_status": INUNDATION_MODEL_BLOCKED_INPUTS,
        "screening_run_count": len(screening_runs),
        "artifacts": art_records,
    }
    master_rec = _write_json(ART_DIR / "ts5_master_artifact_manifest.json", master)
    print(
        f"TSUNAMI-5 DONE in {elapsed_s}s | Peak RSS={rss_info['peak_os_rss_mib']} MiB | "
        f"Status={INUNDATION_MODEL_BLOCKED_INPUTS} | Screening runs={len(screening_runs)} | Master SHA={master_rec['sha256']}",
        flush=True,
    )


if __name__ == "__main__":
    main()
