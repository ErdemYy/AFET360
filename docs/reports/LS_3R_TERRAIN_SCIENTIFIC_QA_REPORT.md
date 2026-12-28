# AFET360 — LS-3R Arazi Bilimsel Kalite Güvence (QA) Raporu

**Tarih:** 2026-12-16  
**Aşama:** LS-3R — Terrain Scientific QA Hardening (PR #17 üzeri)  
**Dal:** `antigravity/landslide-ls3-terrain-conditioning`  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. Resmî Kara/Su Maskesi (Copernicus DEM GLO-30 WBM) vs Yükseklik Sezgiseli

LS-3R kapsamında `elevation <= 0 m` kontrolü artık **asla** `verified_water` olarak etiketlenmez; bağımsız doğrulama olmadan yalnız `candidate_water` sayılır. İki Rize paftası için resmî **Copernicus DEM GLO-30 Water Body Mask (WBM)** (`AUXFILES/*_WBM.tif`, toplam `112.609 B` = `0,11 MiB`, 2/2 ETag/MD5 + SHA-256 doğrulamalı; `0=kara, 1=okyanus, 2=göl, 3=akarsu`) edinilmiş ve SoilGrids 2.0 (24 GeoTIFF, `44.255` piksel) ile çapraz doğrulanmıştır:

| Mod | Geçerli Toprak | Doğrulanmış Kara (Sıfır-Kodlu) | Doğrulanmış Su | Aday Su (`elev<=0`) | Çözümlenmemiş Sıfır-Kodlu |
|---|---:|---:|---:|---:|---:|
| Bağımsız maskesiz | `27.110` | `0` | `0` | `0` | `17.145` |
| `elevation <= 0 m` sezgisel | `27.110` | `0` | `0` | `10.808` | `6.337` |
| **Resmî GLO-30 WBM** | **`27.110`** | **`6.290`** | **`10.855`** (`10.842` deniz + `13` akarsu + `0` göl) | `0` | **`0`** |

- Tüm 24 SoilGrids rasterında `Q0.05 <= Q0.95` (`27.110/27.110`) ve doku kapanışı (`clay+sand+silt ∈ [99, 101]%`) **PASS** kalmıştır.

---

## 2. Aday Yamaç Birimi (Slope Unit) Bilimsel QA

- **Bilimsel statü:** `CANDIDATE_RESEARCH_SLOPE_UNITS_ALTERNATIVE` (`WATERSHED_DIVIDE_VALLEY_SIDE_HALF_BASIN`). GRASS `r.slopeunits` ortamda kurulu değildir ve bu çıktı `r.slopeunits` eşdeğeri **değildir**.
- **D8 yol izleme düzeltmesi:** Yapay `rows + cols` adım kesintisi kaldırıldı; döngü korumalı tam izleme ile `path_truncated = 0`, `cycle_detected = 0` doğrulandı.
- **Tam 14 Metrikli Raster/Vektör QA (Rize Pilotu, Resmî WBM Kara Maskesi):**
  - `total_eligible_land_pixels`: **`1.921.803`** (`1.729,62 km²`), `excluded_water_pixels`: `643.772`, `unknown_mask_pixels`: `26.393`
  - `assigned_pixels`: **`1.866.019`** (`%97,10` kapsama), `unassigned_pixels`: **`55.784`** (`44.565` kanal öncesi sınıra akan, `3.089` min havza altı, `8.130` sliver)
  - `accepted_unit_count`: **`4.430`**, `sliver_filtered_count`: `206` (`7,317 km²`), `over_max_area_count`: `0`, `invalid_geometry_count`: **`0`**
  - **Gerçek Shapely `STRtree` vektör çakışma alanı:** **`0,0 km²`** (`0` çakışan çift)
  - `gap_area_km2`: `50,2056 km²`, `coverage_fraction`: **`0,970973`**
  - `unit_area_consistency_max_rel_diff`: **`0,0`** (`raster_vector_parity_passed = true`)
  - **Kritik Bilimsel Bulgu:** `disconnected_component_count = 3.998 / 4.430` birim `MultiPolygon` parçalanması göstermektedir (30 m pürüzlü DSM üzerinde piksel bakı yarımküresi bölünmesi nedeniyle). Bu nedenle mevcut birimler **modelleme için kesin kabul edilmiş yamaç birimleri değildir**; LS-5 öncesinde morfolojik yumuşatma veya gerçek `r.slopeunits` doğrulaması gereklidir.

---

## 3. Hidrolojik Kenar Etkileri ve Algoritmik Dürüstlük

- **5 Sınıflı Hidrolojik Kenar Durumu (Rize Pilotu, `2.591.968` piksel):**
  - `interior_valid`: **`1.916.508`** (`%99,72` kara)
  - `upstream_coverage_uncertain`: **`4.428`** (`%0,23` kara — üst havzası 600 m tamponlu dış sınırdan kesilen D8 kolları)
  - `boundary_affected`: **`0`** (600 m tampon dış kenarı soğurmuştur)
  - `hydrologically_unresolved`: **`867`** (`%0,05` kara — iç düz/çukur `fdir=0`)
  - `nodata_or_water_excluded`: **`670.165`** (resmî WBM su + nodata)
- **Algoritma adlandırması:** Drenaj mesafesi dürüst biçimde `two_pass_chamfer_approximate_euclidean` (`chamfer_approx_euclidean_m`, gerçek Öklid'e göre maks `~%5,5` diyagonal sapma) olarak etiketlendi; D8 akış birikimi karmaşıklığı **`O(N log N)`** (yükseklik sıralama + `O(N)` akış geçişi) olarak düzeltildi.

---

## 4. Gerçek Kesirli Piksel Desteği (Footprint Pixel Support)

- `1.211` pilot footprint için 7 ayrı destek metriği hesaplandı (`footprint_area_m2`, `nominal_area_equivalent_pixels`, `intersecting_raster_pixels`, `valid_intersecting_pixels`, `area_weighted_effective_pixel_support`, `coverage_fraction`, `nodata_fraction`) ve nokta örneklemesi, alan-ağırlıklı footprint ortalaması ve aday yamaç birimi özeti ayrıldı.
- **Kritik Bilimsel Bulgu:** Önceki `all_touched=True` tamsayı sayımı küçük heyelanların piksel köşelerine değmesiyle `411` kaydı `>= 4` piksel gibi gösteriyordu. Gerçek **alan-ağırlıklı kesirli piksel desteği (`>= 4,0` etkili 30 m piksel = `3.600 m²`)** uygulandığında **`1.209 / 1.211` (`%99,83`)** footprint `< 4,0` etkili piksel desteğine sahiptir. Küçük kayıtlar silinmemiştir; hiçbiri otomatik `training_ready` ilan edilmemiştir.

---

## 5. Gerçek Kaynak Ölçümü ve API Lisans Bütünlüğü

- **Gerçek ölçülen Peak RSS:** **`783,04 MiB`** (`peak_rss_measured = true <= 2 GiB`), kalıcı işlenmiş disk **`147,05 MiB <= 1 GiB`**, duvar süresi **`142,79 s`** (CPU-only, 2 thread).
- [terrain_routes.py](file:///C:/Users/Erdem/Documents/AFET360-Landslide-LS3/apps/api/afet360_api/landslide/terrain_routes.py): `/terrain/slope-units`, `/terrain/slope-units/{unit_id}` ve `/inventory/{record_id}/terrain` uç noktaları `landslide_terrain_processing_runs → landslide_source_registry` üzerinden lisans ve `redistribution_eligible = TRUE` denetimine bağlandı; kısıtlı kaynaklardan türetilen yamaç birimleri ve özellikler API üzerinden sızamaz.
