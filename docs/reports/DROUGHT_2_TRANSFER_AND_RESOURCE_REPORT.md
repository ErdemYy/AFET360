# DROUGHT-2 — Veri Transferi, Donanım ve Kaynak Kullanımı Raporu

- **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
- **Çalışma Ortamı:** CPU-only, `OMP_NUM_THREADS=2`, `OPENBLAS_NUM_THREADS=2`, `MKL_NUM_THREADS=2`

## 1. Dış Veri Transfer Defterleri (Tam İzolasyon)

| Defter | Üst Sınır | Smoke Kapısı | Bu Fazda Harcanan | Kalan Bütçe | Durum |
| --- | ---: | ---: | ---: | ---: | --- |
| **DROUGHT-2 Pilot Defteri** | `157.286.400 B` (150 MiB) | `20 MiB` | **`0 B`** | `157.286.400 B` | CHIRPS/GPCC `NOT_ACQUIRED` |
| **DROUGHT-1 Defteri (Korundu)** | `524.288.000 B` (500 MiB) | `50 MiB` | `0 B` (değişmedi) | Korundu | 5 Grup A arşivi salt okunur |
| **MET-3 Defteri (Korundu)** | `1,25 GiB` | — | `0 B` (değişmedi) | Korundu | 3/3 smoke, 0/105 üretim |

## 2. Ölçülen Donanım ve Disk Metrikleri (Gerçek Ulusal SPI-1..24 Çalıştırması)

| Metrik | Ölçülen Değer | Hedef / Üst Sınır | Sonuç |
| --- | ---: | ---: | --- |
| **Toplam İşlem Süresi** | `162,40 s` | — | Tamamlandı |
| **SPI Fit + Değerlendirme Süresi (6 pencere × 8.258 hücre)** | `64,74 s` | — | Vektörleştirilmiş NumPy |
| **Gerçek OS Peak RSS (`GetProcessMemoryInfo`)** | **`435,86 MiB`** | `<= 2.048 MiB` (2 GiB) | `PASS` |
| **Python Traced Peak Memory (`tracemalloc`)** | `308,67 MiB` | Ayrı raporlanır | `PASS` |
| **DROUGHT-2 Yeni Yerel Disk (`.local/research/drought/dr2/`)** | **`73,13 MiB`** (`76.681.982 B`) | `<= 3.072 MiB` (3 GiB) | `PASS` |
| **Sıkıştırılmış SPI Arşivi (`.npz`)** | `76.622.763 B` | Git & Graphify dışı | `PASS` |

- Ham 444 aylık ERA5-Land arşivi kopyalanmadı; doğrudan salt okunur okundu.
- `BYTEA` raster kullanılmadı; TLS açık korundu; hiçbir gizli anahtar/kimlik bilgisi Git'e yazılmadı.
