# Phase 1B teslim raporu

**24 Kasım 2026 · Europe/Istanbul · REVIEW_REQUIRED**

Phase 1A-R kullanıcı onayıyla **ACCEPTED/CLOSED**. Onaylanan tez başlığı “Muğla Bölgesinde Mekânsal-Zamansal Makine Öğrenmesi ve Belirsizlik Farkındalığı ile Orman Yangınına İlişkin Uydu Sıcak Nokta Kümelerinin Öngörülmesi: AFET360”. Pilot Muğla, 10 km ana, 5 km duyarlılık, 24/48/72 saat. H1/H2/H3/H5 birincil, H4/H6 veri yeterliliğine bağlı. CPU önceliği ve çoklu afet platform vizyonu kayda geçti. [Önceki teslim](PHASE_1A_R_REPORT.md) · [Araştırma kararları](../research/README.md)

## Uygulanan altyapı

- Pydantic 40 dış tiplik bilimsel girdi kataloğu, JSON Schema 2020-12 ve TypeScript üretimi. Source/provenance, geometri/coverage, observation/event, forecast, model/dataset, araştırma tahmini/outcome ve risk/iletişim içerir. Uyarı, advisory, simülasyon ve araştırma tahmini ayrı kanıt sınıflarındadır. [Sözleşme kataloğu](../DATA_CONTRACTS.md) · [API ve üretim](../API_CONTRACTS.md)
- PostgreSQL `science` şemasında 18 tablo ve 1 görünüm. Kaynak, ürün, içerik revizyonu, provenance; bölge, grid, hücre; gözlem, olay, kapsama; forecast koşusu, hava değeri; dataset sürümü, model sürümü, prediction koşusu, research prediction, outcome, correction. JSONB gömülü kalite, yangın metadata, belirsizlik ve model uyumluluğu içindir. [Tablolar ve ER diyagramı](../DATABASE_SCHEMA.md)
- IngestionRecord, SpatialCoverage, BoundingBox, EventCluster, FeatureDefinition, EvaluationRecord, HazardForecast, RiskAssessment, Scenario, SimulationRun, OfficialAlert ve ResearchAdvisory tip sözleşmesi olarak hazır. ForecastAvailability, ActiveFireDetection, ModelArtifact, ForecastVariable, ForecastHorizon, DataQualityAssessment ve Uncertainty ilgili fiziksel modellerde gömülü veya tipli alanlarla taşınır. [Domain ayrımı](../DATA_CONTRACTS.md)
- Repository mevcut FastAPI modüler monolitinde servis içi çalışır. Commit çağıranın sorumluluğunda. PostgreSQL SQLSTATE, import sırasında işlem geri alma ve destek uyuşmazlığı test edildi. Geometri 4326, grid oluşturma 32635. İki çözünürlük farklı grid kimliği, hücreler UUIDv5. [ADR 0007](../adr/0007-scientific-persistence.md) · [Coğrafi sözleşmeler](../GEOSPATIAL_CONVENTIONS.md)

## Migration ve yazılım doğrulaması

