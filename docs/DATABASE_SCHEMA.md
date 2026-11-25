# Bilimsel veritabanı şeması

Phase 1B yerel PostgreSQL 17 ve PostGIS 3.6 üzerinde ayrı `science` şeması açar. Alembic geçmişi `public.afet360_alembic_version` tablosundadır. 18 çekirdek tablo ve salt okunur `science.prediction_input_revisions` görünümü vardır. Bütün tablolarda UUID birincil anahtar bulunur.

```mermaid
erDiagram
    DATA_SOURCES ||--o{ SOURCE_DATASETS : publishes
    SOURCE_DATASETS ||--o{ SOURCE_REVISIONS : records
    SOURCE_REVISIONS ||--o{ PROVENANCE_RECORDS : describes
    PROVENANCE_RECORDS }o--o{ PROVENANCE_RECORDS : parents
    SOURCE_REVISIONS ||--o{ SPATIAL_REGIONS : provides_boundary
    SPATIAL_REGIONS ||--o{ GRID_DEFINITIONS : defines
    GRID_DEFINITIONS ||--o{ SPATIAL_CELLS : contains
    SOURCE_REVISIONS ||--o{ OBSERVATIONS : contains
    PROVENANCE_RECORDS ||--o{ OBSERVATIONS : traces
    SOURCE_REVISIONS ||--o{ HAZARD_EVENTS : documents
    OBSERVATIONS o|--o{ HAZARD_EVENTS : may_support
    PROVENANCE_RECORDS ||--o{ OBSERVATION_COVERAGE : traces
    SPATIAL_CELLS ||--o{ OBSERVATION_COVERAGE : observed_support
    SOURCE_REVISIONS ||--o{ FORECAST_RUNS : archives
    FORECAST_RUNS ||--o{ WEATHER_FORECASTS : generates
    SPATIAL_CELLS o|--o{ WEATHER_FORECASTS : optional_support
    SOURCE_REVISIONS }o--o{ DATASET_VERSIONS : input_manifest
    GRID_DEFINITIONS ||--o{ DATASET_VERSIONS : position
    DATASET_VERSIONS ||--o{ MODEL_VERSIONS : training
    MODEL_VERSIONS ||--o{ PREDICTION_RUNS : runs
    PREDICTION_RUNS ||--o{ RESEARCH_PREDICTIONS : emits
    SPATIAL_CELLS ||--o{ RESEARCH_PREDICTIONS : locates
    SOURCE_REVISIONS }o--o{ RESEARCH_PREDICTIONS : input_manifest
    RESEARCH_PREDICTIONS ||--o{ PREDICTION_OUTCOMES : evaluates
    OBSERVATION_COVERAGE ||--o{ PREDICTION_OUTCOMES : supports
    OBSERVATIONS o|--o{ PREDICTION_OUTCOMES : establishes_positive
    RESEARCH_PREDICTIONS ||--o{ PREDICTION_CORRECTIONS : audits
    RESEARCH_PREDICTIONS o|--o{ PREDICTION_CORRECTIONS : replacement
```

## Tablo kataloğu

PK indeksleri ve tabloda belirtilen UNIQUE kısıtların B-tree indeksleri kendiliğinden oluşturulur. Tabloda ayrıca sorgu için eklenen indeksler listelenir. Normal erişimde fiziksel satırlar eklemelidir. Saklama, geçerli lisans ve araştırma denetim süresi boyunca sürüm, ilişki ve checksum'ı korur. Pilot veri için otomatik süre sonu veya silme işi yoktur. Harici nesnenin saklanması ve silinmesi kaynak lisansının ve yerel saklama kararının konusudur.

