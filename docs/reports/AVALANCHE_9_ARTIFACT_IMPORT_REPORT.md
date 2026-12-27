# AFET360 — AVALANCHE-9 Gerçek Artifact Importer Raporu (`AVALANCHE_9_ARTIFACT_IMPORT_REPORT`)

**Tarih:** 27 Aralık 2026 · **Script:** `scripts/avalanche_av9_artifact_importer.py`

## 1. Güvenlik ve Bütünlük Kapıları

- **Varsayılan Davranış:** `DRY_RUN` (`database_written=false`).
- **Zorunlu İzole Test DB Kilidi:** Hem bağlantı URL'sinde hem `SELECT current_database()` sorgusunda `afet360_test_*` öneki zorunludur; kalıcı kullanıcı DB'leri (`afet360`, `postgres` vb.) `RuntimeError` ile reddedilir (`test_av9_artifact_importer_safety_locks_*` `PASS`).
- **Manifest SHA-256 & Lisans Allowlist:** `8 / 8` aktif artifact (`AV-1R` .. `AV-8R V2`) tam SHA-256 ve lisans allowlist (`CC-BY-4.0`, `CC-BY-3.0`, `ODbL-1.0`, `COPERNICUS_OPEN_DATA`, `ECMWF_CC_BY_4_0`, `OPEN_PUBLIC_DOMAIN`) doğrulamasından geçti.
- **Aktif vs Superseded Ayrımı:** Yalnız `ACTIVE` revizyonlar aktarılır; superseded V1 artifact'ları reddedilir (`superseded_v1_imported=false`).
- **Gerçek vs Sentetik Ayrımı:** Tüm aktarılan kayıtlar `is_synthetic=FALSE` olarak işaretlenir.

## 2. Dry-Run ve Gerçek İzole PostGIS (`afet360_test_av9`) Sonuçları

- **Dry-Run (`mode=DRY_RUN`):** `8/8` aktif artifact doğrulandı, `duplicate_id_check=PASS`, `database_written=false`.
- **Transaction Rollback Atomikliği:** Simüle edilen hata sonrası `avalanche_model_readiness_matrix` satır sayısı `0` olarak geri alındı (`ROLLBACK_ATOMICITY ok=True`).
- **İki Ardışık Gerçek Koşu (Idempotency):** `r1["table_row_counts"] == r2["table_row_counts"]` (`PASS`):
  - `avalanche_source_registry`: `14`
  - `avalanche_exposure_provincial_summaries`: `81`
  - `avalanche_verification_definitions`: `6`
  - `avalanche_eligible_event_labels`: `11`
  - `avalanche_baseline_methods`: `7`
  - `avalanche_calibration_readiness`: `7`
  - `avalanche_model_readiness_matrix`: `6`
  - `avalanche_prospective_capture_contracts`: `9`
- **Eşlik Eden AV-2R İzole Import (`scripts/avalanche_av2_import_isolated.py`):** `13` kaynak kaydı, `11` kanonik olay, `12` kanıt bağı, `4` uzlaştırma adayı, `11` belirsizlik kaydı, `11` revizyon, `11` arazi eşleşmesi, `12` etki kaydı, `1` toplu istatistik, `3` etiket hazırlığı kaydı (`PASS`).
- **Kalıcı Kullanıcı DB'sine Yazım:** `0` (`afet360_test_av9_pg` test bitiminde `--rm` ile silindi).
