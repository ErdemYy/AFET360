# AFET360 — MET-5 Çok Süreli Yağış Birikimi (1s–72s) Raporu

**Tarih:** 2026-12-16  
**Veri Kaynağı:** 7 Türkiye NOAA ISD Global Hourly istasyonu (`14` istasyon-yılı, `2023–2024`, AA1–AA4 aralık kayıtları).  
**Temel Kural:** Çakışan aralıklar asla toplanmaz (`CONFLICTING_OVERLAP`); 6 saatlik/12 saatlik birikimler bölünerek sahte 1s/3s yağış üretilmez; yalnızca `COMPLETE` pencereler `strict_complete_max_mm` verir.

## 1. İstasyon Bazlı Çok Süreli `COMPLETE` Maksimum Birikimler (mm)

| ISD İstasyon | `1h` | `3h` | `6h` (tam pencere) | `12h` (tam pencere) | `24h` (tam pencere) | `48h` (tam pencere) | `72h` (tam pencere) |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `17020099999` | `NOT_AVAILABLE` | `NOT_AVAILABLE` | `46,0` (`813`) | `61,0` (`576`) | `5,0` (`10`) | `PARTIAL` | `PARTIAL` |
| `17046099999` | `NOT_AVAILABLE` | `NOT_AVAILABLE` | `14,0` (`815`) | `25,0` (`571`) | `0,0` (`2`) | `PARTIAL` | `PARTIAL` |
| `17050099999` | `NOT_AVAILABLE` | `NOT_AVAILABLE` | `27,0` (`305`) | `17,0` (`81`) | `23,6` (`93`) | `38,4` (`31`) | `18,4` (`9`) |
| `17080099999` | `NOT_AVAILABLE` | `NOT_AVAILABLE` | `12,0` (`505`) | `22,0` (`641`) | `6,0` (`28`) | `4,0` (`2`) | `PARTIAL` |
| `17098199999` | `NOT_AVAILABLE` | `NOT_AVAILABLE` | `NOT_AVAILABLE` | `NOT_AVAILABLE` | `NOT_AVAILABLE` | `NOT_AVAILABLE` | `NOT_AVAILABLE` |
| `17155099999` | `NOT_AVAILABLE` | `NOT_AVAILABLE` | `14,0` (`550`) | `47,0` (`548`) | `100,0` (`35`) | `100,1` (`11`) | `118,6` (`5`) |
| `17238099999` | `NOT_AVAILABLE` | `NOT_AVAILABLE` | `16,0` (`651`) | `43,0` (`425`) | `16,4` (`23`) | `4,8` (`8`) | `5,2` (`4`) |

- **Kritik Bilimsel Bulgu:** 7/7 ISD istasyonunda en küçük doğal gözlem aralığı `6h` olduğundan `1h` ve `3h` birikimleri dürüstçe `NOT_AVAILABLE` bırakılmıştır. Kayan pencereler bağımsız fiziksel yağış olayları değildir.
