# AFET360 — TSUNAMI-1R Kıyı DEM Tamamlama ve Dikey Datum QA Raporu (`TSUNAMI_1R_DEM_COMPLETION_AND_DATUM_QA_REPORT.md`)

**Tarih:** 28 Aralık 2026 · **Faz:** `TSUNAMI-1R` (PR #56) · **Dikey Datum Statüsü:** `NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL`

## 1. Kalan 17 Karadeniz Copernicus DEM GLO-30 Paftasının Tamamlanması

- **Gerekli pafta listesi uzlaştırması (Eski vs Yeni Çoklu-UTM Metrik 10 km Kara Şeridi):**
  - TSUNAMI-1 gerekli pafta sayısı: **`51`**
  - TSUNAMI-1R metrik 10 km kara şeridi gerekli pafta sayısı: **`51`** (Eklenen: `0`, Çıkarılan: `0` — tam uyum)
- **Mevcut 34 pafta tekrar indirilmedi (`0 B`):** `9` yerel yeniden kullanım (`Muğla/Rize/Avalanche`) + `25` mevcut TSUNAMI-1 paftası SHA-256 ile doğrulandı.
- **Yeni edinilen TSUNAMI-1R Karadeniz paftaları:** **`17 / 17`** (`VERIFIED_COMPLETE`, tümünde `valid_pixel_fraction = 1,000`, `CRS = EPSG:4326`, `vertical_datum = EGM2008_ORTHOMETRIC`, `is_dsm_not_bare_earth_dtm = true`, lisans: Copernicus DEM Open License).
- **Toplam kıyı DEM kapsaması:** **`51 / 51`** (**`0`** eksik pafta).
- **Ayrı TSUNAMI-1R transfer defteri (`budget_ledger_ts1r.json`):** **`441,5038 MiB`** (`462.950.261 B`) `<= 450 MiB` tavanı (`0 B` retry/failed). Orijinal TSUNAMI-1 transfer defteri (`765,2786 MiB`) değiştirilmeden korundu.

## 2. Dikey Datum Ayrımı ve Açık Lisanslı Yakın Kıyı DTM/Batimetri Fizibilitesi

| Veri Katmanı | Dikey Datum | Yüzey Tipi | Birleştirildi mi? | Durum |
| --- | --- | --- | --- | --- |
| `GEBCO_2020` (15 arc-sec) | `MEAN_SEA_LEVEL_MSL` | Deniz batimetrisi + kaba kara | **HAYIR** | Ayrı katman olarak korundu |
| `EMODnet DTM 2024` (~3,75 arc-sec) | `CHART_DATUM_LAT` | Deniz batimetrisi (CC-BY-4.0) | **HAYIR** | Ayrı katman olarak korundu |
| `Copernicus DEM GLO-30` (30 m) | `EGM2008_ORTHOMETRIC` | **DSM** (bina/bitki dahil, bare-earth DTM değil) | **HAYIR** | `51/51` kıyı paftası tamamlandı |
| HGM Ulusal Kıyı LiDAR DTM | `TUDKA-99` | Bare-earth DTM | **HAYIR** | `BLOCKED_PERMISSION_REQUIRED` (açık lisans yok) |
| SHODB Liman/Boğaz Hidrografik Harita | `CHART_DATUM_LAT` | Yüksek çözünürlüklü batimetri | **HAYIR** | `BLOCKED_PERMISSION_REQUIRED` (kısıtlı) |

**Kesin Karar:** Doğrulanmış dikey datum dönüşüm artifact'ı (LAT ↔ MSL ↔ EGM2008 ↔ TUDKA-99) bulunmadığından hiçbir topo-batimetri birleştirmesi yapılmamıştır ve **`NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL`** statüsü korunmaktadır.
