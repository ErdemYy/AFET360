# AFET360 — DROUGHT-3 Veri Kalitesi, Performans ve Donanım Raporu

**Faz:** DROUGHT-3  
**Tarih:** 2026-12-24  
**Durum:** `PASS_WITH_LIMITATIONS`

---

## 1. Veri Bütünlüğü ve Kalite Kontrolleri

- **SHA-256 Doğrulaması:** 17/17 Grup B NetCDF dosyası + 5/5 Grup A + 3/3 DROUGHT-2R `00:00` UTC onarım dosyası çalıştırma öncesi tekrar SHA-256 doğrulamasından geçti (`0` uyuşmazlık).
- **Zaman ve Grid Tutarlılığı:** 444 benzersiz takvim ayı (`1989-01..2025-12`), `0` eksik ay, `0` mükerrer ay, `17/17` paket birebir aynı grid fingerprint (`e5a640e5e1ae77e385e4ea8736c7feb2a21c16dfbbd12401cd63638f612b0bda`).
- **Bağımsız Maske Doğrulaması:** 11 değişkenin tamamında `8.258 / 8.613` ortak geçerli kara hücresi, `355` dışlanan hücre.
- **Fit Kalitesi:** 6 pencerede `594.576 / 594.576` başarılı GLO unbiased-PWM fit (`0` başarısız fit).
- **Destek Dışı (`out_of_support`) ve Kuyruk Kırpma:** Tüm pencerelerde ayrı raporlandı (`SPEI-1: 1.377`, `SPEI-3: 649`, `SPEI-6: 501`, `SPEI-9: 84`, `SPEI-12: 58`, `SPEI-24: 26` destek dışı gözlem açıkça `NaN` tutuldu).

---

## 2. Donanım, Bellek, Disk ve Süre Ölçümleri

| Ölçüm | Üst Sınır | Gerçek Ölçüm | Durum |
|---|---|---|---|
| **İşlemci / Thread** | CPU-only, `<= 2` thread | CPU-only, `OMP/OPENBLAS/MKL = 2` | `PASS` |
| **Gerçek OS Peak RSS** | `<= 2.048 MiB` (`2 GiB`) | **`1.547,96 MiB`** | `PASS` |
| **Python Traced Peak Memory** | Raporlama zorunlu (ayrı) | **`1.403,25 MiB`** | `PASS` |
| **Yeni Yerel Disk Kullanımı (`dr3/`)** | `<= 3.072 MiB` (`3 GiB`) | **`189,38 MiB`** (`198.575.799 B`) | `PASS` |
| **Toplam Dış Veri Transferi** | `<= 250 MiB` (`262.144.000 B`) | **`103,43 MiB`** (`108.459.299 B`) | `PASS` |
| **Ulusal Motor Toplam Süresi** | — | **`80,76 s`** (SPEI fit+eval: `16,22 s`) | `PASS` |
