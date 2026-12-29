# AFET360 — INTEGRATION-03 + LIVE-0 Kabul Matrisi

**Tarih:** 29 Aralık 2026  
**Dal:** `antigravity/integration-03-live0-foundation` (Worktree: `C:/Users/Erdem/Documents/AFET360-Integration-03`)  
**Genel Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (Kullanıcı açık onayı olmadan `ACCEPTED`, `CLOSED`, `main` merge, sürekli canlı edinim, model eğitimi veya resmî uyarı aktivasyonu başlatılmaz).

| # | Kabul Kapısı | Hedef / Sınır | Gerçek Kanıt / Ölçüm | Sonuç |
| :---: | --- | --- | --- | :---: |
| 1 | **Git Güvenliği & İzolasyon** | PR #66 (`689ed62`) ⊂ PR #67 (`ae5b978`), yeni dal/worktree, `apps/web/` 0 değişiklik, Wildfire/kalıcı DB 0 temas | `IS_ANCESTOR_EXIT=0`; `git diff ae5b978 -- apps/web/` boş | **PASS** |
| 2 | **Deprem Regresyonu (3 Hata + 15 404)** | EQ-BE2 (`APPROXIMATE_SPARSE_KNN_MST`), EQ-BE3 (`252` ESHM20 eğri + `8` raster), EQ-BE4 (`15/15` artçı ayrıntı `200`) | `11.026` kümeleme, `252` eğri, `8` raster, `15/15` HTTP 200 (`0` 404), `39/57` dolu Deprem GET | **PASS** |
| 3 | **33 Atlanan Playwright Muhasebesi** | Tek tek sınıflandırma; atlananlar başarılı sayılmaz | `32` `AFET360_EQ_E2E_URL` + `1` `AFET360_METEOROLOGY_QA` = `33` açıkça sınıflandırıldı | **PASS** |
| 4 | **Ortak İzole Araştırma DB Hazırlığı** | `compose.research.yaml`, kalıcı izole volume, migration, idempotent import, backup/restore | `359.471` afet satırı (`102` dolu tablo), `258,0 MiB`, `42,46 MiB` `pg_dump`/`pg_restore` `exact_parity=true` | **PASS** |
| 5 | **API Parity Muhasebesi** | `742` GET korunur + `6` eklemeli LIVE-0 GET; tam toplamsal eşitlik | `648/648` statik (`124+419+98+1+6+0`), `52/52` çalıştırılan parametreli, `0` `5xx` | **PASS** |
| 6 | **LIVE-0 Kaynak Sicili (8 Afet)** | 7 afet + Wildfire; fail-closed lisans/izin | `29` kaynak (`14` açık/araştırma, `15` fail-closed); Wildfire Kaggle izole | **PASS** |
| 7 | **LIVE-0 Edinim Motoru & Zamansal Sözleşme** | TLS, timeout, retry/backoff, rate-limit, ETag, watermark, QC, karantina, 8 zaman alanı | `apps/api/afet360_api/live/*`, 0 yeni bağımlılık, `test_live0_foundation.py` `6/6 PASS` | **PASS** |
| 8 | **İzole Canlı Pilotlar (`<= 30 MiB`)** | En fazla 3 küçük pilot, `<= 10 MiB`/pilot, duplicate koruması, fail-closed | USGS (`4,48 KiB`, Pass 2 `304`), Open-Meteo (`3,23 KiB`, `48/48` dup), IOC (`3,76 MiB`, `39/39` dup); toplam `3,77 MiB` | **PASS** |
| 9 | **Scheduler & Bilimsel Sınırlar** | `live_scheduler_active=false`, `forecast_active=false`, `official_warning=false`, `MODEL_NOT_TRAINED` | Tüm değişmez bayraklar kod ve API düzeyinde doğrulandı | **PASS** |
| 10 | **Kalite, Test ve Güvenlik Kapıları** | Ruff, mypy, pytest, Vitest, Gitleaks, uv-audit, pnpm-audit, actionlint, Exact-Head Full CI | `ruff` 0, `mypy` 0 (12 dosya), `pytest tests/integration/` `29/29 PASS`, Vitest `70/70 PASS`, Security `4/4 PASS`, Draft PR Full CI | **PASS** |

## Açık Sınırlamalar
- Standart CI'da `33` Playwright testi opt-in ortam değişkenleri (`AFET360_EQ_E2E_URL`, `AFET360_METEOROLOGY_QA`) nedeniyle `SKIP` durumundadır.
- Kurumsal izin/kimlik doğrulama gerektiren 15 canlı kaynak (`AFAD`, `Kandilli`, `MGM`, `DSİ`, `GloFAS`, `GPM IMERG`, `ERA5-Land CDS`, `NASA FIRMS MAP_KEY`, `SMAP`, `NEAMTWS`) fail-closed kapalıdır.
- `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, `live_scheduler_active=false` korunur; Graphify `NOT_RUN`.
