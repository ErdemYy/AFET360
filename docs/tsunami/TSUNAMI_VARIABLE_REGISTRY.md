# AFET360 — Tsunami Fiziksel Değişken Kayıt Defteri (`TSUNAMI_VARIABLE_REGISTRY.md`)

**Kod Karşılığı:** `apps/api/afet360_api/tsunami/variable_registry.py` (`28` kanonik değişken) ve `contracts.py` (`validate_vertical_datum_compatibility`, `validate_wave_metric_physical_consistency`).

## 1. Dikey Referans Sistemi (Vertical Datum) Yönetişimi

Her dikey değişken için dikey datum zorunlu metadata'dır. Aşağıdaki datum aileleri açık dönüşüm uygulanmadan **asla sessizce karıştırılamaz**:
- `MEAN_SEA_LEVEL_MSL` — Ortalama Deniz Seviyesi (GEBCO batimetri, run-up referansı).
- `CHART_DATUM_LAT` — En Düşük Astronomik Gelgit (EMODnet / hidrografik harita derinlikleri).
- `LOCAL_TIDE_GAUGE_ZERO` — Mareograf istasyon sıfırı.
- `EGM2008_ORTHOMETRIC` — EGM2008 jeoit ortometrik yüksekliği (Copernicus DEM GLO-30).
- `TURKISH_NATIONAL_VERTICAL_DATUM_TUDKA99` — Türkiye Ulusal Düşey Kontrol Ağı (TUDES/HGM).
- `WGS84_ELLIPSOIDAL` — Elipsoidal yükseklik.
- `RELATIVE_LOCAL_GROUND` — Yerel zemin üstü su kalınlığı (`inundation_depth_m`).
- `RELATIVE_STILL_WATER_LEVEL` — Durgun su yüzeyine göre genlik/yükseklik (`wave_amplitude_m`, `wave_height_m`).

## 2. Dalga Metriklerinin Kesin Ayrımı

- **Dalga genliği (`wave_amplitude_m`):** Durgun su seviyesinden tepeye dikey mesafe.
- **Dalga yüksekliği (`wave_height_m`):** Çukurdan tepeye toplam dikey mesafe (`wave_height_m < wave_amplitude_m` reddedilir).
- **Tırmanma yüksekliği (`runup_elevation_m`):** Suyun karada ulaştığı en uzak noktadaki referans deniz seviyesi üstü topografik yükseklik.
- **Su basma derinliği (`inundation_depth_m`):** Su basmış bir kara noktasında yerel zemin üstündeki su sütunu kalınlığı.

## 3. 28 Kanonik Değişken Özeti

