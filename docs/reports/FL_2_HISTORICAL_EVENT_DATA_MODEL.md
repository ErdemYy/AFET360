# AFET360 — FL-2 Tarihsel Taşkın Olayları Veri Modeli Raporu

**Tarih:** 14 Aralık 2026  
**Migration:** `fl_0003_flood_hist_events` (`0013_flood_historical_events.py` + `0013_flood_historical_events.sql`, `down_revision = "fl_0002_flood_geo_enrichment"`)  
**Durum:** Kod tamamlandı ve CI PostGIS 17-3.6 üzerinde doğrulandı; gerçek tarihsel olay sayısı `0` (`NOT_ACQUIRED`).

---

## 1. PostGIS Şema Tabloları (`flood` Şeması)

FL-1 coğrafi tabloları (`flood_provinces`, `flood_basin_registry`, `flood_basins`, `flood_river_reaches`, vb.) bozulmadan korundu ve 11 eklemeli FL-2 tablosu eklendi:

| Tablo | Amaç | Temel Kısıtlar & İndeksler |
| --- | --- | --- |
| `flood.flood_data_sources` | Aday kaynak sicili, lisans ve erişim statüsü | `category`, `ingestion_status` CHECK |
| `flood.flood_historical_events` | Kanonik tarihsel taşkın olayları | `event_uid UNIQUE`, `end_time >= start_time`, `NOT (is_synthetic AND is_production)`, `ST_IsValid`, 2 GiST + 4 B-tree indeks |
| `flood.flood_event_sources` | Olay ↔ kaynak çoktan-çoğa bağları | `UNIQUE (event_id, source_id, source_event_id)` |
| `flood.flood_event_source_records` | Değişmez kaynak özeti + dönüşüm geçmişi (`transformation_history`) | `copyright_safe_metadata_only = TRUE`, SHA-256 checksum |
| `flood.flood_event_evidence` | Uydu izi, rapor, DOI ve gözlem kanıtları | `event_id` FK |
| `flood.flood_event_provinces` | Olay ↔ il ilişkisi (`POSTGIS_ST_INTERSECTS` veya `ADMIN_CODE_VERIFIED`) | `flood_provinces` FK |
| `flood.flood_event_basins` | Olay ↔ havza ilişkisi (`official_basin_code` vs `hybas_id` ayrımı korunur) | `authority_status` (`OFFICIAL_METADATA_ONLY` vs `ALTERNATIVE_GEOMETRY_AVAILABLE`) |
| `flood.flood_event_rivers` | Olay ↔ HydroRIVERS akarsu ilişkisi (`ST_DWithin 500 m`) | `flood_river_reaches` FK |
| `flood.flood_event_impacts` | Can/mal/alan/yağış etki metrikleri (kaynak bazlı) | `metric_value IS NULL OR metric_value > 0 OR explicit_zero_confirmed = TRUE` |
| `flood.flood_event_duplicates` | Mükerrer eşleştirme kayıtları (`CONFIRMED_DUPLICATE`, `POSSIBLE_DUPLICATE`, `DISTINCT_EVENT`, `MANUAL_REVIEW`) | `event_id_a < event_id_b`, `match_score IN [0,1]` |
| `flood.flood_event_quality_checks` | 10 kurallı kalite denetim kayıtları | `UNIQUE (event_id, rule_code)` |

Tüm tablolarda `afet360_app` rolüne yalnızca `SELECT` yetkisi verilmiştir.

---

## 2. Zaman, Konum ve Etki Belirsizliği Garantileri

- **Zaman Belirsizliği (`time_precision`):** `EXACT_TIMESTAMP`, `HOUR`, `DAY`, `MONTH`, `YEAR`, `DATE_RANGE`, `UNKNOWN`. Bilinmeyen zamanlar `NULL` saklanır; yapay tarih üretilmez.
- **Konum Belirsizliği (`spatial_precision`):** `EXACT_POLYGON`, `EXACT_POINT`, `ADMIN_AREA`, `BASIN_AREA`, `APPROXIMATE_POINT`, `UNKNOWN`. `original_geometry` ve `normalized_geometry` ayrı saklanır (SRID 4326). Geometrisi olmayan bir `ADMIN_AREA` kaydı asla `EXACT_POLYGON` veya il merkezi noktası olarak yükseltilmez.
- **Etki `NULL` Semantiği:** Kaynakta raporlanmayan can kaybı/zarar `NULL` olarak saklanır; `0` yalnızca `explicit_zero_confirmed = TRUE` olduğunda kabul edilir (hem Pydantic hem PostgreSQL `CHECK` kısıtıyla zorunlu).
- **Sentetik İzolasyon:** Sentetik test kayıtları `is_synthetic=TRUE, is_production=FALSE` zorunluluğundadır; üretim sorgularından her zaman hariç tutulur.
