# AFET360 — AVALANCHE-7R Bilimsel QA Denetim Raporu (`AVALANCHE_7R_SCIENTIFIC_QA_REPORT`)

**Tarih:** 27 Aralık 2026 · **Revizyon:** `av7r.v2` (`av7r.exposure_research.v2`) · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`  
**Temel Checkpoint:** PR #51 (`ac0384dd`) · **Yeni Dış Transfer:** `0 B` (`6` OSM JSON + `WorldPop 2020 100 m` SHA-256 doğrulamalı yeniden kullanım)

## 1. Yönetici Özeti

AV-7R bilimsel kalite denetimi kapsamında `exposure_engine.py` ve yeni `scripts/avalanche_av7r_pipeline.py` üzerinde maruziyet motorunun mekânsal, sayısal, kimlik ve veri bütünlüğü sertleştirmesi tamamlanmıştır. Tüm V1 artifact'ları korunmuş, V2 tam artifact'ları (`.local/research/avalanche/av7/v2/`) üretilmiş ve bit-birebir deterministik round-trip (`scientific_payload_sha256 = 54c6ce1be2275162ed8be65642adf64edd9db418fe4b568a684a5f7d4f72e6a5`) doğrulanmıştır.

## 2. Temel Bilimsel Düzeltmeler

1. **Ulusal Nüfus Birleşimi & Çift Sayım Koruması:** Ulusal nüfus tahmini artık yuvarlanmış pilot toplamlarından değil, doğrudan dissolve edilmiş ulusal senaryo birleşim geometrisi üzerinden native WorldPop 100 m hücreleriyle hesaplanır (`national_union_vs_pilot_sum_delta = 0.000000`).
2. **Dört Ayrı Raster Destek Statüsü:** `COMPLETE_RASTER_SUPPORT`, `PARTIAL_RASTER_SUPPORT`, `NO_RASTER_SUPPORT` (`estimated_resident_population = NULL`) ve `VALID_ZERO_POPULATION` ayrılmıştır. Eksik/NoData hücreler asla sıfır nüfus sayılmaz.
3. **28°–24° WorldPop Farkı Kök Nedeni:** Gerçek raster hücre incelemesiyle farkın `%96,83`'ünün (`+1.354,95 / +1.399,29`) `erzurum_palandoken` pilotundaki 4 native WorldPop constrained hücresinden (Palandöken kayak merkezi / Erzurum güney kent çeperi) kaynaklandığı kanıtlanmıştır; CRS, affine, NoData ve pencere hatası yoktur.
4. **OSM Coverage vs Envanter Tamlığı Ayrımı:** `QUERY_SUCCESS_INVENTORY_COMPLETENESS_UNKNOWN`, `QUERY_SUCCESS_NO_MAPPED_ASSETS`, `PARTIAL_SOURCE_COVERAGE`, `ACQUISITION_FAILED` ve `NOT_ACQUIRED` sınıfları uygulanmıştır. Hakkâri Cilo `0` bina kaydı `QUERY_SUCCESS_NO_MAPPED_ASSETS` olarak etiketlenmiştir.
5. **Deterministik 10-Eksenli Maruziyet Kimliği:** `deterministic_exposure_record_id` analiz grubu (`COMPLETE_INTERIOR_ONLY` vs `ALL_INCLUDING_BOUNDARY_SENSITIVITY`), mekânsal agregasyon düzeyi (`NATIONAL`/`PILOT`/`PROVINCE`) ve destek kimliğini içerir (`4.280 / 4.280` benzersiz kimlik, `0` çakışma, `0` çapraz revizyon geometri çatışması).
6. **Multipolygon İç Delik Onarımı & Yol Muhasebesi:** OSM multipolygon relation'larındaki `17` `inner` halka (`erzurum_palandoken`) artık dış poligondan çıkarılmaktadır (`0 -> 17`). Yol kesişimlerinde hem bireysel toplam uzunluk hem dissolve edilmiş benzersiz geometrik uzunluk birlikte raporlanır (`overlap_delta = 0,00 m`; `521` tek yönlü bölünmüş yol adayı ayrıca işaretlenmiştir).
7. **81 İl × 4 Senaryo × 2 Analiz Grubu:** Tüm 81 il gerçek sınır geometrileriyle 4 senaryo × 2 grup bazında değerlendirilmiştir (`10` kısmi pilot destekli il, `71` `INSUFFICIENT_TERRAIN_SUPPORT`).
8. **Tarihsel Olay Konumsal Belirsizlik Ayrımı:** AV-2R'deki 11 kanonik olay tek bir `intersects=false` sınıfına sıkıştırılmadan 5 sınıfa ayrılmıştır: `7 LOCATION_UNCERTAIN` (`SETTLEMENT_CENTROID`), `4 MISSING_LOCATION` (`ADMIN_PROVINCE_ONLY`), `0` kesin başlangıç noktası.

## 3. Değişmez Bilimsel Sınırlar

`REVIEW_REQUIRED_WITH_LIMITATIONS`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `forecast_active=false`, `official_avalanche_warning=false`, `operational_avalanche_forecast=false`, `official_avalanche_hazard_zone=false`, `validated_runout_prediction=false`, `official_evacuation_zone=false`, `casualty_prediction_active=false`, `building_damage_prediction_active=false`, `economic_loss_prediction_active=false`, `attribution_claim=false` tümüyle korunmuştur.
