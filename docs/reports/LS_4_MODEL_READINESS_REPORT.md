# AFET360 — LS-5 Öncesi Model Hazırlık Kapıları (Model Readiness) Raporu

**Tarih:** 2026-12-16  
**Genel Karar:** **`NOT_MODEL_READY`** (`MODEL_NOT_TRAINED`, `negative_label_count = 0`, `forecast_active = false`, `official_warning = false`)

> **Not:** Aşağıdaki eşikler bilimsel gerekçeyle önerilmiştir; kullanıcı açık onayı olmadan dondurulmamıştır.

| # | Boyut | Durum | Mevcut Kanıt | Açık Bilimsel Boşluk |
|---|---|---|---|---|
| 1 | `verified_inventory_availability` | **PARTIAL** | 1 açık CC BY 4.0 bölgesel envanter (`10.206` footprint, 8 epizot) | MTA/AFAD ulusal ve Kahramanmaraş envanterleri lisans engelli |
| 2 | `inventory_temporal_precision` | **PARTIAL** | 5/8 epizot (`%96,2` footprint) doğrulanmış gün; 3/8 `YEAR` | Bireysel heyelan oluşum saati yok |
| 3 | `event_group_sample_adequacy` | **BLOCKED** | Yalnız 8 epizot (`Dogankent_2020 = %58,37`) | Dış-olay genellemesi için yetersiz epizot N ve ağır dengesizlik |
| 4 | `terrain_coverage` | **PARTIAL** | Rize pilotu `1.211/10.206` (`%11,9`) footprint kapsar | `8.995` footprint pilot DEM dışında; ulusal 90 m çalıştırılmadı |
| 5 | `pixel_spatial_support` | **BLOCKED** | `1.209/1.211` (`%99,83`) footprint `< 4,0` etkili 30 m piksel | 30 m DSM küçük sığ heyelanları çözemez; yamaç birimi veya `<=5 m` DTM gerekir |
| 6 | `slope_unit_scientific_validation` | **BLOCKED** | `4.430` aday yarı-havza birimi; **`3.998` parçalı `MultiPolygon`** | `r.slopeunits` yok; morfolojik yumuşatma/doğrulama gerekli |
| 7 | `meteorological_temporal_completeness` | **PARTIAL** | 5/5 tarih-doğrulanmış epizot `%100` ERA5 (`0.25°`); 3 `YEAR` engelli | `as_of_eligible=False`; MGM yağış istasyonu `PURCHASE_REQUIRED` |
| 8 | `mapping_observation_coverage` | **BLOCKED** | Haritalama kapsam poligonu yok | Kayıt yokluğu stabilite/negatif etiket değildir |
| 9 | `canonical_event_assessment` | **BLOCKED** | `confirmed_independent_event_count = NULL` | COOLR ulaşılamaz, çapraz tekilleştirme yapılmadı |
| 10 | `positive_unlabeled_eligibility` | **PARTIAL** | `negative_label_count = 0`; yalnız pozitif gözlemler korundu | Doğrulanmış negatif olmadan klasik olasılık kalibrasyonu geçersiz |
| 11 | `independent_holdout_availability` | **BLOCKED** | Rize pilotunda yalnız Kaptanpaşa (`2015/2017`) + `2` Of kaydı var | Ulusal genelleme için bağımsız havza holdout'u yok |
| 12 | `source_licensing` | **PASS** | Aktif tüm kaynaklar açık/atıflı; kısıtlı kaynaklar fail-closed | Litoloji (MTA) ve istasyon yağışı (MGM) kapalı |
| 13 | `leakage_controls` | **PASS** | `< cutoff`, `event_period` ayrımı, sıfır-doldurma yasağı testli | Operasyonel `as_of` tahmin arşivi yok |

**Özet:** `2 PASS`, `5 PARTIAL`, `6 BLOCKED` → **`NOT_MODEL_READY`**.
