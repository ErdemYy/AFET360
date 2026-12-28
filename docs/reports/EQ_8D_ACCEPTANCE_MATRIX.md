# EQ-8D kabul matrisi

**REVIEW_REQUIRED**. Kullanıcı görsel teslimi kabul etti. Teknik kapanış ve bağımsız bilimsel doğrulama ayrı değerlendirilir. [Kapanış incelemesi](EQ_8D_CLOSURE_REPORT.md)

| # | Ölçüt | Sonuç | Kanıt veya açık kapsam |
| --- | --- | --- | --- |
| 1 | EQ-8B kapanışı | PASS | Kullanıcı görsel kabulü. Pilot 3B ve katalog sınırı belgeli. |
| 2 | EQ-8C kapanışı | PASS | Kullanıcı görsel ve kapsam kabulü. Önceki kısmi maddeler korundu. |
| 3 | Backend devri | PASS | Atlas, sismisite, kümeler ve artçı eksikleri aynı listede. |
| 4 | Worktree izolasyonu | PASS | Deprem çalışma ağacı ve yerel salt okunur API. Kalite veritabanı ayrı test kapsamı. |
| 5 | Bilimsel backend freeze | PASS | Sabit commit referansına göre backend, OpenAPI ve migration diff’i boş. |
| 6 | Tasarım tutarlılığı | PASS | Ortak araştırma kabuğu, bileşenler, tema tokenları ve grafik sistemi. |
| 7 | Artçı rotası | PASS | `/earthquake/aftershocks` ve aktif gezinme. |
| 8 | Gerçek API bağlantısı | PASS | Donmuş GET uçları üzerinden yerel BFF ve 4 kalıcı kohort. |
| 9 | Dizi seçimi | PASS | Kesit/kohort seçimi, bağımsız ana şok sayımı ve iptal denetimi. |
| 10 | Ana şok özeti | PASS | UTC, büyüklük/tür, sağlayıcı, koordinat, kimlik ve eşleşen kanonik derinlik varsa gösterim. |
| 11 | Dizi haritası | PARTIAL | Ana şok, gerçek AOI, jeodezik arama yarıçapı ve GEM katmanı doğrulandı. Artçı üyelerinin geometrisi eksik. |
| 12 | Zamansal gözlem analizi | BLOCKED | Donmuş API dizi olay zaman serisini, üyeliği veya histogramı sağlamıyor. |
| 13 | Omori parametreleri | PASS | Kayıtlı K, c, p, birimler, uyum penceresi, örneklem ve sürüm. |
| 14 | Omori eğrisi | PASS | Birim ve pencere doğrulaması, canlı tarihsel eğri ve sayısal test. |
| 15 | Bilimsel belirsizlik | PARTIAL | Kayıtlı parametre aralıkları gösterilir. Ortak eğri belirsizlik bandı bulunmuyor. |
| 16 | STAI açıklaması | PASS | Tamlık, eşik, pencere ve alternatif etkiler görünür. |
| 17 | ETAS kayıtları | PASS | Dört kayıt, parametreler, yakınsama ve örneklem. |
| 18 | ETAS geçerliliği | PASS | Alt-kritik, süperkritik ret ve yetersiz örneklem canlı doğrulandı. |
| 19 | Dallanma oranı | PASS | Modelin sonlu/asimptotik oranları ve alt-kritiklik koşulu. |
| 20 | Mekân-zaman ETAS | PASS | API’nin `FEASIBILITY_ONLY` durumu korunur. |
| 21 | Poisson tabanı | PASS | Tarihsel homojen model, eğitim penceresi, olay/gün ve örneklem. |
| 22 | Model karşılaştırması | PARTIAL | Geçerli tek kohort sözleşmesi, işaretli skor grafiği ve tablo ağ fixture’ıyla doğrulandı. Canlı değerlendirme kaydı 0. |
| 23 | Retrospektif holdout | PARTIAL | Bitişik pencere için `(30, 90]` sözleşmesi fixture’da doğrulandı. Mevcut arşiv özetinde güncel semantik alanları eksik. |
| 24 | Koşullu olabilirlik | PASS | Ardışık tek adım semantiği şemada zorunlu ve kullanım açıklaması görünür. |
| 25 | EQ-H4 | PASS | `PARTIALLY_SUPPORTED` ve fiziksel dizi/kohort ayrımı korunuyor. |
| 26 | Båth yasası | PASS | Betimsel sonuç, gözlem penceresi, örneklem ve ölçek uyumluluğu. |
| 27 | Katalog ayrıştırma | PARTIAL | İki kayıtlı Ege çalışması, Reasenberg fizibilite. Muğla çalışma zamanı kayıtları eksik. |
| 28 | Arşiv ve runtime ayrımı | PASS | `NOT_PERSISTED_IN_DB` ve `ARCHIVE_SUMMARY_ONLY` ayrı. Sisam farkı belgeli. |
| 29 | Bilimsel uyarı | PASS | Zorunlu TR/EN metinleri, tarihsel kapsam ve araştırma zarfı. |
| 30 | Kaynak hakları | PASS | ISC yerel sınırı, GEM lisans/atıf, BFF erişim denetimi. |
| 31 | Açık/koyu tema | PASS | Edge ve ekran görüntüsü kanıtı. |
| 32 | TR/EN | PASS | Edge dil, sayı ve UTC gösterimi kanıtı. |
| 33 | Duyarlı düzen | PASS | Altı ekran boyutu, yatay taşma denetimi. |
| 34 | Erişilebilirlik | PARTIAL | Klavye, odak, yerel seçim, semantik tablo ve azaltılmış hareket. Ekran okuyucu, fiziksel cihaz ve bağımsız WCAG oturumu yapılmadı. |
| 35 | Hata durumları | PASS | Ağ kesintisi, bozuk sözleşme, boş kayıt ve geciken önceki yanıt fixture’ları. |
| 36 | Tarayıcı QA | PASS | Production build üzerinde üç canlı ve iki fixture EQ-8D testi. |
| 37 | Performans | PARTIAL | Yerel Edge ölçümü. Cihaz ve yayın ortamı ölçümleri kapsam dışında. |
| 38 | Regresyon | PARTIAL | Windows Full, Atlas ve Genel Bakış doğrulaması. Önceki EQ-8C kalıcı analizleri yeniden kurulan DB’de bulunmadığından dört EQ-8C testi çalıştırılmadı. |
| 39 | Güvenlik | PARTIAL | Deprem HEAD ve izlenen dosyalar temiz. Tam geçmiş kapısı ayrı CloudAcquisition referansındaki 128 doğrulanmış envanter kimliğinde FAIL. Bağımlılık ve BFF kontrolleri PASS. |
| 40 | Graphify | PASS | Yerel artımlı çıkarım ve kapsam hash’leri doğrulandı. |
| 41 | Review CI | PARTIAL | Uygulama commit’i `aafc64507d0fd7d2b634e99ea129c87eeef14c69` başarılı. `2d899af` için denetim anında koşu kaydı yok. [Uygulama CI](https://github.com/ErdemYy/AFET360/actions/runs/46905810827) · [Güncel kontroller](https://github.com/ErdemYy/AFET360/pull/7/checks) |
| 42 | EQ-8E | PASS | `NOT_STARTED`. Fizibilite belgesi hazır. |
| 43 | Main merge | PASS | PR #7 açık ve taslak. |
