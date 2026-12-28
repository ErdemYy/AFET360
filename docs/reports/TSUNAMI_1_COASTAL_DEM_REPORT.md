# AFET360 — TSUNAMI-1 Kıyı Topografyası (Copernicus DEM GLO-30) Raporu (`TSUNAMI_1_COASTAL_DEM_REPORT.md`)

**Ürün ve Lisans:** Copernicus DEM GLO-30 Public (`1 arc-second` ~30 m **Digital Surface Model — DSM**, `EGM2008_ORTHOMETRIC`, AWS Open Data anonim HTTPS, Copernicus DEM Açık Lisans).  
**Kritik Yüzey Ayrımı:** GLO-30 bir **DSM**'dir (`is_dsm_not_bare_earth_dtm = true`); bina çatıları ve bitki örtüsü yüksekliklerini içerir ve asla çıplak arazi (`bare-earth DTM`) olarak sunulmaz.

## 1. Kıyı Pafta Muhasebesi (51 Gerekli 1°×1° Kıyı Paftası)

- **Toplam Gerekli 1°×1° Kıyı Paftası (10 km kıyı tamponu kesişimi):** **`51`**
- **Yerel SHA-256 ile Yeniden Kullanılan (`0 B` transfer):** **`9`** pafta:
  - Muğla Phase 3C (`5` kıyı): `N36E027`, `N36E028`, `N36E029`, `N37E027`, `N37E028`
  - Rize Landslide (`2` kıyı): `N40E040`, `N41E040`
  - Avalanche AV-1 (`2` kıyı): `N37E035`, `N41E041`
- **TSUNAMI-1'de Yeni Edinilen:** **`25`** pafta (**`576.318.762 B` = `549,620 MiB` <= `550 MiB`** bütçe sınırı)
- **Toplam Kapsanan Kıyı DEM Paftası:** **`34 / 51` (`%66,7`)** (Marmara, Ege, Doğu Akdeniz kıyılarının tamamına yakını ve Doğu Karadeniz'in bir bölümü)
- **Bütçe Sınırında Güvenli Durdurulan Eksik Paftalar (`17` pafta — `STOPPED_BUDGET_LIMIT`):**
  `N40E030`, `N40E031`, `N40E037`, `N40E038`, `N40E039`, `N41E027`, `N41E029`, `N41E030`, `N41E031`, `N41E032`, `N41E033`, `N41E034`, `N41E035`, `N41E036`, `N41E039`, `N42E034`, `N42E035` (ağırlıklı olarak Batı/Orta Karadeniz kıyı şeridi).

Eksik paftalar gizlenmemiştir ve `tsunami.tsunami_dem_tiles` tablosunda `MISSING_NOT_ACQUIRED` statüsüyle kayıtlıdır.
