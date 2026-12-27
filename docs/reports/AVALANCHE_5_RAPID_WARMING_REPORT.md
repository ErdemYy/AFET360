# AFET360 — AVALANCHE-5 Ani Isınma (`ΔT6/12/24`) Araştırma Raporu

**Tarih:** 27 Aralık 2026 · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Yöntem ve Bilimsel Sınırlar

- Gerçek saatlik ERA5-Land `t2m` (`°C`) üzerinden kesin gecikmeli `ΔT6`, `ΔT12` ve `ΔT24` hesaplanmıştır; eksik saatlerde yapay fark üretilmez.
- `t2m_is_not_snow_surface_temperature = true` ve `observed_wet_avalanche_label_generated = false` bayrakları korunmuştur; hızlı ısınma tek başına gözlemlenmiş ıslak çığ etiketi değildir.

## 2. Pilot × Epizot Maksimum `ΔT24` (°C) Sonuçları

| Pilot | `ep_2020_02_winter_storm` | `ep_2022_03_peak_snow_warming` | `ep_2024_02_winter_control` |
| --- | ---: | ---: | ---: |
| `bayburt_uzengili` | **`+12,65 °C`** | `+6,76 °C` | `+6,89 °C` |
| `erzurum_palandoken` | **`+8,02 °C`** | `+6,04 °C` | `+5,95 °C` |
| `hakkari_cilo` | `+6,49 °C` | **`+7,76 °C`** | `+3,92 °C` |
| `rize_kackar` | `+6,18 °C` | `+3,83 °C` | `+6,41 °C` |
| `toroslar_aladaglar` | `+4,98 °C` | `+5,77 °C` | `+4,06 °C` |
| `van_bahcesaray` | `+4,69 °C` | `+5,10 °C` | `+4,47 °C` |
