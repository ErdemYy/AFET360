# AFET360 — AVALANCHE-4 Kar Klimatolojik Zarfı Raporu (AV-3R Yeniden Kullanımı)

**Tarih:** 27 Aralık 2026 · **Kaynak Revizyon:** `av3r_conservative_v2` (`8258` geçerli Türkiye ERA5-Land hücresi, `0 B` ek transfer)

## 1. Yöntem ve Bilimsel Sınırlar

- AV-3R 1991–2020 ERA5-Land JFM ortalama SWE (mm) alanı `30 m` DEM piksellerine en yakın geçerli hücre bağlamı olarak eşlenmiştir (`swe_zero=2 mm`, `swe_full=35 mm`; duyarlılık `10 mm` ve `50 mm`).
- **Korumalar:**
  - Aylık SWE verisi günlük kar stabilitesi değildir.
  - Kaba `~9 km` ERA5-Land hücresini `30 m` DEM üzerine eşlemek fiziksel kar downscaling modeli değildir.
  - Kar verisi yokluğu gerçek kar yokluğu olarak kabul edilmez (`NaN -> UNASSESSED`).
- **19 Pafta Kar Bağlamı Etkisi:** Yalnız arazi çok değişkenli aday alanı (`Senaryo B`: `29530.08 km²`) kar klimatolojik zarfı eklendiğinde (`Senaryo D`: `48669.51 km²`) düşük irtifa/Akdeniz kar almayan dik yamaçları ayırarak daralmıştır.
