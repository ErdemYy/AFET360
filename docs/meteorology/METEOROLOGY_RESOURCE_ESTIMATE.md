# AFET360 — Ulusal Türkiye Grid ve Veri Kaynak Maliyeti Analizi (MET-0)

**Uyarı:** MET-0 kapsamında **ulusal toplu veri indirmesi yapılmamıştır**. Aşağıdaki hesaplamalar Türkiye sınırlayıcı kutusu (`35,75°N–42,25°N`, `25,50°E–45,00°E`; kara alanı `~783.562 km²`, bbox alanı `~1,05 × 10⁶ km²`) için teorik float32 (`4 B/değer`) ve sıkıştırılmış NetCDF4/Zarr (`zlib/zstd ~%35–45` oran) maliyet modellemesidir.

---

## 1. Çözünürlük Bazlı Hücre Sayısı ve Depolama Maliyeti (10 Değişken, Saatlik)

Formül: `Ham Boyut = Hücre × Saat × Değişken × 4 B` (`1 yıl = 8.760 sa`, `30 yıl [1991–2020] = 262.968 sa`).

| Grid / Çözünürlük | Türkiye Hücre Sayısı | 1 Yıl / 10 Değ. Saatlik Ham | 1 Yıl Sıkıştırılmış (~%40) | 30 Yıl (1991–2020) Saatlik Ham | 30 Yıl Sıkıştırılmış (~%40) | 30 Yıl Günlük Özet (Tmax/Tmin/RR/Gust) Sıkıştırılmış |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Native ERA5 (`0,25°`, bbox) | `~2.106` (`27×78`; kara `~1.350`) | `0,69 GiB` | `~0,28 GiB` | `20,6 GiB` | `~8,3 GiB` | `~0,35 GiB` |
| Native ERA5-Land (`0,1°`, kara) | `~8.400` (bbox `~12.870`) | `2,74 GiB` | `~1,10 GiB` | `82,3 GiB` | `~32,9 GiB` | `~1,37 GiB` |
| 25 km Ulusal Araştırma Grid'i | `~1.255` | `0,41 GiB` | `~0,16 GiB` | `12,3 GiB` | `~4,9 GiB` | `~0,20 GiB` |
| 10 km Ulusal Araştırma Grid'i | `~7.835` | `2,56 GiB` | `~1,02 GiB` | `76,8 GiB` | `~30,7 GiB` | `~1,28 GiB` |
| 5 km Bölgesel Araştırma Grid'i | `~31.340` | `10,23 GiB` | `~4,09 GiB` | `307,1 GiB` | `~122,8 GiB` | `~5,12 GiB` |

---

## 2. İstek Sayısı, İşleme Süresi, Pik Bellek ve Checkpoint Stratejisi

- **1991–2020 Klimatoloji Baseline (MET-3):**
  - **Önerilen Birincil Yol:** CDS ERA5 Single Levels (`0,25°`) aylık paketler (`360 ay × 2–3 değişken grubu = ~720–1.080 CDS isteği`, sıkıştırılmış `~8,3 GiB`, günlük özet `~0,35 GiB`). Wildfire Phase 4A'da doğrulanan atomik JSON checkpoint + SHA-256 manifest + sınırlı 2–4 eşzamanlı CDS worker mimarisi yeniden kullanılabilir.
  - **Open-Meteo Ücretsiz Tier Sınırı:** 1.350 hücre × 30 yıl için Open-Meteo `10.000 çağrı/gün` kotası verimsiz ve ticari dışı sınırlıdır; 30 yıllık ulusal klimatoloji için doğrudan **Copernicus CDS NetCDF** kullanılmalıdır.
- **Yakın Dönem Araştırma Arşivi (2021–2025, 5 yıl):**
  - Native ERA5 `0,25°` saatlik 10 değişken: `~1,4 GiB` sıkıştırılmış (`~60 ay`).
  - Native ERA5-Land `0,1°` saatlik 10 değişken: `~5,5 GiB` sıkıştırılmış (`~60 ay`).
  - NOAA GFS `0,25°` AWS `.idx` byte-range (Wildfire `pkg-02` ölçümüne göre Türkiye ölçeğinde): tekil günlük döngü (4 lead) `~15–25 MiB` → 5 yıl hedefli olay/sezon altkümesi `~15–40 GiB` transfer, işlenmiş sıkıştırılmış özet `<1 GiB`.
- **CPU ve Bellek Kısıtı (Yerel Geliştirme):** Aylık dilimleme (chunking) ile tekil işleme adımında pik RAM `< 1,5 GiB` (`<= 2` CPU thread) altında tutulur; geçici disk temizliği her ay sonunda yapılır.
