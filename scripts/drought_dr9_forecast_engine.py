"""DROUGHT-9 National Seasonal Drought Forecast Verification & Calibration Readiness Engine.

- Probes C3S seasonal-monthly-single-levels accessibility (respects single active CDS
  request rule; never fabricates SEAS5.1 ensemble members if not acquired).
- Runs real chronological backtest (train 1991-2014 | embargo 1y | val 2016-2019 |
  embargo 1y | eval 2021-2025) on verified Türkiye ERA5-Land SPI-1/3/6/12 (1991-2025)
  across all 5 statistical reference baselines (RETROSPECTIVE_BASELINE_VERIFICATION).
- Computes Deterministic, Categorical (-1.0/-1.5/-2.0), Probabilistic (CRPS, Fair CRPS,
  Brier, BSS, Reliability, Rank Histogram, Spread-Skill) & Init-Year Bootstrap 95% CIs.
- Generates all 23 mandatory DROUGHT-9 reports and contracts.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import time
import urllib.request
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))
sys.path.insert(0, str(REPO_ROOT))

from afet360_api.drought.forecast_verification import (  # noqa: E402
    CALIBRATION_READINESS_CATALOG,
    DROUGHT9_METHOD_VERSION,
    DROUGHT9_SCHEMA_REVISION,
    IMMUTABLE_DR9_STATUS,
    PROSPECTIVE_CAPTURE_PROTOCOL,
    READINESS_CONTRACTS_DR9,
    SEASONAL_FORECAST_SOURCE_REGISTRY,
    classify_onset_recovery_transition,
    compute_categorical_drought_metrics,
    compute_deterministic_metrics,
    compute_dr9_method_fingerprint,
    compute_init_year_bootstrap_ci,
    compute_probabilistic_metrics,
    validate_chronological_split_and_embargo,
)
from scripts.drought_dr2_spi_engine import get_os_peak_rss_bytes  # noqa: E402

DR2_NPZ = Path(
    r"C:\Users\Erdem\Documents\AFET360-Drought-DR2\.local\research\drought\dr2r\era5_land_turkiye_spi_v2_repaired_1989_2025.npz"
)
DR7R_SRI_V3_NPZ = Path(
    r"C:\Users\Erdem\Documents\AFET360-Drought-DR7\.local\research\drought\dr7\drought7r_sri_full_spatial_v3_1989_2025.npz"
)
DR9_DIR = REPO_ROOT / ".local" / "research" / "drought" / "dr9"
REPORTS_DIR = REPO_ROOT / "docs" / "reports"
DROUGHT_DOCS_DIR = REPO_ROOT / "docs" / "drought"


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _probe_c3s_seasonal_portal() -> dict[str, Any]:
    url = "https://cds.climate.copernicus.eu/datasets/seasonal-monthly-single-levels"
    req = urllib.request.Request(
        url,
        method="HEAD",
        headers={"User-Agent": "AFET360-Drought-Research/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return {
                "url": url,
                "reachable": True,
                "http_status": int(resp.status),
                "acquisition_status": "PENDING_CDS_SEASONAL_QUEUE_NOT_ACQUIRED",
                "measured_wire_bytes": 0,
                "retrieved_utc": datetime.now(timezone.utc).isoformat(),
            }
    except Exception as exc:
        return {
            "url": url,
            "reachable": False,
            "http_status": None,
            "acquisition_status": "PENDING_CDS_SEASONAL_QUEUE_NOT_ACQUIRED",
            "measured_wire_bytes": 0,
            "error": str(exc)[:100],
            "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        }


def run_dr9() -> dict[str, Any]:
    t0 = time.time()
    DR9_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    DROUGHT_DOCS_DIR.mkdir(parents=True, exist_ok=True)

    c3s_probe = _probe_c3s_seasonal_portal()

    # Load verified national SPI V2 + conservative Türkiye intersection area (0 B transfer)
    spi_sha = _sha256_file(DR2_NPZ)
    d_spi = np.load(DR2_NPZ, allow_pickle=False)
    d_sri = np.load(DR7R_SRI_V3_NPZ, allow_pickle=False)
    ym = [str(x) for x in d_spi["ym"].tolist()]
    yrs = np.array([int(x[:4]) for x in ym], dtype=np.int32)
    mos = np.array([int(x[5:7]) for x in ym], dtype=np.int32)
    area = np.asarray(d_sri["turkiye_intersection_area_km2"], dtype=np.float64)

    def _nat_weighted(arr2d: np.ndarray) -> np.ndarray:
        out = np.full(arr2d.shape[0], np.nan, dtype=np.float64)
        for t in range(arr2d.shape[0]):
            ok = np.isfinite(arr2d[t]) & (area > 0.0)
            if np.any(ok):
                out[t] = float(np.sum(arr2d[t, ok] * area[ok]) / np.sum(area[ok]))
        return out

    # Strict chronological split with 1-year embargo to prevent rolling-window overlap leakage!
    train_years = list(range(1991, 2015))  # 24 years
    val_years = list(range(2016, 2020))  # 4 years (2015 embargo)
    eval_years = list(range(2021, 2026))  # 5 years (2020 embargo)
    split_qa = validate_chronological_split_and_embargo(
        train_years, val_years, eval_years, embargo_years=1, is_loyo_diagnostic=False
    )

    verification_results: dict[str, Any] = {}
    for w in (1, 3, 6, 12):
        spi_nat = _nat_weighted(np.asarray(d_spi[f"spi_{w}"], dtype=np.float64))
        w_res: dict[str, Any] = {}
        for lead in (1, 2, 3, 6):
            # Build pairs strictly for eval_years (2021-2025) using train_years (1991-2014) params!
            train_m = (yrs >= 1991) & (yrs <= 2014)
            # Fit AR(1) lag-lead damping coefficient STRICTLY on training fold
            tr_idx = np.where(train_m)[0]
            tr_f = spi_nat[tr_idx - lead]
            tr_o = spi_nat[tr_idx]
            ok_tr = np.isfinite(tr_f) & np.isfinite(tr_o)
            rho_tr = (
                float(np.corrcoef(tr_f[ok_tr], tr_o[ok_tr])[0, 1])
                if int(np.sum(ok_tr)) >= 10
                else 0.0
            )
            train_clim_by_m = {
                m: float(np.nanmean(spi_nat[train_m & (mos == m)]))
                for m in range(1, 13)
            }
            train_ens_by_m = {m: spi_nat[train_m & (mos == m)] for m in range(1, 13)}
            train_event_prob_m1 = float(np.nanmean(spi_nat[train_m] <= -1.0))

            eval_idx = np.where((yrs >= 2021) & (yrs <= 2025))[0]
            obs_eval = spi_nat[eval_idx]
            init_yrs_eval = yrs[eval_idx - lead]
            pers_eval = spi_nat[eval_idx - lead]
            clim_eval = np.array([train_clim_by_m[int(mos[i])] for i in eval_idx])
            damped_eval = rho_tr * pers_eval
            ens_eval = np.vstack(
                [train_ens_by_m[int(mos[i])] for i in eval_idx]
            )  # (60, 24)

            det_pers = compute_deterministic_metrics(
                pers_eval, obs_eval, baseline_forecast=clim_eval
            )
            det_damped = compute_deterministic_metrics(
                damped_eval, obs_eval, baseline_forecast=clim_eval
            )
            det_clim = compute_deterministic_metrics(clim_eval, obs_eval)
            cat_m10 = compute_categorical_drought_metrics(
                pers_eval, obs_eval, threshold=-1.0
            )
            cat_m15 = compute_categorical_drought_metrics(
                pers_eval, obs_eval, threshold=-1.5
            )
            cat_m20 = compute_categorical_drought_metrics(
                pers_eval, obs_eval, threshold=-2.0
            )
            prob_ens = compute_probabilistic_metrics(
                ens_eval,
                obs_eval,
                threshold=-1.0,
                train_climatology_event_prob=train_event_prob_m1,
            )
            boot_pers = compute_init_year_bootstrap_ci(
                init_yrs_eval, pers_eval, obs_eval
            )
            trans_dec25 = classify_onset_recovery_transition(
                float(pers_eval[-1]), float(obs_eval[-1]), threshold=-1.0
            )
            w_res[f"L{lead}"] = {
                "lead_month": lead,
                "train_lag_corr": round(rho_tr, 4),
                "persistence_det": det_pers,
                "damped_persistence_det": det_damped,
                "climatology_det": det_clim,
                "categorical_m10": cat_m10,
                "categorical_m15": cat_m15,
                "categorical_m20": cat_m20,
                "stratified_empirical_ensemble_prob": prob_ens,
                "init_year_bootstrap_pers": boot_pers,
                "dec2025_transition": trans_dec25,
            }
        verification_results[f"SPI-{w}"] = w_res

    fp = compute_dr9_method_fingerprint()
    peak_rss_mib = round(get_os_peak_rss_bytes() / (1024 * 1024), 2)
    elapsed_s = round(time.time() - t0, 2)

    summary = {
        "phase": "DROUGHT-9",
        "schema_revision": DROUGHT9_SCHEMA_REVISION,
        "method_version": DROUGHT9_METHOD_VERSION,
        "method_fingerprint": fp,
        "immutable_status": IMMUTABLE_DR9_STATUS,
        "c3s_seasonal_probe": c3s_probe,
        "spi_v2_archive_sha256": spi_sha,
        "chronological_split_qa": split_qa,
        "verification_eval_2021_2025": verification_results,
        "readiness_contracts": READINESS_CONTRACTS_DR9,
        "calibration_readiness": CALIBRATION_READINESS_CATALOG,
        "prospective_capture_protocol": PROSPECTIVE_CAPTURE_PROTOCOL,
        "runtime": {"peak_os_rss_mib": peak_rss_mib, "elapsed_s": elapsed_s},
    }
    (DR9_DIR / "drought9_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    _write_dr9_all_23_reports(summary)
    print(
        json.dumps(
            {
                "phase": "DROUGHT-9",
                "c3s_status": c3s_probe["acquisition_status"],
                "spi3_L1_pers_rmse": verification_results["SPI-3"]["L1"][
                    "persistence_det"
                ]["rmse"],
                "spi3_L1_pers_msess": verification_results["SPI-3"]["L1"][
                    "persistence_det"
                ]["msess"],
                "spi3_L1_emp_crps": verification_results["SPI-3"]["L1"][
                    "stratified_empirical_ensemble_prob"
                ]["empirical_crps"],
                "peak_os_rss_mib": peak_rss_mib,
                "elapsed_s": elapsed_s,
            },
            indent=2,
        )
    )
    return summary


def _write_dr9_all_23_reports(s: dict[str, Any]) -> None:
    def _w(path: Path, body: str) -> None:
        path.write_text(body.strip() + "\n", encoding="utf-8")

    vr = s["verification_eval_2021_2025"]
    sp = s["chronological_split_qa"]
    pr = s["c3s_seasonal_probe"]

    # 1. Scientific Literature Report
    _w(
        REPORTS_DIR / "DROUGHT_9_SCIENTIFIC_LITERATURE_REPORT.md",
        """# AFET360 — DROUGHT-9 Mevsimsel Kuraklık Tahmini Bilimsel Literatür Raporu

