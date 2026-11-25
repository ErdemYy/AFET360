# Phase 3B teknik kabul matrisi

25 Kasım 2026. Bu tablo otomatik ve teknik uygulama kanıtlarını kaydeder. Kullanıcının 25 Kasım 2026 tarihli genel görsel teslim onayı ve PR #3 kapanış koşulları [nihai kabul kaydında](PHASE_3B_FINAL_ACCEPTANCE.md) ayrı belgelenmiştir.

| # | Kriter | Sonuç | Kanıt |
| ---: | --- | --- | --- |
| 1 | Koyu PNG bulundu ve incelendi | PASS | PNG imzası, 1672 × 941 ve SHA-256. Referans analizi. |
| 2 | Açık PNG bulundu ve incelendi | PASS | PNG imzası, 1672 × 941 ve SHA-256. Referans analizi. |
| 3 | Referans dosyaları korundu | PASS | İki SHA-256 tekrar eşleşti. Tasarım klasörü Git ve graf dışında. |
| 4 | Tasarım sistemi oluşturuldu | PASS | Tema token’ları ve bileşen kuralları. Tasarım sistemi belgesi. |
| 5 | AFET360 marka alanı | PASS | Özgün radar SVG ve her iki tema. Görsel kullanıcı kabulü bekleniyor. |
| 6 | Üst gezinme işlevsel | PASS | Altı mod ve browser geri/ileri testi. |
| 7 | Sol panel yerleşimi | PASS | 01–02 ve 15–16 görselleri. Görsel kullanıcı kabulü bekleniyor. |
| 8 | Sağ panel yerleşimi | PASS | 13–14 görselleri. Görsel kullanıcı kabulü bekleniyor. |
| 9 | Merkezde baskın harita | PASS | 01–02 ve responsive görseller. |
| 10 | Alt zaman kontrolü | PASS | Tarih aralığı, boş sonuç, sıfırlama ve UTC histogramı. |
| 11 | Tipografi tutarlı | PASS | Sistem sans-serif ve sayısal monospace. İki tema görselleri. |
| 12 | İkonlar tutarlı | PASS | Lucide ve özgün marka işareti. Görsel QA. |
| 13 | Efektler kontrollü | PASS | Kısa hover, kamera ve yükleme animasyonu. Reduced motion doğrulandı. |
| 14 | Koyu tema | PASS | 01, 03, 05, 07, 09, 11, 13, 15 ve 17. |
| 15 | Açık tema | PASS | 02, 04, 06, 08, 10, 12, 14, 16 ve 18. |
| 16 | Gerçek MapLibre | PASS | v6.19.0 WebGL canvas ve yerel worker. |
| 17 | Basemap lisansı | PASS | OpenFreeMap, OpenMapTiles, OSM ve upstream koşulları kaydedildi. |
| 18 | Görünür atıf | PASS | Chromium masaüstü, tablet ve mobil. Altlık kesintisinde OSM atfı. |
| 19 | Gerçek AOI | PASS | Yerel API yanıtı, gerçek bounds ve canvas. |
| 20 | Pilot referans sınırı | PASS | Gerçek GeoJSON ve işlevsel katman kontrolü. |
| 21 | 229 adet 10 km hücre | PASS | Yerel veride 229 sonuç. |
| 22 | 813 adet 5 km hücre | PASS | Yerel veride 813 sonuç. |
| 23 | Grid pagination | PASS | 100 kayıt sınırı, 413 bölme ve tekilleştirme Vitest. Gerçek sayfalar ve CI fixture. |
| 24 | Grid çözünürlük geçişi | PASS | Yerel 229 → 813 → 229. CI fixture iki çözünürlük. |
| 25 | Zoom kontrolleri | PASS | Chromium'da harita zoom göstergesi artış ve azalışı doğruladı. |
| 26 | Fit AOI | PASS | Gerçek bounds ile altı cihaz genişliğinde. |
| 27 | Compass ve ölçek | PASS | Ölçek görüntülerde görünür. Sağ fare ile döndürme ve kuzeye sıfırlama Chromium'da doğrulandı. |
| 28 | Görünürlük kontrolü | PASS | Grid aç/kapat, görünmeyen harita öğesi ve lejand tutarlılığı. |
| 29 | Opaklık kontrolü | PASS | Klavye Home ve End, MapLibre paint ve lejand. |
| 30 | Aktif katman lejandı | PASS | Grid ve opaklık Playwright doğrulaması. |
| 31 | FIRMS tarihsel katmanı | PASS | 03–04 ve 138 tarihsel sonuç. |
| 32 | 138 tarihsel kayıt | PASS | Yerel browser 138 sonuç, katalog iki sayfa. |
| 33 | FIRMS detayı | PASS | Edinim, güven sınıfı, FRP MW ve Kelvin. |
| 34 | FIRMS canlı ürün boş durumu | PASS | 0 kayıt ve üç önceki EMPTY_VALID makbuzu. |
| 35 | Canlı meteoroloji | PASS | Üç saklanan tahmin örneği. |
| 36 | Tarihsel meteoroloji | PASS | İki arşiv noktası ve ayrı ürün manifestleri. |
| 37 | Requested / returned konum | PASS | Haritada ayrı sembol ve çizgi, gerçek metre farkı. |
| 38 | Meteoroloji grafiği | PASS | Canlı tahmin saatlik seri, birimler ve boş saat kesintisi. Arşiv için manifest/konum. |
| 39 | USGS tarihsel katmanı | PASS | Bir katalog olayı, 07–08. |
| 40 | USGS olay/revizyon ayrımı | PASS | Harita revizyonu, katalog kimliği ve geçmiş. |
| 41 | AFAD lisans kapısı | PASS | HTTP erişimi ve kalıcı saklama izni ayrı. AFAD olayı gösterilmiyor. |
| 42 | UNKNOWN kapsam | PASS | UI, hücre özeti, kaynak ve veri kalitesi. |
| 43 | NoData | PASS | NOT_SAMPLED hücre özeti, ürün bazlı nötr katman ve 226 örneklenmemiş primary hücre. |
| 44 | As-of false | PASS | Kaynak yanıtları, manifestler, DB doğrulaması. |
| 45 | Sahte risk skoru bulunmuyor | PASS | Hücre halkası kaydı bulunan üç veri türünden mevcut olanları sayıyor. |
| 46 | Grid seçimi | PASS | Gerçek MapLibre polygon hit-testing, seçili outline ve inspector. |
| 47 | Grid inspector API kullanımı | PASS | Cell detail ve summary gerçeğe bağlı. CI fixture ayrı. |
| 48 | Feature seçimi | PASS | Grid ve meteoroloji noktası gerçek canvas tıklamasıyla seçildi. Termal ve USGS kaydı erişilebilir listeden açıldı. |
| 49 | Filtre sistemi | PASS | Güven, VIIRS ürün/uydu, AOI, görünüm bbox, büyüklük/tür, meteoroloji konumu ve UTC tarih tarayıcıda sınandı. |
| 50 | Tarih aralığı | PASS | UTC doğrulama, yanlış tarihte sıfır ve reset ile 138. |
| 51 | Arama ve lookup | PASS | Gerçek WGS84 koordinatı ve OUTSIDE_AOI. BOUNDARY_TIE, ayrı deterministik Playwright fixture ile doğrulandı. |
| 52 | Ana Harita | PASS | 01–02 ve gerçek canvas. |
| 53 | Orman Yangını | PASS | 03–04, 15–16 ve canlı/tarihsel ayrımı. |
| 54 | Meteoroloji | PASS | 05–06, üç canlı nokta, iki arşiv edinimi ve canlı saatlik seri. |
| 55 | Deprem | PASS | 07–08, olay ve revizyon. |
| 56 | Veri Kalitesi | PASS | 09–10, 288 ilişki ve örneklenmemiş sayıları. |
| 57 | Veri Kaynakları | PASS | 11–12, sağlayıcı sicili, AFAD ve manifestler. |
| 58 | Ayarlar | PASS | Tema, dil, grid, vektör, panel tercihleri ve azaltılmış hareket. Yerel tercihler doğrulandı. |
| 59 | Tema yenileme sonrası korunuyor | PASS | Gerçek browser ve izole Playwright. |
| 60 | TR/EN | PASS | Dil geçişi ve İngilizce arama/menü. Kaynak metinleri bilimsel sağlayıcı bağlamında korunuyor. |
| 61 | 1920 × 1080 | PASS | 16 masaüstü kanıtı. |
| 62 | 1366 × 768 | PASS | 19 numaralı ekran görüntüsü ve overflow kontrolü. |
| 63 | Tablet | İlk PASS geçersiz · 3B-R PASS | İlk `20_Tablet.png` görüntüsü logo, menü ve araç çakışmasını gösteriyor. Revizyonda 768 × 1024 ve 1024 × 768, Türkçe ve İngilizce DOM sınırları ve yeni ekran görüntüleriyle doğrulandı. [Önce ve sonra](PHASE_3B_R_REPORT.md#tablet-ve-mobil) |
| 64 | Mobil | PASS | 390 × 844, 17–18, panel ve atıf. |
| 65 | Klavye gezinme | PASS | Tab/Enter/Escape, slider Home/End, erişilebilir kayıt seçimi. Tam WCAG denetimi yapılmadı. |
| 66 | Reduced motion | PASS | Chromium tercih emülasyonu ve uygulama ayarı kontrolü. |
| 67 | Loading | PASS | Bağımsız katman yükleme ve API isteği. Yavaş dış altlık ölçümü. |
| 68 | Error ve empty | PASS | Gerçek tarih sonucu boş ve 503 enjeksiyonu. |
| 69 | Nötr altlık fallback | PASS | 21 numaralı görüntü, canlı yerel API ve engellenen tile. |
| 70 | Ölçülmüş performans | PASS | Yerel Chromium gerçek pilot ölçümü. Üretim SLA’sı değerlendirilmedi. |
| 71 | Frontend unit test | PASS | 9 Vitest, başarılı. |
| 72 | Playwright kritik akışları | PASS | 2 izole Playwright ve ayrı gerçek veri Chromium QA. |
| 73 | Production build | PASS | Next.js Turbopack production build başarılı. |
| 74 | Önceki bilimsel kayıtlar | PASS | DB kimliği, satır hash’leri, Phase 3A yeniden üretim eşleşmesi ve kapalı schedule. |
| 75 | Güvenlik | PASS | Full Gitleaks, pnpm/uv audit ve sabit API izin listesi negatif testleri. |
| 76 | Graphify | PASS | Yerel AST ve Markdown artımı, kapsam hash kontrolü. |
| 77 | En az 18 gerçek ekran görüntüsü | PASS | 22 PNG, görüntü manifesti ve galeri. |
| 78 | Görsel referans karşılaştırması | PASS | Koyu/açık PNG analizi, ilk ve son Chromium görüntüleri. |
| 79 | Önceki QA kanıtları korundu | PASS | Git QA alanlarında yalnız yeni phase-3b kayıtları. Önceki yerel kanıtlar ayrı dizinlerde. |
| 80 | Phase 3C ve 4 başlangıcı yok | PASS | Yol haritası ve proje durumu. Migration head 0009. |

Kanıtlar [teslim raporu](PHASE_3B_REPORT.md) ve [görsel QA](PHASE_3B_VISUAL_QA.md) içindedir.
