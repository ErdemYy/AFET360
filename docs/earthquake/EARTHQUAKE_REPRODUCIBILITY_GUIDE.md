# Deprem modülü · Yeniden üretilebilirlik rehberi

## Ortam ve dondurma

- Bilimsel kaynak, migration ve hesaplama referansı `81086e704056a029a1162bd1cfdc755a90a06680`. Görsel kabul edilen arayüz `ff516d867409d44365eb85955f3b501ef8457ba3`. EQ-9 teknik inceleme commit’i [Draft PR #7](https://github.com/ErdemYy/AFET360/pull/7) üzerinde doğrulanır.
- Tekrarlanabilir kurulum için kilitli `uv.lock` ve `pnpm-lock.yaml`, CI Python 3.12.16, uv 0.13.9, Node 24.22.3 ve pnpm 11.25.0. Next.js 16.4.6, React 19.3.1, MapLibre 6.19.0 ve Playwright 1.65.1. Mevcut Windows inceleme sunucusu Node 26.13.1 ile çalıştı. Desteklenen referans Node sürümü CI’daki 24.x’tir.
- Gözlenen Docker 29.9.3, Postgres 17.11, PostGIS 3.6.4, Alembic head `eq_be4_advanced_scientific`. Konteyner `afet360-eq-runtime-postgis`, veritabanı `afet360_eq_runtime`, adlandırılmış volume `afet360_eq_runtime_pgdata`. API `afet360_app` rolüyle okur.

## Araştırma kimlikleri ve kanıt zinciri

| Ürün | Yeniden üretim girdisi ve kayıt |
| --- | --- |
| Katalog ve AOI | Ege `eq-aoi-aegean-v1` → `eq2-aegean-v1`. Muğla açıkları `eq-aoi-mugla-offshore-v1` → `eq4-mugla-offshore-lowmag-v1` ve v2. AOI geometrisi ve sürümü `/aois`, kanonik uzlaştırma `/reconciliation/runs`, girdi/çıktı SHA-256 ve FK zinciri `/provenance/lineage`. |
| Kaynak revizyonları | USGS NEIC ve EMSC sağlayıcı revizyonları ile izinli yerel ISC katkısı. Kaynak önceliği, indirme pencere manifesti, revizyon ve checksum katalogla birlikte korunur. ISC bülten gecikmesi ve yeniden dağıtım kısıtı geçerlidir. GEM GAF-DB `gem-gaf-db-harmonized-v1` ve Copernicus DEM GLO-30 Muğla DSM ayrı kaynaklardır. |
| Sismisite | Aki–Utsu ve ayrık Tinti–Mulargia aynı kapsamlı kestirimler için karşılaştırılır. Snapshot, büyüklük türü, eşik, örneklem, yöntem ve belirsizlik kayıtları `/analytics/runs`, `/analytics/tinti-mulargia`, `/analytics/temporal-completeness` üzerindedir. |
| Kümelendirme | `eq5.hdbscan.geodesic.v1`, `EXACT_PRIM_MST` ve `APPROXIMATE_SPARSE_KNN_MST`. Çalışma sürümü, jeodezik parametreler ve atama `/clustering/runs?include_approximate=true` üzerinden izlenir. İkinci fay null modeli seed 20261203 ve 199 permütasyon kullanmıştır. |
| Artçı | Kohort ana şok kimliği, snapshot, yarıçap, pencere ve Mc ile kilitlenir. Sisam v2 R70 km ve M3,5 kapsamı 186 uygun üyelik. Omori eğitim ve holdout sınırları ayrı. Ortak NHPP seed 20261204, 60 tekrar ve 16 durumlu duyarlılık kayıtları önceki çalışmadan okunur. |
| ESHM20 ve ASB14 | `eshm20-efehr-v2021`, `ESHM20-v2021-EFEHR-API-v1.0.0`, CC-BY-4.0, referans kaya Vs30 800 m/s. Kaynak, yerli düğüm, bölge, kantil ve COG/eğri hash’i ürün kimliğine bağlıdır. ASB14 R_JB girdisi ayrı senaryo kaydında. |

Çalışma ve koşu parametreleri, sabit seed yalnız yöntem tarafından tanımlandığı durumda, UTC kesim zamanı, sürüm, hak, geçerlilik, girdi/çıktı SHA-256 ve belirsizlik birlikte arşivlenir. EQ-9 tekrarında 34 tablo sayımı ve 17 SHA-256, EQ-BE4 restart sonrası kaydıyla birebir eşleşti. Kanıt ve dump erişimi yerel kalır.

## İşletim ve kurtarma

[Kullanım kılavuzundaki](EARTHQUAKE_USER_GUIDE.md) komutlarla mevcut volume’u doğrula ve loopback API’yi aç. `verify-persistence` salt okunur karşılaştırma yapar. `backup --output` yerelde pg_dump ve SHA-256 kaydı oluşturur. Geri yükleme, yetkili bir yedek ve ayrı izole hedef veritabanıyla doğrulanır. Mevcut volume yerinde kalır. Artefaktın tam zarfı olmadan bilimsel tablo yazımı yapılmaz. Deprem runtime ve ayrı kalite recovery prosedürünü kullan. [Kalıcılık protokolü](EARTHQUAKE_RUNTIME_PERSISTENCE_PROTOCOL.md) · [Yedek ve kurtarma](../BACKUP_AND_RECOVERY.md)

[Kaynak matrisi](EARTHQUAKE_SOURCE_MATRIX.md) · [DOI ana veri](https://doi.org/10.12686/eshm20-main-datasets) · [DOI çıktı](https://doi.org/10.12686/eshm20-output) · [DOI teknik rapor](https://doi.org/10.12686/a15) · [Kısıtlar](EARTHQUAKE_FINAL_LIMITATIONS_REGISTER.md)
