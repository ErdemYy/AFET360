"""DROUGHT-2 National SPI-1/3/6/9/12/24 Computation Runner on Real ERA5-Land Monthly Archive.

- Reads existing 5 Group A ERA5-Land NetCDF archives (0 B re-download).
- CPU-only, max 2 threads, chunked/vectorized processing, measures OS Peak RSS + tracemalloc + disk.
- Outputs chunked compressed .npz SPI arrays + JSON summaries under .local/research/drought/dr2/.
"""

from __future__ import annotations

import calendar
import ctypes
from ctypes import wintypes
import json
import math
import os
from pathlib import Path
import struct
import time
import tracemalloc
from typing import Any
import zipfile

os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
os.environ.setdefault("MKL_NUM_THREADS", "2")

import h5py  # type: ignore[import-untyped]
import numpy as np
from shapely import STRtree  # type: ignore[import-untyped]
from shapely.geometry import box, shape  # type: ignore[import-untyped]
from shapely.ops import unary_union  # type: ignore[import-untyped]

from afet360_api.drought.acquisition import streaming_sha256
from afet360_api.drought.meteorological_drought import (
    SPI_WINDOWS_MONTHS,
    build_frozen_baseline_artifact,
    compute_precipitation_anomalies,
    compute_rolling_precipitation_sums,
    compute_spi_series_leakage_free,
    detect_spi_episodes,
    fit_and_eval_spi_matrix_vectorized,
    summarize_spatial_spi_coverage,
)
from afet360_api.drought.national_data import (
    canonical_era5_land_cell_id,
    compute_grid_fingerprint,
    geodesic_area_km2,
    validate_and_normalize_polygon,
)

DR1_ERA5L_DIR = Path(
    r"C:\Users\Erdem\Documents\AFET360-Drought-DR1\.local\research\drought\dr1\raw\era5_land"
)
PROV_GEOJSON = Path(
    r"C:\Users\Erdem\Documents\AFET360-Flood\.local\research\flood\fl1\raw\geoBoundaries-TUR-ADM1.geojson"
)
HYBAS_ZIP = Path(
    r"C:\Users\Erdem\Documents\AFET360-Flood\.local\research\flood\fl1\raw\hybas_eu_lev06_v1c.zip"
)
DR2_OUT_DIR = Path(".local/research/drought/dr2")

YEAR_BLOCKS: tuple[tuple[str, range], ...] = (
    ("1989_1990_warmup", range(1989, 1991)),
    ("1991_2000_ref1", range(1991, 2001)),
    ("2001_2010_ref2", range(2001, 2011)),
    ("2011_2020_ref3", range(2011, 2021)),
    ("2021_2025_eval", range(2021, 2026)),
)

SEVEN_REGION_PILOT: dict[str, tuple[float, float]] = {
    "Karadeniz_Rize": (41.0, 40.5),
    "Marmara_Bursa": (40.2, 29.1),
    "Ege_Izmir": (38.4, 27.1),
    "Akdeniz_Antalya": (36.9, 30.7),
    "IcAnadolu_Konya": (37.9, 32.5),
    "DoguAnadolu_Erzurum": (39.9, 41.3),
    "Guneydogu_Sanliurfa": (37.2, 38.8),
}


class _PROCESS_MEMORY_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("PageFaultCount", wintypes.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def get_os_peak_rss_bytes() -> int:
    if os.name == "nt":
        counters = _PROCESS_MEMORY_COUNTERS()
        counters.cb = ctypes.sizeof(counters)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        kernel32.GetCurrentProcess.restype = ctypes.c_void_p
        psapi.GetProcessMemoryInfo.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(_PROCESS_MEMORY_COUNTERS),
            wintypes.DWORD,
        ]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        proc = kernel32.GetCurrentProcess()
        if psapi.GetProcessMemoryInfo(proc, ctypes.byref(counters), counters.cb):
            return int(counters.PeakWorkingSetSize)
    return 0


