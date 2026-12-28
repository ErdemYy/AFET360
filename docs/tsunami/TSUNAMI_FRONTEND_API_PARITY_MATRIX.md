# AFET360 — Tsunami Frontend–Backend API Parite Matrisi (`TSUNAMI_FRONTEND_API_PARITY_MATRIX.md`)

**Doğrulanan Canlı OpenAPI GET Sayısı:** **`60 / 60`** (`0` write route, izole PostGIS `afet360_app` SELECT-only rolüyle 60/60 HTTP `200` doğrulandı: **`36`** `CONNECTED_POPULATED`, **`24`** `CONNECTED_EMPTY`).

| Grup | Uç Nokta Sayısı | Gerçek `/api/v1/tsunami/*` Uç Noktaları |
| --- | ---: | --- |
| TSUNAMI-0/0R Temel | 11 | `/overview`, `/capabilities`, `/sources`, `/methods`, `/variables`, `/geography`, `/events/readiness`, `/model-readiness`, `/data-quality`, `/limitations`, `/cross-hazard-handoffs` |
| TSUNAMI-1/1R Coğrafya & Batimetri | 14 | `/coastal-provinces`, `/coastal-segments`, `/marine-systems`, `/coastline-summary`, `/national-coverage`, `/bathymetry/catalog`, `/rasters`, `/dem-tiles`, `/grid-supports`, `/coastal-profiles`, `/bathymetry/comparisons`, `/vertical-datums`, `/nearshore-adequacy`, `/scientific-readiness` |
| TSUNAMI-2 Tarihsel & Deniz Seviyesi | 7 | `/history/events`, `/history/runups`, `/history/reconciliation`, `/history/field-surveys`, `/history/atlas-summary`, `/sea-level/stations`, `/sea-level/observations` |
| TSUNAMI-3 Kaynak Mekanizmaları | 6 | `/source-mechanisms/seismic`, `/source-mechanisms/fault-scenarios`, `/source-mechanisms/deformation-runs`, `/source-mechanisms/sensitivity`, `/source-mechanisms/nonseismic-gaps`, `/source-mechanisms/benchmarks` |
| TSUNAMI-4 Dalga Yayılımı | 6 | `/propagation/solvers`, `/propagation/benchmarks`, `/propagation/travel-times`, `/propagation/runs`, `/propagation/virtual-gauges`, `/propagation/domain-coverage` |
| TSUNAMI-5 Kıyı Su Basması | 4 | `/inundation/readiness`, `/inundation/pilot-blocks`, `/inundation/connected-screening`, `/inundation/sensitivity-design` |
| TSUNAMI-6 Maruziyet | 4 | `/exposure/pilots`, `/exposure/coastal-buffers`, `/exposure/infrastructure`, `/exposure/disclosures` |
| TSUNAMI-7 İzleme & Erken Uyarı | 4 | `/monitoring/adapters`, `/monitoring/signal-replay`, `/monitoring/bulletins`, `/monitoring/readiness` |
| TSUNAMI-8 Doğrulama & Belirsizlik | 4 | `/verification/classes`, `/verification/metrics`, `/verification/uncertainty`, `/verification/ml-readiness` |
| **TOPLAM** | **60** | **%100 salt okunur GET OpenAPI paritesi** |
