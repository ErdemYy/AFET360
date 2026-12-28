# EQ-8B Deprem Atlası teslimi

2 Aralık 2026 · **REVIEW_REQUIRED**. EQ-8A kullanıcının görsel kabulü, birleşik Windows Full 19/19 ve Draft PR #7 Review CI başarısıyla ACCEPTED/CLOSED. EQ-8C, EQ-8D, EQ-8E, EQ-8F ve EQ-9 NOT_STARTED. [EQ-8A kapanışı](EQ_8A_CLOSURE_REPORT.md) · [Kabul matrisi](EQ_8B_ACCEPTANCE_MATRIX.md)

## Çalışan adresler

- [Deprem Atlası](http://127.0.0.1:3019/earthquake/atlas)
- [Genel Bakış](http://127.0.0.1:3019/earthquake)
- [İzole FastAPI sağlığı](http://127.0.0.1:18087/health/ready)

Başlangıç backend freeze SHA'sı `0ad7dd10d52866acf09bddf8c080e9d808497d3d`. Deprem bilimsel paketleri, migration, donmuş OpenAPI, runtime ve veri arşivi korundu. Diğer üç çalışma ağacının HEAD değerleri eşleşti. 63 eski QA ekran görüntüsü ve 2 referans PNG'nin SHA-256 karşılaştırmasında fark yok. Harici bilimsel edinim yapılmadı. Wildfire edinimi PAUSED/REVIEW_REQUIRED, Cloud Real Pilot BLOCKED_AUTH/DEFERRED, WF-4B/4C/4D-PREP ACCEPTED/CLOSED. Otomatik dış toplama DISABLED. [Draft PR #7](https://github.com/ErdemYy/AFET360/pull/7)

## Atlas ve bilimsel kapsam

Atlas, Genel Bakış'ın marka, navigasyon ve koyu/açık tema bileşenlerini, Ana Harita'nın MapLibre, OpenFreeMap, ölçek, kamera, Terrarium ve nötr altlık davranışını paylaşır. Genel Bakış’taki bağlantı etkin snapshot’ı taşır. Genel Bakış’ın hafif AOI şeması korunur.

Kanonik olaylar ve GEM GAF-DB fayları GeoJSON GPU katmanlarıyla çizilir. AOI gerçek WGS84 sınır kutusudur. Nokta boyutu büyüklük, renk seçili lejantın özelliği, kalın çeper bilinmeyen büyüklük anlamına gelir. Görsel MapLibre kümeleri bilimsel küme analizi kapsamına girmez. Fay geometrisi, en yakın segment bilgisi ve CC BY-SA 4.0 atfı gerçek API kaynaklarına bağlıdır.

Kaynak uçları `capabilities`, `aois`, `historical/snapshots`, `reconciliation/runs`, `canonical-events`, kanonik detay, sağlayıcı eşleşmesi ve 2B fay yakınlığı, `provider-events` izinli USGS/EMSC, `faults/datasets`, `faults/geojson`, `faults/segments/{id}` ve segment provenansıdır. API uçları değişmedi. Next.js ara katmanı aynı origin ve loopback ile sınırlıdır. ISC ham kayıt isteği ve dışa aktarım rotası eklenmedi.

Muğla v2, Muğla v1 ve Ege snapshot üyelikleri 48.934, 43.872 ve 11.026. Bir başlatma sayfası 100 kayıt yükler. İleri sayfa gerçek next_offset kullanır, tarayıcı tek sorguda 1.500 kayıt tutar. API tarih, büyüklük, snapshot çalıştırması ve uzlaştırmayı filtreler. Derinlik, kaynak, bilinmeyen değer ve viewport filtresi yalnız yüklenen kayıtlara uygulanır. Filtreli tüm katalog eşleşme toplamı API’de mevcut değildir. Histogram yalnız yüklü kayıtları kullanır.

UTC tarihsel oynatmanın seek, adım, hız, duraklatma ve reset kontrolleri var. Azaltılmış harekette otomatik oynatma kapanır. Seçili olay ve fay için bir inceleyici gösterilir. Sağlayıcı büyüklük ölçekleri, kalite, sabit derinlik, gözlem belirsizliği ve 2B yüzey fay izi yakınlığı kaynak anlamıyla birlikte korunur. Kaynak sayısı bağımsız fiziksel olayları saymaz. Fay yakınlığı nedensellik göstermez. Bilimsel uyarılar yetenek endpoint'inden TR/EN olarak okunur.

**3B sınırı.** İzole backend gerçek Terrarium manifestinde `NOT_GENERATED` döndürdü. Bu oturumda gerçek 3B görüntü doğrulanamadı. 3B kontrolü yalnızca seçili AOI ile kesişen `DISPLAY_READY` varlığında açılır; büyüklük ve deprem derinliği yüzey kotuna dönüştürülmez. Arazi olmadığı durumda açık durum gösterilir.

[Tasarım karşılaştırması](../earthquake/EARTHQUAKE_ATLAS_VISUAL_CONSISTENCY.md) · [Mimari](../earthquake/EARTHQUAKE_ATLAS_ARCHITECTURE.md) · [Katmanlar](../earthquake/EARTHQUAKE_ATLAS_LAYER_CONTRACT.md) · [Tarihsel zaman](../earthquake/EARTHQUAKE_ATLAS_TEMPORAL_EXPLORATION.md) · [İnceleyici](../earthquake/EARTHQUAKE_ATLAS_INSPECTOR.md)

## Teknik doğrulama ve kanıt

Üretim derlemesi ve gerçek tarayıcı QA, izole EQ-7R runtime üzerinde gerçekleştirildi. Gerçek arşiv ve tarayıcı ağ fixture’ları ayrı yürütülür. Fiziksel mobil cihaz veya tam ekran okuyucu WCAG incelemesi bu kalite turunda çalıştırılmadı. Gerçek bilimsel model validasyonu EQ-0–EQ-7R kayıtlarında kalır. EQ-8B yazılım ve bilimsel sunum davranışını denetler.

Yerel Edge arşiv setinde dört canlı akış ve dört ağ/yanıt fixture akışı geçti. Atlas ve Genel Bakış aynı üretim sunucusunda açıldı. 1920, 1440, 1280, 768, 390 ve 320 px genişliklerde yatay taşma bulunmadı. Mobil filtre ve inceleyici Escape ile kapanıp odağı önceki denetime döndürdü. Gerçek 3B render ve genel tarihsel kurtarma artefaktı `NOT_RUN`. Atlas smoke ölçümünde sayfa hatası sıfır.

Birleşik Windows Full **19/19 PASS**. Aynı koşuda 262 Pytest, 18 Vitest ve izole platformda 3 Playwright geçti. Canlı arşiv gerektiren 8 tarayıcı testi Full dışında, gerçek EQ-7R runtime ile ayrı yürütüldü. Production build, strict TypeScript, ESLint, Ruff, mypy, recovery fixture, migration, Gitleaks, pnpm/uv audit ve Actionlint geçti. JS ve Python kilit denetimleri açık raporlamadı.

Yerel üretim ölçümü 1440 × 900 Edge. 20 ısınmış, sıralı 100 olay isteğinde p50 21 ms, p95 26 ms, sıkıştırma öncesi 74.449 bayt. FCP 964 ms, WebGL yüzeyi 1.363 ms, ilk olay sayfası 1.741 ms ve Ege snapshot geçişi 374 ms. İlk açılış ve snapshot geçişinde toplam yedi yerel API isteği, üç uzun görev ve gözlem anında 23 MiB JavaScript heap ölçüldü. Harita FPS ve fiziksel mobil bellek ölçümü yapılmadı.

Yerel ekran kanıtı dizini `.local/eq8b-review/`. `atlas-1920.png`, `atlas-1440.png`, `atlas-1280.png`, `atlas-768.png`, `atlas-390.png`, `atlas-320.png`, `atlas-event.png`, `atlas-fault.png`, `atlas-timeline.png`, `atlas-empty.png`, `atlas-mobile-filters.png`, `atlas-mobile-inspector.png`, `atlas-api-unavailable.png`, `atlas-cluster.png` ve `atlas-expanded.png`. Canlı haritada 50 olaylık görsel küme seçimi, seçimi temizleme ve haritayı genişletme ayrı olarak doğrulandı.

Graphify ortak grafı yerel AST artımı ve CSS import kanıtıyla güncellendi. Kapsam 329 girdi, 2.751 düğüm, 7.448 kenar, 160 topluluk. Harici semantik aktarım olmadı. SQL AST ayrıştırıcısının bulunmadığı mevcut araç sınırı sürüyor.

| Graphify çıktısı | SHA-256 |
| --- | --- |
| Kapsam manifesti sıralı kaynak girdileri | `738c6a1f9a47d09ef2db5a53a06af433a138ccc784afcb943c249700d087fcd5` |
| Tam manifest.json | `938052fe63eb5a58eea9b5fea3709083446cb6825c3b64ef0e4dd2580e383403` |
| graph.json | `3e73b97fc95d3eea3e2bb85375ce1cb2b6dec4135871690c35869aadf06c87b8` |

Atlas uygulama commit'i `2664417424e20170813de6d8148126cc6fb1bc86` mevcut Draft PR #7'ye fast-forward gönderildi. Bu SHA üzerinde GitHub Review CI başarıyla tamamlandı. İnceleme branch'inin son kontrolleri Draft PR #7 üzerinden izlenir. Main merge yapılmadı. [Atlas Review CI](https://github.com/ErdemYy/AFET360/actions/runs/46876580830) · [Draft PR #7 kontrolleri](https://github.com/ErdemYy/AFET360/pull/7/checks)

## Manuel inceleme ve servisler

Atlası açın. Snapshot seçiciden Muğla v2 ve Ege v1 arasında geçin. Sonraki 100 olayı yükleyin, görünümün kısmi etiketini kontrol edin. Olay ve fay listelerinden birer seçim yapıp inceleyiciyi açın. Filtreyi temizleyin, görünüm modunu değiştirin ve tarihsel oynatmayı deneyin. Küçük pencerede filtre ve inceleyici alt panellerini Escape ile kapatın.

Sunucular loopback üzerinde açık bırakıldı. Oturum yeniden açıldığında mevcut yerel arşiv izole PostGIS'e tekrar yüklendi. Üç snapshot üyelik sayısı eşleşti ve sekiz Playwright testi üretim derlemesinde tekrar geçti. Üretim frontend'i için apps/web dizininde `AFET360_EARTHQUAKE_API_URL` ve `AFET360_WEB_API_BASE_URL` değerlerine `http://127.0.0.1:18087` verin, `AFET360_QUALITY_BUILD=1` ile `pnpm exec next start --hostname 127.0.0.1 --port 3019` çalıştırın. API çalışma komutu repo kökünden `earthquake_runtime.py serve`. Ön plandaki süreçleri Ctrl+C ile kapatın. Arka plandaki bu oturumda yalnızca 3019 ve 18087 loopback süreç kimliklerini doğrulayıp durdurun. Deprem PostGIS durdurma için önceki EQ-8A komutları geçerlidir. [Runtime komutları](EQ_8A_REPORT.md#çalıştırma-ve-manuel-kabul) · [EQ-8C fizibilitesi](../earthquake/EQ_8C_FEASIBILITY.md)
