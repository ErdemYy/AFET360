# Operasyonel mimari

Phase 1C, yerel PostgreSQL üzerindeki işleri FastAPI'den bağımsız worker ve scheduler ile çalıştırır. Scheduler interval kayıtlarını işler, worker uygun bir işi atomik olarak sahiplenir ve sınıflandırılmış sonucu deneme geçmişiyle birlikte yazar. FastAPI beş salt okunur tanılama ucu sunar. Platform Foundation aynı tanılama ekranını kullanır.

| Güven sınırı | Erişim |
| --- | --- |
| FastAPI yerel rolü | Dört operasyonel görünümde SELECT. Mevcut bilimsel izinler korunur. |
| Operasyonel worker, scheduler ve yerel CLI | Ayrı, yönetim yetkisiz rol. Operasyonel tablolarda gereken SELECT, INSERT ve sütun bazlı UPDATE. Bilimsel şemada grant bulunmaz. |
| Migration ve yerel rol kurulumu | Geliştirme yöneticisi. Runtime süreçlerinden ayrı komutlar. |
| Provider adapter | Yalnız sabit kayıtlı ve açıkça etkinleştirilmiş sentetik handler. |

Bilimsel kayıt, dış sağlayıcı, gerçek uyarı ve model çıktıları bu operasyonel durum modelinden ayrıdır. [Karar](adr/0008-postgresql-operational-queue.md) · [Kuyruk](JOB_QUEUE_DESIGN.md) · [Çalıştırma](OPERATIONAL_RUNBOOK.md)
