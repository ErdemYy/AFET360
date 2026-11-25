# Muğla araştırma coğrafyası

Phase 3A PostGIS içinde kabul edilmiş pilot referansı, sürümlü araştırma AOI'sini, iki deterministik kare grid'i ve kaynak noktalarının sürümlü mekânsal ilişkilerini üretir. Phase 1B'nin `spatial_regions`, `grid_definitions` ve `spatial_cells` tabloları kullanılır. `reference_boundaries`, `aoi_manifests`, `grid_manifests`, `grid_cell_metrics` ve `spatial_associations` bunlara eklenir. Araştırma geometrisi ve kaynak noktaları salt okunur API ile yerel olarak sorgulanır. [API sözleşmesi](GEOSPATIAL_API.md)

## Kaynak ve AOI

OSM relation 223136 sürüm 78, TR-48, admin_level 4, 25 Kasım 2026'da kabul edilen ve SHA-256 ile sabitlenen yerel girdidir. Girdi iki boyutlu boylam/enlem Polygon'dur. Sözleşme tip, aralık, sonluluk, halka kapanışı, nokta sayısı ve Shapely topolojisi kontrolü yapar. PostGIS ikinci kez geometri, SRID ve metrik alanı denetler. Geçersiz girdi işlemi geri alır. İleride onarım gerekirse orijinal girdi, yöntem, tip/topoloji ve alan farkı ayrı türetim sürümünde tutulur. [Muğla referans kaydı](MUGLA_PILOT_BOUNDARY.md)

`mugla-research` v1, `IDENTITY_NO_BUFFER` ile aynı kapsamı ayrı UUID ve provenance altında taşır. Saklama ve sunum SRID 4326, çalışma SRID 32635'tir. Kaynak referans geometri, sürüm zamanı, edinim zamanı, lisans, iki ayrı kaynak hash'i, canonical normalize EWKB hash'i, alan, bounds ve türetim parametreleri izlenir. Nominatim'in 0,001 derece sadeleştirmesi geçerlidir. Bu sürümde kaynakta bir dış halka ve sıfır iç halka bulunur. Coğrafi bileşenler için ayrı ada veya kara/su sınıflandırması elde edilmedi. AOI'nin amacı geometrik ilişkilendirmedir. Hukuki sınır niteliği, sağlayıcı request bbox'u, doğrulanmış kara maskesi ve uydu gözlem kapsamı bağımsız sözleşmelerdir. [CRS kararı](adr/0010-mugla-research-crs.md)

## Grid ve sınır sahipliği

10.000 m `PRIMARY` ve 5.000 m `SENSITIVITY` aynı EPSG:32635 (0,0) metrik origin'ini kullanır. PostGIS `ST_SquareGrid`, projected AOI ile aday kareleri keser. Yalnız poligonal ve pozitif alanlı kesişimler kalır. Pozitif sliver'ların tamamı korunur. Nominal alanlar 100 ve 25 km²'dir. Metrik clipped geometri, alan ve kesişim oranı saklanır. Tam kare ve nominal merkez deterministik indekslerden, temsil noktası clipped geometri içinde `ST_PointOnSurface` ile türetilir. WGS84 geometrisi GeoJSON ve GiST bbox sorguları için saklanır. Metrik hesaplar doğrudan projected clipped geometriye dayanır.

Grid UUIDv5, AOI UUID, sürüm, SRID, origin, çözünürlük ve algoritmaya bağlıdır. Cell UUIDv5 mevcut `grid_cell_id` sözleşmesindeki satır/sütun düzenine uyar. Manifest sıralı kimlikleri, normalize NDR EWKB hash'ini, indeks extent'ini ve üretim parametrelerini içerir. Canonical JSON hash'ine hesaplama zamanı girmez. Alt hücre parent indeksleri `floor(row/2)` ve `floor(column/2)` ile hesaplanır. Kıyı hücrelerinde nominal dört çocuğun yalnız pozitif alanlı olanları saklanır.

