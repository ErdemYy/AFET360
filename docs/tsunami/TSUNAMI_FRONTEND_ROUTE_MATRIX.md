# AFET360 — Tsunami Frontend Önerilen Rota Matrisi (`TSUNAMI_FRONTEND_ROUTE_MATRIX.md`)

> [!NOTE]
> Aşağıdaki 12 rota **frontend tasarım önerileridir**; gerçek backend API rotaları `/api/v1/tsunami/*` altındadır.

| # | Önerilen Frontend Rotası | Ekran Başlığı | Eşleşen Gerçek Backend OpenAPI GET Uç Noktaları |
| --- | --- | --- | --- |
| 1 | `/tsunami` | Genel Bakış | `/overview`, `/capabilities`, `/scientific-readiness`, `/cross-hazard-handoffs` |
| 2 | `/tsunami/atlas` | Ulusal Tsunami Atlası | `/geography`, `/coastal-provinces`, `/coastal-segments`, `/marine-systems`, `/coastline-summary`, `/national-coverage` |
| 3 | `/tsunami/history` | Tarihsel Tsunami Envanteri | `/events/readiness`, `/history/events`, `/history/runups`, `/history/reconciliation`, `/history/field-surveys`, `/history/atlas-summary` |
| 4 | `/tsunami/bathymetry` | Deniz Tabanı ve Kıyı Topografyası | `/bathymetry/catalog`, `/rasters`, `/dem-tiles`, `/grid-supports`, `/coastal-profiles`, `/bathymetry/comparisons`, `/vertical-datums`, `/nearshore-adequacy` |
| 5 | `/tsunami/source-mechanisms` | Tsunami Kaynak Mekanizmaları | `/source-mechanisms/seismic`, `/source-mechanisms/fault-scenarios`, `/source-mechanisms/deformation-runs`, `/source-mechanisms/sensitivity`, `/source-mechanisms/nonseismic-gaps`, `/source-mechanisms/benchmarks` |
| 6 | `/tsunami/propagation` | Dalga Yayılımı | `/propagation/solvers`, `/propagation/benchmarks`, `/propagation/travel-times`, `/propagation/runs`, `/propagation/virtual-gauges`, `/propagation/domain-coverage` |
| 7 | `/tsunami/inundation` | Kıyı Su Basması | `/inundation/readiness`, `/inundation/pilot-blocks`, `/inundation/connected-screening`, `/inundation/sensitivity-design` |
| 8 | `/tsunami/exposure` | Nüfus ve Altyapı | `/exposure/pilots`, `/exposure/coastal-buffers`, `/exposure/infrastructure`, `/exposure/disclosures` |
| 9 | `/tsunami/sea-level` | Deniz Seviyesi Gözlemleri | `/sea-level/stations`, `/sea-level/observations`, `/monitoring/signal-replay` |
| 10 | `/tsunami/verification` | Bilimsel Doğrulama | `/verification/classes`, `/verification/metrics`, `/verification/uncertainty`, `/data-quality`, `/limitations` |
| 11 | `/tsunami/sources` | Veri Kaynakları | `/sources`, `/methods`, `/variables` |
| 12 | `/tsunami/readiness` | Model ve Erken Uyarı Hazırlığı | `/model-readiness`, `/verification/ml-readiness`, `/monitoring/adapters`, `/monitoring/bulletins`, `/monitoring/readiness` |
