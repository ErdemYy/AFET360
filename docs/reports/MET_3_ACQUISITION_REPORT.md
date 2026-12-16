# AFET360 — MET-3 Veri Edinim Raporu (CDS Smoke Test & Genişletilmiş GHCN-Daily)

**Tarih:** 2026-12-16  
**Edinim Durumu:** `PARTIAL` (Genişletilmiş 59 istasyon GHCN-Daily **TAMAMLANDI**; CDS ERA5 Daily Statistics smoke testi `1/3` parça **DOĞRULANDI**, 2. istek ECMWF *Data Stores Service protection measures* kuyruğunda >5 dk beklediği için durduruldu; 35 yıllık ulusal ERA5 edinimi tamamlanmamıştır).

## 1. Gerçek Transfer ve Kaynak Bütçesi Muhasebesi
| Kategori | Üst Bütçe | Gerçek Yeni Transfer | Durum |
| :--- | ---: | ---: | :--- |
| **CDS ERA5 Daily Statistics (`10.24381/cds.4991cf48`)** | `1,00 GiB` | `27.686 B` (`0,026 MiB`, 1 smoke chunk) | `PARTIAL` (ECMWF protection queue) |
| **Genişletilmiş Türkiye GHCN-Daily (59/59 istasyon)** | `150,00 MiB` | `75.246.080 B` (`71,760 MiB`, 45 yeni + 14 MET-1) | `COMPLETE` (`0` hata, `130,75 s`) |
| **Toplam Yeni Dış Transfer** | **`1,25 GiB`** | **`75.273.766 B` (`71,787 MiB`)** | **Bütçe içinde (%5,6)** |

## 2. CDS Smoke Test Doğrulaması (`derived-era5-single-levels-daily-statistics`)
- **Tamamlanan Parça (`smoke_tmax_2024_07.nc`):** Request ID `d6a6c623-2a0c-4a8e-ae31-6137bb367756`, TLS `verify=True`, `27.686 B`, SHA-256 `3beb8b50cbbc808c9d0d4ebf68951eca0c76c0e36cd0687ab81fbb4b428f89eb`.
- **HDF5/NetCDF4 Yapısı (`h5py`):** `keys=['t2m','number','latitude','longitude','valid_time']`, `units='K'`, `shape=[31, 5, 7]`, `lat=[40.5..39.5]`, `lon=[32.0..33.5]` — `era5_native_025deg_v1` ile **%100 tam `0,25°` ızgara uyumu** (`0` NaN, `20,82 °C – 38,35 °C`).
- **Kuyrukta Kalan / Ertelenen Parçalar:** `smoke_tmin_2024_07` (Request ID `5c1d87e1-7f92-4246-9ead-00fc81c45d33`) ECMWF koruma kuyruğunda >5m23s bekledi; `smoke_prcp_2024_07` ve 35 yıllık 105 chunk'lık üretim çekimi başlatılmadı (`PARTIAL / BLOCKED_BY_CDS_QUEUE`).
