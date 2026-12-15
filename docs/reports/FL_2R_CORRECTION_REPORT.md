# AFET360 — FL-2R Teknik ve Bilimsel Düzeltme Raporu

**Tarih:** 14 Aralık 2026  
**Ajan:** Google Antigravity  
**Dal / PR:** `antigravity/flood-fl2-historical-events` · Draft PR #11 (taban: PR #10 `7cfd30b`)  
**Durum:** **`READY_FOR_REVIEW`**

---

## 1. Düzeltilen 8 FL-2 Eksikliği

| # | Tespit Edilen Sorun | Uygulanan Düzeltme | Doğrulama Kanıtı |
| --- | --- | --- | --- |
| 1 | `dfo_global_flood_db` lisansı yanlış (`CC BY 4.0`) | **`CC BY-NC 4.0`** (ticari olmayan kullanım + Tellman vd., 2021 atfı + 913 MODIS 250 m / 2000–2018 sınırlamaları) olarak kod, kaynak sicili ve belgelerde düzeltildi | `event_contracts.py`, `FLOOD_DATA_SOURCE_REGISTRY.md`, `test_historical_source_registry_categories_and_honest_statuses` |
| 2 | DFO Global Flood Records v0.9.0 sicilde yoktu | Ayrı kaynak kimliği **`dfo_global_flood_records_2026`** (DOI `10.5281/zenodo.19288171`, 1985-01–2023-12) eklendi; `dfo_global_flood_db` ile karıştırılmadı | `event_contracts.py` |
| 3 | Q09 mükerrerlik kontrolü gerçek karşılaştırma yapmadan PASS olabiliyordu | Q09 artık hem batch içi hem PostGIS `flood.flood_historical_events` adaylarıyla (±4 gün ön filtre, O(n²) engelli) gerçek karşılaştırma yapar; değerlendirilmediyse **`NOT_ASSESSED`** (`passed=False`) döner | `event_ingestion.py` (`_fetch_db_candidates`), `test_fl2r_q09_q10_never_fake_pass_and_detect_real_conflicts` |
| 4 | Q10 kaynaklar arası çelişki kontrolü pasifti | `FloodEventConflictDetector` eklendi: tarih (>1 gün), `event_type`, ayrık geometri ve etki metrikleri (yalnız non-NULL değerler; `NULL` asla çelişki sayılmaz). Açık statüler: `NOT_ASSESSED`, `NOT_APPLICABLE`, `NO_CONFLICTS_FOUND`, `CONFLICTS_FOUND` | `event_ingestion.py`, `test_fl2r_q09_q10_never_fake_pass_and_detect_real_conflicts` |
| 5 | `evidence_items` `flood_event_evidence` tablosuna aktarılmıyordu | İdempotent `INSERT ... WHERE NOT EXISTS` ile `source_id`, `evidence_type`, `evidence_ref`, `summary`, `confidence` aktarımı eklendi (telifli tam metin yok) | `event_ingestion.py`, `test_fl2_postgis_ingestion_spatial_links_api_and_synthetic_isolation` |
| 6 | Üretim aktarımı varsayılanları güvensizdi | `RawHistoricalFloodRecord.is_production` varsayılanı `False`; CLI varsayılanı `--dry-run`, `--dry-run`/`--commit` karşılıklı dışlayıcı, üretime terfi için `--commit` + `--allow-production-ingest` zorunlu | `scripts/flood_fl2_seed_sources.py`, `test_fl2r_dry_run_and_license_gate_fail_closed` |
| 7 | Kaynak lisans/erişim statüsü ingestion'da zorlanmıyordu | `RESTRICTED`, `UNAVAILABLE`, `AUTH_REQUIRED`, `LICENSE_REVIEW_REQUIRED`, `NOT_ACQUIRED` kaynakları üretim aktarımında fail-closed reddedilir | `event_ingestion.py` (`_check_source_policy`) |
| 8 | Kabul raporunda `FL2-R20` `PENDING_PUSH` kalmıştı | CI Run `49301605917` (19/19 PASS, HEAD `1bdddc5`) ile güncellendi | `FL_2_ACCEPTANCE_REPORT.md` |


---

> [!IMPORTANT]
> **FL-2C Düzeltme Notu (2026-12-15):** FL-2R sonrasında tespit edilen CEMS `eventTime`, DFO Zenodo/CC0 lisans çelişkisi (`LICENSE_REVIEW_REQUIRED`), `COARSE_REGION`, `event_type=UNKNOWN`, nearest-basin kaldırma ve Q09 batch/DB ayrımı düzeltmeleri `FL-2C` ile uygulanmıştır. Bkz. `docs/reports/FL_2C_*.md`.
