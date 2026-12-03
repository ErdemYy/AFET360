# Deprem backend geliştirme devri

**NOT_STARTED — SEPARATE_APPROVAL_REQUIRED**. Antigravity bu işleri ayrı kullanıcı onayıyla değerlendirir. EQ-8F donmuş API ve bilimsel sözleşmeleri kullanır.

P0 teknik kabulü engelleyen kayıt, P1 sonraki entegrasyon için bilimsel önkoşul, P2 ürün kabiliyeti. Ortak sözleşme kaynak, zaman, geçerlilik, yöntem ve veri sürümü, kalite, belirsizlik ve hak metadata’sı taşır. Buradaki sözleşmeler öneridir.

| Öncelik ve iş | Bağımlılık | Ekran | Beklenen API sözleşmesi | Bilimsel kabul | Veri hakkı | Gerekli regresyon |
| --- | --- | --- | --- | --- | --- | --- |
| P0 EQ-4/EQ-5 tam analiz | Kaynak arşiv ve checksum | Sismisite, Kümelendirme | Çalışma kimliği, AOI, kesit, sürüm, parametre, tam payload ve üyelik | Çalışma kimliği, kohort, örneklem ve kaynak hash’i eşleşir | ISC yerel | Kalıcı run ve tüm alt paneller |
| P0 EQ-8C runtime geri yükleme | Tam EQ-4/EQ-5 | Sismisite, Kümelendirme | İdempotent içe aktarım ve tutarlı envanter | Arşiv ve runtime kimlik, sayı ve checksum bazında karşılaştırılır | ISC yerel | Mevcut dört Edge testi gerçek runtime ile |
| P1 Atlas bbox, filtre ve toplam | Eşleşen kohort ve indeks | Atlas | Bbox, sağlayıcı, derinlik, sayfalama ve aynı filtreye ait toplam | Sayfaların birleşimi toplamı ve filtre koşullarını karşılar | ISC yerel, GEM atıf | Sınır, boş sorgu, sayfa tekrarı, sorgu bütçesi |
| P1 Katalog zaman agregası | Atlas filtre sözleşmesi | Atlas | UTC dilimleri, filtre ve tam katalog kapsamı | Dilimler toplamla uzlaşır, yarı-açık sınırlar test edilir | ISC yerel | UTC sınırı, sıfır dilim, yük testi |
| P2 Yoğunluk ve vector tile fizibilitesi | Filtre ve agregasyon | Atlas | Ölçek, örnekleme ve katman sürümü | Katalog yoğunluğu fiziksel tehlikeden ayrılır | GEM CC BY-SA, Copernicus atıf, ISC yerel | Atıf, kapsam, yakınlaştırma ve redaksiyon |
| P1 Tinti–Mulargia | Kalıcı büyüklük örneklemi | Sismisite | Kohort, yöntem, kestirim, belirsizlik | Örneklem ve yöntem uygunluğu tekrar doğrulanır | ISC yerel | Yetersiz örneklem, null belirsizlik |
| P1 Zamansal Mc | Zaman penceresi ve kohort | Sismisite | Başlangıç, bitiş, boşluk, örtüşme, Mc ve belirsizlik | Pencere ve tamlık kısıtları izlenebilir | ISC yerel | Boş ve örtüşen dönem, UTC |
| P1 Yaklaşık HDBSCAN | Kalıcı karşılaştırma çalışması | Kümelendirme | Yöntem sürümü, seed, örnekleme ve çalışma kimliği | Kesin yöntemle karşılaştırma ve sınırlamalar belgelenir | ISC yerel | Yöntem ve sürüm değişimi |
| P1 Küme üye ve gürültü geometrileri | Kalıcı çalışma ve üyelik | Kümelendirme | Çalışmaya bağlı geometri, derinlik ve sayfalama | Üye/gürültü ayrımı ve toplamlar tutarlı | ISC yerel | Eksik geometri, gürültü, sayfalama |
| P1 İkinci fay null modeli | Küme üyeliği ve GEM sürümü | Kümelendirme | 2B mesafe, null model, belirsizlik ve hipotez | Çoklu karşılaştırma ve yorum sınırı doğrulanır | GEM CC BY-SA, ISC yerel | Model değişimi, eksik fay, birimler |
| P1 Artçı üyeliği | Dizi ve arşiv kökeni | Artçı Deprem | Diziye bağlı sayfalı üyeler, UTC, büyüklük ve geometri | Ana şok, eşik ve yarı-açık pencere örneklemi tutarlı | ISC yerel | Kohort değişimi, ters istek yarışı, BFF |
| P1 Gözlenen zaman serisi | Doğrulanmış üyelik | Artçı Deprem | UTC orijin, gün dilimi, kayıtlı histogram ve kapsam | Toplam üyelik ve dilimler uyumlu | ISC yerel | t = 0, boş dilim ve kayıt eksikliği |
| P0 Sisam 184/186 farkı | İki kaynak artefaktı | Artçı Deprem | Olay kimliği ve dışlama izi | İki olayın dahil/dışarıda kalma nedeni kanıtlanır | ISC yerel | Çözüm sonrası sabit kohort sayısı |
| P0 Güncel holdout | Dizi ve model kimlikleri | Artçı Deprem | Yarı-açık pencere, train/holdout sınırı, ölçüt ve model sürümü | Sızıntı denetimi ve kronoloji doğrulanır | ISC yerel | Sınır olayları, eski şema ve uyumsuz kayıt |
| P2 STAI, belirsizlik ve ayrıştırma | Cohort ve yöntem arşivi | Artçı Deprem | Duyarlılık, ortak belirsizlik veya üyelik için ayrı kayıtlar | Bilinmeyen belirsizlik ve arşiv kapsamı açık | ISC yerel | Null belirsizlik, Ege dışı kapsam |
| P0 EQ-7R GMM senaryoları | Özgün exact kayıtlar | Yer Hareketi | Kimlik, kaynak kesiti, parametrik uzaklık, PGA, P16/P84, sigma | Uzaklık ve birim kanıtı, belirsizlik ve checksum doğrulanır | Katkılı veri yerel | Eski kimlik, eksik uzaklık, aralık ve fixture ayrımı |
| P0 ESHM20 sayısal tehlike | Doğrulanmış HTTPS ve lisans | Yer Hareketi | Sayısal eğri veya raster, konum, birim, referans zemin, sürüm | Aşılma eksenleri, referans kaya ve kaynak ürün eşleşir | Ürün lisansı ayrı doğrulanır | TLS engeli, metadata-only, birim ve mekânsal sınır |
| P1 Kaynak köken zinciri | Edinim ve uzlaştırma kimlikleri | Kaynak Merkezi | Kesit→edinim→revizyon bağları ve erişim durumu | Ortak AOI yerine kayıtlı ilişki doğrulanır | Sağlayıcı bazlı, ISC yerel | Boş bağ, sahte bağ, harici erişim reddi |

Sorgu planı, zaman aşımı, izin listesi ve okuma rolü regresyonlarını yük testiyle doğrula. ISC katkılı veride `LOCAL_RESEARCH_ONLY` ve `PUBLIC_SERVING_FAIL_CLOSED_REQUIRED` geçerlidir. [Atlas teknik devri](EARTHQUAKE_ATLAS_BACKEND_ENHANCEMENT_HANDOFF.md) · [Analiz kullanılabilirliği](EARTHQUAKE_ANALYSIS_AVAILABILITY.md)
