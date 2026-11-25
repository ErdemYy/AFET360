# Deprem katalog entegrasyonu

AFAD Event Service ve USGS FDSN farklı otoritelerdir. AFAD'da açık HTTPS JSON erişimine yönelik TLS'li metadata probu ve izole parser testleri kullanılır. Hak belirsizliğinde gerçek katalog içeriği kalıcı saklanmaz ve API'ye açılmaz. USGS pilotu yalnız USGS NEIC kataloğunda `catalog=us`, `net=us` ve USGS kaynak ID şartlarını karşılayan kayıtları atıfla işler. ComCat katkıcı hakları ayrı değerlendirilir. [Phase 2D hak ve kabul kaydı](reports/PHASE_2D_REPORT.md)

Deprem oluş zamanı ve kaynak güncelleme saati ayrı UTC alanlarıdır. AFAD servisi UTC bildirir ve fixture'da UTC offset dönüşümü doğrulanır. USGS `updated` revizyon zamanı olarak korunur. Bilinmeyen yayın/erişim zamanı null ve `as_of_eligible=false` kalır. Derinlik km olarak kendi alanındadır. Geometri WGS84 noktadır ve koordinat sırası lon/lat. `mww`, `ML`, `mb` gibi kodlar korunur. Belirsizlik sunulmadığında değer null kalır.

Bir girdinin kimliği sağlayıcı, dış ID ve normalize içerik revizyonundan oluşur. İçerik değişikliği immutable yeni SourceRevision, ProvenanceRecord ve nokta üretir. Replay aynı revizyonu kullanır. Güncel API projeksiyonu sağlayıcı update zamanına göre seçilir. Eş isimli veya yakın iki sağlayıcı kaydı birleştirilmez. Sınırlı sorgudan kaybolma, silme kanıtı sayılmaz.

Tek seferlik yerel USGS komutu aynı pilotu yeniden çağırdığında önceki job kimliğini kullanır. Lease denetimi ve aynı transaction içinde yayın, eş iş ve worker kesintisini yönetir. Araştırma kaydı `official_warning=false` taşır. [İşletim](OPERATIONAL_RUNBOOK.md) · [API](API_CONTRACTS.md)
