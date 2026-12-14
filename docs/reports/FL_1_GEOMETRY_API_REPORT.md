# AFET360 — FL-1 Gerçek Geometri API Raporu (PostGIS, GeoJSON & MVT)

**Tarih:** 14 Aralık 2026  
**Ajan:** Google Antigravity  
**Dal / PR:** `antigravity/flood-fl0-foundation` · Draft PR #10  

---

## 1. Tek Doğruluk Kaynağı: PostGIS

`apps/api/afet360_api/flood/routes.py` çalışma zamanında yerel JSON indeks dosyalarını okumayı tamamen bıraktı. Tüm `/api/v1/flood/*` uç noktaları `request.app.state.engine` üzerinden salt okunur `afet360_app` rolüyle PostGIS `flood.*` şemasına bağlanır (`SET LOCAL statement_timeout = '3000ms'`).

Veritabanı bağlantısı yoksa veya kesilirse API sahte veri ya da yerel JSON yedeğine düşmez; temiz biçimde **`HTTP 503 Service Unavailable`** (`{"detail": "Flood geospatial database unavailable"}`) döner.

---

## 2. Uç Nokta Sözleşmesi ve Kullanılan PostGIS Tabloları

| Uç Nokta | Yöntem | PostGIS Tablosu | Çıktı Türü | Güvenlik / Sınır |
| --- | --- | --- | --- | --- |
| `/api/v1/flood/capabilities` | GET | Tüm `flood.*` sayımları | `FloodEnvelope` | Fail-closed `503` |
| `/api/v1/flood/geography/overview` | GET | `flood.*` + `flood_coverage_metrics` | `FloodEnvelope` | Bbox vs Türkiye ayrımı |
| `/api/v1/flood/geography/coverage` | GET | `flood_national_boundary`, `flood_coverage_metrics` | `FloodEnvelope` | Kaynak vs Bbox vs Türkiye |
| `/api/v1/flood/geography/provinces` | GET | `flood_provinces` | `FloodEnvelope` | `bbox` (`ST_Intersects`), `limit<=200` |
| `/api/v1/flood/geography/provinces/{id}` | GET | `flood_provinces` | `FloodEnvelope` | Doğrulanmış TR/EN adlar |
| `/api/v1/flood/geography/provinces/{id}/geometry` | GET | `flood_provinces` | `application/geo+json` (`Feature`) | `ST_AsGeoJSON`, opsiyonel `simplify` |
| `/api/v1/flood/geography/basins` & `/{id}` | GET | `flood_basin_registry` | `FloodEnvelope` | `geometry_status="NOT_AVAILABLE"` |
| `/api/v1/flood/geography/subbasins` & `/catchments` | GET | `flood_basins` (`level=6\|8`) | `FloodEnvelope` | `turkey_only`, `bbox`, `limit<=200` |
| `/api/v1/flood/geography/subbasins/{hybas_id}/geometry` | GET | `flood_basins` | `application/geo+json` (`Feature`) | `ST_AsGeoJSON`, `ST_SRID=4326` |
| `/api/v1/flood/geography/river-reaches` | GET | `flood_river_reaches` | `FloodEnvelope` | `min_strahler`, `turkey_only`, `bbox` |
| `/api/v1/flood/geography/river-reaches/{hyriv_id}/geometry` | GET | `flood_river_reaches` | `application/geo+json` (`Feature`) | `ST_AsGeoJSON` |
| `/api/v1/flood/geography/crosswalk` | GET | `flood_geographic_crosswalk` | `FloodEnvelope` | `exclude_slivers`, `limit<=200` |
| `/api/v1/flood/geography/pilot-areas` | GET | `flood_pilot_areas` | `FloodEnvelope` | `P4 holdout_protected=true` |
| `/api/v1/flood/terrain/assets` & `/{asset_id}` | GET | `flood_terrain_assets` | `FloodEnvelope` | Mutlak yol sızıntısı yok; raster tile `NOT_AVAILABLE` |
| `/api/v1/flood/map/layers` | GET | `flood.*` sayımları | `FloodEnvelope` | GeoJSON/MVT şablonları + raster `PARTIAL` |
| `/api/v1/flood/map/geojson/{layer}` | GET | `flood_provinces`, `flood_basins`, `flood_river_reaches` | `application/geo+json` (`FeatureCollection`) | `hydrorivers`/`hydrobasins_l8` için `bbox` zorunlu (`422`), `<=2 MiB` (`413`) |
| `/api/v1/flood/map/tiles/{layer}/{z}/{x}/{y}.mvt` | GET | `flood_provinces`, `flood_basins`, `flood_river_reaches` | `application/vnd.mapbox-vector-tile` | `ST_AsMVT` + `ST_AsMVTGeom` + `ST_TileEnvelope`, `0<=z<=14`, boş karo `204`, `<=512 KiB` |

---

## 3. Raster Sunumu Durumu

- 4 pilot bölgeye ait 28 GeoTIFF (Elevation, Slope, D8 Flow Dir/Acc, HAND, TWI, Distance-to-River) metadata, WGS84 bbox, CRS (`EPSG:32635`/`32636`), çözünürlük (`30 m`), NoData ve SHA-256 checksum bilgileriyle `flood.flood_terrain_assets` üzerinden sunulur.
- Canlı raster tile sunucusu FL-1 kapsamında kurulmamıştır; bu nedenle `/capabilities` ve `/map/layers` içinde **`PARTIAL`** (`raster_tile_service: "NOT_AVAILABLE"`) olarak açıkça beyan edilir.
- API yanıtlarında mutlak yerel dosya yolu (`C:\Users\...`, `/home/...`) bulunmaz; yalnızca güvenli göreli `object_ref` alanı döndürülür.
