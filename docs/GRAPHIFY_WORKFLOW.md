# Graphify iş akışı

Graphify `0.9.118`, `graphifyy==0.9.118` olarak uv ile AFET360'ın yok sayılan `.tools` ağacına kuruldu. Windows çalıştırılabilir dosyası `.tools/bin/graphify.exe`. Python ortamı, cache ve CLI proje kapsamındadır. CLI sorguları için Graphify paketinin bildirdiği anyio gereksinimi yerel araç ortamına eklendi. MCP servisi başlatılmadı. Global Codex dosyalarıyla bağlantısızdır.

`graphify install --project --platform codex`, bu sürümde `.codex/skills/graphify/SKILL.md` ve referansları oluşturdu. Codex'in proje keşif yolu olan `.agents/skills/graphify/` altına taşındı ve yerel Windows CLI yolu eklendi. Kurulumun AGENTS bölümünü AFET360 kurallarına uyarladık. Üreticinin eklediği `.codex/hooks.json` bu aşamada kaldırıldı. Watch, Git hook, arka plan servisi ve Cloud kapalı tutulur.

## Kapsam

İlk graf 32 dosyalık Phase 0 manifestini temel alır. `.env.example`, `.gitignore` ve kullanıcıya özgü makine yolu içeren Phase 0 raporu kapsam dışıdır. `.graphifyignore` ilk 29 teknik Markdown dosyasını açıkça listeler. Kapsamı yeni faz içeriği için bilinçli genişlet. Sırlar, kimlik ve oturum bilgisi, ham veri, raster, model, volume, cache, ortam, rapor/QA ve graf çıktıları hariç kalır. Symlink izleme kullanılmaz.

İlk graf yerelde başlık, teknik ad, Markdown atfı ve belgelerdeki faz ön koşullarından çıkarıldı. Seçilmiş yorum ilişkileri INFERRED olarak etiketlendi. Graphify'ın kurulu sürümündeki build ve export işlevleri JSON ve rapor üretir. HTML yerel CLI ile dışa aktarılır. Graphify'ın HTML'deki uzak script adresi, npm arşiv bütünlüğü doğrulanan yerel vis-network 9.1.6 dosyasına yönlendirildi. İlk çıkarım uzaktaki LLM, Graphify Cloud, üçüncü taraf API anahtarı veya otomatik semantik sağlayıcı kullanmadı.

## Sorgu ve güncelleme

```powershell
$graphify = '.\.tools\bin\graphify.exe'
& $graphify --version
& $graphify query "Hazard Forecasting Engine ve NASA FIRMS" --budget 800
& $graphify explain "MapLibre" --graph graphify-out/graph.json
& $graphify path "Phase 4 — Wildfire Risk Forecasting" "Phase 2 — Real Data Source Integration" --graph graphify-out/graph.json
& $graphify --help
& $graphify check-update .
```

Sorgudan önce `graphify-out/GRAPH_REPORT.md` ve kapsam manifestindeki dosya hash'lerini incele. Kritik bulguyu belgede ve ileride gerçek kodda doğrula. İncelenen graph kaydı eski veya kapsam dışıysa kritik karar için güncel kaynak kullanılır. EXTRACTED doğrudan belge kanıtı, INFERRED yorum ilişkisi taşır.

Her kabul edilen geliştirme fazı sonunda kapsam ve hash değişikliğini denetle. `graphify update .` yerel AST ile kod güncellemesidir. Markdown değişikliğinde onaylı Codex oturumunda dar kapsamlı `$graphify . --update` veya ilk grafın yerel üretimi için `.tools/phase-0b/build-doc-graph.py` kullanılabilir. Yeni bir yerel Codex app-server oturumunda `skills/list` çağrısı skill'i `repo` kapsamında ve etkin olarak buldu. Mevcut oturumun skill listesi kurulumdan önce açıldığı için AFET360 kökünde yeni oturum kullan. Semantik kullanımda sağlayıcı ve giriş kapsamını önce doğrula. Yalnız ilgili dosyalar değiştiyse incremental güncelleme seçilir. Faz teslimi, gerekiyorsa graf kapsamı ve QA yolunu kaydeder. [Codex skill keşfi](https://learn.chatgpt.com/docs/build-skills) · [Graphify upstream](https://github.com/Graphify-Labs/graphify) · [Kurulum ve kontroller](reports/PHASE_0B_REPORT.md)

Phase 1A'da izin listesine seçili API ve web kaynakları eklendi. Yerel `graphify update .` AST artımını mevcut dokümantasyon grafıyla birleştirir. `.env`, `.local`, lockfile, test/QA, derleme çıktısı ve diğer araç verileri hariçtir. Graf birleştirildikten sonra yerel HTML script referansı korunur.

