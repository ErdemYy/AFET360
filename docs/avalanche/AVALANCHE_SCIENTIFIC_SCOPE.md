# AFET360 — Çığ Araştırma Modülü Bilimsel Kapsamı (`AVALANCHE_SCIENTIFIC_SCOPE`)

**Sürüm:** `av0.foundation.v1` · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Temel Bilimsel Ayrım İlkeleri

AFET360 Çığ Araştırma Modülü, literatürde sıkça birbirine karıştırılan beş farklı bilimsel ve kurumsal ürünü kesin çizgilerle ayırır:

1. **Statik Çığ Duyarlılığı (`STATIC_AVALANCHE_SUSCEPTIBILITY`)**: Eğim (28°–55°), bakı, yükselti, eğrilik, pürüzlülük, orman örtüsü ve uzun dönemli kar iklimi zarfına dayalı zamandan bağımsız mekânsal yatkınlık.
2. **Dinamik Çığ Tehlikesi (`DYNAMIC_AVALANCHE_HAZARD`)**: Statik arazi yatkınlığının yeni kar yüklemesi, rüzgârla kar taşınımı, hızlı ısınma, yağmur-kar etkileşimi ve kar paketi durumu ile zamana bağlı araştırma değerlendirmesi.
3. **Aktif Çığ Olasılığı (`ACTIVE_AVALANCHE_PROBABILITY`)**: Belirli bir mekân-zaman penceresinde çığ kopma olasılığı. Doğrulanmış envanter, yüksek irtifa kar paketi gözlemi ve örneklem dışı kalibrasyon olmadan **üretilmez** (`NOT_CALIBRATED`, `MODEL_NOT_TRAINED`).
4. **Gerçek Olay Tespiti (`OBSERVED_EVENT_DETECTION`)**: Saha/AFAD/hakemli kayıtlar veya Sentinel-1 SAR / Sentinel-2 optik enkaz tespitiyle gözlenen gerçek çığ olayları.
5. **Resmî Çığ Uyarısı (`OFFICIAL_AVALANCHE_WARNING`)**: Yalnızca yetkili Türk kamu kurumlarının (AFAD, MGM, Valilikler) yasal yetkisi altındadır. AFET360'ta daima `official_avalanche_warning=false` ve `operational_avalanche_forecast=false` korunur.

## 2. Birbirinden Ayrı Modellenen 17 Bilimsel Kavram

| # | Kavram Kimliği (`concept_id`) | Türkçe Adı | Grup | Doğrudan Kanıtlayamayacağı Durumlar | Birincil Faz |
| --- | --- | --- | --- | --- | --- |
| 1 | `avalanche_release_area` | Çığ başlangıç alanı (PRA) | Arazi ve Başlangıç | Aktif kopma, kar paketi kararsızlığı, yayılım mesafesi | AV-4 |
| 2 | `snow_cover` | Kar örtüsü | Kar Paketi Durumu | Kar derinliği, SWE, kar paketi kararlılığı | AV-3 |
| 3 | `snow_water_equivalent` | Kar su eşdeğeri (SWE) | Kar Paketi Durumu | Yoğunluk olmadan derinlik; aylık SWE ile günlük kararlılık | AV-3 |
| 4 | `snow_depth` | Kar derinliği (HS / SNWD) | Kar Paketi Durumu | Yeni kar birikimi (HN), SWE, iç stratigrafi | AV-3 |
| 5 | `new_snow_accumulation` | Yeni kar birikimi (HN24/48/72) | Meteorolojik Zorlama | Eğim ve zayıf katman olmadan kesin kopma | AV-5 |
| 6 | `wind_transported_snow` | Rüzgârla taşınan kar | Meteorolojik Zorlama | Doğrulanmış rüzgâr tabakası (wind slab) kalınlığı | AV-5 |
| 7 | `snowpack_stability` | Kar tabakası kararlılığı | Kar Paketi Durumu | Aylık SWE veya kaba reanalizden türetilemez | AV-5 / AV-8 |
| 8 | `temperature_freeze_thaw_cycle` | Sıcaklık ve donma–erime döngüsü | Meteorolojik Zorlama | Sıvı su içeriği olmadan ıslak çığ; günlük Tmax/Tmin ile saatlik döngü sayısı | AV-5 |
| 9 | `rain_on_snow_interaction` | Yağmur-kar etkileşimi (RoS) | Meteorolojik Zorlama | Faz kanıtı olmadan sıvı yağış varsayımı | AV-5 |
| 10 | `terrain_slope` | Arazi eğimi | Arazi ve Başlangıç | Kar örtüsü olmadan çığ; 30 m altı mikro-dışbükeylik | AV-1 / AV-4 |
| 11 | `terrain_aspect` | Bakı | Arazi ve Başlangıç | Rüzgâr yönü olmadan rüzgâr altı birikim | AV-1 / AV-4 |
| 12 | `terrain_elevation` | Yükseklik | Arazi ve Başlangıç | Aynı yükseltide homojen kar derinliği | AV-1 / AV-4 |
| 13 | `avalanche_dynamics_runout` | Çığ hareketi ve yayılım alanı | Dinamik ve Olaylar | Yerel kalibrasyon olmadan mühendislik tasarım basıncı | AV-6 |
| 14 | `historical_avalanche_events` | Tarihsel çığ olayları | Dinamik ve Olaylar | Kayıt yokluğu = sıfır tehlike veya negatif etiket | AV-2 |
| 15 | `human_infrastructure_exposure` | İnsan ve altyapı maruziyeti | Maruziyet ve Tehlike | Yapısal hasar görebilirlik veya anlık trafik/doluluk | AV-7 |
| 16 | `avalanche_susceptibility` | Çığ duyarlılığı | Maruziyet ve Tehlike | Günlük aktif çığ tehlikesi veya olay tespiti | AV-4 |
| 17 | `dynamic_avalanche_hazard` | Dinamik çığ tehlikesi | Maruziyet ve Tehlike | Resmî çığ uyarısı veya kamu güvenliği onayı | AV-5 / AV-8 |

