# AFET360 — Taşınabilir Bulut Runner Mimarisi (`WF-4A-CLOUD-PREP`)

## 1. Windows Bağımlılık Denetimi ve Taşınabilirlik

Mevcut yerel edinim bileşenlerinin (`scripts/afet360_acquire.ps1`, `scripts/wildfire_packages.py`, `package_runner.py`) denetiminde tespit edilen platform bağımlılıkları:

- **PowerShell (`afet360_acquire.ps1`):** Yalnızca Windows kabuğu; Linux/Colab/Kaggle ortamlarında çalışmaz.
- **`start-detached` bayrakları (`wildfire_packages.py`):** `DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP` Windows'a özgüdür.
- **`.venv\Scripts\python.exe` ve yerel `.env` yolları:** Windows dizin yapısına bağlıdır.

Yeni taşınabilir katman (`apps/api/afet360_api/wildfire/cloud_{contracts,security,runner}.py` + `scripts/wildfire_cloud_acquire.py`) mevcut bilimsel işlem mantığını **yeniden yazmadan** doğrudan `package_runner.build_package_plan()` ve `coverage_streaming.evaluate_outcome_window_continuity()` fonksiyonlarını yeniden kullanır.

## 2. Modüler Katmanlar

1. **Sözleşme Katmanı (`cloud_contracts.py`):** `ShardBudget`, `ShardSpec`, `GranuleCheckpointEntry`, `AssignmentRecord`, `CloudBundleManifest`, `BundleImportReport`.
2. **Güvenlik Katmanı (`cloud_security.py`):** Çoklu platform secret çözümleyici (`ENV_VAR`, `USER_SECRET_FILE`, `COLAB_SECRETS`, `KAGGLE_SECRETS`), log/çıktı redaksiyonu, notebook güvenlik denetçisi, 11 tehditlik ZIP bundle doğrulayıcısı.
3. **Çalıştırıcı & Depolama Adaptörleri (`cloud_runner.py`):**
   - Bilimsel işlemeden ayrılmış depolama adaptörleri: `LocalFilesystemAdapter`, `GoogleDriveAdapter`, `KaggleOutputAdapter`, `ZipBundleAdapter`.
   - 9 adımlı streaming işlem hattı (ham dosya yalnızca doğrulanmış işlenmiş çıktı ve atomik checkpoint commit sonrası silinir).
   - Varsayılan `DRY_RUN` / `SYNTHETIC` modu; gerçek edinim `RealCloudAcquisitionBlockedError` ile fail-closed kilitlidir.
   - Otomatik sonraki shard veya paket başlatma **kapalıdır** (`auto_started_next_shard=False`, `auto_started_next_package=False`).
4. **CLI (`scripts/wildfire_cloud_acquire.py`):** `list`, `status`, `dry-run`, `plan-shard`, `run-shard`, `resume-shard`, `validate-output`, `export-bundle`, `inspect-import`, `import-bundle`.

## 3. Shard Tasarımı

Mevcut 31 mantıksal paket kimliği (`pkg-01..pkg-31`) ve paket başı `50 GiB` üst sınırı korunur. Bulut oturumları için her paket deterministik alt-birimlere (`pkg-04-s001`, `pkg-04-s002`, ...) bölünür. Varsayılan pilot aday bütçesi:

- En fazla **`1 GiB`** gerçek transfer,
- En fazla **`10`** granül çifti,
- En fazla **`15 dakika`** (`900 s`) duvar süresi.

Üç sınırdan hangisine önce ulaşılırsa shard kontrollü olarak durur.
