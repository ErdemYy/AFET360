# AFET360 — AVALANCHE-0R Veritabanı, API ve Altyapı QA Raporu (`AVALANCHE_0R_DATABASE_API_QA_REPORT`)

**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`  
**Kapsam:** `av_0001_foundation.{py,sql}`, `apps/api/afet360_api/avalanche/routes.py`, `compose.yaml`  
**Kalıcı Kullanıcı DB Değişikliği:** `0` (migration geçmişi değiştirilmedi)

## 1. 12 Tablo Denetimi (`av_0001_foundation`)

Mevcut 12 `avalanche.*` tablosu foreign key, gerçek/sentetik ayrımı, SHA-256 formatı, zaman aralığı, negatif boyut, sonlu fiziksel değerler ve read-only rol erişimi açısından denetlendi:

| Tablo | Mevcut Durum | `av_0002_national_terrain` Additive Güçlendirme Planı |
| --- | --- | --- |
| `avalanche_source_registry` | `license_status` ve `acquisition_permission` CHECK mevcut | `authentication_status`, `terms_acceptance_status` kolonları ve 7 boyutlu fail-closed CHECK parity eklenecek |
| `avalanche_dataset_revisions` | `source_id` FK, `is_synthetic` mevcut | `sha256_manifest ~ '^[0-9a-f]{64}$'` CHECK eklenecek |
| `avalanche_variable_registry` | `valid_min`/`valid_max` kolonları mevcut | `isfinite(valid_min)` / `isfinite(valid_max)` ve `valid_min <= valid_max` CHECK eklenecek |
| `avalanche_spatial_domains` | `research_status` CHECK mevcut | `area_km2 > 0` ve `isfinite(area_km2)` CHECK eklenecek |
| `avalanche_historical_events` | Temel koordinat/kanıt CHECK mevcut | `avalanche_dataset_revisions(source_id, source_revision)` FK, kaba zaman kolonları (`event_year`, `event_month`, `event_season_label`), `has_verified_polygon_geometry`, `source_license_cleared_for_training`, `training_target_problem` ve tam Python/SQL eğitim uygunluğu CHECK parity eklenecek |
| `avalanche_research_runs` | `is_synthetic` ve resmî uyarı yasağı CHECK mevcut | `completed_at_utc >= started_at_utc` CHECK eklenecek |
| `avalanche_acquisition_manifests` | `0 <= transfer_bytes <= budget_cap_bytes` mevcut | `budget_cap_bytes >= 0`, `asset_count >= 0`, `manifest_sha256` 64-hex CHECK eklenecek |
| `avalanche_observation_asset_metadata` | `0 BYTEA`, FK'lar ve `is_synthetic` mevcut | `valid_end_utc >= valid_start_utc`, `file_bytes >= 0`, `sha256` 64-hex CHECK eklenecek |
| Diğer 4 tablo (`method_registry`, `data_quality`, `readiness_assessments`, `cross_hazard_handoffs`) | Tüm temel kısıtlar ve `afet360_app` yalnız `SELECT` yetkisi doğrulandı | Korunur |

## 2. 11 Salt Okunur GET Endpoint Denetimi (`routes.py`)

- 11/11 route yalnız `GET` yöntemini destekler (`POST`/`PUT`/`PATCH`/`DELETE` = `0`).
- `_count_avalanche_table()` içine açık tablo adı allowlist'i (`_ALLOWED_AVALANCHE_TABLES`) eklendi.
- `SET LOCAL statement_timeout = '5000ms'` her sorguda zorunlu.
- Statik kayıt defteri metadata'sı ile gerçek veritabanı satır sayısı (`persisted_record_count`, `database_status: CONNECTED_EMPTY | CONNECTED_POPULATED`) açıkça ayrı raporlanır.
- Veritabanı erişilemediğinde HTTP `503` (`Database unavailable`) döner.

## 3. `compose.yaml` `max_locks_per_transaction=256` Doğrulaması

- **Gerekçe:** `46921a8` commit'inde çoklu afet şemaları (`science`, `operational`, `meteorology`, `drought`, `avalanche` — toplam 100+ tablo ve indeks) tek işlemde `alembic upgrade` / `DROP SCHEMA CASCADE` / `pg_dump` sırasında PostgreSQL varsayılan `64` kilit limitini aştığı için `256`'ya yükseltilmiştir.
- **Kaynak Etkisi:** `max_connections=32`, `max_prepared_transactions=0` altında kilit tablosu boyutu `256 * 32 = 8.192` slot (~`2,4 MiB`, `768 MiB` konteyner bellek sınırının `%0,31`'i).
- **Güvenlik Etkisi:** Hiçbir kimlik doğrulama, ağ, port (`127.0.0.1:55432`) veya rol yetkisi gevşetilmemiştir.
