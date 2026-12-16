# AFET360 — MET-8 Veri Kalitesi ve Bilimsel Doğrulama Raporu

**Tarih:** 2026-12-16

- **Gerçek Sağlayıcı Smoke Pilotu (`14.622.885 B` = `13,95 MiB / 50 MiB`, `%27,9`, `47,44 s`, `OS Peak RSS = 161,13 MiB`, `traced peak = 17,86 MiB`):**
  - NOAA GFS `0,25°`: `16/16` GRIB2 mesajı `HTTP 206` + `Content-Range` + SHA-256 ile indirildi ve GDAL `3.12.2` ile Türkiye BBOX (`1.925` hücre) üzerinde decode edildi (`12.673.281 B`).
  - NOAA GEFS `0,50°`: `8/31` üye (`gec00` + `gep01..07`) indirildi ve Türkiye BBOX (`494` hücre) üzerinde decode edildi (`1.949.604 B`).
  - ECMWF AWS S3 mirror (`verify=True`): `2/2` `.index` `HTTP 200` doğrulandı (`0 B` payload).
  - Tüm ham GRIB2 dosyaları `.local/research/meteorology/met8/` (Git dışı) altında saklanır.
- **Sentetik Analitik & Sözleşme Testleri (`tests/meteorology/test_met8_nwp_ensemble.py`):**
  - 24 kavram, 8 kaynak, 5 grid, 15 hazırlık boyutu, `init+lead==valid`, S3 `Last-Modified` fail-closed, cutoff sonrası sızıntı engeli, `.idx` ayrıştırma, 50 MiB bütçe aşımı, çapraz-koşu/kova-sıfırlama yağış reddi, `8/31` partial subset, eksik üye sıfırla doldurmama, yağış eşiğinde süre zorunluluğu ve 16 salt okunur API.
- **Graphify:** `NOT_RUN`. **Frontend (`apps/web/`):** `0` değişiklik.
