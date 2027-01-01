# AFET360 — MODEL-03D: Kabul Matrisi ve Kalite Kapıları

- **Tarih:** 1 Ocak 2027
- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · `NOT_CALIBRATED` · `forecast_active=false` · `official_warning=false` · `validated_inundation_prediction=false`

---

## 1. MODEL-03D Teslimat ve Sınır Kabul Matrisi

| # | Kontrol / Gereksinim | Kanıt | Durum |
| :-: | --- | --- | :-: |
| 1 | Paralel ERA5 `run-loop` ve Kaggle `WF-P1R` izolasyonu | ERA5 lease/checkpoint/defter ve Kaggle notebook/bundle/Drive değiştirilmedi | **PASS** |
| 2 | Önceki 8 afet araştırma çıktısı ve `DR-P2` korunumu | Değiştirilmedi (`0` yeniden eğitim) | **PASS** |
| 3 | Copernicus EWDS `cems-glofas-historical` doğrulaması | `HTTP 200` katalog/form (`version_5_0`, `DOI: 10.24381/cds.a4fdd6b9`), `HTTP 403` politika kabulü dürüstçe raporlandı | **PASS (Policy Gate)** |
| 4 | 4 FL-1 pilotta gerçek GloFAS v4 smoke testi | `1997–2025` (`10.592` gün/pilot, `0` negatif, `1,7505 MiB`), `glofas_v4_pilot_smoke.npz` SHA-256 doğrulandı | **PASS** |
| 5 | Copernicus EMS Türkiye/sınır aşan tam tarama & vektör edinimi | `1.075` aktivasyon tarandı, `4` taşkın bulundu, `EMSR868 AOI01+AOI02` (`783` taşkın poligonu, `1.637,73 km²` AOI) edinildi | **PASS** |
| 6 | 5-sınıflı bilimsel etiket sözleşmesi | `FloodLabelClass` (`FLOOD_OBSERVED`, `OBSERVED_NO_FLOOD`, `OUTSIDE_OBSERVATION_COVERAGE`, `UNCERTAIN_CLOUD_OR_QUALITY`, `MODEL_HYDROLOGICAL_THRESHOLD_EXCEEDANCE`) | **PASS** |
| 7 | Transfer & kaynak bütçesi | İlk smoke `1,7676 MiB <= 10 MiB`, toplam `24,0952 MiB <= 50 MiB`, `0 B` VIIRS/DEM/GFS, Peak RSS `72,5 MiB <= 2 GiB`, `<= 2` CPU thread | **PASS** |
| 8 | `FL3-ADEQ-01..05` ve `FL-P1..P4` bilimsel dürüstlük | `5/5` ulusal kriter FAIL; `FL-P1..P4` `OPERATIONAL_BLOCKED` korundu | **PASS** |
| 9 | Ayrıştırılmış GloFAS pilot araştırma modeli | `fl-glofas-pilot-20270101T142303Z-bbe564f4` (`6/8` baseline beat, `2/8` `BASELINE_NOT_BEATEN`, pickle-free NPZ parity `0.0`) | **PASS** |
| 10 | Frontend & Migration & LightGBM & Main merge sınırları | `0` frontend, `0` migration, `lightgbm_blocked=true`, `main` merge yok | **PASS** |
| 11 | Kod kalitesi, testler ve Exact-Head Full CI | `ruff`, `mypy --strict`, `pytest`, PR #74 Exact-Head Full CI | **Aşağıdaki CI çalıştırmasıyla doğrulanacak** |
