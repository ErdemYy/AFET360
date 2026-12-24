# AFET360 — DROUGHT-4 Veri Kalitesi, Performans ve Donanım Raporu

**Faz:** DROUGHT-4  
**Tarih:** 2026-12-24  
**Durum:** `PASS_WITH_LIMITATIONS`

---

## 1. Donanım, Bellek, Disk ve Süre Ölçümleri

| Ölçüm | Üst Sınır | Gerçek Ölçüm | Durum |
|---|---|---|---|
| **İşlemci / Thread** | CPU-only, `<= 2` thread | CPU-only, `OMP/OPENBLAS/MKL = 2` | `PASS` |
| **Gerçek OS Peak RSS** | `<= 2.048 MiB` (`2 GiB`) | **`1.553,87 MiB`** | `PASS` |
| **Python Traced Peak Memory** | Ayrı raporlama | **`1.417,88 MiB`** | `PASS` |
| **Yeni Yerel Disk Kullanımı (`dr4/`)** | `<= 2.048 MiB` (`2 GiB`) | **`94,91 MiB`** (`99.522.669 B`) | `PASS` |
| **Toplam Dış Veri Transferi** | `<= 150 MiB` (`157.286.400 B`) | **`47,23 MiB`** (`49.521.960 B`) | `PASS` |
| **Ulusal Motor Toplam Süresi** | — | **`220,48 s`** (SSMI fit+eval: `26,69 s`) | `PASS` |

- 6/6 ERA5-Land Grup C paketi SHA-256 + CF NetCDF + grid fingerprint (`e5a640e5e1ae77e3...612b0bda`) doğrulamasından geçti.
- `swvl1` içindeki `1.935` küçük negatif sayısal değer QC ile maskelendi; pozitif düşük nem uçları korundu (`genuine_low_extremes_preserved = true`).
- 33 sabit serili hücre (`396` hücre-ay) SSMI fit aşamasında fail-closed reddedildi.
