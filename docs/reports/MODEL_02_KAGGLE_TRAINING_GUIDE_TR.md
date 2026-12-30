# AFET360 — MODEL-02 Kaggle Eğitim Kurulum ve Çalıştırma Kılavuzu (TR)

**Tarih:** 30 Aralık 2026  
**Değişmez Sınırlar:** Kullanıcı onayı olmadan uzak Kaggle oturumu başlatılmaz; tüm notebook'lar varsayılan `EXECUTION_MODE = "PRECHECK_ONLY"` ile açılır.

## 1. Ön Hazırlık (Tek Seferlik)

1. Kaggle'da **Private** bir dataset oluşturun (ör. `afet360-model02-bundle`) ve yalnızca `notebooks/model02/afet360_model02_source_bundle.zip` (`16.766 B`) dosyasını yükleyin.
2. Kaggle Notebook → **Add-ons → Secrets** bölümünde mevcut Google Drive OAuth sırlarını etkinleştirin (notebook koduna asla yazmayın):
   - `GDRIVE_CLIENT_ID`
   - `GDRIVE_CLIENT_SECRET`
   - `GDRIVE_REFRESH_TOKEN`
   - `GDRIVE_ROOT_FOLDER_ID` *(opsiyonel)*
3. `AFET360_Cloud_Outputs/model_training/v1/` altındaki 8 mantıksal klasörün hazır olduğunu doğrulayın (`production/` ve `ml_dataset/v1/` salt okunur kalır).

## 2. İlk Çalıştırılacak Ürün #1 — Kuraklık (`DR-P1`)

- **Notebook:** `notebooks/model02/AFET360_M02_Drought_DRP1_Baseline.ipynb`
- **Donanım:** Kaggle **CPU** (`4 vCPU`, `16 GiB` RAM, GPU kapalı).
- **Veri:** Google Drive `AFET360_Cloud_Outputs/model_training/v1/shared_data/drought/` altına yüklenmiş doğrulanmış `SPI V2`, `SPEI V2`, `SSMI V2`, `SRI V3` dosyaları.
- **Çalıştırma Adımları:**
  1. Notebook'u `EXECUTION_MODE = "PRECHECK_ONLY"` ile çalıştırın; bundle SHA-256 (`0ecb7313b4399c16...`), Python sürümü ve `readiness_allowed=True` çıktısını doğrulayın.
  2. Hücre 1'de `EXECUTION_MODE = "TRAINING_APPROVED"` yapıp oturumu çalıştırın.
  3. Çıktıların (`artifact_manifest.json`, `MODEL_CARD.md`, `.npz` + `.sha256`) `model_training/v1/models/drought/<run_id>/` altına yazıldığını doğrulayın.

## 3. İlk Çalıştırılacak Ürün #2 — Orman Yangını (`WF-P1` Muğla Pilotu)

- **Notebook:** `notebooks/model02/AFET360_M02_Wildfire_WFP1_Mugla_Pilot.ipynb`
- **Donanım:** Kaggle **CPU** (veya yalnız karşılaştırmalı faydası kanıtlanan GBDT adayı için T4 GPU).
- **Veri:** Google Drive'daki mevcut `WF-DATASET-R3` (`36/36` partisyon, `227.168` örnek) — **yeniden üretilmez, ham VIIRS `0 B`**.
- **Zorunlu Ön Koşul:** Önce `PRECHECK_ONLY` modunda tüm 36 Parquet partisyonunun streaming SHA-256, şema ve split satır muhasebesini (`595` pos / `156.835` neg / `69.738` hariç / `439` grup / `0` sızıntı) doğrulayın; ardından `DRIVE_MANIFEST_VERIFIED = True` ve `EXECUTION_MODE = "TRAINING_APPROVED"` ile eğitimi başlatın.
