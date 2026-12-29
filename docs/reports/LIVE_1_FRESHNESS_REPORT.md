# AFET360 — LIVE-1 Veri Tazeliği QA Raporu

**Tarih:** 29 Aralık 2026  
**Modül:** `apps/api/afet360_api/live/freshness.py`  
**Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`**

---

## 1. Kaynak Bazlı Gerçek Tazelik Eşikleri (Tek Ortak Eşik Kaldırıldı)

| Kaynak / Sınıf | `freshness_class` | HTTP Erişilebilirlik Eşiği | Gözlem Tazelik (`FRESH`) | Bayatlama (`STALE -> EXPIRED`) |
| --- | --- | :---: | :---: | :---: |
| `eq_usgs_comcat`, `ts_usgs_seismic_triggers` | `SEISMIC_EVENT_FEED` | 30 dk | 6 saat | 48 saat |
| `ts_ioc_slsmf_stations` | `SEA_LEVEL_TIDE_GAUGE` | 45 dk | 30 dk (yalnız gerçek ölçüm) | 3 saat |
| `met_open_meteo_forecast` | `HOURLY_PROVIDER_FORECAST` | 90 dk | 2 saat | 6 saat |
| `met_noaa_gfs`, `met_noaa_gefs`, `met_ecmwf_open_data` | `SYNOPTIC_NWP_CYCLE` | 8 saat | 10 saat | 24 saat |
| `dr_modis_mpc_vegetation` | `MULTIDAY_SATELLITE_COMPOSITE` | 8 gün | 16 gün | 32 gün |
| `dr_era5_land_monthly`, `dr_seasonal_c3s` | `MONTHLY_CLIMATE_PRODUCT` | 35 gün | 45 gün | 90 gün |
| `ls_static_terrain_glo30` | `STATIC_REFERENCE` | — | `STATIC_REFERENCE` | — |

## 2. Ayrıştırılan 8 Zaman Alanı ve 3 Durum Ekseni

Her `/api/v1/live/freshness` ve `/api/v1/live/sources/health` isteğinde güncel UTC (`datetime.now(UTC)`) üzerinden dinamik olarak yeniden hesaplanan alanlar:
1. `last_successful_http_retrieval_utc`
2. `last_accepted_observation_utc`
3. `last_provider_publication_utc`
4. `last_data_revision_utc`
5. `current_observation_age_seconds`
6. `forecast_valid_time_utc`
7. `provider_latency_seconds`
8. `scheduler_heartbeat_utc`

Üç bağımsız durum ekseni:
- **Kaynak erişilebilirliği:** `source_availability_status` (`AVAILABLE | DEGRADED | UNAVAILABLE | BLOCKED_FAIL_CLOSED | NEVER_POLLED`)
- **Bilimsel veri tazeliği:** `data_freshness_status` (`FRESH | STALE | EXPIRED | NOT_AVAILABLE | NEVER_ACQUIRED | STATIC_REFERENCE`)
- **Veri kapsamı:** `data_coverage_status` (`TURKIYE_SURROUNDING_BBOX_M2P0_PLUS | LIMITED_PILOT_5_POINTS_NOT_NATIONAL_GRID | MEASUREMENT_SERIES_VERIFIED | CATALOG_ONLY_NO_MEASUREMENTS | NOT_ACQUIRED | BLOCKED_FAIL_CLOSED`)

## 3. HTTP 304, Duplicate-Only ve IOC Katalog Koruma Kanıtı

- İzole PostgreSQL QA testinde `HTTP 304 Not Modified` yanıtı sonrası `last_successful_http_retrieval_utc` ilerlerken `last_accepted_observation_utc` önceki gerçek gözlem zamanında sabit kalmıştır (**PASS**).
- Gerçek pilotta `eq_usgs_comcat` 2. geçişte `DUPLICATE_ONLY` döndüğünde `last_accepted_observation_utc` (`2026-12-28T11:26:32.865Z`) bozulmadan korunmuş, `last_successful_http_retrieval_utc` (`2026-12-29T09:45:52.392Z`) ayrı güncellenmiştir.
- `ts_ioc_slsmf_stations` katalog yenilemesi (`STATION_CATALOG`) gerçek deniz seviyesi ölçümü yokken `data_freshness_status = NOT_AVAILABLE` olarak kalır; yalnızca izinli ölçüm uç noktasından gerçek `OBSERVATION` verisi alındığında ölçüm tazeliği etkinleşir.
