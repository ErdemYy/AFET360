# AFET360 — Tsunami Bilimsel Kapsam ve Kavram Taksonomisi (`TSUNAMI_SCIENTIFIC_SCOPE.md`)

**Faz:** `TSUNAMI-0` · **Sözleşme Sürümü:** `ts0.contracts.v1`

## 1. Türkiye Ulusal Coğrafi Kapsamı

Tsunami araştırma mimarisi yalnızca İstanbul veya Marmara Denizi ile sınırlı değildir. Türkiye'nin 81 il kayıt sistemi korunarak bütün kıyı sistemleri ve sınır ötesi kaynak havzaları kapsanır:

1. **Marmara Denizi** (`TR-10, TR-16, TR-17, TR-34, TR-41, TR-59, TR-77`) — Kuzey Anadolu Fayı denizaltı kolları ve denizaltı heyelanları (Çınarcık, Orta ve Tekirdağ çukurları).
2. **İstanbul Boğazı** (`TR-34`) — Marmara ve Karadeniz kaynaklı dalga girişi, kanal etkisi ve dar kesit rezonansı.
3. **Çanakkale Boğazı** (`TR-17`) — Ege ve Marmara arası dalga geçişi, Saros/Ganos kaynakları.
4. **Ege Denizi** (`TR-09, TR-10, TR-17, TR-22, TR-35, TR-48`) — Aktif normal/doğrultu atımlı denizaltı fayları (2020 Samos-İzmir, 2017 Bodrum-Kos, 1956 Amorgos), Helenik Volkanik Yay (Santorini/Kolumbo) ve meteotsunamiler.
5. **Doğu Akdeniz** (`TR-01, TR-07, TR-31, TR-33, TR-48`) — Helenik Dalma-Batma Yayı (MS 365 Girit, MS 1303 Rodos), Kıbrıs Yayı ve denizaltı heyelanları.
6. **Karadeniz** (`TR-08, TR-28, TR-34, TR-37, TR-39, TR-41, TR-52, TR-53, TR-54, TR-55, TR-57, TR-61, TR-67, TR-74, TR-81`) — Kuzey Anadolu/Kafkas/Kırım kenar bindirmeleri, dik kıta yamacı denizaltı heyelanları ve meteotsunamiler.
7. **Sınır Ötesi Tsunami Kaynak Bölgeleri** — Helenik Yay, Helenik Volkanik Yay, Kıbrıs Yayı, Levant Kenarı ve Karadeniz kuzey/doğu kaynakları.

- **28 kıyı ili** doğrudan deniz kıyısı araştırma kapsamındadır (`COASTAL_MARINE_RESEARCH_SCOPE`).
- **53 iç kesim iline** otomatik olarak "sıfır risk" veya "güvenli" statüsü **verilmez**; bu iller `NO_DIRECT_MARINE_COASTLINE_UNASSESSED_FOR_MARINE_EXPOSURE` statüsüyle deniz kaynaklı doğrudan maruziyet dışındaki değerlendirilmemiş alan olarak ayrılır.
- **Dört ayrı kapsama katmanı** kesin biçimde ayrılır: (a) Ulusal mimari kapsam, (b) Gerçek veri kapsaması, (c) Yüksek çözünürlüklü pilot kapsama, (d) Bilimsel model kapsaması.

## 2. Sekiz Ürün Sınıfının Kesin Ayrımı

Hiçbir ürün sınıfı bir diğerinin yerine kullanılamaz (`active_in_ts0=false`, `official_warning_allowed=false`):

1. `HISTORICAL_EVENT_AND_OBSERVATION` — Tarihsel olay ve gözlem.
2. `STATIC_COASTAL_SUSCEPTIBILITY` — Statik kıyı duyarlılığı.
3. `PHYSICS_BASED_RESEARCH_SCENARIO` — Fizik tabanlı araştırma senaryosu.
4. `REALTIME_EVENT_DETECTION` — Gerçek zamanlı olay tespiti.
5. `OBSERVATIONAL_WAVE_CONFIRMATION` — Gözlemsel dalga doğrulaması.
6. `CALIBRATED_PROBABILISTIC_FORECAST` — Kalibre edilmiş olasılık tahmini.
7. `OFFICIAL_AUTHORITY_WARNING` — Yetkili kurum tarafından yayımlanan resmî uyarı (KOERI-RETMC / AFAD / NEAMTWS).
8. `EXPOSURE_RESEARCH` — Maruziyet araştırması.

## 3. Bilimsel Kavram Taksonomisi (26 Kanonik Kavram)

Kod karşılığı: `apps/api/afet360_api/tsunami/taxonomy.py` (`TSUNAMI_TAXONOMY_REGISTRY`).

