# AFET360 — Phase 3C Frontend Görsel QA Raporu

- **Test Ortamı:** Canlı yerel AFET360 API (`http://127.0.0.1:8000`) + Next.js Production Build (`http://127.0.0.1:3000`) + Docker PostGIS (`0010_terrain_raster_foundation`) + Microsoft Edge Chromium (`--enable-unsafe-swiftshader`)
- **Metrik ve SHA-256 Kaydı:** `docs/qa/phase-3c-frontend/qa_metrics.json`
- **Ekran Görüntüsü Dizini (Git dışı):** `.local/phase-3c-frontend/screenshots/`

## 1. Özet Sonuçlar

| Kontrol | Sonuç |
| --- | --- |
| Yakalanan gerçek ekran görüntüsü | **20 / 20** |
| Tarayıcı `console.error` | **0** |
| Tarayıcı `pageerror` | **0** |
| Başarısız API / proxy isteği (`>= 400`) | **0** |
| Canlı topografya karo yanıtları | **140 / 140** (`200 OK`) |
| Responsive yatay taşma (`1920..390 px` × TR/EN, 14 kombinasyon) | **0 taşma** |
| Fallback (`ASSET_MISSING`) 3B devre dışı bırakma | **PASS (`disabled=true`)** |

## 2. QA Sırasında Bulunan ve Düzeltilen Kusurlar

1. **`GET /api/v1/terrain/contours?interval_m=200` → `422`:** FastAPI query parametresindeki `Literal[100, 200, 250]` katı tamsayı eşleşmesi düzeltildi (`int` + açık `{100, 200, 250}` doğrulaması); canlı doğrulama `200 OK` (`663.5 ms` soğuk / `117.3 ms` önbellek).
2. **`GET /api/research/terrain/sample` → `422`:** Frontend query anahtarları `lon`/`lat` yerine backend sözleşmesine uygun `longitude`/`latitude` olarak düzeltildi; canlı doğrulama `200 OK` (örnek: `264,47 m`, `21,02°`, `151,1°`, `EGM2008 · DSM`).
3. **Lejand / `30 km` Ölçek Çubuğu Çakışması:** `.terrain-legend` CSS kuralına `justify-self: end` eklenerek alt-sağ konuma hizalandı ve MapLibre `ScaleControl` ile tüm çakışma giderildi; yeniden alınan `05_Terrain_Elevation_Dark.png` ve `17_Terrain_English_UI.png` görüntülerinde doğrulandı.

## 3. 20 Gerçek Ekran Görüntüsü Envanteri

| # | Dosya | Boyut (byte) | Doğrulanan Akış |
| --- | --- | ---: | --- |
| 01 | `01_Terrain_3D_Dark.png` | 365.220 | 3B Arazi (1×) Koyu Tema (1440×900) |
| 02 | `02_Terrain_3D_Light.png` | 346.311 | 3B Arazi (1×) Açık Tema (1440×900) |
| 03 | `03_Terrain_3D_Exaggeration_2x.png` | 409.447 | 3B Arazi 2× Dikey Abartı |
| 04 | `04_Terrain_2D_Return.png` | 354.111 | 3B → 2B Düz Görünüme Dönüş |
| 05 | `05_Terrain_Elevation_Dark.png` | 466.512 | Yükseklik (DEM) Overlay + Lejand (Koyu) |
| 06 | `06_Terrain_Elevation_Light.png` | 428.230 | Yükseklik (DEM) Overlay + Lejand (Açık) |
| 07 | `07_Terrain_Slope_Dark.png` | 560.552 | Eğim (Horn) Overlay + Lejand |
| 08 | `08_Terrain_Aspect_Dark.png` | 629.024 | Bakı (UTM Grid Kuzeyi Döngüsel + Düz Etiket) |
| 09 | `09_Terrain_Hillshade_Dark.png` | 513.371 | Gölgeli Arazi Overlay + Lejand |
| 10 | `10_Terrain_Contours_Dark.png` | 550.972 | Eşyükselti Çizgileri (200 m) + Gölgeli Arazi |
| 11 | `11_Terrain_Grid_Inspector_10km.png` | 553.641 | 10 km Grid Hücresi Topografya Sekmesi |
| 12 | `12_Terrain_Grid_Inspector_5km.png` | 562.672 | 5 km Grid Hücresi Topografya Sekmesi |
| 13 | `13_Terrain_Point_Sample.png` | 541.405 | Gerçek Muğla DEM Nokta Örnekleme |
| 14 | `14_Terrain_Elevation_Profile.png` | 538.441 | Gerçek Muğla DEM Arazi Profili (SVG) |
| 15 | `15_Terrain_With_FIRMS.png` | 551.449 | Topografya + NASA FIRMS Tarihsel (138 tespit) |
| 16 | `16_Terrain_With_Weather_USGS.png` | 550.906 | Topografya + Open-Meteo & USGS Deprem |
| 17 | `17_Terrain_English_UI.png` | 473.569 | İngilizce (EN) 3B Arazi + Eğim + Lejand |
| 18 | `18_Terrain_Responsive_1024.png` | 384.632 | Responsive 1024×768 (TR) |
| 19 | `19_Terrain_Responsive_Mobile.png` | 188.535 | Responsive 390×844 Mobil (TR) |
| 20 | `20_Terrain_Fallback.png` | 352.127 | `ASSET_MISSING` 2B Fallback (`toggle-3d` devre dışı) |
