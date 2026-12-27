# AFET360 — AVALANCHE-7 Veri Kaynağı Fizibilite ve Lisans Raporu

**Tarih:** 27 Aralık 2026 · **Yöntem:** `av7.exposure_research.v1`

## 1. Kaynak Fizibilite ve Lisans Matrisi

| Kaynak Kimliği | Sağlayıcı | Lisans | Yeniden Dağıtım / Atıf | AV-7 Durumu |
| --- | --- | --- | --- | --- |
| `osm_overpass_pilot_extracts` | OpenStreetMap / Overpass API | **ODbL-1.0** | `© OpenStreetMap contributors`; türetilmiş veritabanı paylaşımında Share-Alike yükümlülüğü (açık erişim ≠ sınırsız yeniden dağıtım) | **`ACQUIRED_PILOT_BOUNDED`** (`6` pilot, `7,54 MiB`) |
| `geofabrik_turkiye_pbf` | Geofabrik / OSM | ODbL-1.0 | ODbL Share-Alike | `NOT_ACQUIRED_ALTERNATIVE_SELECTED` (`~600+ MiB`, 6 pilot için gereksiz) |
| `worldpop_tur_2020_constrained_100m` | WorldPop (Univ. Southampton) | **CC-BY-4.0** | Atıf zorunlu | **`ACQUIRED_PILOT_BOUNDED`** (`19,56 MiB`, 2020 100 m constrained) |
| `jrc_ghsl_pop_built` | Avrupa Komisyonu JRC (GHSL) | CC-BY-4.0 | Atıf zorunlu | `NOT_ACQUIRED_ALTERNATIVE_SELECTED` (WorldPop seçildi) |
| `geoboundaries_tur_adm1` | geoBoundaries | CC-BY-4.0 | Atıf zorunlu | **`REUSED_LOCAL_READ_ONLY`** (`0 B`, FL-1 arşivi) |
| `esa_worldcover_2021_10m` | ESA WorldCover | CC-BY-4.0 | Atıf zorunlu | **`REUSED_LOCAL_READ_ONLY`** (`0 B`, AV-1R arşivi) |
| `turkiye_nonpublic_critical_infra` | Kamuya açık olmayan altyapı operatörleri | Kısıtlı | Edinilemez | **`BLOCKED_PERMISSION_OR_SENSITIVITY`** (`0 B`) |

## 2. ODbL 1.0 Yükümlülükleri

OpenStreetMap verileri ODbL 1.0 altındadır: her harita/API/rapor çıktısında `© OpenStreetMap contributors` atfı zorunludur ve kamuya açık türetilmiş veritabanı dağıtımı yapılırsa ODbL Share-Alike koşulları geçerlidir. Ham OSM JSON dosyaları Git dışında (`.local/research/avalanche/av7/raw/`) tutulur.
