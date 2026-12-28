# AFET360 — INTEGRATION-01 Birleşik API Çalışma Zamanı Doğrulama Raporu

**Tarih:** 28 Aralık 2026  
**Çalışma Zamanı:** Tek FastAPI uygulaması (`apps/api/afet360_api/main.py`) · `742` GET endpoint (`0` çakışma, `0` mutasyon endpoint'i)  
**Veritabanı Bağlantısı:** En az yetkili `afet360_app` rolü ile canlı izole PostGIS (`127.0.0.1:55491`).

## 1. 637 Statik GET Endpoint Tarama Sonucu (Düzeltme Öncesi vs Sonrası)

| Metrik | Düzeltme Öncesi | Düzeltme Sonrası | Açıklama |
| --- | --- | --- | --- |
| Test edilen statik GET | 637 | 637 (+5 `/api/v1/integration/*` = 642) | Parametreli (`{id}`) 100 yol ayrıca OpenAPI parity ile doğrulandı |
| `HTTP 200` | 617 | **623** (+5 integration = **628**) | `CONNECTED_POPULATED`, `CONNECTED_EMPTY`, `METADATA_ONLY`, `NOT_AVAILABLE` |
| `HTTP 404` | 8 | **8** | Boş DB'de dürüst `not found` (Deprem analiz/fay 7, Terrain kontur 1) |
| `HTTP 422` | 6 | **6** | Zorunlu sorgu parametresi doğrulaması (Geospatial 2, Terrain 2, Weather 2) |
| `HTTP 503` (Gerçek hata) | **6** | **0** | Tüm hatalı SQL / yetki kaynaklı 503'ler çözüldü |
| `HTTP 500` | 0 | **0** | Sıfır beklenmeyen iç hata |

## 2. Çözülen Gerçek 503 Hataları (Sahte 200 / Fallback Kullanılmadan)
1. **Kuraklık 6 varsayılan API sorgusu (`apps/api/afet360_api/drought/routes.py`):**
   - Etkilenen endpoint'ler: `/api/v1/drought/acquisition/packages`, `/api/v1/drought/assets`, `/api/v1/drought/geography/basins`, `/api/v1/drought/grids/crosswalk`, `/api/v1/drought/land-cover/summaries`, `/api/v1/drought/observations/monthly-availability`.
   - **Kök neden:** PostgreSQL/psycopg3 prepared statement yürütümünde `(:param IS NULL OR col = :param)` ifadesinin `None` parametrede `IndeterminateDatatype` hatası vermesi ve route `except SQLAlchemyError` bloğunun bunu `HTTP 503`'e çevirmesi.
   - **Çözüm:** Tüm 6 sorguda açık `CAST(:param AS TEXT)` kullanıldı -> `6/6 HTTP 200` (`CONNECTED_EMPTY`).
2. **Kuraklık 10 uydu/bitki tablosu `SELECT` yetkisi (`dr_0006`):**
   - **Kök neden:** `dr_0006_satellite_vegetation_stress.sql` dosyasında `GRANT SELECT ... TO afet360_app` eksikti; `afet360_app` ile sorgulanan bitki stresi endpoint'leri `503` veriyordu.
   - **Çözüm:** Eklemeli `int_0002_permissions_and_audit` migration'ı ile 10 tabloya salt okunur `SELECT` verildi -> `/api/v1/drought/vegetation/products` canlı `afet360_app` ile `HTTP 200` (`CONNECTED_POPULATED`).
3. **Çığ `/api/v1/avalanche/terrain/coverage` (`apps/api/afet360_api/avalanche/routes.py`):**
   - **Kök neden:** `get_avalanche_terrain_coverage` fonksiyonu `get_avalanche_geography_coverage(connection)` çağrısını doğrudan Python'dan yaparken `source_revision` varsayılan değeri `fastapi.params.Query(None)` nesnesi olarak kalıyor, tablo dolu olduğunda (`persisted_cnt > 0`) psycopg3 `cannot adapt type 'Query'` hatası fırlatıp `503` üretiyordu.
   - **Çözüm:** `source_revision: str | None = Query(None)` parametresi eklendi ve iletildi -> dolu PostGIS üzerinde `HTTP 200` (`CONNECTED_POPULATED`).
4. **Heyelan & Meteoroloji canlı PostGIS bağlantısı:**
   - Tüm 45 Heyelan ve 140 Meteoroloji GET endpoint'i canlı izole PostGIS + `afet360_app` ile `0` 503 hatasıyla doğrulandı.

## 3. Gerçek Veritabanı Kesintisi (`HTTP 503`) Doğrulaması
- Kapalı porta (`127.0.0.1:59999`) yönlendirilen testte `/api/v1/integration/status` ve `/api/v1/integration/import-audit` gerçek `HTTP 503 {"detail":"Database unavailable"}` döndürmüştür (`test_integration_endpoints_metadata_and_genuine_503` PASS). Metadata endpoint'leri (`cross-hazard/contracts`, `geography/registry`, `model-readiness`) DB bağımsız `HTTP 200` (`METADATA_ONLY`) döner.
