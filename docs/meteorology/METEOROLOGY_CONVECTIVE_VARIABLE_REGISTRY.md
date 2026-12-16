# AFET360 — MET-6 Konvektif Atmosferik Değişken Kaydı

**Tarih:** 2026-12-16 | **Kaynak Kod:** `MET6_CONVECTIVE_VARIABLE_REGISTRY` (`convective_environments.py`, 21 değişken)

| Değişken ID | Birim (Normalize) | Dikey Koordinat | Temel Bilimsel Sınır |
|---|---|---|---|
| `cape` | `J/kg` | `SINGLE_LEVEL_COLUMN` | Parsel tanımı (SB/ML/MU) zorunlu; `CAPE > 0` fırtına garantisi değildir. |
| `cin` | `J/kg` | `SINGLE_LEVEL_COLUMN` | İşaret konvansiyonu açıkça normalize edilir (`cin_signed_j_kg <= 0`, `cin_magnitude_j_kg >= 0`). |
| `geopotential` | `m2/s2` | `ISOBARIC_HPA` | Asla doğrudan metre sayılmaz; `g0 = 9.80665 m/s^2` ile bölünür. |
| `geopotential_height` | `m` | `HEIGHT_MSL_M` | MSL != AGL; yerel rakım (`terrain_elevation`) çıkarılır. |
| `terrain_elevation` | `m` | `HEIGHT_MSL_M` | Yeraltı basınç seviyelerini dışlamak için zorunlu. |
| `surface_pressure` | `hPa` | `SURFACE` | `p > surface_pressure` olan seviyeler dışlanır. |
| `temperature_profile` | `degC` | `ISOBARIC_HPA` | Yalnız yerüstü seviyeler. |
| `relative_humidity_profile` / `specific_humidity_profile` | `%` / `kg/kg` | `ISOBARIC_HPA` | Eksik nem profilinden sahte CAPE üretilmez. |
| `dew_point_2m` | `degC` | `SURFACE_2M` | Nokta istasyon ile grid hücresi farklı mekânsal destek taşır. |
| `u_v_wind_profile` | `m/s` | `ISOBARIC_HPA` | Vektör farkı (U, V) uzayında hesaplanır. |
| `vertical_wind_shear_0_6km_agl` | `m/s` | `HEIGHT_AGL_M` | Gerçek yükseklik enterpolasyonlu derin kesme. |
| `bulk_shear_10m_500hpa_proxy` | `m/s` | `ISOBARIC_HPA` | **PROXY:** Yüksek arazide 6 km AGL değildir. |
| `vertical_wind_shear_0_1km_agl` | `m/s` | `HEIGHT_AGL_M` | Seyrek (1000/850/500 hPa) profillerde reddedilir. |
| `freezing_level_height` | `m` | `HEIGHT_AGL_M` | Kuru termometre $0\,^\circ\text{C}$; wet-bulb zero ve dolu çapı değildir. |
| `srh_0_1km_agl` / `srh_0_3km_agl` | `m2/s2` | `HEIGHT_AGL_M` | Bunkers tahmini + ≥8 yerüstü seviye kapısı. |
| `convective_precipitation` / `total_precipitation` | `mm` | `SURFACE` | Model parametrizasyonu != doğrulanmış dolu/hortum. |
| `vertical_velocity` | `Pa/s` | `ISOBARIC_HPA` | Sinoptik yükselme, fırtına ölçeği updraft değildir. |
| `cloud_top_temperature` | `degC` | `CLOUD_TOP` | Uydu IR != radar yansıtırlığı. |
