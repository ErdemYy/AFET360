# AFET360 — MET-7 CAMS ve Atmosferik Mineral Toz Araştırma Raporu

**Tarih:** 2026-12-16 | **Motor:** `atmospheric_dust.py` (`met7.atmospheric_dust.v1`) | **ADS Durumu:** `AUTH_REQUIRED` / `METADATA_ONLY`

## 1. CAMS ve Atmosferik Toz Kaynak Fizibilitesi (Türkiye BBOX Doğrulaması)
- **CAMS Global Reanalysis (EAC4):** `0,75° × 0,75°` (~80 km), 3 saatlik, küresel (Türkiye %100 kapsamlı), `dust_aerosol_optical_depth_550nm` + `total_aerosol_optical_depth_550nm`, Copernicus/CC BY 4.0, ADS kimlik doğrulaması (`AUTH_REQUIRED`).
- **CAMS Global Atmospheric Composition Forecasts:** `0,4° × 0,4°` (~40 km), 3 saatlik/saatlik tahmin, Türkiye %100 kapsamlı, toz boyut kutuları (`0.03-0.55`, `0.55-0.9`, `0.9-20 um`), `AUTH_REQUIRED`.
- **CAMS European Air Quality Forecasts:** `0,1° × 0,1°` (~10 km), saatlik bölgesel ensemble (`25N..72N, -25W..45E` — Türkiye `35.8–42.1N, 25.6–44.8E` kapsanır ancak doğu sınırı `45E` kenarındadır!), yüzey `dust` ($\mu\text{g/m}^3$), `AUTH_REQUIRED`.
- **NASA MODIS/VIIRS AOD:** Yalnızca toplam AOD (mineral toz spesifik değil), bulut boşluklu, `METADATA_ONLY`.
- **T.C. ÇŞİDB Hava Kalitesi (PM10):** `LICENSE_REVIEW_REQUIRED`; yüksek PM10 tek başına Sahra tozu kanıtı değildir.
- **NOAA ISD Present-Weather (`LOCAL_VERIFIED_ARCHIVE`):** 0 B ek transferle doğrulanmıştır.

## 2. Gerçek ISD Toz Gözlemleri ve ADS Kontrolü
- **Gerçek Gözlem:** `17098199999` (Kars) istasyonunda **14 gerçek WMO 4677 toz raporu** tespit edilmiştir: `8` savrulan toz/kum (`MW1=07`, 2023-03-06, 2023-04-08, 2023-05-29) ve `6` asılı mineral toz (`MW1=06`, `2024-04-30`, görüş `3.500–4.500 m`). Tüm kayıtlar `OBSERVED_DUST_WEATHER_REPORT` ve `source_region_label = UNATTRIBUTED_NO_TRAJECTORY_PROOF` olarak etiketlenmiştir (rüzgâr yönünden Sahra/Mezopotamya kaynağı iddia edilmez).
- **CAMS ADS Durumu:** `~/.adsapirc` ve `ADS_API_KEY` bulunmadığından yeni kimlik bilgisi oluşturulmamış, sahte PM10 pilotu yapılmamış ve durum dürüstçe **`AUTH_REQUIRED` / `METADATA_ONLY`** kaydedilmiştir.
- **Fiziksel Sınırlar:** Toplam AOD != mineral toz AOD; sütun kütlesi ($\text{kg/m}^2$) yüzey konsantrasyonuna ($\mu\text{g/m}^3$) dönüştürülmez; `total_aod = 0` iken oran `UNDEFINED_ZERO_TOTAL_AOD` döndürür.
