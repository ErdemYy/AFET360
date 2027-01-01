# AFET360 — MODEL-03C `WF-P1R` Private Kaggle Çalıştırma Kılavuzu

- **Tarih:** 1 Ocak 2027
- **Durum:** **`PRECHECK_ONLY_DEFAULT`** *(Gerçek Kaggle eğitimi kullanıcı onayı olmadan başlatılmamıştır.)*
- **Öncelikli Ortam:** Private Kaggle **CPU-Only** (`4 vCPU`, `0 B` yeni ham VIIRS indirmesi; mevcut Google Drive `WF-DATASET-R3` salt okunur kullanılır)

---

## 1. Güncel Teslimat Dosyaları ve Bağımsız SHA-256 Değerleri

| Dosya (`notebooks/model02/`) | Boyut (B) | Bağımsız SHA-256 |
| --- | ---: | --- |
| `AFET360_M03C_Wildfire_WFP1R_Calibration.ipynb` | — | `05ca90aceabe54ad83117656d01db377a4766c547bd4ebe2d682b1dec45636f7` |
| `afet360_model02_source_bundle.zip` | 140.615 | `5b68ea194acbe86b4c37c7a45e30ff0ec908fe5d24865ad94fa8e3fb2c4fc80d` |
| `model02_bundle_base64.txt` | 187.490 | `9961105f19a75ea4e9f05b46fa4c31845ad5108288b7e9d461901b5c498dbd43` |

---

## 2. Çalıştırma Adımları (Kullanıcı Onayıyla)

1. `AFET360_M03C_Wildfire_WFP1R_Calibration.ipynb` notebook'unu **Private Kaggle CPU-Only** oturumuna yükleyin ve mevcut 3 Google Drive Secret'ını etkinleştirin.
2. `afet360_model02_source_bundle.zip` veya `model02_bundle_base64.txt` dosyasını Kaggle Input olarak bağlayın.
3. Önce varsayılan `EXECUTION_MODE = "PRECHECK_ONLY"` ile çalıştırıp SHA-256, Drive bağlantısı ve `WF-P1` referans kontrolünü doğrulayın.
4. Gerçek eğitim için `EXECUTION_MODE = "TRAINING_APPROVED"` yapın.
5. Çıktılar mevcut `WF-P1` klasörüne dokunmadan ayrı `AFET360_Cloud_Outputs/model_training/v1/models/wildfire_p1r/<run_id>/` klasörüne pickle-free NPZ + `wf_p1r_study_results.json` + gerçek OS Peak RSS ile kaydedilir.
