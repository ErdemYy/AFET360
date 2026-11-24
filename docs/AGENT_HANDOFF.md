# AFET360 Ajanlar Arası Devir Teslim Belgesi

> Bu belge **Google Antigravity** ile **OpenAI Codex** arasında önceki sohbet geçmişine ihtiyaç duyulmadan kesintisiz devam edebilmek için tutulur. Gerçek kimlik bilgisi, API anahtarı, parola veya kullanıcıya özgü kişisel dosya yolu içermez.

## 1. Oturum ve Faz Kimliği

| Alan | Değer |
| --- | --- |
| Son çalışan ajan | Google Antigravity |
| Kullanılan model | Gemini 4 Neon High |
| Güncelleme tarihi | 24 Kasım 2026 · Europe/Istanbul |
| Aktif phase | Phase 2B tamamlandı; aktif yeni geliştirme fazı yok (`Phase 2C: NOT_STARTED`) |
| Phase kabul durumu | Phase 2B: **ACCEPTED / CLOSED** · Phase 2C: **NOT_STARTED** |
| Son kabul edilmiş phase | Phase 2B (Open-Meteo Meteorolojik Tahmin Pilotu) |
| Git dalı | `main` (PRIVATE repository `ErdemYy/AFET360`) |
| Önceki uzak checkpoint | `e744b8a56503fa496d3e181e7b26a6e93dc336cb` (Phase 2A) |
| Phase 2B yerel commit | `e6acc71ddb38c7d3181f304e4fd458ae01d7d49b` (`feat: integrate Open-Meteo meteorological forecast ingestion`) |
| Ortak iş akışı commit'i | Bu belgenin dahil olduğu `chore: establish shared Codex and Antigravity development workflow` commit'i (`git log -n 2` ile güncel HEAD doğrulanır) |
| Commit edilmemiş değişiklikler | Teslim sonunda çalışma ağacı temiz (`graphify-out/`, `.local/`, `.env`, `.tools/` `.gitignore` kapsamında dışarıda tutulur) |

## 2. Tamamlanan Çalışmalar

1. **Antigravity entegrasyonu:** Mevcut AFET360 çalışma alanı, Git geçmişi, `.venv`, kilitli Node `24.22.3` / pnpm `11.25.0`, Docker Compose PostgreSQL/PostGIS volume'u ve Codex Phase 2B değişiklikleri korunarak devralındı.
2. **Graphify çift ajan entegrasyonu:** Kurulu Graphify `0.9.118` (`graphify/install.py`) incelendi. Global kurulum (`~/.gemini/config/skills/...`) ve mevcut Codex becerisinin üzerine yazma engellendi. `.agents/skills/graphify/` aynen korundu (Antigravity tarafından doğrudan keşfedildi), yerel Windows CLI ve no-MCP/no-Cloud politikasına uygun `.agents/rules/graphify.md` oluşturuldu.
3. **Graphify işlevsel doğrulaması:** 7 mimari soru `graphify query`, `path` ve `explain` ile sorgulandı; `EXTRACTED` ve `INFERRED` ilişkiler ayrılarak gerçek kaynak kodla doğrulandı (`docs/qa/agent-handoff/graphify-queries.json`).
4. **Ortak ajan protokolü ve görev dağılımı:** `AGENTS.md` korunarak genişletildi; `.agents/rules/afet360-workflow.md`, `docs/DEVELOPMENT_PROTOCOL.md`, `docs/GRAPHIFY_WORKFLOW.md` ve bu devir teslim belgesi oluşturuldu/güncellendi.
5. **Phase 2B teknik kabulü (`ACCEPTED / CLOSED`):** Codex'in 40/40 PASS matrisi ve `docs/qa/phase-2b/verification.json` kanıtı incelendi; 10 canlı HTTP 200 ucu, salt okunur PostgreSQL/PostGIS veri bütünlüğü (3 makbuz, 3 koşu, 1.314 saatlik değer, SHA-256 eşleşmesi), en az yetki (`app_raw_body_denied=true`), migration head (`0005_weather_forecast`), 0 drift ve kapalı otomatik toplama doğrulandı. `docs/reports/PHASE_2B_ACCEPTANCE.md`, `docs/PROJECT_STATUS.md`, `docs/ROADMAP.md` ve `README.md` güncellendi.
6. **Artımlı Graphify güncellemesi:** Değişen 6 izinli Markdown dosyası yerel AST çıkarımıyla (0 dış token) güncellendi; `137` izinli dosya, `1.065` düğüm, `2.654` ilişki, `75` topluluk, `0` hash uyuşmazlığı doğrulandı.
7. **Phase 2C ön koşul kontrolü (yalnızca inceleme):** NASA FIRMS `MAP_KEY` gereksinimi, `AUTH_REQUIRED` durumu, ortam değişkeni (`AFET360_NASA_FIRMS_MAP_KEY`), `Observation` / `ActiveFireDetection` / `ObservationCoverage` modelleri ve rate-limit/lisans sınırları doğrulandı. Phase 2C kodlamasına başlanmadı ve FIRMS API çağrısı yapılmadı.

