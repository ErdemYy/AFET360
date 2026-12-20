# DROUGHT-1R — Grid, Kapsama ve Crosswalk Alan Korunumu QA Raporu

- **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
- **Branch / PR:** `antigravity/drought-dr1-national-data-infrastructure` (PR #32)
- **Referans Grid Fingerprint:** `e5a640e5e1ae77e385e4ea8736c7feb2a21c16dfbbd12401cd63638f612b0bda`

## 1. Grid Fingerprint ve Kanonik Mekânsal Kimlik

`apps/api/afet360_api/drought/national_data.py` içinde:
- `compute_grid_fingerprint(lats, lons)` deterministik koordinat dizisi özeti üretir; BBOX veya ters enlem sırasından kaynaklanan sessiz eşleşme hatalarını önler.
- `canonical_era5_land_cell_id(lat, lon)` (`era5l_lat+XXXX_lon+XXXX`) mevcut `era5l_rXXX_cYYY` kimliklerini bozmadan BBOX sırasından bağımsız kanonik hücre kimliği sağlar.

## 2. Geometrik Kapsam ile Gerçek Veri Kapsamının Ayrılması (`summarize_grid_coverage_areas`)

81 il sınırı (`geoBoundaries-TUR-ADM1.geojson`) üzerinde Türkiye toplam jeodezik alanı **`780.043,4620 km²`** olarak ölçülmüştür.

| Kapsama Metriği | Alan (`km²`) | Oran | Açıklama |
| --- | ---: | ---: | --- |
| Türkiye Toplam Alanı | `780.043,4620` | `100.0000%` | 81 il geometrisi toplamı |
| Geometrik Grid Kapsamı | `780.043,4503` | `100.0000%` | 8.613 kesişen hücre (veri varlığı garantisi değildir) |
| Statik Geçerli Kara Kapsamı | `771.766,6081` | `98.9389%` | 8.258 `land_valid` hücre |
| Değişken Geçerli Kapsam (`tp` & `t2m`) | `771.766,6081` | `98.9389%` | 444 ay boyunca kesintisiz geçerli kara |
| Dönem Geçerli Kapsam (1989–2025) | `771.766,6081` | `98.9389%` | Warm-up + Reference + Evaluation |
| Maskeli Kıyı/Deniz Sınırı Alanı | `8.276,8422` | `1.0611%` | 355 hariç tutulan hücre (kıyı + iç su maskesi) |
| Eksik/Geçersiz İç Kara Alanı | `3.788,3786` | `0.4857%` | 71 `MISSING_LAND_DATA` iç hücre (Van Gölü vb.) |
| Kapsanmayan Artık Alan (`uncovered`) | `0,0117` | `~0.0000%` | Sayısal sınır artığı |

## 3. Crosswalk Örtüşme Denetimi ve Çifte Sayım Koruması

`compute_area_conserving_crosswalk()` içinde `min(target_area, covered_area)` benzeri clamp öncesi gerçek örtüşme ölçülür:
- `sum_overlap_area_km2`
- `union_overlap_area_km2`
- `duplicate_overlap_excess_km2`
- `gap_area_km2`
- `conservation_residual_km2`

`duplicate_overlap_excess_km2 > numerical_tolerance_km2` olduğunda sonuç sessizce düzeltilmez; `QUARANTINED_OVERLAP_EXCESS` ile işaretlenir veya `strict_reject_overlap_excess=True` modunda reddedilir.

## 4. Katman ve Ürün Sınırları

- **115 HydroBASINS EU L6** araştırma alt havzası, **25 resmi SYGM havzasından** ayrı tutulmaktadır; resmi havza poligonları açık erişimli olmadığı için sahte geometri üretilmemiştir.
- **CORINE 2018:** `FEASIBILITY_ONLY_NOT_ACQUIRED` statüsünde korunmuştur; büyük raster indirmesi yapılmamıştır.
