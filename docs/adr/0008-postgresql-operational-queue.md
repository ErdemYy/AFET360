# ADR 0008 — PostgreSQL operasyonel iş kuyruğu

**Durum** Phase 1C incelemesinde.

İş, deneme, zamanlayıcı, süreç ve sağlayıcı kayıtları ayrı `operational` şemasında tutulur. PostgreSQL zaten yerel altyapıda bulunuyor. Kısa transaction içindeki `FOR UPDATE SKIP LOCKED`, benzersiz anahtar ve lease süreli kaydıyla iş dağıtımı mümkün. Sonuç ve kapanış aynı transaction'da kalıcı olur. API yalnız kısıtlı görünümlere erişir.

Worker ve scheduler FastAPI'den ayrı Python süreçleridir. İşçi başına bir aktif iş ve bir DB bağlantısı vardır. İşler en az bir kez çalışabilir. Eski token veya süresi dolmuş lease sonuç yazamaz. Dış yan etki eklenirse iş kimliğiyle idempotency ve ayrı teslim stratejisi gerekir.

Redis Streams ve diğer broker'lar ayrı servis, izleme, kurtarma ve DB ile broker arasında tutarlılık kararları gerektirir. Yerel yük ölçümleri bu bağımlılığı gerektirmiyor. Bağlantı bütçesi, kilitler veya zamanlama gecikmesi ölçülebilir kabul sınırını aşarsa yeniden değerlendirilir. [Queue modeli](../JOB_QUEUE_DESIGN.md) · [PostgreSQL 17 SELECT](https://www.postgresql.org/docs/17/sql-select.html#SQL-FOR-UPDATE-SHARE)
