# AFET360 — Çığ Araştırma Modülü Veritabanı Tasarımı (`AVALANCHE_DATABASE_DESIGN`)

**Migration Revision:** `av_0001_foundation` (`18 <= 32` karakter)  
**Down Revision:** `dr_0010_forecast_verification`  
**Şema:** `avalanche` (mevcut `science`, `operational`, `meteorology` ve `drought` şemalarına sıfır değişiklik)  
**Kalıcı Kullanıcı Veritabanı Durumu:** Migration yerel kalıcı kullanıcı veritabanına **uygulanmamıştır**; yalnızca izole test veritabanı ve CI hattında doğrulanır.

## 1. Migration Zinciri Doğrulaması

```text
... -> met_0009_verification
    -> dr_0001_foundation -> ... -> dr_0010_forecast_verification
    -> av_0001_foundation  (AVALANCHE-0)
```

## 2. Güvenlik ve Bilimsel Bütünlük İlkeleri

- **Ayrı Şema:** Tüm tablolar `avalanche.*` altında oluşturulur; diğer modüllerin tabloları kopyalanmaz ve değiştirilmez.
- **Sıfır `BYTEA` Raster:** Büyük raster veya NetCDF/GeoTIFF ikili verileri veritabanında saklanmaz; yalnızca `storage_uri`, `file_bytes` ve `sha256` metadata'sı tutulur.
- **Fail-Closed Lisans ve İzin Kısıtları (`CHECK`):** `avalanche_source_registry` tablosunda `production_ingestion_eligible = TRUE` yalnızca izinli lisans sınıfları ve `acquisition_permission <> 'BLOCKED_PERMISSION_REQUIRED'` koşuluyla mümkündür.
- **Tarihsel Olay Kanıt Kısıtları (`CHECK`):**
  - `chk_av_event_coords_pair`: Enlem ve boylam ya birlikte bulunur ya da birlikte `NULL` olur.
  - `chk_av_event_no_fabricated_time`: `event_time_precision = 'UNKNOWN'` iken `event_time_utc` dolu olamaz.
  - `chk_av_event_no_fabricated_coords`: `geometry_type = 'UNKNOWN'` iken koordinat dolu olamaz.
  - `chk_av_event_verified_for_training`: Doğrulanmamış (`UNVERIFIED_REPORT`, `DISPUTED`, `METADATA_ONLY_UNACQUIRED`) veya sentetik (`is_synthetic = TRUE`) kayıtlar `training_label_eligible = TRUE` olamaz.
- **Resmî Uyarı ve Yabancı Eşik Kısıtları (`CHECK`):** `official_avalanche_warning = FALSE`, `operational_avalanche_forecast = FALSE`, `forecast_active = FALSE` ve `foreign_threshold_prohibited_as_official_tr = TRUE` veritabanı düzeyinde zorlanır.
- **Asgari Yetki (`afet360_app`):** Uygulama rolüne yalnız `USAGE ON SCHEMA avalanche` ve 12 tablo için `SELECT` yetkisi verilir (`INSERT`/`UPDATE`/`DELETE` yok).

## 3. Tablo Kataloğu (12 Additive Tablo)

