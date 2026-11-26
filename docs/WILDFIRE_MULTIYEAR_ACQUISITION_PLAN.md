# AFET360 — Çok Yıllı Kontrollü Bilimsel Veri Edinim Planı (Phase 4A-R3)

**Tarih:** 2026-11-26  
**Kapsam:** Muğla Araştırma AOI v1 (`mugla-research:v1`, 229 primary 10 km / 813 sensitivity 5 km hücre)  
**Birincil Aday Çok Yıllı Model Araştırma Dönemi:** `2021–2025` (NOAA GFS arşiviyle hizalı; 2018–2025 tam termal arşiv korunur)  
**Durum:** `PRODUCTION_PLAN_READY` (1,268 TiB VIIRS transferi açık kullanıcı yetkisi olmadan başlatılmamıştır)

---

## 1. Kesinleştirilmiş 2021–2025 VIIRS Coverage Envanteri ve Transfer Maliyeti

Phase 4A-R2'deki örneklem tabanlı `7.720` çift tahmini yerine Phase 4A-R3'te NASA CMR üzerinden tüm sayfalar taranarak **birebir (`14IMG` + `03IMG`) zaman damgası eşleştirmesi ve gerçek Muğla AOI v1 poligon kesişimi** hesaplanmıştır:

| Kapsam | Kesin AOI Çifti | Ortalama Çift Boyutu | Toplam Ağ Transferi | Kalıcı Çıktı (`.jsonl.gz`) | Eksik Eş / Mükerrer Fire |
|---|---:|---:|---:|---:|---|
| **2021–2025 Mayıs–Ekim (Yangın Sezonları)** | **7.613** | **174,67 MiB** | **1.298,62 GiB (`1,268 TiB`)** | **~60–90 MiB** | `4` eksik geo, `6` eksik fire, `117` mükerrer fire timestamp, `0` koleksiyon/footprint hatası |
| **2021–2025 Şubat 15–28 (Sezon Dışı Kontrol, 70 gün)** | **580** | **174,90 MiB** | **99,07 GiB (`0,097 TiB`)** | **~5–7 MiB** | Kış/bulut kontrol dönemi |
| **Birleşik Önerilen Kapsam (Sezon + Kontrol)** | **8.193** | **174,69 MiB** | **1.397,69 GiB (`1,365 TiB`)** | **~65–97 MiB** | NASA Harmony `spatial_subsetting=false` kanıtı korunur |

---

## 2. Gerçek Ölçülmüş Performans, Bellek ve Ölçekleme Telemetrisi

Phase 4A-R3'te `block_2021_fire_season_jul15_18` bloğunda 14 ardışık çiftin (`2,396 GiB`) gerçek çalıştırmasından ölçülen değerler:

| Metrik | Gerçek Ölçüm | Not |
|---|---|---|
| **İndirme Hızı (tek işçi)** | **4,85 MiB/s** (`~36,0 s/çift`) | Paylaşılan ev/ISP bant genişliği + NASA LAADS DAAC hız limitine tabidir |
| **İşleme Süresi (HDF5 decode + EPSG:32635 + gzip)** | **7,50 s/çift** | CPU öncelikli, piksel kayıt eşleşmesi doğrulamalı |
| **Toplam Süre / Çift (tek işçi)** | **~43,5 s/çift** | İndirme + işleme + atomik yazma + geçici temizlik |
| **Pik Geçici Disk Kullanımı** | **~180–185 MiB** | Her çift sonrası yalnızca `raw/streaming_temp/` temizlenir (`0 B` kalıntı) |
| **Pik Process RSS (OS Working Set)** | **~97–100 MiB** (replay) / **~850–1.100 MiB** (aktif HDF5 decode) | `tracemalloc` asla OS Process RSS yerine raporlanmaz |
| **Pik Traced Python RAM (`tracemalloc`)** | **832,74 MiB** (pilot) | 15,25 GiB sistem RAM'inde işletim sistemi için geniş pay kalır |
| **Önerilen İşçi Sayısı & Gerçekçi Ölçekleme** | **1–2 işçi** (üst sınır 2) | **Uyarı:** Tek işçide `4,85 MiB/s` hızın 3 işçide `3×` olacağı varsayılmaz; paylaşılan ağ hattı ve NASA Earthdata bağlantı limitleri nedeniyle 2 işçi gerçekçi olarak `~1,3×–1,6×` kazanç sağlar |
| **Tahmini Toplam Çalışma Süresi (7.613 çift)** | **Tek işçi: ~92 saat (~3,8 gün)** · **2 işçi (1,4×): ~66 saat (~2,75 gün)** | Haftalık/aylık bloklar halinde durdurulup kaldığı granülden devam ettirilebilir |
| **Yeniden Deneme & Resume Politikası** | 11-durumlu `StreamingGranuleLedger` | `TEMP_CLEANED` çiftler asla yeniden indirilmez; `RETRYABLE_ERROR` çiftler sonraki çalıştırmada güvenle tekrarlanır |

