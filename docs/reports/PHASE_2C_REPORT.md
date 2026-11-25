# Phase 2C — NASA FIRMS Wildfire Observation Intelligence teslim raporu

**Durum: REVIEW_REQUIRED** · **24 Kasım 2026 · Europe/Istanbul**

**Geliştirme aracı / model:** Google Antigravity — Gemini 4 Neon High

## 1. Mimari özet ve credential doğrulaması

Mevcut Phase 1B bilimsel gözlem şeması (`science.observations`, `science.source_revisions`, `science.provenance_records`), Phase 2A güvenli `ProviderHttpClient` katmanı ve Phase 1C/2B PostgreSQL iş kuyruğu genişletilerek NASA FIRMS VIIRS 375 m uydu termal anomali gözlem hattı kuruldu:

- **Yeni modüller:** `firms_catalog.py`, `nasa_firms.py`, `firms_storage.py`, `wildfire_routes.py`, Alembic `0006_firms_observations.py`, `test_wildfire_firms.py`, `test_wildfire_firms_db.py`.
- **Credential güvenliği:** `AFET360_NASA_FIRMS_MAP_KEY` yerel `.env` dosyasından `SecretStr` olarak doğrulandı (`credential_configured=true`, 32 karakter alfasayısal). Gerçek anahtar hiçbir log, QA JSON, API yanıtı, DB kaydı veya raporda yer almadı; path tabanlı `/[REDACTED]/` maskeleme ve DB `CHECK` kısıtı uygulandı.
- **Phase 2A probe düzeltmesi:** Canlı NASA FIRMS Data Availability CSV başlığının `data_id,min_date,max_date` olduğu gözlemlendi; `probe_targets.py:firms()` güncellendi ve canlı `scripts.provider_probe nasa_firms --record` **`ACCESS_VERIFIED` (`HTTP 200`, 442 B, 12 kaynak)** döndü.

## 2. Kontrollü gerçek NASA FIRMS pilot sonuçları

Pilot istek kutusu: `mugla-pilot-bbox` = **`27.2,36.3,29.7,37.6`** (WGS84 / SRID 4326, `PILOT_REQUEST_BBOX` — resmî Muğla il sınırı veya gözlem maskesi değildir).

| Kaynak (Product ID) | Uydu | Gün | HTTP | Bayt | Kabul | Red | Duplicate | Durum | Coverage |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `VIIRS_SNPP_NRT` | Suomi-NPP | 1 | 200 | 122 | 0 | 0 | 0 | `EMPTY_VALID` | `UNKNOWN` |
| `VIIRS_NOAA20_NRT` | NOAA-20 | 1 | 200 | 122 | 0 | 0 | 0 | `EMPTY_VALID` | `UNKNOWN` |
| `VIIRS_NOAA21_NRT` | NOAA-21 | 1 | 200 | 122 | 0 | 0 | 0 | `EMPTY_VALID` | `UNKNOWN` |

- **Toplam canlı NASA FIRMS HTTP isteği:** 3 adet 1 günlük Muğla Area CSV pilot isteği + 2 adet Data Availability probu + 1 adet şema inceleme + 2 adet `mapkey_status` kota sorgusu.
- **Ölçülen transaction maliyeti (`mapkey_status`):** Limit `5.000 / 10 dk`; son 10 dakikalık pencerede 1 Data Availability (`5` transaction) + 3 Muğla Area CSV isteği = **`9 / 5.000`** transaction.
- **Bilimsel dürüstlük:** 24 Kasım 2026 sonbahar gününde Muğla pilot kutusunda 0 aktif VIIRS sıcak noktası döndü. Kutu büyütülmedi, ülke değiştirilmedi, sentetik veri gerçek diye yazılmadı; 3 yanıt geçerli boş gözlem (`EMPTY_VALID`), `coverage_status=UNKNOWN` ve **0 negatif etiket** olarak kaydedildi.
- **Çevrimdışı replay:** Saklanan 3 ham CSV yanıtının SHA-256 değerleri doğrulandı ve geri alınan transaction içinde yeniden işlendi: **0 harici istek, 0 yeni `SourceRevision`, 0 yeni `ProvenanceRecord`, 0 yeni `Observation`**. [Makine okunabilir QA](../qa/phase-2c/verification.json)

## 3. Migration, testler, kalite kapıları ve önceki verilerin korunması

