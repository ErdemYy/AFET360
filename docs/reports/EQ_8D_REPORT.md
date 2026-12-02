# EQ-8D Artçı Deprem Laboratuvarı teslimi

2 Aralık 2026 · **REVIEW_REQUIRED**. EQ-8B ve EQ-8C, kullanıcı görsel ve kapsam kabulüyle **ACCEPTED / CLOSED — DOCUMENTED_LIMITATIONS**. Muğla pilot DSM, Copernicus atfı, episantrların yüzeye izdüşümü ve sınırlı Atlas katalog kapsamı korunuyor. EQ-8E, EQ-8F ve EQ-9 **NOT_STARTED**. [EQ-8B kapanışı](EQ_8B_CLOSURE_REPORT.md) · [EQ-8C kapanışı](EQ_8C_CLOSURE_REPORT.md) · [Birleşik backend devri](../earthquake/EARTHQUAKE_BACKEND_ENHANCEMENT_BACKLOG.md) · [EQ-8E fizibilitesi](../earthquake/EQ_8E_FEASIBILITY.md)

## İnceleme ortamı

- [Artçı Deprem Laboratuvarı](http://127.0.0.1:3021/earthquake/aftershocks)
- [Genel Bakış](http://127.0.0.1:3021/earthquake) · [Deprem Atlası](http://127.0.0.1:3021/earthquake/atlas)
- [İzole API hazır olma kontrolü](http://127.0.0.1:18087/health/ready)

Arayüz, ortak AFET360 araştırma başlığını, tema tokenlarını, TR/EN tercihlerini, EQ-8C grafik sistemini ve MapLibre haritasını kullanır. Ana grafik yanında yöntem inceleyicisi, sayfa altında kaynak hakları ve zorunlu bilimsel sınırlar bulunur. Edge kanıtı 1920×1080, 1440×900, 1280×800, 768×900, 390×844 ve 320×760 boyutlarında kaydedildi. Önceki QA görselleri ve tasarım referansları korundu. [Mimari](../earthquake/EARTHQUAKE_AFTERSHOCK_UI_ARCHITECTURE.md) · [Grafik yöntemi](../earthquake/EARTHQUAKE_AFTERSHOCK_MODEL_VISUALIZATION.md) · [Bilimsel kullanım](../earthquake/EARTHQUAKE_AFTERSHOCK_SCIENTIFIC_UX.md)

## Canlı araştırma veri kapsamı

Yerel API dört kohort ve üç fiziksel dizi döndürür. Bodrum–Kos M ≥ 2 ve M ≥ 3 aynı ana şoka bağlıdır. Midilli ve Denizli ayrı dizilerdir. Sisam arşivinin uygun örneklem sayısı EQ-7R kaydıyla uyuşmadığı için Sisam yüklenmedi. Kayıtlı çalışma kapsamındaki Omori değerleri ve uygun uyumlar tarihsel eğri olarak gösterilir. ETAS arşiv sonuçlarında iki alt-kritik kohort, bir süperkritik ret ve bir yetersiz örneklem vardır. Poisson’un eğitimdeki homojen olay oranı ve Båth’ın betimsel büyüklük farkı API’ye bağlıdır.

Retrospektif holdout endpoint’i erişilebilir ve kalıcı değerlendirme sayısı 0. Eldeki arşiv özeti EQ-6 kapanışında zorunlu kılınan ardışık koşullu değerlendirme alanlarını taşımıyor. Arayüz karşılaştırmayı canlı skor olmadan açık kullanılabilirlik durumuyla gösterir. İşaretli log-olabilirlik, Poisson’a göre olay başına kazanç ve `(30, 90]` penceresinin gösterimi yalnız ağ fixture’ında çalıştırıldı. Dizi üyeliği, üye geometrisi ve gözlenen zaman serisi API’de yok. Ege katalog ayrıştırmasında Gardner–Knopoff ve Zaliapin–Ben-Zion kayıtları var. Mekân-zaman ETAS ve Reasenberg fizibilite kapsamındadır. [Uçlar ve arşiv kökeni](../earthquake/EARTHQUAKE_AFTERSHOCK_API_AVAILABILITY.md)

İzole servisler başlangıçta kapalıydı. Mevcut portlarla tek deprem çalışma zamanı geri açıldı. Yerel arşivden katalog ve katman verileri geri yüklendi. Genel aktarımın model aşamasından önce durdurulmasının ardından yalnız doğrulanabilen EQ-6 kayıtları idempotent yazıldı. Bilimsel backend, hesaplamalar, migration ve donmuş OpenAPI dosyaları freeze referansıyla eşleşiyor. Bağımsız bilimsel yeniden doğrulama ve ileriye dönük değerlendirme yapılmadı.

## Doğrulama ve güvenlik

- Windows Full **19/19 PASS**. Pytest **262/262**, Vitest **28/28**, platform Playwright **3/3**. Ruff, mypy, ESLint, TypeScript, production build, migration drift, izole operasyon ve recovery geçti. Gitleaks 0 bulgu. Python ve pnpm bağımlılık denetimlerinde 0 bulgu. Yerel kanıt `.local/eq8d-full/results.json`.
- Son Atlas/Genel Bakış AOI düzeltmesiyle Vitest ve üretim build tekrar geçti. Son deprem Edge paketi **14/14 PASS**. Sekiz canlı ve altı fixture testinden beşi EQ-8D’ye ait (üç canlı, iki fixture). Atlas’ta 3B gerçek Terrarium PNG ve koyu/açık düzen doğrulandı. JUnit `.local/eq8d-review/playwright-verified.xml`, ekran görüntüleri `.local/eq8d-review/browser-verified/` altında.
- İlk regresyon turunda, sismisite çalışması yokken ortak katalog çözümleyicisi AOI’yi boş bıraktı ve Atlas 3B’yi devre dışı tuttu. Onaylı üç kesitin donmuş katalog–AOI bağı, API’deki gerçek AOI kaydıyla eşleştirildi. Tamlık ve sismisite sonuçları kendi kullanılabilirlik durumunda kaldı.
- Çalıştırılmayan kontroller: Yeni izole DB’de önceki EQ-8C sismisite ve küme sonuçları bulunmadığından dört canlı/veriye bağımlı EQ-8C regresyonu. Önceki kabul kanıtı EQ-8C raporunda arşivlidir. Fiziksel cihaz, ekran okuyucu, bağımsız WCAG, yayın ortamı performansı ve bağımsız bilimsel yeniden doğrulama raporlanmadı.
- EQ-8D BFF aynı origin, açık yerel araştırma ayarı, loopback hedefi, salt okunur izin listesi ve `private, no-store` kullanır. Yanlış origin, yabancı yönlendirme adresi, POST, beklenmeyen parametre ve dışa aktarım yolu reddedildi. ISC katkılı sonuçlar yerelde kalır. Otomatik dış bilimsel veri toplama kapalı.

## Performans

1440×900 Edge, üç yeni tarayıcı bağlamı, yerel üretim frontend’i ve izole API. FCP medyanı 100 ms, ilk anlamlı Omori grafiği 362 ms, kohort değişimi 126 ms ve ETAS inceleyicisi 35 ms. Harita kaydırma sonrasında 812 ms medyanda hazır oldu. İlk anlamlı grafik aşamasında 11 yerel API isteği ve medyan 9,1 MiB JS heap ölçüldü. Oturumlar 0–2 uzun görev içerdi. İlk oturumda 638.062 bayt script aktarımı ve 2.113.033 bayt açılmış JavaScript ölçüldü. Sonraki iki bağlamda eşdeğer değerler 348.851 ve 1.068.455 bayt. Ham ölçümler `.local/eq8d-review/performance.json` altında.

## Graphify ve GitHub

Graphify, mevcut izinli kapsamı SHA-256 ile doğruladı ve değişen frontend/teknik belgeleri artımlı çıkardı. Yerel arşivler, DB, sırlar, geçici QA çıktıları ve `node_modules` kapsam dışı. Kapsam ve iki dosya hash’i `graphify-out/scope-manifest.json` içindedir.

Kapanış commit’i `b6f21a4`. EQ-8D uygulama commit’i `aafc64507d0fd7d2b634e99ea129c87eeef14c69` için Review CI başarılı. Güncel taslak commit’in doğrulaması PR kontrollerinde izlenir. [Draft PR #7](https://github.com/ErdemYy/AFET360/pull/7) · [Uygulama CI](https://github.com/ErdemYy/AFET360/actions/runs/46905810827) · [Güncel PR kontrolleri](https://github.com/ErdemYy/AFET360/pull/7/checks)

## Kullanıcı görsel kabulü

1. Laboratuvarda Bodrum–Kos büyüklük kohortları arasında geçin. Omori grafiğini ve yöntem tablosunu karşılaştırın.
2. Midilli’de ETAS ret durumunu, Denizli’de örneklem sınırını ve Båth sekmesini inceleyin.
3. Haritada GEM katmanını açın. Ana şok, arama çemberi ve kaynak atfını kontrol edin.
4. Retrospektif panelde çalışma zamanı/arşiv durumunun ve koşullu olabilirlik açıklamasının görünür olduğunu doğrulayın. Mobil genişlikte İngilizce ve açık tema ile seçiciyi ve tabloyu kullanın.

Görseller `.local/eq8d-review/` altında. [43 maddelik kabul matrisi](EQ_8D_ACCEPTANCE_MATRIX.md)
