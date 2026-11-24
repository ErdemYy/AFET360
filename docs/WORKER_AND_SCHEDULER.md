# Worker ve scheduler işletim modeli

Worker eşzamanlı olarak bir handler çalıştırır. `POLL_SECONDS` 0,5 saniye ve `LEASE_SECONDS` 10 saniyedir. Boşta heartbeat yaklaşık 1 saniyede bir, aktif işte lease izleme sırasında yenilenir. 6 saniyeyi aşan son heartbeat stale sayılır. PostgreSQL erişim hatasında bekleme 1, 2, 4 saniyeye çıkar ve 4 saniyede kalır. Başarılı tur beklemeyi normal değere çeker.

Retry, exponential backoff, en çok %25 jitter ve 60 saniye tavan kullanır. TRANSIENT, RATE_LIMITED ve TIMEOUT bütçe dolana kadar tekrar edilir. Retry-After alt sınırı sözleşmede üst tavanla uygulanır. PERMANENT, VALIDATION_ERROR, CONFIGURATION_ERROR ve UNKNOWN işi kapatır. Hata özeti sabit sınıflandırma metninden gelir.

Sıralama ve lease DB saatiyle, proses içi timeout ve kapanış monotonic saatle ölçülür. Scheduler UTC interval slotlarını saklar. Kaçan slotları son vadesi gelen tek çalışmaya birleştirir. Slot anahtarı DB benzersizliği altında tekrarları engeller. DB saati geriye kayarsa çalışma vadesine kadar bekler. İleri sıçrama lease'i erken sona erdirebilir ve kaçan slotları birleştirir. Yerel saat senkronizasyonu üretim ön koşulu olarak ayrıca ele alınır.

İptal ve timeout, kontrolü event loop'a veren asenkron sentetik handler'ı durdurur. Bloklayan yerel kod, iptali yutan handler veya harici yan etki gelecekte ayrı izolasyon ister. Bu durumda lease fencing sonuç kaydını engelleyebilir. İşlemin dışarıda durduğu varsayılmaz. Kontrollü stop yeni claim almaz. Mevcut işe 5 saniye tanır ve gerekirse denemeyi INTERRUPTED olarak kapatır. Süreç zorla kesilirse lease süresi dolunca diğer işçi işi toparlar.

Worker ve scheduler JSON olayları UTC zaman, bileşen, olay, job/correlation/worker/provider ID, deneme, süre ve izinli hata sınıfını taşır. Servis komutu her süreç için 1 MB aktif operasyon logu ve iki yedek dosya kullanır. [İş kuyruğu](JOB_QUEUE_DESIGN.md) · [Komutlar](OPERATIONAL_RUNBOOK.md)
