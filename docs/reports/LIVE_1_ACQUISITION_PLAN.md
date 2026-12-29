# AFET360 — LIVE-1 Kontrollü Canlı Veri Edinim Planı (ONAY BEKLER — NOT_STARTED)

**Tarih:** 29 Aralık 2026  
**Durum:** **`PLANNED_NOT_STARTED`** (Kullanıcı açık onayı olmadan sürekli canlı veri edinimi veya zamanlayıcı başlatılmaz; `live_scheduler_active=false` korunur).

---

## 1. Kaynak Bazlı Önerilen Edinim Aralıkları ve Bütçeler (`apps/api/afet360_api/live/scheduler.py`)

| Kaynak ID | Afet | Önerilen Aralık | Beklenen Gecikme | Rate-Limit | Devre Kesici | Ön Koşul |
| --- | --- | :---: | :---: | :---: | :---: | --- |
| `eq_usgs_comcat` | Deprem / Tsunami | 10 dk | 15 dk | 30 rpm | 3 hata → 30 dk bekleme | Açık (LIVE-0 doğrulandı) |
| `met_open_meteo_forecast` | Meteoroloji / Çığ / Heyelan / Yangın Havası | 60–180 dk | 30–60 dk | 15–20 rpm | 3 hata → 30 dk bekleme | Ticari olmayan araştırma |
| `ts_ioc_slsmf_stations` | Tsunami | 15 dk | 10 dk | 10 rpm | 3 hata → 30 dk bekleme | Açık (LIVE-0 doğrulandı) |
| `met_noaa_gfs` / `met_noaa_gefs` | Meteoroloji / Sel | 360 dk (6 sa) | 210–240 dk | 15–20 rpm | 3 hata → 30 dk bekleme | GRIB2 range-subsetting |
| `met_ecmwf_open_data` | Meteoroloji / Sel | 360 dk (6 sa) | 420 dk | 10 rpm | 3 hata → 30 dk bekleme | CC-BY-4.0 atıf |
| `dr_modis_mpc_vegetation` / `av_snow_cover_modis_s2` | Kuraklık / Çığ | 1–8 gün | 12–72 sa | 15 rpm | 3 hata → 30 dk bekleme | Yalnız STAC metadata (0 BYTEA) |
| `wf_nasa_firms_viirs_nrt` | Orman Yangını | 30 dk | 180 dk | 10 rpm | 3 hata → 30 dk bekleme | Kullanıcı `MAP_KEY` onayı + Kaggle izolasyonu |
| `eq_afad_catalog`, `met_mgm_official`, `fl_dsi_hydrometry` | Kurumsal | — | — | — | Fail-closed | Resmî lisans/kurum izni olmadan **KAPALI** |

## 2. LIVE-1 Güvenlik ve Kurtarma Kapıları

1. **Tekil Çalışma Lease:** `SingleRunLease` ile çakışan zamanlayıcı yürütümü engellenir.
2. **Restart Sonrası Resume:** `.local/live0/live0_checkpoint.json` (ETag, Last-Modified, watermark, seen_keys) üzerinden kaldığı yerden idempotent devam.
3. **Disk Kapasite Kapısı:** Boş disk `< 5 GiB` olduğunda yeni edinim fail-closed durdurulur.
4. **Bilimsel Sınırlar:** LIVE-1 yalnız veri edinimi ve tazelik izleme fazıdır; model eğitimi, kalibrasyon ve resmî uyarı aktivasyonu LIVE-1 kapsamı dışındadır (`official_warning=false`, `forecast_active=false`).
