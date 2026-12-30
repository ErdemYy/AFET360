# AFET360 — MODEL-01R Ortak Artifact Kayıt Defteri (Shared Artifact Registry)

**Tarih:** 30 Aralık 2026  
**Dal / Worktree:** `antigravity/model01-national-shared-data` · `AFET360-Model-01` (PR #73)  
**İlke:** Ortak veriler ayrı afetler için mükerrer indirilmez ve mükerrer depolanmaz; tüm raster/NetCDF çıktıları `.local/` altında kalır (Git dışı, Graphify dışı, PostgreSQL `BYTEA` dışı).

---

## 1. Yeniden Kullanılan Mevcut Artifact Envanteri (`0 B` Tekrar İndirme)

| Artifact Grubu | Gerçek Sayı | Disk Hacmi | Doğrulama Durumu | Hizmet Ettiği Afetler |
| --- | ---: | ---: | --- | --- |
| **Mevcut Ham Copernicus DEM GLO-30 (`AFET360*`)** | **`63`** benzersiz pafta (`67` kopya; `4` duplicate `120,06 MiB` korundu, tekrar indirilmedi) | `1.685,39 MiB` tekil (`1.805,45 MiB` brüt) | **`63/63` SHA-256 & Raster QA PASS** | 8 afetin tamamı |
| **Mevcut Türetilmiş Arazi Rasterları** | **`139`** GeoTIFF/COG | `2.725,18 MiB` | Mevcut çalışma alanlarında korundu | Yangın, Sel, Heyelan, Çığ, Tsunami |
| **ERA5 Günlük Smoke Paketleri (`MET-3`)** | **`3 / 3`** NetCDF | `82.183 B` (`0,08 MiB`) | **`3/3` SHA-256 & 13-Kapılı QA PASS** | Meteoroloji, Kuraklık, Sel, Heyelan, Çığ, Yangın |
| **DROUGHT-2R Aylık ERA5-Land SPI V2 (`0,10°`)** | **`1`** ana NPZ + destek | `8,75 MiB`+ | SHA-256 `2a6ab492c8c35905...` **PASS** (günlük ERA5'ten izole) | Kuraklık (`DR-P1`), Çığ (`AV-3R`) |
| **MODEL-01C Aktif Temel Afet Artifact'ları** | **`16 / 16`** dosya | — | SHA-256 doğrulandı (`DR-P1`, `EQ-P1/P2`, `LS-P1`, `AV-P1`, `TS-P1/P2`) | Kuraklık, Deprem, Heyelan, Çığ, Tsunami |
| **Türkiye 81 İl Sınır Geometrisi (`geoBoundaries ADM1`)** | **`1`** GeoJSON (`81` il) | `780.043,46 km²` | `AFET360-Flood` salt okunur yeniden kullanım | 8 afetin tamamı |
| **Orman Yangını PR #69 & Drive Arşivi** | İzole (`0` müdahale) | `0 B` yeni VIIRS | `WF-DATASET-R3` kullanıcı Kaggle kanıtı kaydedildi (Drive bağımsız denetlenmedi) | Orman Yangını (`WF-P1`) |

---

## 2. MODEL-01R Kapsamında Eklenen Yeni Ortak Artifact'lar

| Artifact Grubu | Yerel Konum (`.local/` — Git Dışı) | Gerçek Sayı | Boyut | Bütünlük & Doğrulama |
| --- | --- | ---: | ---: | --- |
| **Ulusal Günlük ERA5 (`1991`)** | `AFET360-Meteorology-MET3/.local/research/meteorology/met3/` | **`2`** NetCDF (`era5_tr_tmax_1991`, `era5_tr_tmin_1991`) | `3.061.947 B` (`2,92 MiB`) | Streaming SHA-256 + 13-Kapılı QA + `Tmax>=Tmin` (`778.545/778.545` `0` ihlal) |
| **Yeni Ham Copernicus DEM GLO-30 (`DEM-BATCH-1..4`)** | `AFET360-Model-01/.local/research/shared_dem/raw_glo30/` | **`43`** GeoTIFF | `1.716.882.367 B` (`1,599 GiB`, +`65.536 B` smoke probe) | Streaming SHA-256 + CRS/Çözünürlük/Extent/NoData/Yükselti QA `43/43 PASS` |
| **DEM Edinim Kalıcı Defteri** | `AFET360-Model-01/.local/research/shared_dem/dem_acquisition_ledger.json` | **`1`** JSON | `< 100 KiB` | `1,5990 GiB <= 1,6000 GiB`, `0 B` retry |
| **Ortak 6-Bantlı 30 m Arazi Yığınları** | `AFET360-Model-01/.local/research/shared_dem/derived_terrain/` | **`106`** GeoTIFF (`AFET360_TERRAIN_GLO30_*_6BAND.tif`) | `9.197.782.662 B` (`8.771,69 MiB` / `8,57 GiB`) | Streaming SHA-256 + `358/424` halo + `0` kenar NoData |
| **Ortak Arazi Kayıt Defteri** | `AFET360-Model-01/.local/research/shared_dem/shared_terrain_registry.json` | **`1`** JSON | `< 1 MiB` | `8` afet tüketicisi kayıtlı, bilimsel sınır bayrakları kilitli |
