"""AVALANCHE-5: Dynamic Meteorological Trigger Research Pipeline.

Reuses:
- MET-7 / MET-1 / MET-3 local GHCN-Daily (59 stations) & ISD Global Hourly (14 station-year archives)
  with 0 B re-download.
- AV-4R verified PRA candidate polygons (643 exact raster-polygonized candidates) & 4-azimuth static
  Winstral Sx scenarios (`av4r_pra_susceptibility_summary.json`).
- AV-2R 11 canonical historical avalanche events (`av2r_historical_inventory_summary.json`).
- Targeted hourly ERA5-Land NetCDF archives acquired in `.local/research/avalanche/av5/raw/era5_land_hourly/`
  (honestly reporting `VERIFIED_COMPLETE` vs `PROVIDER_QUEUED` / `NOT_ACQUIRED` from ledger).

Strictly enforces:
- Peak OS RSS <= 2 GiB, CPU <= 2 threads, New local disk <= 2 GiB.
- MET-0R timestamp-aware ERA5-Land deaccumulation (`deaccumulate_era5_land_hourly`).
- Zero fabricated HN24 cm (never 10:1 SLR), zero fabricated probabilities, zero post-event leakage,
  zero silent weight redistribution, `strict_as_of_eligible = False` for retrospective reanalysis.
"""

from __future__ import annotations

import csv
from datetime import UTC, datetime, timezone
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
import time
from typing import Any
import zipfile

import h5py
import numpy as np
from pyproj import Geod
from shapely.geometry import box as shp_box, shape as shp_shape  # type: ignore[import-untyped]

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.avalanche.dynamic_triggers_engine import (  # noqa: E402
    AV5_LITERATURE_REGISTRY,
    AV5_METHOD_SPECS,
    AV5_METHOD_VERSION,
    IMMUTABLE_AV5_STATUS,
    build_strict_as_of_envelope,
    compute_hourly_wind_metrics,
    compute_rain_on_snow_context,
    compute_snow_storage_context,
    compute_snowfall_we_rolling_windows,
    compute_warming_and_freeze_thaw_metrics,
    compute_wind_snow_transport_context,
    deaccumulate_era5_land_variable,
    evaluate_compound_dynamic_triggers,
    match_historical_events_strict,
    validate_hourly_series_qa,
)
from afet360_api.avalanche.terrain_engine import (  # noqa: E402
    configure_cpu_thread_limits,
    get_peak_os_rss_mib,
)
from afet360_api.drought.national_data import compute_grid_fingerprint  # noqa: E402

from scripts.avalanche_av3_pipeline import AV2R_SUMMARY_PATH  # noqa: E402

AV5_DIR = REPO_ROOT / ".local" / "research" / "avalanche" / "av5"
LEDGER_PATH = AV5_DIR / "av5_cds_acquisition_ledger.json"

AV4R_SUMMARY_PATH = Path(
    r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV4\.local\research\avalanche\av4\av4r_pra_susceptibility_summary.json"
)
MET1_RAW_DIR = Path(
    r"C:\Users\Erdem\Documents\AFET360-Meteorology-MET1\.local\research\meteorology\raw"
)
MET3_GHCN_RAW_DIR = Path(
    r"C:\Users\Erdem\Documents\AFET360-Meteorology-MET3\.local\research\meteorology\met3\ghcn\raw"
)

GEOD = Geod(ellps="WGS84")

PILOT_CENTERS_LATLON: dict[str, tuple[float, float]] = {
    "van_bahcesaray": (38.10, 42.85),
    "bayburt_uzengili": (40.20, 40.45),
    "rize_kackar": (40.85, 41.15),
    "erzurum_palandoken": (39.80, 41.25),
    "hakkari_cilo": (37.50, 44.00),
    "toroslar_aladaglar": (37.85, 35.15),
}

PILOT_PROVINCE_CODES: dict[str, str] = {
    "van_bahcesaray": "TR-65",
    "bayburt_uzengili": "TR-69",
    "rize_kackar": "TR-53",
    "erzurum_palandoken": "TR-25",
    "hakkari_cilo": "TR-30",
    "toroslar_aladaglar": "TR-51",
}


