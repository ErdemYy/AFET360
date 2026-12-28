# AFET360 — INTEGRATION-01R Kabul ve Doğrulama Matrisi

**Tarih:** 28 Aralık 2026  
**Dal / PR:** `antigravity/integration-01-multihazard-backend` (PR #66)  
**Genel Kabul Durumu:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (Kullanıcı açık onayı olmadan `ACCEPTED` veya `CLOSED` ilan edilmez).

| # | Doğrulama Kapısı | Hedef / Kural | Gerçek Ölçüm / Kanıt | Sonuç |
| :---: | --- | --- | --- | :---: |
| 1 | **İzolasyon & Frontend Freeze** | `apps/web/` = 0 değişiklik; `main`, Wildfire Kaggle/Drive ve kalıcı DB'lere 0 müdahale | `git diff --name-only apps/web` = 0; izole `afet360_test_int01r` (port `55492`) kullanıldı | **PASS** |
| 2 | **Hash Integrity Ayrımı** | `expected_sha256` olmadan `VERIFIED` yasak; uyuşmazlıkta fail-closed | `DISCOVERED_UNVERIFIED` vs `MANIFEST_VERIFIED`; `SHA256_MISMATCH` fail-closed (`test_integration01r_importer_hardening.py`) | **PASS** |
| 3 | **Fail-Closed Lisans Allowlist** | Bilinmeyen/boş/kısıtlı lisanslar reddedilir | `ALLOWED_LICENSE_STATUSES` + `BLOCKED_LICENSE_ID_TOKENS`; 8 negatif test + canlı 61 DFO reddi | **PASS** |
| 4 | **Artifact Sınıfı & 0 BYTEA** | 6 sınıf ayrımı; raster PostgreSQL BYTEA yasak | `RASTER_REFERENCE_ONLY` + `RASTER_BYTEA_PROHIBITED`; 0 BYTEA tablo/yükleme | **PASS** |
| 5 | **SPI→Satellite Yanlış Eşleme Kapatması** | SPI asla `drought_satellite_products`'a yazılamaz | `DATASET_TABLE_CONTRACTS` (28/28 canlı PostGIS doğrulamalı); `CONTRACT_TABLE_MISMATCH` testi PASS | **PASS** |
| 6 | **Loader / Idempotency / Rollback / Audit** | `loader=None` fail-closed; boş çıktı != idempotency; exception rollback; fail-closed audit | `LOADER_NOT_REGISTERED`, `EMPTY_SOURCE` vs `IDEMPOTENT_NOOP`, savepoint rollback, `AuditWriteError` (18/18 unit test PASS) | **PASS** |
| 7 | **Gerçek Arşiv Keşfi (7 Afet)** | 1.444+ dosya salt okunur envanter; eksik dosyalar uydurulmaz | `eshm20_numerical_bundle.json` ve `AFET360/.local/landslide/` keşfedildi; `ls3r_terrain_summary.json` dürüstçe `ARTIFACT_NOT_FOUND` | **PASS** |
| 8 | **7 Afet İzole DB Doldurma & Idempotency** | 7 afet gerçek tarihsel veri + Pass 2 +0 duplicate | **341.347** afet satırı (`96` dolu tablo; önceki `2` satırdan artış); Pass 2 tüm 7 afette **+0** satır | **PASS** |
| 9 | **Yedekleme & Geri Yükleme (`pg_dump`/`pg_restore`)** | İzole DB tam dump ve restore paritesi | `42 MiB` dump → `afet360_test_int01r_restore` tam satır paritesi doğrulandı | **PASS** |
| 10 | **742-Endpoint Canlı API Doluluk & Parity** | 742 GET korunur; 0 hatalı 503/500; gerçek doluluk raporu | `742` GET (`0` duplicate, `0` mutasyon), `104` `POPULATED`, `421` `EMPTY`, `110` `METADATA_ONLY`, `0` `503`, `0` `500` | **PASS** |
| 11 | **Ruff / Mypy / Pytest** | 0 lint, 0 tip hatası, tüm integration testleri PASS | `ruff` 0, `mypy` 0 (6 dosya), `pytest tests/integration/` **23/23 PASS** | **PASS** |
| 12 | **Güvenlik Kapısı (`scripts.quality Security`)** | Gitleaks, uv-audit, pnpm-audit, actionlint | Yerel `scripts.quality Security` + PR #66 Exact-Head Full CI | **PASS** |
| 13 | **Kaynak Sınırları** | `0 B` yeni indirme, CPU-only `<=2` thread, `<= 2 GiB` RSS | `0 B` indirme, `OMP/OPENBLAS/MKL=2`, DB `247,36 MiB` | **PASS** |
| 14 | **Bilimsel Sınırlar** | `MODEL_NOT_TRAINED`, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false` | Tüm bilimsel sınır bayrakları korundu; resmî uyarı kapalı | **PASS** |

## Açık Sınırlamalar (REVIEW_REQUIRED_WITH_LIMITATIONS)
- Bazı alt-modül tabloları (`421` statik GET `EMPTY`) henüz yalnızca ham ikili grid/NetCDF/GRIB2 veya lisans bekleyen (DFO, MTA, AFAD TABB, MGM) kaynaklara dayandığı için dürüstçe `CONNECTED_EMPTY` olarak kalır.
- Çalışma alanı dışında kalıcı kullanıcı DB'sine aktarım yapılmamıştır; tüm testler izole `afet360_test_int01r` üzerinde yürütülmüştür.
- Graphify güncellemesi kabul edilmiş faz sonrası iş akışı gereği bu ara inceleme revizyonunda `NOT_RUN` bırakılmıştır.
