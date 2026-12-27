# AFET360 — Çığ Araştırma Modülü Salt Okunur API Sözleşmesi (`AVALANCHE_API_CONTRACT`)

**Ön Ek:** `/api/v1/avalanche` · **Sürüm:** `av0.foundation.v1` · **HTTP Yöntemleri:** Yalnız `GET` (11 endpoint)

## 1. Ortak Güvenlik ve Dürüstlük Kuralları

- **Salt Okunur:** `POST`, `PUT`, `PATCH`, `DELETE` kapalıdır; arka planda otomatik veri indirme yapılmaz.
- **Sorgu Zaman Aşımı:** Her veritabanı sorgusunda `SET LOCAL statement_timeout = '5000ms'` uygulanır.
- **Sınırlı Sayfalama:** Koleksiyon endpoint'lerinde `limit` (`1..200`, varsayılan `50`) ve `offset` (`>= 0`, varsayılan `0`) zorunludur; sınır dışı istekler HTTP `422` döner.
- **Boş Veritabanı Dürüstlüğü:** Kalıcı kayıt sayısı `0` olduğunda `database_status: "CONNECTED_EMPTY"` döner; statik bilimsel sicil metadata'sı kalıcı DB satırlarından ayrı alanlarda raporlanır.
- **Veritabanı Erişilemezliği:** SQLAlchemy bağlantı hatasında HTTP `503` (`Database unavailable`) döner.
- **Değişmez Sınır Bayrakları:** `review_status="REVIEW_REQUIRED_WITH_LIMITATIONS"`, `model_status="MODEL_NOT_TRAINED"`, `readiness_status="NOT_MODEL_READY"`, `calibration_status="NOT_CALIBRATED"`, `official_avalanche_warning=false`, `operational_avalanche_forecast=false`, `forecast_active=false`.

## 2. Endpoint Kataloğu (11 GET Endpoint)

| # | Rota | Parametreler | Amaç |
| --- | --- | --- | --- |
| 1 | `GET /api/v1/avalanche/overview` | — | Modül özeti, kapsam dışı sınırlar, 5 ürün ayrımı ve sicil sayımları |
| 2 | `GET /api/v1/avalanche/capabilities` | — | Etkin/kapalı yetenekler, kalıcı kayıt sayımları ve değişmez sınır bayrakları |
| 3 | `GET /api/v1/avalanche/sources` | `category?`, `limit`, `offset` | 14 kaynaklı fail-closed veri kaynağı sicili, lisans ve yeniden dağıtım izinleri |
| 4 | `GET /api/v1/avalanche/methods` | `limit`, `offset` | 7 bilimsel yöntem/standart kaydı ve yabancı eşik yasağı (`foreign_threshold_validated_for_turkiye=false`) |
| 5 | `GET /api/v1/avalanche/variables` | `category?`, `limit`, `offset` | 24 fiziksel değişken, birimler ve eşdeğer olmama kuralları (`monthly_swe_valid_as_daily_stability=false`) |
| 6 | `GET /api/v1/avalanche/geography` | — | 81 il salt okunur çerçevesi, 4 öncelikli dağlık araştırma alanı ve düşük risk vs veri yokluğu ayrımı |
| 7 | `GET /api/v1/avalanche/events/readiness` | — | Kanonik 10 alanlı tarihsel olay sözleşmesi, 0 kayıt dürüstlüğü ve negatif etiket yasağı |
| 8 | `GET /api/v1/avalanche/model-readiness` | — | `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED` durumu ve 6 temel engel |
| 9 | `GET /api/v1/avalanche/data-quality` | `limit`, `offset` | Yeniden kullanılan AFET360 varlıkları ve edinilmemiş kaynakların dürüst kalite sicili |
| 10 | `GET /api/v1/avalanche/limitations` | `limit`, `offset` | 7 maddelik yapılandırılmış bilimsel ve kurumsal sınırlama sicili |
| 11 | `GET /api/v1/avalanche/cross-hazard-handoffs` | `limit`, `offset` | MET-7, DROUGHT-6R, Heyelan/Terrain, MET-1, Deprem ve Taşkın çapraz tehlike sözleşmeleri (`other_modules_runtime_changes=0`) |


## AVALANCHE-2 Salt Okunur Tarihsel Olay API Güncellemesi (26 Aralık 2026)

- **Toplam OpenAPI GET Endpoint Sayısı:** **`39`** (`11` AV-0 + `14` AV-1 + `14` AV-2; tümü salt okunur `GET`, sıfır yazma).
- **14 Yeni AV-2 Endpoint'i:**
  - `/api/v1/avalanche/events` (pagination, `date_precision`, `bbox`, `source_revision`, `evidence_status`, `province_code`, `include_synthetic=false`)
  - `/api/v1/avalanche/events/{event_id}`, `/events/{event_id}/evidence`, `/events/{event_id}/geometry`
  - `/api/v1/avalanche/events/sources`, `/events/statistics`, `/events/coverage`, `/events/temporal-distribution`, `/events/province-summaries`, `/events/terrain-matches`, `/events/impacts`, `/events/reconciliation`, `/events/label-readiness`, `/events/data-quality`