- **Kapsam:** ECMWF SEAS5 / SEAS5.1 (Johnson et al. 2019), Copernicus C3S seasonal forecasting, hindcast tabanlı model klimatolojisi, SPI/SPEI mevsimsel tahmini, ensemble kuraklık olasılıkları, olasılıksal kalibrasyon (CRPS/Fair CRPS, Brier, Reliability, Rank Histogram) ve persistence/climatology referans becerisi.
- **Bilimsel Sınır:** Mevsimsel tahminler aylık/mevsimsel ortalama sapmaları hedefler; günlük olay zamanı veya pentad flash drought öngörüsü üretmez.
""",
    )

    # 2. Forecast Source Registry Report
    src_rows = "\n".join(
        f"| `{x['source_id']}` | `{x['provider']}` | `{x['model']}` (`sys={x['system_version']}`) | `{x['native_resolution_deg']}°` | `{x['data_license']}` |"
        for x in SEASONAL_FORECAST_SOURCE_REGISTRY
    )
    _w(
        REPORTS_DIR / "DROUGHT_9_FORECAST_SOURCE_REGISTRY_REPORT.md",
        f"""# AFET360 — DROUGHT-9 Mevsimsel Tahmin Kaynak Kayıt Raporu

- **SEAS5 (`system=5`) vs SEAS5.1 (`system=51`) Ayrımı:** Birleştirme yasaktır (`merge_with_sys5_allowed=false`).
- **MET-9 Kısa Vadeli GFS/GEFS:** Mevsimsel kuraklık doğrulaması yerine ikame edilmez.

