# AFET360 — AVALANCHE-9 OpenAPI ve Canlı API Doğrulama Raporu (`AVALANCHE_9_API_VALIDATION_REPORT`)

**Tarih:** 27 Aralık 2026 · **Kaynak:** Çalışan FastAPI `/openapi.json` + İzole PostGIS (`afet360_test_av9`, `afet360_app` SELECT-only rolü)

## 1. OpenAPI Parite Özeti

- **Toplam `/api/v1/avalanche/*` Endpoint Sayısı:** **`138`** (zorla değiştirilmedi; 100% korundu).
- **Salt Okunur Güvenlik:** `138 / 138` yalnızca `GET` metodu (`0` `POST`/`PUT`/`PATCH`/`DELETE`).
- **Parametre Dağılımı:** `131` parametresiz liste/özet/metadata endpoint'i + `7` path-parametreli detay/geometri endpoint'i.
- **Tam 138-Endpoint Tablosu:** [AVALANCHE_FRONTEND_API_PARITY_MATRIX.md](../avalanche/AVALANCHE_FRONTEND_API_PARITY_MATRIX.md).

## 2. İzole PostGIS (`afet360_test_av9`) Üzerinde Canlı API Doğrulaması

AV-9 importer + AV-2R importer ile gerçek bilimsel kayıtlar aktarıldıktan sonra `afet360_app` (SELECT-only) rolüyle tüm `131` parametresiz `GET` endpoint'i canlı HTTP istekleriyle test edilmiştir:

- **HTTP 200 Başarı Oranı:** **`131 / 131`** (`0` hata, `0` 500).
- **Dolu (`CONNECTED_POPULATED`) Endpoint'ler (`23` endpoint):** `/overview`, `/capabilities`, `/sources` (`14`), `/events` (`11`), `/events/sources` (`13`), `/events/impacts` (`12`), `/events/reconciliation` (`4`), `/events/terrain-matches` (`11`), `/events/province-summaries` (`11`), `/events/label-readiness` (`3`), `/events/coverage`, `/events/data-quality`, `/events/readiness`, `/events/statistics`, `/events/temporal-distribution`, `/exposure/province-summaries` (`81`), `/verification/overview` (`6`), `/verification/protocols` (`6`), `/verification/label-readiness` (`11`), `/verification/baselines` (`7`), `/verification/calibration-readiness` (`7`), `/verification/prospective-capture-readiness` (`9`), `/verification/limitations`.
- **Bağlı-Boş (`CONNECTED_EMPTY`) Endpoint'ler (`108` endpoint):** Temiz HTTP `200`, uydurma sıfır veya sahte kayıt yok.
- **HTTP 422 Parametre Doğrulaması:** `/api/v1/avalanche/verification/label-readiness?limit=99999` → **`HTTP 422`** (`PASS`).
- **HTTP 503 DB Erişilemez Davranışı:** `test_av9_138_openapi_get_parity_and_immutable_scientific_statuses` (`_BrokenDbConn`) → **`HTTP 503`** (`PASS`).