- **Dürüstlük Garantileri:** Boş veritabanında `CONNECTED_EMPTY` (uydurma istatistik yok), DB kapalıyken `HTTP 503`, `negative_label_count = 0`, `official_avalanche_warning = false`.


## AVALANCHE-3 Salt Okunur Kar Gözlem API Sözleşmesi (+19 GET → `58` Toplam, 27 Aralık 2026)

Mevcut `39` GET uç noktası korunmuş, `+19` yeni `/api/v1/avalanche/snow/*` salt okunur GET uç noktası eklenmiştir (`58` toplam OpenAPI GET):
`/snow/overview`, `/snow/sources`, `/snow/products`, `/snow/scenes`, `/snow/coverage`, `/snow/observations`, `/snow/cover`, `/snow/climatology`, `/snow/depth`, `/snow/swe`, `/snow/density`, `/snow/anomalies`, `/snow/elevation-bands`, `/snow/snowline`, `/snow/wet-snow`, `/snow/source-comparisons`, `/snow/historical-matches`, `/snow/artifacts`, `/snow/data-quality`.

- `/map/layers` sözleşmesi `avalanche_snow_pilot_ndsi_geotiff` (`renderable_now=false`, `tile_url=null`, `fake_raster_urls_emitted=false`) ile additive genişletildi.
- `CONNECTED_EMPTY`, `CONNECTED_POPULATED`, HTTP `503` (`DB_UNAVAILABLE`), `include_synthetic=false` ve `5000ms` timeout tüm uçlarda korunur.


## AVALANCHE-4 Salt Okunur PRA ve Statik Duyarlılık API Sözleşmesi (+15 GET → `73` Toplam, 27 Aralık 2026)

Mevcut `58` GET uç noktası korunmuş, `+15` yeni `/api/v1/avalanche/susceptibility/*` salt okunur GET uç noktası eklenmiştir (**`73`** toplam OpenAPI GET):
`/susceptibility/overview`, `/susceptibility/methods`, `/susceptibility/parameters`, `/susceptibility/scenarios`, `/susceptibility/coverage`, `/susceptibility/provinces`, `/susceptibility/domains`, `/susceptibility/terrain-features`, `/susceptibility/release-candidates`, `/susceptibility/release-candidates/{candidate_id}`, `/susceptibility/release-candidates/{candidate_id}/geometry`, `/susceptibility/sensitivity`, `/susceptibility/validation`, `/susceptibility/artifacts`, `/susceptibility/data-quality`.

- `/map/layers` sözleşmesi `avalanche_pra_release_candidates_vector` ve `avalanche_static_susceptibility_geotiff` (`renderable_now=false`, `tile_url=null`, `fake_raster_urls_emitted=false`) ile additive genişletilmiştir.
- `CONNECTED_EMPTY`, `CONNECTED_POPULATED`, HTTP `503`, `include_synthetic=false`, `bbox`, `method_version`, `scenario_id`, 2 MiB geometri limiti ve `5000ms` timeout tüm uçlarda korunur.


## AVALANCHE-5 Salt Okunur Dinamik Tetikleyici Endpoint'leri (`+20 GET -> 93` Toplam)

Mevcut `73` salt okunur GET endpoint'i korunarak `/api/v1/avalanche/triggers/*` altında `20` yeni salt okunur GET endpoint'i eklenmiştir (`0` yazma endpoint'i):
`/triggers/overview`, `/triggers/sources`, `/triggers/methods`, `/triggers/coverage`, `/triggers/observations`, `/triggers/snowfall`, `/triggers/snow-storage`, `/triggers/wind`, `/triggers/wind-snow-transport`, `/triggers/warming`, `/triggers/freeze-thaw`, `/triggers/rain-on-snow`, `/triggers/snowmelt`, `/triggers/compound`, `/triggers/episodes`, `/triggers/pra-matches`, `/triggers/historical-matches`, `/triggers/temporal-readiness`, `/triggers/data-quality`, `/triggers/artifacts`.

Tüm endpoint'ler `include_synthetic` (varsayılan `false`), revizyon/pilot/epizot/zaman penceresi ve sayfalama filtrelerini destekler; DB kapalı (`HTTP 503`), bağlı boş (`CONNECTED_EMPTY`) ve bağlı dolu (`CONNECTED_POPULATED`) durumlarını ayırır.
