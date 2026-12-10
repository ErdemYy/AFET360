# AFET360 — Güncel Bilimsel Veri Envanteri (`WF-4A-PARALLEL-ACQUISITION-AUDIT`)

**Denetim Tarihi:** 6 Aralık 2026  
**Kapsam:** `.local/research/wildfire/` (`576,87 MiB`) ve `.local/terrain/` (`351,23 MiB`)  
**İlke:** İndirilen (downloaded) ve bilimsel olarak doğrulanan (validated) kayıt sayıları ayrı tutulur; tahmini değerler ölçülmüş değerlerle karıştırılmaz. VIIRS için Google Colab global ledger'ına erişilmediğinden kesin global sayı uydurulmamıştır.

---

## 1. Özet Karşılaştırma Tablosu (9 Kaynak)

| # | Veri Kaynağı | Beklenen Birim | İndirilen | Bilimsel Doğrulanan | Eksik | Bozuk / Mükerrer | Ham Disk | İşlenmiş Disk | Kalan Transfer (Tahmin) | `as_of_eligible` |
| --- | --- | --- | --- | --- | --- | --- | ---: | ---: | ---: | --- |
| 1 | **FIRMS VIIRS Standard** | 1.360 pencere | 1.360 | 1.360 (`14.691` bbox / `10.412` AOI) | 0 | 0 / 0 | 0,91 MiB | 0,83 MiB | **0 GiB** | `false` |
| 2 | **Copernicus EFFIS** | 156 poligon | 156 | 156 | 0 | 0 / 0 | 0,92 MiB (yanıt) | 0,001 MiB | **0 GiB** | `false` |
| 3 | **Open-Meteo ERA5 (0,25°)** | 40 batch | **40** | **40 (`3.296.016` satır, %100)** | **0** | 0 / 0 | 42,9 MiB | 132,5 MiB | **0 GiB (TAMAMLANDI)** | `false` |
| 4 | **CDS ERA5-Land (0,1°)** | 96 ay *(birincil 60 + 3 warm-up)* | **73 tam ay** | **73 tam ay (`60/60` 2021–2025 + `3/3` 2020 Q4 + `10` tarihsel)** | 23 isteğe bağlı (`2018-10..2020-09`) | 0 / 0 | **337,92 MiB** | 0,003 MiB (özet) | **0 GiB (Birincil + Warm-up TAMAMLANDI)** | `false` |
| 5 | **NOAA GFS 0.25° (G1)** | 990 gün | **990 gün** | **990 gün (`990/990` SHA-256 TAM)** | **0** | 0 / 0 | 0 B (kalıcı; `/vsimem/`) | **6,301 MiB** | **0 GiB (TAMAMLANDI)** | `false` (`strict_as_of=0`) |
| 6 | **NASA VNP13A1 v002 NDVI** | 232 benzersiz kompozit (2021–2025) | **232 kompozit** | **232 kompozit (`232/232` SHA-256 TAM, `0,0` parity)** | **0** | 0 / 0 | 0 B (kalıcı) | **1,035 MiB** | **0 GiB (TAMAMLANDI — `99,5 MiB` AppEEARS)** | `false` |
| 7 | **ESA WorldCover 2021** | 1.042 hücre | 1 pafta (`N36E027`) | 1.042 hücre + maske | 0 | 0 / 0 | 93,39 MiB | 7,99 MiB | **0 GiB** | `false` (statik 2021) |
| 8 | **Copernicus DEM GLO-30** | 1.042 hücre | 6 pafta | 4 COG + 1.042 hücre | 0 | 0 / 0 | 166,99 MiB | 180,80 MiB (+`3,42` tiles) | **0 GiB** | Statik (2011–2015 DSM) |
| 9 | **VIIRS Coverage (L2)** | 8.193 çift (G1+Şub) | Yerel: 14 blok + 3 pilot · Colab: *USER_MANAGED* | Yerel: 14 blok + 3 pilot | *Colab'da sürüyor* | Yerel: 0 / 0 | Yerel: `0 B` temp (+`~187 MiB` pilot) | Yerel: `0,15 MiB` | *Colab yönetimli* (`pkg-04..31`) | `false` (label coverage) |

