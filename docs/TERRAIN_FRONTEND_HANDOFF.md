# Phase 3C Frontend teknik devir teslimi (Codex için)

Bu belge, Phase 3C backend tamamlandıktan sonra **Codex** tarafından yürütülecek Phase 3C görsel/harita entegrasyonu için kesin teknik sözleşmeyi sunar. Phase 3B / 3B-R görsel tasarımı dondurulmuştur ve bu fazda hiçbir görsel frontend değişikliği yapılmamıştır (`38/38` dosya SHA-256 eşleşti).

## Kullanıma hazır Backend Terrain API uç noktaları

- `GET /api/v1/terrain/status` — `TERRAIN_AVAILABLE` / `ASSET_MISSING` / `NOT_GENERATED` kontrolü.
- `GET /api/v1/terrain/datasets` & `/datasets/{dataset_id}` — `COP-DEM_GLO-30-DGED` (`GLO-30-Public-COG-v1`), `surface_type="DSM"`, `vertical_datum="EGM2008"`, lisans ve atıf metni.
- `GET /api/v1/terrain/assets` & `/assets/{asset_id}` — `ELEVATION`, `SLOPE`, `ASPECT`, `HILLSHADE` COG metadata ve `bounds_wgs84`.
- `GET /api/v1/terrain/grids/{grid_id}/summaries` & `/grids/{grid_id}/cells/{cell_id}` — 10 km (`1fe5a5cd-8f12-527a-917f-3a5f215fcef4`, 229 hücre) ve 5 km (`f06023b1-8a87-570a-8cac-102bfed91857`, 813 hücre) hücrelerinin topografik istatistikleri.
- `GET /api/v1/terrain/sample?longitude=...&latitude=...&method=bilinear` — Tıklanan noktanın yükseklik (`m`), eğim (`°`) ve bakı (`°`, `nearest_only`) örneği.

## Bilimsel gösterim ve birim sözleşmesi

- **Yükseklik:** metre (`m`), `EGM2008` ortometrik yükseklik (`EPSG:3855`), DSM (bitki örtüsü/yapı etkisini içerir; çıplak arazi DTM olarak etiketlenmemeli).
- **Eğim:** derece (`°`, `0–90°`), Horn (1981). Eğim renk skalası afet risk skoru olarak sunulmamalıdır.
- **Bakı:** UTM 35N grid kuzeyinden saat yönünde `0–360°` (`0°=K, 90°=D, 180°=G, 270°=B`). `reliable_direction=false` veya `aspect_dominant_sector=null` iken baskın yön etiketi gösterilmemelidir.
- **NoData ve durumlar:** `AVAILABLE`, `PARTIAL`, `NO_VALID_PIXELS`, `NO_DATA`, `OUTSIDE_AOI`, `ASSET_MISSING` ayrı gösterilir.
- **Zorunlu atıf:** `© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. Accessed from AWS Open Data (https://registry.opendata.aws/copernicus-dem/).`

## Phase 3C Frontend Uygulama Durumu (25 Kasım 2026)

Kullanıcı açık onayıyla Phase 3C Frontend entegrasyonu **Google Antigravity** tarafından `antigravity/phase-3c-terrain-frontend` dalında tamamlanmış olup **REVIEW_REQUIRED** durumundadır:

1. **Terrarium RGB 3B Arazi & RGBA Raster Karoları:** `GET /api/v1/terrain/tiles/{dem-terrarium,elevation,slope,aspect,hillshade}/{z}/{x}/{y}.png` (`EPSG:3857`, zoom 6–13, `.local/terrain/tiles/` disk önbellekli). Bkz. [TERRAIN_DISPLAY_ARCHITECTURE.md](TERRAIN_DISPLAY_ARCHITECTURE.md), [TERRAIN_TILE_ENCODING.md](TERRAIN_TILE_ENCODING.md), [TERRAIN_DISPLAY_API.md](TERRAIN_DISPLAY_API.md).
2. **Eşyükselti Çizgileri ve Arazi Profili:** `GET /api/v1/terrain/contours` (`100 / 200 / 250 m`) ve `GET /api/v1/terrain/profile` (maksimum 300 km).
3. **Inspector ve Görselleştirme:** Grid Inspector **Topografya / Terrain** sekmesi, nokta örnekleme paneli, SVG arazi profili, sağ-alt hizalı topografya lejandı ve Copernicus atıfı. Bkz. [TERRAIN_VISUALIZATION_SPEC.md](TERRAIN_VISUALIZATION_SPEC.md) ve [PHASE_3C_FRONTEND_REPORT.md](reports/PHASE_3C_FRONTEND_REPORT.md).
4. **Codex Bağımsız İnceleme Seçeneği:** Codex kullanım limiti yenilendiğinde bu dal veya merge sonrası UI/UX bağımsız denetimi yapılabilir.
