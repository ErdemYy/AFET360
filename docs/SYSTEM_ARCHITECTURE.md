# Sistem mimarisi

Tek iş alanı kod tabanı, ayrı FastAPI ve arka plan işçi süreçleri. Next.js sunumu ve API'yi tüketir. İşçi ve API aynı domain ve sözleşmeleri kullanır. Depolama PostgreSQL/PostGIS ve yerel artifact alanıdır. İşlem ve veri hacmi ayrı ölçekleme gerektirdiğinde servis sınırı yeniden değerlendirilir.

```mermaid
flowchart LR
  P[Provider] --> I[Ingestion worker]
  I --> R[Raw artifact storage]
  I --> Q[Quality and normalization]
  Q -->|Accepted| D[(PostgreSQL / PostGIS)]
  Q -->|Invalid| X[Quarantine]
  A[FastAPI] --> D
  A --> J[(Job table)]
  J --> W[Compute worker]
  D --> W
  R --> W
  W --> D
  W --> F[Derived artifacts]
  U[Next.js / MapLibre] --> A
  A --> F
```

## Sınırlar

- Sağlayıcı adaptörü dış payload'ı iç modele çevirir. Domain, sağlayıcı DTO'su, API ve SQL ORM'den bağımsızdır. Model eğitimi API istek iş parçacığında çalışmaz.
- Hazard plugin birinci taraf, statik kayıtlı modüldür. Her modül `hazard_type`, `capabilities`, `required_inputs`, `output_schema_version`, `validate_inputs` ve `execute` tanımlar. Girdi çözünürlüğü, zaman aralığı ve uygunluk doğrulanır. Desteklenmeyen yetenek NOT_AVAILABLE döner. Modüller ortak sözleşme ve açık servis arayüzü üzerinden konuşur.
- API `/api/v1`. Liste sorguları sınırlı bbox/zaman ve cursor kullanır. Uzun işler `202` ve job ID döner. İlk aşamada polling, tek yönlü canlı akış gerektiğinde SSE. İş durumu `PENDING/RUNNING/RETRY_WAIT/SUCCEEDED/FAILED/CANCELLED`. Lease ve heartbeat işçiyi, timeout üst sınırı işi kapsar.
- Idempotency anahtarı normalize parametreler, girdi sürümleri ve kod/model sürümünden türetilir. Aynı iş için benzersiz kayıt. DB üzerinde lease karşılaştırması, atomik yayın ve yeniden başlatma. Dış bildirimler Phase 10'da transactional outbox ve ayrı teslim anahtarıyla izlenir.
- CRS ve şema kuralları [veri sözleşmelerinde](DATA_CONTRACTS.md). Kimlik, I/O sınırları ve loglama [güvenlik modelinde](SECURITY_MODEL.md).

## Motorlar

| Motor / ilk faz | Girdi | Sorumluluk ve çıktı | Bağımlılık ve hata |
| --- | --- | --- | --- |
| Data Ingestion / 2 | Kaynak planı, AOI, zaman | İndir, checkpoint ve raw manifest oluştur | HTTPS/DB/artifact. Timeout ve 429 kontrollü tekrar, 401 yapılandırma alarmı |
| Data Quality / 2 | Raw manifest ve ürün şeması | Doğrula, normalize et, karantina veya kabul durumu | Ingestion. Bozuk schema karantina, eski veri STALE |
| Geospatial / 3 | Kabul edilmiş vektör/raster | CRS, grid, kesişim ve tile üretimi | Quality/PostGIS. Geçersiz CRS veya geometri reddi |
| Hazard Forecasting / 4 | NWP run, geçmiş durum, model | 24/48/72 saat hazard ve belirsizlik | Quality/Geospatial/registry. Eksik ufuk INSUFFICIENT_DATA |
| Risk Assessment / 4, 5+ | Tehlike, maruziyet, kırılganlık | Birleşik riskin bileşenleri, birim ve sonuç | Forecast/Exposure. Phase 4 ayrık tehlike gösterimi, tam risk için kırılganlık kapısı |
| Wildfire Simulation / 5 | Rüzgâr, DEM, yakıt, başlangıç | Yayılım ansamblı, koşullu varış | Geospatial. Yakıt veya zaman uyumsuzsa durdur |
| Flood Analysis / 6 | Debi, yağış, DEM, doyum | Nehir/şehir modelleri, yeterliyse su baskını | Quality/Geo. Taşkın geometrisi yoksa derinlik üretilmez |
| Earthquake Scenario / 7 | Hiposantr, büyüklük, site, GMPE | Sarsıntı ve model dağılımı | Geo. Geçerlilik aralığı dışı engel |
| Cascading Hazard / 9 | Tehlike çıktıları ve kanıt grafı | Koşullu senaryo zinciri | Plugin çıktıları. Döngü veya kanıtsız kenar işaretlenir |
| Exposure Analysis / 5 | Ayak izi, nüfus ve altyapı | Etkilenen tahmini nüfus ve öğe sayısı | Geo, WorldPop/OSM. Sürüm, NoData ve çift sayım denetimi |
| Notification / 10 | WatchRegion, uyarı, politika | Tercih ve tekilleştirme ile bildirim | Auth/outbox. Stale uyarı bastırılır, teslim hatası retry |
| Explainability / 4 | Tahmin, özellik ve model | Etkenler, sınırlamalar ve kaynak | Model/card. Desteklenmeyen açıklama NOT_AVAILABLE |
| Model Evaluation / 4, 12 | Split manifest, etiket, tahmin | Baseline/kalibrasyon karşılaştırması, model kartı | Registry. Leakage veya yetersiz örnek kapıyı kapatır |
| Historical Replay / 7, 11 | Olay, zaman sürümleri, artifact | As-of zaman çizelgesi | Geo/lineage. Eksikler görsel olarak işaretlenir |
| Reporting / 10, 14 | Onaylı analiz ve metadata | Sürümlü, kaynaklı rapor | API/auth. Lisans veya metadata eksikse dışa aktarım durur |

