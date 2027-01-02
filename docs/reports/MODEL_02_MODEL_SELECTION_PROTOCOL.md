# AFET360 — MODEL-02 Model Seçim ve Kabul Protokolü

**Tarih:** 30 Aralık 2026  
**Kaynak Kod:** `scripts/afet360_training/metrics.py` (`evaluate_baseline_beat`) ve `contracts.py` (`ModelLifecycleStatus`)

## 1. Yaşam Döngüsü Durumları (Birbirine Karıştırılmaz)

- `NOT_READY`: Veri veya ön koşul eksik (ör. `MET-P1` ERA5 `2/105`, `WF-P1` Drive SHA-256 öncesi).
- `READY_FOR_TRAINING`: Veri ve doğrulama sözleşmesi hazır, eğitim henüz başlatılmadı.
- `TRAINED_RESEARCH`: Eğitim tamamlandı ve **Baseline Beat Gate** geçti; henüz bağımsız kalibrasyon yapılmadı (`MODEL-03`).
- `VALIDATION_FAILED`: Baseline'ı yenemedi veya doğrulama kapısından geçemedi; otomatik karantinaya alınır (`QuarantineManager`).
- `VALIDATED_WITH_LIMITATIONS`: Bağımsız doğrulama geçti ancak açık kapsam/veri sınırlaması mevcut.
- `NOT_CALIBRATED` / `CALIBRATION_PENDING`: Kalibrasyon yapılmadı (MODEL-03 kapsamında ele alınır).
- `OPERATIONAL_BLOCKED`: Operasyonel kullanım veya veri/lisans engeli aktif (`FL-P1`, `TS-P3`, `EQ-P5/P6`).

## 2. Baseline Beat Gate (Zorunlu)

Basit referans modelini (`Persistence`, `Seasonal Climatology`, `Climatological Prevalence`, `Homogeneous Poisson`, `Slope-only`) yenemeyen hiçbir aday sessizce en iyi model olarak atanmaz.

- **`WF-P1`:** Sınıf dengesizliği (`%0,378` pozitif) nedeniyle `accuracy` tek başına model seçim metriği olamaz; birincil seçim metriği **`PR-AUC`**, ikincil metrikler `ROC-AUC`, `Precision`, `Recall`, `F1`, `Brier Score`, `Reliability`, `FAR`, olay bazlı başarı ve mekânsal holdout başarısıdır.
- **`DR-P1`:** `RMSE`, `MAE`, `MSESS`, `Brier`, `CRPS` ve uygun skill skorları.
- **`LS-P1`:** `PU Recall` ve `PU Enrichment Factor` (bilinen sınıf prevalansı olmadan kalibre olasılık iddia edilmez).
