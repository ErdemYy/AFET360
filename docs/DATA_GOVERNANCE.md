# Veri yönetişimi

Her ürün için sahibi, sağlayıcı, kaynak URL'si, erişim yöntemi, sürüm, lisans, kullanım amacı, atıf, saklama ve paylaşım kararı bulunan bir kayıt açılır. Onaysız kaynak karantinada kalır. Araştırma, türev ürün, ticari kullanım ve yeniden dağıtım kararları ayrı kaydedilir. Kaynak koşulu değiştiğinde yeni edinim gözden geçirilir, eski görünüm açıkça işaretlenir.

1. **Raw** değişmez obje ve manifest. İçerik hash'i, indirme zamanı, kaynak zamanı, ürün kimliği ve koşul sürümü tutulur.
2. **Quality** şema, birim, CRS, geometri, zaman, aralık, tekrar, NoData ve kapsama ölçülür. Girdi içeriği sebepleriyle kabul veya karantinaya ayrılır.
3. **Normalized** UTC ve ortak veri modeli, kaynak değer ve revizyon bilgisiyle saklanır. Geç gelen revizyon ayrı tutulur.
4. **Derived** kod sürümü, model, girdi manifesti, parametre, iş kimliği ve çıktı hash'iyle izlenir. Tek bir analizden tüm girdilere geriye gidilebilir.
5. **Published** veri kökeni, lisans atfı, kalite, kaynak gecikmesi ve belirsizlik arayüz ve dışa aktarımda görünür.

Partner kaynağıyla kısıt yoksa Phase 2 için önerilen varsayılanlar, geçici indirme 24 saat, karantina 30 gün, yenilenebilir raw cache 90 gün. Deney girdileri lisans ve araştırma saklama onayıyla hash veya izinli immutable kopya kullanır. Pilot ortak disk üst sınırı 20 GiB. Saklama işi referanslı kanıtı veya yasal koruma altındaki kaydı silmeden önce kontrol eder. Kişisel bölge/kimlik verisi minimum tutulur, silme talebi ana kayıt, bildirim ve yedek saklama politikasına yansır.

Sağlayıcı için milyar ölçekli global istek yerine AOI, tarih ve değişken kısıtları uygulanır. Gözlenen freshness sağlayıcının beyan ettiği yayın aralığıyla birlikte raporlanır. Eski veriye STALE, eksik kapsam için PARTIAL veya INSUFFICIENT_DATA uygulanır. Tek kaynak kesintisi başka kaynağı eşdeğer gözlem olarak göstermeyi gerektirmez.

[Kaynak envanteri](DATA_SOURCES.md) · [Sözleşmeler](DATA_CONTRACTS.md) · [Güvenlik](SECURITY_MODEL.md)

## Phase 1B veri kökeni

Kaynak, ürün ve içerik revizyonu ayrı kimlik alır. Sağlayıcı ve lisans kaynak ürününde, yayın/erişim/ingest ve doğrulama kanıtı içerik sürümünde, işlem ve yapılandırma hash'leri provenance zincirinde durur. Büyük raster, uydu verisi ve model artifact'ı satıra gömülmez. Parquet, GeoParquet ve COG ileride yerel, yetkili nesne referansı ve SHA-256 ile ilişkilendirilebilir. Referanslarda kısa ömürlü link token'ı ve erişim sırrı tutulmaz.

Coverage mask geçerli gözlem kesrini ve etiket protokolü sürümünü sağlayabilirse `OBSERVED_NEGATIVE` kullanılabilir. Eksik fırsat ve bilinmeyen kapsama ayrı kalır. Sentetik veriler gerçek gözlem, eğitim ve tahmin akışından ayrılır. Bu fazdaki yapay entegrasyon örnekleri geçici test veritabanında kalır. [Şema](DATABASE_SCHEMA.md) · [Etiketleme](research/LABELING_PROTOCOL.md)

## Phase 2A erişim kanıtı ve bilimsel provenance

Erişim probu istek başarısı ve temel şema kontrolünü kaydeder. Bu kanıtta response hash, UTC erişim zamanı, provider ID, içerik tipi ve güvenli sonuç var. Üretim yetkisi ve veri tablosu yazımı ayrı. Bilimsel edinim açılırsa SourceDataset, SourceRevision, IngestionRecord ve ProvenanceRecord zinciri ile kaynak ve sürüm, format/CRS/birim, lisans, checksum, kalite, kapsama, gözlem, yayın, erişilebilirlik, retrieval ve valid time tutulur. Bilinmeyen yayın saati null olarak kalır. [Erişim politikası](DATA_ACCESS_POLICY.md)

## Canlı meteoroloji makbuzu

