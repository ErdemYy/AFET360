# AFET360 — Phase 4A Nihai Teslim ve Bilimsel Hazırlık Raporu

- **Tarih:** 26 Kasım 2026
- **Faz:** Phase 4A — Çok Yıllı Orman Yangını Bilimsel Veri Edinimi ve Araştırma Hazırlığı
- **Aktif Geliştirme Ajanı:** Google Antigravity
- **Başlangıç `main` Checkpoint:** `01c7b99b243de47cac9e4471cf4b19e30781a492` (PRIVATE depo doğrulandı)
- **Review Dalı:** `antigravity/phase-4a-wildfire-historical-data`
- **Durumlar:** Phase 3 `ACCEPTED/CLOSED` · Phase 4 `IN_PROGRESS` · Phase 4A **`REVIEW_REQUIRED`** (bilimsel eğitim kapıları `BLOCKED`) · Phase 4B `NOT_STARTED`

## 1. Araştırma Hedefi ve Tarihsel Dönem

- **Araştırma bölgesi:** Muğla Research AOI v1 (`EPSG:32635`, **229** primary 10 km / **813** sensitivity 5 km hücre).
- **Hedef değişken (`wildfire-research-protocol.v1.0`):** Tahmin başlangıç anından sonraki **24 / 48 / 72 saat** pencerelerinde ilgili grid hücresinde **yeni uygun VIIRS termal anomali kümesi** oluşumu (doğrulanmış tutuşma, yayılım sınırı, yanmış alan veya resmî uyarı değildir).
- **Kesin tarihsel dönem:** **2018-01-01 — 2025-12-31** (8 tam takvim yılı; yangın sezonları ve sezon dışı dönemler eksiksiz kapsanmıştır).

## 2. Gerçek Edinilen vs. Yalnızca Araştırılan Kaynaklar

| Veri Kaynağı | Durum | Gerçek Edinim Kanıtı | Lisans & `as_of_eligible` |
| --- | --- | --- | --- |
| **NASA FIRMS VIIRS Standard (`SNPP`, `NOAA-20`, `NOAA-21`)** | **GERÇEK EDİNİLDİ (8/8 yıl)** | 1.360/1.360 pencere (`0` hata), **14.691** bbox / **10.412** AOI içi tespit, `651` benzersiz AOI günü, `135/229` primary, `319/813` sensitivity | NASA EOSDIS · `as_of=false` · `coverage=UNKNOWN` |
| **Open-Meteo ERA5 Reanalysis (0,25° native)** | **GERÇEK EDİNİLDİ (Kısmi: 3 tam + 1 kısmi yıl)** | `47` benzersiz native nokta, **1.586.688 saatlik satır** (`17.453.568` değer, %100 tamlık: 2018–2020 tam + 2021 4/5 batch; 2022–2025 saatlik kota penceresinde kaldığı yerden devam edilebilir) | CC BY 4.0 (ticari olmayan API) · `as_of=false` (daima) |
| **Open-Meteo Historical Forecast & Previous Runs** | **CANLI DOĞRULANDI (Prob)** | HF 2021–2025 (24/24 dolu), PR 2024–2025 24/48/72s (24/24 dolu); 30 Kasım 2026 ICON geçişi takipte | CC BY 4.0 · `as_of=false` (yayın kanıtı yok) |
| **ESA WorldCover 2021 `v200` (`N36E027`)** | **GERÇEK EDİNİLDİ** | 93,39 MiB COG, `Resampling.nearest` (`EPSG:32635`), **1.042** hücre özeti + ayrı kara/deniz maskesi adayı (`64,22M` kara, `34,97M` su, `4,74M` NoData) | CC BY 4.0 · `as_of=false` (2021 statik) |
| **Copernicus EFFIS (`ms:modis.ba.poly`)** | **GERÇEK EDİNİLDİ (Pilot)** | **156** Muğla yanmış alan poligonu (bağımsız çapraz kontrol; bulut maskesi değildir) | CC BY 4.0 · `as_of=false` |
| **NASA CMR VIIRS L2 (`03IMG`, `CLDMSK`, `14IMG`) & NDVI (`VNP13A1`, `MOD13Q1`)** | **Metadata EDİNİLDİ / Piksel `BLOCKED_USER_ACTION`** | `21` granül + swath örtüşmesi eşleşti; piksel indirme `HTTP 302 -> urs.earthdata.nasa.gov` (ücretsiz NASA Earthdata Login gerekli) | NASA EOSDIS · `coverage=UNKNOWN` |
| **Copernicus CDS ERA5-Land NetCDF** | **`BLOCKED_USER_ACTION`** | Ücretsiz CDS hesabı + PAT gerekli (açık alternatif Open-Meteo ERA5 kullanıldı) | C3S CC BY 4.0 |
| **Copernicus DEM GLO-30 (Phase 3C)** | **KORUNDU** | 6 ham pafta, 4 COG, 1.042 terrain summary değiştirilmeden korundu | Copernicus DEM GLO-30 |

