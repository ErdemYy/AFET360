# AFET360 — Taşkın Tehlike Taksonomisi ve Bilimsel Fizibilite Sınıflandırması

**Sürüm:** 1.0 (Phase FL-0)  
**Tarih:** 12 Aralık 2026  
**İlgili Politika:** [Bilimsel Sınırlar](../SCIENTIFIC_BOUNDARIES.md) · [Bilimsel İddialar ve Sınırlamalar](FLOOD_SCIENTIFIC_CLAIMS_AND_LIMITATIONS.md)

---

## 1. Neden Tek Bir "Sel" Kavramı Bilimsel Olarak Yanlıştır?

Taşkın olayları fiziksel tetikleyicileri, tepki süreleri (dakikalar vs. günler), mekânsal ölçekleri (sokak/parsel vs. yüzlerce kilometrelik vadi) ve gözlemlenebilirlikleri (SAR uyduları vs. akım istasyonları) bakımından köklü biçimde farklılaşır. `docs/SCIENTIFIC_BOUNDARIES.md` gereği nehir taşkını, ani sel, kentsel pluvial taşkın ve kıyı taşkını **ayrı model hedefleri** olarak tanımlanır ve tek bir birleşik "sel riski" skoru altında karıştırılmaz.

---

## 2. Yedi Taşkın Kategorisinin Bilimsel Analizi ve Fizibilite Durumu

| # | Kategori | Fiziksel Mekanizma | Zaman Ölçeği | Temel Veri Gereksinimi | Mevcut Açık Veri ile Fizibilite |
| --- | --- | --- | --- | --- | --- |
| **7.1** | **Nehir Taşkını (Fluvial Flooding)** | Uzun süreli yağış ve/veya kar erimesi sonucu akarsu debisinin yatak kapasitesini aşarak taşkın ovasına yayılması | Saatler – Günler | GloFAS debi, ERA5-Land, MERIT Hydro / GLO-30 DEM, HAND, Sentinel-1 SAR / CEMS / GFM | **`READY_FOR_RESEARCH`** |
| **7.2** | **Yüzeysel Yağış Taşkını (Pluvial Flooding)** | Şiddetli yağışın toprağın sızma veya drenaj kapasitesini aşarak akarsu dışındaki çukur/düz alanlarda birikmesi | Dakikalar – Saatler | Saatlik yüksek çözünürlüklü yağış (IMERG/ERA5-Land), toprak geçirgenliği (SoilGrids), eğim/TWI, arazi örtüsü | **`PARTIALLY_SUPPORTED`** (kaba yağış ızgarası ve drenaj ağı eksikliği sınırlayıcıdır) |
| **7.3** | **Ani Sel (Flash Flooding)** | Çok şiddetli yerel yağış + dik topoğrafya + düşük toplanma süreli küçük havzalarda ani akış artışı | Dakikalar – <6 saat | Alt-saatlik/radar yağış, 30 m DEM morfometrisi, öncül toprak nemi, tarihsel ani sel envanteri | **`PARTIALLY_SUPPORTED`** (topografik duyarlılık çalışılabilir; gerçek zamanlı operasyonel tahmin için MGM radar/istasyon verisi eksiktir) |
| **7.4** | **Kentsel Taşkın (Urban Flooding)** | Geçirimsiz yüzeyler, yetersiz yağmur suyu kanalizasyonu ve kentsel altyapı tıkanıklıklarıyla oluşan taşkın | Dakikalar – Saatler | Kentsel yağmur suyu şebekesi, menfez/rögar envanteri, <1–2 m DEM/LiDAR, yüksek çözünürlüklü radar yağışı | **`REQUIRES_ADDITIONAL_DATA`** (açık küresel veride kanalizasyon şebekesi yoktur; SAR kentsel çift-yansıma hatası yüksektir) |
| **7.5** | **Kıyı Taşkını (Coastal Inundation)** | Meteorolojik fırtına kabarması (storm surge), dalga yüksekliği ve kıyı su seviyesi senaryoları *(Tsunami hariçtir — Modül 08)* | Saatler – Günler | Kıyı DEM (dikey doğruluk kritik), deniz seviyesi/fırtına kabarması modelleri, rüzgâr/basınç | **`RESEARCH_SCENARIO_ONLY`** (GLO-30 dikey hatası ±1–4 m kıyı kotu için yüksektir; mareograf verisi kısıtlıdır) |
| **7.6** | **Bileşik Taşkın (Compound Flooding)** | Nehir debisi, şiddetli yağış ve kıyı su seviyesinin (veya kar erimesi + yağışın) eşzamanlı etkileşimi | Saatler – Günler | Eşzamanlı nehir debisi + yağış + kıyı su seviyesi + istatistiksel bağımlılık (copula/joint exceedance) | **`RESEARCH_SCENARIO_ONLY`** (Zscheischler vd. 2018; Ward vd. 2018; yalnız metodolojik/senaryo düzeyi) |
| **7.7** | **Altyapı Kaynaklı Taşkın (Baraj/Rezervuar/Drenaj)** | Baraj işletme deşarjları, kapak açılımı, bent/sedde aşımı veya yapısal hasar senaryoları | Dakikalar – Günler | Gerçek zamanlı DSİ baraj doluluk/deşarj verisi, kapak işletme kuralları, yapısal mühendislik kesitleri | **`NOT_FEASIBLE_WITH_CURRENT_DATA`** (operasyonel baraj yıkılma tahmini kesinlikle yapılmaz) |

