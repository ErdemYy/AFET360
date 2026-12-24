# AFET360 — DROUGHT-5 Uydu QA/QC ve COG Overview Denetim Raporu

## 1. Kritik COG Overview Bulgusu

- Planetary Computer `modis-13A1-061` COG dosyalarının `overview_level=2` okumasında kategorik `pixel_reliability` değerlerinin `[0..7]` aralığına taşarak bozulduğu ve NDVI değerlerinin `[-32768, 32767]` taşma ürettiği tespit edildi.
- Bu nedenle DROUGHT-5 genelinde **yalnızca native çözünürlük (`overview_level=None`)** okuması zorunlu kılındı.

## 2. MODIS Collection 6.1 QA Politikası

- `MOD13A1.061`: `scale=0.0001`, `fill=-3000`, geçerli aralık `[-2000, 10000]`; `pixel_reliability` `0` (Good) ve `1` (Marginal) kabul, `2` (Snow/Ice) ve `3` (Cloudy) `NaN` olarak maskelendi (asla `0` ile doldurulmadı). Geçerli negatif NDVI korunur ve ayrı sayılır.
- `MOD11A2.061`: `scale=0.02 K`, `degC = K - 273.15`, `fill=0`, geçerli `[7500, 65535]`, 8-bit `QC_Day`/`QC_Night` bitmask ayrıştırıldı (`<= 3K` hata bayrağı).

## 3. Çoklu Bölge ve Mevsim QA Özeti (2024-01 Kış Kontrolü & 2024-07 / 2025-07 Yaz)

| Bölge | Dönem | Geçerli VI Oranı | Bulut Oranı | Kar/Buz Oranı | Ortalama NDVI | Ortalama LST Gündüz (°C) |
|---|---|---|---|---|---|---|
| `TR_CUKUROVA` | `2024-07` | 0.9616 | 0.0384 | 0.0000 | 0.4922 | 37.20 |
| `TR_CUKUROVA` | `2025-07` | 1.0000 | 0.0000 | 0.0000 | 0.4918 | 37.44 |
| `TR_HARRAN_OVASI` | `2024-07` | 1.0000 | 0.0000 | 0.0000 | 0.4978 | 40.34 |
| `TR_HARRAN_OVASI` | `2025-07` | 1.0000 | 0.0000 | 0.0000 | 0.3170 | 42.44 |
| `TR_KONYA_OVASI` | `2024-01` | 0.7595 | 0.2405 | 0.0000 | 0.2714 | 5.81 |
| `TR_KONYA_OVASI` | `2024-07` | 0.8374 | 0.1626 | 0.0000 | 0.3152 | 39.75 |
| `TR_KONYA_OVASI` | `2025-07` | 0.8401 | 0.1599 | 0.0000 | 0.2885 | 35.51 |
| `TR_RIZE` | `2024-01` | 0.7557 | 0.0391 | 0.0051 | 0.6975 | 10.89 |
| `TR_RIZE` | `2024-07` | 0.7014 | 0.0922 | 0.0000 | 0.8203 | 27.57 |
| `TR_RIZE` | `2025-07` | 0.7973 | 0.0000 | 0.0000 | 0.8140 | 26.98 |
| `TR_TRAKYA` | `2024-07` | 0.9890 | 0.0110 | 0.0000 | 0.3914 | 38.41 |
| `TR_TRAKYA` | `2025-07` | 1.0000 | 0.0000 | 0.0000 | 0.3920 | 35.97 |
