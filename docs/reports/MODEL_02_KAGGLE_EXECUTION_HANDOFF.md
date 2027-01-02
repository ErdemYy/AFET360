# AFET360 — MODEL-02 Kaggle Yürütme Devir Belgesi (Execution Handoff)

**Tarih:** 30 Aralık 2026  
**Durum:** `READY_FOR_USER_KAGGLE_EXECUTION` (`MODEL_NOT_TRAINED`, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`)

## 1. Teslim Edilen Çalıştırılabilir Paketler

- **Ortak Kaynak ZIP:** `notebooks/model02/afet360_model02_source_bundle.zip` (`16.766 B`)
- **ZIP SHA-256:** `0ecb7313b4399c1616a5899a4d6bd7e69b9b4ea3d659c91e79ca023409686ab2` (`notebooks/model02/afet360_model02_source_bundle.zip.sha256`)
- **İlk Çalıştırılacak Notebook #1 (Kuraklık):** `notebooks/model02/AFET360_M02_Drought_DRP1_Baseline.ipynb`
- **İlk Çalıştırılacak Notebook #2 (Orman Yangını):** `notebooks/model02/AFET360_M02_Wildfire_WFP1_Mugla_Pilot.ipynb`
- **Diğer 6 Notebook:** `EQ-P1_P2`, `LS-P1`, `TS-P1_P2`, `AV-P1`, `MET-P1` (ERA5 kapılı), `FL-P1` (etiket kapılı).

## 2. Adım Adım İlk Kaggle Eğitimi (Kullanıcı Tarafından Başlatılır)

1. `afet360_model02_source_bundle.zip` dosyasını Private Kaggle Dataset (`afet360-model02-bundle`) olarak yükleyin.
2. Kaggle Secrets içinde `GDRIVE_CLIENT_ID`, `GDRIVE_CLIENT_SECRET`, `GDRIVE_REFRESH_TOKEN` (ve opsiyonel `GDRIVE_ROOT_FOLDER_ID`) anahtarlarını açın.
3. `AFET360_M02_Drought_DRP1_Baseline.ipynb` dosyasını Private Kaggle Notebook'a (CPU, `4 vCPU`, `16 GiB` RAM) yükleyin, `afet360-model02-bundle` datasetini bağlayın.
4. Önce varsayılan `EXECUTION_MODE = "PRECHECK_ONLY"` ile çalıştırıp SHA-256 ve readiness kapısını doğrulayın; ardından `EXECUTION_MODE = "TRAINING_APPROVED"` yaparak ilk eğitimi başlatın.
5. `AFET360_M02_Wildfire_WFP1_Mugla_Pilot.ipynb` için önce `PRECHECK_ONLY` ile Drive'daki mevcut `WF-DATASET-R3` (`36/36` partisyon, `227.168` örnek) streaming SHA-256 ve satır muhasebesini doğrulayın, sonra `DRIVE_MANIFEST_VERIFIED = True` + `EXECUTION_MODE = "TRAINING_APPROVED"` ile çalıştırın.

## 3. Sonraki Faz (`MODEL-03`)

Kaggle eğitim çıktıları `AFET360_Cloud_Outputs/model_training/v1/` altına doğrulamalı olarak kaydedildikten sonra bağımsız bilimsel doğrulama ve kalibrasyon `MODEL-03` fazında yürütülecektir.
