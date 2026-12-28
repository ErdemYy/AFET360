# AFET360 — TSUNAMI-1 Veri Edinim ve Ulusal Kıyı/Batimetri Altyapı Planı (`TSUNAMI_1_ACQUISITION_PLAN.md`)

**Durum:** **`PLANNED_NOT_STARTED`** (Kullanıcı açık onayı olmadan TSUNAMI-1 edinimi başlatılmaz.)

## 1. TSUNAMI-1 Hedefleri

1. **Türkiye Ulusal Kıyı Coğrafyası (0 B yeni indirme):** Mevcut MET-1 `geoBoundaries ADM1 TUR` 81 il geometrisi salt okunur yeniden kullanılarak 28 kıyı ilinin kesin deniz kıyı şeridi uzunluğu ve 53 iç ilin ayrımı geodezik (`pyproj.Geod` WGS84) olarak hesaplanacaktır.
2. **Bölgesel Batimetri Edinimi (GEBCO + EMODnet):**
   - **GEBCO_2024/2025 (15 arc-sec ~350–450 m):** Marmara, Boğazlar, Ege, Doğu Akdeniz, Karadeniz ve sınır ötesi Helenik/Kıbrıs kaynaklarını kapsayan bölgesel alt küme (`20°E–43°E`, `33°N–45°N`).
   - **EMODnet Bathymetry DTM (~115 m, CC-BY-4.0):** Türkiye çevre denizleri (Marmara, Ege, Doğu Akdeniz, Karadeniz) seçili paftaları.
3. **Kıyı Topografyası (Copernicus DEM GLO-30):** Mevcut yerel 6 Muğla + 2 Rize paftası yeniden kullanılacak; kalan 28 kıyı ili boyunca 1°×1° kıyı paftaları kontrollü ve SHA-256 doğrulamalı olarak edinilecektir.
4. **Dikey Datum ve Geodezik Kapsam Muhasebesi:**
   - GEBCO (`MEAN_SEA_LEVEL_MSL`), EMODnet (`CHART_DATUM_LAT` / `MSL`), Copernicus GLO-30 (`EGM2008_ORTHOMETRIC`) ve TUDES (`TUDKA-99`) arasındaki dikey datum farkları ve dönüşüm gereksinimleri açıkça belgelenecek, sessiz birleştirme yapılmayacaktır.
   - 81 il × 7 kıyı sistemi bazında 4 kapsama katmanı (Ulusal kapsam / Gerçek batimetri / Gerçek kıyı DEM / Yüksek çözünürlüklü pilot) ayrı muhasebeleştirilecektir.

## 2. Önerilen TSUNAMI-1 Veri ve Donanım Bütçesi

| Kalem | Önerilen Üst Sınır | Açıklama |
| --- | --- | --- |
| **Smoke Prob Bütçesi** | `<= 20 MiB` | GEBCO/EMODnet/Copernicus tek pafta başlık & checksum doğrulaması |
| **GEBCO Bölgesel Batimetri** | `<= 80 MiB` | `20°E–43°E, 33°N–45°N` GeoTIFF/NetCDF alt kümesi |
| **EMODnet Batimetri Paftaları** | `<= 350 MiB` | Türkiye kıyı havzaları ~115 m DTM (CC-BY-4.0) |
| **Kıyı Copernicus DEM GLO-30** | `<= 550 MiB` | Eksik kıyı 1°×1° paftaları (Muğla 6 + Rize 2 yeniden kullanım = 0 B) |
| **Toplam TSUNAMI-1 Transfer Tavanı** | **`<= 1.000 MiB` (~1 GiB)** | Kesin bütçe kilidi, tek eşzamanlı akış, streaming SHA-256 |
| **Yerel Disk Tavanı** | `<= 3 GiB` | `.local/research/tsunami/ts1/` altında (Git ve Graphify dışı) |
| **İşlem / Bellek Tavanı** | CPU-only, `<= 2` thread, Peak OS RSS `<= 2 GiB` | Pencere tabanlı raster işleme |

## 3. Kapsam Dışı (TSUNAMI-1'de Yasak)

- Kurumsal kısıtlı kaynakların (TUDES ham veri, AFAD/KOERI toplu arşiv) izinsiz çekimi.
- Hidrodinamik dalga simülasyonu veya su basması haritası üretimi (TSUNAMI-4/5'e ertelenir).
- Frontend (`apps/web/`) değişikliği.