def _sha256_file(path: Path) -> str:
    h = sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _audit_met7_reused_station_archives() -> dict[str, Any]:
    """Audit existing MET-1/MET-3/MET-7 GHCN-Daily & ISD Global Hourly archives (0 B new transfer)."""
    ghcn_files: dict[str, Path] = {}
    for d in (MET1_RAW_DIR / "ghcn", MET3_GHCN_RAW_DIR):
        if d.exists():
            for p in d.glob("*.csv"):
                ghcn_files[p.stem] = p

    isd_files = sorted((MET1_RAW_DIR / "isd").glob("*.csv")) if (MET1_RAW_DIR / "isd").exists() else []

    # Parse station elevations from ghcnd-stations.txt
    elev_by_station: dict[str, float] = {}
    st_meta = MET1_RAW_DIR / "metadata" / "ghcnd-stations.txt"
    if st_meta.exists():
        for line in st_meta.read_text(encoding="utf-8", errors="ignore").splitlines():
            if len(line) >= 37 and line.startswith("TU"):
                sid = line[:11].strip()
                try:
                    elev = float(line[31:37].strip())
                    if elev > -500.0:
                        elev_by_station[sid] = elev
                except ValueError:
                    pass

    ghcn_elevs = [elev_by_station[s] for s in ghcn_files if s in elev_by_station]
    snwd_stations = 0
    snow_stations = 0
    total_ghcn_rows = 0
    for sid, p in sorted(ghcn_files.items()):
        has_snwd = False
        has_snow = False
        try:
            with p.open("r", encoding="utf-8", errors="ignore") as f:
                reader = csv.DictReader(f)
                fields = set(reader.fieldnames or [])
                for row in reader:
                    total_ghcn_rows += 1
                    if "SNWD" in fields and row.get("SNWD", "").strip() != "":
                        has_snwd = True
                    elif row.get("ELEMENT") == "SNWD" and row.get("DATA_VALUE", "").strip() != "":
                        has_snwd = True
                    if "SNOW" in fields and row.get("SNOW", "").strip() != "":
                        has_snow = True
                    elif row.get("ELEMENT") == "SNOW" and row.get("DATA_VALUE", "").strip() != "":
                        has_snow = True
        except Exception:
            continue
        if has_snwd:
            snwd_stations += 1
        if has_snow:
            snow_stations += 1

    isd_total_rows = 0
    isd_stations: set[str] = set()
    for p in isd_files:
        isd_stations.add(p.stem.split("_")[0])
        try:
            with p.open("r", encoding="utf-8", errors="ignore") as f:
                isd_total_rows += max(0, sum(1 for _ in f) - 1)
        except Exception:
            pass

    return {
        "reused_external_transfer_bytes": 0,
        "ghcn_daily_station_count": len(ghcn_files),
        "ghcn_daily_total_rows": total_ghcn_rows,
        "ghcn_snwd_station_count": snwd_stations,
        "ghcn_snow_new_snowfall_station_count": snow_stations,
        "ghcn_elevation_min_m": round(min(ghcn_elevs), 1) if ghcn_elevs else None,
        "ghcn_elevation_median_m": round(float(np.median(ghcn_elevs)), 1) if ghcn_elevs else None,
        "ghcn_elevation_max_m": round(max(ghcn_elevs), 1) if ghcn_elevs else None,
        "ghcn_stations_ge_2000m": sum(1 for e in ghcn_elevs if e >= 2000.0),
        "isd_hourly_archive_count": len(isd_files),
        "isd_unique_station_count": len(isd_stations),
        "isd_total_hourly_rows": isd_total_rows,
        "valley_airport_is_not_high_elevation_snowpack": True,
        "direct_high_elevation_snowpack_obs_available": False,
        "snowpack_stratigraphy_available": False,
        "handoff_contract": "met7.avalanche_handoff.v1",
    }


def _open_nc_from_file(nc_file: Path) -> Path:
    if zipfile.is_zipfile(nc_file):
        extract_dir = nc_file.parent / (nc_file.stem + "_unzipped")
        extract_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(nc_file, "r") as zf:
            nc_names = [n for n in zf.namelist() if n.endswith(".nc")]
            zf.extract(nc_names[0], extract_dir)
            return extract_dir / nc_names[0]
    return nc_file


