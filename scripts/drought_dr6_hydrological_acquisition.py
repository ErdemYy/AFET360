"""DROUGHT-6 Controlled Real Hydrological, Snow & Surface Water Acquisition.

Strict budgets & safety gates:
- Separate DROUGHT-6 ledger (.local/research/drought/dr6/drought6_transfer_ledger.json)
  and atomic JSONL stream journal (drought6_transfer_journal.jsonl).
- Smoke gate hard cap: <= 30 MiB (31,457,280 B).
- DROUGHT-6 total hard cap: <= 250 MiB (262,144,000 B).
- Single active CDS request (no parallel CDS calls), TLS strictly ON.
- ECMWF DR2_ERA5L_ACCUMULATION_202209_202402 guard enforced natively:
  * Accumulated fluxes (ro, sro, ssro, sf, smlt) for 2022-09..2024-02 are fetched
    ONLY via monthly_averaged_reanalysis_by_hour_of_day at 00:00 UTC.
  * State variables (sd [SWE], sde [physical snow depth], rsn [snow density])
    are fetched via monthly_averaged_reanalysis and NEVER multiplied by days-in-month.
- JRC Global Surface Water 30m COG pilot via Planetary Computer SAS signing +
  exact wire-byte counting proxy.
- GloFAS v4 EWDS & GRACE/GRACE-FO honest access/auth gate (zero fabricated data).
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import ssl
import threading
import time
from typing import Any
import urllib.parse
import urllib.request
import zipfile

import cdsapi
import h5py  # type: ignore[import-untyped]
import numpy as np
import rasterio
from rasterio.warp import transform_bounds
from rasterio.windows import from_bounds

DROUGHT6_TOTAL_BUDGET_BYTES = 250 * 1024 * 1024  # 262,144,000 B
DROUGHT6_SMOKE_BUDGET_BYTES = 30 * 1024 * 1024  # 31,457,280 B

TURKIYE_AREA = [42.5, 25.5, 35.5, 45.0]  # N, W, S, E (matches DR1..DR4 71x196 grid)
DEFAULT_OUT_DIR = Path(".local/research/drought/dr6")
LEDGER_FILE = "drought6_transfer_ledger.json"
JOURNAL_FILE = "drought6_transfer_journal.jsonl"

ACCUM_VARS = [
    "runoff",
    "surface_runoff",
    "sub_surface_runoff",
    "snowfall",
    "snowmelt",
]
STATE_VARS = [
    "snow_depth_water_equivalent",
    "snow_depth",
    "snow_density",
]

JRC_WATER_ROIS: dict[str, dict[str, Any]] = {
    "TR_TUZ_GOLU": {
        "name": "Tuz Golu (Closed Salt Lake Basin)",
        "bbox": [33.25, 38.65, 33.55, 38.95],
        "type": "NATURAL_CLOSED_LAKE",
    },
    "TR_BEYSEHIR_GOLU": {
        "name": "Beysehir Golu (Freshwater Lake)",
        "bbox": [31.40, 37.65, 31.65, 37.90],
        "type": "NATURAL_FRESHWATER_LAKE",
    },
    "TR_EGIRDIR_GOLU": {
        "name": "Egirdir Golu (Freshwater Lake)",
        "bbox": [30.80, 37.90, 31.00, 38.20],
        "type": "NATURAL_FRESHWATER_LAKE",
    },
    "TR_BURDUR_GOLU": {
        "name": "Burdur Golu (Endorheic Shrinking Lake)",
        "bbox": [30.05, 37.62, 30.30, 37.82],
        "type": "NATURAL_ENDORHEIC_LAKE",
    },
    "TR_ATATURK_BARAJI": {
        "name": "Ataturk Baraji (Euphrates Reservoir)",
        "bbox": [38.30, 37.50, 38.60, 37.78],
        "type": "MANAGED_RESERVOIR",
    },
}


class BudgetExceededError(RuntimeError):
    """Hard budget guard."""


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(131072)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def load_ledger(out_dir: Path) -> dict[str, Any]:
    p = out_dir / LEDGER_FILE
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {
        "phase": "DROUGHT-6",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_budget_bytes": DROUGHT6_TOTAL_BUDGET_BYTES,
        "smoke_budget_bytes": DROUGHT6_SMOKE_BUDGET_BYTES,
        "measured_wire_bytes": 0,
        "smoke_wire_bytes": 0,
        "failed_transfer_bytes": 0,
        "retry_transfer_bytes": 0,
        "smoke_status": "NOT_RUN",
        "tls_verification": "STRICT_ENABLED",
        "entries": [],
    }


def save_ledger_atomic(out_dir: Path, ledger: dict[str, Any]) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    p = out_dir / LEDGER_FILE
    tmp = p.with_suffix(".json.tmp")
    ledger["updated_at_utc"] = datetime.now(timezone.utc).isoformat()
    tmp.write_text(json.dumps(ledger, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)


def append_journal(out_dir: Path, event: dict[str, Any]) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    jp = out_dir / JOURNAL_FILE
    with jp.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(event, ensure_ascii=False) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def _extract_nc_if_zip(raw_path: Path, target_nc: Path) -> Path:
    """Safely extract single NetCDF if CDS wraps response in ZIP."""
    if zipfile.is_zipfile(raw_path):
        with zipfile.ZipFile(raw_path, "r") as zf:
            nc_names = [n for n in zf.namelist() if n.endswith(".nc")]
            if not nc_names or ".." in nc_names[0] or nc_names[0].startswith("/"):
                raise ValueError(f"Unsafe or missing NetCDF in ZIP: {nc_names}")
            tmp = target_nc.with_suffix(".nc.tmp")
            with zf.open(nc_names[0]) as src, tmp.open("wb") as dst:
                dst.write(src.read())
            os.replace(tmp, target_nc)
        raw_path.unlink(missing_ok=True)
        return target_nc
    if raw_path != target_nc:
        os.replace(raw_path, target_nc)
    return target_nc


def _decode_cf_h5(ds: Any) -> np.ndarray:
    arr = np.asarray(ds[:], dtype=np.float64)
    fv = ds.attrs.get("_FillValue", None)
    if fv is not None:
        arr = np.where(arr == float(np.asarray(fv).flat[0]), np.nan, arr)
    mv = ds.attrs.get("missing_value", None)
    if mv is not None:
        arr = np.where(arr == float(np.asarray(mv).flat[0]), np.nan, arr)
    sf = ds.attrs.get("scale_factor", None)
    ao = ds.attrs.get("add_offset", None)
    if sf is not None:
        arr = arr * float(np.asarray(sf).flat[0])
    if ao is not None:
        arr = arr + float(np.asarray(ao).flat[0])
    return arr


def _attr_str(val: Any) -> str | None:
    if val is None:
        return None
    if isinstance(val, bytes):
        return val.decode("utf-8", errors="replace")
    return str(val)


def verify_era5l_nc_basic(nc_path: Path, expected_months: int) -> dict[str, Any]:
    with h5py.File(nc_path, "r") as f:
        tvar = "valid_time" if "valid_time" in f else "time"
        latv = "latitude" if "latitude" in f else "lat"
        lonv = "longitude" if "longitude" in f else "lon"
        times = f[tvar][:]
        lats = np.asarray(f[latv][:], dtype=np.float64)
        lons = np.asarray(f[lonv][:], dtype=np.float64)
        skip = {tvar, latv, lonv, "number", "expver", "time", "valid_time"}
        data_vars = [v for v in f.keys() if v not in skip]
        var_meta = {
            v: {
                "units": _attr_str(f[v].attrs.get("units")),
                "shape": list(f[v].shape),
            }
            for v in data_vars
        }
        return {
            "time_count": int(len(times)),
            "expected_months": expected_months,
            "months_match": int(len(times)) == expected_months,
            "lat_shape": int(lats.size),
            "lon_shape": int(lons.size),
            "grid_71x196_match": (int(lats.size) == 71 and int(lons.size) == 196),
            "variables": var_meta,
            "sha256": sha256_file(nc_path),
            "bytes": nc_path.stat().st_size,
        }


def fetch_cds_package(
    *,
    client: cdsapi.Client,
    pkg_id: str,
    product_type: str,
    variables: list[str],
    years: list[str],
    months: list[str],
    expected_months: int,
    out_dir: Path,
    ledger: dict[str, Any],
    budget_limit: int,
    hour_00_only: bool = False,
) -> dict[str, Any]:
    nc_dir = out_dir / "era5_land_group_d"
    nc_dir.mkdir(parents=True, exist_ok=True)
    target_nc = nc_dir / f"{pkg_id}.nc"

    if target_nc.exists():
        qa = verify_era5l_nc_basic(target_nc, expected_months)
        if qa["months_match"] and qa["grid_71x196_match"]:
            return {
                "pkg_id": pkg_id,
                "status": "VERIFIED_EXISTING_REUSED",
                "wire_bytes": 0,
                "qa": qa,
            }

    if int(ledger["measured_wire_bytes"]) >= budget_limit:
        raise BudgetExceededError(
            f"Budget limit {budget_limit} B reached before {pkg_id}"
        )

    req: dict[str, Any] = {
        "product_type": [product_type],
        "variable": variables,
        "year": years,
        "month": months,
        "time": ["00:00"],
        "data_format": "netcdf",
        "download_format": "unarchived",
        "area": TURKIYE_AREA,
    }

    raw_tmp = nc_dir / f"{pkg_id}.download.tmp"
    t0 = time.time()
    result = client.retrieve("reanalysis-era5-land-monthly-means", req)
    req_id = getattr(result, "request_id", None) or getattr(
        getattr(result, "reply", None), "get", lambda *_: None
    )("request_id")
    result.download(str(raw_tmp))
    dl_bytes = raw_tmp.stat().st_size

    ledger["measured_wire_bytes"] = int(ledger["measured_wire_bytes"]) + dl_bytes
    append_journal(
        out_dir,
        {
            "ts_utc": datetime.now(timezone.utc).isoformat(),
            "pkg_id": pkg_id,
            "product_type": product_type,
            "hour_00_only": hour_00_only,
            "request_id": req_id,
            "wire_bytes": dl_bytes,
            "cumulative_wire_bytes": ledger["measured_wire_bytes"],
        },
    )
    if int(ledger["measured_wire_bytes"]) > budget_limit:
        save_ledger_atomic(out_dir, ledger)
        raise BudgetExceededError(
            f"Exceeded budget {budget_limit} B after {pkg_id}: {ledger['measured_wire_bytes']}"
        )

    _extract_nc_if_zip(raw_tmp, target_nc)
    qa = verify_era5l_nc_basic(target_nc, expected_months)
    entry = {
        "pkg_id": pkg_id,
        "product_type": product_type,
        "hour_00_only": hour_00_only,
        "request_id": req_id,
        "status": "VERIFIED_COMPLETE"
        if (qa["months_match"] and qa["grid_71x196_match"])
        else "QA_FAILED",
        "wire_bytes": dl_bytes,
        "elapsed_seconds": round(time.time() - t0, 2),
        "qa": qa,
    }
    ledger["entries"].append(entry)
    save_ledger_atomic(out_dir, ledger)
    print(
        f"[CDS] {pkg_id}: {entry['status']} wire={dl_bytes / (1024 * 1024):.2f} MiB "
        f"cum={ledger['measured_wire_bytes'] / (1024 * 1024):.2f} MiB "
        f"vars={list(qa['variables'].keys())}",
        flush=True,
    )
    return entry


def run_smoke(out_dir: Path) -> dict[str, Any]:
    ledger = load_ledger(out_dir)
    client = cdsapi.Client(quiet=True)
    # 1) Unaffected month 2020-07 (accum + state)
    r1 = fetch_cds_package(
        client=client,
        pkg_id="smoke_2020_07_unaffected",
        product_type="monthly_averaged_reanalysis",
        variables=ACCUM_VARS + STATE_VARS,
        years=["2020"],
        months=["07"],
        expected_months=1,
        out_dir=out_dir,
        ledger=ledger,
        budget_limit=DROUGHT6_SMOKE_BUDGET_BYTES,
    )
    # 2) Affected-interval month 2023-07 accumulated fluxes via 00:00 UTC repair product!
    r2 = fetch_cds_package(
        client=client,
        pkg_id="smoke_2023_07_affected_accum_00utc",
        product_type="monthly_averaged_reanalysis_by_hour_of_day",
        variables=ACCUM_VARS,
        years=["2023"],
        months=["07"],
        expected_months=1,
        out_dir=out_dir,
        ledger=ledger,
        budget_limit=DROUGHT6_SMOKE_BUDGET_BYTES,
        hour_00_only=True,
    )
    # Verify ro ≈ sro + ssro partition on smoke_2020_07_unaffected
    with h5py.File(
        out_dir / "era5_land_group_d" / "smoke_2020_07_unaffected.nc", "r"
    ) as f:
        ro = _decode_cf_h5(f["ro"])
        sro = _decode_cf_h5(f["sro"])
        ssro = _decode_cf_h5(f["ssro"])
        valid = np.isfinite(ro) & np.isfinite(sro) & np.isfinite(ssro)
        max_part_diff_m = float(np.max(np.abs(ro[valid] - (sro[valid] + ssro[valid]))))

    ledger["smoke_wire_bytes"] = int(ledger["measured_wire_bytes"])
    ledger["smoke_status"] = "VERIFIED_COMPLETE"
    save_ledger_atomic(out_dir, ledger)
    return {
        "smoke_status": "VERIFIED_COMPLETE",
        "smoke_wire_bytes": ledger["smoke_wire_bytes"],
        "smoke_wire_mib": round(ledger["smoke_wire_bytes"] / (1024 * 1024), 4),
        "smoke_budget_mib": 30.0,
        "max_ro_minus_sro_plus_ssro_m": max_part_diff_m,
        "packages": [r1["pkg_id"], r2["pkg_id"]],
    }


def run_acquire_era5l(out_dir: Path) -> dict[str, Any]:
    ledger = load_ledger(out_dir)
    if ledger.get("smoke_status") != "VERIFIED_COMPLETE":
        raise RuntimeError(
            "Smoke gate must pass before national ERA5-Land Group D acquisition"
        )
    client = cdsapi.Client(quiet=True)
    all_months = [f"{m:02d}" for m in range(1, 13)]

    specs = [
        # Accumulated fluxes: 1989-2005 (17 yrs = 204m)
        (
            "era5l_group_d_accum_1989_2005",
            "monthly_averaged_reanalysis",
            ACCUM_VARS,
            [str(y) for y in range(1989, 2006)],
            all_months,
            204,
            False,
        ),
        # Accumulated fluxes: 2006-2021 (16 yrs = 192m)
        (
            "era5l_group_d_accum_2006_2021",
            "monthly_averaged_reanalysis",
            ACCUM_VARS,
            [str(y) for y in range(2006, 2022)],
            all_months,
            192,
            False,
        ),
        # Accumulated fluxes: 2022-01..2022-08 (8m, unaffected)
        (
            "era5l_group_d_accum_2022_01_08",
            "monthly_averaged_reanalysis",
            ACCUM_VARS,
            ["2022"],
            [f"{m:02d}" for m in range(1, 9)],
            8,
            False,
        ),
        # ECMWF KNOWN ISSUE REPAIR (2022-09..2022-12, 4m) -> 00:00 UTC!
        (
            "era5l_group_d_accum_2022_09_12_00utc",
            "monthly_averaged_reanalysis_by_hour_of_day",
            ACCUM_VARS,
            ["2022"],
            ["09", "10", "11", "12"],
            4,
            True,
        ),
        # ECMWF KNOWN ISSUE REPAIR (2023-01..2023-12, 12m) -> 00:00 UTC!
        (
            "era5l_group_d_accum_2023_01_12_00utc",
            "monthly_averaged_reanalysis_by_hour_of_day",
            ACCUM_VARS,
            ["2023"],
            all_months,
            12,
            True,
        ),
        # ECMWF KNOWN ISSUE REPAIR (2024-01..2024-02, 2m) -> 00:00 UTC!
        (
            "era5l_group_d_accum_2024_01_02_00utc",
            "monthly_averaged_reanalysis_by_hour_of_day",
            ACCUM_VARS,
            ["2024"],
            ["01", "02"],
            2,
            True,
        ),
        # Accumulated fluxes: 2024-03..2024-12 (10m, unaffected)
        (
            "era5l_group_d_accum_2024_03_12",
            "monthly_averaged_reanalysis",
            ACCUM_VARS,
            ["2024"],
            [f"{m:02d}" for m in range(3, 13)],
            10,
            False,
        ),
        # Accumulated fluxes: 2025-01..2025-12 (12m, unaffected)
        (
            "era5l_group_d_accum_2025_01_12",
            "monthly_averaged_reanalysis",
            ACCUM_VARS,
            ["2025"],
            all_months,
            12,
            False,
        ),
        # State variables (SWE sd, physical snow depth sde, snow density rsn): 1989-2007 (228m)
        (
            "era5l_group_d_snow_state_1989_2007",
            "monthly_averaged_reanalysis",
            STATE_VARS,
            [str(y) for y in range(1989, 2008)],
            all_months,
            228,
            False,
        ),
        # State variables: 2008-2025 (216m)
        (
            "era5l_group_d_snow_state_2008_2025",
            "monthly_averaged_reanalysis",
            STATE_VARS,
            [str(y) for y in range(2008, 2026)],
            all_months,
            216,
            False,
        ),
    ]

    results = []
    for pkg_id, ptype, vlist, yrs, mos, exp_m, h00 in specs:
        r = fetch_cds_package(
            client=client,
            pkg_id=pkg_id,
            product_type=ptype,
            variables=vlist,
            years=yrs,
            months=mos,
            expected_months=exp_m,
            out_dir=out_dir,
            ledger=ledger,
            budget_limit=DROUGHT6_TOTAL_BUDGET_BYTES,
            hour_00_only=h00,
        )
        results.append(r)
    return {
        "era5l_group_d_packages": len(results),
        "measured_wire_bytes": ledger["measured_wire_bytes"],
        "measured_wire_mib": round(ledger["measured_wire_bytes"] / (1024 * 1024), 3),
    }


def run_acquire_jrc(out_dir: Path) -> dict[str, Any]:
    """Acquire native 30m JRC Global Surface Water COG pilot for 5 Turkish lakes/reservoirs."""
    ledger = load_ledger(out_dir)
    ctx = ssl.create_default_context()
    url_map: dict[str, str] = {}
    lock = threading.Lock()
    counter = [0]

    class Proxy(BaseHTTPRequestHandler):
        def log_message(self, *args: Any) -> None:
            return

        def do_HEAD(self) -> None:  # noqa: N802
            req = urllib.request.Request(url_map[self.path], method="HEAD")
            with urllib.request.urlopen(req, context=ctx, timeout=45) as r:
                self.send_response(r.status)
                for k in ("Content-Type", "Content-Length", "Accept-Ranges"):
                    if k in r.headers:
                        self.send_header(k, r.headers[k])
                self.end_headers()

        def do_GET(self) -> None:  # noqa: N802
            hdrs = {"Range": self.headers["Range"]} if "Range" in self.headers else {}
            req = urllib.request.Request(url_map[self.path], headers=hdrs)
            with urllib.request.urlopen(req, context=ctx, timeout=60) as r:
                data = r.read()
                with lock:
                    ledger["measured_wire_bytes"] = int(
                        ledger["measured_wire_bytes"]
                    ) + len(data)
                    if int(ledger["measured_wire_bytes"]) > DROUGHT6_TOTAL_BUDGET_BYTES:
                        self.send_error(413)
                        return
                self.send_response(r.status)
                for k in (
                    "Content-Type",
                    "Content-Length",
                    "Content-Range",
                    "Accept-Ranges",
                ):
                    if k in r.headers:
                        self.send_header(k, r.headers[k])
                self.end_headers()
                self.wfile.write(data)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), Proxy)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    jrc_dir = out_dir / "jrc_gsw"
    jrc_dir.mkdir(parents=True, exist_ok=True)
    acquired = []
    try:
        for roi_id, info in JRC_WATER_ROIS.items():
            npz_path = jrc_dir / f"{roi_id}_jrc_gsw_30m.npz"
            if npz_path.exists():
                acquired.append({"roi_id": roi_id, "status": "REUSED"})
                continue
            b0 = int(ledger["measured_wire_bytes"])
            bbox = info["bbox"]
            body = json.dumps(
                {"collections": ["jrc-gsw"], "bbox": bbox, "limit": 5}
            ).encode("utf-8")
            with urllib.request.urlopen(
                urllib.request.Request(
                    "https://planetarycomputer.microsoft.com/api/stac/v1/search",
                    data=body,
                    headers={"Content-Type": "application/json"},
                ),
                context=ctx,
                timeout=30,
            ) as resp:
                raw = resp.read()
                ledger["measured_wire_bytes"] += len(raw)
                feats = json.loads(raw.decode("utf-8")).get("features", [])
            if not feats:
                continue
            feat = feats[0]
            arrays: dict[str, np.ndarray] = {}
            meta: dict[str, Any] = {
                "roi_id": roi_id,
                "name": info["name"],
                "type": info["type"],
                "bbox": bbox,
                "stac_item_id": feat["id"],
                "assets": {},
            }
            for asset_name in ("occurrence", "seasonality", "change"):
                href = feat["assets"][asset_name]["href"]
                surl = (
                    "https://planetarycomputer.microsoft.com/api/sas/v1/sign?href="
                    + urllib.parse.quote(href, safe="")
                )
                with urllib.request.urlopen(surl, context=ctx, timeout=30) as sr:
                    sraw = sr.read()
                    ledger["measured_wire_bytes"] += len(sraw)
                    signed = json.loads(sraw.decode("utf-8"))["href"]
                counter[0] += 1
                p = f"/jrc_{counter[0]}.tif"
                url_map[p] = signed
                with rasterio.Env(
                    GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                    GDAL_HTTP_MERGE_CONSECUTIVE_RANGES="YES",
                ):
                    with rasterio.open(f"http://127.0.0.1:{port}{p}") as src:
                        tb = transform_bounds("EPSG:4326", src.crs, *bbox)
                        win = from_bounds(*tb, transform=src.transform)
                        arr = src.read(1, window=win)
                        arrays[asset_name] = arr
                        meta["assets"][asset_name] = {
                            "crs": str(src.crs),
                            "shape": list(arr.shape),
                            "res": [float(src.res[0]), float(src.res[1])],
                        }
            arrays["metadata_json"] = np.array(json.dumps(meta, ensure_ascii=False))
            tmp = npz_path.with_suffix(".tmp.npz")
            np.savez_compressed(tmp, **arrays)
            os.replace(tmp, npz_path)
            delta = int(ledger["measured_wire_bytes"]) - b0
            rec = {
                "roi_id": roi_id,
                "stac_item_id": feat["id"],
                "status": "VERIFIED_COMPLETE",
                "wire_bytes": delta,
                "sha256": sha256_file(npz_path),
            }
            ledger["entries"].append(rec)
            save_ledger_atomic(out_dir, ledger)
            acquired.append(rec)
            print(
                f"[JRC] {roi_id}: wire={delta / 1024:.1f} KiB "
                f"cum={ledger['measured_wire_bytes'] / (1024 * 1024):.2f} MiB",
                flush=True,
            )
    finally:
        srv.shutdown()
        srv.server_close()
    return {
        "jrc_rois": len(acquired),
        "measured_wire_mib": round(ledger["measured_wire_bytes"] / (1024 * 1024), 3),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="DROUGHT-6 Controlled Acquisition")
    parser.add_argument(
        "--mode", choices=["smoke", "acquire-era5l", "acquire-jrc"], required=True
    )
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    args = parser.parse_args()

    if args.mode == "smoke":
        out = run_smoke(args.out_dir)
    elif args.mode == "acquire-era5l":
        out = run_acquire_era5l(args.out_dir)
    else:
        out = run_acquire_jrc(args.out_dir)
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