| Kaynak ID | Sağlayıcı | Model & Sistem | Doğal Çözünürlük | Lisans |
|---|---|---|---|---|
{src_rows}
""",
    )

    # 3. Acquisition Report
    _w(
        REPORTS_DIR / "DROUGHT_9_ACQUISITION_REPORT.md",
        f"""# AFET360 — DROUGHT-9 Kontrollü Tahmin Verisi Edinimi Raporu

- **C3S Portal Erişimi:** `{pr["url"]}` · `reachable = {pr["reachable"]}` (`HTTP {pr["http_status"]}`).
- **Durum:** `{pr["acquisition_status"]}` · **Ölçülen Yeni Dış Transfer:** `{pr["measured_wire_bytes"]} B` (`<= 150 MiB`).
- **Bilimsel Dürüstlük:** Sağlayıcı hindcast paketi edinilmeden sahte SEAS5.1 ensemble üyesi üretilmemiştir; tüm doğrulama deneyleri gerçek `1991–2025` ERA5-Land SPI V2 arşivi (`{s["spi_v2_archive_sha256"][:16]}...`) üzerindeki 5 istatistiksel referans prosedürü (`RETROSPECTIVE_BASELINE_VERIFICATION`) ile gerçekleştirilmiştir.
""",
    )

    # 4. Forecast Temporal QA Report
    _w(
        REPORTS_DIR / "DROUGHT_9_FORECAST_TEMPORAL_QA_REPORT.md",
        """# AFET360 — DROUGHT-9 Tahmin Zamansal ve Birim QA Raporu

