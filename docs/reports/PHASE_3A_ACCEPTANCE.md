# Phase 3A kabul ve kapanış kaydı

25 Kasım 2026 · 90 kriter

Phase 3A kullanıcı tarafından koşullu kapanış için yetkilendirildi. Aşağıdaki tablo review checkpoint öncesi yerel değerlendirmeyi gösterir. Son snapshot güvenlik taraması, review push, aynı head üzerinde tüm kapıları geçen review CI, merge commit, aynı SHA üzerinde tüm kapıları geçen main CI ve üç yönlü main eşleşmesi, kesin ACCEPTED/CLOSED durumunu yürürlüğe sokar. Bu sıra tamamlanana kadar durum REVIEW_REQUIRED'dır.

GitHub Actions koşuları, makinece doğrulanan kapanış kaydı ve güncel kriter durumları yerel `.local/phase-3a/closure.json` ve `.local/phase-3a/PHASE_3A_CLOSURE.md` dosyalarına kaydedilir. Bu yaklaşım final CI raporunu kaydetmek için yeni bir CI döngüsü başlatmaz. Review aşamasında `NOT_RUN` kaydedilen ölçümler, gerçekleşmiş kanıta göre yerel kapanış kaydında güncellenir.

Yerel Full'da sabit Gitleaks sürümünün indirilmesi ayrı BLOCKED kaydıdır. Eşdeğer tarama aynı checksum doğrulamasından geçmiş 8.30.0 ikilisiyle yapılır. Önceki Phase 2 QA ve frontend kaynaklarının SHA-256 karşılaştırması ayrıca saklanır. [Teslim raporu](PHASE_3A_REPORT.md) · [Makine okunur matris](../qa/phase-3a/technical-matrix.json)

