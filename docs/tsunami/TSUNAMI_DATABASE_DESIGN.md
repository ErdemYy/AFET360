# AFET360 — Tsunami Veritabanı Tasarımı (`TSUNAMI_DATABASE_DESIGN.md`)

**Migration Revizyonları:** `ts_0001_foundation` → `ts_0002_ts0r_hardening` → `ts_0003_ts1_coastal_bathymetry` (additive)
**Down Revision Zinciri:** `av_0009_model_verification` → `ts_0001_foundation` → `ts_0002_ts0r_hardening` → `ts_0003_ts1_coastal_bathymetry`
**Şema:** `tsunami` (ayrı izole şema — mevcut `science`, `operational`, `meteorology`, `drought`, `avalanche` şemalarında sıfır değişiklik)
**Toplam Tablo Sayısı:** **`24`** (`13` TSUNAMI-0 + `1` TSUNAMI-0R + `10` TSUNAMI-1) · **BYTEA Sütun Sayısı:** **`0`** · **GiST İndeksi:** **`3`** (`tsunami_coastal_units`, `tsunami_coastal_segments`, `tsunami_marine_systems`)
**Uygulama Rolü İzni:** `afet360_app` yalnızca `USAGE ON SCHEMA tsunami` ve 24 tablo üzerinde **`SELECT`** yetkisine sahiptir (`INSERT`/`UPDATE`/`DELETE` yok).

## 1. Tablo Kataloğu (13 Tablo)

| # | Tablo Adı (`tsunami.*`) | Amaç | Kritik Bütünlük Kısıtları |
| --- | --- | --- | --- |
| 1 | `tsunami_source_registry` | Fail-closed veri kaynağı sicili | Lisans ve izin allowlist `CHECK` kısıtları |
| 2 | `tsunami_dataset_revisions` | Sürüm ve SHA-256 manifest revizyonları | `UNIQUE (source_id, dataset_revision)`, `is_synthetic` ayrımı |
| 3 | `tsunami_variable_registry` | 28 fiziksel değişken sicili | Zorunlu `vertical_datum` enum `CHECK` |
| 4 | `tsunami_method_registry` | 13 fiziksel/sayısal yöntem sicili | `official_warning_allowed = FALSE`, `early_warning_substitution_prohibited = TRUE` |
| 5 | `tsunami_coastal_units` | 81 il ve 7 kıyı/kaynak sistemi coğrafi birimleri | `GEOMETRY(MultiPolygon, 4326)` + GiST; iç illere sıfır risk/güvenli ataması yasak |
| 6 | `tsunami_data_coverage` | 4 ayrı kapsama katmanı muhasebesi | Ulusal kapsam / gerçek veri / pilot / bilimsel model ayrımı |
| 7 | `tsunami_historical_events` | 20 alanlı kanonik tarihsel tsunami olayları | Kaba tarihte yapay UTC yasağı, deprem-only doğrulama yasağı, `auto_merged = FALSE`, negatif gözlem yasağı |
| 8 | `tsunami_source_observations` | Mareograf ve saha tırmanma kaynak gözlemleri | Zorunlu `vertical_datum`, `wave_height_m >= wave_amplitude_m`, `qc_status` |
| 9 | `tsunami_readiness_assessments` | Bilimsel hazırlık değerlendirmeleri | Tüm uyarı/tahmin/kayıp bayrakları `FALSE` `CHECK` kısıtı |
| 10 | `tsunami_provenance_records` | Dış dosya URI ve SHA-256 metadata'sı | Sıfır `BYTEA`; `file_bytes >= 0` |
| 11 | `tsunami_data_quality` | Kaynak ve boyut bazlı kalite değerlendirmeleri | FK `tsunami_source_registry` |
| 12 | `tsunami_limitations_register` | Yapısal bilimsel sınırlamalar sicili | Önem derecesi ve giderim fazı |
| 13 | `tsunami_cross_hazard_handoffs` | 4 salt okunur çapraz afet handoff sözleşmesi | `runtime_modification_to_source = FALSE` `CHECK` |

## 2. Güvenli Downgrade ve İzolasyon

- `downgrade()` yalnızca `afet360_test_*` öneki taşıyan ve Alembic `isolated_database` özelliğiyle eşleşen izole test veritabanlarında ve `tsunami_historical_events` tablosu boşken çalışır.
- Kalıcı kullanıcı veritabanına dokunulmaz.
