# AFET360 çalışma kuralları

- Başlangıçta [durumu](docs/PROJECT_STATUS.md), yol haritasını ve Git çalışma ağacını incele. Kullanıcı açıkça onaylamadan sonraki phase'e geçme. İlgisiz dosyalara ve diğer projelere dokunma, kabul edilmiş davranışı koru.
- Türkçe kullanıcı belgeleri yaz. Kod ve teknik tanımlayıcılar İngilizce olsun. Amaca uygun küçük değişiklikler yap ve hedefli testleri çalıştır. Yüksek riskli değişikliklerde ilgili entegrasyon ve regresyon testlerini çalıştır. Çalıştırılmayan kontrolleri ayrı raporla.
- [Bilimsel sınırları](docs/SCIENTIFIC_BOUNDARIES.md) uygula. Kaynak, zaman, geçerlilik, sürüm, kalite ve belirsizlik metadata'sı zorunludur. Resmî uyarı ile araştırma çıktısı ayrı kalır. Bilimsel doğrulama yazılım testlerinden ayrı raporlanır.
- Ham veriyi, sırları, kişisel verileri, hassas logları, model ağırlıklarını ve geçici çıktıları Git'e veya Graphify girdilerine alma. Global yapılandırma değişiklikleri, push, public repo ve harici deployment açık onay gerektirir.
- Graphify kurulu ve güvenli bir graf mevcutsa mimari sorgulara ilgili graf raporuyla başla. Grafın kapsadığı Git durumunu kontrol et ve kritik kararları gerçek dosyalarda doğrula. Kabul edilmiş her phase sonrasında [Graphify iş akışına](docs/GRAPHIFY_WORKFLOW.md) göre grafı güncelle.
- Kullanıcı doğrulaması gereken noktaları ve gerçek test sonuçlarını her phase raporuna kaydet. Durumlar ACCEPTED, CLOSED, BLOCKED ve REVIEW_REQUIRED olarak [geliştirme protokolünde](docs/DEVELOPMENT_PROTOCOL.md) tanımlıdır.

## Graphify

- Mimari sorgularda güncel ve kapsamı doğrulanmış grafı önce sorgula. İlişki için `graphify path`, kavram için `graphify explain` kullan. Windows'ta CLI yolu `.tools/bin/graphify.exe`. Kritik sonuçları belgelerden ve gerçek kaynak kodundan doğrula.
- Her kabul edilen faz sonunda kapsam ve kaynak hash'lerini kontrol et. Değişen içerik için desteklenen incremental yöntemi uygula. Markdown ve AST kapsam farkları [iş akışında](docs/GRAPHIFY_WORKFLOW.md) açıklanır. Gereksiz tam tarama, watcher, hook veya arka plan servisi kurma.
- `.graphifyignore` kapsamını denetle. Sırlar, kişisel veri ve yerel çıktı daima hariçtir. Harici sağlayıcı, Cloud ve aktarım ayrı açık onay gerektirir. Gerekli QA raporunda grafın kapsamı ve doğrulama sonucu yer alır.

## Kalite kapısı

- Küçük değişiklikte uygun Quick veya hedefli test seç. Faz kabulü için gerekli Full, Integration ve Security sonuçlarını gerçek kapsam ve çalıştırılmamış kontrollerle raporla. Recovery testleri izole DB kullanır. [Kalite kapıları](docs/QUALITY_GATES.md)

## Ortak ajan iş akışı ve görev dağılımı

- Bu dosya hem Codex hem Google Antigravity için ortak proje kural kaynağıdır. Antigravity çalışma alanı kuralları `.agents/rules/afet360-workflow.md` ve `.agents/rules/graphify.md` dosyalarındadır; her iki ajan `.agents/skills/graphify/` becerisini ve aynı `graphify-out/` grafını paylaşır.
- Her oturum başında `docs/AGENT_HANDOFF.md` ve `docs/PROJECT_STATUS.md` incelenir; her oturum sonunda `docs/AGENT_HANDOFF.md` sır veya kişisel bilgi içermeden güncellenir. Önceki ajanın çalışması, Git geçmişi, veritabanı volume'u ve kabul edilmiş mimari korunur.
- **Antigravity (Gemini 4 Neon High)** birincil sorumluluğu: backend (FastAPI), PostgreSQL/PostGIS, bilimsel veri modelleri, veri sağlayıcı adaptörleri (Open-Meteo, NASA FIRMS, AFAD, USGS), worker/scheduler, veri işleme/kalite, ilgili faz onayıyla ML ve bilimsel hesaplama motorları, Docker/altyapı, testler, teknik dokümantasyon ve hata düzeltmeleri.
- **Codex** birincil sorumluluğu: profesyonel UI/UX tasarımı, frontend geliştirme, landing page, dashboard, tasarım sistemi, animasyonlar, 3D/harita ve grafik görselleştirmeleri, kritik mimari değerlendirme ve bağımsız kod denetimi. Antigravity açık kullanıcı izni olmadan yeni görsel tasarım oluşturmaz ve mevcut frontend tasarımını değiştirmez.