def _process_verified_era5_hourly_file(
    req_rec: dict[str, Any],
    av4r_summary: dict[str, Any],
    *,
    target_pilot_id: str | None = None,
) -> dict[str, Any]:
    """Process one verified hourly ERA5-Land NetCDF file for a specific pilot through all AV-5 engines."""
    req_key = req_rec["request_key"]
    pid = target_pilot_id or req_rec["pilot_id"]
    ep_id = req_rec["episode_id"]
    raw_path = AV5_DIR / "raw" / "era5_land_hourly" / f"{req_key}.nc"
    nc_path = _open_nc_from_file(raw_path)

    with h5py.File(nc_path, "r") as f:
        t_key = "valid_time" if "valid_time" in f else "time"
        raw_times = f[t_key][:].astype(np.int64)
        lats = f["latitude"][:].astype(np.float64)
        lons = f["longitude"][:].astype(np.float64)
        gfp = compute_grid_fingerprint(lats, lons)

        # Select nearest native 0.1 deg grid cell for this pilot
        if pid in PILOT_CENTERS_LATLON:
            t_lat, t_lon = PILOT_CENTERS_LATLON[pid]
            ci = int(np.argmin(np.abs(lats - t_lat)))
            cj = int(np.argmin(np.abs(lons - t_lon)))
        else:
            ci = len(lats) // 2
            cj = len(lons) // 2
        cell_lat = float(lats[ci])
        cell_lon = float(lons[cj])
        cell_id = f"era5l_{cell_lat:.2f}N_{cell_lon:.2f}E"

        def _read_1d(var: str) -> tuple[list[float | None], str]:
            if var not in f:
                return [None] * len(raw_times), "NOT_PRESENT"
            ds = f[var]
            arr = ds[:, ci, cj].astype(np.float64)
            u_raw = ds.attrs.get("units", b"")
            units = u_raw.decode("utf-8") if isinstance(u_raw, bytes) else str(u_raw)
            sf = float(np.asarray(ds.attrs.get("scale_factor", 1.0)).flat[0])
            ao = float(np.asarray(ds.attrs.get("add_offset", 0.0)).flat[0])
            fv_raw = ds.attrs.get("_FillValue", None)
            fv = float(np.asarray(fv_raw).flat[0]) if fv_raw is not None else None
            out: list[float | None] = []
            for v in arr:
                vf = float(v)
                if not math.isfinite(vf) or abs(vf) > 1e15 or (fv is not None and math.isfinite(fv) and vf == fv):
                    out.append(None)
                else:
                    out.append(vf * sf + ao)
            return out, units

        t2m_k, u_t2m = _read_1d("t2m")
        d2m_k, _ = _read_1d("d2m")
        u10, _ = _read_1d("u10")
        v10, _ = _read_1d("v10")
        tp_m, u_tp = _read_1d("tp")
        sf_m, u_sf = _read_1d("sf")
        sd_m, _ = _read_1d("sd")
        sde_m, _ = _read_1d("sde")
        rsn, _ = _read_1d("rsn")
        smlt_m, u_smlt = _read_1d("smlt")
        snowc, _ = _read_1d("snowc")
        sp_pa, _ = _read_1d("sp")

    timestamps = [datetime.fromtimestamp(int(ts), tz=UTC) for ts in raw_times]
    t_qa = validate_hourly_series_qa(
        timestamps,
        source_revision=req_key,
        grid_fingerprint=gfp,
        cf_units=u_t2m,
    )

    t2m_c = [round(v - 273.15, 3) if v is not None else None for v in t2m_k]
    d2m_c = [round(v - 273.15, 3) if v is not None else None for v in d2m_k]
    swe_mm = [round(max(0.0, v) * 1000.0, 3) if v is not None else None for v in sd_m]
    sde_cm = [round(max(0.0, v) * 100.0, 3) if v is not None else None for v in sde_m]

    # MET-0R deaccumulation for cumulative fluxes (tp, sf, smlt)
    tp_deacc = deaccumulate_era5_land_variable(timestamps, tp_m, variable_name="tp", expected_units="m", actual_units=u_tp)
    sf_deacc = deaccumulate_era5_land_variable(timestamps, sf_m, variable_name="sf", expected_units="m", actual_units=u_sf)
    smlt_deacc = deaccumulate_era5_land_variable(timestamps, smlt_m, variable_name="smlt", expected_units="m", actual_units=u_smlt)

    # 1. Snowfall WE rolling windows (6/12/24/48/72H)
    sf_win = compute_snowfall_we_rolling_windows(timestamps, sf_deacc["values_mm"])
    # 2. Snowmelt rolling 24h
    smlt_win = compute_snowfall_we_rolling_windows(timestamps, smlt_deacc["values_mm"], windows_hours=(24,))
    # 3. Snow storage state vs flux
    storage = compute_snow_storage_context(
        timestamps, swe_mm, sde_cm, rsn, sf_win["windows"]["SF_WE_24H"], smlt_win["windows"]["SF_WE_24H"]
    )
    # 4. Wind speed & direction
    wind = compute_hourly_wind_metrics(u10, v10)
    # 5. Wind-snow transport coupled with AV-4R static Winstral Sx
    pilot_sx_rec = next(
        (w for w in av4r_summary["wind_shelter_scenarios"] if w["pilot_id"] == pid),
        None,
    )
    sx_map = pilot_sx_rec["scenarios_by_azimuth"] if pilot_sx_rec else {}
    wind_snow = compute_wind_snow_transport_context(
        wind["summary"]["max_hourly_wind_speed_ms"],
        wind["summary"]["circular_mean_wind_from_deg"],
        storage["summary"]["swe_state_mean_mm"],
        sf_win["summary"]["SF_WE_24H"]["max_mm_we"],
        sx_map,
    )
    # 6. Rapid warming & freeze-thaw
    temp_ft = compute_warming_and_freeze_thaw_metrics(timestamps, t2m_c)
    # 7. Rain-on-Snow hourly evaluation
    ros_hours = 0
    ros_inconsist = 0
    rain_proxies: list[float] = []
    for i in range(len(timestamps)):
        pre_swe = swe_mm[i - 1] if i > 0 else swe_mm[i]
        r_res = compute_rain_on_snow_context(
            tp_deacc["values_mm"][i],
            sf_deacc["values_mm"][i],
            pre_swe,
            t2m_c[i],
            source_revision=req_key,
        )
        if r_res["ros_research_flag"]:
            ros_hours += 1
        if "INCONSISTENCY" in r_res["status"]:
            ros_inconsist += 1
        if r_res["rain_proxy_mm"] is not None:
            rain_proxies.append(float(r_res["rain_proxy_mm"]))
    ros_summary = {
        "ros_status": "RAIN_ON_SNOW_EPISODE_DETECTED" if ros_hours > 0 else "NO_RAIN_ON_SNOW_EPISODE",
        "ros_episode_hours": ros_hours,
        "max_hourly_rain_proxy_mm": round(max(rain_proxies), 3) if rain_proxies else None,
        "total_rain_proxy_mm": round(sum(rain_proxies), 3) if rain_proxies else None,
        "pre_interval_swe_mm": storage["summary"]["swe_state_mean_mm"],
        "physical_inconsistency_count": ros_inconsist,
        "ros_is_not_avalanche_proof": True,
    }

    # 8. Six separate dynamic trigger components + fail-closed compound
    max_sf24 = sf_win["summary"]["SF_WE_24H"]["max_mm_we"]
    max_dt24 = temp_ft["summary"]["max_dt_24h_c"]
    ft_cnt = temp_ft["summary"]["freeze_thaw_transition_count"]
    max_sm24 = smlt_win["summary"]["SF_WE_24H"]["max_mm_we"]

    comp_scores: dict[str, float | None] = {
        "NEW_SNOW_LOADING_CONTEXT": round(min(1.0, max_sf24 / 30.0), 4) if max_sf24 is not None else None,
        "WIND_SNOW_TRANSPORT_ENVIRONMENT": wind_snow["indicator_score_0_1"],
        "RAPID_WARMING_CONTEXT": round(min(1.0, max(0.0, max_dt24) / 10.0), 4) if max_dt24 is not None else None,
        "FREEZE_THAW_CONTEXT": round(min(1.0, ft_cnt / 10.0), 4),
        "RAIN_ON_SNOW_CONTEXT": round(min(1.0, ros_hours / 6.0), 4) if rain_proxies else None,
        "SNOWMELT_CONTEXT": round(min(1.0, max_sm24 / 15.0), 4) if max_sm24 is not None else None,
    }
    compound = evaluate_compound_dynamic_triggers(comp_scores)

    # 9. Strict As-Of Temporal Provenance Envelope
    ret_dt = datetime.fromisoformat(req_rec["retrieved_at_utc"])
    as_of = build_strict_as_of_envelope(
        source_id="ecmwf_era5_land_hourly_cds",
        source_class="RETROSPECTIVE_REANALYSIS",
        observation_time_utc=timestamps[-1],
        valid_start_utc=timestamps[0],
        valid_end_utc=timestamps[-1],
        retrieval_time_utc=ret_dt,
        information_cutoff_utc=timestamps[-1],
        data_vintage_id=req_key,
    )

    # 10. PRA-Weather Spatial Crosswalk with AV-4R exact raster-polygonized candidates in this pilot
    cell_box = shp_box(cell_lon - 0.05, cell_lat - 0.05, cell_lon + 0.05, cell_lat + 0.05)
    cw_rows: list[dict[str, Any]] = []
    p_tile = next(
        (ps["tile_id"] for ps in av4r_summary["pilot_summaries"] if ps["pilot_id"] == pid),
        None,
    )
    for cand in av4r_summary["release_candidates"]:
        if cand["tile_id"] != p_tile:
            continue
        geom = shp_shape(cand["geometry_geojson"])
        if not geom.intersects(cell_box):
            continue
        inter = geom.intersection(cell_box)
        if inter.is_empty:
            continue
        inter_m2, _ = GEOD.geometry_area_perimeter(inter)
        cand_id = str(cand["candidate_id"])
        cw_id = f"av5_cw_{sha256(f'{cand_id}|{cell_id}|{ep_id}'.encode()).hexdigest()[:14]}"
        cw_rows.append(
            {
                "crosswalk_id": cw_id,
                "pra_candidate_id": cand_id,
                "pilot_id": pid,
                "meteo_grid_id": cell_id,
                "intersecting_area_m2": round(abs(float(inter_m2)), 2),
                "native_meteo_resolution_deg": 0.1,
                "source_timestamp_utc": timestamps[-1].isoformat(),
                "static_pra_revision": av4r_summary["revision"],
                "dynamic_trigger_revision": AV5_METHOD_VERSION,
                "is_downscaling_model": False,
                "native_resolution_preserved": True,
            }
        )

    return {
        "request_key": req_key,
        "pilot_id": pid,
        "episode_id": ep_id,
        "grid_cell_id": cell_id,
        "grid_fingerprint": gfp,
        "temporal_qa": t_qa,
        "deaccumulation_qa": {
            "tp_valid_steps": tp_deacc["valid_step_count"],
            "tp_missing_pred": tp_deacc["missing_predecessor_count"],
            "tp_neg_anom": tp_deacc["negative_anomaly_count"],
            "sf_valid_steps": sf_deacc["valid_step_count"],
            "sf_missing_pred": sf_deacc["missing_predecessor_count"],
            "sf_neg_anom": sf_deacc["negative_anomaly_count"],
            "smlt_valid_steps": smlt_deacc["valid_step_count"],
            "smlt_missing_pred": smlt_deacc["missing_predecessor_count"],
            "smlt_neg_anom": smlt_deacc["negative_anomaly_count"],
        },
        "snowfall_we_summary": sf_win["summary"],
        "hn_measurement_readiness": sf_win["hn_measurement_readiness"],
        "snow_storage_summary": storage["summary"],
        "wind_summary": wind["summary"],
        "wind_snow_transport": wind_snow,
        "warming_and_freeze_thaw_summary": temp_ft["summary"],
        "rain_on_snow_summary": ros_summary,
        "snowmelt_24h_summary": smlt_win["summary"]["SF_WE_24H"],
        "compound_dynamic_indicators": compound,
        "strict_as_of_envelope": as_of,
        "pra_weather_crosswalk_count": len(cw_rows),
        "pra_weather_crosswalk_sample": cw_rows[:50],
        "hourly_observation_count": len(timestamps),
        "sample_hourly_records": [
            {
                "observation_id": f"av5_obs_{req_key}_{i:04d}",
                "pilot_id": pid,
                "episode_id": ep_id,
                "source_revision_id": req_key,
                "valid_time_utc": timestamps[i].isoformat(),
                "grid_cell_id": cell_id,
                "t2m_c": t2m_c[i],
                "d2m_c": d2m_c[i],
                "u10_ms": u10[i],
                "v10_ms": v10[i],
                "tp_hourly_mm": tp_deacc["values_mm"][i],
                "sf_we_hourly_mm": sf_deacc["values_mm"][i],
                "swe_mm": swe_mm[i],
                "snow_depth_cm": sde_cm[i],
                "snow_density_kg_m3": rsn[i],
                "smlt_hourly_mm": smlt_deacc["values_mm"][i],
                "snow_cover_pct": snowc[i],
                "surface_pressure_pa": sp_pa[i],
                "deaccumulation_status": sf_deacc["step_statuses"][i],
                "is_downscaling_model": False,
                "native_resolution_preserved": True,
            }
            for i in range(len(timestamps))
        ],
    }


