# AFET360 — Çığ Araştırma Modülü Sınırlamalar Sicili (`AVALANCHE_LIMITATIONS_REGISTER`)

**Sürüm:** `av0.foundation.v1` · **Genel Kabul Durumu:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

| Kimlik | Kategori | Önem | Başlık | Bilimsel / Teknik Sınırlama | Planlanan Azaltım Fazı |
| --- | --- | --- | --- | --- | --- |
| `AV0-LIM-001` | `SNOWPACK_PHYSICS` | `CRITICAL` | Kar Paketi Stratigrafisi ve Zayıf Katman Gözlemi Yokluğu | Ulusal kar profili, zayıf katman (depth hoar, surface hoar, köşeli kristaller) veya mekanik kararlılık testi (ECT/PST) verisi yoktur. DROUGHT-6R aylık ERA5-Land SWE (`~9 km`) günlük kararlılık ölçümü olarak kullanılamaz. | AV-3 / AV-5 / AV-8 |
| `AV0-LIM-002` | `METEOROLOGICAL_OBSERVATIONS` | `CRITICAL` | Yüksek İrtifa İstasyon Seyrekliği ve MGM Erişim Kapısı | Yeniden kullanılan NOAA GHCN-Daily (59 istasyon) ve ISD (7 istasyon) ağırlıklı olarak vadi/havaalanı kotundadır (`SNOW` 0/59, SWE/yoğunluk yok). MGM yüksek irtifa ağı `BLOCKED_PERMISSION_REQUIRED` durumundadır. | AV-5 |
| `AV0-LIM-003` | `HISTORICAL_INVENTORY` | `CRITICAL` | Eksik ve Raporlama Yanlılıklı Tarihsel Envanter | AFAD TABB toplu aktarımı izin kapısındadır. Türkiye kayıtları tarihsel olarak bina/yerleşim (~%87 can kaybı) ve karayolu olaylarına yöneliktir; ıssız dağlık alan çığları büyük ölçüde kayıtsızdır. Kayıt bulunmaması negatif örnek değildir. | AV-2 |
| `AV0-LIM-004` | `TERRAIN_RESOLUTION` | `HIGH` | 30 m DSM Yumuşatması ve Kısmi Ulusal DEM Kapsamı | Yerel arşivde yalnızca Muğla (6 pafta) ve Rize (2 pafta) Copernicus GLO-30 paftası bulunur. 30 m DSM ağaç/bina yüksekliğini içerir ve dar kulvar/kornişleri yumuşatır. | AV-1 / AV-4 |
| `AV0-LIM-005` | `REMOTE_SENSING` | `HIGH` | Kış Bulutluluğu ve Dik Vadilerde SAR Geometrik Bozulması | MODIS ve Sentinel-2 fırtına dönemlerinde yoğun kış bulutluluğundan etkilenir. Sentinel-1 C-bant SAR dik Türk vadilerinde layover/shadow (gölgeleme) yaşar ve kuru karda sınırlı duyarlılığa sahiptir. | AV-3 / AV-6 |
| `AV0-LIM-006` | `THRESHOLDS_AND_STANDARDS` | `HIGH` | Yabancı Çığ Uyarı Eşiklerinin Türkiye İçin Doğrulanmamış Olması | EAWS (Avrupa Alpleri) tehlike matrisi ve dış ülke kar/rüzgâr eşikleri yalnız bilimsel referanstır; Türkiye'de doğrulanmış resmî eşik olarak kullanılamaz (`NOT_CALIBRATED`). | AV-5 / AV-8 |
| `AV0-LIM-007` | `INSTITUTIONAL_BOUNDARY` | `CRITICAL` | Resmî Çığ Uyarısı Yetki Ayrımı | Resmî kamu çığ uyarıları yalnız AFAD, MGM ve Valiliklerin yetkisindedir (`official_avalanche_warning=false`, `operational_avalanche_forecast=false`, `forecast_active=false`). | Kalıcı Platform Kuralı |


## AVALANCHE-1 Güncellemesi (26 Aralık 2026)

