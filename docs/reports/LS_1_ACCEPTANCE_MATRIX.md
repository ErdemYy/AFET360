# AFET360 — LS-1 Kabul Matrisi

**Tarih:** 15 Aralık 2026 · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

| No | Kabul Kriteri | Kanıt | Durum |
| :---: | --- | --- | :---: |
| 1 | LS-0R exact-head CI 19/19 PASS sonrası stacked branch (`antigravity/landslide-ls1-national-geography`) açıldı | `79631052809b5a8af96b049d58ac2bd17241472f`, CI `49593835636` | PASS |
| 2 | 81 il ulusal referans sicili + bölge/UTM/TUREF eşleştirmesi + geodezik alan | `provinces_ref.py`, `test_ls1_national_geography.py` | PASS |
| 3 | İzinli Flood raw artifact'ları SHA-256 doğrulamasıyla read-only yeniden kullanıldı (`0 B` gereksiz indirme) | `7f2bd35a...`, `6a4d9bcb...` | PASS |
| 4 | Empirik `pyproj` geodezik alan ve CRS hata karşılaştırması (tek CRS zorlanmadı) | `crs_analysis.py`, `GET /geography/crs-zones` | PASS |
| 5 | İzole `ls_0001_landslide_foundation` migration'ı (4 tablo, `afet360_app` yalnız `SELECT`, fail-closed CHECK) | `infrastructure/alembic/versions/ls_0001_landslide_foundation.*` | PASS |
| 6 | 8 yeni LS-1 salt okunur endpoint + limit/bbox/404/NOT_AVAILABLE korumaları | `geography_routes.py`, `test_ls1_national_geography.py` | PASS |
| 7 | 6 LS-0 endpoint regresyonu + `MODEL_NOT_TRAINED` / `forecast_active=false` / `official_warning=false` | `test_ls0_foundation.py` (17/17 PASS) | PASS |
| 8 | Zenodo `15017591` (CC BY 4.0) LS-2 planına alındı; `18532071`/`17662343` `LICENSE_REVIEW_REQUIRED` korundu | `LANDSLIDE_LS2_ACQUISITION_PLAN.md`, `source_registry.py` | PASS |
| 9 | MTA/AFAD/MGM lisans engelleri ve SoilGrids 250 m sınırları korundu; uydurma litoloji yok | `geography_routes.py`, `LANDSLIDE_LS2_ACQUISITION_PLAN.md` | PASS |
| 10 | `apps/web/` 0 değişiklik; diğer PR'lar, kalıcı DB ve Wildfire Colab korundu | `git diff --stat apps/web/` | PASS |
| 11 | İzole PostGIS migration & rol testi + 19/19 CI kalite kapısı | LS-1 Draft PR CI koşusu | CI_VERIFIED |
| 12 | Kullanıcı onayı (pilot/holdout sınır dondurma ve LS-2 başlangıcı) | Kullanıcı incelemesi beklenir | REVIEW_REQUIRED |