---

## 2. Kaynak Bazında Ayrıntılı Bilimsel Envanter Kartları

### 2.1 NASA FIRMS Standard Thermal Detections
- **Bilimsel Amaç:** Muğla AOI üzerinde pozitif uydu termal anomali tespit arşivi (fiziksel tutuşma veya tekil yangın olayı değildir).
- **Sağlayıcı & Ürün:** NASA FIRMS Area API · `VIIRS_SNPP_SP`, `VIIRS_NOAA20_SP`, `VIIRS_NOAA21_SP`.
- **Zamansal & Mekânsal Kapsam:** `2018-01-01 .. 2025-12-31` · Muğla AOI v1 (`229` primary / `813` sensitivity hücre) ve bbox.
- **Kayıt Durumu:** Beklenen `1.360` pencere · İndirilen `1.360` · Doğrulanan `1.360` (`14.691` bbox tespit, `10.412` AOI içi, `651` AOI günü, `135/229` primary, `319/813` sensitivity) · Eksik `0` · Bozuk `0` · Mükerrer `0`.
- **Checkpoint:** `.local/research/wildfire/raw/firms/firms_checkpoint.json` (`2026-11-26T09:59:24Z`).
- **Lisans & Sınırlamalar:** NASA EOSDIS Açık Veri. Boş tespit = negatif etiket değildir (`ObservationCoverage` ayrıdır); 2021 yılı AOI tespitlerinin ~%70,8'ini oluşturur (yıllar arası dengesizlik). `as_of_eligible = false`.

### 2.2 Copernicus EFFIS Burned Areas
- **Bilimsel Amaç:** Bağımsız yanmış alan poligonu çapraz doğrulaması (hedef değişken değildir).
- **Sağlayıcı & Ürün:** Copernicus EFFIS WFS · `ms:modis.ba.poly`.
- **Zamansal & Mekânsal Kapsam:** Muğla AOI kesişen arşiv kayıtları (`156` poligon).
- **Kayıt Durumu:** Beklenen `156` · İndirilen `156` · Doğrulanan `156` · Eksik/Bozuk/Mükerrer `0`.
- **Checkpoint / Çıktı:** `.local/research/wildfire/processed/coverage/effis_burned_areas_pilot.json`.
- **Lisans & Sınırlamalar:** `CC BY 4.0`. Yalnızca bağımsız çapraz kontrol amaçlıdır; `as_of_eligible = false`.

### 2.3 Open-Meteo Historical Weather (ERA5 0,25°)
- **Bilimsel Amaç:** 2018–2025 tam dönem 0,25° (~28 km) retrospektif atmosferik reanaliz tabanı (11 değişken, FWI girdileri dahil).
- **Sağlayıcı & Ürün:** Open-Meteo Archive API (`archive-api.open-meteo.com/v1/archive`, upstream ECMWF ERA5 0,25°).
- **Zamansal & Mekânsal Kapsam:** `2018-01-01 .. 2025-12-31` saatlik UTC · `47` benzersiz native 0,25° Muğla noktası (en fazla 9 primary / 30 sensitivity hücre aynı pikseli paylaşır).
- **Kayıt Durumu:** Beklenen `40` batch (8 yıl × 5 batch) · İndirilen `37` · Doğrulanan `37` (`2018–2024` 7 tam yıl + `2025` `2/5` batch = `3.059.496` saatlik satır / `33.654.456` skaler, `%100` tamlık) · **Eksik `3` batch** (`2025:batch2`, `batch3`, `batch4`) · Bozuk `0` · Mükerrer `0`.
- **Checkpoint:** `.local/research/wildfire/raw/era5/era5_checkpoint.json` (`2026-11-28T14:26:13Z`; son hata `2025:batch2: HTTP 429`).
- **Lisans & Sınırlamalar:** `CC BY 4.0` (ticari olmayan ücretsiz kota). Reanalizdir (`as_of_eligible = false`); CDS ERA5-Land ile karıştırılmaz.

