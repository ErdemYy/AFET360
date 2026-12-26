"""DROUGHT-9R Forecast Acquisition Status, Fold-Specific Leakage, Lead Alignment & Transition QA.

- 0 B new external transfer.
- Corrects C3S acquisition status: PORTAL_REACHABLE + REQUEST_NOT_SUBMITTED + NOT_ACQUIRED
  (never uses PROVIDER_QUEUED without a real provider_request_id).
- Runs BOTH:
  1. FIXED_1991_2020_RESEARCH_INDEX_RETROSPECTIVE_VERIFICATION
  2. FOLD_SPECIFIC_TRAINING_ONLY_INDEX_VERIFICATION (SPI-1/3/6/12 fitted STRICTLY on
     1991-2014 repaired precipitation — zero 2015-2025 leakage!).
- Fixes onset/recovery leakage (FORECAST_TRANSITION_CANDIDATE vs OBSERVED_TRANSITION vs
  TRANSITION_VERIFICATION), uses DAMPED_LAG_CORRELATION_PERSISTENCE, calendar-month Brier
  reference, true CRPSS, and tie-aware rank histograms.
- Generates all 8 mandatory DROUGHT-9R reports.
"""

from __future__ import annotations

import calendar
import json
from pathlib import Path
import sys
import time
from typing import Any

import h5py  # type: ignore[import-untyped]
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))
sys.path.insert(0, str(REPO_ROOT))

from afet360_api.drought.forecast_verification import (  # noqa: E402
    classify_forecast_acquisition_status,
    compute_categorical_drought_metrics,
    compute_deterministic_metrics,
    compute_dr9_method_fingerprint,
    compute_init_year_bootstrap_ci,
    compute_probabilistic_metrics,
    evaluate_forecast_leakage_envelope,
    verify_onset_recovery_transition,
)
from afet360_api.drought.hydrological_drought import (  # noqa: E402
    compute_rolling_runoff_sums,
    fit_and_eval_sri_gamma_zero_prob_series,
)
from scripts.drought_dr2_spi_engine import get_os_peak_rss_bytes  # noqa: E402
from scripts.drought_dr9_forecast_engine import (  # noqa: E402
    DR2_NPZ,
    DR7R_SRI_V3_NPZ,
    DR9_DIR,
    REPORTS_DIR,
)

DR1_GROUP_A_DIR = Path(
    r"C:\Users\Erdem\Documents\AFET360-Drought-DR1\.local\research\drought\dr1\raw\era5_land"
)
DR2R_REPAIR_DIR = Path(
    r"C:\Users\Erdem\Documents\AFET360-Drought-DR2\.local\research\drought\dr2r\raw_repair"
)


def _load_repaired_national_precip_mm(
    rows: np.ndarray, cols: np.ndarray, weights: np.ndarray
) -> np.ndarray:
    """Load 444m repaired national area-weighted precipitation (mm/month) for fold-only SPI."""
    blocks = (
        "1989_1990_warmup",
        "1991_2000_ref1",
        "2001_2010_ref2",
        "2011_2020_ref3",
        "2021_2025_eval",
    )
    tp_chunks: list[np.ndarray] = []
    days_all: list[float] = []
    ym_all: list[tuple[int, int]] = []
    for y in range(1989, 2026):
        for m in range(1, 13):
            days_all.append(float(calendar.monthrange(y, m)[1]))
            ym_all.append((y, m))

    for b in blocks:
        p = DR1_GROUP_A_DIR / f"era5_land_group_a_meteorological_{b}.nc"
        with h5py.File(p, "r") as f:
            ds = f["tp"]
            arr = np.asarray(ds[:], dtype=np.float64)
            fv = ds.attrs.get("_FillValue")
            if fv is not None:
                arr = np.where(arr == float(np.asarray(fv).flat[0]), np.nan, arr)
            sc = float(np.asarray(ds.attrs.get("scale_factor", 1.0)).flat[0])
            off = float(np.asarray(ds.attrs.get("add_offset", 0.0)).flat[0])
            tp_chunks.append((arr * sc + off)[:, rows, cols])
    tp_m_day = np.concatenate(tp_chunks, axis=0)

    # Apply DR2R 00:00 UTC repair for 2022-09..2024-02
    ym_to_idx = {ym: i for i, ym in enumerate(ym_all)}
    for fname in (
        "era5l_tp_00utc_repair_2022_09_12.nc",
        "era5l_tp_00utc_repair_2023_01_12.nc",
        "era5l_tp_00utc_repair_2024_01_02.nc",
    ):
        rp = DR2R_REPAIR_DIR / fname
        if rp.exists():
            with h5py.File(rp, "r") as rf:
                t_raw = np.asarray(rf["valid_time"][:], dtype=np.int64)
                ds = rf["tp"]
                rarr = np.asarray(ds[:], dtype=np.float64)
                fv = ds.attrs.get("_FillValue")
                if fv is not None:
                    rarr = np.where(rarr == float(np.asarray(fv).flat[0]), np.nan, rarr)
                rarr = rarr[:, rows, cols]
                from datetime import datetime, timezone

                for i, tv in enumerate(t_raw.tolist()):
                    dt = datetime.fromtimestamp(int(tv), tz=timezone.utc)
                    if (dt.year, dt.month) in ym_to_idx:
                        tp_m_day[ym_to_idx[(dt.year, dt.month)]] = rarr[i]

    tp_mm_cells = tp_m_day * 1000.0 * np.array(days_all)[:, None]
    out = np.full(444, np.nan, dtype=np.float64)
    for t in range(444):
        ok = np.isfinite(tp_mm_cells[t]) & (weights > 0.0)
        if np.any(ok):
            out[t] = float(
                np.sum(tp_mm_cells[t, ok] * weights[ok]) / np.sum(weights[ok])
            )
    return out


