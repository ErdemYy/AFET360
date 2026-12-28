# EQ-8C inceleme teslimi

**2 Aralık 2026 · REVIEW_REQUIRED**. EQ-8B teknik inceleme maddeleri ele alındı ve kullanıcı görsel onayı bekleniyor. EQ-8D–EQ-8F ve EQ-9 **NOT_STARTED**.

## Çalışan inceleme ortamı

- [Deprem Atlası](http://127.0.0.1:3021/earthquake/atlas?snapshot=eq4-mugla-offshore-lowmag-v2)
- [Sismisite Laboratuvarı](http://127.0.0.1:3021/earthquake/seismicity)
- [Mekânsal Kümelendirme](http://127.0.0.1:3021/earthquake/clustering)
- [İzole API hazır olma kontrolü](http://127.0.0.1:18087/health/ready)

Atlas’ta 3B düğmesi Muğla pilot DSM kapsamına odaklanır. Eğim, bakı, gölgeleme ve yükseklik COG’ları doğrulandı. Tarayıcı Terrarium PNG aldı ve Copernicus atfıyla 3B görüntüyü kaydetti. Atlas kapsam bildirimi yalnız yüklenen kayıtların harita, zaman çizelgesi ve yerel filtrelere dahil olduğunu açıklar. Geniş sorguların sunucu filtreleri, toplam ve görselleştirme agregaları bağımsız teknik devirdedir. [EQ-8B kapanış incelemesi](EQ_8B_CLOSURE_REPORT.md) · [Atlas backend devri](../earthquake/EARTHQUAKE_ATLAS_BACKEND_ENHANCEMENT_HANDOFF.md)

## Canlı bilimsel sonuçlar

- Muğla açıkları düşük büyüklük v2 çalışması `ML_FAMILY` için 39.907 uygun kayıt içeriyor. Görünen koşullu Aki–Utsu b değeri 1,0717 ve olay bootstrap %95 aralığı 1,0647–1,0781. Mc eşiği 2,0 ve sol sansürlü. Blok bootstrap %95 aralığı 1,0400–1,1084. Üç veri kesiti sismisite seçicisinde mevcut.
- Ege tam ST-DBSCAN çalışmasında 11.026 olay, 107 küme ve 6.834 gürültü kaydı var. En büyük küme 928 üye. Saklanan 25→27,5 km parametre değişikliğinde ARI 0,983 ve AMI 0,9846. Ege KDE maksimumu 0,007459 olay/km²/yıl ve küresel Moran I 0,1335. Küresel permütasyon p değeri 0,005. Bu istatistikler kendi çalışma kapsamını korur.
- Kalıcı Aki–Utsu sonucu kullanıldı. Tinti–Mulargia alanı, birden çok zamansal Mc penceresi, yaklaşık HDBSCAN run’ı, olay/gürültü geometrileri, kümeye özgü fay mesafesi ve ikinci fay null modeli yerel API’nin açık kapsam sınırlamalarıdır. [Analiz kullanılabilirliği](../earthquake/EARTHQUAKE_ANALYSIS_AVAILABILITY.md)

Yukarıdaki sonuçlar kayıtlı araştırma çıktılarıdır. Bağımsız bilimsel yeniden doğrulama yapılmadı. EQ-H2 ve EQ-H3 kısmi destek durumları, eksik kıyı sınıflaması, ISC bülten gecikmesi ile tarihsel kullanım ve resmî uyarı ayrımı arayüzde görünür.

## Yazılım ve güvenlik doğrulaması

Windows Full **19/19 PASS**. Pytest 262/262, Vitest 21/21 ve yalıtılmış platform Playwright 3/3. Full koşusundaki 13 deprem tarayıcı testi yerel EQ verisi gerektirdiğinden ayrı çalıştırıldı. TypeScript, ESLint, üretim derlemesi, migration drift, izole işletim ve recovery PASS. Gitleaks, Actionlint, Python ve pnpm bağımlılık taraması PASS. Gitleaks bulgusu 0. BFF yerel açık ayarı, loopback, okuma izin listesi ve no-store ile sınırlandırıldı. Harici otomatik bilimsel veri toplama kapalıdır.

Edge deprem paketi **13/13 PASS**. Sekiz canlı test atlas, sismisite, küme çalışması, üyelik ve gerçek 3B’yi kapsar. Beş gecikme, kesinti ve hatalı veri testi tarayıcı ağ fixture’ı kullanır. Görseller 1920×1080, 1440×900, 1280×800, 768×900, 390×844 ve 320×760 boyutlarında kaydedildi. Açık tema ve İngilizce ayrıca 1440 ve 390 px’de kontrol edildi. Görseller `.local/eq8c-review/delivery-browser/` ve JUnit `.local/eq8c-review/playwright-delivery.xml` içindedir. Full kanıtı `.local/eq8c-full/results.json` dosyasındadır.

## Performans

1440×900 Edge, üç yeni tarayıcı bağlamı ve izole API. Aşağıdaki süreler medyandır.

| Ölçüm | Sismisite | Kümelendirme |
| --- | ---: | ---: |
| İlk içerikli boyama | 1.004 ms | 300 ms |
| İlk anlamlı grafik veya çalışma özeti | 1.428 ms | 613 ms |
| MapLibre canvas | 1.931 ms | 1.123 ms |
| Harita `ready/fallback` | 11.117 ms | 7.194 ms |
| Çalışma değişimi sonrası anlamlı içerik | 274 ms | 294 ms |
| İlk yüklemede yerel API isteği | 9 | 9 |
| Uzun görev sayısı | 1–2 | 2–4 |
| CDP JS heap | 12 MiB | 14–17 MiB |

Her rotada ilk oturumun script aktarımı 613.083 bayt, açılmış script gövdesi 2.042.984 bayt. Yeni paket yok. Ölçüm MapLibre ve Next kaynaklarını içerir. Vektör temel haritası bazı yerel denemelerde zaman bütçesini aştı ve bilimsel katmanlar nötr altlık üzerinde sürdü. Üç küme inceleyici geçişi 21–122 ms. İlk üye sayfası 198 ms. FPS ve yayın ortamı performansı ölçülmedi. Ham ölçümler `.local/eq8c-review/performance.json` ve `.local/eq8c-review/inspector-performance.json` dosyalarındadır.

## Graphify, Git ve kullanıcı incelemesi

Graf yerel artımlı güncellendi. Sır, ham veri, yerel raster, DB, `.env` ve `node_modules` kapsam dışı. Kaynak sayısı 345, düğüm 2.864, kenar 7.756, topluluk 167. 345 kaynak hash’i diskte doğrulandı. Kapsam kaydı `graphify-out/scope-manifest.json` içindedir.

| SHA-256 | Değer |
| --- | --- |
| Kaynak kapsamı | `814252eabe6b200244243aaa1ba8cdeae8dcb6960602414639cc03a9445622c6` |
| `manifest.json` | `eafc182dda6a78aa78ecbc9f2da15a1d13de4685b8cfb5c3bb0e9f5da0e80c5d` |
| `graph.json` | `02c829f3348e143d7b9e4fa864579d8241418256b442faaa7a61b51fd04017c1` |

Draft PR #7 inceleme için açık. EQ-8B teknik çözümü ve EQ-8C uygulaması ayrı commit’lerdir. Bilimsel backend, migration, aktarım ve bağımlılık diff’i boş. Ana worktree arşivindeki kaynaklar salt okunur incelendi. [Draft PR #7](https://github.com/ErdemYy/AFET360/pull/7) · [Güncel Draft HEAD kontrolleri](https://github.com/ErdemYy/AFET360/pull/7/checks)

Kullanıcı kontrolü için Atlas’ta 3B açıp Muğla kapsamını ve Copernicus atfını inceleyin. Sismisite’de ilk iki run arasında geçerek MFD ve Mc değişimini izleyin. Kümelendirmede ST-DBSCAN ve HDBSCAN arasında geçin, küme seçin ve bir sonraki üye sayfasına ilerleyin. Mobilde klavye/ekran okuyucu erişimi ayrıca değerlendirilebilir. [Sismisite mimarisi](../earthquake/EARTHQUAKE_SEISMICITY_UI_ARCHITECTURE.md) · [Kümelendirme mimarisi](../earthquake/EARTHQUAKE_CLUSTERING_UI_ARCHITECTURE.md) · [Grafik sistemi](../earthquake/EARTHQUAKE_SCIENTIFIC_CHART_DESIGN_SYSTEM.md) · [Kabul matrisi](EQ_8C_ACCEPTANCE_MATRIX.md)
