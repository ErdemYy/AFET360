# AFET360 — MET-3 `1991–2020` Klimatoloji ve Ekstrem İndeks Edinim Planı

**Durum:** Hazırlık planı (MET-3 toplu veri edinimi başlatılmamıştır; `baseline_frozen=false`; `1991–2020` referans dönemi ile `2021–2025` değerlendirme dönemi ayrı tasarlanır).

## 1. Beş Edinim Seçeneğinin Karşılaştırması
| Seçenek | Veri Kaynağı | Çözünürlük / Semantik | 30 Yıl (`1991–2020`) + 5 Yıl (`2021–2025`) Tahmini Transfer | Disk / RAM / CPU | Bilimsel Değerlendirme |
| --- | --- | --- | ---: | --- | --- |
| **A. Genişletilmiş GHCN İstasyonları** | NOAA GHCN-Daily (`CC0 1.0`) | Noktasal günlük yerel gözlem günü | `~60–80 MiB` (59 Türkiye istasyonunun tamamı) | `<100 MiB` / `<512 MiB` RAM | MET-1 pilotunda `0/42` seri WMO `>=24/30` tam yıl şartını sağladı; tek başına ulusal baseline için eksik |
| **B. CDS ERA5 Günlük İstatistikleri (Önerilen Birincil)** | `derived-era5-single-levels-daily-statistics` (`DOI: 10.24381/cds.4991cf48`) | `0,25°`, UTC günlük `daily_max`/`daily_min`/`daily_sum` (`1.467` hücre) | **`~0,35–0,60 GiB`** (saatlik `~8,3 GiB`'a kıyasla ~20× tasarruf!) | `<1 GiB` / `<1 GiB` RAM / `<=2` thread | 1991–2020 `%100` kesintisiz; `TXx`, `TNn`, `TX90p`, `TN10p`, `WSDI`, `CSDI`, `Rx1day`, `Rx5day`, `R95p`, `R99p`, `CDD`, `CWD`, `FD`, `ID`, `TR`, `gust` için ideal |
| **C. CDS ERA5-Land Günlük İstatistikleri** | CDS ERA5-Land (`0,1°`) | `0,1°` kara yüzeyi (`~8.400` hücre; CAPE/gust yok) | `~1,5–2,5 GiB` günlük özet | `<3 GiB` / `<1,5 GiB` RAM | Yüksek orografik vadi/kara sıcaklık ve kar araştırması için tamamlayıcı |
| **D. Bölgesel Native-Grid Pilot** | CDS ERA5 günlük (2–3 iklim bölgesi) | `0,25°` altküme | `~100–150 MiB` | `<250 MiB` | İlk MET-3 doğrulama smoke testi için en düşük maliyetli seçenek |
| **E. İzinli Resmî İstasyon Klimatolojisi** | MGM MEVBİS (`PURCHASE_REQUIRED`) | Ulusal yüksek yoğunluklu istasyon ağı | Kurumsal talep boyutuna bağlı | `<2 GiB` | Altın standart bağımsız yer gerçeği; lisans/satın alma onayı bekler |

## 2. Önerilen MET-3 Yürütme Stratejisi
1. **Aşama 3A (Hafif Başlangıç):** Seçenek B (`derived-era5-single-levels-daily-statistics`, `DOI: 10.24381/cds.4991cf48`) üzerinden yıllık parçalı (`chunked`) çekimle `1991–2020` (30 yıl) ve `2021–2025` (5 yıl) ulusal Türkiye günlük serilerini ayrı manifestlerle edin (`~0,5 GiB`, pik RAM `<1 GiB`).
2. **Aşama 3B (Bağımsız Kıyas):** Seçenek A ile Türkiye'nin tüm `59` açık GHCN-Daily istasyonunu indirip kesintisiz dönem çakışan istasyonlarda ERA5 günlük ekstrem sapmasını bağımsız olarak ölç.
3. **Kullanıcı Onay Kapısı:** `1991–2020` baseline ve sabit/yüzdelik eşikler kullanıcı incelemesi olmadan dondurulmayacaktır.
