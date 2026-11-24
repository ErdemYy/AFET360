# Phase 1A teslim raporu

**24 Kasım 2026 · Europe/Istanbul**

Phase 0B kullanıcı tarafından **ACCEPTED** olarak onaylandı ve **CLOSED**. Phase 1A teslim edildiğinde **REVIEW_REQUIRED** durumundaydı. Yerel ortam çalışıyor. İlk Git snapshot'ı kullanıcı kimliğini bekliyor. Phase 1B, 1C ve 1D'nin başlangıcı ayrı onaya bağlıdır. [Proje durumu](../PROJECT_STATUS.md)

## Mimari ve çalışan servisler

`apps/api` uv çalışma alanında FastAPI uygulama factory'si, lifespan, sınırlı ayarlar, JSON log, maskelenmiş hata ve PostgreSQL readiness içerir. `apps/web` pnpm çalışma alanında Next.js App Router, doğrulanan aynı-origin API istemcisi ve teknik durum ekranıdır. `infrastructure/docker` uygulama rolü ve Compose başlangıcını, `scripts` PowerShell komutlarını, `tests/api` ve web içi testler doğrulamayı taşır. Kök lockfile'ları kurulumu sabitler. Kullanılmayan domain ve tasarım klasörleri açılmadı. [ADR 0006](../adr/0006-local-platform-foundation.md)