| Tablo | Amaç, alanlar ve ilişkiler | Önemli kısıt ve ek indeks | Saklama, bilimsel anlam ve ileride kullanım |
| --- | --- | --- | --- |
| `data_sources` | Kaynak anahtarı, ad, sağlayıcı, doküman URL, erişim yöntemi, erişim/doğrulama durumu ve son doğrulama zamanı | Benzersiz `key`, kontrollü durumlar | Kaynak kimliği ve doğrulama başlangıç kaydı. Phase 2 adaptör kataloğu. |
| `source_datasets` | Kaynak FK, ürün kimliği/sürümü/türü, lisans, atıf, doğal mekânsal ve zamansal çözünürlük ve birim | Kaynak/ürün/sürüm tekil, çözünürlük ile birim birlikte | Kaynak ürün metadata'sı. Erişim ve yeniden kullanım kararı ürün bazında verilir. |
| `source_revisions` | Dataset FK, dış kimlik, revizyon, köken, SHA-256, nesne referansı, yayın/erişim/ingest ve erişim kanıtı | Dataset/dış kimlik/revizyon tekil, kanıt CHECK, `ix_revision_asof` | Her içerik sürümü ayrı. Replay ve erişim zamanının yeniden sorgulanması. |
| `provenance_records` | Revizyon FK, işlem, yazılım sürümü, config/girdi hash'leri, kayıt zamanı, parent manifesti | Aynı köken ayrımı, geçerli ve benzersiz öncül, `ix_provenance_source_revision` | Üretim izi ve yeniden üretme. Parent bağı refleksif olamaz ve var olan kayda gider. |
| `spatial_regions` | Sürümlü bölge anahtarı/adı, sınır revizyonu FK, MultiPolygon | Anahtar/sürüm tekil, geometri ve SRID, GiST | Sınırın kaynağı korunur. Yetkili AOI ileride eklenir. |
| `grid_definitions` | Bölge FK, sürüm, projeksiyon, metre boyutu, x/y orijin, kesim, algoritma | Bölge/sürüm/boyut tekil, 32635, 5/10 km | Grid kimliği araştırma domain'idir. Yeni orijin ya da sınır yeni sürüm gerektirir. |
| `spatial_cells` | Grid FK, satır/sütun, MultiPolygon | Grid/satır/sütun tekil, geometri/SRID, GiST | Repository UUIDv5 üretir. Hedef ve kapsama coğrafi eşlemesi için. |
| `observations` | Revizyon ve provenance bileşik FK'leri, dış kimlik, köken, gözlem UTC, Point, tür, kalite, opsiyonel yangın metadata'sı | Revizyon/dış kimlik tekil, aynı köken ve provenance, tür/payload, zaman B-tree ve konum GiST | Gözlem kanıtı. Sensör tespiti, güven ve FRP birimi kendi kaynağıyla korunur. |
| `hazard_events` | Afet türü, revizyon ve opsiyonel gözlem FK'leri, doğrulama, olay ve ilk gözlem zamanı, opsiyonel MultiPolygon | Sentetik kayıt doğrulanmış olay olamaz, tür/olay zamanı B-tree | Olay kaydı ayrı tutulur. Katalog uzlaştırma ve kümeler sonraki fazda. |
| `observation_coverage` | Revizyon/provenance ve hücre FK, zaman penceresi, maske kanıtı, kapsama/etiket, protokol, geçerli/bulut oranı, tespit sayısı, sensör ve opsiyonel geometri | Kanıta dayalı negatif, uygun kaynak kökeni, hücre/pencere başlangıcı B-tree | Gözlem fırsatı ve sonuç ayrı. Gerçek uydu maskesiyle protokol sürümlenecek. |
| `forecast_runs` | Revizyon/köken bileşik FK, sağlayıcı/model, başlatma/ihraç, çözünürlük ve geçerlilik | Doğal koşu anahtarı, köken/zaman CHECK ve tutarlılık tetikleyicisi, model/başlatma B-tree | Forecast archive, reanalysis ve sentetik koşu ayrı. Yayın/erişim revizyondan gelir. |
| `weather_forecasts` | Koşu FK, değişken/birim, Point veya hücre FK, değer ve geçerlilik | Tek mekânsal destek, sonlu değer, koşu içinde pencere, koşu/değişken/başlangıç B-tree | Küçük değer kayıtları. Büyük raster/seri için metadata ile harici referans. |
| `dataset_versions` | Anahtar/sürüm, hedef, grid FK, kaynak revizyon manifesti, özellik/etiket/split sürümü, zaman alanı, hash ve kayıt zamanı | Tekil anahtar/sürüm, geçerli pencere/hash, benzersiz ve köken tutarlı manifest | Eğitim lineage'ı ve split sürümü. Arşiv tekrarları bağımsız sürüm alır. |
| `model_versions` | Dataset FK, algoritma, artifact hash/format/ref, eğitim config/ortam/zamanı, özellik/hedef, değerlendirme ve kalibrasyon durumu, uyumluluk | Anahtar/sürüm tekil, artifact/eğitim tuple ve dataset uyumu | Model metadata'sı. İleride güvenilir artifact ve doğrulanmış yükleyici gerekir. |
| `prediction_runs` | Model FK, deney kimliği, mod, tahmin kesimi ve opsiyonel çalıştırma zamanı | Kontrollü mod ve model FK | Deney ve gerçek tahmin kesimini kaydeder. Replay ve ileriye dönük iz. |
| `research_predictions` | Koşu ve hücre FK, hedef/ufuk/pencere, skor türü/değer, kalibrasyon, belirsizlik, durum/gerekçe, kalite, girdi manifesti ve kayıt hash'i | Koşu/hücre/ufuk/hedef tekil, pencere/skor CHECK, cutoff ve eğitim/lineage/grid tetikleyicileri, hücre/issue B-tree | Tahmin anının eklemeli kaydı. Sürüm, koşu ve artifact ilişkileri üzerinden izlenir. |
| `prediction_outcomes` | Tahmin, kapsama ve opsiyonel gözlem FK, etiket, değerlendirme zamanı | Tahmin/kapsama tekil, destek/protokol/etiket ve zaman uyumu | Sonradan gelen kanıt ayrı. Mevcut tahmine etiket yazmaz. |
| `prediction_corrections` | Orijinal ve opsiyonel yerine geçen tahmin FK, gerekçe ve zaman | Kendi kendini değiştiremez, aynı mod/hedef/hücre/ufuk/issue; orijinal tahmin B-tree | İptal veya düzeltilmiş kayda işaret. Orijinal kanıt korunur. |

