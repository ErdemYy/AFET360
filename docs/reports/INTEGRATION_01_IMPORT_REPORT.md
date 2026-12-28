# AFET360 — INTEGRATION-01 Ortak Veri Importer ve Idempotency Raporu

**Tarih:** 28 Aralık 2026  
**Orkestratör Modülü:** `apps/api/afet360_api/integration/importer.py`  
**Hedef Veritabanı:** Yalnızca izole geçici PostGIS (`afet360_int01_postgis`, DB `afet360_test_00000000000000000000000000000001`). Mevcut kullanıcı veritabanlarına 0 yazma yapılmıştır.

## 1. Ortak Importer Orkestrasyon Kapıları
- **Dry-run:** Hedef afet tablolarına yazmadan SHA-256, lisans, aktif/superseded revizyon, sentetik/gerçek ve hedef şema/tablo varlığı doğrulaması (`integration.import_audit_journal` kaydı).
- **Streaming SHA-256:** 1 MiB bloklar halinde hesaplama (pik bellek `19,21 MiB << 2 GiB`).
- **Karantina (`integration.import_quarantine`):** `ARTIFACT_NOT_FOUND`, `SHA256_MISMATCH`, `SUPERSEDED_REVISION`, `LICENSE_BLOCKED`, `SYNTHETIC_REJECTED`, `SCHEMA_VALIDATION_FAILED` neden kodları.
- **Transaction güvenliği & Idempotency:** Savepoint (`conn.begin_nested()`) + `ON CONFLICT DO NOTHING` çift-kayıt koruması.
- **En az yetkili rol:** `afet360_importer` (`NOLOGIN`, `NOSUPERUSER`, `DELETE=False`).

## 2. Dry-Run ve Gerçek İzole İçe Aktarım Sonuçları
- **Dry-Run (`int01-dryrun-001`, `24` artifact):** `20` `DRY_RUN_READY`, `4` `QUARANTINED` (`2` superseded + `2` `ARTIFACT_NOT_FOUND`).
- **Gerçek İçe Aktarım (Pass 1 — `int01-import-pass1`):**
  - `avalanche_av1r_terrain_summary` -> `avalanche.avalanche_coverage_assessments`: `rows_read=1`, `rows_inserted=1`, `rows_skipped_duplicate=0`, `outcome=IMPORTED`.
  - `drought_spi_national_v2` / uydu ürün metadata -> `drought.drought_satellite_products`: `rows_read=1`, `rows_inserted=1`, `rows_skipped_duplicate=0`, `outcome=IMPORTED`.
- **İkinci İçe Aktarım Idempotency Kanıtı (Pass 2 — `int01-import-pass2`):**
  - `avalanche_av1r_terrain_summary`: `rows_read=1`, `rows_inserted=0`, `rows_skipped_duplicate=1`, `outcome=IDEMPOTENT_NOOP`.
  - `drought_spi_national_v2`: `rows_read=1`, `rows_inserted=0`, `rows_skipped_duplicate=1`, `outcome=IDEMPOTENT_NOOP`.
- **Kalıcı Audit / Karantina Kayıtları:** `26` audit journal satırı, `4` karantina kaydı.
- **Bilimsel Sınır:** İçe aktarılmamış arşivler frontend kullanımına hazır ilan edilmez; bu tablolar API'de açıkça `CONNECTED_EMPTY` olarak raporlanır.
