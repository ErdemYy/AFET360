# AFET360 — AVALANCHE-8 Başlangıç Alanı (PRA) Doğrulama Raporu

**Tarih:** 27 Aralık 2026 · **Gerçek Veri Statüsü:** **`NOT_VALIDATED_NO_OBSERVED_RELEASE_POLYGONS`**

## 1. Tanımlanan Metrikler ve Sentetik Doğrulama

`compute_release_area_verification_metrics(...)` fonksiyonu gerçek gözlenmiş başlangıç poligonu sağlandığında şu metrikleri hesaplar:
- `iou` (Intersection over Union), `dice` (Dice katsayısı), `recall`, `precision`, `geometric_coverage_ratio`, `centroid_distance_m`, `elevation_distribution_diff_m`, `slope_distribution_diff_deg`.
- Sentetik %50 örtüşmeli poligon birim testinde `IoU = 0,3333` ve `Dice = 0,5000` analitik olarak doğrulanmıştır (yazılım testi ≠ bilimsel doğrulama).

## 2. Gerçek Türkiye Envanteri Sonucu

- Gözlenmiş başlangıç poligonu (`OBSERVED_RELEASE_POLYGON`) sayısı: **`0`**
- `iou = NULL`, `dice = NULL`, `recall = NULL`, `precision = NULL`
- Yaklaşık tarihsel olay noktası (`SETTLEMENT_CENTROID`) ile PRA kesişimi doğrulanmış başlangıç alanı başarısı olarak sunulmaz (`approximate_event_point_is_valid_pra_label = false`).
