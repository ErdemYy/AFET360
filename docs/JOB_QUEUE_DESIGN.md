# İş kuyruğu ve deneme geçmişi

| Kaynak durum | Olay | Hedef durum |
| --- | --- | --- |
| Yeni | Doğrulanmış enqueue | PENDING |
| PENDING veya RETRY_WAIT | Vade ve atomik claim | RUNNING |
| PENDING veya RETRY_WAIT | İptal | CANCELLED |
| RUNNING | Geçerli lease ile sonuç | SUCCEEDED |
| RUNNING | Geçici hata, timeout, rate limit, süresi dolan lease veya kontrollü kesinti ve deneme bütçesi | RETRY_WAIT |
| RUNNING | Kalıcı hata veya tükenen deneme bütçesi | FAILED |
| RUNNING | İptalin tamamlanması veya iptal talebinden sonra lease kaybı | CANCELLED |

Her claim artan deneme numarası, UUID lease token ve worker kimliği üretir. Scheduler ve worker transaction'ları PostgreSQL saatini kullanır. Claim, priority ve vade sırasındaki uygun satırı kilitler ve aynı transaction'da denemeyi açar. Heartbeat ve kapanış satırı yeniden kilitleyip token, durum ve lease süresini doğrular. İptal talebi kapanış transaction'ını kazanmışsa iptal sonuç yazımına üstün gelir. Terminal durumlar trigger ile sabittir.

Idempotency anahtarı SHA-256 ile saklanır. Benzersiz constraint, ilk kaydı belirler. Kanonik payload, sürüm ve iş ayarlarının digest'i aynıysa tekrar aynı ID'yi döndürür. Farklı istekte çelişki açık hata verir. Sonuç metadata'sı yalnız başarılı son durumda saklanır. Her deneme kendi terminal sonucu ve hata sınıfıyla izlenir.

Claim ve lease sorguları kısmi indeks kullanmaya uygun. Geçmiş sıralamasında oluşturma zamanı ve ID birlikte indeksli. Pilot kullanımda job/attempt kayıtları korunur. Hacim arttığında retention ve arşiv politikasının ayrıca tasarlanması gerekir. [Worker](WORKER_AND_SCHEDULER.md) · [Operasyon şeması](DATABASE_SCHEMA.md)