Tahmin ve eğitim lineage'ı ile işlem parent kimlikleri tek yazımda kapanan, sınırlı UUID dizileridir. Tetikleyiciler her üyeyi denetler. Satır güncellenemediği için işlem tamamlandıktan sonra girdi eklenemez. Görünüm, tahmin girdilerini join ile açar. JSONB yalnız kalite, sensör yangın metadata'sı, belirsizlik ve uyumluluğu taşır. Sorgulanan zaman, ilişki ve durumlar tipli sütundadır. Bölümleme ve TimescaleDB değerlendirmesi gözlenen hacme bağlıdır.

## Migration ve denetim

`0001_scientific_foundation` başlangıç tablolarını, görünümü ve temel korumaları kurar. `0002_scientific_integrity` üç opsiyonel geometriyi nullable yapar ve kaynak, eğitim, outcome protokolü ve düzeltme kontrollerini ekler. PostGIS `public` şemasında önceden kurulu olmalıdır. Uygulama rolü önceden oluşturulur. Alembic DDL ve revizyon kaydı aynı transaction'dır.

```powershell
./.venv/Scripts/python.exe scripts/science_db.py upgrade
./.venv/Scripts/python.exe scripts/science_db.py status
./.venv/Scripts/python.exe scripts/science_db.py check
$env:AFET360_RUN_SCIENCE_DB_TESTS='1'
./.venv/Scripts/python.exe -m pytest tests/api -q
```

