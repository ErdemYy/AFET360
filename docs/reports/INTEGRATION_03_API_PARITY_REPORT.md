# AFET360 — INTEGRATION-03 + LIVE-0 API Parity ve Muhasebe Raporu

**Tarih:** 29 Aralık 2026  
**Denetim Aracı:** `scripts/integration03_full_parity_audit.py`  
**Çalışma Zamanı:** Tek FastAPI (`apps/api/afet360_api/main.py`) · Salt okunur `afet360_app` rolü → izole dolu `afet360_test_research` (`11,11 s`).

---

## 1. OpenAPI Sözleşme Doğrulaması vs Gerçek Runtime Ayrımı

| Kategori | OpenAPI Sözleşme Sayısı | Durum |
| --- | ---: | --- |
| Mevcut 7-Afet + Platform + Integration GET Rotaları | **742** (`642` statik + `100` parametreli `{id}`) | **%100 korundu** (`0` değişiklik, `0` çakışma, `0` mutasyon) |
| Eklemeli LIVE-0 Salt Okunur GET Rotaları (`/api/v1/live/*`) | **6** (`6` statik + `0` parametreli) | Eklemeli (`status`, `sources/health`, `retrievals/latest`, `freshness`, `coverage`, `audit`) |
| **Birleşik Toplam OpenAPI GET** | **748** (`648` statik + `100` parametreli) | `test_unified_openapi_all_seven_hazards_no_duplicates` PASS |

## 2. Modül Bazında Tam Runtime Muhasebesi (`populated + empty + metadata + 404 + 422 + 5xx == çalıştırılan`)

| Modül | Toplam GET | Statik GET | Dolu (`POPULATED`) | Boş (`EMPTY`) | `METADATA_ONLY` | `404` | `422` | `5xx` | Parametreli (`{id}`) | Çalıştırılan Param | Param `200` | Param `404` | Param `5xx` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Earthquake** | 82 | 57 | **39** *(önce 20)* | 1 | 17 | 0 | 0 | **0** | 25 | 15 | 10 | 5 | **0** |
| **Tsunami** | 60 | 60 | **36** | 24 | 0 | 0 | 0 | **0** | 0 | 0 | 0 | 0 | **0** |
| **Drought** | 190 | 182 | **18** | 164 | 0 | 0 | 0 | **0** | 8 | 4 | 1 | 3 | **0** |
| **Meteorology** | 140 | 121 | **12** | 96 | 13 | 0 | 0 | **0** | 19 | 11 | 6 | 5 | **0** |
| **Avalanche** | 138 | 131 | **11** | 120 | 0 | 0 | 0 | **0** | 7 | 5 | 5 | 0 | **0** |
| **Core Platform** | 50 | 34 | **6** | 11 | 10 | 1 | 6 | **0** | 16 | 0 | 0 | 0 | **0** |
| **Integration** | 5 | 5 | **2** | 0 | 3 | 0 | 0 | **0** | 0 | 0 | 0 | 0 | **0** |
| **Flood** | 32 | 20 | 0* | 1 | 19 | 0 | 0 | **0** | 12 | 8 | 1 | 7 | **0** |
| **Landslide** | 45 | 32 | 0* | 0 | 32 | 0 | 0 | **0** | 13 | 9 | 6 | 3 | **0** |
| **LIVE-0 (`/api/v1/live/*`)** | 6 | 6 | 0 | 2 | 4 | 0 | 0 | **0** | 0 | 0 | 0 | 0 | **0** |
| **TOPLAM** | **748** | **648** | **124** | **419** | **98** | **1** | **6** | **0** | **100** | **52** | **29** | **23** | **0** |

- **Statik Muhasebe Denklemi:** `124 + 419 + 98 + 1 + 6 + 0 = 648 == 648` (**%100 tam eşitlik**).
- **Parametreli Muhasebe Denklemi:** `29 (200) + 23 (404) + 0 (422) + 0 (5xx) = 52 == 52` gerçek DB kimliğiyle çalıştırılan + `48` boş alt-tablo / kimliksiz yol = `100 == 100` (**%100 tam eşitlik**).
- **Artçı Deprem 15 Ayrıntı Sorgusu:** 5 dizi × (`observed-series`, `stai`, `uncertainty`) = **`15 / 15 HTTP 200`**, **`0 / 15 HTTP 404`**.