| # | Kriter | Review öncesi | Kanıt |
| ---: | --- | --- | --- |
| 1 | Phase 2 kabulü korunuyor. | PASS | Sabit başlangıç, Phase 2 kapanışı ve GitHub görünürlüğü |
| 2 | Başlangıç Git checkpoint'i doğrulandı. | PASS | Sabit başlangıç, Phase 2 kapanışı ve GitHub görünürlüğü |
| 3 | Private GitHub repository doğrulandı. | PASS | Sabit başlangıç, Phase 2 kapanışı ve GitHub görünürlüğü |
| 4 | Kabul edilmiş Muğla GeoJSON bulundu. | PASS | Yerel dosya SHA-256, OSM sicili ve AOI manifesti |
| 5 | GeoJSON checksum eşleşiyor. | PASS | Yerel dosya SHA-256, OSM sicili ve AOI manifesti |
| 6 | OSM relation ve version metadata korunuyor. | PASS | Yerel dosya SHA-256, OSM sicili ve AOI manifesti |
| 7 | ODbL lisans ve atıf korunuyor. | PASS | Yerel dosya SHA-256, OSM sicili ve AOI manifesti |
| 8 | Referans geometry ile research AOI ayrı tutuluyor. | PASS | Yerel dosya SHA-256, OSM sicili ve AOI manifesti |
| 9 | Geometri doğrulama çalışıyor. | PASS | Shapely doğrulama, izole sentetik regresyon ve PostGIS kısıtları |
| 10 | Invalid geometry yönetimi güvenli. | PASS | Shapely doğrulama, izole sentetik regresyon ve PostGIS kısıtları |
| 11 | CRS kararı gerekçelendirildi. | PASS | CRS ADR, gerçek bounds, PostGIS/pyproj karşılaştırması |
| 12 | CRS transform doğrulandı. | PASS | CRS ADR, gerçek bounds, PostGIS/pyproj karşılaştırması |
| 13 | Axis order doğrulandı. | PASS | CRS ADR, gerçek bounds, PostGIS/pyproj karşılaştırması |
| 14 | Round-trip dönüşüm toleransı doğrulandı. | PASS | CRS ADR, gerçek bounds, PostGIS/pyproj karşılaştırması |
| 15 | Metrik alan hesaplaması doğrulandı. | PASS | CRS ADR, gerçek bounds, PostGIS/pyproj karşılaştırması |
| 16 | Metrik mesafe hesaplaması doğrulandı. | PASS | CRS ADR, gerçek bounds, PostGIS/pyproj karşılaştırması |
| 17 | Research AOI sürümlendi. | PASS | AOI v1 kimliği, provenance ve kaynak revizyonu |
| 18 | AOI provenance korundu. | PASS | AOI v1 kimliği, provenance ve kaynak revizyonu |
| 19 | 10 km primary grid üretildi. | PASS | Gerçek grid manifesti, geometrik ölçümler, parent denetimi ve offline replay |
| 20 | 5 km sensitivity grid üretildi. | PASS | Gerçek grid manifesti, geometrik ölçümler, parent denetimi ve offline replay |
| 21 | Grid origin deterministik. | PASS | Gerçek grid manifesti, geometrik ölçümler, parent denetimi ve offline replay |
| 22 | Grid cell kimlikleri deterministik. | PASS | Gerçek grid manifesti, geometrik ölçümler, parent denetimi ve offline replay |
| 23 | Full square ve clipped geometry ayrılıyor. | PASS | Gerçek grid manifesti, geometrik ölçümler, parent denetimi ve offline replay |
| 24 | Sınır hücreleri doğru temsil ediliyor. | PASS | Gerçek grid manifesti, geometrik ölçümler, parent denetimi ve offline replay |
| 25 | Intersection fraction doğrulandı. | PASS | Gerçek grid manifesti, geometrik ölçümler, parent denetimi ve offline replay |
| 26 | Grid geometry validity doğrulandı. | PASS | Gerçek grid manifesti, geometrik ölçümler, parent denetimi ve offline replay |
| 27 | Grid SRID doğrulandı. | PASS | Gerçek grid manifesti, geometrik ölçümler, parent denetimi ve offline replay |
| 28 | Beklenmeyen overlap bulunmuyor. | PASS | Gerçek grid manifesti, geometrik ölçümler, parent denetimi ve offline replay |
| 29 | Grid union ve AOI tutarlılığı doğrulandı. | PASS | Gerçek grid manifesti, geometrik ölçümler, parent denetimi ve offline replay |
| 30 | Parent-child mapping doğrulandı. | PASS | Gerçek grid manifesti, geometrik ölçümler, parent denetimi ve offline replay |
| 31 | Grid manifest oluşturuldu. | PASS | Gerçek grid manifesti, geometrik ölçümler, parent denetimi ve offline replay |
| 32 | Offline regeneration doğrulandı. | PASS | Gerçek grid manifesti, geometrik ölçümler, parent denetimi ve offline replay |
| 33 | Mükerrer grid generation engellendi. | PASS | Gerçek grid manifesti, geometrik ölçümler, parent denetimi ve offline replay |
| 34 | Meteorolojik spatial association çalışıyor. | PASS | 288 aktif ilişki, Phase 2 satır parmak izi, gerçek API ve sentetik sınır regresyonu |
| 35 | Requested ve returned location ayrımı korunuyor. | PASS | 288 aktif ilişki, Phase 2 satır parmak izi, gerçek API ve sentetik sınır regresyonu |
| 36 | Örneklenmemiş hücreler NoData olarak gösteriliyor. | PASS | 288 aktif ilişki, Phase 2 satır parmak izi, gerçek API ve sentetik sınır regresyonu |
| 37 | FIRMS gerçek tarihsel gözlemleri eşleştirildi. | PASS | 288 aktif ilişki, Phase 2 satır parmak izi, gerçek API ve sentetik sınır regresyonu |
| 38 | Farklı FIRMS gözlemleri korunuyor. | PASS | 288 aktif ilişki, Phase 2 satır parmak izi, gerçek API ve sentetik sınır regresyonu |
| 39 | AOI dışı kayıtlar doğru temsil ediliyor. | PASS | 288 aktif ilişki, Phase 2 satır parmak izi, gerçek API ve sentetik sınır regresyonu |
| 40 | Boundary point assignment deterministik. | PASS | 288 aktif ilişki, Phase 2 satır parmak izi, gerçek API ve sentetik sınır regresyonu |
| 41 | Historical/live ayrımı korunuyor. | PASS | 288 aktif ilişki, Phase 2 satır parmak izi, gerçek API ve sentetik sınır regresyonu |
| 42 | USGS spatial association veya OUTSIDE_AOI durumu doğrulandı. | PASS | 288 aktif ilişki, Phase 2 satır parmak izi, gerçek API ve sentetik sınır regresyonu |
| 43 | Event/revision ayrımı korunuyor. | PASS | 288 aktif ilişki, Phase 2 satır parmak izi, gerçek API ve sentetik sınır regresyonu |
| 44 | AFAD license gate korunuyor. | PASS | 288 aktif ilişki, Phase 2 satır parmak izi, gerçek API ve sentetik sınır regresyonu |
| 45 | UNKNOWN observation coverage korunuyor. | PASS | 288 aktif ilişki, Phase 2 satır parmak izi, gerçek API ve sentetik sınır regresyonu |
| 46 | Negatif label üretilmedi. | PASS | 288 aktif ilişki, Phase 2 satır parmak izi, gerçek API ve sentetik sınır regresyonu |
| 47 | as_of_eligible=false sınırlamaları korunuyor. | PASS | 288 aktif ilişki, Phase 2 satır parmak izi, gerçek API ve sentetik sınır regresyonu |
| 48 | Geospatial status API çalışıyor. | PASS | Geospatial API sözleşmesi, gerçek katalog ve izole HTTP/PostGIS testleri |
| 49 | Research AOI API çalışıyor. | PASS | Geospatial API sözleşmesi, gerçek katalog ve izole HTTP/PostGIS testleri |
| 50 | Grid API çalışıyor. | PASS | Geospatial API sözleşmesi, gerçek katalog ve izole HTTP/PostGIS testleri |
| 51 | Grid cell detail çalışıyor. | PASS | Geospatial API sözleşmesi, gerçek katalog ve izole HTTP/PostGIS testleri |
| 52 | Point lookup çalışıyor. | PASS | Geospatial API sözleşmesi, gerçek katalog ve izole HTTP/PostGIS testleri |
| 53 | Bbox filtering çalışıyor. | PASS | Geospatial API sözleşmesi, gerçek katalog ve izole HTTP/PostGIS testleri |
| 54 | GeoJSON serialization geçerli. | PASS | Geospatial API sözleşmesi, gerçek katalog ve izole HTTP/PostGIS testleri |
| 55 | Layer metadata hazır. | PASS | Geospatial API sözleşmesi, gerçek katalog ve izole HTTP/PostGIS testleri |
| 56 | Lisans ve atıf metadata doğru. | PASS | Geospatial API sözleşmesi, gerçek katalog ve izole HTTP/PostGIS testleri |
| 57 | Pagination ve sorgu limitleri çalışıyor. | PASS | Geospatial API sözleşmesi, gerçek katalog ve izole HTTP/PostGIS testleri |
| 58 | Geçersiz input davranışı güvenli. | PASS | Geospatial API sözleşmesi, gerçek katalog ve izole HTTP/PostGIS testleri |
| 59 | Spatial SQL parameterized. | PASS | Geospatial API sözleşmesi, gerçek katalog ve izole HTTP/PostGIS testleri |
| 60 | Credential sızıntısı bulunmuyor. | NOT_RUN | Güncel eşdeğer gitleaks ve outgoing nesne taraması |
| 61 | Migration başarılı. | PASS | Migration, şema drift, izole restore, roller ve DB parmak izleri |
| 62 | Spatial index'ler doğrulandı. | PASS | Migration, şema drift, izole restore, roller ve DB parmak izleri |
| 63 | Schema drift bulunmuyor. | PASS | Migration, şema drift, izole restore, roller ve DB parmak izleri |
| 64 | Contract drift bulunmuyor. | PASS | Migration, şema drift, izole restore, roller ve DB parmak izleri |
| 65 | İzole restore doğrulandı. | PASS | Migration, şema drift, izole restore, roller ve DB parmak izleri |
| 66 | Mevcut DB volume korundu. | PASS | Migration, şema drift, izole restore, roller ve DB parmak izleri |
| 67 | Önceki meteorolojik veriler korundu. | PASS | Migration, şema drift, izole restore, roller ve DB parmak izleri |
| 68 | Önceki FIRMS kayıtları korundu. | PASS | Migration, şema drift, izole restore, roller ve DB parmak izleri |
| 69 | Önceki USGS kayıtları korundu. | PASS | Migration, şema drift, izole restore, roller ve DB parmak izleri |
| 70 | SourceRevision ve provenance korundu. | PASS | Migration, şema drift, izole restore, roller ve DB parmak izleri |
| 71 | Gerçek runtime spatial generation başarılı. | PASS | Geliştirme volume üzerinde gerçek grid ve 288 aktif ilişki |
| 72 | Performans ölçümleri gerçekleştirildi. | PASS | 11 sıralı API çağrısı, gerçek PostGIS EXPLAIN ve üretim zamanları |
| 73 | Unit ve integration testleri başarılı. | PASS | Yerel Full, 182 backend, 5 Vitest, 1 Playwright |
| 74 | Nihai kalite kapıları değerlendirildi. | PASS | Yerel Full, 182 backend, 5 Vitest, 1 Playwright |
| 75 | Güvenlik denetimi başarılı. | NOT_RUN | Actionlint, bağımlılık denetimi ve eşdeğer pinned gitleaks |
| 76 | Graphify güncellendi. | PASS | 170 dosya scope hash kontrolü, 1.389 düğüm ve 3.796 ilişki |
| 77 | Graphify kapsamı doğrulandı. | PASS | 170 dosya scope hash kontrolü, 1.389 düğüm ve 3.796 ilişki |
| 78 | Önceki QA dosyaları korundu. | PASS | Başlangıç SHA-256 ve Git ağaç karşılaştırması |
| 79 | Frontend görsel tasarımı değiştirilmedi. | PASS | Başlangıç SHA-256 ve Git ağaç karşılaştırması |
| 80 | AGENT_HANDOFF.md güncellendi. | PASS | Ajan handoff |
| 81 | Phase 3B başlangıç ön koşulları belgelendi. | PASS | Phase 3B teknik hazırlık ve tile şartları |
| 82 | Model eğitimine başlanmadı. | PASS | Mevcut kod kapsamı, DB boş tahmin/envanter ve kapalı schedule |
| 83 | Otomatik dış veri toplama kapalı. | PASS | Mevcut kod kapsamı, DB boş tahmin/envanter ve kapalı schedule |
| 84 | Phase 3B başlatılmadı. | PASS | Mevcut kod kapsamı, DB boş tahmin/envanter ve kapalı schedule |
| 85 | Güvenli review checkpoint oluşturuldu. | NOT_RUN | Güvenli review commit ve outgoing blob kapsamı |
| 86 | GitHub review branch push başarılı. | NOT_RUN | Private review dalı ve origin head |
| 87 | Review CI başarılı. | NOT_RUN | PR head ile eşleşen tamamlanmış Review CI |
| 88 | Pull request güvenli şekilde birleştirildi. | NOT_RUN | Merge commit ve parent doğrulaması |
| 89 | Main CI başarılı. | NOT_RUN | Merge SHA ile eşleşen tamamlanmış main CI |
| 90 | Yerel ve uzak main eşleşiyor. | NOT_RUN | Yerel, origin ve ls-remote main SHA karşılaştırması |
