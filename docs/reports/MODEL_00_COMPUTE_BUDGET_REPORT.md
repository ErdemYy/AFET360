# AFET360 — MODEL-00 Donanım Ölçümü ve Hesaplama Bütçesi Stratejisi

**Tarih:** 29 Aralık 2026  
**Ölçüm Yöntemi:** Gerçek sistem sorgusu (`Win32_Processor`, `Win32_OperatingSystem`, `nvidia-smi`, `shutil.disk_usage`, `.venv` paket denetimi).

---

## 1. Gerçek Yerel Donanım Envanteri

| Kaynak | Gerçek Ölçülen Değer | Operasyonel Güvenlik Sınırı |
| --- | --- | --- |
| **İşletim Sistemi** | Windows 11 (`10.0.26300`) | — |
| **İşlemci (CPU)** | **AMD Ryzen 7 7735HS** — `8` fiziksel çekirdek / `16` mantıksal iş parçacığı (`3,20 GHz`) | Model eğitiminde `<= 4–6` thread (sistem yanıt hızını korumak için) |
| **Bellek (RAM)** | **`15,25 GiB` toplam** · aktif IDE/Docker yükü altında **`4,49 GiB` boş** | Tekil Python işlemi Peak RSS **`<= 2,0–3,0 GiB`** (OOM koruması) |
| **Ekran Kartı (GPU)** | **NVIDIA GeForce RTX 4050 Laptop GPU** (`6.141 MiB` VRAM toplam, `4.935 MiB` boş) | Hafif yerel PyTorch deneyleri mümkün; öncelik CPU tablo/istatistik modelleri |
| **Disk (`C:`)** | `475,77 GiB` toplam · `409,07 GiB` dolu · **`66,70 GiB` boş** | Büyük ham arşiv çoğaltması yasak; yeni yerel çalışma alanı `<= 5 GiB` |
| **Mevcut `.venv` Paketleri** | `numpy 2.5.5`, `rasterio 1.5.2`, `shapely 2.1.2`, `pyproj 3.8.0`, `psycopg 3.3.9`, `sqlalchemy 2.0.58` | `scipy`, `pandas`, `scikit-learn`, `lightgbm`, `xgboost`, `statsmodels`, `torch`, `xarray` **API `.venv`'de kurulu değildir** — MODEL-01 için izole araştırma ortamı / Kaggle kullanılmalıdır |

---

## 2. Aday Model Başına Önerilen Çalışma Ortamı

| Çalışma Ortamı | Uygun Aday Modeller & İşler | Neden Bu Ortam? |
| --- | --- | --- |
| **Yerel CPU (`Ryzen 7 7735HS`)** | `DR-P1` (81 il / 115 havza Persistence, Climatology, AR/ARIMA, hafif LightGBM), `EQ-P1/P2/P3` ($M_c$/$b$-değeri, Omori-Utsu, ETAS, ESHM20), `LS-P1` (Rize 1.211 iz + yamaç birimleri LR/RF/LightGBM), `TS-P1/P2` (Okada + 2B LSWE açık deniz), `AV-P1` (pilot PRA) | Veri boyutu `< 250 MiB`, saniyeler–dakikalar içinde tamamlanır, `<= 2 GiB` RAM ile tam deterministik ve çevrimdışı |
| **Kaggle CPU (`30 GB` RAM, `4` vCPU)** | `WF-P1` (WF-DATASET-R2 sonrası Muğla 8.189 VIIRS feature + LR/RF/XGBoost/LightGBM), `DR-P1/P2` (8.258 hücre tam grid panel GBDT & C3S hindcast), `MET-P2` (71 il ISD + GEFS EMOS/QM), ulusal Copernicus DEM / ERA5 ön-işleme | `15,25 GiB` yerel RAM ve `66,70 GiB` disk sınırını zorlamadan `30 GB` RAM'de büyük grid/raster işleme |
| **Google Colab** | `MET-P1` / `DR-P3` (35 yıllık ulusal ERA5 günlük CDS çekimi — mevcut `AFET360_Meteorology_ERA5_Acquisition_Colab.ipynb`) | Uzun süreli CDS kuyruğunu yerel bilgisayarı ve yerel internet kotasını meşgul etmeden Drive'a aktarma |
| **Kaggle GPU (`T4 / P100`)** | Yalnızca yeterli panel örneklem kanıtlandığında `DR-P2` hafif zamansal LSTM deneyi | Mevcut veride büyük sinir ağı gerekmez; gereksiz GPU kullanımı önerilmez |
| **Harici HPC / Özel Fiziksel Çözücü** | `TS-P3` (GeoClaw AMR wetting-drying), `FL-P3` (2B hidrodinamik taşkın), `AV-P3` (SNOWPACK/AvaFrame ulusal) | Şu an fiziksel girdiler eksik olduğu için zaten engelli; ileride yüksek bellek/çekirdek gerektirir |

---

## 3. MODEL-00 Maliyet ve Bütçe Kanıtı

- **MODEL-00 yeni ham veri transferi:** **`0 B`**
- **Mevcut artifact çoğaltma:** **`0 B`** (`0` kopya)
- **Model eğitimi:** **`NOT_STARTED`**
- **Yeni yerel disk kullanımı:** `< 1 MiB` (yalnızca Markdown raporları + JSON/CSV matrisleri + audit script/test)
