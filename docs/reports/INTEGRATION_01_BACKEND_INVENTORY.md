# AFET360 — INTEGRATION-01 Birleşik Backend Envanteri

**Tarih:** 28 Aralık 2026  
**Doğrulama Yöntemi:** Çalışan `create_app().openapi()`, dosya sistemi Python modül sayımı ve canlı izole PostgreSQL 17.11 / PostGIS 3.6.4 şema sorgusu.

## 1. Gerçek OpenAPI Endpoint ve Python Modül Envanteri

| Paket / Prefix | Python Modül Sayısı | OpenAPI GET Sayısı | PostgreSQL Şeması | Tablo Sayısı |
| --- | --- | --- | --- | --- |
| `avalanche` (`/api/v1/avalanche`) | 17 | 138 | `avalanche` | 104 |
| `drought` (`/api/v1/drought`) | 19 | 190 | `drought` | 121 |
| `earthquake` (`/api/v1/earthquakes`) | 20 | 82 | `science` (32 EQ + 26 çekirdek) | 58 |
| `flood` (`/api/v1/flood`) | 15 | 32 | `flood` | 21 |
| `landslide` (`/api/v1/landslide`) | 20 | 45 | `landslide` | 24 |
| `meteorology` (`/api/v1/meteorology`) | 22 | 140 | `meteorology` | 91 |
| `tsunami` (`/api/v1/tsunami`) | 18 | 60 | `tsunami` | 56 |
| `integration` (`/api/v1/integration`) | 6 | 5 | `integration` | 2 |
| Çekirdek platform (`operational`, `science`, `terrain`, `_root`) | 59 | 50 | `operational` | 11 |
| **TOPLAM** | **196** | **742** | **9 şema** | **488** |

- **Route çakışması (duplicate method+path):** `0`
- **GET dışı mutasyon endpoint'i:** `0` (`Methods: {'GET': 742}`)

## 2. Mevcut Modül Bazlı Importer ve Edinim Araçları (`scripts/`)
Toplam `91` script içinde `13` özel importer/ingest aracı doğrulanmıştır:
- Earthquake: `import_earthquake_archives.py`, `persist_eshm20_hazard.py`, `populate_eq_be2.py`
- Flood: `flood_fl1_ingest.py`, `flood_fl2_seed_sources.py`
- Avalanche: `avalanche_av1..av5_import_isolated.py`, `avalanche_av9_artifact_importer.py`
- Drought: `drought_dr10_artifact_importer.py`
- Tsunami: `tsunami_ts1_import_isolated.py`
- Ortak Entegrasyon Orkestratörü (INTEGRATION-01): `apps/api/afet360_api/integration/importer.py`

## 3. Bilimsel Motorlar ve Sınırlar
- Tüm 7 modülün bilimsel motorları salt okunur / araştırma modunda birleştirilmiştir.
- `forecast_active = false` ve `official_warning = false` tüm modüllerde korunmuştur.
- Wildfire tarihsel edinimi ayrı Kaggle/Drive çalışma hattında izole bırakılmıştır.
