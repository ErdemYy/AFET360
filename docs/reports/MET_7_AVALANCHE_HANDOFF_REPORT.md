# AFET360 — MET-7 Çığ (Avalanche) Çapraz Afet Meteorolojik Handoff Raporu

**Tarih:** 2026-12-16 | **Sözleşme:** `AvalancheMeteorologicalFeatureHandoff` (`met7.avalanche_handoff.v1`)

## 1. Kapsam ve Bilimsel Sınırlar
Bu modül gelecekteki Türkiye Çığ Araştırma Modülü için 16 meteorolojik özellik sözleşmesi teslim eder. **Fiziksel çığ duyarlılığı, tetiklenme olasılığı, kar paketi stratigrafisi veya stabilite puanı üretmez** (`avalanche_susceptibility_score = NULL`, `snowpack_stability_verified = false`, `official_warning = false`).
- **SWE & Kar Yoğunluğu:** Doğrudan ölçüm bulunmadığından `snow_water_equivalent_mm = NULL` ve `snow_density_kg_m3 = NULL` kalır; `SNWD` üzerinden varsayılan yoğunlukla sahte SWE hesaplanmaz.
- **Kar Taşınımı:** Rüzgâr + kar örtüsü göstergesi yalnızca çevresel koşuldur; gerçek wind slab veya kırılma düzlemi gözlemi değildir.

## 2. Gerçek 2021–2025 GHCN-Daily Değerlendirme Göstergeleri
- **`freeze_thaw_favorable_day` ($T_{\max} > 0\,^\circ\text{C}$ ve $T_{\min} < 0\,^\circ\text{C}$):** `3.522` istasyon-günü (yalnızca günlük elverişli araştırma koşuludur; gerçek donma-çözülme döngü sayısı `actual_freeze_thaw_cycle_count = NULL`, 2 m hava sıcaklığı != kar paketi sıcaklığı!).
- **`PRECIP_ON_SNOW_PHASE_UNKNOWN` (`SNWD > 0` ve `PRCP > 0`, yağış fazı bilinmiyor):** `2.351` istasyon-günü (toplam yağış faz kanıtı olmadan sıvı yağmur kabul edilmez!).
