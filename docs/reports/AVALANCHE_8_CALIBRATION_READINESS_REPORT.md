# AFET360 — AVALANCHE-8 Kalibrasyon Hazırlığı Raporu

**Tarih:** 27 Aralık 2026 · **Genel Kalibrasyon Durumu:** **`NOT_CALIBRATED`**

| Kalibrasyon Yöntemi | Statü | Şu An Uygulanabilir | Eğitim/Doğrulama/Test Ayrımı Zorunlu | Temel Engel |
| --- | --- | :---: | :---: | --- |
| `LOGISTIC_CALIBRATION` | `NOT_CALIBRATED` | `false` | `true` | `0` doğrulanmış negatif etiket ve `0` strict-as-of tahmin–gözlem çifti |
| `ISOTONIC_REGRESSION` | `NOT_CALIBRATED` | `false` | `true` | Aşırı öğrenmeyi önlemek için `>= 200` bağımsız doğrulama çifti gerekir |
| `PLATT_SCALING` | `NOT_CALIBRATED` | `false` | `true` | Eğitilmiş ham sınıflandırıcı yok (`MODEL_NOT_TRAINED`) |
| `ENSEMBLE_POSTPROCESSING` | `NOT_CALIBRATED` | `false` | `true` | Çok sezonlu NWP ensemble reforecast + dağlık çığ etiketi çifti yok |
| `THRESHOLD_CALIBRATION` | `NOT_CALIBRATED` | `false` | `true` | PRA/tetikleyici/yayılım eşikleri kalibre edilmemiş araştırma parametreleridir |
| `REGIONAL_CALIBRATION` | `NOT_CALIBRATED` | `false` | `true` | Doğu Anadolu, Karadeniz/Kaçkarlar ve Toroslar için ayrı doğrulama seti yok |
| `OUT_OF_DISTRIBUTION_DETECTION` | `NOT_CALIBRATED` | `false` | `true` | Ulusal yüksek irtifa gözlem ağı referans dağılımı eksik |
