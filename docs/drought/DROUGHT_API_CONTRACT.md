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