### 2.4 Copernicus CDS ERA5-Land (0,1°)
- **Bilimsel Amaç:** Yüksek çözünürlüklü (`0,1°` ~9 km) kara yüzeyi meteoroloji ve toprak nemi (`swvl1`, `swvl2`, `stl1`) reanalizi.
- **Sağlayıcı & Ürün:** ECMWF / Copernicus CDS API v2 · `reanalysis-era5-land` (NetCDF-4/HDF5, 9 değişken, 5 grup/ay).
- **Zamansal & Mekânsal Kapsam:** `2018-01 .. 2025-12` (`96` ay, saatlik UTC) · `area_nwse = [37.8, 27.0, 36.1, 29.9]` (`18×30 = 540` nokta: `332` geçerli kara + `208` deniz NaN).
- **Kayıt Durumu:** Beklenen `96` ay · İndirilen `10` tam + `1` kısmi (`2018-09`: `g1`, `g2`, `g3` = `3,19 MiB` diskte) · Doğrulanan **`10` tam ay** (`2018-01..08`, `2020-02`, `2021-07`; `46,90 MiB`, ortalama `4,69 MiB/ay`, `00:00→01:00 UTC` `ssrd`/`tp` sıfırlama doğrulamalı) · **Eksik `86` ay** (`2018-09` kalan 2 grup + `85` tam ay; bunların **`59` ayı** birincil 2021–2025 dönemindedir) · Bozuk `0` · Mükerrer `0`.
- **Checkpoint:** `.local/research/wildfire/raw/cds/era5_land_monthly/cds_era5_land_monthly_checkpoint.json` *(Not: `cds_era5_land_monthly_summary.json` eskidir, yalnızca `1` ay gösterir).*
- **Lisans & Sınırlamalar:** Copernicus Products Licence (`CC BY 4.0` uyumlu). Reanalizdir (`as_of_eligible = false`).