1. `avalanche.avalanche_source_registry` — Fail-closed veri kaynakları, lisans, erişim ve yeniden dağıtım izinleri.
2. `avalanche.avalanche_dataset_revisions` — Kaynak sürümleri ve SHA-256 manifest izleri.
3. `avalanche.avalanche_variable_registry` — 24+ fiziksel değişken, birimler ve eşdeğer olmama kuralları.
4. `avalanche.avalanche_method_registry` — Bilimsel yöntemler, literatür DOI/URL ve yabancı eşik koruyucusu.
5. `avalanche.avalanche_spatial_domains` — 81 il ve dağlık araştırma zonları (`LOW_PHYSICAL_SUSCEPTIBILITY_CLIMATE_TERRAIN` vs `DATA_INSUFFICIENT_UNASSESSED`).
6. `avalanche.avalanche_historical_events` — Kanonik 10 alanlı tarihsel çığ olayı şeması.
7. `avalanche.avalanche_research_runs` — Sürümlü araştırma çalıştırma kayıtları (gerçek vs sentetik ayrımı).
8. `avalanche.avalanche_data_quality` — Kaynak kalite değerlendirmeleri (`suitable_for_daily_snowpack_stability=FALSE`).
9. `avalanche.avalanche_acquisition_manifests` — Transfer bütçesi ve SHA-256 edinim defteri.
10. `avalanche.avalanche_observation_asset_metadata` — Yerel/harici varlık metadata'sı (0 `BYTEA`).
11. `avalanche.avalanche_readiness_assessments` — Model/kalibrasyon hazırlık ve engel kayıtları.
12. `avalanche.avalanche_cross_hazard_handoffs` — Diğer AFET360 modülleriyle salt okunur devir sözleşmeleri.


## AVALANCHE-1 Additive Migration Güncellemesi (`av_0002_national_terrain`)

- **Revision:** `av_0002_national_terrain` · **Down Revision:** `av_0001_foundation`
- **Bölüm A (AV-0R Parity):** Mevcut `av_0001` tablolarına additive `authentication_status`/`terms_acceptance_status` kolonları, `avalanche_historical_events` için `avalanche_dataset_revisions` FK + kaba zaman/poligon/lisans/eğitim uygunluğu CHECK parity, SHA-256 regex, sonlu değer ve negatif boyut kısıtları eklenmiştir.
- **Bölüm B (10 Yeni Tablo — Toplam 22 `avalanche.*` Tablosu):** `avalanche_provinces`, `avalanche_mountain_domains`, `avalanche_terrain_tiles`, `avalanche_province_tile_crosswalk`, `avalanche_terrain_derivatives`, `avalanche_land_cover_summaries`, `avalanche_province_terrain_summaries`, `avalanche_artifact_provenance`, `avalanche_coverage_assessments`, `avalanche_terrain_qa_runs`.
- **Güvenlik:** `0 BYTEA`, `afet360_app` yalnız `USAGE` ve `SELECT` (22/22 tablo); kalıcı kullanıcı DB'sine uygulanmamıştır.


## AVALANCHE-2 Veritabanı Şema Güncellemesi (`av_0003_historical_inventory`)

- **Revision:** `av_0003_historical_inventory` (`down_revision = av_0002_national_terrain`).
- **Eklenen 10 Additive Tablo (toplam `32` avalanche tablosu):** `avalanche_event_source_records`, `avalanche_event_evidence`, `avalanche_event_reconciliation`, `avalanche_event_revisions`, `avalanche_event_uncertainty`, `avalanche_event_terrain_matches`, `avalanche_event_impacts`, `avalanche_event_aggregate_statistics`, `avalanche_event_coverage_summaries`, `avalanche_event_label_readiness`.
- **Korunan Sözleşmeler:** Mevcut `avalanche_historical_events` çoğaltılmadan korundu; `0 BYTEA`; `afet360_app` yalnız `SELECT`; SQL `CHECK` kısıtları belirsiz auto-merge, uydurma koordinat, sahte negatif etiket ve yerleşim merkezinden başlangıç eğimi üretimini engeller.


## AVALANCHE-3 Veritabanı Şema Genişlemesi (`av_0004_snow_observations`, 27 Aralık 2026)

