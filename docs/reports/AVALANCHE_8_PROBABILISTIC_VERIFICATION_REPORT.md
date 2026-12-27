# AFET360 — AVALANCHE-8 Deterministik, Kategorik ve Olasılıksal Doğrulama Raporu

**Tarih:** 27 Aralık 2026 · **Gerçek Veri Statüsü:** **`PROBABILISTIC_VERIFICATION_NOT_AVAILABLE`**

## 1. Kodlanan ve Sentetik Testlerle Doğrulanan Metrik Aileleri

1. **Deterministik (`compute_deterministic_metrics`):** `MAE`, `RMSE`, `Bias` (boş/eksik örnekte `NULL`).
2. **Kategorik (`compute_categorical_metrics`):** `TP/FP/FN/TN`, `POD`, `FAR`, `CSI`, `Precision`, `Recall`, `F1`, `ETS` (sıfır payda ve boş örnekte `NULL`).
3. **Olasılıksal (`compute_probabilistic_metrics`):** `Brier Score`, `Brier Skill Score`, `Reliability Diagram`, `ROC-AUC`, `PR-AUC`, `Calibration Slope/Intercept`, `Log Loss`.
   - Ham ensemble oranı ile kalibre edilmiş olasılık kesin olarak ayrılmıştır (`raw_ensemble_fraction_equals_calibrated_probability = false`).

## 2. Gerçek Veri Sonucu

Gerçek doğrulanmış pozitif ve negatif çığ etiket çiftleri bulunmadığından (`verified_negative_label_count = 0`) tüm olasılıksal, deterministik ve kategorik gerçek doğrulama metrikleri **`NULL`** ve statü **`PROBABILISTIC_VERIFICATION_NOT_AVAILABLE`** olarak korunmuştur.
