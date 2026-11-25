# AFET360 — Topografya Görselleştirme API Sözleşmesi

Tüm uç noktalar **salt-okunur (`GET`)**, sınırlı ve kimlik doğrulaması gerektirmeyen araştırma veri uç noktalarıdır. Frontend tüm istekleri same-origin Next.js proxy (`/api/research/terrain/*`) üzerinden yapar.

## 1. `GET /api/v1/terrain/display/manifest`

Aktif DEM veri setinin görselleştirme hazırlık durumunu, dinamik `dataset_id`'yi (frontend'de hardcode edilmez), katman karo şablonlarını, sınır kutusunu (`bounds_wgs84`) ve Copernicus atıf metnini döndürür.

- **Durumlar:** `DISPLAY_READY`, `ASSET_MISSING`, `NOT_GENERATED`.
- **Canlı Muğla ölçümü:** `200 OK`, ~`9.8 ms`, `dataset_id = 696da7d2-3bf6-5fe6-bc1a-732c8574a8a6`, `COP-DEM_GLO-30-DGED`, `DSM`, `EGM2008`.

## 2. `GET /api/v1/terrain/tiles/{layer}/{z}/{x}/{y}.png`

- **`layer`:** `dem-terrarium`, `elevation`, `slope`, `aspect`, `hillshade`.
- **Zoom sınırı:** `6 <= z <= 13` (dışında `422` veya AOI dışında boş şeffaf/düz karo).
- **Yanıt başlıkları:** `Content-Type: image/png`, `Cache-Control: public, max-age=3600`, `X-Terrain-Cache: HIT | MISS`.
- **Canlı Muğla ölçümü (`dem-terrarium/9/296/199.png`):** Soğuk üretim `322.0 ms`, disk önbelleği `HIT` `25.6 ms` (`117,825 byte`).

## 3. `GET /api/v1/terrain/profile`

İki WGS84 koordinat arasında bilimsel `elevation.cog.tif` ve `slope.cog.tif` dosyalarından sınırlı arazi kesiti örnekler.

- **Parametreler:** `start_lon`, `start_lat`, `end_lon`, `end_lat`, `samples` (`2..200`, varsayılan `64`).
- **Sınırlar:** Maksimum kesit uzunluğu `300 km` (aşılırsa `422`).
- **Dönen alanlar:** `total_distance_m`, `sample_count`, `valid_samples`, `min_elevation_m`, `max_elevation_m`, `elevation_gain_m`, `points[]` (`index`, `distance_m`, `longitude`, `latitude`, `elevation_m`, `slope_deg`), `surface_type` (`DSM`), `vertical_datum` (`EGM2008`), `attribution`.
- **Canlı Muğla ölçümü:** `200 OK`, `497.9 ms`, `64/64` geçerli örnek.

## 4. `GET /api/v1/terrain/contours`

- **Parametreler:** `interval_m` (`100 | 200 | 250`, varsayılan `200`; diğer değerler `422`).
- **Yanıt:** GeoJSON `FeatureCollection` (disk önbellekli).
- **Canlı Muğla ölçümü (`interval_m=200`):** Soğuk `663.5 ms`, önbellek `HIT` `117.3 ms`, `14` kontur seviyesi.

## 5. Mevcut Phase 3C Backend Uç Noktalarıyla Entegrasyon

- `GET /api/v1/terrain/status` — genel topografya durumu (`TERRAIN_AVAILABLE`).
- `GET /api/v1/terrain/grids/{grid_id}/cells/{cell_id}` — Grid Inspector **Topografya / Terrain** sekmesi.
- `GET /api/v1/terrain/sample?longitude=...&latitude=...&method=bilinear` — Harita nokta yükseklik/eğim/bakı örneklemesi (`aspect_method: nearest_only`).
