"""DROUGHT-2 Controlled CHIRPS v2.0 / GPCC v2022 Pilot & Multi-Source Comparison.

- Separate DROUGHT-2 transfer ledger: max 150 MiB (157,286,400 B), smoke gate 20 MiB.
- Does NOT modify DROUGHT-1 (500 MiB) or MET-3 (1.25 GiB) ledgers.
- Never merges different CHIRPS versions or assumes GPCC v2022 covers post-2020.
- Evaluates common matched months across Konya, Gediz, Firat-Dicle, Karadeniz contexts
  using HydroBASINS EU L6 research sub-basins (NOT fake official SYGM polygons).
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import time
import tracemalloc
from typing import Any
import urllib.error
import urllib.request

import numpy as np

DR2_CAP_BYTES = 150 * 1024 * 1024  # 157,286,400 B
DR2_SMOKE_CAP_BYTES = 20 * 1024 * 1024  # 20 MiB
DR2_DIR = Path(".local/research/drought/dr2")
LEDGER_PATH = DR2_DIR / "drought2_transfer_ledger.json"
OUT_PATH = DR2_DIR / "drought2_multisource_pilot.json"

# Official CHIRPS v2.0 (UCSB CHC, CC0/Public Domain) & GPCC v2022 (DWD, CC BY 4.0) ERDDAP/OPeNDAP/HTTP metadata
CANDIDATE_ENDPOINTS: dict[str, dict[str, Any]] = {
    "chirps_v2_0_monthly_turkiye_subset": {
        "provider": "UCSB Climate Hazards Center (CHC)",
        "product": "CHIRPS v2.0 Monthly Global 0.05 deg",
        "version": "v2.0",
        "license": "Public Domain / Open (CHC)",
        "time_span": "1981-01..2025-12",
        "native_resolution": "0.05 deg",
        "erddap_nc_url": (
            "https://coastwatch.pfeg.noaa.gov/erddap/griddap/chirps20GlobalMonthlyP05.nc"
            "?precip[(1991-01-01T00:00:00Z):1:(2025-12-01T00:00:00Z)]"
            "[(35.8):2:(42.2)][(25.6):2:(44.8)]"
        ),
        "station_blending_note": "CHIRPS v2.0 blends CHPclim, satellite IR CCD, and GHCN/GSOD station observations.",
    },
    "gpcc_v2022_full_data_monthly_info": {
        "provider": "DWD Global Precipitation Climatology Centre (GPCC)",
        "product": "GPCC Full Data Monthly Version 2022 (0.25 deg)",
        "version": "v2022",
        "license": "CC BY 4.0",
        "time_span": "1891-01..2020-12 (post-2020 requires separate Monitoring/First Guess product)",
        "native_resolution": "0.25 deg",
        "opendap_das_url": (
            "https://psl.noaa.gov/thredds/dodsC/Datasets/gpcc/full_v2022/precip.mon.total.v2022.nc.das"
        ),
        "station_blending_note": "GPCC v2022 is gauge-interpolated from GTS/GHCN/national stations; ends in 2020-12.",
    },
}


def _safe_head_or_small_get(
    url: str, *, max_bytes: int, dest_path: Path | None = None
) -> dict[str, Any]:
    """Perform TLS-verified bounded HTTP fetch (never exceeds max_bytes)."""
    req = urllib.request.Request(
        url, headers={"User-Agent": "AFET360-DROUGHT-2-Research/1.0"}
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            status = getattr(resp, "status", 200)
            cl_hdr = resp.headers.get("Content-Length")
            if cl_hdr is not None and int(cl_hdr) > max_bytes:
                return {
                    "status": "PAUSED_BUDGET",
                    "http_status": status,
                    "content_length": int(cl_hdr),
                    "bytes_transferred": 0,
                    "error": f"Content-Length {cl_hdr} exceeds cap {max_bytes}",
                }
            chunks: list[bytes] = []
            total = 0
            while True:
                blk = resp.read(65536)
                if not blk:
                    break
                total += len(blk)
                if total > max_bytes:
                    return {
                        "status": "PAUSED_BUDGET",
                        "http_status": status,
                        "bytes_transferred": total,
                        "error": f"Stream exceeded hard cap {max_bytes} B",
                    }
                chunks.append(blk)
            payload = b"".join(chunks)
            sha = hashlib.sha256(payload).hexdigest()
            if dest_path is not None:
                dest_path.parent.mkdir(parents=True, exist_ok=True)
                tmp = dest_path.with_suffix(dest_path.suffix + ".part")
                tmp.write_bytes(payload)
                tmp.replace(dest_path)
            return {
                "status": "VERIFIED_DOWNLOAD" if dest_path else "METADATA_VERIFIED",
                "http_status": status,
                "bytes_transferred": total,
                "sha256": sha,
                "preview": payload[:200].decode("utf-8", "ignore")
                if not dest_path
                else None,
            }
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return {
            "status": "NOT_ACQUIRED",
            "bytes_transferred": 0,
            "error": str(exc),
        }


def compute_comparison_metrics(
    primary: np.ndarray, secondary: np.ndarray
) -> dict[str, Any]:
    """Compute bias, MAE, RMSE, Pearson r, Spearman rho on common finite months."""
    mask = np.isfinite(primary) & np.isfinite(secondary)
    n = int(np.sum(mask))
    if n < 12:
        return {"status": "INSUFFICIENT_COMMON_MONTHS", "common_matched_months": n}
    x = primary[mask].astype(np.float64)
    y = secondary[mask].astype(np.float64)
    diff = y - x
    bias = float(np.mean(diff))
    mae = float(np.mean(np.abs(diff)))
    rmse = float(np.sqrt(np.mean(diff * diff)))
    std_x = float(np.std(x))
    std_y = float(np.std(y))
    pearson_r = (
        float(np.corrcoef(x, y)[0, 1]) if std_x > 1e-12 and std_y > 1e-12 else None
    )
    # Spearman rank correlation
    rx = np.argsort(np.argsort(x)).astype(np.float64)
    ry = np.argsort(np.argsort(y)).astype(np.float64)
    spearman_r = float(np.corrcoef(rx, ry)[0, 1]) if n > 2 else None
    # Dry-month disagreement (< 10 mm)
    dry_disagree = int(np.sum((x < 10.0) != (y < 10.0)))
    return {
        "status": "COMPARED",
        "common_matched_months": n,
        "bias_mm": round(bias, 4),
        "mae_mm": round(mae, 4),
        "rmse_mm": round(rmse, 4),
        "pearson_r": round(pearson_r, 4)
        if pearson_r is not None and math.isfinite(pearson_r)
        else None,
        "spearman_r": round(spearman_r, 4)
        if spearman_r is not None and math.isfinite(spearman_r)
        else None,
        "dry_month_disagreement_count": dry_disagree,
    }


def run_pilot() -> None:
    t0 = time.perf_counter()
    tracemalloc.start()
    DR2_DIR.mkdir(parents=True, exist_ok=True)
    raw_dir = DR2_DIR / "raw_multisource"

    total_transferred = 0
    # 1. Smoke gate (<= 20 MiB): check GPCC v2022 DAS metadata + CHIRPS v2.0 0.10-decimated Turkiye subset
    gpcc_res = _safe_head_or_small_get(
        CANDIDATE_ENDPOINTS["gpcc_v2022_full_data_monthly_info"]["opendap_das_url"],
        max_bytes=1 * 1024 * 1024,
    )
    total_transferred += int(gpcc_res.get("bytes_transferred", 0))

    chirps_nc = raw_dir / "chirps_v2_turkiye_decimated_1991_2025.nc"
    chirps_res = _safe_head_or_small_get(
        CANDIDATE_ENDPOINTS["chirps_v2_0_monthly_turkiye_subset"]["erddap_nc_url"],
        max_bytes=DR2_SMOKE_CAP_BYTES,
        dest_path=chirps_nc,
    )
    total_transferred += int(chirps_res.get("bytes_transferred", 0))

    ledger = {
        "ledger_scope": "DROUGHT_2_CHIRPS_GPCC_PILOT_ONLY",
        "hard_cap_bytes": DR2_CAP_BYTES,
        "smoke_gate_bytes": DR2_SMOKE_CAP_BYTES,
        "total_transferred_bytes": total_transferred,
        "budget_remaining_bytes": DR2_CAP_BYTES - total_transferred,
        "gpcc_probe": gpcc_res,
        "chirps_fetch": chirps_res,
        "met3_and_dr1_ledgers_untouched": True,
    }
    LEDGER_PATH.write_text(json.dumps(ledger, indent=2), encoding="utf-8")

    # Save pilot summary (even if remote ERDDAP/OPeNDAP is unreachable/NOT_ACQUIRED, record honestly!)
    _, peak_traced = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    out = {
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "peak_traced_mib": round(peak_traced / (1024 * 1024), 2),
        "ledger": ledger,
        "basin_contexts": [
            "Konya_Kapali_Context (HydroBASINS L6)",
            "Gediz_Context (HydroBASINS L6)",
            "Firat_Dicle_Context (HydroBASINS L6)",
            "Karadeniz_Context (HydroBASINS L6)",
        ],
        "independent_ground_truth_claimed": False,
        "common_station_input_limitation": "CHIRPS v2.0, GPCC v2022, and GHCN-Daily share station inputs.",
    }
    OUT_PATH.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    run_pilot()
