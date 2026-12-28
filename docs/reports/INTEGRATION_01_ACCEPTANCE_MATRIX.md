# AFET360 — INTEGRATION-01 Kabul Matrisi (Acceptance Matrix)

**Tarih:** 28 Aralık 2026  
**Nihai Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (kullanıcı açık onayı olmadan `ACCEPTED` veya `CLOSED` ilan edilmez)

| # | Kriter | Hedef / Gereksinim | Gerçek Doğrulama Sonucu | Durum |
| --- | --- | --- | --- | --- |
| 1 | İzole dal ve worktree | `antigravity/integration-01-multihazard-backend` @ `AFET360-Integration-01` | Oluşturuldu, orijinal worktree'lere 0 değişiklik | **PASS** |
| 2 | Git ancestry tabanı | Stacked PR zinciri korunarak taban seçimi | `TS_PR64` (`87472a0062`) taban + `FL_PR12`, `LS_PR18`, `EQ_PR7` (backend-only) | **PASS** |
| 3 | Frontend izolasyonu | `apps/web/` 0 değişiklik | `git diff -- apps/web/` boş (`0` dosya) | **PASS** |
| 4 | Wildfire izolasyonu | Kaggle/Drive/lease/ledger/raw arşivlere 0 müdahale | `AFET360`, `CloudAcquisition`, `WildfireML` dokunulmadı | **PASS** |
| 5 | Tekil Alembic migration head | Geriye dönük değişiklik olmadan tek head | `int_0002_permissions_and_audit` (69 revizyon, 0 drift) | **PASS** |
| 6 | Birleşik PostGIS şemaları | 7 afet + çekirdek + integration tek DB'de | `9` şema, `488` tablo, `57` geometri, `42` GiST indeks, `0` unvalidated | **PASS** |
| 7 | Kuraklık 10 tablo `SELECT` onarımı | `afet360_app` salt okunur erişim | `10/10` tablo onarıldı, 0 eksik afet `SELECT` izni | **PASS** |
| 8 | Kısıtlı importer rolü | `afet360_importer` en az yetki | `NOLOGIN`, `NOSUPERUSER`, `DELETE=False`, `operational.jobs SELECT=False` | **PASS** |
| 9 | Upgrade / Downgrade / Re-upgrade | İzole DB'de tam döngü | `head -> base -> head` PASS (`488` tablo) | **PASS** |
| 10 | Backup / Restore | İzole DB'de `pg_dump` -> `pg_restore` | `1.907.717 B` custom dump -> `488/488` tablo geri yüklendi | **PASS** |
| 11 | Gerçek artifact envanteri | Streaming SHA-256, superseded/missing ayrımı | `24` kayıt: `20` `VERIFIED`, `2` `SUPERSEDED_EXCLUDED`, `2` `ARTIFACT_NOT_FOUND` | **PASS** |
| 12 | Ortak importer + idempotency | Dry-run, karantina, audit journal, 2. koşu 0 duplicate | Pass 1 `IMPORTED (1+1)`, Pass 2 `IDEMPOTENT_NOOP (0+0)`, `26` audit, `4` karantina | **PASS** |
| 13 | Birleşik OpenAPI runtime | 7 afet router + 0 çakışma + GET-only | `742` GET endpoint, `0` duplicate, `0` mutasyon | **PASS** |
| 14 | 503 hata çözümleri | Kuraklık 6 sorgu + 10 tablo + Çığ `terrain/coverage` | `637+5` canlı GET taramasında `0` hatalı 503; kapalı DB'de gerçek `503` korundu | **PASS** |
| 15 | Ulusal coğrafya & Cross-hazard | 81 il, native grid koruması, 11 sözleşme, nedensellik yasağı | `/geography/registry` + `/cross-hazard/contracts` PASS | **PASS** |
| 16 | Güvenlik kapıları | Ruff, Mypy, Gitleaks, uv-audit, pnpm-audit, actionlint | Tümü `exit=0` (`0` gevşetme) | **PASS** |
| 17 | Kaynak sınırları | 0 B yeni indirme, CPU-only, RSS < 2 GiB | `0 B` indirme, pik RAM `19,21 MiB`, izole DB `45,44 MiB` | **PASS** |
| 18 | Bilimsel dürüstlük | `MODEL_NOT_TRAINED`, `NOT_CALIBRATED`, `forecast_active=false` | Tüm modüllerde ve otomatik testlerde doğrulandı | **PASS** |
| 19 | Stacked Draft PR & Exact-Head CI | Uzak dal + Draft PR + GitHub Full CI | Push & Draft PR sonrası exact-head CI doğrulanacak | **IN_PROGRESS** |
