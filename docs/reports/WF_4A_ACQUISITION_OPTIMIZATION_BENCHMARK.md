# AFET360 — WF-4A Edinim Optimizasyonu Gerçek Benchmark Raporu

**Tarih:** 6 Aralık 2026  
**Kural:** Aşağıdaki tüm değerler gerçek kontrollü pilot çalıştırmalarından **[ÖLÇÜLMÜŞ]** değerlerdir.

| Kaynak | Metrik | Eski Seri Baseline [ÖLÇÜLMÜŞ] | Yeni Optimize Pilot [ÖLÇÜLMÜŞ] | İyileşme |
| --- | --- | ---: | ---: | --- |
| **Open-Meteo ERA5** | Kalan 3 batch + 8 yıl doğrulama | `37/40` (`HTTP 429` durmuş) | **`40/40` (%100)** (`130,9 s`, `0` eksik) | Tamamlandı |
| **CDS ERA5-Land** | `2018-09` kurtarma (`g4`+`g5`, 2 işçi) | `~1.007,7 s/ay` (`16,8 dk/ay`, 5 seri grup = `~201,5 s/grup`) | **`382,89 s` (`6,38 dk`, 2 paralel grup; `1,16 MiB`)** | 3 işçiyle 5 grup ≈ `~6–7 dk/ay` (**`~2,5×`**) |
| **CDS ERA5-Land** | Pik OS Process RSS | `129,19 MiB` | **`71,09 MiB`** | `500 MiB` hedefinin çok altında |
| **NOAA GFS 0.25°** | Süre / gün (`2021-07-07..09`, 4 işçi) | `70,30 s/gün` | **`25,23 s/gün`** | **`2,79×` daha hızlı** |
| **NOAA GFS 0.25°** | Etkin Throughput | `0,195 MiB/s` | **`0,546 MiB/s`** | **`2,80×` hız artışı** |
| **NOAA GFS 0.25°** | Transfer / gün | `13,74 MiB/gün` | **`13,77 MiB/gün`** | Değişmedi (byte-range korundu) |
| **NOAA GFS 0.25°** | Geçici Disk I/O | `20` dosya yaz/sil / gün | **`0` dosya** (GDAL `/vsimem/` `MemoryFile`) | `%100` disk I/O tasarrufu |
| **NOAA GFS 0.25°** | Çevrimdışı Decoder Eşdeğerliği | Disk `rasterio.open` | **`MemoryFile` — `%100 EXACT`** (`mean=22,1437 °C`) | Birebir bilimsel eşitlik |
| **NOAA GFS 0.25°** | Pik OS Process RSS | `< 180 MiB` | **`110,74 MiB`** | `500 MiB` hedefinin çok altında |
| **NASA AppEEARS NDVI** | Kimlik Doğrulama Probu | Yalnız ürün kataloğu (`HTTP 200`) | EDL JWT ile `/api/task` **`HTTP 403`** | Ayrı AppEEARS login gerekli (`BLOCKED`) |
