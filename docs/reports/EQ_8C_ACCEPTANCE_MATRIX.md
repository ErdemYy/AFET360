# EQ-8C kabul matrisi

Faz **ACCEPTED / CLOSED — DOCUMENTED_LIMITATIONS**. 2 Aralık 2026 tarihinde görsel ve mevcut kapsam kabul edildi. PASS, PARTIAL, BLOCKED, FAIL ve NOT_RUN yazılım ve kapsam kanıtını değerlendirir. Kullanıcı görsel kabulü ve bağımsız bilimsel doğrulama ayrı kalır.

| # | Ölçüt | Sonuç | Kanıt veya açık kapsam |
| --- | --- | --- | --- |
| 1 | EQ-8B inceleme çözümü | PASS | Pilot 3B, katalog kapsamı ve backend devri. Kullanıcı görsel onayı kaydedildi. |
| 2 | EQ-8B referans CI | PASS | `bf90d8c`, Review CI `46877829351`. |
| 3 | Arazi hazırlığı | PASS | Dört doğrulanmış COG, `DISPLAY_READY`, gerçek Terrarium PNG ve Edge 3B görüntüsü. |
| 4 | Atlas katalog ölçeği | PASS | Bbox, filtre, toplam ve agregasyon devri teslim edildi. Tam katalog ölçek uygulaması backend kapsamına kaldı. |
| 5 | Backend freeze | PASS | API, bilimsel algoritma, migration, aktarım ve bağımlılık dosyalarında diff yok. |
| 6 | Ajan izolasyonu | PASS | Deprem worktree’si, izole DB, ayrı geçici kalite Compose projesi. Ana arşiv salt okunur. |
| 7 | Tasarım tutarlılığı | PASS | Mevcut araştırma gezinmesi, panel tokenları ve MapLibre tabanı. |
| 8 | Sismisite rotası | PASS | Canlı tarayıcı ve üretim derlemesi. |
| 9 | Kümelendirme rotası | PASS | Canlı tarayıcı ve üretim derlemesi. |
| 10 | Gerçek API | PASS | Kayıtlı üç sismisite ve üç küme çalışmasının BFF yanıtları doğrulandı. |
| 11 | Çalışma seçimi | PASS | Canlı seçim ve geciken önceki yanıt testi. |
| 12 | Snapshot/kohort kimliği | PASS | Açık run isteği, yanıt doğrulama, bağlam ve snapshot taşıyan link. |
| 13 | MFD | PASS | Gerçek artımlı/birikimli log çizimi ve tablo. Sıfır değerler tabloda. |
| 14 | Gutenberg–Richter | PARTIAL | Kalıcı Aki–Utsu ve koşullu uyum çizgisi. Tinti–Mulargia sonucu API’de yok. |
| 15 | Güven aralığı | PASS | Olay ve blok bootstrap %95 alt/üst sınırları görünür. |
| 16 | Mc karşılaştırması | PASS | MAXC, MBS, GFT90, GFT95 ve sansür/örneklem alanları. |
| 17 | Mekânsal Mc | PASS | Sürümlü 0,75° hücre sınırları, Mc, durum, b güven aralığı ve kıyı sınıfı. |
| 18 | Zamansal Mc | PARTIAL | Gerçek dönem ve yöntem tablosu. İzole API’de snapshot başına tek pencere. |
| 19 | Derinlik dağılımı | PASS | Gerçek histogram, sabit/eksik/bilinmeyen derinlik ve ölçüm özeti. |
| 20 | Sismisite oranı | PASS | Kayıtlı yıllık dönemler, maruziyet ve kısmi dönem açıklaması. |
| 21 | Olaylar arası süre | PASS | Saniye biriminde gerçek tarihsel özet. |
| 22 | Bilimsel kümelendirme | PASS | ST-DBSCAN, DBSCAN, kesin HDBSCAN kalıcı çalışmaları. |
| 23 | Küme haritası | PARTIAL | Bilimsel merkezler, AOI kutusu ve GEM katmanı. Bilimsel hull, üye ve gürültü geometrileri API’de yok. |
| 24 | Küme inceleyici | PARTIAL | Üye/rol, kimlik, yöntem, büyüklük, zaman ve merkez. Üye derinlik, dağılım ve kümeye özgü fay mesafesi eksik. |
| 25 | Üye sayfalama | PASS | Kalıcı üye tablosu, gerçek offset/limit, geçerli aralık ve toplam. |
| 26 | HDBSCAN yöntem ayrımı | PARTIAL | Kesin Prim canlı doğrulandı. Yaklaşık run arşiv özeti kapsamında. |
| 27 | Kararlılık | PASS | Canlı ST-DBSCAN ARI/AMI ve gerçek parametre değişikliği. Diğer run’larda ayrı eksik durum. |
| 28 | KDE | PASS | Kayıtlı hücre merkezleri, yoğunluk değerleri ve olay/km²/yıl birimi. |
| 29 | Moran I | PASS | Küresel I, permütasyon p, ağırlık ve destek alanları. |
| 30 | Fay ilişkisi | PARTIAL | GEM yüzey izine 2B uzaklık, tek null model, çoklu karşılaştırma ve EQ-H3 kısmi destek. |
| 31 | Eksik analiz durumları | PASS | `NOT_PERSISTED_IN_DB`, `ARCHIVE_SUMMARY_ONLY`, ayrı bağlantı ve şema hatası. |
| 32 | Bilimsel uyarılar | PASS | Tarihsel araştırma, resmî uyarı/EEW ve nedensellik sınırları. |
| 33 | Kaynak hakları | PASS | ISC yerel fail-closed, GEM lisansı ve Copernicus atfı. |
| 34 | TR/EN | PASS | Her iki rotada tarayıcı ve görsel kanıt. |
| 35 | Açık/koyu tema | PASS | Her iki rotada tarayıcı ve görsel kanıt. |
| 36 | Duyarlı düzen | PASS | 1920, 1440, 1280, 768, 390, 320 px, belge genişliği denetimi. |
| 37 | Erişilebilirlik | PARTIAL | Klavye ile seçiciler ve semantik tablo/harita alternatifi. Ekran okuyucu ve bağımsız WCAG oturumu yapılmadı. |
| 38 | Tarayıcı QA | PASS | Canlı EQ-7R, gerçek 3B ve ayrı ağ fixture kontrolleri. |
| 39 | Performans | PARTIAL | Yerel tarayıcı ölçümü. Çoklu cihaz ve yayın ortamı profili yapılmadı. |
| 40 | Testler | PASS | Full kalite sonuçları, canlı tarayıcı ve ağ fixture sonuçları teslim raporunda. |
| 41 | Güvenlik | PASS | Yerel servis sınırı testi, Actionlint, Gitleaks ve bağımlılık denetimleri. |
| 42 | Graphify | PASS | Yerel artımlı kapsam, kaynak hash’leri ve graf kanıtı. |
| 43 | Güncel Review CI | PASS | Draft PR #7 yürürlükteki HEAD kontrolü. Kanıt bağlantıları teslim raporunda. |
| 44 | EQ-8D durumu | PASS | EQ-8C inceleme referansında `NOT_STARTED`. Kapanışta kullanıcı EQ-8D başlangıcını ayrıca onayladı. |
| 45 | Main merge | PASS | Draft PR açık, main merge ve force push yapılmadı. |
