# AFET360 — AVALANCHE-9 Ulusal Coğrafi Kapsam Muhasebesi (`AVALANCHE_9_NATIONAL_COVERAGE_REPORT`)

**Tarih:** 27 Aralık 2026 · **Referans Çerçeve:** `geoBoundaries-TUR-ADM1.geojson` (81 il, `CC-BY-4.0`, `780.043,46 km²`)  
**Kural:** Farklı paydalara sahip kapsam yüzdeleri (örn. `%14,48` arazi desteği ile `%0,1718` OSM sorgu kapsamı) kesinlikle aynı ürünün ulusal kapsamı gibi sunulmaz; değerlendirilmemiş iller güvenli ilan edilmez.

## 1. Ayrıştırılmış Ulusal Kapsam Tablosu (81 İl Çerçevesi)

| Kapsam Boyutu | Kapsanan Alan (`km²`) | Türkiye Payı (`%`) | Kapsanan İl / Birim | Eksik / Değerlendirilmemiş Durum |
| --- | --- | --- | --- | --- |
| **Türkiye Hedef Alanı (81 İl)** | `780.043,46` | `100,00%` | `81 / 81` il | Ulusal referans çerçeve |
| **30 m DEM Arazi Verisi Desteği (AV-1R)** | `138.735,43` | `17,79%` | `19 / 118` Copernicus GLO-30 paftası (`32` il kesişimi) | `99` pafta (`641.308,03 km²`, `%82,21`) `DATA_INSUFFICIENT_UNASSESSED` |
| **ESA WorldCover 2021 10 m Desteği** | `147.227,09` | `18,87%` | `8` yerel pafta (`3` yeni + `5` yeniden kullanım) | `N37E035` ve `N38E041` paftalarında yerel 10 m WorldCover eksik |
| **PRA Tam Fiziksel Girdi Desteği (AV-4R)** | `112.953,98` | `14,48%` | Kesin piksel–81 il kesişimi (DEM + WorldCover 10 m + ERA5-Land) | **`667.089,48 km²` (`%85,52`) `UNASSESSED`** |
| **Pilot AOI Alanı (6 Dağlık Pilot — AV-6R V2)** | `691,24` | `0,0886%` | `6` pilot (`9` il taşmalı kesişim; `643` PRA: `535` iç, `108` AOI-sınır) | `72` ilde pilot runout yok |
| **Gerçek Runout Senaryo Alanı (`28°→18°`, tüm 643 PRA)** | `12,53 → 45,82` | `0,0016% → 0,0059%` | `ANGLE_28`: `12,53`, `ANGLE_24`: `25,48`, `ANGLE_20`: `39,24`, `ANGLE_18`: `45,82 km²` (`unary_union`) | `DYNAMIC_SOLVER_NOT_RUN`; resmî tehlike zonu değil |
| **OSM Sorgu Alanı (AV-7R V2)** | `1.340,04` | `0,1718%` | `6` pilot Overpass penceresi (`10` il kısmi pilot destekli) | **`71 / 81` il `INSUFFICIENT_TERRAIN_SUPPORT`** |
| **Altyapı / OSM Tamlık Durumu** | `1.340,04` | `0,1718%` | `4.482` bina, `274` yerleşim, `4.048` yol (`1.495,99 km`), `304` altyapı | Kırsal tamlık bilinmiyor (`hakkari_cilo = 0` bina -> `QUERY_SUCCESS_NO_MAPPED_ASSETS`) |
| **WorldPop 2020 100 m Geçerli Veri Alanı** | Pilot kesişimi | Kısmi (`PARTIAL_RASTER_SUPPORT`) | Constrained BSGM (`-99999` yapısız alan NoData); `18,52 → 1.509,04` yerleşik nüfus | `NO_RASTER_SUPPORT` durumunda `NULL`; anlık doluluk değildir |
| **Saatlik Meteorolojik Seri Kapsamı (AV-5R)** | `6 / 26` bağlı ERA5 hücresi | `0,1°` pilot odak | `18` pilot-epizot (`4.320` saat), `379 / 643` PRA'da doğrudan seri | `75 / 81` il `NO_HOURLY_REANALYSIS_ACQUIRED_UNASSESSED`; `0` yüksek irtifa MGM |
| **Değerlendirilmemiş Ulusal Alan** | `667.089,48` | `85,52%` | Ulusal fiziksel PRA değerlendirmesi dışı | **Kesinlikle güvenli ilan edilmez** |
