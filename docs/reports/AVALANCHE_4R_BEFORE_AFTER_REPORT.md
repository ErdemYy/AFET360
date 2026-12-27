# AFET360 — AVALANCHE-4 → AVALANCHE-4R Önce / Sonra Karşılaştırma ve Artifact Provenance Raporu

**Tarih:** 27 Aralık 2026 · **Revizyon:** `av4r.v2r` (`av4r.pra_susceptibility.v2`) · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Önce / Sonra Temel Metrikler

| Gösterge | AV-4 (`av4.v1`, Korundu) | AV-4R (`av4r.v2r`) | Değişim / Açıklama |
| --- | ---: | ---: | --- |
| Yöntem Sürümü | `av4.pra_susceptibility.v1` | `av4r.pra_susceptibility.v2` | Fiziksel eğim kapısı + kesin poligonizasyon + kesin piksel muhasebesi |
| 19 Pafta Senaryo E PRA Alanı (km²) | 77.578,422 | **19.649,604** | `-74,67%` (`53.422,664 km²` düz/uygunsuz arazi bastırıldı) |
| Ulusal Türkiye PRA Alanı (Senaryo E, km²) | 73.840,486 | **18.760,008** | `-74,59%` (`52.398,354 km²` bastırıldı + kesin piksel-il kesişimi) |
| Ulusal Tam Fiziksel Destek (km² / %) | 117.407,605 (`%15,05`) | **112.953,982 (`%14,48`)** | Türkiye dışı/deniz `45.038,189 km²` kesin hariç tutuldu |
| Ulusal `UNASSESSED` Alan (km² / %) | 662.635,857 (`%84,95`) | **667.089,480 (`%85,52`)** | Korunum doğrulandı (`%14,48 + %85,52 = %100,00`) |
| 6 Pilot Aday Poligon Sayısı | 114 | **643** | `convex_hull = 0`, `truncated = 0`, `2.602` iç delik korundu |
| 6 Pilot Poligon Planimetrik Alanı (km²) | 516,6868 | **233,3004** | Geodezik alan `233,3564 km²` (fark `<= 0,143%`), yüzey `290,0559 km²` |
| Doğrulanmış Tarihsel Release Poligonu | 0 | **0** | `RELEASE_AREA_EMPIRICAL_VALIDATION_NOT_AVAILABLE` (`ROC-AUC = NULL`) |
| Yeni Dış Veri Transferi | `0 B` | **`0 B`** | `<= 10 MiB` bütçe içinde |
| Yeni Yerel Disk (`artifacts/v2r/`) | `4,67 MiB` (korundu) | **`13,70 MiB`** | `<= 5 GiB` bütçe içinde; önceki AV-4 revizyonu silinmedi |

## 2. Artifact Üst Hash Zinciri (Provenance)

Her AV-4R artifact'ının (`30` GeoTIFF + `6` GeoJSON = `36` artifact) `parent_hashes` nesnesi artık yalnızca ERA5-Land dosyalarını değil, eksiksiz 7 bileşenli hash zincirini içerir:
1. `dem_tile_sha256` (gerçek Copernicus DEM GLO-30 paftası)
2. `terrain_derivatives_sha256` (AV-1R kalıcı 5 türetim GeoTIFF'i veya `WINDOWED_ON_THE_FLY_FROM_DEM`)
3. `worldcover_tile_sha256` (gerçek ESA WorldCover 2021 10 m paftası veya `null`)
4. `snow_climatology_nc_sha256` (2 DROUGHT-6R ERA5-Land NetCDF arşivi)
5. `av3r_summary_sha256` (`av3r_snow_summary.json`)
6. `membership_parameters_sha256` (tüm eğim, VRM, eğrilik, rölyef, orman, kar ve senaryo parametreleri)
7. `method_version` (`av4r.pra_susceptibility.v2`)

**AV-4R Özet Artifact SHA-256:** `5dbc896b8795f212e9a393f8a85a799a218a1e7290490cf4ff048f7a8cd0201d` (`av4r_pra_susceptibility_summary.json`).

## 3. Yerel PostGIS QA Durumu

Yerel Docker Desktop daemon bu oturumda kapalı olduğundan yerel izole PostGIS import `NOT_RUN` (GitHub Full CI içinde PostGIS upgrade/downgrade/upgrade, recovery, read-only permissions ve güvenlik kapıları koşulmaktadır).
