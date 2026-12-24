# AFET360 — DROUGHT-5 Çapraz Afet (Cross-Hazard) Devir Sözleşmeleri Raporu

- **Faz:** `DROUGHT-5`
- **Resmî / Operasyonel Kullanım:** `operational_use_allowed = false` (tüm 6 modül için yalnızca bilimsel araştırma bağlamı).

## 1. 6 Modüllü Çapraz Afet Devir Matrisi

| # | Hedef Modül | Sağlanan DROUGHT-5 Araştırma Sinyalleri | Zorunlu Bilimsel Uyarı |
|---|---|---|---|
| 1 | **WILDFIRE** | `VCI_anomaly_pilot`, `LST_Day_anomaly_degC`, `VHI_exploratory_alpha_0_5`, `ERA5_Land_evaporative_fraction_exploratory` | Canlı yakıt nemi bağlam göstergesidir; yangın tutuşma veya yayılım tahmini değildir. |
| 2 | **HEATWAVE_COMPOUND** | `MOD11A2_LST_Day_degC`, `MOD11A2_LST_Night_degC`, `TCI_Day_and_Night_separate` | Radyometrik yüzey (skin) sıcaklığıdır; 2m hava sıcaklığı (`t2m`) yerine kullanılamaz. |
| 3 | **FLOOD_HYDROLOGY** | `ESA_WorldCover_2021_fractional_land_cover`, `NDVI_EVI_canopy_density_context` | Statik 2021 arazi örtüsü mevsimsel toprak işleme veya dinamik havza depolamasını yansıtmaz. |
| 4 | **LANDSLIDE** | `NDVI_EVI_vegetation_cover_change_context`, `ESA_WorldCover_forest_bare_fraction` | Bitki örtüsü bağlamıdır; jeoteknik kök kohezyonu veya şev duraylılığı modeli değildir. |
| 5 | **DROUGHT_4_SOIL_MOISTURE** | `SPI_SPEI_SSMI_to_NDVI_VCI_lag_response`, `Root_zone_SSMI_vs_VHI_comparison` | Farklı referans dönemleri (`1991–2020` iklim vs `2001–2020` uydu) ve mekânsal destekler nedeniyle keşifseldir. |
| 6 | **DROUGHT_6_HYDROLOGICAL_GROUNDWATER** | `Pilot_cropland_vegetation_stress_episodes`, `National_exploratory_evaporative_fraction` | ESA WorldCover sulama ayrımı içermez (`NOT_AVAILABLE`); sulanan tarım alanları yeraltı suyunu tüketirken yüksek NDVI gösterebilir. |
