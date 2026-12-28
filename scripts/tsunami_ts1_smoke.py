"""TSUNAMI-1 Smoke & Endpoint Discovery Probe (Strict <= 20 MiB budget, TLS verify=True)."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import ssl
import sys
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))

from afet360_api.tsunami.acquisition import (  # noqa: E402
    TransferLedgerEntry,
    TsunamiBudgetLedger,
    configure_cpu_thread_limits,
)

TS1_DIR = ROOT / ".local" / "research" / "tsunami" / "ts1"
LEDGER = TsunamiBudgetLedger(TS1_DIR / "budget_ledger.json", TS1_DIR)

PROBE_TARGETS: list[tuple[str, str, str, int]] = [
    (
        "natural_earth_10m_coastline",
        "HEAD",
        "https://naciscdn.org/naturalearth/10m/physical/ne_10m_coastline.zip",
        0,
    ),
    (
        "natural_earth_10m_lakes",
        "HEAD",
        "https://naciscdn.org/naturalearth/10m/physical/ne_10m_lakes.zip",
        0,
    ),
    (
        "gebco_wms_capabilities",
        "GET",
        "https://wms.gebco.net/mapserv?request=GetCapabilities&service=WMS&version=1.3.0",
        250_000,
    ),
    (
        "gebco_wcs_capabilities",
        "GET",
        "https://wms.gebco.net/mapserv?request=GetCapabilities&service=WCS&version=2.0.1",
        250_000,
    ),
    (
        "gebco_opendap_erddap_coastwatch",
        "GET",
        "https://coastwatch.pfeg.noaa.gov/erddap/griddap/GEBCO_2020.dds",
        50_000,
    ),
    (
        "gebco_ncei_thredds",
        "GET",
        "https://www.ngdc.noaa.gov/thredds/catalog/global/ETOPO2022/15s/15s_bed_elev_netcdf/catalog.xml",
        100_000,
    ),
    (
        "emodnet_wcs_capabilities",
        "GET",
        "https://ows.emodnet-bathymetry.eu/wcs?service=WCS&request=GetCapabilities",
        250_000,
    ),
    (
        "emodnet_tiles_2024_check",
        "HEAD",
        "https://downloads.emodnet-bathymetry.eu/v12/E5_2024.dtm.zip",
        0,
    ),
    (
        "emodnet_tiles_2022_check",
        "HEAD",
        "https://downloads.emodnet-bathymetry.eu/v11/E5_2022.dtm.zip",
        0,
    ),
    (
        "copernicus_dem_glo30_istanbul_tile",
        "HEAD",
        "https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N41_00_E029_00_DEM/Copernicus_DSM_COG_10_N41_00_E029_00_DEM.tif",
        0,
    ),
]


def main() -> None:
    configure_cpu_thread_limits(2)
    TS1_DIR.mkdir(parents=True, exist_ok=True)
    ctx = ssl.create_default_context()
    results: list[dict[str, object]] = []

    for name, method, url, max_bytes in PROBE_TARGETS:
        LEDGER.check_budget_before_transfer("smoke", max_bytes)
        req = urllib.request.Request(
            url,
            method=method,
            headers={"User-Agent": "AFET360-Tsunami-Research/1.0"},
        )
        entry_res: dict[str, object] = {"name": name, "method": method, "url": url}
        try:
            with urllib.request.urlopen(req, timeout=25.0, context=ctx) as resp:
                status = int(getattr(resp, "status", 200))
                cl = resp.headers.get("Content-Length")
                ct = resp.headers.get("Content-Type")
                data = (
                    resp.read(max_bytes) if method == "GET" and max_bytes > 0 else b""
                )
                nbytes = len(data)
                entry_res.update(
                    {
                        "http_status": status,
                        "content_length": cl,
                        "content_type": ct,
                        "bytes_read": nbytes,
                        "snippet": data[:400].decode("utf-8", errors="replace"),
                    }
                )
                LEDGER.record(
                    TransferLedgerEntry(
                        timestamp_utc=datetime.now(timezone.utc).isoformat(),
                        category="smoke",
                        url=url,
                        http_status=status,
                        bytes_transferred=nbytes,
                        status="SMOKE_OK",
                        note=f"{name}: HTTP {status} CL={cl}",
                    )
                )
        except Exception as exc:
            code = getattr(exc, "code", None)
            entry_res.update(
                {
                    "http_status": code,
                    "error": f"{type(exc).__name__}: {exc}",
                    "bytes_read": 0,
                }
            )
            LEDGER.record(
                TransferLedgerEntry(
                    timestamp_utc=datetime.now(timezone.utc).isoformat(),
                    category="smoke",
                    url=url,
                    http_status=int(code) if isinstance(code, int) else None,
                    bytes_transferred=0,
                    status="FAILED_BLOCKED",
                    note=f"{name}: {type(exc).__name__}: {exc}",
                )
            )
        results.append(entry_res)
        print(
            f"[{name}] status={entry_res.get('http_status')} CL={entry_res.get('content_length')} "
            f"bytes={entry_res.get('bytes_read')} err={entry_res.get('error', '')}"
        )

    out_path = TS1_DIR / "smoke_probe_results.json"
    out_path.write_text(
        json.dumps({"results": results, "ledger_summary": LEDGER.summary()}, indent=2),
        encoding="utf-8",
    )
    print("SUMMARY:", json.dumps(LEDGER.summary()))


if __name__ == "__main__":
    main()
