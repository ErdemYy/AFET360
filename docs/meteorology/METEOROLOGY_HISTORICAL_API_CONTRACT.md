# AFET360 — Meteoroloji Tarihsel Olay Envanteri API Sözleşmesi (MET-2)

**Base Path:** `/api/v1/meteorology` · **Erişim:** Salt okunur (`GET`), `afet360_app` yalnız `SELECT`.  
**Rota Sıralaması:** Statik rotalar (`/events/statistics`, `/events/geojson`, `/events/coverage`, `/events/quality`) dinamik `/events/{event_id}` rotasından önce kayıtlıdır.  
**Durum Ayrımı:** `CONNECTED_POPULATED`, `CONNECTED_EMPTY`, `FILTERED_EMPTY`, `HTTP 503` (DB kapalı). Varsayılan `include_synthetic=false`.

| Endpoint | Parametreler | Amaç | Güvenlik / Bilimsel Koruma |
| --- | --- | --- | --- |
| `GET /events` | `hazard_type`, `include_synthetic`, `limit<=200`, `offset` | Kanonik Türkiye olay listesi (`is_within_turkiye_boundary=TRUE`) | `CONNECTED_EMPTY` vs `FILTERED_EMPTY` |
| `GET /events/statistics` | `include_synthetic` | Olay/kaynak/toplu istatistik ayrık sayımları | `confirmed_independent_physical_events=null`, `aggregate_mixed=false` |
| `GET /events/geojson` | `bbox`, `hazard_type`, `include_synthetic`, `limit` | PostGIS GeoJSON FeatureCollection | `2 MiB` payload üst sınırı, WGS84 bbox doğrulaması |
| `GET /events/coverage` | — | Gözlem kapsamı ve raporlama yanlılığı kaydı | `negative_labels_generated=false` |
| `GET /events/quality` | — | 15 boyutlu olay kalite kapısı sonuçları | `5000ms` timeout |
| `GET /events/{event_id}` | `event_id` | Tekil kanonik olay detayı | `404` yoksa |
| `GET /events/{event_id}/sources` | `event_id` | Olaya bağlı kaynak düzeyi kayıtlar | Toplu özet bağlantısı yasak |
| `GET /events/{event_id}/geometry` | `event_id` | Hassasiyet sınıfı ve ilçe-merkezi/buffer bayraklı geometri | `is_district_centroid_fallback` açık |
| `GET /events/{event_id}/impacts` | `event_id` | Kaynak düzeyi etki bildirimleri | `unknown_impact_coerced_to_zero=false` |
| `GET /events/{event_id}/verification` | `event_id` | Olay doğrulama kanıtları (`QC0..QC2` vb.) | — |
| `GET /inventory` | `source_dataset_id`, `include_synthetic`, `limit`, `offset` | Ham kaynak düzeyi olay kayıtları | Gerçek/sentetik izole |
| `GET /inventory/statistics` | — | Kaynak, aday kanonik, duplicate ve toplu özet sayıları | `confirmed_independent_physical_events=null` |
| `GET /aggregate-statistics` | `publication_year`, `limit`, `offset` | Kurumsal MGM yıllık toplu istatistikleri | `is_aggregate_summary=true`, `can_generate_event_level_records=false` |
