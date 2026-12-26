"""AVALANCHE-1: Controlled Real Acquisition Runner (Smoke Gate + 11 DEM + 3 WorldCover)."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.avalanche.acquisition import (  # noqa: E402
    AV1_DEM_BUDGET_BYTES,
    AV1_SMOKE_GATE_BUDGET_BYTES,
    AV1_TOTAL_BUDGET_BYTES,
    AV1_WORLDCOVER_BUDGET_BYTES,
    check_disk_headroom,
    download_verified_file,
    run_tls_range_smoke_probe,
    save_transfer_ledger,
)

SELECTED_NEW_DEM_TILES: list[tuple[int, int, str]] = [
    (38, 42, "Eastern Anatolia — Van/Bahcesaray/Bitlis (Karabet Pass)"),
    (38, 43, "Eastern Anatolia — Van/Catak/Baskale"),
    (38, 41, "Eastern Anatolia — Bitlis/Mus/Bingol"),
    (37, 43, "Eastern Anatolia — Hakkari (Cilo/Sat)"),
    (37, 44, "Eastern Anatolia — Hakkari East/Yuksekova"),
    (39, 40, "Eastern Anatolia — Bingol/Erzurum/Tunceli"),
    (39, 41, "Eastern Anatolia — Erzurum/Palandoken/Mus"),
    (39, 42, "Eastern Anatolia — Agri/Mus/Van North"),
    (40, 41, "Eastern Black Sea / Kackars — Erzurum/Rize/Artvin"),
    (41, 41, "Eastern Black Sea / Kackars — Rize/Artvin North"),
    (37, 35, "Taurus Mountain Belt — Aladaglar (Nigde/Adana/Kayseri)"),
]

SELECTED_NEW_WC_TILES: list[tuple[int, int, str]] = [
    (36, 42, "ESA WorldCover 2021 10m — Hakkari/Van South/Bahcesaray"),
    (39, 39, "ESA WorldCover 2021 10m — Erzurum/Bayburt/Rize/Kackars/Bingol"),
    (39, 42, "ESA WorldCover 2021 10m — Agri/Kars/Artvin/Van North"),
]


def main() -> None:
    t0 = time.monotonic()
    base_dir = REPO_ROOT / ".local" / "research" / "avalanche" / "av1"
    dem_dir = base_dir / "raw" / "copernicus_dem_glo30"
    wc_dir = base_dir / "raw" / "esa_worldcover_2021"
    check_disk_headroom(base_dir, 900 * 1024 * 1024)

    # 1. Smoke Gate (<= 20 MiB)
    smoke_dem = run_tls_range_smoke_probe(
        "https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N38_00_E042_00_DEM/Copernicus_DSM_COG_10_N38_00_E042_00_DEM.tif",
        source_id="copernicus_dem_glo30",
        range_bytes=1024 * 1024,
    )
    smoke_wc = run_tls_range_smoke_probe(
        "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N39E039_Map.tif",
        source_id="esa_worldcover_10m",
        range_bytes=1024 * 1024,
    )
    smoke_total = int(smoke_dem["bytes_transferred"]) + int(  # type: ignore[arg-type]
        smoke_wc["bytes_transferred"]  # type: ignore[arg-type]
    )
    assert smoke_total <= AV1_SMOKE_GATE_BUDGET_BYTES, "Smoke gate exceeded 20 MiB!"
    print(f"[SMOKE PASS] {smoke_total / (1024 * 1024):.2f} MiB <= 20.00 MiB")

    # 2. Download 11 Copernicus DEM GLO-30 tiles (<= 450 MiB)
    dem_records: list[dict[str, Any]] = []
    dem_bytes = 0
    retry_bytes = 0
    for lat, lon, desc in SELECTED_NEW_DEM_TILES:
        name = f"Copernicus_DSM_COG_10_N{lat:02d}_00_E{lon:03d}_00_DEM"
        url = f"https://copernicus-dem-30m.s3.amazonaws.com/{name}/{name}.tif"
        dest = dem_dir / f"{name}.tif"
        rem = AV1_DEM_BUDGET_BYTES - dem_bytes
        rec = download_verified_file(
            url, dest, source_id="copernicus_dem_glo30", remaining_budget_bytes=rem
        )
        rec["tile_id"] = f"N{lat:02d}E{lon:03d}"
        rec["description"] = desc
        dem_bytes += int(rec["bytes_transferred"]) + int(rec["retry_and_failed_bytes"])  # type: ignore[arg-type]
        retry_bytes += int(rec["retry_and_failed_bytes"])  # type: ignore[arg-type]
        dem_records.append(rec)
        print(
            f"[DEM] {rec['tile_id']} -> {rec['status']} ({int(rec['file_bytes']) / (1024 * 1024):.2f} MiB, sha={str(rec['sha256'])[:12]})"  # type: ignore[arg-type]
        )

    # 3. Download 3 ESA WorldCover 2021 v200 tiles (<= 250 MiB)
    wc_records: list[dict[str, Any]] = []
    wc_bytes = 0
    for lat, lon, desc in SELECTED_NEW_WC_TILES:
        name = f"ESA_WorldCover_10m_2021_v200_N{lat:02d}E{lon:03d}_Map.tif"
        url = (
            f"https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/{name}"
        )
        dest = wc_dir / name
        rem = min(
            AV1_WORLDCOVER_BUDGET_BYTES - wc_bytes,
            AV1_TOTAL_BUDGET_BYTES - (smoke_total + dem_bytes + wc_bytes),
        )
        rec = download_verified_file(
            url, dest, source_id="esa_worldcover_10m", remaining_budget_bytes=rem
        )
        rec["tile_id"] = f"N{lat:02d}E{lon:03d}"
        rec["description"] = desc
        wc_bytes += int(rec["bytes_transferred"]) + int(rec["retry_and_failed_bytes"])  # type: ignore[arg-type]
        retry_bytes += int(rec["retry_and_failed_bytes"])  # type: ignore[arg-type]
        wc_records.append(rec)
        print(
            f"[WC ] {rec['tile_id']} -> {rec['status']} ({int(rec['file_bytes']) / (1024 * 1024):.2f} MiB, sha={str(rec['sha256'])[:12]})"  # type: ignore[arg-type]
        )

    total_new = smoke_total + dem_bytes + wc_bytes
    assert dem_bytes <= AV1_DEM_BUDGET_BYTES
    assert wc_bytes <= AV1_WORLDCOVER_BUDGET_BYTES
    assert total_new <= AV1_TOTAL_BUDGET_BYTES

    ledger = {
        "phase": "AVALANCHE-1",
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": round(time.monotonic() - t0, 2),
        "smoke_gate": {
            "probes": [smoke_dem, smoke_wc],
            "total_bytes": smoke_total,
            "total_mib": round(smoke_total / (1024 * 1024), 4),
            "cap_mib": 20.0,
            "passed": True,
        },
        "copernicus_dem": {
            "tile_count": len(dem_records),
            "transfer_bytes": dem_bytes,
            "transfer_mib": round(dem_bytes / (1024 * 1024), 3),
            "cap_mib": 450.0,
            "records": dem_records,
        },
        "esa_worldcover": {
            "tile_count": len(wc_records),
            "transfer_bytes": wc_bytes,
            "transfer_mib": round(wc_bytes / (1024 * 1024), 3),
            "cap_mib": 250.0,
            "records": wc_records,
        },
        "totals": {
            "total_new_transfer_bytes": total_new,
            "total_new_transfer_mib": round(total_new / (1024 * 1024), 3),
            "retry_and_failed_bytes": retry_bytes,
            "total_cap_mib": 700.0,
            "within_all_budgets": True,
        },
    }
    ledger_path = base_dir / "av1_acquisition_ledger.json"
    ledger_sha = save_transfer_ledger(ledger_path, ledger)
    print(
        json.dumps(
            {
                "ledger_path": str(ledger_path),
                "ledger_sha256": ledger_sha,
                "totals": ledger["totals"],
                "elapsed_seconds": ledger["elapsed_seconds"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
