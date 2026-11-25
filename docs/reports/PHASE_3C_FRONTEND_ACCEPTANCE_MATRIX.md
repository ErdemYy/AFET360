# AFET360 — Phase 3C Frontend Kabul Matrisi (45 Kriter)

- **Durum:** `ACCEPTED / CLOSED` (Kullanıcı 25 Kasım 2026'da görsel teslimi onayladı; PR #5 merge ve başarılı `main` CI koşuluyla kesinleşir)

| # | Kategori | Kriter | Durum | Kanıt |
| --- | --- | --- | --- | --- |
| 1 | Mimari | Bilimsel COG dosyaları değiştirilmedi (4/4 SHA-256 özdeş) | PASS | `elevation`, `slope`, `aspect`, `hillshade` hash doğrulaması |
| 2 | Mimari | Frontend'de `dataset_id` hardcode edilmedi | PASS | `useTerrainCatalog` → `/api/research/terrain/display/manifest` |
| 3 | Mimari | Same-origin Next.js allowlist proxy üzerinden erişim | PASS | `apps/web/app/api/research/[...path]/route.ts` |
| 4 | Mimari | `MapView` `transformRequest` yalnızca OpenFreeMap + same-origin terrain | PASS | `apps/web/app/workspace/map-view.tsx` |
| 5 | Mimari | Karo disk önbelleği `.local/terrain/tiles/` altında, Git dışı | PASS | `.gitignore` + `git status` |
| 6 | Karo API | `GET /api/v1/terrain/display/manifest` `DISPLAY_READY` | PASS | Canlı `200 OK`, `9.8 ms` |
| 7 | Karo API | Terrarium RGB kodlama gidiş-dönüş hatası `<= 0.0025 m` | PASS | `tests/api/test_terrain_display.py` |
| 8 | Karo API | NoData pikselleri 3B'de çökme yapmaz (`0.0 m` düz taban) | PASS | `encode_terrarium_rgb` + `test_terrain_display.py` |
| 9 | Karo API | Disk önbelleği `MISS → HIT` (`X-Terrain-Cache`) | PASS | Canlı `322.0 ms → 25.6 ms`, `test_terrain_display.py` |
| 10 | Karo API | Zoom sınırları (`6..13`) ve AOI dışı koruma | PASS | `display.py` + `routes.py` |
| 11 | 3B Arazi | MapLibre `raster-dem` (`encoding: "terrarium"`) etkin | PASS | `01_Terrain_3D_Dark.png` |
| 12 | 3B Arazi | 2B ↔ 3B geçişi kamera eğimini (`0° ↔ 54°`) koruyarak yapar | PASS | `01_Terrain_3D_Dark.png`, `04_Terrain_2D_Return.png` |
| 13 | 3B Arazi | Dikey abartı (`1×`, `1.5×`, `2×`, `3×`) yalnızca görsel | PASS | `03_Terrain_3D_Exaggeration_2x.png`, `17_Terrain_English_UI.png` |
| 14 | 3B Arazi | `prefers-reduced-motion` animasyon süresini sıfırlar | PASS | `map-view.tsx` |
| 15 | 3B Arazi | Koyu ve Açık tema geçişinde 3B arazi ve katmanlar korunur | PASS | `01_Terrain_3D_Dark.png`, `02_Terrain_3D_Light.png` |
| 16 | Raster | Yükseklik (DEM) hipsometrik görünümü + opaklık | PASS | `05_Terrain_Elevation_Dark.png`, `06_Terrain_Elevation_Light.png` |
| 17 | Raster | Eğim (Horn 1981) sıralı renk haritası + opaklık | PASS | `07_Terrain_Slope_Dark.png` |
| 18 | Raster | Bakı döngüsel renk haritası (`0° = 360°`, `nearest` örnekleme) | PASS | `08_Terrain_Aspect_Dark.png` |
| 19 | Raster | AOI içi düz pikseller nötr slate + lejandda `Düz / Yön Tanımsız` | PASS | `08_Terrain_Aspect_Dark.png` |
| 20 | Raster | Gölgeli Arazi (`Az 315° · Alt 45° · z=1`, `0=NoData` şeffaf) | PASS | `09_Terrain_Hillshade_Dark.png` |
| 21 | Raster | Opak katmanlar (`elevation`/`slope`/`aspect`) karşılıklı dışlayıcı | PASS | `workspace.spec.ts` + `terrain.test.ts` |
| 22 | Raster | Raster katmanlar AOI/grid/gözlemlerin altında kalır | PASS | `beforeId: "af-aoi-fill"` + `15_*.png`, `16_*.png` |
| 23 | Kontur | Gerçek DEM'den üretilen eşyükselti çizgileri (`100/200/250 m`) | PASS | `10_Terrain_Contours_Dark.png`, canlı `14` seviye |
| 24 | Kontur | Konturlar yalnızca katman açıldığında çekilir (tembel yükleme) | PASS | `workspace.tsx` `useRemote(..., terrainVis.contours)` |
| 25 | Inspector | 10 km grid hücresinde Topografya sekmesi | PASS | `11_Terrain_Grid_Inspector_10km.png` |
| 26 | Inspector | 5 km grid hücresinde Topografya sekmesi | PASS | `12_Terrain_Grid_Inspector_5km.png` |
| 27 | Inspector | Dairesel bakı pusulası `reliable_direction=false` iken ok gizler | PASS | `terrain.tsx` + `11_Terrain_Grid_Inspector_10km.png` |
| 28 | Inspector | DSM (DTM değil) ve EGM2008 metadata'sı görünür | PASS | `terrain.tsx` + `workspace.spec.ts` |
| 29 | Örnekleme | Harita tıklamasıyla gerçek nokta yükseklik/eğim/bakı | PASS | `13_Terrain_Point_Sample.png` (`264,47 m`, `21,02°`, `151,1°`) |
| 30 | Örnekleme | `aspect_method: nearest_only` ve bilimsel sınırlama notu | PASS | `13_Terrain_Point_Sample.png` |
| 31 | Profil | 2 nokta arası gerçek DEM arazi profili (`GET /terrain/profile`) | PASS | `14_Terrain_Elevation_Profile.png` (`75,64 km`, `64/64`) |
| 32 | Profil | Etkileşimli SVG grafiği, harita imleci ve veri tablosu | PASS | `14_Terrain_Elevation_Profile.png` |
| 33 | Profil | Maksimum kesit uzunluğu (`300 km`) ve NoData kırılma desteği | PASS | `test_terrain_display.py` + `terrain.tsx` |
| 34 | Lejand | Topografya lejandı ölçek çubuğu (`30 km`) ile çakışmaz | PASS | `05_Terrain_Elevation_Dark.png`, `17_Terrain_English_UI.png` |
| 35 | Atıf | Copernicus DEM GLO-30 (DLR/Airbus/ESA) görünür + genişletilebilir | PASS | `workspace.spec.ts` + canlı ekran görüntüleri |
| 36 | Korunum | Phase 3B / 3B-R üst menü, logo, renkler ve gözlem katmanları korundu | PASS | `15_Terrain_With_FIRMS.png`, `16_Terrain_With_Weather_USGS.png` |
| 37 | Korunum | Phase 3B referans PNG'leri (2) ve ekran görüntüleri (43) korundu | PASS | Dosya sayısı doğrulandı |
| 38 | Dil | TR ve EN yerelleştirme tam ve tutarlı | PASS | `17_Terrain_English_UI.png`, `terrain.test.ts` |
| 39 | Responsive | 14 viewport kombinasyonunda (`1920..390 px` × TR/EN) `0` taşma | PASS | `18_*.png`, `19_*.png`, `qa_metrics.json` |
| 40 | Fallback | `ASSET_MISSING` / servis hatasında 2B güvenli geri dönüş | PASS | `20_Terrain_Fallback.png` (`disabled=true`) |
| 41 | Test | Backend `ruff`, `mypy`, `pytest` (198) PASS | PASS | `scripts.quality Full` |
| 42 | Test | Frontend `eslint` (0 uyarı), `tsc`, `vitest` (12), `next build`, `playwright` (3) PASS | PASS | `scripts.quality Full` (19/19 PASS) |
| 43 | Güvenlik | `gitleaks`, `uv-audit`, `pnpm-audit`, `actionlint` PASS; `.local/` Git dışı | PASS | `scripts.quality Full` + `git status` |
| 44 | QA | Canlı tarayıcıda `0` console error, `0` page error, `0` başarısız istek | PASS | `qa_metrics.json` |
| 45 | Süreç | Kullanıcı görsel onayı + PR #5 merge + Main CI PASS | ACCEPTED (merge/Main CI koşuluyla) | Kullanıcı 25 Kasım 2026'da onayladı; [PHASE_3C_FINAL_ACCEPTANCE.md](PHASE_3C_FINAL_ACCEPTANCE.md) |
