# AFET360 Phase 1B nihai teknik doğrulama

**24 Kasım 2026 · Europe/Istanbul · Durum `REVIEW_REQUIRED`**

Phase 1B teknik kabul için önerilir. Yerel geliştirme ortamı çalışır durumda bırakıldı. Yedi istenen HTTP ucu 200 döndürdü, migration head ve şema denetimi geçti, üretilen sözleşmeler kaynakla eşleşti ve 47 hedefli bilimsel yazılım testi geçti. Kullanıcı kabulü bekleniyor. Phase 1C ve 1D aşağıda kapsam önerisi olarak yer alıyor. [Frontend](http://127.0.0.1:3000/) · [Doğrulama kanıtları](../qa/phase-1b-final-verification/verification.json)

## 1. Docker, PostgreSQL ve kalıcı veri

- Docker Desktop yerel Linux bağlamı erişilebilirdi. Engine 29.9.3, `linux/amd64`. `docker compose config --quiet` çıkış kodu 0. Compose tek `db` servisi, digest ile sabitlenmiş PostGIS imajı, named volume, loopback portu ve `pg_isready` sağlık kontrolü tanımlıyor. Compose yeniden başlatma politikası `no`.
- Başlangıçta `afet360-db-1` **Exited (255)**, `OOMKilled=false`, `State.Error` boştu. Docker bitiş zamanı 24 Kasım 18:00:01 TRT. Önceki çalışma logu önceki düzenli kapanışları ve son hazır kaydını gösterdi. Bu çıkış için düzenli kapanış kaydı görülmedi. Çıkışı çevreleyen 10 dakikalık filtrelenmiş Docker olay sorgusu boş döndü. **Kesintinin kesin nedeni belirlenemedi.**
- Başlatmadan önce 3000, 8000 ve 55432 için çakışan dinleyici gözlenmedi. `dev` ve `status` komutlarının yalnız ilgili Compose projesine ve proje tarafından sahipliği doğrulanan yerel süreçlere yöneldiği kaynak koddan kontrol edildi. `dev` hazır olma denetimleriyle tamamlandı, `status` DB'yi **running / healthy**, API ve web'i **running** gösterdi. Üç port 127.0.0.1 üzerinde dinliyor.
- Aynı konteyner kimliği ve aynı `afet360_postgres_data` named volume doğrulandı. Volume `local` sürücüsünde ve `afet360` Compose projesine ait. PostgreSQL mevcut veri dizinini bulup ilk kurulumu atladı, önceki kapanışın düzensiz olduğunu bildirdi, otomatik WAL kurtarmasını tamamladı ve bağlantı kabul etti.
- Başlatma sonrasında, hedefli testlerden hemen önce ve sonra yapılan salt okunur karşılaştırmada PostgreSQL cluster kimliği, geliştirme DB OID'si, public tablo kümesi, satır sayıları, migration kaydı ve yetki sonuçları aynıydı. `public.spatial_ref_sys` 8.500 satırdı. Kesinti öncesinden bu oturumda alınmış bağımsız bir DB kimliği veya satır ölçümü bulunmadığı için o aralıkta bayt düzeyinde karşılaştırma yapılmadı. Kullanılan kanıtlar mevcut volume, PostgreSQL kurtarma kaydı ve kurtarma sonrası katalog ölçümleridir.

## 2. Canlı HTTP ve tarayıcı

| Uç | HTTP | Gözlenen sonuç |
| --- | ---: | --- |
| Web `/` | 200 | Platform Foundation ana ekranı |
| API `/health/live` | 200 | `AVAILABLE` |
| API `/health/ready` | 200 | Genel durum, PostgreSQL ve PostGIS `AVAILABLE` |
| API `/api/v1/system/info` | 200 | AFET360 `0.1.0`, API `v1`, `development` |
| API `/api/v1/system/capabilities` | 200 | Sistem tanılama `AVAILABLE`, beş afet modülü `NOT_IMPLEMENTED`, canlı kaynaklar `DISABLED` |
| Web `/api/platform` | 200 | Backend `AVAILABLE`. Aynı sistem sürümü, readiness ve yetenek listesi |
| API `/docs` | 200 | Swagger UI HTML'i, `/openapi.json` referansı |
| API `/openapi.json` | 200 | Ek kontrol. OpenAPI biçimi `3.1.0`, uygulama sürümü `0.1.0`, dört tanılama ucu |

API paket, web paket, sistem bilgisi ve OpenAPI uygulama sürümleri `0.1.0`. Ekrandaki API sürümü `v1` ve rota önekiyle uyumlu. Ekranda tanılama ile yetenek durumları görüntülendi. Afet kaydı, uyarı veya tahmin verisi sunulmadığı canlı ekran ve HTTP yanıtlarında doğrulandı.

Playwright, yerel Microsoft Edge 158.0.4370.33 ile ana ekranı açtı. **Yenile** gerçekten yeni `GET /api/platform` isteği gönderdi ve HTTP 200 döndü. **Son kontrol** değeri 18:47:18'den 18:47:19'a ilerledi. DOM'daki zaman yeni API yanıtıyla eşleşti ve düğme tekrar etkinleşti. Geliştirme modunda ilk isteklerden biri React Strict Mode yeniden bağlaması sırasında iptal edildi. İlk tarayıcı denemesinde genel konsol hatası denetimi başarısız oldu. Tanılama tekrarı bunu tarayıcının otomatik `/favicon.ico` isteğindeki HTTP 404 olarak saptadı. Ekran ve yenileme kontrolleri geçti, başka tarayıcı hatası gözlenmedi. [Yenileme sonrası gerçek Edge ekran görüntüsü](../qa/phase-1b-final-verification/foundation.png)

## 3. Migration, katalog ve sözleşmeler

| Kontrol | Çıkış kodu | Gözlenen sonuç |
| --- | ---: | --- |
| `python -B scripts/science_db.py status` | 0 | DB head `0002_scientific_integrity`, parent `0001_scientific_foundation` |
| `python -B scripts/science_db.py check` | 0 | `No new upgrade operations detected.` |
| `python -B scripts/generate_science_contracts.py --check` | 0 | Pydantic'ten üretilen JSON Schema ve TypeScript çıktıları mevcut dosyalarla bayt düzeyinde eşleşti |

Komutlar projenin `.venv` Python'u ile çalıştırıldı. PostgreSQL **17.11**, `public` şemasında etkin PostGIS uzantısı **3.6.4**. PostGIS örnek sorgusu oluşturulan noktanın SRID değerini 4326 döndürdü. `science` şemasında **18 tablo, 1 görünüm**, 48 etkin kullanıcı tetikleyicisi ve 0 doğrulanmamış katalog kısıtı görüldü. Geliştirme ortamındaki 18 bilimsel tablo boştu. Bu nedenle satır düzeyinde gerçek bilimsel veri doğrulaması için kayıt bulunmuyordu. Mevcut public referans tablosunun satır sayısı korundu.

Uygulama rolü DB'ye bağlanabiliyor ve `science` şemasını kullanabiliyor. 18 bilimsel tablonun tümünde `SELECT` ve `INSERT`, lineage görünümünde yalnız `SELECT` yetkisi var. Rolde yönetim bayrakları, DB/şema oluşturma ve bilimsel nesnelerde mutasyon yetkileri `UPDATE`, `DELETE` ve `TRUNCATE` bulunmadığı doğrulandı. Alembic drift sonucu desteklenen metadata karşılaştırmasını kapsar. Yetkiler ve korumalar ayrıca canlı katalog ve izole negatif testlerle doğrulandı.

## 4. Hedefli bilimsel yazılım testleri

| Paket | Geçen | Başarısız | Atlanan |
| --- | ---: | ---: | ---: |
| `tests/api/test_science_contracts.py` | 35 | 0 | 0 |
| `tests/api/test_science_db.py` | 12 | 0 | 0 |
| Toplam | **47** | **0** | **0** |

Pytest sonucu **`47 passed in 2.85s`**, çıkış kodu 0. Opt-in değişkeni yalnız test işlemi için ayarlandı ve `finally` bloğunda kaldırıldı. Çalıştırmadan önce fixture ve iki Alembic revizyonu incelendi. Fixture `template0` ile UUID son ekli bağımsız bir test DB'si oluşturuyor. Migration, fixture ve uygulama işlemleri bu DB'yi kullanıyor. Her iki downgrade, config işaretinin gerçek bağlantı DB adıyla eşleşmesini ve test ön ekini şart koşuyor. Geliştirme DB bağlantısı fixture'da yalnız oluşturma ve kaldırma komutlarını sunucuya iletmek için kullanılıyor. Hedefli koşu öncesinde ve sonrasında 0 izole test DB'si görüldü.

| Kural | Geçen hedefli kanıt |
| --- | --- |
| Kesim sonrası yayın veya erişim, gelecekteki revizyon ve ingestion-only | İki zaman damgası ve kanıt türü sözleşmesi, as-of sorgusu, tahmin ekleme ve doğrudan DB reddi |
| Bilinmeyen uydu kapsamı | Kanıtsız negatif etiketin Python ve PostgreSQL tarafından reddedilmesi |
| Coğrafya | Yanlış SRID reddi, 5 km ve 10 km grid/hücre kimliği ayrımı ve grid uyumu |
| Eğitim ve tahmin girdileri | Dataset/model ve tahmin revizyon lineage'ı, geç gelen eğitim girdisinin reddi |
| Tahmin kaydı, outcome ve correction | Orijinal kaydın değişiklikten korunması, ayrı outcome/düzeltme bağları ve orijinal hash'in korunması |
| Yetki ve migration | Runtime DDL/UPDATE/DELETE/TRUNCATE reddi, owner kazara TRUNCATE koruması, izole DB'de head → base → head ve yapay drift tespiti |

Geliştirme DB'sinde downgrade uygulamasına gerek kalmadı. Kaynak, migration, test ve üretilen sözleşme dosyalarında düzeltme yapılmadı. Bu teslimde tam Phase 1A test paketi, test/build/lint/typecheck matrisi, tarayıcı kesinti senaryoları, uzak CI ve bağımsız yedekten geri yükleme provası çalıştırılmadı. Tarayıcı kontrolü bu oturumdaki canlı ana ekran ve yenilemeyle sınırlıydı.

## 5. Git, dosya bütünlüğü ve Graphify

- Başlangıç HEAD `f7fbb9df61b768d861474423643beff21d867e5b`. 115 takipli yol içinde 14 çalışma ağacı değişikliği ve 32 takip dışı dosya bulunuyordu. Finalde HEAD ve index aynı, 14 önceki değişiklik aynı, takip dışı dosya toplamı 35. Ek üç yol bu rapor, JSON kanıtı ve tarayıcı PNG'si.
- Başlangıçtaki 147 dosyanın tamamı final SHA-256 karşılaştırmasında aynı kaldı. Phase 1B manifestinin 115 takipli ve 31 yeni hash'i eşleşti. Manifestin kendisi önceki manifestte kapsam dışı, oturumun başlangıç/final karşılaştırmasında ise doğrulandı. Phase 1A API/web, test, Compose ve önceki QA dosyaları korundu. `git diff --check` çıkış kodu 0. Mevcut dosyalarda Git'in LF→CRLF bildirimleri gözlendi.
- Graphify 0.9.118 kapsamı başlangıç HEAD'ini ve bekleyen çalışmayı içeriyor. İzin listesi, manifest ve grafın kaynak yolları aynı 92 dosyayı kapsıyor. 92 SHA-256 özeti eşleşti. Grafta 558 düğüm ve 1.287 ilişki var. QA ve rapor dizinleri, sırlar, ham veri ve yerel çıktılar kapsam dışı. Graphify sorgusu ve ilişki yolu ADR 0001 → sistem mimarisi → bilimsel şema bağını gösterdi. Öneri ilgili mimari, ADR ve yol haritası belgelerinden de doğrulandı. Bu doğrulama yeni bir Graphify üretimi gerektirmedi.
- Kök README mevcut Phase 1B teslimini yansıtmıyor. Phase 1B için hâlâ açık onay kapısından söz ediyor. Güncel durum kaydı `docs/PROJECT_STATUS.md` içinde **REVIEW_REQUIRED**. [Phase 1B teslimi](PHASE_1B_REPORT.md) · [Phase 1B manifesti](../qa/phase-1b/file-integrity-manifest.json) · [Graphify iş akışı](../GRAPHIFY_WORKFLOW.md)

## 6. Açık teknik ve bilimsel riskler

Teknik olarak 255 çıkışının kök nedeni açık ve Compose yeniden başlatması yerel operatör komutuna bağlı. Bu oturumdaki kurtarma başarılıydı. Edge'deki favicon 404 düşük etkili bir görsel varlık bulgusu. Belgelerdeki README durum metni geriden geliyor.

| Açık bilimsel veya veri kapısı | İlgili sonraki çalışma |
| --- | --- |
| NASA FIRMS MAP_KEY erişimi | Phase 2'de yetkili erişim, kota ve küçük pilot smoke |
| AFAD TLS doğrulaması | Phase 2'de ortak TLS tanısı ve Phase 7 öncesi hedef istemci/zincir doğrulaması |
| Muğla pilot sınırının lisansı | Phase 2–3'te yetkili kaynak ve yeniden kullanım koşulları |
| Üretim grid verileri | Phase 3'te onaylı AOI, grid orijini, kenar kesimi ve sürümler |
| Tarihsel meteorolojik tahmin arşivi | Phase 4'te değişken, sezon, koşu ve ufuk kapsaması |
| Tarihsel yayın zamanlarının kanıtlanması | Phase 2/4 kaynak kanıtı ve strict as-of değerlendirmesi |
| VIIRS gözlem kapsama maskeleri | Phase 2/4 gerçek gözlem fırsatı, bulut ve kapsama kanıtı |
| Gerçek model eğitimi | Phase 4 sürümlü veri setleri, kilitli split ve yeniden üretim |
| Olasılık kalibrasyonu | Phase 4/12 bağımsız kalibrasyon, belirsizlik ve raporlama |
| Gerçek afet tahmin performansı | Phase 4/12 tutulmuş test ve ileriye dönük araştırma doğrulaması |

Bu oturumdaki testler yazılımın metadata, zaman kesimi ve kayıt bütünlüğü davranışını ölçer. Gerçek sağlayıcı kanıtı, örnek düzeyinde veri sızıntısı, saha geçerliği veya tahmin performansı bu oturumda ölçülmedi. Resmî uyarı ve araştırma çıktısı ayrı kanallar olarak kalır. [Bilimsel sınırlar](../SCIENTIFIC_BOUNDARIES.md) · [Risk kaydı](../RISK_REGISTER.md)

## 7. Phase 1C önerisi — Operational Foundation & Background Processing

Yol haritası Phase 1'e aynı işin çakışmasında tek yayını ve Phase 2'ye gerçek kaynak kayıtları, adaptörler, ingest ve kalite akışını veriyor. ADR 0001 ve sistem mimarisi DB iş tablosu, ayrı worker ve API süreçleri, lease, heartbeat, polling ve idempotency tanımlıyor. Bu dağılımla Phase 1C arka plan çalıştırma altyapısını ve sağlayıcı arayüzlerini tamamlar. Phase 2 gerçek kaynakları aktive eder. [Yol haritası](../ROADMAP.md) · [Sistem mimarisi](../SYSTEM_ARCHITECTURE.md) · [ADR 0001](../adr/0001-platform-boundaries.md)

| Karar | PostgreSQL tabanlı kuyruk | Redis Streams tabanlı kuyruk |
| --- | --- | --- |
| Kalıcılık ve atomiklik | İş, deneme, terminal durum ve desteklenen DB çıktısı tek DB'de. Benzersiz anahtar ve transaction ile tek yayın | Consumer group, pending list, ACK ve claim sağlar. PostgreSQL bilimsel çıktı ile broker ACK arasında yeniden işleme ve uzlaştırma tasarımı gerekir |
| Eşzamanlılık | Kısa claim transaction'ı, `FOR UPDATE SKIP LOCKED`, lease ve nesil belirteci | Consumer grupları dağıtım sağlar. Süreli lease, iptal, gecikmeli retry ve job history için uygulama politikaları gerekir |
| İşletim | Mevcut Compose ve PostgreSQL. Polling gecikmesi, indeks ve bağlantı bütçesi ölçülür | Ayrı servis, kalıcılık ayarı, ağ/erişim, izleme, yedekleme ve kurtarma davranışı |

**Öneri PostgreSQL.** Mevcut PostgreSQL/PostGIS altyapısına operasyonel iş tabloları eklenmesi önerilir. Pilot trafik ve işçi sayısı için aynı DB'deki tutarlılık ve daha az işletim bağımlılığı öncelikli. `SKIP LOCKED` claim çakışmasını azaltır. Lease sahibi ve nesil belirteci, job kaydında ve sonuç yayını transaction'ında yeniden doğrulanır. Çalıştırma garantisi en az bir kez, desteklenen transaction içi çıkışın yayın garantisi benzersiz anahtarla tek etkidir. Redis ancak ölçülen polling/lock/bağlantı bütçesi veya claim gecikmesi iyileştirmelere rağmen kabul hedefini karşılamazsa yeniden değerlendirilir. [PostgreSQL 17 SELECT](https://www.postgresql.org/docs/17/sql-select.html#SQL-FOR-UPDATE-SHARE) · [Redis Streams](https://redis.io/docs/latest/develop/data-types/streams/)

| İş listesi | Önerilen ölçülebilir kabul kriteri |
| --- | --- |
| Ayrı worker giriş noktası ve API v1 iş sözleşmesi. İlk sürümde `202` + job ID ve durum için polling. | Worker ayrı süreçte başlar ve durur. Kapalıyken API liveness 200 ve kabul edilen iş `QUEUED`. Worker açılınca iş terminal duruma ulaşır. Tanılama ve mevcut Phase 1B sözleşmelerinde kırılma gözlenmez. |
| İş, deneme geçmişi ve operasyonel durumların Alembic ile kalıcı kaydı. Durumlar `QUEUED/RUNNING/SUCCEEDED/FAILED/CANCELLED`. | Geçersiz geçişler reddedilir. Hem başarı hem terminal hata için yeniden başlatma sonrası iş ID, deneme zamanları ve maskelenmiş sonuç/hata okunabilir. Boş izole DB'de migration ileri/geri/ileri ve drift geçer. |
| Kalıcı UTC zamanlayıcı ve hız sınırı. `next_run_at`, run key ve pilot için varsayılan kaçırılmış çalışmaları birleştirme politikası. | Aynı UTC slotu için iki scheduler ve yeniden başlatma senaryosunda tek job oluşturur. Test saatinde vadesinden önce job oluşmaz ve kaçırılmış slotlar tanımlanan politikaya göre işlenir. |
| Atomik claim, lease ve heartbeat. Görev türü ve kaynak kapsamına göre çakışma anahtarı. Normalleştirilmiş parametreler, girdi/işleyici sürümü ve planlı işler için slot üzerinden idempotency. | İki worker ve aynı anahtarla 20 eşzamanlı gönderimde tek job ve tek kalıcı çıktı. Worker kaybından sonra bir sonraki uygun claim işi alır. Süresi geçmiş lease sahibinin geç yayını reddedilir. |
| Geri dönüşümlü hata sınıfları için sınırlı exponential backoff, jitter ve timeout. Terminal hata ve kontrollü operatör yeniden çalıştırması. | Deterministik test saatiyle 3 denemeli yapılandırmada tam 3 deneme görülür. Jitter yapılandırılan aralıkta ve backoff tavanın altında veya eşit olur. Kalıcı doğrulama hatası ilk denemede `FAILED` olur. Timeout sonunda lease ve deneme geçmişi tutarlı kalır. |
| İptal ve güvenli kapanış. Kuyruktakini iptal etme, çalışan işte işbirlikli iptal ve sınırlı kapanış beklemesi. | Kuyruktaki iptal edilen işe claim yapılmaz. Çalışan iş iptal/sonuç yarışında yalnız bir terminal durum yazılır. Kapanışta yeni claim yapılmaz. Testte ayarlanan 5 saniyelik süre dolduğunda tamamlanmamış iş lease üzerinden güvenle geri alınabilir. |
| Yapılandırılmış UTC loglar, API → worker correlation ID/job ID, worker heartbeat ve sağlık. | Bir senaryonun istek, claim, retry ve terminal olayları aynı ID'lerle izlenir. Otomatik test örnek sırların loglara düşmediğini doğrular. Yapılandırılmış iki heartbeat aralığı aşıldığında worker durumu kısıtlı görünür. API liveness ayrı kalır. |
| Sağlayıcı adaptör arayüzü, operasyonel kayıt/durum ve açıkça etiketlenmiş sentetik sağlayıcı. Bilimsel kaynak kataloğuyla sürümlü bağlantı. | Geliştirmede açık opt-in ile tek deterministik sentetik iş uçtan uca tamamlanır. Boot sırasında varsayılan olarak kapalı ve geliştirme/test dışında etkinleştirme reddedilir. Hatalı sözleşme işleme alınmaz. Teknik sonuç Pydantic doğrulamasından geçer, bilimsel sözleşme kullanan fixture kaynak, zaman, geçerlilik, sürüm, kalite ve belirsizlik metadata'sını taşır. Canlı veri `DISABLED` kalır ve sentetik veri canlı arayüzde görünmez. |

Önerilen mimari, operasyonel kayıtları ayrı şemada ve ayrı en az yetkili işçi izinleriyle tutar. Mevcut `science.data_sources` bilimsel kaynak kimliği olarak kullanılır. Çalışma durumları, hata ve deneme geçmişi operasyonel kayıtlara yazılır. Bilimsel kayıtlar mevcut sözleşme ve repository sınırlarından geçer. Handler, claim işlemi tamamlandıktan sonra çalışır. Bilimsel çıktının ve iş tamamlanmasının bir arada yayımlandığı senaryoda transaction sınırı açıkça test edilir. Kabul hedefleri yerel sentetik QA eşikleridir.

**Kapsam dışı** gerçek FIRMS, Open-Meteo veya AFAD bağlantısı ve kota yönetimi, gerçek verinin edinimi/normalizasyonu/karantinası, üretim grid'i, model ve replay motoru, bildirim outbox'ı, yeni yönetim ekranı, dağıtık broker kurulumu, harici erişim ve üretim ölçekleme. Kaynak erişimi, gerçek adaptörler ve zaman/lisans kanıtı Phase 2'nin işi. Bildirim teslimi Phase 10'un işi.

## 8. Phase 1D önerisi — Quality Gates, CI & Foundation Hardening

Phase 1C kendi worker, scheduler, job ve sentetik adaptör testlerini değişiklikle birlikte teslim eder. Phase 1D mevcut 1A/1B ve yeni 1C testlerini tek tekrarlanabilir doğrulama zincirinde birleştirir. Bu iş dağılımı yol haritasındaki Phase 1 temel özellikler ve CI ayrımıyla uyumlu. Testlerin yazılması veya işletilebilmesi Phase 1D'ye ertelenmez. [Yol haritası](../ROADMAP.md) · [ADR 0005](../adr/0005-operations-and-tests.md)

| İş listesi | Önerilen ölçülebilir kabul kriteri |
| --- | --- |
| GitHub Actions. Linux ana matris, Windows/Python ve web smoke. Sabit bağımlılıklar, en az izinli workflow, kontrollü tetikleyiciler. | Temiz ortamda kilitli kurulum tekrarlanır. Tüm zorunlu işler başarıya ulaşır ve iş bazında durum görülebilir. Yerel ve CI komutları belgelenir. |
| Backend/frontend test, type checking, lint ve build. | Pytest, Vitest, kritik Playwright akışı, mypy, TypeScript, Ruff, ESLint ve web build başarısız olduğunda ilgili kontrol hata verir. |
| İzole PostGIS, migration, sözleşme drift ve operasyonel entegrasyon. | 47 bilimsel vaka ve yeni 1C entegrasyon testleri izole ortamda geçer. Head, temiz ileri/geri/ileri migration, şema drift ve JSON/TS drift kontrol edilir. Geliştirme DB bağlantısı kullanılmaz. |
| Dependency audit, secret scanning ve temel güvenlik denetimi. | Bilinen kritik bulgu ve geçerli secret bulgusu kapıyı durdurur. Diğer güvenlik bulguları sahip ve gerekçeyle kaydedilir. Log ve QA artifact'ları hassas çıktı taşımamalı. |
| Geliştirme ortamı tekrarlanabilirliği ve Phase 1 kabul matrisi. | Temiz ve önceden kurulmuş ortamdaki doğrulama adımları çalışır. Matris 1A/1B/1C/1D koşullarını, gerçek sonuçları, çalıştırılmayan kontrolleri ve kullanıcı gereken kararları listeler. |

Kod dışındaki uzak repo, branch protection veya CI aktivasyonu ayrıca açık onaya bağlı. Sağlayıcı canlı smoke, üretim deployment ve bilimsel performans kapıları bu CI temelinin kapsamı dışında.

## 9. Kullanıcı incelemesi ve kabul önerisi

1. [Frontend'i açın](http://127.0.0.1:3000/). Frontend, backend, PostgreSQL ve PostGIS için **Çalışıyor**, API için `v1`, canlı kaynaklar için **Devre dışı** ve beş afet modülü için **Geliştirilmedi** durumlarını gözden geçirin.
2. **Yenile** düğmesine basın. Bir saniye arayla yapılan kontrollerde **Son kontrol** zamanı ilerlemeli ve **Bağlantılar doğrulandı.** görünmeli. [Readiness](http://127.0.0.1:8000/health/ready) ve [API dokümanı](http://127.0.0.1:8000/docs) yerel olarak erişilebilir.
3. Orijinal tahmin, outcome ve correction ayrımını, eğitim/tahmin lineage sınırını ve belirsiz kapsamanın negatif etiket olarak kullanılmaması kararını gözden geçirin. Gerçek gözlem kapsama eşiği ve 10/5 km pilot grid konfigürasyonu ilgili veri kapılarında belirlenecek. [Şema](../DATABASE_SCHEMA.md) · [Zaman semantiği](../TEMPORAL_SEMANTICS.md)
4. Phase 1B teknik kabulünü ve daha sonraki Phase 1C kapsam/başlangıç kararını ayrı değerlendirin. Teknik kabul önerisi, bu rapordaki yerel çalışma, sözleşme ve veri bütünlüğü kanıtlarına dayanıyor. Durum kullanıcı incelemesi boyunca **REVIEW_REQUIRED**.
