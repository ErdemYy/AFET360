# AFET360 — MET-3 Klimatoloji ve Ekstrem İndeksler API Sözleşmesi

**Kapsam:** Salt okunur `13` yeni MET-3 endpointi (mevcut `37` MET-0/MET-1/MET-2 endpointiyle toplam **`50` endpoint**).  
**Güvenlik ve Gizlilik:** Yerel mutlak dosya yolları API üzerinden ifşa edilmez (`relative_asset_key` kullanılır); çevrimdışı araştırma sayıları canlı DB sayısı olarak sabit kodlanmaz; `is_synthetic = FALSE` varsayılan filtresi uygulanır; DB erişilemezse `503`, boşsa `CONNECTED_EMPTY` döner.

## 1. MET-3 Endpoint Listesi
| Yöntem | Yol | Mod | Açıklama |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/meteorology/climatology/overview` | Canlı DB | 1991–2020 (`10.958` gün) & 2021–2025 (`1.826` gün) özeti, `baseline_frozen=false`, Drought/Avalanche handoff |
| `GET` | `/api/v1/meteorology/climatology/baselines` | Canlı DB | Klimatoloji koşuları (`ERA5_REANALYSIS_CLIMATOLOGY` vs `STATION_OBSERVED_CLIMATOLOGY`) |
| `GET` | `/api/v1/meteorology/climatology/assets` | Canlı DB | Klimatoloji türetilmiş varlık metadata'sı (SHA-256, CRS, çözünürlük, bütünlük) |
| `GET` | `/api/v1/meteorology/climatology/assets/{asset_id}` | Canlı DB | Tekil klimatoloji varlık detayı (`404` bulunamazsa) |
| `GET` | `/api/v1/meteorology/climatology/stations` | Canlı DB | İstasyon klimatolojisi; WMO-No.1203 ve AFET360 hazırlık bayrakları ayrı |
| `GET` | `/api/v1/meteorology/climatology/coverage` | Canlı DB | Günlük grid varlık kapsama ve byte/gün özeti |
| `GET` | `/api/v1/meteorology/climatology/quality` | Canlı DB | Klimatoloji ve ekstrem indeks kalite kapısı kayıtları |
| `GET` | `/api/v1/meteorology/extremes/indices` | Metadata-only | 15 çekirdek ETCCDI/WMO ekstrem indeks tanımı |
| `GET` | `/api/v1/meteorology/extremes/indices/{index_id}` | Metadata-only | Tekil ekstrem indeks matematiksel tanımı ve parite durumu (`404` geçersizse) |
| `GET` | `/api/v1/meteorology/extremes/annual` | Canlı DB | Yıllık ekstrem indeks varlıkları (`index_id`, `period_year` filtreli) |
| `GET` | `/api/v1/meteorology/extremes/seasonal` | Canlı DB | Mevsimsel ekstrem indeks varlıkları (`season_code` filtreli) |
| `GET` | `/api/v1/meteorology/extremes/provinces` | Canlı DB | 81 il alan-ağırlıklı ekstrem özetleri (`area_weighted_mean`, `cell_max`, `coverage_fraction`) |
| `GET` | `/api/v1/meteorology/extremes/evaluation` | Canlı DB | 2021–2025 değerlendirme dönemi ekstrem indeks varlıkları |
