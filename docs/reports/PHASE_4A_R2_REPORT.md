# AFET360 — Phase 4A-R2: Çok Yıllı Gözlem Kapsamı Hattı, Meteoroloji Tamamlama & Tarihsel NWP Raporu

**Tarih:** 2026-11-26  
**Aktif Ajan:** Google Antigravity  
**Branch:** `antigravity/phase-4a-wildfire-historical-data`  
**Draft PR:** https://github.com/ErdemYy/AFET360/pull/6 (Draft korunmaktadır; `main` merge edilmemiştir)  
**Kabul Edilmiş Main Checkpoint:** `01c7b99b243de47cac9e4471cf4b19e30781a492`  
**Önceki Review Head (Phase 4A-R):** `90268ee6593f7d21e78758ebb21160fff7707af8`  
**Migration Head:** `0010_terrain_raster_foundation` (şema değişikliği yapılmamıştır)  
**Durum:** `REVIEW_REQUIRED` (`Phase 4B: NOT_STARTED`, `TRAINING_READINESS: NOT_TRAINING_READY`)

---

## 1. Yönetici Özeti ve Kapsam Sınırları

Phase 4A-R2 oturumunda mevcut Phase 4A / 4A-R mimarisi üzerine aşağıdaki dört kritik bilimsel ve mühendislik boşluğu gerçek verilerle çözümlenmiş ve doğrulanmıştır:

1. **Çok Yıllı Meteoroloji Devamı ve CDS Denetimi:** Open-Meteo ERA5 checkpoint devamı ile **2022 yılı 5/5 batch (%100)** tamamlanmış, toplam **5 tam yıl (2018–2022)** = **2.059.728 saatlik nokta-satır / 22.657.008 meteorolojik değer** (`0` eksik) arşive alınmıştır. 2023–2025 yılları Open-Meteo ücretsiz saatlik kota penceresi nedeniyle `PENDING_QUOTA_WINDOW` durumundadır. Ayrıca CDS ERA5-Land pilot NetCDF dosyası doğrudan okunarak `10.080` grid-time örneği / `90.720` toplam skaler (`57.240` geçerli kara skaler) ve `ssrd` günlük birikim sıfırlamasının **`01:00 UTC`** olduğu kanıtlanmıştır.
2. **VIIRS Çok Yıllı Gözlem Kapsamı Envanteri, Harmony Kontrolü ve Streaming Pilotu:** 2018–2025 arası tüm 3 VIIRS platformu (`Suomi-NPP`, `NOAA-20`, `NOAA-21`) için gerçek CMR envanteri çıkarılmış (`23.602` bbox / tahmini `22.110` AOI kesişen çift, poligon kesişim oranı `%93,68`, bbox false-positive oranı `%6,32`), **NASA Harmony'nin 7 VIIRS ürününün hiçbirinde uzamsal alt kümeleme (`spatial_subsetting: false`) desteklemediği** doğrulanmış ve 11-durumlu crash-recoverable ledger + güvenli geçici dosya temizliği ile **3 farklı koşulda (`<= 2 GiB` bütçe içinde, gerçekte `529,21 MiB`) streaming pilotu** çalıştırılmıştır.
3. **Gerçek NOAA GFS 0.25° GRIB2 Byte-Range Pilotu ve `as-of` Denetimi:** `2022-06-22 00Z` koşumu için `f024`, `f048`, `f072` lead'lerinde HTTP `Range` istekleriyle yalnızca 5 hedef değişken (`TMP`, `RH`, `UGRD`, `VGRD`, `APCP`) indirilmiş (`10.845.271 B = 10,34 MiB`), GDAL/`rasterio` ile gerçek `8×12 = 96` hücrelik Muğla alt kümesi decode edilmiş ve 2021–2025 yıllık GFS + GEFS envanteri (`HTTP 200`, aynı gün S3 `Last-Modified`) doğrulanmıştır. S3 başlığı tek başına geriye dönük backfill'i ekarte edemediğinden `strict_as_of_eligible_count = 0` olarak korunmuştur.
4. **Muğla AOI-Only VNP13A1 (NDVI/EVI) Ayrıştırması:** Önceki Phase 4A-R'deki `5.760.000` piksellik tam `h20v05` pafta sayımları ile **yalnızca Muğla AOI v1 (`82.703` piksel)** istatistikleri MODIS Sinusoidal projeksiyonu ile kesin biçimde ayrılmıştır.