def load_444m_era5_land_tp() -> dict[str, Any]:
    """Load and convert 444-month ERA5-Land tp (m/day -> mm/month) with SHA-256 verification."""
    manifest_sha: dict[str, str] = {}
    ym_all: list[tuple[int, int]] = []
    chunks: list[np.ndarray] = []
    ref_lats: np.ndarray | None = None
    ref_lons: np.ndarray | None = None

    for blk_name, yrs in YEAR_BLOCKS:
        aid = f"era5_land_group_a_meteorological_{blk_name}"
        nc_p = DR1_ERA5L_DIR / f"{aid}.nc"
        manifest_sha[aid] = streaming_sha256(nc_p)
        exp_ym = [(int(y), m) for y in yrs for m in range(1, 13)]
        with h5py.File(nc_p, "r") as hf:
            lats = np.asarray(hf["latitude"][:], dtype=np.float64)
            lons = np.asarray(hf["longitude"][:], dtype=np.float64)
            if ref_lats is None:
                ref_lats = lats
                ref_lons = lons
            tp_ds = hf["tp"]
            raw = np.asarray(tp_ds[:], dtype=np.float64)
            fv = tp_ds.attrs.get("_FillValue")
            if fv is not None:
                fv_s = float(np.asarray(fv).flat[0])
                raw = np.where(raw == fv_s, np.nan, raw)
            # ERA5-Land monthly averaged daily accumulation: m/day * days_in_month * 1000 -> mm/month
            days_vec = np.array(
                [calendar.monthrange(y, m)[1] for y, m in exp_ym], dtype=np.float64
            )[:, None, None]
            mm_month = np.where(np.isfinite(raw), raw * days_vec * 1000.0, np.nan)
            chunks.append(mm_month)
        ym_all.extend(exp_ym)

    assert ref_lats is not None and ref_lons is not None
    tp_mm = np.concatenate(chunks, axis=0)
    return {
        "lats": ref_lats,
        "lons": ref_lons,
        "ym_list": ym_all,
        "tp_mm": tp_mm,
        "manifest_sha256": manifest_sha,
        "grid_fingerprint": compute_grid_fingerprint(
            ref_lats.tolist(), ref_lons.tolist()
        ),
    }


def _load_hydrobasins_turkiye_from_zip(
    zip_path: Path, tur_union: Any
) -> list[dict[str, Any]]:
    """Pure-Python ESRI Shapefile (.shp + .dbf) reader for HydroBASINS EU L6 inside zip."""
    from shapely.geometry import Polygon as ShpPolygon
    from shapely.prepared import prep  # type: ignore[import-untyped]

    prep_tur = prep(tur_union)
    with zipfile.ZipFile(zip_path, "r") as zf:
        shp_name = next(n for n in zf.namelist() if n.lower().endswith(".shp"))
        dbf_name = next(n for n in zf.namelist() if n.lower().endswith(".dbf"))
        shp_bytes = zf.read(shp_name)
        dbf_bytes = zf.read(dbf_name)

    # Parse DBF header
    num_records, header_len, rec_len = struct.unpack("<IHH", dbf_bytes[4:12])
    fields: list[tuple[str, int]] = []
    pos = 32
    while pos < header_len - 1 and dbf_bytes[pos] != 0x0D:
        fname = dbf_bytes[pos : pos + 11].split(b"\x00", 1)[0].decode("ascii", "ignore")
        flen = dbf_bytes[pos + 16]
        fields.append((fname, flen))
        pos += 32

    # Parse SHP records
    records: list[dict[str, Any]] = []
    offset = 100
    rec_idx = 0
    while offset + 8 <= len(shp_bytes) and rec_idx < num_records:
        _, content_words = struct.unpack(">II", shp_bytes[offset : offset + 8])
        content_len = content_words * 2
        rec_data = shp_bytes[offset + 8 : offset + 8 + content_len]
        offset += 8 + content_len

        # Read DBF attributes
        dbf_off = header_len + rec_idx * rec_len + 1
        attrs: dict[str, str] = {}
        cur = dbf_off
        for fname, flen in fields:
            attrs[fname] = dbf_bytes[cur : cur + flen].decode("ascii", "ignore").strip()
            cur += flen
        rec_idx += 1

        shape_type = struct.unpack("<I", rec_data[:4])[0]
        if shape_type != 5:  # Polygon
            continue
        xmin, ymin, xmax, ymax = struct.unpack("<4d", rec_data[4:36])
        if not prep_tur.intersects(box(xmin, ymin, xmax, ymax)):
            continue
        num_parts, num_points = struct.unpack("<II", rec_data[36:44])
        parts = list(struct.unpack(f"<{num_parts}I", rec_data[44 : 44 + 4 * num_parts]))
        pts_start = 44 + 4 * num_parts
        pts = [
            struct.unpack(
                "<2d", rec_data[pts_start + 16 * k : pts_start + 16 * (k + 1)]
            )
            for k in range(num_points)
        ]
        rings: list[list[tuple[float, float]]] = []
        for pi, pstart in enumerate(parts):
            pend = parts[pi + 1] if pi + 1 < num_parts else num_points
            rings.append(pts[pstart:pend])
        polys = []
        for ring in rings:
            if len(ring) >= 4:
                p = ShpPolygon(ring)
                if not p.is_valid:
                    p = p.buffer(0)
                if not p.is_empty:
                    polys.append(p)
        if not polys:
            continue
        geom = unary_union(polys) if len(polys) > 1 else polys[0]
        if not prep_tur.intersects(geom):
            continue
        inter = geom.intersection(tur_union)
        inter_area = geodesic_area_km2(inter)
        if inter_area <= 0.1:
            continue
        src_area = geodesic_area_km2(geom)
        records.append(
            {
                "hybas_id": attrs.get("HYBAS_ID", f"hybas_{rec_idx}"),
                "geometry": inter,
                "turkiye_intersected_area_km2": round(inter_area, 4),
                "source_polygon_area_km2": round(src_area, 4),
                "turkiye_coverage_fraction": round(min(1.0, inter_area / src_area), 6)
                if src_area > 0
                else 0.0,
                "transboundary": inter_area < 0.99 * src_area,
            }
        )
    return records