- **Pre-migration yedeği:** `.local/phase-2c-pre-migration.dump` (`204.531 B`, `pg_restore --list` doğrulandı, `.gitignore` kapsamında).
- **Migration:** `0005_weather_forecast → 0006_firms_observations (head)`, `science_db.py check` → `No new upgrade operations detected.` (0 drift). Mevcut DB volume korundu (PostgreSQL `17.11`, PostGIS `3.6.4`, instance `7711700694114316326`, OID `16384`).
- **İzole backup/restore provası (`scripts.quality_recovery`):** Historical (`0002 → 0006`) **PASS**, fixture **PASS** (`18` science tablo, `8` operational tablo, `56` tetikleyici, `0` doğrulanmamış kısıt, `worker_observation_insert=true`, `app_no_raw_firms=true`, `development_fingerprint_equal=true`).
- **Testler (deterministik, gerçek MAP_KEY ve ağ gerektirmez):**
  - `pytest tests/api` (`AFET360_RUN_SCIENCE_DB_TESTS=1`, `AFET360_RUN_OPERATIONS_DB_TESTS=1`): **166 / 166 PASS** (153 önceki benzersiz test + 13 yeni Phase 2C birim/HTTP/PostGIS/worker/scheduler/API testi).
  - `ruff check`: **PASS** (`All checks passed!`).
  - `mypy apps/api`: **PASS** (`0` hata, 39 kaynak dosya).
  - `generate_science_contracts.py --check`: **PASS** (`0` drift).
  - Pinned Gitleaks `8.30.0` + yerel credential/kişisel yol taraması: **0 bulgu**.
- **Phase 2B meteorolojik verileri korundu:** `weather_ingestions=3`, `forecast_runs=3`, `weather_forecasts=1314`, `as_of_eligible=false`, etkin weather ve FIRMS schedule sayısı `0`.
- **Frontend bütünlüğü:** `apps/web/` altında **0 değişiklik** (başlangıç SHA-256 manifestiyle 100% eşleşti).

## 4. Wildfire Observation API uç noktaları

- `GET /api/v1/wildfire/observations/status` — erişim probu, `credential_configured` (boolean), pilot bbox, kaynak bazlı tazelik/durum, `coverage_status=UNKNOWN`, `negative_labels_generated=false`, `as_of_eligible=false`.
- `GET /api/v1/wildfire/observations/sources` — 6 VIIRS NRT/SP ürün kataloğu.
- `GET /api/v1/wildfire/observations` — sayfalanmış liste (`limit <= 100`, `offset <= 10.000`, `source`, `satellite`, `confidence`, UTC `start`/`end` ≤ 31 gün, `bbox`, `format=json|geojson`).
- `GET /api/v1/wildfire/observations/{observation_id}` — gözlem + maskelenmiş makbuz ve provenance detayı.

## 5. Phase 2C 48 maddelik kabul matrisi

