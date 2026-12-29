# AFET360 — LIVE-1 Ortak Canlı Veri API Sözleşmesi

**Tarih:** 29 Aralık 2026  
**Toplam OpenAPI GET:** **756** (`742` mevcut çoklu afet + `6` LIVE-0 + `8` eklemeli LIVE-1; **0** mutasyon endpoint'i)  
**Güvenlik:** Salt okunur (`GET`), `afet360_app` SELECT-only, sınırlı sayfalama (`limit <= 200`), bbox ve zaman aralığı doğrulaması (`422`), kapalı DB'de gerçek `503`, bilinmeyen gözlem kimliğinde `404`.

---

## 1. Korunan 6 LIVE-0 Endpoint'i (Dinamik Tazelik ile Güncellendi)

| Metod & Yol | Açıklama |
| --- | --- |
| `GET /api/v1/live/status` | Genel canlı motor durumu (`live_engine_version="LIVE-1"`, `live_scheduler_active=false`, `forecast_active=false`, `official_warning=false`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`) |
| `GET /api/v1/live/sources/health` | 30 kaynağın 3 eksenli sağlığı (`source_availability_status`, `data_freshness_status`, `data_coverage_status`, devre kesici, transfer) |
| `GET /api/v1/live/retrievals/latest` | Son başarılı HTTP edinimleri, watermark, ETag, `last_run_was_not_modified` |
| `GET /api/v1/live/freshness` | İstek anında güncel UTC üzerinden dinamik hesaplanan 8 zaman alanı ve kaynak bazlı tazelik eşikleri |
| `GET /api/v1/live/coverage` | Afet ve kaynak bazlı kapsama durumu + zamanlama politikaları |
| `GET /api/v1/live/audit` | Son edinim koşuları denetim özeti (`limit=1..200`) |

## 2. Yeni Eklemeli 8 LIVE-1 Endpoint'i

| Metod & Yol | Sorgu Parametreleri | Bilimsel Sınır / Hata Sözleşmesi |
| --- | --- | --- |
| `GET /api/v1/live/observations` | `hazard_module`, `source_id`, `record_type`, `min_lat`, `max_lat`, `min_lon`, `max_lon`, `start_utc`, `end_utc`, `limit`, `offset` | Boşta `CONNECTED_EMPTY` (sahte ölçüm yok), ters bbox/zaman `422`, kapalı DB `503` |
| `GET /api/v1/live/observations/{observation_id}/revisions` | `limit` | Append-only revizyon geçmişi (`is_out_of_order`, `is_late_arriving`); bulunamazsa `404` |
| `GET /api/v1/live/earthquakes` | `min_magnitude`, bbox, zaman aralığı, `limit`, `offset` | `data_role="LIVE_EVENT_DETECTION"`, `earthquake_prediction_active=false`, `official_warning=false` |
| `GET /api/v1/live/meteorology/forecasts` | `source_id`, `location_key`, bbox, zaman aralığı, `limit`, `offset` | `provider_forecast_not_afet360_model=true`, `pilot_scope="LIMITED_PILOT_POINTS_NOT_NATIONAL_GRID"`, `strict_as_of_eligible=false` |
| `GET /api/v1/live/sea-level/availability` | `limit` | İstasyon kataloğu (`station_catalog_count`) ile gerçek deniz seviyesi ölçüm serisini (`sea_level_measurement_count`, `AVAILABLE`/`NOT_AVAILABLE`) kesin ayırır |
| `GET /api/v1/live/acquisitions/history` | `source_id`, `outcome_status`, `start_utc`, `end_utc`, `limit`, `offset` | Koşular + değişmez `manifest_sha256` ve başarısız/retry byte muhasebesi |
| `GET /api/v1/live/scheduler/jobs` | `hazard_module` | Kalıcı iş durumları (`next_run_at_utc`, `heartbeat_utc`, `circuit_state`) ve `worker_leases` |
| `GET /api/v1/live/adapters/readiness` | `hazard_module` | 30 kaynak adaptör hazırlığı (`firms_map_key_requires_user_approval=true`, `large_archive_download_disabled=true`) |
