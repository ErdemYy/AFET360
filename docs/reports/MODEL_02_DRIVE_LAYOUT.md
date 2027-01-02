# AFET360 — MODEL-02 Google Drive Merkezi Arşiv Mimarisi

**Tarih:** 30 Aralık 2026  
**Kök:** `AFET360_Cloud_Outputs` (mevcut kök korunur)

## 1. Dizin Hiyerarşisi

```text
AFET360_Cloud_Outputs/
├── production/                  # SALT-OKUNUR (yazma kod düzeyinde engelli)
├── ml_dataset/v1/               # SALT-OKUNUR (WF-DATASET-R3 kaynağı, çoğaltılmaz)
└── model_training/v1/           # MODEL-02 YENİ EĞİTİM ALANI
    ├── source_bundle/           # afet360_model02_source_bundle.zip + .sha256
    ├── shared_data/             # kompakt ürün bazlı girdiler (drought/, earthquake/, landslide/, ...)
    ├── manifests/               # <hazard>/<run_id>/input_manifest.json + .sha256
    ├── experiments/             # <hazard>/<run_id>/experiment_log.json
    ├── checkpoints/             # <hazard>/<run_id>/*.json + .sha256
    ├── models/                  # <hazard>/<run_id>/<algo>.npz + artifact_manifest.json + .sha256
    ├── evaluation/              # <hazard>/<run_id>/metrics.json + reliability.json
    └── reports/                 # <hazard>/<run_id>/MODEL_CARD.md
```

## 2. Veri Çoğaltmama ve Salt-Okunur Kuralları

- Aynı veri artifact'ı sekiz kez çoğaltılmaz; her ürün `shared_data/` veya salt-okunur `ml_dataset/v1/` üzerinden referansla okur.
- `9,39 GiB` ulusal arazi raster yığını topluca Drive'a veya Kaggle'a yüklenmez; yalnızca ürünün gerektirdiği kompakt özellikler taşınır.
- `GoogleDriveLayout.assert_writable()` mevcut `production/` ve `ml_dataset/v1/` köklerine yazma girişimlerini `PermissionError` ile reddeder.
