# AFET360 — ESHM20 Sayısal Tehlike Ürün Envanteri (3×2 Matris, EQ-BE3)

- **Model:** `European Seismic hazard Model 2020 (ESHM20)` (`model_id = 81`, `ESHM20-v2021-EFEHR-API-v1.0.0`)
- **Referans Zemin Koşulu:** **`rock_vs30_800ms-1` (`Vs30 = 800 m/s`, EC8 Site Class A)** — doğrudan kaynak payload'ından doğrulandı.
- **Birim:** `g` (yerçekimi ivmesi)

## 1. 3×2 Sayısal Ürün Matrisi (Harita / Izgara + Eğri Kapsamı)

| Ölçüt (IMT) | Dönüş Periyodu (Nominal / Gerçek Poisson) | Yıllık Aşılma Olasılığı (`timespan=1`) | 50 Yıllık Aşılma Olasılığı | Izgara / COG Harita Durumu | Sayısal Eğri Durumu (`12` konum / `14` düğüm) |
| --- | --- | ---: | ---: | --- | --- |
| `PGA` | `475` yıl (`475.01` yıl) | `0.002103` | `10.000%` | **`VERIFIED_AVAILABLE`** (`3.082` Ege, `792` Muğla hücre) | **`VERIFIED_AVAILABLE`** (`84` eğri: mean + 5 kantil) |
| `PGA` | `2475` yıl nominal (**`2499.51`** yıl gerçek) | `0.000399999` | `1.980%` | **`VERIFIED_AVAILABLE`** (`3.082` Ege, `792` Muğla hücre) | **`VERIFIED_AVAILABLE`** (`84` eğri: mean + 5 kantil) |
| `SA(0.20s)` | `475` yıl (`475.01` yıl) | `0.002103` | `10.000%` | **`VERIFIED_AVAILABLE`** (`3.082` Ege, `792` Muğla hücre) | **`VERIFIED_AVAILABLE`** (`84` eğri: mean + 5 kantil) |
| `SA(0.20s)` | `2475` yıl nominal (**`2499.51`** yıl gerçek) | `0.000399999` | `1.980%` | **`VERIFIED_AVAILABLE`** (`3.082` Ege, `792` Muğla hücre) | **`VERIFIED_AVAILABLE`** (`84` eğri: mean + 5 kantil) |
| `SA(1.00s)` | `475` yıl (`475.01` yıl) | `0.002103` | `10.000%` | **`BLOCKED`** (ETH Zürich `/v1/maps/area` sunucu zaman aşımı/5xx) | **`VERIFIED_AVAILABLE`** (`84` eğri: mean + 5 kantil) |
| `SA(1.00s)` | `2475` yıl nominal (**`2499.51`** yıl gerçek) | `0.000399999` | `1.980%` | **`BLOCKED`** (ETH Zürich `/v1/maps/area` sunucu zaman aşımı/5xx) | **`VERIFIED_AVAILABLE`** (`84` eğri: mean + 5 kantil) |

## 2. Doğrulanmış COG Raster Özeti (`8` dosya, `EPSG:4326`, `0.1°` yerli çözünürlük)

| Ürün Anahtarı | Boyut | Geçerli / Toplam Hücre | Min (`g`) | Maks (`g`) | Ort (`g`) | COG SHA-256 (ilk 16) |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| `eshm20_pga_475yr_rock800_mean__aegean` | `65×56` | `3.082 / 3.640` | `0.101208` | `0.660868` | `0.292550` | `f4fac3f019b64f69` |
| `eshm20_pga_475yr_rock800_mean__mugla_offshore` | `37×23` | `792 / 851` | `0.165729` | `0.603435` | `0.319603` | `7cbad31259667a69` |
| `eshm20_pga_2475yr_rock800_mean__aegean` | `65×56` | `3.082 / 3.640` | `0.215817` | `1.311124` | `0.592319` | `fa9167418dcc8ace` |
| `eshm20_pga_2475yr_rock800_mean__mugla_offshore` | `37×23` | `792 / 851` | `0.317224` | `1.240016` | `0.642722` | `1c87b757654f769e` |
| `eshm20_sa_0_2s_475yr_rock800_mean__aegean` | `65×56` | `3.082 / 3.640` | `0.245419` | `1.660696` | `0.723311` | `1a9a40fcba8f0fe5` |
| `eshm20_sa_0_2s_475yr_rock800_mean__mugla_offshore` | `37×23` | `792 / 851` | `0.411454` | `1.536541` | `0.780449` | `b72fdc9afa7f9a21` |
| `eshm20_sa_0_2s_2475yr_rock800_mean__aegean` | `65×56` | `3.082 / 3.640` | `0.530463` | `3.520931` | `1.490381` | `d4674db67b87924e` |
| `eshm20_sa_0_2s_2475yr_rock800_mean__mugla_offshore` | `37×23` | `792 / 851` | `0.797042` | `3.287353` | `1.592363` | `0db8e79f80a3120c` |

> **Önemli Bilimsel Not:** Eksik `SA(1.00s)` ızgara haritaları uydurulmaz; ilgili satırlar `BLOCKED` olarak kalır. `NoData (-9999.0)` kesinlikle sıfır tehlike değildir.