| Denetim | Gözlenen sonuç |
| --- | --- |
| Runtime ve kilit | PostgreSQL 17.11, PostGIS 3.6.4, SQLAlchemy 2.0.58, psycopg 3.3.9, Alembic 1.18.4, GeoAlchemy2 0.20.0 ve Shapely 2.1.2. `uv lock --check` geçti. |
| Migration | `0001_scientific_foundation → 0002_scientific_integrity` (head). İkinci revizyon entegrasyonda bulunan opsiyonel geometri nullability sorununu giderdi ve kaynak/eğitim/outcome/düzeltme kontrollerini ekledi. |
| İzole DB | Temiz PostGIS DB'de upgrade → base downgrade → head upgrade geçti. PostGIS downgrade sonrasında mevcut kaldı. Alembic drift temiz. Test amaçlı nullable değişikliği drift tarafından yakalandı ve geri alındı. |
| Geliştirme DB | Yerinde yükseltme. Önce/sonra DB OID, PostgreSQL instance kimliği ve mevcut public tablo kümesi eşit. 18 bilimsel tablo boş. Geçici test DB'leri kaldırıldı. |
| Pytest | 61 benzersiz vaka geçti. 14 Phase 1A regresyon, 35 domain sözleşme vakası, 12 PostgreSQL/PostGIS entegrasyon vakası. 1 mevcut Starlette TestClient/httpx deprecation uyarısı. |
| Canlı regresyon | FastAPI live, ready, system info ve capabilities 200. Readiness PostgreSQL/PostGIS AVAILABLE. Next.js ana sayfa ve durum proxy 200. Araştırma endpoint'i eklenmedi. |
| Statik kontroller | Ruff, mypy, TypeScript strict, üretilen JSON/TS byte drift, Alembic check ve Git whitespace kontrolü geçti. |
| Yetki | Runtime DDL/UPDATE/DELETE/TRUNCATE reddi. Owner'ın kazara TRUNCATE girişimi tetikleyiciyle reddedildi. Katalogda 48 bilimsel tetikleyici. |
| PostGIS | Point 4326 lon/lat çevrimi. Yanlış SRID reddi, GiST/BTREE varlığı, grid kesişimi ve kesme, 100 ve 25 km² nominal projeksiyon alanları doğrulandı. |

Kabul matrisindeki 40 kriterin her biri kanıtıyla PASS olarak kaydedildi. Phase 1B kullanıcı kabulü ayrı bir adımdır.

Yazılım doğrulaması UTC, kaynak kesimi, provenance, skor/olasılık, coverage ve etiket tutarlılığını sınar. Gerçek VIIRS kapsaması, IFS sezon geçmişi, eğitim sonucu, dağılım kayması, H1–H6 veya gerçek dünyadaki model performansı ölçülmedi. Phase 1A arayüzü için manuel görsel QA ve tam web test/build tekrarı bu teslimde çalıştırılmadı. Mevcut frontend dosyaları hash ile karşılaştırıldı ve HTTP smoke geçti. [40 kriter ve kontrol kanıtları](../qa/phase-1b/test-results.json)

## Bilimsel soruların yanıtları

| Soru | Phase 1B sonucu |
| --- | --- |
| İleride XGBoost tahmini kaydedilebilir mi? | Evet. Sürümlü model, eğitim dataset'i, `XGBOOST_JSON` veya `XGBOOST_UBJ` referansı ve SHA-256 ile girdi manifesti tutulabilir. Çalışma ve hash yapay metadata ile sınandı. Artifact yükleme/eğitim ve gerçek kalibrasyon sonraki fazdadır. |
| Hangi veri sürümleri kullanıldı? | Run → model → dataset zinciri eğitim lineage'ını verir. `prediction_input_revisions` tahmindeki tam revizyon kimliklerini açar. Revizyonun ürün sürümü, zaman kanıtı, checksum ve provenance zinciri ayrı okunur. |
| Geç veri sızıntısı engelleniyor mu? | Strict kayıtta bilinen yayın ve bağımsız kanıtlı erişim kesimden geç olamaz. Sonraki revizyon, ingestion-only, tahmini kanıt ve reanalysis dışlanır. Doğrudan SQL ile gelecek revizyonu ekleme reddedildi. Koruma tutulan revizyon metadata'sı düzeyindedir. Sağlayıcı kanıtı ve veri içeriğinin örnek düzeyi kontrolü ileri doğrulama işidir. |
| Kapsaması bilinmeyen hücre temsil ediliyor mu? | Evet. `UNKNOWN`, `NO_OPPORTUNITY` ve `INSUFFICIENT` ayrı; boş pencere olumsuz olay etiketi üretmez. `OBSERVED_NEGATIVE` yeterli kanıt, pozitif geçerli gözlem oranı ve sıfır tespit ister. |
| Gerçek ve sentetik tahminler ayrılıyor mu? | Evet. Mod ve köken uyumu, dataset ve girdi manifesti, outcome ve düzeltme zincirlerinde denetlenir. Entegrasyon verileri izole DB'de yapaydır. OBSERVED/FORECAST test dallarında kullanılan kayıtlar da bu geçici fixture'lardır. |
| 10 km ve 5 km karışmadan kullanılabilir mi? | Evet. Aynı bölge ve orijinle ayrı grid kimliği, bağımsız deterministik hücreler. Dataset grid'i ile tahmin hücresi grid'i eşleşmelidir. |

