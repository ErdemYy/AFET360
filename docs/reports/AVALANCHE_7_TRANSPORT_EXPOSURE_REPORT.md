# AFET360 — AVALANCHE-7 Karayolu ve Ulaşım Altyapısı Maruziyeti Raporu

**Tarih:** 27 Aralık 2026 · **Ürün Modu:** `EXPOSURE_RESEARCH_OVERLAY_ONLY` (`road_intersection_equals_road_closure=false`)

## 1. Edinilen Ulaşım Envanteri (6 Pilot)

- **Benzersiz Ulaşım Öğesi:** **`4.048`** · **Toplam Envanter Uzunluğu:** **`1.495,992 km`**
- **Kategori Dağılımı:** `VILLAGE_ROAD: 3.396`, `REGIONAL_ROAD: 416`, `MAJOR_HIGHWAY: 113`, `BRIDGE: 74`, `MOUNTAIN_PASS: 35`, `TUNNEL (yeraltı): 13`, `RAILWAY: 1`.
- Overpass sorgu bbox'ında bulunma çığ maruziyeti sayılmamıştır; yalnızca gerçek AV-6R V2 senaryo poligonuyla kesişen metrik WGS84 geodezik uzunluk (`compute_geodesic_length_m`) hesaplanmıştır.

## 2. Dört Senaryo Boyunca Gerçek Kesişen Yol Uzunluğu (Yüzey vs Yeraltı Tünel)

| Senaryo | Tam İç — Benzersiz Yol | Tam İç — Yüzey Uzunluğu (`m`) | Tüm 643 — Benzersiz Yol | Tüm 643 — Yüzey Uzunluğu (`m`) | Yeraltı Tünel (`m`) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `ANGLE_28_RESEARCH` | `60` | `6.466,88` (`6,47 km`) | `68` | `7.579,66` (`7,58 km`) | `0,00` |
| `ANGLE_24_RESEARCH` | `105` | `19.149,82` (`19,15 km`) | `119` | `22.627,93` (`22,63 km`) | `0,00` |
| `ANGLE_20_RESEARCH` | `165` | `35.330,77` (`35,33 km`) | `203` | `42.494,30` (`42,49 km`) | `0,00` |
| `ANGLE_18_RESEARCH` | `196` | `45.345,62` (`45,35 km`) | `238` | `55.684,75` (`55,68 km`) | `0,00` |

- `24°` senaryosunda en yüksek karayolu kesişimi `bayburt_uzengili` (`10.962,71 m`, bunun `230,58 m`'si Trabzon iline taşmaktadır) ve `van_bahcesaray` (`6.077,57 m`) pilotlarında ölçülmüştür.
- Yol kesişimi gerçek yol kapanması anlamına gelmez; tüneller yüzey yollarından kesin olarak ayrılmıştır (`0,00 m` yeraltı tünel kesişimi).
