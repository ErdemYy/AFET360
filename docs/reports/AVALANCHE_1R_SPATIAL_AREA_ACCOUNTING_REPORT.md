# AFET360 — AVALANCHE-1R Mekânsal Alan Muhasebesi Raporu (`AVALANCHE_1R_SPATIAL_AREA_ACCOUNTING_REPORT`)

**Tarih:** 26 Aralık 2026 · **Faz:** `AVALANCHE-1R` · **Referans Sınır:** `geoBoundaries-TUR-ADM1` (81 il, WGS84 geodezik alan `780.043,4620 km²`)

---

## 1. Dört Temel Alan Katmanının Ayrıştırılması

AV-1R'de il ve ulusal düzeyde dört farklı mekânsal destek kavramı kesin olarak ayrılmış ve `min(total_km2, ...)` kırpması ile hatalı alan muhasebesinin gizlenmesi tamamen kaldırılmıştır:

| Ulusal Alan Metriği | Değer (`km²`) | Açıklama ve Yöntem |
| --- | --- | --- |
| `total_turkey_area_km2` (`target_area`) | `780.043,4620` | 81 il poligonunun WGS84 elipsoid üzerinde geodezik toplam alanı |
| `dem_covered_area_km2` | `138.738,7536` | 19 mevcut DEM paftası ayak izinin 81 il poligonlarıyla **kesin WGS84 geodezik kesişimi** |
| `valid_dem_area_km2` (`assessed_area`) | `138.738,7536` | Geçerli yükseklik pikseli desteği (`19/19` paftada nodata = `0`, dolayısıyla `= dem_covered_area_km2`) |
| `valid_derivative_area_km2` | `138.590,6906` | `3×3` tam komşuluğa sahip iç geçerli türetim desteği (1 px kenar hariç tutma nedeniyle `148,0630 km²` daha düşük) |
| `raster_pixel_valid_dem_area_km2` | `138.735,4588` | `geometry_mask(..., all_touched=False)` piksel-merkez rasterizasyon yaklaşımı (**exact conservative intersection DEĞİLDİR**) |
| `raster_vs_geodesic_diff_km2` | `-3,2948` (`-0,0024%`) | Piksel-merkez yaklaşımı ile kesin geodezik kesişim arasındaki şeffaf fark |
| `unassessed_area_km2` | `641.304,7084` | `target_area - assessed_area` (değerlendirilmemiş 99 eksik pafta alanı) |

## 2. Doğrulanan Eşitlik ve Eşitsizlikler (81 İl + Ulusal)

Aşağıdaki 4 değişmez koşul 81 ilin tamamında ve ulusal toplamda programatik olarak doğrulanmıştır (`spatial_invariants_all_verified = true`, `0` ihlal):

1. `valid_derivative_area <= valid_dem_area`: `138.590,6906 <= 138.738,7536` (`PASS`)
2. `valid_dem_area <= dem_covered_area`: `138.738,7536 <= 138.738,7536` (`PASS`)
3. `candidate_area (28°–55°) <= valid_derivative_area`: `22.388,7357 <= 138.590,6906` (`PASS`)
4. `assessed_area + unassessed_area = target_area`: `138.738,7536 + 641.304,7084 = 780.043,4620` (`PASS`)

## 3. Aday Arazi (`28°–55°`, `TERRAIN_RESEARCH_CANDIDATE_ONLY`) Üç Ayrı Payda Sunumu

| Payda Tanımı | Payda Alanı (`km²`) | Aday Alan (`28°–55°`, `km²`) | Aday Yüzdesi |
| --- | --- | --- | --- |
| Toplam Türkiye Alanı | `780.043,4620` | `22.388,7357` | **`2,8702%`** |
| Geçerli DEM Alanı | `138.738,7536` | `22.388,7357` | **`16,1373%`** |
| Geçerli Türetim Alanı | `138.590,6906` | `22.388,7357` | **`16,1546%`** |

Duyarlılık bantları: `25°–60°` = `30.735,6171 km²`, `30°–50°` = `17.238,9218 km²`.

## 4. Seçili İllerde Geodezik vs Piksel-Merkez Alan Karşılaştırması

| İl | `valid_dem` (Geodezik, `km²`) | `valid_derivative` (`km²`) | `raster - geodesic` Farkı (`km²`) | Aday `28°–55°` (`km²`) |
| --- | --- | --- | --- | --- |
| Van (`tr_van`) | `14.009,8353` | `13.992,0086` | `-5,8947` | `1.424,2307` |
| Erzurum (`tr_erzurum`) | `21.247,8029` | `21.223,9299` | `-1,6789` | `2.605,3152` |
| Muğla (`tr_mugla`) | `12.564,8734` | `12.552,9019` | `-0,0325` | `1.641,7845` |
| Bitlis (`tr_bitlis`) | `8.317,5588` | `8.312,4266` | `-0,2289` | `1.264,7679` |
| Hakkâri (`tr_hakkari`) | `7.043,0130` | `7.040,1324` | `-0,0916` | `2.963,0927` |
| Rize (`tr_rize`) | `3.837,0993` | `3.829,9248` | `+0,0320` | `1.938,1300` |
| Bayburt (`tr_bayburt`) | `2.651,4534` | `2.650,3017` | `+0,5675` | `269,1013` |

## 5. Dağlık Araştırma Grupları Etiketlemesi

Mevcut 4 dağlık araştırma grubu (Doğu Anadolu, Doğu Karadeniz/Kaçkarlar, Toroslar, Diğer Dağlık Kütleler) fiziksel dağ kuşağı poligonları değil, **il idari sınırlarının toplamına dayalı araştırma gruplarıdır**. AV-1R'de tamamı `domain_geometry_type = ADMINISTRATIVE_MOUNTAIN_RESEARCH_GROUP`, `is_physical_mountain_polygon = false` ve `research_priority_is_risk_or_susceptibility = false` olarak etiketlenmiştir.
