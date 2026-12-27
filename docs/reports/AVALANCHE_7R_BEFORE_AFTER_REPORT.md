# AFET360 — AVALANCHE-7R V1 → V2 Önce/Sonra Karşılaştırma Raporu

**Tarih:** 27 Aralık 2026 · **V1 Payload SHA-256:** `c067b87ee4ca2d51e3932756de0ae597e2d7847cc0a6191f64f67e4c4023abf8`  
**V2 Payload SHA-256:** `54c6ce1be2275162ed8be65642adf64edd9db418fe4b568a684a5f7d4f72e6a5`

| Boyut | AV-7 V1 (`av7.v1`) | AV-7R V2 (`av7r.v2`) | Bilimsel Etki |
| --- | --- | --- | --- |
| **Ulusal Nüfus Hesabı** | Yuvarlanmış pilot nüfuslarının toplamı | Dissolve edilmiş ulusal birleşim geometrisi üzerinde doğrudan native WorldPop hücre hesabı | Örtüşen pilotlarda çift sayım ve erken yuvarlama riski tamamen ortadan kaldırıldı (`delta = 0,000000`) |
| **WorldPop Destek Statüsü** | Tek statü + `0.0` | 4 statü (`COMPLETE`, `PARTIAL`, `NO_RASTER_SUPPORT=NULL`, `VALID_ZERO_POPULATION`) | Eksik/NoData hücreler (`hakkari_cilo`, `Artvin`, `Trabzon`) artık `0.0` değil `NULL` |
| **28°–24° Anomali Açıklaması** | Açıklamasız sayı (`18,52 -> 1.417,80`) | Hücre bazlı kanıtlı kök neden (`%96,83` Palandöken 4 BSGM hücresi) | Hata olmadığı kanıtlandı ve veri sınırlamasıyla korundu |
| **OSM Envanter Tamlığı** | Sadece bbox kapsamı | 5 tamlık statüsü + sorgu bbox vs dönen geometri zarfı vs senaryo alanı | Hakkâri `0` bina = `QUERY_SUCCESS_NO_MAPPED_ASSETS`; Erzurum bbox taşması (`173,23` vs `20.913,48 km²`) ayrıldı |
| **Maruziyet Kimliği** | 3-eksenli (`run|scen|asset`) | 10-eksenli (`asset|domain|src_rev|geom_rev|scen|group|level|support|run|method`) | `4.280 / 4.280` benzersiz kimlik, `0` grup/düzey çakışması |
| **Multipolygon İç Halkalar** | `0` inner halka işlendi | `17` inner halka (`erzurum_palandoken`) dış poligondan çıkarıldı | Avlulu bina/yerleşim geometrileri doğru alanla hesaplandı |
| **Yol Kesişim Uzunluğu** | Yalnızca bireysel toplam | Bireysel toplam + dissolve benzersiz uzunluk + `oneway` çift şerit takibi | `overlap_delta = 0,00 m`, `521` `oneway` yol adayı kayıtlı |
| **81 İl Matrisi** | Yalnızca `24° all` (1 senaryo) | `81 il × 4 senaryo × 2 analiz grubu` (gerçek kesişim + il nüfusu) | Eksiksiz il düzeyi izlenebilirlik (`10` kısmi destekli, `71` unassessed) |
| **Saklanan Kayıt Artifact'ı** | Yalnızca `all` (4 grup) | `complete_interior_only` + `all` (8 tam grup) | V1 korundu, V2 tam artifact (`560d5e98...`) üretildi |
| **Tarihsel Olay Eşleşmesi** | Tek `intersects=false` | 5 konumsal belirsizlik statüsü (`7 LOCATION_UNCERTAIN`, `4 MISSING_LOCATION`) | Yaklaşık yerleşim merkezleri kesin başlangıç noktası sayılmadı |
