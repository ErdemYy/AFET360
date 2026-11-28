# AFET360 — Veri Seti Manifesti ve Format Kararı (`WILDFIRE_DATASET_MANIFEST`)

- **Kaynak Modül:** [`apps/api/afet360_api/wildfire_ml/builder.py`](../../apps/api/afet360_api/wildfire_ml/builder.py)

## 1. Zorunlu Manifest Alanları (`DatasetManifest`)

Her veri seti adayı deterministik SHA-256 `input_checksum` ve `output_checksum` ile birlikte şu alanları taşır:
`dataset_id` (UUIDv5), `dataset_version`, `data_origin` (`SYNTHETIC` vs gerçek), `aoi_version`, `grid_resolution_m`, `forecast_horizons`, `time_range_start/end`, `source_snapshot_hashes`, `feature_registry_version`, `label_policy_version`, `experiment_class`, `total_candidates`, `eligible_sample_count`, `label_counts`, `missingness_statistics`, `exclusion_statistics`, `split_id`, `scientific_readiness`, `real_negative_labels_generated = 0`, `real_research_predictions_generated = 0`.

## 2. Sentetik / Gerçek İzolasyonu

- Sentetik çıktılar yalnızca `.local/wf-4b-prep/synthetic/` altında üretilir; CLI `research/wildfire` yoluna yazımı reddeder.
- `data_origin != DataOrigin.SYNTHETIC` durumunda `build_wildfire_dataset` fail-closed `RealDatasetBlockedError` fırlatır.

## 3. Gelecek Veri Formatı ve Bellek Mimarisi Değerlendirmesi

| Format | Önerilen Rol (Phase 4B) | Gerekçe |
| --- | --- | --- |
| **Apache Parquet / Arrow** | Birincil tabular sayısal özellik matrisi | Sütun bazlı sıkıştırma, şema/tip güvenliği, bounded-memory chunked okuma (ileride onaylı Phase 4B'de `pyarrow` kilitlenebilir; WF-4B-PREP'te kurulmamıştır) |
| **Bilimsel JSON Manifest** | Provenance, split, readiness ve checksum | Mevcut AFET360 Phase 2–4A standardıyla %100 uyumlu, insan-okunur ve Git/denetim dostu |
| **PostgreSQL / PostGIS** | Grid kimliği, AOI geometrisi ve dataset katalog metadata | Ham milyonluk özellik matrisi yerine sürüm, lineage ve checksum kayıtları |

`build_wildfire_dataset` tüm özellik vektörlerini `chunk_size` parçalarıyla işleyerek RAM tüketimini sınırlı tutar (sentetik koşumda `< 5 MiB` traced RAM).
