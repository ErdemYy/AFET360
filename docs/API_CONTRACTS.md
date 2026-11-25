# Bilimsel Python ve TypeScript sözleşmeleri

Pydantic modelleri alan adları, nullability, enum ve doğrulama için tek kaynak. `scripts/generate_science_contracts.py`, JSON Schema 2020-12 ve TypeScript tanımını `packages/contracts` altında deterministik üretir. JSON'da `x-contracts` dış tipler için `$defs` kayıtlarına referans verir. TypeScript UUID ve offsetli tarihleri string, ufukları `24 | 48 | 72`, GeoJSON konumlarını iki elemanlı readonly tuple, sayısal sonucu nullable taşır. Varsayılanlı alanlar girdi sözleşmesinde opsiyoneldir. İş kuralları, tarih/UUID biçimi, aralık ve geometri doğrulaması Python ve uygun noktalarda PostgreSQL'dedir.

```powershell
./.venv/Scripts/python.exe scripts/generate_science_contracts.py
./.venv/Scripts/python.exe scripts/generate_science_contracts.py --check
./.tools/node/node-v24.22.3-win-x64/node.exe apps/web/node_modules/typescript/bin/tsc --noEmit --strict tests/contracts/scientific.type-test.ts
```

Enum oluşturma işlemi manuel kopyalama gerektirmez. Drift denetimi üretilen dosyaların byte içeriğini karşılaştırır. TS fixture pozitif örneği ve geçersiz ufuk, koordinat sayısı ile etiketin derleyici tarafından reddini doğrular. Semantik kırılma API/contract sürümü ve gerektiğinde migration gerektirir.

Bilimsel modeller servis içi kullanım içindir. Phase 1A HTTP sağlık, readiness, system info ve capabilities sözleşmeleri yürürlüktedir. Bilimsel veri için yeni HTTP endpoint, genel CRUD veya arayüz kabiliyeti eklenmedi. `OfficialAlert`, `ResearchAdvisory` ve `SimulationRun` ayrı sabit kanıt türlerine sahiptir. [Fiziksel şema](DATABASE_SCHEMA.md) · [Bilimsel sözleşmeler](DATA_CONTRACTS.md)


## Phase 1C operasyon tanılama API’si

Bütün uçlar `GET /api/v1/operations` öneki altındadır. Mevcut sağlık ve yetenek durumları korunur.

| Yol | Yanıt |
| --- | --- |
| Önek kökü | İş durum dağılımı, son iş zamanı, worker ve scheduler sağlık özeti |
| `/processes` | Worker ve scheduler heartbeat, başlama/durma ve sağlık |
| `/jobs` | Durum filtresi ve sayfalanmış iş özeti |
| `/jobs/{job_id}` | UUID ile iş ve deneme özeti. Bilinmeyen ID için 404 |
| `/providers` | Yerel sağlayıcı kayıt ve sağlık durumları |

Listelerde varsayılan limit 20, üst sınır 100 ve offset üst sınırı 10.000. Sağlayıcı kataloğu en çok 100 kayıt döndürür. Hatalı sorgu 422, operasyon DB erişim sorunu maskelenmiş 503 döndürür. Payload, saklanan sonuç, idempotency anahtarı, fencing token ve hata özeti HTTP projeksiyonlarına dahil edilmez. Operasyonel yazma yetkisi yerel CLI ile sınırlıdır. [Güvenlik](SECURITY_MODEL.md)

## Phase 2A provider readiness

GET /api/v1/operations/providers/readiness ve GET /api/v1/operations/providers/readiness/{source_id} salt okunur. Sonuçlar belge ve lisans durumu, adapter, credential gereksinimi ve varsa boolean, erişim durumu, son deneme/son başarı UTC zamanı ve güvenli prob özetini taşır. Listede 19 planlı kaynak açıklaması bulunur. Bilinmeyen kimlik 404. Operasyon DB erişim hatası maskeli 503. Phase 1C provider listesi, health/capabilities ve canlı veri DISABLED semantiği korunur. [Readiness](PROVIDER_READINESS.md)