- **AV1-LIM-001 (Kısmi Ulusal 30 m DEM Kapsamı):** 700 MiB AV-1 bütçesi içinde Türkiye kara alanının `%17,79`'u (`138.735,43 km²` geçerli DEM, 19/118 pafta) işlenmiştir; kalan `%82,21` (`641.308,03 km²`, 99 pafta) dürüstçe `DATA_INSUFFICIENT_UNASSESSED` (74 il) bırakılmıştır.
- **AV1-LIM-002 (Harici `gdaldem` Kıyas):** Ortamda `gdaldem` CLI kurulu olmadığı için harici kıyas `NOT_RUN` raporlanmıştır; 8 sentetik analitik test `8/8 PASS` vermiştir.
- **AV1-LIM-003 (Arazi Adayı Sınırı):** `28°–55°` filtresi (`22.390,88 km²`) yalnız `TERRAIN_RESEARCH_CANDIDATE_ONLY` olup gerçek çığ başlangıç alanı (PRA), aktif çığ tehlikesi veya resmî uyarı değildir.
- **AV1-LIM-004 (WorldCover 2021):** Statik 2021 haritası canlı orman durumu değildir ve ağaç örtüsü tek başına çığ koruyucu orman işlevini kanıtlamaz.


## AVALANCHE-1R & AVALANCHE-2 Açık Bilimsel Sınırlamalar (26 Aralık 2026)

1. **Kısmi Ulusal DEM Kapsamı:** 118 paftanın 19'u (`%17,79` geçerli DEM) işlenmiştir; 99 pafta `DATA_INSUFFICIENT_UNASSESSED` durumundadır (1,8 GiB genişletilmiş DEM bu fazda başlatılmadı).
2. **Harici `gdaldem` CLI ve Yerel Docker:** Ortamda `gdaldem` CLI ve çalışan yerel Docker daemon bulunmadığından bu yerel kontroller `NOT_RUN` olarak korunur; PostGIS migration/recovery/security doğrulaması GitHub Actions Full CI'da çalışır.
3. **AFAD TABB ve MGM Erişim Engeli:** Kurumsal izin bulunmadığından (`BLOCKED_PERMISSION_REQUIRED`) ulusal tarihsel olay kapsamı yalnızca `CC-BY-3.0` tam metin literatürdeki `11` kanonik olayla (`4` il) sınırlıdır; tam ulusal frekans değildir.
4. **Başlangıç Zonu Geometrisi Yokluğu:** Mevcut `11` kanonik olayın `7`'si `SETTLEMENT_CENTROID`, `4`'ü `ADMIN_PROVINCE_ONLY` olduğundan tüm 3 eğitim hedefi için `eligible_positive_candidate_count = 0` ve `negative_label_count = 0` durumundadır (`MODEL_NOT_TRAINED`, `NOT_MODEL_READY`).


## AVALANCHE-3 Açık Bilimsel Sınırlamalar (27 Aralık 2026)

- `AV3-LIM-01`: Uydu pilotları 6 temsil edici dağlık AOI × 2 mevsim (`36` sahne) ile sınırlıdır; 2020–2025 tam zaman serisi veya ulusal wall-to-wall yüksek çözünürlüklü kar haritası değildir.
- `AV3-LIM-02`: Sentinel-1 ıslak kar işlemesi yerel SNAP/RTC/layover-gölge maskesi yokluğu nedeniyle `WET_SNOW_PROCESSING_NOT_READY` durumundadır.
- `AV3-LIM-03`: MGM yüksek irtifa kar istasyonları `BLOCKED_PERMISSION_REQUIRED`; yer doğrulama (ground-truth) ölçümü yoktur (`is_ground_truth_accuracy=false`).
- `AV3-LIM-04`: Kar tabakası stratigrafisi, zayıf katman ve günlük kar paketi stabilitesi `NOT_AVAILABLE` (`snowpack_stability_validated=false`, `weak_layer_observed=false`, `observed_snow_cover_is_avalanche_probability=false`).
- `AV3-LIM-05`: ERA5-Land `~9 km` aylık kar depolaması yalnızca makro-klimatolojik bağlamdır; 30 m DEM downscaling veya günlük çığ stabilitesi değildir.


## AVALANCHE-4 Açık Bilimsel Sınırlamalar (27 Aralık 2026)

