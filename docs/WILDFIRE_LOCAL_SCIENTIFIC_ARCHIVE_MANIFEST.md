# AFET360 — Yerel Bilimsel Arşiv Dondurma Manifesti (`WILDFIRE_LOCAL_SCIENTIFIC_ARCHIVE_MANIFEST`)

- **Şema Sürümü:** `wf4a.local_scientific_archive_manifest.v1`
- **Oluşturulma Tarihi:** 9 Aralık 2026
- **Makinece Okunabilir Yerel Manifest (Git/Graphify Dışı):** `.local/research/wildfire/manifests/local_scientific_archive_manifest_v1.json` (`SHA-256: 0d6e56f79ac317ef5b81d6357a762f3aec5563d77d5b984198453324ae4886b3`)
- **Muğla AOI v1 Referans SHA-256:** `5db83beccb27d3b9a368a432ff847c501de94133d833cae4af6a3aa063adc693` (`OSM TR-48 relation 223136 v78`, `EPSG:32635`, `229` primary 10 km / `813` sensitivity 5 km hücre)
- **Politika:** Hiçbir doğrulanmış ham veri dosyası veya yerel checkpoint üzerine yazılmamış ve GitHub'a yüklenmemiştir.

---

## 1. Dondurulmuş Yerel Kaynak Envanteri (9 Bilimsel Kaynak)