## 3. Yarım Kalan Çalışmalar

- **Phase 2C (`NASA FIRMS Wildfire Observation Intelligence`):** Bilinçli olarak `NOT_STARTED`. Kullanıcıdan `AFET360_NASA_FIRMS_MAP_KEY` ve açık Phase 2C başlangıç onayı beklenmektedir.
- **GitHub Actions sonucu:** Bu devir teslim commit'i push edildikten sonra tetiklenen uzak CI koşusunun gerçek sonucu kullanıcı teslim raporunda bildirilir ve bir sonraki oturumda `gh run list` ile doğrulanır.

## 4. Bu Oturumda Oluşturulan / Güncellenen Dosyalar

- **Ortak ajan kuralları ve entegrasyon:** `.agents/rules/graphify.md`, `.agents/rules/afet360-workflow.md`, `AGENTS.md`, `docs/DEVELOPMENT_PROTOCOL.md`, `docs/GRAPHIFY_WORKFLOW.md`, `docs/AGENT_HANDOFF.md`, `docs/reports/ANTIGRAVITY_INTEGRATION_REPORT.md`
- **Phase 2B kabul ve proje durumu:** `docs/reports/PHASE_2B_ACCEPTANCE.md`, `docs/PROJECT_STATUS.md`, `docs/ROADMAP.md`, `README.md`
- **Yeni doğrulama kanıtları:** `docs/qa/agent-handoff/initial-sha256-manifest.json`, `docs/qa/agent-handoff/live-smoke-verification.json`, `docs/qa/agent-handoff/graphify-queries.json`
- **Korunan önceki Codex dosyaları:** Tüm Phase 2B kaynak kodları, `0005_weather_forecast.py`, testler, `.agents/skills/graphify/*`, `docs/qa/phase-2b/verification.json`, `docs/reports/PHASE_2B_REPORT.md`, `docs/reports/GITHUB_INITIAL_SETUP_REPORT.md`, `docs/qa/phase-2a/github-first-push-verification.json`

## 5. Çalıştırılan Önemli Komutlar ve Test Sonuçları

