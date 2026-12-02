# EQ-8E Yer Hareketi Araştırmaları ve Bilimsel Kaynak Merkezi

**REVIEW_REQUIRED**. EQ-8D görsel teslimi kabul edildi. Teknik kapanış, güncel holdout ve önceki kalıcı EQ-8C analizleri için açık. EQ-8F ve EQ-9 **NOT_STARTED**. [EQ-8D kapanış incelemesi](EQ_8D_CLOSURE_REPORT.md) · [EQ-8E kabul matrisi](EQ_8E_ACCEPTANCE_MATRIX.md) · [EQ-8F fizibilitesi](../earthquake/EQ_8F_FEASIBILITY.md)

## İnceleme ortamı

[Yer Hareketi Araştırmaları](http://127.0.0.1:3021/earthquake/ground-motion) · [Bilimsel Kaynak Merkezi](http://127.0.0.1:3021/earthquake/sources) · [İzole API sağlık kontrolü](http://127.0.0.1:18087/health/ready)

Her iki çalışma alanı AFET360 araştırma başlığını, ortak temaları, Lucide ikonlarını, panel bileşenlerini, bilimsel grafik sistemini ve klavye ile kullanılabilen doğal seçicileri kullanır. Ana Harita, Genel Bakış, Atlas, Sismisite, Kümelendirme ve Artçı Deprem’den devralınan tasarım diliyle yerleşim karşılaştırıldı.

## Yer hareketi ve tehlike verileri

Canlı API, ESHM20 için bir DOI metadata kaydı ve iki referans PGA aşılma tanımı döndürüyor. Aşılma tanımları referans kaya Vs30=800 m/s ve 50 yıllık kaynak olasılıklarını gösterir. EFEHR portalı TLS zinciri nedeniyle engelli. Sayısal eğri çiftleri ve tehlike rasteri yok. Yerel şema, API’nin doğrulanmış AOI sınır kutusunu gösterir. Yıllık oran dönüşümü yapılmadı.

Güncel kalıcı GMM sayısı sıfır. İlk EQ-6 arşiv örneklerinin kimlikleri EQ-7R kanıtıyla farklı ve örnek parametrik uzaklık alanı eksik. Arayüz bunları arşiv kapsamı olarak belirtir. Medyan PGA noktası, uzaklık ölçütü, P16/P84 ve sigma yalnız geçerli senaryo sözleşmesinden okunur. Canlı sayı olmadan GMM grafik davranışı ağ fixture’ıyla sınandı. [API kullanılabilirliği](../earthquake/EARTHQUAKE_HAZARD_API_AVAILABILITY.md) · [Bilimsel kullanım](../earthquake/EARTHQUAKE_HAZARD_SCIENTIFIC_UX.md) · [Arayüz mimarisi](../earthquake/EARTHQUAKE_GROUND_MOTION_UI_ARCHITECTURE.md)

## Kaynaklar, lisans ve bilimsel kanıt

Kaynak Merkezi canlı hak ve erişim kapılarını, ürün/revizyon metadata’sını, atıfları, kanonik katalog kökenini ve bilimsel kullanılabilirlik filtrelerini sunar. ISC yalnız yerel araştırmaya açıktır. GEM CC BY-SA 4.0 atfı kayıtlı veri setinden gelir. AFAD, KOERI, MTA ve EFEHR’nin hak ve erişim sınırları kendi durumlarıyla görünür. Katılımcı çözümleri uzlaştırma adımında kanonik olaylara bağlanır. Kaynak–kesit–edinim zinciri API’de doğrulanabildiği ölçüde gösterilir.

Yöntem kütüphanesi kayıtlı literatür, yöntem sürümleri ve yetenek metadata’sını kullanır. Hipotez özeti EQ-H1–H5’in önceki bilimsel inceleme durumlarını ve araştırma sınırlarını korur. Yeni bağımsız bilimsel doğrulama yapılmadı. [Kaynak Merkezi](../earthquake/EARTHQUAKE_SCIENTIFIC_SOURCE_CENTER.md) · [Köken gösterimi](../earthquake/EARTHQUAKE_SOURCE_PROVENANCE_UI.md)

## Doğrulama

- **Windows Full 19/19 PASS.** Pytest 263/263, Vitest 31/31, platform Playwright 3/3. TypeScript, ESLint, production build, Ruff, mypy, migration drift, recovery, Actionlint ve bağımlılık denetimleri geçti. Tüm Git referanslarını kapsayan Gitleaks sıfır sınıflandırılmamış bulgu verdi. Deprem geçmişi ve izlenen dosyalar ayrıca doğrulandı. Kanıt `.local/eq8e-full/results.json`.
- **Edge 21/25.** EQ-8E 7/7 (4 canlı, 3 fixture). Önceki ekranların koşulabilen 14 kontrolü geçti. EQ-8C’nin dört veri bağımlı kontrolünün üçü beklenen kalıcı kayıt/şekli bulamadı, biri boş envanterde kurulum hatası verdi. Kanıt `.local/eq8e-review/playwright-final.xml`.
- Donmuş API, bilimsel modül, migration ve OpenAPI dosyaları freeze referansıyla eşleşir. Önceki 63 QA ve iki tasarım referansı SHA-256 ile doğrulandı. Başka worktree’de değişiklik yapılmadı.
- **Çalıştırılmayan doğrulamalar:** Fiziksel cihaz, ekran okuyucu, bağımsız WCAG, yayın ortamı ve bağımsız bilimsel doğrulama.

## Performans ve kanıt

1440×900 Edge’de üçer tarayıcı bağlamı. Yer Hareketi’nde ölçülebilen FCP medyanı 96 ms (iki örnek), ilk anlamlı içerik 284 ms ve ölçüt değişimi 21 ms. Yedi yerel API isteği, medyan 8,5 MiB heap ve yaklaşık 208 kB script aktarımı görüldü. Kaynak Merkezi’nde FCP 96 ms, ilk anlamlı içerik 326 ms ve ISC filtresiyle inceleyici açılışı 48 ms. On bir API isteği, medyan 7,9 MiB heap ve 210–371 kB script aktarımı görüldü. Yer Hareketi’nde 0, Kaynak Merkezi’nde 0–1 uzun görev ölçüldü. Canlı envanter bir veri seti içerdiği için veri seti değişimi yalnız fixture kapsamındadır. Canlı sayısal grafik ve MapLibre tehlike katmanı bulunmuyor.

İki veri setli fixture’da seçim medyanı 66 ms. Ham ölçümler `.local/eq8e-review/performance.json` ve `.local/eq8e-review/dataset-switch-fixture.json` içinde. Altı viewport ve TR/EN açık/koyu ekran görüntüleri `.local/eq8e-review/browser-final/` altında. Fixture senaryo grafiği dosya adında açıkça etiketlendi.

## Kullanıcı görsel incelemesi

1. Yer Hareketi Araştırmaları’nda PGA’dan SA 0,2 s’ye geçin. Referans kaya koşulunu, 50 yıllık aşılma tablosunu ve SA’ya ait kayıt durumunu kontrol edin.
2. Bilimsel Kaynak Merkezi’nde yerel araştırma filtresini seçip ISC satırını klavyeyle açın. GEM atfını, kanonik katalog kesitini ve hipotez tablosunu inceleyin.
3. Mobil genişlikte açık temaya ve İngilizceye geçin. Kaynak seçimini ve bilimsel durum etiketlerini kontrol edin.

## GitHub ve Graphify

EQ-8D kapanış incelemesi `2775b1c` ve EQ-8E uygulaması `02709b4` ayrı commit’lerdir. Uygulama SHA’sında PR olayıyla otomatik koşu oluşmadı. Manuel tetikleme, mevcut workflow’da `workflow_dispatch` olmadığı için HTTP 422 verdi. Yalnız deprem dalını kapsayan push tetikleyicisi eklendi. `e07f8050cdca7e979799727de4f750d52502534c` üzerinde GitHub kalite workflow’u 19/19 PASS ve sonuç artefaktı doğrulandı. Belge güncellemesinin exact SHA kontrolü aynı workflow üzerinden izlenir. [Doğrulanan kalite koşusu](https://github.com/ErdemYy/AFET360/actions/runs/46934513150)

Graphify 377 izinli kaynağı doğruladı. Graf 3.053 düğüm, 8.279 kenar ve 177 topluluk içerir. Manifest ve graf JSON SHA-256 değerleri `graphify-out/scope-manifest.json` dosyasındadır. [Draft PR #7](https://github.com/ErdemYy/AFET360/pull/7) · [PR kontrolleri](https://github.com/ErdemYy/AFET360/pull/7/checks)
