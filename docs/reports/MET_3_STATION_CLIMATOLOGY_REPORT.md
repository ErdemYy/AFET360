# AFET360 — MET-3 İstasyon Klimatolojisi ve WMO-No.1203 Hazırlık Raporu

**Kapsam:** Türkiye'deki **59/59** NOAA GHCN-Daily istasyonu (`14` MET-1 yeniden kullanım + `45` yeni indirme, `177` istasyon×değişken serisi: `TMAX`, `TMIN`, `PRCP`).  
**Sabitler:** `baseline_frozen=false`, `homogenization_applied=false`.

## 1. WMO-No. 1203 vs AFET360 Konservatif Hazırlık Karşılaştırması (`1991–2020`)
| Kriter | Önceki MET-1 Pilotu (`14` istasyon) | MET-3 Ulusal GHCN (`59` istasyon, `177` seri) |
| :--- | ---: | ---: |
| **WMO-No. 1203 Uygunluk** (`<=10` eksik gün & `<=4` ardışık eksik gün/ay, her ay `>=24/30` yıl) | Ölçülmedi | **`9 / 177` seri** |
| **AFET360 Konservatif Kriter** (`>=350` gün/yıl & `>=24/30` tam yıl) | `0 / 42` seri | **`0 / 177` seri** |

## 2. En Yüksek `1991–2020` Kapsamına Sahip Öne Çıkan İstasyon Serileri
| İstasyon ID | Ad | Değişken | 1991–2020 Geçerli Gün | Tam Ay (`/360`) | WMO-No.1203 | AFET360 | 2021–2025 Gün |
| :--- | :--- | :--- | ---: | ---: | :--- | :--- | ---: |
| `TUM00017292` | MUGLA | `TMAX` | `10.183` | `345` | **EVET** | Hayır (`16/30`) | `1.769` |
| `TUM00017370` | ISKENDERUN | `TMIN` | `9.575` | `355` | **EVET** | Hayır (`0/30`) | `1.488` |
| `TUM00017070` | BOLU | `TMAX` | `9.454` | `320` | **EVET** | Hayır (`8/30`) | `1.739` |
| `TUM00017292` | MUGLA | `TMIN` | `9.166` | `345` | **EVET** | Hayır (`0/30`) | `1.553` |
| `TUM00017292` | MUGLA | `PRCP` | `9.031` | `311` | **EVET** | Hayır (`4/30`) | `1.612` |
| `TUM00017370` | ISKENDERUN | `TMAX` | `9.012` | `304` | **EVET** | Hayır (`9/30`) | `693` |
| `TUM00017084` | CORUM | `TMAX` | `8.994` | `297` | **EVET** | Hayır (`9/30`) | `1.748` |
| `TUM00017260` | OGUZELI | `PRCP` | `8.989` | `312` | **EVET** | Hayır (`14/30`) | `1.604` |

**Bilimsel Sonuç:** Açık GHCN-Daily Türkiye arşivinde 59 istasyonun tamamı indirildiğinde bile yalnızca `9/177` seri WMO-No. 1203 normallerini karşılar; homojenizasyon uygulanmamıştır. Ulusal kesintisiz `1991–2020` ızgara klimatolojisi için CDS ERA5 Daily Statistics (`10.24381/cds.4991cf48`) zorunludur.