**Korunan Sınırlar:** Model eğitimi (`0`), negatif eğitim etiketi üretimi (`0`), FWI hesaplaması (`False`), araştırma tahmini yayımlama (`0`), Phase 4B başlangıcı (`NOT_STARTED`), frontend dondurması (`apps/web/` 0 değişiklik), otomatik dış veri toplama (`DISABLED`).

---

## 2. Başlangıç Ölçümleri ve Donanım Bütçesi

| Ölçüm | Phase 4A-R Başlangıç | Phase 4A-R2 Güncel |
|---|---|---|
| Toplam RAM / Kullanılabilir RAM | ~15,25 GiB | 15,25 GiB / 4,90 GiB (pilot pik traced RAM: **832,74 MiB**) |
| Boş SSD Alanı | ~300 GiB | **300,37 GiB** |
| `.local/research/wildfire/` Toplam Boyut | ~460 MiB | **473,08 MiB** (20 GiB ek disk bütçesinin <%2,4'ü) |
| `raw/streaming_temp/` Kalan Geçici Dosya | — | **0 dosya (0 B)** |
| Toplam Acquisition Manifest | 20 | **28** |
| AOI İçi VIIRS Termal Tespit (2018–2025) | 10.412 (651 gün, 14.691 bbox) | **10.412** (değişmedi; %100 tamamlanmış) |
| EFFIS Yanmış Alan Poligonu | 156 | **156** (bağımsız çapraz kontrol için hazır) |
| ESA WorldCover 2021 / Topografi Grid Özeti | 1.042 / 1.042 | **1.042 / 1.042** (`229` primary + `813` sensitivity) |
| Open-Meteo ERA5 Tamamlanan Yıllar | 2018–2021 + 2022 (2/5) | **2018–2022 (5 tam yıl, %100)**; 2023–2025 `PENDING_QUOTA_WINDOW` |
| Open-Meteo ERA5 Saatlik Satır / Skaler | 1.823.208 / 20.055.288 | **2.059.728 / 22.657.008** (`0` eksik) |
| Frontend (`apps/web/`) Değişikliği | 0 | **0** (`git diff --stat main -- apps/web/` boş) |

---

## 3. Meteoroloji Tamamlama ve CDS ERA5-Land Denetimi

### 3.1 Open-Meteo ERA5 (2018–2025) Durumu
- **Tamamlanan (5 tam yıl, %100):** 2018, 2019, 2020, 2021, **2022 (5/5 batch tamamlandı)**.
- **Bekleyen (3 yıl):** 2023, 2024, 2025 — Open-Meteo ücretsiz API'nin saatlik ağırlıklı kota limiti nedeniyle `era5_checkpoint.json` üzerinde `PENDING_QUOTA_WINDOW` olarak kaydedildi; tek komutla (`meteorology-era5`) kaldığı batch'ten devam edilebilir.
- **Open-Meteo vs CDS ERA5 Sıcaklık Farkı (2020-07-15, `37.25°N, 28.25°E`):** Rüzgâr farkı `0,0228 m/s`, yağış `0,0 mm`, `t2m` ortalama mutlak farkı `1,9264 °C` (maks `1,973 °C`). Bu farkın DEM lapse-rate / orografi düzeltmesinden kaynaklandığı **bağımsız orografi doğrulaması yapılana kadar bir hipotez** olarak sınıflandırılmıştır; kesin kanıt olarak sunulmamaktadır.

### 3.2 CDS Pilot Sayım ve Birikim Sıfırlama Denetimi
Doğrudan `.local/research/wildfire/raw/cds/cds_era5_land_pilot_20200715.download` NetCDF-4 dosyasının incelenmesi:
- **ERA5 Single-Levels (`0.25°`, `122.039 B`):** `84` nokta × `24` saat = **`2.016` grid-time örneği** × `7` değişken = **`14.112` skaler değer** (`0` eksik).
- **ERA5-Land (`0.1°`, `218.012 B`):** `420` nokta (`265` geçerli kara + `155` deniz NaN) × `24` saat = **`10.080` grid-time örneği** (`6.360` geçerli kara + `3.720` deniz NaN) × `9` değişken = **`90.720` toplam skaler / `57.240` geçerli kara skaler değer**.
- **Günlük Birikim Sıfırlaması (`ssrd` doğrulaması):** `00:00 UTC` değerinin bir önceki günün 24 saatlik toplamını taşıdığı (`28,79 MJ/m²`), sıfırlamanın **`01:00 UTC`** saatinde gerçekleştiği (`0,0 MJ/m²` → `23:00 UTC: 28,81 MJ/m²`) doğrudan gerçek veri dizisinden doğrulanmıştır.
- **2018–2025 CDS ERA5-Land Planı:** Aylık chunk'lar (96 istek = 8 yıl × 12 ay) ile Muğla `[37.8N, 27.0E, 36.1N, 29.9E]` alanı için tahmini toplam sıkıştırılmış NetCDF boyutu **~0,63 GiB** (`~6,7 MiB/ay`), tüm 8 yılın indirilmesi 20 GiB disk bütçesinin çok altındadır ve açık kullanıcı onayıyla çalıştırılmaya hazırdır.

---

## 4. VIIRS Gözlem Kapsamı: 9-Metrik Denetimi, CMR Envanteri, Harmony ve Streaming Pilotu

### 4.1 Önceki Phase 4A-R Pilotu (`2022-06-22 01:00Z NOAA-20`) Payda Denetimi
Önceki raporda `1.0` olarak raporlanan değerin tam pay/payda ayrıştırması `compute_coverage_metrics()` (v2) ile şeffaflaştırılmıştır:
- **Toplam AOI Swath Pikseli:** `94.332` (`46.306` clear_land, `50` fire, `0` clouds, `24.446` water, `23.530` bow_tie_deletion, `0` unprocessed/unknown)
- **`land_observation_opportunity`** = `(clear_land + fire) / (clear_land + fire + clouds)` = `46.356 / 46.356` = **`1,000000`** *(su ve bow-tie hariç bulutsuz kara fırsat oranı; %100 AOI alan kapsamı DEĞİLDİR)*
- **`clear_valid_land_fraction_of_non_water`** = `46.356 / 69.886` = **`0,663309`** *(bow-tie dahil su dışı pikseller içinde)*
- **`clear_valid_land_fraction_of_total`** = `46.356 / 94.332` = **`0,491413`**
- **`bow_tie_deleted_fraction_of_total`** = `23.530 / 94.332` = **`0,249438`**
- **`water_fraction_of_total`** = `24.446 / 94.332` = **`0,259149`**
- **`cloud_obscured_fraction_of_land_sky`** = **`0,000000`**

### 4.2 2018–2025 Gerçek CMR Envanteri & NASA Harmony Kontrolü
- **BBox CMR Granül Sayısı (2018–2025):** `23.602` ateş maskesi (`VNP14IMG`: `9.839`, `VJ114IMG`: `9.597`, `VJ214IMG`: `4.166`) + `23.365` geolokasyon (`VNP03IMG`: `9.842`, `VJ103IMG`: `9.949`, `VJ203IMG`: `3.574`).
- **Gerçek Poligon AOI Kesişim Testi (`475` örnek):** `445 / 475` = **`%93,68`** gerçek kesişim, **`%6,32`** bbox false-positive elemesi.
- **Tahmini AOI Granül Çifti:** 2018–2025 için **`22.110` çift** (`3,613 TiB` geo + `40,33 GiB` fire); 2021–2025 için **`15.439` çift** (`2,456 TiB` geo).
- **NASA Harmony Kontrolü (`https://harmony.earthdata.nasa.gov/capabilities`, `HTTP 200`):** 7 VIIRS ürününün tamamında (`VNP03IMG`, `VNP14IMG`, `VJ103IMG`, `VJ114IMG`, `VJ203IMG`, `VJ214IMG`, `VNP13A1`) **`harmony_supported: false` ve `spatial_subsetting: false`** dönmüştür. Streaming + geçici temizlik yerel diski `< 500 MiB` tutar ancak ham ağ transferini azaltmaz.

### 4.3 Çok Koşullu Streaming Coverage Pilotu (3 Platform × 3 Mevsim/Koşul)
Pozitif FIRMS günlerine yanlılık oluşturmamak için ön-kayıtlı 3 koşulda (`<= 2 GiB` bütçe sınırı) çalıştırılmıştır:

| Pilot ID | Platform / Koşul | Zaman (UTC) | Ağ Transferi | Hız | Pik RAM | Çıktı (`.gz`) | `land_obs_opp` | Bulut (Kara Gökyüzü) | Bow-Tie (Toplam) | Geçici Temizlik |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `snpp_20220622_day_fire_season` | Suomi-NPP / Yangın Sezonu Gündüz | 2022-06-22 11:30Z | 175,57 MiB | 4,43 MiB/s | 832,74 MiB | 14,29 KiB | **0,9486** | **%5,14** (`4.192` px) | %11,59 | `TEMP_CLEANED` |
| `noaa20_20230115_winter_cloudy` | NOAA-20 / Kış Bulutlu Yangınsız | 2023-01-15 11:00Z | 174,94 MiB | 2,87 MiB/s | 828,62 MiB | 13,39 KiB | **0,7620** | **%23,80** (`24.859` px) | %0,00 | `TEMP_CLEANED` |
| `noaa21_20240415_spring_offseason` | NOAA-21 / İlkbahar Gece (3. Platform) | 2024-04-15 00:54Z | 178,70 MiB | 3,97 MiB/s | 828,62 MiB | 11,82 KiB | **1,0000** | **%0,00** (`0` px) | %25,02 | `TEMP_CLEANED` |
| **TOPLAM / PİK** | **3 Platform (229/229 primary)** | — | **529,21 MiB** | ~3,76 MiB/s | **832,74 MiB** | **39,50 KiB** | — | — | — | **0 B kalıntı** |

- **Pik Geçici Disk Kullanımı:** `178,70 MiB` (her geçiş sonunda yalnızca `raw/streaming_temp/` içindeki geçici dosya silindi; önceki pilot granülleri korundu).
- **Depolama Sıkıştırma Oranı:** `529,21 MiB` ham girdi → `39,50 KiB` sıkıştırılmış grid-pass özeti (**>13.700×** disk tasarrufu).

### 4.4 Çok Yıllı Gözlem Kapsamı Seçenekleri (Kullanıcı Kararı Gereklidir)
Kontrolsüz çok terabaytlık indirme başlatılmamıştır. Ortalama ölçülen `~3,76 MiB/s` indirme hızı + `~11 s` işleme süresiyle (`~60 s/çift`) karar matrisi:

| Seçenek | Kapsam | Tahmini Çift | Ağ Transferi | Kalıcı Disk | Tahmini Süre (tek işçi) | Bilimsel Değerlendirme |
|---|---|---:|---:|---:|---:|---|
| **Seçenek A (Önerilen İlk Çalıştırma)** | **2021–2025 Yangın Sezonu (Mayıs–Ekim)** — GFS 2021–2025 penceresiyle birebir hizalı | ~7.720 | ~1,23 TiB | ~110 MiB | ~5,3 gün (paralel 3 işçiyle ~1,8 gün) | 2021–2025 NWP + en yüksek yangın aktivitesi dönemini kapsar; kış dışı negatifler ayrı etiketlenir |
| **Seçenek B** | **2021–2025 Tüm Yıl (12 ay)** | ~15.439 | ~2,46 TiB | ~220 MiB | ~10,7 gün (3 işçiyle ~3,6 gün) | GFS 2021–2025 dönemi için mevsimsel yanlılık olmadan tam yıl kapsamı |
| **Seçenek C** | **2018–2025 Tüm Yıl (8 yıl, 3 platform)** | ~22.110 | ~3,65 TiB | ~310 MiB | ~15,3 gün (3 işçiyle ~5,1 gün) | Tam 8 yıllık arşiv; ancak 2018–2020 için AWS GFS NWP bulunmadığı dikkate alınmalıdır |

---

## 5. Gerçek NOAA GFS 0.25° GRIB2 Byte-Range Pilotu ve `as-of` Denetimi

`2022-06-22 00:00Z` koşumundan yalnızca 5 hedef GRIB2 mesajı (`TMP 2m`, `RH 2m`, `UGRD 10m`, `VGRD 10m`, `APCP surface`) HTTP `Range` istekleriyle indirilip `8×12 = 96` Muğla hücresinde decode edilmiştir (`10,34 MiB` toplam):

| Lead | Valid Time (UTC) | S3 `Last-Modified` (UTC) | Efektif Lead | İndirilen | Muğla `t2m` Ort. (°C) | Muğla `rh2m` Ort. (%) | Muğla Rüzgâr Ort. (m/s) | Muğla `apcp` Ort. (mm) |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `f024` | 2022-06-23 00Z | 2022-06-22 03:47:33Z | **20,21 sa** | 3,45 MiB | 22,14 | 56,14 | 2,35 | 0,000 |
| `f048` | 2022-06-24 00Z | 2022-06-22 03:51:14Z | **44,15 sa** | 3,44 MiB | 22,96 | 58,58 | 1,74 | 0,034 |
| `f072` | 2022-06-25 00Z | 2022-06-22 03:58:54Z | **68,02 sa** | 3,45 MiB | 19,39 | 59,42 | 3,61 | 0,000 |

- **2021–2025 Yıllık Envanter:** GFS 0.25° ve GEFS 0.25° için 2021, 2022, 2023, 2024 ve 2025 yıllarının tamamı `HTTP 200` ve aynı gün `03:40–03:59 GMT` S3 `Last-Modified` ile doğrulanmıştır.
- **2021–2025 Çok Yıllı Plan:** 1.826 gün × 1 günlük cycle (`00Z`) × 3 lead × 5 mesaj = **~18,44 GiB** ağ transferi, Muğla kırpımı sonrası yalnızca **~150–300 MiB** kalıcı depolama.
- **Kritik `as-of` Bulgusu:** `00Z f024` tahmini `~03:47 UTC`'de erişilebilir olduğunda hedef ana yalnızca `20,21` saat kalmaktadır; `06:00 UTC` yayım penceresinde tam 24/48/72h ufukları için `f030/f054/f078` seçilmelidir. Ayrıca S3 `Last-Modified` başlığı geriye dönük dosya değişimini/backfill'i kriptografik olarak dışlayamadığı için `strict_as_of_eligible_count = 0` tutulmuştur.

---

## 6. Muğla AOI-Only VNP13A1 (NDVI/EVI) Ayrıştırması

Mevcut `VNP13A1.A2022137.h20v05` (`2022-05-17` – `2022-06-01`) HDF5 paftası yeniden indirilmeden MODIS Sinusoidal projeksiyonuyla Muğla AOI v1 sınırına kırpılmıştır:

| Metrik | Tam `h20v05` Paftası (Anadolu/Ege/Karadeniz) | **Yalnızca Muğla AOI v1** |
|---|---:|---:|
| Toplam Piksel | 5.760.000 | **82.703** |
| `good_data` (QA=0) | 1.316.970 | **27.115** |
| `marginal_data` (QA=1) | 1.247.602 | **21.217** |
| `snow_ice` (QA=2) | 263.725 | **9.460** |
| `cloudy` (QA=3) | 24.323 | **960** |
| `water_or_fill` (QA=-1/4) | 2.891.788 | **23.836** |
| İyi Kalite NDVI (Ort. / Medyan / Min–Maks) | 0,3636 / 0,3620 / -0,7899..0,9412 | **0,5097 / 0,5257 / -0,0964..0,8594** |
| İyi Kalite EVI (Ort. / Min–Maks) | 0,2503 / -0,3734..0,9454 | **0,2968 / -0,0189..0,6511** |

- **2018–2025 CMR Envanteri:** `384` granül (`48`/yıl), tahmini ham transfer **~22,5 GiB**.
- **Bilimsel Sınırlar:** Statik 2021 WorldCover ile zamanla değişen 16 günlük NDVI/EVI kesinlikle ayrıdır; NDVI/EVI fiziksel yakıt nemi değildir ve `forecast_issue_time < composite_end_time + publication_latency` koşulunda kullanılamaz.

---

## 7. 10-Bayraklı Bilimsel Hazırlık Değerlendirmesi

| Hazırlık Boyutu | Durum |
|---|---|
| **Software Pipeline Readiness** | **`READY`** |
| **Scientific Training Readiness** | **`NOT_TRAINING_READY_PENDING_MULTIYEAR_COVERAGE_AND_METEOROLOGY_COMPLETION`** |
| `HISTORICAL_THERMAL_ARCHIVE_READY` | `READY` (2018–2025, 10.412 AOI tespit) |
| `HISTORICAL_METEOROLOGY_READY` | `PARTIAL_MULTIYEAR_AND_CDS_PILOT_VERIFIED` (2018–2022 %100; 2023–2025 kota/CDS bekliyor) |
| `TERRAIN_FEATURES_READY` | `READY` (Phase 3C: 1.042 özet + 4 COG) |
| `LAND_COVER_READY` | `READY_STATIC_2021` (1.042 özet + ayrı kara/deniz maske adayı) |
| `VEGETATION_DATA_READY` | `PILOT_READY_MULTIYEAR_NOT_ACQUIRED` (Muğla-only pilot tamam, 384 granül bekliyor) |
| `COVERAGE_PILOT_READY` | `READY` (3 platform × 3 koşul streaming pilotu doğrulandı) |
| `MULTI_YEAR_COVERAGE_READY` | `NOT_ACQUIRED_STREAMING_PLAN_READY` (Seçenek A/B/C kullanıcı onayı bekliyor) |
| `HISTORICAL_FORECAST_READY` | `PILOT_VERIFIED_MULTIYEAR_NOT_ACQUIRED` (NOAA GFS 0.25° GRIB2 pilotu doğrulandı) |
| `STRICT_AS_OF_READY` | `BLOCKED` (S3 `Last-Modified` backfill kanıtı eksikliği + çok yıllı kapsam bekliyor) |
| `TRAINING_READINESS` | `NOT_TRAINING_READY_PENDING_MULTIYEAR_COVERAGE_AND_METEOROLOGY_COMPLETION` |

---

## 8. Testler, Güvenlik ve Kalite Kapıları

- **Wildfire Birim Testleri (`tests/wildfire/test_phase4a_wildfire.py`):** **15/15 PASSED** (Phase 4A-R2'de 3 yeni deterministik offline test eklendi: 9-metrik payda ayrıştırması, 11-durumlu streaming ledger + güvenli temp silme koruması, NOAA GFS `.idx` byte-range & efektif lead hesabı).
- **Statik Analiz:** `ruff check` (`0` hata), `mypy` (`0` hata, 17 kaynak dosya).
- **Güvenlik Kapısı (`scripts.quality Security`):** `gitleaks`, `uv-audit`, `actionlint` (commit öncesi çalıştırılarak doğrulanacaktır).
- **Yerelde Çalıştırılmayan Kontroller:** Docker Desktop yerel makinede kapalı olduğu için DB-bağımlı entegrasyon/migrasyon kapıları yerelde `NOT_RUN` durumundadır ve GitHub Actions Review CI üzerinde izole PostgreSQL ile koşulacaktır.
