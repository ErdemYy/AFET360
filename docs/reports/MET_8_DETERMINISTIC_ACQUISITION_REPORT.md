# AFET360 — MET-8 Deterministik NWP (NOAA GFS 0,25°) Smoke Pilot Raporu

**Tarih:** 2026-12-16 | **Koşu:** `noaa_gfs_20261215_00z` (`2026-12-15 00:00 UTC`) | **Toplam GFS Transfer:** `12.673.281 B` (`12,09 MiB`, `.idx` dahil)

## 1. Edinilen ve GDAL 3.12.2 / rasterio 1.5.2 ile Decode Edilen 16 GRIB2 Mesajı
Tüm mesajlar `HTTP 206 Partial Content` + `Content-Range` doğrulaması, akan SHA-256 ve atomik yazma ile indirilmiş; Türkiye BBOX (`25.6–44.8E, 35.8–42.1N`) üzerinde **1.925 doğal GFS `0,25°` hücresi** (ERA5'in `1.467` kara-maskeli hücresinden kesin ayrık!) çözümlenmiştir:

| Lead | Valid Time (UTC) | `T2m` Min / Ort / Maks (°C) | `APCP` Aralık & Ort / Maks (mm) | S3 `Last-Modified` (GMT) |
|---|---|---|---|---|
| **f012** | `2026-12-15 12:00Z` | `-7,45 / 5,32 / 16,76` | `6–12h acc`: `0,90 / 49,38` | `15 Dec 2026 03:36:54` |
| **f024** | `2026-12-16 00:00Z` | `-13,33 / 2,04 / 15,42` | `18–24h acc`: `0,84 / 28,31` | `15 Dec 2026 03:38:51` |
| **f048** | `2026-12-17 00:00Z` | `-13,85 / -0,03 / 15,51` | `42–48h acc`: `0,34 / 13,50` | `15 Dec 2026 03:49:15` |
| **f072** | `2026-12-18 00:00Z` | `-23,03 / -0,34 / 16,34` | `66–72h acc`: `0,13 / 10,25` | `15 Dec 2026 03:52:39` |

*Not:* `UGRD 10m` ve `VGRD 10m` de 4 lead'de eksiksiz decode edilmiştir. `APCP` GFS 6-saatlik kova (bucket) birikimidir (`6–12h`, `18–24h`, `42–48h`, `66–72h`); farklı koşular arasında fark alınmaz.
