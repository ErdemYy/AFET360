# AFET360 DROUGHT-1 — Transfer Bütçesi ve Donanım Kaynak Raporu

## 1. Ayrı Transfer Defterleri

| Defter | Üst Sınır | Yeni Transfer (Bu Görev) | Kümülatif Kullanım | Kalan Bütçe |
|---|---:|---:|---:|---:|
| **MET-3 ERA5 Günlük Defteri (Ayrı)** | `1.342.177.280 B` (`1,25 GiB`) | `26.938 B` (`smoke_prcp_2024_07.nc`) | `75.328.263 B` (`71,84 MiB`) | `1.266.849.017 B` |
| **DROUGHT-1 Transfer Defteri (Ayrı)** | `524.288.000 B` (`500 MiB`) | **`21.833.212 B` (`20,82 MiB`)** | **`21.833.212 B` (%4,16)** | **`502.454.788 B` (`479,18 MiB`)** |

### DROUGHT-1 Kategori Dağılımı
- **A. Havza/Coğrafya (`<= 35 MiB`):** **`0 B`** (81 il + HydroBASINS EU L6 yerel salt okunur yeniden kullanım).
- **B. CORINE 2018 (`<= 85 MiB`):** **`0 B`** (`FEASIBILITY_ONLY_NOT_ACQUIRED`).
- **C. ERA5-Land Aylık (`<= 350 MiB`):** **`21.833.212 B`** (`20,82 MiB`: 1 smoke + 5 Grup A bloğu = 444 ay).
- **D. Metadata/Retry Rezervi (`<= 30 MiB`):** **`0 B`** (`retry_failed_bytes = 0`).

## 2. Donanım, Bellek (OS RSS vs Traced) ve Disk Ölçümleri
- **CPU / Thread:** CPU-only, `OMP_NUM_THREADS=2`, `OPENBLAS_NUM_THREADS=2`.
- **ERA5-Land İndirme:** Süre `293,74 s`, **Gerçek OS Peak RSS = `128,25 MiB`**, **Python Traced Peak = `45,99 MiB`**.
- **Tam Crosswalk + 59 GHCN + İstasyon–Grid QA:** Süre `570,30 s`, **Gerçek OS Peak RSS = `401,79 MiB`** (`<= 2 GiB`), **Python Traced Peak = `168,92 MiB`**.
- **Yeni Lokal Disk (`.local/research/drought/dr1/`):** `21,84 MiB` (`<= 3 GiB` üst sınır).
