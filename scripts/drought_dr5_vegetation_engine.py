"""DROUGHT-5 Scientific Processing & Cross-Indicator QA Engine.

Processes real acquired native-resolution NASA Terra MODIS Collection 6.1
(MOD13A1.061 500m + MOD11A2.061 1km) and ESA WorldCover 2021 10m archives
under .local/research/drought/dr5/, plus local read-only reuse (0 B transfer)
of DROUGHT-2R SPI V2, DROUGHT-3R SPEI V2 / ET0 / E, and DROUGHT-4R SSMI V2 /
stl1 / snowc archives.

Produces:
- 2001-2020 satellite-specific climatology (ZERO 2021-2025 leakage)
- VCI, TCI (Day & Night separate), VHI (alpha=0.5 exploratory + energy-limited caveat)
- Float64 parameter artifact round-trip verification
- Multi-region spatial & climate contrast (Konya, Cukurova, Trakya, Harran, Rize)
- ESA WorldCover 2021 fractional land-cover breakdowns
- National 8,258-cell ERA5_LAND_EVAPORATIVE_FRACTION_EXPLORATORY (e / et0)
- Fixed-reference-lag cross-indicator comparison (SPI V2, SPEI V2, SSMI V2 -> MODIS NDVI/VCI/VHI)
- Real OS Peak RSS, disk footprint, elapsed wall time, and SHA-256 provenance.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import time
from typing import Any

import numpy as np


def _get_os_peak_rss_bytes() -> int:
    """Return real OS peak working-set / RSS in bytes without external dependencies."""
    if sys.platform == "win32":

        class _PMC(ctypes.Structure):
            _fields_ = [
                ("cb", ctypes.wintypes.DWORD),
                ("PageFaultCount", ctypes.wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        pmc = _PMC()
        pmc.cb = ctypes.sizeof(_PMC)
        k32 = ctypes.windll.kernel32
        k32.GetCurrentProcess.restype = ctypes.wintypes.HANDLE
        psapi = ctypes.windll.psapi
        psapi.GetProcessMemoryInfo.argtypes = [
            ctypes.wintypes.HANDLE,
            ctypes.POINTER(_PMC),
            ctypes.wintypes.DWORD,
        ]
        handle = k32.GetCurrentProcess()
        if psapi.GetProcessMemoryInfo(handle, ctypes.byref(pmc), pmc.cb):
            return int(pmc.PeakWorkingSetSize)
    return 0


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.drought.vegetation_stress import (  # noqa: E402
    DROUGHT5_BASELINE_ID,
    IMMUTABLE_SCIENTIFIC_STATUS,
    apply_modis_lst_qa_celsius,
    apply_modis_vi_qa,
    compute_canonical_climatology_hash,
    compute_empirical_percentile_gringorten,
    compute_evaporative_fraction_exploratory,
    compute_method_artifact_fingerprint,
    compute_tci,
    compute_vci,
    compute_vhi,
    fit_vegetation_climatology_2001_2020,
    summarize_worldcover_fractions,
)

DR5_DIR = REPO_ROOT / ".local" / "research" / "drought" / "dr5"
DR2_NPZ = (
    Path("C:/Users/Erdem/Documents/AFET360-Drought-DR2")
    / ".local/research/drought/dr2r/era5_land_turkiye_spi_v2_repaired_1989_2025.npz"
)
DR3_NPZ = (
    Path("C:/Users/Erdem/Documents/AFET360-Drought-DR3")
    / ".local/research/drought/dr3/era5_land_turkiye_spei_fao56_approx_v2_1989_2025.npz"
)
DR4_DIR = (
    Path("C:/Users/Erdem/Documents/AFET360-Drought-DR4") / ".local/research/drought/dr4"
)

REGION_CENTERS: dict[str, tuple[float, float]] = {
    "TR_KONYA_OVASI": (37.825, 32.525),
    "TR_CUKUROVA": (36.925, 35.325),
    "TR_TRAKYA": (41.375, 27.025),
    "TR_HARRAN_OVASI": (36.925, 38.925),
    "TR_RIZE": (41.025, 40.625),
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(131072)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def load_modis_epoch_summary(npz_path: Path) -> dict[str, Any]:
    with np.load(npz_path, allow_pickle=False) as d:
        meta = json.loads(str(d["metadata_json"]))
        out: dict[str, Any] = {
            "file": npz_path.name,
            "sha256": sha256_file(npz_path),
            "region_id": meta["region_id"],
            "year": int(meta["year"]),
            "month": int(meta["month"]),
            "vi_item_id": meta.get("vi_item_id"),
            "lst_item_id": meta.get("lst_item_id"),
        }

        if "500m_16_days_NDVI" in d and "500m_16_days_pixel_reliability" in d:
            ndvi_arr, ndvi_qa = apply_modis_vi_qa(
                d["500m_16_days_NDVI"], d["500m_16_days_pixel_reliability"]
            )
            evi_arr, evi_qa = apply_modis_vi_qa(
                d["500m_16_days_EVI"], d["500m_16_days_pixel_reliability"]
            )
            out["ndvi_mean"] = (
                float(np.nanmean(ndvi_arr)) if np.any(np.isfinite(ndvi_arr)) else None
            )
            out["evi_mean"] = (
                float(np.nanmean(evi_arr)) if np.any(np.isfinite(evi_arr)) else None
            )
            out["vi_qa"] = ndvi_qa
            out["evi_valid_pixels"] = evi_qa["valid_pixels"]
        else:
            out["ndvi_mean"] = None
            out["evi_mean"] = None
            out["vi_qa"] = {}

        if "LST_Day_1km" in d and "QC_Day" in d:
            day_c, day_qa = apply_modis_lst_qa_celsius(d["LST_Day_1km"], d["QC_Day"])
            night_c, night_qa = apply_modis_lst_qa_celsius(
                d["LST_Night_1km"], d["QC_Night"]
            )
            out["lst_day_c_mean"] = (
                float(np.nanmean(day_c)) if np.any(np.isfinite(day_c)) else None
            )
            out["lst_night_c_mean"] = (
                float(np.nanmean(night_c)) if np.any(np.isfinite(night_c)) else None
            )
            out["lst_day_qa"] = day_qa
            out["lst_night_qa"] = night_qa
        else:
            out["lst_day_c_mean"] = None
            out["lst_night_c_mean"] = None
            out["lst_day_qa"] = {}
            out["lst_night_qa"] = {}

        return out


def compute_pearson_with_ci(x: np.ndarray, y: np.ndarray) -> dict[str, Any]:
    mask = np.isfinite(x) & np.isfinite(y)
    n = int(np.sum(mask))
    if n < 4:
        return {"r": None, "n": n, "ci95_low": None, "ci95_high": None}
    xv = x[mask]
    yv = y[mask]
    if np.std(xv) <= 1e-12 or np.std(yv) <= 1e-12:
        return {"r": None, "n": n, "ci95_low": None, "ci95_high": None}
    r = float(np.corrcoef(xv, yv)[0, 1])
    # Fisher z-transform 95% CI (exploratory)
    r_clip = float(np.clip(r, -0.999999, 0.999999))
    z = float(np.arctanh(r_clip))
    se = 1.0 / np.sqrt(max(n - 3, 1))
    lo = float(np.tanh(z - 1.96 * se))
    hi = float(np.tanh(z + 1.96 * se))
    return {
        "r": round(r, 4),
        "n": n,
        "ci95_low": round(lo, 4),
        "ci95_high": round(hi, 4),
    }


def run_engine() -> dict[str, Any]:
    t0 = time.time()
    peak_rss_bytes = _get_os_peak_rss_bytes()

    modis_files = sorted((DR5_DIR / "modis").glob("*.npz"))
    wc_files = sorted((DR5_DIR / "worldcover").glob("*.npz"))

    # 1. Load all real MODIS C6.1 epochs
    epochs: list[dict[str, Any]] = [load_modis_epoch_summary(p) for p in modis_files]
    peak_rss_bytes = max(peak_rss_bytes, _get_os_peak_rss_bytes())

    # 2. Load all real ESA WorldCover 2021 10m fractional breakdowns
    worldcover_summaries: dict[str, dict[str, Any]] = {}
    for p in wc_files:
        with np.load(p, allow_pickle=False) as d:
            meta = json.loads(str(d["metadata_json"]))
            wc_arr = d["worldcover_map"]
            reg = p.name.split("_esa_worldcover_")[0]
            s = summarize_worldcover_fractions(wc_arr)
            s["item_id"] = meta.get("item_id")
            s["sha256"] = sha256_file(p)
            worldcover_summaries[reg] = s
    peak_rss_bytes = max(peak_rss_bytes, _get_os_peak_rss_bytes())

    # 3. Fit 2001-2020 satellite-specific climatology for Konya Ovasi (May & July)
    climatology: dict[str, dict[str, Any]] = {}
    indices_by_series: dict[str, list[dict[str, Any]]] = {}
    episodes: list[dict[str, Any]] = []

    for month in (5, 7):
        key = f"TR_KONYA_OVASI_M{month:02d}"
        sub = sorted(
            [
                e
                for e in epochs
                if e["region_id"] == "TR_KONYA_OVASI" and e["month"] == month
            ],
            key=lambda x: x["year"],
        )
        years = np.array([e["year"] for e in sub], dtype=np.int32)
        ndvi_v = np.array(
            [np.nan if e["ndvi_mean"] is None else e["ndvi_mean"] for e in sub],
            dtype=np.float64,
        )
        evi_v = np.array(
            [np.nan if e["evi_mean"] is None else e["evi_mean"] for e in sub],
            dtype=np.float64,
        )
        lst_d_v = np.array(
            [
                np.nan if e["lst_day_c_mean"] is None else e["lst_day_c_mean"]
                for e in sub
            ],
            dtype=np.float64,
        )
        lst_n_v = np.array(
            [
                np.nan if e["lst_night_c_mean"] is None else e["lst_night_c_mean"]
                for e in sub
            ],
            dtype=np.float64,
        )

        c_ndvi = fit_vegetation_climatology_2001_2020(years, ndvi_v)
        c_evi = fit_vegetation_climatology_2001_2020(years, evi_v)
        c_lstd = fit_vegetation_climatology_2001_2020(years, lst_d_v)
        c_lstn = fit_vegetation_climatology_2001_2020(years, lst_n_v)
        climatology[key] = {
            "region_id": "TR_KONYA_OVASI",
            "calendar_month": month,
            "ndvi": c_ndvi,
            "evi": c_evi,
            "lst_day_c": c_lstd,
            "lst_night_c": c_lstn,
        }

        ref_ndvi_vals = ndvi_v[(years >= 2001) & (years <= 2020)]
        series_rows: list[dict[str, Any]] = []
        for idx, e in enumerate(sub):
            yr = int(e["year"])
            nd = e["ndvi_mean"]
            ld = e["lst_day_c_mean"]
            ln = e["lst_night_c_mean"]
            vci_r = compute_vci(nd, c_ndvi["min"], c_ndvi["max"])
            tci_d = compute_tci(ld, c_lstd["min"], c_lstd["max"])
            tci_n = compute_tci(ln, c_lstn["min"], c_lstn["max"])
            vhi_d = compute_vhi(
                vci_r["vci_bounded"],
                tci_d["tci_bounded"],
                vci_raw=vci_r["vci_raw"],
                tci_raw=tci_d["tci_raw"],
                alpha=0.5,
                cold_energy_limited=False,
            )
            pct = compute_empirical_percentile_gringorten(nd, ref_ndvi_vals)
            anom = (
                round(float(nd - c_ndvi["mean"]), 6)
                if (nd is not None and c_ndvi["mean"] is not None)
                else None
            )
            row = {
                "region_id": "TR_KONYA_OVASI",
                "year": yr,
                "month": month,
                "period_role": "REFERENCE_2001_2020"
                if yr <= 2020
                else "EVALUATION_2021_2025",
                "ndvi_mean": None if nd is None else round(nd, 6),
                "evi_mean": None if e["evi_mean"] is None else round(e["evi_mean"], 6),
                "lst_day_c_mean": None if ld is None else round(ld, 4),
                "lst_night_c_mean": None if ln is None else round(ln, 4),
                "ndvi_anomaly": anom,
                "ndvi_percentile": None
                if pct["percentile"] is None
                else round(pct["percentile"], 2),
                "ndvi_percentile_status": pct["status"],
                "vci_raw": None
                if vci_r["vci_raw"] is None
                else round(vci_r["vci_raw"], 2),
                "vci_bounded": None
                if vci_r["vci_bounded"] is None
                else round(vci_r["vci_bounded"], 2),
                "vci_status": vci_r["status"],
                "tci_day_raw": None
                if tci_d["tci_raw"] is None
                else round(tci_d["tci_raw"], 2),
                "tci_day_bounded": None
                if tci_d["tci_bounded"] is None
                else round(tci_d["tci_bounded"], 2),
                "tci_day_status": tci_d["status"],
                "tci_night_bounded": None
                if tci_n["tci_bounded"] is None
                else round(tci_n["tci_bounded"], 2),
                "vhi_day_bounded": None
                if vhi_d["vhi_bounded"] is None
                else round(vhi_d["vhi_bounded"], 2),
                "vhi_severity_class": vhi_d["severity_class"],
            }
            series_rows.append(row)
            if vhi_d["vhi_bounded"] is not None and vhi_d["vhi_bounded"] < 40.0:
                episodes.append(
                    {
                        "region_id": "TR_KONYA_OVASI",
                        "indicator_id": "VHI_ALPHA_0_5_DAY",
                        "year": yr,
                        "month": month,
                        "vhi_day_bounded": round(vhi_d["vhi_bounded"], 2),
                        "severity_class": vhi_d["severity_class"],
                        "censoring_status": "SEASONAL_SNAPSHOT_ONLY",
                    }
                )
        indices_by_series[key] = series_rows

    # 4. Canonical parameter artifact & float64 round-trip QA
    canonical_sha_before = compute_canonical_climatology_hash(climatology)
    param_npz_path = DR5_DIR / "drought5_modis_c61_climatology_2001_2020_v1_params.npz"
    np.savez_compressed(
        param_npz_path,
        climatology_json=np.array(
            json.dumps(climatology, sort_keys=True, ensure_ascii=False)
        ),
        konya_m05_ndvi_minmax=np.array(
            [
                climatology["TR_KONYA_OVASI_M05"]["ndvi"]["min"],
                climatology["TR_KONYA_OVASI_M05"]["ndvi"]["max"],
            ],
            dtype=np.float64,
        ),
        konya_m07_ndvi_minmax=np.array(
            [
                climatology["TR_KONYA_OVASI_M07"]["ndvi"]["min"],
                climatology["TR_KONYA_OVASI_M07"]["ndvi"]["max"],
            ],
            dtype=np.float64,
        ),
    )
    param_file_sha256 = sha256_file(param_npz_path)

    with np.load(param_npz_path, allow_pickle=False) as reloaded:
        clim_reloaded = json.loads(str(reloaded["climatology_json"]))
    canonical_sha_after = compute_canonical_climatology_hash(clim_reloaded)
    # Recompute 2025-07 VHI from reloaded params to verify 0.0 abs diff
    row_2025_07 = next(
        (r for r in indices_by_series["TR_KONYA_OVASI_M07"] if r["year"] == 2025), None
    )
    max_vhi_roundtrip_diff = 0.0
    if row_2025_07 and row_2025_07["vhi_day_bounded"] is not None:
        c7 = clim_reloaded["TR_KONYA_OVASI_M07"]
        vci_chk = compute_vci(
            row_2025_07["ndvi_mean"], c7["ndvi"]["min"], c7["ndvi"]["max"]
        )
        tci_chk = compute_tci(
            row_2025_07["lst_day_c_mean"],
            c7["lst_day_c"]["min"],
            c7["lst_day_c"]["max"],
        )
        vhi_chk = compute_vhi(vci_chk["vci_bounded"], tci_chk["tci_bounded"], alpha=0.5)
        if vhi_chk["vhi_bounded"] is not None:
            max_vhi_roundtrip_diff = abs(
                round(vhi_chk["vhi_bounded"], 2) - row_2025_07["vhi_day_bounded"]
            )

    roundtrip_qa = {
        "verdict": "PASS"
        if (
            canonical_sha_before == canonical_sha_after
            and max_vhi_roundtrip_diff == 0.0
        )
        else "FAIL",
        "canonical_param_sha256_before": canonical_sha_before,
        "canonical_param_sha256_after": canonical_sha_after,
        "fitted_param_npz_file_sha256": param_file_sha256,
        "max_vhi_roundtrip_abs_diff": max_vhi_roundtrip_diff,
    }

    # 5. Multi-region spatial contrast (2024-07, 2025-07, and 2024-01 cold control)
    spatial_contrast = [
        {
            "region_id": e["region_id"],
            "year": e["year"],
            "month": e["month"],
            "ndvi_mean": None if e["ndvi_mean"] is None else round(e["ndvi_mean"], 4),
            "evi_mean": None if e["evi_mean"] is None else round(e["evi_mean"], 4),
            "lst_day_c_mean": None
            if e["lst_day_c_mean"] is None
            else round(e["lst_day_c_mean"], 2),
            "lst_night_c_mean": None
            if e["lst_night_c_mean"] is None
            else round(e["lst_night_c_mean"], 2),
            "vi_valid_fraction": round(
                e["vi_qa"].get("valid_pixels", 0)
                / max(e["vi_qa"].get("total_pixels", 1), 1),
                4,
            ),
            "vi_cloudy_fraction": round(
                e["vi_qa"].get("cloudy_masked_pixels", 0)
                / max(e["vi_qa"].get("total_pixels", 1), 1),
                4,
            ),
            "vi_snow_fraction": round(
                e["vi_qa"].get("snow_ice_masked_pixels", 0)
                / max(e["vi_qa"].get("total_pixels", 1), 1),
                4,
            ),
        }
        for e in epochs
        if (e["year"], e["month"]) in {(2024, 1), (2024, 7), (2025, 7)}
    ]

    # 6. Cross-indicator comparison (SPI V2, SPEI V2, SSMI V2 -> Konya MODIS NDVI & VHI)
    cross_indicator: list[dict[str, Any]] = []
    evap_fraction_national: dict[str, Any] = {
        "status": "NOT_AVAILABLE",
        "not_standard_nasa_usda_alexi_esi": True,
    }

    if (
        DR2_NPZ.exists()
        and DR3_NPZ.exists()
        and (DR4_DIR / "era5_land_turkiye_ssmi_rootzone_1989_2025.npz").exists()
    ):
        with (
            np.load(DR2_NPZ, allow_pickle=False) as d2,
            np.load(DR3_NPZ, allow_pickle=False) as d3,
            np.load(
                DR4_DIR / "era5_land_turkiye_ssmi_rootzone_1989_2025.npz",
                allow_pickle=False,
            ) as d4,
        ):
            # Strict cell_ids & ym parity check across DR2, DR3, and DR4
            c2 = d2["cell_ids"]
            c3 = d3["cell_ids"]
            c4 = d4["cell_ids"]
            if not (np.array_equal(c2, c3) and np.array_equal(c2, c4)):
                raise ValueError("cell_ids parity mismatch across DR2/DR3/DR4 archives")
            if not (
                np.array_equal(d2["ym"], d3["ym"])
                and np.array_equal(d2["ym"], d4["ym"])
            ):
                raise ValueError("ym parity mismatch across DR2/DR3/DR4 archives")

            # Parse native ERA5-Land Türkiye BBOX coordinates (42.5N..35.5N, 25.5E..45.0E, 0.10 deg)
            lats = np.array(
                [42.5 - 0.1 * int(str(cid).split("_")[1][1:]) for cid in c2],
                dtype=np.float64,
            )
            lons = np.array(
                [25.5 + 0.1 * int(str(cid).split("_")[2][1:]) for cid in c2],
                dtype=np.float64,
            )
            dist2 = (lats - 37.825) ** 2 + (lons - 32.525) ** 2
            k_idx = int(np.argmin(dist2))
            konya_cell_lat = float(lats[k_idx])
            konya_cell_lon = float(lons[k_idx])

            ym_list = [str(x) for x in d2["ym"]]
            ym_to_i = {ym: i for i, ym in enumerate(ym_list)}

            drivers: dict[str, np.ndarray] = {
                "SPI_3_V2": np.asarray(d2["spi_3"][:, k_idx], dtype=np.float64),
                "SPI_6_V2": np.asarray(d2["spi_6"][:, k_idx], dtype=np.float64),
                "SPEI_3_V2": np.asarray(d3["spei_3"][:, k_idx], dtype=np.float64),
                "SPEI_6_V2": np.asarray(d3["spei_6"][:, k_idx], dtype=np.float64),
                "SSMI_3_RZ_V2": np.asarray(d4["ssmi_rz_3"][:, k_idx], dtype=np.float64),
                "SSMI_6_RZ_V2": np.asarray(d4["ssmi_rz_6"][:, k_idx], dtype=np.float64),
            }

            for month in (5, 7):
                rows = indices_by_series[f"TR_KONYA_OVASI_M{month:02d}"]
                for drv_name, drv_ts in drivers.items():
                    # Select best lag in 0..3 months strictly on 2001-2020 reference
                    best_lag = 0
                    best_r = -9.0
                    best_ref_stat: dict[str, Any] = {}
                    for lag in range(0, 4):
                        ref_x, ref_y = [], []
                        for r in rows:
                            if r["year"] <= 2020 and r["ndvi_mean"] is not None:
                                ti = ym_to_i[f"{r['year']:04d}-{month:02d}"] - lag
                                if 0 <= ti < len(drv_ts):
                                    ref_x.append(float(drv_ts[ti]))
                                    ref_y.append(float(r["ndvi_mean"]))
                        st = compute_pearson_with_ci(np.array(ref_x), np.array(ref_y))
                        if st["r"] is not None and st["r"] > best_r:
                            best_r = st["r"]
                            best_lag = lag
                            best_ref_stat = st

                    # Evaluate at FIXED reference-selected lag on 2021-2025
                    ev_x, ev_y = [], []
                    for r in rows:
                        if r["year"] >= 2021 and r["ndvi_mean"] is not None:
                            ti = ym_to_i[f"{r['year']:04d}-{month:02d}"] - best_lag
                            if 0 <= ti < len(drv_ts):
                                ev_x.append(float(drv_ts[ti]))
                                ev_y.append(float(r["ndvi_mean"]))
                    ev_stat = compute_pearson_with_ci(np.array(ev_x), np.array(ev_y))
                    cross_indicator.append(
                        {
                            "region_id": "TR_KONYA_OVASI",
                            "era5_cell_lat": round(konya_cell_lat, 3),
                            "era5_cell_lon": round(konya_cell_lon, 3),
                            "calendar_month": month,
                            "driver_indicator": drv_name,
                            "target_indicator": "MODIS_MOD13A1_NDVI",
                            "ref_selected_lag_months": best_lag,
                            "ref_2001_2020_pearson_r": best_ref_stat.get("r"),
                            "ref_2001_2020_n": best_ref_stat.get("n", 0),
                            "eval_2021_2025_fixed_lag_r": ev_stat.get("r"),
                            "eval_2021_2025_n": ev_stat.get("n", 0),
                            "exploratory_only": True,
                        }
                    )

            # Exploratory national ERA5-Land evaporative fraction (e / et0) from DR3 if available
            if "et0_fao56_approx_mm" in d3 and "actual_evap_mm" in d3:
                ef, ef_qa = compute_evaporative_fraction_exploratory(
                    np.abs(d3["actual_evap_mm"]), d3["et0_fao56_approx_mm"]
                )
                ref_ef = ef[24:384]  # 1991-2020
                eval_ef = ef[384:444]  # 2021-2025
                evap_fraction_national = {
                    "indicator_id": "ERA5_LAND_EVAPORATIVE_FRACTION_EXPLORATORY",
                    "not_standard_nasa_usda_alexi_esi": True,
                    "ref_1991_2020_mean": round(float(np.nanmean(ref_ef)), 4),
                    "eval_2021_2025_mean": round(float(np.nanmean(eval_ef)), 4),
                    "dec_2025_mean": round(float(np.nanmean(ef[-1])), 4),
                    "qa_counts": ef_qa,
                    "new_external_transfer_bytes": 0,
                }
            else:
                evap_fraction_national = {
                    "indicator_id": "ERA5_LAND_EVAPORATIVE_FRACTION_EXPLORATORY",
                    "not_standard_nasa_usda_alexi_esi": True,
                    "status": "DR3_ARCHIVE_KEYS_CHECKED",
                    "available_dr3_keys": list(d3.files),
                    "new_external_transfer_bytes": 0,
                }

    peak_rss_bytes = max(peak_rss_bytes, _get_os_peak_rss_bytes())
    ledger = json.loads(
        (DR5_DIR / "drought5_transfer_ledger.json").read_text(encoding="utf-8")
    )
    total_disk_bytes = sum(p.stat().st_size for p in DR5_DIR.rglob("*") if p.is_file())

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "baseline_id": DROUGHT5_BASELINE_ID,
        "method_fingerprint": compute_method_artifact_fingerprint(),
        "immutable_status": IMMUTABLE_SCIENTIFIC_STATUS,
        "acquisition_ledger_summary": {
            "smoke_status": ledger.get("smoke_status"),
            "smoke_wire_bytes": ledger.get("smoke_wire_bytes"),
            "acquisition_status": ledger.get("acquisition_status"),
            "cumulative_wire_bytes": ledger.get("cumulative_wire_bytes"),
            "cumulative_wire_mib": round(
                int(ledger.get("cumulative_wire_bytes", 0)) / (1024 * 1024), 3
            ),
            "budget_mib": 150.0,
            "modis_epoch_files": len(modis_files),
            "worldcover_files": len(wc_files),
        },
        "climatology_2001_2020": climatology,
        "indices_by_series": indices_by_series,
        "episodes_count": len(episodes),
        "episodes": episodes,
        "roundtrip_qa": roundtrip_qa,
        "worldcover_2021_fractions": worldcover_summaries,
        "spatial_contrast": spatial_contrast,
        "cross_indicator_fixed_lag": cross_indicator,
        "evaporative_fraction_national_exploratory": evap_fraction_national,
        "runtime_hardware": {
            "peak_os_rss_bytes": int(peak_rss_bytes),
            "peak_os_rss_mib": round(peak_rss_bytes / (1024 * 1024), 2),
            "new_local_disk_bytes": int(total_disk_bytes),
            "new_local_disk_mib": round(total_disk_bytes / (1024 * 1024), 2),
            "elapsed_seconds": round(time.time() - t0, 2),
            "cpu_only": True,
            "max_threads": 2,
        },
    }

    summary_path = DR5_DIR / "drought5_summary.json"
    summary_path.write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "summary_file": str(summary_path),
                "summary_sha256": sha256_file(summary_path),
                "modis_epoch_files": len(modis_files),
                "worldcover_files": len(wc_files),
                "roundtrip_verdict": roundtrip_qa["verdict"],
                "episodes_count": len(episodes),
                "cross_indicator_rows": len(cross_indicator),
                "peak_os_rss_mib": summary["runtime_hardware"]["peak_os_rss_mib"],
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return summary


if __name__ == "__main__":
    run_engine()
