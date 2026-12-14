# AFET360 — FL-1 PostGIS Entegrasyon Raporu

**Tarih:** 14 Aralık 2026  
**Ajan:** Google Antigravity  
**Dal / PR:** `antigravity/flood-fl0-foundation` · Draft PR #10  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` *(Yerel Docker Desktop daemon kapalı olduğundan yerel kalıcı DB aktarımı ve restart testi `BLOCKED`; CI PostGIS 17-3.6 entegrasyon testi otomatik çalıştırılır)*

---

## 1. Şema ve Migration Mimarisi

Mevcut `fl_0001_flood_geography` (`0011_flood_geography.py`) geriye dönük bozulmadan korundu ve üzerine eklemeli (additive) **`fl_0002_flood_geography_enrichment`** (`0012_flood_geography_enrichment.py` + `0012_flood_geography_enrichment.sql`) migration'ı eklendi.

| Tablo | Amaç | Geometri / SRID | Mekânsal İndeks | Yetki (`afet360_app`) |
| --- | --- | --- | --- | --- |
| `flood.flood_provinces` | 81 il sınırı + doğrulanmış TR/EN adlar | `MultiPolygon, 4326` (`ST_IsValid`) | `idx_flood_provinces_geom` (GiST) | `SELECT` |
| `flood.flood_national_boundary` | 81 ADM1 ilinden türetilmiş ulusal sınır | `MultiPolygon, 4326` (`ST_IsValid`) | `idx_flood_national_boundary_geom` (GiST) | `SELECT` |
| `flood.flood_basin_registry` | Resmî 25 SYGM havzası (`geometry_status='NOT_AVAILABLE'`) | Yok (salt metadata) | — | `SELECT` |
| `flood.flood_basins` | HydroBASINS L6 & L8 (alternatif bölgesel/sınır aşan) | `MultiPolygon, 4326` (`ST_IsValid`) | `idx_flood_basins_geom` (GiST) + `(basin_level, intersects_turkey)` | `SELECT` |
| `flood.flood_river_reaches` | HydroRIVERS v10 akarsu ağı | `MultiLineString, 4326` (`ST_IsValid`) | `idx_flood_river_reaches_geom` (GiST) + `(strahler_order, intersects_turkey)` | `SELECT` |
| `flood.flood_geographic_crosswalk` | İl ↔ HydroBASINS L6 eşit-alan (`EPSG:3035`) kesişimi | Alan + oran + `sliver_flag` | `source`/`target` B-tree | `SELECT` |
| `flood.flood_pilot_areas` | 4 dondurulmuş pilot bölge (`P4 holdout_protected=true`) | `bbox_wgs84` | — | `SELECT` |
| `flood.flood_terrain_assets` | 28 pilot raster metadata + WGS84 bbox + DSM/HAND/TWI uyarısı | `bbox_wgs84` | `idx_flood_terrain_assets_pilot` | `SELECT` |
| `flood.flood_coverage_metrics` | PostGIS `ST_Intersects`/`ST_Within`/`ST_Intersection` kapsam sayıları | Referans FK | — | `SELECT` |
| `flood.flood_geographic_ingestion_runs` | Aktarım çalışma defteri (checksum, boyut, detay) | — | — | `SELECT` |

`scripts/quality_recovery.py` içindeki `REQUIRED_HEAD` değeri `"fl_0002_flood_geography_enrichment"` olarak hizalandı.

---

## 2. Güvenli ve İdempotent Aktarım Motoru

- **Modül:** `apps/api/afet360_api/flood/ingestion.py`
- **CLI:** `scripts/flood_fl1_ingest.py`
- **Özellikler:**
  - Tek transaction (`with engine.begin() as conn:`) — herhangi bir hata anında tam rollback.
  - Tüm tablolarda doğal birincil anahtarlar üzerinden `INSERT ... ON CONFLICT (...) DO UPDATE` (ikinci çalıştırmada `0` mükerrer kayıt).
  - İkili WKB (`ST_Multi(ST_GeomFromWKB(:wkb, 4326))`) ile SRID 4326 zorunluluğu ve DB seviyesinde `CHECK (ST_IsValid(geom))`.
  - Geçersiz poligonlar `shapely.make_valid` ile şeffaf biçimde onarılır ve `geometry_quality_status='REPAIRED'` + `repair_notes` kaydedilir.
  - Aktarım sonunda PostGIS üzerinde doğrudan `ST_Intersects`, `ST_Within` ve `ST_Intersection` sorgularıyla `intersects_turkey`, `within_turkey`, `coverage_scope` ve `flood_coverage_metrics` hesaplanır.

---

## 3. Gerçek Kaynak Envanteri ve Aktarım Kapsamı

| Kaynak (`source_id`) | Sürüm | Lisans | Kaynak Toplamı | Bbox Bağlamı | Türkiye Kesişim | Türkiye İçi | Onarılan | Aktarım Durumu |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| `geoboundaries-tur-adm1` | `gbOpen-current` | CC BY-SA 2.0 | 81 | 81 | 81 | 81 | 0 | Kod & CI PostGIS doğrulamalı; yerel kalıcı DB `BLOCKED` |
| `sygm-25-basins-metadata` | `25-Basin` | SYGM resmî sınıflandırma | 25 | 25 | — | — | 0 | Metadata-only (`geometry_status=NOT_AVAILABLE`) |
| `hydrosheds-hydrobasins-l6` | `v1c` | HydroSHEDS Akademik/Araştırma | 2.240 | 239 (sınır aşan bbox) / 139 (politik bbox) | **115** | **59** | 11 | Kod & CI PostGIS doğrulamalı; yerel kalıcı DB `BLOCKED` |
| `hydrosheds-hydrobasins-l8` | `v1c` | HydroSHEDS Akademik/Araştırma | 25.315 | 2.416 (sınır aşan bbox) / 1.489 (politik bbox) | **1.206** | **918** | 36 | Kod & CI PostGIS doğrulamalı; yerel kalıcı DB `BLOCKED` |
| `hydrosheds-hydrorivers-v10` | `v10` | HydroSHEDS Akademik/Araştırma | 938.544 | 49.900 (politik bbox) | **40.424** | **39.708** | 0 | Kod & CI PostGIS doğrulamalı; yerel kalıcı DB `BLOCKED` |
| `crosswalk-prov-hybas-l6` | `EPSG:3035` | Türetilmiş | 438 | 438 | 438 | — | 0 | 433 geçerli + 5 sliver (`<0,25 km²` silinmeden işaretli) |
| `copernicus-dem-glo30` | `2023_1` | Copernicus DEM Licence | 6 ham pafta / 28 türev | 4 pilot | 4 pilot | — | 0 | Metadata & SHA-256 doğrulamalı; canlı raster tile yok |