## 3. Yıllık Veri Kapsam Özeti (2018–2025)

| Yıl | VIIRS AOI İçi | VIIRS Bbox | Primary Hücre (229'dan) | ERA5 Reanalysis Satırı | Historical Forecast / Prev Runs | Piksel Bulut Maskesi |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 2018 | 150 | 405 | 40 | 411.720 (`COMPLETED`) | Yok | `BLOCKED_USER_ACTION` |
| 2019 | 446 | 656 | 49 | 411.720 (`COMPLETED`) | Yok | `BLOCKED_USER_ACTION` |
| 2020 | 195 | 557 | 49 | 412.848 (`COMPLETED`) | Yok | `BLOCKED_USER_ACTION` |
| 2021 | 7.374 | 7.974 | 79 | 350.400 (`PARTIAL` 4/5) | HF 24/24 (`as_of=false`) | `BLOCKED_USER_ACTION` |
| 2022 | 772 | 1.032 | 56 | `PENDING_QUOTA_WINDOW` | HF 24/24 (`as_of=false`) | `BLOCKED_USER_ACTION` |
| 2023 | 143 | 1.140 | 41 | `PENDING_QUOTA_WINDOW` | HF 24/24 (`as_of=false`) | `BLOCKED_USER_ACTION` |
| 2024 | 628 | 1.772 | 64 | `PENDING_QUOTA_WINDOW` | HF + PR 24/48/72s (`as_of=false`) | `BLOCKED_USER_ACTION` |
| 2025 | 704 | 1.155 | 63 | `PENDING_QUOTA_WINDOW` | HF + PR 24/48/72s (`as_of=false`) | `BLOCKED_USER_ACTION` |

## 4. Donanım, Depolama, Bütünlük ve Güvenlik

- **Donanım ölçümü:** AMD64 16 mantıksal çekirdek, 15,25 GiB toplam RAM (8,04 GiB boş), 301,30 GiB boş SSD.
- **Toplam Phase 4A yerel veri boyutu:** **`187,72 MiB`** (`raw`: 114,89 MiB, `processed`: 72,80 MiB, `manifests`: 0,03 MiB) — 20 GiB pilot tavanının <%1'i. Tüm ham/işlenmiş bilimsel dosyalar `.local/research/wildfire/` altında, Git ve Graphify dışındadır.
- **Migration:** Yeni migration gerekmedi; başlangıç head `0010_terrain_raster_foundation` korundu.
- **Frontend freeze:** `apps/web/` `44/44` dosya SHA-256 doğrulamasıyla `0` değişiklik.
- **Yasak eylem kontrolü:** Model eğitimi `0`, negatif eğitim etiketi `0`, FWI hesabı `false`, araştırma tahmini `0`, otomatik toplama `DISABLED`, Phase 4B `NOT_STARTED`.

## 5. Yazılım Hazırlığı vs. Bilimsel Eğitim Hazırlığı

- **Yazılım Boru Hattı Hazırlığı:** `PARTIAL` (tüm modüller, manifestler, checkpoint recovery ve testler hazır; yalnızca ERA5 2022–2025 kalan 21 batch Open-Meteo saatlik kota penceresinde tek komutla tamamlanmayı bekliyor).
- **Bilimsel Model Eğitim Hazırlığı:** **`NOT_TRAINING_READY_BLOCKED_BY_COVERAGE_AND_AS_OF_GATES`**
  - **Engel 1:** Ücretsiz **NASA Earthdata Login** olmadan piksel düzeyi VIIRS bulut/yangın maskesi indirilemediği için `ObservationCoverage = UNKNOWN` ve denetimli `OBSERVED_NEGATIVE` üretimi kapalıdır.
  - **Engel 2:** Tarihsel NWP için doğrulanmış `published_at` kanıtı bulunmadığından katı `as-of` (H5) eğitimi kapalıdır.
- **Kullanıcı hesap rehberi:** [WILDFIRE_HISTORICAL_DATA_SOURCES.md](../WILDFIRE_HISTORICAL_DATA_SOURCES.md#2-kullanıcı-hesap-ve-kimlik-bilgisi-gereksinimleri-türkçe-rehber) · **50 Maddelik Kabul Matrisi:** [PHASE_4A_ACCEPTANCE_MATRIX.md](PHASE_4A_ACCEPTANCE_MATRIX.md)
