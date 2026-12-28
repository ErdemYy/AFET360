# TS-FE-01 API paritesi

Görsel kabul `USER_VISUAL_ACCEPTED`. Bilimsel ve teknik durum `REVIEW_REQUIRED_WITH_LIMITATIONS`. Görsel kabul sırasında 60 GET sözleşmesi ve aşağıdaki yanıt dağılımı değişmedi.

28 Aralık 2026 · TS9 · FastAPI /openapi.json ve yerel Next.js vekili. Tüm yollar /api/v1/tsunami altındadır. 60 GET ve 0 yazma işlemi. 36 dolu ve 24 boş veritabanı durumu. HTTP kodu iki katmanda da kontrol edildi.

OpenAPI yanıtları açık uçlu object tanımlar. Alanlar için routes.py sorguları ve çalışma zamanı JSON örnekleri esas alındı. CONNECTED_EMPTY katalog, sabit sözleşme veya özet döndürmeyi engellemez. Örneğin sources 23 tanım sunar. Bu, veri edinimini doğrulamaz.

| Ekran | GET | Parametreler | HTTP | Veritabanı |
|---|---|---|---|---|
| overview | /overview | — | 200 | CONNECTED_EMPTY |
| overview | /capabilities | — | 200 | CONNECTED_EMPTY |
| overview | /scientific-readiness | — | 200 | CONNECTED_POPULATED |
| overview | /cross-hazard-handoffs | — | 200 | CONNECTED_EMPTY |
| atlas | /marine-systems | system_id, bbox, simplify, include_geometry | 200 | CONNECTED_POPULATED |
| atlas | /coastal-segments | province_code, segment_class, bbox, simplify, include_geometry, limit, offset | 200 | CONNECTED_POPULATED |
| atlas | /coastal-provinces | province_code, coastal_only, limit, offset | 200 | CONNECTED_POPULATED |
| atlas | /national-coverage | unit_type, limit, offset | 200 | CONNECTED_POPULATED |
| atlas | /coastline-summary | — | 200 | CONNECTED_POPULATED |
| atlas | /geography | — | 200 | CONNECTED_EMPTY |
| history | /history/atlas-summary | — | 200 | CONNECTED_POPULATED |
| history | /history/events | limit, offset | 200 | CONNECTED_EMPTY |
| history | /history/runups | limit, offset | 200 | CONNECTED_EMPTY |
| history | /history/field-surveys | limit, offset | 200 | CONNECTED_POPULATED |
| history | /history/reconciliation | limit, offset | 200 | CONNECTED_POPULATED |
| history | /events/readiness | — | 200 | CONNECTED_EMPTY |
| bathymetry | /bathymetry/catalog | limit, offset | 200 | CONNECTED_POPULATED |
| bathymetry | /bathymetry/comparisons | — | 200 | CONNECTED_POPULATED |
| bathymetry | /rasters | source_id, limit, offset | 200 | CONNECTED_POPULATED |
| bathymetry | /dem-tiles | acquisition_mode, limit, offset | 200 | CONNECTED_POPULATED |
| bathymetry | /grid-supports | — | 200 | CONNECTED_POPULATED |
| bathymetry | /coastal-profiles | province_code, limit, offset | 200 | CONNECTED_EMPTY |
| bathymetry | /vertical-datums | — | 200 | CONNECTED_EMPTY |
| bathymetry | /nearshore-adequacy | — | 200 | CONNECTED_POPULATED |
| source-mechanisms | /source-mechanisms/seismic | limit, offset | 200 | CONNECTED_POPULATED |
| source-mechanisms | /source-mechanisms/fault-scenarios | limit, offset | 200 | CONNECTED_POPULATED |
| source-mechanisms | /source-mechanisms/deformation-runs | limit, offset | 200 | CONNECTED_POPULATED |
| source-mechanisms | /source-mechanisms/sensitivity | limit, offset | 200 | CONNECTED_POPULATED |
| source-mechanisms | /source-mechanisms/nonseismic-gaps | — | 200 | CONNECTED_POPULATED |
| source-mechanisms | /source-mechanisms/benchmarks | — | 200 | CONNECTED_POPULATED |
| propagation | /propagation/runs | limit, offset | 200 | CONNECTED_POPULATED |
| propagation | /propagation/virtual-gauges | pilot_id, limit, offset | 200 | CONNECTED_POPULATED |
| propagation | /propagation/travel-times | limit, offset | 200 | CONNECTED_POPULATED |
| propagation | /propagation/solvers | — | 200 | CONNECTED_POPULATED |
| propagation | /propagation/benchmarks | — | 200 | CONNECTED_POPULATED |
| propagation | /propagation/domain-coverage | — | 200 | CONNECTED_POPULATED |
| inundation | /inundation/readiness | — | 200 | CONNECTED_POPULATED |
| inundation | /inundation/pilot-blocks | — | 200 | CONNECTED_EMPTY |
| inundation | /inundation/connected-screening | pilot_coast_id, limit, offset | 200 | CONNECTED_POPULATED |
| inundation | /inundation/sensitivity-design | — | 200 | CONNECTED_EMPTY |
| exposure | /exposure/pilots | — | 200 | CONNECTED_POPULATED |
| exposure | /exposure/coastal-buffers | limit, offset | 200 | CONNECTED_EMPTY |
| exposure | /exposure/infrastructure | — | 200 | CONNECTED_EMPTY |
| exposure | /exposure/disclosures | — | 200 | CONNECTED_EMPTY |
| sea-level | /sea-level/stations | source_id, limit, offset | 200 | CONNECTED_POPULATED |
| sea-level | /sea-level/observations | series_id, limit, offset | 200 | CONNECTED_EMPTY |
| sea-level | /monitoring/signal-replay | — | 200 | CONNECTED_EMPTY |
| verification | /verification/classes | — | 200 | CONNECTED_POPULATED |
| verification | /verification/metrics | — | 200 | CONNECTED_POPULATED |
| verification | /verification/uncertainty | — | 200 | CONNECTED_POPULATED |
| verification | /data-quality | — | 200 | CONNECTED_EMPTY |
| verification | /limitations | — | 200 | CONNECTED_EMPTY |
| sources | /sources | category, limit, offset | 200 | CONNECTED_EMPTY |
| sources | /methods | category, limit, offset | 200 | CONNECTED_EMPTY |
| sources | /variables | category, limit, offset | 200 | CONNECTED_EMPTY |
| readiness | /model-readiness | — | 200 | CONNECTED_EMPTY |
| readiness | /verification/ml-readiness | — | 200 | CONNECTED_POPULATED |
| readiness | /monitoring/adapters | — | 200 | CONNECTED_POPULATED |
| readiness | /monitoring/bulletins | — | 200 | CONNECTED_EMPTY |
| readiness | /monitoring/readiness | — | 200 | CONNECTED_EMPTY |
