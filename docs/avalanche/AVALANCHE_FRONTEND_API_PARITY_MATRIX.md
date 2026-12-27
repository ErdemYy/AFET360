# AFET360 — Çığ Modülü Frontend API Parite Matrisi (`AVALANCHE_FRONTEND_API_PARITY_MATRIX`)

**Tarih:** 27 Aralık 2026 · **Kaynak:** Çalışan FastAPI `/openapi.json` (otomatik doğrulanmış) · **Toplam Endpoint:** `138` salt okunur `GET` (`0` yazma metodu)
**Genel Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` · **Devir Statüsü:** `READY_FOR_FRONTEND_IMPLEMENTATION_WITH_LIMITATIONS`

## 1. Genel Sözleşme Kuralları

- **Salt Okunur Güvenlik:** Tüm 138 endpoint yalnızca `GET` metodunu kabul eder; uygulama DB rolü `afet360_app` yalnız `SELECT` yetkisine sahiptir.
- **Zaman Aşımı & Hata Davranışı:** Tüm canlı DB sorgularında `5.000 ms` statement timeout; geçersiz query/path parametreleri `HTTP 422`; DB erişim kesintisi `HTTP 503` (`Operational data unavailable`); boş tablo `HTTP 200` (`CONNECTED_EMPTY`, uydurma sıfır yok).
- **Sentetik & Superseded Ayrımı:** `include_synthetic=false` (varsayılan) ve `include_superseded=false` (varsayılan) ile yalnızca gerçek ve aktif (`ACTIVE`) bilimsel revizyonlar döndürülür.

## 2. Tam 138-Endpoint OpenAPI Parite Tablosu

| # | Gerçek Path | Metod | Tür | Path Params | Query Params | Pagination | BBox | Revision / Superseded | Synthetic Filter |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `/api/v1/avalanche/capabilities` | `GET` | `METADATA+DB_COUNT` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 2 | `/api/v1/avalanche/cross-hazard-handoffs` | `GET` | `LIVE_DB_QUERY` | `-` | `limit, offset` | `YES` | `NO` | `NO` | `NO` |
| 3 | `/api/v1/avalanche/data-quality` | `GET` | `LIVE_DB_QUERY` | `-` | `limit, offset` | `YES` | `NO` | `NO` | `NO` |
| 4 | `/api/v1/avalanche/events` | `GET` | `LIVE_DB_QUERY` | `-` | `date_precision, bbox, source_revision, evidence_status, province_code, include_synthetic, limit, offset` | `YES` | `YES` | `YES` | `YES` |
| 5 | `/api/v1/avalanche/events/coverage` | `GET` | `LIVE_DB_QUERY` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 6 | `/api/v1/avalanche/events/data-quality` | `GET` | `METADATA+DB_COUNT` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 7 | `/api/v1/avalanche/events/impacts` | `GET` | `LIVE_DB_QUERY` | `-` | `impact_scope, limit, offset` | `YES` | `NO` | `NO` | `NO` |
| 8 | `/api/v1/avalanche/events/label-readiness` | `GET` | `LIVE_DB_QUERY` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 9 | `/api/v1/avalanche/events/province-summaries` | `GET` | `LIVE_DB_QUERY` | `-` | `limit, offset` | `YES` | `NO` | `NO` | `NO` |
| 10 | `/api/v1/avalanche/events/readiness` | `GET` | `LIVE_DB_QUERY` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 11 | `/api/v1/avalanche/events/reconciliation` | `GET` | `LIVE_DB_QUERY` | `-` | `limit, offset` | `YES` | `NO` | `NO` | `NO` |
| 12 | `/api/v1/avalanche/events/sources` | `GET` | `LIVE_DB_QUERY` | `-` | `province_code, include_synthetic, limit, offset` | `YES` | `NO` | `NO` | `YES` |
| 13 | `/api/v1/avalanche/events/statistics` | `GET` | `LIVE_DB_QUERY` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 14 | `/api/v1/avalanche/events/temporal-distribution` | `GET` | `LIVE_DB_QUERY` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 15 | `/api/v1/avalanche/events/terrain-matches` | `GET` | `LIVE_DB_QUERY` | `-` | `coverage_status, limit, offset` | `YES` | `NO` | `NO` | `NO` |
| 16 | `/api/v1/avalanche/events/{event_id}` | `GET` | `LIVE_DB_QUERY` | `event_id` | `-` | `NO` | `NO` | `NO` | `NO` |
| 17 | `/api/v1/avalanche/events/{event_id}/evidence` | `GET` | `LIVE_DB_QUERY` | `event_id` | `-` | `NO` | `NO` | `NO` | `NO` |
| 18 | `/api/v1/avalanche/events/{event_id}/geometry` | `GET` | `LIVE_DB_QUERY` | `event_id` | `-` | `NO` | `NO` | `NO` | `NO` |
| 19 | `/api/v1/avalanche/exposure/buildings` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, scenario_id, building_category, bbox, include_synthetic, include_superseded, limit, offset` | `YES` | `YES` | `YES` | `YES` |
| 20 | `/api/v1/avalanche/exposure/coverage` | `GET` | `LIVE_DB_QUERY` | `-` | `include_synthetic, include_superseded, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 21 | `/api/v1/avalanche/exposure/data-quality` | `GET` | `LIVE_DB_QUERY` | `-` | `scope_level, include_synthetic, include_superseded, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 22 | `/api/v1/avalanche/exposure/infrastructure` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, scenario_id, infra_category, bbox, include_synthetic, include_superseded, limit, offset` | `YES` | `YES` | `YES` | `YES` |
| 23 | `/api/v1/avalanche/exposure/limitations` | `GET` | `METADATA+DB_COUNT` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 24 | `/api/v1/avalanche/exposure/map-layers` | `GET` | `METADATA+DB_COUNT` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 25 | `/api/v1/avalanche/exposure/overview` | `GET` | `METADATA+DB_COUNT` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 26 | `/api/v1/avalanche/exposure/pilot-summaries` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, include_synthetic, include_superseded, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 27 | `/api/v1/avalanche/exposure/population` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, scenario_id, include_synthetic, include_superseded, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 28 | `/api/v1/avalanche/exposure/province-summaries` | `GET` | `LIVE_DB_QUERY` | `-` | `province_code, include_synthetic, include_superseded, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 29 | `/api/v1/avalanche/exposure/roads` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, scenario_id, transport_category, bbox, include_synthetic, include_superseded, limit, offset` | `YES` | `YES` | `YES` | `YES` |
| 30 | `/api/v1/avalanche/exposure/scenario-comparison` | `GET` | `LIVE_DB_QUERY` | `-` | `starting_zone_group, include_synthetic, include_superseded, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 31 | `/api/v1/avalanche/exposure/scenarios` | `GET` | `METADATA+DB_COUNT` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 32 | `/api/v1/avalanche/exposure/settlements` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, scenario_id, bbox, include_synthetic, include_superseded, limit, offset` | `YES` | `YES` | `YES` | `YES` |
| 33 | `/api/v1/avalanche/exposure/sources` | `GET` | `METADATA+DB_COUNT` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 34 | `/api/v1/avalanche/geography` | `GET` | `LIVE_DB_QUERY` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 35 | `/api/v1/avalanche/geography/coverage` | `GET` | `LIVE_DB_QUERY` | `-` | `source_revision` | `NO` | `NO` | `YES` | `NO` |
| 36 | `/api/v1/avalanche/geography/mountain-domains` | `GET` | `LIVE_DB_QUERY` | `-` | `limit, offset` | `YES` | `NO` | `NO` | `NO` |
| 37 | `/api/v1/avalanche/geography/provinces` | `GET` | `LIVE_DB_QUERY` | `-` | `bbox, source_revision, limit, offset` | `YES` | `YES` | `YES` | `NO` |
| 38 | `/api/v1/avalanche/geography/provinces/{province_id}` | `GET` | `LIVE_DB_QUERY` | `province_id` | `-` | `NO` | `NO` | `NO` | `NO` |
| 39 | `/api/v1/avalanche/geography/provinces/{province_id}/geometry` | `GET` | `LIVE_DB_QUERY` | `province_id` | `-` | `NO` | `NO` | `NO` | `NO` |
| 40 | `/api/v1/avalanche/limitations` | `GET` | `LIVE_DB_QUERY` | `-` | `limit, offset` | `YES` | `NO` | `NO` | `NO` |
| 41 | `/api/v1/avalanche/map/layers` | `GET` | `METADATA+DB_COUNT` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 42 | `/api/v1/avalanche/methods` | `GET` | `LIVE_DB_QUERY` | `-` | `limit, offset` | `YES` | `NO` | `NO` | `NO` |
| 43 | `/api/v1/avalanche/model-readiness` | `GET` | `METADATA+DB_COUNT` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 44 | `/api/v1/avalanche/overview` | `GET` | `METADATA+DB_COUNT` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 45 | `/api/v1/avalanche/runout/artifacts` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, include_synthetic, include_superseded, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 46 | `/api/v1/avalanche/runout/boundary-censoring` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, include_synthetic, include_superseded, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 47 | `/api/v1/avalanche/runout/data-quality` | `GET` | `LIVE_DB_QUERY` | `-` | `scope_level, include_synthetic, include_superseded, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 48 | `/api/v1/avalanche/runout/dynamic-solver-readiness` | `GET` | `METADATA+DB_COUNT` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 49 | `/api/v1/avalanche/runout/envelopes` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, scenario_id, bbox, include_synthetic, include_superseded, limit, offset` | `YES` | `YES` | `YES` | `YES` |
| 50 | `/api/v1/avalanche/runout/map-layers` | `GET` | `METADATA+DB_COUNT` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 51 | `/api/v1/avalanche/runout/methods` | `GET` | `METADATA+DB_COUNT` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 52 | `/api/v1/avalanche/runout/overview` | `GET` | `METADATA+DB_COUNT` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 53 | `/api/v1/avalanche/runout/pilot-summaries` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, include_synthetic, include_superseded, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 54 | `/api/v1/avalanche/runout/provincial-summaries` | `GET` | `LIVE_DB_QUERY` | `-` | `province_code, include_synthetic, include_superseded, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 55 | `/api/v1/avalanche/runout/scenarios` | `GET` | `METADATA+DB_COUNT` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 56 | `/api/v1/avalanche/runout/terrain-profiles` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, track_id, include_synthetic, include_superseded, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 57 | `/api/v1/avalanche/runout/tracks` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, starting_zone_group, bbox, include_synthetic, include_superseded, limit, offset` | `YES` | `YES` | `YES` | `YES` |
| 58 | `/api/v1/avalanche/runout/validation-readiness` | `GET` | `LIVE_DB_QUERY` | `-` | `include_synthetic, include_superseded, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 59 | `/api/v1/avalanche/snow/anomalies` | `GET` | `LIVE_DB_QUERY` | `-` | `source_revision, limit, offset` | `YES` | `NO` | `YES` | `NO` |
| 60 | `/api/v1/avalanche/snow/artifacts` | `GET` | `LIVE_DB_QUERY` | `-` | `source_id, limit, offset` | `YES` | `NO` | `NO` | `NO` |
| 61 | `/api/v1/avalanche/snow/climatology` | `GET` | `LIVE_DB_QUERY` | `-` | `source_revision, include_synthetic, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 62 | `/api/v1/avalanche/snow/cover` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, sensor, valid_only, include_synthetic, limit, offset` | `YES` | `NO` | `NO` | `YES` |
| 63 | `/api/v1/avalanche/snow/coverage` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, sensor, valid_only, include_synthetic, limit, offset` | `YES` | `NO` | `NO` | `YES` |
| 64 | `/api/v1/avalanche/snow/data-quality` | `GET` | `LIVE_DB_QUERY` | `-` | `province_code, limit, offset` | `YES` | `NO` | `NO` | `NO` |
| 65 | `/api/v1/avalanche/snow/density` | `GET` | `LIVE_DB_QUERY` | `-` | `source_revision, limit, offset` | `YES` | `NO` | `YES` | `NO` |
| 66 | `/api/v1/avalanche/snow/depth` | `GET` | `LIVE_DB_QUERY` | `-` | `source_revision, limit, offset` | `YES` | `NO` | `YES` | `NO` |
| 67 | `/api/v1/avalanche/snow/elevation-bands` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, limit, offset` | `YES` | `NO` | `NO` | `NO` |
| 68 | `/api/v1/avalanche/snow/historical-matches` | `GET` | `LIVE_DB_QUERY` | `-` | `limit, offset` | `YES` | `NO` | `NO` | `NO` |
| 69 | `/api/v1/avalanche/snow/observations` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, sensor, valid_only, include_synthetic, limit, offset` | `YES` | `NO` | `NO` | `YES` |
| 70 | `/api/v1/avalanche/snow/overview` | `GET` | `METADATA+DB_COUNT` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 71 | `/api/v1/avalanche/snow/products` | `GET` | `LIVE_DB_QUERY` | `-` | `include_synthetic, limit, offset` | `YES` | `NO` | `NO` | `YES` |
| 72 | `/api/v1/avalanche/snow/scenes` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, sensor, start_date, end_date, include_synthetic, limit, offset` | `YES` | `NO` | `NO` | `YES` |
| 73 | `/api/v1/avalanche/snow/snowline` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, limit, offset` | `YES` | `NO` | `NO` | `NO` |
| 74 | `/api/v1/avalanche/snow/source-comparisons` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, limit, offset` | `YES` | `NO` | `NO` | `NO` |
| 75 | `/api/v1/avalanche/snow/sources` | `GET` | `LIVE_DB_QUERY` | `-` | `include_synthetic, limit, offset` | `YES` | `NO` | `NO` | `YES` |
| 76 | `/api/v1/avalanche/snow/swe` | `GET` | `LIVE_DB_QUERY` | `-` | `source_revision, limit, offset` | `YES` | `NO` | `YES` | `NO` |
| 77 | `/api/v1/avalanche/snow/wet-snow` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, limit, offset` | `YES` | `NO` | `NO` | `NO` |
| 78 | `/api/v1/avalanche/sources` | `GET` | `LIVE_DB_QUERY` | `-` | `category, limit, offset` | `YES` | `NO` | `NO` | `NO` |
| 79 | `/api/v1/avalanche/susceptibility/artifacts` | `GET` | `LIVE_DB_QUERY` | `-` | `tile_id, artifact_type, include_synthetic, limit, offset` | `YES` | `NO` | `NO` | `YES` |
| 80 | `/api/v1/avalanche/susceptibility/coverage` | `GET` | `LIVE_DB_QUERY` | `-` | `tile_id, method_version, include_synthetic, limit, offset` | `YES` | `NO` | `NO` | `YES` |
| 81 | `/api/v1/avalanche/susceptibility/data-quality` | `GET` | `LIVE_DB_QUERY` | `-` | `include_synthetic, limit, offset` | `YES` | `NO` | `NO` | `YES` |
| 82 | `/api/v1/avalanche/susceptibility/domains` | `GET` | `LIVE_DB_QUERY` | `-` | `scenario_id, include_synthetic, limit, offset` | `YES` | `NO` | `NO` | `YES` |
| 83 | `/api/v1/avalanche/susceptibility/methods` | `GET` | `LIVE_DB_QUERY` | `-` | `limit, offset` | `YES` | `NO` | `NO` | `NO` |
| 84 | `/api/v1/avalanche/susceptibility/overview` | `GET` | `METADATA+DB_COUNT` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 85 | `/api/v1/avalanche/susceptibility/parameters` | `GET` | `LIVE_DB_QUERY` | `-` | `limit, offset` | `YES` | `NO` | `NO` | `NO` |
| 86 | `/api/v1/avalanche/susceptibility/provinces` | `GET` | `LIVE_DB_QUERY` | `-` | `province_code, method_version, include_synthetic, limit, offset` | `YES` | `NO` | `NO` | `YES` |
| 87 | `/api/v1/avalanche/susceptibility/release-candidates` | `GET` | `LIVE_DB_QUERY` | `-` | `scenario_id, tile_id, bbox, method_version, include_synthetic, limit, offset` | `YES` | `YES` | `NO` | `YES` |
| 88 | `/api/v1/avalanche/susceptibility/release-candidates/{candidate_id}` | `GET` | `LIVE_DB_QUERY` | `candidate_id` | `-` | `NO` | `NO` | `NO` | `NO` |
| 89 | `/api/v1/avalanche/susceptibility/release-candidates/{candidate_id}/geometry` | `GET` | `LIVE_DB_QUERY` | `candidate_id` | `-` | `NO` | `NO` | `NO` | `NO` |
| 90 | `/api/v1/avalanche/susceptibility/scenarios` | `GET` | `LIVE_DB_QUERY` | `-` | `scenario_code, limit, offset` | `YES` | `NO` | `NO` | `NO` |
| 91 | `/api/v1/avalanche/susceptibility/sensitivity` | `GET` | `LIVE_DB_QUERY` | `-` | `dimension, include_synthetic, limit, offset` | `YES` | `NO` | `NO` | `YES` |
| 92 | `/api/v1/avalanche/susceptibility/terrain-features` | `GET` | `LIVE_DB_QUERY` | `-` | `tile_id, feature_name, include_synthetic, limit, offset` | `YES` | `NO` | `NO` | `YES` |
| 93 | `/api/v1/avalanche/susceptibility/validation` | `GET` | `LIVE_DB_QUERY` | `-` | `include_synthetic, limit, offset` | `YES` | `NO` | `NO` | `YES` |
| 94 | `/api/v1/avalanche/terrain/artifacts` | `GET` | `LIVE_DB_QUERY` | `-` | `source_revision, limit, offset` | `YES` | `NO` | `YES` | `NO` |
| 95 | `/api/v1/avalanche/terrain/candidates` | `GET` | `LIVE_DB_QUERY` | `-` | `limit, offset` | `YES` | `NO` | `NO` | `NO` |
| 96 | `/api/v1/avalanche/terrain/coverage` | `GET` | `LIVE_DB_QUERY` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 97 | `/api/v1/avalanche/terrain/data-quality` | `GET` | `METADATA+DB_COUNT` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 98 | `/api/v1/avalanche/terrain/derivatives` | `GET` | `LIVE_DB_QUERY` | `-` | `tile_id, limit, offset` | `YES` | `NO` | `NO` | `NO` |
| 99 | `/api/v1/avalanche/terrain/land-cover` | `GET` | `LIVE_DB_QUERY` | `-` | `limit, offset` | `YES` | `NO` | `NO` | `NO` |
| 100 | `/api/v1/avalanche/terrain/province-summaries` | `GET` | `LIVE_DB_QUERY` | `-` | `assessment_status, source_revision, limit, offset` | `YES` | `NO` | `YES` | `NO` |
| 101 | `/api/v1/avalanche/terrain/tiles` | `GET` | `LIVE_DB_QUERY` | `-` | `bbox, source_revision, acquisition_origin, limit, offset` | `YES` | `YES` | `YES` | `NO` |
| 102 | `/api/v1/avalanche/triggers/artifacts` | `GET` | `LIVE_DB_QUERY` | `-` | `source_id, include_synthetic, limit, offset` | `YES` | `NO` | `NO` | `YES` |
| 103 | `/api/v1/avalanche/triggers/compound` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, episode_id, source_revision_id, include_synthetic, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 104 | `/api/v1/avalanche/triggers/coverage` | `GET` | `LIVE_DB_QUERY` | `-` | `province_code, include_synthetic, limit, offset` | `YES` | `NO` | `NO` | `YES` |
| 105 | `/api/v1/avalanche/triggers/data-quality` | `GET` | `LIVE_DB_QUERY` | `-` | `scope_level, include_synthetic, limit, offset` | `YES` | `NO` | `NO` | `YES` |
| 106 | `/api/v1/avalanche/triggers/episodes` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, episode_id, include_synthetic, limit, offset` | `YES` | `NO` | `NO` | `YES` |
| 107 | `/api/v1/avalanche/triggers/freeze-thaw` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, episode_id, source_revision_id, include_synthetic, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 108 | `/api/v1/avalanche/triggers/historical-matches` | `GET` | `LIVE_DB_QUERY` | `-` | `province_code, include_synthetic, limit, offset` | `YES` | `NO` | `NO` | `YES` |
| 109 | `/api/v1/avalanche/triggers/methods` | `GET` | `METADATA+DB_COUNT` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 110 | `/api/v1/avalanche/triggers/observations` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, episode_id, source_revision_id, time_start_utc, time_end_utc, include_synthetic, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 111 | `/api/v1/avalanche/triggers/overview` | `GET` | `METADATA+DB_COUNT` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 112 | `/api/v1/avalanche/triggers/pra-matches` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, pra_candidate_id, include_synthetic, limit, offset` | `YES` | `NO` | `NO` | `YES` |
| 113 | `/api/v1/avalanche/triggers/rain-on-snow` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, episode_id, source_revision_id, include_synthetic, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 114 | `/api/v1/avalanche/triggers/snow-storage` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, episode_id, source_revision_id, include_synthetic, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 115 | `/api/v1/avalanche/triggers/snowfall` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, episode_id, source_revision_id, include_synthetic, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 116 | `/api/v1/avalanche/triggers/snowmelt` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, episode_id, source_revision_id, include_synthetic, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 117 | `/api/v1/avalanche/triggers/sources` | `GET` | `LIVE_DB_QUERY` | `-` | `source_id, include_synthetic, limit, offset` | `YES` | `NO` | `NO` | `YES` |
| 118 | `/api/v1/avalanche/triggers/temporal-readiness` | `GET` | `LIVE_DB_QUERY` | `-` | `source_id, include_synthetic, limit, offset` | `YES` | `NO` | `NO` | `YES` |
| 119 | `/api/v1/avalanche/triggers/warming` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, episode_id, source_revision_id, include_synthetic, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 120 | `/api/v1/avalanche/triggers/wind` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, episode_id, source_revision_id, include_synthetic, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 121 | `/api/v1/avalanche/triggers/wind-snow-transport` | `GET` | `LIVE_DB_QUERY` | `-` | `pilot_id, episode_id, source_revision_id, include_synthetic, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 122 | `/api/v1/avalanche/variables` | `GET` | `LIVE_DB_QUERY` | `-` | `category, limit, offset` | `YES` | `NO` | `NO` | `NO` |
| 123 | `/api/v1/avalanche/verification/baselines` | `GET` | `METADATA+DB_COUNT` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 124 | `/api/v1/avalanche/verification/calibration-readiness` | `GET` | `METADATA+DB_COUNT` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 125 | `/api/v1/avalanche/verification/categorical-metrics` | `GET` | `LIVE_DB_QUERY` | `-` | `product_id, include_synthetic, include_superseded, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 126 | `/api/v1/avalanche/verification/data-quality` | `GET` | `METADATA+DB_COUNT` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 127 | `/api/v1/avalanche/verification/datasets` | `GET` | `LIVE_DB_QUERY` | `-` | `product_id, include_synthetic, include_superseded, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 128 | `/api/v1/avalanche/verification/deterministic-metrics` | `GET` | `LIVE_DB_QUERY` | `-` | `product_id, include_synthetic, include_superseded, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 129 | `/api/v1/avalanche/verification/label-readiness` | `GET` | `LIVE_DB_QUERY` | `-` | `include_synthetic, include_superseded, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 130 | `/api/v1/avalanche/verification/limitations` | `GET` | `METADATA+DB_COUNT` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 131 | `/api/v1/avalanche/verification/overview` | `GET` | `METADATA+DB_COUNT` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 132 | `/api/v1/avalanche/verification/probabilistic-metrics` | `GET` | `LIVE_DB_QUERY` | `-` | `product_id, include_synthetic, include_superseded, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 133 | `/api/v1/avalanche/verification/prospective-capture-readiness` | `GET` | `METADATA+DB_COUNT` | `-` | `-` | `NO` | `NO` | `NO` | `NO` |
| 134 | `/api/v1/avalanche/verification/protocols` | `GET` | `LIVE_DB_QUERY` | `-` | `product_id, include_synthetic, include_superseded, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 135 | `/api/v1/avalanche/verification/runout-verification` | `GET` | `LIVE_DB_QUERY` | `-` | `include_synthetic, include_superseded, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 136 | `/api/v1/avalanche/verification/spatial-validation` | `GET` | `LIVE_DB_QUERY` | `-` | `include_synthetic, include_superseded, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 137 | `/api/v1/avalanche/verification/temporal-validation` | `GET` | `LIVE_DB_QUERY` | `-` | `include_synthetic, include_superseded, limit, offset` | `YES` | `NO` | `YES` | `YES` |
| 138 | `/api/v1/avalanche/verification/uncertainty` | `GET` | `LIVE_DB_QUERY` | `-` | `product_id, include_synthetic, include_superseded, limit, offset` | `YES` | `NO` | `YES` | `YES` |
