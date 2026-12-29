# AFET360 — LIVE-2 Frontend Devir Belgesi (Codex Handoff)

**Tarih:** 29 Aralık 2026  
**Hedef Ajan:** Codex (Frontend / UI/UX)  
**Bağlayıcı Görsel Referans:** Onaylanmış Birleşik Frontend Tasarımı (PR #67 `468746b89e12e06c48a39b3094c77d0cf441e18a`, `USER_VISUAL_ACCEPTED`)  
**Durum:** **`READY_FOR_LIVE2_FRONTEND_WITH_LIMITATIONS`** (`apps/web/` bu fazda **0** değişiklikle korundu)

---

## 1. Gerçek Salt Okunur API Sözleşmeleri

Tüm uç noktalar `GET` salt okunurdur; Next.js BFF proxy üzerinden same-origin sunulmalı, gerçek kayıt yoksa `CONNECTED_EMPTY` dürüstçe gösterilmelidir:

1. **Canlı Deprem Haritası:** `GET /api/v1/live/earthquakes?min_magnitude=&min_lat=&max_lat=&min_lon=&max_lon=&start_utc=&end_utc=&limit=50&offset=0`
   - Alanlar: `provider_event_id`, `current_revision_id`, `revision_count`, `place`, `latitude`, `longitude`, `depth_km`, `magnitude`, `mag_type`, `event_time_utc`, `publication_time_utc`, `revision_available_at_utc`, `retrieval_time_utc`, `qc_status`, `is_late_arriving`.
   - Revizyon geçmişi çekmecesi: `GET /api/v1/live/observations/{id}/revisions`.
   - Zorunlu bilimsel etiket: *"Gerçek zamanlı deprem olayı tespiti (USGS ComCat) — deprem tahmini veya resmî erken uyarı değildir."* (`earthquake_prediction_active=false`, `official_warning=false`).
2. **Meteorolojik Gözlem ve Sağlayıcı Tahmin Görünümü:** `GET /api/v1/live/meteorology/forecasts?location_key=&start_utc=&end_utc=&limit=50&offset=0`
   - Alanlar: `location_key` (`TR_ANKARA_PILOT`, `TR_ISTANBUL_PILOT`, `TR_IZMIR_PILOT`, `TR_MUGLA_PILOT`, `TR_ERZURUM_PILOT`), `valid_time_utc`, `temperature_2m_degc`, `relative_humidity_2m_pct`, `wind_speed_10m_kmh`, `wind_direction_10m_deg`, `precipitation_mm`, `provider_model_version`, `strict_as_of_eligible`, `provider_forecast_not_afet360_model`.
   - Zorunlu sınırlama etiketi: *"Dış sağlayıcı tahmini (Open-Meteo, 5 pilot nokta — ulusal grid ve AFET360 modeli değildir; `MODEL_NOT_TRAINED`, `NOT_CALIBRATED`, `strict_as_of_eligible=false`)."*
3. **Deniz Seviyesi Kaynakları:** `GET /api/v1/live/sea-level/availability?limit=50` ve gerçek seri için `GET /api/v1/live/observations?source_id=ts_ioc_slsmf_stations&record_type=OBSERVATION&limit=50`.
   - İstasyon kataloğu (`station_catalog_status`, `station_catalog_count`) ile gerçek mareograf ölçümleri (`sea_level_measurements_status`, `sea_level_measurement_count`) ayrı rozetlerde gösterilmelidir.
4. **Veri Tazeliği:** `GET /api/v1/live/freshness`
   - 8 ayrı zaman alanını (`last_successful_http_retrieval_utc`, `last_accepted_observation_utc`, `last_provider_publication_utc`, `last_data_revision_utc`, `current_observation_age_seconds`, `forecast_valid_time_utc`, `provider_latency_seconds`, `scheduler_heartbeat_utc`) ve `evaluated_at_utc` bilgisini gösterir.
5. **Kaynak Sağlık Durumları:** `GET /api/v1/live/sources/health` ve `GET /api/v1/live/scheduler/jobs`
   - Üç ekseni ayrı gösterir: `source_availability_status`, `data_freshness_status`, `data_coverage_status`; ayrıca `circuit_state`, `consecutive_failures`, `next_run_at_utc`.
6. **Son Güncelleme Zamanı ve Edinim Geçmişi:** `GET /api/v1/live/retrievals/latest` ve `GET /api/v1/live/acquisitions/history`.
7. **Edinim Kapsamı ve Sınırlamalar:** `GET /api/v1/live/coverage`, `GET /api/v1/live/adapters/readiness` ve `GET /api/v1/live/status`.

## 2. LIVE-2 İçin Korunacak Sınırlar

- Mevcut 68 afet ekranının onaylı tasarımı ve navigasyonu korunur.
- `official_warning=false`, `forecast_active=false`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED` ve `live_scheduler_active=false` (varsayılan kapalı) durumları kullanıcıya şeffaf sunulur.
- Kısıtlı/kimlik doğrulamalı kaynaklar (AFAD, KOERI, MGM, DSİ, GloFAS, GPM IMERG, NASA FIRMS) kilitli/fail-closed olarak gösterilir; sahte veri veya sahte "canlı" rozeti üretilmez.
