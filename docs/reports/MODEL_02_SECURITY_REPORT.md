# AFET360 — MODEL-02 Güvenlik ve Bütünlük Raporu

**Tarih:** 30 Aralık 2026  
**Kaynak Kod:** `scripts/afet360_training/security.py`

## 1. Uygulanan Güvenlik Kapıları

1. **Kimlik Bilgisi İzolasyonu ve Maskeleme:** Notebook ve kaynak kod içinde hiçbir Google Drive veya Kaggle sırrı yoktur. Yalnız standart Kaggle Secret isimleri (`GDRIVE_CLIENT_ID`, `GDRIVE_CLIENT_SECRET`, `GDRIVE_REFRESH_TOKEN`, opsiyonel `GDRIVE_ROOT_FOLDER_ID`) ortamdan okunur; log çıktıları `mask_secrets()` ile maskelenir.
2. **LightGBM Güvenlik Engeli:** `FORBIDDEN_PACKAGES = frozenset({"lightgbm"})` kapısı tüm notebook'larda ve eğitim motorunda aktiftir; zafiyetli paket kurulumu engellenir.
3. **Güvenli Serileştirme (Pickle-Free):** `SafeArtifactStore` yalnızca `JSON` ve `NPZ (allow_pickle=False)` formatlarını kullanır; her artifact'ın `.sha256` dosyası üretilir ve yükleme öncesi doğrulanır. Güvenilmeyen pickle/joblib otomatik yürütülmez.
4. **Kaynak Paketi Bütünlüğü:** Tüm 8 notebook çalışma başında `afet360_model02_source_bundle.zip` için gömülü SHA-256 doğrulaması (`0ecb7313b4399c1616a5899a4d6bd7e69b9b4ea3d659c91e79ca023409686ab2`) yapar.
5. **Salt-Okunur Arşiv Koruması:** `GoogleDriveLayout.assert_writable()` mevcut `AFET360_Cloud_Outputs/production/` ve `AFET360_Cloud_Outputs/ml_dataset/v1/` yollarına yazmayı `PermissionError` ile engeller.
6. **Mükerrer Çalıştırma Engeli:** Atomik `RunLock` aynı deneyin eşzamanlı mükerrer çalışmasını engeller.
7. **Varsayılan Güvenli Mod:** Tüm notebook'lar `EXECUTION_MODE = "PRECHECK_ONLY"` ile gelir; kullanıcı açıkça `TRAINING_APPROVED` yapmadan eğitim başlamaz.