def build_turkiye_cell_and_admin_mappings(
    lats: np.ndarray, lons: np.ndarray, valid_444_mask: np.ndarray
) -> dict[str, Any]:
    """Build 8,613 intersecting cells, 8,258 eligible land cells, province & HydroBASINS area weights."""
    prov_doc = json.loads(PROV_GEOJSON.read_text(encoding="utf-8"))
    prov_geoms: list[Any] = []
    prov_meta: list[dict[str, Any]] = []
    for feat in prov_doc["features"]:
        props = feat.get("properties", {})
        name = str(props.get("shapeName", "unknown"))
        iso = str(props.get("shapeISO", name))
        mp, _, _, _, _ = validate_and_normalize_polygon(shape(feat["geometry"]), name)
        prov_geoms.append(mp)
        prov_meta.append(
            {
                "province_id": iso,
                "province_name": name,
                "area_km2": geodesic_area_km2(mp),
            }
        )

    turkiye_total_area = sum(p["area_km2"] for p in prov_meta)
    tree = STRtree(prov_geoms)

    cells: list[dict[str, Any]] = []
    prov_links: dict[str, list[tuple[int, float]]] = {
        p["province_id"]: [] for p in prov_meta
    }
    half = 0.05
    for r, lat in enumerate(lats.tolist()):
        for c, lon in enumerate(lons.tolist()):
            poly = box(lon - half, lat - half, lon + half, lat + half)
            cand_idx = tree.query(poly, predicate="intersects")
            if len(cand_idx) == 0:
                continue
            cell_area = geodesic_area_km2(poly)
            matched_provs: list[tuple[str, float]] = []
            pieces = []
            for idx in cand_idx:
                pg = prov_geoms[idx]
                if pg.contains_properly(poly):
                    matched_provs.append((prov_meta[idx]["province_id"], cell_area))
                    pieces = [poly]
                    break
                piece = poly.intersection(pg)
                if not piece.is_empty:
                    p_area = geodesic_area_km2(piece)
                    if p_area > 0.0:
                        matched_provs.append((prov_meta[idx]["province_id"], p_area))
                        pieces.append(piece)
            if not matched_provs:
                continue
            inter_area = (
                cell_area
                if len(pieces) == 1 and pieces[0] is poly
                else geodesic_area_km2(
                    unary_union(pieces) if len(pieces) > 1 else pieces[0]
                )
            )
            if inter_area <= 0.0:
                continue
            cell_idx = len(cells)
            is_valid = bool(valid_444_mask[r, c])
            cells.append(
                {
                    "cell_idx": cell_idx,
                    "cell_id": f"era5l_r{r:03d}_c{c:03d}",
                    "canonical_cell_id": canonical_era5_land_cell_id(lat, lon),
                    "row_idx": r,
                    "col_idx": c,
                    "lat": round(float(lat), 4),
                    "lon": round(float(lon), 4),
                    "cell_area_km2": cell_area,
                    "turkiye_overlap_area_km2": inter_area,
                    "eligible": is_valid,
                }
            )
            for pid, w_area in matched_provs:
                prov_links[pid].append((cell_idx, w_area))

    # HydroBASINS EU L6 research sub-basins (use simplified Turkiye union to avoid GEOS bad allocation)
    tur_union_approx = unary_union(
        [pg.simplify(0.005, preserve_topology=True) for pg in prov_geoms]
    )
    hybas_records = _load_hydrobasins_turkiye_from_zip(HYBAS_ZIP, tur_union_approx)
    print(
        f"[geo] {len(cells)} cells, {len(prov_meta)} provinces, {len(hybas_records)} HydroBASINS L6",
        flush=True,
    )
    hy_geoms = [rec["geometry"] for rec in hybas_records]
    hy_tree = STRtree(hy_geoms)
    basin_links: dict[str, list[tuple[int, float]]] = {
        str(rec["hybas_id"]): [] for rec in hybas_records
    }
    for cell in cells:
        r, c = cell["row_idx"], cell["col_idx"]
        lat, lon = float(lats[r]), float(lons[c])
        poly = box(lon - half, lat - half, lon + half, lat + half)
        for hi in hy_tree.query(poly, predicate="intersects"):
            piece = poly.intersection(hy_geoms[hi])
            if not piece.is_empty:
                pa = geodesic_area_km2(piece)
                if pa > 0.0:
                    basin_links[str(hybas_records[hi]["hybas_id"])].append(
                        (cell["cell_idx"], pa)
                    )

    basin_meta = [
        {
            "hybas_id": str(rec["hybas_id"]),
            "turkiye_intersected_area_km2": rec["turkiye_intersected_area_km2"],
            "source_polygon_area_km2": rec["source_polygon_area_km2"],
            "turkiye_coverage_fraction": rec["turkiye_coverage_fraction"],
            "transboundary": rec["transboundary"],
        }
        for rec in hybas_records
    ]
    return {
        "cells": cells,
        "provinces": prov_meta,
        "prov_links": prov_links,
        "basins": basin_meta,
        "basin_links": basin_links,
        "turkiye_total_area_km2": turkiye_total_area,
    }


