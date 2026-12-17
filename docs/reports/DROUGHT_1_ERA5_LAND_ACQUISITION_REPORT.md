# AFET360 DROUGHT-1 — ERA5-Land Aylık Gerçek Veri Edinim Raporu

**Resmî CDS Dataset:** `reanalysis-era5-land-monthly-means` (`product_type = monthly_averaged_reanalysis`)  
**BBOX:** `[42.5, 25.5, 35.5, 45.0]` (`71 × 196 = 13.916` BBOX hücresi, `10.524` geçerli kara hücresi, `0,10°` native grid)  
**Tek Eşzamanlı CDS İsteği:** Korundu (`MAX_CONCURRENT_CDS_REQUESTS = 1`, `verify=True`).

## 1. Gerçek Edinilen ve Doğrulanan Paketler (`VERIFIED_COMPLETE`)

| Paket (`asset_id`) | Değişkenler | Dönem | Ay | Boyut (B) | SHA-256 (İlk 16) | Durum |
|---|---|---|---:|---:|---|---|
| `smoke_era5_land_monthly_2024_07` | `tp`, `t2m` | `2024-07` | 1 | `87.360` | `94fd6f392e917125` | `VERIFIED_COMPLETE` |
| `era5_land_group_a_meteorological_1989_1990_warmup` | `tp`, `t2m` | `1989-01..1990-12` | 24 | `1.198.541` | `a7d37d4d8622bd83` | `VERIFIED_COMPLETE` |
| `era5_land_group_a_meteorological_1991_2000_ref1` | `tp`, `t2m` | `1991-01..2000-12` | 120 | `5.838.333` | `404fbbf7dad1739f` | `VERIFIED_COMPLETE` |
| `era5_land_group_a_meteorological_2001_2010_ref2` | `tp`, `t2m` | `2001-01..2010-12` | 120 | `5.859.521` | `57f864717ee87af5` | `VERIFIED_COMPLETE` |
| `era5_land_group_a_meteorological_2011_2020_ref3` | `tp`, `t2m` | `2011-01..2020-12` | 120 | `5.880.615` | `3661ddec2eaa5fde` | `VERIFIED_COMPLETE` |
| `era5_land_group_a_meteorological_2021_2025_eval` | `tp`, `t2m` | `2021-01..2025-12` | 60 | `2.968.842` | `588015b93940fd5c` | `VERIFIED_COMPLETE` |
| **Grup A Toplam (1989–2025 + Smoke)** | **`tp`, `t2m`** | **`1989–2025`** | **444** | **`21.833.212` (`20,82 MiB`)** | **6/6 doğrulandı** | **`VERIFIED_COMPLETE`** |

## 2. Grup B / C / D Durumu (Dürüst Raporlama)

- **Grup A (Meteorolojik Kuraklık — `total_precipitation`, `2m_temperature`):** `%100` (`444/444` ay) **`VERIFIED_COMPLETE`**, `0` negatif `tp` hücresi, `0` bozuk kara hücresi.
- **Grup B (Atmosferik Talep/ET), Grup C (Toprak Nemi `swvl1..4`), Grup D (Hidrolojik `sro/ssro/sd`):** `NOT_ACQUIRED` (resumable CLI `scripts/drought_dr1_acquisition.py` içinde paket planı hazır; kalan `479,18 MiB` bütçe içinde kullanıcı onayıyla DROUGHT-3/4/6'da veya devam koşusunda çekilebilir).
- **İşlem Maliyeti:** `293,74 s`, gerçek OS Peak RSS **`128,25 MiB`**, Python traced peak **`45,99 MiB`**.