- **Migration:** `av_0004_snow_observations` (`down_revision = av_0003_historical_inventory`), `+12` additive tablo (**`44`** toplam `avalanche` tablosu): `avalanche_snow_source_products`, `avalanche_snow_satellite_scenes`, `avalanche_snow_observation_assets`, `avalanche_snow_cover_summaries`, `avalanche_snow_climatology`, `avalanche_snow_swe_summaries`, `avalanche_snow_elevation_bands`, `avalanche_snowline_estimates`, `avalanche_wet_snow_feasibility`, `avalanche_snow_source_comparisons`, `avalanche_snow_data_quality`, `avalanche_snow_historical_matches`.
- **Güvenlik & Bütünlük:** `0 BYTEA`, `afet360_app` yalnız `USAGE` + `SELECT`, izole test DB downgrade koruması, `chk_av3_cov_null_when_zero_valid`, `chk_av3_swe_guards`, `chk_av3_sl_no_lowest_pixel_claim`, `chk_av3_s1_no_fake_debris`, `chk_av3_cmp_not_ground_truth`, `chk_av3_hm_settlement_not_release`.
- **Doğrulama:** İzole `postgis/postgis:17-3.6` üzerinde `upgrade -> downgrade -> upgrade` parity, SHA-256 doğrulamalı transactional import, idempotent 2. import ve `afet360_app` write-block **PASS**.


## AVALANCHE-4 Veritabanı Şema Genişlemesi (`av_0005_release_susceptibility`, 27 Aralık 2026)

- **Migration:** `av_0005_release_susceptibility` (`down_revision = av_0004_snow_observations`), `+12` additive tablo (**`56`** toplam `avalanche` tablosu): `avalanche_pra_method_registry`, `avalanche_pra_parameter_sets`, `avalanche_pra_terrain_features`, `avalanche_pra_scenarios`, `avalanche_pra_input_coverage`, `avalanche_pra_release_candidates`, `avalanche_pra_susceptibility_summaries`, `avalanche_pra_province_summaries`, `avalanche_pra_sensitivity_analysis`, `avalanche_pra_scientific_validation`, `avalanche_pra_artifacts`, `avalanche_pra_limitations`.
- **Güvenlik & Bütünlük:** `0 BYTEA`, `afet360_app` yalnız `USAGE` + `SELECT`, izole test DB downgrade koruması, `chk_av4_method_not_validated`, `chk_av4_param_not_prob`, `chk_av4_feat_no_wind_loading`, `chk_av4_cand_guards`, `chk_av4_sum_guards`, `chk_av4_val_no_settlement_labels`.
- **Kalıcı Kullanıcı DB:** Dokunulmadı; migration/recovery/read-only doğrulaması izole test veritabanında yürütülür.


## AVALANCHE-5 Eklemeli Migration: `av_0006_dynamic_triggers` (`56 -> 68` Avalanche Tablosu)

- **Revision:** `av_0006_dynamic_triggers` · **down_revision:** `av_0005_release_susceptibility` · **0 `BYTEA`** · **`afet360_app` yalnız `USAGE` ve `SELECT`**.
- **12 Yeni Tablo:** `avalanche_trigger_source_revisions`, `avalanche_trigger_hourly_observations`, `avalanche_trigger_snowfall_windows`, `avalanche_trigger_temperature_transitions`, `avalanche_trigger_wind_observations`, `avalanche_trigger_wind_snow_indicators`, `avalanche_trigger_rain_on_snow_episodes`, `avalanche_trigger_dynamic_indicators`, `avalanche_trigger_pra_weather_crosswalk`, `avalanche_trigger_historical_matches`, `avalanche_trigger_temporal_provenance`, `avalanche_trigger_data_quality`.
- Kalıcı kullanıcı DB'sine uygulanmamıştır; downgrade yalnızca izole `afet360_test_*` DB'de izin verilir.


## AVALANCHE-6 Eklemeli Şema (`av_0007_runout_modeling` — 12 Yeni Tablo, Toplam 80 Tablo)

