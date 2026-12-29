# AFET360 — MODEL-01 ERA5 Bilimsel Kalite Güvencesi (Scientific QA) Raporu

**Tarih:** 29 Aralık 2026  
**QA Motoru:** `scripts/model01_shared_data_prep.py` (`run_era5_scientific_qa`)  
**Denetlenen Yerel Paket Sayısı:** `3` doğrulanmış smoke paketi (`0/105` ulusal paket henüz indirildi; `1/105` CDS sunucusunda `RUNNING`)  
**Sonuç:** İndirilmiş **`3 / 3`** pakette tüm **13 bilimsel QA kapısı `PASS`**; ulusal üretim `PARTIAL / PENDING_PROVIDER_QUEUE`.

---

## 1. İndirilmiş Paket Bazında 13 Maddelik Bilimsel QA Sonuçları

| QA Kontrolü | `smoke_tmax_2024_07.nc` | `smoke_tmin_2024_07.nc` | `smoke_prcp_2024_07.nc` |
| --- | --- | --- | --- |
| **1. Streaming SHA-256** | `3beb8b50cbbc808c...` (`PASS`) | `4ad40ac031d630b4...` (`PASS`) | `c3906d1706073d12...` (`PASS`) |
| **2. Gerçek UTC Zaman Ekseni** | `true` (`2024-07-01..31 UTC`) | `true` (`2024-07-01..31 UTC`) | `true` (`2024-07-01..31 UTC`) |
| **3. Beklenen Gün Sayısı** | `31 / 31` (`PASS`) | `31 / 31` (`PASS`) | `31 / 31` (`PASS`) |
| **4. Artık Yıl (Leap Year) Kontrolü** | `2024` (`is_leap_year=true`) | `2024` (`is_leap_year=true`) | `2024` (`is_leap_year=true`) |
| **5. Grid Fingerprint (SHA-256)** | `7028d494020802fd...` (`5×7`, `0,25°`) | `7028d494020802fd...` (`5×7`, `0,25°`) | `7028d494020802fd...` (`5×7`, `0,25°`) |
| **6. Fiziksel Birim** | `K` (`PASS`) | `K` (`PASS`) | `m` (`PASS`) |
| **7. CF Metadata (`long_name`)** | `2 metre temperature` | `2 metre temperature` | `Total precipitation` |
| **8. Decode Doğrulaması** | `NETCDF4_HDF5`, `(31, 5, 7)` (`PASS`) | `NETCDF4_HDF5`, `(31, 5, 7)` (`PASS`) | `NETCDF4_HDF5`, `(31, 5, 7)` (`PASS`) |
| **9. Eksik & Mükerrer Zaman** | `missing=0`, `duplicate=0` | `missing=0`, `duplicate=0` | `missing=0`, `duplicate=0` |
| **10. NaN / Inf Kontrolü** | `NaN=0`, `Inf=0` (`293,97..311,50 K`) | `NaN=0`, `Inf=0` (`283,10..296,00 K`) | `NaN=0`, `Inf=0` (`0,0000..0,0167 m`) |
| **11. `Tmax >= Tmin` Fiziksel Tutarlılık** | **`1.085 / 1.085` grid-gün `PASS`** (`0` ihlal; `ΔT min=7,12 K`, `ort=13,69 K`, `max=20,77 K`) | (Çift olarak doğrulandı) | Uygulanmaz |
| **12. Yağış Birikim Zaman Desteği** | Uygulanmaz | Uygulanmaz | `daily_sum`, `min=0,0 m >= 0`, `<2,0 m` (`PASS`) |
| **13. Provider Known-Issue Guard** | `derived-era5-single-levels-daily-statistics` izole (`PASS`) | İzole (`PASS`) | İzole (`PASS`) |

---

## 2. Aylık ERA5-Land (`DROUGHT-2R`) Provenance Zinciri Koruma Kanıtı

- Günlük `0,25°` ERA5 (`derived-era5-single-levels-daily-statistics`) arşivi ile aylık `0,10°` ERA5-Land (`reanalysis-era5-land-monthly-means`) arşivi birbirine **karıştırılmamıştır**.
- Onarılmış `DROUGHT-2R` ulusal SPI V2 arşivinin (`era5_land_turkiye_spi_v2_repaired_1989_2025.npz`) disk bütünlüğü ve provenance zinciri bağımsız olarak doğrulanmıştır:
  - Dosya mevcut: **`true`**
  - SHA-256: **`2a6ab492c8c35905c624add143c4f101d414f3c14a6eb6d37829765c9fb99b6b`** (DR-10 manifestiyle birebir eşleşti; V1 superseded dosyaları dışlandı).
- İleride indirilecek her ulusal ERA5 paketi (`era5_tr_{tmax,tmin,prcp}_{1991..2025}.nc`) aynı `run_era5_scientific_qa()` 13-kapılı boru hattından otomatik geçirilecektir.
