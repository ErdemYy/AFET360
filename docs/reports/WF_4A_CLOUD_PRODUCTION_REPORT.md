# AFET360 — WF-4A-CLOUD-PRODUCTION Üretim Bulut Edinim Altyapısı Raporu

- **Tarih:** 2 Aralık 2026
- **Ajan:** Google Antigravity (`AFET360-CloudAcquisition` izole worktree)
- **Dal & Draft PR:** `antigravity/wf-4a-cloud-acquisition` · https://github.com/ErdemYy/AFET360/pull/9
- **Durumlar:**
  - `WF-4A-CLOUD-PREP`: **`ACCEPTED / CLOSED`**
  - `WF-4A-CLOUD-PILOT`: **`ACCEPTED / CLOSED — REAL_COLAB_VALIDATED`**
  - `WF-4A-CLOUD-PRODUCTION`: **`REVIEW_REQUIRED`** (altyapı hazır; gerçek 5 GiB validation ve toplu üretim `NOT_STARTED`)
  - `Phase 4A`: **`IN_PROGRESS / REVIEW_REQUIRED`** · `Phase 4B`: **`NOT_STARTED`**

---

## 1. Kalan 31 Paketlik Gerçek Envanter (Çifte Sayım Korumalı)

| Kaynak / Paket | Toplam | Tamamlanan (Yerel + Pilot) | Kalan | Tahmini Kalan Transfer | Bulut Paritesi |
| --- | --- | --- | --- | ---: | --- |
| **VIIRS Sezonluk (`pkg-04..pkg-29`)** | `7.613` çift | `14` yerel (Tem 2021) + `5` bulut pilot (May 2021) = `19` çift | **`7.594` çift** | `~1.295,38 GiB` | `CLOUD_PILOT_VALIDATED` |
| **VIIRS Kontrol (`pkg-30..pkg-31`)** | `580` çift | `0` çift | **`580` çift** | `~99,07 GiB` | `CLOUD_PILOT_VALIDATED` |
| **VIIRS Toplam** | **`8.193` çift** | **`19` çift** | **`8.174` çift** | **`~1.394,45 GiB`** | `CLOUD_PILOT_VALIDATED` |
| **`pkg-01` Meteoroloji (ERA5 / CDS)** | `40` OM batch + `96` CDS ay | `37` OM batch + kısmi CDS | Kalan batch/ay | `< 0,5 GiB` | `REVIEW_REQUIRED_NOT_RUN_CLOUD` |
| **`pkg-02` NOAA GFS G1** | `990` gün | `6` gün | `984` gün | `~13,21 GiB` | `REVIEW_REQUIRED_NOT_RUN_CLOUD` |
| **`pkg-03` VNP13A1 NDVI/EVI** | `240` granül | `20` granül | `220` granül | `~12,67 GiB` | `REVIEW_REQUIRED_NOT_RUN_CLOUD` |

---

## 2. Teslim Edilen Üretim Motoru ve Notebook

- **Üretim motoru:** `apps/api/afet360_api/wildfire/cloud_production.py` (`ExecutionMode.APPROVED_REAL_PRODUCTION`, `ProductionDriveStore`, `reconcile_pilot_outputs`, `run_production_acquisition_session`, `export_production_bundle`, `compute_remaining_inventory`).
- **Mevcut bilimsel işlemci yeniden kullanımı:** `process_real_viirs_pair`, `download_granule_with_accounting`, `verify_earthdata_authentication` ve `validate_and_inspect_bundle_zip` birebir yeniden kullanılır; bilimsel coverage mantığı kopyalanmaz.
- **Profesyonel 5 hücreli Üretim Colab Notebook:** `notebooks/AFET360_Wildfire_Production_Acquisition_Colab.ipynb` (Colab `@param` form kontrolleri, `files.upload()` yok, `APPROVE_REAL_PRODUCTION_SESSION = False` varsayılan, `Run All` 0 B gerçek transfer).
- **Kontrollü 5 GiB İlk Genişletilmiş Validation Planı:** `scripts/pilot_plans/pkg-04-validation-5gib.json` (`pkg-04`, maks `5 GiB`, `30` çift, `30 dk`, 5 pilot çifti yeniden kullanılır, `auto_start_disabled: true`).
- **Sınırlar:** Gerçek toplu edinim başlatılmadı (`0` gerçek model eğitimi, `0` negatif eğitim etiketi, `0` araştırma tahmini, `0` frontend değişikliği).