| Servis | Adres ve durum |
| --- | --- |
| Next.js | [127.0.0.1:3000](http://127.0.0.1:3000), çalışıyor |
| FastAPI | [127.0.0.1:8000/health/live](http://127.0.0.1:8000/health/live), canlı |
| OpenAPI | [127.0.0.1:8000/docs](http://127.0.0.1:8000/docs), geliştirme modu |
| PostgreSQL/PostGIS | `afet360-db-1`, 127.0.0.1:55432, sağlıklı |

Python 3.12.16, Node 24.22.3, uv 0.13.9 ve pnpm 11.25.0 kullanıldı. FastAPI 0.135.4, Uvicorn 0.41.0, Pydantic 2.14.4, Pydantic Settings 2.16.3, SQLAlchemy 2.0.58 ve psycopg 3.3.9 kilitlendi. Web Next.js 16.4.6, React 19.3.1, TypeScript 5.9.3, Vitest 5.1.1 ve Playwright 1.65.1 kullanır. pnpm 24 saatlik yayımlanma bekleme politikasından geçen lockfile ile kuruldu. [Sürüm ve test kaydı](../qa/phase-1a/test-results.json)

PostgreSQL 17.11 ve PostGIS 3.6.4 doğrudan sorgulandı. SRID 4326 için `POINT(28.36 37.22)` oluştu. Ekvator üzerinde bir boylam derecesi geometride 1 derece, coğrafyada yaklaşık 111.319,49 metre döndü. Uygulama rolünün yönetici veya public şemada oluşturma yetkisi yok. Container yeniden oluşturulduğunda aynı cluster kimliği gözlendi ve volume korundu. Windows'ta psycopg için ayrı Python Selector event loop kullanıldı.

## Testler ve QA

Son doğrulamada 14 Pytest, 5 Vitest ve 1 Playwright olmak üzere **20 benzersiz test** üç test paketi çalıştırmasında geçti. Tanılama sırasında yapılan tekrarlar bu sayıya eklenmedi. Ruff, ESLint, Mypy, TypeScript ve Next.js build geçti. Playwright, Edge 158.0.4370.33 ile gerçek sayfada loading, yenileme, PostgreSQL kesintisi, API kesintisi ve toparlanmayı kontrol etti. Konsol hatası ve beklenmeyen ağ hatası gözlenmedi. React Strict Mode ilk durum isteğini bir kez planlı olarak iptal etti. Chromium indirmesi ağ hatası verdiği için yerel Edge kanalı kullanıldı. Starlette'in HTTPX TestClient kullanımı hakkında bir deprecation uyarısı sürüyor. [Ekran görüntüsü](../qa/phase-1a/foundation.png)

## Kabul kontrolleri

| # | Kontrol | Durum | Kanıt |
| --- | --- | --- | --- |
| 1 | Phase 0B kapanışı | PASS | ACCEPTED kaydedildi, CLOSED. |
| 2 | Başlangıç Git snapshot'ı | BLOCKED | Git yazar ve committer kimliği eksik. Başlangıç commit'i oluşturulamadı. |
| 3 | Monorepo | PASS | uv workspace ve pnpm workspace. |
| 4 | Python bağımlılıkları | PASS | Python 3.12.16, uv sync --locked. |
| 5 | Node bağımlılıkları | PASS | Node 24.22.3, pnpm 11.25.0 frozen install. |
| 6 | Lockfile | PASS | uv.lock ve pnpm-lock.yaml mevcut. |
| 7 | Docker Compose | PASS | Compose config --quiet geçti. |
| 8 | PostgreSQL | PASS | SELECT 1, PostgreSQL 17.11, UTF-8 ve UTC. |
| 9 | PostGIS | PASS | PostGIS_Full_Version(), 3.6.4. |
| 10 | Coğrafi smoke | PASS | SRID 4326, nokta, geometri 1 derece ve coğrafya 111.319,49 m. |
| 11 | FastAPI | PASS | Yerel sistem uçları gerçek HTTP 200. |
| 12 | Liveness | PASS | HTTP 200 ve DB kesintisinde de 200. |
| 13 | Readiness | PASS | Canlı PostgreSQL ve PostGIS için HTTP 200. |
| 14 | System info | PASS | Sınırlı alanlar, API v1 ve UTC. |
| 15 | Capabilities | PASS | Beş afet modülü NOT_IMPLEMENTED, canlı veri DISABLED. |
| 16 | Next.js | PASS | Loopback web ve durum route'u HTTP 200. |
| 17 | Frontend → backend | PASS | Playwright ve doğrudan istek gerçek readiness'i gösterdi. |
| 18 | PostgreSQL kesintisi | PASS | Yalnız AFET360 DB durdu. HTTP 503 ve web kısıtlı durumu. |
| 19 | Backend kesintisi | PASS | Yalnız AFET360 API durdu. Web erişilemiyor durumu. |
| 20 | Toparlanma | PASS | DB ve API yeniden başlatıldı, ekran düzeldi. Cluster kimliği korundu. |
| 21 | Ortam ve sır güvenliği | PASS | Ayrı rastgele değerler, loopback, ignore ve production başlangıcı güvenli ret. |
| 22 | Backend testleri | PASS | 14 benzersiz Pytest vakası. |
| 23 | Frontend testleri | PASS | 5 benzersiz Vitest vakası. |
| 24 | Typecheck | PASS | Mypy strict ve TypeScript strict. |
| 25 | Lint | PASS | Ruff ve ESLint. |
| 26 | Production build | PASS | Next.js 16.4.6 Turbopack build. |
| 27 | Playwright | PASS | Microsoft Edge, 1 uçtan uca test. Konsol hatası veya beklenmeyen ağ hatası yok. Geliştirme modunda bir ilk istek planlı iptal edildi. |
| 28 | Gerçek ekran görüntüsü | PASS | foundation.png, Playwright ve görsel inceleme. |
| 29 | Çalıştırma scriptleri | PASS | bootstrap, dev, stop ve status uygulandı. Eşzamanlı mutasyon kilidi doğrulandı. |
| 30 | Dosya bütünlüğü | PASS | 47/47 başlangıç dosyası mevcut, 33 byte düzeyinde aynı ve 14 kayıtlı değişiklik. |
| 31 | Graphify | PASS | Yerel artımlı AST güncellemesi. 182 düğüm, 289 ilişki. |
| 32 | Hassas dosya kapsamı | PASS | Git aday dosyaları gerçek sırlara karşı tarandı. Graphify 45 kaynakla sınırlandı. |
| 33 | Bilimsel riskler | PASS | AFAD TLS, FIRMS MAP_KEY, tarihsel arşiv ve etiket riskleri saklandı. |
| 34 | Phase 1B sınırı | PASS | Sözleşme, afet tablosu ve migration başlatılmadı. |
| 35 | Teslim raporu | PASS | Phase 1A raporu ve makinece okunabilir QA kayıtları. |

**34 PASS ve 1 BLOCKED.** Git kimliği dışında altyapı ve teslim kapıları doğrulandı.

## Graphify

0.9.118 sürümünün yerel `graphify update .` komutu 29 dokümantasyon ve 16 kaynak dosyasını kapsadı. Düğüm sayısı 112 → 182, ilişki sayısı 188 → 289, EXTRACTED 185 → 285 ve INFERRED 3 → 4 oldu. `create_app() → create_engine()`, `ready() → probe()` ve `GET() → getStatus()` çağrıları gerçek kodla eşleşti. Ortam, sır, kullanıcı yolu içeren arşiv, veri, bağımlılık, QA ve yerel çıktılar kapsam dışı. HTML yerel script ile açılır. Graf ve kaynak SHA-256 kapsam kaydı `graphify-out/` içinde ve Git dışında.

## Dosya bütünlüğü ve Git

47 başlangıç dosyasının 33'ü byte düzeyinde aynı, 14'ü kayıtlı kapsam içi değişiklik. Paylaşılabilir raporlarda makineye özel yollar ve hesap kimliği taşınabilir yer tutuculara çevrildi. Önceki orijinal kanıtlar Git dışında yerel olarak saklandı. Bilimsel sınırlar ve mevcut AGENTS kuralları aynı. [Dosya manifesti](../qa/phase-1a/file-integrity-manifest.json)

| Dosya | Değişiklik nedeni |
| --- | --- |
| `.env.example` | Loopback yapılandırması ve boş DSN yer tutucusu. |
| `.gitignore` | Yerel sırlar, loglar ve üretilen dosyalar. |
| `.graphifyignore` | Dar Phase 1A kaynak izin listesi. |
| `README.md` | Phase 0B kapanışı, servis adresleri ve komutlar. |
| `docs/ENVIRONMENT_SETUP.md` | Taşınabilir ayarlar ve PowerShell işletimi. |
| `docs/GRAPHIFY_WORKFLOW.md` | Yerel AST artımı ve kapsam sınırları. |
| `docs/PROJECT_STATUS.md` | Phase 0B kabulü ve Phase 1A inceleme durumu. |
| `docs/RISK_REGISTER.md` | Yerel doğrulama ile bilimsel risklerin ayrımı. |
| `docs/ROADMAP.md` | Onaylanan Phase 1A kapsamı ve sonraki kapılar. |
| `docs/SYSTEM_ARCHITECTURE.md` | Çalışan host ve Compose bileşenleri. |
| `docs/adr/README.md` | Yerel çalışma modeli karar kaydı. |
| `docs/qa/phase-0b/environment-checks.json` | Makineye özgü kimlik ve yolların taşınabilirleştirilmesi. |
| `docs/reports/PHASE_0B_REPORT.md` | Onay kaydı ve kişisel yolların çıkarılması. |
| `docs/reports/PHASE_0_REPORT.md` | Paylaşılabilir kopyadan makine yolu çıkarıldı. |

Yerel `main` dalında commit kimliği yok. Git kullanıcı kimliği eksik olduğundan başlangıç snapshot'ı bekliyor. Dosyalar untracked, index boş ve remote yok.

## Manuel kontrol ve açık riskler

1. [Durum ekranını](http://127.0.0.1:3000) aç, **Yenile** ile dört servis durumunu ve zamanın güncellendiğini kontrol et.
2. [OpenAPI arayüzünde](http://127.0.0.1:8000/docs) readiness ve capabilities yanıtlarına bak.
3. İlk kurulum için `./scripts/afet360.ps1 bootstrap`, başlatma için `./scripts/afet360.ps1 dev`, durdurma için `./scripts/afet360.ps1 stop` kullan. [Ortam komutları](../ENVIRONMENT_SETUP.md)

AFAD TLS, FIRMS erişimi, geçmiş meteoroloji arşivi ve uydu etiket kapsamı açık. Bilimsel kabul değerleri aday. Altyapı yerel araştırma doğrulamasıdır. [Risk kaydı](../RISK_REGISTER.md)


## Kullanıcı kabulü ve kapanış

24 Kasım 2026. **ACCEPTED**, teknik ve fonksiyonel kapanış kaydedildi (**CLOSED**). Aşağıdaki manuel sonuçlar kullanıcı tarafından bildirildi.

| Kontrol | Sonuç |
| --- | --- |
| Ana sayfa | PASS |
| Backend bağlantısı | PASS |
| PostgreSQL | PASS |
| PostGIS | PASS |
| Yenileme | PASS |
| Geliştirilmemiş afet modülleri | PASS |
| Swagger/OpenAPI | PASS |

Toplam manuel QA 7/7. Otomatik doğrulama tarihsel teslimdeki 34 PASS ve 1 BLOCKED kaydıdır. Checkpoint, gerçekleştiği tarihte ayrı Git kaydı olarak ele alınır.

Doğrulanmış çalışma durumu, daha sonra gerçek ilk yerel checkpoint olarak `6f209f6777daeb316dc843550358d1a9adc142e6` commit'inde kaydedildi. Bu bir Phase 1A öncesi snapshot değildir. Tarihsel kabul tablosu önceki teslimin gerçek sonucunu korur. [Phase 1A-R](PHASE_1A_R_REPORT.md)
