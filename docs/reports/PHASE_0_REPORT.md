# Phase 0 teslim raporu

**Tarih** 24 Kasım 2026, Europe/Istanbul.

**Çalışma alanı** `<repo>`

**Nihai durum** **REVIEW_REQUIRED**, kullanıcı incelemesi ve açık onayı bekleniyor.

## 1. Geliştirme ortamı

Windows 11 Home Single Language x64 (10.0.26300), AMD Ryzen 7 7735HS (8 çekirdek, 16 mantıksal işlemci), 15,25 GiB işletim sistemi tarafından görülen fiziksel RAM ve denetim sırasında C: üzerinde yaklaşık 315,4 GiB boş alan. AMD Radeon entegre ve NVIDIA RTX 4050 Laptop GPU algılandı. Firmware sanallaştırması etkin görünüyor. WSL durum komutu sistem bileşeninin kurulu olmadığını bildirdi.

| Araç | Tespit |
| --- | --- |
| Python ve py | 3.14.10, `py -0p` bu tek runtime'ı listeledi |
| Node.js | 26.13.1, Program Files |
| pnpm | 11.25.0, Codex runtime fallback komutu |
| Git | 2.56.1.windows.1, WinGet MinGit |
| Docker | PATH ve standart Docker CLI yolunda tespit edilmedi |
| uv | PATH ve standart kullanıcı bin yolunda tespit edilmedi |
| Graphify | PATH, etkin Python paketleri ve standart kullanıcı bin yolunda tespit edilmedi. Sürüm/executable alınamadı. |

CPU pilotu için 4 thread, tek ağır işçi, yaklaşık 4 GiB ağır iş RAM ve 20 GiB proje verisi tavanı önerilir. Donanım ölçümü geliştirmenin kapasite planıdır. Çalışma süresi, GPU performansı ve sunucu yükü ölçülmedi.

## 2. Oluşturulan belgeler

- Kök dosyalar [README](../../README.md), [AGENTS](../../AGENTS.md), [.gitignore](../../.gitignore) ve [.env.example](../../.env.example).
- Ürün ve uçtan uca plan [vizyon](../PROJECT_VISION.md), [ürün gereksinimleri](../PRODUCT_REQUIREMENTS.md), [sistem mimarisi](../SYSTEM_ARCHITECTURE.md), [yol haritası](../ROADMAP.md), [arayüz](../UI_UX_SPECIFICATION.md).
- Bilimsel temel [sınırlar](../SCIENTIFIC_BOUNDARIES.md), [ML araştırma planı](../ML_RESEARCH_PLAN.md), [simülasyon](../SIMULATION_DESIGN.md), [hipotezler](../research/HYPOTHESES.md), [deneyler](../research/EXPERIMENTS.md), [baseline](../research/BASELINES.md) ve [kabul metrikleri](../research/ACCEPTANCE_METRICS.md).
- Veri ve işletim [kaynaklar](../DATA_SOURCES.md), [yönetişim](../DATA_GOVERNANCE.md), [sözleşmeler](../DATA_CONTRACTS.md), [güvenlik](../SECURITY_MODEL.md), [test stratejisi](../TEST_STRATEGY.md), [risk kaydı](../RISK_REGISTER.md), [durum](../PROJECT_STATUS.md), [protokol](../DEVELOPMENT_PROTOCOL.md), [Graphify](../GRAPHIFY_WORKFLOW.md).
- [ADR dizini](../adr/README.md) ve beş karar kaydı. Bu raporla birlikte toplam 32 proje dosyası.

## 3–4. Mimari ve teknoloji kararları

FastAPI modüler monolit, aynı domain'i kullanan arka plan işçileri ve PostgreSQL/PostGIS. Next.js/React/TypeScript sunumu, tek harita motoru MapLibre GL JS. İlk asenkron iş kuyruğu DB lease ve idempotency ile çalışır. Coğrafi veri yükü COG/GeoParquet artifact alanında tutulur. Redis, S3, SSE, CesiumJS, PyTorch ve MLflow ihtiyaç kanıtına bağlıdır.

Python 3.12 x64 ve Node 24 LTS hedefleri, kurulu sürümlerden farklıdır. Aday paket metadata'sında Python wheel, Node engine ve React peer aralıklarına bakıldı. Bu bilgisayarda kurulum ve bütünleşik build aşaması Phase 1/3 kabul kapısıdır. Docker Compose hedefi WSL2 hazırlığına bağlıdır. Native PostgreSQL/PostGIS alternatifinin sürüm eşleşmesi ayrı denetlenir. [Mimari karar kayıtları](../adr/README.md)

## 5. Kaynak doğrulama

