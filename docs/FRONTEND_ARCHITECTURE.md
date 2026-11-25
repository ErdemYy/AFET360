# Phase 3B frontend mimarisi

`/` Next.js App Router araştırma çalışma alanı, `/system` önceki yerel sistem tanılama ekranıdır. Aktif mod URL sorgusundan doğrulanır ve tarayıcı geçmişine yazılır. Kullanıcı tercihleri yerel depoda tip denetiminden geçer.

`apps/web/app/workspace/` altında katalog sayfalaması, istek ömrü, MapLibre lifecycle, kontroller, veri inceleme, envanter ve yerelleştirme ayrılır. MapLibre istemcide dinamik yüklenir. Worker Turbopack tarafından aynı origin'e hash'li varlık olarak çıkarılır. Tema stili değişirken kamera ve seçili kayıt React durumunda kalır. ResizeObserver panel değişimlerinde canvas'ı yeniler. GeoJSON kayıt kimliği harita kaynağında promote edilir. Tıklamada termal, sismik ve meteorolojik noktalar gridden önce değerlendirilir.

Frontend yalnız sabit salt okunur yolları `/api/research/` ile okur. Sunucu yalnız yerel HTTP FastAPI origin'ine çıkar, yönlendirme izlemez, sorgu anahtarlarını doğrular ve hata gövdelerini redakte eder. Arşiv manifesti ayrı, ham gövde izinleri DB katmanında mevcut biçimiyle kalır. Bilimsel türlerde tanımlı generated sözleşme tipleri, örneğin BoundingBox, CoverageStatus ve SourceRevision, kullanılabilir uçlarda paylaşılır. Dinamik GeoJSON özellikleri `unknown` üzerinden kullanılacak alana daraltılır. [Mekânsal API](GEOSPATIAL_API.md) · [Harita katmanı sözleşmeleri](MAP_LAYER_CONTRACTS.md)