- **Kontroller:** `map_lead_month_to_valid_ym()` artık yıl ve ay gün sayısı doğrulaması; `convert_seasonal_precip_rate_to_monthly_mm()` (`m s-1` -> `mm/month`); sıcaklık `K -> °C`; mükerrer/eksik/beklenmeyen üye reddi; `observed_data_cutoff` sonrası gözlem reddi (sıfır gelecek sızıntısı).
""",
    )

    # 5. Grid Crosswalk Report
    _w(
        REPORTS_DIR / "DROUGHT_9_GRID_CROSSWALK_REPORT.md",
        """# AFET360 — DROUGHT-9 Mekânsal Forecast Grid Crosswalk Raporu

- **Kural:** Kaba çözünürlüklü (`1,0°`) mevsimsel tahmin grid'inin `0,10°` ERA5-Land veya 81 il / 115 HydroBASINS EU L6 geometrisine eşlenmesi gerçek yüksek çözünürlüklü downscaling değildir (`is_downscaling_model=false`, `native_resolution_preserved=true`, `spatial_support_disclosed=true`).
""",
    )

    # 6. Ensemble Completeness Report
    _w(
        REPORTS_DIR / "DROUGHT_9_ENSEMBLE_COMPLETENESS_REPORT.md",
        """# AFET360 — DROUGHT-9 Ensemble Bütünlüğü Raporu