- `AV4-LIM-01`: Tüm bulanık üyelik eşikleri ve senaryo ağırlıkları `RESEARCH_PARAMETER_SET_NOT_CALIBRATED` statüsündedir; Türkiye için kalibre edilmiş resmî eşik değildir.
- `AV4-LIM-02`: `RELEASE_AREA_EMPIRICAL_VALIDATION_NOT_AVAILABLE` — AV-2R envanterinde `0` doğrulanmış `RELEASE_POLYGON` bulunduğundan ROC-AUC, accuracy ve F1 üretilmemiştir.
- `AV4-LIM-03`: Ulusal DEM kapsamı `%17,79` (`19` pafta, `32` il), tam fiziksel girdi desteği (DEM + WorldCover 10m + ERA5-Land) `%15,05` (`25` il) ile sınırlıdır; Türkiye'nin `%84,95`'i (`662.635,86 km²`) `INSUFFICIENT_DATA_UNASSESSED` durumundadır (`N37E035` ve `N38E041` paftalarında yerel 10 m WorldCover eksiktir).
- `AV4-LIM-04`: `WEIGHTED_LINEAR_SUM` senaryolarında `>= 0,50` eşiği düz fakat karlı ve ormansız arazileri aday alanına dahil edebildiğinden yüksek duyarlılık (`>= 0,80`) veya `FUZZY_AND_MIN` / eğim kapısı duyarlılık analizinde ayrı raporlanmıştır.
- `AV4-LIM-05`: Winstral `Sx` 4 yönlü statik topografik korunaklılık senaryosudur (`is_current_wind_loading=false`); güncel rüzgârla kar taşınımı, dinamik tetikleyici, yayılım/runout simülasyonu veya resmî uyarı üretilmez.


## AVALANCHE-4R ve AVALANCHE-5 Bilimsel Sınırlamalar Güncellemesi (27 Aralık 2026)

- **AV-4R:** Türkiye'nin `%85,52`'si (`667.089,48 km²`) DEM/WorldCover eksikliği nedeniyle hâlâ `UNASSESSED` durumundadır; `108` pilot PRA poligonu pilot AOI pencere sınırında kesilmiştir (`TRUNCATED_AT_PILOT_AOI_BOUNDARY_RECONCILIATION_PENDING`); doğrulanmış tarihsel `RELEASE_POLYGON` sayısı `0`'dır (`ROC-AUC = NULL`).
- **AV-5:** `0,1°` (~9 km) ERA5-Land saatlik verisi 6 dağlık pilotun 3 kış epizodunu (`4.320` saat) kapsar ve Türkiye ulusal operasyonel verisi değildir (`75/81` il `NO_HOURLY_REANALYSIS_ACQUIRED_UNASSESSED`). Doğrudan yüksek irtifa (`>= 2.000 m`) meteoroloji istasyonu, `HN24/48/72` ölçümü, kar paketi stratigrafisi, zayıf tabaka gözlemi ve doğrulanmış rüzgâr yüklemesi bulunmamaktadır (`strict_as_of_eligible = false`, `actual_wind_loading_validated = false`, `negative_label_count = 0`).


## AVALANCHE-5R ve AVALANCHE-6 Sınırlamaları (27 Aralık 2026)

- **AV-6 Dinamik Çözücü (`DYNAMIC_SOLVER_NOT_RUN`):** AvaFrame `2.2.1` (`com1DFA`) PyPI bağımlılıklarında `numpy<2.0` çakışması, Windows `cython>=3.0.10` derleme gereksinimi, `> 30 MiB` bağımlılık hacmi ve GPL-3.0 lisans incelemesi nedeniyle çalıştırılmadı; sahte hız/derinlik/basınç üretilmedi.
- **AV-6 Ampirik Doğrulama (`NOT_VALIDATED_NO_OBSERVED_FOOTPRINTS`):** AV-2R'deki `11/11` tarihsel olayda gerçek yayılım poligonu (`OBSERVED_AVALANCHE_FOOTPRINT`) bulunmadığından IoU, başarı yüzdesi veya Türkiye α–β kalibrasyonu yapılmadı.
- **AV-6 Ulusal Kapsam Sınırı:** Yalnızca `%14,48` AV-4R tam fiziksel arazi desteği içindeki 6 pilot pencerede senaryo yönlendirmesi yapılmıştır; kalan `%85,52` ve 75 il `DATA_INSUFFICIENT_UNASSESSED` durumundadır.
- **AV-6 Sınır Sansürü:** `108/643` AOI sınırına temas eden PRA poligonu ve `1` kenara ulaşan güzergâh `BOUNDARY_CENSORED` olarak ayrılmıştır.
- **AV-5R / AV-6 Yerel İzole PostGIS:** Yerel Docker Desktop daemon kapalı olduğundan yerel izole import `NOT_RUN` olarak kaydedilmiştir (CI PostGIS upgrade/downgrade/recovery kapıları ayrı doğrulanır).


## AVALANCHE-6R ve AVALANCHE-7 Sınırlamaları (27 Aralık 2026)

