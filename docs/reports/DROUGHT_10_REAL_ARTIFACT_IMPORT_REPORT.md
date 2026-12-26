# AFET360 — DROUGHT-10 Gerçek Artifact Import ve Uçtan Uca Doğrulama Raporu

- **Importer Script:** `scripts/drought_dr10_artifact_importer.py` (yalnız `afet360_test_*` izole DB'lere izin verir; SHA-256 + lisans allowlist + dry-run + idempotency + transactional rollback).
- **Dry-Run Sonucu (Gerçek World Bank Türkiye Tahıl Kesiti):** `input_rows = 12`, `accepted_rows = 10`, `skipped_duplicate_rows = 2`, `rejected_rows = 0`, `idempotent = True`.
- **Canlı Kalıcı DB Durumu:** Kalıcı kullanıcı DB'sine yazım yapılmadı; dolu DB yanıtları (`CONNECTED_WITH_DATA`) izole test fixture'ında doğrulanır.
