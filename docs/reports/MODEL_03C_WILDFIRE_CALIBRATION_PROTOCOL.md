# AFET360 — MODEL-03C Orman Yangını Olasılık Kalibrasyon Protokolü (`WF-P1R`)

- **Tarih:** 1 Ocak 2027 · **Motor:** `scripts/afet360_training/wildfire_p1r.py`

---

## 1. Kalibrasyon Yöntemleri ve Sızıntısız Fit Kuralı

`WF-P1` koşusunda gözlenen yüksek kalibrasyon hatası (`ECE = 0,136029`) nedeniyle `WF-P1R` aşağıdaki 4 olasılık rejimini sistematik olarak karşılaştırır:

1. **Kalibre Edilmemiş (`uncalibrated`)** ham model çıktısı.
2. **Öncül-Oran Düzeltmesi (`apply_prior_odds_correction`):** Sınıf-ağırlıklı veya eğitimde alt-örneklenmiş modellerde örneklenmiş prevalans $\pi_s$ ile gerçek prevalans $\pi_t$ arasındaki fark kesin Bayes oranıyla düzeltilir.
3. **Platt / Sigmoid Kalibrasyonu (`fit_platt_sigmoid_calibrator`):** Sönümlü Newton–Raphson ile logit ölçeğinde $(a, b)$ fit edilir.
4. **Isotonic PAV Kalibrasyonu (`fit_isotonic_pav_calibrator`):** Saf NumPy Pool-Adjacent-Violators monoton kalibratör.

- **Zorunlu Cross-Fitting Kuralı:** Tüm kalibratörler **yalnızca `TRAIN` içinde olay-gruplu 5-katlı OOF (`make_event_grouped_folds`)** tahminleri üzerinde fit edilir; **`VALIDATION` yalnız seçim için**, **`TEST` ve `SPATIAL_HOLDOUT` ise kalibrasyon fit'inde asla kullanılmaz**.

---

## 2. Kalibrasyon Tanıları & Araştırma–Operasyon Ayrımı

- **Raporlanan Tanılar (`compute_calibration_diagnostics`):** Brier Score, Brier Skill Score (BSS), 10-kutu ECE, `reliability_diagram`, `calibration_slope`, `calibration_intercept`, `mean_predicted_prob` vs `observed_positive_rate`.
- **Araştırma vs Operasyonel Kalibrasyon Ayrımı:** `WF-P1R` içinde elde edilecek kalibrasyon iyileştirmesi yalnızca **araştırma kalibrasyonudur**; çok yıllı prospektif as-of NWP doğrulaması ve Muğla dışı bağımsız iller olmadan operasyonel durum **`NOT_CALIBRATED`** (`forecast_active=false`, `official_warning=false`) kalır.
