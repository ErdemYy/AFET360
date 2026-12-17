# AFET360 — Meteoroloji Veritabanı Tasarımı ve Migration Stratejisi (MET-0)

**MET-0 Uygulama Durumu:** `DESIGN_ONLY_NO_MET0_MIGRATION` (kalıcı kullanıcı DB'sine migration/write yapılmamıştır; mevcut `main` Alembic head `0010_terrain_raster_foundation` korunmuştur).

---

## 1. Şema ve Namespace Stratejisi

- **PostgreSQL Şeması:** `meteorology` (mevcut `science` ve `operational` şemalarına paralel, yetki ayrımıyla `afet360_app` yalnız `SELECT`).
- **Büyük Raster Yasağı:** Büyük GRIB2, NetCDF ve Zarr/COG raster dosyaları **asla PostgreSQL `bytea` sütununda saklanmaz**. Veritabanı yalnız değişmez SHA-256 dosya özeti, göreli/güvenli yerel yol, CRS, bounding box, zaman aralığı, değişken listesi ve provenance metadata'sını tutar.
- **Bağımsız Afet Migration Zincirleri ve Gelecek Merge-Heads Stratejisi:**
  - Mevcut `main` head: `0010_terrain_raster_foundation`.
  - Flood (`fl_*`), Landslide (`ls_*`), Earthquake (`eq_*`) ve gelecekteki Meteorology (`met_0001_*`) migration zincirleri kendi prefix'li revision ID'leri ve ayrı şema/tablo adlarıyla çakışmasız dallanır.
  - Platform entegrasyonunda `alembic merge heads` ile tek bir doğrulanmış merge revision altında birleştirilir; MET-0'da henüz kalıcı tablo ihtiyacı bulunmadığından gereksiz migration dalı açılmamıştır.

---

## 2. Planlanan 12 Foundation ve Operasyonel Araştırma Tablosu (MET-1+)

| Tablo Adı (`meteorology.*`) | Amaç | Planlanan Faz | Temel Değişmezler / Kısıtlar |
| --- | --- | --- | --- |
| `meteorology_source_registry` | Kaynak ve lisans fail-closed sicili | MET-1 | `production_ingestion_eligible=false` fail-closed `CHECK` |
| `meteorology_source_revisions` | Sürüm, SHA-256, yayın/erişim kanıtı | MET-1 | Değişmez (immutable) append-only kayıt |
| `meteorology_variable_registry` | 27+ fiziksel değişken ve birim/birikim sözleşmesi | MET-1 | `valid_min < valid_max`, normalize birim sabit |
| `meteorology_observations` | İstasyon (NOAA ISD/GHCN-D, izinli MGM) ölçümleri | MET-1 / MET-2 | `timestamptz` UTC, `SRID 4326`, kalite bayrağı zorunlu |
| `meteorology_grid_assets` | NetCDF/GRIB2/COG yerel artefakt manifesti | MET-1 | Yalnız metadata + SHA-256 (`bytea` yasak) |
| `meteorology_climatology_assets` | 1991–2020 normal ve ETCCDI yüzdelik artefaktları | MET-3 | `baseline_period`, `baseline_frozen` metadata |
| `meteorology_extreme_events` | Kanonik fiziksel şiddetli hava olayları | MET-2 | `occurrence_date_precision`, `reporting_bias_note` |
| `meteorology_event_source_records` | Kaynak düzeyi ham bildirimler ve duplicate bağları | MET-2 | `is_aggregate_summary` koordinat yasağı |
| `meteorology_forecast_runs` | NWP/Ensemble koşu metadata'sı (7 zaman alanı) | MET-8 | `issue >= init`, `pub >= issue`, `as_of_eligible` `CHECK` |
| `meteorology_forecast_assets` | NWP/Ensemble GRIB2 altküme dosya manifesti | MET-8 | Yalnız metadata + SHA-256 (`bytea` yasak) |
| `meteorology_forecast_verification` | Lead-time bazlı MAE/RMSE/CRPS/Brier/FSS sonuçları | MET-9 | Bağımsız gözlem referansı zorunlu |
| `meteorology_data_quality` | Eksiklik, karantina ve fiziksel sınır ihlali kayıtları | MET-1+ | Ham gövde / gizli hata metni saklanmaz |


## MET-1 Güncellemesi (2026-12-16)
- `met_0001_foundation` (`down_revision = 0010_terrain_raster_foundation`) additive Alembic migration dosyası (`infrastructure/alembic/versions/met_0001_foundation.{py,sql}`) uygulandı.
- `meteorology` şemasında 12 foundation tablosu, kompozit `(dataset_id, revision)` bütünlüğü, fail-closed lisans allowlist `CHECK` kısıtları, `is_synthetic` ayrımı, `is_downscaling_model = FALSE` ve `auto_merged = FALSE` korumaları ile `afet360_app` salt okunur `SELECT` yetkisi tanımlandı.
- `scripts/quality_recovery.py` içinde `REQUIRED_HEAD = "met_0001_foundation"` ve `meteorology` şema parmak izi güncellendi. Kalıcı kullanıcı DB'sine yazılmadı; doğrulama izole CI PostGIS ortamında yürütülür.


## MET-2 Güncellemesi (2026-12-16)
- `met_0002_historical_inventory` (`down_revision = met_0001_foundation`) additive migration ile `meteorology` şemasına 11 tarihsel olay, etki, doğrulama, duplicate, toplu istatistik, gözlem kapsamı, kalite ve istasyon-olay bağlantı tablosu eklendi (toplam `23` meteorology tablosu).
- `scripts/quality_recovery.py` içinde `REQUIRED_HEAD = "met_0002_historical_inventory"` güncellendi; `afet360_app` yalnız `SELECT` yetkisi korundu.


## MET-3 Eklemeli Şema (`met_0003_climatology_extremes`)
- **Down revision:** `met_0002_historical_inventory`.
- **9 Yeni Tablo (`meteorology` şeması):** `meteorology_daily_grid_assets`, `meteorology_climatology_runs`, `meteorology_climatology_assets`, `meteorology_extreme_index_definitions`, `meteorology_extreme_index_runs`, `meteorology_extreme_index_assets`, `meteorology_regional_summaries`, `meteorology_station_climatology`, `meteorology_climatology_quality`.
- Büyük NetCDF/GeoTIFF rasterları `bytea` olarak gömülmez; `relative_asset_key` + `sha256` saklanır; `afet360_app` yalnız `SELECT` yetkisine sahiptir.


## MET-7 Şema Uzantısı (`met_0007_winter_atmosphere`, 2026-12-16)
`met_0006_convective_environments` üzerine eklemeli 10 yeni tablo eklenmiştir (`BYTEA` yok, `afet360_app` yalnızca `SELECT`):
`meteorology_snow_observation_summaries`, `meteorology_snow_research_episodes`, `meteorology_present_weather_records`, `meteorology_visibility_research_runs`, `meteorology_winter_weather_candidates`, `meteorology_precipitation_phase_profiles`, `meteorology_dust_case_studies`, `meteorology_atmospheric_dust_assets`, `meteorology_avalanche_feature_handoffs`, `meteorology_winter_atmosphere_quality`.
İzole test veritabanı downgrade koruması (`afet360_test_*`) ve `MODEL_NOT_TRAINED` / `official_warning = FALSE` / `avalanche_susceptibility_score IS NULL` `CHECK` kısıtları tanımlanmıştır.


## MET-8 Şema Uzantısı (`met_0008_nwp_ensemble`, 2026-12-16)
`met_0007_winter_atmosphere` üzerine eklemeli 10 yeni tablo eklenmiştir (`BYTEA` yok, `afet360_app` yalnızca `SELECT`):
`meteorology_nwp_model_registry`, `meteorology_forecast_grid_definitions`, `meteorology_forecast_runs`, `meteorology_forecast_assets`, `meteorology_forecast_availability_evidence`, `meteorology_ensemble_members`, `meteorology_ensemble_summaries`, `meteorology_forecast_exceedance_research`, `meteorology_forecast_station_matches`, `meteorology_nwp_quality`.
`forecast_active = FALSE`, `official_warning = FALSE`, `calibration_status = 'NOT_CALIBRATED'`, `is_calibrated_probability = FALSE` ve izole test DB downgrade koruması (`afet360_test_*`) tanımlanmıştır.


## MET-9 Veritabanı Şeması (`met_0009_verification`)

- **Önceki Revision:** `met_0008_nwp_ensemble` → **Yeni Head:** `met_0009_verification` (21 karakter `≤ varchar(32)`).
- **Eklenen 13 Tablo (`meteorology` şeması, `BYTEA` yok, `afet360_app` yalnız `SELECT`):**
  - `meteorology_verification_studies`, `meteorology_verification_packages`, `meteorology_forecast_observation_pairs`, `meteorology_deterministic_verification`, `meteorology_categorical_verification`, `meteorology_ensemble_verification`, `meteorology_brier_scores`, `meteorology_reliability_bins`, `meteorology_rank_histograms`, `meteorology_spread_skill`, `meteorology_baseline_comparisons`, `meteorology_calibration_readiness`, `meteorology_verification_quality`.
- **İzole Downgrade Koruması:** `downgrade()` yalnız `afet360_test_[0-9a-f]{32}` desenli geçici test veritabanlarında çalışır.
