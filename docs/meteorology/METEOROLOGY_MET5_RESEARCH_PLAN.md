# AFET360 — MET-5 Şiddetli Yağış, Konvektif Fırtına ve Rüzgâr Araştırma Planı

**Durum:** Hazırlık planı (kullanıcı açık onayı olmadan MET-5 uygulamasına geçilmez; bu fazda yeni geniş veri edinimi yapılmamıştır).

## 1. Mevcut Verilerin Yeniden Kullanımı
- **Günlük Yağış (GHCN-Daily, 59 istasyon):** MET-3R'de güncellenen `Rx1day`, `Rx5day`, `R95p`, `R99p`, `CDD`, `CWD` QA sonuçları ve WMO-No.1203 sıfır-eksik-gün aylık toplam kuralı (`0/59` PRCP serisi tam WMO aylık toplam koşulunu sağlar) doğrudan devralınacaktır.
- **Saatlik Rüzgâr ve Yağış (NOAA ISD / Global Hourly):** MET-1R'de alan-bazlı QC (`interpret_isd_quality_code`, `9` fail-closed) ve çakışmasız yağış penceresi toplama motoru (`station_normalization.py`) yeniden kullanılacaktır.

## 2. Ürün ve Değişken Ayrımı (Kritik Bilimsel Sınırlar)
- **Saatlik Ekstrem Yağış**, **Günlük Yağış Birikimi (`Rx1day`/`Rx5day`)** ve **İstasyon Rüzgâr Hamlesi (Wind Gust)** ayrı araştırma ürünleridir; birbirine dönüştürülmez.
- **ERA5 Rüzgâr Değişkenleri Mevcut Çekirdek Manifestte Yoktur:** MET-3/MET-3R'deki 105 mantıksal ERA5 paketi yalnızca `2m_temperature` (`daily_maximum`, `daily_minimum`) ve `total_precipitation` (`daily_sum`) içerir. `10m_wind_gust_since_previous_post_processing` veya `10m_u/v_component_of_wind` için MET-5 aşamasında ayrı bütçe onayı ve ayrı manifest gereklidir.
- **Taşkın / Heyelan Ayrımı:** Şiddetli yağış göstergeleri (`Rx1day`/`Rx5day`/`R95p`) tek başına gözlenmiş taşkın derinliği veya heyelan oluşumu anlamına gelmez; yalnızca Flood/Landslide modülleri için meteorolojik tetikleyici girdisi sağlar.
