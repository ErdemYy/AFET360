# AFET360 — MET-0 Kabul Matrisi

**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (Kullanıcı kabulü olmadan `ACCEPTED` / `CLOSED` ilan edilmez.)

| # | Kabul Kriteri | Durum | Kanıt / Konum |
| --- | --- | --- | --- |
| 1 | Read-only repository & mevcut meteoroloji audit | PASS | `main` (`01c7b99`), 13 worktree, PR #6–#18, Alembic `0010`, `/api/v1/weather/*` envanteri |
| 2 | Bağımsız branch ve worktree izolasyonu | PASS | `antigravity/meteorology-met0-foundation` · `C:\Users\Erdem\Documents\AFET360-Meteorology` |
| 3 | Türkiye 81 il kapsamı & Muğla bağımlılıksız grid analizi | PASS | `capabilities.py` (`province_count=81`, `mugla_pilot_dependency=false`) & `METEOROLOGY_SCIENTIFIC_FOUNDATION.md` |
| 4 | 19 sınıflı meteorolojik afet taksonomisi (WMO/MGM/ESSL) | PASS | `taxonomy.py` & `METEOROLOGY_TAXONOMY.md` |
| 5 | 13 bilimsel kavramın kesin ayrımı | PASS | `taxonomy.py` (`METEOROLOGICAL_CONCEPTS`) |
| 6 | Doğrulanmış DOI/URL literatür taraması | PASS | `METEOROLOGY_LITERATURE_REVIEW.md` (uydurma yayın/DOI sıfır) |
| 7 | Türkiye kurumsal + uluslararası kaynaklar (18 kaynak, 27 alan) | PASS | `source_registry.py` & `METEOROLOGY_DATA_SOURCE_REGISTRY.md` |
| 8 | Fail-closed kaynak lisans ve erişim kapısı | PASS | `enforce_fail_closed_ingestion_gate` + pytest doğrulaması |
| 9 | ESWD >25 kayıt ve QC0–QC2 politikası | PASS | `essl_eswd` (`LICENSE_REVIEW_REQUIRED`, `production_ingestion_eligible=false`) |
| 10 | 27 meteorolojik değişken sicili ve birim dönüşüm testleri | PASS | `variable_registry.py`, `contracts.py`, `test_met0_foundation.py` |
| 11 | 1991–2020 aday klimatoloji & 16 ETCCDI/rüzgâr tanımı (donmamış) | PASS | `CLIMATOLOGY_INDICES` (`baseline_frozen=false`) & `METEOROLOGY_CLIMATOLOGY_PROTOCOL.md` |
| 12 | NWP 7 zaman alanı, strict as-of ve ensemble sözleşmeleri | PASS | `ForecastTemporalEnvelope`, `EnsembleSummaryContract`, `METEOROLOGY_NWP_ARCHITECTURE.md` |
| 13 | Tarihsel olay sözleşmesi (kaynak ≠ kanonik, bilinmeyen tarih) | PASS | `EventSourceRecordContract`, `CanonicalExtremeEventContract`, `METEOROLOGY_EXTREME_EVENT_PROTOCOL.md` |
| 14 | Cross-hazard meteorolojik arayüz (8 ilişki, nedensellik yok) | PASS | `CROSS_HAZARD_RELATIONS` (`is_deterministic_causality=false`) |
| 15 | Sınırlı metadata probları (`<=50 MiB` bütçe) | PASS | 7 prob, `12.726 B` (`12,43 KiB`), tüm HTTP/SHA-256 kayıtlı (`ecmwf_open_data` SSL bloklu) |
| 16 | 9 salt okunur `/api/v1/meteorology/*` API & Weather regresyonu | PASS | `routes.py` + `test_met0_foundation.py` |
| 17 | Veritabanı tasarımı (12 tablo, design-only, `bytea` yasağı) | PASS | `METEOROLOGY_DATABASE_DESIGN.md` (`0010` head korundu, kalıcı DB'ye yazılmadı) |
| 18 | Bilimsel doğrulama protokolü & kaynak maliyet analizi | PASS | `METEOROLOGY_VALIDATION_PROTOCOL.md`, `METEOROLOGY_RESOURCE_ESTIMATE.md` |
| 19 | Frontend freeze (`apps/web/` = 0 değişiklik) & Codex handoff | PASS | `git diff -- apps/web/` boş; `METEOROLOGY_FRONTEND_HANDOFF.md` |
| 20 | 16 zorunlu dokümantasyon dosyası | PASS | `docs/meteorology/` (14) + `docs/reports/` (2) |
| 21 | Test, Ruff, Mypy, Quality Gates, Graphify ve Draft PR CI | PASS (Local; CI doğrulaması Draft PR'da) | `10/10` MET-0 pytest + `178 passed, 3 skipped (PostGIS opt-in)` platform regresyon, `ruff check` 0, `ruff format --check` (MET-0 + security) PASS, `mypy` 0 (10 dosya); Docker kapalı olduğundan yerel PostGIS/recovery `NOT_RUN` (CI'da koşar) |
