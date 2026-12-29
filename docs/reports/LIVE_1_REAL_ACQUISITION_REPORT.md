# AFET360 — LIVE-1 Kontrollü Gerçek Canlı Veri Edinimi Raporu

**Tarih:** 29 Aralık 2026 (`2026-12-29T09:45:28Z` – `2026-12-29T09:46:06Z`)  
**Çalıştırıcı:** `scripts/live1_controlled_pilot.py --enable-scheduler --explicit-operator-approval`  
**Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (Pilot sonrası zamanlayıcı güvenli şekilde durduruldu; kesintisiz çalışma yok)

---

## 1. Kaynak Bazlı Gerçek Çağrı ve Edinim Sonuçları (2 Geçiş: İlk Edinim + Restart Sonrası İdempotency)

| Kaynak ID | Geçiş | Başarılı Çağrı | Başarısız Çağrı | HTTP | Wire Transfer (B) | Okunan | Eklenen | Revizyon | Mükerrer Atlanan | Karantina | Sonuç |
| --- | :---: | ---: | ---: | :---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `eq_usgs_comcat` | 1 | 1 | 0 | 200 | 1.166 | 6 | 6 | 0 | 0 | 0 | `SUCCESS` |
| `eq_usgs_comcat` | 2 | 1 | 0 | 200 | 756 | 2 | 0 | 0 | 2 | 0 | `DUPLICATE_ONLY` |
| `met_open_meteo_forecast` | 1 | 5 | 0 | 200 | 3.640 | 240 | 240 | 0 | 0 | 0 | `SUCCESS` |
| `met_open_meteo_forecast` | 2 | 5 | 0 | 200 | 3.644 | 240 | 0 | 0 | 240 | 0 | `DUPLICATE_ONLY` |
| `ts_ioc_slsmf_stations` | 1 | 3 | 0 | 200 | 2.487.706 | 1.486 | 1.485 | 0 | 1 | 0 | `SUCCESS` |
| `ts_ioc_slsmf_stations` | 2 | 3 | 0 | 200 | 2.470.009 | 1.227 | 0 | 0 | 1.227 | 0 | `DUPLICATE_ONLY` |
| **Toplam** | **1+2** | **18** | **0** | **200** | **4.966.921** | **3.201** | **1.731** | **0** | **1.470** | **0** | **18/18 BAŞARILI** |

## 2. Gerçek Kalıcı Veri İçeriği

- **USGS ComCat (`eq_usgs_comcat`):** Türkiye ve yakın çevresi (`34,5°–43,0°N`, `24,5°–45,5°E`, `M >= 2,0`) gerçek **6** deprem olayı (`2026-12-27T21:06:45Z` – `2026-12-28T11:26:32Z`). Deprem tahmini değil, gerçek olay tespiti (`LIVE_EVENT_DETECTION`).
- **Open-Meteo (`met_open_meteo_forecast`):** Sınırlı 5 pilot araştırma noktası (`TR_ANKARA_PILOT`, `TR_ISTANBUL_PILOT`, `TR_IZMIR_PILOT`, `TR_MUGLA_PILOT`, `TR_ERZURUM_PILOT`) × 48 saat = **240** sağlayıcı tahmin satırı (`temperature_2m`, `relative_humidity_2m`, `wind_speed_10m`, `wind_direction_10m`, `precipitation`). Kapsam `LIMITED_PILOT_5_POINTS_NOT_NATIONAL_GRID`, `strict_as_of_eligible = false`, `provider_forecast_not_afet360_model = true`.
- **IOC UNESCO SLSMF (`ts_ioc_slsmf_stations`):**
  - İstasyon kataloğu (`record_type = STATION_CATALOG`): **60** Doğu Akdeniz/Ege/Marmara/Karadeniz istasyonu (`observation_time_utc = NULL`).
  - İzinli gerçek ölçüm uç noktası (`service.php?query=data&code=...`): **1.425** gerçek deniz seviyesi ölçüm satırı (`record_type = OBSERVATION`, `2026-12-29T03:45:30Z` – `2026-12-29T09:42:00Z`), `has_real_measurements = true`, `data_coverage_status = MEASUREMENT_SERIES_VERIFIED`.

## 3. Kaynak Tüketimi ve Bütçe Kapıları

| Metrik | Ölçülen Gerçek Değer | Üst/Alt Sınır | Sonuç |
| --- | :---: | :---: | :---: |
| Toplam dış transfer | `4.966.921 B` (`4,7368 MiB`) | `<= 100 MiB` | **PASS** |
| Başarısız / retry transfer | `0 B` | — | **PASS** |
| Çalışma süresi | `43,73 sn` | `<= 7.200 sn` (2 sa) | **PASS** |
| Boş disk | `70,87 GiB` | `>= 5,0 GiB` | **PASS** |
| İşlemci & iş parçacığı | CPU-only, `<= 2` thread | `<= 2` thread | **PASS** |
| Python süreç belleği (doğrulanan Win64 ölçümü) | `12,62 MiB` (baz) / `<= 2 GiB` | `<= 2.048 MiB` | **PASS** |
| Zamanlayıcı kapanışı | Durduruldu (`scheduler_stopped_cleanly=true`) | Kesintisiz çalışma yok | **PASS** |

## 4. Diğer Kaynakların Adaptör Hazırlığı (30 Kaynak Sicili)

30 kaynaklık sicil korundu (`apps/api/afet360_api/live/adapters.py`). NOAA GFS/GEFS, ECMWF Open Data, MODIS STAC için `ADAPTER_CONTRACT_READY` (büyük arşiv indirimi kapalı); GloFAS, GPM IMERG ve NASA FIRMS için `AUTH_GATED_FAIL_CLOSED` (NASA FIRMS `MAP_KEY` ayrı kullanıcı onayı gerektirir; Wildfire Kaggle/Drive hattı tamamen izole).
