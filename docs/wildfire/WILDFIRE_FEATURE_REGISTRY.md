# AFET360 — Wildfire Bilimsel Özellik Sicili (`WILDFIRE_FEATURE_REGISTRY`)

- **Sicil Sürümü:** `wf-4b-prep.features.v1`
- **Kaynak Modül:** [`apps/api/afet360_api/wildfire_ml/feature_registry.py`](../../apps/api/afet360_api/wildfire_ml/feature_registry.py)
- **Paylaşılan Sözleşme Uyumu:** Her `WildfireFeatureDefinition`, `to_science_feature_definition(source_dataset_id)` ile mevcut `afet360_api.science.research.FeatureDefinition` sözleşmesine birebir dönüşür.

## 1. Özellik Grubu Dağılımı (Toplam 46 Sürümlü Özellik)

| Özellik Grubu | Sayı | Kaynak Veri Setleri | Temel Sızıntı Sınıfı |
| --- | ---: | --- | --- |
| `METEOROLOGY` | 19 | `open_meteo_era5_reanalysis` (14), `cds_era5_land_reanalysis` (3), `noaa_gfs_0p25_archive` (2) | `RETROSPECTIVE_REANALYSIS_ONLY` / `FORECAST_REQUIRES_PUBLICATION_PROOF` |
| `VEGETATION` | 6 | `nasa_vnp13a1_v002` (`h20v05`, 16 günlük bileşik) | `FORECAST_REQUIRES_PUBLICATION_PROOF` |
| `TOPOGRAPHY` | 7 | `copernicus_dem_glo30_dsm` (2011–2015 DSM, 30 m) | `STRICT_AS_OF_SAFE` |
| `LAND_COVER` | 7 | `esa_worldcover_2021_v200` (10 m, statik 2021 proxy) | `STATIC_PROXY_POST_PUBLICATION_ONLY` |
| `SEASONALITY` | 2 | `deterministic_calendar` (`doy_sin`, `doy_cos`) | `STRICT_AS_OF_SAFE` |
| `HISTORICAL_THERMAL` | 4 | `firms_viirs_snpp_sp` (yalnızca `observed_at < issue_time`) | `STRICT_AS_OF_SAFE` |
| `OBSERVATION_COVERAGE` | 1 | `nasa_cmr_viirs_l2_catalog` (geçmiş 7g kapsama) | `STRICT_AS_OF_SAFE` |

## 2. Zorunlu Metadata Alanları (19 Alan)

Her kayıt şu zorunlu alanları taşır: `feature_id`, `version`, `group`, `scientific_description`, `source_dataset`, `source_variable`, `physical_unit`, `input_cadence`, `spatial_resolution`, `temporal_aggregation`, `spatial_aggregation`, `required_history_hours`, `publication_semantics`, `validity_min`, `validity_max`, `missingness_policy`, `quality_requirements`, `leakage_class`, `provenance_note`.

Merkezli yuvarlanan pencere (`centered`) tanım düzeyinde `ValidationError` ile engellenir.
