# AFET360 — WF-4A-CLOUD-PRODUCTION Kabul Matrisi

| # | Kriter | Durum | Kanıt |
| --- | --- | --- | --- |
| 1 | `WF-4A-CLOUD-PILOT` gerçek Colab 5/5 + yerel karantina 8/8 kabulü | **PASS** | `WF_4A_CLOUD_PILOT_CLOSURE_REPORT.md`, `IMPORTED_TO_QUARANTINE` |
| 2 | Ayrı `ExecutionMode` (`DRY_RUN`, `SYNTHETIC`, `APPROVED_REAL_PILOT`, `APPROVED_REAL_PRODUCTION`) | **PASS** | `cloud_contracts.py`, `test_02` |
| 3 | Paket (`50 GiB`), küresel VIIRS (`1.500 GiB`) ve toplam (`1.540 GiB`) sert bütçeleri | **PASS** | `cloud_production.py`, `test_07` |
| 4 | Kullanıcı seçilebilir oturum bütçeleri (`1 / 5 / 10 / 25 GiB` + süre sınırı) | **PASS** | `SESSION_TRANSFER_PRESETS_GIB`, Hücre 3 `@param` |
| 5 | Tek aktif writer lease + eşzamanlı oturum çakışma engeli | **PASS** | `ProductionDriveStore.acquire_session_lease`, `test_07` |
| 6 | Write-ahead commit journal + bozuk çıktı tespiti + kesinti sonrası kurtarma | **PASS** | `_recover_from_journal`, `_verify_completed_outputs`, `test_06` |
| 7 | Tamamlanan 5 pilot çiftinin çakışmasız yeniden kullanımı & revizyon çakışması | **PASS** | `reconcile_pilot_outputs`, `test_04` |
| 8 | Kalan envanter hesabında çifte sayım koruması (`8.174` VIIRS çifti) | **PASS** | `compute_remaining_inventory`, `test_01` |
| 9 | Canlı NASA LP DAAC + LAADS DAAC preflight ve token süresi kontrolü | **PASS** | `verify_earthdata_authentication`, `test_07` |
| 10 | Profesyonel 5 hücreli Drive-first üretim Colab notebook (`files.upload()` yok, `0` çıktı/sır) | **PASS** | `AFET360_Wildfire_Production_Acquisition_Colab.ipynb`, `test_08` |
| 11 | Sürümlü paket export (`ZIP + .sha256`), yarım kalan export kurtarma ve güvenlik doğrulaması | **PASS** | `export_production_bundle`, `test_08` |
| 12 | Kısmi pencere negatif etiket engeli (`negative_label_generation_blocked=true`) | **PASS** | `cloud_production.py`, `test_03` |
| 13 | Temiz Linux Python 3.13.18 izole ZIP + notebook doğrulaması | **PASS** | `python:3.13-slim` izole subprocess doğrulaması |
| 14 | 5 GiB ilk genişletilmiş gerçek validation planı hazır (`NOT_STARTED`) | **PASS** | `scripts/pilot_plans/pkg-04-validation-5gib.json` |
| 15 | Worktree izolasyonu (`0` frontend, `0` Earthquake, `0` PR #6/#7/#8 değişikliği) | **PASS** | `git status`, `git diff --stat` |
