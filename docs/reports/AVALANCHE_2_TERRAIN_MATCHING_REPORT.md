# AFET360 — AVALANCHE-2 Arazi Eşleştirme Raporu (`AVALANCHE_2_TERRAIN_MATCHING_REPORT`)

**Tarih:** 26 Aralık 2026 · **Faz:** `AVALANCHE-2` · **Yeniden Kullanılan Arazi Sürümü:** `av1r.terrain_engine.horn1981_zt1987_riley1999.v2`

---

## 1. Salt Okunur AV-1R DEM & WorldCover Eşleştirme Özeti (`11` Olay)

| Eşleştirme Durumu | Olay Sayısı | Açıklama |
| --- | --- | --- |
| `MATCHED_RELEASE_TERRAIN_VERIFIED` | **`0`** | Doğrulanmış başlangıç noktası/poligonu (`POINT_RELEASE` / `RELEASE_POLYGON`) bulunan olay yok |
| `MATCHED_SITE_CONTEXT_ONLY_NOT_RELEASE` | **`7`** | Üzengili (`3` olay) ve Yaylaönü (`4` olay) — `N40E040` paftasına yerleşim/etki bağlamı için eşleştirildi; **`release_slope_deg = NULL`** |
| `NO_VERIFIED_COORDINATES_NOT_MATCHED` | **`4`** | Zigana, Demirkazık, Kastamonu (2) — koordinatsız il/geçit kaydı; envanterden çıkarılmadı |
| `OUTSIDE_AVAILABLE_TERRAIN_COVERAGE` | `0` (koordinatlı olup DEM dışı) | Koordinatsız 4 olayın 3'ü (Niğde, Kastamonu) 19 DEM paftası dışındadır ve envanterde korunmuştur |

## 2. Gerçek AV-1R Raster Örnekleme Sonuçları (Yerleşim / Etki Bağlamı)

| Konum (`SETTLEMENT_CENTROID`) | AV-1R DEM Paftası | DEM Yükseltisi (`m`) | Yerel Eğim (`°`, bağlam) | `release_slope_deg` | WorldCover 2021 10 m |
| --- | --- | --- | --- | --- | --- |
| Üzengili (`40.4917°N, 40.3833°E`, 3 olay) | `N40E040` | `2.028,47 m` (yayın: `~1.950 m`) | `10,964°` (yayın run-out: `7°–10°`) | **`NULL`** | `Grassland (30)` |
| Yaylaönü (`40.5875°N, 40.3000°E`, 4 olay) | `N40E040` | `1.798,50 m` (yayın: `1.700–1.900 m`) | `21,900°` | **`NULL`** | `Grassland (30)` |

- **Release vs Impact Kuralı:** `SETTLEMENT_CENTROID` veya `POINT_IMPACT` koordinatlarından başlangıç eğimi (`release_slope_deg`) üretilmesi hem Pydantic sözleşmesinde hem PostgreSQL `chk_av2_tm_release_guard` kısıtında engellenmiştir.
