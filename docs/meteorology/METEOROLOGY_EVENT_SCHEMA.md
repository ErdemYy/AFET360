# AFET360 — Meteorolojik Afet Olay ve Etki Veritabanı Şeması (MET-2)

**Migration:** `met_0002_historical_inventory` (`down_revision = met_0001_foundation`) · **Şema:** `meteorology`.

## 1. 11 Yeni Tablo ve Temel Kısıtlar
1. `meteorology_event_source_records`: Kaynak düzeyi ham olay kayıtları (`occurrence_date_precision='UNKNOWN'` iken tüm tarih/zaman sütunları `NULL` zorunlu; kompozit `(source_dataset_id, source_revision)` FK).
2. `meteorology_extreme_events`: Kanonik fiziksel olaylar (`is_official_warning = FALSE`, `independent_event_count IS NULL OR reconciliation_evidence IS NOT NULL`).
3. `meteorology_event_source_links`: Kanonik olay–kaynak bağı (`source_is_aggregate_summary = FALSE` `CHECK`).
4. `meteorology_event_geometries`: 8 hassasiyet sınıfı, PostGIS `GIST`, ilçe merkezi `EXACT_REPORTED_POINT` yasağı, buffer yalnız `BUFFER_ESTIMATE`.
5. `meteorology_event_verification`: Kaynak doğrulama seviyeleri.
6. `meteorology_duplicate_relations`: `auto_merged = FALSE` `CHECK`, 5 durum (`DISTINCT` .. `NOT_ASSESSED`).
7. `meteorology_impact_reports`: Bilinmeyen etki `NULL`; `economic_loss_amount` için para birimi + fiyat yılı zorunlu.
8. `meteorology_aggregate_statistics`: `is_aggregate_summary = TRUE`, `can_generate_event_level_records = FALSE` (MGM yıllık toplamları).
9. `meteorology_event_observation_coverage`: `negative_labels_generated = FALSE`, `absence_of_record_means_zero_events = FALSE`.
10. `meteorology_event_quality`: 15 boyutlu kalite kapısı sonuçları.
11. `meteorology_station_event_links`: `proves_tornado_or_event = FALSE`, `usable_as_historical_forecast_feature = FALSE`.
