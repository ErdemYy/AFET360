# AFET360 — AVALANCHE-4 Potansiyel Çığ Başlangıç Alanları (PRA) Metodoloji Raporu

**Tarih:** 27 Aralık 2026 · **Yöntem Sürümü:** `av4.pra_susceptibility.v1` · **Kalibrasyon:** `RESEARCH_PARAMETER_SET_NOT_CALIBRATED`

## 1. Ürün Sınırları ve Değişmez Statüler

- Ayrı araştırma ürünleri: `TERRAIN_ONLY_RELEASE_CANDIDATE`, `POTENTIAL_RELEASE_AREA_CANDIDATE`, `STATIC_AVALANCHE_SUSCEPTIBILITY`, `INSUFFICIENT_DATA_UNASSESSED`.
- Üretilmeyen ürünler: aktif çığ olasılığı, günlük çığ tehlike tahmini, kopma zamanı tahmini, resmî çığ uyarısı, kalibre risk, yayılım/runout simülasyonu, can kaybı tahmini.
- Eksik veri politikası: **`STRICT_NO_SILENT_WEIGHT_REDISTRIBUTION`** — zorunlu herhangi bir girdi eksik olduğunda ağırlık sessizce yeniden dağıtılmaz, piksel `INSUFFICIENT_DATA_UNASSESSED` (`NaN`) olarak korunur.

## 2. 5 Araştırma Senaryosu (A–E)

| Kod | Senaryo ID | Ürün Kategorisi | Zorunlu Değişkenler | Birleştirme | Ağırlıklar | Eksik Veri Politikası |
| --- | --- | --- | --- | --- | --- | --- |
| `A` | `TERRAIN_SLOPE_BASELINE` | `TERRAIN_ONLY_RELEASE_CANDIDATE` | `slope_deg` | `WEIGHTED_LINEAR_SUM` | `{'slope': 1.0}` | `STRICT_NO_SILENT_WEIGHT_REDISTRIBUTION` |
| `B` | `TERRAIN_MULTIVARIATE` | `TERRAIN_ONLY_RELEASE_CANDIDATE` | `slope_deg, plan_curvature, profile_curvature, vrm, local_relief_m` | `WEIGHTED_LINEAR_SUM` | `{'slope': 0.55, 'vrm': 0.25, 'curvature': 0.12, 'relief': 0.08}` | `STRICT_NO_SILENT_WEIGHT_REDISTRIBUTION` |
| `C` | `TERRAIN_LAND_COVER_CONTEXT` | `POTENTIAL_RELEASE_AREA_CANDIDATE` | `slope_deg, plan_curvature, profile_curvature, vrm, local_relief_m, worldcover_valid_fraction, worldcover_tree_fraction` | `WEIGHTED_LINEAR_SUM` | `{'slope': 0.45, 'vrm': 0.2, 'curvature': 0.1, 'relief': 0.05, 'forest': 0.2}` | `STRICT_NO_SILENT_WEIGHT_REDISTRIBUTION` |
| `D` | `TERRAIN_CLIMATOLOGICAL_SNOW_CONTEXT` | `POTENTIAL_RELEASE_AREA_CANDIDATE` | `slope_deg, plan_curvature, profile_curvature, vrm, local_relief_m, era5_jfm_swe_mm` | `WEIGHTED_LINEAR_SUM` | `{'slope': 0.45, 'vrm': 0.2, 'curvature': 0.1, 'relief': 0.05, 'snow_climate': 0.2}` | `STRICT_NO_SILENT_WEIGHT_REDISTRIBUTION` |
| `E` | `FULL_ELIGIBLE_PHYSICAL_RESEARCH_SCENARIO` | `POTENTIAL_RELEASE_AREA_CANDIDATE` | `slope_deg, plan_curvature, profile_curvature, vrm, local_relief_m, worldcover_valid_fraction, worldcover_tree_fraction, era5_jfm_swe_mm` | `WEIGHTED_LINEAR_SUM` | `{'slope': 0.4, 'vrm': 0.18, 'curvature': 0.08, 'relief': 0.04, 'forest': 0.15, 'snow_climate': 0.15}` | `STRICT_NO_SILENT_WEIGHT_REDISTRIBUTION` |
