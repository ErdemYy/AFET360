# Phase 3A teslim raporu

25 Kasım 2026 · Muğla jeo-uzamsal temel

Phase 2 başlangıç checkpoint'i `d8fc87ed6065d9b35342e7ad497490f22eebf0db` temiz yerel ve uzak `main` ile eşleşti. GitHub deposu PRIVATE. Önceki kabul ve QA kanıtları korunur. Phase 3A çalışma dalı `codex/phase-3a-geospatial-foundation`. Review head, PR, merge SHA, Review CI ve main CI kimlikleri başarılı koşularla aynı commit'lere bağlanır. [90 maddelik kabul matrisi](PHASE_3A_ACCEPTANCE.md)

## Gerçek araştırma geometrisi

Muğla OSM TR-48 relation 223136 sürüm 78, akademik pilot referansıdır. Kabul edilmiş yerel GeoJSON SHA-256 `5db83beccb27d3b9a368a432ff847c501de94133d833cae4af6a3aa063adc693` ile eşleşti. Kaynak yanıt hash'i önceki edinim kanıtından gelir. `mugla-research` AOI v1 ayrı kimlik ve provenance ile identity / 0 m buffer türetimidir. AOI canonical EWKB SHA-256 `2a4a205599b109a24ba80132fc3caaa384b945afb626001fe32f789e197ef4e1`. Bounds WGS84 lon/lat `[27.118267, 36.2350456, 29.7932051, 37.6017545]`. 735 dış halka konumu, sıfır delik ve en çok yedi ondalık basamak. ODbL 1.0 ve © OpenStreetMap contributors atfı korunur. Kıyı ve kara/su ayrımı için bağımsız maske gereklidir. [Onaylı yerel kaynak](../MUGLA_PILOT_BOUNDARY.md) · [Geospatial mimari](../GEOSPATIAL_ARCHITECTURE.md)

| CRS | Alan m² | Dış halkadaki doğrusal ölçek aralığı |
| --- | ---: | --- |
| EPSG:32635 | 17.755.270.990,747 | 0,999601364–1,000362633 |
| EPSG:32636 | 17.824.086.616,730 | 1,000605309–1,002978177 |
| EPSG:6933 | 17.761.677.758,360 | Eş alan karşılaştırması |
| WGS84 elipsoit | 17.761.663.625,282 | Jeodezik referans |

Muğla'nın tamamı UTM35N zonunda. 35N alanı elipsoit referansından yaklaşık %0,036 daha düşük. WGS84'dan UTM'ye tüm sınır noktalarında PostGIS 3.6.4 ve pyproj 3.7.2 azami farkı yaklaşık 9,39×10⁻¹⁰ m, pyproj round-trip 2,85×10⁻⁹ m, PostGIS geography round-trip ölçümünde 0 m. Örnek mesafe UTM 7.108,811 m ve jeodezik 7.110,530 m. PostGIS ile pyproj arasındaki örnek mesafe farkı 7,19×10⁻¹¹ m. Eşikler 1 mm ve 0,1 m². Bu değerler sayısal tutarlılığı ölçer. [CRS ADR](../adr/0010-mugla-research-crs.md)

## Grid ve eşleştirme

| Grid | Hücre | Tam / kısmi | Boşluk m² | AOI dışı sayısal fark m² | Örtüşme m² |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10 km primary | 229 | 122 / 107 | 0 | 0,00000315 | 0,00002289 |
| 5 km sensitivity | 813 | 602 / 211 | 0 | 0,00000584 | 0,00005341 |

1.042 hücrenin tamamı geçerli, benzersiz, pozitif alanlı ve doğru SRID'de. 813 parent bağlantısı indeks ve geometrik içerme ile doğrulandı. Çevrimdışı regeneration aynı UUID'leri, manifest ve geometri hash'lerini üretti. Tekrarlanan yazma aynı DB satır parmak izlerini bıraktı. Manifest SHA-256 değerleri 10 km için `3c518d8e7baef53511c0a0a430f9c7935762fbb7ed1eb33ccfa8b9760c815261`, 5 km için `28e60a067d29e4b4ee665d574264894a332d0d7f42e4396f9bd1ac8b0142dc23`.

| Her çözünürlükte | Gerçek kaynak sonucu |
| --- | --- |
| Open-Meteo canlı | 3 forecast run, 1.314 değer korunarak üç hücre örneklendi. 10 km'de 226, 5 km'de 810 canlı örneklenmemiş hücre. |
| Open-Meteo arşiv | İki ayrı edinim, 96 değer korunarak iki hücre örneklendi. 10 km'de 227, 5 km'de 811 tarihsel örneklenmemiş hücre. Toplam beş requested/returned çifti farklı. |
| NASA FIRMS | 138 benzersiz tarihsel NOAA-20 VIIRS Standard tespiti ASSIGNED, AOI dışı 0. Canlı tespit 0. |
| USGS | 2017 kaynak zaman penceresinden bir olay ve bir tarihsel episantr revizyonu ASSIGNED. AFAD kaydı sıfır. |

