# AFET360 — Orman Yangını Veri Seti Kalite Raporu (WF-DATASET)

- **Güncel Durum:** **`MODEL_DATA_INSUFFICIENT`** / **`REVIEW_REQUIRED_WITH_LIMITATIONS`**
- **Canlı Google Drive Dataset Üretimi:** `NOT_RUN` (Kaggle notebook teslim edilmiştir; gerçek Drive verisi olmadan sahte metrik üretilmez)
- **Model Eğitimi:** `NOT_STARTED` (gerçek Kaggle dataset QA sonucu ve kullanıcı onayı olmadan yasaktır)

## 1. Gerçek Çıktıdan Hesaplanacak 15 Kalite Metriği (`DatasetQualityReport`)

`apps/api/afet360_api/wildfire_archive/dataset_pipeline.py::build_dataset_quality_report()` motoru gerçek Kaggle üretim çıktısından şu 15 ölçütü deterministik olarak hesaplar:

| # | Metrik | Yerel Ortam Durumu |
| --- | --- | --- |
| 1 | Toplam benzersiz örnek (`total_unique_samples`) | `NOT_RUN` (canlı Drive verisi beklenir) |
| 2 | Pozitif etiket (`positive_labels`) | `NOT_RUN` |
| 3 | Geçerli negatif etiket (`valid_negative_labels`) | `NOT_RUN` |
| 4 | Bilinmeyen / dışlanan etiket (`unknown_or_excluded_labels`) | `NOT_RUN` |
| 5 | Bağımsız yangın olayı sayısı (`independent_fire_events`) | `NOT_RUN` |
| 6 | Sınıf dengesizliği oranı (`class_imbalance_ratio`) | `NOT_RUN` |
| 7 | İl / AOI kapsamı (`aoi_coverage_label`) | Muğla Pilot AOI v1 (1 / 81 il, `EPSG:32635`, `229` / `813` hücre) |
| 8 | Yıllık ve aylık kapsam (`yearly_counts`, `monthly_counts`) | `NOT_RUN` |
| 9 | Özellik eksiklik oranları (`feature_missingness`) | `NOT_RUN` |
| 10 | QC reddi (`qc_rejected_count`) | `NOT_RUN` |
| 11 | Mükerrer örnek sayısı (`duplicate_sample_count`) | `NOT_RUN` |
| 12 | Train / Validation / Test / Embargo büyüklükleri (`split_sizes`) | `NOT_RUN` |
| 13 | Mekânsal sızıntı ihlali (`spatial_leakage_violations`) | `NOT_RUN` (motor doğrulandı: `0` tolerans) |
| 14 | Zamansal sızıntı ihlali (`temporal_leakage_violations`) | `NOT_RUN` (motor doğrulandı: `0` tolerans) |
| 15 | Özellik korelasyonları (`top_feature_correlations`) | `NOT_RUN` |

## 2. Fail-Closed Yeterlilik Kapısı (`MODEL_DATA_INSUFFICIENT`)

Aşağıdaki koşullardan herhangi biri geçerliyse rapor otomatik olarak `MODEL_DATA_INSUFFICIENT` durumunu korur:
- Sentetik veri bayrağı `is_synthetic == True` ise,
- Bağımsız yangın olayı sayısı `< 30` ise,
- Doğrulanmış negatif etiket sayısı `== 0` ise,
- Herhangi bir zamansal veya mekânsal sızıntı ihlali (`> 0`) veya mükerrer örnek (`> 0`) bulunursa,
- Canlı Google Drive bağımsız SHA-256 arşiv denetimi ve 2021–2025 meteoroloji/bitki örtüsü tamamlanması henüz bitmemişse.
