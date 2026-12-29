# AFET360 — Orman Yangını Model Eğitim Hazırlık Planı (WF-DATASET)

- **Durum:** **`NOT_STARTED`** (`REVIEW_REQUIRED_WITH_LIMITATIONS` — bu aşamada model eğitimi başlatılmaz)
- **Ön Koşul:** Canlı Kaggle bağımsız SHA-256 arşiv denetimi `VERIFIED_PASS`, gerçek `DatasetQualityReport` (`MODEL_DATA_INSUFFICIENT` aşılması) ve açık kullanıcı onayı.

## 1. Aday Yöntemler ve Fiziksel Referans Karşılaştırması

| # | Aday Model / Referans | Rol | Mevcut Altyapı (`wildfire_ml`) |
| --- | --- | --- | --- |
| 1 | **Climatological Baseline** | Mevsimsel & mekânsal temel referans | `adapters.py` (hazır) |
| 2 | **Persistence Baseline** | Son 24/48/72s yangın sürekliliği referansı | `adapters.py` (hazır) |
| 3 | **FWI / Fiziksel Göstergeler** | Fiziksel yangın hava tehlikesi karşılaştırma ürünü | 2021–2025 meteoroloji tamamlanınca hesaplanır |
| 4 | **Logistic Regression** | Doğrusal, yorumlanabilir istatistiksel temel | `adapters.py` (`scikit-learn`, CPU, `n_jobs<=2`) |
| 5 | **Random Forest** | Doğrusal olmayan ağaç topluluğu | `adapters.py` (`scikit-learn`, CPU) |
| 6 | **LightGBM** | Gradyan artırılmış karar ağaçları | `adapters.py` (`lightgbm` CPU) |
| 7 | **XGBoost** | Düzenlileştirilmiş gradyan artırma | `adapters.py` (`xgboost-cpu`) |

## 2. Zorunlu Değerlendirme Metrikleri (Accuracy Tek Başına Kabul Kriteri Olamaz)

- **Sıralama / Dengesiz Sınıf:** PR-AUC (Average Precision ve ayrı Trapezoidal PR-AUC), ROC-AUC.
- **Eşik Bazlı (Validation-türetilmiş politikalar):** Precision, Recall, F1.
- **Olasılık Kalibrasyonu:** Brier Score, Brier Skill Score (BSS), Log Loss, **Reliability Diagram** (Wilson %95 güven aralığı).
- **Genelleme:** Kronolojik held-out test (`2025`) ve mekânsal blok holdout (`SPATIAL_HOLDOUT_TEST`) performansı ayrı ayrı, olay düzeyinde (küme-tekilleştirilmiş) ve blok bootstrap güven aralıklarıyla raporlanır.

## 3. Bilimsel Sınırlar

- Retrospektif ERA5/ERA5-Land deneyi ile operasyonel GFS as-of tahmini kesinlikle ayrı raporlanır.
- Muğla pilot modeli Türkiye geneline ait ulusal operasyonel uyarı ürünü olarak yayımlanamaz.
- Gerçek model eğitimi ve tahmin aktivasyonu **kullanıcı açık onayı ve gerçek Kaggle dataset QA sonucu olmadan başlatılmaz**.