## 3. Türkiye Coğrafi Yaklaşımı

- **81 İl Ulusal Altyapısı Korunur:** MET-1'de doğrulanan `geoBoundaries ADM1 TUR` (`780.043,46 km²`) salt okunur yeniden kullanılır.
- **Eşit Tehlike Varsayımı Reddedilir:** 81 ilin tamamında eşit çığ tehlikesi yoktur (`uniform_national_hazard_assumed=false`).
- **Öncelikli Dağlık Araştırma Alanları:**
  1. **Doğu Anadolu Dağlık Kuşağı** (Bitlis, Hakkâri, Van, Muş, Bingöl, Erzurum, Tunceli, Ağrı, Kars, Erzincan, Şırnak) — Türkiye tarihsel çığ ölümlerinin ve yerleşim/karayolu etkilerinin ana odağı.
  2. **Doğu Karadeniz ve Kaçkar Dağları** (Trabzon, Rize, Artvin, Bayburt, Gümüşhane, Giresun) — denizel yoğun orografik kar, dik yamaçlar, orman örtüsü ve ıslak çığ etkileşimi.
  3. **Toros Dağları Kuşağı** (Antalya, Isparta, Konya, Mersin, Adana, Niğde, Kayseri, Kahramanmaraş, Adıyaman) — yüksek karstik sırtlar, Akdeniz fırtına karı ve kış turizmi/geçit maruziyeti.
  4. **Diğer Dağlık Kütleler** (Uludağ, Erciyes, Ilgaz, Küre, Munzur vb.).
- **Düşük Risk vs Veri Yokluğu Ayrımı:** `LOW_PHYSICAL_SUSCEPTIBILITY_CLIMATE_TERRAIN` ile `DATA_INSUFFICIENT_UNASSESSED` kesin olarak ayrı tutulur.

## 4. Kanonik Tarihsel Olay Sözleşmesi ve Etiket Güvenliği

`CanonicalAvalancheEventContract` zorunlu 10 çekirdek alanı içerir: `event_id`, `source_record_id`, `source_revision`, `event_time_precision`, `geometry_type`, `location_uncertainty`, `avalanche_type`, `trigger_type`, `documented_impacts`, `evidence_status`.
- Eksik tarih ve koordinat **asla uydurulmaz**.
- Doğrulanmamış (`UNVERIFIED_REPORT`, `DISPUTED`, `METADATA_ONLY_UNACQUIRED`) veya sentetik kayıtlar **asla eğitim etiketi (`training_label_eligible=true`) olamaz**.
- Bir ilde veya hücrede çığ kaydı bulunmaması **asla negatif örnek değildir** (`absence_of_record_is_negative_sample=false`).
