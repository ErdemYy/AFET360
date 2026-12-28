# AFET360 — TSUNAMI-1R Coğrafi Geometri ve Çoklu-UTM Tampon QA Raporu (`TSUNAMI_1R_COASTAL_GEOMETRY_QA_REPORT.md`)

**Tarih:** 28 Aralık 2026 · **Faz:** `TSUNAMI-1R` (PR #56) · **Sözleşme:** `ts1r.province_coastline_summary.v2`

## 1. Baz Kıyı Sonucu ve Ölçek Bağımlılığı

- **Doğrulanmış kıyı ili sayısı:** **`28 / 81`** (`GEOMETRICALLY_RECONCILED_EXACT_MATCH`)
- **İç kesim ili sayısı:** **`53 / 81`** (`NO_DIRECT_MARINE_COASTLINE_UNASSESSED_FOR_MARINE_EXPOSURE`)
- **Tekilleştirilmiş WGS84 geodezik kıyı uzunluğu (baz `0,03°` tolerans):** **`8.933,968 km`** (geoBoundaries ADM1 TUR + Natural Earth 1:10M ölçeğine bağımlı araştırma ürünü).
- **8 Sınıflı Sınır Ayrımı:** `TRUE_MARINE_COASTLINE`, `STRAIT_COASTLINE`, `ISLAND_COASTLINE`, `PROVINCIAL_INTERNAL_BOUNDARY`, `INTERNATIONAL_LAND_BORDER`, `LAKE_OR_INLAND_WATER_BOUNDARY`, `RIVER_BOUNDARY` ve `AMBIGUOUS_COASTAL_SEGMENT` ayrı korunur.

## 2. Natural Earth Kıyı Toleransı Duyarlılık Analizi

| Tolerans (derece) | Yaklaşık Mesafe (39°N, km) | Kıyı İli Sayısı | Tekilleştirilmiş Kıyı Uzunluğu (km) | Belirsiz Kıyı Segmenti Toplamı (km) |
| ---: | ---: | ---: | ---: | ---: |
| `0,01°` | ~1,11 km | **28** | 7.896,259 | 854,284 |
| `0,02°` | ~2,22 km | **28** | 8.750,543 | 278,043 |
| **`0,03°` (Baz)** | **~3,33 km** | **28** | **8.933,968** | **213,011** |
| `0,05°` | ~5,55 km | **28** | 9.091,817 | 214,706 |

**Bulgu:** `0,01°`–`0,05°` aralığının tamamında 28 kıyı ili kümesi **%100 kararlıdır**; buna karşın toplam kıyı uzunluğu ölçek/tolerans duyarlıdır (`7.896,26`–`9.091,82 km`). Bu nedenle tek bir ölçekten bağımsız resmî kıyı uzunluğu iddia edilmez.

## 3. Çoklu-UTM Metrik Kara ve Deniz Tarafı Araştırma Tamponları

TSUNAMI-1'deki yaklaşık derece tamponu (`dist_km / 111.0`) kaldırılmıştır. Türkiye'yi tek bir UTM zonuna zorlamadan 4 doğal UTM şeridi (`EPSG:32635`, `EPSG:32636`, `EPSG:32637`, `EPSG:32638`) üzerinde metre tabanlı tamponlama yapılıp WGS84 elipsoidi (`pyproj.Geod`) ile kesin geodezik alanlar hesaplanmış ve **kara tarafı** ile **deniz tarafı** ayrılmıştır:

| Tampon Mesafesi | Toplam Geodezik Alan (km²) | Kara Tarafı Alanı (km²) | Deniz Tarafı Alanı (km²) | Yöntem | Resmî Taşkın / Tahliye Bölgesi mi? |
| ---: | ---: | ---: | ---: | --- | --- |
| **1 km** | 12.844,02 | **5.091,26** | **7.753,99** | `MULTI_UTM_ZONE_METRIC_BUFFER_EPSG_32635_32638_WGS84_GEOD_AREA` | **HAYIR (`false`)** |
| **5 km** | 57.745,14 | **24.511,83** | **33.233,32** | `MULTI_UTM_ZONE_METRIC_BUFFER_EPSG_32635_32638_WGS84_GEOD_AREA` | **HAYIR (`false`)** |
| **10 km** | 105.280,96 | **44.960,21** | **60.320,76** | `MULTI_UTM_ZONE_METRIC_BUFFER_EPSG_32635_32638_WGS84_GEOD_AREA` | **HAYIR (`false`)** |