### 2.5 NOAA GFS 0.25° Archived Forecasts (Seçenek G1)
- **Bilimsel Amaç:** Retrospektif NWP hava tahmini girdileri (`00Z` koşusu, `f012/f030/f054/f078` → `06Z` aday issue time'a göre 24/48/72s ufuk hizalaması; 5 değişken: `TMP`, `RH`, `UGRD`, `VGRD`, `APCP`).
- **Sağlayıcı & Ürün:** NOAA NCEP via AWS Open Data (`noaa-gfs-bdp-pds.s3.amazonaws.com`) · GFS v16 `0.25°` GRIB2 (`.idx` byte-range).
- **Zamansal & Mekânsal Kapsam:** Seçenek G1: `2021–2025` Mayıs–Ekim (`920` gün) + Şubat 15–28 (`70` gün) = `990` gün · Muğla `[27.0..30.0E, 36.0..38.0N]`.
- **Kayıt Durumu:** Beklenen `990` gün · İndirilen `6` gün (`2021-07-01..06`, `82,45 MiB` ağ) · Doğrulanan `6` gün (`120` GRIB2 mesajı, `6/6` SHA-256 doğrulandı, `38,85 KiB` `.jsonl.gz`) · **Eksik `984` gün** · Bozuk `0` · Mükerrer `0`.
- **Checkpoint:** `.local/research/wildfire/processed/meteorology/gfs_production/gfs_production_checkpoint.json` (`2026-11-26T15:56:21Z`).
- **Lisans & Sınırlamalar:** US Public Domain (NOAA Open Data Dissemination). S3 `Last-Modified` kesin operasyonel yayın kanıtı olmadığından **`strict_as_of_eligible = 0` (`as_of_eligible = false`)** korunur.

### 2.6 NASA VNP13A1 v002 NDVI / EVI
- **Bilimsel Amaç:** 16 günlük 500 m bitki örtüsü yeşillik indeksi zaman serisi (fiziksel yakıt nemi değildir).
- **Sağlayıcı & Ürün:** NASA EOSDIS LP DAAC (`C2519127224-LPCLOUD`) · `VNP13A1` koleksiyon `002`, tek pafta `h20v05`.
- **Zamansal & Mekânsal Kapsam:** `2021–2025` (`240` granül, 8 günde bir kayan 16 günlük kompozit) · Muğla AOI v1 (`82.703` piksel, `229` primary hücre özeti).
- **Kayıt Durumu:** Beklenen `240` granül · İndirilen `20` (`1,141 GiB` ağ) · Doğrulanan `20` (`20/20` SHA-256 doğrulandı, `91,29 KiB` `.json.gz`, resmî v002 HDF5 QA rank-key uygulandı) · **Eksik `220` granül** · Bozuk `0` · Mükerrer `0`.
- **Checkpoint:** `.local/research/wildfire/processed/vegetation/vnp13a1_series/vnp13a1_streaming_checkpoint.json` (`2026-11-26T15:56:08Z`).
- **Lisans & Sınırlamalar:** NASA EOSDIS Açık Veri. `publication_evidence = UNKNOWN`, `as_of_eligible = false`; kompozit bitiş zamanı tahmin başlangıcından sonraki granüller kullanılamaz.

### 2.7 ESA WorldCover 2021 (`v200`)
- **Bilimsel Amaç:** Statik 10 m arazi örtüsü sınıf oranları ve kara/deniz maskesi adayı.
- **Sağlayıcı & Ürün:** ESA WorldCover `10m 2021 v200` (`N36E027`).
- **Kayıt Durumu:** `100%` TAMAMLANDI (`229` primary + `813` sensitivity = `1.042` hücre özeti, `Resampling.nearest`, `EPSG:32635`). Eksik/Bozuk/Mükerrer `0`.
- **Lisans & Sınırlamalar:** `CC BY 4.0`. Statik 2021 referansı olduğundan 2018–2021 için `as_of_eligible = false`.

### 2.8 Copernicus DEM GLO-30 (Phase 3C)
- **Bilimsel Amaç:** Statik topografik ortak değişkenler (yükseklik, eğim, bakı, pürüzlülük).
- **Sağlayıcı & Ürün:** Copernicus DEM GLO-30 Public (AWS Open Data) · 6 Muğla paftası → 4 doğrulanmış 30 m `EPSG:32635` COG.
- **Kayıt Durumu:** `100%` TAMAMLANDI (`1.042` grid özeti, bit-birebir çevrimdışı doğrulanmış). Eksik/Bozuk/Mükerrer `0`.
- **Lisans & Sınırlamalar:** Copernicus DEM Licence. 2011–2015 dönemine ait DSM'dir (`EGM2008`), çıplak yer DTM'si değildir.

### 2.9 VIIRS Observation Coverage (`14IMG` + `03IMG`)
- **Bilimsel Amaç:** Piksel düzeyi uydu geçişi, bulut ve aktif yangın maskesi ile `OBSERVED_NEGATIVE` vs `UNKNOWN` ayrımı.
- **Sağlayıcı & Ürün:** NASA LAADS DAAC (`VNP14IMG`/`VNP03IMG`, `VJ114IMG`/`VJ103IMG`, `VJ214IMG`/`VJ203IMG`).
- **Kayıt Durumu:**
  - **Yerel çalışma ağacı:** `14` ardışık pilot çift (`block_2021_fire_season_jul15_18`, `2,396 GiB` ağ → `109,94 KiB` çıktı, `0 B` geçici kalıntı) + `3` pilot geçiş (`39,50 KiB`).
  - **Google Colab üretimi (`pkg-04..pkg-31`, `8.193` çift):** **`IN_PROGRESS — USER_MANAGED`**. Kullanıcı son bildiriminde `pkg-09, 60 tamamlanmış çift` bilgisini iletmiştir; bu yerel denetim Colab Drive'a erişmediğinden kesin global tamamlanma sayısı üretilmemiştir.
- **Bilimsel Kısıt:** Çok yıllı VIIRS coverage tamamlanıp yerelle uzlaştırılmadan gerçek negatif eğitim etiketi üretilemez.
