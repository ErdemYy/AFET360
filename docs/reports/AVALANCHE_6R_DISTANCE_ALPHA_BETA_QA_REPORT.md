# AFET360 — AVALANCHE-6R Mesafe ve α–β Yöntem QA Raporu

**Tarih:** 27 Aralık 2026 · **Yöntem:** `av6r.runout_modeling.v2`

## 1. Dört Ayrı Mesafe Metriği

AV-6 (`v1`) kodunda güzergâh boyunca biriken `cum_dist_m` ulaşım açısı ve β açısı hesabında doğrudan kullanılıyordu; buna karşılık koridor genişletmesinde yatay kuş uçuşu mesafe kullanıldığı için iç tutarsızlık oluşuyordu. AV-6R'de her profil adımında dört ayrı mesafe tutulmaktadır:

| Alan | Tanım | Kullanım |
| --- | --- | --- |
| `local_step_distance_m` | Ardışık iki DEM pikseli arasındaki metrik adım uzunluğu | Yerel eğim (`atan(dz / step)`) ve biriktirme segment uzunluğu |
| `along_track_distance_m` | Güzergâh ekseni boyunca kümülatif uzunluk | Boyuna profil β açısı (`beta_angle_along_track_deg`) ve kıvrımlılık |
| `horizontal_start_to_endpoint_distance_m` | Başlangıç pikseli ile mevcut piksel arası yatay kuş uçuşu mesafe | Fahrböschung ulaşım açısı (`travel_angle_horizontal_deg`) ve koridor eşiği |
| `vertical_drop_m` | Başlangıç kotu ile mevcut kot farkı ($H = z_0 - z$) | Ulaşım açısı ve β açısı payı |

## 2. Gerçek 643 Güzergâh Kıvrımlılık ve β-Noktası Sonuçları

- **Medyan Kıvrımlılık Oranı (`along_track / horizontal_chord`):** **`1,1629`**
- **Maksimum Kıvrımlılık Oranı:** **`2,0174`** (kıvrımlı vadilerde güzergâh uzunluğu yatay kuş uçuşunun iki katını aşmaktadır)
- **Tespit Edilen β-Noktası (`local_slope <= 10°`):** **`632 / 643`** (AV-6 V1'de `616`; yatay mesafe tutarlılığı sayesinde 16 ek kıvrımlı güzergâh `18°` sınırına ulaşmadan `<= 10°` eğime erişmiştir)
- **Analitik Kıvrımlı Vadi Testi:** `tests/avalanche/test_av6r_scientific_qa.py::test_av6r_curved_path_distance_separation_and_alpha_beta_analytical` (L-şekilli sentetik vadide `along_track > horizontal_chord`, `sinuosity > 1,15`, `travel_angle_horizontal > travel_angle_along_track`, `beta_angle_horizontal > beta_angle_along_track` **PASS**).

## 3. Norveç α–β Regresyonu Kaynak ve Sürüm Doğrulaması

- **Lied & Bakkehøi (1980, *J. Glaciol.*, 26(94), 165–177; DOI: `10.3189/S0022143000010704`):** 111 Norveç çığ güzergâhı üzerinde α–β yöntemini tanımlamıştır (`α = 0,97β - 1,4°` ve çok parametreli eğrilik modelleri).
- **Bakkehøi, Domaas & Lied (1983, *Ann. Glaciol.*, 4, 24–29; DOI: `10.3189/S0260305500005188`):** **206 Norveç çığ güzergâhı** ile kanonik tek parametreli regresyonu **`α = 0,96β - 1,4°`** (`R = 0,92`, `SD = 2,3°`) olarak güncellemiştir.
- **Türkiye Statüsü:** Türkiye'de doğrulanmış çığ yayılım poligonu bulunmadığından (`0` gözlemlenmiş footprint) bu regresyon kesinlikle **`FOREIGN_REFERENCE_NOT_CALIBRATED_FOR_TURKIYE`** olarak korunur; hem boyuna (`norway_reference_alpha_deg`) hem yatay (`norway_reference_alpha_horizontal_deg`) referans değerleri ayrı raporlanır.
