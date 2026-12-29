# AFET360 — MODEL-01 Transfer, Donanım ve Hesaplama Bütçesi Raporu

**Tarih:** 29 Aralık 2026  
**Çalıştırma Politikası:** CPU-only · `<= 2` işlem thread'i (`OMP/OPENBLAS/MKL/NUMEXPR_NUM_THREADS=2`) · Peak RSS hedefi `<= 2 GiB` · En az `5 GiB` boş disk koruması · Streaming SHA-256 (`1 MiB` blok) · `0 B` gereksiz ham veri kopyalama.

---

## 1. Gerçek Ölçülen MODEL-01 Transfer ve Donanım Metrikleri

| Metrik | Gerçek Ölçülen Değer | Sınır / Hedef | Durum |
| --- | ---: | ---: | :---: |
| **MODEL-01 Yeni Harici Veri Transferi** | **`0 B`** *(CDS `era5_tr_tmax_1991` `RUNNING`)* | `<= 1,25 GiB` MET-3 toplam | **`PASS`** |
| **MET-3 Kalıcı Defter Toplam Kullanım** | **`75.328.263 B` (`71,84 MiB`)** | `1.342.177.280 B` (`1,25 GiB`) | **`PASS`** |
| **MET-3 Gerçek Kalan Toplam / ERA5 Core Bütçe** | **`1,180 GiB` / `1,000 GiB` (`1.023,92 MiB`)** | Bütçe aşımı yasak | **`PASS`** |
| **MODEL-01 Yeni DEM İndirmesi** | **`0 B`** (`55` eksik pafta onay bekler) | `0 B` (onaysız yasak) | **`PASS`** |
| **Orman Yangını Ham VIIRS Yeniden İndirme** | **`0 B`** | `0 B` (tam izolasyon) | **`PASS`** |
| **`scripts/model01_shared_data_prep.py` Süre** | **`12,037 sn`** | Yerel CPU (`<= 2` thread) | **`PASS`** |
| **Ölçülen OS Peak RSS** | **`200,15 MiB`** | `<= 2.048 MiB` (`2,0 GiB`) | **`PASS`** |
| **Disk (`C:`) Boş Alan** | **`65,68 GiB`** (`475,77 GiB` toplam) | `>= 5,00 GiB` | **`PASS`** |
| **Ham Veri Kopyalama** | **`0 B`** (salt okunur yerinde doğrulama) | `0 B` | **`PASS`** |

---

## 2. Kaggle / Google Colab Resumable Notebook İş Planı

Yerel makinenin `15,25 GiB` RAM ve `65,68 GiB` boş disk sınırını zorlamadan büyük ölçekli edinim ve ön-işleme işleri için resumable bulut notebook planı:

| İş Paketi | Hedef Platform | Notebook / Çalışma Alanı | Checkpoint & Güvenlik Politikası | Tahmini Transfer / Süre |
| --- | --- | --- | --- | --- |
| **1. Ulusal 35y Günlük ERA5 (`105` paket)** | **Google Colab** | `notebooks/AFET360_Meteorology_ERA5_Acquisition_Colab.ipynb` → `MyDrive/AFET360_Meteorology_Outputs/` | `MAX_CONCURRENT_CDS_REQUESTS=1`, `verify=True`, `era5_acquisition_state.json` resume, Wildfire Drive alanından tam izole | `~0,4–1,0 GiB` · çoklu oturum (CDS kuyruğuna bağlı) |
| **2. Ulusal Eksik `55` GLO-30 DEM & Türevleri** | **Kaggle CPU (`30 GB` RAM)** | Planlı `AFET360_National_DEM_Derivatives_Kaggle.ipynb` *(kullanıcı onayıyla)* | Pafta bazlı streaming COG + `elevation/slope/aspect/curvature/HAND/TWI`, yerel DB'ye `0 BYTEA`, mevcut `63` pafta atlanır | `~1,44 GiB` indirme · `~25–40 dk` |
| **3. `71` İl NOAA ISD + Çok-Mevsimli GEFS + `C3S SEAS5/5.1`** | **Kaggle CPU / Colab** | Planlı `AFET360_Shared_NWP_Seasonal_Prep.ipynb` *(kullanıcı onayıyla)* | Yıllık chunk checkpoint, `SEAS5` (`system=5`) vs `SEAS5.1` (`system=51`) ayrımı, `0` sır sızıntısı | `~3,3–6,2 GiB` · çoklu oturum |
| **4. `WF-DATASET-R2` & `WF-P1` Muğla Pilotu** | **Kaggle CPU** | Mevcut bağımsız Wildfire hattı (PR #69, tam izole) | MODEL-01 tarafından değiştirilmedi; doğrulanmış Kaggle QA çıktısı beklenir | `0 B` (MODEL-01) |
