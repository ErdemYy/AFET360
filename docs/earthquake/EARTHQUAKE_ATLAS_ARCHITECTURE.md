# Deprem atlası mimarisi

Atlas ve Genel Bakış aynı marka, navigasyon, tema, dil ve hareket tercihlerine bağlıdır. Genel Bakış seçili snapshot kimliğini Atlas’a taşır. Koordinat şeması Genel Bakış içinde WebGL yükü olmadan kalır.

Ortak MapView, MapLibre worker, vektör stiller, ölçek, kamera, nötr altlık ve Terrarium kaynağını sağlar. Atlas, olay, fay, görsel küme ve seçim katmanlarını aynı örneğe ekler. AOI değiştiğinde kamera gerçek sınır kutusuna oturur. Sismisite çalışması yoksa uzlaştırma kaydı ve donmuş EQ-7R kesit–AOI eşlemesi, API’deki gerçek AOI kaydını bağlar. Sayfa kapanırken örnek, dinleyiciler, sorgular ve oynatma zamanlayıcısı sona erer.

Next.js ara katmanı donmuş OpenAPI yollarının izinli alt kümesini sunar. Sunucu loopback API ile çalışır. İstek parametreleri ve gerekli yanıt alanları doğrulanır. Araştırma verisi özel no-store yanıtlarıyla aynı origin üzerinden alınır. Ayrı halka açık yayın, CORS genişletmesi veya dışa aktarım kullanılmaz.

[Rota](../../apps/web/app/earthquake/atlas/page.tsx) · [Ortak navigasyon](../../apps/web/app/earthquake/research-nav.tsx) · [OpenAPI](contracts/earthquake_openapi_eq7.json)