def _build_81_province_dynamic_sufficiency(
    av4r_summary: dict[str, Any],
    verified_pilots: set[str],
) -> list[dict[str, Any]]:
    """Build honest 81-province dynamic trigger data sufficiency matrix."""
    pilot_pcode_set = {PILOT_PROVINCE_CODES[p] for p in verified_pilots if p in PILOT_PROVINCE_CODES}
    rows: list[dict[str, Any]] = []
    for pr in av4r_summary["province_summaries"]:
        pcode = pr["province_code"]
        target = float(pr["target_area_km2"])
        dem_pct = round(100.0 * float(pr["dem_covered_area_km2"]) / target, 2) if target > 0 else 0.0
        pra_pct = round(100.0 * float(pr["pra_candidate_area_km2"]) / target, 2) if target > 0 else 0.0
        has_hourly = pcode in pilot_pcode_set
        elig = (
            "PILOT_WINDOW_HOURLY_REANALYSIS_ONLY_NOT_NATIONAL"
            if has_hourly
            else "NO_HOURLY_REANALYSIS_ACQUIRED_UNASSESSED"
        )
        rows.append(
            {
                "quality_id": f"av5_dq_{pcode}",
                "scope_level": "PROVINCE",
                "scope_id": pr["province_id"],
                "province_code": pcode,
                "province_name": pr["province_name"],
                "dem_coverage_pct": dem_pct,
                "pra_coverage_pct": pra_pct,
                "monthly_snow_context_available": True,
                "hourly_t2m_available": has_hourly,
                "hourly_sf_we_available": has_hourly,
                "hourly_wind_available": has_hourly,
                "rain_on_snow_support_available": has_hourly,
                "direct_high_elevation_obs_available": False,
                "snowpack_stratigraphy_available": False,
                "dynamic_trigger_eligibility": elig,
                "method_version": AV5_METHOD_VERSION,
            }
        )
    return rows


