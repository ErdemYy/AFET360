# AFET360 — Google Drive Üretim Checkpoint, Journal ve Kurtarma Protokolü

## 1. Kalıcı Dizin Yapısı (`MyDrive/AFET360_Cloud_Outputs/production/`)

- `inventory/`: Paket envanter JSON dosyaları (`pkg-04_inventory.json` vb.).
- `assignments/`: Tek aktif writer kira kilidi (`active_session_lease.json`).
- `checkpoints/`: Ana durum defteri (`production_ledger.json`) ve write-ahead kayıt günlüğü (`commit_journal.jsonl`).
- `processed/<package_id>/`: Doğrulanmış, SHA-256 özetli `.coverage.json` çıktıları (ham HDF5 **asla** buraya yazılmaz).
- `manifests/`: Makinece okunabilir özet (`progress_summary.json`).
- `exported_bundles/`: Atomik `.tmp → .zip` ve `.zip.sha256` üretim paketleri.
- `logs/`: Sır içermeyen oturum günlükleri.

## 2. POSIX Olmayan Google Drive Güvenliği

- **Tek Aktif Writer (`acquire_session_lease`):** İkinci bir Colab oturumu aynı anda yazmaya çalışırsa `ProductionSessionConflictError` ile engellenir.
- **Write-Ahead Journal & Kesinti Kurtarma:** Her işlenmiş çift önce atomik olarak diske yazılır, ardından `commit_journal.jsonl` içine `PAIR_COMMITTED` satırı düşülür ve sonra `production_ledger.json` güncellenir. Ledger yazılmadan oturum koparsa bir sonraki açılışta `_recover_from_journal()` SHA-256 doğrulamasıyla çifti otomatik kurtarır.
- **Bozuk Çıktı Koruması:** Her açılışta `COMPLETED` kayıtların diskteki SHA-256 özeti doğrulanır; uyuşmazlıkta `ProductionCheckpointError` fırlatılır (fail-closed).
- **Pilot Yeniden Kullanımı (`reconcile_pilot_outputs`):** Mevcut `real_pilot/` dizinindeki 5 çift salt-okunur incelenir; `source_revision`, `processing_algorithm_version`, `EPSG:32635`, `MUGLA_REFERENCE_SHA256` ve `output_sha256` uyuşuyorsa yeniden indirilmeden kopyalanır, uyuşmuyorsa `CONFLICT` işaretlenir ve pilot artefaktı asla ezilmez.
