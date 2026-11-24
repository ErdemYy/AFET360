# AFET360 Phase 1C teslimi

**24 Kasım 2026 · Europe/Istanbul · REVIEW_REQUIRED**

Phase 1B kullanıcı tarafından **ACCEPTED** olarak onaylandı ve **CLOSED** durumuna alındı. Yerel checkpoint `801a8a8abfa0a86d9f1ac4da2dc16cb5babc2404`. Staging denetimi, önceki takip dışı 0001 bilimsel SQL dosyasında 264 satır sonu boşluğu buldu. Yalnız bu boşluklar temizlendi. Önceki teslim ve QA dosyaları byte düzeyinde korundu. [Kabul kaydı](PHASE_1B_ACCEPTANCE.md)

Phase 1C yerel PostgreSQL iş kuyruğu, bağımsız worker ve scheduler, sentetik sağlayıcı ve salt okunur operasyon API’sini incelemeye sunar. **80 hedefli test geçti.** Gerçek süreç smoke testi crash recovery, bağlantı kaybı ve kontrollü durmayı doğruladı. Geliştirme veritabanı, API, web, worker ve scheduler çalışır durumda. Default sentetik sağlayıcı ve canlı veri erişimi kapalı. Phase 1C commit’i oluşturulmadı. [Frontend](http://127.0.0.1:3000/) · [Operasyon API’si](http://127.0.0.1:8000/api/v1/operations) · [Sayısal kanıt](../qa/phase-1c/verification.json)

## Mimari ve güvenlik

PostgreSQL mevcut runtime ile tek transaction’da iş ve deneme durumunu saklıyor. `FOR UPDATE SKIP LOCKED` kısa claim transaction’ında worker çakışmasını engelliyor. Worker’a iş başına yeni lease token veriliyor. Yenileme ve tamamlamada token, worker, durum ve süre tek satır kilidi altında doğrulanıyor. Lease kaybından sonra çalışma tekrar edebilir. Sabit anahtar ve atomik sonuç yayını yerel DB yazımını tekilleştirir. Harici yan etkiler için ayrı idempotency gerekir. Yeni bir broker eklenmedi. [ADR 0008](../adr/0008-postgresql-operational-queue.md) · [İş kuyruğu ve state machine](../JOB_QUEUE_DESIGN.md)

- Durum makinesi `PENDING → RUNNING → SUCCEEDED/FAILED/CANCELLED` akışını ve `RUNNING → RETRY_WAIT → RUNNING` tekrarını kapsar. Bekleyen işler iptal edilebilir. Çalışan işte iptal talebi ayrı saklanır. Job terminal geçişleri ve attempt geçmişi DB trigger’larında korunur.
- İş anahtarı hash’lenir. Aynı anahtar ve eşdeğer ayarlar aynı job ID’yi döndürür. Payload veya çalışma ayarları değiştiğinde açık çelişki hatası oluşur. Allowlist, schema sürümü, alan ve boyut sınırı uygulanır.
- Worker başına bir iş çalışır. Heartbeat, lease, retry, cancellation ve shutdown bağımsız FastAPI süreçleri dışında yürür. Geçici hata, rate limit ve timeout deneme bütçesi içinde jitter ile tekrar edilir. Scheduler, DB saatiyle UTC interval slotlarını kullanır ve kaçırılan slotları tek işe birleştirir. İki scheduler aynı slotu çoğaltmaz. [Worker ve scheduler](../WORKER_AND_SCHEDULER.md)
- API rolü operasyon şemasında dört güvenli görünümü okuyabilir. Worker login ayrı ve yönetim yetkisizdir. Bilimsel şemaya erişemez. Lokal CLI güvenilir sabit görev tipine yönlenir. Job payload’ı, idempotency anahtarı, fencing token, DSN, ham exception ve sonuç API projeksiyonuna girmez. Sorgular bağlı parametrelerle, UUID ile ve kısıtlı listelerle çalışır. [Güvenlik modeli](../SECURITY_MODEL.md)
- İşçi, scheduler ve API job-detail olayları ortak job/correlation kimliğini kullanır. JSON loglar UTC ve sınıflandırılmış olay alanlarını taşır. Proje komutuyla çalışan worker ve scheduler için 1 MB aktif log ve iki yedek dosya ayarlandı. [Operasyon mimarisi](../OPERATIONAL_ARCHITECTURE.md)
- Sağlayıcı sözleşmesi tip, sürüm, veri kategorileri, şemalar, sağlık, timeout/rate limit ve kaynak metadata’sını tanımlar. Altı gerçek sağlayıcı kaydı `NOT_IMPLEMENTED`. Sentetik sağlayıcı açık opt-in ile yalnız geliştirme/test ortamında çalışır. Kaynak, zaman, geçerlilik, sürüm, kalite, köken, lisans ve belirsizlik metadata’sı test sonucunda tutulur. Bu sonuç sadece operasyonel şemada `SYNTHETIC` olarak saklanır. [Provider sözleşmesi](../PROVIDER_ADAPTER_CONTRACT.md)

## Yerel veritabanı ve HTTP

Docker Engine 29.9.3, WSL 2 ve Windows build 26300 doğrulandı. Python 3.12.16, Node 24.22.3, pnpm 11.25.0, uv 0.13.9 ve Graphify 0.9.118 kullanıldı. FastAPI 0.135.4, Next.js 16.4.6, Pydantic 2.14.4, SQLAlchemy 2.0.58, Alembic 1.18.4 ve psycopg 3.3.9 mevcut ortamdaki sürümler.

Migration öncesi Git dışında 113.431 baytlık PostgreSQL custom-format yedeği alındı. `pg_restore --list`, arşiv kataloğunda Alembic ve bilimsel tabloları doğruladı. Tam yedekten geri yükleme provası yapılmadı. Aynı PostgreSQL volume’u `afet360_postgres_data` ve önceki DB kimliği korundu. PostgreSQL **17.11**, PostGIS **3.6.4**.

Head `0002_scientific_integrity → 0003_operational_foundation` yükseltmesi ve Alembic drift komutu geçti. Bilimsel 18 tablo ve bir görünüm kaldı, bilimsel tablolar boş. Operasyon şemasında beş tablo ve dört güvenli görünüm var. İzole DB’de yeni revizyon geri/ileri ve yapay drift tespiti geçti. Geliştirme DB’sine downgrade uygulanmadı. Son kontrolde **0 test DB’si**, geliştirme DB’sinde **0 iş** ve **0 zamanlama** vardı. [Şema](../DATABASE_SCHEMA.md)

| Canlı veya test edilen uç | Sonuç |
| --- | --- |
| Web `/`, web `/api/platform` | 200, mevcut arayüz ve proxy |
| API `/health/live`, `/health/ready`, `/api/v1/system/info`, `/api/v1/system/capabilities`, `/docs` | 200, eski davranış ve canlı veri `DISABLED` |
| `GET /api/v1/operations` | 200, worker/scheduler `AVAILABLE`, boş geliştirme kuyruğu |
| `GET /api/v1/operations/processes`, `/jobs`, `/providers` | 200, heartbeat, iş listesi ve provider kayıtları |
| `GET /api/v1/operations/jobs/{job_id}` | İzole DB testinde 200 ve 404, güvenli deneme alanları |
| Liste limit hatası, DB kesintisi, public yazma | İzole testte 422, maskeli 503 ve 405 |
| OpenAPI | Beş operasyon rotası belgelendi |

Frontend’e yeni panel eklenmedi. Operasyon tanılaması mevcut Swagger ve API’den doğrulanabiliyor. API readiness, PostgreSQL/PostGIS erişimini ölçüyor. Ayrı operasyon özeti worker ve scheduler heartbeat’ini gösteriyor. [API sözleşmesi](../API_CONTRACTS.md) · [Swagger](http://127.0.0.1:8000/docs)

## Test ve runtime sonuçları

| Test grubu | Geçen |
| --- | ---: |
| Operasyon sözleşmesi, retry, registry, log ve maskelenmiş API hatası | 11 |
| İzole PostgreSQL operasyon, concurrency, migration ve API | 8 |
| Bilimsel Pydantic sözleşmeleri | 35 |
| İzole PostgreSQL/PostGIS bilimsel regresyon | 12 |
| Mevcut FastAPI regresyon | 14 |
| Toplam | **80** |

Son koşu **80 passed, 1 warning in 11.27s**, çıkış kodu 0. Uyarı mevcut Starlette TestClient/httpx deprecation uyarısı. Ruff, mypy, üretilen bilimsel sözleşme drift denetimi ve `git diff --check` başarılı. Paket yükseltmesi yapılmadı.

Dört gerçek Python süreçli izole runtime smoke, RUNNING ve başarıyı, geçici hata sonrası iki denemeyi, kalıcı hata, timeout, rate limit ve çalışırken iptali gördü. Aktif worker zorla kapatıldı. Yeni worker eski heartbeat’i stale gördü ve lease dolunca işi tamamladı. İzole DB’nin worker bağlantısı geçici olarak kesildi. Worker sınırlı backoff üzerinden tekrar erişti. İki scheduler iki ardışık interval için birer görev oluşturdu. Kontrollü kapanışta uzun iş `INTERRUPTED` denemesi ve `RETRY_WAIT` state’iyle kapandı. Geliştirme worker ve scheduler’ı ayrıca proje scriptiyle durdurulup yeniden başlatıldı. Operasyon API’si `STOPPED` ve ardından `AVAILABLE` gösterdi.

| 100 sentetik iş ve tek worker | Ölçüm |
| --- | ---: |
| Enqueue | 220,26 iş/sn |
| Claim | 57,79 iş/sn |
| Claim ve tamamlanma | 58,13 iş/sn |
| Ortalama kuyruk gecikmesi | 1.830,39 ms |
| P95 kuyruk gecikmesi | 2.385,87 ms |
| Tekrar gönderim / mükerrer yürütüm | 10 / 0 |
| Worker CPU / tek çekirdek payı | 1,047 sn / %37,01 |
| Worker peak working set | 61,07 MiB |
| PostgreSQL örnek claim sorgusu | 0,052 ms |

Gecikme, enqueued işin oluşturulma anından ilk claim’e kadar ve worker başlatılmadan önceki kuyruk yüklemesi dahil ölçüldü. CPU ve RAM gerçek Windows worker sürecinden yerel örneklem. Üretim kapasitesi için ayrı yük ve uzun süre çalıştırma doğrulaması gerekir. [Ham ölçüm ve smoke özeti](../qa/phase-1c/verification.json)

## Dosya güvenliği ve Graphify

Graphify 0.9.118 yerel incremental çalışma 109 kaynağın 35’ini yeniden çıkardı. Kurulu SQL parser bulunmadığı için yeni DDL ilişkileri yerel statik çıkarımla eklendi. Son kapsam **109 kaynak, 705 düğüm, 1.754 ilişki**. 1.606 doğrudan çıkarılmış, 148 çıkarımsal. Manifest SHA-256 özetleri kaynaklarla, kaynak listesi izin listesiyle eşleşti. Sır dizinleri, QA, geçici DB ve benchmark çıktıları kapsam dışında. Graphify raporu Phase 1B checkpoint’i ve bekleyen Phase 1C çalışma ağacını kapsar. [Graphify iş akışı](../GRAPHIFY_WORKFLOW.md)

| Grup | Değiştirilen veya eklenen dosyalar |
| --- | --- |
| Mevcut çalışma zamanı | `apps/api/afet360_api/main.py`, `logging_setup.py`, `scripts/afet360.ps1` |
| Yeni runtime modülü | `apps/api/afet360_api/operational/` altında `__init__.py`, `__main__.py`, `contracts.py`, `models.py`, `providers.py`, `queue.py`, `routes.py`, `runtime.py` |
| Alembic | `infrastructure/alembic/env.py`, `versions/0003_operational.sql`, `versions/0003_operational_foundation.py` |
| Araç ve testler | `scripts/provision_operations.py`, `scripts/operations_test_db.py`, `scripts/operations_smoke.py`, `tests/api/test_operations.py`, `tests/api/test_operations_db.py` |
| Güncellenen belgeler | Kök `README.md` ve `.graphifyignore`. `docs/` altında `API_CONTRACTS.md`, `DATABASE_SCHEMA.md`, `GRAPHIFY_WORKFLOW.md`, `PROJECT_STATUS.md`, `RISK_REGISTER.md`, `ROADMAP.md`, `SECURITY_MODEL.md`, `SYSTEM_ARCHITECTURE.md`, `TEST_STRATEGY.md`, `adr/README.md` |
| Eklenen belgeler | `docs/` altında `OPERATIONAL_ARCHITECTURE.md`, `JOB_QUEUE_DESIGN.md`, `WORKER_AND_SCHEDULER.md`, `PROVIDER_ADAPTER_CONTRACT.md`, `OPERATIONAL_RUNBOOK.md`, `adr/0008-postgresql-operational-queue.md`, bu rapor |
| Eklenen QA | `docs/qa/phase-1c/verification.json`, `docs/qa/phase-1c/file-integrity-manifest.json` |

Kabul checkpoint’i sonrasında mevcut 16 dosya değişti, 24 dosya eklendi. Git index boş, HEAD Phase 1B checkpoint’inde. Önceki QA, frontend kaynakları, Docker Compose, bilimsel modeller/sözleşmeler ve Phase 1B testleri korundu. Yerel sır, yedek, log, benchmark çıktısı ve graf Git dışında kaldı. [Dosya manifesti](../qa/phase-1c/file-integrity-manifest.json)

## Açık riskler, kontroller ve sonraki kapı

- Docker’ın önceki 255 çıkışının kesin nedeni açık. Favicon 404 düşük öncelikli teknik borç. Worker/scheduler testleri mevcut asenkron handler ile yürütüldü. Bloklayan kod ve harici yan etkinin zorla durmasını güvenceleyen süreç izolasyonu, gelecekte benzer handler devreye alınırsa gerekir. Operasyonel retention otomatik uygulanmıyor. [Risk kaydı](../RISK_REGISTER.md)
- FIRMS anahtarı, AFAD TLS, Muğla sınır lisansı, üretim grid’i, tarihsel NWP ve yayın kanıtı, VIIRS kapsama maskesi, gerçek eğitim, kalibrasyon ve bilimsel performans açık. Gerçek afet verisi, uyarı, bilimsel dataset veya tahmin üretilmedi. Bu rapordaki teknik testler afet tahmini performansı ölçmez. [Bilimsel sınırlar](../SCIENTIFIC_BOUNDARIES.md)
- Tam frontend build/Vitest/Playwright paketi, uzak CI, üretim yükü ve bağımsız yedekten geri yükleme bu fazda koşulmadı. Phase 1D, bu fazın izole test komutlarını ve migration/contract kapılarını CI matrisine alabilir. Phase 1D veya Phase 2 başlangıcı yapılmadı.

### Kullanıcı incelemesi

1. [Frontend’i açın](http://127.0.0.1:3000/) ve mevcut sistem sağlık ekranında **Yenile** düğmesini ve API `v1` durumunu gözden geçirin.
2. [Operasyon özetinde](http://127.0.0.1:8000/api/v1/operations) worker ve scheduler için `AVAILABLE` durumunu ve boş yerel iş kuyruğunu kontrol edin. [Sağlayıcı listesi](http://127.0.0.1:8000/api/v1/operations/providers) altı gerçek sağlayıcıyı `NOT_IMPLEMENTED`, sentetik sağlayıcıyı `DISABLED` göstermeli.
3. Yerel kanıtı tekrarlamak için `.\scripts\afet360.ps1 operations-smoke` çalıştırılabilir. Test kendi geçici DB’sini kullanır. Genel başlatma `.\scripts\afet360.ps1 dev`, durum `.\scripts\afet360.ps1 status`. İlk migration ve yerel kullanıcı kurulumu adımları kılavuzdadır. [Çalıştırma kılavuzu](../OPERATIONAL_RUNBOOK.md)
4. Phase 1C uygulamasını ve matrisi inceleyin. Kullanıcı kabulü bekleniyor.

## Kabul matrisi

| # | Kriter | Durum | Denetim |
| ---: | --- | --- | --- |
| 1 | Phase 1B kabul kaydı | PASS | ACCEPTED ve CLOSED kaydedildi |
| 2 | Phase 1B checkpoint | PASS | `801a8a8` yerel commit |
| 3 | Önceki özellikler | PASS | 61 geçmiş regresyon, canlı eski uçlar ve dosya kıyası |
| 4 | DB volume korunması | PASS | Aynı named volume ve DB kimliği |
| 5 | Yeni migration | PASS | Canlı 0003 head ve izole geri/ileri |
| 6 | Şema drift | PASS | Alembic check ve yapay drift tespiti |
| 7 | Kalıcı iş kuyruğu | PASS | Gerçek DB işi ve sonuç/geçmiş |
| 8 | State geçişleri | PASS | Entegrasyon senaryoları ve geçersiz geçiş reddi |
| 9 | Bağımsız worker | PASS | Ayrı gerçek süreç |
| 10 | Scheduler | PASS | Ayrı gerçek süreç ve iki slot |
| 11 | Eşzamanlı claim | PASS | İki worker bağlantısı, tek claim |
| 12 | Idempotency | PASS | 20 paralel enqueue tek ID, farklı istek çelişkisi |
| 13 | Retry ve backoff | PASS | Unit sınır, transient ve rate-limit smoke |
| 14 | Kalıcı hata | PASS | Tek deneme ve FAILED |
| 15 | Lease expiration | PASS | Entegrasyon ve gerçek süre dolumu |
| 16 | Crash recovery | PASS | Zorla kapatma ve ikinci worker ile başarı |
| 17 | Stale worker fencing | PASS | Önceki token sonucu reddedildi |
| 18 | Heartbeat | PASS | Süreç canlı, stale ve durdu durumları |
| 19 | İptal | PASS | Bekleyen ve çalışan iş doğrulandı |
| 20 | Graceful shutdown | PASS | INTERRUPTED geçmişi ve proje stop/start |
| 21 | Provider Registry | PASS | Altı dış kayıt ve ayrı sentetik statü |
| 22 | Adapter sözleşmesi | PASS | Pydantic, sahte credential reddi, metadata |
| 23 | Operasyon API | PASS | Canlı özet/liste ve izole detay, OpenAPI |
| 24 | Hassas projeksiyon | PASS | Rol reddi, API alan sınırı ve maskeli 503 |
| 25 | Yapılandırılmış log | PASS | UTC, job/correlation ID ve redaction |
| 26 | Sentetik ayrımı | PASS | Opt-in, SYNTHETIC ve canlı DISABLED |
| 27 | Bilimsel bütünlük | PASS | 47 bilimsel regresyon, 18 tablo ve 1 görünüm |
| 28 | Gerçek provider kapsamı | PASS | Canlı bağlantı ve planlı gerçek iş bulunmuyor |
| 29 | Hedefli testler | PASS | 80 başarılı, 0 başarısız, 0 atlanan |
| 30 | Runtime smoke | PASS | Dört gerçek süreç, kurtarma ve kapanış |
| 31 | Performans | PASS | 100 işlik gerçek izole ölçüm |
| 32 | Graphify | PASS | 109 kaynak hash ve graf kapsamı |
| 33 | Dokümantasyon | PASS | ADR, şema/API, süreç kılavuzu ve rapor |
| 34 | Git whitespace | PASS | `git diff --check` ve yeni dosya kontrolü |
| 35 | Phase 1D sınırı | PASS | CI veya sonraki faz uygulaması başlamadı |
