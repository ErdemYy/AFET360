# AFET360 — NOAA GFS 0.25° Byte-Range Eşzamanlılık ve Doğrulama Raporu (`pkg-02`)

**Modül:** `apps/api/afet360_api/wildfire/gfs_pilot.py`  
**Tarih:** 6 Aralık 2026

## 1. HTTP Range Güvenlik ve Doğruluk Kontrolleri (`validate_gfs_range_response`)
- **Tam Nesne Koruması:** Beklenmedik `HTTP 200` tam-GRIB2 yanıtı (`> 5 MiB`) transfer bütçesini korumak için anında reddedilir.
- **Bütünlük:** HTTP `206` durumu, `Content-Range` eşleşmesi, beklenen bayt uzunluğu (`end_byte - start_byte + 1`), `b"GRIB"` sihirli başlığı ve mesaj SHA-256'sı doğrulanır.
- **Zamansal Bütünlük:** `init_utc (00Z)`, `candidate_issue_time_utc (06Z)`, `lead_hours (12/30/54/78)`, `horizon_from_06z_issue_hours (6/24/48/72)`, `valid_time_utc` ve `APCP` birikim aralığı ayrı saklanır. S3 `Last-Modified` kesin yayın kanıtı olmadığından **`strict_as_of_eligible = False` (`strict_as_of = 0`)** korunur.

## 2. GDAL `/vsimem/` Eşdeğerlik ve 3 Günlük Pilot Sonucu
- **Çevrimdışı Eşdeğerlik:** `raw/gfs/gfs_20220622_00z_f024_t2m.grib2` üzerinde `MemoryFile` (`/vsimem/`) ile disk `rasterio.open` çıktıları **`%100` birebir aynı** (`mean = 22,1437 °C`, `sha = 660456cb3e13`).
- **3 Günlük Gerçek Pilot (`2021-07-07 .. 2021-07-09`, `4` işçi):** `75,69 s` (`25,23 s/gün`, `2,79×` hızlanma), `41,32 MiB` (`13,77 MiB/gün`, `0,546 MiB/s`), pik OS RSS **`110,74 MiB`**, `9/990` gün tamam, `0` geçici disk dosyası.
- **Üretim Ayarı:** `6` HTTP işçisi, `use_memory_file = True`, `20 GiB` paket üst sınırı, gün-bazlı atomik checkpoint.
