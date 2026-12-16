# AFET360 — MET-3R ERA5 Edinim Kurtarma ve Durum Raporu

**Tarih:** 2026-12-16  
**Veri Seti:** Copernicus CDS `derived-era5-single-levels-daily-statistics` (`DOI: 10.24381/cds.4991cf48`)  
**Genel Edinim Durumu:** `PARTIAL / PENDING_CDS_QUEUE` (3/3 smoke kapısı henüz tamamlanmadığı için ulusal 35 yıllık üretim başlatılmadı).

---

## 1. CDS İstek Kurtarma (`5c1d87e1-7f92-4246-9ead-00fc81c45d33`)

- **Resmî İstemci Desteği:** Kurulu `cdsapi` (`ecmwf-datastores-client/0.6.0`) altındaki resmî `client.client.get_remote(request_id)` metodu ile istek kurtarma desteklenmektedir (tahmin edilen ID veya belgesiz uç nokta kullanılmamıştır).
- **Gerçek Durum:** `5c1d87e1-7f92-4246-9ead-00fc81c45d33` (`smoke_tmin_2024_07`) sunucu tarafında hâlâ **`QUEUED` (`accepted`, `results_ready=False`)** durumundadır.
- **Kuyruk Politikası:** 5 dakika bekleme kalıcı hata sayılmaz; tek eşzamanlı istek politikası (`MAX_CONCURRENT_CDS_REQUESTS=1`) gereği bu istek yeniden gönderilmemiş ve `smoke_prcp_2024_07` yeni istek olarak açılmamıştır.

---

## 2. Smoke Test Durumu (`1 / 3` PASS)

| Parça | Değişken / İstatistik | CDS Request ID | Durum | Boyut / SHA-256 | Grid & Tarih Doğrulama |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `smoke_tmax_2024_07.nc` | `2m_temperature` / `daily_maximum` | `d6a6c623-2a0c-4a8e-ae31-6137bb367756` | **`VERIFIED_COMPLETE`** | `27.686 B` · `3beb8b50...f89eb` | `NETCDF4_HDF5`, `t2m` (`K`), `[31, 5, 7]`, CF `days since 2024-07-01`, `31/31` tarih ve `0,25°` bbox tam eşleşme, `0` NaN |
| `smoke_tmin_2024_07.nc` | `2m_temperature` / `daily_minimum` | `5c1d87e1-7f92-4246-9ead-00fc81c45d33` | **`QUEUED`** | `0 B` | ECMWF kuyruğunda bekleniyor; `resume` ile kurtarılacak |
| `smoke_prcp_2024_07.nc` | `total_precipitation` / `daily_sum` | — | **`NOT_SUBMITTED`** | `0 B` | Tek eşzamanlı istek kuralı gereği `smoke_tmin` sonrası gönderilecek |

---

## 3. Kalıcı Transfer Defteri (Persistent Transfer Ledger)

Önceki MET-3 checkpoint transferleri (`75.273.766 B`) otomatik devralınmıştır; yeni oturum bütçeyi sıfırlamaz:

| Kategori | Üst Bütçe | Kullanılan | Kalan |
| :--- | ---: | ---: | ---: |
| `ghcn_extended` | `150,00 MiB` (`157.286.400 B`) | `75.246.080 B` | `82.040.320 B` |
| `era5_core` | `1,00 GiB` (`1.073.741.824 B`) | `27.686 B` | `1.073.714.138 B` |
| `metadata_probes` | Kalan genel bütçe içi | `0 B` | — |
| **Toplam** | **`1,25 GiB` (`1.342.177.280 B`)** | **`75.273.766 B`** | **`1.266.903.514 B`** |

---

## 4. Ulusal 35 Yıllık Plan ve Bağımsız Colab Runner

- **Mantıksal Paketler:** `105` yıllık paket (`90` baseline `1991–2020` + `15` evaluation `2021–2025`, 3 değişken: `Tmax`, `Tmin`, `Prcp`).
- **Fiziksel İstek Ayrımı:** `--months-per-request {12,6,3,1}` parametresiyle yıllık (`105`), 6 aylık (`210`), çeyreklik (`420`) veya aylık (`1.260`) fiziksel istek bölünmesi desteklenir.
- **CLI Runner:** `scripts/meteorology_era5_acquisition.py` (`plan`, `status`, `smoke-test`, `submit`, `resume`, `verify`, `export-manifest`; varsayılan dry-run).
- **Bağımsız Colab Notebook:** `notebooks/AFET360_Meteorology_ERA5_Acquisition_Colab.ipynb` (`MyDrive/AFET360_Meteorology_Outputs/`, varsayılan `APPROVE_REAL_ACQUISITION=False`, Wildfire çalışma hattından tamamen ayrı). Colab üzerinde gerçek oturum henüz çalıştırılmadığı için `REAL_COLAB_VALIDATED` ilan edilmemiştir.