CC BY 4.0 Open-Meteo pilot ham JSON'u açık tek seferlik tutma seçeneğiyle, 16 KiB/iş sınırında ve yerel PostgreSQL'de kalır. Sadece yetkili worker/veritabanı sahibi okuyabilir. Uygulama rolü güvenli makbuz sütunlarını okur. Schedule ham veri tutmaz. Makbuz SHA-256, istek imzası, parser sürümü, lisans/atıf ve provenance referansıyla normalizasyonu izler. Ham gövde ve tam meteorolojik seri Git, Graphify ve QA belgelerine alınmaz. [Entegrasyon ve lisans](OPEN_METEO_INTEGRATION.md)

## Canlı NASA FIRMS makbuzu (Phase 2C)

NASA EOSDIS VIIRS CSV yanıtları tek seferlik `--retain-raw` bayrağıyla (2 MiB/iş üst sınırı) yalnız yerel PostgreSQL `operational.firms_ingestions` tablosunda kalır; schedule ham CSV tutamaz ve `afet360_app` `raw_body` sütununu okuyamaz. `MAP_KEY` path segmentinde `/[REDACTED]/` ile maskelenir; ham CSV, anahtar ve tam URL Git, Graphify ve QA belgelerine alınmaz. [NASA FIRMS entegrasyonu](NASA_FIRMS_INTEGRATION.md)

## Deprem ve tarihsel kayıt

USGS pilotu üçüncü taraf veya hak belirsiz katalog verisini reddeder. AFAD yalnız erişim kanıtı tutar. Tarihsel planın ham gövdesi yerel DB'de sınırlı rol erişimindedir. Bilimsel metadata manifestte, karantina sabit kodla tutulur. [Manifest](DATASET_MANIFEST_SPEC.md) · [Karantina](DATA_QUALITY_AND_QUARANTINE.md)

## OSM katmanının lisans ve dağıtım politikası

Muğla katmanı ODbL 1.0 kaynağı ve türetilmiş snapshot hash'iyle ayrı izlenir. Kullanım ve sunum atfı © OpenStreetMap contributors. Veri olarak dağıtımda ODbL lisans bağlantısı ve geçerli bildirimler korunur. Kamuya açık sunumdan önce türetilmiş veritabanı, bağımsız katmanlardan oluşan kolektif veritabanı ve üretilmiş eser ayrımı değerlendirilir.

ODbL katmanı kolektif veritabanında kendi koşullarını korur. Kamuya açık kullanılan türetilmiş veritabanı veya ondan üretilmiş eser için uygulanabilir aynı lisansla paylaşım ve makinece okunabilir kopya ya da değişiklik dosyası koşulları doğrulanır. GitHub erişim düzeyi bu incelemenin yerine geçmez. Kaynak kodu ve diğer bilimsel veri ürünleri kendi lisanslarıyla izlenir. Tile hizmeti ayrı kullanım koşullarına tabidir. [OSM telif ve atıf](https://www.openstreetmap.org/copyright) · [ODbL 1.0 §4](https://opendatacommons.org/licenses/odbl/1-0/) · [Pilot referansı](MUGLA_PILOT_BOUNDARY.md)

## Phase 3A coğrafi veri kökeni

Muğla pilot referansı ODbL 1.0 ve © OpenStreetMap contributors atfıyla tutulur. AOI ve grid lineage'i aynı kaynak revizyonunu izler. Üçüncü taraf payload'ları, gerçek geometri ve yedekler yerel kullanımda kalır. Kamuya açık dağıtımda türetilmiş veritabanı, kolektif veritabanı ve üretilmiş çıktı koşulları ayrı incelenir. [Coğrafi veri yönetişimi](GEOSPATIAL_ARCHITECTURE.md)

## Phase 8 — Heyelan LS-0 Lisans ve İzlenebilirlik Politikası

Heyelan veri kaynakları fail-closed yönetilir: MTA/AFAD görüntüleyicilerinden izinsiz WMS/WFS extraction veya scraping yasaktır; lisansı doğrulanmayan (`LICENSE_REVIEW_REQUIRED`), ücretli (`PURCHASE_REQUIRED`), kimlik doğrulama bekleyen (`AUTH_REQUIRED`) veya Türkiye kapsamı olmayan (`NO_TURKEY_COVERAGE` — Copernicus EGMS) kaynaklar üretime alınmaz. Tarihsiz envanter poligonlarına uydurma `occurrence_date` atanamaz; ham kaynak kayıtları ile kanonik olaylar ayrı saklanır. [Heyelan Veri Kaynağı Sicili](landslide/LANDSLIDE_DATA_SOURCE_REGISTRY.md) · [Veritabanı Tasarımı](landslide/LANDSLIDE_DATABASE_DESIGN.md)
