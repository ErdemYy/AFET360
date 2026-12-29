# AFET360 — MODEL-00 Eksik Verilerin Hedefli Edinim Planı

**Tarih:** 29 Aralık 2026  
**Durum:** **`PLANNED_NOT_STARTED`** — Kullanıcı açık onayı olmadan hiçbir yeni veri edinimi başlatılmaz (`MODEL-00 transfer = 0 B`).  
**Önceliklendirme İlkesi:** Önce birden fazla afet modülüne (özellikle 5–6 afete aynı anda) katkı sağlayan ortak açık veri kaynakları tamamlanır; mevcut disk arşivleri (`~6,3 GiB`) asla yeniden indirilmez.

---

## 1. Önceliklendirilmiş Ortak ve Afete Özel Edinim Planı

| Öncelik | Eksik Veri Kaynağı | Hizmet Ettiği Afetler | Mümkün Kıldığı Bilimsel Ürünler | Resmî Kaynak & Lisans | Değişkenler, Tarih & Çözünürlük | Coğrafi Kapsam | Tahmini Transfer & Disk | Çalışma Ortamı | Mevcut Arşivle Örtüşme & Yeniden İndirme Engeli |
| :---: | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **P1 (En Yüksek)** | **Ulusal 35 Yıllık Günlük ERA5 İstatistikleri** (`derived-era5-single-levels-daily-statistics`) | **6 Afet:** Meteoroloji, Kuraklık (Flash), Sel, Heyelan, Çığ, Orman Yangını | `MET-P1`, `DR-P3`, `FL-P2`, `LS-P3`, `WF-P1/P2` | Copernicus CDS (`DOI: 10.24381/cds.4991cf48`, `CC-BY-4.0`, açık) | `Tmax`, `Tmin`, `PRCP` (+ rüzgâr/çiy noktası), `1991–2025`, günlük, `0,25°` | 81/81 il (Türkiye) | Transfer: **`1,10–1,25 GiB`** · Disk: `~1,8 GiB` | Colab / Kaggle CPU (`notebooks/AFET360_Meteorology_ERA5_Acquisition_Colab.ipynb`) | `smoke_tmax_2024_07.nc` mevcut; resumable manifest ile `0 B` tekrar indirme |
| **P2** | **Ulusal Copernicus DEM GLO-30/90m Türev Paketi** | **5 Afet:** Sel, Heyelan, Çığ, Orman Yangını, Meteoroloji | `FL-P1`, `LS-P2`, `AV-P1`, `WF-P2`, `MET-P1` | Copernicus Open Data (AWS Open Data anonim HTTPS, açık) | Yükseklik, eğim, bakı, eğrilik, HAND, TWI; statik `30m/90m` | 81/81 il (eksik iç/doğu paftalar) | Transfer: **`1,5–2,5 GiB`** · Disk: `~4,0 GiB` | Kaggle CPU (COG & özet üretimi; yerel DB'ye `0` BYTEA) | Muğla (6), Rize (17 COG), Çığ (19), Kıyı (51) **mevcut — tekrar indirilmez** |
| **P3** | **NOAA ISD 71 İl Tam Saatlik Gözlem + Çok-Mevsimli GEFS Arşivi** | **4 Afet:** Meteoroloji, Sel, Heyelan, Orman Yangını | `MET-P2`, `MET-P4`, `LS-P3`, `FL-P2` | NOAA NCEI / AWS Open Data (`Public Domain`, açık) | T2m, Td, rüzgâr, yağış, görüş, present-weather; `2021–2025` saatlik + 1–3y GEFS | 71–78/81 il | Transfer: **`1,5–2,5 GiB`** · Disk: `~3,5 GiB` | Kaggle CPU / Yerel CPU | 7 ISD pilotu (14 istasyon-yıl) ve 16 GFS / 8 GEFS gün **mevcut — atlanır** |
| **P4** | **C3S SEAS5 Mevsimsel Hindcast (Aylık)** | **2 Afet:** Kuraklık, Orman Yangını (mevsimsel yanıcı) | `DR-P2` (C3S EMOS/QM kalibrasyonu) | Copernicus C3S CDS (`CC-BY-4.0`, açık) | Aylık `tp`, `t2m`, `swvl` 1–6 ay lead, 25–51 üye, `1993–2025`, `1,0°` | 81/81 il (Türkiye kutusu) | Transfer: **`1,0–2,5 GiB`** · Disk: `~3,0 GiB` | Kaggle CPU / Colab | `0 B` mevcut (hiç indirilmedi) |
| **P5** | **GloFAS v4 Reanalysis + CEMS Rapid Mapping Türkiye Arşivi** | **2 Afet:** Sel ve Taşkın, Kuraklık (hidrolojik) | `FL-P1`, `FL-P2`, `DR-P4` | Copernicus EWDS / CEMS (`CC-BY-4.0`, açık) | Günlük nehir debisi (`dis24`, `0,05°`, `1991–2025`) + CEMS taşkın poligonları | 81/81 il / 239 HydroBASINS | Transfer: **`1,5–2,5 GiB`** · Disk: `~3,5 GiB` | Kaggle CPU | 2 CEMS olayı mevcut; DFO (`61`) lisans karantinasında kalır |
| **P6** | **TÜİK 81 İl Tarım Verimi + Ulusal MODIS C6.1 + GLiM Açık Litoloji** | **3 Afet:** Kuraklık, Heyelan, Orman Yangını | `DR-P4`, `LS-P1/P2`, `WF-P1` | TÜİK açık tablolar, NASA MODIS (`Open`), GLiM (`CC-BY`) | İl bazlı tahıl verimi (`1991–2025`), 16g NDVI/LST, yüzey litolojisi | 81/81 il | Transfer: **`0,3–0,8 GiB`** · Disk: `~1,2 GiB` | Yerel CPU / Kaggle CPU | 5 MODIS pilotu & WB ulusal seri mevcut — atlanır |
| **P7 (Koşullu)** | **EMODnet Tam Türkiye Kıyı Batimetrisi + 2017/2020 Mareograf Dalga Formları** | **1 Afet:** Tsunami | `TS-P2` (çok-istasyonlu doğrulama) | EMODnet (`CC-BY-4.0`), IOC/PSMSL (`Open`) | `1/16 arc-min` batimetri + 1-dk deniz seviyesi serileri | 28 kıyı ili | Transfer: **`0,15–0,40 GiB`** · Disk: `~0,6 GiB` | Yerel CPU | 4 öncelikli EMODnet havzası (`180 MiB`) mevcut — tekrar indirilmez |
| **P8 (Beklemede)** | **Ulusal VIIRS Genişlemesi** | **1 Afet:** Orman Yangını | `WF-P2` | NASA VIIRS (`Open`) | 375m aktif yangın + swath/bulut maskesi (`2021–2025`) | 81/81 il | Transfer: **`3–8 GiB`** | Kaggle CPU | **WF-DATASET-R2 ve Muğla pilotu bitmeden BAŞLATILMAZ** |

---

## 2. Özet Transfer Bütçesi (Kullanıcı Onayına Bağlı)

- **MODEL-01 Faz 1 (Hemen başlanabilir modeller — `DR-P1`, `EQ-P1/P2`, `LS-P1`, `TS-P1`):** **`0 B` ek transfer**!
- **Ortak Ulusal Çekirdek Paketi (P1 + P2 + P3 — 6 afete doğrudan fayda):** `~4,1–6,25 GiB` (Kaggle/Colab üzerinde indirip işleyerek yerel `66,70 GiB` diski koruma stratejisi).
- **Kurumsal / Lisans Engelli Kaynaklar (AFAD, MGM, DSİ, KOERI, OGM, LiDAR DTM):** Açık indirme bütçesine dâhil edilmemiştir; yasal/kurumsal protokol olmadan `BLOCKED` kalır.
