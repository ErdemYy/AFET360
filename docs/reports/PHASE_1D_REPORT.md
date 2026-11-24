# AFET360 Phase 1D teslimi

**24 Kasım 2026 · Europe/Istanbul · REVIEW_REQUIRED**

Phase 1C kabul koşulları karşılandı ve faz **ACCEPTED / CLOSED** olarak kaydedildi. Yerel checkpoint `da12ed6bdfdc2455046e347dcdd02d6846881c1d`. Phase 1D ve Phase 1 genel kabulü kullanıcı incelemesinde. Phase 1D değişiklikleri çalışma ağacında. [Phase 1C kabul kaydı](PHASE_1C_ACCEPTANCE.md) · [Phase 1 kabul taslağı](PHASE_1_FINAL_ACCEPTANCE_REPORT.md)

**Full kalite kapısı 19/19 başarılı. 90 benzersiz test geçti.** Yerel geliştirme servisleri çalışır durumda. Canlı ve sentetik sağlayıcı veri yürütümü varsayılan olarak kapalı. [Frontend](http://127.0.0.1:3000/) · [API dokümanı](http://127.0.0.1:8000/docs) · [Operasyon durumu](http://127.0.0.1:8000/api/v1/operations)

## Kalite zinciri ve CI

```powershell
.\scripts\afet360.ps1 verify -Profile Quick
.\scripts\afet360.ps1 verify -Profile Integration
.\scripts\afet360.ps1 verify -Profile Security
.\scripts\afet360.ps1 verify -Profile Full
```

PowerShell, yerel ve CI ortak Python runner’ına delegasyon yapar. Testler tek akışta yürür. Adım, süre, durum ve çıkış kodu ayrı kayıtlanır. Full adımları toplamı 106,17 saniye. Kısmi profillerde kapsam dışı kontroller NOT_RUN olarak görünür.

`.github/workflows/quality.yml` Ubuntu 24.04 üzerinde pinned action SHA, `contents: read`, locked uv ve pnpm, Docker Compose/PostGIS sağlık kontrolü, test Chrome kurulumu ve redacted sonuç artifact’ı tanımlar. SHA’lar upstream tag’lerle ve yapılandırma actionlint 1.7.11 ile doğrulandı. Gerçek GitHub Actions ve Linux runner çalıştırması **NOT_RUN**. Yerel Windows ve Docker Linux Engine üzerinden eşdeğer komutlar çalıştırıldı. [CI](../CI_CD.md) · [Kalite kapıları](../QUALITY_GATES.md)

Mevcut `.venv` ve `node_modules` korundu. Ayrı geçici Windows dizininde uv ve pnpm temiz bağımlılık kurulumu 0 çıkış koduyla tamamlandı. İki lockfile byte eşit kaldı. Windows uzun yol nedeniyle ilk otomatik temizlik durdu, doğrulanmış geçici dizin uzun yol desteğiyle kaldırıldı. Bağımsız temiz makine deneyi çalıştırılmadı. [Ortam kılavuzu](../ENVIRONMENT_SETUP.md)

## Testler ve canlı denetim

| Paket | Benzersiz | Geçen | Başarısız | Atlanan |
| --- | ---: | ---: | ---: | ---: |
| Pytest API, bilimsel ve operasyonel | 84 | 84 | 0 | 0 |
| Vitest web sözleşmeleri | 5 | 5 | 0 | 0 |
| Playwright üretim build regresyonu | 1 | 1 | 0 | 0 |
| Toplam | **90** | **90** | **0** | **0** |

Pytest, Phase 1C’deki 80 backend vakayı ve dört yeni yerel HTTP sınır vakasını içerir. 35 bilimsel sözleşme, 12 bilimsel PostgreSQL/PostGIS ve 8 operasyonel PostgreSQL denetimi geçti. Gelecek veri kesimi, yayın/gözlem/erişim zamanları, coverage, negatif etiket, SRID, grid, lineage ve değişmez tahmin geçmişi korundu. Pydantic üretim drift, TypeScript sözleşme derlemesi, migration drift, mypy strict, Ruff lint, kapsamlı frontend ESLint ve TypeScript başarılı. Eski Starlette TestClient uyarısı doğrudan HTTPX ASGI transport kullanımıyla giderildi. Formatter kapısı hedefli. Repo genelinde eski 36 dosya için pilot biçim farkları görüldü, toplu biçim değişikliği uygulanmadı.

Hedefli koşuda 29 backend vaka, Quick’te 64 backend ve 5 Vitest, tarayıcı pilotunda bir Playwright vaka çalıştı. Bu 99 tekrar yürütümü 90 benzersiz sayısına eklenmedi. Restore ve süreç smoke kontrolleri tabloya vaka olarak eklenmedi. Benchmark tekrarlanmadı.

Playwright, Edge’de ayrı API, Next üretim build’i, fixture DB ve loopback bağlantı röleleriyle çalıştı. Yükleniyor durumu, Yenile ve DOM’daki zaman değişimi, PostGIS readiness, DB bağlantısı kesintisi, API bağlantısı kesintisi ve her iki toparlanma doğrulandı. Beş afet modülü geliştirilmedi, canlı veri kapalı ve ekran araştırma prototipi olarak kaldı. Basit favicon eklendi. Önceki Phase 1A ekran görüntüsü korundu. Canlı frontend ve favicon HTTP 200. [Tarayıcı kanıtı](../qa/phase-1d/foundation.png)

Gerçek worker/scheduler smoke’unda dört test süreci ile retry, kalıcı hata, timeout, rate-limit, iptal, lease recovery, crash recovery, PostgreSQL bağlantı kaybı ve kontrollü kapanış geçti. Stale fencing, idempotency ve çift scheduler, izole testlerde doğrulandı. Geliştirme API ve web yeni kodla başlatıldı. Aynı DB konteyneri ve volume ile worker/scheduler AVAILABLE. Test sonunda sıfır test DB ve sıfır geçici rol konteyneri. Geliştirme kuyruğunda sıfır iş ve sıfır zamanlama.

## Güvenlik bulguları

FastAPI ve web loopback Host allowlist uyguluyor. Canlı API ve web beklenmeyen Host için HTTP 400 döndürdü. API salt okunur uçlarda gövdeyi 413 ile reddediyor. Yerel bağlama, CORS, prod fail-closed ayarı, parametreli SQL, liste sınırı, rol ayrımı, payload allowlist ve güvenli log/yanıt denetlendi. [Güvenlik denetimi](../SECURITY_AUDIT.md)

| Kontrol | Gerçek sonuç |
| --- | --- |
| Gitleaks 8.30.0 | Git geçmişi, çalışma ağacı ve yerel sır eşitliği, **0 doğrulanmış bulgu** |
| Yanlış pozitifler | 42 eşleşme, aynı dört kaynak yolunun gerçek SHA-256 kayıtları. Tam manifest yolu ve hesaplanan hash eşitliği doğrulandı. |
| uv audit / OSV | 40 paket, 0 advisory ve 0 adverse status |
| pnpm audit / npm registry | Araç toplam 451 bağımlılık bildirdi. Severity seviyelerinde 0 advisory |
| Kritik bulgular | Gözlenen tarama yanıtında kritik advisory yok. Bu oturuma ve taranan lockfile kapsamına ait. |

## Yedekleme ve geri yükleme

| Arşiv | Hedef | Ölçülen restore | Doğrulama |
| --- | --- | ---: | --- |
| Phase 1C custom-format 113.431 bayt | UUID test DB, 0002 | 0,718 sn | 18 bilimsel tablo, bir görünüm, 48 trigger ve PostGIS. İzole 0003’e yükseltme geçti. |
| Bilimsel kaynak ve sentetik iş içeren 0003 fixture arşivi | Boş UUID test DB, 0003 | 0,546 sn | Bilimsel tablolar ve görünüm, beş operasyon tablosu ve dört görünüm, 50 trigger, ACL ve tüm fixture satır hash’leri eşit. |

PostgreSQL, pg_dump ve pg_restore 17.11, PostGIS 3.6.4. Arşiv türü, SHA-256, disk alanı ve katalog denetlendi. DB dump cluster rolleri ve parolaları içermez. Ağ bağlantısız geçici tmpfs konteynerinde uygulama/bootstrap rolü ve worker migration rolü yeniden kuruldu ve kısıtlı izinleri doğrulandı. Geliştirme DB fingerprint’i önce ve sonra eşleşti. Canlı heartbeat doğal değişkenliği kıyas kapsamı dışındaydı. Bu süreler yerel fixture ölçümüdür. [Yedekleme ve geri yükleme](../BACKUP_AND_RECOVERY.md)

## Dosya bütünlüğü ve Graphify

Phase 1C’nin **175** başlangıç dosyasının hash ve Git kapsam kaydı doğrulandı. Phase 1D çalışma ağacında 21 takipli değişiklik ve 17 bildirilen yeni yol var. Önceki QA değişmedi. Phase 1D staging veya commit yok. Git diff --check ve yeni metin dosyası whitespace denetimi geçti. [Dosya manifesti](../qa/phase-1d/file-integrity-manifest.json)

Graphify **0.9.118** yerel artımında 120 kaynağın 26’sı yeniden çıkarıldı. Son graf **120 kaynak, 831 düğüm, 2.032 ilişki**, 1.872 doğrudan çıkarılmış ve 160 çıkarımsal. Windows PowerShell ve CI workflow’unun ortak runner bağlantıları gerçek kaynak satırlarıyla doğrulandı. Kapsam ve kaynak SHA-256 özetleri eşleşti. QA, sırlar ve yerel test/restore çıktıları graf dışında. [Graphify iş akışı](../GRAPHIFY_WORKFLOW.md)

## Açık kapılar ve kullanıcı kontrolü

- Uzak CI, bağımsız Linux runner, temiz makine, üretim RPO/RTO ve bütün eski dosyaların formatlanması açık. Önceki Docker 255 çıkışının kök nedeni belirlenmedi.
- Hotspot ile doğrulanmış yangın başlangıcının ayrımı, VIIRS kapsaması, etiket gürültüsü, Muğla lisansı, tarihsel meteoroloji/yayın kanıtı, AFAD TLS, gerçek model kalibrasyonu ve afet tahmin başarısı açık. [Risk kaydı](../RISK_REGISTER.md)
- Phase 2 hazırlık raporu Open-Meteo, FIRMS, USGS/AFAD, lisans, metadata ve 2A–2E sırasını yol haritasıyla karşılaştırır. Gerçek entegrasyon, anahtar, hesap veya veri edinimi başlatılmadı. [Phase 2 hazırlığı](../PHASE_2_READINESS.md)
- Kullanıcı frontend’de **Yenile** ve **Son kontrol** alanını, Swagger’da readiness ve operasyon uçlarını, QA’da Full durumlarını inceleyebilir. Geliştirme hizmetlerinin çalışması için `.\scripts\afet360.ps1 status` kullanılabilir. [Makine okunabilir QA](../qa/phase-1d/verification.json)

## Phase 1D kabul matrisi

| # | Kriter | Durum | Kanıt |
| ---: | --- | --- | --- |
| 1 | Phase 1C kabulü | PASS | Phase 1C kabul kaydı ve 35 PASS kanıtı |
| 2 | Phase 1C checkpoint | PASS | da12ed6 yerel commit |
| 3 | Önceki davranış | PASS | 80 ortak backend vaka, mevcut Vitest ve tarayıcı senaryosu, canlı HTTP |
| 4 | Merkezi kapı | PASS | Full 19 PASS ve çıkış 0. Quick 10 PASS |
| 5 | Backend lint | PASS | Ruff lint ve belirtilen formatter kapsamı |
| 6 | Backend typecheck | PASS | mypy strict |
| 7 | Backend test | PASS | 84 başarılı, 0 başarısız, 0 atlanan |
| 8 | Frontend lint | PASS | ESLint |
| 9 | Frontend typecheck | PASS | TypeScript strict |
| 10 | Frontend unit | PASS | 5 Vitest vaka |
| 11 | Next.js production build | PASS | İzole .next/quality build |
| 12 | Playwright | PASS | 1 vaka, iki kesinti ve toparlanma |
| 13 | PostgreSQL/PostGIS | PASS | 20 izole bilimsel ve operasyon vaka |
| 14 | Migration zinciri | PASS | 0001–0003 ileri/geri izole test ve restore |
| 15 | Şema drift | PASS | Head check ve yapay drift testi |
| 16 | Bilimsel sözleşmeler | PASS | Pydantic, JSON ve TypeScript byte drift ve tsc |
| 17 | Bilimsel zamansal bütünlük | PASS | 35 sözleşme ve 12 izole DB regresyonu |
| 18 | Worker | PASS | Dört gerçek süreçli smoke, retry ve recovery |
| 19 | Scheduler | PASS | İki scheduler, iki UTC slot ve tekil görevler |
| 20 | Idempotency | PASS | Paralel enqueue, payload çelişkisi ve fencing |
| 21 | Güvenlik denetimi | PASS | Host, gövde, CORS, rol, log ve yerel sınır |
| 22 | Secret scanning | PASS | Git geçmişi, çalışma ağacı ve bilinen sır eşleşmesi |
| 23 | Bağımlılık denetimi | PASS | uv/OSV ve pnpm registry tamamlandı |
| 24 | Kritik bulguların değerlendirilmesi | PASS | Advisory sonuçlarında kritik bulgu yok |
| 25 | Yedek arşivi | PASS | Custom-format, SHA-256, katalog ve sürüm |
| 26 | İzole geri yükleme | PASS | 0002 arşivi ve kayıt içeren 0003 fixture restore |
| 27 | Geliştirme DB | PASS | Fingerprint, volume ve revision eşit |
| 28 | CI workflow | PASS | Pinned Actions ve locked kurulum |
| 29 | CI yapılandırması | PASS | actionlint 1.7.11 ve upstream SHA doğrulaması |
| 30 | Yerel CI eşdeğeri | PASS | Full 19 PASS, izole frozen bağımlılık kurulumu |
| 31 | Gerçek GitHub Actions | NOT_RUN | Remote ve yetkili run yok |
| 32 | Ortam dokümantasyonu | PASS | Kurulum, günlük işletim ve kalite kılavuzu |
| 33 | Graphify güncellemesi | PASS | Yerel incremental ve statik CI çalıştırma ilişkileri |
| 34 | Graphify kapsamı | PASS | 120 kaynak SHA-256, QA/sır dışlama |
| 35 | Dosya bütünlüğü | PASS | Önceki QA ve ona bağlı kabul dosyaları byte eşit |
| 36 | Git whitespace | PASS | git diff --check ve yeni dosya kontrolü |
| 37 | Phase 1 kabul taslağı | PASS | Faz kararları ve açık kontroller |
| 38 | Phase 2 ön koşulları | PASS | Kaynak/erişim/lisans ve alt faz ayrımı |
| 39 | Canlı sağlayıcı kapsamı | PASS | Canlı DISABLED, yeni gerçek sağlayıcı yok |
| 40 | Phase 2 sınırı | PASS | Yalnız belge hazırlığı |
