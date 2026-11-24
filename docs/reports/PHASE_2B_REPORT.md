# Phase 2B — Open-Meteo meteorolojik tahmin pilotu

**Durum: REVIEW_REQUIRED** · **24 Kasım 2026**

Muğla çevresindeki üç sabit deneme noktasında Open-Meteo'dan 3 istekle 3 başarılı tahmin snapshot'ı alındı. 11.062 bayt JSON doğrulandı ve PostgreSQL'e 1.314 saatlik değişken değeri yazıldı. 20.49 TSİ doğrulamasında her noktada 24, 48 ve 72 saatlik veri kapsamı tamdı. Kapsam sorgu zamanı ilerledikçe daralır. Otomatik toplama teslimde kapalıdır. [Pilot kanıtı](../qa/phase-2b/verification.json)

## Başlangıç ve teslim durumu

- `origin` adresi `https://github.com/ErdemYy/AFET360.git`. GitHub API, görünürlüğü PRIVATE ve uzak `main` SHA'sını `e744b8a56503fa496d3e181e7b26a6e93dc336cb` olarak doğruladı. İlk fetch DNS hatası verdi. Tekrar başarılı oldu ve yerel `main` ile `origin/main` farkı 0/0.
- Başlangıç ve teslimde Git index'i temiz. Phase 2B değişiklikleri çalışma ağacında. Önceden düzenlenmiş GitHub kurulum raporu ve izlenmeyen Phase 2A first-push kanıtı dosya hash'leriyle aynı kaldı. Phase 2B commit/push yapılmadı. Phase 2A kabulü CLOSED.
- Yerel API, web, worker, scheduler ve sağlıklı PostgreSQL/PostGIS servisleri çalışıyor. `OPEN_METEO_FORECAST` için etkin schedule sayısı sıfır. Ham yanıtlar yerel PostgreSQL'de üç orijinal makbuzda saklanıyor.

## Gerçek veri kanıtı

| Pilot noktası | İstenen lon, lat | Dönen lon, lat | HTTP | Bayt | Değer | Null | 24/48/72 |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| Merkez çevresi | 28.365, 37.216 | 28.375, 37.125 | 200 | 3.676 | 438 | 0 | 24/48/72 |
| Kıyı | 28.271, 36.856 | 28.25, 36.875 | 200 | 3.723 | 438 | 0 | 24/48/72 |
| İç kesim | 28.142, 37.34 | 28.125, 37.375 | 200 | 3.663 | 438 | 0 | 24/48/72 |

Her görev worker tarafından ilk denemede `SUCCEEDED` oldu. Edinimler 17:48:21–23 UTC, geçerlilik etiketleri 24 Kasım 17:00–27 Kasım 17:00 UTC. Kapsam ölçümünün başlangıcı 24 Kasım 18:00 UTC. Üç istekte sıfır geçersiz belge ve sıfır eksik değer vardı. Üç ayrı source revision, provenance ve snapshot kimliği doğrulandı. İstenen ve dönen noktaların SRID'si 4326. Deneme noktaları idari sınır veya üretim kapsama çalışması olarak kullanılmaz. [Noktalar ve yaklaşım](../OPEN_METEO_INTEGRATION.md)