Append-only koruması normal uygulama kullanıcısına ve kazara sahibi işlemlerine karşıdır. PostgreSQL yöneticisinin şema ve tetikleyici kontrolü vardır. SHA-256 içerik bütünlüğü karşılaştırmasına yarar. Bir bağımsız imza ve değiştirilemez defter garantisi vermez. [Güvenlik modeli](../SECURITY_MODEL.md) · [Zaman semantiği](../TEMPORAL_SEMANTICS.md)

## Graphify ve dosya bütünlüğü

Graphify 0.9.118 yerel artım. 67 → 92 kaynak, 244 → 558 düğüm, 403 → 1.287 ilişki. 1.192 EXTRACTED, 95 INFERRED. SQL için yerel statik nesne çıkarımı ve JSON Schema katalog bağlantıları eklendi. Kaynak revizyonu, observation/event, ForecastRun, PredictionRun/ModelVersion, outcome/cell ve strict cutoff yolları migration FK/tetikleyici ve repository satırlarıyla örneklem üzerinden eşleştirildi. Kaynak SHA-256 ve HTML yerel script referansı doğrulandı. Sırlar, ham veri, model veya QA çıktısı kapsam dışı. [Graphify iş akışı](../GRAPHIFY_WORKFLOW.md)

Başlangıçtaki 115 takipli dosyanın tamamı SHA-256 karşılaştırmasına alındı. 101 dosya aynı, 14 dosya kapsam dahilinde değişti. 31 yeni dosya hash'lendi ve manifest kendi özetinden hariç tutuldu. Mevcut frontend, Phase 1A API kaynakları, bunların testleri ve Compose tanımı korundu. Değişiklikler bilimsel altyapı ve ilgili belgelerde. Git checkpoint'leri `f7fbb9d` ve `6f209f6`. Phase 1B değişiklikleri kullanıcı incelemesi için çalışma ağacında, staging ve commit yapılmadı. Remote eklenmedi, push yok. [Dosya bütünlüğü manifesti](../qa/phase-1b/file-integrity-manifest.json)

## Açık riskler, bağımlılıklar ve kullanıcı incelemesi

Üç IFS Single Runs örneği önceki fazda erişilebildi. Previous Runs'ın sınanan üç gecikme dilimi boş, sezon kapsamı ve geçmiş yayın/erişim kanıtı açık. VIIRS maskesi, FIRMS erişim koşulları, AFAD TLS ve doğrulanmış Muğla sınırı da açık. H4 ve H6 koşullu. Güvenilir model artifact'ı, kilitli split, gerçek coverage ve kalibrasyon bilimsel kabul kapısıdır. [Risk kaydı](../RISK_REGISTER.md)

Phase 1C için veri sözleşmesi üretimini, runtime rolünü ve migration denetimini girdi alacak bir sonraki kapsam onayı gerekir. Gerçek veri edinimi, etiket üretimi, replay, model eğitimi, harita ve simülasyon ileriki fazlara aittir. Kabul durumu **REVIEW_REQUIRED**. [Proje durumu](../PROJECT_STATUS.md) · [Yol haritası](../ROADMAP.md)

Kullanıcı incelemesinde üç karar önemlidir.

1. ER modelinde eğitim girdileri ile tahmin girdilerinin ayrı takip edilmesi, outcome ve düzeltme bağları.
2. Gözlem kapsaması yeterliliğinin sürümlü protokol ve kanıtla verilecek olması. Gerçek eşik, VIIRS maskesi erişimi ve veri örneğinden sonra araştırma protokolünde belirlenir.
3. Pilot sınır kaynağı onaylandığında 10/5 km grid orijini ve kenar kesim kuralının seçilmesi. Kaynak kataloğundaki erişim/doğrulama alanlarının yenileme geçmişi için adaptör fazında sürümlü kayıt stratejisi gerekir.

Phase 1B için ek bir kurulum adımı kalmadı. Phase 1C başlatılmadı.
