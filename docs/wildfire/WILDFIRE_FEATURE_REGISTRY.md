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


---

## WF-ARCHIVE + WF-DATASET Çapraz Afet Değişken Envanteri ve Yeniden Kullanım Durumu

Aşağıdaki envanter, AFET360 Wildfire, Meteorology, Drought ve Landslide modüllerinin salt okunur denetimine dayanır (`apps/api/afet360_api/wildfire_archive/dataset_pipeline.py::build_cross_hazard_variable_inventory`). Mevcut ham veriler yeniden indirilmez; mevcut olmayan gerçek veriler `INSUFFICIENT_INPUTS` veya `NOT_AVAILABLE` olarak döndürülür ve aylık göstergeler günlük örnek gibi çoğaltılmaz.

| Değişken / Grup | Kaynak Modül | Native Çözünürlük / Kadans | Durum | Sızıntı / Yayın Kuralı |
| --- | --- | --- | --- | --- |
| Sıcaklık (`T2m`), Bağıl Nem (`RH2m`), Rüzgâr (`10m`), Öncül Yağış, FWI Girdileri | Wildfire Phase 4A + Meteorology MET-3/4/5 | `0,25°` (Open-Meteo ERA5) / `0,10°` (ERA5-Land), Saatlik | `AVAILABLE_PARTIAL` | `RETROSPECTIVE_REANALYSIS_ONLY`; 2018–2023 tam, 2024–2025 kota bekliyor |
| Aktif SPI V2 (`1991–2025`) | Drought DR-2R (`00:00 UTC` onarımlı) | `0,10°` (`8.258` hücre), Aylık | `AVAILABLE_NATIONAL_MONTHLY` | Yalnız tamamlanmış önceki ay (`period_end < cutoff`); günlük çoğaltma yasak |
| SPEI V2 (`1/3/6/9/12/24`) | Drought DR-3R (FAO-56 ET0) | `0,10°`, Aylık | `AVAILABLE_NATIONAL_MONTHLY` | Yalnız tamamlanmış önceki ay |
| SSMI V2 & Kök Bölgesi Toprak Nemi (`swvl1..4`) | Drought DR-4R | `0,10°`, Aylık | `AVAILABLE_NATIONAL_MONTHLY` | Yalnız tamamlanmış önceki ay |
| Bileşik Kuraklık V2 | Drought DR-7R | `0,10°` (`8.613` hücre / `81` il), Aylık | `AVAILABLE_NATIONAL_MONTHLY` | Flash drought günlük CDS pilotu `NOT_AVAILABLE` (`PENDING_PROVIDER_QUEUE`) |
| NDVI / EVI | Wildfire Phase 4A (`VNP13A1` 20/240) + Drought DR-5R (`MOD13A1` pilot) | `500 m`, 16-günlük | `AVAILABLE_PARTIAL` | Kompozit bitişi `< cutoff`; `220/240` `VNP13A1` granülü `pkg-03` bekliyor |
| VCI / VHI | Drought DR-5R | `500 m / 1 km` | `INSUFFICIENT_INPUTS` | Çok yıllı piksel klimatolojisi yok; uydurma değer üretilmez |
| Arazi Örtüsü / Yakıt Vekili | Wildfire Phase 4A (`ESA WorldCover 2021`) | `10 m -> EPSG:32635` (nearest) | `AVAILABLE_PILOT_AOI` | `STATIC_PROXY_POST_PUBLICATION_ONLY` |
| Topoğrafya (Yükseklik, Eğim, Bakı) | Wildfire Phase 3C (`Copernicus DEM GLO-30`) | `30 m EPSG:32635` (`229+813` hücre) | `AVAILABLE_PILOT_AOI` | `STRICT_AS_OF_SAFE` (Landslide LS-3 DEM Rize pilotudur) |
| VIIRS Aktif Yangın, FRP, Uydu, Gün/Gece, Kapsam & QC | Wildfire Phase 4A + Google Drive (`8.189` çift) + FIRMS Standard | `375 m -> EPSG:32635` | `AVAILABLE_PILOT_AOI` | Canlı Drive bağımsız streaming SHA-256 doğrulaması Kaggle'da yapılacak (`NOT_RUN`) |