Aktif ilişki sürümü 2, iki grid için toplam 288 kayıt. Yerel ilk üretim, USGS sabit 2017 pilotunu LIVE etiketlemişti. Sürüm 2 bu sınıflandırmayı HISTORICAL olarak düzeltir ve ilk yerel audit sürümünü değişmez biçimde saklar. Geometri, hücre sahipliği ve kaynak kayıtları aynı kalır. Sıfır negatif eğitim etiketi, sıfır araştırma tahmini, kapsama UNKNOWN ve as-of false. Yazılım doğrulaması kaynak yayım zamanı, uydu swath/bulut, fiziksel yangın doğrulaması veya model performansı için bilimsel kanıt oluşturmaz.

## API ve pilot benchmark

Gerçek kaynaklarla katman sayfası, GeoJSON geçerliliği, 138 FIRMS kimliğinin sayfalanması, 25 m filtre, weather requested/returned metadata, USGS iki boyutlu episantr ve hücre lookup doğrulandı. 1 MiB gövde sınırının hata davranışı izole fixture ile test edildi. GeoJSON katman örneği `type=FeatureCollection`, `layer=firms-historical`, `mode=HISTORICAL`, `coverage_status=UNKNOWN`, `as_of_eligible=false`, NASA lisansı ve atfı. İlk 100 kayıt sayfası 97.087 bayt. Çıktı verisinin kendisi yerel kalır. [API uçları ve limitleri](../GEOSPATIAL_API.md)

| Ölçüm | İlk çağrı ms | Sonraki 10 çağrı medyanı ms | Yanıt bayt |
| --- | ---: | ---: | ---: |
| Nokta lookup | 84,44 | 7,35 | 253 |
| Grid manifest listesi | 5,57 | 4,72 | 1.422 |
| 5 km hücre sayfası, 50 hücre | 11,79 | 11,37 | 26.770 |
| Bbox hücre sayfası | 9,36 | 8,86 | 11.949 |
| Hücre özeti | 6,70 | 5,36 | 443 |
| AOI | 11,06 | 8,14 | 18.939 |

Windows ve aynı yerel Docker PostgreSQL 17.11/PostGIS 3.6.4, sıralı ASGI çağrıları ve ilk çağrıda yeni bağlantı havuzu. DB disk cache'i ayrıca sıfırlanmadı. İlk üretim AOI 0,053 s, 10 km hazırlama 0,338 s ve yazma 0,075 s, 5 km hazırlama 1,049 s ve yazma 0,180 s, ilişki üretimi 1,053 s. Düzeltme sürümü ilişki işlemi 2,778 s. EXPLAIN ANALYZE hücre bbox sorgusunda `ix_cell_geometry` 0,162 ms, noktalarda `ix_spatial_association_location` 0,019 ms. Peak memory NOT_RUN. Türkiye ölçeğinde kapasite veya gecikme garantisi verilmez.

## Bütünlük, geri yükleme ve güvenlik

Migration head `0009_geospatial_foundation`. Boş kurulum, izole downgrade/upgrade, drift, yetkiler ve mevcut yedekten izole upgrade geçti. İlk yedek 269.954 bayt, geri yükleme 1,250 s. Gerçek geospatial kayıtları içeren sonraki yedek 524.138 bayt, geri yükleme 1,172 s. İkinci hedefte satır parmak izi, schema ve çevrimdışı yeniden üretim eşleşti. DB OID ve instance kimliği aynı. Önceki veri ve provenance parmak izleri eşleşti. Yeni OSM kayıtları eklemeli ve worker heartbeat geçici olarak istisnadır. Frontend kaynaklarında ve önceki QA dosyalarında içerik farkı yok.

İlk yerel Full koşusu eski bilimsel tablo sayısı beklentisi nedeniyle 18 PASS / 1 FAIL gösterdi. Beklenti migration'ın eklemeli katalog kapsamına güncellendi. Son yerel Full 182 benzersiz backend testi içerir. Phase 3A kapsamı 9 geometri parametresi ve 1 izole API/DB entegrasyon testi. 5 Vitest, 1 Playwright, üretim build, migration ve sözleşme drift, restore, Ruff, mypy, bağımlılık denetimleri ve actionlint geçti. Gitleaks sürüm edinimi son Full kaydında BLOCKED kaldı. Önceki Full'da checksum ile doğrulanmış aynı v8.30.0 yürütülebilir dosyası son review snapshot ve Git geçmişinde eşdeğer güncel tarama için kullanılır. [Kabul matrisi ve kapanış](PHASE_3A_ACCEPTANCE.md)

Graphify yerel artımlı AST, Markdown ve statik DDL ile 170 kaynak, 1.389 düğüm ve 3.796 ilişkiye güncellendi. Ham kaynak, türetilmiş koordinat dosyası, sır, yedek ve QA graf kapsamı dışıdır. Kaynak ağacı ve uzak CI kanıtı kapanışla eşleştirilir. [Graphify iş akışı](../GRAPHIFY_WORKFLOW.md)

## Phase 3B devri

Phase 3 genel durumu IN_PROGRESS. Phase 3B ve 3C NOT_STARTED. Yerel API, web, worker, scheduler ve PostgreSQL inceleme için çalışır. Otomatik edinim kapalı. Kapanış sonrası kullanıcı işlemi gerekmiyor. Etkileşimli harita için ayrı başlangıç onayı, tile/stil/font kullanım koşulu, erişilebilirlik ve görünür atıf doğrulaması beklenir. [Harita başlangıç hazırlığı](../PHASE_3_READINESS.md) · [Açık bilimsel riskler](../RISK_REGISTER.md)
