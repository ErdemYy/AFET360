# AFET360 — MODEL-03C Orman Yangını Model İyileştirme Raporu (`WF-P1R`)

- **Tarih:** 1 Ocak 2027
- **Dal / PR:** `antigravity/model02-multihazard-kaggle-training` (PR #74)
- **Kapsam:** Yalnızca **Muğla pilot AOI** (ulusal Türkiye modeli değildir) · `0 B` yeni harici veri / `0 B` ham VIIRS indirmesi
- **Durum:** **`READY_FOR_KAGGLE_APPROVAL_PRECHECK_ONLY`** *(Gerçek uzak Kaggle `WF-P1R` eğitimi kullanıcı onayı olmadan başlatılmamıştır.)*

---

## 1. Korunan `WF-P1` Tarihsel Karşılaştırma Referansı

Mevcut `WF-P1` (`wf-p1-20261230T131038Z-33e26050`, Random Forest, SHA-256 `e778c50ea8e1f45ca07db21c5d5964bf94e66f30bceb906271ac976fc22e238d`) değiştirilmeden korunmaktadır:

- `ROC-AUC = 0,773446` · `PR-AUC = 0,014280` · `Spatial Holdout PR-AUC = 0,027450`
- `Recall = 0,195122` · `Precision = 0,027119` · `F1 = 0,047619` · `Event Hit Rate = 0,197183`
- `Brier Score = 0,031287` · `ECE = 0,136029` · `TP=16, FN=66, FP=574, TN=27244`

---

## 2. `WF-P1R` İyileştirme Mimarisi (`scripts/afet360_training/wildfire_p1r.py`)

- **Karşılaştırılan 7 Aday Yöntem (`0` sentetik yangın kaydı, `LightGBM` engelli):**
  1. `climatological_prevalence` (referans)
  2. `logistic_regression` (ağırlıksız)
  3. `logistic_regression_balanced` (sınıf-ağırlıklı + kesin Bayes öncül-oran düzeltmesi)
  4. `random_forest` (ağırlıksız)
  5. `random_forest_balanced` (sınıf-ağırlıklı + öncül-oran düzeltmesi)
  6. `hist_gradient_boosting` (güvenli sklearn HGB)
  7. `random_forest_undersampled_prior_corrected` (yalnızca eğitim fold'larında `1:10` kontrollü çoğunluk alt-örnekleme + kesin Bayes öncül-oran düzeltmesi)
- **Hedef & Ürün Ayrımı:** Mevcut `24` saatlik dinamik yangın oluşumu araştırma hedefi; aktif yangın tespiti ve statik duyarlılıktan ayrıdır. Geçmiş ERA5 reanalizi operasyonel NWP tahmini olarak sunulmaz. Eksik `veg_vci`/`veg_vhi` sütunları uydurulmamıştır.
- **Kapsamlı Performans Paketi:** PR-AUC, ROC-AUC, Precision, Recall, F1, F2, FPR (`FP/(FP+TN)`), FAR (`FP/(FP+TP)`), Confusion Matrix, Event-Level Hit Rate, coğrafi blok performansı, Brier, BSS, ECE, reliability diagram ve bootstrap %95 güven aralıkları her aday için ayrı üretilir.
- **Ayrık Çıktı Dizini:** Tüm `WF-P1R` çıktıları Drive'da `AFET360_Cloud_Outputs/model_training/v1/models/wildfire_p1r/<run_id>/` altına yazılır; `WF-P1` üzerine yazılmaz.
