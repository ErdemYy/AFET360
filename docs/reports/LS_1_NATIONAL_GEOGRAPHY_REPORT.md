# AFET360 — LS-1 Türkiye Ulusal Heyelan Coğrafi Altyapı Raporu

**Tarih:** 15 Aralık 2026 · **Dal:** `antigravity/landslide-ls1-national-geography` · **Taban (LS-0R):** `79631052809b5a8af96b049d58ac2bd17241472f` (CI `49593835636` 19/19 PASS)  
**Nihai Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** *(Kullanıcı kabulü olmadan `ACCEPTED` veya `CLOSED` ilan edilmez.)*

## 1. Teslim Kapsamı

1. **81 İl Ulusal Referans Sicili (`provinces_ref.py`):**
   - `AFET360-Flood\.local\research\flood\fl1\raw\geoBoundaries-TUR-ADM1.geojson` (`SHA-256: 7f2bd35a9229932f484e1fd4a630073b502a2342b7037ed48c78efa95111f938`, `CC BY-SA 2.0`) ve `hybas_eu_lev06_v1c.zip` (`SHA-256: 6a4d9bcbadacbf6e32936970f84ec77c21809948085d79d1d1d4388964d607fa`, WWF akademik lisans) **read-only olarak yeniden kullanıldı** (`0 B` gereksiz yeniden indirme).
   - Flood branch'i merge edilmedi; `flood.*` şemasına hiçbir runtime bağımlılığı oluşturulmadı.
   - 81 il, 7 coğrafi bölge, 4 UTM zonu (`EPSG:32635..32638`), 7 TUREF TM zonu (`EPSG:5253..5259`), WGS84 bbox, merkez ve geodezik alan (`km²`) kayıtlıdır.
2. **Empirik Geodezik Alan ve CRS Karşılaştırması (`crs_analysis.py`):**
   - Gerçek Türkiye il poligonları üzerinde `pyproj.Geod(ellps="WGS84")` referansına göre ölçülen sapmalar:
     - Muğla (Batı): `EPSG:3035` `0,0000%`, `TR-LAEA` `0,0000%`, `EPSG:32635` `-0,0286%`
     - Ankara (Orta): `EPSG:3035` `0,0000%`, `TR-LAEA` `0,0000%`, `EPSG:32635` `+0,4909%`
     - Rize (Doğu Karadeniz): `EPSG:3035` `0,0000%`, `TR-LAEA` `0,0000%`, **`EPSG:32635` `+3,3142%`**
     - Hakkâri (En Doğu): `EPSG:3035` `+0,0001%`, `TR-LAEA` `0,0000%`, **`EPSG:32635` `+5,6829%`**
   - Sonuç: Tek bir metrik CRS tüm Türkiye'ye zorlanmaz; ulusal alan için WGS84 geodezik / eşit alanlı (`EPSG:3035` / `TR-LAEA`), bölgesel arazi türetimi için zon-bazlı UTM / TUREF TM kullanılır.
3. **İzole `landslide` Veritabanı Migration'ı (`ls_0001_landslide_foundation`):**
   - `down_revision = "0010_terrain_raster_foundation"`, benzersiz revision ID `ls_0001_landslide_foundation` (Flood `0011..0014` ile ID çakışması yok; gelecekte `main` merge sırasında standart `alembic merge heads` ile birleştirilir).
   - 4 temel tablo: `landslide_source_registry` (DB-düzeyi fail-closed lisans CHECK kısıtı), `landslide_source_revisions`, `landslide_provinces` (`MultiPolygon 4326`, GiST indeks, `ST_IsValid`), `landslide_province_basin_crosswalk`.
   - `afet360_app` yalnız `SELECT` yetkisine sahiptir; kalıcı yerel DB üzerinde migration çalıştırılmadı (yalnız izole CI PostGIS testinde doğrulanır).
4. **8 Yeni Salt Okunur Coğrafi Endpoint (`geography_routes.py`):**
   - `/api/v1/landslide/geography/{provinces, provinces/{id}, provinces/{id}/geometry, coverage, pilot-areas, crs-zones, crosswalk}` ve `/api/v1/landslide/map/layers`.
   - Mevcut 6 LS-0 endpoint'i tam regresyonla korundu; `apps/web/` **0 değişiklik**.
