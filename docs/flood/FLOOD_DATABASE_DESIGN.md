# AFET360 — Sel ve Taşkın PostgreSQL / PostGIS Veritabanı Tasarımı

**Sürüm:** 1.0 (Phase FL-0 — Taslak Tasarım; FL-0'da Alembic migration dosyası eklenmez ve mevcut migration'lar değiştirilmez)  
**Tarih:** 12 Aralık 2026  
**Mevcut `main` Migration Head:** `0010_terrain_raster_foundation` (korunur)

---

## 1. Depolama Sınırı Kararı: Veritabanında Ne Tutulur, Ne Tutulmaz?

| Veri Türü | Depolama Katmanı | Gerekçe |
| --- | --- | --- |
| Havza/alt havza/su toplama poligonları, akarsu ağı çizgileri, olay katalogları, istasyonlar, havza özet serileri, model/değerlendirme/köken kayıtları | **PostgreSQL + PostGIS (`flood` veya `science` şeması)** | İlişkisel bütünlük, GiST mekânsal indeks, MVT sunumu, append-only lineage |
| Büyük bilimsel rasterlar (30 m DEM, HAND, WorldCover, 10–20 m Sentinel-1/GFM, 2B derinlik ızgaraları) ve yoğun ham ızgara zaman serileri (ERA5-Land saatlik) | **Yerel/Nesne Depolama (`.local/research/flood/` → gelecekte S3/MinIO) üzerinde COG + Parquet + Zarr** | PostgreSQL şişmesini önler; veritabanında yalnız **SHA-256 manifest, URI, bbox, CRS ve istatistiksel özet metadata'sı** saklanır |

---

## 2. Normalize Edilmiş ve Uygulanabilir Tablo Tasarımı

Aday 22 varlık değerlendirilmiş; gereksiz çoğaltmayı önlemek için mevcut `science.source_datasets`, `science.source_revisions` ve `science.provenance_records` tablolarıyla ilişkili **16 çekirdek tablo** (artı mevcut `science` köken tablolarının yeniden kullanımı) önerilmiştir:

### A. Hidrolojik Coğrafya Grubu (FL-1)
1. **`flood_basins`**: SYGM 25 havza (`basin_code` UNIQUE, `name_tr`, `name_en`, `transboundary_dependency`, `regulated_basin`, `area_km2`, `geom MultiPolygon EPSG:4326`, GiST).
2. **`flood_subbasins`**: Alt havzalar (`subbasin_id` PK, `basin_id` FK, `hybas_id`, `pfaf_id`, `next_down_id`, `up_area_km2`, `geom MultiPolygon EPSG:4326`, GiST).
3. **`flood_catchments`**: Detay su toplama alanları (`catchment_id` PK, `subbasin_id` FK, `province_codes text[]`, `mean_elevation_m`, `mean_slope_deg`, `mean_hand_m`, `geom MultiPolygon`, GiST).
4. **`flood_river_reaches`**: Akarsu ağı (`reach_id` PK, `subbasin_id` FK, `strahler_order`, `length_km`, `upstream_area_km2`, `geom MultiLineString`, GiST).

### B. Tarihsel Olay ve Uydu Gözlem Grubu (FL-2 & FL-4)
5. **`flood_events`**: Tekilleştirilmiş ulusal taşkın olay kataloğu (`event_uid` UNIQUE, `hazard_category`, `started_at`, `ended_at`, `confidence_level`, `primary_basin_id`, `province_codes`, `geom Geometry`, `provenance_id` FK).
6. **`flood_event_sources`**: Çok kaynaklı olay kanıt bağlantısı (`event_id` FK, `source_dataset_id` FK, `external_event_id`, `reported_impact_json`, UNIQUE `(event_id, source_dataset_id, external_event_id)`).
7. **`flood_observation_coverage`**: Uydu/istasyon kapsama ve `exclusion_mask` kayıtları (`coverage_id`, `event_id`/`subbasin_id`, `sensor`, `observed_at`, `observation_status` ENUM, `valid_pixel_ratio`, `asset_uri`).
8. **`flood_extent_assets`**: Uydu taşkın yayılımı COG/vektör varlık kayıtları (`asset_id`, `event_id` FK, `source_revision_id` FK, `sha256` UNIQUE, `storage_uri`, `crs`, `resolution_m`, `bbox_geom`, `output_class`).

