# AFET360 — AVALANCHE-6R Mekânsal Agregasyon, 81 İl Kesişimi ve AV-5R Crosswalk Uzlaştırma Raporu

**Tarih:** 27 Aralık 2026 · **Yöntem:** `av6r.runout_modeling.v2`

## 1. Geodezik Alan Güvenliği ve Ulusal `unary_union`

`compute_geodesic_area_m2` fonksiyonu dış halka ve iç delik yönelimlerinden bağımsız olarak delikleri kesin biçimde çıkarır, `MultiPolygon` bileşenlerini ayrı toplar ve sıfır alanlı temasları `0,0 m²` olarak reddeder (`test_av6r_geodesic_area_holes_multipolygon_winding_and_zero_touches` PASS).

| Senaryo | Tam İç Ham Toplam (`km²`) | Tam İç Ulusal Birleşim (`km²`) | Tüm 643 Ham Toplam (`km²`) | Tüm 643 Ulusal Birleşim (`km²`) | Önlenen Çift Sayım (`km²`) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `ANGLE_28_RESEARCH` | `7,9719` | **`7,9095`** | `12,6134` | **`12,5294`** | `0,0839` |
| `ANGLE_24_RESEARCH` | `19,5239` | **`17,6066`** | `27,6028` | **`25,4764`** | `2,1264` |
| `ANGLE_20_RESEARCH` | `36,5402` | **`28,5739`** | `49,4182` | **`39,2412`** | `10,1770` |
| `ANGLE_18_RESEARCH` | `47,7241` | **`34,1024`** | `62,9965` | **`45,8189`** | `17,1776` |

## 2. Gerçek 81 İl Geometri Kesişimi ve Sınır Taşmaları

AV-6 (`v1`) il özetlerinde yalnızca pilotun atanmış il koduna (`6` il) bakılmıştı. AV-6R'de ulusal birleşim geometrileri gerçek 81 `geoBoundaries-TUR-ADM1` il sınırı ile kesiştirilmiş (`0` sıfır alanlı temas) ve **9 ilde gerçek kesişim** (6 atanmış pilot ili + **3 komşu il taşması**) tespit edilmiştir:

| Taşan Komşu İl | Atanmış Pilot? | `28°` Tüm (`km²`) | `24°` Tüm (`km²`) | `20°` Tüm (`km²`) | `18°` Tüm (`km²`) | `18°` Tam İç (`km²`) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `TR-08` Artvin | Hayır (`rize_kackar` taşması) | `0,4944` | `0,7845` | `1,5696` | **`1,7260`** | `0,7261` |
| `TR-38` Kayseri | Hayır (`toroslar_aladaglar` taşması) | `0,8562` | `1,2084` | `1,6827` | **`1,9270`** | `1,3872` |
| `TR-61` Trabzon | Hayır (`bayburt_uzengili` taşması) | `0,2814` | `0,5057` | `0,9594` | **`1,2868`** | `0,3788` |

Kalan `72 / 81` il `DATA_INSUFFICIENT_UNASSESSED` durumundadır.

## 3. AV-5R Crosswalk Alan ve Hücre Kapsamı Uzlaştırması

| Metrik | Değer | Kök Neden / Açıklama |
| --- | ---: | --- |
| Kesin WGS84 Geodezik Ham PRA Toplamı (`643` PRA) | **`233,3564 km²`** | `pyproj.Geod(ellps="WGS84")` |
| Kesin WGS84 Geodezik `unary_union` PRA Alanı | **`233,3564 km²`** | PRA poligonları ayrık (`overlap = 0,0000 km²`) |
| AV-5R Raporlanan Toplam / Kapsanan PRA Alanı | `232,8547` / `232,8546 km²` | Yerel düzlemsel/kosinüs-enlem yaklaşımı (`-0,5018 km²` / `-%0,215`) |
| AV-5R Raporlanan Eksik Destek (`20,47 m²`) | `20,47 m²` | Native `0,1°` hücre kenarı kayan nokta yuvarlaması (eksik grid değil) |
| Geometrik Crosswalk Native `0,1°` Hücre Sayısı | **`26`** | 643 PRA ile kesişen tüm ERA5-Land hücreleri |
| Saatlik Seri Çıkarılmış Hücre Sayısı | **`6`** | Pilot başına 1 temsilci hücre (`379` PRA, `123,9859 km²`) |
| Geometrik Bağlı / Saatlik Serisi Çıkarılmamış Hücre | **`20`** | `108,8688 km²` PRA alanı (`cells_with_series_equals_all_26 = false`) |
