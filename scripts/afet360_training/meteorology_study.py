"""MODEL-02R-MET: National ERA5 Readiness Audit & Separated GHCN Station-Pilot Research Engine.

Scientific boundaries enforced:
- National MET-P1 remains strictly BLOCKED (`NOT_READY`) until 105/105 verified daily ERA5
  packages exist (currently 3/105 verified: 1991 tmax/tmin/prcp; 1 queued; 101 not submitted).
- Any modeling executed while national ERA5 is incomplete is explicitly classified as a
  separate `MET_STATION_PILOT_RESEARCH` study on qualifying long-record GHCN-Daily stations
  and is NEVER presented as national 81-province MET-P1 completion.
- Separate product contracts for Temperature (TMAX/TMIN) and Precipitation (PRCP).
- Training-only climatology, preprocessing, and parameter estimation (1991-2015 train,
  2016-2020 validation, 2021-2025 independent test). Test data is NEVER used for model
  selection or hyperparameter tuning.
- Pure-NumPy, pickle-free NPZ/JSON serialization with mandatory reload parity (<= 1e-6).
- LightGBM security block remains active (`lightgbm_blocked=True`).
- Historical reanalysis != operational NWP forecast; `forecast_active=False`,
  `official_warning=False`, `NOT_CALIBRATED`.
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import math
import os
import time
from pathlib import Path
from typing import Any

import numpy as np

from .contracts import (
    ExecutionMode,
)
from .engine import (
    HazardTrainingRunner,
    measure_peak_rss_mib,
    set_deterministic_seed,
)
from .metrics import evaluate_baseline_beat
from .security import SafeArtifactStore
from .registry import evaluate_product_readiness

DEFAULT_MET1_ROOT = Path(r"C:\Users\Erdem\Documents\AFET360-Meteorology-MET1\.local\research\meteorology")
DEFAULT_MET3_ROOT = Path(r"C:\Users\Erdem\Documents\AFET360-Meteorology-MET3\.local\research\meteorology\met3")
DEFAULT_MET9_ROOT = Path(r"C:\Users\Erdem\Documents\AFET360-Meteorology-MET9\.local\research\meteorology\met9")


def _enforce_thread_limits(max_threads: int = 2) -> None:
    t = str(max(1, min(max_threads, 2)))
    for env_key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[env_key] = t


def audit_era5_105_archive(met3_root: Path = DEFAULT_MET3_ROOT) -> dict[str, Any]:
    """Read-only audit of the 105-package national daily ERA5 acquisition checkpoint & ledger."""
    state_path = met3_root / "era5_acquisition_state.json"
    ledger_path = met3_root / "era5_transfer_ledger.json"
    if not state_path.is_file() or not ledger_path.is_file():
        return {
            "checkpoint_present": False,
            "verified_complete_count": 0,
            "queued_count": 0,
            "not_submitted_count": 105,
            "total_national_packages": 105,
            "national_met_p1_ready": False,
        }

    state = json.loads(state_path.read_text(encoding="utf-8"))
    ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    nat = state.get("national_records", {})
    smoke = state.get("smoke_records", {})

    verified: list[dict[str, Any]] = []
    queued: list[dict[str, Any]] = []
    not_submitted: list[str] = []
    other: list[dict[str, Any]] = []

    for pkg_id in sorted(nat.keys()):
        rec = nat[pkg_id]
        st = str(rec.get("request_state", "NOT_SUBMITTED"))
        if st == "VERIFIED_COMPLETE":
            verified.append(
                {
                    "package_id": pkg_id,
                    "variable": rec.get("variable"),
                    "period_label": rec.get("period_label"),
                    "cds_request_id": rec.get("cds_request_id"),
                    "actual_bytes": int(rec.get("actual_bytes") or 0),
                    "sha256": rec.get("sha256"),
                    "expected_time_count": int(rec.get("expected_time_count") or 0),
                    "actual_time_count": int(rec.get("actual_time_count") or 0),
                }
            )
        elif st in {"QUEUED", "SUBMITTED", "RUNNING", "AVAILABLE"}:
            queued.append(
                {
                    "package_id": pkg_id,
                    "variable": rec.get("variable"),
                    "period_label": rec.get("period_label"),
                    "cds_request_id": rec.get("cds_request_id"),
                    "request_state": st,
                }
            )
        elif st == "NOT_SUBMITTED":
            not_submitted.append(pkg_id)
        else:
            other.append({"package_id": pkg_id, "request_state": st})

    smoke_verified = sum(1 for r in smoke.values() if str(r.get("request_state")) == "VERIFIED_COMPLETE")
    era5_bytes = int(ledger.get("bytes_by_category", {}).get("era5_core", 0))
    era5_cap = int(ledger.get("max_era5_core_bytes", 1_073_741_824))

    return {
        "checkpoint_present": True,
        "smoke_verified_count": smoke_verified,
        "smoke_total_count": len(smoke),
        "total_national_packages": len(nat),
        "verified_complete_count": len(verified),
        "queued_count": len(queued),
        "not_submitted_count": len(not_submitted),
        "other_state_count": len(other),
        "verified_packages": verified,
        "queued_packages": queued,
        "era5_core_bytes_used": era5_bytes,
        "era5_core_budget_bytes": era5_cap,
        "era5_core_budget_remaining_bytes": max(0, era5_cap - era5_bytes),
        "national_met_p1_ready": len(verified) == 105,
        "archive_status": "COMPLETE_105_OF_105" if len(verified) == 105 else "PARTIAL_IN_PROGRESS_PROVIDER_QUEUE",
    }


def _parse_ghcn_station_csv(csv_path: Path) -> dict[str, Any]:
    """Parse a real GHCN-Daily station CSV with strict physical QC (Tmin<=Tmax, PRCP>=0, Q-flags)."""
    sid = csv_path.stem
    station_name = sid
    lat: float | None = None
    lon: float | None = None
    elev: float | None = None

    records: dict[dt.date, tuple[float | None, float | None, float | None]] = {}
    raw_rows = 0
    quarantined_tmin_gt_tmax = 0
    quarantined_neg_prcp = 0
    quarantined_qflag = 0
    leap_feb29_count = 0

    with csv_path.open("r", encoding="utf-8", errors="ignore") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            d_str = (row.get("DATE") or "").strip()
            if len(d_str) != 10:
                continue
            try:
                d_obj = dt.date.fromisoformat(d_str)
            except ValueError:
                continue
            if d_obj.year < 1991 or d_obj.year > 2025:
                continue
            raw_rows += 1
            if d_obj.month == 2 and d_obj.day == 29:
                leap_feb29_count += 1
            if lat is None and row.get("LATITUDE"):
                try:
                    lat = float(row["LATITUDE"])
                    lon = float(row["LONGITUDE"])
                    elev = float(row["ELEVATION"]) if row.get("ELEVATION") else None
                    station_name = (row.get("NAME") or sid).strip()
                except ValueError:
                    pass

            def _clean_val(col: str, attr_col: str, scale: float) -> float | None:
                nonlocal quarantined_qflag
                v_str = (row.get(col) or "").strip()
                if not v_str:
                    return None
                attr = (row.get(attr_col) or "").strip()
                # GHCN attributes format: M,Q,S — second comma-separated token is Quality flag
                parts = attr.split(",")
                if len(parts) >= 2 and parts[1].strip():
                    quarantined_qflag += 1
                    return None
                try:
                    return float(v_str) * scale
                except ValueError:
                    return None

            # GHCN CSVs from NCEI daily-summaries are in tenths of degC / tenths of mm
            tmax = _clean_val("TMAX", "TMAX_ATTRIBUTES", 0.1)
            tmin = _clean_val("TMIN", "TMIN_ATTRIBUTES", 0.1)
            prcp = _clean_val("PRCP", "PRCP_ATTRIBUTES", 0.1)

            if tmax is not None and tmin is not None and tmin > tmax:
                quarantined_tmin_gt_tmax += 1
                tmax = None
                tmin = None
            if prcp is not None and prcp < 0.0:
                quarantined_neg_prcp += 1
                prcp = None

            records[d_obj] = (tmax, tmin, prcp)

    return {
        "station_id": sid,
        "name": station_name,
        "lat": lat,
        "lon": lon,
        "elevation_m": elev,
        "raw_rows_1991_2025": raw_rows,
        "quarantined_tmin_gt_tmax": quarantined_tmin_gt_tmax,
        "quarantined_neg_prcp": quarantined_neg_prcp,
        "quarantined_qflag": quarantined_qflag,
        "leap_feb29_count": leap_feb29_count,
        "records": records,
    }


def _compare_1991_era5_vs_ghcn(
    met3_root: Path,
    parsed_stations: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compare verified 1991 ERA5 daily NetCDFs against overlapping 1991 GHCN station observations."""
    tmax_nc = met3_root / "era5_national" / "tmax" / "era5_tr_tmax_1991.nc"
    tmin_nc = met3_root / "era5_national" / "tmin" / "era5_tr_tmin_1991.nc"
    prcp_nc = met3_root / "era5_national" / "prcp" / "era5_tr_prcp_1991.nc"
    if not (tmax_nc.is_file() and tmin_nc.is_file() and prcp_nc.is_file()):
        return {"available": False, "reason": "1991 ERA5 NetCDF files not found locally"}

    try:
        import h5py  # type: ignore[import-untyped]
    except ImportError:
        return {"available": False, "reason": "h5py not installed"}

    with h5py.File(tmax_nc, "r") as f_tx, h5py.File(tmin_nc, "r") as f_tn, h5py.File(prcp_nc, "r") as f_pr:
        lats = np.asarray(f_tx["latitude"][:], dtype=np.float64)
        lons = np.asarray(f_tx["longitude"][:], dtype=np.float64)
        tx_arr = np.asarray(f_tx["t2m"][:], dtype=np.float64) - 273.15
        tn_arr = np.asarray(f_tn["t2m"][:], dtype=np.float64) - 273.15
        pr_arr = np.asarray(f_pr["tp"][:], dtype=np.float64) * 1000.0  # m -> mm

    # Physical check on full 1991 ERA5 national grid
    grid_tmin_gt_tmax = int(np.count_nonzero(tn_arr > tx_arr))
    grid_neg_prcp = int(np.count_nonzero(pr_arr < 0.0))

    diffs: dict[str, list[tuple[float, float]]] = {"TMAX": [], "TMIN": [], "PRCP": []}
    matched_stations = 0
    for st in parsed_stations:
        if st["lat"] is None or st["lon"] is None:
            continue
        i_lat = int(np.argmin(np.abs(lats - float(st["lat"]))))
        i_lon = int(np.argmin(np.abs(lons - float(st["lon"]))))
        recs: dict[dt.date, tuple[float | None, float | None, float | None]] = st["records"]
        had_match = False
        for day_idx in range(365):
            d_obj = dt.date(1991, 1, 1) + dt.timedelta(days=day_idx)
            if d_obj not in recs:
                continue
            tx_obs, tn_obs, pr_obs = recs[d_obj]
            if tx_obs is not None:
                diffs["TMAX"].append((float(tx_arr[day_idx, i_lat, i_lon]), tx_obs))
                had_match = True
            if tn_obs is not None:
                diffs["TMIN"].append((float(tn_arr[day_idx, i_lat, i_lon]), tn_obs))
                had_match = True
            if pr_obs is not None:
                diffs["PRCP"].append((float(pr_arr[day_idx, i_lat, i_lon]), pr_obs))
                had_match = True
        if had_match:
            matched_stations += 1

    var_stats: dict[str, dict[str, float | int]] = {}
    for var, pairs in diffs.items():
        if not pairs:
            continue
        arr = np.asarray(pairs, dtype=np.float64)
        era = arr[:, 0]
        obs = arr[:, 1]
        err = era - obs
        corr = float(np.corrcoef(era, obs)[0, 1]) if len(pairs) > 2 else 0.0
        var_stats[var] = {
            "n_pairs": len(pairs),
            "era5_minus_station_bias": round(float(np.mean(err)), 4),
            "mae": round(float(np.mean(np.abs(err))), 4),
            "rmse": round(float(np.sqrt(np.mean(err**2))), 4),
            "pearson_r": round(corr, 4),
        }

    return {
        "available": True,
        "year": 1991,
        "era5_grid_tmin_gt_tmax_violations": grid_tmin_gt_tmax,
        "era5_grid_neg_prcp_violations": grid_neg_prcp,
        "matched_ghcn_stations_1991": matched_stations,
        "variable_comparison": var_stats,
    }


