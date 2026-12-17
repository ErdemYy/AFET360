# AFET360 — MET-9 Deterministik Tahmin Doğrulama Raporu (NOAA GFS `0.25°`)

**Kapsam:** `HISTORICAL_ARCHIVE_VERIFICATION` (`strict_as_of_eligible = false`)  
**Dönem:** 2023–2024 (16 mevsimsel katmanlı başlatma günü, 00Z)  
**İstasyonlar:** 7 NOAA ISD Türkiye istasyonu (Bartın, Ardahan, Edirne, Çankırı, Siirt, Kütahya, Burdur)

## 1. 2m Sıcaklık (`temperature_2m`, °C) — Vadeye Göre Performans

| Vade | Eşleşme (`n`) | Bias (°C) | MAE (°C) | RMSE (°C) | MedAE (°C) | Hata Std (°C) | Pearson `r` |
|------|---------------|-----------|----------|-----------|------------|---------------|-------------|
| `f012` (12Z) | 111 | -2,441 | 2,724 | 3,373 | 2,318 | 2,338 | 0,978 |
| `f024` (00Z) | 41 | +0,458 | 1,973 | 2,520 | 1,736 | 2,508 | 0,933 |
| `f048` (00Z) | 39 | +0,264 | 2,206 | 2,845 | 1,614 | 2,869 | 0,906 |
| `f072` (00Z) | 36 | +0,373 | 2,009 | 2,407 | 1,593 | 2,412 | 0,921 |
| **Tüm Vadeler** | **227** | **-1,007** | **2,386** | **3,003** | **2,034** | **2,836** | **0,965** |

- **Başlatma Günü Blok Bootstrap %95 GA (RMSE, 16 küme, 500 tekrar):** `3,003 °C` (`[2,739, 3,267] °C`).
- **İstasyon Bazlı RMSE:** Kütahya `1,941 °C` (`n=50`), Edirne `2,001 °C` (`n=41`), Siirt `2,358 °C` (`n=16`), Ardahan `2,633 °C` (`n=24`), Burdur `3,204 °C` (`n=55`), Çankırı `3,433 °C` (`n=17`, Bias `-3,052 °C`), Bartın `5,301 °C` (`n=24`, kıyı/kara hücresi temsiliyet farkı).

## 2. 10m Rüzgâr Hızı (`wind_speed_10m`, m/s) — Vadeye Göre Performans

| Vade | Eşleşme (`n`) | Bias (m/s) | MAE (m/s) | RMSE (m/s) | MedAE (m/s) | Hata Std (m/s) | Pearson `r` |
|------|---------------|------------|-----------|------------|-------------|----------------|-------------|
| `f012` (12Z) | 112 | +1,615 | 2,146 | 2,791 | 1,701 | 2,287 | 0,312 |
| `f024` (00Z) | 41 | +1,392 | 1,511 | 2,050 | 1,022 | 1,524 | 0,332 |
| `f048` (00Z) | 39 | +1,532 | 1,554 | 2,080 | 1,356 | 1,426 | 0,400 |
| `f072` (00Z) | 36 | +1,791 | 1,936 | 2,516 | 1,755 | 1,792 | 0,461 |
| **Tüm Vadeler** | **228** | **+1,588** | **1,898** | **2,514** | **1,537** | **1,954** | **0,446** |

- **Başlatma Günü Blok Bootstrap %95 GA (RMSE, 16 küme, 500 tekrar):** `2,514 m/s` (`[2,211, 2,834] m/s`).
- **Bilimsel Yorum:** GFS `0.25°` karmaşık Türkiye topoğrafyası üzerinde 10m rüzgâr hızını tüm vadelerde sistematik olarak `+1,39..+1,79 m/s` fazla tahmin etmektedir. Pearson `r` doğrusal ilişki ölçüsüdür; tahmin hatası metriği değildir.
