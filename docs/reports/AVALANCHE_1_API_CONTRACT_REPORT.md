# AFET360 — AVALANCHE-1 Salt Okunur API Sözleşme Raporu (`AVALANCHE_1_API_CONTRACT_REPORT`)

**Toplam Gerçek OpenAPI GET Route Sayısı:** **`25`** (`11` AV-0 korunan + `14` yeni AV-1; `0` POST/PUT/PATCH/DELETE)  
**Güvenlik ve Dürüstlük Garantileri:**
- Tüm endpoint'lerde `SET LOCAL statement_timeout = '5000ms'`, sınırlı sayfalama (`limit 1..200`, `offset >= 0`), bbox doğrulaması (`422`), `2 MiB` geometri boyut sınırı (`413`), sentetik hariç tutma (`is_synthetic = FALSE`), `CONNECTED_EMPTY` / `CONNECTED_POPULATED` / HTTP `503` davranışı.
- `/api/v1/avalanche/map/layers`: Sahte raster URL üretilmez (`fake_raster_urls_emitted = false`); raster metadata ile render edilebilir katman açıkça ayrılır.

## 14 Yeni AV-1 GET Endpoint'i

1. `GET /api/v1/avalanche/geography/provinces`
2. `GET /api/v1/avalanche/geography/provinces/{province_id}`
3. `GET /api/v1/avalanche/geography/provinces/{province_id}/geometry`
4. `GET /api/v1/avalanche/geography/mountain-domains`
5. `GET /api/v1/avalanche/geography/coverage`
6. `GET /api/v1/avalanche/terrain/tiles`
7. `GET /api/v1/avalanche/terrain/coverage`
8. `GET /api/v1/avalanche/terrain/derivatives`
9. `GET /api/v1/avalanche/terrain/province-summaries`
10. `GET /api/v1/avalanche/terrain/candidates`
11. `GET /api/v1/avalanche/terrain/land-cover`
12. `GET /api/v1/avalanche/terrain/artifacts`
13. `GET /api/v1/avalanche/terrain/data-quality`
14. `GET /api/v1/avalanche/map/layers`