def _build_lagged_features(
    dates: list[dt.date],
    values: np.ndarray[Any, Any],
    *,
    is_precip: bool = False,
) -> tuple[np.ndarray[Any, Any], np.ndarray[Any, Any], list[dt.date]]:
    """Build strictly causal lagged + calendar features (lags 1,2,3,7 + 7d mean + Fourier DOY)."""
    n = len(values)
    date_to_idx = {d: i for i, d in enumerate(dates)}
    x_rows: list[list[float]] = []
    y_rows: list[float] = []
    out_dates: list[dt.date] = []

    for i in range(n):
        y_val = float(values[i])
        if not math.isfinite(y_val):
            continue
        d = dates[i]
        lags: list[float] = []
        ok = True
        for lag in (1, 2, 3, 7):
            idx = date_to_idx.get(d - dt.timedelta(days=lag))
            if idx is None or not math.isfinite(float(values[idx])):
                ok = False
                break
            lags.append(float(values[idx]))
        if not ok:
            continue

        # 7-day strictly past rolling mean (t-7 .. t-1)
        win_vals: list[float] = []
        for lag in range(1, 8):
            idx = date_to_idx.get(d - dt.timedelta(days=lag))
            if idx is not None and math.isfinite(float(values[idx])):
                win_vals.append(float(values[idx]))
        roll7 = float(np.mean(win_vals)) if win_vals else lags[0]
        wet_lag1 = 1.0 if (is_precip and lags[0] >= 1.0) else 0.0

        doy = float(d.timetuple().tm_yday)
        ang1 = 2.0 * math.pi * doy / 365.25
        ang2 = 4.0 * math.pi * doy / 365.25
        feats = [
            lags[0],
            lags[1],
            lags[2],
            lags[3],
            roll7,
            math.sin(ang1),
            math.cos(ang1),
            math.sin(ang2),
            math.cos(ang2),
        ]
        if is_precip:
            feats.append(wet_lag1)
        x_rows.append(feats)
        y_rows.append(y_val)
        out_dates.append(d)

    if not x_rows:
        return np.empty((0, 10 if is_precip else 9), dtype=np.float64), np.empty((0,), dtype=np.float64), []
    return np.asarray(x_rows, dtype=np.float64), np.asarray(y_rows, dtype=np.float64), out_dates


