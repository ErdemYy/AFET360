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

## 4. Kontrollü 31 Paketlik Üretim Planı ve PowerShell Kontrol Komutları

Kullanıcı politika kararı doğrultusunda tüm çok yıllı veri edinimi **31 bağımsız paket (`pkg-01` .. `pkg-31`)** halinde yapılandırılmıştır (`apps/api/afet360_api/wildfire/package_runner.py`, `scripts/wildfire_packages.py`, `scripts/afet360_acquire.ps1`):

| Paket Aralığı | Kaynak ve Kapsam | Hedef Birim | Tahmini Transfer | Üst Sınır (Cap) |
|---|---|---:|---:|---:|
| **`pkg-01`** | Meteorolojik Arşiv: Open-Meteo ERA5 (kalan 12 batch) + CDS ERA5-Land (96 ay, `2020-02` korunur) | `108` (`12` batch + `96` ay) | `~0,50 GiB` | `1 GiB` CDS + OM kota |
| **`pkg-02`** | Historical NOAA GFS 0.25° Deterministik (Seçenek G1: Mayıs–Ekim `920` gün + Şubat 15–28 `70` gün, GEFS hariç) | `990` gün | `~13,29 GiB` | `20 GiB` |
| **`pkg-03`** | NASA VNP13A1 v002 NDVI/EVI (2021–2025, `h20v05`, mevcut `20` korunur, kalan `220`) | `240` granül | `~13,81 GiB` | `15 GiB` |
| **`pkg-04` .. `pkg-29`** (26 paket) | VIIRS Coverage 2021–2025 Mayıs–Ekim (kronolojik dilimler, her paket `<= 50 GiB` gerçek transfer) | `7.613` çift (`~292–293`/paket) | `1.298,62 GiB` (`~49,9 GiB`/paket) | `50 GiB`/paket (`1.500 GiB` VIIRS toplam) |
| **`pkg-30` .. `pkg-31`** (2 paket) | VIIRS Sezon Dışı Kontrol 2021–2025 Şubat 15–28 (`<= 50 GiB` gerçek transfer) | `580` çift (`290`/paket) | `99,07 GiB` (`~49,5 GiB`/paket) | `50 GiB`/paket |
| **TOPLAM (`31` paket)** | **Tam Onaylı Phase 4A Kapsamı** | — | **`~1.425,29 GiB`** | **`1.540 GiB` proje üst sınırı** |

### Zorunlu Paket Kuralları ve Antigravity Oturum Davranışı

- **Otomatik İlerleme Yok:** Bir paket tamamlandığında sistem **otomatik durur**; sonraki paket yalnızca kullanıcının açık komutuyla başlar. Otomatik scheduler `DISABLED` kalır; Windows başlangıç görevi oluşturulmaz.
- **Kısmi Pencere Koruması:** Paket sınırlarına bölünen 24/48/72 saatlik gözlem pencereleri tüm geçişler tamamlanana kadar `INCOMPLETE_PARTIAL_BLOCK` / `UNKNOWN` olarak korunur ve negatif eğitim etiketi üretimi daima engellenir (`negative_label_generation_blocked = true`, `0` negatif etiket).
- **CDS `2020-02` `tp` 28/29 Reset Denetimi:** Artık gün `2020-02-29`'da bir önceki günün 24 saatlik toplam yağışı `0,68401 mm` iken `01:00 UTC` tek saatlik yağış `0,72264 mm` ölçülmüştür; eksik gün veya hata değil, gece yarısı başlayan yağışın önceki hafif günden yüksek olmasından kaynaklanır.
- **Antigravity Oturumu Kapanırsa:**
  - Kullanıcı kendi Windows PowerShell penceresinde `run` / `resume` çalıştırdığında süreç Antigravity'den **tamamen bağımsız** çalışır ve Antigravity kapansa da devam eder.
  - `start-detached` ile başlatılan süreç ayrı bir Windows işlem grubunda (`DETACHED_PROCESS`) çalışır, PID ve log dosyası `.local/research/wildfire/runner/package_runner_state.json` ve `.local/research/wildfire/runner/logs/<paket>.log` altında kaydedilir; Antigravity kapansa da devam eder ve `stop` komutuyla güvenle durdurulabilir.

### Gerçek Çalıştırılabilir Windows PowerShell Komutları (`C:\Users\Erdem\Documents\AFET360`)

```powershell
# Paket listesi ve canlı ilerleme durumu (RAM, disk, indirilen/kalan GiB, checkpoint)
.\.venv\Scripts\python.exe scripts/wildfire_packages.py list
.\.venv\Scripts\python.exe scripts/wildfire_packages.py status

# Yalnızca tek bir paketi başlat (ör. Paket 01; bitince otomatik durur)
.\.venv\Scripts\python.exe scripts/wildfire_packages.py run --package pkg-01

# Kuru çalıştırma (indirme yapmadan kapsam ve bütçe kontrolü)
.\.venv\Scripts\python.exe scripts/wildfire_packages.py run --package pkg-01 --dry-run

# Antigravity kapansa da devam eden bağımsız yerel süreç olarak başlat (PID ve log kaydeder)
.\.venv\Scripts\python.exe scripts/wildfire_packages.py start-detached --package pkg-01

# Güvenli durdurma (mevcut atomik öğe bitince checkpoint kaydedip temiz kapanır; Ctrl+C de güvenlidir)
.\.venv\Scripts\python.exe scripts/wildfire_packages.py stop

# Checkpoint üzerinden kaldığı yerden devam (tamamlanan granül/ay/batch asla tekrar indirilmez)
.\.venv\Scripts\python.exe scripts/wildfire_packages.py resume --package pkg-01

# Paket 01 tamamlandıktan sonra kullanıcının açık kararıyla sonraki paketi başlatma
.\.venv\Scripts\python.exe scripts/wildfire_packages.py run --package pkg-02

# İsteğe bağlı PowerShell wrapper (ExecutionPolicy Restricted sistemlerde -ExecutionPolicy Bypass ile)
powershell -ExecutionPolicy Bypass -File .\scripts\afet360_acquire.ps1 status
```

> **Not:** `Ctrl+C` veya `stop` komutu aktif atomik kayıt tamamlandıktan sonra checkpoint'i diske yazar; yarım kalan geçici dosya asla `READY` veya `COMPLETED` olarak işaretlenmez. Bilgisayar yeniden başlatıldığında `resume` komutu tamamlanmış verileri doğrulayıp kaldığı yerden devam eder.
