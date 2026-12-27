# AFET360 — AVALANCHE-8 Geometrik Yayılım (Runout) Doğrulama Raporu

**Tarih:** 27 Aralık 2026 · **Gerçek Veri Statüsü:** **`NOT_VALIDATED_NO_OBSERVED_FOOTPRINTS`**

## 1. Değerlendirme Sözleşmesi (4 AV-6R V2 Araştırma Açısı: 28° / 24° / 20° / 18°)

`compute_runout_verification_metrics(...)` gözlenmiş yayılım ayak izi sağlandığında `area_diff_m2`, `iou`, `overprediction_area_m2`, `underprediction_area_m2`, `runout_endpoint_error_m`, `along_track_distance_error_m` ve `boundary_censored` alanlarını üretir (sentetik birim testi PASS).

## 2. Korunan Sınırlamalar (Gerçek Veri)

- `NOT_VALIDATED_NO_OBSERVED_FOOTPRINTS` (`0` gözlenmiş ayak izi; tüm metrikler `NULL`)
- `DYNAMIC_SOLVER_NOT_RUN` (AvaFrame `com1DFA` veya başka fizik çözücü bu fazda çalıştırılmadı)
- `FOREIGN_REFERENCE_NOT_CALIBRATED_FOR_TURKIYE` (Bakkehøi et al. 1983 Norveç regresyonu Türkiye'ye kalibre edilmemiştir)
