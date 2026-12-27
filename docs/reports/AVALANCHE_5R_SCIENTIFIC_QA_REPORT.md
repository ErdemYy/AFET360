# AFET360 — AVALANCHE-5R Bilimsel Bütünlük ve Veri Edinim QA Raporu

**Tarih:** 27 Aralık 2026 · **Revizyon:** `av5r.v2r` (`av5r.dynamic_triggers.v2`) · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Kapsam ve Bilimsel Sertleştirme Özeti

AV-5R, AV-5 (`av5.v1`) fazında tespit edilen meteorolojik zaman eşleşmesi, rüzgâr–kar taşınımı, yağmur–kar (RoS), ısınma/donma–çözülme, deterministik kayıt kimliği, mekânsal crosswalk ve NetCDF QA eksiklerini **0 B yeni dış veri indirmesi** ile gidermektedir. Önceki `av5_dynamic_triggers_summary.json` artifact'ı silinmeden korunmuş; yeni `av5r_dynamic_triggers_summary.json`, `av5r_full_pra_weather_crosswalk.json` ve `av5r_artifact_manifest.json` üretilmiştir.

## 2. 4/4 Gerçek ERA5-Land NetCDF ve Veri Edinim QA (`0 B` Tekrar İndirme)

Mevcut 4/4 `VERIFIED_COMPLETE` ERA5-Land saatlik arşivi yeniden indirilmeden doğrudan HDF5/NetCDF-4 üst verileri üzerinden denetlenmiştir:

| İstek Anahtarı (`request_key`) | SHA-256 (İlk 16) | Ledger SHA-256 | CF Time Units & Calendar | Boyut Sırası `(valid_time, lat, lon)` | Birim QA (12/12) | NetCDF QA |
| --- | --- | --- | --- | --- | --- | --- |
| `era5l_hourly_six_pilot_corridor_ep_2020_02_winter_storm` | `0fd1ea0fb6cf1bc1` | `MATCH` | `seconds since 1970-01-01` · `proleptic_gregorian` | `PASS` | `PASS` | **`PASS`** |
| `era5l_hourly_six_pilot_corridor_ep_2022_03_peak_snow_warming` | `2ee475d638c47198` | `MATCH` | `seconds since 1970-01-01` · `proleptic_gregorian` | `PASS` | `PASS` | **`PASS`** |
| `era5l_hourly_six_pilot_corridor_ep_2024_02_winter_control` | `463c42bad6023400` | `MATCH` | `seconds since 1970-01-01` · `proleptic_gregorian` | `PASS` | `PASS` | **`PASS`** |
| `era5l_hourly_van_bahcesaray_ep_2020_02_winter_storm` | `79aa2b37d22e6700` | `MATCH` | `seconds since 1970-01-01` · `proleptic_gregorian` | `PASS` | `PASS` | **`PASS`** |

- **Değişken ayrımı:** Birikimli değişkenler (`tp`, `sf`, `smlt` — günlük `01:00 UTC` sıfırlamalı) anlık durum değişkenlerinden (`t2m`, `d2m`, `u10`, `v10`, `sd`, `sde`, `rsn`, `snowc`, `sp`) kesin olarak ayrılmıştır.
- **`_FillValue` / `missing_value` / `scale_factor` / `add_offset`:** Her değişken için okunur; non-finite (`NaN`/`±inf`), fill değerleri ve fiziksel aralık dışı değerler fail-closed olarak `None` yapılır (`validate_physical_series`).
- **Deaccumulation sınırları:** İlk adım (`t=0`) önceki saat olmadığı için `MISSING_PREDECESSOR` olarak korunur; negatif delta anomalisi `0`'dır.
- **Sağlayıcı olay sicili:** `CHECKED_NO_ACTIVE_ERA5_LAND_RETRACTION`.

## 3. Rüzgârla Kar Taşınımı ve Rain-on-Snow / Isınma Sertleştirmesi

- **Rüzgârla kar taşınımı (`compute_hourly_wind_snow_transport_series`):**
  - Epizot maksimum rüzgârı + dönem ortalama yönü + 240 saatlik ortalama SWE birleştirilmesi tamamen kaldırılmıştır.
  - Her saat `t` için aynı zaman desteğindeki `(wind_speed[t], wind_dir[t], swe[t], sf_we_24h[t])` değerlendirilir.
  - Eksik `sf_we_24h_mm` durumunda kullanılan `snow_factor=0.5` varsayılanı kaldırılmıştır → `INSUFFICIENT_INPUTS`.
  - Sakin rüzgâr (`< 0,5 m/s`) sahte yön üretmez → `CALM_WIND_NO_TRANSPORT`, `wind_dir_from_deg=None`.
  - Hamle (`NOT_AVAILABLE_IN_ERA5_LAND_HOURLY_10M_UV`), sürekli rüzgâr, kar varlığı ve taşınım göstergesi ayrı tutulur; `actual_wind_loading_validated=false`.
- **Rain-on-Snow (`compute_rain_on_snow_series`):**
  - Önceki saat SWE eksikse mevcut `swe_mm[i]` otomatik ikame edilmez (`pre_interval_swe_substitution_used=false`).
  - Gerçek `time_parity_verified` ve `unit_parity_verified` NetCDF QA'dan gelir.
  - Uygun RoS saat sayısı (`ros_eligible_hour_count`) ile bağımsız ardışık epizot sayısı (`ros_episode_count`) ayrı raporlanır; tümü eksik seride `0` değil `INSUFFICIENT_INPUTS` (`None`) döndürülür.
- **Isınma ve Donma-Çözülme (`compute_warming_and_freeze_thaw_metrics`):**
  - Eksik zaman adımı (`dt != 1h`) sayaçları artırmadan önce sıfırlar; iki ayrı sıcak dönemi birleştirmez.
  - Tümü eksik seride `0` değil `INSUFFICIENT_INPUTS` (`None`) döndürülür.

## 4. Deterministik Kayıt Kimlikleri

- Kaynak meteorolojik gözlem kimliği (`build_deterministic_meteo_observation_id`): `dataset_id|dataset_revision|provider_request_id|native_grid_cell_id|variable_id|valid_time_utc|aggregation_interval` SHA-256 hash'i.
- Pilot analiz / bağlantı kimliği (`build_deterministic_pilot_analysis_id`): `record_type` + `pilot_id` + `analysis_id` dahil edilerek `six_pilot_corridor` çoklu pilot çakışmaları sıfırlanmıştır.
- Gerçek muhasebe: `4.320` saatlik pilot satırı · `4.320` benzersiz gözlem kimliği · `4.320` benzersiz pilot-analiz bağlantı kimliği · **`0` kimlik çakışması**.

## 5. Değişmez Statüler

`REVIEW_REQUIRED_WITH_LIMITATIONS` · `MODEL_NOT_TRAINED` · `NOT_MODEL_READY` · `NOT_CALIBRATED` · `forecast_active=false` · `official_avalanche_warning=false` · `operational_avalanche_forecast=false` · `actual_wind_loading_validated=false` · `dynamic_trigger_indicator_is_event_probability=false`.
