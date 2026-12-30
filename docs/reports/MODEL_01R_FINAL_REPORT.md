# AFET360 — MODEL-01R-FINAL Ulusal Arazi Tamamlama ve Kaggle Devir Raporu

**Tarih:** 30 Aralık 2026  
**Dal / Worktree:** `antigravity/model01-national-shared-data` · `AFET360-Model-01` (PR #73)  
**Başlangıç Checkpoint:** `e31fa066ea9d17a0703faec9717014ef3ee2fb5f` (Full CI `52723479698` — SUCCESS)  
**Nihai Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (`MODEL_NOT_TRAINED`, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, `MODEL-02 NOT_STARTED`)

---

## 1. Ulusal Copernicus DEM GLO-30 Tamamlama ve Sağlayıcı 404 Bulgusu

- **Mevcut `106 / 118` pafta korundu (`0 B` tekrar indirme).**
- **Kullanıcı Onaylı Ek Transfer Tavanı:** `0,6000 GiB` (`644.245.094 B`).
- **Gerçekleşen Ek Transfer (`MODEL-01R-FINAL`):** **`325.996.720 B` (`0,3036 GiB <= 0,6000 GiB`)**, `0 B` retry.
  - Kümülatif yeni GLO-30 transferi (`MODEL-01R` + `MODEL-01R-FINAL`, `51` yeni pafta): `2.042.944.623 B` (`1,9026 GiB`).
- **İndirilen ve SHA-256 + Raster QA Doğrulamasından Geçen `8` Yeni `DEM-BATCH-4` Paftası:**
  `N37E040`, `N37E041`, `N37E042`, `N38E040`, `N38E044`, `N39E043`, `N40E042`, `N41E042` (`8/8 PASS`).
- **Gerçek Sağlayıcı Bulgusu (`4` Pafta `HTTP 404 Not Found` — GLO-90 Fallback YAPILMADI):**
  - `N39E044`, `N40E043`, `N40E044`, `N41E043` paftaları Copernicus DEM GLO-30 Public (AWS Open Data) arşivinde resmen **mevcut değildir (`HTTP 404 Not Found`)** — ESA/Copernicus DEM GLO-30 Public Ermenistan/Azerbaycan sınır hariç tutma bölgesi (`UNAVAILABLE_UPSTREAM_404_GLO30_PUBLIC`).
  - Bilimsel dürüstlük ve kesin kural gereği **GLO-90'a sessizce düşülmemiş** ve `118/118` sahte tam kapsam ilan edilmemiştir.
- **Gerçek Ulusal GLO-30 Kapsamı:**
  - **Doğrulanmış Benzersiz GLO-30 Paftası:** **`114 / 118` (`%96,61`)** — erişilebilir tüm kamu Copernicus DEM GLO-30 paftalarının **`%100,0`'ü (`114 / 114`)**.
  - **81 İl Gerçek Geometrik Kesişim Kapsamı (`geoBoundaries ADM1 TUR`):**
    - **Tam Kapsamlı İl (`%100`):** **`76 / 81`** (`%93,83` — `18 → 65 → 76`)
    - **Kısmi Kapsamlı İl:** **`5 / 81`** (`Ardahan`, `Ağrı`, `Iğdır`, `Kars`, `Van` — yalnızca yukarıdaki `4` upstream `404` paftası nedeniyle)
    - **Yerel Ham DEM Paftası Olmayan İl (`%0`):** **`0 / 81`** (`13 → 2 → 0`)
- **DSM / DTM Bilimsel Ayrımı:** Copernicus DEM GLO-30 bir **DSM (`EGM2008 / EPSG:3855`)** ürünüdür, çıplak zemin **DTM** değildir; tek başına ulusal model yeterliliği veya tsunami kıyı su basması doğrulaması sağlamaz.

---

## 2. Artımlı Ortak Arazi Özellikleri ve Komşu Halo Yeniden Hesaplaması

`scripts/model01r_national_completion.py terrain-features --incremental` ile yalnızca yeni `8` pafta ve bu paftalarla sınır paylaşan mevcut **`12` komşu pafta** yeniden hesaplanmış, etkilenmeyen `94` paftanın doğrulanmış GeoTIFF ve SHA-256 kayıtları korunmuştur:

- **Yeni Hesaplanan Paftalar (`8`):** `N37E040`, `N37E041`, `N37E042`, `N38E040`, `N38E044`, `N39E043`, `N40E042`, `N41E042`.
- **Halo Kenarı Yeniden Hesaplanan Komşu Paftalar (`12`):** `N36E040`, `N37E039`, `N37E043`, `N37E044`, `N38E039`, `N38E041`, `N38E042`, `N38E043`, `N39E040`, `N39E042`, `N40E041`, `N41E041`.
- **Toplam Ortak Arazi Yığını:** **`114 / 114`** 6-bantlı 30 m DEFLATE GeoTIFF (`10.084.519.766 B` / `9.617,35 MiB` / `9,39 GiB`, yalnız `.local/` altında — Git ve PostgreSQL `BYTEA` dışı).
- **1-Piksel Komşu Halo Bağlantısı:** **`396 / 456` (`%86,84`)** kenar (`358/424 → 396/456`).
- **Kaynak Kullanımı:** Süre `452,15 sn` (`7 dk 32 sn`), OS Peak RSS **`1.687,47 MiB <= 2 GiB`**, boş disk **`45,25 GiB >= 5,0 GiB`**.

---

## 3. ERA5 Günlük Ulusal Arşiv Durumu

- **Korunan Paketler:** `3 / 3` smoke + **`2 / 105`** ulusal (`era5_tr_tmax_1991`, `era5_tr_tmin_1991`) `VERIFIED_COMPLETE`.
- **Aktif CDS İsteği (Yeniden Gönderilmedi):** `era5_tr_prcp_1991` (CDS Request ID `27df0cb6-2b05-4001-bacf-3d27020e20d7`) — iki gerçek yoklamada da ECMWF CDS sunucusunda **`QUEUED`** durumunda olduğu doğrulandı.
- **Kısmi Statü Koruması:** Sonsuz bloklayıcı bekleme yapılmamış; tek aktif istek (`MAX_CONCURRENT_CDS_REQUESTS=1`), kalıcı checkpoint ve kalan `102` paketlik plan korunarak dürüst **`PARTIAL / IN_PROGRESS_PROVIDER_QUEUE`** statüsü sürdürülmüştür (`MET-3` defteri `78.390.210 B / 1,25 GiB`).

---

## 4. MODEL-02 Merkezi Kaggle Eğitim Devri

- [MODEL_02_KAGGLE_TRAINING_HANDOFF.md](MODEL_02_KAGGLE_TRAINING_HANDOFF.md) belgesiyle Antigravity–Kaggle–Google Drive–AFET360 merkezi eğitim mimarisi, `8` afet için ayrı notebook planları, veri manifestleri, donanım/maliyet tahminleri ve doğrulama kapıları tanımlandı.
- Mevcut `227.168` örnekli Muğla `WF-DATASET-R3` arşivi yeniden üretilmedi (`0 B` ham VIIRS); gerçek Drive doğrulaması ve LightGBM güvenlik engeli MODEL-02 ön koşulu olarak korundu.
- Fiziksel (`TS-P1/P2`), kural tabanlı (`AV-P1`) ve istatistiksel baseline (`DR-P1`, `EQ-P1/P2`, `MET-P1`) ürünleri makine öğrenmesi eğitiminden kesin olarak ayrı tutuldu.

---

## 5. Değişmez Sınırlar Denetimi

- Ham VIIRS: **`0 B`** · Yeni GFS: **`0 B`** · Model eğitimi: **`BAŞLATILMADI`** · Kaggle oturumu: **`BAŞLATILMADI`** · `apps/web/` değişikliği: **`0`** · Migration: **`0`** · Main merge: **`YAPILMADI`** · Graphify: **`NOT_RUN`** · `forecast_active=false` · `official_warning=false`.
