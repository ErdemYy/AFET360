# AFET360 — Çığ Yayılım Modellemesi Salt Okunur API Sözleşmesi (`AVALANCHE_RUNOUT_API_CONTRACT`)

**Tarih:** 27 Aralık 2026 · **Faz:** `AVALANCHE-6` · **Migration:** `av_0007_runout_modeling`  
**Toplam Çığ Salt Okunur GET Endpoint Sayısı:** **`107`** (`93` AV-0..AV-5 + `14` AV-6) · **Yazma Endpoint:** `0`

## 1. Yeni `/api/v1/avalanche/runout/*` Salt Okunur GET Endpoint'leri (14 Adet)

| # | Endpoint | Amaç | Sınırlar & Filtreler |
| --- | --- | --- | --- |
| 1 | `GET /api/v1/avalanche/runout/overview` | AV-6 özet sayaçları ve değişmez statüler | `200`/`503` |
| 2 | `GET /api/v1/avalanche/runout/methods` | 4 yöntem + 8 DOI literatür sicili | `200`/`503` |
| 3 | `GET /api/v1/avalanche/runout/scenarios` | 4 sabit ulaşım açısı senaryosu (`28°/24°/20°/18°`) | `200`/`503` |
| 4 | `GET /api/v1/avalanche/runout/tracks` | DEM yönlendirilmiş olası çığ güzergâhları | `pilot_id`, `starting_zone_group`, sınırlı `bbox`, `limit<=200`, `offset>=0` |
| 5 | `GET /api/v1/avalanche/runout/envelopes` | Senaryo bazlı olası yayılım zarfları | `pilot_id`, `scenario_id`, sınırlı `bbox`, `limit<=200`, `offset>=0` |
| 6 | `GET /api/v1/avalanche/runout/terrain-profiles` | Boyuna topoğrafik profiller ve β-noktası | `pilot_id`, `track_id`, `limit<=200`, `offset>=0` |
| 7 | `GET /api/v1/avalanche/runout/pilot-summaries` | 6 pilot bölge çift sayımsız özetleri | `pilot_id`, `limit<=200`, `offset>=0` |
| 8 | `GET /api/v1/avalanche/runout/provincial-summaries` | 81 il değerlendirme ve `DATA_INSUFFICIENT_UNASSESSED` ayrımı | `province_code`, `limit<=200`, `offset>=0` |
| 9 | `GET /api/v1/avalanche/runout/boundary-censoring` | `535` iç vs `108` AOI-sınır sansür envanteri | `pilot_id`, `limit<=200`, `offset>=0` |
| 10 | `GET /api/v1/avalanche/runout/dynamic-solver-readiness` | AvaFrame/`com1DFA` fizibilite (`DYNAMIC_SOLVER_NOT_RUN`) | `200`/`503` |
| 11 | `GET /api/v1/avalanche/runout/validation-readiness` | Tarihsel footprint doğrulama hazırlığı (`NOT_VALIDATED`) | `limit<=200`, `offset>=0` |
| 12 | `GET /api/v1/avalanche/runout/data-quality` | Veri kalitesi ve çift sayım koruması QA | `scope_level`, `limit<=200`, `offset>=0` |
| 13 | `GET /api/v1/avalanche/runout/map-layers` | Harita katmanı üst verisi (`is_official_hazard_zone=false`) | `200`/`503` |
| 14 | `GET /api/v1/avalanche/runout/artifacts` | Üretilen GeoJSON/JSON artifact SHA-256 sicili | `pilot_id`, `limit<=200`, `offset>=0` |

## 2. Güvenlik ve Bütünlük Garantileri

- `include_synthetic=false` ve `include_superseded=false` varsayılandır.
- `bbox` en fazla `20° × 15°` ile sınırlıdır; geçersiz/aşırı geniş bbox `HTTP 422` döndürür.
- Bağlı-boş DB `HTTP 200` (`CONNECTED_EMPTY`), DB erişilemez `HTTP 503` döndürür.
- Tüm yanıtlar `official_avalanche_hazard_zone=false`, `validated_runout_prediction=false`, `attribution_claim=false` statülerini taşır.
