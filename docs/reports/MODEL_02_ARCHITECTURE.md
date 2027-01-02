# AFET360 — MODEL-02 Merkezi Çoklu-Afet Eğitim Mimarisi

**Tarih:** 30 Aralık 2026  
**Dal / Worktree:** `antigravity/model02-multihazard-kaggle-training` · `AFET360-Model-02` (PR #73 tabanlı stacked Draft PR)  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` · `MODEL_NOT_TRAINED` · `NOT_CALIBRATED` · `forecast_active=false` · `official_warning=false`

## 1. Üç Katmanlı Orkestrasyon Mimarisi

```mermaid
flowchart LR
    AG["Antigravity (Geliştirme & Orkestrasyon)\nscripts/afet360_training/\nTest, güvenlik, manifest, notebook üretimi"] --> KG["Kaggle (Private CPU/GPU)\n8 üretim notebook'u\nPRECHECK_ONLY -> TRAINING_APPROVED"]
    GD["Google Drive (Merkezi Arşiv)\nAFET360_Cloud_Outputs/model_training/v1/\n(production/ & ml_dataset/v1/ salt-okunur)"] <--> KG
    KG --> QA["Bağımsız QA & Kalibrasyon (MODEL-03)\nSHA-256, Baseline Beat Gate, Model Card"]
```

## 2. Ortak Eğitim Motoru Bileşenleri (`scripts/afet360_training/`)

Sekiz ayrı proje yerine tek ortak paket (`afet360_model02_source_bundle.zip`, `16.766 B`, SHA-256 `0ecb7313b4399c1616a5899a4d6bd7e69b9b4ea3d659c91e79ca023409686ab2`) kullanılır:

| Modül | Sorumluluk |
| --- | --- |
| `contracts.py` | Yaşam döngüsü durumları (`NOT_READY` .. `OPERATIONAL_BLOCKED`), model türleri (`STATISTICAL_BASELINE`, `MACHINE_LEARNING`, `PHYSICAL_MODEL`, `PHYSICAL_RULE_BASED`), `ScientificBoundaryGuard`, `ImmutableInputManifest`, `ModelArtifactManifest`, `ModelCard`, `GoogleDriveLayout`. |
| `security.py` | Streaming SHA-256 doğrulama, gizli bilgi maskeleme (`mask_secrets`), pickle-free `SafeArtifactStore` (`npz` `allow_pickle=False` + JSON + `.sha256`), `LightGBM` yasaklı paket kapısı, Python sürüm kontrolü, atomik `RunLock`. |
| `registry.py` | Güncel veri gerçekliği (`GLO-30 114/118`, `ERA5 2/105`, `VIIRS 8.189`, `WF-R3 227.168`), 8 afet ürün sicili (`PRODUCT_REGISTRY`) ve fail-closed `evaluate_product_readiness`. |
| `splits.py` | Kronolojik split + temporal embargo (`max(L, k-1)`), `5 km` mekânsal blok k-fold CV, olay gruplu split, `verify_zero_leakage`, `FoldStandardScaler` (yalnız train fold'da fit). |
| `metrics.py` | `RMSE`, `MAE`, `MSESS`, `Brier`, `CRPS`, `PR-AUC`, `ROC-AUC`, `Precision/Recall/F1`, `FAR`, `PU Recall/Enrichment`, `evaluate_baseline_beat`. |
| `engine.py` | Deterministik seed, benzersiz `run_id`, `CheckpointManager`, `KaggleTimeGuard`, `QuarantineManager`, `HazardTrainingRunner`. |
