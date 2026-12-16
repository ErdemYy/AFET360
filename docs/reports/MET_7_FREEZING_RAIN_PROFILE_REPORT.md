# AFET360 — MET-7 Donan Yağmur ve Yağış Fazı Dikey Profil Raporu

**Tarih:** 2026-12-16 | **Motor:** `evaluate_freezing_rain_profile()` + `compute_stull_wet_bulb_c()` (`met7.freezing_rain_policy.v1`)

## 1. MET-6R Dikey Profil Motorunun Yeniden Kullanımı ve Kütahya 2024-11-26 Vakası
MET-6R `compute_freezing_level_analysis()` tarafından üretilen sıralı `thermal_layers` (`COLD_BELOW_ZERO` / `WARM_ABOVE_ZERO` / `ISOTHERMAL_ZERO`) katmanları doğrudan yeniden kullanılmıştır.
- **Kütahya (`2024-11-26`, 24 saat):** **`2` saat** `FREEZING_RAIN_FAVORABLE_THERMAL_PROFILE` (yüzey $\le 0\,^\circ\text{C}$ üzerinde yükseltilmiş sıcak burun / warm nose) ve **`22` saat** `UNKNOWN_PRECIPITATION_PHASE` olarak sınıflandırılmıştır.
- **Bilimsel Sınır:** Sıcak burun varlığı tek başına doğrulanmış donan yağmur değildir (`is_verified_ground_freezing_rain = false`).

## 2. Gerçek ISD Donan Yağmur Gözlemleri ve Yaş Termometre Sınırı
- Mevcut 14 ISD dosyasında **Kütahya (`17155099999`) `2023-03-13 02:00–04:00Z`** diliminde **3 gerçek WMO 4677 `MW1=66` (hafif donan yağmur)** raporu doğrulanmıştır (`AW1=67` karla karışık yağmur raporlarından kesin olarak ayrılmıştır).
- Yaş termometre sıcaklığı (`Stull 2011` ampirik yaklaşımı) yalnızca `T in [-20, 50] °C` ve `RH in [5, 99]%` aralığında deniz seviyesi basıncı (`~1013,25 hPa`) kısıtıyla hesaplanır; aralık dışında `NOT_VALIDATED_OUT_OF_RANGE` döndürülür. Kuru termometre $0\,^\circ\text{C}$ geçişi asla yaş termometre sıfır yüksekliği olarak kullanılmaz; Bourgouin tam faz sınıflandırması yeterli termodinamik profil olmadığından `NOT_VALIDATED` kalır.
