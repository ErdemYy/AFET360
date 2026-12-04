# Deprem modülü · Ana platform entegrasyon devri

## Yerel platform uyumu

Edge’de **Ana Harita → Deprem → Ana Harita** geçişi, açık tema ve EN tercihiyle doğrulandı. `workspace/catalog.ts` içindeki `afet360-workspace-preferences-v1` anahtarı iki görünümde ortaktır. Araştırma başlığı ve kesit bağlantıları `earthquake/research-nav.tsx` üzerinden geçer. Deprem sekmeleri AOI ve snapshot bağlamını deprem sözleşmesine göre taşır. Platforma dönüş ortak görünüm tercihlerini korur. Snapshot kimliği başka bir afet kaynağına dönüştürülmez.

`apiBaseUrl` loopback’e izin verir. BFF için açık yerel araştırma ayarı, same-origin denetimi, yöntem/yol/parametre izin listesi, PNG/MVT içerik ve boyut sınırı ile `private, no-store` geçerlidir. Kaynak hakları ham veri, bilimsel kayıt ve kullanıcı sunumu boyunca ayrı uygulanır.

## Salt okunur Git entegrasyon incelemesi

4 Aralık 2026 anlık görünümünde main `01c7b99`, Draft PR #7 tabanı main ve GitHub durumunda `MERGEABLE`. PR #6 (`806e8286`) main’e, PR #8 (`b1e6f272`) ve #9 (`1a6285df`) #6 dalına bağlı. Üçü de açık taslaktı. Ortak main tabanına göre teknik dosya kesişimi:

| Dal | Potansiyel gözden geçirme noktası |
| --- | --- |
| #6 | Uygulama, migration, kilit/CI ve script yollarında ortak değişiklik görülmedi. |
| #8 | `scripts/quality.py` ve `scripts/quality_security.py` iki dalda değişmiş. |
| #9 | Aynı kalite betikleri ve `pnpm-lock.yaml` iki dalda değişmiş. |

İncelenen üç wildfire PR farkında Alembic migration dosyası değişikliği yok. Deprem zinciri mevcut `0010_terrain_raster_foundation` üzerinden `eq_be4_advanced_scientific` noktasına ilerliyor. Gelecekte ortak commit’e göre Alembic head ve temiz migration, `packages/contracts` şemaları, `MapView` ve ortak header, environment ayarları ve kilitli bağımlılıklar birlikte doğrulanmalıdır. Ortak dosya yolu olası çakışma sinyalidir. Bu inceleme birleştirilmiş kodu doğrulamaz.

## İlerideki wildfire geçişi

**WAITING_FOR_WILDFIRE_COMPLETION**. Deprem modülü donduruldu. Aşağıdaki entegrasyon adımları geçerlidir.

1. Wildfire teslimi kendi veri erişim ve bilimsel kabul kapılarından geçer. Mevcut çalışma ağacında wildcard veri veya demo model kartı kullanılmaz.
2. Ortak başlık, dil, tema ve gezinme ana platformda uzlaştırılır. Her modülün AOI, zaman penceresi, veri sözleşmesi, kaynak hakları ve model kısıtı bağımsızdır.
3. Tarihsel olay, PSHA tehlikesi, gözlenen yangın sıcak noktası, tahmin olasılığı ve risk ayrı ürün etiketleri taşır. Yapay birleşik risk skoru tanımlanmaz.
4. Birleşim yetkisi verildiğinde tek seferde lockfile ve kalite betiklerini uzlaştırıp Full CI, izole migration/recovery, modül hak testleri ve gerçek araştırma demolarını çalıştırmak gerekir.

## Yayın statüleri

| Hedef | Durum ve kapı |
| --- | --- |
| Yerel araştırma | `LOCAL_RESEARCH_READY`, ürün `FROZEN`. [EQ-9 kapanışı](../reports/EQ_9_CLOSURE_REPORT.md) |
| Dahili demo | `LOCAL_RESEARCH_DEMO_READY`, izinli kullanıcı ve loopback üzerinde. Ağ üzerinden paylaşım ayrı yetki gerektirir. |
| Public production | `NOT_AUTHORIZED`. ISC ve kısıtlı sağlayıcı verisinin kamudan dışlanması ve hak kapılarının ayrı doğrulanması gerekir. |
| Main birleşimi ve harici yayın | `NOT_PERFORMED`. Birleşim ve dağıtım için ayrı işlem yetkisi gerekir. |

[Çalışma zamanı](EARTHQUAKE_RUNTIME_MANIFEST.md) · [Kaynak hakları](EARTHQUAKE_FINAL_LIMITATIONS_REGISTER.md) · [Kalite kapıları](../QUALITY_GATES.md)
