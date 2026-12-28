# AFET360 — LS-2 Bilimsel Veri Kalitesi Raporu

**Tarih:** 2026-12-15  
**Aşama:** LS-2 — Historical Landslide Inventory

## 1. Kalite Kapısı Sonuçları

| Kalite Kapısı | Kapsam | Durum | Kanıt / Açıklama |
|---|---|---|---|
| `source_identity` | Zenodo `15017591`, SoilGrids `2.0`, Kahramanmaraş `18532071/17662343`, COOLR | **`PASS`** | Resmi API metadata ve DOI kayıtları doğrulandı. |
| `asset_checksum` | Zenodo `15017591` ZIP + 24 SoilGrids TIFF | **`PASS`** | MD5 `7f3f6f0b1aea228962df140f50408a97` birebir eşleşti; 25/25 SHA-256 kaydedildi. |
| `archive_integrity` | Zenodo `15017591` ZIP (`137` üye, `9,73 MiB` açık) | **`PASS`** | Traversal, symlink, zip-bomb veya bozuk üye yok (`0` ihlal). |
| `schema_validation` | 8 poligon + 8 nokta shapefile | **`PASS`** | Tüm katmanlarda tutarlı `['LS_ID', 'Area_M2']` DBF şeması. |
| `crs_validation` | 16 shapefile + 24 GeoTIFF | **`CONFLICTS_FOUND`** | `besikduzu_2016_landslide_poly.prj` içinde Compound CRS (`WGS_1984_UTM_Zone_37N` + `VERTCS NVT1`) bulundu; yatay `EPSG:32637` doğrulandı ve `EPSG:4326`'ya dönüştürüldü. |
| `geometry_validity` | `10.206` poligon | **`CONFLICTS_FOUND`** | `12` kendi kendini kesen poligon (`Besikduzu_2016`: 5, `Hopa_2015`: 2, `Kaptanpasa_2017`: 5); `12/12` `make_valid` ile onarılabilir, `0` boş geometri. |
| `geometry_role_consistency` | Poligon vs Nokta vs Coverage | **`PASS`** | `MAPPING_COVERAGE` asla `EXACT_FOOTPRINT` olamaz; nokta katmanı poligona buffer yapılmaz. |
| `temporal_precision` | Epizot vs poligon tarihi | **`CONFLICTS_FOUND`** | Poligon başına kesin saat/gün DBF'te yok; yalnız epizot düzeyi `YEAR` korunur, yapay timestamp üretilmez. |
| `source_license` | Tüm kaynaklar | **`CONFLICTS_FOUND`** | Zenodo `15017591` & SoilGrids `CC BY 4.0` (`PASS`); Kahramanmaraş `18532071/17662343` `license: null` (`LICENSE_REVIEW_REQUIRED`, fail-closed). |
| `duplicate_assessment` | Kaynaklar arası tekilleştirme | **`NOT_ASSESSED`** | NASA COOLR ulaşılamaz ve MTA/Kahramanmaraş kilitli olduğundan çapraz kaynak tekilleştirmesi yapılmadı (`confirmed_independent_event_count=NULL`). |
| `missingness` | DBF & SoilGrids nodata | **`CONFLICTS_FOUND`** | DBF'te hareket türü/malzeme/aktivite/tarih yok (`UNKNOWN`); SoilGrids WCS `NODATA: None` dönüp denizi `0` kodluyor (kara maskesiyle ayrıldı). |
| `coverage_evidence` | Doğu Karadeniz vs 81 il | **`CONFLICTS_FOUND`** | Yalnız Doğu Karadeniz'de 8 epizot; Türkiye'nin geri kalan 75+ ilinde kayıt yokluğu negatif etiket değildir. |
| `production_eligibility` | Canlı kalıcı DB | **`NOT_APPLICABLE`** | LS-2 kapsamında kalıcı kullanıcı DB'sine yazma yasaktır; yalnız izole test PostGIS doğrulaması yapılmıştır. |
| `attribution` | CC BY 4.0 kaynaklar | **`PASS`** | Çömert et al. (2025) ve Poggio et al. (2021) atıfları sözleşmeye işlendi. |
| `reproducibility` | Deterministik manifest ve testler | **`PASS`** | Çevrimdışı keşif JSON'ları ve `pytest` doğrulama testleri üretildi. |

## 2. Kayıt Muhasebesi Özeti (Zenodo 15017591 Çevrimdışı Keşif)

- `acquired_record_count` (poligon ayak izi): **`10.206`** (eşleştirilmiş `10.206` nokta ayrı geometri temsili olarak sayılır, çift sayılmaz)
- `parsed_record_count`: **`10.206`**
- `accepted_record_count` (doğrudan geçerli): **`10.194`**
- `repaired_candidate_count` (`make_valid` ile onarılabilir): **`12`** (`before/after SHA-256` ve alan farkı kaydedilir)
- `rejected_record_count` (boş/onarılamaz): **`0`**
- `excluded_record_count` (lisans/sentetik): **`0`**
- `unresolved_record_count` (çapraz tekilleştirme bekleyen): **`10.206`**
- `confirmed_independent_event_count`: **`NULL`**
- `negative_label_count`: **`0`**