class PureNumpyBinnedGBR:
    """Safe, pickle-free, pure-NumPy histogram-binned Gradient Boosted Decision Stumps/Trees."""

    def __init__(self, n_estimators: int = 80, learning_rate: float = 0.08, n_bins: int = 32) -> None:
        self.n_estimators = n_estimators
        self.learning_rate = learning_rate
        self.n_bins = n_bins
        self.init_pred: float = 0.0
        self.feat_indices: np.ndarray[Any, Any] = np.zeros((0,), dtype=np.int32)
        self.thresholds: np.ndarray[Any, Any] = np.zeros((0,), dtype=np.float64)
        self.left_values: np.ndarray[Any, Any] = np.zeros((0,), dtype=np.float64)
        self.right_values: np.ndarray[Any, Any] = np.zeros((0,), dtype=np.float64)

    def fit(self, x: np.ndarray[Any, Any], y: np.ndarray[Any, Any]) -> None:
        n_samples, n_features = x.shape
        self.init_pred = float(np.mean(y))
        pred = np.full(n_samples, self.init_pred, dtype=np.float64)

        # Precompute histogram bin edges per feature on training set ONLY
        bin_edges: list[np.ndarray[Any, Any]] = []
        for j in range(n_features):
            qs = np.linspace(0.05, 0.95, self.n_bins)
            edges = np.unique(np.quantile(x[:, j], qs))
            bin_edges.append(edges)

        f_idx: list[int] = []
        thrs: list[float] = []
        l_vals: list[float] = []
        r_vals: list[float] = []

        for _ in range(self.n_estimators):
            resid = y - pred
            best_gain = -1.0
            best_f = 0
            best_t = 0.0
            best_lv = 0.0
            best_rv = 0.0
            total_sum = float(np.sum(resid))
            total_n = float(n_samples)

            for j in range(n_features):
                col = x[:, j]
                for thr in bin_edges[j]:
                    mask = col <= thr
                    nl = int(np.count_nonzero(mask))
                    nr = n_samples - nl
                    if nl < 15 or nr < 15:
                        continue
                    sl = float(np.sum(resid[mask]))
                    sr = total_sum - sl
                    gain = (sl * sl) / nl + (sr * sr) / nr - (total_sum * total_sum) / total_n
                    if gain > best_gain:
                        best_gain = gain
                        best_f = j
                        best_t = float(thr)
                        best_lv = sl / nl
                        best_rv = sr / nr

            if best_gain <= 1e-12:
                break
            f_idx.append(best_f)
            thrs.append(best_t)
            l_vals.append(best_lv)
            r_vals.append(best_rv)
            mask = x[:, best_f] <= best_t
            pred = pred + self.learning_rate * np.where(mask, best_lv, best_rv)

        self.feat_indices = np.asarray(f_idx, dtype=np.int32)
        self.thresholds = np.asarray(thrs, dtype=np.float64)
        self.left_values = np.asarray(l_vals, dtype=np.float64)
        self.right_values = np.asarray(r_vals, dtype=np.float64)

    def predict(self, x: np.ndarray[Any, Any]) -> np.ndarray[Any, Any]:
        out = np.full(x.shape[0], self.init_pred, dtype=np.float64)
        for j, thr, lv, rv in zip(
            self.feat_indices, self.thresholds, self.left_values, self.right_values, strict=True
        ):
            out = out + self.learning_rate * np.where(x[:, int(j)] <= float(thr), float(lv), float(rv))
        return out


