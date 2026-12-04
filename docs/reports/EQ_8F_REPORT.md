# EQ-8F son tasarım ve deneyim incelemesi

**REVIEW_REQUIRED**. Deprem Genel Bakış, Atlas, Sismisite, Kümelendirme, Artçı Deprem, Yer Hareketi, Bilimsel Yetenekler ve Bilimsel Kaynak Merkezi ortak görsel ölçülerle güncellendi. Kullanıcı EQ-8E’nin görsel teslimini kabul etti. EQ-8D ve EQ-8E teknik değerlendirmeleri açık. EQ-8C önceki kullanıcı kabulünü korur ve kalıcı analiz geri yükleme engeli sürer. [Kabul matrisi](EQ_8F_ACCEPTANCE_MATRIX.md) · [EQ-8E kapanışı](EQ_8E_CLOSURE_REPORT.md)

## İnceleme ortamı

- [Genel Bakış](http://127.0.0.1:3021/earthquake) · [Atlas](http://127.0.0.1:3021/earthquake/atlas) · [Sismisite](http://127.0.0.1:3021/earthquake/seismicity) · [Kümelendirme](http://127.0.0.1:3021/earthquake/clustering)
- [Artçı Deprem](http://127.0.0.1:3021/earthquake/aftershocks) · [Yer Hareketi](http://127.0.0.1:3021/earthquake/ground-motion) · [Bilimsel Yetenekler](http://127.0.0.1:3021/earthquake#capabilities) · [Kaynak Merkezi](http://127.0.0.1:3021/earthquake/sources)
- [İzole API sağlık kontrolü](http://127.0.0.1:18087/health/ready). PostGIS portu 55439.

## Değişiklikler ve kullanıcı incelemesi

320 ve 390 px’de etkin çalışma alanını gösteren menüyü Enter veya Space ile açın. Escape ile odağın döndüğünü ve İngilizce uzun etiketlerin sardığını kontrol edin. Genel Bakış’ta veri kesitini değiştirip tarayıcı geçmişi ve Atlas geçişini deneyin. Atlas’ta yüklenen olaylar, UTC zaman çizelgesi, olay/fay inceleyicisi, harita sıfırlama ve Muğla pilotu için Copernicus 3B görünümü kullanılabilir. Artçı Deprem’de Omori nokta seçicisini Home, End veya oklarla hareket ettirin ve tabloyu açın. Yer Hareketi’nde metadata, TLS erişimi ve ölçüt değişimini, Kaynak Merkezi’nde ISC’nin yerel araştırma kuralını inceleyin.

[Sayfa bazlı görsel denetim](../earthquake/EARTHQUAKE_FINAL_VISUAL_AUDIT.md) · [Son tasarım sistemi](../earthquake/EARTHQUAKE_FINAL_DESIGN_SYSTEM.md) · [Erişilebilirlik](../earthquake/EARTHQUAKE_ACCESSIBILITY_AUDIT.md) · [Performans yöntemi](../earthquake/EARTHQUAKE_FRONTEND_PERFORMANCE_BASELINE.md)

## Bilimsel sınırlar ve güvenlik

Dört EQ-8C tarayıcı kontrolü, kalıcı MFD ve kümelendirme panelleri ile iki analiz çalışması önkoşulu yüzünden açık. Sisam 184/186 farkı, güncel yarı-açık holdout, gözlenen artçı üyeliği, EQ-7R exact GMM ve ESHM20 sayısal eğri/raster çalışmaları ayrı backend devrinde. ESHM20 canlı kapsamı bir metadata kaydı ve iki PGA aşılma tanımıdır. Arşivden yüklenen katalog sayıları 11.026, 43.872 ve 48.934. Dört aftershock kohortu arşivle eşleşti. Otomatik harici bilimsel toplama kapalı. Bağımsız bilimsel doğrulama yapılmadı.

Bilimsel backend freeze `0ad7dd10d52866acf09bddf8c080e9d808497d3d` karşılaştırması API, migration, bilimsel sözleşme ve aktarım araçlarında boş. BFF yerel ve açık etkinleştirme kapılı, yalnız GET ve private/no-store. ISC katkılı türevler yerel araştırma kapsamıyla sınırlı. [Backend devir listesi](../earthquake/EARTHQUAKE_BACKEND_ENHANCEMENT_BACKLOG.md)

## GitHub ve sonraki faz

EQ-8E görsel kabul commit’i `dd38452`. EQ-8F teslimi aynı deprem dalındaki Draft PR #7’de incelenir. Review CI sonucu PR’ın geçerli head SHA’sına bağlı kontrol üzerinden izlenir. Main merge ve public deployment uygulanmadı. EQ-9 **NOT_STARTED**. [Draft PR #7](https://github.com/ErdemYy/AFET360/pull/7) · [Geçerli PR kontrolleri](https://github.com/ErdemYy/AFET360/pull/7/checks) · [EQ-9 fizibilitesi](../earthquake/EQ_9_FEASIBILITY.md)

## Kalite sonuçları

- **Windows Full 19/19**, Pytest **263/263**, Vitest **31/31**, izole platform Playwright **3/3**. TypeScript, ESLint, production build, Ruff, mypy, Gitleaks, bağımlılık denetimleri, Actionlint, migration drift ve recovery geçti. Mevcut kesin Gitleaks istisnası kullanıldı. Gerçek teslim commit’inin yeniden koşusu ve artefaktı kalite kanıtında izlenir.
- **Edge 24/28.** EQ-8F 3/3, önceki çalıştırılabilir yüzey ve fixture kapsamı 21/21. Dört başarısızlık EQ-8C veri önkoşulu olarak sınıflandırıldı. Sismisite MFD ve ızgara, kümelendirme kalıcı yöntem ve üyelik, eski çalışma cevabının gecikmesi için iki çalışma kimliği ve iki dilde tam analiz görünümleri eksik. Üç koşu hedef görünümü bulamadı, bir koşu boş envanter üzerinde kurulumda durdu. Fixture sonuçları kalıcı veri kanıtı sayılmaz.
- **Görsel.** Önce 72, sonra 72 PNG. Her sürümde 192 yüzey, viewport, tema ve dil koşulunda yatay taşma 0. Önceki 65 PNG hash’i eşleşti.
- **Tarayıcı ve erişilebilirlik.** Edge, Chrome/Chromium, Firefox ve WebKit smoke 64/64. Axe’in ilk taramada bulduğu dil düğmesi sorunu düzeltildi. Son taramada 16 örnekte ihlal bulunmadı. Gerçek Windows Narrator ile Omori kaydırıcısının adı ve seçili değeri konuşma özetinde doğrulandı. Fiziksel cihaz ve bağımsız WCAG kapsamı çalıştırılmadı.
- **Performans.** Önce ve sonra 48’er örnek. Cold ilk anlamlı Yer Hareketi içeriği 275→258 ms, Kaynak Merkezi 306→313 ms, Omori grafiği 365→390 ms. Soğuk ölçümlerde iki yüzeyde artış gözlendi. Tek yerel ölçüm düzeni ve üç tekrar nedeniyle genel hız iddiası kurulmadı. [Tam metrikler](../earthquake/EARTHQUAKE_FRONTEND_PERFORMANCE_BASELINE.md)

Graphify fark kapsamı frontend, el yazımı regresyon ve izinli teknik belgelerle sınırlı. Yerel kapsam ve grafın commit/SHA-256 kanıtı `graphify-out/scope-manifest.json` üzerinden doğrulanır. Bilimsel payload, QA görselleri, DB, sır ve bağımlılık klasörleri graf girdileri dışında tutulur.

> **Kullanıcı Kabulü & EQ-BE1 Güncellemesi (3 Aralık 2026):** EQ-8F kullanıcı tarafından belgelenen sınırlamalarla kabul edildi (`ACCEPTED / CLOSED — DOCUMENTED_LIMITATIONS`). EQ-BE1 ile P0 kalıcılık, EQ-4/5/6/7R tam kurtarma, Sisam v2, 5 holdout, 3 GMM ve birleşik **28/28 Edge PASS** doğrulandı; `apps/web/` altında `0` dosya değiştirildi. [EQ-BE1 Raporu](EQ_BE1_REPORT.md)