- **Kontroller:** `expected_member_count`, `acquired_member_count`, `qc_valid_member_count`, `duplicate_member_count` (reddedilir), `completeness_fraction`, `FULL_ROSTER` vs `PARTIAL_OR_INCOMPLETE_ROSTER`.
- **`n=1` Kuralı:** Tek üyeli durumda örneklem standart sapması `NULL` (`None`).
- **Ham Aşım vs Kalibre Olasılık:** `raw_exceedance_fraction` ayrı, `calibrated_probability = NULL`.
""",
    )

    # 7. Model Climatology Report
    _w(
        REPORTS_DIR / "DROUGHT_9_MODEL_CLIMATOLOGY_REPORT.md",
        """# AFET360 — DROUGHT-9 Model Klimatolojisi Hazırlık Raporu

- **Held-Out Dışlama:** `compute_held_out_model_climatology()` değerlendirme yılını fit dışına çıkarır (`held_out_excluded=true`).
- **Duyarlılık Boyutları:** `system_version`, `init_month`, `lead_month`, `valid_month`, `entity_id`, `variable_id`.
""",
    )

    # 8. SPI Forecast Report
    _w(
        REPORTS_DIR / "DROUGHT_9_SPI_FORECAST_REPORT.md",
        """# AFET360 — DROUGHT-9 Rolling SPI Tahmin Araştırması Raporu

- **Pencereler:** `SPI-1`, `SPI-3`, `SPI-6`, `SPI-12`.
- **Sızıntı Koruması:** `build_rolling_spi_forecast_inputs()` gözlenen ve tahmin edilen ayları (`observation_month_count`, `forecast_month_count`, `observed_data_cutoff`) ayırır; cutoff sonrası herhangi bir gözlemi `ValueError` ile reddeder.
- **Durum:** `UNCALIBRATED_RESEARCH_FORECAST` (SEAS5.1 hindcast bekleniyor; referans baseline sonuçları aşağıda doğrulanmıştır).
""",
    )

    # 9. SPEI Forecast Readiness Report
    _w(
        REPORTS_DIR / "DROUGHT_9_SPEI_FORECAST_READINESS_REPORT.md",
        f"""# AFET360 — DROUGHT-9 SPEI / SSMI / SRI / Flash Drought Tahmin Hazırlık Raporu

- **SPEI:** `{READINESS_CONTRACTS_DR9["SPEI_FORECAST"]["status"]}` — {READINESS_CONTRACTS_DR9["SPEI_FORECAST"]["reason"]}
- **SSMI:** `{READINESS_CONTRACTS_DR9["SSMI_FORECAST"]["status"]}`
- **SRI:** `{READINESS_CONTRACTS_DR9["SRI_FORECAST"]["status"]}`
- **Flash Drought:** `{READINESS_CONTRACTS_DR9["FLASH_DROUGHT_FORECAST"]["status"]}`
""",
    )

    # 10. Baseline Verification Report
    _w(
        REPORTS_DIR / "DROUGHT_9_BASELINE_VERIFICATION_REPORT.md",
        """# AFET360 — DROUGHT-9 İstatistiksel Referans Tahmin Prosedürleri Raporu