- **Ortam doğrulaması:** Python `3.12.16` (`.venv`), kilitli Node `24.22.3` (`.tools/node/node-v24.22.3-win-x64/node.exe`), kilitli pnpm `11.25.0`, uv `0.13.9`, Graphify `0.9.118` (`.tools/bin/graphify.exe`), Docker `29.9.3`, WSL `2`, PostgreSQL `17.11`, PostGIS `3.6.4`. (Not: Sistem PATH'inde ayrıca Node `v26.13.1` görüldü; proje komutları `.tools/node/node-v24.22.3-win-x64` sürümünü kullanır.)
- **Canlı smoke ve DB doğrulaması (bu oturum):** `10/10` HTTP 200 (`127.0.0.1:3000/`, `/health/live`, `/health/ready`, `/api/v1/weather/*`, `/api/v1/operations`, `/providers/readiness`, `/docs`), salt okunur DB kontrolü PASS, `scripts/science_db.py status` & `check` PASS (`0005_weather_forecast (head)`, `No new upgrade operations detected.`), sır/kişisel-yol/dosya-boyutu denetimi 0 bulgu.
- **Önceki oturum tam kalite paketi (Codex Phase 2B — bu oturumda yeniden çalıştırılmadı):** `19/19` Full kapısı PASS, `153` benzersiz Pytest, `5` Vitest, `1` Playwright, izole restore PASS (`docs/qa/phase-2b/verification.json`).

## 6. Migration, Çalışan Servisler ve Graphify Durumu

- **Migration:** `0005_weather_forecast (head)`, 0 şema drift, 18 `science` tablosu, 6 `operational` tablosu, mevcut PostgreSQL volume korundu (instance ID `7711700694114316326`, DB OID `16384`).
- **Çalışan servisler:** `afet360-db-1` (`127.0.0.1:55432->5432`, healthy), `api` (`127.0.0.1:8000`), `web` (`127.0.0.1:3000`), `worker` (aktif), `scheduler` (aktif). Otomatik toplama kapalı (`pilot_enabled=false`, `automatic_collection_enabled=false`, 0 weather/synthetic schedule).
- **Graphify:** Sürüm `0.9.118`, ortak graf `graphify-out/graph.json`, `137` izinli kaynak dosya, `1.065` düğüm, `2.654` ilişki (`2.479 EXTRACTED`, `175 INFERRED`), `75` topluluk, `0` hash uyuşmazlığı, `0` hassas eşleşme, yerel `vis-network-9.1.6.min.js` aktif.

## 7. Bilinen Teknik Sorunlar ve Bilimsel Açık Riskler

### Teknik riskler
- **30 Kasım 2026 Open-Meteo `icon_global` native grid geçişi:** Sağlayıcı dönen koordinatlar ve çözünürlük davranışı bu tarihten sonra yeniden doğrulanmalıdır.
- **Sistem PATH'inde Node `v26.13.1` bulunması:** Proje script'leri kilitli `.tools/node/node-v24.22.3-win-x64` ikilisini kullanır; manuel komutlarda kilitli Node/pnpm yolu tercih edilmelidir.
- **Graphify SQL parser uyarısı:** Kurulu AST 4 SQL dosyasında uyarı üretir; statik SQL DDL kenarları yerel incremental güncellemede korunmuştur.
- **Düşük öncelikli borçlar:** Favicon 404, worker/attempt otomatik retention politikasının henüz olmaması, eski Docker çıkış kodu 255 kök nedeninin açıklığı (`docs/RISK_REGISTER.md`).

### Bilimsel açık riskler
- **Canlı forecast as-of uygunsuzluğu (`as_of_eligible=false`):** Open-Meteo canlı yanıtı `forecast_initialized_at`, `forecast_issued_at`, `published_at` ve `available_at` sağlamaz; model eğitimi ve tarihsel backtesting için uygun değildir.
- **Güncel tazelik / kapsam ayrımı:** Pilot snapshot'lar `17:48 UTC` edinimlidir; zaman ilerledikçe ileri 72 saat kapsamı doğal olarak daralır (`18:09 UTC` itibarıyla `24/48/71`, tazelik `FRESH`).
- **NASA FIRMS ve VIIRS kapsama sınırı:** Sıcak nokta tespiti doğrulanmış yangın başlangıcı değildir; gözlem kapsamı bilinmeyen alanlar negatif etiket olamaz.
- **Arşiv, kalibrasyon ve sınır hakları:** Uzun-horizon NWP as-of arşivi, ikincil değişken kapsamı, Muğla resmî sınır lisansı ve gerçek model kalibrasyonu Phase 2E–Phase 4 kapılarındadır.

## 8. Kullanıcı Tercihleri ve Kalıcı Görev Dağılımı

- **Antigravity (Gemini 4 Neon High):** Backend (FastAPI), PostgreSQL/PostGIS, bilimsel veri modelleri, sağlayıcı adaptörleri (Open-Meteo, NASA FIRMS, AFAD, USGS), worker/scheduler, veri işleme/kalite, faz onaylı ML ve bilimsel hesaplama motorları, Docker/altyapı, testler, teknik dokümantasyon ve hata düzeltmeleri.
- **Codex:** Profesyonel UI/UX tasarımı, frontend geliştirme, landing page, dashboard, tasarım sistemi, animasyonlar, 3D dünya/globe, harita ve grafik görselleştirmeleri, premium UX, kritik mimari değerlendirmeler ve bağımsız kod denetimi.
- **Kesin kural:** Antigravity açık kullanıcı izni olmadan yeni görsel tasarım oluşturmaz ve mevcut frontend tasarımını değiştirmez. Repository `PRIVATE` olarak korunur.

## 9. Sonraki Ajanın Yapması Gerekenler ve Kullanıcı Onayı Bekleyen İşlemler

### Sonraki ajan (Antigravity — Phase 2C hazırlığı / Codex — denetim veya UI/UX)
1. Oturuma `docs/PROJECT_STATUS.md`, `docs/AGENT_HANDOFF.md`, `git status` ve son GitHub Actions durumu (`gh run list -L 3`) kontrolüyle başla.
2. Kullanıcı Phase 2C'yi onaylayıp `AFET360_NASA_FIRMS_MAP_KEY` tanımlamadan FIRMS API isteği veya Phase 2C kodlaması yapma.
3. Codex UI/UX veya bağımsız denetim için döndüğünde, mevcut backend/API sözleşmelerini (`docs/API_CONTRACTS.md`) ve ortak `graphify-out/` grafını doğrudan kullanabilir.

### Kullanıcı onayı / müdahalesi bekleyen işlemler
1. **NASA FIRMS `MAP_KEY` edinimi (Phase 2C ön koşulu):** Kullanıcı kendi e-posta adresiyle [NASA FIRMS MAP_KEY](https://firms.modaps.eosdis.nasa.gov/api/map_key/) sayfasından ücretsiz anahtar alıp yerel `.env` dosyasındaki `AFET360_NASA_FIRMS_MAP_KEY` alanına eklemeli ve API'yi yeniden başlatmalıdır.
2. **Phase 2C açık başlangıç onayı:** Phase 2C (`NASA FIRMS Wildfire Observation Intelligence`) başlatılması için açık kullanıcı talimatı beklenir.
3. **Opsiyonel:** Global Antigravity Graphify becerisi (`~/.gemini/config/skills/graphify/`) veya MCP sunucusu şu an kurulmamıştır (proje kapsamlı `.agents/` entegrasyonu yeterlidir); global kurulum istenirse ayrıca açık onay gerekir.
