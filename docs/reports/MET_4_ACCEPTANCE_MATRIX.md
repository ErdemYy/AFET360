# AFET360 — MET-4 Kabul Matrisi

**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (Kullanıcı kabulü olmadan `ACCEPTED` veya `CLOSED` ilan edilmez).

| # | Kriter | Durum | Kanıt |
| :--- | :--- | :--- | :--- |
| 1 | MET-3R baseline çift-yönlü sızıntı, distinct-year (`>=24/30`), R8, Zhang2005 bootstrap, missingness & WMO QA | **PASS** | PR #22 (`fd36162b`), CI `49814957344` (`19/19 PASS`) |
| 2 | Resumable ERA5 runner, persistent ledger, streaming SHA-256, `get_remote` recovery, Colab dry-run notebook | **PASS (ERA5 Queue PARTIAL)** | `climatology_acquisition.py`, `scripts/meteorology_era5_acquisition.py`, `notebooks/AFET360_Meteorology_ERA5_Acquisition_Colab.ipynb` |
| 3 | MET-4 13 kavram ayrımı + 10 epizot tanımı (`3/5/6` gün + sabit eşik + bileşik) | **PASS** | `temperature_extremes.py`, `test_met4_temperature_extremes.py` |
| 4 | Gerçek 59 istasyon GHCN-Daily 2021–2025 sıcaklık araştırması (HW, CW, FD, ID, TR, bileşik, cross-year) | **PASS** | `MET_4_TEMPERATURE_EXTREMES_REPORT.md` (`20` TX90 / `24` TN10 / `19` bileşik uygun istasyon) |
| 5 | EHF ve Heat Index / Apparent Temp / UTCI fizibilitesi (eksik değişken uydurulmadı) | **PASS** | `evaluate_ehf_and_heat_stress_feasibility()` (`NOT_VALIDATED` / `NOT_AVAILABLE_MISSING_VARIABLES`) |
| 6 | Additive migration `met_0004_temperature_extremes` (6 tablo, `afet360_app` SELECT-only, izole downgrade guard) | **PASS** | `infrastructure/alembic/versions/met_0004_temperature_extremes.{py,sql}` |
| 7 | 11 yeni salt okunur `/api/v1/meteorology/temperature/*` endpointi (`50 + 11 = 61`) | **PASS** | `routes.py`, `METEOROLOGY_TEMPERATURE_API_CONTRACT.md` |
| 8 | Frontend dondurma (`apps/web/` 0 değişiklik) | **PASS** | `git diff apps/web/` boş |
| 9 | Bilimsel sınırlar (`MODEL_NOT_TRAINED`, `baseline_frozen=false`, `official_warning=false`, `negative_label_count=0`) | **PASS** | Tüm API ve raporlarda korundu |
| 10 | Ulusal kesintisiz 35 yıllık ERA5 grid sonuçları | **DEFERRED (`PENDING_CDS_QUEUE`)** | 3/3 smoke kapısı (`1/3`) tamamlanmadan üretilmedi |