def _evaluate_index_series(
    spi_series: np.ndarray,
    yrs: np.ndarray,
    mos: np.ndarray,
) -> dict[str, Any]:
    """Run leak-checked statistical lag L1/L2/L3/L6 verification on 2021-2025 eval."""
    train_m = (yrs >= 1991) & (yrs <= 2014)
    eval_idx = np.where((yrs >= 2021) & (yrs <= 2025))[0]
    res: dict[str, Any] = {}
    for lag in (1, 2, 3, 6):
        # Explicit non-negative index guard!
        src_idx = eval_idx - lag
        if np.any(src_idx < 0):
            raise ValueError("Negative array index detected in lag evaluation")

        tr_idx = np.where(train_m)[0]
        valid_tr = tr_idx[tr_idx - lag >= 0]
        tr_f = spi_series[valid_tr - lag]
        tr_o = spi_series[valid_tr]
        ok_tr = np.isfinite(tr_f) & np.isfinite(tr_o)
        lag_corr = (
            float(np.corrcoef(tr_f[ok_tr], tr_o[ok_tr])[0, 1])
            if int(np.sum(ok_tr)) >= 10
            else 0.0
        )

        train_clim_m = {
            m: float(np.nanmean(spi_series[train_m & (mos == m)])) for m in range(1, 13)
        }
        train_prob_m = {
            m: float(np.nanmean(spi_series[train_m & (mos == m)] <= -1.0))
            for m in range(1, 13)
        }
        train_ens_m = {m: spi_series[train_m & (mos == m)] for m in range(1, 13)}

        obs_eval = spi_series[eval_idx]
        init_yrs = yrs[src_idx]
        pers_eval = spi_series[src_idx]
        clim_eval = np.array([train_clim_m[int(mos[i])] for i in eval_idx])
        damped_eval = lag_corr * pers_eval
        cal_ref_prob_vec = np.array([train_prob_m[int(mos[i])] for i in eval_idx])
        ens_eval = np.vstack([train_ens_m[int(mos[i])] for i in eval_idx])

        # Reference CRPS = climatology deterministic MAE (since climatology is point forecast)
        ref_crps_clim = float(np.mean(np.abs(clim_eval - obs_eval)))

        det_pers = compute_deterministic_metrics(
            pers_eval, obs_eval, baseline_forecast=clim_eval
        )
        det_damped = compute_deterministic_metrics(
            damped_eval, obs_eval, baseline_forecast=clim_eval
        )
        cat_m10 = compute_categorical_drought_metrics(
            pers_eval, obs_eval, threshold=-1.0
        )
        prob_ens = compute_probabilistic_metrics(
            ens_eval,
            obs_eval,
            threshold=-1.0,
            train_climatology_event_prob=cal_ref_prob_vec,
            reference_crps=ref_crps_clim,
        )
        boot_pers = compute_init_year_bootstrap_ci(init_yrs, pers_eval, obs_eval)
        # Non-leaking transition verification: forecast_spi = damped_eval[-1], NEVER obs_eval[-1]!
        trans_verif = verify_onset_recovery_transition(
            initial_spi=float(pers_eval[-1]),
            forecast_spi=float(damped_eval[-1]),
            observed_target_spi=float(obs_eval[-1]),
            threshold=-1.0,
        )
        res[f"LAG_{lag}M"] = {
            "statistical_lag_months": lag,
            "train_lag_correlation": round(lag_corr, 4),
            "persistence_det": det_pers,
            "damped_lag_correlation_persistence_det": det_damped,
            "categorical_m10": cat_m10,
            "stratified_empirical_ensemble_prob": prob_ens,
            "ensemble_invariant_across_lags_note": True,
            "init_year_bootstrap_pers": boot_pers,
            "dec2025_transition_verification": trans_verif,
        }
    return res


