# AFET360 — MET-8 NWP Kaynak Araştırması ve ECMWF/NOAA/Open-Meteo Fizibilite Raporu

**Tarih:** 2026-12-16 | **Motor:** `nwp_ensemble.py` (`met8.nwp_ensemble.v1`)

## 1. Gerçek Zamanlı TLS & HTTP HEAD Doğrulama Sonuçları (`verify=True`)
- **`https://data.ecmwf.int/forecasts/`:** `HTTP 200` (TLS doğrulaması kapatılmadan erişildi).
- **`https://ecmwf-forecasts.s3.eu-central-1.amazonaws.com/`:** `HTTP 200` (`AmazonS3`); `20261215/00z/ifs/0p25/oper/...-24h-oper-fc.index` (`HTTP 200`, `41.544 B`, `Last-Modified: 15 Dec 2026 07:34:07 GMT`) ve `aifs-single/0p25/oper/...` (`HTTP 200`, `29.541 B`, `05:23:59 GMT`) doğrulandı.
- **`https://noaa-gfs-bdp-pds.s3.amazonaws.com/` & `https://noaa-gefs-pds.s3.amazonaws.com/`:** `HTTP 200` (`AmazonS3`), `.idx` + `HTTP 206 Partial Content` byte-range doğrulandı.
- **`single-runs-api.open-meteo.com` & `previous-runs-api.open-meteo.com`:** TLS doğrulamalı erişilebilir (`HTTP 400` parametresiz bare HEAD).

## 2. Güncel Model ve Çözünürlük Ayrımı
- **ECMWF IFS / ENS Open Data (20 Ekim 2026 güncellemesi):** Resmî ECMWF belgeleriyle doğrulandığı üzere 20 Ekim 2026'dan itibaren çekirdek IFS deterministik ve ENS akışlarına `0,10°` (~9 km, `-sfc` / `-pl` ayrık dosyalar) dağıtım ızgarası eklenmiştir; doğal model ızgarası (`TCo1279`) ile yayımlanan düzenli enlem/boylam ızgarası ayrı tutulur. **AIFS ve AIFS ENS** `0,25°` çözünürlükte kalır.
- **NOAA GFS (`0,25°`, `1440×721`) & GEFS (`0,25° pgrb2s` / `0,50° pgrb2a`, 1 kontrol `gec00` + 30 pertürbe `gep01..30` = 31 üye):** Public Domain, AWS NODD arşivi.
- **Open-Meteo 5 Ürün Ayrımı:** `Historical Weather` (reanaliz), `Historical Forecast` (`best_match` birleştirilmiş seri), `Single Runs` (tek başlatma zamanı, yayın zamanı kanıtı değil!), `Previous Runs` (sabit lead-time) ve canlı `Forecast` kesin ayrılır; aynı upstream NOAA/ECMWF modeli çift sayılmaz.
- **Mevcut Wildfire WF-4A GFS Arşivi:** `990/990` gün, Muğla AOI (`96` hücre), `f012/f030/f054/f078`, `strict_as_of_eligible = 0` sınırı korunur; Türkiye geneli GFS kapsama alanı olarak sunulmaz.