---

## 3. Bilimsel Sınır ve Kapsam Kararları

1. **FL-1..FL-7 Birincil Araştırma Odağı:**
   - **Nehir taşkını (Fluvial)** (`READY_FOR_RESEARCH`): Ulusal havza ağı, HAND/topografik duyarlılık, Sentinel-1/GFM/CEMS tarihsel taşkın yayılımı ve GloFAS tabanlı debi öngörüsü araştırması.
   - **Ani sel ve pluvial duyarlılık** (`PARTIALLY_SUPPORTED`): Morfometrik ve öncül toprak nemi/yağış temelli duyarlılık araştırması; ancak saat-altı radar yağışı olmadığından operasyonel ani sel erken uyarısı iddia edilmez.
2. **Kentsel Taşkın Kısıtı:** Açık küresel DEM (30 m) ve açık uydu verisiyle kentsel yağmur suyu şebekesi modellenemez. Kentsel alanlarda yalnızca geçirimsiz yüzey oranı (WorldCover/GHSL/OSM) ve geçmiş olay envanteri düzeyinde tarama yapılabilir; sokak bazlı su derinliği üretilmez.
3. **Tsunami Ayrımı:** Tektonik/denizaltı heyelanı kaynaklı **Tsunami**, AFET360 Modül 08'e aittir ve Modül 03 kıyı taşkını kapsamına alınmaz.
4. **Baraj Yıkılma Yasağı:** Operasyonel baraj yıkılma tahmini (dam-break prediction) yapılmaz. Büyük nehir havzalarında (Kızılırmak, Fırat–Dicle, Seyhan, Ceyhan) baraj regülasyonunun doğal yağış-akış ilişkisini bozduğu (`regulated_basin = true`) açıkça metadata olarak işlenir.
5. **Tehlike – Maruziyet – Kırılganlık – Risk Ayrımı:**
   - **Tehlike (Hazard):** Taşkın olasılığı, yayılımı, debisi veya duyarlılığı.
   - **Maruziyet (Exposure):** Taşkın alanında bulunan nüfus (WorldPop), yerleşim (GHSL), yol/bina/tarım (OSM/WorldCover).
   - **Kırılganlık (Vulnerability):** Yapısal hasar eğrileri ve sosyo-ekonomik hassasiyet (açık ulusal verisi sınırlı).
   - **Risk:** Tehlike × Maruziyet × Kırılganlık bileşimi. AFET360'ta bir taşkın duyarlılık skoru **asla tam afet riski** olarak adlandırılmaz.