## Salt okunur meteoroloji

| Uç nokta | Kapsam |
| --- | --- |
| `GET /api/v1/weather/status` | Erişim probu ile son edinimi ayrı gösterir. Üç nokta için tazelik, 24/48/72 saatlik kapsam ve as-of metadata'sı döner. |
| `GET /api/v1/weather/locations` | WGS84 deneme noktaları. |
| `GET /api/v1/weather/variables` | İzinli birincil değişkenler ve belgelenmiş ikincil katalog. |
| `GET /api/v1/weather/forecasts/latest?location=mugla-central` | Son kabul edilen snapshot, edinim ve 24/48/72 saat kapsamı. |
| `GET /api/v1/weather/forecasts?location=mugla-central` | Snapshot kimliğine göre tekilleştirilmiş 30 gün geçmiş, isteğe bağlı UTC `before`, `limit` ve `offset`. |
| `GET /api/v1/weather/forecasts/{run_id}/hourly?location=mugla-central` | Saklanan saatlik değerler. İsteğe bağlı birincil `variable`, eşli `start` ve `end` ISO 8601 zamanları. En çok 73 saatlik yarı açık aralık. |

Sayfa üst sınırı 100 ve offset üst sınırı 10.000. `next_offset` varsa sonraki sayfayı gösterir. Geçersiz giriş 422, bulunmayan snapshot 404, DB erişim hatası 503. İstekler yalnız yerel doğrulanmış `FORECAST` snapshot'larını okur. Yanıt şemaları OpenAPI'de Weather grubundadır. [Veri modeli](METEOROLOGICAL_DATA_MODEL.md)

## Salt okunur orman yangını uydu gözlemleri (Phase 2C)

| Uç nokta | Kapsam |
| --- | --- |
| `GET /api/v1/wildfire/observations/status` | Erişim probu, boolean `credential_configured`, pilot bbox, kaynak bazlı tazelik ve `coverage_status=UNKNOWN` döner. |
| `GET /api/v1/wildfire/observations/sources` | Altı VIIRS 375 m NRT ve Standard ürün kataloğu. |
| `GET /api/v1/wildfire/observations` | Sayfalanmış (`limit<=100`, `offset<=10000`) gözlem listesi; `source`, `satellite`, `confidence`, UTC `start`/`end` (≤ 31 gün), `bbox` (`west,south,east,north`) ve `format=json\|geojson` destekler. |
| `GET /api/v1/wildfire/observations/{observation_id}` | Tek gözlem detayı, provenance ve `/[REDACTED]/` maskelenmiş makbuz. |

Gözlemler doğrulama düzeyi ve sınırlarıyla birlikte `quality` metadata'sını taşır. Tümü reddedilen bir edinimin kaynak durumu `INVALID_ROWS` olur. API, makbuzlarda maskeli URL ile metadata sunar. [Gözlem modeli](WILDFIRE_OBSERVATION_MODEL.md)

## Deprem ve tarihsel veri

- `/api/v1/earthquakes/status`, `/sources`, `/events`, `/events/{event_id}` ve `/events/{event_id}/revisions`. Olay listesinde zaman, bbox, sağlayıcı, büyüklük ve tür, olay durumu ve sayfalama.
- `/api/v1/data/quality`, `/acquisitions`, `/manifests`, `/manifests/{manifest_id}` ve `/readiness`. Kayıt ve manifest sayfalarında `limit<=100`, `offset<=10000`. Ham gövde ve kimlik bilgileri saklı kalır.
- FIRMS listesinde `acquisition_mode=LIVE|HISTORICAL`. Tarihsel girişler canlı tazelik kartını güncellemez. [Tarihsel edinim](HISTORICAL_DATA_ACQUISITION.md)

## Mekânsal katalog

`/api/v1/geospatial` AOI, grid, lookup, hücre özeti ve GeoJSON katmanlarını salt okunur sunar. UTC zaman, WGS84 lon/lat, lisans eşleşmesi ve kaynak sınırları API sözleşmesinde tanımlanır. [Uç noktalar](GEOSPATIAL_API.md)
