# AFET360 — MET-8 NWP ve Ensemble Salt Okunur API Sözleşmesi

**Tarih:** 2026-12-16 | **Önek:** `/api/v1/meteorology/forecasts/` | **Rol:** Salt okunur (`GET`), `afet360_app` `SELECT`-only

Mevcut **107** MET-0..MET-7 endpoint'i korunur; **16** yeni salt okunur endpoint eklenmiştir (toplam **123** meteoroloji endpoint'i). Mevcut `/forecast-status` ve `/model-status` uç noktalarıyla çakışma yoktur.

| # | Endpoint | Amaç | Boş DB / Hata Davranışı |
|---:|---|---|---|
| 1 | `GET /forecasts/overview` | Canlı NWP özeti, 15 hazırlık boyutu, `forecast_active=false` | `503` / `200 CONNECTED_EMPTY` |
| 2 | `GET /forecasts/models` | 24 kavram, 8 NWP kaynağı, 5 doğal grid, 5 çapraz afet handoff | `200` (DB bağımsız) |
| 3 | `GET /forecasts/runs` | Sayfalı model koşuları (`source_id`, `limit/offset`) | `503` / `200 CONNECTED_EMPTY` |
| 4 | `GET /forecasts/runs/{run_id}` | Tek model koşusu detayı | `503` / `404` |
| 5 | `GET /forecasts/assets` | Lisans filtreli GRIB2/NWP varlıkları | `503` / `200 CONNECTED_EMPTY` |
| 6 | `GET /forecasts/assets/{asset_id}` | Tek tahmin varlığı manifest detayı | `503` / `404` |
| 7 | `GET /forecasts/availability` | Yayın kanıtı ve erişilebilirlik kayıtları | `503` / `200 CONNECTED_EMPTY` |
| 8 | `GET /forecasts/strict-as-of` | Fail-closed strict `as-of` özeti (`last_modified_alone_eligible=false`) | `503` / `200 CONNECTED_EMPTY` |
| 9 | `GET /forecasts/deterministic` | Deterministik tahmin varlıkları | `503` / `200 CONNECTED_EMPTY` |
| 10 | `GET /forecasts/ensemble/members` | Üye bazlı (`CONTROL`/`PERTURBED`) decode kayıtları | `503` / `200 CONNECTED_EMPTY` |
| 11 | `GET /forecasts/ensemble/statistics` | Min/maks/ort/medyan/std/P10..P90 (`NOT_CALIBRATED`) | `503` / `200 CONNECTED_EMPTY` |
| 12 | `GET /forecasts/ensemble/exceedance` | Ham eşik aşım oranları (`is_calibrated_probability=false`) | `503` / `200 CONNECTED_EMPTY` |
| 13 | `GET /forecasts/uncertainty` | 10 belirsizlik boyutu (`reliability_score=NULL`) | `503` / `200 CONNECTED_EMPTY` |
| 14 | `GET /forecasts/coverage` | Kaynak kapsamı ve canlı varlık sayısı | `503` / `200 CONNECTED_EMPTY` |
| 15 | `GET /forecasts/quality` | MET-8 kalite ve bütçe kayıtları | `503` / `200 CONNECTED_EMPTY` |
| 16 | `GET /forecasts/readiness` | 15 boyutlu bilimsel hazırlık değerlendirmesi | `503` / `200 CONNECTED_EMPTY` |
