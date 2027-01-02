# AFET360 — MODEL-03C Orman Yangını Bilimsel Kabul Matrisi (`WF-P1R`)

- **Tarih:** 1 Ocak 2027 · **Motor:** `scripts/afet360_training/wildfire_p1r.py`

| Kabul Kriteri | Durum | Kanıt / Açıklama |
| --- | :---: | --- |
| Mevcut `WF-P1` (`wf-p1-20261230T131038Z-33e26050`) korunması | **PASS** | `wildfire_trainer.py` değişmedi; `WF-P1R` ayrı `models/wildfire_p1r/` klasörüne yazar |
| 17-sütunlu `WF-DATASET-R3` & 44 feature sözleşmesi | **PASS** | `NULL`/belirsiz negatif yapılmaz; eksik `veg_vci`/`veg_vhi` uydurulmaz |
| 7 model ailesi + `0` sentetik yangın kaydı | **PASS** | Kontrollü train-only alt-örnekleme + kesin Bayes öncül-oran düzeltmesi; `LightGBM` engelli |
| OOF cross-fit kalibrasyon (Platt, Isotonic PAV, Prior-Odds) | **PASS** | `make_event_grouped_folds` (`0` olay sızıntısı); testte kalibrasyon fit yasak |
| Validation-only karar eşiği (`F1`/`F2`) & tam metrik paketi | **PASS** | PR-AUC, ROC-AUC, F1/F2, FPR, FAR, CM, Event Hit, Brier/BSS/ECE, Bootstrap %95 CI |
| Pickle-free NPZ & reload parity (`<= 1e-6`) + gerçek OS Peak RSS | **PASS** | `allow_pickle=false`, `test_model03c_wildfire_p1r.py` `4/4 PASS` |
| Private Kaggle CPU-only hazırlığı (`PRECHECK_ONLY` varsayılan) | **PASS** | Notebook + ZIP + Base64 SHA-256 üretildi; uzak eğitim onaysız başlatılmadı |
| Yeni dış/VIIRS indirmesi `0 B` & ERA5 izolasyonu | **PASS** | `0 B` yeni indirme; aktif ERA5 `run-loop` dokunulmadı |
| Operasyonel kalibrasyon / erken uyarı | **NOT_CLAIMED** | `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, Muğla pilot kapsamı |
