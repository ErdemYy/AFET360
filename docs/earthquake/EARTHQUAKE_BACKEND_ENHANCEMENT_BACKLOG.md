# Deprem backend geliştirme devri

Atlas ve laboratuvarlardan gelen işler ayrı onayla Antigravity’ye devredilir. Bu liste scientific backend freeze süresince uygulama kapsamına alınmaz.

| Kapsam | Beklenen sözleşme ve kanıt |
| --- | --- |
| Atlas sorguları | Snapshot ile sınırlı bbox, derinlik ve sağlayıcı filtresi. Aynı filtreler için kesin toplam, deterministik sayfalama ve tam katalog zaman agregası. |
| Atlas görüntüleme | Yoğunluk agregası veya vector tile fizibilitesi. Ölçek, örnekleme, katman lisansı ve veri kapsamı görünür olmalı. |
| Gutenberg–Richter | Kalıcı Tinti–Mulargia sonucu, kohort, yöntem sürümü, örneklem ve kayıtlı belirsizlik. |
| Zamansal Mc | Eksik kohort/pencereleri kalıcılaştır. Zaman sınırları, eksik dönem ve örtüşme bilgisi. |
| Kümeler | Yaklaşık HDBSCAN çalışması ve yöntem sürümü. Bilimsel üye/gürültü geometrileri ve derinlik dağılımı, çalışma kimliği ve sayfalama. |
| Fay ilişkisi | Kümeye özgü 2B yüzey izi mesafesi ve ikinci kayıtlı null model. Hipotez, çoklu karşılaştırma ve belirsizlik korunur. |
| Arşiv kapsamı | Kalıcı olmayan analizler için izinli, idempotent içe aktarım denetimi. Arşiv özeti ve runtime sonucu ayrılır. |
| Artçı dizileri | Dizi kimliğine bağlı ve sayfalanabilir üye olayları, geometri, UTC olay zamanı, büyüklük, kayıtlı histogram ve pencere metadata’sı. Sisam örneklem farkı (184/186) ve arşiv kökeni doğrulanır. |
| Artçı model değerlendirmesi | Kapanış sözleşmesiyle doğrulanmış yarı-açık holdout, model–kohort–veri kesiti referansları, yöntem sürümü ve kayıtlı geçerlilik durumu. Tarihsel özet yerel değerlendirme kaydı olarak işaretlenmez. |
| Artçı belirsizlik ve ayrıştırma | Kayıtlı STAI duyarlılık çalışmaları, model eğrisinin kayıtlı ortak belirsizliği varsa ilgili çıktı, Ege dışı ayrıştırma arşiv kapsamı ve üyelik erişimi. |
| Çalışma zamanı geri yükleme | EQ-4/EQ-5 tam analiz ve üyelik payload’ları ile EQ-6 güncel yarı-açık holdout kayıtlarını kimlik, sürüm, sürüm özeti ve hak kanıtıyla teslim et. Sisam 184/186 farkı kaynak artefaktlardan çözülmeli. |
| Kalıcı yer hareketi sonuçları | EQ-7R exact GMM senaryo payload’larını güncel parametrik uzaklık, bilimsel durum, kaynak kesiti, haklar ve checksum ile teslim et. Eski EQ-6 kimlikleri otomatik yükseltilmez. |
| Tehlike çıktıları | İzinli ESHM20 ürün erişimi ve metadata ayrımı. Sayısal eğri, aşılma miktarı/birim, konum, referans zemin ve varsayım doğrulanırsa ayrı sözleşme. |
| Köken zinciri | Katalog kesiti ve uzlaştırma kaydı için açık edinim kimliği bağı. AOI ortaklığı, kesite ait edinim kanıtının yerine geçmez. |

Sorgu planı, indeks ve yük testi ile büyük bbox, pahalı toplam ve agregasyonların maliyetini sınırla. Parametre izin listesi, okuma rolleri, zaman aşımı ve istek bütçesi regresyonları gerekli. ISC katkılı veri ve türevleri `LOCAL_RESEARCH_ONLY` ve `PUBLIC_SERVING_FAIL_CLOSED_REQUIRED`. GEM için CC BY-SA 4.0 ve Copernicus pilotu için kaynak atfı korunur. [Atlas teknik devri](EARTHQUAKE_ATLAS_BACKEND_ENHANCEMENT_HANDOFF.md) · [Analiz kullanılabilirliği](EARTHQUAKE_ANALYSIS_AVAILABILITY.md)
