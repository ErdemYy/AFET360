# AFET360 — FL-1 Coğrafi PostgreSQL / PostGIS Veritabanı Sözleşmesi

**Tarih:** 14 Aralık 2026  
**Alembic Migration:** `infrastructure/alembic/versions/0011_flood_geography.py` + `0011_flood_geography_foundation.sql`  
**Revision ID:** `fl_0001_flood_geography` · **Down Revision:** `0010_terrain_raster_foundation` (mevcut `0001`–`0010` migration'larına dokunulmadı)

## İzole `flood` Şeması Tabloları (8 Tablo)
1. `flood.flood_geographic_ingestion_runs` — Edinim koşuları, transfer/disk sayaçları ve manifest SHA-256.
2. `flood.flood_provinces` — 81 il (`MultiPolygon 4326`, `ST_IsValid`, GiST, geodezik ve `EPSG:3035` alan).
3. `flood.flood_basin_registry` — 25 resmî SYGM havza metadata kaydı (`OFFICIAL_METADATA_ONLY`).
4. `flood.flood_basins` — HydroBASINS L6/L8 poligonları (`MultiPolygon 4326`, GiST, `next_down`, `is_transboundary`).
5. `flood.flood_river_reaches` — HydroRIVERS v10 akarsu ağı (`MultiLineString 4326`, GiST, `strahler_order`).
6. `flood.flood_geographic_crosswalk` — Çoktan-çoğa `EPSG:3035` kesişim kayıtları (`UNIQUE` çift kısıtı).
7. `flood.flood_pilot_areas` — 4 dondurulmuş pilot havza (`holdout_protected` bayrağı).
8. `flood.flood_terrain_assets` — 28 türev raster metadata ve SHA-256 referansları (büyük rasterlar DB dışındadır).

## Güvenlik ve Çalışma Zamanı Notu
- `afet360_app` rolüne yalnızca `USAGE ON SCHEMA flood` ve `GRANT SELECT ON ALL TABLES IN SCHEMA flood` verilmiştir.
- `downgrade()` yalnızca izole `afet360_test_*` veritabanında ve boş tablolarda çalışır.
- **Yerel Docker Durumu:** Yerel geliştirme makinesinde Docker Desktop daemon çalışmadığından (`dockerDesktopLinuxEngine` kapalı) yerel izole konteyner başlatılmamış, mevcut servislere müdahale edilmemiştir; migration `upgrade`, `migration-drift` ve `backup-restore` kapıları GitHub Actions CI'ın izole PostgreSQL/PostGIS konteynerinde doğrudan doğrulanmaktadır.
