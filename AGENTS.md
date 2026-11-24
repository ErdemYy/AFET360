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
