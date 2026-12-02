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

Sorgu planı, indeks ve yük testi ile büyük bbox, pahalı toplam ve agregasyonların maliyetini sınırla. Parametre izin listesi, okuma rolleri, zaman aşımı ve istek bütçesi regresyonları gerekli. ISC katkılı veri ve türevleri `LOCAL_RESEARCH_ONLY` ve `PUBLIC_SERVING_FAIL_CLOSED_REQUIRED`. GEM için CC BY-SA 4.0 ve Copernicus pilotu için kaynak atfı korunur. [Atlas teknik devri](EARTHQUAKE_ATLAS_BACKEND_ENHANCEMENT_HANDOFF.md) · [Analiz kullanılabilirliği](EARTHQUAKE_ANALYSIS_AVAILABILITY.md)