Atamada önce saklanan WGS84 AOI üzerinde `ST_Covers` kullanılır. AOI içindeki nokta UTM'de altı ondalık metreye yuvarlanır. Half-open indeks sahipliği, ortak kenar veya köşede doğu/kuzey hücresine öncelik verir. Adayın örtmesi veya projected geometriye en çok 1 µm mesafe gerekir. Sahip hücre pozitif alanla oluşmamışsa kapsayan komşular satır ve sütun sırasıyla değerlendirilir. Hiçbiri uygun değilse `BOUNDARY_TIE` kaydedilir. AOI kapsamayan nokta `OUTSIDE_AOI` ve boş hücre kimliğiyle kalır.

Geometrik regresyon bütçesi grid başına 0,1 m²'dir. Grid birleşiminin boşluğu, dışarı taşma, ölçülen alan farkı ve çakışma ayrı doğrulanır. GeoJSON'da 15 ondalık basamak ve sağ el kuralı kullanılır. Gelecekte sunum sadeleştirmesi için ayrı türetim, açık metrik tolerans, kaynak ve çıktı hash'i, topoloji ve alan farkı gerekir. [PostGIS ST_SquareGrid](https://postgis.net/docs/ST_SquareGrid.html) · [RFC 7946](https://www.rfc-editor.org/rfc/rfc7946)

## Nokta ilişkileri ve gözlem kapsamı

İlişki kimliği grid, kayıt türü, orijinal kayıt UUID'si ve algoritma sürümünden oluşur. Grid AOI sürümünü belirler. Kayıtlar kaynak revizyonu, provenance, hesaplanma zamanı, geçerli zaman aralığı, atama durumu, eşleştirme koordinatı ve veriye özgü bilgiler taşır. Weather ilişkisi forecast run veya tarihsel edinim üzerindedir. Requested ve provider-returned ayrı saklanır. Atama returned nokta üzerinden yapılır ve iki nokta arası UTM mesafesi açıkça etiketlenir. Sağlayıcının native model grid'i ile 10/5 km araştırma grid'i bağımsızdır.

FIRMS ilişkisi gözlem kimliği, orijinal nokta, acquisition time, uydu, ürün ve ürün sürümü üzerinden kurulur. Tarihsel Standard ve canlı NRT işaretleri korunur. Termal tespit, gözlem sayısıdır. Yangın olayı, yanmış alan ve fiziksel sensör footprint'i bu sayıdan türetilmez. USGS ilişkisi episantr revizyonuna aittir. Event kimliği toplam olay sayısından, revizyon kimliği revizyon sayısından sorumludur. AFAD katmanı kullanım hakları açılana kadar kapalıdır.

`NOT_SAMPLED` meteoroloji örneği bulunmayan hücreyi işaretler. `coverage_status=UNKNOWN` uydu geçişi ve bulut kanıtının işlenmediğini bildirir. Sıfır tespit, gözlem kapsamı veya negatif eğitim örneği üretmez. Veri tazeliği için geçerli zaman ve son ilişki zamanı ayrı sunulur. As-of uygunluğu false kalır. Risk, tahmin, sarsıntı/hasar, interpolasyon veya eğitim çalışması bu veri motorundan yapılmaz.

## Yazma ve koruma

Yönetim CLI'ı kabul edilmiş yerel dosyanın hash'ini doğrular. Tek transaction ve advisory lock ile append-only üretim yapar. Yeniden çalıştırmada UUID, manifest, canonical geometri ve ilişki seti karşılaştırılır. Başarısızlık bütün işlemi geri alır. Yeni tablolar uygulama rolü için SELECT, worker için yazma yetkisi içermeyen modelle korunur. API uygulaması, yönetilen grid hücresi ekleyemez. [Yerel çalıştırma](OPERATIONAL_RUNBOOK.md)

Lisans ODbL 1.0, atıf © OpenStreetMap contributors. Referans, AOI ve grid türetimleri için lineage ve atıf korunur. Dağıtım değerlendirmesinde orijinale dayanan değiştirilmiş veritabanı, bağımsız veri kümeleri içeren kolektif veritabanı ve üretilmiş çıktı ayrı ele alınır. Kamuya açık kullanımda atıf, uygulanabilir paylaşım ve türetilmiş veritabanına erişim koşulları doğrulanır. Özel GitHub deposuna kaynak kod ve redakte QA girer. Yerel geometri ve arşivler hariç tutulur. [OSM atıf ve lisansı](https://www.openstreetmap.org/copyright) · [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)
