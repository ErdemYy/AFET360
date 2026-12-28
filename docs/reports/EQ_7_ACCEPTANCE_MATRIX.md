# AFET360 — EQ-7 Kabul Matrisi (40 Madde)

- **Faz:** EQ-7 (`REVIEW_REQUIRED`)
- **Önceki Faz (EQ-6):** `ACCEPTED / CLOSED` (`d2fdadc2375b858c8934ced6476c751848eb26f0`)

| # | Kabul Ölçütü | Durum | Kanıt |
| --- | --- | --- | --- |
| 1 | EQ-6 review resolution uygulandı ve kapatıldı | `PASS` | `d2fdadc2`, `EQ_6_REVIEW_RESOLUTION.md`, `EQ_6_ACCEPTANCE_MATRIX.md` |
| 2 | ETAS koşullu tek-adım semantiği ve yarı-açık sınır doğrulandı | `PASS` | `aftershocks.py`, `test_earthquake_eq7.py` |
| 3 | GMM `ILLUSTRATIVE_REFERENCE_ROCK_SCENARIO` açıkça etiketlendi | `PASS` | `hazard.py`, `test_earthquake_eq7.py` |
| 4 | HDBSCAN `EXACT_PRIM_MST` / `APPROXIMATE_SPARSE_KNN_MST` alanı eklendi | `PASS` | `clustering.py`, `test_earthquake_eq7.py` |
| 5 | Wildfire çalışma ağacı tam izolasyonu (başlangıç ve final) | `PASS` | Salt-okunur doğrulama; `0` müdahale |
| 6 | Frontend dondurma (`apps/web/` = 0 değişiklik) | `PASS` | `git diff --name-only 01c7b99b -- apps/web/` = boş |
| 7 | Yeni dış ağ transferi `<= 50 MiB` | `PASS` | `0 MiB` |
| 8 | Ek kalıcı bilimsel disk `<= 500 MiB` | `PASS` | `< 1 MiB` |
| 9 | OS-düzeyi tepe RAM `<= 4 GiB` (tercih `< 2 GiB`) | `PASS` | `449.50 MiB` (`GetProcessMemoryInfo`) |
| 10 | GPU kullanımı yok (`0`) | `PASS` | CPU-only yürütme |
| 11 | Otomatik veri toplama ve scheduler `DISABLED` | `PASS` | `automatic_collection_enabled = false` |
| 12 | İzole PostGIS 17/3.6 temiz `alembic upgrade head` | `PASS` | `afet360-eq7-postgis` (`127.0.0.1:55439`) |
| 13 | İdempotent gerçek arşiv içe aktarıcı oluşturuldu | `PASS` | `scripts/import_earthquake_archives.py` |
| 14 | Gerçek arşivler 18/18 tabloya aktarıldı | `PASS` | `EARTHQUAKE_REAL_DATA_IMPORT_REPORT.md` |
| 15 | 2× içe aktarım %100 idempotent | `PASS` | `import_idempotent_counts_match = true` |
| 16 | `/api/v1/earthquakes/capabilities` uç noktası eklendi | `PASS` | 23 yetenek, 9 kaynak kapısı, TR/EN uyarılar |
| 17 | Toplam 63 deprem API uç noktası OpenAPI 3.1 olarak dışa aktarıldı | `PASS` | `docs/earthquake/contracts/earthquake_openapi_eq7.json` |
| 18 | Tüm 63 uç nokta salt-okunur `GET` ve benzersiz `operationId` | `PASS` | `test_openapi_earthquake_route_inventory_count` |
| 19 | Canlı izole FastAPI `/health/ready` `AVAILABLE` | `PASS` | `200 {"status":"AVAILABLE","postgres":"AVAILABLE","postgis":"AVAILABLE"}` |
| 20 | Canlı HTTP smoke testleri %100 geçti | `PASS` | `50/50 PASS` (`0` hata) |
| 21 | Windows `SelectorEventLoop` gereksinimi belgelendi | `PASS` | `EARTHQUAKE_RUNTIME_MANIFEST.md` & `EARTHQUAKE_CODEX_FRONTEND_HANDOFF.md` |
| 22 | `EXPLAIN (ANALYZE, FORMAT JSON)` 5 temsili sorgu doğrulandı | `PASS` | `0.030 ms` – `1.019 ms` |
| 23 | Sınırlı benchmark (`concurrency = 1, 3, 5`) `0` hata | `PASS` | `24/24` × 3 düzey, `0` hata |
| 24 | Benchmark `p95 <= 1000 ms` hedefi karşılandı | `PASS` | `p95 = 16.0 / 31.0 / 47.0 ms` (`max = 62.0 ms`) |
| 25 | En az yetki DB rolü (`afet360_app`) yazma engeli doğrulandı | `PASS` | `readonly_role_write_blocked = true` |
| 26 | Girdi doğrulama, SQLi ve hata sızıntısı güvenlik testleri geçti | `PASS` | `security_all_passed = true` |
| 27 | İzole `pg_dump`/`pg_restore` 18/18 tablo doğrulandı | `PASS` | `backup_restore_counts_match = true` |
| 28 | Geçici konteyner ve dump dosyaları temizlendi | `PASS` | `afet360-eq7-postgis` kaldırıldı, Git temiz |
| 29 | `EARTHQUAKE_RUNTIME_MANIFEST.md` oluşturuldu | `PASS` | `docs/earthquake/EARTHQUAKE_RUNTIME_MANIFEST.md` |
| 30 | `EARTHQUAKE_API_ENDPOINT_INVENTORY.md` oluşturuldu | `PASS` | `docs/earthquake/EARTHQUAKE_API_ENDPOINT_INVENTORY.md` |
| 31 | `EARTHQUAKE_API_CONTRACTS.md` oluşturuldu | `PASS` | `docs/earthquake/EARTHQUAKE_API_CONTRACTS.md` |
| 32 | `EARTHQUAKE_CAPABILITY_MATRIX.md` oluşturuldu | `PASS` | `docs/earthquake/EARTHQUAKE_CAPABILITY_MATRIX.md` |
| 33 | `EARTHQUAKE_REAL_DATA_IMPORT_REPORT.md` oluşturuldu | `PASS` | `docs/earthquake/EARTHQUAKE_REAL_DATA_IMPORT_REPORT.md` |
| 34 | `EARTHQUAKE_PERFORMANCE_BENCHMARK.md` oluşturuldu | `PASS` | `docs/earthquake/EARTHQUAKE_PERFORMANCE_BENCHMARK.md` |
| 35 | `EARTHQUAKE_SECURITY_VALIDATION.md` oluşturuldu | `PASS` | `docs/earthquake/EARTHQUAKE_SECURITY_VALIDATION.md` |
| 36 | `EARTHQUAKE_SCIENTIFIC_FINAL_REVIEW.md` oluşturuldu | `PASS` | `docs/earthquake/EARTHQUAKE_SCIENTIFIC_FINAL_REVIEW.md` |
| 37 | `EARTHQUAKE_MIGRATION_INTEGRATION_PLAN.md` (EQ-R12) oluşturuldu | `PASS` | `0` head çakışması doğrulandı |
| 38 | `EARTHQUAKE_CODEX_FRONTEND_HANDOFF.md` (17 ekran + gerçek ID'ler) | `PASS` | `docs/earthquake/EARTHQUAKE_CODEX_FRONTEND_HANDOFF.md` |
| 39 | İzole Graphify güncellendi ve manifest SHA-256 doğrulandı | `PASS` | `290` kaynak, `2.569` düğüm, `6.877` kenar, `167` topluluk (`scope-manifest.json`) |
| 40 | GitHub Actions Review CI (Draft PR `#7`) yeni head SHA'da 19/19 PASS | `PASS` | CI `46157906232` (`ca5a03348c2f5babab7b07c05716edc9ebe2650a`), `19/19 PASS`, `259/259` Pytest, `12/12` Vitest, `3/3` Playwright |