| # | Kaynak Kimliği (`source_id`) | Ürün ve Sürüm | Zamansal Kapsam | Dosya Envanteri & Bütünlük | Birimler | Özellik Uygunluğu | Erişilebilirlik | Haklar / Lisans |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `nasa_firms_viirs_sp` | NASA FIRMS VIIRS 375 m SP Collection 2 (S-NPP, NOAA-20, NOAA-21) | `2018-01-01..2025-12-31` (`1.360/1.360` pencere) | `4` işlenmiş dosya (`0,83 MiB`), `0` bozuk/mükerrer | `FRP: MW`, `TI4/TI5: K` | VIIRS coverage bağımlı (`4` özellik), `as_of=false` | `LOCAL_COMPLETE` | NASA EOSDIS Open Data |
| 2 | `copernicus_effis_burned_areas` | Copernicus EFFIS `ms:modis.ba.poly` WFS (2026-11-26) | `2018–2025` (`156/156` poligon) | `1` işlenmiş JSON, SHA-256 doğrulandı | `area: ha` | Yalnız bağımsız çapraz kontrol (girdi özelliği değil) | `LOCAL_COMPLETE` | CC BY 4.0 (Copernicus EMS) |
| 3 | `open_meteo_era5_reanalysis` | Open-Meteo Archive ERA5 0,25° (`47` native nokta) | `2018-01-01..2025-12-31` (`40/40` batch, `3.296.016` satır) | `8` yıllık `.jsonl.gz`, `0` eksik değer | `°C`, `%`, `m/s`, `mm`, `m³/m³`, `W/m²` | **VIIRS bağımsız (`14` özellik)**, `RETROSPECTIVE_REANALYSIS_ONLY`, `as_of=false` | `LOCAL_COMPLETE` | CC BY 4.0 (Open-Meteo / C3S) |
| 4 | `cds_era5_land_reanalysis` | Copernicus CDS ERA5-Land 0,1° Hourly (CDS API v2) | Birincil `2021–2025` (`60/60`) + `2020-10..12` (`3/3`) + `10` tarihsel = `73/96` ay | `365/365` `.nc` (`337,92 MiB`), `0` bozuk/eksik | `K→°C`, `m/s`, `m→mm`, `J/m²→W/m²`, `m³/m³` | **VIIRS bağımsız (`3` özellik)**, `RETROSPECTIVE_REANALYSIS_ONLY`, `as_of=false` | `LOCAL_PRIMARY_AND_WARMUP_COMPLETE` | Copernicus C3S Licence |
| 5 | `noaa_gfs_0p25_archive` | NOAA GFS 0,25° Deterministic GRIB2 Byte-Range (Seçenek G1, `00Z` `f012/f030/f054/f078`) | `2021–2025` May–Eki (`920g`) + Şub 15–28 (`70g`) = `990/990` gün | `990/990` `.jsonl.gz` (`6,30 MiB`), **`990/990` SHA-256 TAM** | `°C`, `%`, `m/s`, `mm` | **VIIRS bağımsız (`2` özellik)**, `ARCHIVED_FORECAST_NO_PUB_PROOF`, **`strict_as_of=0`** | `LOCAL_COMPLETE` | NOAA Public Domain |
| 6 | `nasa_vnp13a1_v002` | NASA VIIRS/S-NPP VNP13A1 `v002` `h20v05` Native Sinusoidal 500 m (16 günlük kompozit, 8 günlük adım) | `2020-12-18..2025-12-27` (`232` benzersiz kompozit: `20` HDF5 + `212` AppEEARS) | `232/232` `.json.gz` (`1,035 MiB`), **`232/232` SHA-256 TAM**, `4` granül `0,0` parity | `NDVI/EVI: boyutsuz [-0,2..1,0]`, `yaş: gün` | **VIIRS bağımsız (`6` özellik; `1` split-fit erteli)**, `as_of=false` | `LOCAL_COMPLETE` | NASA LP DAAC Open Data |
| 7 | `esa_worldcover_2021_v200` | ESA WorldCover 10 m 2021 `v200` (`N36E027`, yayım `2022-10-01Z`) | Statik 2021 referans haritası (`1.042/1.042` hücre) | `3` işlenmiş dosya + `1` ham COG (`101,38 MiB`) | `sınıf oranı [0, 1]` | **VIIRS bağımsız (`7` özellik)**, `STATIC_PROXY_POST_PUBLICATION_ONLY` | `LOCAL_COMPLETE` | CC BY 4.0 (ESA WorldCover) |
| 8 | `copernicus_dem_glo30_dsm` | Copernicus DEM GLO-30 Public DSM (`EPSG:32635` 30 m, `EGM2008`) | Statik 2011–2015 DSM (`1.042/1.042` hücre) | `4` COG (`elevation`, `slope`, `aspect`, `hillshade`) + `6` ham pafta (`351,22 MiB`) | `m`, `deg`, `boyutsuz [-1, 1]` | **VIIRS bağımsız (`7` özellik)**, `STRICT_AS_OF_SAFE` | `LOCAL_COMPLETE` | Copernicus DEM Licence |
| 9 | `nasa_viirs_l2_swath_coverage` | NASA VIIRS L2 `VNP14IMG/VNP03IMG`, `VJ114IMG/VJ103IMG` | Yerel pilot: `14` ardışık çift (`2021-07-15..18`); Global `pkg-04..31`: Google Colab `IN_PROGRESS` | Yerel pilot özetleri korundu; global üretim Colab'da | `kapsama oranı [0, 1]`, `piksel sayısı` | **BLOKE (`BLOCKED_VIIRS`)**: `OBSERVATION_COVERAGE` (`1`), `HISTORICAL_THERMAL` (`4`) ve etiket kapısı | `LOCAL_PILOT_ONLY_GLOBAL_IN_PROGRESS` | NASA EOSDIS / LAADS DAAC |

---

## 2. Kritik Bilimsel Sınırlamalar (Değişmez)

- **Seri Ayrımı:** Open-Meteo ERA5 (`0,25°`) ile CDS ERA5-Land (`0,1°`) kesinlikle tek seride birleştirilmez (`1,9264 °C` DEM lapse-rate farkı ve `00:00→01:00 UTC` birikim sıfırlaması kanıtlanmıştır).
- **Zamansal Bütünlük:** Hiçbir kaynakta `retrieved_at` değeri `published_at` veya `forecast_initialized_at` yerine kullanılmaz. `strict_as_of_eligible = 0/990` (GFS), `as_of_eligible = false` (ERA5, ERA5-Land, VNP13A1, FIRMS, EFFIS) korunur.
- **Negatif Etiket Yasağı:** `local_scientific_archive_manifest_v1.json` içinde `negative_label_count = 0` ve `training_readiness = NOT_TRAINING_READY` sabitlenmiştir.
