# AFET360 — MET-2 Kabul Matrisi

**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (Kullanıcı kabulü olmadan `ACCEPTED`/`CLOSED` ilan edilmez.)

| # | Kabul Kriteri | Durum | Kanıt |
| --- | --- | --- | --- |
| 1 | MET-1R istasyon bilimsel bütünlük QA & PR #20 exact-head CI | PASS | `aeb3bb891c3e6e51ab2db78c8a9b836b50c9c825`, CI `49798074482` SUCCESS |
| 2 | Stacked branch & worktree izolasyonu | PASS | `antigravity/meteorology-met2-historical-inventory` · `AFET360-Meteorology-MET2` |
| 3 | Tarihsel olay kaynak araştırması & fail-closed lisans | PASS | MGM (`HEAD 200`), ESWD (`HEAD 200`, `LICENSE_REVIEW_REQUIRED`), AFAD (`URLError`), AMS DOI (`403`), `0 B` izinsiz indirme |
| 4 | MGM toplu istatistik ayrımı (`is_aggregate_summary=true`) | PASS | `VERIFIED_MGM_AGGREGATE_REFERENCES` (`2023: 1.475`, `2025: 1.011`), DB `CHECK` kısıtları |
| 5 | Hortum/Dolu/Etki/Coğrafi Hassasiyet/Duplicate/Collocation sözleşmeleri | PASS | `apps/api/afet360_api/meteorology/events.py` + `test_met2_historical_inventory.py` |
| 6 | 15 boyutlu veri kalite kapısı | PASS | `evaluate_met2_quality_gates()` (`13 PASS`, `1 PARTIAL`, `1 NOT_ASSESSED`, `0 FAIL`) |
| 7 | Additive Alembic migration `met_0002_historical_inventory` (11 tablo) | PASS | `infrastructure/alembic/versions/met_0002_historical_inventory.{py,sql}`, `quality_recovery.py` |
| 8 | 13 yeni salt okunur MET-2 API endpoint'i (statik rota sırası + 24 eski korundu) | PASS | `apps/api/afet360_api/meteorology/routes.py` (`37` toplam endpoint) |
| 9 | MET-3 `1991–2020` klimatoloji edinim planı (`derived-era5-single-levels-daily-statistics`) | PASS | `docs/meteorology/METEOROLOGY_MET3_ACQUISITION_PLAN.md` (`baseline_frozen=false`) |
| 10 | Frontend freeze (`apps/web/` = 0) & MET-2 Draft PR exact-head CI | PENDING_FINAL_CI | Draft PR sonrası exact-head CI doğrulanacaktır |