`av_0006_dynamic_triggers` üzerine eklemeli olarak `avalanche` şemasında `12` yeni tablo (`0 BYTEA`, `afet360_app` yalnız `USAGE` + `SELECT`, `is_synthetic` ve `is_superseded` ayrımı, PostGIS `GIST` indeksli) tanımlanmıştır:
1. `avalanche_runout_methods`
2. `avalanche_runout_scenarios`
3. `avalanche_runout_tracks` (`GEOMETRY(LineString, 4326)`)
4. `avalanche_runout_envelopes` (`GEOMETRY(Geometry, 4326)`, FK → `tracks`, `scenarios`)
5. `avalanche_runout_terrain_profiles` (FK → `tracks`)
6. `avalanche_runout_pilot_summaries`
7. `avalanche_runout_provincial_summaries`
8. `avalanche_runout_boundary_censoring`
9. `avalanche_runout_dynamic_solver_readiness`
10. `avalanche_runout_validation_readiness`
11. `avalanche_runout_data_quality`
12. `avalanche_runout_artifacts`


## AVALANCHE-7 Additive Şema (`av_0008_exposure_research` — 12 Yeni Tablo → 92 Toplam)

- **Revision:** `av_0008_exposure_research` (`down_revision = av_0007_runout_modeling`)
- **Yeni Tablolar (`avalanche` şeması):** `avalanche_exposure_source_revisions`, `avalanche_exposure_buildings`, `avalanche_exposure_settlements`, `avalanche_exposure_roads`, `avalanche_exposure_infrastructure`, `avalanche_exposure_population_estimates`, `avalanche_exposure_scenario_comparisons`, `avalanche_exposure_pilot_summaries`, `avalanche_exposure_provincial_summaries`, `avalanche_exposure_historical_overlays`, `avalanche_exposure_data_quality`, `avalanche_exposure_artifacts`.
- **Güvenlik ve Bütünlük:** `0 BYTEA`, PostGIS `geometry(Geometry, 4326)` + GIST spatial indeksleri, `source_revision_id` FK, `artifact_sha256`, `is_synthetic`, `afet360_app` yalnız `SELECT`.


## AVALANCHE-8 Şema Uzantısı (`av_0009_model_verification`, 12 Ek Tablo → 104 Toplam)

- **Revision:** `av_0009_model_verification` (`down_revision = av_0008_exposure_research`).
- **Eklenen 12 Tablo (`0 BYTEA`, `afet360_app` SELECT-only, `is_synthetic` ve `is_superseded` ayrımı):**
  1. `avalanche.avalanche_verification_definitions`
  2. `avalanche.avalanche_validation_datasets`
  3. `avalanche.avalanche_eligible_event_labels`
  4. `avalanche.avalanche_negative_label_evidence`
  5. `avalanche.avalanche_baseline_methods`
  6. `avalanche.avalanche_temporal_splits`
  7. `avalanche.avalanche_spatial_splits`
  8. `avalanche.avalanche_verification_results`
  9. `avalanche.avalanche_verification_uncertainty`
  10. `avalanche.avalanche_calibration_readiness`
  11. `avalanche.avalanche_model_readiness_matrix`
  12. `avalanche.avalanche_prospective_capture_contracts`


## AVALANCHE-9 Nihai Veritabanı ve Migration Doğrulaması (27 Aralık 2026)

- **Migration Zinciri:** `dr_0010_forecast_verification` → `av_0001_foundation` → `av_0002_national_terrain` → `av_0003_historical_inventory` → `av_0004_snow_observations` → `av_0005_release_susceptibility` → `av_0006_dynamic_triggers` → `av_0007_runout_modeling` → `av_0008_exposure_research` → **`av_0009_model_verification`** (tek head; AV-9'da yeni migration eklenmedi).
- **Şema Özeti:** `104` tablo, `0` `BYTEA` sütunu, `7` PostGIS `GiST` mekânsal indeksi, `47` foreign key kısıtı, tüm `9/9` revizyonda `afet360_app` yalnız `SELECT` yetkisi (`INSERT` izole `afet360_test_av9` PostGIS üzerinde `insert_blocked=True` ile doğrulandı).
- **Güvenli Importer:** `scripts/avalanche_av9_artifact_importer.py` varsayılan `DRY_RUN`, `afet360_test_*` zorunlu izolasyon kilidi, `8/8` aktif artifact SHA-256 doğrulaması, idempotent aktarım ve atomik rollback ile doğrulandı.
