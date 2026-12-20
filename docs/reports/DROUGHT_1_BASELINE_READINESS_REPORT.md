# AFET360 DROUGHT-1 — Pencere Bazlı SPI/SPEI Baseline Readiness ve CHIRPS/GPCC Fizibilitesi

## 1. ERA5-Land Aylık `tp` Pencere Bazlı SPI Hazırlığı (`1989–2025`, 444 Ay)

| Pencere | Gerekli Warm-Up Başlangıcı (`1991-01` için) | 12 Takvim Ayında Min Tam Rolling Yıl | Aday Durum | `baseline_frozen` |
|---|---|---:|---|---|
| **SPI-1** | `1991-01-01` | `30 / 30` | `CANDIDATE_QC_ELIGIBLE` | **`false`** |
| **SPI-3** | `1990-11-01` | `30 / 30` | `CANDIDATE_QC_ELIGIBLE` | **`false`** |
| **SPI-6** | `1990-08-01` | `30 / 30` | `CANDIDATE_QC_ELIGIBLE` | **`false`** |
| **SPI-9** | `1990-05-01` | `30 / 30` | `CANDIDATE_QC_ELIGIBLE` | **`false`** |
| **SPI-12** | `1990-02-01` | `30 / 30` | `CANDIDATE_QC_ELIGIBLE` | **`false`** |
| **SPI-24** | `1989-02-01` | `30 / 30` | `CANDIDATE_QC_ELIGIBLE` | **`false`** |

- **SPEI (1/3/6/9/12/24 ay):** `INSUFFICIENT` (`NOT_ACQUIRED` — Grup B radyasyon/nem/rüzgâr/ET0 henüz edinilmedi).
- **Dondurma Kuralı:** DROUGHT-1 aşamasında global baseline freeze yapılmaz (`baseline_frozen = false`). MET-3 günlük ERA5 baseline'ı (`0/105`, smoke `3/3`) ile DROUGHT ERA5-Land aylık baseline'ı ayrı ürün kimlikleriyle tutulur.

## 2. DROUGHT-2 Bağımsız Yağış Çapraz Kontrol Fizibilitesi (CHIRPS v2.0 & GPCC v2022)
- **CHIRPS v2.0 (`0,05°`, 1981–günümüz, CC BY 4.0 / açık):** Türkiye tam kapsamlı; uydu IR + istasyon harmanlaması. Aylık Türkiye altkümesi tahmini ~`40–70 MiB`. Kış/dağlık soğuk-yağış sapması bilinir.
- **GPCC Full Data Monthly v2022 (`0,25°`, 1891–2020, DOI `10.5676/DWD_GPCC/FD_M_V2022_025`, açık):** Yalnız istasyon tabanlı; hücre-başına istasyon sayısı metadata'sı içerir. Aylık Türkiye altkümesi ~`10–20 MiB`.
- **Bağımsızlık Sınırı:** CHIRPS, GPCC ve GHCN ortak WMO/SYNOP istasyon girdilerini paylaşabildiğinden otomatik "tam bağımsız yer gerçeği" kabul edilmez. DROUGHT-1'de ikinci büyük ulusal yağış arşivi indirilmemiştir.
