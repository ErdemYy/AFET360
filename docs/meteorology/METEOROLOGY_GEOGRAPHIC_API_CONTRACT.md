# AFET360 — Meteoroloji Coğrafi ve Grid API Sözleşmesi (MET-1)

**Base Path:** `/api/v1/meteorology` · **Erişim:** Salt okunur (`GET`), `afet360_app` yalnız `SELECT`.  
**Veritabanı Durum Ayrımı:** Canlı tablolar boşsa `database_status: "CONNECTED_EMPTY"` ve boş liste (`[]`) döner (çevrimdışı edinim sayıları asla hard-code edilmez); DB erişilemezse `HTTP 503`.

| Endpoint | Parametreler | Amaç | Limit / Güvenlik |
| --- | --- | --- | --- |
| `GET /geography/overview` | — | MET-0 81 il ve grid aday özeti | Salt metadata |
| `GET /geography/provinces` | `region`, `limit<=200`, `offset<=50000` | Canlı PostGIS 81 il sicili | `5000ms` statement timeout |
| `GET /geography/provinces/{province_id}` | `province_id` | Tekil il metrik & kaynak metadata'sı | `404` yoksa |
| `GET /geography/provinces/{province_id}/geometry` | `province_id` | Gerçek PostGIS `ST_AsGeoJSON(geom)` GeoJSON Feature | `404` yoksa |
| `GET /geography/coverage` | — | Canlı DB il/grid/crosswalk/istasyon kapsam özeti | İdari referans ≠ gözlem kapsamı |
| `GET /grids` | `limit`, `offset` | Native ERA5 `0,25°` & provisional `10 km` `EPSG:3035` tanımları | `provisional` bayrağı açık |
| `GET /grids/{grid_id}/cells` | `bbox`, `limit`, `offset` | PostGIS `ST_Intersects` filtreli grid hücreleri | WGS84 `bbox` doğrulaması |
| `GET /grids/crosswalk` | `source_grid_id`, `target_type`, `target_id`, `limit`, `offset` | Konservatif alan kesişimi crosswalk kayıtları | `is_downscaling_model=false` |
| `GET /map/layers` | — | Canlı DB katman envanteri (`layer_slug`, `persisted_count`) | `MODEL_NOT_TRAINED` |
