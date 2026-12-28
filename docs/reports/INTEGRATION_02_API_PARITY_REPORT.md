# INTEGRATION-02 · API karşılaştırması

28 Aralık 2026 · Tek FastAPI, PostgreSQL 17 / PostGIS, `afet360_app`, izole DB ve `int_0002_permissions_and_audit`. Kaynak #66 `1f174e4`. Araştırma arşivi yüklenmedi. İçe aktarım günlüğünün CONNECTED_EMPTY olması bütün kaynakların boş olduğu anlamına gelmez.

Canlı OpenAPI 742 GET tanımlıyor. Yol değişkeni olmayan 642 istekte 628 HTTP 200, 8 HTTP 404, 6 HTTP 422, sıfır 5xx gözlendi. 404 yanıtları Deprem fay GeoJSON, altı analiz ve arazi konturuna aittir. Weather, Geospatial ve Terrain için ikişer sorguda zorunlu parametreler verilmedi. 100 değişken yolun tümü gerçek kimliklerle çalıştırılmadı.

| Kapsam | GET | Denetim |
|---|---:|---|
| Deprem | 82 | EQ-BE4 OpenAPI ile yol ve sorgu adları eşleşti. Yerel erişim açıkken özet 200. |
| Sel | 32 | Canlı ekran istekleri ve izin listesi testleri. |
| Heyelan | 45 | Ulusal sicil 81 il. Geniş görünümde alan sınırını aşan 422 düzeltildi. |
| Meteoroloji | 140 | JSON sözleşmesiyle yol ve sorgu adları eşleşti. |
| Kuraklık | 190 | JSON sözleşmesiyle yol ve sorgu adları eşleşti. |
| Çığ | 138 | 138 yol eşleşti. 66 yolda izin listesi daha dar. source_revision, include_synthetic ve include_superseded seçeneklerinden bazıları kapalı. Desteksiz ek sorgu adı yok. |
| Tsunami | 60 | Yol ve sorgu adları eşleşti. |
| Entegrasyon | 5 | Beş GET isteği 200. |
| Diğer | 50 | Platform yolları. |

Next.js `/api/integration` yalnız sabit `/api/v1/integration/` yollarını okur. `status`, `geography/registry`, `model-readiness`, `cross-hazard/contracts` ve `import-audit?limit=1` bağımsız doğrulanır. Günlük ve karantina satırları istemciye aktarılmaz. 503, DB_UNAVAILABLE olarak ayrılır. Geçersiz ya da erişilemeyen yanıt NOT_AVAILABLE kalır. Bağlantı kesilse de geçerli METADATA_ONLY yanıtı gösterilir. Sözleşme sayısı nedensellik veya tahmin kanıtı değildir.

İl merkezleri `landslide/geography/provinces` üzerinden geoBoundaries gbOpen TUR ADM1, CC BY-SA 2.0 kaynağından gelir. Sicil hash'i ve yanıt zamanı ayrı gösterilir. Yanıt zamanı gözlem geçerlilik tarihi değildir. İdari referanslar model çözünürlüğü, ölçüm veya ulusal risk kapsamı oluşturmaz.

## Kabul kapsamı

28 Aralık 2026 · USER_VISUAL_ACCEPTED · [PR #67 görsel sürümü](https://github.com/ErdemYy/AFET360/commit/468746b89e12e06c48a39b3094c77d0cf441e18a). Bu ölçümler ilk backend tabanına aittir. Bilimsel ve teknik durum REVIEW_REQUIRED_WITH_LIMITATIONS. [Ayrı doğrulama kayıtları](INTEGRATION_02_ACCEPTANCE_MATRIX.md)

## INTEGRATION-01R · Ayrı teknik kontrol

[Backend #66](https://github.com/ErdemYy/AFET360/pull/66) `689ed627308e4c00b08adb4fc1473e735ed15ef9` için [Full CI 52337786134](https://github.com/ErdemYy/AFET360/actions/runs/52337786134) 19/19 PASS. Birleşik dal `4a95769c0c9199e17a87aa5bee4184306eaeaf62` üzerinde `pytest tests/integration` 23/23 geçti. Migration `int_0002_permissions_and_audit` ayrı geçici PostGIS üzerinde uygulandı.

[01R aktarım raporundaki](INTEGRATION_01R_SCIENTIFIC_IMPORT_REPORT.md) 341.347 satır backend ekibinin izole ölçümüdür. Kalıcı bilimsel veri aktarımı veya model doğrulaması anlamına gelmez. Birleşik uygulamanın ayrıca yürütülen canlı sorgu, tarayıcı ve son HEAD CI sonuçları [PR #67 teknik kaydında](https://github.com/ErdemYy/AFET360/pull/67) tutulur. İlk görsel QA sayıları yukarıda korunmuştur.

### 28 Aralık 2026 · Dolu veritabanı ile regresyon

Birleşik dalda 01R yükleyicisi ayrı geçici PostGIS üzerinde yedi afet şemasında 341.347 satır ve 96 dolu tablo oluşturdu. Entegrasyon şemasındaki 20 satır bu sayıya dahil değil. Kalıcı aktarım yok. OpenAPI belgesi ilk sürümle bayt düzeyinde aynı. 642 statik GET çağrısında 635 HTTP 200, arazi konturunda 1 HTTP 404, gerekli parametresi verilmeyen 6 HTTP 422 ve sıfır 5xx görüldü.

Standart Full CI’dan ayrı olarak `AFET360_EQ_E2E_URL` ile 32 deprem Playwright testi çalıştırıldı. 28 geçti, 3 başarısız, 1 atlandı. Onaylı arazi kataloğu hazır olmadığı için 3B test atlandı. Başarısız kontroller şunlardır.

- `earthquake-integration.spec.ts:53` beklenen APPROXIMATE_SPARSE_KNN_MST çalışmasını bulamadı. Test sonraki üyelik ve soy ağacı kontrollerine ulaşamadı.
- `earthquake-integration.spec.ts:98` 252 eğri beklerken 0 buldu. API ayrıca 6 ürün ve 0 raster döndürdü.
- `earthquake-research.spec.ts:27` LIVE_PERSISTED filtresinde ESHM20 sayısal eğrilerini bulamadı.

Beş artçı dizisi için günlük gözlem serisi, STAI ve belirsizlik ayrıntılarının 15/15 sorgusu HTTP 404 döndü. Statik GET taraması parametreli bu yolları içermez. Eksik veriler doldurulmadı ve test beklentileri değiştirilmedi. Tam teknik uyumluluk doğrulanmadı.
