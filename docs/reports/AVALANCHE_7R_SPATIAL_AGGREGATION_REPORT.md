# AFET360 — AVALANCHE-7R 81 İl × 4 Senaryo × 2 Grup ve Üçlü Coğrafi Kapsam Raporu

**Tarih:** 27 Aralık 2026 · **Revizyon:** `av7r.exposure_research.v2`  
**Türkiye Referans Alanı:** `geoBoundaries-TUR-ADM1.geojson` (81 il, `CC-BY-4.0`, toplam = `780.043,4621 km²`, modül referansı `780.043,46 km²`)

## 1. Üçlü Coğrafi Kapsam + Gerçek Senaryo Zarfı Muhasebesi

| Kapsam Katmanı | Gerçek Birleşim ∩ Türkiye (`km²`) | Türkiye Payı (%) | Ayrım Notu |
| --- | ---: | ---: | --- |
| **AV-4R Ulusal Fiziksel Arazi Desteği** | `112.953,98` | **`14,4800%`** | DEM + WorldCover + ERA5-Land tam destek |
| **AV-6R 6 Pilot AOI Birleşimi** | `691,2381` | **`0,0886%`** | Pilot araştırma penceresi ≠ senaryo zarfı |
| **AV-7 OSM Sorgu Bbox Birleşimi** | `1.340,0360` | **`0,1718%`** | Overpass sorgu alanı ≠ doğrulanmış tam envanter |
| **Gerçek Senaryo Zarfı — 28° (İç / Tümü)** | `7,9095` / `12,5294` | `0,001014%` / `0,001606%` | Gerçek dissolve edilmiş AV-6R V2 zarfı |
| **Gerçek Senaryo Zarfı — 24° (İç / Tümü)** | `17,6066` / `25,4764` | `0,002257%` / `0,003266%` | Gerçek dissolve edilmiş AV-6R V2 zarfı |
| **Gerçek Senaryo Zarfı — 20° (İç / Tümü)** | `28,5739` / `39,2412` | `0,003663%` / `0,005031%` | Gerçek dissolve edilmiş AV-6R V2 zarfı |
| **Gerçek Senaryo Zarfı — 18° (İç / Tümü)** | `34,1024` / `45,8189` | `0,004372%` / `0,005874%` | Gerçek dissolve edilmiş AV-6R V2 zarfı |

## 2. 81 İl × 4 Senaryo × 2 Analiz Grubu Özeti

- **Kısmi Pilot Destekli İl Sayısı:** `10 / 81` (`9` il AV-6R senaryo zarfıyla kesişir; `TR-13 Bitlis` yalnızca `0,0013 km²` OSM sorgu bbox temasına sahiptir ve `0,0 km²` senaryo kesişimi verir).
- **Değerlendirilmeyen İl Sayısı (`INSUFFICIENT_TERRAIN_SUPPORT`):** `71 / 81` il — bu illerde tüm maruziyet ve nüfus metrikleri `NULL` bırakılmış ve hiçbir il "güvenli" ilan edilmemiştir (`province_evaluated_as_safe = false`).

| İl Kodu | İl Adı | OSM Sorgu Kapsamı (`km²`) | 24° Tümü Alan (`km²`) | 24° Bina | 24° Nüfus | 18° Tümü Alan (`km²`) | 18° Bina | 18° Nüfus |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `TR-08` | Artvin | `102,3808` | `0,7845` | `0` | `NULL` | `1,7260` | `20` | `NULL` |
| `TR-13` | Bitlis | `0,0013` | `0,0000` | `0` | `NULL` | `0,0000` | `0` | `NULL` |
| `TR-25` | Erzurum | `287,2469` | `5,2419` | `0` | `1.354,95` | `9,5978` | `4` | `1.409,42` |
| `TR-30` | Hakkâri | `184,7363` | `1,7788` | `0` | `NULL` | `2,1937` | `0` | `NULL` |
| `TR-38` | Kayseri | `63,4236` | `1,2084` | `0` | `6,06` | `1,9270` | `0` | `6,06` |
| `TR-51` | Niğde | `133,4131` | `1,4934` | `0` | `NULL` | `2,4851` | `1` | `7,18` |
| `TR-53` | Rize | `132,1642` | `1,2278` | `0` | `38,09` | `3,9318` | `4` | `43,78` |
| `TR-61` | Trabzon | `87,2752` | `0,5057` | `0` | `NULL` | `1,2868` | `0` | `NULL` |
| `TR-65` | Van | `192,3887` | `5,8745` | `3` | `NULL` | `9,9781` | `3` | `10,31` |
| `TR-69` | Bayburt | `157,0059` | `7,3613` | `0` | `18,70` | `12,6925` | `0` | `32,29` |

## 3. Tarihsel AV-2R Olayları Konumsal Belirsizlik Ayrımı (11 Kanonik Olay)

- `INTERSECTS_RESEARCH_GEOMETRY`: `0`
- `NO_INTERSECTION_WITHIN_ASSESSED_SUPPORT`: `0`
- `OUTSIDE_ASSESSED_SUPPORT`: `0`
- `LOCATION_UNCERTAIN`: **`7`** (`SETTLEMENT_CENTROID` — yaklaşık yerleşim merkezi, asla kesin başlangıç noktası kabul edilmez)
- `MISSING_LOCATION`: **`4`** (`ADMIN_PROVINCE_ONLY`, koordinatsız)
- Modern OSM envanteri asla tarihsel yapı stoku olarak sunulmaz (`modern_osm_is_historical_building_stock = false`).
