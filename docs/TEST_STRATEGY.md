# Test stratejisi

| Katman | Araç ve kontrol | Kapı |
| --- | --- | --- |
| Birim | Pytest, Vitest. Zaman, idempotency, kalite durumları ve arayüz biçimleme | Dokunulan modül |
| Sözleşme | OpenAPI/JSON Schema, Python→TS tip üretimi ve uyumsuzluk diff. Örnek payload ile API contract tests | Her şema veya sürüm değişikliği |
| Entegrasyon | PostGIS migration/rollback, worker lease, aynı girdiyle tekrar, eşzamanlı kayıt. Stub sağlayıcı ile 429, 401, timeout, bozulan veri | DB, worker, adaptör değişikliği |
| CBS | Bilinen eşleşme, CRS/eksen sırası, alan/mesafe, grid NoData ve antimeridyen. Sınırlı geometri, raster ve tile | Mekânsal işlem |
| Veri kalitesi | Kaynak şeması, metadata, eksik/güncel/revizyon, birimler, köken ve karantina | Veri yayını |
| Uçtan uca | Playwright, klavye ve dil, loading/empty/error/stale, kaynak açıklaması ve harita yedeği | Kullanıcı akışı |
| Güvenlik | Kimlik, rol/nesne, SSRF koruması, içerik ve kaynak sınırları, audit, bağımlılık ve secret scan | Phase 13 ve riskli değişiklik |
| Bilimsel | Zaman/mekân ayrımı, availability doğrulama, baseline, calibration, belirsizlik, veri yeterliliği | Phase 4 ve Phase 12, [ayrı bilimsel kapı](research/ACCEPTANCE_METRICS.md) |

Fixture ve sentetik veri açıkça etiketlenir. Canlı provider smoke testleri küçük ve elle tetiklenen kontrol olarak ayrı raporlanır. CI default testinde dış hesap gerekmez. PASS yalnız koşmuş kontrol içindir. NOT_RUN, SKIPPED ve FAIL gerekçesi kaydedilir. Pilot bölge sınırı, bilimsel legend ve erişilebilirlik için manuel gözden geçirme kaydı alınır. Phase 0 doğrulaması belge bağlantıları, kapsam, yapı ve sır yer tutucularıyla sınırlıdır.


## Phase 1C hedefli kontroller

Operasyonel sözleşmeler, rol geçişleri, migration/drift, çift worker ve scheduler yarışları ile salt okunur API hedefli testlerle ölçülür. Opt-in PostgreSQL entegrasyonu benzersiz bir test DB kullanır. Gerçek proses smoke testi worker crash, heartbeat, scheduler tekrarı ve kontrollü stop kanıtı toplar. Benchmark tek işçi ve 100 sentetik iş üzerinden yerel ölçüm sağlar. [Çalıştırma](OPERATIONAL_RUNBOOK.md)

## Phase 1D ortak kalite kapısı

Quick değişiklik doğrulaması, Integration izole DB ve subprocess dayanıklılığı, Security bağımlılık ve sır denetimi, Full tek kapsamlı regresyon için kullanılır. Benzersiz vaka sayısı JUnit XML’den hesaplanır. Pilot ve Final tekrarları ayrı yazılır. [Kalite kapıları](QUALITY_GATES.md)
