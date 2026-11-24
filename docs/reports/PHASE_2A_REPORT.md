# AFET360 Phase 2A teslimi

**24 Kasım 2026 · Europe/Istanbul · REVIEW_REQUIRED**

Phase 1D ve Phase 1 genel kabulü **ACCEPTED / CLOSED**. 19 kalite kapısı, 90 benzersiz test, tarayıcı kanıtı, iki geri yükleme ve Phase 1D QA bütünlüğü doğrulandı. Yerel checkpoint `6f81bb3a5c5d450646a00ab67371023186591f4f`. Phase 1’de gerçek uzak CI sonucu **NOT_RUN** olarak korundu. [Phase 1 nihai kabul kaydı](PHASE_1_FINAL_ACCEPTANCE_REPORT.md)

Phase 2A, kaynak sicili, sabit dar erişim istemcisi, çevre değişkeni tabanlı credential ve salt okunur provider readiness API’si için incelemede. Yerel frontend, API, PostgreSQL, worker ve scheduler çalışıyor. Canlı veri toplama kapalı. [Frontend](http://127.0.0.1:3000/) · [Provider readiness](http://127.0.0.1:8000/api/v1/operations/providers/readiness) · [Swagger](http://127.0.0.1:8000/docs)

## Sağlayıcılar ve gerçek erişim

Dokümantasyon, adapter, credential, lisans ve erişim birbirinden ayrı. Aşağıdaki tüm kaynakların üretim adapter’ı `NOT_IMPLEMENTED`, gerçek veri toplama `DISABLED`, bilimsel kullanımı `NOT_ASSESSED`. Ürün düzeyinde erişilemeyen veya belirsiz ayrıntılar envanterde ön koşulu ile işaretli. [17 mevcut kaynak ve iki ek sınır adayı](../DATA_SOURCES.md)

| Kaynak | Resmî belge | Credential | Erişim | Lisans |
| --- | --- | --- | --- | --- |
| NASA FIRMS | API ve kota doğrulandı | Gerekli, yapılandırılmamış | AUTH_REQUIRED | Genel politika/atıf belgeli, ürün koşulu açık |
| NASA Earthdata | CMR ve Login doğrulandı | Ürüne bağlı | NOT_CHECKED | Koleksiyon ve üçüncü taraf koşulu |
| Copernicus CDS | API rehberi doğrulandı | Gerekli, yapılandırılmamış | NOT_CHECKED | Ürün bazlı koşul belgeli |
| ERA5 | Ürün dokümanı doğrulandı | CDS gerekli | NOT_CHECKED | Ürün atfı/lisansı belgeli |
| ERA5-Land | Ürün dokümanı doğrulandı | CDS gerekli | NOT_CHECKED | Ürün atfı/lisansı belgeli |
| Copernicus EFFIS | Hizmet ve lisans doğrulandı | Ürüne bağlı | NOT_CHECKED | Genel lisans belgeli, ürün istisnaları |
| Copernicus GloFAS | Hizmet ve lisans doğrulandı, EWDS leaf yeniden erişilemedi | Ürüne bağlı | NOT_CHECKED | CEMS-FLOODS koşulu belgeli |
| Sentinel-2 | L2A ve kota belgeleri | Ürüne bağlı | NOT_CHECKED | Açık veri koşulları belgeli |
| Sentinel-1 | GRD ve CDSE belgeleri | Ürüne bağlı | NOT_CHECKED | Açık veri koşulları belgeli |
| Open-Meteo | Forecast, Single Runs ve koşullar | Ücretsiz prob için yok | ACCESS_VERIFIED | Atıf ve ticari servis koşulları belgeli |
| AFAD | Güncel servis belgesi | Küçük uçta yok | ACCESS_VERIFIED | LICENSE_REVIEW_REQUIRED |
| USGS | FDSN ve GeoJSON doğrulandı | Küçük uçta yok | ACCESS_VERIFIED | USGS hak ve atıf koşulları belgeli |
| MGM | MEVBİS hizmet belgesi | Ürüne bağlı | NOT_CHECKED | LICENSE_REVIEW_REQUIRED |
| OpenStreetMap | ODbL ve erişim rehberi | Extract için yok | NOT_CHECKED | ODbL ve atıf belgeli |
| WorldPop | Global2 ürün ve API | Ürüne bağlı | NOT_CHECKED | CC BY 4.0 ve sürüm atfı |
| Copernicus DEM | CDSE ürün ve lisans | Ürüne bağlı | NOT_CHECKED | GLO-30 lisansı belgeli |
| MTA | Portal ve ürün bilgisi | UNVERIFIED | NOT_CHECKED | LICENSE_REVIEW_REQUIRED |
| geoBoundaries | TUR ADM1 katalog metadata’sı | Açık katalogda yok | Geometri NOT_CHECKED | Genel gbOpen ve ürün metadata’sı farklı hak işareti veriyor |
| HGM | Ürün açıklaması | UNVERIFIED | Geometri NOT_CHECKED | LICENSE_REVIEW_REQUIRED |

| Gerçek çalışma | İstek | HTTP | Kanıt |
| --- | ---: | ---: | --- |
| Open-Meteo Forecast | 1 | 200 | 1.761 bayt, tek nokta, 24 saat ve yedi değişken, UTC ve birimler |
| USGS FDSN | 1 | 200 | 1.394 bayt, bir GeoJSON kayıt, zaman/revizyon/geometri/alan doğrulaması |
| AFAD yeni gateway | 1 | 200 | 315 bayt, bir JSON kayıt, TLS ve temel şema |
| NASA FIRMS | 0 | — | MAP_KEY eksik, AUTH_REQUIRED. Kamu dokümanları erişilebilir. |

AFAD, Ekim 2026 değişikliğinde yeni `servisnet.afad.gov.tr` adresini ve son 1.000 olay sınırını belgeliyor. Eski ve yeni host için Python sistem varsayılanı ve certifi ile dört etkin hostname/sertifika kontrolü TLS 1.2 üzerinden geçti. İşlemde proxy çevre değişkeni ve CA override gözlenmedi. Önceki hatanın kök nedeni kesinleşmedi. Bu oturumda sistem veya sertifika deposu değişikliği gerekmedi. Ticari kullanım ve yeniden dağıtım hakları ayrı açık kapı. [AFAD web servisi](https://deprem.afad.gov.tr/event-service)

Muğla için HGM, geoBoundaries TUR ADM1 ve OSM adayları belgelendi. HGM ücretsiz gösterim ürünü için resmî nitelik sınırlaması bildiriyor. geoBoundaries ürün kaydındaki lisans ibaresi ve OSM kaynak bağlantısı, genel gbOpen açıklamasıyla birlikte uzlaştırılmalı. Seçili geometri, CRS, geçerlilik ve üretim grid’i Phase 3’e kaldı. [Muğla adayları](../DATA_SOURCES.md#muğla-il-sınırı-adayları)

## Uygulama ve kalite

- Mevcut operasyonel registry’de `readiness_probe` ve `last_access_success_at` eklendi. Geliştirme head’i `0004_provider_readiness`. Önceki yedi provider satırı ve 18 bilimsel tablo ile bir bilimsel görünüm korundu. DB kimliği ve volume eşleşti. 140.218 baytlık yerel yedeğin kataloğu kontrol edildi. Yeni head ile izole restore ve drift tekrarı başarılı. [Şema](../DATABASE_SCHEMA.md)
- HTTPX 0.28.1 zaten kilitliydi. API için çalışma zamanı bağımlılığı olarak bildirildi, paket sürümleri aynı. Sabit host/path, doğrulanmış IP ve özgün TLS SNI, sertifika denetimi, 16 KiB limit, durum sınıfları, 429/Retry-After, süre bütçesi ve sınıflı log kullanılır. Ortak istemci, sınırlı retry ve kooperatif iptali destekler. Manuel CLI bir denemeyle sınırlı. [ADR 0009](../adr/0009-provider-probe-boundary.md) · [Erişim politikası](../DATA_ACCESS_POLICY.md)
- `GET /api/v1/operations/providers/readiness` ve `GET /api/v1/operations/providers/readiness/{source_id}` Swagger’da. 19 kart ve iki yeni route doğrulandı. Önceki provider listesinde yedi kayıt var. Yetkili yerel CLI özet yazabilir. Frontend değişikliği gerekmedi. [API](../API_CONTRACTS.md)
- Yalnızca üç gerçek prob özeti tutuldu. Ham yanıt yok, bilimsel source ve observation satırları sıfır. Provider lisans işareti veri yeniden dağıtımı yetkisi vermez. Retrieval zamanı tahmin ihraç veya kaynak yayın zamanı yerine kullanılmaz.
- **123 benzersiz test geçti.** 37 yeni birim/transport ve 2 yeni izole DB/API vakası, 84 Phase 1 regresyonu. Son odaklı tekrar **39/39**. İlk koşuda negatif TLS fixture’ında deprecation uyarısı vardı, fixture güncellendi ve son koşuda uyarı yoktu. Ruff, mypy strict, Alembic check, uv lock ve bilimsel üretim drift kontrolü geçti. Phase 1D Full ve frontend build baştan tekrarlanmadı. Canlı frontend HTTP 200 ve test DB sayısı sıfır. [QA kanıtı](../qa/phase-2a/verification.json)
- Teknik teslimde Graphify 0.9.118 ile 33 dosya incremental işlendi. 130 kaynak, 938 düğüm ve 2327 ilişki. 2136 doğrudan, 191 çıkarımsal. Hash’ler, kapsam ve DDL/registry ilişkisi doğrulandı. Sırlar, gerçek prob gövdeleri ve QA kapsam dışı. [Graphify iş akışı](../GRAPHIFY_WORKFLOW.md)

Önceki QA byte düzeyinde korundu. `git diff --check` başarılı. Phase 2A çalışmaları kullanıcı incelemesi için çalışma ağacında, staging veya commit uygulanmadı. [Bütünlük manifesti](../qa/phase-2a/file-integrity-manifest.json)

## Açık riskler ve Phase 2B kapsam önerisi

FIRMS anahtarı ve gerçek VIIRS kapsaması, uydu geçişi ve bulut eksikliği, etiket gürültüsü, zamansal veri sızıntısı, model kalibrasyonu, gerçek afet performansı, tarihsel arşiv ve yayın/erişim kanıtı, Muğla sınır lisansı ve üretim 5/10 km grid’leri açık. AFAD kullanım/yeniden dağıtım koşulu açık. [Risk kaydı](../RISK_REGISTER.md)

Kullanıcı yalnız gerekli ürün seçildiğinde credential açmalı. FIRMS için Phase 2C’de kendi e-postasıyla MAP_KEY, ardından yerel `.env` içindeki `AFET360_NASA_FIRMS_MAP_KEY`. Open-Meteo Phase 2B için ücretsiz hizmetin akademik koşulu ve atfı teyit edilmeli. CDS, CDSE ve Earthdata için şu anda hesap gerekmiyor. AFAD için sistem işlemi gerekmiyor. [Operatör kılavuzu](../PROVIDER_READINESS.md)

Phase 2B için öneri, Muğla araştırma kapsamına uygun küçük Open-Meteo Forecast dilimi, geçerlik ve UTC birim kontrolü, provider/model/koşu ve revizyon tanımlama, kaynak ve lisans metadata’sı, yeniden üretilebilir checksum ve idempotent test ingest. 24/48/72 saat kapsama ayrı ölçülür, eksik ufuk işaretlenir. Reanaliz ve geçmiş tahmin arşivi ayrı ürünler. Yayın saati kanıtı yoksa null kalır ve strict forecast-time uygunluğu çıkarılmaz. Ölçülebilir kabul, kontrollü pilotta bir tekrar isteğinde mükerrer kayıt oluşmaması, 429/5xx/timeout ve hatalı payload’ın fixture ile ele alınması, arşiv yayın kanıtı olmadan gerçek tahmin çıkarımı yapılmaması. FIRMS 2C, deprem kaynak hazırlığı 2D ve uygulama Phase 7 eşgüdümü, tarihsel kalite 2E ve entegrasyon kabulü 2F. Phase 2B henüz başlatılmadı. [Yol haritası](../ROADMAP.md)

## Phase 2A kabul matrisi

| # | Kriter | Durum | Kanıt |
| ---: | --- | --- | --- |
| 1 | Phase 1D kanıtı | PASS | 19 kalite kapısı ve 90 benzersiz test kaydı doğrulandı |
| 2 | Phase 1 genel kabulü | PASS | Kabul raporu ve durum CLOSED |
| 3 | Yerel checkpoint | PASS | 6f81bb3 onay kapsamlı commit |
| 4 | Önceki özellikler | PASS | 84 eski backend vaka, canlı legacy route ve aynı DB |
| 5 | Kaynak envanteri | PASS | 17 kaynak korundu, iki sınır adayı eklendi |
| 6 | Belge durumları | PASS | 24 Kasım tarihli resmî kaynaklar, ürün düzeyindeki açık durumlar |
| 7 | Lisans ve atıf | PASS | Ürün koşulları, AFAD/Muğla açık izinler |
| 8 | Provider registry | PASS | İki alan, korunmuş legacy view ve sabit belge açıklamaları |
| 9 | Durum ayrımı | PASS | Şema erişimi, lisans, adapter, bilim ve toplama ayrı |
| 10 | HTTPS ortak istemci | PASS | HTTPX, gerçek üç küçük prob |
| 11 | TLS doğrulaması | PASS | Sertifika ve hostname, AFAD iki CA ile teşhis |
| 12 | Timeout ve retry | PASS | Mock süre, geçici hata, sınırlı retry ve iptal |
| 13 | Rate limit | PASS | 429, Retry-After, cooldown ve jitter |
| 14 | Endpoint allowlist | PASS | Şema/host/path/port, DNS ve redirect testleri |
| 15 | Credential güvenliği | PASS | SecretStr ve boolean, key gereksizken gönderilmedi |
| 16 | Redaction | PASS | Sınıflı log, hassas upstream hata testinde değer görünmedi |
| 17 | FIRMS hazırlığı | PASS | Area, metadata, kota, sensör ve credential kılavuzu |
| 18 | FIRMS credential durumu | PASS | AUTH_REQUIRED, sıfır istek |
| 19 | Open-Meteo probu | PASS | 200, 24 UTC saat ve yedi değişken |
| 20 | USGS probu | PASS | 200, bir GeoJSON olay şeması |
| 21 | AFAD TLS | PASS | Yeni endpoint 200, eski ve yeni host handshake başarılı |
| 22 | Muğla sınır adayları | PASS | HGM ve geoBoundaries/OSM kaynak hakları, üretim kapısı açık |
| 23 | Readiness API | PASS | İki salt okunur endpoint, 19 kart ve Swagger |
| 24 | Bilimsel kayıt bütünlüğü | PASS | 47 bilim testi, 18 tablo ve görünüm, satır dokunulmadı |
| 25 | Prob verisi ayrımı | PASS | Sadece 3 operasyonel özet, bilimsel kaynak/gözlem sıfır |
| 26 | Canlı veri varsayılanı | PASS | Capabilities ve tüm kartlarda DISABLED |
| 27 | Hedefli testler | PASS | 39 yeni vaka, son odaklı koşuda 39 PASS |
| 28 | Regresyon | PASS | 84 önceki vaka ve restore tekrarı |
| 29 | Graphify güncellemesi | PASS | Yerel AST incremental ve DDL/registry ilişki kanıtı |
| 30 | Graphify kapsamı | PASS | 130 kaynak hash ve güvenlik sınırı |
| 31 | Önceki QA | PASS | Phase 1D dahil eski kanıtların byte özeti eşleşti |
| 32 | Git whitespace | PASS | git diff --check ve yeni metin dosyası denetimi |
| 33 | Kullanıcı işlemleri | PASS | Hangi credential ve hangi faz açıklanmış |
| 34 | Büyük indirme sınırı | PASS | Yalnız sınırlı belgeler ve 3 küçük API yanıtı |
| 35 | Phase 2B sınırı | PASS | Öneri belgelendi, uygulama yok |