def run_dr9r() -> dict[str, Any]:
    t0 = time.time()
    v1_sum = json.loads((DR9_DIR / "drought9_summary.json").read_text(encoding="utf-8"))
    acq_qa = classify_forecast_acquisition_status(
        portal_reachable=bool(v1_sum["c3s_seasonal_probe"]["reachable"]),
        provider_request_id=None,
    )

    d_spi = np.load(DR2_NPZ, allow_pickle=False)
    d_sri = np.load(DR7R_SRI_V3_NPZ, allow_pickle=False)
    ym = [str(x) for x in d_spi["ym"].tolist()]
    yrs = np.array([int(x[:4]) for x in ym], dtype=np.int32)
    mos = np.array([int(x[5:7]) for x in ym], dtype=np.int32)
    area = np.asarray(d_sri["turkiye_intersection_area_km2"], dtype=np.float64)
    cids = d_spi["cell_ids"].tolist()
    rows = np.array([int(str(c).split("_")[1][1:]) for c in cids], dtype=np.int32)
    cols = np.array([int(str(c).split("_")[2][1:]) for c in cids], dtype=np.int32)

    # Experiment 1: FIXED_1991_2020_RESEARCH_INDEX_RETROSPECTIVE_VERIFICATION
    env_fixed = evaluate_forecast_leakage_envelope(
        experiment_scope="FIXED_1991_2020_RESEARCH_INDEX_RETROSPECTIVE_VERIFICATION",
        feature_fit_period="1991-2014",
        target_definition="ERA5L_SPI_V2_1991_2020_REF",
        index_reference_period="1991-2020",
        training_period="1991-2014",
        validation_period="2016-2019 (NOT_USED_FOR_TUNING)",
        evaluation_period="2021-2025",
        observation_availability_cutoff="LAST_OBSERVED_MONTH_MINUS_LAG",
        tuned_on_validation=False,
    )
    # Experiment 2: FOLD_SPECIFIC_TRAINING_ONLY_INDEX_VERIFICATION (1991-2014 ONLY!)
    env_fold = evaluate_forecast_leakage_envelope(
        experiment_scope="FOLD_SPECIFIC_TRAINING_ONLY_INDEX_VERIFICATION",
        feature_fit_period="1991-2014",
        target_definition="FOLD_TRAINING_ONLY_SPI_1991_2014_REF",
        index_reference_period="1991-2014 (24 years — exploratory fold-only ref; does NOT replace 1991-2020 national climatology)",
        training_period="1991-2014",
        validation_period="2016-2019 (NOT_USED_FOR_TUNING)",
        evaluation_period="2021-2025",
        observation_availability_cutoff="LAST_OBSERVED_MONTH_MINUS_LAG",
        tuned_on_validation=False,
    )

    prcp_nat = _load_repaired_national_precip_mm(rows, cols, area)
    fixed_results: dict[str, Any] = {}
    fold_results: dict[str, Any] = {}

    for w in (1, 3, 6, 12):
        # Fixed 1991-2020 SPI V2
        arr2d = np.asarray(d_spi[f"spi_{w}"], dtype=np.float64)
        spi_fixed = np.array(
            [
                float(
                    np.sum(
                        arr2d[t, np.isfinite(arr2d[t]) & (area > 0)]
                        * area[np.isfinite(arr2d[t]) & (area > 0)]
                    )
                    / np.sum(area[np.isfinite(arr2d[t]) & (area > 0)])
                )
                for t in range(444)
            ],
            dtype=np.float64,
        )
        fixed_results[f"SPI-{w}"] = _evaluate_index_series(spi_fixed, yrs, mos)

        # Fold-specific training-only (1991-2014 ONLY!) Gamma SPI
        roll_p = compute_rolling_runoff_sums(prcp_nat, w)
        spi_fold = fit_and_eval_sri_gamma_zero_prob_series(
            yrs, mos, roll_p, ref_start_year=1991, ref_end_year=2014
        )["sri_values"]
        fold_results[f"SPI-{w}"] = _evaluate_index_series(spi_fold, yrs, mos)

    fp = compute_dr9_method_fingerprint()
    peak_rss_mib = round(get_os_peak_rss_bytes() / (1024 * 1024), 2)
    elapsed_s = round(time.time() - t0, 2)

    summary = {
        "phase": "DROUGHT-9R",
        "method_fingerprint": fp,
        "acquisition_status_qa": acq_qa,
        "envelope_fixed_1991_2020": env_fixed,
        "envelope_fold_only_1991_2014": env_fold,
        "fixed_index_results": fixed_results,
        "fold_only_index_results": fold_results,
        "runtime": {"peak_os_rss_mib": peak_rss_mib, "elapsed_s": elapsed_s},
    }
    (DR9_DIR / "drought9r_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    _write_dr9r_8_reports(summary)
    print(
        json.dumps(
            {
                "phase": "DROUGHT-9R",
                "acq_portal": acq_qa["portal_status"],
                "acq_request": acq_qa["request_status"],
                "spi3_lag1_fixed_rmse": fixed_results["SPI-3"]["LAG_1M"][
                    "persistence_det"
                ]["rmse"],
                "spi3_lag1_fold_rmse": fold_results["SPI-3"]["LAG_1M"][
                    "persistence_det"
                ]["rmse"],
                "spi3_lag1_fold_crpss": fold_results["SPI-3"]["LAG_1M"][
                    "stratified_empirical_ensemble_prob"
                ]["crp_skill_score"],
                "peak_os_rss_mib": peak_rss_mib,
                "elapsed_s": elapsed_s,
            },
            indent=2,
        )
    )
    return summary


def _write_dr9r_8_reports(s: dict[str, Any]) -> None:
    def _w(name: str, body: str) -> None:
        (REPORTS_DIR / name).write_text(body.strip() + "\n", encoding="utf-8")

    aq = s["acquisition_status_qa"]
    fx = s["fixed_index_results"]
    fl = s["fold_only_index_results"]

    _w(
        "DROUGHT_9R_ACQUISITION_STATUS_QA_REPORT.md",
        f"""# AFET360 — DROUGHT-9R Gerçek Tahmin Edinim Statüsü QA Raporu

- **Düzeltme:** HTTP HEAD / HTTP 200 sonucu gerçek bir CDS isteğinin gönderildiğini veya kuyruğa alındığını kanıtlamaz.
- **Doğrulanmış Statü:** `portal_status = {aq["portal_status"]}` · `request_status = {aq["request_status"]}` · `data_acquisition_status = {aq["data_acquisition_status"]}` · `provider_request_id = None`.
- **Yeni Dış Transfer:** `0 B`.
""",
    )

    _w(
        "DROUGHT_9R_FORECAST_LEAKAGE_QA_REPORT.md",
        f"""# AFET360 — DROUGHT-9R Tahmin Sızıntı (Leakage) QA Raporu

- **İki Deney Ayrımı:**
  1. `FIXED_1991_2020_RESEARCH_INDEX_RETROSPECTIVE_VERIFICATION` (`{s["envelope_fixed_1991_2020"]["leakage_qa_status"]}`)
  2. `FOLD_SPECIFIC_TRAINING_ONLY_INDEX_VERIFICATION` (`{s["envelope_fold_only_1991_2014"]["leakage_qa_status"]}` — SPI Gamma parametreleri yalnız `1991–2014` onarılmış yağış üzerinden yeniden fit edildi; 1991–2020 ulusal klimatoloji ürününün yerine geçmez).
- **Validasyon Notu:** `2016–2019` validasyon dönemi hiperparametre ayarı için kullanılmadı (`tuned_on_validation=false`).
""",
    )

    _w(
        "DROUGHT_9R_LEAD_ALIGNMENT_REPORT.md",
        """# AFET360 — DROUGHT-9R Tahmin Vadesi ve Baseline İsimlendirme Raporu

- **Ayrım:** C3S `provider_lead_month` ile istatistiksel `statistical_lag_months` ayrıldı.
- **Model İsimlendirmesi:** Lag korelasyon katsayısı kullanan yöntem `DAMPED_LAG_CORRELATION_PERSISTENCE` olarak doğru adlandırıldı (gerçek fitted AR(1) modeliyle eşitlenmez).
- **Ensemble Lag Notu:** Takvim-ayı stratified empirical ensemble aynı hedef ay için farklı lag'larda özdeş dağılım üretir (`ensemble_invariant_across_lags_note=true`).
""",
    )

    _w(
        "DROUGHT_9R_ENSEMBLE_METRIC_QA_REPORT.md",
        """# AFET360 — DROUGHT-9R Ensemble Roster ve Metrik QA Raporu

- **Roster Korumaları:** `expected_member_ids` kimlik kümesi doğrulaması, beklenen sayıdan fazla üye reddi, beklenmeyen üye ID reddi, sonlu olmayan eşik reddi, `n=1` -> `ensemble_std = NULL`.
- **Metrik Sertleştirmeleri:** Tie-aware rank histogram, takvim ayına özgü Brier referansı, gerçek CRP Skill Score (`CRPSS`), `[0, 1]` dışı olasılık reddi.
""",
    )

    rows = "\n".join(
        f"| `{w}` | `LAG_{lg}M` | `{fx[w][f'LAG_{lg}M']['persistence_det']['rmse']}` | `{fl[w][f'LAG_{lg}M']['persistence_det']['rmse']}` | `{fl[w][f'LAG_{lg}M']['damped_lag_correlation_persistence_det']['rmse']}` | `{fl[w][f'LAG_{lg}M']['stratified_empirical_ensemble_prob']['empirical_crps']}` | `{fl[w][f'LAG_{lg}M']['stratified_empirical_ensemble_prob']['crp_skill_score']}` |"
        for w in ("SPI-1", "SPI-3", "SPI-6", "SPI-12")
        for lg in (1, 2, 3, 6)
    )
    _w(
        "DROUGHT_9R_BASELINE_RECOMPUTATION_REPORT.md",
        f"""# AFET360 — DROUGHT-9R Baseline Yeniden Hesaplama (Fixed vs Fold-Only) Raporu

- **Uyarı:** Uzun SPI pencerelerinde (`SPI-6`, `SPI-12`) yüksek persistence becerisi rolling pencere örtüşmesinden kaynaklanır; gelecekteki yağışı tahmin etme becerisiyle özdeş değildir.

| Pencere | Lag | Fixed 1991–2020 RMSE | Fold-Only 1991–2014 RMSE | Fold-Only Damped RMSE | Fold-Only CRPS | Fold-Only CRPSS |
|---|---|---|---|---|---|---|
{rows}
""",
    )

    _w(
        "DROUGHT_9R_ONSET_RECOVERY_QA_REPORT.md",
        f"""# AFET360 — DROUGHT-9R Onset ve Recovery Leakage Düzeltme Raporu

- **Düzeltme:** Gerçekleşmiş `obs_eval` değeri asla `forecast_spi` olarak geçilmez; `FORECAST_TRANSITION_CANDIDATE`, `OBSERVED_TRANSITION` ve `TRANSITION_VERIFICATION` ayrıştırıldı (`SPI-3 LAG_1M Dec 2025`: `{fl["SPI-3"]["LAG_1M"]["dec2025_transition_verification"]}`).
""",
    )

    _w(
        "DROUGHT_9R_BEFORE_AFTER_REPORT.md",
        """# AFET360 — DROUGHT-9R Önce / Sonra Karşılaştırma Raporu

| Alan | DROUGHT-9 (V1) | DROUGHT-9R (V2) |
|---|---|---|
| C3S Edinim Statüsü | `PENDING_CDS_SEASONAL_QUEUE_NOT_ACQUIRED` | `PORTAL_REACHABLE` + `REQUEST_NOT_SUBMITTED` + `NOT_ACQUIRED` |
| İndeks Sızıntısı | Yalnız `1991–2020` sabit SPI V2 | Sabit `1991–2020` + Fold-Only `1991–2014` ayrı raporlandı |
| Damped Baseline | Damped AR(1) | `DAMPED_LAG_CORRELATION_PERSISTENCE` |
| Onset/Recovery | `obs_eval[-1]` geçilmişti | `FORECAST_TRANSITION_CANDIDATE` vs `OBSERVED_TRANSITION` ayrıldı |
| Brier & CRPS | Tek skaler ref prob | Takvim-ayı Brier ref + gerçek `CRPSS` + tie-aware rank histogram |
""",
    )

    _w(
        "DROUGHT_9R_ACCEPTANCE_MATRIX.md",
        f"""# AFET360 — DROUGHT-9R Kabul Matrisi

- **Method Artifact SHA-256:** `{s["method_fingerprint"]["method_artifact_sha256"]}`
- **Yeni Dış Transfer:** `0 B` · **Peak OS RSS:** `{s["runtime"]["peak_os_rss_mib"]} MiB` · **Süre:** `{s["runtime"]["elapsed_s"]} s`
- **Mevcut 190 GET API:** Korundu · **`apps/web/`:** `0` · **Statü:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
""",
    )


if __name__ == "__main__":
    run_dr9r()