Sabit istek modeli `icon_global`, DWD'nin nominal 13 km modeli için küresel destek ve gerekli birincil değişkenleri sağlar. Open-Meteo'nun inceleme tarihindeki düzenli sunumu yaklaşık 11 km. Dahil edilen birimler sıcaklık °C, bağıl nem %, yağış mm, rüzgâr yönü ° ve hız/hamle normalize m/s. Altı birincil değişken canlı doğrulandı. İkincil değişkenler dokümantasyon düzeyinde incelendi. `evapotranspiration` için ICON Global alt modeli desteği açık olarak işaretlendi. [Değişken kataloğu](../METEOROLOGICAL_DATA_MODEL.md) · [DWD ürün dokümantasyonu](https://open-meteo.com/en/docs/dwd-api)

Sağlayıcının raporladığı model, başlatma, issue, yayın ve veri erişim zamanı `null` kaldı. Bu nedenle `as_of_eligible=false`. Son başarılı edinim, koşu yaşı ve ileri geçerlilik kapsamı ayrı alanlardır. Bilimsel kalibrasyon, tahmin doğruluğu, arşiv kapsamı ve as-of replay yeterliliği bu pilotta değerlendirilmedi. [Zaman semantiği](../TEMPORAL_SEMANTICS.md)

Aynı üç ham gövde, saklanan SHA-256 ile doğrulandı ve çevrimdışı yeniden işlendi. İlave ağ isteği, snapshot, saatlik değer, revizyon veya provenance oluşmadı. Geçici replay işleri aynı doğrulama transaction'ında geri alındı. Farklı içerik, null ile kısmi veri, geçersiz belge, transaction rollback, iptal ve lease sonrası başarı izole fixture testlerinde doğrulandı. [Depolama ve tekrar işleme](../METEOROLOGICAL_DATA_MODEL.md)

## API örneği ve manuel inceleme

OpenAPI'nin Weather grubu altı GET uç noktası sunar. `status`, `locations`, `variables`, `forecasts`, `forecasts/latest` ve `forecasts/{run_id}/hourly`. Geçmiş listesi 30 günlük sorgu penceresi kullanır. Saatlik tarih aralığı 73 saat, sayfa boyutu 100 ile sınırlıdır. [API sözleşmesi](../API_CONTRACTS.md)

Gerçek merkez pilotundan tek `temperature_2m` satırı ve seçili metadata aşağıdadır. Tahmin değeri saatlik serinin ilk UTC etiketine aittir. [Open-Meteo kaynak atfı](https://open-meteo.com/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

```json
{
  "forecast": {
    "origin": "FORECAST",
    "requested_model": "icon_global",
    "reported_model": null,
    "forecast_initialized_at": null,
    "published_at": null,
    "retrieved_at": "2026-11-24T17:48:21.117094Z",
    "as_of_eligible": false,
    "attribution": "Weather data by Open-Meteo.com, based on DWD ICON Global. Normalized by AFET360."
  },
  "items": [{
    "variable": "temperature_2m",
    "unit": "°C",
    "value": 9.7,
    "valid_at": "2026-11-24T17:00:00Z",
    "quality": "VALID"
  }]
}
```

1. Swagger'da Weather grubunu aç ve `status` yanıtında üç deneme noktası, edinim zamanı, güncel kapsam ve kapalı otomatik toplamayı kontrol et. [Yerel Swagger](http://127.0.0.1:8000/docs) · [Meteoroloji durumu](http://127.0.0.1:8000/api/v1/weather/status)
2. `forecasts/latest?location=mugla-central` ile koşu metadata'sındaki null alanları, provenance ve `as_of_eligible` değerini kontrol et. [Merkez snapshot](http://127.0.0.1:8000/api/v1/weather/forecasts/latest?location=mugla-central)
3. `forecast_run_id` ile `hourly` sayfasını ve `next_offset` alanını incele. Tek seferlik yeni canlı edinim gerekirse yerel çalışma kılavuzundaki açık opt-in adımlarını kullan. [Operasyon kılavuzu](../OPERATIONAL_RUNBOOK.md)

## Migration, kalite ve graf

- `0004_provider_readiness → 0005_weather_forecast` uygulandı. DB kimliği ve mevcut volume korundu. Etkilenen katalog ekleri ve doğal heartbeat yazımları hariç 22 mevcut tablonun satır parmak izi eşleşti. 18 science tablo, 6 operational tablo, 52 etkin tetikleyici, 0 doğrulanmamış constraint. PostgreSQL 17.11 ve PostGIS 3.6.4. Alembic drift ve iki izole restore senaryosu başarılı. Uygulama rolü ham sütunu okuyamıyor. Worker araştırma tahminleri tablosuna yazamıyor. [Şema](../DATABASE_SCHEMA.md)
- Full kalite kapısı 19/19 PASS. Benzersiz testler 153 Pytest, 5 Vitest ve 1 Playwright. Backend test sayısına 30 Phase 2B testi ve izole PostgreSQL testleri dahil. Son lease senaryosu güçlendirildikten sonra ilgili iki DB testi ve lint yeniden geçti. Bunlar toplam sayıya yeniden eklenmedi. Harici ağ kullanan üç pilot isteği deterministik CI testlerinden ayrı. Phase 2B uzak CI, ticari endpoint, tarihsel indirme ve canlı tekrarlı schedule çalıştırılmadı. [Makine okunabilir QA](../qa/phase-2b/verification.json)
- Graphify 0.9.118 yerel artımlı güncelleme, 137 izinli dosya, 1.062 düğüm, 2.656 ilişki, 68 topluluk. 31 kapsam dosyası yeni/değişen ve sıfır hash uyuşmazlığı. Kurulu AST dört SQL dosyası için parser uyarısı verdi. Statik SQL ilişkileri korunup yeni makbuz FK ilişkileri gerçek DDL'den eklendi. Tek döngü TypeScript üreticisindeki doğrulanmış özyinelemeli çağrı. Ham veri, QA, sırlar ve yerel süreç çıktıları graf dışında. Harici çıkarım token maliyeti sıfır. [Graf iş akışı](../GRAPHIFY_WORKFLOW.md)

## Açık riskler ve giriş koşulları

- Sağlayıcının 30 Kasım 2026 native grid değişikliği, dönen koordinatları ve kaynak çözünürlüğü yorumunu etkileyebilir. Yeniden kontrol gerekir. Sabit model isteği, upstream koşu kimliği ve yayın kanıtı sağlamaz. [Ürün ve model sınırları](../OPEN_METEO_INTEGRATION.md)
- Phase 2E ve Phase 4 için model/konum/değişken bazlı arşiv kapsamı, kaynak revizyonları ve gözlenen yayın erişimi kanıtı gerekir. Muğla temsil gücü, tahmin doğruluğu ve belirsizlik kalibrasyonu araştırma kapılarıdır. [Risk kaydı](../RISK_REGISTER.md)
- Phase 2C ayrı başlangıç onayı bekler. FIRMS durumu `AUTH_REQUIRED`. Mevcut kılavuz kullanıcı e-postası, yerel MAP_KEY ve ürün seçimi adımlarını kapsıyor. VIIRS sensörleri, UTC edinim, confidence, FRP, geçiş/kapsama, lisans, revizyon ve sınırlayıcı kutu/AOI ayrımı Phase 2C giriş incelemesinde kalır. Bu fazda FIRMS isteği yapılmadı. [FIRMS hazırlığı](../PROVIDER_READINESS.md) · [NASA MAP_KEY](https://firms.modaps.eosdis.nasa.gov/api/map_key/)

## Kabul matrisi

| No | Kriter | Sonuç | Kanıt |
| ---: | --- | --- | --- |
| 1 | Phase 2A kabulü | PASS | CLOSED ve regresyon paketi |
| 2 | GitHub PRIVATE | PASS | GitHub API |
| 3 | Başlangıç checkpoint'i | PASS | Yerel / uzak aynı SHA |
| 4 | Önceki GitHub kanıtları | PASS | İki dosyanın SHA-256 değeri eşleşti |
| 5 | Open-Meteo adaptörü | PASS | 3 gerçek HTTP 200 |
| 6 | Ortak HTTPS istemcisi | PASS | Worker aynı `ProviderHttpClient` kullanıyor |
| 7 | TLS doğrulaması | PASS | Gerçek istek ve önceki HTTPS regresyonları |
| 8 | Değişken kataloğu | PASS | 6 canlı, ikinciller belgeli ve belirsizlik işaretli |
| 9 | Kaynak birimleri | PASS | Gövde ve normalize birim kontrolleri |
| 10 | UTC zaman semantiği | PASS | Saatlik etiket, UTC ve sıralama doğrulandı |
| 11 | Forecast / reanalysis ayrımı | PASS | Ürün kısıtı ve bilimsel sözleşme |
| 12 | Model metadata | PASS | İstenen model sabit, raporlanan model bilinmiyor |
| 13 | Bilinmeyen yayın | PASS | `published_at=null` |
| 14 | Pilot etiketleri | PASS | 3 sabit WGS84 nokta, ayrı dönen koordinatlar |
| 15 | Kontrollü gerçek edinim | PASS | Toplam 3 çağrı |
| 16 | Gerçek normalizasyon | PASS | 1.314 değer |
| 17 | PostgreSQL persistence | PASS | 3 makbuz ve snapshot |
| 18 | Revizyon ve provenance | PASS | FK zinciri, hash ve parser sürümü |
| 19 | Eksik değer | PASS | Null fixture ve kısmi kapsam |
| 20 | Geçersiz payload | PASS | Yapısal, fiziksel ve zaman regresyonları |
| 21 | Aynı payload | PASS | Gerçek çevrimdışı replay, 0 yeni bilimsel satır |
| 22 | Farklı tahmin snapshot'ları | PASS | Değişmiş içerik aynı geçerlilik saatlerinde ayrı. Upstream koşu kimliği doğrulanamıyor |
| 23 | Worker | PASS | 3 gerçek görevin başarısı ve izole lease/iptal |
| 24 | Scheduler | PASS | Tür, 6 saat alt sınırı, raw yasağı, opt-in testi |
| 25 | Varsayılan canlı toplama kapalı | PASS | Teslim durumu ve sıfır schedule |
| 26 | Read API | PASS | Yerel HTTP ve izole DB testi |
| 27 | Tazelik | PASS | FRESH canlı ölçüm ve STALE fixture |
| 28 | 24/48/72 ayrı kapsam | PASS | Tam gerçek ve kısmi fixture |
| 29 | Bilimsel as-of | PASS | Uygun değil durumu ve repository filtresi |
| 30 | Önceki bilimsel sözleşmeler | PASS | Üretilen sözleşme drift kontrolü |
| 31 | Migration ve drift | PASS | Additive şema, ACL, drift ve restore |
| 32 | Mevcut DB volume | PASS | PostgreSQL kimliği ve volume aynı |
| 33 | Hedefli testler | PASS | 153 backend toplam, 30 yeni |
| 34 | Gerçek runtime | PASS | Worker → DB → API |
| 35 | Kalite kapıları | PASS | Yerel Full 19/19 |
| 36 | Graphify | PASS | 137 kaynak ve 0 hash farkı |
| 37 | Önceki QA bütünlüğü | PASS | Phase 2A dosyaları korundu |
| 38 | Ham verinin GitHub dışında kalması | PASS | Ham gövdeler yerel DB'de, commit ve push yok |
| 39 | Afet riski üretimi | PASS | Weather çıktısı yalnız meteorolojik girdi |
| 40 | Phase 2C kapsam sınırı | PASS | Hazırlık belgeleri incelendi, uygulama ayrı onay bekliyor |
