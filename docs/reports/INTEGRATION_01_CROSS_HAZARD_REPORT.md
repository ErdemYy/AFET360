# AFET360 — INTEGRATION-01 Ortak Cross-Hazard Veri Sözleşmeleri Raporu

**Tarih:** 28 Aralık 2026  
**Kanonik Sicil:** `apps/api/afet360_api/integration/cross_hazard.py` · `GET /api/v1/integration/cross-hazard/contracts`

> **Bilimsel İlke (`causal_claim_prohibited = true`):** Tüm 11 bağlantı yalnızca değişken, birim, mekânsal-zamansal destek, provenance ve belirsizlik sözleşmesidir. Birlikte görülme (co-occurrence) hiçbir koşulda doğrulanmış nedensellik (causality) olarak sunulmaz.

## 1. Doğrulanmış 11 Cross-Hazard Sözleşmesi

| Link ID | Kaynak → Hedef | Kaynak Değişkenler | Mekânsal Destek | Model Readiness |
| --- | --- | --- | --- | --- |
| `XH-01-MET-TO-FLOOD` | `meteorology → flood` | `precipitation_mm`, `rx1day_mm`, `rx5day_mm`, `soil_moisture_top` | ERA5 `0,25°` / ERA5-Land `0,10°` → HydroBASINS L6/L8 | `MODEL_NOT_TRAINED` |
| `XH-02-MET-TO-LANDSLIDE` | `meteorology → landslide` | `precipitation_24h_mm`, `precipitation_72h_mm`, `antecedent_rain_14d_mm`, `freeze_thaw_cycles` | Native met grid → eğim birimleri / Doğu Karadeniz pilot | `NOT_CALIBRATED` |
| `XH-03-MET-TO-WILDFIRE` | `meteorology → wildfire` | `t2m_c`, `rh2m_pct`, `wind_speed_10m_ms`, `precipitation_24h_mm`, `vpd_kpa` | ERA5/ERA5-Land → Muğla 10/5 km (izole Wildfire hattı) | `NOT_MODEL_READY` |
| `XH-04-MET-TO-AVALANCHE` | `meteorology → avalanche` | `snowfall_mm_we`, `snow_depth_m`, `t2m_c`, `wind_speed_10m_ms`, `wind_dir_deg`, `rain_on_snow_flag` | ERA5-Land `0,10°` → Doğu Anadolu pilot AOI (ulusal değil) | `NOT_CALIBRATED` |
| `XH-05-DROUGHT-TO-WILDFIRE` | `drought → wildfire` | `spi_3_v2`, `spei_3_v2`, `ssmi_v2`, `vhi_day_bounded` | Drought `0,10°` → Wildfire araştırma gridi | `NOT_MODEL_READY` |
| `XH-06-DROUGHT-TO-FLOOD` | `drought → flood` | `ssmi_v2`, `sri_v3`, `compound_drought_v2_class` | Drought `0,10°` / havza → HydroBASINS L6/L8 | `MODEL_NOT_TRAINED` |
| `XH-07-DROUGHT-TO-LANDSLIDE` | `drought → landslide` | `ssmi_v2`, `spei_6_v2`, `compound_drought_v2_class` | Drought `0,10°` → il / eğim birimi özetleri | `MODEL_NOT_TRAINED` |
| `XH-08-EARTHQUAKE-TO-TSUNAMI` | `earthquake → tsunami` | `mw`, `hypocenter_depth_km`, `strike_deg`, `dip_deg`, `rake_deg`, `rupture_length_km`, `slip_m` | Denizel/kıyı diri fayları → Okada/Tanioka-Satake/Kajiura | `NOT_CALIBRATED` |
| `XH-09-EARTHQUAKE-TO-LANDSLIDE` | `earthquake → landslide` | `pga_g`, `pgv_cm_s`, `mw`, `epicentral_distance_km` | ESHM20/GMPE (WGS84) → 30 m eğim birimleri | `MODEL_NOT_TRAINED` |
| `XH-10-LANDSLIDE-TO-TSUNAMI` | `landslide → tsunami` | `slope_failure_volume_m3`, `coastal_slope_deg`, `bathymetric_scar_flag` | Marmara/Karadeniz/Doğu Akdeniz kıyı-denizaltı yamaçları (`HYPOTHESIS_RESEARCH_ONLY`) | `NOT_MODEL_READY` |
| `XH-11-SNOWMELT-TO-FLOOD` | `avalanche → flood` | `swe_mm`, `snow_depth_m`, `snowmelt_mm_day`, `rain_on_snow_mm` | Doğu Anadolu / Karadeniz dağ havzaları → HydroBASINS | `MODEL_NOT_TRAINED` |

- Tüm 11 sözleşmede `official_warning = false`, `forecast_active = false`, `causal_claim_prohibited = true` otomatik birim testi (`test_cross_hazard_contracts_scientific_honesty`) ile doğrulanmıştır.