| Sınırlı erişim kontrolü | Sonuç |
| --- | --- |
| Open-Meteo Forecast | HTTP 200, 1.263 B, tek nokta ve tek gün, beklenen saatlik alanlar |
| USGS FDSN | HTTP 200, 1.267 B, GeoJSON bir olay |
| Earthdata CMR | HTTP 200, 7.361 B, VNP14IMG bir koleksiyon metadata kaydı |
| AFAD APIV2 | Windows curl HTTP 200, 331 B, bir JSON olay ve şema alanları. Python TLS zinciri hatası. |
| FIRMS availability CSV | Anahtarsız HTTP 401. Anahtarlı Area ve arşiv erişimi açık iş. |

CDS/EWDS, ERA5/ERA5-Land, EFFIS/GloFAS, Sentinel-1/2, MGM, OSM, WorldPop, DEM ve MTA için resmî ürün/erişim kaynakları incelendi. Ürün verisine erişim, eksik ticari koşullar ve kota alanları envanterde ayrı işaretlendi. Smoke sonucu ürün ailesine, geçmiş arşive veya lisans kapsamına genellenmez. [Kaynak envanteri](../DATA_SOURCES.md)

## 6–8. Araştırma, MVP ve yol haritası

Araştırma, Muğla'da 24/48/72 saatte yeni VIIRS tespit kümesi öngörüsünün meteoroloji ve coğrafi girdilerle iyileşip iyileşmediğini ölçer. FWI ve mevsimsel baseline, zaman/coğrafya holdout, as-of verisi, PR-AUC, Brier, kalibrasyon ve belirsizlik planlandı. Tespit, tutuşma ve yayılım ayrı hedeflerdir. Performans sonucu üretilmedi. [Araştırma planı](../ML_RESEARCH_PLAN.md)

İlk çalışan MVP Phase 2–3'te bir Muğla pilot haritasında FIRMS VIIRS sıcak noktaları, Open-Meteo tahmini, veri kökeni ve eksik/eski durumlarını sunar. Phase 4'te veri ve bilimsel kabul koşullarına göre araştırma çıktıları eklenir. Phase 5–10 simülasyon, afet modülleri ve araştırma bildirimleri. Phase 11–14 arayüz, bilimsel geçerleme, güvenlik ve akademik teslim. [Ürün kapsamı](../PRODUCT_REQUIREMENTS.md) · [15 faz ve kapıları](../ROADMAP.md)

## 9–10. Graphify ve açık riskler

Graphify kurulum tespit edilmedi. Upstream Codex kurulumu ve güncelleme örnekleri belgelendi. Yerel komut yardımı ve sürüm seçimi ayrı kurulum sonrası doğrulanır. Kurulum için proje kapsamı önerilir. Ana riskler FIRMS erişimi, yeterli yayın zamanı doğrulanmış meteorolojik arşiv ile uydu gözlemi, ulusal genelleme, veri yeniden dağıtım hakları, AFAD Python TLS zinciri ve Windows kurulum yoludur. [Graphify](../GRAPHIFY_WORKFLOW.md) · [Riskler](../RISK_REGISTER.md)

## 11. Belge kontrolleri

Otomatik belge denetimi PASS. 32 dosya, 93 yerel bağlantı, 220 tablo satırı ve UTF-8 kontrol edildi. 5 ADR, 19 ekran, 15 faz, 17 kaynak, 15 motor ve 17 sözleşme sayımı doğrulandı. Git ignore ve env yer tutucuları kontrol edildi. Dış kaynak link taraması ile hatalı OGC, NASA ve MGM hedefleri güncellendi. Dış veri ve paket kontrolleri yukarıdaki dar kapsamla yürütüldü. Uygulama, entegrasyon, yük, arayüz ve model testleri **NOT_RUN**. Kullanıcı incelemesinde pilot bölge, kaynak ve model hedefi, bilimsel kapılar ve kurulum yolu doğrulanmalıdır.

## 12. Kullanıcı onayı bekleyen kararlar

1. Muğla pilotu ve Phase 2–3 FIRMS/Open-Meteo haritası.
2. FastAPI/PostGIS, Next.js ve MapLibre mimarisi. Python 3.12, Node 24 ve Compose/WSL2 veya native PostGIS çalışma yolu.
3. Akademik hedef olarak yeni uydu tespit kümesi, Phase 4 aday ölçütleri ve yeterli kayıt bulunmazsa ileriye dönük toplama.
4. Phase 0 kabulü, varsa ayrı Graphify kurulum kapsamı ve Phase 1 başlangıç yetkisi.

## 13–14. Git ve tamamlanma durumu

Boş çalışma alanında yerel `main` deposu başlatıldı. Dosyalar untracked, remote ve commit yok. Push veya deployment yapılmadı. Phase 0 **REVIEW_REQUIRED**. Phase 1 başlamadı.
