# Phase 2F bütünleşik doğrulama

25 Kasım 2026 · OpenAI Codex · REVIEW_REQUIRED

Başlangıç private main, yerel ve uzak checkpoint `a68cc437e109773f73ce0c688526195ee961aeca`. 248 izlenen dosyanın başlangıç hash'i ve mevcut DB envanteri kaydedildi. Yayın kapsamı için başlangıç çalışma ağacı temizdi. [Phase 2D](PHASE_2D_REPORT.md) · [Phase 2E](PHASE_2E_REPORT.md)

## Veri zincirleri ve işletim

| Kaynak | Gerçek DB ve HTTP kanıtı |
| --- | --- |
| Open-Meteo Forecast | 3 makbuz, 3 forecast run, 1.314 değer. Üç lokasyonun salt okunur API'si HTTP 200 ve as-of false. |
| FIRMS | 3 geçerli boş canlı makbuz. Ek 1 tarihsel Standard makbuz, 138 pozitif termal gözlem, tarihsel liste ve detay HTTP 200. Canlı liste boş. |
| AFAD / USGS | AFAD HTTP 200 metadata probu, saklanan AFAD olayı sıfır. USGS bir gerçek katalog olayı, bir revizyon, bir makbuz. Liste, detay ve revizyon HTTP 200. |
| Tarihsel planlar | 3 kabul edilmiş edinim ve manifest. İki Open-Meteo örneğinde ayrı ayrı 48 değer. Üç ham ve kanonik hash çevrimdışı eşleşti. Tek seferlik dört pilot komutunun tekrarında ağ isteği ve yeni job olmadı. |
| Bilimsel veri | 10 SourceRevision ve 10 ProvenanceRecord. 0 coverage, 0 negatif etiket, 0 araştırma tahmini, 0 gerçek karantina. Karantina fixture ile geçti. |
| İşletim | PostgreSQL, API, web, worker ve scheduler çalışır. Etkin dış veri schedule sayısı sıfır. Önceki Phase 2B ve Phase 2C DB parmak izleri eşleşti. |

İzinli okuma, OpenAPI, worker/scheduler heartbeat, limit reddi, veri kökeni ve raw rol erişimi kontrol edildi. Önceki QA, frontend kaynakları ve bilimsel sözleşme çıktıları korundu. Hazırlanan veriler gözlem arşividir. Bilimsel performans geçerlemesi ve eğitim kapsam dışındadır. [Bütünleşik QA](../qa/phase-2f/verification.json)

## Yerel kalite kapısı

Full koşusunda 18 PASS, 0 FAIL, 1 BLOCKED. Actionlint arşiv edinim adımı pinned release erişiminde takıldı. Aynı sürümdeki önceden doğrulanmış `actionlint 1.7.11` ile workflow lint ayrıca PASS. Bu iki ölçüm ayrı kayıttır. 172/172 benzersiz backend, 5/5 Vitest, 1/1 Playwright, frontend lint/typecheck/build, Ruff/format, mypy, üretilen Python/TypeScript sözleşmeleri, bağımlılık taramaları ve secret scanning geçti. Son birleşik kalite API düzeltmesi 2/2 hedefli regresyon ve yerel HTTP kontrolüyle yeniden doğrulandı.

`0006_firms_observations → 0007_earthquake_catalog → 0008_historical_acquisition`. Eklemeli migration mevcut volume kimliğini korudu. Temp DB üzerinde boş şema, downgrade/upgrade ve drift geçti. İzole recovery'de yerel tarihsel `0002` arşivi geri yüklendi ve `0008` seviyesine taşındı. Güncel fixture geri yüklemesinde tablo parmak izleri, 11 operasyon tablosu, 62 etkin trigger ve 0 doğrulanmamış constraint geçti. Geliştirme DB'si restore hedefi olarak kullanılmadı.

## Phase 3 hazırlığı

Phase 3 ayrı başlangıç onayı gerektirir. Phase 2 genel kapanışına ek olarak pilot geometri, AOI ve tile lisansı ön koşulları vardır.

- **3A** için önce TR-48 sınır kaynağı ve lisans kararı, sınır ile research AOI ayrımı ve sürüm kilidi. Ardından WGS84 ve pilot UTM/PostGIS kesişim, bbox, SRID, geometri ve NoData kontrolleri, 10 km ana ve 5 km duyarlılık grid deneyleri. Meteoroloji nokta, FIRMS tarihsel ve izinli deprem katalog görünümü bu kaynak kimlikleriyle bağlanır. Bilinmeyen gözlem fırsatı `UNKNOWN` kalır.
- **3B** için MapLibre, izinli tile sağlayıcısı ve atıf, tarih/kaynak filtreleri, veri tazelik ve kapsama katmanları, kaynak ayrı etkileşim ve erişilebilirlik.
- **3C** için ihtiyaç ölçümüyle küçük lisanslı DEM, raster, terrain ve tile performans ölçütleri.

HGM dağıtımı gösterim amaçlıdır. geoBoundaries TUR ADM1 metadata'sında kapsam lisansı ile OSM kaynak referansı ayrı inceleme gerektirir. OSM relation 223136 sürüm 78, admin level 4, TR-48 ve ODbL 1.0 doğrulandı. Sadeleştirilmiş WGS84 polygon yerel referans adayıdır. Resmî/pilot sınır kabulü, üretim AOI'si ve tile seçimi bekliyor. [HGM](https://www.harita.gov.tr/urun/turkiye-mulki-idare-sinirlari/232) · [geoBoundaries metadata](https://www.geoboundaries.org/api/current/gbOpen/TUR/ADM1/) · [OSM relation](https://www.openstreetmap.org/relation/223136) · [OSM lisansı](https://www.openstreetmap.org/copyright)

Open-Meteo ICON 30 Kasım 2026 geçişinden sonra seçili nokta, model, değişken ve birim compatibility yeniden ölçülmeli. Önceki Docker olayının kök nedeni, uzun dönem attempt retention ve AFAD kullanım izni açık. [Open-Meteo DWD](https://open-meteo.com/en/docs/dwd-api) · [Risk kaydı](../RISK_REGISTER.md) · [Kabul matrisi](PHASE_2_FINAL_ACCEPTANCE.md)

## Kapanış kaydı

Yukarıdaki bölüm önceki inceleme anını belgeler. Sonraki kullanıcı onayı ile OSM TR-48 sürüm 78 akademik referans kabul edildi. Araştırma AOI türetimi ve tile lisansı Phase 3 ön koşuludur. [Pilot referansı](../MUGLA_PILOT_BOUNDARY.md) · [Nihai kabul](PHASE_2_FINAL_ACCEPTANCE.md)