CLI yerel geliştirme veritabanıyla sınırlıdır. Fixture, benzersiz `afet360_test_` veritabanını açıp kapatır. İkinci revizyonun geri alınması nullable sütunlara yeniden NOT NULL getirir. İlk revizyonun geri alınması `science` şemasını ve içindeki verileri düşürür. Her iki işlem de izole test koşuluyla sınırlandırılmıştır. Alembic drift kontrolü tablo/sütun ve tanıdığı indeksleri karşılaştırır. Tetikleyici, yetki ve daha ileri semantik katalog ve negatif entegrasyon testleriyle denetlenir. [GeoAlchemy2 ve Alembic](https://geoalchemy-2.readthedocs.io/en/stable/alembic.html) · [Alembic autogenerate](https://alembic.sqlalchemy.org/en/latest/autogenerate.html) · [Güvenlik](SECURITY_MODEL.md)


## Phase 1C operasyon şeması

Alembic `0003_operational_foundation` önceki science head’inden ilerler. `operational` şemasında jobs, job_attempts, job_schedules, workers ve providers tabloları bulunur. Dört salt okunur API görünümü job_status, attempt_status, worker_status ve provider_status. Bilimsel 18 tablo ve bir görünüm korunur. Deneme ve iş geçişleri trigger, claim/recovery kısmi indeks ve token, tekrarlar benzersiz idempotency anahtarı ile korunur. Downgrade UUID son ekli ve açıkça işaretlenmiş izole test veritabanında çalışır. [İş kuyruğu](JOB_QUEUE_DESIGN.md) · [Migration işletimi](OPERATIONAL_RUNBOOK.md)

## Phase 2A provider erişim kanıtı

0004_provider_readiness, operational.providers tablosuna readiness_probe JSONB ve last_access_success_at UTC timestamptz ekler. Var olan provider_status view aynı satırlarla iki güvenli metadata sütunu daha taşır. Phase 1C REST projeksiyonu önceki alanlarını seçer. Worker rolüne yalnız iki sütun için ek UPDATE verilir. Şema ve veri sınıfı ayrımı korunur. Son prob kaydı eski bir çalışmayla ezilemez. Gecikerek gelen daha yeni bir başarı kendi bağımsız zaman alanını güncelleyebilir. Downgrade yalnız izole DB’de çalışır. [ADR 0009](adr/0009-provider-probe-boundary.md)

## Phase 2B meteorolojik edinim

`0005_weather_forecast`, mevcut `forecast_runs` başlatma zamanını sadece Open-Meteo `FORECAST` snapshot'ı için bilinmeyen bırakmaya izin verir. `operational.weather_ingestions` iş kimliği, revizyon ve provenance tutarlılığı için bileşik FK'ler, EPSG:4326 noktalar, kaynak gövde uzunluğu/imzası, versiyon ve kalite sayıları taşır. Konum/edinim ve koşu/edinim indeksleri API okumalarını destekler. Makbuz update/delete/truncate işlemlerine kapalıdır. Worker gerekli dört bilimsel tabloya SELECT/INSERT alır. Uygulama makbuzun ham gövdesine erişemez. Legacy bilimsel alanlar ve tetikleyiciler korunur. İzole ve pilot işi bulunmayan test veritabanında downgrade doğrulanır. [Veri modeli](METEOROLOGICAL_DATA_MODEL.md)

## Phase 2C NASA FIRMS uydu gözlemleri

`0006_firms_observations`, mevcut `science.data_sources`, `science.source_datasets` (6 VIIRS NRT/SP ürünü), `science.source_revisions`, `science.provenance_records` ve `science.observations` tablolarını yeniden kullanır. `operational.firms_ingestions` `/[REDACTED]/` URL kısıtı, SHA-256 checksum'lar, satır sayaçları, `coverage_status='UNKNOWN'` ve opsiyonel `raw_body` taşır; `operational.firms_observation_attributes` VIIRS özniteliklerini indekslenebilir biçimde `science.observations.id` ile bağlar. Her iki tablo immutable tetikleyicilere sahiptir. `afet360_app` `raw_body` sütununu okuyamaz; `afet360_ops_worker` `science.research_predictions` tablosuna yazamaz. [Gözlem modeli](WILDFIRE_OBSERVATION_MODEL.md)

## Phase 2D ve Phase 2E

`0007_earthquake_catalog` `operational.earthquake_revisions` ve `operational.earthquake_ingestions` ekler. Olay geometrisi mevcut `science.observations` üzerinde WGS84 nokta olarak tutulur. Revizyon ve sahiplik mevcut bilimsel tablolarla bağlıdır.

`0008_historical_acquisition` immutable `operational.historical_acquisitions` ve arşiv ürün sicilini ekler. Bileşik provenance/revizyon FK ve uygulama için sütun bazlı izin kullanılır. `raw_body` uygulama rolüne açık değildir. Yeni iş türleri scheduler kapsamına alınmaz. [Veri kalitesi](DATA_QUALITY_AND_QUARANTINE.md)

## Phase 3A mekânsal ekler

`0009_geospatial_foundation` referans, AOI manifesti, grid manifesti, hücre metrikleri ve ilişkiler için beş append-only tablo ekler. Mevcut geometry tabloları kullanılır. GiST 4326 sorgularını, B-tree grid/provider/mod/zaman sorgularını taşır. Yönetilen üretim owner oturumundadır. API rolü yeni tablolara SELECT, worker yazma yetkisine sahip değildir. [Veritabanı ve grid tasarımı](GEOSPATIAL_ARCHITECTURE.md)