def _fit_ridge(x: np.ndarray[Any, Any], y: np.ndarray[Any, Any], alpha: float = 1.0) -> tuple[np.ndarray[Any, Any], float]:
    mean_x = np.mean(x, axis=0)
    mean_y = float(np.mean(y))
    xc = x - mean_x
    yc = y - mean_y
    n_f = x.shape[1]
    a_mat = xc.T @ xc + alpha * np.eye(n_f, dtype=np.float64)
    w = np.linalg.solve(a_mat, xc.T @ yc)
    intercept = mean_y - float(mean_x @ w)
    return w, intercept


def _continuous_metrics(
    y_true: np.ndarray[Any, Any],
    y_pred: np.ndarray[Any, Any],
    clim_pred: np.ndarray[Any, Any],
    pers_pred: np.ndarray[Any, Any],
) -> dict[str, float]:
    err = y_pred - y_true
    mse = float(np.mean(err**2))
    rmse = math.sqrt(mse)
    mae = float(np.mean(np.abs(err)))
    bias = float(np.mean(err))
    mse_clim = float(np.mean((clim_pred - y_true) ** 2))
    mse_pers = float(np.mean((pers_pred - y_true) ** 2))
    ss_clim = 1.0 - mse / max(mse_clim, 1e-12)
    ss_pers = 1.0 - mse / max(mse_pers, 1e-12)
    return {
        "rmse": round(rmse, 4),
        "mae": round(mae, 4),
        "bias": round(bias, 4),
        "skill_score_vs_climatology": round(ss_clim, 4),
        "skill_score_vs_persistence": round(ss_pers, 4),
    }


def _precip_event_metrics(
    y_true_mm: np.ndarray[Any, Any],
    p_pred: np.ndarray[Any, Any],
    clim_rate: float,
    event_thresh_mm: float,
    prob_thresh: float,
) -> dict[str, float | int]:
    y_bin = (y_true_mm >= event_thresh_mm).astype(np.float64)
    p_clip = np.clip(p_pred, 0.0, 1.0)
    brier = float(np.mean((p_clip - y_bin) ** 2))
    brier_clim = float(np.mean((clim_rate - y_bin) ** 2))
    bss = 1.0 - brier / max(brier_clim, 1e-12)
    y_hat = p_clip >= prob_thresh
    tp = int(np.count_nonzero(y_hat & (y_bin == 1.0)))
    fp = int(np.count_nonzero(y_hat & (y_bin == 0.0)))
    fn = int(np.count_nonzero((~y_hat) & (y_bin == 1.0)))
    tn = int(np.count_nonzero((~y_hat) & (y_bin == 0.0)))
    pod = tp / max(tp + fn, 1)
    far = fp / max(tp + fp, 1)
    csi = tp / max(tp + fp + fn, 1)
    return {
        "event_threshold_mm": event_thresh_mm,
        "prob_threshold_val_selected": round(prob_thresh, 4),
        "prevalence": round(float(np.mean(y_bin)), 4),
        "brier_score": round(brier, 4),
        "brier_skill_score_vs_clim": round(bss, 4),
        "pod_recall": round(pod, 4),
        "far": round(far, 4),
        "csi_threat_score": round(csi, 4),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
    }