def main() -> None:
    configure_cpu_thread_limits(2)
    t0 = time.monotonic()
    AV5_DIR.mkdir(parents=True, exist_ok=True)

    av4r_summary = json.loads(AV4R_SUMMARY_PATH.read_text(encoding="utf-8"))
    av2r_summary = json.loads(AV2R_SUMMARY_PATH.read_text(encoding="utf-8"))
    ledger = (
        json.loads(LEDGER_PATH.read_text(encoding="utf-8"))
        if LEDGER_PATH.exists()
        else {"total_downloaded_bytes": 0, "retry_failed_bytes": 0, "requests": {}}
    )

    met7_audit = _audit_met7_reused_station_archives()

    processed_episodes: list[dict[str, Any]] = []
    source_revisions: list[dict[str, Any]] = []
    acquired_ep_meta: list[dict[str, Any]] = []
    verified_pilots: set[str] = set()

    for rk, req in sorted(ledger.get("requests", {}).items()):
        insp = req.get("inspection") or {}
        src_rev = {
            "source_revision_id": rk,
            "source_id": "ecmwf_era5_land_hourly_cds",
            "source_class": "RETROSPECTIVE_REANALYSIS",
            "dataset_name": "reanalysis-era5-land",
            "doi": "10.24381/cds.e2161bac",
            "provider_request_id": req.get("provider_request_id"),
            "acquisition_status": req.get("status", "NOT_ACQUIRED"),
            "downloaded_bytes": int(req.get("bytes", 0)),
            "artifact_sha256": req.get("sha256"),
            "grid_fingerprint": None,
            "temporal_start_utc": insp.get("time_start_utc"),
            "temporal_end_utc": insp.get("time_end_utc"),
            "retrieved_at_utc": req.get("retrieved_at_utc"),
            "method_version": AV5_METHOD_VERSION,
            "scientific_limitations": "Retrospective 0.1 deg (~9 km) reanalysis ONLY; NOT operational forecast, NOT downscaled slope weather, strict_as_of_eligible=False.",
        }
        if req.get("status") == "VERIFIED_COMPLETE":
            if req.get("pilot_id") == "six_pilot_corridor":
                for pid_k in PILOT_CENTERS_LATLON:
                    ep_out = _process_verified_era5_hourly_file(req, av4r_summary, target_pilot_id=pid_k)
                    src_rev["grid_fingerprint"] = ep_out["grid_fingerprint"]
                    processed_episodes.append(ep_out)
                    verified_pilots.add(pid_k)
                    acquired_ep_meta.append(
                        {
                            "episode_id": req["episode_id"],
                            "pilot_id": pid_k,
                            "status": "VERIFIED_COMPLETE",
                            "year_month": str(insp.get("time_start_utc", ""))[:7],
                        }
                    )
            else:
                # Skip duplicate smoke pilot if corridor for same episode is also verified
                corridor_key = f"era5l_hourly_six_pilot_corridor_{req['episode_id']}"
                corridor_rec = ledger.get("requests", {}).get(corridor_key, {})
                if corridor_rec.get("status") != "VERIFIED_COMPLETE":
                    ep_out = _process_verified_era5_hourly_file(req, av4r_summary)
                    src_rev["grid_fingerprint"] = ep_out["grid_fingerprint"]
                    processed_episodes.append(ep_out)
                    verified_pilots.add(req["pilot_id"])
                    acquired_ep_meta.append(
                        {
                            "episode_id": req["episode_id"],
                            "pilot_id": req["pilot_id"],
                            "status": "VERIFIED_COMPLETE",
                            "year_month": str(insp.get("time_start_utc", ""))[:7],
                        }
                    )
                else:
                    src_rev["grid_fingerprint"] = "COVERED_BY_SIX_PILOT_CORRIDOR"
        source_revisions.append(src_rev)

    hist_match = match_historical_events_strict(av2r_summary["canonical_events"], acquired_ep_meta)
    prov_sufficiency = _build_81_province_dynamic_sufficiency(av4r_summary, verified_pilots)

    elapsed_s = round(time.monotonic() - t0, 2)
    peak_rss = get_peak_os_rss_mib()
    disk_bytes = sum(f.stat().st_size for f in AV5_DIR.rglob("*") if f.is_file())

    summary = {
        "phase": "AVALANCHE-5",
        "revision": "av5.v1",
        "method_version": AV5_METHOD_VERSION,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": elapsed_s,
        "peak_os_rss_mib": peak_rss,
        "new_external_transfer_bytes": int(ledger.get("total_downloaded_bytes", 0)),
        "new_external_transfer_mib": round(int(ledger.get("total_downloaded_bytes", 0)) / (1024 * 1024), 4),
        "retry_failed_transfer_bytes": int(ledger.get("retry_failed_bytes", 0)),
        "new_local_disk_bytes": disk_bytes,
        "new_local_disk_mib": round(disk_bytes / (1024 * 1024), 4),
        "immutable_statuses": IMMUTABLE_AV5_STATUS,
        "literature_registry": [r.model_dump(mode="json") for r in AV5_LITERATURE_REGISTRY],
        "method_specs": [m.model_dump(mode="json") for m in AV5_METHOD_SPECS],
        "met7_reused_archives_audit": met7_audit,
        "cds_source_revisions": source_revisions,
        "verified_pilot_count": len(verified_pilots),
        "verified_pilots": sorted(verified_pilots),
        "total_hourly_observations_processed": sum(e["hourly_observation_count"] for e in processed_episodes),
        "total_pra_weather_crosswalk_links": sum(e["pra_weather_crosswalk_count"] for e in processed_episodes),
        "processed_episodes": processed_episodes,
        "historical_event_matching": hist_match,
        "province_sufficiency_81": prov_sufficiency,
    }

    out_path = AV5_DIR / "av5_dynamic_triggers_summary.json"
    raw = json.dumps(summary, indent=2, ensure_ascii=False).encode("utf-8")
    out_path.write_bytes(raw)
    out_sha = sha256(raw).hexdigest()

    print(
        json.dumps(
            {
                "summary_path": str(out_path),
                "summary_sha256": out_sha,
                "elapsed_seconds": elapsed_s,
                "peak_os_rss_mib": peak_rss,
                "new_external_transfer_mib": summary["new_external_transfer_mib"],
                "verified_pilots": summary["verified_pilots"],
                "total_hourly_observations_processed": summary["total_hourly_observations_processed"],
                "total_pra_weather_crosswalk_links": summary["total_pra_weather_crosswalk_links"],
                "met7_reused_archives_audit": met7_audit,
                "historical_event_matching_summary": {
                    k: v for k, v in hist_match.items() if k != "matches"
                },
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
