# AFET360 — MODEL-03C `WF-P1R` Private Kaggle Çalıştırma Kılavuzu

- **Tarih:** 1 Ocak 2027
- **Durum:** **`PRECHECK_ONLY_DEFAULT`** *(Gerçek Kaggle eğitimi kullanıcı onayı olmadan başlatılmamıştır.)*
- **Öncelikli Ortam:** Private Kaggle **CPU-Only** (`4 vCPU`, `0 B` yeni ham VIIRS indirmesi; mevcut Google Drive `WF-DATASET-R3` salt okunur kullanılır)

---

## 1. Güncel Teslimat Dosyaları ve Bağımsız SHA-256 Değerleri

| Dosya (`notebooks/model02/`) | Boyut (B) | Bağımsız SHA-256 |
| --- | ---: | --- |
| `AFET360_M03C_Wildfire_WFP1R_Calibration.ipynb` | — | `f28e5a4545ef0787758550f159cc7b3df8296f4e9906ae74cffdb17a2a9b3df5` |
| `afet360_model02_source_bundle.zip` | 141.733 | `b299607261f50eab35f3d87d49062bd7e4498a6cac834ef7a74cee0ab8b7afea` |
| `model02_bundle_base64.txt` | 188.982 | `b515159566c1117e14a90a74255a240abffc52bc3598c8737c88b12df19910dc` |

---

## 2. Çalıştırma Adımları (Kullanıcı Onayıyla)

1. `AFET360_M03C_Wildfire_WFP1R_Calibration.ipynb` notebook'unu **Private Kaggle CPU-Only** oturumuna yükleyin ve mevcut 3 Google Drive Secret'ını etkinleştirin.
2. `afet360_model02_source_bundle.zip` veya `model02_bundle_base64.txt` dosyasını Kaggle Input olarak bağlayın.
3. Önce varsayılan `EXECUTION_MODE = "PRECHECK_ONLY"` ile çalıştırıp SHA-256, Drive bağlantısı ve `WF-P1` referans kontrolünü doğrulayın.
4. Gerçek eğitim için `EXECUTION_MODE = "TRAINING_APPROVED"` yapın.
5. Çıktılar mevcut `WF-P1` klasörüne dokunmadan ayrı `AFET360_Cloud_Outputs/model_training/v1/models/wildfire_p1r/<run_id>/` klasörüne pickle-free NPZ + `wf_p1r_study_results.json` + gerçek OS Peak RSS ile kaydedilir.
