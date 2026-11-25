# Zaman alanları ve tahmin anı bütünlüğü

API sözleşmeleri UTC offset içeren ISO 8601 kullanır. Python gelen zamanı UTC'ye çevirir ve timezone içermeyen datetime ile epoch sayısını reddeder. Yerel PostgreSQL bağlantısı UTC ve alanlar `timestamptz`. Bütün geçerlilik pencereleri `[valid_from, valid_to)` ve başlangıç bitişten küçüktür.

| Alan | Semantik |
| --- | --- |
| `observed_at` | Sensörün ölçüm veya acquisition zamanı. `first_observed_at`, olayın ilk bilinen gözlemidir. |
| `occurred_at` | Olay katalog bilgisindeki oluş zamanı, bilinmiyorsa null. |
| `published_at` | Kaynak sağlayıcının ilgili revizyonu yayımladığı kanıtlı zaman, bilinmiyorsa null. |
| `available_at` | Bu revizyona erişilebildiği kanıtlı veya tahmini zaman. Kanıt türü ayrıca taşınır. |
| `ingested_at` | AFET360 veri alma zamanı. IngestionRecord ayrıca retrieval referansı taşıyabilir. |
| `forecast_initialized_at` | Meteorolojik koşunun başlangıcı. |
| `forecast_issued_at` | Biliniyorsa meteorolojik sağlayıcının ihraç zamanı ve başlangıçtan önce olamaz. |
| `valid_from`, `valid_to` | Değerin, araştırma penceresinin veya kapsamanın geçerli olduğu aralık. |
| `prediction_issued_at` | AFET360 araştırma tahmin kesimi. Hedef pencere burada başlayıp 24/48/72 saat sonra biter. |
| `inferred_at` | Varsa işlemin gerçek çalıştırma zamanı. Geçmiş değerlendirme kesimi ayrı kaydedilir. |
| `trained_at` | Artifact'ı üreten eğitim koşusunun kayıtlı tamamlanma zamanı. |
| `evaluated_at` | Sonucun hesaplandığı zaman. İleriye dönük outcome için pencere sonunda veya sonrasında. |
| `created_at` | Yönetilen metadata ya da audit kaydının oluşturulma zamanı. |

## Strict forecast-time

Bir girdi kesimde kullanılabilmek için `OBSERVED` veya `FORECAST` kökenli olmalı, durum `AVAILABLE` olmalı, erişim saati ve kanıt referansı bulunmalıdır. `VERIFIED_SOURCE_METADATA` ile `VERIFIED_ARCHIVE_METADATA` kabul edilir. `DOCUMENTED_PROVIDER_POLICY`, `ESTIMATED` ve `UNKNOWN` arşiv araştırmasında raporlanabilir. Strict uygunluk sağlamaz. Yayın saati biliniyorsa hem yayın hem erişim saati kesimde veya öncesinde olmalıdır. Yayın saati yokken bağımsız doğrulanmış erişim kanıtı kullanılabilir. İçe alma, ilk uydu gözlemi ve koşu başlangıcı kendi alanlarında saklanır.

`revision_as_of`, ürün ve dış kimlik için kesimde uygun en yüksek revizyonu döndürür. Aynı filtre tahmin kayıt eklemesinde uygulama ve PostgreSQL tarafından kullanılır. Hava koşusu kaydedildiğinde bilinen yayın/erişim zamanı koşu başlangıç ve ihraç zamanından önce olamaz. Reanalysis araştırma karşılaştırmasında `RETROSPECTIVE`, yapay girdiler `SYNTHETIC` modundadır. Üretilmiş strict tahminlerde eğitim ve dataset geçerlilik sonu kesimde veya öncesinde olmalı, manifestteki bilinen yayın/erişim zamanları eğitimden sonra olmamalıdır.

Bu güvence revizyon ve kayıt metadata'sı düzeyindedir. Gerçek sağlayıcı kanıtı, x/y/split ve örnek düzeyinde içerik kesimi, veri vadesi, model eğitimi ile H1–H6 doğrulaması ilgili fazın işidir. Historical Replay motoru eklendiğinde kaynak içerik sınırlarını da doğrulamalıdır. [Araştırma protokolü](research/FORECAST_TIME_INTEGRITY.md) · [Replay](research/HISTORICAL_REPLAY_PROTOCOL.md)

## Canlı Open-Meteo Forecast API

UTC edinim zamanı ölçülür. Model başlatma, issue, yayın ve sağlayıcı veriye erişim zamanı canlı yanıtla kanıtlanmadığı için bilinmeyen kalır. İşlem süresi `generationtime_ms` zaman damgası değildir. Kapsama bir sonraki UTC saat etiketinden başlar. Tam saat için birincil altı değişken birlikte bulunmalıdır. Edinim üzerinden 9 saat geçince veri `STALE`; koşunun yaşı `UNKNOWN_RUN_TIME`. 24/48/72 saat kapsaması ve ilk eksiksiz ardışık ufuk tazelikten bağımsızdır. `valid_at`, anlık ve önceki saat toplama etiketlerini ortak saatte hizalar. Birikim ve maksimumun bilimsel aralığı önceki saattir. [Veri modeli](METEOROLOGICAL_DATA_MODEL.md)

## Canlı NASA FIRMS VIIRS Area API

`acq_date` ve sıfır dolgulu UTC `acq_time` (`0035` → `00:35Z`) birleştirilerek `observed_at` UTC olarak saklanır; `retrieved_at` AFET360'ın HTTP alım zamanıdır. Sağlayıcı yayın (`published_at`) ve erişilebilirlik (`available_at`) zamanları Area API ile kanıtlanamadığı için `null`, `evidence=UNKNOWN` ve `as_of_eligible=false` kalır. Edinim tazeliği (`STALE` ≥ 12 saat) ile gözlem zamanı (`latest_observed_at`) ayrı raporlanır. [Gözlem modeli](WILDFIRE_OBSERVATION_MODEL.md)

## Deprem ve tarihsel arşiv

Katalog origin, sağlayıcı update ve retrieval zamanları bağımsızdır. Update zamanı geçmişte erişilebilirliği kanıtlamaz. Historical Forecast derleme, ERA5 reanalizdir. Manifestin aralığı planın UTC etiketlerini ifade eder. Yağışın önceki saat toplamı olduğu saklama ve yorum sırasında korunur. Geçmiş yayın kanıtı olmayan her iki örneğin strict as-of uygunluğu false. [Arşiv](HISTORICAL_DATA_ACQUISITION.md)
