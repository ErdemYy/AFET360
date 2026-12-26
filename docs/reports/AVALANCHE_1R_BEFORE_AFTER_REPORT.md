# AFET360 — AVALANCHE-1R Önce / Sonra Karşılaştırma Raporu (`AVALANCHE_1R_BEFORE_AFTER_REPORT`)

**Tarih:** 26 Aralık 2026 · **Taban (Önce):** AV-1 `d9187dee96059f3e527059576477e343933d40c8` · **Revizyon (Sonra):** AV-1R

---

## 1. Temel Bilimsel ve Teknik Metrikler (Önce vs Sonra)

| Metrik / Özellik | AV-1 (Önce) | AV-1R (Sonra) | Değişim / Düzeltme |
| --- | --- | --- | --- |
| Yöntem sürümü | `av1...v1` | `av1r...v2` | Düz yüzey eğrilik `NaN`, maske eşitliği, tam kantil |
| `evaluated_tile_count` | `19` | `19` | Mevcut 19 DEM yeniden indirildi mi: **Hayır (`0 B`)** |
| `persisted_derivative_tile_count` | `1` (`N38E042`) | **`11`** | 11 öncelikli dağlık pafta kalıcı GeoTIFF |
| `persisted_derivative_layer_count` | `7` | **`77`** | `77/77` on-disk SHA-256 doğrulamalı |
| `summary_only_tile_count` | `18` | **`8`** | `reproducible_processing_manifest` ile kayıtlı |
| `renderable_raster_tile_count` | `0` | `0` | Sahte karo URL yok |
| `dem_covered_area_km2` (geodezik) | `138.738,75` | `138.738,7536` | Kesin WGS84 geodezik kesişim |
| `valid_dem_area_km2` | `138.735,43` (piksel-merkez, kırpılmış) | **`138.738,7536`** (konservatif geodezik) | Kırpma kaldırıldı; piksel-merkez `138.735,4588` (`-3,2948 km²`) ayrı raporlandı |
| `valid_derivative_area_km2` | Ayrı raporlanmadı | **`138.590,6906`** | İç `3×3` destek açıkça ayrıldı (`<= valid_dem`) |
| `unassessed_area_km2` | `641.308,03` | **`641.304,7084`** | `assessed + unassessed = 780.043,4620` tam eşitlik |
| Aday `28°–55°` alanı | `22.390,88 km²` | **`22.388,7357 km²`** | 3 ayrı payda: `%2,8702` Türkiye, `%16,1373` DEM, `%16,1546` türetim |
| İl `mean_slope_deg` payda maskesi | `p_vdem` (hatalı eşleşme) | **`p_vint` (aynı maske)** | Örn. Rize `26,86° -> 26,907°`, Van `12,95° -> 12,970°` |
| Pafta kantil yöntemi | `sv[::4]` örneklenmiş | **`EXACT_FULL_TILE_FINITE_INTERIOR`** | Örnekleme kaldırıldı, boşta `NULL` |
| Düz yüzey profil/plan eğriliği | `0.0` (uydurma sıfır) | **`NaN / NULL`** | Matematiksel tanımsızlık korundu |
| WorldCover örnekleme | `~30 m` stride-3 | **`10 m NATIVE WINDOWED`** | `2.221.837.422` native piksel + Rize 10 m/30 m kıyas (`max diff 0,0589%`) |
| WorldCover il sayısı / DR-5 | 21 vs 31 belirsizliği + 5 DR-5 belirsiz | **`21` il**, 5 DR-5 `excluded` | Çifte sayım önlendi, 5 `.npz` denetlendi |
| Dağlık araştırma grupları | Fiziksel/idari ayrım zayıf | **`ADMINISTRATIVE_MOUNTAIN_RESEARCH_GROUP`** | İl toplamı olduğu açıkça etiketlendi |
| Analitik sayısal QA testleri | `8/8 PASS` | **`12/12 PASS`** | Skaler referans, eyer, boş `NULL`, maske eşitliği eklendi |
| Pafta sınırı (seam) QA | Yalnızca max fark | **Izgara + koordinat + pafta-içi kıyas** | `78,045 m` Cilo–Sat profiliyle kanıtlandı (`ratio 0,978`) |
| İzole DB importer | `region_en` hatası, `tr_km2=0`, xwalk yok | **Düzeltildi + SHA-256 ön doğrulama** | Yerel Docker kapalı -> `NOT_RUN_DOCKER_DAEMON_UNAVAILABLE` |
| Yeni yerel disk / Peak RSS | `804,14 MiB` / `989,38 MiB` | **`2.993,16 MiB`** / **`1.663,57 MiB`** | `<= 5 GiB` ve `<= 2 GiB` bütçeleri içinde |
| `apps/web/` / Graphify | `0` / `NOT_RUN` | **`0` / `NOT_RUN`** | Korundu |
