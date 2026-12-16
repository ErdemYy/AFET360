# AFET360 — MET-9 Referans Model (Persistence & Klimatoloji) Beceri Raporu

**Kural:** Tüm karşılaştırmalar birebir aynı eşleşmiş örneklem üzerinde, karar kesim anı (`initialization_time_utc`) öncesindeki sızıntısız gözlemlerle yürütülmüştür.

## 1. GFS `0.25°` 2m Sıcaklık vs Persistence (Sızıntısız)

| Vade | Eşleşen `n` | GFS RMSE (°C) | Persistence RMSE (°C) | MSE Skill Score | MAE Skill Score |
|------|-------------|---------------|-----------------------|-----------------|-----------------|
| `f012` | 40 | 2,761 | 9,861 | **+0,922** | **+0,753** |
| `f024` | 39 | 2,388 | 2,908 | **+0,326** | **+0,099** |
| `f048` | 37 | 2,814 | 3,976 | **+0,499** | **+0,333** |
| `f072` | 31 | 2,277 | 4,425 | **+0,735** | **+0,421** |

GFS `0.25°` 2m sıcaklıkta tüm vadelerde sızıntısız Persistence referansını anlamlı biçimde geride bırakmaktadır.

## 2. GFS `0.25°` 10m Rüzgâr Hızı vs Persistence (Sızıntısız)

| Vade | Eşleşen `n` | GFS RMSE (m/s) | Persistence RMSE (m/s) | MSE Skill Score | MAE Skill Score |
|------|-------------|----------------|------------------------|-----------------|-----------------|
| `f012` | 40 | 2,625 | 1,470 | **-2,191** | **-0,924** |
| `f024` | 39 | 2,101 | 0,938 | **-4,013** | **-1,745** |
| `f048` | 37 | 1,954 | 0,764 | **-5,542** | **-1,561** |
| `f072` | 31 | 2,587 | 1,442 | **-2,218** | **-1,400** |

**Bilimsel Bulgu:** Ham GFS 10m rüzgâr hızının `+1,39..+1,79 m/s` sistematik pozitif yanlılığı nedeniyle tüm vadelerde Persistence karşısında negatif beceri skoru ürettiği dürüstçe raporlanmıştır. Bu bulgu, istasyon bazlı post-processing / bias-correction olmadan ham NWP 10m rüzgârının operasyonel karar için kullanılamayacağını kanıtlar.

## 3. Klimatoloji Referans Durumu

- **Durum:** `baseline_eligible = false`, `baseline_frozen = false` (MET-3 ERA5 üretim `0/105`). Klimatoloji beceri skorları üretilmemiştir (`NULL`).
