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
