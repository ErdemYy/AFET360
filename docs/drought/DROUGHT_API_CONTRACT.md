# AFET360 Kuraklık Modülü — Salt Okunur API Sözleşmesi (`/api/v1/drought/*`)

**Kod Referansı:** `apps/api/afet360_api/drought/routes.py` (`apps/api/afet360_api/main.py` içine bağlı)  
**Erişim Tipi:** %100 salt okunur `GET` (`limit` 1..200, `offset >= 0`, `SET LOCAL statement_timeout = '5000ms'`)

## 13 Foundation Endpoint'i

| # | Endpoint | Amaç | DB Boş Durumu | DB Kapalı |
|---|---|---|---|---|
| 1 | `GET /api/v1/drought/capabilities` | Modül yetenekleri, kayıt sayıları, bilimsel sınır bayrakları | `200` (`CONNECTED_EMPTY`) | `503` |
| 2 | `GET /api/v1/drought/taxonomy` | 12 ayrı kuraklık kavramı taksonomisi | `200` (`CONNECTED_EMPTY`) | `503` |
| 3 | `GET /api/v1/drought/sources` | 30 fail-closed veri kaynağı (`?category=` filtreli) | `200` (`CONNECTED_EMPTY`) | `503` |
| 4 | `GET /api/v1/drought/variables` | 37 değişkenlik birim/derinlik/eşdeğersizlik sicili | `200` (`CONNECTED_EMPTY`) | `503` |
| 5 | `GET /api/v1/drought/indicators` | 16 kuraklık indeksi ve metodoloji sicili | `200` (`CONNECTED_EMPTY`) | `503` |
| 6 | `GET /api/v1/drought/indicators/{indicator_id}` | Tekil indeks ayrıntısı ve şiddet şeması (`404` yoksa) | `200` / `404` | `503` |
| 7 | `GET /api/v1/drought/baseline-definitions` | 1991–2020 baseline tanımları (`0/59` GHCN, `0/105` ERA5) | `200` (`CONNECTED_EMPTY`) | `503` |
| 8 | `GET /api/v1/drought/geography/overview` | 81 il yeniden kullanımı, 25 havza fizibilitesi ve grid sınırları | `200` (`CONNECTED_EMPTY`) | `503` |
| 9 | `GET /api/v1/drought/methodologies` | SPI/SPEI pencereleri, 3 flash drought ailesi, şiddet şemaları | `200` (`CONNECTED_EMPTY`) | `503` |
| 10 | `GET /api/v1/drought/scientific-readiness` | Dürüst hazırlık ve bilimsel engel listesi | `200` (`CONNECTED_EMPTY`) | `503` |
| 11 | `GET /api/v1/drought/data-quality` | Meteoroloji yeniden kullanım kalite sicili | `200` (`CONNECTED_EMPTY`) | `503` |
| 12 | `GET /api/v1/drought/cross-hazard-handoffs` | 6 çapraz afet devir sözleşmesi | `200` (`CONNECTED_EMPTY`) | `503` |
| 13 | `GET /api/v1/drought/model-status` | `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `baseline_frozen=false` | `200` (`CONNECTED_EMPTY`) | `503` |

## Zorunlu Dürüstlük Bayrakları

- `model_status`: `"MODEL_NOT_TRAINED"`
- `readiness_status`: `"NOT_MODEL_READY"`
- `baseline_frozen`: `false`
- `operational_drought_declaration`: `false`
- `official_drought_declaration`: `false`
- `forecast_active`: `false`
- Statik sicil metadata'sı (`metadata_source`) ile veritabanındaki kalıcı kayıt sayısı (`persisted_record_count`) her yanıtta açıkça ayrılır.


## DROUGHT-1 Ek Salt Okunur Endpoint'leri (+20 → Toplam **33** `GET /api/v1/drought/*`)

| # | Endpoint | Amaç |
|---|---|---|
| 14 | `GET /api/v1/drought/geography/provinces` | 81 il salt okunur referansları |
| 15 | `GET /api/v1/drought/geography/basins` | Hidrolojik havzalar (`basin_source_type` filtreli) |
| 16 | `GET /api/v1/drought/geography/basins/{basin_id}` | Tekil havza ayrıntısı (`404` yoksa) |
| 17 | `GET /api/v1/drought/geography/basins/{basin_id}/geometry` | GeoJSON geometri (`<= 2 MiB` güvenlik sınırı) |
| 18 | `GET /api/v1/drought/geography/coverage` | Coğrafi kapsama özeti |
| 19 | `GET /api/v1/drought/grids` | Native grid kayıtları |
| 20 | `GET /api/v1/drought/grids/{grid_id}/cells` | Hücre listesi (`?bbox=` doğrulamalı, `422` geçersiz bbox) |
| 21 | `GET /api/v1/drought/grids/crosswalk` | Alan-korunumlu crosswalk (`nested_level_double_counting_prohibited=true`) |
| 22 | `GET /api/v1/drought/land-cover/classes` | CORINE 2018 kategorik sınıfları |
| 23 | `GET /api/v1/drought/land-cover/coverage` | CORINE kapsama durumu (`synthetic_agricultural_mask_fabricated=false`) |
| 24 | `GET /api/v1/drought/land-cover/summaries` | İl/havza kategorik alan özetleri |
| 25 | `GET /api/v1/drought/acquisition/status` | Bütçe (`500 MiB`) ve paket durumu |
| 26 | `GET /api/v1/drought/acquisition/packages` | Resumable paket listesi |
| 27 | `GET /api/v1/drought/assets` | Asset metadata (`is_display_raster_tile_endpoint=false`) |
| 28 | `GET /api/v1/drought/assets/{asset_id}` | Tekil asset metadata (`404` yoksa) |
| 29 | `GET /api/v1/drought/observations/coverage` | Aylık tamlık muhasebesi |
| 30 | `GET /api/v1/drought/observations/monthly-availability` | Warm-up (24) / Reference (360) / Eval (60) aylık erişilebilirlik |
| 31 | `GET /api/v1/drought/baselines/readiness` | Pencere bazlı (1/3/6/9/12/24 ay) SPI/SPEI hazırlığı (`global_baseline_frozen=false`) |
| 32 | `GET /api/v1/drought/quality/station-grid-comparison` | Keşif amaçlı istasyon–grid kıyası (operasyonel forecast doğrulaması değil) |
| 33 | `GET /api/v1/drought/map/layers` | Vektör/grid metadata katman listesi |


## DROUGHT-2 API Geni�lemesi (+20 Endpoint � Toplam 53 GET)
- Mevcut 33 /api/v1/drought/* endpoint'i k�r�c� de�i�iklik olmadan korunmu�tur.
- /api/v1/drought/meteorological/* alt�nda 20 yeni salt okunur GET endpoint'i eklenmi�tir (detay: [DROUGHT_METEOROLOGICAL_DROUGHT_API_CONTRACT.md](DROUGHT_METEOROLOGICAL_DROUGHT_API_CONTRACT.md)).
- Bo� DB CONNECTED_EMPTY, DB hatas� 503, limit <= 200, statement_timeout = 5000ms, official_drought_declaration=false.
