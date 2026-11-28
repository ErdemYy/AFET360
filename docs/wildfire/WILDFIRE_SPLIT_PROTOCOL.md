# AFET360 — Kronolojik ve Mekânsal Split Protokolü (`WILDFIRE_SPLIT_PROTOCOL`)

- **Kaynak Modül:** [`apps/api/afet360_api/wildfire_ml/splitting.py`](../../apps/api/afet360_api/wildfire_ml/splitting.py)

## 1. Kronolojik Blok Split (`build_chronological_split`)

- **Aday Dönemler:** `2021–2023` eğitim, `2024` doğrulama, `2025` kör test (`protocol_status = CANDIDATE_NOT_FINALIZED_PENDING_USER_APPROVAL` — gerçek veri kapsamı ve kullanıcı onayı olmadan sabitlenmez).
- **Rastgele Satır Split Yasağı:** Rastgele K-fold veya satır düzeyinde bölme kesinlikle uygulanmaz.
- **Horizon Purge / Embargo:** Eğitim örneklerinin `outcome_end > train_end` ve doğrulama örneklerinin `outcome_end > val_end` taşmaları otomatik `PURGED_BUFFER` olarak temizlenir (`purge_embargo_hours >= max(horizon)`).
- **EventCluster Bütünlüğü:** Aynı `cluster_id` birden fazla split'e sızarsa sonraki tekrarlar `PURGED_BUFFER` olarak dışlanır.

## 2. Mekânsal Blok Holdout (`build_spatial_holdout_split`)

- **Sürümlü Mekânsal Bloklar:** Her hücre `parent_10km_cell_id` üzerinden bloğa atanır.
- **10 km ↔ 5 km Hiyerarşi Koruması:** Aynı 10 km fiziksel bölgeye ait `5 km` alt hücrelerin biri `TRAIN` diğeri `TEST` içine düşemez (`LEAK_SPATIAL_GRID_HIERARCHY_OVERLAP`).
- **Coğrafi Tampon Politikası (`buffer_blocks`):** Eğitim ve test blokları arasındaki komşu tampon bloklar `PURGED_BUFFER` olarak dışlanır.
- Mekânsal holdout deneyleri ile zamansal holdout deneyleri ayrı `SplitManifest` kimlikleriyle tanımlanır.

## 3. Sınıf Dengesizliği Politikası (WF-4C-PREP Hazırlığı)

- Yalnızca eğitim split'ine uygulanan `class_weight` veya maliyet-duyarlı öğrenme tercih edilir.
- Doğrulama ve test dağılımları asla değiştirilmez.
- `UNKNOWN` / `INSUFFICIENT_OBSERVATION` kayıtları sınıf dengeleme için negatif olarak kullanılmaz.
- Mekânsal-zamansal korelasyonu bozabilecek SMOTE, bilimsel gerekçe olmadan kabul edilmez.
- Bu fazda model eğitimi ve oversampling yapılmamıştır (`0`).
