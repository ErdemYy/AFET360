# AFET360 — LS-1R Ulusal Coğrafi Runtime, Ingestion ve Lisans Allowlist QA Raporu

**Tarih:** 15 Aralık 2026 · **Dal:** `antigravity/landslide-ls1-national-geography` (PR #15)

## 1. Kapatılan LS-1 Runtime Eksikleri

1. **Gerçek PostGIS Sorguları (`geography_routes.py`):**
   - `GET /api/v1/landslide/geography/provinces/{province_id}/geometry` artık `landslide.landslide_provinces` tablosunu `ST_AsGeoJSON(geom, 6)` ve `ST_IsValid(geom)` ile sorgular.
   - `GET /api/v1/landslide/geography/crosswalk` artık `landslide.landslide_province_basin_crosswalk` tablosunu `province_id`, `include_slivers`, `limit<=200`, `offset` filtreleriyle sorgular.
   - **3 durum net ayrıldı:** `CONNECTED_POPULATED` (`AVAILABLE`), `CONNECTED_EMPTY` (`NOT_AVAILABLE`), DB erişilemez (**HTTP `503`**).
   - `GET /api/v1/landslide/geography/coverage` 8 zorunlu alanı ayrı raporlar: `reference_provinces_registered`, `persisted_province_records`, `valid_persisted_geometries`, `missing_geometries`, `persisted_crosswalk_relations`, `source_revision`, `assessment_scope`, `database_availability`.
   - LS-1 endpoint'lerinin tamamı artık `phase: "LS-1"` döndürür (LS-0 endpoint'leri geriye uyumlu `phase: "LS-0"` korur).

2. **Deterministic & Idempotent Ulusal Coğrafi Ingestion (`geo_ingestion.py`):**
   - Mevcut Flood raw artifact'ları (`geoBoundaries-TUR-ADM1.geojson` SHA-256 `7f2bd35a...`, `hybas_eu_lev06_v1c.zip` SHA-256 `6a4d9bcb...`) değiştirilmeden ve yeniden indirilmeden read-only olarak doğrulanır.
   - 81 benzersiz il, SRID 4326 MultiPolygon, `make_valid` onarım kaydı, WGS84 geodezik alan, geometri SHA-256, il-havza kesişim ve sliver sınıflandırması (`< %1` veya `< 5 km²`) desteklenir.

3. **Lisans Allowlist ve Yeniden Dağıtım Ayrımı (`ls_0002_license_allowlist`):**
   - `ls_0001_landslide_foundation` geçmişi değiştirilmeden additive `ls_0002_license_allowlist` revizyonu eklendi.
   - Denylist yerine açık `license_status` / `acquisition_status` / `turkey_coverage` **allowlist** CHECK kısıtı ve ayrı `redistribution_eligible` sütunu eklendi (`OPEN_NON_COMMERCIAL_OR_RESTRICTED` kaynaklar `redistribution_eligible=TRUE` olamaz).

4. **Güvenlik Filtresi & Canonical Sözleşme Sertleştirmesi:**
   - PR #14'te `scripts/quality_security.py` içindeki `startswith` istisnası tam satır SHA-256 (`c521f43e...`) eşleşmesine daraltıldı ve regresyon testi eklendi.
   - `CanonicalLandslideEvent`: `EXACT_FOOTPRINT` için hem `geometry_sha256` hem `geometry_verified=True` zorunlu; `confirmed_independent_event=True` için `deduplication_verified=True` ve varsayılan olmayan `deduplication_method` zorunlu.
