# AFET360 — LS-3 Kabul Matrisi

**Tarih:** 2026-12-16  
**Aşama:** LS-3 — Terrain Conditioning Factors (`REVIEW_REQUIRED_WITH_LIMITATIONS`)

| # | Kriter | Hedef / Sınır | Gerçek Kanıt | Durum |
|---|---|---|---|---|
| 1 | LS-2R exact-head CI öncesi tamamlanma | PR #16 19/19 PASS | `4e8fb480c15e8162089674d13ff46fccb09dcf0b`, CI `49734124826` **SUCCESS** | **PASS** |
| 2 | Stacked branch & worktree | `antigravity/landslide-ls3-terrain-conditioning` | `AFET360-Landslide-LS3` base `4e8fb480` | **PASS** |
| 3 | Pilot DEM transfer bütçesi | `<= 100 MiB` | `42,52 MiB` (`2` GLO-30 paftası, 2/2 ETag/MD5 PASS) | **PASS** |
| 4 | Kalıcı işlenmiş disk bütçesi | `<= 1 GiB` | `146,48 MiB` (`17` COG + slope units + enrichment) | **PASS** |
| 5 | CRS politikası | Uygun UTM zonu (`EPSG:32637`) | Muğla `EPSG:32635` uygulanmadı; 17/17 COG `EPSG:32637` | **PASS** |
| 6 | DSM/DTM ayrımı | Açık DSM uyarısı | Manifest, API ve raporlarda DSM (bare-earth DTM değil) kayıtlı | **PASS** |
| 7 | Topografya katmanları | 10 türetim + kenar koruması | 10 COG, `600 m` tampon, düzlük bakısı `NaN` | **PASS** |
| 8 | Hidroloji göstergeleri | Koşullu DSM + D8 + TWI/SPI/drenaj | 7 COG, `16.530` çukur dolduruldu, `102.719` kanal hücresi | **PASS** |
| 9 | Yamaç birimi fizibilitesi | `r.slopeunits` analizi + alternatif | `r.slopeunits` ortamda yok; `4.449` yarı-havza birimi, `0` geçersiz/çakışma | **PASS (WITH LIMITATION)** |
| 10 | Footprint zenginleştirme | Yalnız kapsamdaki kayıtlar | `1.211` zenginleştirildi, `8.995` dışarıda (sıfırla doldurulmadı), `800` `<4` px bayraklı | **PASS** |
| 11 | SoilGrids native 250 m | 30 m resample yok; geoteknik yasak | Native `250 m`, GLO-30 deniz maskesi (`10.808` su / `6.337` unresolved) | **PASS** |
| 12 | Ulusal 90 m planı | İndirme/işleme yapmadan tahmin | `115` pafta, `0,95 GiB` ham, `5,34 GiB` COG, `~60,1 dk` (teorik) | **PASS** |
| 13 | Additive DB migration | `ls_0005_terrain_foundation` | 5 tablo, `afet360_app` yalnız `SELECT`, mutlak yol yasak | **PASS** |
| 14 | Salt okunur LS-3 API | 9 yeni uç nokta + 25 mevcut korundu | Toplam 34 salt okunur uç nokta, metadata-only | **PASS** |
| 15 | Sentetik yüzey doğrulaması | 7 kontrollü yüzey | Tüm sentetik testler **PASS** (saha doğrulaması değil) | **PASS** |
| 16 | ML & negatif etiket sınırı | Eğitim=0, negatif=0 | `MODEL_NOT_TRAINED`, `negative_label_count=0`, `forecast_active=false` | **PASS** |
| 17 | Frontend koruma | `apps/web/` `0` değişiklik | `git diff --name-only apps/web/` boş (`0` dosya) | **PASS** |
| 18 | Açık engellerin korunması | COOLR/MTA/AFAD/MGM/EGMS/KMaraş | Hiçbir engel bypass edilmedi; ham veri değiştirilmedi | **PASS** |