| # | variable_id | Kategori | Birim | Dikey Datum | Geçerli Aralık |
| --- | --- | --- | --- | --- | --- |
| 1 | `earthquake_moment_magnitude_mw` | SEISMIC_SOURCE | `Mw` | `NOT_APPLICABLE_NON_VERTICAL` | `[0, 10]` |
| 2 | `seismic_moment_nm` | SEISMIC_SOURCE | `N m` | `NOT_APPLICABLE_NON_VERTICAL` | `>= 0` |
| 3 | `hypocentral_depth_km` | SEISMIC_SOURCE | `km` | `MEAN_SEA_LEVEL_MSL` | `[0, 700]` |
| 4 | `fault_strike_deg` | SEISMIC_SOURCE | `deg` | `NOT_APPLICABLE_NON_VERTICAL` | `[0, 360]` |
| 5 | `fault_dip_deg` | SEISMIC_SOURCE | `deg` | `NOT_APPLICABLE_NON_VERTICAL` | `[0, 90]` |
| 6 | `fault_rake_deg` | SEISMIC_SOURCE | `deg` | `NOT_APPLICABLE_NON_VERTICAL` | `[-180, 180]` |
| 7 | `fault_length_km` | SEISMIC_SOURCE | `km` | `NOT_APPLICABLE_NON_VERTICAL` | `[0.1, 2000]` |
| 8 | `fault_width_km` | SEISMIC_SOURCE | `km` | `NOT_APPLICABLE_NON_VERTICAL` | `[0.1, 300]` |
| 9 | `fault_slip_m` | SEISMIC_SOURCE | `m` | `NOT_APPLICABLE_NON_VERTICAL` | `[0, 100]` |
| 10 | `seafloor_elevation_m` | BATHYMETRY_AND_TOPOGRAPHY | `m` | `MEAN_SEA_LEVEL_MSL` | `[-11500, 0]` |
| 11 | `water_depth_m` | BATHYMETRY_AND_TOPOGRAPHY | `m` | `MEAN_SEA_LEVEL_MSL` | `[0, 11500]` |
| 12 | `coastal_elevation_m` | BATHYMETRY_AND_TOPOGRAPHY | `m` | `EGM2008_ORTHOMETRIC` | `[-50, 5200]` |
| 13 | `bathymetric_slope_deg` | BATHYMETRY_AND_TOPOGRAPHY | `deg` | `MEAN_SEA_LEVEL_MSL` | `[0, 90]` |
| 14 | `vertical_seabed_displacement_m` | DEFORMATION_AND_DISPLACEMENT | `m` | `MEAN_SEA_LEVEL_MSL` | `[-30, 30]` |
| 15 | `horizontal_seabed_displacement_m` | DEFORMATION_AND_DISPLACEMENT | `m` | `NOT_APPLICABLE_NON_VERTICAL` | `[0, 100]` |
| 16 | `sea_surface_displacement_m` | DEFORMATION_AND_DISPLACEMENT | `m` | `RELATIVE_STILL_WATER_LEVEL` | `[-30, 30]` |
| 17 | `sea_level_anomaly_m` | DEFORMATION_AND_DISPLACEMENT | `m` | `LOCAL_TIDE_GAUGE_ZERO` | `[-15, 30]` |
| 18 | `wave_amplitude_m` | WAVE_DYNAMICS_AND_INUNDATION | `m` | `RELATIVE_STILL_WATER_LEVEL` | `[0, 100]` |
| 19 | `wave_height_m` | WAVE_DYNAMICS_AND_INUNDATION | `m` | `RELATIVE_STILL_WATER_LEVEL` | `[0, 150]` |
| 20 | `wave_period_s` | WAVE_DYNAMICS_AND_INUNDATION | `s` | `NOT_APPLICABLE_NON_VERTICAL` | `[10, 14400]` |
| 21 | `wave_arrival_time_s` | WAVE_DYNAMICS_AND_INUNDATION | `s` | `NOT_APPLICABLE_NON_VERTICAL` | `[0, 172800]` |
| 22 | `runup_elevation_m` | WAVE_DYNAMICS_AND_INUNDATION | `m` | `MEAN_SEA_LEVEL_MSL` | `[0, 600]` |
| 23 | `inundation_depth_m` | WAVE_DYNAMICS_AND_INUNDATION | `m` | `RELATIVE_LOCAL_GROUND` | `[0, 100]` |
| 24 | `flow_velocity_m_s` | WAVE_DYNAMICS_AND_INUNDATION | `m s-1` | `NOT_APPLICABLE_NON_VERTICAL` | `[0, 40]` |
| 25 | `surface_roughness_manning_n` | WAVE_DYNAMICS_AND_INUNDATION | `s m-1/3` | `NOT_APPLICABLE_NON_VERTICAL` | `[0.01, 0.20]` |
| 26 | `population_exposure_count` | COASTAL_EXPOSURE | `count` | `NOT_APPLICABLE_NON_VERTICAL` | `>= 0` |
| 27 | `building_exposure_count` | COASTAL_EXPOSURE | `count` | `NOT_APPLICABLE_NON_VERTICAL` | `>= 0` |
| 28 | `road_exposure_km` | COASTAL_EXPOSURE | `km` | `NOT_APPLICABLE_NON_VERTICAL` | `>= 0` |

NaN/Inf, desteklenmeyen birimler, fiziksel olarak uyumsuz değerler ve hatalı WGS84 koordinatları sözleşme katmanında reddedilir.
