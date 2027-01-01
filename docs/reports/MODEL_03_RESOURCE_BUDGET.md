# AFET360 — MODEL-03 Kaynak, Transfer, Disk ve Hesaplama Bütçesi

- **Tarih:** 1 Ocak 2027
- **Durum:** **`BUDGET_PLAN_ONLY_NO_ACQUISITION_STARTED`** *(Açık kullanıcı onayı olmadan `0 B` yeni harici veri indirmesi ve `0` uzak bulut eğitim oturumu başlatılır.)*

---

## 1. Yerel Çalışma Sınırları (Varsayılan Ortam)

- **CPU:** En fazla `2` CPU thread (`OMP_NUM_THREADS=2`, `OPENBLAS_NUM_THREADS=2`, `MKL_NUM_THREADS=2`).
- **Bellek (RAM):** Gerçek OS Peak RSS en fazla **`2,0 GiB`** (`2.048 MiB`).
- **Tekrar İndirme Yasağı:** Ham VIIRS (`0 B`), mevcut `114/118` Copernicus GLO-30 DEM (`0 B`), mevcut büyük GFS arşivi (`0 B`).
- **Özel Bulut / Kaggle Kuralı:** Yalnızca lisans açısından açık (`CC-BY-4.0` / Public Domain) ve yerel CPU sınırını aşan görevlerde kullanılır; `LOCAL_RESEARCH_ONLY` kayıtlar (örn. ISC deprem kayıtları) asla buluta aktarılmaz.

---

## 2. Faz Bazlı Transfer, Disk ve Hesaplama Bütçe Tablosu

| İş Paketi | Ortam | Yeni Dış Transfer | Ek Disk Kullanımı | Tahmini Süre & Peak RSS | Lisans / Bulut Uygunluğu |
| --- | --- | ---: | ---: | --- | --- |
| **`M03-DATA-01` Günlük ERA5 (`101` paket)** | Yerel `run-loop` *(kullanıcı aktif)* | `~155 MiB` *(mevcut `1 GiB` bütçe içinde)* | `~160 MiB` | CDS kuyruğuna bağlı (`< 150 MiB` RSS) | `CC-BY-4.0` (Açık) |
| **`DR-P2` Ulusal 81 İl + 115 Havza** | Yerel CPU (`<= 2` thread) | **`0 B`** | `< 50 MiB` (model + rapor) | `3–8 dk`, `< 512 MiB` RSS | `CC-BY-4.0` (Açık) |
| **`WF-P1R` Muğla İyileştirme (Mevcut Veri)** | Özel Kaggle CPU (`4 vCPU`) veya Yerel CPU | **`0 B`** | `< 30 MiB` | `1–3 dk` CPU, `< 1,5 GiB` RSS | Açık (FIRMS + ERA5) |
| **`M03-DATA-02` EWDS GloFAS v4 (`FL-P3`)** | Yerel indirme + Yerel CPU | `120–250 MiB` | `~300 MiB` | `5–15 dk`, `< 1,0 GiB` RSS | `CC-BY-4.0` (Açık) |
| **`M03-DATA-03` MODIS VCI/VHI (`WF`)** | Yerel indirme + Kaggle/Yerel CPU | `40–90 MiB` | `~120 MiB` | `2–5 dk`, `< 1,0 GiB` RSS | NASA Public Domain |
| **`M03-DATA-04` CEMS Taşkın Ayak İzleri (`FL`)** | Yerel indirme + Yerel CPU | `15–50 MiB` | `~60 MiB` | `< 2 dk`, `< 512 MiB` RSS | Copernicus Açık |
| **`M03-DATA-05` Açık Ulusal Deprem (`AFAD+USGS`)** | Yerel CPU | `25–60 MiB` | `~80 MiB` | `2–5 dk`, `< 512 MiB` RSS | Açık (`0` ISC) |
| **`M03-DATA-07` IOC Mareograf (`TS`)** | Yerel CPU | `< 15 MiB` | `< 20 MiB` | `< 2 dk`, `< 512 MiB` RSS | Açık Akademik |
| **`MET-P1` Ulusal (`105/105` ERA5 Sonrası)** | Yerel CPU (`<= 2` thread) | **`0 B`** *(ERA5 tamamlanınca)* | `< 100 MiB` | `5–15 dk`, `< 1,5 GiB` RSS | `CC-BY-4.0` |
| **Toplam Açık P0–P2 Yeni Bütçe Tavanı** | **Yerel Ağırlıklı** | **`~355–620 MiB`** *(ERA5 dahil)* | **`< 1,0 GiB`** | **Mevcut yerel diskte (`~39 GiB` boş) rahatlıkla karşılanır** | **Tamamı Açık Lisans** |
