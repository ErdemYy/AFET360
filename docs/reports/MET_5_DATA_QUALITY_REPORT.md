# AFET360 — MET-5 Veri Kalitesi, Kaynak Bütçesi ve Kapsam Raporu

**Tarih:** 2026-12-16  
**Yeniden Kullanılan Gerçek Arşivler:** 59 GHCN-Daily istasyon CSV (`1991–2025`), 7 ISD Global Hourly istasyonu / `14` dosya (`2023–2024`), 1 doğrulanmış ERA5 smoke asset (`smoke_tmax_2024_07.nc`). Yeni geniş veri indirmesi: **`0 B`**.

## 1. Gerçek Çalıştırma Kaynak Ölçümü
- **Süre:** `292,33 s` (59 GHCN + 14 ISD tam geçiş).
- **Peak Traced Bellek:** `234,84 MiB` (`<< 2 GiB` sınır içi).
- **Yeni Dış Transfer:** `0 B` (`<= 10 MiB` sınır içi; MET-3 kalıcı defteri `75.273.766 B` korundu).
- **Yeni İşlenmiş Çıktı (`.local/research/meteorology/met5/`):** `< 100 KiB` (`<< 512 MiB` sınır içi, Git dışı).

## 2. Veri Kalitesi Bulguları
- **GHCN PRCP (`2021–2025`):** Yalnız `8 / 295` istasyon-yılı strict tam (`<=15/yıl` & `<=3/ay`); eksik günler sıfırlanmadı.
- **ISD Sub-Daily Yağış:** 7/7 istasyonda doğal en küçük aralık `6h` (`1h` ve `3h` `NOT_AVAILABLE`); örtüşen aralıklar toplanmadı.
- **ISD Rüzgâr & Hamle:** `55.120` geçerli rüzgâr, `4.097` geçerli `OC1` hamle, `0` `gust < sustained` çatışması; `1991–2025` GHCN günlük kapsamıyla `2023–2024` ISD saatlik kapsamı kesinlikle birbirine karıştırılmadı.
