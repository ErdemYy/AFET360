# AFET360 — Topografya Görselleştirme ve 3B Arazi Mimarisi

> **Durum:** Phase 3C Frontend (`REVIEW_REQUIRED`)  
> **Bilimsel kaynak:** Copernicus DEM GLO-30 Public (`COP-DEM_GLO-30-DGED`, `GLO-30-Public-COG-v1`, DSM, EGM2008, `EPSG:32635` 30 m bilimsel COG'lar)

## 1. İki Katmanlı Mimari: Bilimsel COG vs. Görselleştirme Karosu

Phase 3C Frontend, Phase 3C Backend tarafından üretilmiş ve SHA-256 ile doğrulanmış 4 bilimsel COG dosyasını (`.local/terrain/processed/mugla-v1/{elevation,slope,aspect,hillshade}.cog.tif`) **hiçbir şekilde değiştirmez**.

- **Bilimsel Analiz Katmanı (`EPSG:32635`, 30 m):** Nokta yükseklik örneklemesi (`/api/v1/terrain/sample`), arazi profili (`/api/v1/terrain/profile`), grid özetleri (`/api/v1/terrain/grids/{grid_id}/cells/{cell_id}`) ve eşyükselti çizgileri doğrudan bilimsel COG dosyalarından okunur.
- **Görselleştirme Katmanı (`EPSG:3857`, 256×256 PNG):** MapLibre GL JS `raster-dem` (Terrarium RGB) ve renkli RGBA raster overlay karoları istek anında bilimsel COG'lardan yeniden projekte edilerek üretilir ve disk üzerinde `.local/terrain/tiles/{dataset_id[:8]}/terrain_display_v1/{layer}/{z}/{x}/{y}.png` altında önbelleğe alınır.

## 2. Güvenlik ve Same-Origin Proxy

Tarayıcı doğrudan FastAPI'ye (`127.0.0.1:8000`) veya harici DEM depolarına bağlanmaz:

1. Next.js allowlist proxy (`apps/web/app/api/research/[...path]/route.ts`) yalnızca onaylı `/api/research/terrain/*` read-only yollarını iletir.
2. `MapView` (`apps/web/app/workspace/map-view.tsx`) içindeki `transformRequest` yalnızca OpenFreeMap vektör altlığı (`https://tiles.openfreemap.org`) ve same-origin `/api/research/terrain/*` isteklerine izin verir.
3. Disk önbelleği ve ham/işlenmiş rasterlar `.local/` altında kalır; Git ve Graphify dışında tutulur.

## 3. Katman Sırası ve Etkileşim Korunumu

- Tüm raster overlay'ler (`elevation`, `slope`, `aspect`, `hillshade`) ve eşyükselti çizgileri (`af-terrain-contours-line`) MapLibre'de `af-aoi-fill` katmanının **altına** yerleştirilir.
- Araştırma AOI sınırı, 10 km / 5 km grid hücreleri, NASA FIRMS, Open-Meteo ve USGS katmanları her zaman üstte kalır ve tıklanabilirliğini korur.
- `elevation`, `slope` ve `aspect` opak katmanları karşılıklı dışlayıcıdır; `hillshade` ve `contours` bunlarla birlikte açılabilir.
- Harita araç çubuğundaki 2B/3B geçişi yalnızca görsel eğimi (`pitch: 54° ↔ 0°`) ve MapLibre `setTerrain` dikey abartısını (`1×`, `1.5×`, `2×`, `3×`) yönetir; bilimsel yükseklik değerlerini değiştirmez.
