# Deprem frontend API entegrasyonu

Tarayıcı `GET /api/earthquake/overview` üzerinden kendi origin'ine bağlanır. Next Route Handler sabit bir uç listesiyle salt okunur EQ-7R FastAPI'ye erişir. `AFET360_EARTHQUAKE_API_URL` yalnızca sunucu tarafındadır. Var olan loopback URL doğrulaması ve Host kontrolü kullanılır. Origin dışındaki tarayıcı çağrıları reddedilir ve yanıt `private, no-store` ile işaretlenir. İstemci linki ya da sorgu parametresi API hedefini belirleyemez.

| Uç | Arayüzde kullanılan veri |
| --- | --- |
| `/capabilities` | Varsayılan katalog, durumlar, kaynak kapıları, TR/EN uyarılar |
| `/status` | Phase 2D AFAD erişim koşulu |
| `/aois` | Sürüm, geçerlilik, köken ve coğrafi sınırlar |
| `/historical/readiness` | Uzlaştırma hazırlığı ve çalıştırma sayısı |
| `/historical/snapshots` | AOI edinim sicili, ürün, atıf, edinim ve arşiv kesim zamanı |
| `/providers/readiness` | Sağlayıcı ürünü, TLS, lisans kaydı ve atıf |
| `/faults/readiness` | Fay kaynak lisansı ve yerel veri seti/segment sayıları |
| `/hazard/readiness` | ESHM20 DOI kapısı, GMM sürümü ve PSHA fizibilitesi |
| `/reconciliation/runs` | Snapshot etiketiyle filtrelenen kanonik üyelik, uzlaştırma kimliği, algoritma, SHA-256 |
| `/analytics/runs` | Etikete bağlı analiz kohortu, AOI, kapsam, eşik, örnek sayısı |
| `/analytics/completeness` | Analiz kimliğine bağlı Mc tahmini, geçerlilik, sansür, örnek ve belirsizlik |

OpenAPI 3.1, yöntem ve sorgu parametrelerini makineyle doğrular. EQ-7R sözleşmesindeki genel nesne yanıtları için frontend Zod şeması gerekli alanları ve bilimsel bayrakları doğrular. Sunucuda Zod kullanılmayan alanları çıkarır. Tarayıcı aynı özet nesneyi ikinci kez doğrular. Birleşimde snapshot etiketi ve Mc kaydı için analiz kimliği, AOI ve büyüklük grubu eşleştirilir. Ham, normalize arşiv payload'ları ve kayıt düzeyi eşleştirme kanıtları özet arayüzüne girmez.

Sunucunun 7 saniyelik bütçesi upstream isteklerine ortak uygulanır. Tarayıcı her istek için 9 saniye ayırır. Sunucu isteği biterken bekleyen istekleri, tarayıcı sayfa kapanırken veya bağlantı kesilirken kendi isteğini iptal eder. Geçici ağ/503/429 hatasında tarayıcı 400 ms arayla en çok bir otomatik deneme yapar. Geçersiz yanıt, timeout ve offline ayrı yorumlanır. Son doğrulanan veri yalnızca açık sekmenin belleğinde tutulur ve bağlantı kaybı varsa önceki görünüm olarak işaretlenir. Arayüzde canlı yenileme döngüsü yoktur.

Edinim listesi kanonik snapshot etiketi vermediği için kesim değeri AOI arşiv kesimi olarak etiketlenir. İlk 100 edinim kaydı sayfalanmışsa veya aynı AOI'de birden fazla kesim zamanı varsa kesim boş gösterilir. Kapsam, seçili `analytics/runs` kohortunun zaman aralığıdır. Geniş katalogdaki tüm fiziksel olayların zaman kapsamı ve snapshot'a özgü edinim kesimi ayrı API alanları gerektirir.

[OpenAPI](contracts/earthquake_openapi_eq7.json) · [Şemalar](../../apps/web/lib/earthquake.ts) · [Ara katman](../../apps/web/app/api/earthquake/overview/route.ts) · [Sözleşme testleri](../../apps/web/lib/earthquake.test.ts)
