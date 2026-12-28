# AFET360 — TSUNAMI-1 Kıyı İli Geometrik Doğrulama Raporu (`TSUNAMI_1_COASTAL_PROVINCE_VALIDATION_REPORT.md`)

**Ön Liste (TSUNAMI-0R):** `PROVISIONAL_COASTAL_PROVINCE_CLASSIFICATION` (`28` il)  
**Geometrik Doğrulama (TSUNAMI-1):** `geoBoundaries ADM1 TUR` (81 il) ∩ `Natural Earth 10m Physical Coastline` (`tolerance = 0,03°`, eşik `>= 1,0 km` gerçek deniz kıyısı).

## 1. Uzlaştırma Sonucu

- **Uzlaştırma Statüsü:** **`GEOMETRICALLY_RECONCILED_EXACT_MATCH`**
- **Ön Liste Sayısı:** `28`
- **Gerçek Geometrik Kıyı İli Sayısı:** **`28`**
- **Gerçek Geometrik İç İl Sayısı:** **`53`** (sıfır risk veya güvenli ilan edilmez: `NO_DIRECT_MARINE_COASTLINE_UNASSESSED_FOR_MARINE_EXPOSURE`)
- **Yalnız Ön Listede Bulunanlar:** `0` (`[]`)
- **Yalnız Geometrik Kesişimde Bulunanlar:** `0` (`[]`)
- **Gizlenen Uyuşmazlık:** `0` (`discrepancies_hidden = false`)

## 2. Doğrulanan 28 Kıyı İli

`TR-01` (Adana), `TR-07` (Antalya), `TR-08` (Artvin), `TR-09` (Aydın), `TR-10` (Balıkesir), `TR-16` (Bursa), `TR-17` (Çanakkale), `TR-22` (Edirne), `TR-28` (Giresun), `TR-31` (Hatay), `TR-33` (Mersin), `TR-34` (İstanbul), `TR-35` (İzmir), `TR-37` (Kastamonu), `TR-39` (Kırklareli), `TR-41` (Kocaeli), `TR-48` (Muğla), `TR-52` (Ordu), `TR-53` (Rize), `TR-54` (Sakarya), `TR-55` (Samsun), `TR-57` (Sinop), `TR-59` (Tekirdağ), `TR-61` (Trabzon), `TR-67` (Zonguldak), `TR-74` (Bartın), `TR-77` (Yalova), `TR-81` (Düzce).

Tam 81 ilin 8 sınıflı sınır dökümü `ts1_province_coastline_summary.json` ve PostGIS `tsunami.tsunami_province_coastline_links` tablosundadır.
