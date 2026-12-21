# AFET360 Kuraklık Modülü — Veritabanı Tasarımı ve Migration Bağımlılıkları

**Migration ID:** `dr_0001_foundation` (`infrastructure/alembic/versions/dr_0001_foundation.py` + `.sql`)  
**`down_revision`:** `met_0009_verification` (Meteoroloji MET-9R nihai migration head'i)  
**Şema:** `drought` (ayrı şema; `science`, `operational` ve `meteorology` tabloları kopyalanmaz ve değiştirilmez)

## 1. Meteoroloji–Kuraklık Migration Bağımlılığı

- `dr_0001_foundation`, doğrudan `met_0009_verification` üzerine zincirlenmiştir (tek lineer Alembic head: `dr_0001_foundation`).
- Meteoroloji tabloları kopyalanmaz; kuraklık mekânsal referansları (`drought_spatial_references`) 81 il ve grid referanslarına metadata bağlantısı kurar.
- `scripts/quality_recovery.py` dosyasında `REQUIRED_HEAD = "dr_0001_foundation"` ve `drought` şeması parmak izi doğrulamasına eklenmiştir.

## 2. 12 Temel Tablo Ailesi (`drought.*`)

1. `drought_source_registry` — Fail-closed lisans allowlist `CHECK` kısıtı (`OPEN_VERIFIED`, `NON_COMMERCIAL_FREE_VERIFIED`, `AUTH_AND_TERMS_REQUIRED`) ve izin kapısı.
2. `drought_dataset_revisions` — Kaynak dataset revizyon bütünlüğü (`UNIQUE(source_id, source_revision)`), `is_synthetic`.
3. `drought_variable_registry` — 37 fiziksel değişken ve eşdeğersizlik koruması.
4. `drought_indicator_definitions` — İndeks tanımları (`CHECK (official_declaration_allowed = FALSE)`).
5. `drought_spatial_references` — 81 il / 25 havza / native grid referansları.
6. `drought_baseline_references` — `reference_period`, `fitting_period`, `evaluation_period`, `baseline_frozen`, `is_synthetic`.
7. `drought_research_runs` — Sürümlü araştırma koşuları (`is_synthetic`, `MODEL_NOT_TRAINED`, `official_drought_declaration = FALSE`).
8. `drought_data_quality` — Tamlık, eksik ay, homojenizasyon ve baseline uygunluğu.
9. `drought_acquisition_manifests` — Kontrollü transfer bütçesi ve SHA-256 defteri.
10. `drought_observation_asset_metadata` — **BYTEA raster YOK**; yalnız `storage_uri`, `file_bytes`, `sha256`, `qc_status`, `is_synthetic`.
11. `drought_readiness_assessments` — `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `baseline_frozen=false`, `official_drought_declaration=false`.
12. `drought_cross_hazard_handoffs` — 6 çapraz afet devir sözleşmesi.

## 3. Güvenlik ve İzole Recovery Korumaları

- `afet360_app` uygulama rolüne yalnız `GRANT USAGE ON SCHEMA drought` ve 12 tabloda **`SELECT`** yetkisi verilir.
- `downgrade()` yalnızca izole `afet360_test_*` veritabanında ve boş `drought_research_runs` koşuluyla çalışır. Kalıcı yerel DB'ye yazma yapılmamıştır.


## 4. DROUGHT-1 Additive Migration (`dr_0002_national_data`)

- **`down_revision`:** `dr_0001_foundation` (tam zincir: `met_0009_verification -> dr_0001_foundation -> dr_0002_national_data`).
- **DROUGHT-0R SQL Sertleştirmeleri:** `drought_baseline_references` üzerine `chk_dr_baseline_frozen_proof`, `chk_dr_baseline_eval_pair`, `chk_dr_baseline_fit_eval_disjoint`; `drought_observation_asset_metadata` üzerine `chk_dr_obs_asset_sha256_fmt` (`^[0-9a-f]{64}$`), `chk_dr_obs_asset_nonneg_bytes`, `chk_dr_obs_asset_valid_order`.
- **11 Yeni Tablo Ailesi (`drought.*`):** `drought_basin_geometries` (`MultiPolygon, 4326`, GIST + `ST_IsValid`), `drought_native_grids`, `drought_native_grid_cells` (`Polygon, 4326`, GIST + `ST_IsValid`), `drought_spatial_crosswalk`, `drought_land_cover_classes`, `drought_land_cover_summaries`, `drought_acquisition_packages`, `drought_monthly_coverage`, `drought_baseline_adequacy`, `drought_station_grid_comparisons`, `drought_source_qa_records`.
- **Güvenlik:** Zero `BYTEA`, `afet360_app` yalnız `SELECT`, `scripts/quality_recovery.py` `REQUIRED_HEAD = "dr_0002_national_data"`.


## DROUGHT-2 Migration G�ncellemesi (dr_0003_meteorological_drought)
- **Zincir:** `met_0009_verification -> dr_0001_foundation -> dr_0002_national_data -> dr_0003_meteorological_drought` (scripts/quality_recovery.py `REQUIRED_HEAD` g�ncellendi).
- **Yeni 11 Tablo (drought �emas�):** `drought_methodology_revisions`, `drought_scientific_baselines`, `drought_spi_fit_parameters`, `drought_spi_distribution_qc`, `drought_spi_grid_assets`, `drought_indicator_availability`, `drought_precipitation_anomalies`, `drought_spatial_aggregate_summaries`, `drought_severity_area_summaries`, `drought_meteorological_episodes`, `drought_cross_source_comparisons`.
- **G�venlik:** Ham `BYTEA` raster yok, `afet360_app` yaln�z `SELECT`, `is_synthetic` ayr�m� ve `global_system_baseline_frozen=false` CHECK k�s�t� aktif.
