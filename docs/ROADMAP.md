# Geliştirme yol haritası

Her faz, bir önceki fazın kabulü ve kendi açık başlangıç onayıyla ilerler. Bağımlılıklar ayrıca aşağıda belirtilmiştir. Kapıdaki sayı ve testler gelecekte ölçülecek hedeflerdir. Veri yetersizliğinde deney ve yayımlama kapsamı [bilimsel kapıya](research/ACCEPTANCE_METRICS.md) göre daralır.

| Phase ve amaç | Ön koşul / ilgili bağımlılık | Alt aşamalar ve bileşenler | Veri | Kapsam dışı | Teknik risk | Test ve kabul | Kullanıcı deneyimi / sonraki bağımlılık |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 Foundation & Architecture | Boş çalışma alanı, kullanıcı talebi | 0A ortam/Git, 0B kaynak ve bilim araştırması, 0C mimari/ADR, 0D belge denetimi ve rapor | Küçük kamu smoke yanıtı, resmî kaynak dokümanı | Kurulum, servis, arayüz, model | Kurulum ve veri lisansı belirsizlikleri | Tüm zorunlu dosyalar ve 0–14 planı, bütün yerel linkler, riskler ve onay paketi | İncelenebilir temel. 1 onaya bağlı |
| 1 Core Platform Foundation | 0 kabulü, runtime/DB kurulum kararı | 1A runtime, lock, DB, temel API ve web. 1B veri sözleşmeleri ve migration. 1C operasyonel iş kuyruğu ve bağımsız yürütüm. 1D CI kalite kapıları | Sentetik fixture | Gerçek sağlayıcı ve bilimsel motor | WSL/Docker, platform tekerlekleri | Temiz Windows/CI kurulum, health, migration ileri/geri, aynı işe çakışmada tek yayın | Yerel servis sağlık ekranı. 2–3 altyapısı |
| 2 Real Data Source Integration | 1, FIRMS MAP_KEY, Open-Meteo ve sınır kabulü | 2A kaynak kayıtları, 2B Open-Meteo, 2C FIRMS, 2E kalite ve tarihsel izlenebilirlik | FIRMS, Open-Meteo, pilot sınır | Ülke ölçeği, model eğitimi | Kota ve kesinti | Her iki kaynakta sınırlı canlı ingest ve provider schema. Aynı payload iki defa, tek normalize kayıt. Timeout/429 ve stale testleri | Kaynak durumunu ve kabul edilen kayıtları okur. 3 ve 4 veri zemini |
| 3 Geospatial Intelligence | 2 ve onaylı pilot geometrisi. Tile lisansı 3B ön koşulu. | 3A PostGIS, AOI, çift çözünürlük ve salt okunur API. 3B etkileşimli harita. 3C DEM/raster backend ve görsel terrain. | Pilot kaynakları, Copernicus DEM GLO-30 | Globe zorunluluğu, ulusal raster | Hatalı CRS ve ağır payload | 3A için SRID 4326/32635, 10/5 km grid, bbox, NoData ve kaynak metadata. 3B için MapLibre, pilot gözlemleri ve görsel QA. 3C backend için 6 Muğla GLO-30 paftası, 4 COG, 1.042 hücre özeti ve Terrain API. 3C frontend için 3B Terrarium arazi, 5 katman, inspector, örnekleme, profil ve 20 görsel QA. | 3A, 3B/3B-R, 3C Backend, 3C Frontend ve Phase 3 Genel CLOSED (PR #5 merge & Main CI koşuluyla). [Phase 3 nihai kabulü](reports/PHASE_3_FINAL_ACCEPTANCE.md) · [Phase 4A hazırlığı](PHASE_4A_READINESS.md) |
| 4 Wildfire Risk Forecasting | 2–3, tarihsel NWP ve etiket kapsamı | 4A as-of dataset/FWI, 4B logistic/RF/boosting, 4C kalibrasyon ve açıklama | VIIRS arşiv, Open-Meteo koşuları, EFFIS, uygun DEM/örtü | Ulusal performans, yayılım, tutuşma iddiası | Veri azlığı, leakage | Her ufukta bilimsel kapı, geçersiz ufuk için açık durum, kalibre edilmemiş yüzde yayını sıfır | 24/48/72 saat araştırma ekranı veya veri yetersizliği. 5 ve 12 |
| 5 Wildfire Spread Simulation | 3–4, yakıt/çevre ve terrain | 5A senaryo modeli, 5B koşullu ensemble, 5C maruziyet | DEM, rüzgâr, yakıt, WorldPop, OSM | Operasyonel tahliye tavsiyesi | Yakıt eksikliği, CPU | Seed ile tekrarlanabilir sonuç, düz arazi benchmark, izinli olay çevresi kıyası ve kota iptali | Koşullu yayılım ve maruziyet. 9 senaryoları |
| 6 Flood Intelligence | 3 ve 5 iş altyapısı, veri yeterliliği | 6A havza/nehir debisi, 6B ayrı ani sel fizibilitesi, 6C maruziyet | GloFAS, DEM, yağış, Sentinel-1, varsa DSİ | Geçersiz kent hidroliği | DEM ve debi ölçeği | Havza fixture, günlük debi hata metrikleri. Yetersiz modelle su derinliği gösterimi sıfır | Ayrı nehir ve şehir görünümleri. 9 |
| 7 Earthquake Intelligence | 3, katalog ve uygun GMPE/site bilgisi | 7A iki katalog ve duplicate, 7B sarsıntı ve maruziyet, 7C replay altyapısı | AFAD/USGS, izinli MTA, WorldPop/OSM | Tahmin ve operasyonel EEW | Büyüklük türü, TLS, GMPE sınırı | Fixture ile zaman/büyüklük revizyonu, referans GMPE testleri, geçersiz parametre reddi | Katalog, tarihsel tekrar ve senaryo. 9/11 |
| 8 Landslide & Weather Intelligence | 3/6, lisanslı envanter ve yağış | **LS-0 (`REVIEW_REQUIRED_WITH_LIMITATIONS`):** bilimsel temel, taksonomi, fail-closed kaynak sicili ve salt okunur API. **LS-1..LS-7 & LS-FE:** ulusal coğrafya, envanter, yamaç birimleri, duyarlılık, yağış/deprem tetikleyici, belirsizlik ve Codex arayüzü. [Heyelan Yol Haritası](landslide/LANDSLIDE_ROADMAP.md) | MTA/AFAD (lisanslı), açık akademik envanterler, DEM GLO-30, ERA5-Land, GPM IMERG, SoilGrids, USGS | Veri yetersiz çığ modeli; parsel güvenliği iddiası | Envanter, lisans ve sınıf yanlılığı | Spatial block CV & bağımsız coğrafi holdout; rastgele piksel bölünmesi yasak; `MODEL_NOT_TRAINED` → kalibre doğrulama kapısı | Eşik ve yol gösteren metadata. 9 |
| 9 Cascading Hazard Intelligence | Uygun 5–8 motorları, kanıt kaydı | 9A edge spec/DAG, 9B duyarlılık, 9C koşullu replay | Motor artifact'ları, zaman/kanıt kayıtları | Doğrulanmamış nedensellik | Döngü ve belirsizlik yayılımı | DAG ve zaman sırası, her kenarda kanıt/ilişki türü, hipotez etiketi | Koşullu olay zinciri. 10 |
| 10 Alerts & Decision Support | 2, 4, 9, auth ve resmî kanal izni | 10A WatchRegion ve uyarı ayrımı, 10B outbox, 10C açıklama/rapor | OfficialAlert, ResearchAdvisory, izinli analiz | Acil tahliye talimatı | Yanlış alarm ve mükerrer teslim | Geçersiz/stale bildirim sıfır, tekrar senaryosunda tek teslim anahtarı, opt-out ve kaynak görünür | Ayrı kanallar ve takip. 11/13 |
| 11 Premium UI/UX | 3/7/10, gerçek arayüz gereksinimleri | 11A tasarım sistemi, 11B sayfalar/replay, 11C TR/EN ve erişilebilirlik | İzinli gerçek API, etiketli fixture testte | Sahte veri ve işlevsiz akış | WebGL ve klavye erişimi | Playwright kritik akışlar iki dil, klavye tablosu, loading/empty/error/stale ve WCAG AA manuel kontrol | Tutarlı harita ve bilimsel detay. 14 |
| 12 Scientific Validation Laboratory | 4–9, sürümlü deney ve dış geçerleme planı | 12A model/dataset cards, 12B tekrar ve benchmark, 12C bağımsız değerlendirme | Kilitlenmiş snapshot, model kayıtları | Veri olmadan başarı iddiası | Az olay, yeniden üretim farkı | Bağımsız tekrar ve belgelendirilmiş tolerans, ufuk bazlı kabul durumu ve eksikler | İncelenebilir model laboratuvarı. 14 |
| 13 Security & Performance | Çalışan 1–12 ürün sınırları | 13A yetki/audit, 13B yük ve kaynak, 13C geri yükleme ve kötü durum | Pilot ve sentetik yük | Operasyonel SLA taahhüdü | Kaynak tüketimi, veri sızıntısı | Açık kritik açık yok, yetki negatif testleri, geri yükleme kanıtı. Pilot read API 10 yerel kullanıcıda p95 ≤ 1 sn ölçüm hedefi | Kararlı araştırma erişimi. 14 |
| 14 Release & Academic Delivery | 11–13 kapanış, veri yayın izinleri ve kullanıcı onayı | 14A sürüm paketi ve kılavuz, 14B tez/deney ekleri, 14C pilot kabul | İzinli örnek, manifest, rapor ve lisanslar | İzinsiz deployment ve operasyonel sertifika | Yayın koşulu ve tekrarlanabilirlik | Kurulum ve yeniden üretme bağımsız doğrulanır, tüm asset atıfları, kullanıcı kabulü | Kurulabilir akademik pilot ve tekrarlanabilir çalışma |

Muğla sonrası Türkiye kapsamı, bağımsız bölgelerde model doğrulaması, veri erişimi, operasyon maliyeti ve lisans incelemesine bağlıdır. Phase 4 bilimsel eşikleri karşılansa bile ulusal geçerleme ayrıca gerekir. [Durum](PROJECT_STATUS.md)

## Phase 1A-R ve Phase 4 araştırma kapıları

Phase 1A-R literatür, ürün karşılaştırması, dataset/label/feature protokolü, H1–H6, as-of/replay/ledger ve yerel checkpoint. Girdi kabul edilmiş Phase 1A. Çıktı araştırma dosyası ve QA. Uygulama, model eğitimi ve büyük veri indirme kapsam dışı. Phase 1B öncesi kullanıcı, [araştırma protokolünü](research/README.md) ve [sözleşme gereksinimlerini](DATA_CONTRACTS.md) değerlendirir.

| Alt faz | Amaç ve kapı |
| --- | --- |
| 4A | Dataset acquisition and validation. AOI, lisans, uzun-horizon arşiv ve gerçek coverage. |
| 4B | Feature engineering and labeling. As-of audit ve coverage mask, 10 km first/5 km duyarlılık. |
| 4C | Scientific baselines. Mevsimsellik, FWI ve ortak yoğunluk/ufuk. |
| 4D | Classical machine learning. Logistic, RF, XGBoost/LightGBM, kontrollü ablation. |
| 4E | Advanced and deep learning experiments. Bağımsız olay ve bütçe yeterliyse. |
| 4F | Calibration and uncertainty. Ayrı kalibrasyon, OOD/abstention ve coverage. |
| 4G | Spatiotemporal validation. Kilitli split, H1–H5 ve kapsam yeterliyse transfer. |
| 4H | Historical replay and prospective validation. Arşiv kanıtı ve immutable kayıt. |
| 4I | Model registry and backend integration. Sürüm, kabul, rollback ve araştırma etiketi. |

Bağımlılıklar ardışık. 4E isteğe bağlı. 4G/4H test olgunlaşmadan 4I'ye operasyonel iddia taşınmaz.

## Phase 1B ve sonraki bağımlılıklar

Phase 1B sürümlü kaynak, geometri, gözlem kapsamı ve tahmin kayıt altyapısını yerel migration ile kurdu. Kullanıcı Phase 1B’yi kabul etti ve Phase 1C başlangıcını onayladı. Phase 1C tasarımı mevcut API temelini, ortak schema üretimini, asgari runtime yetkilerini ve Alembic kontrolünü girdi alır. Kaynakların erişim/lisans ve zaman kanıtı Phase 2'ye, pilot sınırı ve üretim grid'i Phase 2–3'e, veri seti ve model doğrulaması Phase 4'e bağlıdır. [Durum](PROJECT_STATUS.md) · [Teslim](reports/PHASE_1B_REPORT.md)

Phase 1C yerel operasyon altyapısı incelemede. Phase 1D CI kapıları ve Phase 2 gerçek veri ayrı başlangıç onayı bekler. [Operasyon mimarisi](OPERATIONAL_ARCHITECTURE.md)

Phase 1D ve Phase 1 genel kabulü kapandı. Phase 2A erişim hazırlığı, Phase 2B Open-Meteo pilotu ve Phase 2C NASA FIRMS VIIRS pilotu kabul edilerek kapandı. Phase 2D–2F kabul edildi. Muğla TR-48 akademik referansı onaylandı. [Phase 2 hazırlığı](PHASE_2_READINESS.md)

## Phase 2 ürün kapıları

| Alt faz | Sınır |
| --- | --- |
| 2A | Kaynak sicili, hak ve erişim hazırlığı, sınırlı metadata probları. |
| 2B | Open-Meteo meteorolojik tahmin girdilerinin kontrollü edinimi. |
| 2C | FIRMS aktif gözlem erişimi ve bilinmeyen gözlem kapsamının temsili. Swath ve bulut maskesi kanıtı sonraki bilimsel edinim kapısında. |
| 2D | AFAD/USGS erişim, lisans ve katalog meta-model hazırlığı. İzinli katalog uygulamasının kapsam kararı Phase 7 ile eşgüdümlü. |
| 2E | Kontrollü tarihsel edinim, kalite, lineage ve karantina. |
| 2F | Canlı kaynak entegrasyon kabulü, kapsam/rate limit ve idempotency kanıtı. |

Phase 2A–2F kabul kayıtları proje durumunda yer alır. Phase 3 başlangıcı bağımsız kullanıcı onayına ve pilot AOI ve tile koşullarına bağlıdır. [Kaynaklar](DATA_SOURCES.md) · [Phase 2D kapsam önerisi](reports/PHASE_2C_CODEX_AUDIT.md#phase-2d-kapsam-önerisi)