Phase 1B yerel AST artımına bilimsel modül, migration ve sözleşme araçları girer. Eklenen veya değişen teknik Markdown bölümleri, statik SQL nesneleri ve JSON Schema kataloğu yerel dosyalardan çıkarılır. Kapsam manifesti kaynak dosya hash'lerini ve graph node kapsamasını kaydeder. Testler, örnek payload, QA, yerel şifre ve DB bağlantısı tarama dışıdır.

Phase 1C izin listesi operasyonel modül, provisioning aracı, migration ve teknik belgeleri kapsar. AST artımı ve yerel statik başlık/DDL ilişkileri, QA, benchmark, sır ve geçici DB çıktılarından ayrı tutulur. [Operasyon mimarisi](OPERATIONAL_ARCHITECTURE.md)

Phase 1D kapsamı kalite runner, güvenlik ve recovery araçları, normalize edilmiş teknik belgeler ve CI workflow metadata’sını içerir. Sır ve Graphify kanıtları, test snapshot’ları ve yedekler dahil edilmez. [CI](CI_CD.md)

Phase 2A kapsamı provider probe ve readiness modülleri, migration, erişim belgeleri ve ADR’yi içerir. Gerçek environment, ham prob yanıtı, QA özeti, eski kişisel yol içeren raporlar, graf ve bakım dosyaları Git/Graphify girişinden ayrı tutulur.

## Phase 2B ve Google Antigravity entegrasyonu

Phase 2B kapsamına Open-Meteo adaptörü, meteorolojik katalog/depolama/API modülleri, `0005_weather_forecast.py` migration'ı ile `docs/OPEN_METEO_INTEGRATION.md` ve `docs/METEOROLOGICAL_DATA_MODEL.md` eklendi. Ham Open-Meteo yanıtları yerel PostgreSQL makbuzlarında kalır; Git ve Graphify kapsamı dışındadır.

Graphify `0.9.118` sürümünün `graphify/install.py` incelemesi iki kritik davranış gösterdi:
- `graphify antigravity install` (proje bayraksız) kullanıcı düzeyinde global `~/.gemini/config/skills/graphify/SKILL.md` dosyasını yazar; yetkisiz global yapılandırma değişikliği kuralı nedeniyle çalıştırılmadı.
- `graphify antigravity install --project` ise `.agents/skills/graphify/SKILL.md` dosyasını üzerine yazar ve bu sürümde Windows yeniden eşlemesini atlayarak mevcut Codex/AFET360 özelleştirmesini ezer.

Bu nedenle AFET360'ta proje kapsamlı ve çift ajan uyumlu kurulum uygulandı:
- Codex tarafından yerleştirilen `.agents/skills/graphify/` (`SKILL.md`, `references/`, `.graphify_version`) aynen korundu; Antigravity bu beceriyi `.agents/skills/` keşif kökünden doğrudan ve değişiklik gerektirmeden keşfetti.
- Antigravity'nin her oturumda ortak grafı sorgulaması için resmî `antigravity-rules.md` şablonu yerel Windows CLI yoluna (`.tools/bin/graphify.exe`) ve no-MCP/no-Cloud politikasına uyarlanarak `.agents/rules/graphify.md` oluşturuldu.
- İkinci bir graf oluşturulmadı; Codex ve Antigravity aynı `graphify-out/graph.json`, `GRAPH_REPORT.md` ve `scope-manifest.json` çıktılarını paylaşır. MCP sunucusu, watch, Git hook ve Graphify Cloud kapalı tutulur. `.agents/` dizini `.graphifyignore` kapsamında graf girdilerinin dışında kalır; Git tarafından sürüm kontrolünde izlenir.

Phase 2D–2F teknik belgeleri, deprem ve tarihsel pilot betikleri ve eklemeli migration kaynağı izin listesine girer. Referans poligon, ham arşiv, operasyon logları ve QA paketleri yerel hariç kapsamda kalır. Yerel AST artımı ve kapsam hash denetimi ortak Codex/Antigravity grafını korur.

## Phase 3A mekânsal kapsam

Coğrafi rota, PostGIS sorguları, grid CLI, immutable DDL ve teknik sözleşmeler yerel artımlı kapsam içindedir. Kabul edilen geometri, türetilmiş koordinatlar, QA ve yedekler Graphify girişinden hariçtir. Eski AST ve statik belge kanıtı korunur. Sürüm bağlamı ve dosya hash'leri kapsam manifestinde tutulur.
