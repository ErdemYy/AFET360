# AFET360 — AVALANCHE-4R İl Bazlı Gerçek Mekânsal Alan Muhasebesi Raporu

**Tarih:** 27 Aralık 2026 · **Revizyon:** `av4r.v2r` (`av4r.pra_susceptibility.v2`) · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Yöntem Değişikliği: Orantılı Pafta Dağıtımından Kesin Piksel–İl Kesişimine

AV-4 aşamasında kullanılan pafta-düzeyi orantılı alan dağıtımı (`APPROXIMATE_TILE_RATIO_ESTIMATE`), dağlık ve ovalık kesimleri aynı pafta içinde eşit oranla illere dağıtıyordu. AV-4R aşamasında bu yaklaşım kaldırılarak **`EXACT_PIXEL_PROVINCE_INTERSECTION`** yöntemine geçilmiştir:

- Doğrulanmış 81 il sınırı (`geoBoundaries-TUR-ADM1.geojson`) her DEM şeridi üzerine doğrudan rasterize edildi (`1..81`, Türkiye dışı `0`).
- Her DEM satırı için enleme bağlı kesin WGS84 piksel alanı (`111.319,49 * cos(lat) * |dx| * dy`) kullanıldı.
- Türkiye sınırı dışındaki (`prov_id == 0`) **`45.038,189 km²`** deniz ve komşu ülke DEM alanı ulusal sonuçlardan tamamen çıkarıldı.

## 2. Ulusal Türkiye Alan Muhasebesi ve Korunum Kontrolleri

| Bileşen | Alan (km²) | Türkiye Toplamına Oranı (%) |
| --- | ---: | ---: |
| Türkiye Toplam Hedef Alanı (81 İl) | 780.043,462 | 100,00 |
| Geçerli DEM Alanı (Türkiye İçi) | 138.708,570 | 17,78 |
| Geçerli Türetim Alanı (Eğim/Eğrilik/VRM/Rölyef) | 133.882,849 | 17,16 |
| Fiziksel Eğim Uygun Alan (Standard 28°–55°) | 22.371,531 | 2,87 |
| WorldCover Destekli Alan | 114.614,312 | 14,69 |
| Kar Klimatolojisi Destekli Alan | 132.222,519 | 16,95 |
| Tam Fiziksel Girdi Destekli Alan (Senaryo E) | **112.953,982** | **14,48** |
| **PRA Aday Alanı (Senaryo E, Fiziksel Eğim Kapılı)** | **18.760,008** | **2,41** |
| Eğim Kapısı ile Bastırılan Alan (Senaryo E) | 52.398,354 | 6,72 |
| Değerlendirilmemiş Alan (`UNASSESSED`) | **667.089,480** | **85,52** |
| Dışlanan Türkiye Dışı Pafta Alanı | 45.038,189 | *(Ulusal toplam dışı)* |

**Korunum Kontrolleri (Tümü `PASS`):**
- `province_sum_equals_national_target = true`
- `full_plus_unassessed_equals_target = true`
- `pra_le_physical_slope_eligible = true` (`18.760,008 <= 22.371,531`)
- `pra_le_full_input_support = true` (`18.760,008 <= 112.953,982`)

## 3. En Yüksek PRA Aday Alanına Sahip İlk 10 İl (Kesin Piksel Kesişimi)

| İl Kodu | İl Adı | Hedef Alan (km²) | Geçerli DEM (km²) | Tam Destek (km²) | Fiziksel Eğim Uygun (km²) | PRA Adayı (km²) | Bastırılan (km²) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `TR-08` | Artvin | 7.368,655 | 5.001,039 | 4.951,103 | 3.051,233 | 3.036,542 | 788,319 |
| `TR-30` | Hakkâri | 7.060,124 | 7.043,490 | 7.037,638 | 2.963,351 | 2.962,349 | 2.873,992 |
| `TR-25` | Erzurum | 24.972,704 | 21.235,584 | 21.179,201 | 2.603,775 | 2.601,312 | 16.172,157 |
| `TR-53` | Rize | 3.837,099 | 3.834,392 | 3.686,021 | 1.936,764 | 1.913,391 | 762,015 |
| `TR-65` | Van | 20.723,759 | 14.002,311 | 11.932,788 | 1.424,137 | 1.421,988 | 9.038,108 |
| `TR-48` | Muğla | 12.564,873 | 12.564,873 | 11.275,249 | 1.639,970 | 1.392,476 | 321,365 |
| `TR-13` | Bitlis | 8.352,208 | 8.315,979 | 5.089,164 | 1.265,474 | 855,101 | 3.372,738 |
| `TR-61` | Trabzon | 4.672,309 | 1.660,915 | 1.640,212 | 658,452 | 656,171 | 482,426 |
| `TR-12` | Bingöl | 8.258,076 | 5.008,773 | 4.573,752 | 676,647 | 591,281 | 3.114,219 |
| `TR-73` | Şırnak | 7.232,985 | 1.545,915 | 1.543,600 | 582,850 | 582,451 | 655,644 |

- DEM kapsamlı il sayısı: `32 / 81` · Tam fiziksel destekli il sayısı: `25 / 81` · Tamamen `UNASSESSED` il sayısı: `49 / 81`.
