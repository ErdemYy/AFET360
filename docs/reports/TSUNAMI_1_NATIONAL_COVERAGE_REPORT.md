# AFET360 — TSUNAMI-1 Ulusal Kapsama Muhasebesi Raporu (`TSUNAMI_1_NATIONAL_COVERAGE_REPORT.md`)

**Kapsam:** `81` il + `7` kıyı/kaynak sistemi = **`88`** coğrafi birim × **`9`** kapsama metriği (her metrik gerçek `numerator` ve `denominator` ile `ts1_national_coverage.json` ve `tsunami.tsunami_national_coverage_matrix` içinde saklanır).  
**Değişmez İlkeler:** `missing_data_classified_as_zero_hazard = false` · `pilot_generalized_to_national = false`.

## 1. 81 İl Toplam Ulusal Kapsama Özeti

| # | Kapsama Metriği | Gerçek Pay | Gerçek Payda | Oran |
| --- | --- | --- | --- | --- |
| 1 | `national_architectural_coverage` | `780.043,46 km²` (81 il) | `780.043,46 km²` | `%100,00` |
| 2 | `verified_coastline_coverage` | `8.933,968 km` (28 kıyı ili) | `8.933,968 km` | `%100,00` (1:10M ölçek) |
| 3 | `actual_gebco_bathymetry_coverage` (20°E–43°E zarfı) | `734.975,74 km²` | `780.043,46 km²` | `%94,22` |
| 4 | `actual_emodnet_coverage` (4 kıyı havzası zarfı) | `216.870,33 km²` | `780.043,46 km²` | `%27,80` |
| 5 | `coastal_dem_coverage` (34/51 GLO-30 DSM paftası) | `151.912,94 km²` | `780.043,46 km²` | `%19,47` (kıyı paftalarının `%66,7`'si) |
| 6 | `valid_common_support_coverage` (GEBCO ∩ EMODnet deniz) | `241.611,00 km²` (4 havza deniz) | 4 EMODnet deniz havzası | Bölge bazlı (`ts1_bathymetry_comparison.json`) |
| 7 | `high_resolution_nearshore_coverage` (LiDAR / <10m multibeam) | `0,00 km²` | `780.043,46 km²` | **`%0,00`** |
| 8 | `vertical_datum_verified_coverage` (doğrulanmış dönüşüm) | `0,00 km²` | `780.043,46 km²` | **`%0,00`** |
| 9 | `scientific_simulation_readiness` | `0,00 km²` | `780.043,46 km²` | **`%0,00`** |

Eksik DEM paftaları veya yüksek çözünürlüklü veri bulunmayan kıyılar kesinlikle sıfır tehlike olarak sınıflandırılmamıştır.
