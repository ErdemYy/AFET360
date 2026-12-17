# AFET360 — MET-9 Tarihsel Tahmin Doğrulama Veri Edinimi Raporu

**Tarih:** 16 Aralık 2026  
**Kapsam:** `HISTORICAL_ARCHIVE_VERIFICATION` (`strict_as_of_eligible = false`)  
**Yöntem Sürümü:** `met9.verification_engine.v1`

## 1. Bütçe ve Smoke Kapısı Muhasebesi

- **Yeni Toplam Dış Aktarım Üst Sınırı:** `2.147.483.648 B` (`2,00 GiB`) — MET-3 ERA5 defterinden (`75.273.766 B / 1,25 GiB`) tamamen ayrıdır.
- **Faz A Smoke Kapısı (`≤ 50 MiB`):** 2 GFS günü (`2023-07-15`, `2024-01-15`) + 1 tam 31 üyeli GEFS günü (`2024-01-15`) → **`28.838.932 B` (`27,50 MiB ≤ 50 MiB`) — GEÇTİ**.
- **Faz B Toplam Gerçek Aktarım (440/440 GRIB2 mesajı + `.idx` metadata):**
  - **Toplam Aktarım:** **`222.195.380 B` (`211,90 MiB`)** — 2 GiB bütçesinin %10,3'ü.
  - **GFS `0.25°` (`192` mesaj — 16 gün × 4 vade × 3 değişken):** `164.847.397 B` (`157,21 MiB`)
  - **GEFS `0.50°` (`248` mesaj — 8 gün × 31 üye × f024 TMP 2m):** `53.435.267 B` (`50,96 MiB`)
  - **`.idx` Metadata Dosyaları:** `3.912.716 B` (`3,73 MiB`)
  - **Başarısız/Yeniden Deneme Baytı:** `0 B`
- **Süre ve Kaynak:** `887,72 sn`, CPU-only, `OMP/OPENBLAS/MKL_NUM_THREADS=2`, TLS `verify=True`, `HTTP 206` + `Content-Range` + tam bayt uzunluğu + `b'GRIB'` imza doğrulaması.

## 2. Ön-Seçimli Mevsimsel Katmanlı Örneklem

Tahmin hataları görülmeden önce deterministik olarak her mevsimden eşit tarihler seçilmiştir:
- **GFS (`noaa-gfs-bdp-pds`, 00Z, `f012/f024/f048/f072`, `TMP 2m`, `UGRD 10m`, `VGRD 10m`):** 2023 ve 2024 yıllarında 15 Ocak, 15 Şubat, 15 Nisan, 15 Mayıs, 15 Temmuz, 15 Ağustos, 15 Ekim, 15 Kasım (**16 başlatma günü**, 192 mesaj).
- **GEFS (`noaa-gefs-pds`, 00Z, `pgrb2ap5`, `f024`, `TMP 2m`, tam 31/31 üye `gec00` + `gep01..gep30`):** 2023 ve 2024 yıllarında 15 Ocak, 15 Nisan, 15 Temmuz, 15 Ekim (**8 başlatma günü**, 248 mesaj).
- **Kaldığı Yerden Devam (Resume) Defteri:** `.local/research/meteorology/met9/met9_verification_manifest.json` (Git-dışı, SHA-256 doğrulamalı).