### C. Hidrometeoroloji ve Zaman Serisi Grubu (FL-3)
9. **`flood_gauge_stations`**: Akım/yağış istasyonları ve sanal GloFAS kesit noktaları (`station_uid` UNIQUE, `station_type` (`OBSERVED_GAUGE` / `MODEL_VIRTUAL_NODE`), `provider`, `subbasin_id` FK, `geom Point`).
10. **`flood_discharge_series`**: Günlük/saatlik debi zaman serisi — **yıl bazlı PostgreSQL declarative partitioning** (`PARTITION BY RANGE (valid_from)`), PK `(station_id, source_revision_id, valid_from)`, `discharge_m3s`, `data_origin` (`OBSERVED` / `REANALYSIS` / `FORECAST`), `quality_flag`.
11. **`flood_meteorological_series`**: Havza/alt-havza toplulaştırılmış günlük/6-saatlik hidrometeoroloji özeti — **yıl bazlı partitioning**, PK `(subbasin_id, source_revision_id, valid_from)`, `precip_mm`, `api_7d_mm`, `soil_moisture_l1`, `snowmelt_mm`, `as_of_eligible`.

### D. Arazi, Duyarlılık, Öngörü, Senaryo ve Değerlendirme Grubu (FL-5..FL-7)
12. **`flood_terrain_features`**: Su toplama alanı bazlı statik arazi/toprak/örtü özeti (`catchment_id` FK, `dem_revision_id`, `hand_p50`, `hand_p90`, `twi_mean`, `impervious_pct`, `clay_pct`, `drainage_density`).
13. **`flood_model_registry`**: Sürümlü model ve deney sicili (`model_uid` UNIQUE, `task_type`, `algorithm`, `hyperparams_json`, `training_manifest_sha256`, `calibration_method`, `status`).
14. **`flood_product_assets`**: Duyarlılık, koşullu hidrolik senaryo (`SIMULATED`) ve belirsizlik haritalarının COG varlık kayıtları (`product_id`, `model_id` FK, `output_class`, `scenario_params_json`, `sha256`, `storage_uri`, `uncertainty_summary_json`).
15. **`flood_forecast_runs` & `flood_forecast_values`**: Öngörü koşuları (`run_id`, `model_id`, `forecast_initialized_at`, `forecast_issued_at`, `as_of_eligible`, `status`) ve istasyon/havza bazlı topluluk öngörü değerleri (`p10`, `p50`, `p90`, `exceedance_prob_q5`, `exceedance_prob_q20`) — yıl bazlı partitioning.
16. **`flood_evaluation_runs`**: Doğrulama ve kalibrasyon sonuçları (`eval_id`, `model_id`, `split_strategy`, `metrics_json`, `bootstrap_ci_json`, `evaluated_at`).

> **Not:** `flood_data_sources` ve `flood_provenance_records` için ayrı kopya tablolar açmak yerine mevcut `science.source_datasets`, `science.source_revisions` ve `science.provenance_records` tabloları doğrudan yabancı anahtar (FK) ile kullanılacaktır.

---

## 3. İzole Dallar Arası Migration Uzlaştırma Stratejisi

Mevcut `main` migration zinciri `0010_terrain_raster_foundation` ile bitmektedir. Diğer izole dallar (`Earthquake`, `Wildfire`) kendi migration'larını ekleyebilir. Çakışmayı önlemek için:
1. FL-1..FL-8 boyunca flood migration'ları kendi açık ön ekini (`fl_0001_flood_geography`, `fl_0002_flood_catalog`, ...) ve `down_revision = "0010_terrain_raster_foundation"` (veya entegrasyon anında tek bir Alembic `merge` revizyonu) kullanacaktır.
2. Mevcut `0001`–`0010` dosyalarına kesinlikle dokunulmaz.
3. Tüm zaman damgaları `timestamptz` (UTC), tüm yazma işlemleri idempotent (`ON CONFLICT DO NOTHING / DO UPDATE` yalnız kontrollü revizyonlarda) ve `afet360_app` rolü yalnız `SELECT` yetkili olacaktır.