def run_national_spi() -> None:
    t_start = time.perf_counter()
    tracemalloc.start()
    DR2_OUT_DIR.mkdir(parents=True, exist_ok=True)

    data = load_444m_era5_land_tp()
    lats = data["lats"]
    lons = data["lons"]
    ym_list: list[tuple[int, int]] = data["ym_list"]
    tp_mm: np.ndarray = data["tp_mm"]  # (444, n_lat, n_lon)
    valid_444_mask = np.all(np.isfinite(tp_mm) & (tp_mm >= 0.0), axis=0)

    geo = build_turkiye_cell_and_admin_mappings(lats, lons, valid_444_mask)
    cells = geo["cells"]
    eligible_cells = [c for c in cells if c["eligible"]]
    excluded_cells = [c for c in cells if not c["eligible"]]
    n_cells = len(cells)
    n_months = len(ym_list)
    rows_idx = np.array([c["row_idx"] for c in cells], dtype=np.int32)
    cols_idx = np.array([c["col_idx"] for c in cells], dtype=np.int32)
    cell_tp = tp_mm[:, rows_idx, cols_idx]  # (444, 8613)
    cell_areas = np.array(
        [c["turkiye_overlap_area_km2"] for c in cells], dtype=np.float64
    )

    # 1. 7-region climate pilot verification
    pilot_summary: dict[str, Any] = {}
    for reg_name, (plat, plon) in SEVEN_REGION_PILOT.items():
        # Pick nearest eligible cell
        best = min(
            eligible_cells,
            key=lambda c: (c["lat"] - plat) ** 2 + (c["lon"] - plon) ** 2,
        )
        cidx = best["cell_idx"]
        r3 = compute_rolling_precipitation_sums(cell_tp[:, cidx], 3)
        res3 = compute_spi_series_leakage_free(ym_list, r3.tolist())
        eval_spis = [
            s["spi"]
            for s in res3["series"]
            if s["period_tag"] == "OUT_OF_REFERENCE_APPLICATION"
            and s["spi"] is not None
        ]
        pilot_summary[reg_name] = {
            "cell_id": best["cell_id"],
            "lat": best["lat"],
            "lon": best["lon"],
            "spi3_eval_min": round(min(eval_spis), 4),
            "spi3_eval_max": round(max(eval_spis), 4),
            "clipped_count": res3["clipped_count"],
        }

    # 2. Full national SPI-1/3/6/9/12/24 fitting (1991-2020) & evaluation (2021-2025)
    t_fit0 = time.perf_counter()
    window_stats: dict[str, Any] = {}
    spi_arrays: dict[str, np.ndarray] = {}
    national_monthly_dry: dict[str, list[dict[str, Any]]] = {}
    elig_col_idx = np.array([c["cell_idx"] for c in eligible_cells], dtype=np.int32)

    for w in SPI_WINDOWS_MONTHS:
        rolling = compute_rolling_precipitation_sums(cell_tp, w)  # (444, 8613)
        spi_mat = np.full((n_months, n_cells), np.nan, dtype=np.float32)
        vres = fit_and_eval_spi_matrix_vectorized(
            ym_list, rolling[:, elig_col_idx], min_valid_samples=24
        )
        spi_mat[:, elig_col_idx] = vres["spi_matrix"]

        spi_arrays[f"spi_{w}"] = spi_mat
        window_stats[f"SPI-{w}"] = {
            "candidate_cells": n_cells,
            "eligible_cells": len(eligible_cells),
            "excluded_cells": len(excluded_cells),
            "calendar_month_fits_attempted": len(eligible_cells) * 12,
            "successful_fits": vres["successful_fits"],
            "failed_fits": vres["failed_fits"],
            "valid_reference_spi_values": vres["valid_reference_spi_values"],
            "valid_evaluation_spi_values": vres["valid_evaluation_spi_values"],
            "clipped_probabilities": vres["clipped_probabilities"],
        }

        # Vectorized national monthly dry-area timeseries (both denominators)
        valid_mat = np.isfinite(spi_mat)
        valid_area_vec = valid_mat.astype(np.float64) @ cell_areas
        dry_area_vec = (valid_mat & (spi_mat <= -1.0)).astype(np.float64) @ cell_areas
        weighted_spi_vec = (
            np.where(valid_mat, spi_mat.astype(np.float64), 0.0) @ cell_areas
        )
        tot_target_a = float(geo["turkiye_total_area_km2"])
        ts_list: list[dict[str, Any]] = []
        for ti, (yr, mo) in enumerate(ym_list):
            if yr < 1991:
                continue
            va = float(valid_area_vec[ti])
            da = float(dry_area_vec[ti])
            ts_list.append(
                {
                    "ym": f"{yr:04d}-{mo:02d}",
                    "period_tag": "IN_SAMPLE_CLIMATOLOGY"
                    if yr <= 2020
                    else "OUT_OF_REFERENCE_APPLICATION",
                    "mean_cell_spi": round(float(weighted_spi_vec[ti]) / va, 4)
                    if va > 0.0
                    else None,
                    "dry_pct_total": round((da / tot_target_a) * 100.0, 4),
                    "dry_pct_valid": round((da / va) * 100.0, 4) if va > 0.0 else None,
                    "valid_area_km2": round(va, 4),
                }
            )
        national_monthly_dry[f"SPI-{w}"] = ts_list
        print(
            f"[spi] SPI-{w} done ({round(time.perf_counter() - t_fit0, 1)}s)",
            flush=True,
        )

    t_fit_eval_s = round(time.perf_counter() - t_fit0, 2)

    # Save chunked compressed SPI arrays (outside Git)
    spi_npz_path = DR2_OUT_DIR / "era5_land_turkiye_spi_1_3_6_9_12_24_1989_2025.npz"
    npz_payload: dict[str, Any] = {
        "ym": np.array([f"{y:04d}-{m:02d}" for y, m in ym_list]),
        "cell_ids": np.array([c["cell_id"] for c in cells]),
        **spi_arrays,
    }
    np.savez_compressed(spi_npz_path, **npz_payload)
    spi_npz_sha = streaming_sha256(spi_npz_path)

    # 3. Province (81) & Basin (115) summaries for SPI-3 and SPI-12 (both approaches)
    province_summaries: list[dict[str, Any]] = []
    for pmeta in geo["provinces"]:
        pid = pmeta["province_id"]
        links = geo["prov_links"].get(pid, [])
        if not links:
            continue
        p_cidx = np.array([lk[0] for lk in links], dtype=np.int32)
        p_weights = np.array([lk[1] for lk in links], dtype=np.float64)
        # Regional aggregated precip SPI-12
        valid_link_mask = np.array([cells[k]["eligible"] for k in p_cidx], dtype=bool)
        if np.any(valid_link_mask):
            vw = p_weights[valid_link_mask]
            vidx = p_cidx[valid_link_mask]
            reg_prcp = np.sum(cell_tp[:, vidx] * vw[None, :], axis=1) / np.sum(vw)
            reg_r12 = compute_rolling_precipitation_sums(reg_prcp, 12)
            reg_spi12_res = compute_spi_series_leakage_free(ym_list, reg_r12.tolist())
            reg_ep12 = detect_spi_episodes(
                ym_list,
                [s["spi"] for s in reg_spi12_res["series"]],
                entity_type="PROVINCE",
                entity_id=pid,
                window_months=12,
                clipped_flags=[s["was_clipped"] for s in reg_spi12_res["series"]],
            )
            eval_spis_reg = [
                s["spi"]
                for s in reg_spi12_res["series"]
                if s["period_tag"] == "OUT_OF_REFERENCE_APPLICATION"
                and s["spi"] is not None
            ]
            # Also compute cell-SPI area-weighted summary for last month 2025-12
            last_spis = [
                float(spi_arrays["spi_12"][-1, k])
                if math.isfinite(float(spi_arrays["spi_12"][-1, k]))
                else None
                for k in p_cidx
            ]
            cell_weighted = summarize_spatial_spi_coverage(
                p_weights.tolist(), last_spis, total_target_area_km2=pmeta["area_km2"]
            )
            province_summaries.append(
                {
                    "province_id": pid,
                    "province_name": pmeta["province_name"],
                    "area_km2": pmeta["area_km2"],
                    "valid_coverage_fraction": cell_weighted["valid_coverage_fraction"],
                    "dec_2025_cell_spi12_weighted": cell_weighted[
                        "mean_cell_spi_area_weighted"
                    ],
                    "dec_2025_aggregated_precip_spi12": reg_spi12_res["series"][-1][
                        "spi"
                    ],
                    "eval_2021_2025_min_aggregated_spi12": round(min(eval_spis_reg), 4)
                    if eval_spis_reg
                    else None,
                    "aggregated_spi12_episodes_1991_2025": len(reg_ep12),
                }
            )

    basin_summaries: list[dict[str, Any]] = []
    for bmeta in geo["basins"]:
        bid = bmeta["hybas_id"]
        links = geo["basin_links"].get(bid, [])
        if not links:
            continue
        b_cidx = np.array([lk[0] for lk in links], dtype=np.int32)
        b_weights = np.array([lk[1] for lk in links], dtype=np.float64)
        valid_link_mask = np.array([cells[k]["eligible"] for k in b_cidx], dtype=bool)
        if np.any(valid_link_mask):
            vw = b_weights[valid_link_mask]
            vidx = b_cidx[valid_link_mask]
            reg_prcp = np.sum(cell_tp[:, vidx] * vw[None, :], axis=1) / np.sum(vw)
            reg_r12 = compute_rolling_precipitation_sums(reg_prcp, 12)
            reg_spi12_res = compute_spi_series_leakage_free(ym_list, reg_r12.tolist())
            reg_ep12 = detect_spi_episodes(
                ym_list,
                [s["spi"] for s in reg_spi12_res["series"]],
                entity_type="BASIN",
                entity_id=bid,
                window_months=12,
                clipped_flags=[s["was_clipped"] for s in reg_spi12_res["series"]],
            )
            basin_summaries.append(
                {
                    "hybas_id": bid,
                    "turkiye_area_km2": bmeta["turkiye_intersected_area_km2"],
                    "transboundary": bmeta["transboundary"],
                    "dec_2025_aggregated_precip_spi12": reg_spi12_res["series"][-1][
                        "spi"
                    ],
                    "aggregated_spi12_episodes_1991_2025": len(reg_ep12),
                }
            )

    # 4. National aggregated precipitation SPI-12 & anomalies (1991-2025)
    elig_idx = np.array([c["cell_idx"] for c in eligible_cells], dtype=np.int32)
    elig_w = np.array(
        [c["turkiye_overlap_area_km2"] for c in eligible_cells], dtype=np.float64
    )
    nat_prcp = np.sum(cell_tp[:, elig_idx] * elig_w[None, :], axis=1) / np.sum(elig_w)
    nat_r12 = compute_rolling_precipitation_sums(nat_prcp, 12)
    nat_spi12 = compute_spi_series_leakage_free(ym_list, nat_r12.tolist())
    nat_anom1 = compute_precipitation_anomalies(ym_list, nat_prcp.tolist())
    nat_ep12 = detect_spi_episodes(
        ym_list,
        [s["spi"] for s in nat_spi12["series"]],
        entity_type="NATIONAL",
        entity_id="TR_NATIONAL_VALID_LAND",
        window_months=12,
        clipped_flags=[s["was_clipped"] for s in nat_spi12["series"]],
    )

    # Baseline freeze artifact (ONLY for eligible ERA5-Land PRCP 1991-2020)
    freeze_artifact = build_frozen_baseline_artifact(
        source_revision="cds_era5_land_monthly_v1_2026_12",
        file_manifest_sha256=data["manifest_sha256"],
        grid_fingerprint=data["grid_fingerprint"],
        eligible_cells_count=len(eligible_cells),
        excluded_cells_count=len(excluded_cells),
        parameter_payload={
            "windows": list(SPI_WINDOWS_MONTHS),
            "spi_npz_sha256": spi_npz_sha,
            "window_stats": window_stats,
        },
    )

    _, peak_traced = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    disk_bytes = sum(p.stat().st_size for p in DR2_OUT_DIR.rglob("*") if p.is_file())

    top_dry_spi12 = sorted(
        national_monthly_dry["SPI-12"],
        key=lambda x: x["dry_pct_total"],
        reverse=True,
    )[:10]
    summary_doc = {
        "baseline_artifact": freeze_artifact,
        "pilot_7_regions": pilot_summary,
        "window_stats": window_stats,
        "spi_npz_path": str(spi_npz_path),
        "spi_npz_sha256": spi_npz_sha,
        "spi_npz_bytes": spi_npz_path.stat().st_size,
        "national_spi12_episodes": nat_ep12,
        "top_dry_months_spi12": top_dry_spi12,
        "top_dry_months_spi3": sorted(
            national_monthly_dry["SPI-3"],
            key=lambda x: x["dry_pct_total"],
            reverse=True,
        )[:10],
        "national_anomalies_2021_2025_sample": [
            a for a in nat_anom1 if a["year"] >= 2021
        ][:12],
        "province_summaries_count": len(province_summaries),
        "province_summaries": province_summaries,
        "basin_summaries_count": len(basin_summaries),
        "basin_summaries_sample": basin_summaries[:15],
        "performance": {
            "total_elapsed_s": round(time.perf_counter() - t_start, 2),
            "spi_fit_and_eval_s": t_fit_eval_s,
            "os_peak_rss_mib": round(get_os_peak_rss_bytes() / (1024 * 1024), 2),
            "python_traced_peak_mib": round(peak_traced / (1024 * 1024), 2),
            "dr2_disk_bytes": disk_bytes,
            "dr2_disk_mib": round(disk_bytes / (1024 * 1024), 2),
        },
    }
    summary_path = DR2_OUT_DIR / "drought2_national_spi_summary.json"
    summary_path.write_text(json.dumps(summary_doc, indent=2), encoding="utf-8")
    print(
        json.dumps(
            {
                "summary_path": str(summary_path),
                "baseline_id": freeze_artifact["baseline_id"],
                "parameter_artifact_sha256": freeze_artifact[
                    "parameter_artifact_sha256"
                ],
                "window_stats": window_stats,
                "national_spi12_episodes_count": len(nat_ep12),
                "top_dry_months_spi12": top_dry_spi12[:5],
                "province_summaries_count": len(province_summaries),
                "basin_summaries_count": len(basin_summaries),
                "performance": summary_doc["performance"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    run_national_spi()
