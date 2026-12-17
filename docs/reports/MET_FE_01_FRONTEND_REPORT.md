# MET-FE-01 Türkiye Meteoroloji Araştırmaları

**Görsel durum** `USER_VISUAL_ACCEPTED`

**Bilimsel ve teknik durum** `REVIEW_REQUIRED_WITH_LIMITATIONS`

**Önizleme** [Meteoroloji çalışma alanı](http://127.0.0.1:3437/meteorology)
**Başlangıç** `b5f2bc5c16f2e8b77c45d437ee0ecdcc814ecd5b` · `met_0009_verification` · [PR #29](https://github.com/ErdemYy/AFET360/pull/29) · [CI 49876476844](https://github.com/ErdemYy/AFET360/actions/runs/49876476844)

PR #29 uzak dalı çalışma sırasında `209b066399e12a8669e1b2c2537ce11a7f3f4b75` commit’ine ilerledi. Frontend dalının atası sabit başlangıç checkpoint’idir. Taslak PR istenen hareketli backend dalına açılır.

## Görsel kabul

Proje sahibi 17 Aralık 2026 tarihinde mevcut 12 ekranı ve tasarımı `c3b22db7fc424b18954697021dc8a388fdcbd482` commit’inde kabul etti. [Full CI 49997265104](https://github.com/ErdemYy/AFET360/actions/runs/49997265104) sonucu SUCCESS (19/19). Kabul kaydı sekiz belgeyi kapsar. [Taslak PR #30](https://github.com/ErdemYy/AFET360/pull/30) açık ve taslak kalır.

## Ekranlar

| Rota | Çalışma alanı |
| --- | --- |
| `/meteorology` | Türkiye Meteoroloji Araştırmaları |
| `/meteorology/stations` | İstasyon atlası ve gözlemler |
| `/meteorology/climatology` | Klimatoloji ve iklim normalleri |
| `/meteorology/temperature` | Sıcaklık aşırılıkları |
| `/meteorology/precipitation-wind` | Aşırı yağış ve rüzgâr |
| `/meteorology/convective` | Konvektif fırtına ortamları |
| `/meteorology/winter-hazards` | Kış meteorolojisi |
| `/meteorology/dust` | Atmosferik toz |
| `/meteorology/forecasts` | NWP ve ensemble araştırmaları |
| `/meteorology/verification` | Tahmin doğrulama |
| `/meteorology/ensemble-skill` | Ensemble doğrulama ve beceri |
| `/meteorology/readiness` | Bilimsel hazırlık ve kaynaklar |

Ana harita menüsünde Meteoroloji Araştırmaları bağlantısı mevcut hava durumu görünümünün yanında bulunur. Ekranlar Deprem, Flood ve Heyelan araştırma düzenini kullanır. İl referans koordinatları, seçili il geometrisi ve istasyon metadata noktaları ayrı katmanlardır. Seçim klavye ile açılan listelerde de yapılabilir. Harita sınırı, kaynak ve il istasyon sorgusuna iletilir.

## Bilimsel sözleşme

FastAPI HTTP OpenAPI çıktısında 140 meteoroloji GET doğrulandı. Rota ve sorgu allowlist’i sözleşmeden çıkarıldı. İstemci sayfalama zarfını doğrular. Açık uçlu satır şemalarında grafik ve harita alanları gerçek sorgu kolonlarıyla eşleştirildi. Boş yanıt `CONNECTED_EMPTY`, ulaşım veya DB bağlantı hatası `503 · UNAVAILABLE`, metrik yokluğu `NULL` olarak görünür. Yanıtlar sayısal araştırma sonuçlarını üretim kodunda sabitlemez. [API matrisi](MET_FE_01_API_PARITY_MATRIX.md)

Model, kalibrasyon, dondurulmamış baseline, pasif tahmin, resmî uyarı, strict As-Of ve negatif etiket sınırları ekranlarda görünür. Grafikler ait oldukları sayfa ve seri ayrımını korur. Sadece ardışık ölçüm aralıkları zaman serisinde birleştirilir. Üye yüzdelikleri çalışma örneklemine aittir. Raster sicilleri metadata olarak sunulur.

## Ortam ve performans

Yerel FastAPI `127.0.0.1:8437` üzerinden salt okunur metadata sundu. PostGIS sorguları `503` döndürdü. Docker Linux motoru erişilemedi ve mevcut DB volume’ları kullanılmadı. Dolu PostGIS görsel kanıtı açıktır. İstemci testindeki sayısal değerler Playwright fixture’ıdır. Bilimsel model ve metrik doğrulaması bu frontend tesliminde yürütülmedi.

Sayfa başına tek etkin veri görünümü, harita ekranlarında ayrıca coğrafya ve görünür istasyon sorguları kullanılır. İstasyon bbox değişikliği 400 ms beklenir. Değişen filtre ve rotada istek iptal edilir. Harita kodu atlas ekranlarında yüklenir. BFF sorgu sözleşmesini, istek süresini ve yanıt boyutunu sınırlar.

## İzolasyon

`AFET360-Meteorology-Frontend` · `codex/meteorology-met-fe-01-research-workspace`. Backend API, bilimsel motor ve migration farkı sıfır. Main, Deprem #7, Flood #13, Heyelan #14–#18 ve #25, Meteoroloji #19–#29, Wildfire çalışma hattı ve yerel arşivler korunmuştur. Graphify `NOT_RUN`. Ortak manifest başka bir checkpoint’e ait. Yeni graf veya harici aktarım yapılmadı.

## İnceleme

[Test ve kabul matrisi](MET_FE_01_ACCEPTANCE_MATRIX.md) · [Görsel QA](MET_FE_01_VISUAL_QA_REPORT.md) · [Afetler arası tasarım uyumu](MET_FE_01_CROSS_HAZARD_DESIGN_PARITY_REPORT.md)

Yerel TypeScript, ESLint, production build, 15 Vitest ve Meteoroloji Playwright smoke/etkileşim ve görsel QA kontrolleri geçti. Chromium’da 60 görüntü incelendi. Üç referans afet ana ekranı ayrı kaynak kopyalarında HTTP 200 döndürdü. Dolu PostGIS, rüzgâr gülü, sürekli ensemble fan serisi, bazı istasyon alias ve profil bağlantıları, bootstrap güven aralığı alanlarının API doğrulaması ve tam WCAG AA denetimi açık. [API matrisi](MET_FE_01_API_PARITY_MATRIX.md) · [PR kalite kontrolleri](https://github.com/ErdemYy/AFET360/pull/30/checks)