## Evrilecek depo yerleşimi

Phase 1'de `apps/web`, `apps/api`, `packages/contracts`, `infrastructure`, `tests` gereken ilk dosyalarla açılır. Python paketinde domain, adaptör ve worker girişleri bulunur. `services` ve `engines` ilk aşamada bağımsız servis dizini yerine API içindeki domain sınırlarıdır. `data`, `ml`, `simulations`, `scripts`, `packages/ui` somut ihtiyaçla eklenir. Tasarım referansı geldiğinde `Design/References`, kabul edilmiş fazlardan sonra yerelde `graphify-out` kullanılır. [Karar kayıtları](adr/README.md)

## Phase 1A çalışan kesit

Compose `afet360` projesi PostgreSQL/PostGIS'i özel bridge ve loopback portuyla çalıştırır. Host üzerinde FastAPI factory yapılandırma, lifespan içi DB engine ve sağlık yönlendirmelerini ayırır. Next.js App Router içindeki durum ekranı, aynı-origin sunucu route'u üzerinden FastAPI'ye ulaşır. Sunucu route'u PostgreSQL ve PostGIS hazır olma durumunu ve bilimsel modüllerin gerçek kullanılabilirliğini ayırır.

Python workspace kökte uv, backend paketi `apps/api` altında. TypeScript workspace pnpm ve `apps/web` altında. Sürüm lockfile'ları ve Windows başlatma/test komutları köktedir. Gelecekteki packages/contracts, motorlar, migration, worker ve tasarım klasörleri ilgili faza kadar bekler. [ADR 0006](adr/0006-local-platform-foundation.md)

## Phase 1B bilimsel persistence

`afet360_api.science` modüler monolit içinde domain, SQLAlchemy/GeoAlchemy2 kayıtları ve dar kapsamlı repository barındırır. Repository geçerli Pydantic nesnelerini alır ve aynı PostgreSQL transaction'ında flush eder. Kaynak revizyonu, grid ve model geçmişi eklemelidir. Tahmin run ve outcome ayrı tablolara yazılır. `revision_as_of` bir kaydın ihraç anında uygun sürümünü arar. API'nin mevcut teşhis hattı bağımsızdır. [Mimari karar](adr/0007-scientific-persistence.md) · [Fiziksel şema](DATABASE_SCHEMA.md) · [Paylaşılan sözleşme](API_CONTRACTS.md)

## Phase 1C operasyonel çalışma zamanı

Bağımsız worker ve scheduler PostgreSQL üzerinde `operational` iş kayıtlarını kullanır. Ayrı şemada lease, deneme geçmişi, interval zamanlaması ve sağlayıcı durumları tutulur. Operasyon tanılama uçları salt okunurdur. Fazdaki üretim şekli, yerel CLI ile açılabilen sentetik işlerden oluşur. [Operasyon mimarisi](OPERATIONAL_ARCHITECTURE.md) · [API sözleşmesi](API_CONTRACTS.md)