---

## 3. Diğer Veri Kaynakları İçin Güncellenmiş Bütçe ve Süre Planı

| Kaynak | Mevcut Tamamlanan | Kalan Kapsam | Güncel Ağ / Disk Maliyeti | Bütçe Durumu |
|---|---|---|---|---|
| **CDS ERA5-Land (2018–2025, 0.1°)** | `1/96` ay (`2020-02`) + `2021-07` (`1/5` grup) | `95` ay (5 değişken grubu/ay) | **`~0,437 GiB`** toplam NetCDF (~14,6 dk/ay CDS kuyruğu → ~23 saat kuyruk) | `<= 1 GiB` içinde |
| **Open-Meteo ERA5 (2018–2025, 0.25°)** | 2018–2022 tam + 2023 `3/5` batch (`2.322.528` satır) | 2023 `2/5` + 2024–2025 (`12` batch) | `~45 MiB` sıkıştırılmış JSONL.gz (saatlik/günlük ücretsiz kota uyumlu) | Kota uyumlu |
| **NOAA GFS 0.25° Deterministik (`00Z`, `f012/f030/f054/f078`)** | `6` gün (`2021-07-01..06`, `82,45 MiB`) | **Seçenek G1 (Önerilen):** 2021–2025 Mayıs–Ekim (`920` gün) + 70 kontrol günü · **Seçenek G2:** Tüm 1.826 gün | **G1: `~13,29 GiB`** (`<= 20 GiB`!) · **G2: `24,50 GiB`** (`> 20 GiB`, yeni bütçe onayı gerekir); kalıcı Muğla çıktısı `< 15 MiB` | G1 bütçe içi / G2 onay gerektirir |
| **NASA VNP13A1 NDVI/EVI (2021–2025, `h20v05`)** | `20/240` granül (`1,141 GiB`) | `220` granül | **`13,812 GiB`** toplam ham transfer (`<= 15 GiB`), kalıcı Muğla özeti **`~1,1 MiB`** | `<= 15 GiB` içinde |

---

## 4. Kullanıcı Durdurma ve Devam Ettirme Komutları

Tüm komutlar `C:\Users\Erdem\Documents\AFET360` çalışma dizininde çalıştırılır; `Ctrl+C` veya `--max-wall-seconds` ile güvenle durdurulup kaldığı checkpoint'ten veri kaybı olmadan devam ettirilebilir:

```powershell
# 1. Open-Meteo ERA5 2023-2025 kalan batch'leri sürdür (saatlik kota yenilendiğinde)
.\.venv\Scripts\python.exe scripts/wildfire_phase4a.py meteorology

# 2. Copernicus CDS ERA5-Land aylık chunk'ları kontrollü sürdür (ör. 30 dakikalık bloklar)
.\.venv\Scripts\python.exe scripts/wildfire_phase4a.py cds-era5-land-monthly --max-months 4 --max-wall-seconds 1800

# 3. NOAA GFS 0.25 deg deterministik Muğla alt kümesi (ör. 2021 Temmuz kalanı veya sezonluk blok)
.\.venv\Scripts\python.exe scripts/wildfire_phase4a.py gfs-production --start-date 2021-07-01 --end-date 2021-07-31 --max-wall-seconds 1800

# 4. NASA VNP13A1 NDVI/EVI 2021-2025 streaming devamı (ör. 40 granüllük bloklar)
.\.venv\Scripts\python.exe scripts/wildfire_phase4a.py ndvi-streaming --max-granules 40 --max-wall-seconds 1800

# 5. Ön-kayıtlı 3 ardışık VIIRS coverage doğrulama bloğunu tamamla (<= 10 GiB sınırı içinde)
.\.venv\Scripts\python.exe scripts/wildfire_phase4a.py coverage-blocks --max-wall-seconds 1800

# 6. Güncel 10-bayraklı bilimsel hazırlık durumunu yeniden hesapla
.\.venv\Scripts\python.exe scripts/wildfire_phase4a.py readiness
```

> **Büyük Transfer Kilidi:** `7.613` çiftlik (`1,268 TiB`) 2021–2025 Mayıs–Ekim VIIRS coverage çalıştırması kullanıcıdan açık transfer yetkisi alınmadan başlatılmaz; onay verildiğinde aylık/haftalık bloklara bölünerek aynı 11-durumlu `StreamingGranuleLedger` ile yürütülecektir.
