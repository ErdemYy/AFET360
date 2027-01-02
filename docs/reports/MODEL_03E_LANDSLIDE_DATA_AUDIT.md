# AFET360 — MODEL-03E: Mevcut Heyelan Verileri ve LS-P1 Referans Denetimi

- **Tarih:** 2 Ocak 2027
- **Dal / PR / Checkpoint:** `antigravity/model02-multihazard-kaggle-training` · PR #74 · `2892f8283d0cc44bfbf07d5d9e9f01a5b99a3e31`
- **Yeni Harici Veri İndirmesi:** **`0 B`** *(tüm yerel arşivler salt okunur bağımsız SHA-256 doğrulamasından geçirildi; aktif ERA5 ve EWDS GloFAS süreçlerine müdahale edilmedi)*

---

## 1. Korunan `LS-P1` Referans Modeli ve Bağımsız SHA-256 Doğrulaması

| Artifact (`ls-p1-20261230T143047Z-b8db2e14`) | Boyut (B) | Bağımsız SHA-256 | Durum |
| --- | ---: | --- | :-: |
| `pu_random_forest.model.npz` *(seçilen LS-P1 referansı)* | `51.862` | `ed92a77667813373c08581a531963c710ddd60ef832f2a2b63e0928e13a1198e` | **DOĞRULANDI (KORUNDU)** |
| `ls_p1_study_results.json` | `22.767` | `7e366d95483cfef00dfe238d28618b65eaa9dd804ca5a5d01fec0db7071243a8` | **DOĞRULANDI (KORUNDU)** |
| `artifact_manifest.json` | `1.299` | `4bd41dfd327faeed59c43760b1f90c45e53bce39c915351d5c4b9adc640c8785` | **DOĞRULANDI (KORUNDU)** |
| `ls_p1_rize_slope_units_v1.npz` *(yerel Rize paketi)* | `718.853` | `03469ad36b4d49ce2eada0ee42402526bc118b275facc77f5ce3cbbfb0b66f00` | **DOĞRULANDI** |

---

## 2. Ham Kaynak Arşivleri, Geometri ve Olay Tekilleştirme Denetimi

| Kaynak (`AFET360/.local/landslide/`) | Boyut (B) | Lisans | Bağımsız SHA-256 |
| --- | ---: | --- | --- |
| `rize_pilot_slope_units_v1.geojson` | `28.360.467` | Copernicus DEM Lisansı | `436a6ea04092aebb7fa0e68bec1a973d06f3d13187ee2a815d8534f4a5c00144` |
| `rize_pilot_footprint_enrichment_v1.json` | `2.300.847` | CC BY 4.0 + Copernicus DEM | `67cb80e448e2ef280984f3e222541f2d693473ab8115df17f8fc5a400020d89f` |
| `rize_pilot_pipeline_manifest.json` | `29.770` | Copernicus DEM Lisansı | `f594813b65c65d383a8e7caaa9cf97471c39089dc22dd3a2c0fb6ae0a637e623` |
| `Turkiye_Eastern_Black_Sea_LSE_Database.zip` (Zenodo `15017591`) | `5.677.777` | `CC BY 4.0` (Çömert vd., 2025) | `bfb098e9b6b5059320ae76c45bbf198132d8cbfe5c8a1b6b643ff2254d39239c` |
| `soilgrids_manifest.json` (ISRIC SoilGrids 2.0 250 m) | `5.193` | `CC BY 4.0` | `6a9e891c32ca54f365fa8bc189ab9fd3f9942dcfab5cfe8aeb981e096aad8983` |
| `ls4_meteorological_manifest.json` (Open-Meteo ERA5) | `21.581` | `CC BY 4.0` | `b514d1b0d78ec8546a51a1a9a3b8c32153d3a9ec22a646996a97b032e267157a` |

- **Sayısal Muhasebe:** `4.430` benzersiz yamaç birimi, `1.211` DEM içi heyelan izi → `1.204` yamaç birimleriyle kesişen iz, **`43`** pozitif yamaç birimi, **`4.387`** etiketsiz yamaç birimi, **`0`** doğrulanmış negatif etiket, `29` gerçek özellik, `80` adet `5 km` blok, **`5`** pozitif blok.
- **Olay Tekilleştirme:** `1.204` heyelan poligonu asla `1.204` bağımsız olay olarak sayılmaz; bunlar yalnızca **`3` tetikleyici epizoda** aittir (`Kaptanpasa_2017`: `1.135` iz [%94,3], `Kaptanpasa_2015`: `67` iz [%5,6], `Of`: `2` iz [%0,2]). `112` poligon birden fazla yamaç birimine taşar ve `landslide_group_id` ile atomik bloklara birleştirilerek sıfır geometri sızıntısı sağlanmıştır.
