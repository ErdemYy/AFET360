# AFET360 KuraklÄ±k ModÃ¼lÃ¼ â€” Salt Okunur API SÃ¶zleÅŸmesi (`/api/v1/drought/*`)

**Kod ReferansÄ±:** `apps/api/afet360_api/drought/routes.py` (`apps/api/afet360_api/main.py` iÃ§ine baÄŸlÄ±)  
**EriÅŸim Tipi:** %100 salt okunur `GET` (`limit` 1..200, `offset >= 0`, `SET LOCAL statement_timeout = '5000ms'`)

## 13 Foundation Endpoint'i

| # | Endpoint | AmaÃ§ | DB BoÅŸ Durumu | DB KapalÄ± |
|---|---|---|---|---|
| 1 | `GET /api/v1/drought/capabilities` | ModÃ¼l yetenekleri, kayÄ±t sayÄ±larÄ±, bilimsel sÄ±nÄ±r bayraklarÄ± | `200` (`CONNECTED_EMPTY`) | `503` |
| 2 | `GET /api/v1/drought/taxonomy` | 12 ayrÄ± kuraklÄ±k kavramÄ± taksonomisi | `200` (`CONNECTED_EMPTY`) | `503` |
| 3 | `GET /api/v1/drought/sources` | 30 fail-closed veri kaynaÄŸÄ± (`?category=` filtreli) | `200` (`CONNECTED_EMPTY`) | `503` |
| 4 | `GET /api/v1/drought/variables` | 37 deÄŸiÅŸkenlik birim/derinlik/eÅŸdeÄŸersizlik sicili | `200` (`CONNECTED_EMPTY`) | `503` |
| 5 | `GET /api/v1/drought/indicators` | 16 kuraklÄ±k indeksi ve metodoloji sicili | `200` (`CONNECTED_EMPTY`) | `503` |
| 6 | `GET /api/v1/drought/indicators/{indicator_id}` | Tekil indeks ayrÄ±ntÄ±sÄ± ve ÅŸiddet ÅŸemasÄ± (`404` yoksa) | `200` / `404` | `503` |
| 7 | `GET /api/v1/drought/baseline-definitions` | 1991â€“2020 baseline tanÄ±mlarÄ± (`0/59` GHCN, `0/105` ERA5) | `200` (`CONNECTED_EMPTY`) | `503` |
| 8 | `GET /api/v1/drought/geography/overview` | 81 il yeniden kullanÄ±mÄ±, 25 havza fizibilitesi ve grid sÄ±nÄ±rlarÄ± | `200` (`CONNECTED_EMPTY`) | `503` |
| 9 | `GET /api/v1/drought/methodologies` | SPI/SPEI pencereleri, 3 flash drought ailesi, ÅŸiddet ÅŸemalarÄ± | `200` (`CONNECTED_EMPTY`) | `503` |
| 10 | `GET /api/v1/drought/scientific-readiness` | DÃ¼rÃ¼st hazÄ±rlÄ±k ve bilimsel engel listesi | `200` (`CONNECTED_EMPTY`) | `503` |
| 11 | `GET /api/v1/drought/data-quality` | Meteoroloji yeniden kullanÄ±m kalite sicili | `200` (`CONNECTED_EMPTY`) | `503` |
| 12 | `GET /api/v1/drought/cross-hazard-handoffs` | 6 Ã§apraz afet devir sÃ¶zleÅŸmesi | `200` (`CONNECTED_EMPTY`) | `503` |
| 13 | `GET /api/v1/drought/model-status` | `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `baseline_frozen=false` | `200` (`CONNECTED_EMPTY`) | `503` |

## Zorunlu DÃ¼rÃ¼stlÃ¼k BayraklarÄ±

- `model_status`: `"MODEL_NOT_TRAINED"`
- `readiness_status`: `"NOT_MODEL_READY"`
- `baseline_frozen`: `false`
- `operational_drought_declaration`: `false`
- `official_drought_declaration`: `false`
- `forecast_active`: `false`
- Statik sicil metadata'sÄ± (`metadata_source`) ile veritabanÄ±ndaki kalÄ±cÄ± kayÄ±t sayÄ±sÄ± (`persisted_record_count`) her yanÄ±tta aÃ§Ä±kÃ§a ayrÄ±lÄ±r.


## DROUGHT-1 Ek Salt Okunur Endpoint'leri (+20 â†’ Toplam **33** `GET /api/v1/drought/*`)

| # | Endpoint | AmaÃ§ |
|---|---|---|
| 14 | `GET /api/v1/drought/geography/provinces` | 81 il salt okunur referanslarÄ± |
| 15 | `GET /api/v1/drought/geography/basins` | Hidrolojik havzalar (`basin_source_type` filtreli) |
| 16 | `GET /api/v1/drought/geography/basins/{basin_id}` | Tekil havza ayrÄ±ntÄ±sÄ± (`404` yoksa) |
| 17 | `GET /api/v1/drought/geography/basins/{basin_id}/geometry` | GeoJSON geometri (`<= 2 MiB` gÃ¼venlik sÄ±nÄ±rÄ±) |
| 18 | `GET /api/v1/drought/geography/coverage` | CoÄŸrafi kapsama Ã¶zeti |
| 19 | `GET /api/v1/drought/grids` | Native grid kayÄ±tlarÄ± |
| 20 | `GET /api/v1/drought/grids/{grid_id}/cells` | HÃ¼cre listesi (`?bbox=` doÄŸrulamalÄ±, `422` geÃ§ersiz bbox) |
| 21 | `GET /api/v1/drought/grids/crosswalk` | Alan-korunumlu crosswalk (`nested_level_double_counting_prohibited=true`) |
| 22 | `GET /api/v1/drought/land-cover/classes` | CORINE 2018 kategorik sÄ±nÄ±flarÄ± |
| 23 | `GET /api/v1/drought/land-cover/coverage` | CORINE kapsama durumu (`synthetic_agricultural_mask_fabricated=false`) |
| 24 | `GET /api/v1/drought/land-cover/summaries` | Ä°l/havza kategorik alan Ã¶zetleri |
| 25 | `GET /api/v1/drought/acquisition/status` | BÃ¼tÃ§e (`500 MiB`) ve paket durumu |
| 26 | `GET /api/v1/drought/acquisition/packages` | Resumable paket listesi |
| 27 | `GET /api/v1/drought/assets` | Asset metadata (`is_display_raster_tile_endpoint=false`) |
| 28 | `GET /api/v1/drought/assets/{asset_id}` | Tekil asset metadata (`404` yoksa) |
| 29 | `GET /api/v1/drought/observations/coverage` | AylÄ±k tamlÄ±k muhasebesi |
| 30 | `GET /api/v1/drought/observations/monthly-availability` | Warm-up (24) / Reference (360) / Eval (60) aylÄ±k eriÅŸilebilirlik |
| 31 | `GET /api/v1/drought/baselines/readiness` | Pencere bazlÄ± (1/3/6/9/12/24 ay) SPI/SPEI hazÄ±rlÄ±ÄŸÄ± (`global_baseline_frozen=false`) |
| 32 | `GET /api/v1/drought/quality/station-grid-comparison` | KeÅŸif amaÃ§lÄ± istasyonâ€“grid kÄ±yasÄ± (operasyonel forecast doÄŸrulamasÄ± deÄŸil) |
| 33 | `GET /api/v1/drought/map/layers` | VektÃ¶r/grid metadata katman listesi |


## DROUGHT-2 API Genişlemesi (+20 Endpoint › Toplam 53 GET)
- Mevcut 33 /api/v1/drought/* endpoint'i kırıcı değişiklik olmadan korunmuştur.
- /api/v1/drought/meteorological/* altında 20 yeni salt okunur GET endpoint'i eklenmiştir (detay: [DROUGHT_METEOROLOGICAL_DROUGHT_API_CONTRACT.md](DROUGHT_METEOROLOGICAL_DROUGHT_API_CONTRACT.md)).
- Boş DB CONNECTED_EMPTY, DB hatası 503, limit <= 200, statement_timeout = 5000ms, official_drought_declaration=false.
