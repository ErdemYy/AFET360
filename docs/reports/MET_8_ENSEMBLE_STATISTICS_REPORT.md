# AFET360 — MET-8 Ensemble İstatistikleri ve Ham Eşik Aşımı Raporu

**Tarih:** 2026-12-16 | **Motor:** `compute_ensemble_statistics()` + `compute_raw_exceedance_fraction()` (`met8.ensemble_stats.v1`)

## 1. Gerçek GEFS `2026-12-15 00Z` `f024` Türkiye Ortalama `T2m` Dağılımı (`8 / 31` Üye)
- **Dağılım Kapsamı:** `EXPLORATORY_SMALL_SUBSET` (`8 / 31` üye, `ddof=1` örneklem std, `hyndman_fan_type_7_linear` kuantil tahminleyicisi).
- **Sayısal Sonuçlar (°C):** `min = 2,412`, `P10 = 2,468`, `P25 = 2,4935`, `median/P50 = 2,5535`, `mean = 2,5454`, `P75 = 2,5865`, `P90 = 2,6303`, `max = 2,666`, `std = 0,0799`.
- **Ham Eşik Aşımı (`Türkiye ort. T2m < 0 °C`):** **`0 / 8` (`0,0`, `is_partial_subset = true`, `is_calibrated_probability = false`)**.
- **Kalibrasyon & Belirsizlik Sınırı:** `calibration_status = NOT_CALIBRATED`, `p10_p90_is_80pct_ci = false`. Üye yayılımı (spread) geçmiş tahmin hatasına eşit değildir; kalibre olasılık üretilmemiştir.
