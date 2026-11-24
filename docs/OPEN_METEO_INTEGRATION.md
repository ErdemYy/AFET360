# Open-Meteo canlı tahmin entegrasyonu

Phase 2B, Muğla çevresinde seçilen üç WGS84 deneme noktasına sayısal hava tahmini girdisi sağlar. Çıktının türü `FORECAST`, ürünü `LIVE_FORECAST`, kaynak atfı Open-Meteo ve DWD ICON Global'dir. Ölçüm, resmî uyarı ve afet riski ayrı ürünlerdir. Bilimsel performans ve kalibrasyon bu pilot kapsamında değerlendirilmedi. [Bilimsel sınırlar](SCIENTIFIC_BOUNDARIES.md)

## Kaynak incelemesi

24 Kasım 2026 tarihinde incelendi. Desteklenen bölgesel ve küresel modeller, değişkenler, çözünürlük, zaman ve kota ürün sayfalarından kontrol edildi.

| Ürün | Veri anlamı ve Phase 2B kararı |
| --- | --- |
| Forecast API | Güncel değerleri sağlayıcı tahminlerinden sunar. Best Match konuma göre modelleri seçip birleştirebilir. Pilot `models=icon_global` ile sabit bir model ister. [Forecast](https://open-meteo.com/en/docs) · [OpenAPI model listesi](https://github.com/open-meteo/open-meteo/blob/main/openapi/forecast.yml) |
| Historical Weather API | Geçmiş atmosferin yeniden analizi, örneğin ERA5 ve ERA5-Land. Analiz girdisi/karşılaştırma için değerlendirilebilir. [Historical Weather](https://open-meteo.com/en/docs/historical-weather-api) |
| Historical Forecast API | Model koşularının yakın vadeli dilimlerinden birleştirilmiş arşiv serisi. Model bazlı başlangıç tarihi ve üretim zinciri farklıdır. [Historical Forecast](https://open-meteo.com/en/docs/historical-forecast-api) |
| Previous Runs API | Geçerlilik saatine göre sabit 24 saatlik uzaklıklarla önceki tahmin değerleri. Çoğu modelde arşiv 2024'ten itibaren, istisnalar var. [Previous Runs](https://open-meteo.com/en/docs/previous-runs-api) |
| Single Runs API | Belirli `run` başlatma zamanına ait arşiv tahmini. Yayın ve erişim zamanı kanıtı ayrıca gerekli. [Single Runs](https://open-meteo.com/en/docs/single-runs-api) |

DWD ICON Global, Muğla dahil küresel kapsam ve gerekli altı değişkeni sağladığı için seçildi. DWD yerel model ızgarasını nominal 13 km olarak belgeliyor. İnceleme gününde Open-Meteo, düzenli sunum ızgarasını 0,1° (~11 km), ilk 78 saati saatlik, toplam ufku 7,5 gün ve besleme kadansını 6 saat olarak listeliyor. Forecast belgesi `icon_global` için 30 Kasım 2026'da native ızgaraya geçiş bildiriyor. Sağlayıcı koordinat ve değişken davranışı bu değişiklikten sonra yeniden doğrulanmalı. Çözünürlük metadata'sı DWD modeline ilişkin nominal referanstır. DWD ICON Global arşiv ürünlerinde belgelenmiş olsa da Muğla için arşiv tarihleri, yayın gecikmesi ve gerekli değişken bütünlüğü pilotta ölçülmedi. [Open-Meteo DWD](https://open-meteo.com/en/docs/dwd-api) · [DWD ICON teknik kılavuzu](https://www.dwd.de/EN/ourservices/nwp_icon_tutorial/pdf_volume/icon_tutorial2025_en.pdf?__blob=publicationFile&v=3) · [Open-Meteo ürün özeti](https://open-meteo.com/)

Ücretsiz barındırılan API ticari olmayan kullanım içindir. Akademik çalışma bu koşulu sağladığında ücretsiz pilot kullanabilir. Belge kotası günde 10.000, saatte 5.000 ve dakikada 600 çağrının altındadır. Ücretsiz plan aylık 300.000 çağrı üst sınırı listeler. Ticari barındırılan kullanım müşteri endpoint'i ve abonelik ister. Veri CC BY 4.0 altında kaynağa, lisansa ve yapılan değişikliklere atıfla saklanabilir ve yeniden kullanılabilir. Phase 2B yerel, ticari olmayan pilot kapsamında yalnız üç ham JSON yanıtını PostgreSQL'de sakladı. İstek başına sınır 16.384 bayttır. Ham tutma tek seferlik işte açık `--retain-raw` ister. Schedule ham veri tutamaz. HTTP okumaları raw sütununa erişemeyen uygulama rolüyle yürür. Repo, graf ve QA dosyaları ham JSON içermez. [Kullanım koşulları](https://open-meteo.com/en/terms) · [Ticari plan](https://open-meteo.com/en/pricing) · [Atıf ve lisans](https://open-meteo.com/en/licence) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## Örnekleme noktaları

Koordinatlar uzunluk/enlem sırasındadır. Bunlar açıkça tanımlanmış deneme örnekleri ve etiketi temsil eden yaklaşık konumlardır. Yanıtın koordinatı sağlayıcının seçtiği kara hücresinin konumudur. Üç nokta bir idari sınır, araştırma AOI'si, 5 km/10 km üretim grid'i veya il geneli kapsama ölçümü oluşturmaz.

| Nokta | İstenen lon, lat | Pilot yanıtı lon, lat |
| --- | --- | --- |
| `mugla-central`, merkez çevresi | 28.365, 37.216 | 28.375, 37.125 |
| `mugla-coast`, kıyı | 28.271, 36.856 | 28.25, 36.875 |
| `mugla-inland`, iç kesim | 28.142, 37.34 | 28.125, 37.375 |

## Edinim sınırı ve zaman

İş sadece sabit konum kimliği alır. Sağlayıcı host/path, altı izinli değişken, ISO8601 GMT, kara hücresi, kaynak birimleri ve 73 saat konfigürasyonu kodda sabittir. `forecast_hours` sağlayıcının mevcut UTC saatinden başlar. API her sorgu anında bir sonraki UTC saat sınırından 24/48/72 ileri geçerlilik etiketini ve altı değişkenin varlığını ayrı ayrı sayar. Mevcut saat etiketi pilotta saklanır, ileri kapsama hesabı sonraki etiketle başlar. [Zaman semantiği](TEMPORAL_SEMANTICS.md)

Ortak istemci DNS, açık IP, TLS ve hostname, redirect yasağı, 4 saniye bağlantı, 5 saniye okuma, 15 saniye toplam süre ve 16 KiB gövde sınırını uygular. Canlı worker tek HTTP denemesi kullanır. Zaman aşımı, geçici hatalar ve 429 kuyruğun yeniden deneme kurallarına bağlanır. `Retry-After` HTTP istemcisi ve meteoroloji işinin tekrar zamanı tarafından dikkate alınır. Operatörün başlattığı tek seferlik pilot işi bir kuyruk denemesiyle sınırlıdır, schedule işlerinde sınırlı retry vardır. Önerilen schedule nokta başına 6 saatte birdir. Varsayılan iki canlı toplama anahtarı kapalıdır. [Çalıştırma kılavuzu](OPERATIONAL_RUNBOOK.md)

JSON şeması, konum, UTC tipi, saat sıralaması, beklenmeyen aralık, boyut, birim, sonlu sayı ve fiziksel sınırlar bütün olarak doğrulanır. Hatalı belge bir bilimsel kayıt yayımlamaz. `null` kısmi veri kabulüne izin verebilir. Gelecekteki pencere boşsa kayıt reddedilir. [Kalite ve veri modeli](METEOROLOGICAL_DATA_MODEL.md)

## Araştırma için açık gereksinimler

Phase 2E için model ve değişken bazlı arşiv hakkı, Muğla örnekleri, sürümlü veri envanteri, model başlatma zamanı, geçerlilik etiketleri, yayın/erişim kanıtı ve revizyon zinciri ayrı incelenmeli. Phase 4 için seçilen veri sürümü ve yayın kanıtı tahminin as-of kesiminden önce gelmeli. Erişim kanıtı bulunamayan seri için doğrulanmış backtest iddiası kurulamaz. [As-of protokolü](research/FORECAST_TIME_INTEGRITY.md) · [Tarihsel replay](research/HISTORICAL_REPLAY_PROTOCOL.md)