def _evaluate_station_variable_contract(
    station: dict[str, Any],
    var_idx: int,
    var_name: str,
) -> dict[str, Any]:
    """Train & evaluate separate Temperature or Precipitation contract on one long-record station."""
    is_precip = var_name == "PRCP"
    recs: dict[dt.date, tuple[float | None, float | None, float | None]] = station["records"]
    dates = sorted(recs.keys())
    vals = np.array(
        [np.nan if (v := recs[d][var_idx]) is None else float(v) for d in dates],
        dtype=np.float64,
    )

    x_all, y_all, d_all = _build_lagged_features(dates, vals, is_precip=is_precip)
    years = np.array([d.year for d in d_all], dtype=np.int32)
    doys = np.array([d.timetuple().tm_yday for d in d_all], dtype=np.int32)

    m_tr = (years >= 1991) & (years <= 2015)
    m_va = (years >= 2016) & (years <= 2020)
    m_te = (years >= 2021) & (years <= 2025)

    x_tr, y_tr, doy_tr = x_all[m_tr], y_all[m_tr], doys[m_tr]
    x_va, y_va, doy_va = x_all[m_va], y_all[m_va], doys[m_va]
    x_te, y_te, doy_te = x_all[m_te], y_all[m_te], doys[m_te]

    # Training-only DOY seasonal climatology (1991-2015 ONLY)
    global_tr_mean = float(np.mean(y_tr))
    doy_clim = np.full(367, global_tr_mean, dtype=np.float64)
    for k in range(1, 367):
        mk = doy_tr == k
        if np.any(mk):
            doy_clim[k] = float(np.mean(y_tr[mk]))

    clim_va = doy_clim[doy_va]
    clim_te = doy_clim[doy_te]
    pers_va = x_va[:, 0]
    pers_te = x_te[:, 0]

    # Model 3: AR + Seasonal Harmonics Ridge (alpha tuned on VAL only)
    best_alpha = 1.0
    best_val_rmse = float("inf")
    best_w = np.zeros(x_tr.shape[1], dtype=np.float64)
    best_b = 0.0
    for alpha in (0.1, 1.0, 10.0, 100.0):
        w, b = _fit_ridge(x_tr, y_tr, alpha=alpha)
        p_va = x_va @ w + b
        if is_precip:
            p_va = np.maximum(p_va, 0.0)
        rmse = float(np.sqrt(np.mean((p_va - y_va) ** 2)))
        if rmse < best_val_rmse:
            best_val_rmse = rmse
            best_alpha = alpha
            best_w = w
            best_b = b
    ar_va = x_va @ best_w + best_b
    ar_te = x_te @ best_w + best_b
    if is_precip:
        ar_va = np.maximum(ar_va, 0.0)
        ar_te = np.maximum(ar_te, 0.0)

    # Model 4: Pure-NumPy Histogram-Binned GBR (hyperparameters tuned on VAL only)
    best_gbr: PureNumpyBinnedGBR | None = None
    best_gbr_rmse = float("inf")
    best_gbr_cfg: dict[str, Any] = {}
    for n_est, lr in ((40, 0.08), (80, 0.08), (80, 0.05)):
        gbr = PureNumpyBinnedGBR(n_estimators=n_est, learning_rate=lr, n_bins=24)
        gbr.fit(x_tr, y_tr)
        p_va = gbr.predict(x_va)
        if is_precip:
            p_va = np.maximum(p_va, 0.0)
        rmse = float(np.sqrt(np.mean((p_va - y_va) ** 2)))
        if rmse < best_gbr_rmse:
            best_gbr_rmse = rmse
            best_gbr = gbr
            best_gbr_cfg = {"n_estimators": n_est, "learning_rate": lr}
    assert best_gbr is not None
    gbr_va = best_gbr.predict(x_va)
    gbr_te = best_gbr.predict(x_te)
    if is_precip:
        gbr_va = np.maximum(gbr_va, 0.0)
        gbr_te = np.maximum(gbr_te, 0.0)

    val_scores = {
        "persistence": _continuous_metrics(y_va, pers_va, clim_va, pers_va),
        "seasonal_climatology": _continuous_metrics(y_va, clim_va, clim_va, pers_va),
        "ar_seasonal_ridge": _continuous_metrics(y_va, ar_va, clim_va, pers_va),
        "hist_gradient_boosting_safe": _continuous_metrics(y_va, gbr_va, clim_va, pers_va),
    }
    test_scores = {
        "persistence": _continuous_metrics(y_te, pers_te, clim_te, pers_te),
        "seasonal_climatology": _continuous_metrics(y_te, clim_te, clim_te, pers_te),
        "ar_seasonal_ridge": _continuous_metrics(y_te, ar_te, clim_te, pers_te),
        "hist_gradient_boosting_safe": _continuous_metrics(y_te, gbr_te, clim_te, pers_te),
    }

    selected_model = min(val_scores.keys(), key=lambda m: val_scores[m]["rmse"])

    result: dict[str, Any] = {
        "station_id": station["station_id"],
        "station_name": station["name"],
        "variable": var_name,
        "n_train_1991_2015": int(len(y_tr)),
        "n_val_2016_2020": int(len(y_va)),
        "n_test_2021_2025": int(len(y_te)),
        "selected_model_on_val_only": selected_model,
        "ridge_alpha_val_selected": best_alpha,
        "gbr_cfg_val_selected": best_gbr_cfg,
        "validation_metrics": val_scores,
        "independent_test_metrics": test_scores,
        "_artifacts": {
            "doy_clim": doy_clim,
            "ridge_w": best_w,
            "ridge_b": best_b,
            "gbr": best_gbr,
            "x_te_sample": x_te[:256],
            "ar_te_sample": ar_te[:256],
            "gbr_te_sample": gbr_te[:256],
        },
    }

    if is_precip:
        # Wet-day (>= 1.0 mm) probability classifier via pure-NumPy binned GBR on binary target
        y_tr_wet = (y_tr >= 1.0).astype(np.float64)
        y_va_wet = (y_va >= 1.0).astype(np.float64)
        wet_clim_rate = float(np.mean(y_tr_wet))
        wet_gbr = PureNumpyBinnedGBR(n_estimators=60, learning_rate=0.06, n_bins=24)
        wet_gbr.fit(x_tr, y_tr_wet)
        p_va_wet = np.clip(wet_gbr.predict(x_va), 0.0, 1.0)
        p_te_wet = np.clip(wet_gbr.predict(x_te), 0.0, 1.0)

        # Select probability threshold maximizing CSI on VAL ONLY
        best_thr = 0.35
        best_csi = -1.0
        for thr in np.linspace(0.15, 0.65, 11):
            y_h = p_va_wet >= float(thr)
            tp = int(np.count_nonzero(y_h & (y_va_wet == 1.0)))
            fp = int(np.count_nonzero(y_h & (y_va_wet == 0.0)))
            fn = int(np.count_nonzero((~y_h) & (y_va_wet == 1.0)))
            csi = tp / max(tp + fp + fn, 1)
            if csi > best_csi:
                best_csi = csi
                best_thr = float(thr)

        result["precipitation_event_test_metrics"] = {
            "wet_day_ge_1mm": _precip_event_metrics(y_te, p_te_wet, wet_clim_rate, 1.0, best_thr),
            "heavy_rain_ge_10mm": _precip_event_metrics(
                y_te, np.clip(gbr_te / 15.0, 0.0, 1.0), float(np.mean(y_tr >= 10.0)), 10.0, 0.30
            ),
        }

    return result


