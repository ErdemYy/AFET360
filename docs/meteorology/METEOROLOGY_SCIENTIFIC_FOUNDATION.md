# AFET360 — Meteorolojik Afetler Bilimsel Temeli (MET-0)

**Sürüm:** `met0.scientific-foundation.v1`  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (`MODEL_NOT_TRAINED`, `NOT_MODEL_READY`)  
**Yol Haritası Hizalaması:** Phase 8 — Landslide & Weather Intelligence (`MET-0 .. MET-FE`)

---

## 1. Bilimsel Amaç ve Platform Bütünlüğü

AFET360 Meteorolojik Afetler Modülü yeni ve bağımsız bir uygulama değildir. Mevcut AFET360 FastAPI modüler monolit mimarisi, ortak `afet360_api.science.common` sözleşmeleri (`Contract`, `DataOrigin`, `EvidenceClassification`, `UtcTime`, `TimeWindow`), Phase 2B Open-Meteo Muğla pilotu (`/api/v1/weather/*`), Wildfire Phase 4A meteorolojik arşiv edinimi (Open-Meteo ERA5, CDS ERA5-Land, NOAA GFS byte-range), Flood hidrolojik araştırmaları (PR #10–#12) ve Landslide LS-4 tetikleyici yağış araştırmaları (PR #14–#18) ile uyumlu ortak bir **Türkiye Ulusal Meteorolojik Afetler Araştırma Temeli** kurar.

Mevcut `/api/v1/weather/*` pilot uç noktaları korunmuş, ulusal meteoroloji araştırma alanı `/api/v1/meteorology/*` namespace'i altında ayrıştırılmıştır.

---

## 2. Türkiye Geneli Coğrafi Kapsam ve Grid Karşılaştırması

Nihai modül kapsamı **Türkiye'nin 81 ilidir** (`country_iso3=TUR`, `province_count=81`); Muğla Wildfire pilotuna yapısal bağımlılık yoktur (`mugla_pilot_dependency=false`).

Türkiye'nin yedi ana iklim bölgesi (Karadeniz, Marmara, Ege, Akdeniz, İç Anadolu, Doğu Anadolu, Güneydoğu Anadolu), deniz seviyesinden `>5.000 m` yüksekliğe uzanan topografyası, Kuzey Anadolu ve Toros orografik bariyerleri ile kıyı–iç kesim sıcaklık/nem gradyanları tüm analizlerde korunur.

| Grid Adayı | Nominal Çözünürlük | Tahmini Türkiye Hücre Sayısı | Doğal Fiziksel Destek | Birincil Kullanım | Bilimsel Sınırlama |
| --- | --- | ---: | --- | --- | --- |
| Native ERA5 / GFS / IFS | `0,25° × 0,25°` (~27,8 × 21,3 km @ 40°N) | ~1.350 | Evet | 1991–2020 ulusal klimatoloji, sinoptik fırtına, NWP doğrulama | Dik Karadeniz/Toros orografisini ve yerel mikro-iklimi yumuşatır |
| Native ERA5-Land | `0,1° × 0,1°` (~11,1 × 8,5 km @ 40°N) | ~8.400 | Evet (kara) | Kara yüzeyi sıcaklık, kar, toprak nemi, yağış araştırması | Yalnız kara maskesi (su hortumu yok); CAPE/hamle/MSLP yok |
| 25 km Ulusal Araştırma Grid'i | `25 km × 25 km` (625 km²) | ~1.255 | Hayır (remapped) | Eşit alanlı ulusal özetleme (ERA5 bilgi içeriğine yakın) | Konservatif yeniden örnekleme gerekir; yeni fiziksel ölçüm üretmez |
| 10 km Ulusal Araştırma Grid'i | `10 km × 10 km` (100 km²) | ~7.835 | Hayır (remapped) | ERA5-Land / GPM IMERG (~10 km) ve Flood/Landslide/Wildfire arayüzü | `0,25°` veriyi `10 km`'ye bölmek yeni fiziksel ölçüm oluşturmaz |
| 5 km Bölgesel Araştırma Grid'i | `5 km × 5 km` (25 km²) | ~31.340 | Hayır | Yalnız yüksek orografili hedefli vaka çalışmaları | Ham `0,25°` reanalysis için bilimsel olarak haklı değildir |
| İdari Özetler (81 İl / 973 İlçe) | İl / ilçe poligonları | 81 / 973 | Hayır | MGM/AFAD kurumsal rapor kıyası ve özet panolar | İl içi kıyı–dağ uç değerlerini gizler (ör. Antalya kıyısı vs Toroslar) |
| İstasyon Gözlemleri (MGM / NOAA) | Noktasal ölçüm | İstasyon ağı | Evet | Bağımsız yer gerçeği ve önyargı doğrulaması | Açık NOAA altkümesi seyrek; tam MGM ağı `PURCHASE_REQUIRED` |

**Temel İlke:** Kaba meteorolojik verilerin daha ince grid'e resample edilmesi yeni fiziksel ölçüm oluşturmaz. Ayrıca **81 il coğrafi kapsamı** ile **bilimsel doğrulanmış model kapsamı (`NONE_MODEL_NOT_TRAINED`)** kesin biçimde ayrıdır.

---

## 3. Bilimsel Kavram Ayrımı (13 Ayrı Domain Kavramı)

`apps/api/afet360_api/meteorology/taxonomy.py` içinde 13 kavram kesin olarak ayrılmıştır:

1. `STATION_OBSERVATION` — Yer istasyonu doğrudan ölçümü (MGM, NOAA ISD/GHCN-D).
2. `SATELLITE_OBSERVATION` — Uydu uzaktan algılama ürünü (Meteosat/MTG, GPM IMERG, MODIS).
3. `RADAR_OBSERVATION` — Meteoroloji radarı yansıtırlık/Doppler ölçümü (MET-0'da `NOT_AVAILABLE`).
4. `REANALYSIS` — Retrospektif veri asimilasyonu (ERA5, ERA5-Land); **istasyon ölçümü değildir**, **geçmiş tahmin değildir**.
5. `CLIMATOLOGY` — Çok on yıllık istatistiksel normal (aday 1991–2020) ve yüzdelikler.
6. `NUMERICAL_FORECAST` — Deterministik NWP koşusu (IFS, GFS, ICON).
7. `ENSEMBLE_FORECAST` — Çok üyeli olasılıksal NWP takımı; ham aşım oranı otomatik kalibre olasılık değildir.
8. `DERIVED_METEOROLOGICAL_INDEX` — Türetilmiş gösterge (ETCCDI, Heat Index, CAPE-shear, EFI).
9. `EXTREME_WEATHER_EVENT` — Gözlem ve doğrulanmış kayıtlardan uzlaştırılmış kanonik fiziksel olay.
10. `REPORTED_DISASTER_IMPACT` — Bildirilen hasar/etki kaydı (raporlama yanlılığına tabidir).
11. `RESEARCH_HAZARD_ASSESSMENT` — Deneysel akademik tehlike/anomali değerlendirmesi.
12. `OFFICIAL_WARNING` — Yalnız MGM MeteoUYARI / AFAD tarafından yayımlanan resmî uyarı (MET-0'da `INACTIVE`, asla uydurulmaz).
13. `RESEARCH_ADVISORY` — Operasyonel olmayan araştırma bildirimi (resmî uyarıdan kesin ayrıdır).

---

## 4. Tematik Bilimsel Araştırma Hatları

### 4.1 Aşırı Sıcak ve Soğuk (MET-4)
- Sabit eşikler (ör. `TN < 0 °C` don günü, `TN > 20 °C` tropikal gece) ile yerel takvim-günü yüzdelikleri (`TX90p`, `TN10p`, `WSDI`, `CSDI`) ayrı tutulur.
- Çok günlük süre, gündüz–gece bileşik ekstremi, sıcaklık anomalisi, Heat Index, Apparent Temperature ve uygun radyasyon/rüzgâr/nem girdileri sağlandığında UTCI değerlendirilir.
- Isı stresi indeksleri doğrudan ölüm veya klinik sağlık riski tahmini olarak sunulmaz.

### 4.2 Şiddetli Yağış (MET-5)
- Saatlik uç değerler, günlük (`Rx1day`), çok günlük birikim (`Rx5day`), yüzdelik aşımı (`R95p`, `R99p`), şiddet–süre ilişkileri (IDF), dönüş seviyesi araştırması, orografik ve konvektif yağış ayrımı.
- Flood ve Landslide modülleriyle ortak yağış tetikleyici sözleşmesi kurulur; yağış verisi doğrudan fiziksel taşkın derinliğine veya kesin heyelan olasılığına dönüştürülmez.

### 4.3 Fırtına, Hortum, Dolu ve Yıldırım (MET-6)
- Aday çevresel göstergeler: rüzgâr hamlesi aşımı, `CAPE`, `CIN`, `0–6 km` derin katman rüzgâr kayması, alt-katman kayması, fırtına-göreli helisite (SRH), donma seviyesi yüksekliği, konvektif yağış, yıldırım yoğunluğu, radar yansıtırlığı, uydu bulut-tepe sıcaklığı.
- **Kesin Kural:** Yüksek CAPE veya shear doğrulanmış hortum/dolu oluşumu değildir. Makine erişimli radar, yıldırım ve ulusal doğrulanmış olay envanteri olmadığından hortum/dolu/yıldırım tahmin yeteneği `NOT_AVAILABLE` olarak raporlanır.

### 4.4 Kar, Tipi, Don ve Toz (MET-7)
- Yoğun kar, kar derinliği anomalisi, kar su eşdeğeri (SWE), tipi (kar + rüzgâr + düşük görüş birlikte), dondurucu yağmur (yüzey altı soğuk katman + üstte sıcak erime tabakası için basınç seviyesi sıcaklık profili zorunludur), zirai don ve Sahra/Arabistan kaynaklı mineral toz taşınımı (genel kentsel aerosol kirliliğinden ayrı).

### 4.5 Cross-Hazard Meteorolojik Arayüz
`apps/api/afet360_api/meteorology/taxonomy.py` içinde 8 cross-hazard ilişkisi (`is_deterministic_causality=false`) sözleşmeye bağlanmıştır:
- Extreme precipitation → Flood
- Antecedent rainfall → Landslide
- Heat & dryness → Wildfire
- Wind & humidity → Wildfire spread conditions
- Snow accumulation → Avalanche (gelecek domain)
- Snowmelt → Flood / Landslide
- Persistent precipitation deficit → Drought (gelecek domain)
- Wind & pressure → Coastal flood (gelecek domain)
