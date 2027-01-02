# AFET360 — MODEL-03E: Kabul Matrisi

- **Tarih:** 2 Ocak 2027
- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · `national_81_province_landslide_readiness=False` · `NOT_CALIBRATED` · `forecast_active=false` · `official_warning=false` · `lightgbm_blocked=true`

| # | Gereksinim | Kanıt | Durum |
| :-: | --- | --- | :-: |
| 1 | Mevcut `LS-P1` (`ls-p1-20261230T143047Z-b8db2e14`) & ham arşiv SHA-256 doğrulaması | Tüm `LS-P1` artifact'ları ve 6 ham arşiv bit-birebir doğrulandı ve korundu | **PASS** |
| 2 | 81 il ulusal heyelan veri kapsam matrisi (`DSM != DTM`, `DEM != eğitim yeterliliği`) | `76` tam + `5` kısmi DSM, `1/81` etiket, `0/81` jeoloji, `0/81` doğrulanmış negatif → `national_readiness=False` | **PASS** |
| 3 | Olay tekilleştirme, SCAR ihlali & sınıf öncülü duyarlılık analizi | `1.204` iz = `3` epizot (`%94,3` tek epizot), $\pi \in [0,01..0,20]$ duyarlılık, sahte negatif `0` | **PASS** |
| 4 | `LS-P1R` 5-yöntemli PU öğrenme (Bagging PU dahil) & ayrı kayıt | `ls-p1r-20270102T104357Z-0541bede` ayrı `models/landslide_p1r/` altında; `pu_bagging_rf` Pooled AUC `0,7808`, `pu_logistic_regression` CV AUC `0,6995` | **PASS** |
| 5 | Mekânsal doğrulama & fail-closed (nested CV / LOEO / `10 km` blok) | `0` geometri/blok sızıntısı; nested CV & LOEO fail-closed; `5` blok yeniden kullanım beyanı | **PASS** |
| 6 | Pickle-free NPZ, Model Card, Manifest & ham girdiden parite `<= 1e-6` | 5/5 modelde maks sapma **`5.55e-16 <= 1e-6`**, manifest SHA-256 `cca26fa1...` | **PASS** |
| 7 | Sınırlar & Kalite Kapıları | `0 B` yeni indirme, ERA5/EWDS dokunulmadı, `<= 2` thread, `127,67 MiB` RSS, `0` frontend / `0` migration, `main` merge yok | **PASS** |