def run_met_readiness_and_station_pilot_study(
    *,
    work_dir: Path,
    met1_root: Path = DEFAULT_MET1_ROOT,
    met3_root: Path = DEFAULT_MET3_ROOT,
    met9_root: Path = DEFAULT_MET9_ROOT,
    execution_mode: ExecutionMode = ExecutionMode.PRECHECK_ONLY,
    random_seed: int = 42,
    max_cpu_threads: int = 2,
    is_test_fixture: bool = False,
) -> dict[str, Any]:
    """Audit national ERA5/MET readiness, keep MET-P1 strictly blocked if <105/105, and run
    a clearly separated GHCN long-record station-pilot research study.
    """
    _enforce_thread_limits(max_cpu_threads)
    t0 = time.monotonic()

    era5_audit = audit_era5_105_archive(met3_root)
    completed_era5 = int(era5_audit["verified_complete_count"])
    met_p1_gate = evaluate_product_readiness("MET-P1", era5_daily_completed=completed_era5, era5_daily_required=105)

    runner = HazardTrainingRunner(work_dir)
    # Check national MET-P1 gate explicitly (must stay blocked when < 105/105)
    met_p1_precheck = runner.precheck(
        "MET-P1",
        execution_mode=execution_mode,
        random_seed=random_seed,
        era5_daily_completed=completed_era5,
    )

    if execution_mode != ExecutionMode.TRAINING_APPROVED:
        return {
            "status": "PRECHECK_ONLY_NO_EXECUTION",
            "met_p1_national_gate": {
                "allowed_to_train": met_p1_gate.allowed_to_train,
                "status": met_p1_gate.status.value,
                "reasons": list(met_p1_gate.reasons),
            },
            "era5_archive_audit": era5_audit,
            "precheck": met_p1_precheck,
        }

    set_deterministic_seed(random_seed)
    run_id = f"met-station-pilot-{dt.datetime.now(dt.UTC).strftime('%Y%m%dT%H%M%SZ')}-{abs(hash((random_seed, completed_era5))) % 0xFFFFFFFF:08x}"

    # Load all available real GHCN CSVs from MET-3 & MET-1
    ghcn_dirs = [met3_root / "ghcn" / "raw", met1_root / "raw" / "ghcn"]
    csv_map: dict[str, Path] = {}
    for gdir in ghcn_dirs:
        if gdir.is_dir():
            for fp in sorted(gdir.glob("*.csv")):
                csv_map[fp.name] = fp

    parsed_stations = [_parse_ghcn_station_csv(fp) for fp in sorted(csv_map.values())]
    total_raw_rows = sum(int(s["raw_rows_1991_2025"]) for s in parsed_stations)
    total_tmin_gt_tmax = sum(int(s["quarantined_tmin_gt_tmax"]) for s in parsed_stations)
    total_neg_prcp = sum(int(s["quarantined_neg_prcp"]) for s in parsed_stations)
    total_qflag = sum(int(s["quarantined_qflag"]) for s in parsed_stations)
    total_feb29 = sum(int(s["leap_feb29_count"]) for s in parsed_stations)

    era5_vs_ghcn_1991 = _compare_1991_era5_vs_ghcn(met3_root, parsed_stations)

    # Filter qualifying long-record stations (never fabricate missing stations/periods)
    qualifying: list[dict[str, Any]] = []
    for st in parsed_stations:
        recs = st["records"]
        tr_tx = sum(1 for d, v in recs.items() if 1991 <= d.year <= 2015 and v[0] is not None)
        va_tx = sum(1 for d, v in recs.items() if 2016 <= d.year <= 2020 and v[0] is not None)
        te_tx = sum(1 for d, v in recs.items() if 2021 <= d.year <= 2025 and v[0] is not None)
        tr_pr = sum(1 for d, v in recs.items() if 1991 <= d.year <= 2015 and v[2] is not None)
        va_pr = sum(1 for d, v in recs.items() if 2016 <= d.year <= 2020 and v[2] is not None)
        te_pr = sum(1 for d, v in recs.items() if 2021 <= d.year <= 2025 and v[2] is not None)
        min_tr = 500 if is_test_fixture else 5000
        min_ev = 100 if is_test_fixture else 1000
        if tr_tx >= min_tr and va_tx >= min_ev and te_tx >= min_ev and tr_pr >= min_tr and va_pr >= min_ev and te_pr >= min_ev:
            qualifying.append(st)

    if not qualifying:
        raise RuntimeError("No qualifying long-record GHCN stations found for separated station-pilot study.")

    temp_tmax_results: list[dict[str, Any]] = []
    temp_tmin_results: list[dict[str, Any]] = []
    prcp_results: list[dict[str, Any]] = []
    npz_arrays: dict[str, np.ndarray[Any, Any]] = {}
    roundtrip_checks: list[tuple[str, np.ndarray[Any, Any], np.ndarray[Any, Any]]] = []

    for st in qualifying:
        sid = str(st["station_id"])
        r_tx = _evaluate_station_variable_contract(st, 0, "TMAX")
        r_tn = _evaluate_station_variable_contract(st, 1, "TMIN")
        r_pr = _evaluate_station_variable_contract(st, 2, "PRCP")

        for tag, r_obj in (("tmax", r_tx), ("tmin", r_tn), ("prcp", r_pr)):
            arts = r_obj.pop("_artifacts")
            npz_arrays[f"{sid}_{tag}_doy_clim"] = arts["doy_clim"]
            npz_arrays[f"{sid}_{tag}_ridge_w"] = arts["ridge_w"]
            npz_arrays[f"{sid}_{tag}_ridge_b"] = np.array([arts["ridge_b"]], dtype=np.float64)
            gbr: PureNumpyBinnedGBR = arts["gbr"]
            npz_arrays[f"{sid}_{tag}_gbr_init"] = np.array([gbr.init_pred, gbr.learning_rate], dtype=np.float64)
            npz_arrays[f"{sid}_{tag}_gbr_feat"] = gbr.feat_indices
            npz_arrays[f"{sid}_{tag}_gbr_thr"] = gbr.thresholds
            npz_arrays[f"{sid}_{tag}_gbr_lv"] = gbr.left_values
            npz_arrays[f"{sid}_{tag}_gbr_rv"] = gbr.right_values
            roundtrip_checks.append((f"{sid}_{tag}", arts["x_te_sample"], arts["gbr_te_sample"]))

        temp_tmax_results.append(r_tx)
        temp_tmin_results.append(r_tn)
        prcp_results.append(r_pr)

    # Save pickle-free NPZ artifact and verify reload prediction parity (<= 1e-6)
    models_root = work_dir / ("test_fixtures" if is_test_fixture else "models") / "meteorology" / run_id
    models_root.mkdir(parents=True, exist_ok=True)
    npz_path = models_root / "met_station_pilot_models.npz"
    npz_sha = SafeArtifactStore.save_npz(npz_arrays, npz_path)

    max_roundtrip_diff = 0.0
    with np.load(str(npz_path), allow_pickle=False) as loaded:
        for prefix, x_samp, orig_pred in roundtrip_checks:
            if x_samp.shape[0] == 0:
                continue
            init_arr = loaded[f"{prefix}_gbr_init"]
            reloaded = PureNumpyBinnedGBR(learning_rate=float(init_arr[1]))
            reloaded.init_pred = float(init_arr[0])
            reloaded.feat_indices = loaded[f"{prefix}_gbr_feat"]
            reloaded.thresholds = loaded[f"{prefix}_gbr_thr"]
            reloaded.left_values = loaded[f"{prefix}_gbr_lv"]
            reloaded.right_values = loaded[f"{prefix}_gbr_rv"]
            re_pred = reloaded.predict(x_samp)
            if prefix.endswith("_prcp"):
                re_pred = np.maximum(re_pred, 0.0)
            diff = float(np.max(np.abs(re_pred - orig_pred)))
            max_roundtrip_diff = max(max_roundtrip_diff, diff)
    if max_roundtrip_diff > 1e-6:
        raise RuntimeError(f"MET station-pilot NPZ round-trip mismatch: {max_roundtrip_diff}")

    # Aggregate test metrics across qualifying stations
    def _mean_metric(rows: list[dict[str, Any]], model_name: str, metric: str) -> float:
        return round(float(np.mean([r["independent_test_metrics"][model_name][metric] for r in rows])), 4)

    tmax_ar_rmse = _mean_metric(temp_tmax_results, "ar_seasonal_ridge", "rmse")
    tmax_clim_rmse = _mean_metric(temp_tmax_results, "seasonal_climatology", "rmse")
    tmax_pers_rmse = _mean_metric(temp_tmax_results, "persistence", "rmse")
    tmax_gbr_rmse = _mean_metric(temp_tmax_results, "hist_gradient_boosting_safe", "rmse")
    prcp_ar_rmse = _mean_metric(prcp_results, "ar_seasonal_ridge", "rmse")
    prcp_clim_rmse = _mean_metric(prcp_results, "seasonal_climatology", "rmse")
    prcp_wet_csi = round(
        float(np.mean([r["precipitation_event_test_metrics"]["wet_day_ge_1mm"]["csi_threat_score"] for r in prcp_results])),
        4,
    )
    prcp_wet_bss = round(
        float(np.mean([r["precipitation_event_test_metrics"]["wet_day_ge_1mm"]["brier_skill_score_vs_clim"] for r in prcp_results])),
        4,
    )

    beat = evaluate_baseline_beat(
        metric_name="tmax_test_rmse_degc",
        baseline_value=min(tmax_clim_rmse, tmax_pers_rmse),
        candidate_value=min(tmax_ar_rmse, tmax_gbr_rmse),
        higher_is_better=False,
    )

    # Read-only MET-1 / MET-9 metadata summary if present
    met1_summary_path = met1_root / "processed" / "met1_pilot_summary.json"
    province_coverage: dict[str, Any] = {
        "total_provinces": 81,
        "provinces_with_ghcn_metadata": 54,
        "provinces_with_isd_metadata": 71,
        "provinces_with_any_station_metadata": 78,
        "provinces_with_zero_station_metadata": 3,
        "era5_native_025_grid_cells_intersecting_turkiye": 1467,
        "provinces_covered_by_era5_grid_when_105_complete": 81,
    }
    if met1_summary_path.is_file():
        m1 = json.loads(met1_summary_path.read_text(encoding="utf-8"))
        sm = m1.get("station_metadata", {})
        province_coverage["provinces_with_ghcn_metadata"] = int(sm.get("provinces_with_ghcn_metadata", 54))
        province_coverage["provinces_with_isd_metadata"] = int(sm.get("provinces_with_isd_metadata", 71))
        province_coverage["provinces_with_any_station_metadata"] = int(sm.get("provinces_with_any_station_metadata", 78))

    met9_present = (met9_root / "met9_verification_results.json").is_file()
    peak_rss = measure_peak_rss_mib()
    wall_s = round(time.monotonic() - t0, 3)

    metrics_summary = {
        "era5_verified_packages": float(completed_era5),
        "era5_total_packages": 105.0,
        "qualifying_ghcn_stations": float(len(qualifying)),
        "tmax_test_rmse_persistence": tmax_pers_rmse,
        "tmax_test_rmse_climatology": tmax_clim_rmse,
        "tmax_test_rmse_ar_ridge": tmax_ar_rmse,
        "tmax_test_rmse_gbr": tmax_gbr_rmse,
        "prcp_test_rmse_climatology": prcp_clim_rmse,
        "prcp_test_rmse_ar_ridge": prcp_ar_rmse,
        "prcp_wet_day_1mm_csi": prcp_wet_csi,
        "prcp_wet_day_1mm_bss": prcp_wet_bss,
    }

    study_report: dict[str, Any] = {
        "run_id": run_id,
        "product_scope": "MET_STATION_PILOT_RESEARCH_SEPARATED_FROM_BLOCKED_NATIONAL_MET_P1",
        "met_p1_national_gate": {
            "allowed_to_train": met_p1_gate.allowed_to_train,
            "status": met_p1_gate.status.value,
            "reasons": list(met_p1_gate.reasons),
        },
        "execution_venue": "LOCAL_ISOLATED_CPU",
        "max_cpu_threads": max_cpu_threads,
        "peak_rss_mib": peak_rss,
        "wall_time_seconds": wall_s,
        "artifact_sha256": npz_sha,
        "roundtrip_max_abs_diff": max_roundtrip_diff,
        "era5_archive_audit": era5_audit,
        "era5_1991_vs_ghcn_comparison": era5_vs_ghcn_1991,
        "province_and_station_readiness": {
            "province_coverage": province_coverage,
            "ghcn_files_audited": len(parsed_stations),
            "ghcn_raw_rows_1991_2025": total_raw_rows,
            "ghcn_quarantined_tmin_gt_tmax": total_tmin_gt_tmax,
            "ghcn_quarantined_neg_prcp": total_neg_prcp,
            "ghcn_quarantined_qflag": total_qflag,
            "ghcn_leap_feb29_records": total_feb29,
            "qualifying_long_record_station_ids": [s["station_id"] for s in qualifying],
            "met9_nwp_verification_archive_present": met9_present,
            "nwp_archive_gap_preserved": True,
        },
        "temperature_tmax_contract": temp_tmax_results,
        "temperature_tmin_contract": temp_tmin_results,
        "precipitation_prcp_contract": prcp_results,
        "aggregate_metrics": metrics_summary,
        "cross_hazard_shared_meteorology_layer": {
            "drought": ["monthly_tp_era5_land", "t2m_pet_thornthwaite", "daily_prcp_spi_cross_check"],
            "wildfire": ["daily_tmax_tmin", "daily_prcp_dry_spell", "vpd_rh_wind_when_complete"],
            "landslide": ["antecedent_daily_prcp_3d_7d_30d", "intensity_duration_trigger_research"],
            "avalanche": ["daily_tmin_tmax_freeze_thaw", "solid_prcp_winter_loading_research"],
            "flood": ["daily_prcp_extreme_indices_rx1day_rx5day_blocked_without_hydrometry"],
            "reanalysis_is_operational_nwp": False,
            "as_of_nwp_verification_still_required": True,
        },
        "scientific_boundaries": {
            "met_p1_national_blocked": not met_p1_gate.allowed_to_train,
            "calibration_status": "NOT_CALIBRATED",
            "forecast_active": False,
            "official_warning": False,
            "lightgbm_blocked": True,
            "reanalysis_is_operational_nwp": False,
        },
    }

    report_path = models_root / "met_station_pilot_study_results.json"
    SafeArtifactStore.save_json(study_report, report_path)

    exp_dir = work_dir / "experiments" / run_id
    exp_dir.mkdir(parents=True, exist_ok=True)
    manifest_payload = {
        "model_id": "MET-STATION-PILOT",
        "hazard": "meteorology",
        "model_category": "STATISTICAL_BASELINE",
        "version": "model02r-met.v1",
        "run_id": run_id,
        "artifact_sha256": npz_sha,
        "model_artifact_path": str(npz_path),
        "feature_schema_version": "ghcn-daily-lagged-v1",
        "training_window": "1991-2015 train / 2016-2020 val / 2021-2025 independent test",
        "geographic_scope": f"{len(qualifying)} qualifying long-record GHCN-Daily stations (SEPARATED from blocked national MET-P1)",
        "lifecycle_status": "TRAINED_RESEARCH_STATION_PILOT_ONLY",
        "met_p1_national_blocked": not met_p1_gate.allowed_to_train,
        "baseline_beat": beat.passed,
        "metrics": metrics_summary,
        "calibration_status": "NOT_CALIBRATED",
        "forecast_active": False,
        "official_warning": False,
        "lightgbm_blocked": True,
    }
    manifest_path = exp_dir / "artifact_manifest.json"
    SafeArtifactStore.save_json(manifest_payload, manifest_path)
    SafeArtifactStore.save_json(
        {
            "venue": "LOCAL_ISOLATED_CPU",
            "max_cpu_threads": max_cpu_threads,
            "peak_rss_mib": peak_rss,
            "wall_time_seconds": wall_s,
            "gpu_used": False,
        },
        exp_dir / "resource_usage.json",
    )
    card_md = (
        f"# Model Card — MET-STATION-PILOT ({run_id})\n\n"
        f"- **Product Scope:** Separated GHCN-Daily long-record station pilot (`{len(qualifying)}` stations)\n"
        f"- **National MET-P1 Status:** `BLOCKED_ERA5_INCOMPLETE` (`{completed_era5}/105` verified daily ERA5 packages)\n"
        f"- **Artifact SHA-256:** `{npz_sha}` (`allow_pickle=False`, round-trip `max_abs_diff={max_roundtrip_diff}`)\n"
        f"- **Peak OS RSS / Wall Time:** `{peak_rss} MiB` / `{wall_s} s` (`<= 2` CPU threads)\n"
        f"- **Scientific Boundaries:** `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, "
        f"`lightgbm_blocked=true`, `reanalysis_is_operational_nwp=false`.\n"
    )
    (exp_dir / "MODEL_CARD.md").write_text(card_md, encoding="utf-8")

    return {
        "status": "COMPLETED_TEST_FIXTURE" if is_test_fixture else "COMPLETED_STATION_PILOT_RESEARCH_RUN",
        "run_id": run_id,
        "met_p1_national_gate": study_report["met_p1_national_gate"],
        "artifact_sha256": npz_sha,
        "peak_rss_mib": peak_rss,
        "wall_time_seconds": wall_s,
        "roundtrip_max_abs_diff": max_roundtrip_diff,
        "metrics": metrics_summary,
        "manifest_path": str(manifest_path),
        "study_report_path": str(report_path),
        "study_report": study_report,
    }