| No | Kriter | Durum | Kanıt |
| ---: | --- | --- | --- |
| 1 | Önceki Phase 2B kabulü korunuyor | PASS | `PHASE_2B_ACCEPTANCE.md` ve `PROJECT_STATUS.md` CLOSED korundu |
| 2 | Doğru Antigravity workspace kullanılıyor | PASS | Mevcut AFET360 repo kökü |
| 3 | Private GitHub repository doğrulandı | PASS | `ErdemYy/AFET360`, `visibility=PRIVATE` |
| 4 | Başlangıç Git checkpoint doğrulandı | PASS | `f8b0999171963b8f439f40ddf5cf9786f891b935` |
| 5 | `MAP_KEY` güvenli şekilde yapılandırılmış | PASS | `credential_configured=true`, canlı `ACCESS_VERIFIED` |
| 6 | Credential loglara sızmıyor | PASS | Birim testi + Gitleaks 0 bulgu + log/QA taraması 0 |
| 7 | URL path redaction çalışıyor | PASS | `redact_firms_url`, DB `CHECK` `/[REDACTED]/`, API testi |
| 8 | Resmî FIRMS dokümantasyonu doğrulandı | PASS | Canlı Data Availability (`data_id`), `mapkey_status` (`5000/10m`), Area CSV |
| 9 | VIIRS ürün kataloğu doğru | PASS | 6 VIIRS NRT/SP ürünü (`firms_catalog.py`, canlı doğrulama) |
| 10 | Güvenli ortak HTTP istemcisi kullanılıyor | PASS | `NasaFirmsAdapter` → `ProviderHttpClient.fetch_firms` |
| 11 | TLS doğrulaması korunuyor | PASS | `CERT_REQUIRED` + `check_hostname` + TLS hata testi |
| 12 | Rate-limit politikası doğrulandı | PASS | `5000/10m`, HTTP 429 `Retry-After` + HTTP 200 kota metni testi |
| 13 | Pilot bbox doğru ve açık etiketli | PASS | `27.2,36.3,29.7,37.6`, `west,south,east,north`, `PILOT_REQUEST_BBOX` |
| 14 | CSV parser çalışıyor | PASS | BOM, CRLF, quoting, şema, fiziksel sınır ve karantina testleri |
| 15 | Header-only response doğru işleniyor | PASS | 3 canlı 122 B yanıt + birim/DB testi (`EMPTY_VALID`) |
| 16 | HTTP 200 içindeki hata mesajları doğru işleniyor | PASS | `Invalid MAP_KEY` → `CONFIGURATION_ERROR`, kota → `RATE_LIMITED` |
| 17 | Geçersiz credential reddediliyor | PASS | Format ve HTTP 200/401 testleri |
| 18 | Gözlem zamanı UTC olarak doğru saklanıyor | PASS | `0035` → `00:35Z`, `2359`/`0000`, gelecek zaman reddi |
| 19 | Confidence semantiği korunuyor | PASS | `VIIRS_375M_LNH`, `LOW` silinmez, bilinmeyen reddedilir |
| 20 | FRP semantiği korunuyor | PASS | MW (`>= 0`), toplam enerji/yanan alan iddiası yok |
| 21 | `SourceRevision` ve provenance çalışıyor | PASS | 3 canlı revizyon + 3 provenance, FK zinciri doğrulandı |
| 22 | Bilimsel gözlem persistence çalışıyor | PASS | İzole PostGIS DB testi (4 gözlem, SRID 4326); canlıda 0 aktif hotspot |
| 23 | Geçerli boş response doğru temsil ediliyor | PASS | 3 canlı `EMPTY_VALID` makbuz, hata değil |
| 24 | Aynı payload mükerrer kayıt oluşturmuyor | PASS | Çevrimdışı canlı replay (0 yeni satır) + izole DB testi |
| 25 | Farklı uydu gözlemleri korunuyor | PASS | NOAA-20 / NOAA-21 / SNPP SP ayrı korunur (DB testi) |
| 26 | `ObservationCoverage` bilinmeyen durumda doğru gösteriliyor | PASS | `coverage_status=UNKNOWN`, `science.observation_coverage=0` |
| 27 | Boş hotspot sonucundan negatif label üretilmiyor | PASS | `negative_labels_generated=false`, 0 coverage/label satırı |
| 28 | Worker entegrasyonu çalışıyor | PASS | 3 canlı `NASA_FIRMS_INGESTION` işi attempt 1 `SUCCEEDED` |
| 29 | Scheduler tanımı güvenli | PASS | `interval >= 3600`, `retain_raw=false`, varsayılan kapalı |
| 30 | Otomatik toplama varsayılan kapalı | PASS | `pilot_enabled=false`, `automatic_collection_enabled=false`, 0 schedule |
| 31 | Wildfire Observation API çalışıyor | PASS | 4 GET ucu HTTP 200 (canlı + izole DB testi) |
| 32 | Pagination ve response limitleri uygulanıyor | PASS | `limit<=100`, `offset<=10000`, `<=31` gün, bbox doğrulaması |
| 33 | Gerçek sınırlı FIRMS erişimi doğrulandı | PASS | 3 canlı VIIRS NRT HTTP 200 + `ACCESS_VERIFIED` prob |
| 34 | Gerçek ve sentetik veri ayrımı korunuyor | PASS | `origin=OBSERVED`, `synthetic=false`, sentetik işler kapalı |
| 35 | Önceki 1.314 meteorolojik değer korunuyor | PASS | `weather_ingestions=3`, `forecast_runs=3`, `weather_forecasts=1314` |
| 36 | Migration ve drift doğrulandı | PASS | `0006_firms_observations (head)`, 0 drift, restore PASS |
| 37 | Mevcut veritabanı volume'u korundu | PASS | Instance `7711700694114316326`, OID `16384` |
| 38 | Hedefli testler çalıştırıldı | PASS | 166/166 Pytest PASS (13 yeni Phase 2C testi) |
| 39 | İlgili kalite kapıları başarılı | PASS | Ruff, Mypy, contract drift, backup/restore, Gitleaks PASS |
| 40 | Secret scanning gerçekleştirildi | PASS | Pinned Gitleaks `8.30.0` + yerel sır taraması 0 bulgu |
| 41 | Graphify güncellendi ve doğrulandı | PASS | Artımlı güncelleme, 0 hash uyuşmazlığı, 0 hassas eşleşme |
| 42 | `AGENT_HANDOFF.md` güncellendi | PASS | Phase 2C `REVIEW_REQUIRED` devir teslim bilgileri yazıldı |
| 43 | Frontend tasarımı değiştirilmedi | PASS | `apps/web/` 0 değişiklik, başlangıç SHA-256 eşleşti |
| 44 | Önceki QA kanıtları korundu | PASS | `phase-2a/`, `phase-2b/`, `agent-handoff/` SHA-256 eşleşti |
| 45 | Ham bilimsel veri GitHub'a eklenmedi | PASS | Ham CSV'ler yalnız yerel DB'de; commit/push yapılmadı |
| 46 | Gerçek afet tahmini veya risk skoru üretilmedi | PASS | Yalnız termal anomali gözlemi, `research_predictions=0` |
| 47 | Phase 2C commit ve push yapılmadı | PASS | Değişiklikler inceleme için çalışma ağacında |
| 48 | Phase 2D başlatılmadı | PASS | `Phase 2D: NOT_STARTED`, AFAD/USGS katalog kodu yok |
