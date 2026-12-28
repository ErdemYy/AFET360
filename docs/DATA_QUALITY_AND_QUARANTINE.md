# Veri kalitesi ve karantina

Ortak kabul ilkesi şema, birim, UTC veya edinim penceresi, WGS84, tekrar, lineage ve paylaşım yetkisini ürün semantiğiyle denetler. Tarihsel veri için hatalı pencere, sözleşme ve birim kuralları sınıflanır. Ürün hatası ölçülen değer sayılmaz. `ACCEPTED`, `PARTIAL`, `EMPTY_VALID` ve `QUARANTINED` durumları güvenli metadata'da ayrı tutulur. Gözlem fırsatı, yayın kanıtı, retrieval tazeliği ve kalite ayrı değerlendirilir.

| Kaynak | Kontrol |
| --- | --- |
| Open-Meteo | Saat sırası/sayısı, kaynak birimi, sonlu değer ve boşluk sayısı. Tarihsel örnekte yanlış pencere, saat, konum veya birim karantina. |
| NASA FIRMS | Ürün, uydu, satır şeması, UTC ve bbox, tespit kimliği, NRT/Standard. Geçersiz satır sayısı ve sabit kural kodu. |
| USGS / AFAD | Sağlayıcı kimliği, hak kapısı, source update ve origin, nokta, büyüklük türü ve belirsizlik. Hatalı katalog gövdesi kaydedilmeden reddedilir. |
| Heyelan (LS-0+) | 4 boyutlu taksonomi kanıtı (`UNKNOWN` varsayılan), tarihsiz poligonda `occurrence_date=NULL`, geometri hassasiyeti (`EXACT_FOOTPRINT`/`APPROXIMATE_POINT`/`COARSE_REGION`/`UNKNOWN`), kaynak-vs-kanonik ayrımı ve fail-closed lisans kapısı. Envanter boşluğu negatif etiket sayılmaz. |

Karantina kaydı kabul edilen gözlem veya bilimsel revizyon üretmez. Hata kodu, plan, parser, UTC retrieval ve gövde hash'i bulunur. Ham içerik ve sağlayıcı hata metni karantina API'sine girmez. Kısmen geçerli FIRMS satırları kabul edilir, ayrıştırılamayan satırlar toplu ve sabit kodla raporlanır. İşin çalışması ile verinin kabulü ayrı durumlardır. [Read API](API_CONTRACTS.md)
