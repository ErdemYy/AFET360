# AFET360 — TSUNAMI-0 Kabul Matrisi (`TSUNAMI_0_ACCEPTANCE_MATRIX.md`)

**Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · **TSUNAMI-1:** **`PLANNED_NOT_STARTED`**

| # | Gereksinim | Kanıt / Doğrulama | Durum |
| --- | --- | --- | --- |
| 1 | Sabit backend checkpoint (`4167f9eb...`, PR #53) üzerinden izole branch & worktree | `antigravity/tsunami-ts0-foundation` @ `AFET360-Tsunami-Foundation`; `main` & PR #54 dokunulmadı | **PASS** |
| 2 | Ulusal 81 il & 7 kıyı/kaynak sistemi (iç illere sıfır risk/güvenli yok) | `readiness.py` + `test_ts0_geography_81_provinces_and_no_zero_risk_interior` | **PASS** |
| 3 | 26 bilimsel kavram + 8 kesin ayrı ürün sınıfı | `taxonomy.py` + `test_ts0_immutable_scientific_boundaries_and_taxonomy` | **PASS** |
| 4 | 23 gerçek veri kaynağı TLS doğrulaması & fail-closed lisans kapısı | Canlı prob (`7.217 B`, `verify=True`) + `source_registry.py` + testler | **PASS** |
| 5 | 13 fiziksel model/yöntem/çözücü kaydı (0 simülasyon çalıştırıldı) | `method_registry.py` + `TSUNAMI_METHOD_REGISTRY.md` | **PASS** |
| 6 | 20 alanlı kanonik tarihsel olay sözleşmesi ve bütünlük kuralları | `contracts.py` + `test_ts0_historical_event_integrity_invariants` | **PASS** |
| 7 | 28 fiziksel değişken, dikey datum ayrımı, birim & koordinat reddi | `variable_registry.py` + `test_ts0_units_coordinates_and_vertical_datum_separation` | **PASS** |
| 8 | 4 salt okunur çapraz afet handoff'u (diğer modüllerde 0 runtime değişikliği) | `taxonomy.py` + çoklu afet regresyon testleri (`33/33 PASS`) | **PASS** |
| 9 | Additive PostGIS migration `ts_0001_foundation` (13 tablo, 0 BYTEA, SELECT-only) | İzole PostGIS upgrade/downgrade/re-upgrade & rol QA **PASS** (`17,56 s`) | **PASS** |
| 10 | 11 salt okunur `/api/v1/tsunami/*` GET API (`CONNECTED_EMPTY`, `503`, `422`, OpenAPI) | `routes.py` + `test_ts0_api_endpoints_empty_503_422_and_openapi_parity` | **PASS** |
| 11 | 14+ değişmez bilimsel sınır bayrağı (`MODEL_NOT_TRAINED` vb.) | `__init__.py` + API yanıtları + DB CHECK kısıtları | **PASS** |
| 12 | Veri & donanım bütçesi (`<= 20 MiB`, CPU-only, `<= 2 GiB` RSS) | `7.217 B` transfer, `103,90 MiB` Peak OS RSS, `0 B` ham indirme | **PASS** |
| 13 | 13 zorunlu dokümantasyon + `PROJECT_STATUS.md` & `AGENT_HANDOFF.md` | `docs/tsunami/` (9) + `docs/reports/` (4) + proje durum/devir güncellemeleri | **PASS** |
| 14 | Frontend sınırı (`apps/web/` = 0 değişiklik) | `git status --short apps/web/` boş (`0` dosya) | **PASS** |
| 15 | Ruff, Mypy, Güvenlik ve Stacked Draft PR Exact-Head Full CI | Ruff `0`, Mypy `0`, Security + GitHub Full CI doğrulanacak | **IN_PROGRESS** |
| 16 | Graphify tek-graf politikası | Faz kabulü öncesi `NOT_RUN` (açıkça raporlandı) | **NOT_RUN** |
