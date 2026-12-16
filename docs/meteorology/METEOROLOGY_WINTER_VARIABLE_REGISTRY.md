# AFET360 — MET-7 Kış Meteorolojisi, Sis ve Atmosferik Toz Değişken Sicili

**Tarih:** 2026-12-16 | **Kod Kaynakları:** `winter_hazards.py`, `atmospheric_dust.py`

## 1. Kar & Kriyosfer Değişkenleri
| Değişken | Ham Birim | Normalize Birim | Fiziksel Sınır |
|---|---|---|---|
| `SNOW` (GHCN-Daily) | mm | cm | Günlük yeni kar yağışı; Türkiye 59-istasyon arşivinde `0/59` (`NOT_AVAILABLE`). SWE değildir. |
| `SNWD` (GHCN-Daily) | mm | cm | Gözlem anındaki toplam kar örtüsü derinliği (`43/59` istasyon). Farkı günlük kar yağışı değildir. |
| `SWE` / `snow_density` | mm / kg/m³ | mm / kg/m³ | Doğrudan ölçüm yok -> `NULL`; varsayılan yoğunlukla `SNWD`'den üretilmez. |

## 2. Görüş, Sis ve Present-Weather Değişkenleri
| Değişken | Kod Sistemi / Birim | Fiziksel Sınır |
|---|---|---|
| `VIS` (ISD) | m (`999999` eksik, `>=30000` sansürlü) | Tek başına sis/tipi/toz nedeni çıkarmaz. |
| `MW1..MW2` | `WMO_4677_MANUAL_MW` | Manuel mevcut hava (`66/67` = donan yağmur, `48/49` = donan sis, `06/07` = toz). |
| `AW1` | `WMO_4680_AUTOMATED_AW` | Otomatik mevcut hava (`67` = karla karışık yağmur, `35` = donan sis). `MW` ile karıştırılmaz! |
| `dewpoint_depression` | `T - Td` (°C) | $\le 2\,^\circ\text{C}$ sis ortamıdır, gözlem değildir; $T_d > T$ QC çatışmasıdır. |
| `wet_bulb_stull` | °C (`T∈[-20,50]`, `RH∈[5,99]%`) | Deniz seviyesi basıncı varsayımı; kuru termometre $0\,^\circ\text{C}$ ile eşit değildir. |

## 3. Atmosferik Mineral Toz Değişkenleri (11 Değişken)
`dust_aerosol_optical_depth_550nm` (boyutsuz, mineral toz spesifik), `total_aerosol_optical_depth_550nm` (boyutsuz, toplam aerosol), `surface_mineral_dust_concentration` ($\mu\text{g/m}^3$), `dust_aerosol_mixing_ratio` ($\text{kg/kg}$), `dust_aerosol_size_bin_mass` ($\text{kg/kg}$), `vertically_integrated_dust_mass` ($\text{kg/m}^2$ — asla $\mu\text{g/m}^3$'e çevrilmez!), `pm10`, `pm25`, `horizontal_visibility`, `wind_uv`, `relative_humidity`.
