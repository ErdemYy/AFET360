# AFET360 — MODEL-02R-AV: Gerçek Çığ Topografik Duyarlılık ve Fiziksel Senaryo Araştırma Raporu

- **Tarih:** 30 Aralık 2026
- **Dal / PR:** `antigravity/model02-multihazard-kaggle-training` (PR #74 · mevcut `AFET360-Model-02` worktree'si)
- **Resmi Yerel Çalışma Run ID:** `av-p1-20261230T151535Z-c47a86ca`
- **Sınıflandırma:** **`PHYSICAL_RULE_BASED_RESEARCH_ARTIFACT`** *(denetimli makine öğrenmesi eğitimi değildir)*
- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · `NOT_CALIBRATED` · `forecast_active=false` · `official_warning=false` · `official_avalanche_warning=false` · `validated_runout_prediction=false` · `official_avalanche_hazard_zone=false` · `official_evacuation_zone=false` · `casualty_prediction_active=false`

---

## 1. Önceki Beş Afet Çalışmasının Korunması ve Tsunami Doğrusal Kapsam Düzeltmesi

Önceki beş afet çalışmasının veri paketleri, modelleri, fiziksel artifact'ları ve araştırma sonuçları değiştirilmeden korunmuştur:

1. **DR-P1 (Kuraklık):** Kaggle ulusal toplulaştırılmış SPI-3 AR/ARIMA araştırma modeli (`dr-p1-20261230T113914Z-a872cc2f`) — korundu.
2. **WF-P1 (Orman Yangını):** Kaggle Muğla pilot Random Forest araştırma modeli (`wf-p1-20261230T131038Z-33e26050`) — korundu.
3. **EQ-P1/P2 (Deprem):** Yerel istatistiksel katalog ve artçı modelleme çalışması (`eq-p1-p2-20261230T140924Z-7172faa3`) — korundu.
4. **LS-P1 (Heyelan):** Yerel Rize PU Random Forest çalışması (`ls-p1-20261230T143047Z-b8db2e14`) — korundu (`5` pozitif `5 km` mekânsal blok sınırlaması sicilde korunur).
5. **TS-P1/P2 (Tsunami):** Yerel fiziksel kaynak ve açık deniz 2B LSWE çalışması (`ts-p1-p2-20261230T144814Z-9ab282d7`) — korundu.
   - **Tsunami Doğrusal Kapsam Ayrımı (`scripts/afet360_training/tsunami_physical.py`):** 2B Doğrusal Sığ Su Denklemleri (LSWE) çözücüsünün fiziksel kapsamı dışında kalan 8. nonlineer kıyı ıslanma/kuruma (*wetting/drying*) benchmark'ı dürüstçe **`NOT_APPLICABLE_OUT_OF_LINEAR_SCOPE`** olarak ayrıldı (`numerical_benchmarks_not_applicable_linear`). `TS-P3` kıyı su basması (*inundation*) engeli ve tüm bilimsel doğrulama bayrakları (`validated_wave_propagation=false`, `validated_arrival_time_prediction=false`, `validated_inundation_prediction=false`) korunmaktadır.

---

## 2. Salt Okunur Arşiv, Lisans ve Bağımsız SHA-256 Denetimi

Mevcut yerel AV-4R..AV-8R araştırma arşivleri salt okunur olarak denetlendi (`0 B` yeni DEM, `0 B` yeni harici veri, `0 B` ham VIIRS, `0 B` bulut aktarımı):

| Arşiv Dosyası | Boyut (Byte) | Lisans / Kaynak | Bağımsız SHA-256 |
| --- | ---: | --- | --- |
| `av4r_pra_susceptibility_summary.json` | 10.575.893 | Copernicus DEM Licence + ESA WorldCover CC BY 4.0 + ERA5 CC BY 4.0 | `5dbc896b8795f212e9a393f8a85a799a218a1e7290490cf4ff048f7a8cd0201d` |
| `av5r_full_pra_weather_crosswalk.json` | 1.419.713 | ERA5 CC BY 4.0 + Copernicus DEM Licence | `bdb845a4d1748b21736fa2fa8f86194685f6b1a556b8f10e37eb2e5ccfd8a8cf` |
| `av5r_dynamic_triggers_summary.json` | 5.096.218 | ERA5 CC BY 4.0 + GHCN/ISD Public Domain | `3573b1fcd695288dcfc7651acf59132cb89f004e5b4dce2e29525065b0cbc1bb` |
| `av6r_v2_runout_modeling_summary.json` | 168.014 | Copernicus DEM Licence (AFET360 Geometrik Yayılım Araştırması) | `5a5139572ce80c7fb6090c0cdfce77a086c5c31e692790adb89bb4909baca89c` |
| `av7r_v2_exposure_research_summary.json` | 293.147 | OpenStreetMap ODbL 1.0 + geoBoundaries CC BY 4.0 | `3c68c4e642fdd5378aaf0e9420a7966410bb2e93b288e9fb507a125c76693bdf` |
| `av8r_v2_model_verification_summary.json` | 56.027 | AFET360 Bilimsel Doğrulama Çerçevesi | `ac9289d9f6dc6f9a3d35bfcde22b20f2e69f51f0cba41a35ba74d06d9874eabf` |

### PRA Aday Sayıları ve Pilot–Ulusal Kapsam Ayrımı

- **Doğrulanan PRA Aday Sayıları (`av4r` & `av6r_v2` tutarlı):**
  - Toplam bağlı bileşen (*connected components*): **`2.151`**
  - Minimum alan koşulunu sağlayan toplam PRA adayı: **`643`** (`0` kesilmiş/truncated, `0` dışbükey zarf, `0` geçersiz geometri)
  - Tam iç (*complete interior eligible*) PRA adayı: **`535`**
  - Pilot sınır sansürlü (*boundary-censored sensitivity-only*) PRA adayı: **`108`** (`touches_pilot_aoi_boundary_count = 108`, `touches_dem_tile_boundary_count = 0`)
  - 6 pilot toplam geodezik PRA alanı: **`233,3564 km²`** (planimetrik `233,3004 km²`, 3B yüzey `290,0559 km²`).
- **Pilot ve Ulusal Kapsam Ayrımı:**
  - AV-4R tam fiziksel girdi desteği Türkiye genelinin yalnızca **`%14,48`**'ini kapsar (`%85,52` değerlendirilmemiştir; `25` tam destekli il, `49` hiç değerlendirilmemiş il).
  - MODEL-01R-FINAL kapsamında **`114/118`** ulusal Copernicus GLO-30 DEM paftasının mevcut olması **ulusal çığ modeli yeterliliği anlamına gelmez**: gözlemlenmiş çığ başlangıç poligonları, kar paketi stratigrafisi/zayıf katman ölçümleri ve eğitilebilir tarihsel olay envanteri (`0/11` eğitilebilir olay) bulunmamaktadır.

---

## 3. AV-P1 — Fiziksel Kural Tabanlı Duyarlılık Araştırması (`Bühler et al., 2018` / `Veitinger et al., 2016`)

`scripts/afet360_training/avalanche_physical.py` modülü iki katmanda yürütülmüştür; sentetik benchmark ile gerçek 6 pilot alanı kesin olarak ayrı raporlanır:

### 3.1 Sentetik Topografik Sırt Benchmark'ı (Gerçek Pilotlardan Ayrı)

- **Grid:** `60 × 60` sentetik dağ sırtı (y-simetrik eğim, `< 28°` düz vadi, `30°–45°` optimal yamaç, `> 60°` dik kaya şeridi; kuzey yarısında yoğun orman vekili `0.75`, güney yarısında açık alpin örtü `0.10`).
- **Doğrulanan Fiziksel Kapılar:**
  - Düz (`< 28°`) ve aşırı dik (`> 60°`) eğim dışlama kapısı (`flat_and_cliff_gate_passed`): **`true`**
  - Yoğun orman örtüsü baskılama testi (`forest_suppression_passed`): **`true`**
  - Eşik monotonluğu (`0.45 → 0.65`, `threshold_monotonicity_passed`): **`true`**
  - Tüm sentetik kontroller (`all_checks_passed`): **`true`**

### 3.2 Gerçek 6 Pilot Alanı Piksel Düzeyi Eşik Duyarlılığı (AV-4R GeoTIFF COG)

Altı doğrulanmış pilot GeoTIFF (`*_static_susceptibility_score.tif`, `*_valid_input_mask.tif`, `*_pra_candidate_mask.tif`) üzerinde bağımsız piksel düzeyi eşik taraması (`0.45`, `0.50`, `0.55`, `0.60`) yapılmıştır:

| Pilot Bölgesi | Geçerli Piksel | AV-4R PRA Pikseli | PRA Oranı (%) | Jaccard (`≥ 0.45`) | Jaccard (`≥ 0.50`) | Jaccard (`≥ 0.55`) | Jaccard (`≥ 0.60`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `van_bahcesaray` | 155.520 | 129.593 | 83,329 | 0,924654 | **1,000000** | 0,883821 | 0,711466 |
| `bayburt_uzengili` | 155.520 | 132.065 | 84,918 | 0,922016 | **1,000000** | 0,831750 | 0,431409 |
| `rize_kackar` | 155.520 | 140.892 | 90,594 | 0,962338 | **1,000000** | 0,853654 | 0,633485 |
| `erzurum_palandoken` | 155.520 | 133.507 | 85,846 | 0,917883 | **1,000000** | 0,617293 | 0,194679 |
| `hakkari_cilo` | 73.440 | 66.163 | 90,091 | 0,956597 | **1,000000** | 0,895773 | 0,757417 |
| `toroslar_aladaglar` | 155.520 | 101.238 | 65,096 | 0,791906 | **1,000000** | 0,746913 | 0,715265 |

- **Temel Bulgu:** Tüm 6 pilotta `score >= 0.50` eşiğinde `Jaccard = 1.000000` elde edilmesi, AV-4R PRA aday eşiğinin tam olarak `0.50` olduğunu bağımsız olarak doğrulamaktadır.
- **Topografik Duyarlılık:** `erzurum_palandoken` eşik artışına en duyarlı pilottur (`0.50 → 0.60` geçişinde Jaccard `1.0 → 0.1947`), buna karşın daha dik alpin rölyefli `hakkari_cilo` (`0.7574`), `toroslar_aladaglar` (`0.7153`) ve `van_bahcesaray` (`0.7115`) yüksek eşikte bile geniş PRA tutarlılığı sergiler.
- **Bilimsel Sınır:** PRA alanları gözlemlenmiş çığ başlangıç poligonları veya resmî/doğrulanmış tehlike bölgeleri **değildir**.

---

## 4. AV-6R V2 Yayılım Duyarlılık Araştırması (4 Senaryo Karşılaştırması)

Mevcut AV-6R V2 hesaplamaları yeniden üretilmeden denetlenmiştir (`643` yönlendirilmiş D8 güzergâhı, `2.572` senaryo zarfı):

| Senaryo Kimliği | Alfa Açısı (°) | Kalibrasyon Durumu | Tam İç Birleşim (km²) | Tüm PRA Birleşim (km²) | Çakışma Temizlenen (km²) |
| --- | ---: | --- | ---: | ---: | ---: |
| `ANGLE_28_RESEARCH` | 28,0 | `UNCALIBRATED_RESEARCH_SCENARIO` | **7,9095** | 12,5294 | 0,0839 |
| `ANGLE_24_RESEARCH` | 24,0 | `UNCALIBRATED_RESEARCH_SCENARIO` | **17,6066** | 25,4764 | 2,1264 |
| `ANGLE_20_RESEARCH` | 20,0 | `UNCALIBRATED_RESEARCH_SCENARIO` | **28,5739** | 39,2412 | 10,1770 |
| `ANGLE_18_RESEARCH` | 18,0 | `UNCALIBRATED_RESEARCH_SCENARIO` | **34,1024** | 45,8189 | 17,1776 |

- **Monotonluk & Geometri Bütünlüğü:** Tam iç (`7,9095 < 17,6066 < 28,5739 < 34,1024 km²`) ve tüm birleşim alanları kesin olarak artandır (`monotonicity_violations = 0`, `disconnected_envelope_count = 0`, `track_boundary_censored_count = 0`, `hit_dem_tile_boundary_count = 0`, `beta_point_found_count = 632/643`).
- **Yabancı Alfa–Beta & Dinamik Çözücü Sınırı:** Yabancı (Alpler/Norveç) alfa–beta regresyonları Türkiye için kalibre edilmiş model olarak sunulmamıştır (`foreign_alpha_beta_calibrated_for_turkiye = false`). Dinamik çığ çözücüsü (`AvaFrame com1DFA`, GPL v3.0) çalıştırılmamıştır (`DYNAMIC_SOLVER_NOT_RUN`; hız/derinlik/basınç uydurulmamıştır).

---

## 5. Korunan Bilimsel Sınırlamalar ve AV-P2 / AV-P3 / AV-P4 Engelleri

- **`AV-P2` (Denetimli ML):** `BLOCKED_LABEL_INSUFFICIENT_0_OF_11_TRAINABLE` — gözlemlenmiş çığ poligonu bulunmayan alanlar negatif etiketlenmez (`negative_label_count = 0`); tarihsel olayların konum belirsizliği korunur.
- **`AV-P3` (Günlük Kar Paketi Stabilitesi):** `BLOCKED_NO_STRATIGRAPHY_OR_WEAK_LAYER_MEASUREMENTS` — kar paketi stratigrafisi ve zayıf katman ölçümü eksiktir; aylık ERA5 SWE günlük kar stabilitesi olarak kullanılmaz.
- **`AV-P4` (Dinamik Yayılım Çözücüsü):** `BLOCKED_DYNAMIC_SOLVER_NOT_RUN_AND_NO_RELEASE_DEPTH` — kopma derinliği (*release depth*) ve sürtünme kalibrasyon verisi bulunmamaktadır.

---

## 6. Resmi Yerel CPU Çalışması, Kaynak Kullanımı ve Artifact SHA-256 Manifesti

- **Ortam:** İzole yerel CPU (`max_cpu_threads = 2`, Peak OS RSS sınırı `<= 2.048 MiB`).
- **Gerçek Kaynak Ölçümü:** Duvar süresi **`0,719 s`**, gerçek OS Peak RSS **`96,777 MiB`** (`%4,7` sınır kullanımı).
- **Pickle-Free Kayıt & Yeniden Yükleme Paritesi:** `allow_pickle=false` NPZ yeniden yükleme en büyük mutlak sapması **`0.0`** (`<= 1e-6` PASS).

| Artifact Dosyası (`.local/model02_work/.../av-p1-20261230T151535Z-c47a86ca/`) | Boyut (Byte) | SHA-256 |
| --- | ---: | --- |
| `models/avalanche/.../av_p1_physical_sensitivity.npz` | 1.536 | `ca6da114c6e92556df284fd42a0be838c236dc899b1b416f0e937a5c4e55c727` |
| `models/avalanche/.../av_p1_study_results.json` | 12.511 | `f803188e988f9723088ff48e6e165fb7612b693a24118fc594abecf0481aa7f3` |
| `experiments/.../artifact_manifest.json` | 1.219 | `200a2c95bd2cf9d337ba2e681b51f43a9add042549883691388c4391927f60e4` |
| `experiments/.../MODEL_CARD.md` | 1.256 | `1c765914b237129e9d4702ba11137b49289f1b6d5841ee5974e2b0de6334f88b` |
| `experiments/.../resource_usage.json` | 151 | `6caf28ec387a18787fc1b723ca972134374ca9699860aad7de47976fc25f95bf` |

---

## 7. Korunan Sınırlar Kontrol Listesi

- Yeni DEM / harici büyük veri / ham VIIRS indirmesi: **`0 B`** · Bulut aktarımı: **`0 B`**.
- Önceki 5 afet çalışması (`DR-P1`, `WF-P1`, `EQ-P1/P2`, `LS-P1`, `TS-P1/P2`): **Korundu**.
- `apps/web/` frontend değişikliği: **`0`** · Alembic migration değişikliği: **`0`** · `main` merge: **Yapılmadı**.
- Değişmez güvenlik bayrakları: `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, `official_avalanche_warning=false`, `validated_runout_prediction=false`, `official_avalanche_hazard_zone=false`, `official_evacuation_zone=false`, `casualty_prediction_active=false`.