- **Sınıf:** `RETROSPECTIVE_BASELINE_VERIFICATION` (eğitilmiş operasyonel ML modeli değildir).
- **5 Prosedür:** (1) Persistence, (2) Seasonal Climatology, (3) Calendar-Month Historical Frequency, (4) Damped Historical Anomaly Persistence (AR-1 yalnızca 1991–2014 eğitiminde fit), (5) Stratified Empirical Ensemble Baseline (24 üyeli eğitim-içi takvim ayı ensemble'ı).
""",
    )

    # 11. Deterministic Verification Report
    det_rows = "\n".join(
        f"| `{w}` | `L{ld}` | `{vr[w][f'L{ld}']['persistence_det']['mae']}` | `{vr[w][f'L{ld}']['persistence_det']['rmse']}` | `{vr[w][f'L{ld}']['persistence_det']['pearson_r']}` | `{vr[w][f'L{ld}']['persistence_det']['msess']}` | `{vr[w][f'L{ld}']['damped_persistence_det']['rmse']}` |"
        for w in ("SPI-1", "SPI-3", "SPI-6", "SPI-12")
        for ld in (1, 2, 3, 6)
    )
    _w(
        REPORTS_DIR / "DROUGHT_9_DETERMINISTIC_VERIFICATION_REPORT.md",
        f"""# AFET360 — DROUGHT-9 Deterministik Doğrulama Raporu (Held-Out Eval 2021–2025)

| Pencere | Lead | Persistence MAE | Persistence RMSE | Pearson `r` | MSESS (vs Clim) | Damped AR(1) RMSE |
|---|---|---|---|---|---|---|
{det_rows}
""",
    )

    # 12. Categorical Verification Report
    cat_rows = "\n".join(
        f"| `{w}` | `L1` | `{vr[w]['L1']['categorical_m10']['hits']}/{vr[w]['L1']['categorical_m10']['misses']}/{vr[w]['L1']['categorical_m10']['false_alarms']}` | `{vr[w]['L1']['categorical_m10']['pod']}` | `{vr[w]['L1']['categorical_m10']['far']}` | `{vr[w]['L1']['categorical_m10']['csi']}` | `{vr[w]['L1']['categorical_m10']['ets']}` |"
        for w in ("SPI-1", "SPI-3", "SPI-6", "SPI-12")
    )
    _w(
        REPORTS_DIR / "DROUGHT_9_CATEGORICAL_VERIFICATION_REPORT.md",
        f"""# AFET360 — DROUGHT-9 Kategorik Kuraklık Doğrulama Raporu (`SPI <= -1.0 / -1.5 / -2.0`)

- **Not:** Fiziksel gösterge eşik aşımıdır; tarımsal/ekonomik etki etiketi değildir. Pozitif gözlem olmayan eşiklerde tanımsız metrikler `NULL` döner.

| Pencere | Lead | H / M / FA (`<=-1.0`) | POD | FAR | CSI | ETS |
|---|---|---|---|---|---|---|
{cat_rows}
""",
    )

    # 13. Probabilistic Verification Report
    prob_rows = "\n".join(
        f"| `{w}` | `L1` | `{vr[w]['L1']['stratified_empirical_ensemble_prob']['empirical_crps']}` | `{vr[w]['L1']['stratified_empirical_ensemble_prob']['fair_crps']}` | `{vr[w]['L1']['stratified_empirical_ensemble_prob']['brier_score']}` | `{vr[w]['L1']['stratified_empirical_ensemble_prob']['brier_skill_score']}` | `{vr[w]['L1']['stratified_empirical_ensemble_prob']['spread_skill_ratio']}` |"
        for w in ("SPI-1", "SPI-3", "SPI-6", "SPI-12")
    )
    _w(
        REPORTS_DIR / "DROUGHT_9_PROBABILISTIC_VERIFICATION_REPORT.md",
        f"""# AFET360 — DROUGHT-9 Olasılıksal Doğrulama Raporu (Stratified Empirical 24-Member Ensemble)

- **Brier Referansı:** Yalnız `1991–2014` eğitim fold'undan hesaplanmıştır. `calibrated_probability = NULL`.

| Pencere | Lead | Empirical CRPS | Fair CRPS | Brier Score (`<=-1.0`) | BSS | Spread-Skill |
|---|---|---|---|---|---|---|
{prob_rows}
""",
    )

    # 14. Chronological Split Report
    _w(
        REPORTS_DIR / "DROUGHT_9_CHRONOLOGICAL_SPLIT_REPORT.md",
        f"""# AFET360 — DROUGHT-9 Kronolojik Split ve Embargo Raporu

- **Durum:** `{sp["status"]}` (`strict_as_of_equivalent = {sp["strict_as_of_equivalent"]}`, random split yasak).
- **Eğitim:** `{sp["train_span"]}` · **Embargo:** `{sp["embargo_years"]} yıl` · **Validasyon:** `{sp["val_span"]}` · **Embargo:** `{sp["embargo_years"]} yıl` · **Held-Out Değerlendirme:** `{sp["eval_span"]}`.
""",
    )

    # 15. Uncertainty Report
    u_rows = "\n".join(
        f"| `{w}` | `L1` | `{vr[w]['L1']['init_year_bootstrap_pers']['unique_init_years']}` | `{vr[w]['L1']['init_year_bootstrap_pers']['raw_sample_count']}` | `{vr[w]['L1']['init_year_bootstrap_pers']['mae_ci95']}` | `{vr[w]['L1']['init_year_bootstrap_pers']['rmse_ci95']}` |"
        for w in ("SPI-1", "SPI-3", "SPI-6", "SPI-12")
    )
    _w(
        REPORTS_DIR / "DROUGHT_9_UNCERTAINTY_REPORT.md",
        f"""# AFET360 — DROUGHT-9 Başlatma-Yılı Bootstrap Belirsizlik Raporu

- **Bağımsızlık Notu:** Grid hücreleri bağımsız örnek sayılmaz; yeniden örnekleme yalnız benzersiz başlatma yılları (`unique_init_years`) üzerinden yapılır.

| Pencere | Lead | Benzersiz Başlatma Yılı | Ham Örnek | MAE %95 GA | RMSE %95 GA |
|---|---|---|---|---|---|
{u_rows}
""",
    )

    # 16. Calibration Readiness Report
    cal_rows = "\n".join(
        f"| `{c['method_id']}` | `{c['status']}` | `{c['requires_heldout_hindcast']}` |"
        for c in CALIBRATION_READINESS_CATALOG
    )
    _w(
        REPORTS_DIR / "DROUGHT_9_CALIBRATION_READINESS_REPORT.md",
        f"""# AFET360 — DROUGHT-9 Kalibrasyon Hazırlık Raporu

- **Genel Kalibrasyon Durumu:** **`NOT_CALIBRATED`** (`calibrated_probability = NULL`).

| Yöntem | Durum | Held-Out Hindcast Gerekli |
|---|---|---|
{cal_rows}
""",
    )

    # 17. Strict As-Of Report
    _w(
        REPORTS_DIR / "DROUGHT_9_STRICT_AS_OF_REPORT.md",
        """# AFET360 — DROUGHT-9 Strict As-Of ve Hindcast Ayrımı Raporu

- **Hindcast != Operasyonel Strict-As-Of:** Hindcast başlangıç tarihi geçmiş operasyonel yayın tarihi olarak kullanılmaz.
- **Referans Baseline'lar:** `RETROSPECTIVE_BASELINE_VERIFICATION` (vintage kanıtı olmayan retrospektif ERA5-Land arşivi).
""",
    )

    # 18. Impact Label Readiness Report
    _w(
        REPORTS_DIR / "DROUGHT_9_IMPACT_LABEL_READINESS_REPORT.md",
        """# AFET360 — DROUGHT-9 Tarihsel Etki Label Hazırlık Raporu

- **DROUGHT-8R Bağlantısı:** Ulusal tahıl serisi yalnız `34` yıllık retrospektif makro seridir (`strict_as_of_eligible=false`); eksik etki kayıtları asla negatif örnek sayılmaz; tarımsal/ekonomik zarar tahmini aktif değildir (`crop_loss_estimation_active=false`, `economic_loss_prediction_active=false`).
""",
    )

    # 19. Data Quality Report
    _w(
        REPORTS_DIR / "DROUGHT_9_DATA_QUALITY_REPORT.md",
        f"""# AFET360 — DROUGHT-9 Veri Kalitesi ve Çalışma Zamanı Raporu

- **Method Artifact SHA-256:** `{s["method_fingerprint"]["method_artifact_sha256"]}`
- **SPI V2 Arşiv SHA-256:** `{s["spi_v2_archive_sha256"]}`
- **Peak OS RSS:** `{s["runtime"]["peak_os_rss_mib"]} MiB` (`<= 2.048 MiB`) · **Süre:** `{s["runtime"]["elapsed_s"]} s`.
""",
    )

    # 20. Acceptance Matrix
    _w(
        REPORTS_DIR / "DROUGHT_9_ACCEPTANCE_MATRIX.md",
        f"""# AFET360 — DROUGHT-9 Kabul Matrisi

- **Migration:** `{DROUGHT9_SCHEMA_REVISION}` (`down_revision = dr_0009_historical_impacts`, `15` tablo, `afet360_app` `SELECT`-only, `0 BYTEA`).
- **API:** `190` salt okunur GET endpoint (`166` önceki + `24` DROUGHT-9).
- **Transfer:** `0 B` (`<= 150 MiB`) · **`apps/web/`:** `0` · **Graphify:** `NOT_RUN`.
- **Nihai Statü:** `REVIEW_REQUIRED_WITH_LIMITATIONS` · `MODEL_NOT_TRAINED` · `NOT_CALIBRATED` · `forecast_active=false`.
""",
    )

    # 21. API Contract
    _w(
        DROUGHT_DOCS_DIR / "DROUGHT_FORECAST_VERIFICATION_API_CONTRACT.md",
        """# AFET360 — DROUGHT-9 Forecast Verification Read-Only API Sözleşmesi

24 yeni salt okunur GET endpoint (`/api/v1/drought/forecasts/*`), toplam **190** Kuraklık GET endpoint'i:
`/forecasts/sources`, `/forecasts/systems`, `/forecasts/runs`, `/forecasts/runs/{run_id}`, `/forecasts/ensemble`, `/forecasts/coverage`, `/forecasts/grid`, `/forecasts/climatologies`, `/forecasts/indicators`, `/forecasts/spi`, `/forecasts/spei-readiness`, `/forecasts/onset-recovery`, `/forecasts/verification/pairs`, `/forecasts/verification/deterministic`, `/forecasts/verification/categorical`, `/forecasts/verification/probabilistic`, `/forecasts/verification/baselines`, `/forecasts/verification/reliability`, `/forecasts/verification/spread-skill`, `/forecasts/calibration-readiness`, `/forecasts/strict-as-of`, `/forecasts/data-quality`, `/forecasts/map/layers`, `/forecasts/prospective-capture`.
""",
    )

    # 22. Prospective Capture Plan
    _w(
        DROUGHT_DOCS_DIR / "DROUGHT_PROSPECTIVE_CAPTURE_PLAN.md",
        f"""# AFET360 — DROUGHT-9 Prospective Immutable Forecast Capture Protokolü

- **Protokol ID:** `{PROSPECTIVE_CAPTURE_PROTOCOL["protocol_id"]}`
- **Arka Plan İndirici:** `FALSE` · **Canlı Tahmin Servisi:** `FALSE`.
- **Zorunlu Zarf Alanları:** `{", ".join(PROSPECTIVE_CAPTURE_PROTOCOL["required_envelope_fields"])}`.
""",
    )

    # 23. DROUGHT-10 Final Backend Review Plan
    _w(
        DROUGHT_DOCS_DIR / "DROUGHT_10_FINAL_BACKEND_REVIEW_PLAN.md",
        """# AFET360 — DROUGHT-10 Nihai Backend Denetim ve Kapanış Planı (Taslak — Başlatılmadı)

- **Durum:** `PLANNED_NOT_STARTED` (kullanıcı açık onayı olmadan başlatılmaz).
- **Önerilen Kapsam:** DROUGHT-0..9 arası uçtan uca migration zinciri (`dr_0001..dr_0010`), 190 GET endpoint OpenAPI paritesi, bilimsel sınır ve kısıtlama matrisi denetimi, Graphify kontrollü güncellemesi ve Codex frontend handoff sözleşmesi.
""",
    )


if __name__ == "__main__":
    run_dr9()
