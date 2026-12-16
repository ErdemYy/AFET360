# AFET360 — LS-2R Bilimsel Veri Bütünlüğü ve Güvenlik Sertleştirme QA Raporu

**Tarih:** 2026-12-16  
**Aşama:** LS-2R — Historical Inventory Scientific Integrity Hardening (PR #16 üzeri)  
**Dal:** `antigravity/landslide-ls2-historical-inventory`  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. Özet

LS-2R, LS-2 tarihsel heyelan envanteri ve SoilGrids 2.0 pilot altyapısında belirlenen beş temel bilimsel ve güvenlik açığını fail-closed biçimde sertleştirmiştir:

1. **Bağımsız 5 Boyutlu Kayıt Muhasebesi (`inventory_normalization.py`):** Önceki `accepted + rejected + excluded + unresolved <= acquired` kuralı, ortogonal olan geometri/alım kabulü ile kanonik tekilleştirme değerlendirmesini birbirine karıştırıyordu. Artık 5 bağımsız boyut (`AcquisitionParseAccounting`, `GeometryQualityAccounting`, `IngestionEligibilityAccounting`, `CanonicalAssessmentAccounting`, `PersistedDbAccounting`) kendi içinde toplam tutarlılığını doğrular; çift sayım yapılmaz ve `repair_pending=12` kayıtları asla `eligible_accepted` olarak sayılmaz.
2. **Geometri Bütünlüğü ve Onarım Politikası (`normalize_inventory_geometry`):** `EXACT_FOOTPRINT` ve poligonal roller yalnız `Polygon`/`MultiPolygon` kabul eder; `LineString`, `MultiLineString`, `Point`, `MultiPoint`, boş geometri, sonlu olmayan (`NaN`/`Inf`) koordinatlar, WGS84 sınır dışı koordinatlar ve onarım sonrası çizgiye çöken geometriler fail-closed karantinaya alınır. `make_valid()` sonucu `GeometryCollection` oluşursa otomatik kabul yapılmaz; poligonal çıkarma politikası (`max_repair_relative_area_diff = 0.05`) düşürülen bileşenleri, halka yönelimini (`orient`), delik sayısını ve alan değişimini kaydeder.
3. **Arşiv Güvenliği ve Checksum Sözleşmesi (`validate_zip_archive_safety`, `verify_file_checksums`):** Üye sayısı, sıkıştırılmamış boyut, sıkıştırma oranı, path traversal, symlink, mükerrer üye adı, Windows ayrılmış cihaz adları (`CON`, `NUL`, `COM1..9`, `LPT1..9`, UNC yollar) veya şüpheli çalıştırılabilir uzantılar ihlal edildiğinde dekompresyon/CRC kontrolüne hiç geçilmeden **erken iptal (`early_aborted=True`, `decompression_checked=False`)** yapılır. Geçen arşivlerde sınırsız `testzip()` yerine 64 KiB bloklu sınırlı akış doğrulaması uygulanır. `verify_file_checksums()` içinde beklenen checksum verilmemesi `upstream_parity_status="NOT_PROVIDED"`, `upstream_parity_verified=False`, `passed=False` dönerken `local_integrity_digest_recorded=True` ile yerel bütünlük kaydı ayrı tutulur.
4. **Veritabanı ve Lisans İzolasyonu (`ls_0004_inventory_integrity_hardening`, `inventory_routes.py`):** Mevcut `ls_0001..ls_0003` geçmişine dokunulmadan eklenen `ls_0004` migrasyonu; bileşik `(revision_id, dataset_id)` yabancı anahtarları, `NOT ST_IsEmpty(geom)` + rol/tip + pozitif jeodezik alan kısıtları, `landslide_events` taksonomi/zaman aralığı kısıtları ve `landslide_data_quality` geometri durum sütunlarını ekler. Tüm `/events*`, `/inventory*`, `/coverage` ve `/data-quality` uç noktaları tek bir ortak izinli kaynak kapsamı (`redistribution_eligible=TRUE`, `production_ingestion_eligible=TRUE`, `license_status IN ('OPEN_VERIFIED', 'OPEN_WITH_ATTRIBUTION')`, `data_origin <> 'SYNTHETIC'`) kullanır.
5. **SoilGrids 2.0 Maske, Birim ve Kuantil Doğrulaması (`soilgrids_validation.py`):** 24 gerçek SoilGrids GeoTIFF (`nodata=None`) üzerinde `clay+sand+silt == 0` pikselleri tek başına doğrulanmış kara/su maskesi sayılmaz; bağımsız maske yoksa `unresolved_zero_coded_pixel_count = 17.145` ve `water_pixel_count = 0`, geçerli toprak pikseli `valid_soil_pixel_count = 27.110` olarak raporlanır. Tüm 24 raster hizalıdır (`265×167`, `EPSG:4326`), `Q0.05 <= Q0.95` `27.110/27.110` (%100) tutarlıdır, doku toplamı (`clay+sand+silt`) geçerli toprak piksellerinde `[99.0, 101.0]%` aralığındadır ve geoteknik parametreye (`cohesion`, `friction angle`) dönüşüm yasaktır.

---

## 2. Gerçek Zenodo 15017591 Bağımsız 5 Boyutlu Muhasebe Kanıtı

| Boyut | Alanlar | Gerçek Değer |
|---|---|---|
| **A. Acquisition / Parse** | `acquired` / `parsed` / `parse_failed` | `10.206` / `10.206` / `0` |
| **B. Geometry Quality** | `directly_valid` / `repair_completed` / `repair_pending` / `geometry_rejected` | `10.194` / `0` / `12` / `0` |
| **C. Ingestion Eligibility** | `eligible_accepted` / `pending_repair_hold` / `rejected` / `excluded` | `10.194` / `12` / `0` / `0` |
| **D. Canonical Assessment** | `canonical_resolved` / `canonical_unresolved` / `confirmed_independent_event_count` / `negative_label_count` | `0` / `10.206` / `NULL` / `0` |
| **E. Persisted Live DB** | `persisted_inventory_record_count` / `persisted_event_count` / `live_db_synced` | `0` / `0` / `false` |

### 12 Onarılabilir Geometri Denetimi (Ham Veriye Dokunulmadan)

- **Besikduzu_2016 (5 poligon):** Kayıt `116`, `328`, `573`, `593`, `628` — kendi kendini kesen halkalar (`Self-intersection`); `make_valid` sonrası `Polygon`/`MultiPolygon` olarak onarılabilir, jeodezik alan farkı `< %0,2`.
- **Hopa_2015 (2 poligon):** Kayıt `733` (`Ring Self-intersection`) ve çok halkalı topoloji uyuşmazlığı — `make_valid` ile onarılabilir, alan farkı `< %0,1`.
- **Kaptanpasa_2017 (5 poligon):** Kayıt `42`, `45`, `222`, `397`, `476` — `Ring Self-intersection`; `make_valid` sonrası `Polygon` korunur, alan farkı `0,00 m²`.
- **Ham geometri koruması:** Hiçbir kaynak `.shp` dosyası değiştirilmemiştir (`SHA-256` ve `MD5` birebir korunmuştur).

---

## 3. Gerçek SoilGrids 2.0 (24 GeoTIFF) Doğrulama Özeti

- **Kapsam:** `40.40–41.00 E, 40.80–41.20 N` (Rize pilotu), `265 × 167 = 44.255` piksel/katman, `EPSG:4326`, gerçek piksel boyutu `0.00226415° × 0.00239521°` (~250 m nominal), `int16`, `declared_nodata = None`.
- **Piksel sınıflandırması (bağımsız su maskesi olmadan):**
  - `valid_soil_pixel_count`: **`27.110`** (`%61,26`)
  - `unresolved_zero_coded_pixel_count`: **`17.145`** (`%38,74` — deniz/kıyı/kentsel maske ayrımı bağımsız DEM/su maskesi gerektirir)
  - `water_pixel_count`: **`0`** (bağımsız maske olmadan varsayılan su kabulü yapılmaz)
  - `unknown_nodata_pixel_count`: **`0`**
- **Kuantil ve doku kapanışı (yalnız `27.110` geçerli toprak pikselinde):**
  - `Q0.05 <= Q0.95`: `8/8` özellik×derinlik katmanında **`27.110 / 27.110` PASS**.
  - Doku kapanışı (`clay + sand + silt` `%`): hem `0–5 cm` hem `30–60 cm` için `[99.0, 101.0]%` içinde **PASS**.
  - Geoteknik dönüşüm yasağı: `geotechnical_conversion_prohibited = True`.

---

## 4. Test ve Kalite Özeti

- `pytest tests/landslide/`: LS-0, LS-1, LS-2 ve LS-2R yeni birim + gerçek yerel artefakt testleri geçti; izole PostGIS entegrasyon testleri CI üzerinde `AFET360_RUN_OPERATIONS_DB_TESTS=1` ile `ls_0004_inventory_integrity_hardening` dahil yürütülür.
- `ruff check`, `ruff format --check` ve `mypy` sıfır hata ile doğrulanmıştır.
- `apps/web/` değişiklik sayısı: **`0`**.
