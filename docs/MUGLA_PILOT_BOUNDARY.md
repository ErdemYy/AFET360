# Muğla akademik pilot referans sınırı kabulü

25 Kasım 2026 · Kullanıcı onayı · ACCEPTED

AFET360, Muğla için OpenStreetMap relation `223136`, sürüm `78`, `TR-48`, `admin_level=4` kaynağından daha önce alınan yerel referans poligonunu kabul eder. Onayın kapsamı akademik pilottur. Hukuki mülki idare sınırı statüsü bu kayda atfedilmez. Kaynak güncellemeleri ayrı revizyon ve değerlendirme gerektirir. [OpenStreetMap relation](https://www.openstreetmap.org/relation/223136) · [Edinim kanıtı](qa/phase-2e/verification.json)

| Kanıt | Değer |
| --- | --- |
| Kaynak sürüm zamanı | 24 Kasım 2026, 22:18:22 UTC |
| Edinim zamanı | 25 Kasım 2026, 07:17:53 UTC |
| Edinim yanıtının kayıtlı SHA-256 değeri | `b4705b0a8b90e5e729636dd12b9c27b1ca9e557928e126650844d193a96430c2` |
| Kabul edilen yerel GeoJSON dosyasının SHA-256 değeri | `5db83beccb27d3b9a368a432ff847c501de94133d833cae4af6a3aa063adc693` |
| Koordinat ve geometri | WGS84, SRID 4326, boylam/enlem sıralı iki boyutlu Polygon. |
| Türetim | Nominatim `polygon_geojson=1`, `polygon_threshold=0.001`. Topolojiyi koruyan sadeleştirme toleransı 0,001 derece. |
| Hedefli doğrulama | Yerel dosyanın hash'i, halka kapanışı, sonlu koordinatlar, Polygon tipi ve Shapely/PostGIS geçerliliği doğrulandı. |

İlişki sürümü ve etiketleri önceki OSM API metadata kaydına dayanır. Yanıt hash'i önceki Nominatim yanıt gövdesinin kayıtlı özetidir. O gövde bu oturumda yeniden hash'lenmedi. Kabul edilen bağımsız GeoJSON, sadeleştirilmiş yerel çıktıdır. Sadeleştirilmemiş kaynak geometri ile aynı baytları veya hassasiyeti temsil etmez. Yeni OSM geometri isteği yapılmadı. [Nominatim Lookup](https://nominatim.org/release-docs/develop/api/Lookup/) · [Yeni QA](qa/phase-2-final/mugla-boundary.json)

Sınır geometrisi pilot referanstır. Research AOI, ileride bu referans ve araştırma kurallarıyla ayrı sürümde türetilecektir. Veri sağlayıcılarının request bbox'u sorgu sınırıdır. Uydu gözlem kapsamı, geçiş ve bulut kanıtı gerektiren bağımsız bir veri ürünüdür.

**Atıf** © OpenStreetMap contributors. **Lisans** ODbL 1.0. OSM katmanı ayrı kaynak ve türetim kaydıyla saklanır. Dış dağıtım veya kamuya açık ürün öncesinde uygun atıf ve uygulanabilir veritabanı paylaşım koşulları doğrulanır. Tile sağlayıcısının kullanım koşulu Phase 3B'de ayrıca incelenir. [OSM telif ve atıf](https://www.openstreetmap.org/copyright) · [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) · [Veri yönetişimi](DATA_GOVERNANCE.md)