| # | Kavram ID | İngilizce | Türkçe | Temel Bilimsel Sınır |
| --- | --- | --- | --- | --- |
| 1 | `tsunami_source` | Tsunami source | Tsunami kaynağı | Kaynak varlığı olay zamanı veya gerçekleşme kanıtı değildir. |
| 2 | `historical_tsunami_event` | Historical tsunami event | Tarihsel tsunami olayı | Katalog eksikliği güvenlik kanıtı değildir. |
| 3 | `submarine_earthquake` | Submarine earthquake | Denizaltı depremi | Büyüklük tek başına tsunami kanıtı değildir. |
| 4 | `tsunamigenic_earthquake` | Tsunamigenic earthquake | Tsunamijenik deprem | Tüm kıyılarda tekdüze dalga yüksekliği anlamına gelmez. |
| 5 | `submarine_landslide` | Submarine landslide | Denizaltı heyelanı | Yalnız deprem Okada denklemleriyle temsil edilemez. |
| 6 | `volcanic_tsunami` | Volcanic tsunami | Volkanik tsunami | Volkanik hareketlilik kesin patlama zamanı vermez. |
| 7 | `meteotsunami` | Meteotsunami | Meteotsunami | Sismik tsunami ve fırtına kabarmasından kesin ayrılır. |
| 8 | `initial_sea_surface_displacement` | Initial sea surface displacement | Başlangıç su yüzeyi yer değiştirmesi | Kıyı tırmanma yüksekliğine eşit değildir. |
| 9 | `bathymetry` | Bathymetry | Batimetri | Kaba global grid liman/boğaz dinamiğini çözmez. |
| 10 | `coastal_topography` | Coastal topography | Kıyı topografyası | 30 m DSM çıplak arazi LiDAR DTM değildir. |
| 11 | `wave_propagation` | Wave propagation | Dalga yayılımı | Derin su lineer yayılımı kıyı su basmasını çözmez. |
| 12 | `wave_arrival_time` | Wave arrival time | Dalga ulaşma zamanı | Basitleştirilmiş seyahat süresi resmî erken uyarı değildir. |
| 13 | `wave_amplitude` | Wave amplitude | Dalga genliği | Dalga yüksekliği, run-up ve su basma derinliğinden farklıdır. |
| 14 | `wave_period` | Wave period | Dalga periyodu | Rüzgâr dalgası periyotlarıyla karıştırılmaz. |
| 15 | `maximum_water_elevation` | Maximum water elevation | Maksimum su seviyesi yüksekliği | Yerel zemin üstü su basma derinliğine eşit değildir. |
| 16 | `runup_height` | Run-up height | Tırmanma yüksekliği | Açık deniz dalga genliğine eşit değildir. |
| 17 | `inundation_depth` | Inundation depth | Su basma derinliği | Tek başına yapısal göçme hükmü vermez. |
| 18 | `inundation_extent` | Inundation extent | Su basma yayılım alanı | Statik küvet (bathtub) konturu hidrodinamik yayılım değildir. |
| 19 | `flow_velocity` | Flow velocity | Akış hızı | Statik yükseklikten türetilemez; nonlineer çözücü gerekir. |
| 20 | `coastal_exposure` | Coastal exposure | Kıyı maruziyeti | Can kaybı, yapısal hasar veya ekonomik kayıp tahmini değildir. |
| 21 | `coastal_vulnerability` | Coastal vulnerability | Kıyı kırılganlığı | OSM bina poligonundan mühendislik kırılganlığı varsayılmaz. |
| 22 | `tsunami_hazard` | Tsunami hazard | Tsunami tehlikesi | Risk veya resmî imar/tehlike bölgesi değildir. |
| 23 | `tsunami_risk` | Tsunami risk | Tsunami riski | TSUNAMI-0'da hesaplanmaz; kırılganlık ve doğrulama gerekir. |
| 24 | `tide_gauge_observation` | Tide gauge observation | Mareograf gözlemi | Ham seri gelgit ve fırtına kabarması içerir; QC/de-tiding şarttır. |
| 25 | `scenario_based_simulation` | Scenario-based simulation | Senaryo tabanlı simülasyon | Koşullu araştırmadır; en kötü senaryo veya resmî uyarı değildir. |
| 26 | `official_tsunami_bulletin` | Official tsunami bulletin | Resmî tsunami bülteni | Yalnız yetkili kurumlarca yayımlanır; AFET360 üretmez. |

## 4. Çapraz Afet Salt Okunur Handoff Sözleşmeleri

Diğer afet modüllerinde çalışma zamanı değişikliği **sıfırdır**:
- **Earthquake → Tsunami (salt okunur):** Deprem kataloğu, kaynak mekanizması ve olay zamanı; deprem büyüklüğü tek başına tsunami kanıtı değildir.
- **Landslide → Tsunami (salt okunur):** Denizaltı heyelanı araştırma arayüzü ve ulusal açık multibeam/jeoteknik veri eksikliğinin açık beyanı.
- **Flood → Tsunami (salt okunur):** Kıyı taşkını, DEM dikey datum ve geometrik maruziyet sözleşmeleri; statik taşkın ≠ geçici hidrodinamik tsunami.
- **Meteorology → Tsunami (salt okunur):** Atmosferik basınç/rüzgâr zorlaması ve meteotsunami araştırması; fırtına kabarması sismik tsunami sınıfına asla dahil edilmez.
