# AFET360 — Orman Yangını Eğitim ve Değerlendirme Bölünme Protokolü (WF-DATASET)

- **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
- **Uygulama:** `apps/api/afet360_api/wildfire_archive/dataset_pipeline.py::build_event_grouped_chronological_split` ve `apps/api/afet360_api/wildfire_ml/splitting.py`

## 1. Rastgele Bölünme Yasağı

- Rastgele (`random_state` satır bazlı) train/test bölünmesi **ana bilimsel değerlendirme yöntemi olarak kesinlikle yasaktır** (`random_split_prohibited = True`).
- Aynı fiziksel yangının farklı uydu geçişleri (Suomi-NPP, NOAA-20, NOAA-21) tek bir `independent_event_id` altında gruplanır; aynı olayın eğitim, doğrulama ve test kümeleri arasında sızması fail-closed engellenir.

## 2. Gerçek Arşiv Zaman Kapsamına Göre Aday Kronolojik Bölünme (2021–2025 Muğla)

| Küme | Aday Zaman Penceresi | Amaç |
| --- | --- | --- |
| **Chronological Training** | `2021-05-01` .. `2023-10-31` (+ `2021–2023` Şubat kontrol) | Model, ölçekleyici, imputation ve özellik seçimi fit alanı |
| **Temporal Embargo Buffer** | `>= max(72 saat, forecast_horizon)` | Sınır üstü hedef pencere taşmasının tamamen ayıklanması (`EMBARGO_PURGED`) |
| **Validation** | `2024-02-15` .. `2024-10-31` | Hiperparametre, eşik ve ayrı kalibrasyon geliştirme |
| **Independent Held-Out Test** | `2025-02-15` .. `2025-10-31` | Tek kullanımlık dondurulmuş son değerlendirme (`TestFreezeRegistry`) |
| **Spatial Block Holdout** | Ayrılmış 10 km üst-hücre blokları (`SPATIAL_HOLDOUT_TEST`) | Mekânsal genelleme ölçümü (5 km alt hücreler aynı bloğa kilitlidir) |

## 3. Ön İşleme Fit Sınırı (`TRAINING_FOLD_ONLY`)

- Scaler (standardizasyon/normalizasyon), imputation (eksik değer stratejisi), özellik seçimi ve sınıf dengeleme örnekleme parametreleri **yalnızca training fold'unda** fit edilir; validation ve held-out test kümelerine sadece `transform()` uygulanır.
- Nihai split manifesti SHA-256 özeti (`manifest_sha256`) ile `ml_dataset/v1/reports/` altında dondurulur.
