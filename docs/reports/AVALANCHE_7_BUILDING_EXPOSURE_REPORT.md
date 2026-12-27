# AFET360 — AVALANCHE-7 Bina ve Yapı Maruziyeti Raporu

**Tarih:** 27 Aralık 2026 · **Ürün Modu:** `EXPOSURE_RESEARCH_OVERLAY_ONLY` (`building_damage_prediction_active=false`)

## 1. Edinilen Benzersiz Bina Envanteri (6 Pilot, `1.340,07 km²`)

- **Toplam Benzersiz Bina:** **`4.482`** (`4.475` `BUILDING_FOOTPRINT_POLYGON` + `7` `BUILDING_POINT_NODE` — nokta ve taban alanı ayrıldı)
- **Çift Sayım Koruması:** `4` multipolygon relation üye yolu tekilleştirildi; `0` `building:part` çakışması; `0` bozuk geometri karantinası.
- **Yapı Türü Dağılımı:** `UNKNOWN_TYPE: 4.005`, `RESIDENTIAL: 209`, `PUBLIC: 117`, `EDUCATION: 94`, `COMMERCIAL: 21`, `TOURISM: 19`, `HEALTH: 17`, `AGRICULTURAL: 0`.
- Hiçbir bina için otomatik kişi sayısı, doluluk veya yapısal dayanım uydurulmamıştır (`occupancy_fabricated=false`, `structural_resistance_fabricated=false`).

## 2. Dört Senaryo Boyunca Gerçek Kesişen Benzersiz Bina Sonuçları

| Senaryo | Tam İç PRA — Benzersiz Bina | Tam İç — Kesişen Taban Alanı (`m²`) | Tüm 643 PRA — Benzersiz Bina | Tüm 643 — Kesişen Taban Alanı (`m²`) | Kategoriler (Tüm 643) |
| --- | ---: | ---: | ---: | ---: | --- |
| `ANGLE_28_RESEARCH` | **`0`** | `0,00` | **`0`** | `0,00` | — |
| `ANGLE_24_RESEARCH` | **`3`** | `1.202,15` | **`3`** | `1.202,15` | `RESIDENTIAL: 3` (Van/Bahçesaray) |
| `ANGLE_20_RESEARCH` | **`4`** | `1.272,14` | **`25`** | `2.677,34` | `RESIDENTIAL: 3`, `UNKNOWN_TYPE: 22` |
| `ANGLE_18_RESEARCH` | **`8`** | `1.666,66` | **`32`** | `3.180,56` | `RESIDENTIAL: 3`, `TOURISM: 3`, `PUBLIC: 1`, `UNKNOWN_TYPE: 25` |

- `hakkari_cilo` yüksek dağlık penceresinde OSM'de `0` bina haritalanmıştır; bu değer kırsal/dağlık OSM haritalama tamlığı sınırlaması olarak belgelenmiştir (mutlak yapı yokluğu iddiası değildir).