- **AV-6R Tek Tohum ve Koridor Sınırı:** `hakkari_cilo` çoklu tohum testi (medyan kot `0,5574×`, sentroid `0,6721×`) tek bir en yüksek pikselin tüm PRA poligonunu temsil etmediğini kanıtlamıştır; 1 piksellik koridor fiziksel çığ genişliği değildir (`is_physical_avalanche_width=false`).
- **AV-7 Ürün Kapsamı (`EXPOSURE_RESEARCH_OVERLAY_ONLY`):** Can kaybı, yaralanma, yapısal hasar veya ekonomik zarar tahmini yapılmaz (`casualty_prediction_active=false`, `building_damage_prediction_active=false`, `economic_loss_prediction_active=false`, `official_evacuation_zone=false`).
- **AV-7 Kısmi Kapsam ve OSM Tamlığı:** Altyapı envanteri 6 pilotla (`1.340,07 km²`, `%0,1718`) sınırlıdır; `72/81` il `INSUFFICIENT_TERRAIN_SUPPORT` durumundadır. Kırsal dağlık alanlarda OSM haritalama eksikliği mevcuttur (`hakkari_cilo = 0` bina).
- **AV-7 Nüfus ve Tarihsel Kısıt:** WorldPop 2020 100 m tahmini yalnızca yerleşik nüfus bağlamıdır (anlık doluluk/turist sayısı değildir); AV-2R çakıştırmaları `RETROSPECTIVE_PRESENT_DAY_EXPOSURE_OVERLAY` niteliğindedir (`strict_as_of_eligible=false`).


## AVALANCHE-7R ve AVALANCHE-8 Sınırlamaları (27 Aralık 2026)

- **AV-7R Raster & OSM Sınırlamaları:** WorldPop 2020 constrained BSGM yapısız araziyi `-99999` NoData kodladığından tüm dağlık senaryolar `PARTIAL_RASTER_SUPPORT` (veya `NO_RASTER_SUPPORT=NULL`) statüsündedir; Hakkâri Cilo `0` bina kaydı `QUERY_SUCCESS_NO_MAPPED_ASSETS` olup yapı yokluğunu kanıtlamaz. `71/81` il `INSUFFICIENT_TERRAIN_SUPPORT` durumundadır.
- **AV-8 Doğrulama & Kalibrasyon Sınırlamaları:** AV-2R'deki `11` kanonik olayda `0` `OBSERVED_RELEASE_POLYGON`, `0` `OBSERVED_RUNOUT_FOOTPRINT` ve `0` doğrulanmış negatif etiket (`INSUFFICIENT_VERIFIED_NEGATIVE_LABELS`) bulunduğundan PRA (`NOT_VALIDATED_NO_OBSERVED_RELEASE_POLYGONS`), runout (`NOT_VALIDATED_NO_OBSERVED_FOOTPRINTS`) ve olasılıksal doğrulama (`PROBABILISTIC_VERIFICATION_NOT_AVAILABLE`) metrikleri gerçek veride `NULL` kalır; ERA5-Land `RETROSPECTIVE_RESEARCH_ONLY` (`strict_as_of_eligible=false`) ve tüm modeller `MODEL_NOT_TRAINED` / `NOT_MODEL_READY` / `NOT_CALIBRATED` statüsündedir.


## AVALANCHE-8R ve AVALANCHE-9 Nihai Bilimsel Sınırlamalar Özeti (27 Aralık 2026)

- **AV-8R / AV-9 Kalıcı Bilimsel Sınırlar:** Tüm backend geliştirme ve doğrulama altyapısı tamamlanmış olsa da gerçek veri sınırlılıkları (kalan `99/118` DEM paftası `%85,52 UNASSESSED`, `0` gözlenmiş başlangıç poligonu, `0` gözlenmiş yayılım poligonu, `0` doğrulanmış negatif etiket, `AFAD TABB` ve `MGM` yüksek irtifa erişim engeli, `0` kar stratigrafisi profili, `ERA5-Land RETROSPECTIVE_RESEARCH_ONLY`, `DYNAMIC_SOLVER_NOT_RUN`, `hakkari_cilo = QUERY_SUCCESS_NO_MAPPED_ASSETS`) nedeniyle tüm 14 değişmez bilimsel statü (`REVIEW_REQUIRED_WITH_LIMITATIONS`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `forecast_active=false`, `official_avalanche_warning=false` vb.) kalıcı olarak korunur ve Codex `AV-FE-01` arayüzünde değiştirilmeden gösterilir.
