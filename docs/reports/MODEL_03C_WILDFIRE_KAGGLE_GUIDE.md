# AFET360 — MODEL-03C `WF-P1R` Private Kaggle Çalıştırma Kılavuzu

- **Tarih:** 1 Ocak 2027
- **Durum:** **`PRECHECK_ONLY_DEFAULT`** *(Gerçek Kaggle eğitimi kullanıcı onayı olmadan başlatılmamıştır.)*
- **Öncelikli Ortam:** Private Kaggle **CPU-Only** (`4 vCPU`, `0 B` yeni ham VIIRS indirmesi; mevcut Google Drive `WF-DATASET-R3` salt okunur kullanılır)

---

## 1. Güncel Teslimat Dosyaları ve Bağımsız SHA-256 Değerleri

| Dosya (`notebooks/model02/`) | Boyut (B) | Bağımsız SHA-256 |
| --- | ---: | --- |
| `AFET360_M03C_Wildfire_WFP1R_Calibration.ipynb` | 21.650 | `1d525ed71596ce5916f155ba15325cc1854d0178568de3ee5f2ccc32729ec921` |
| `afet360_model02_source_bundle.zip` | 158.848 | `194f18b18cd7093f8225dedc31ee8d2e461eb11aeddbe431d7e89eb0da0cac22` |
| `model02_bundle_base64.txt` | 211.802 | `9630f3168881bb86a7ad8b7617819f0dd197cb793b2fa9c024b8874cb290a716` |

---

## 2. Çalıştırma Adımları (Kullanıcı Onayıyla)

1. `AFET360_M03C_Wildfire_WFP1R_Calibration.ipynb` notebook'unu **Private Kaggle CPU-Only** oturumuna yükleyin ve mevcut 3 Google Drive Secret'ını etkinleştirin.
2. `afet360_model02_source_bundle.zip` veya `model02_bundle_base64.txt` dosyasını Kaggle Input olarak bağlayın.
3. Önce varsayılan `EXECUTION_MODE = "PRECHECK_ONLY"` ile çalıştırıp SHA-256, Drive bağlantısı ve `WF-P1` referans kontrolünü doğrulayın.
4. Gerçek eğitim için `EXECUTION_MODE = "TRAINING_APPROVED"` yapın.
5. Çıktılar mevcut `WF-P1` klasörüne dokunmadan ayrı `AFET360_Cloud_Outputs/model_training/v1/models/wildfire_p1r/<run_id>/` klasörüne pickle-free NPZ + `wf_p1r_study_results.json` + gerçek OS Peak RSS ile kaydedilir.
