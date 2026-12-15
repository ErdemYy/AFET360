# AFET360 — FL-3 Mekânsal-Zamansal Taşkın Analizi Raporu

**Tarih:** 14 Aralık 2026  
**Çıktı Sınıfları:** `DESCRIPTIVE_SPATIOTEMPORAL_ANALYSIS` ve `EXPLORATORY_CLUSTERING`  
**Önemli Uyarı:** Bu analiz tarihsel kayıtların betimleyici ve keşifsel özetidir; fiziksel taşkın olasılığı, su derinliği veya gerçek zamanlı tahmin değildir.

---

## 1. Keşifsel Mekânsal Kümeleme (`HAVERSINE_DBSCAN`, `eps_km = 120`, `min_samples = 3`)

`scripts/flood_fl3_analyze.py` üzerinden 63 gerçek Türkiye taşkın kaydının temsili konumları üzerinde yürütülen Haversine-metrik DBSCAN analizi **7 tarihsel yoğunlaşma kümesi** (`57` kümelenmiş kayıt, `6` izole gürültü kaydı) tespit etmiştir:

| Küme ID | Bölgesel Konum (Yaklaşık Merkez WGS84) | Kayıt Sayısı | Yıl Aralığı | Olay Türü Dağılımı |
| --- | --- | ---: | --- | --- |
| `3` | Marmara & Batı Karadeniz (`29.63°E, 41.07°N`) | **16** | 1988–2023 | 10 Riverine, 6 Flash |
| `2` | Orta & Doğu Karadeniz (`38.06°E, 40.74°N`) | **15** | 1990–2023 | 8 Riverine, 7 Flash |
| `5` | Kuzey/Orta Ege (`27.53°E, 38.88°N`) | **11** | 1995–2021 | 6 Riverine, 5 Flash |
| `6` | Doğu Anadolu / Van–Muş (`42.41°E, 39.23°N`) | **5** | 1997–2007 | 4 Riverine, 1 Flash |
| `1` | Fırat / Malatya–Elazığ (`38.97°E, 38.06°N`) | **4** | 1990–2023 | 3 Riverine, 1 Flash |
| `0` | Güneydoğu / Dicle (`42.19°E, 37.43°N`) | **3** | 1988–2007 | 2 Riverine, 1 Flash |
| `4` | Çukurova / Seyhan–Ceyhan (`35.85°E, 36.62°N`) | **3** | 1992–2001 | 3 Riverine |

---

## 2. Zamansal ve Mevsimsel Örüntü (`1988–2023`)

- İki belirgin mevsimsel tepe gözlenmektedir: **Kış/Aralık–Mart** (Aralık `9`, Mart `5`) kıyı/akarsu taşkınları ve **Yaz/Mayıs–Ağustos** (Haziran `8`, Temmuz `8`, Ağustos `7`, Mayıs `6`) konvektif/orografik ani seller.
- Bu dağılım küresel derleme (DFO) ve CEMS aktivasyon eşiği yanlılığı taşır; küçük yerel taşkınlar eksik temsil edilmektedir.


---

> [!CAUTION]
> **FL-3R Düzeltme Notu (2026-12-15, Revizyon `FL-3R-v1`):**
> Bu rapordaki eski **7 küme / 57 kümelenmiş / 6 gürültü** sonucu **`SUPERSEDED — COARSE REPRESENTATIVE POINT ARTIFACT`** olarak işaretlenmiştir. 61 kaba DFO bölgesel çokgeninin (`COARSE_REGION`) `ST_PointOnSurface` ile noktaya çevrilmesi fiziksel taşkın sıcak noktası oluşturmaz.
> Düzeltilmiş FL-3R sonucu: `EXACT_POINT = 0`, `APPROXIMATE_POINT = 2 < min_samples=3` → **`CLUSTERING_NOT_RUN` (`INSUFFICIENT_PRECISE_LOCATIONS`)**. Ayrıntılar: `docs/reports/FL_3R_SPATIAL_PRECISION_ANALYSIS_REPORT.md`.
