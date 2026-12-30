# AFET360 — MODEL-01R Kaynak Kullanımı, Transfer ve Performans Raporu

**Tarih:** 30 Aralık 2026  
**Dal / Worktree:** `antigravity/model01-national-shared-data` · `AFET360-Model-01` (PR #73)  
**Çalışma Modu:** CPU-only (`OMP/OPENBLAS/MKL/NUMEXPR_NUM_THREADS=2`), TLS doğrulaması daima açık (`verify=True`).

---

## 1. Gerçek Ağ Transferi Muhasebesi (Bütçe Tavanlarına Göre)

| Kaynak / Kategori | Onaylı Üst Sınır | MODEL-01R Gerçek Yeni Transfer | Retry / Başarısız | Durum |
| --- | ---: | ---: | ---: | :---: |
| **ERA5 Günlük (`era5_core` / MET-3)** | `1,00 GiB` alt / `1,25 GiB` toplam MET-3 | **`3.061.947 B`** (`2,92 MiB`; toplam MET-3 `74,76 MiB`) | `0 B` | **`PASS`** |
| **Copernicus DEM GLO-30 (Yeni)** | **`1,6000 GiB`** (`1.717.986.918 B`) | **`1.716.947.903 B`** (**`1,5990 GiB`**) | `0 B` | **`PASS`** *(kesin tavanda durdu)* |
| **Ham VIIRS (Orman Yangını)** | `0 B` | **`0 B`** | `0 B` | **`PASS`** |
| **Yeni GFS Arşivi** | `0 B` | **`0 B`** | `0 B` | **`PASS`** |
| **Diğer Büyük Veri Edinim** | `0 B` (ayrı onay gerekir) | **`0 B`** | `0 B` | **`PASS`** |
| **MODEL-01R Toplam Yeni Dış Transfer** | — | **`1.720.009.850 B` (`1,6019 GiB`)** | **`0 B`** | **`PASS`** |

---

## 2. Bellek (OS Peak RSS), Disk ve İşlem Süresi Ölçümleri

| Aşama / İşlem | Gerçek Süre | OS Peak RSS | Hedef RSS (`<= 2 GiB`) | İşlem Sonrası Boş Disk (`>= 5 GiB`) |
| --- | ---: | ---: | :---: | ---: |
| **1. Mevcut `63` DEM Paftası SHA-256 & QA (`verify-dem`)** | `67 sn` (`1 dk 7 sn`) | `293,21 MiB` | **`PASS`** | `58,10 GiB` |
| **2. Eksik `43` GLO-30 Paftası Edinimi & QA (`acquire-dem`)** | `1.877 sn` (`31 dk 17 sn`) | `307,24 MiB` | **`PASS`** | `56,33 GiB` |
| **3. `106` Pafta 6-Bantlı Arazi Özelliği Üretimi (`terrain-features`)** | `1.883,43 sn` (`31 dk 23 sn`) | **`1.686,46 MiB`** | **`PASS`** (`<= 2.048 MiB`) | **`47,38 GiB`** |
| **4. ERA5 `2` Ulusal Paket + 13-Kapılı QA (`Tmax>=Tmin`)** | `~25 sn` (indirme + QA) | `< 300 MiB` | **`PASS`** | `47,38 GiB` |

- **Geçici Dosya Temizliği:** Tüm `.tif.part` geçici dosyaları atomik taşıma sonrası sıfırlanmıştır (`0` artık `.part` dosyası).
- **Kalıcı Kullanıcı DB Koruması:** Kalıcı kullanıcı veritabanlarına `0` yazma / `0` migration yapılmıştır.
- **Sır / Kimlik Bilgisi Koruması:** Loglarda ve Git izli dosyalarda hiçbir API anahtarı veya kişisel kimlik bilgisi kaydedilmemiştir.
