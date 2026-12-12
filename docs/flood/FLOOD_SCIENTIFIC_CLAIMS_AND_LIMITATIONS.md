# AFET360 — Bilimsel İddialar, Öngörü Ufukları ve Sınırlamalar Sicili

**Sürüm:** 1.0 (Phase FL-0)  
**Tarih:** 12 Aralık 2026  
**Bağlı Politika:** [Bilimsel Sınırlar](../SCIENTIFIC_BOUNDARIES.md)

---

## 1. Sekiz Çıktı Türünün Kesin Ayrımı

AFET360 Sel Modülünde her veri kaydı, API yanıtı ve harita katmanı aşağıdaki sekiz bilimsel sınıftan **tam olarak birini** taşımak zorundadır:

| Çıktı Sınıfı (`output_class`) | Bilimsel Anlamı | Yasaklanan Yanlış Sunum |
| --- | --- | --- |
| `HISTORICAL_OBSERVATION` | Geçmişte uydu, istasyon veya doğrulanmış katalogla kaydedilmiş gözlem | "Kesin tam envanter" iddiası (kapsama boşlukları vardır) |
| `CURRENT_OBSERVATION` | Güncel uydu geçişi veya canlı izinli gözlem (gecikme damgalı) | Gerçek zamanlı sıfır-gecikmeli saha durumu iddiası |
| `SUSCEPTIBILITY` | Topoğrafik/hidrolojik yatkınlık skoru (statik/yarı-statik) | "Bugünkü sel tahmini" veya "kesin afet riski" |
| `RETROSPECTIVE_REANALYSIS` | ERA5-Land / GloFAS-ERA5 geriye dönük model-veri birleşimi | "Operasyonel tarihsel tahmin" (`as_of_eligible=false`) |
| `MODEL_FORECAST` | Deterministik hidrolojik/meteorolojik model öngörüsü | Kesin gerçekleşme garantisi |
| `PROBABILISTIC_FORECAST` | Kalibre edilmiş eşik aşım olasılığı veya topluluk dağılımı | Kalibrasyonsuz ham skorun yüzde olasılık olarak sunumu |
| `HYPOTHETICAL_SIMULATION` | Varsayımsal yağış/debi altında koşullu 2B hidrolik senaryo | Gözlenmiş yer gerçeği veya kesin su derinliği garantisi |
| `OFFICIAL_PUBLIC_WARNING` | Yalnızca AFAD / MGM / DSİ yetkili makamlarının orijinal metni | AFET360 araştırma çıktısının resmî uyarı yerine konması |

---

## 2. Resmî Uyarı ve Güvenlik Kırmızı Çizgileri

- **AFET360 yetkili bir resmî acil durum veya taşkın erken uyarı sistemi değildir.** AFAD, MGM, DSİ ve SYGM'nin yerine geçmez.
- **Kesin taşkın oluşumu, kesin varış saati, kesin sokak su derinliği, tahliye rotası veya "güvenli bölge" garantisi üretilmez.**
- Her öngörü ve simülasyon ekranında görünür bilimsel sorumluluk reddi (research-only disclaimer) ve veri tazeliği/belirsizlik rozeti zorunludur.

---

## 3. Bilimsel Olarak Değerlendirilen Öngörü Ufukları (Dondurulmamış Adaylar)

> **Kural:** Aşağıdaki öngörü ufukları FL-0'da **dondurulmamıştır**. Kesin ufuk seçimi, FL-3 ve FL-6'da gerçek girdi gecikmesi (latency), `as_of` kanıtı ve doğrulama becerisi ölçüldükten sonra karara bağlanacaktır.

| Aday Ufuk | İlgili Taşkın Türü | Gerekli Girdi ve Gecikme Koşulu | FL-0 Fizibilite Değerlendirmesi |
| --- | --- | --- | --- |
| **6 saat** | Ani sel / Pluvial | MGM radar + alt-saatlik istasyon + kısa vadeli NWP (<1 sa gecikme) | **MEVCUT AÇIK VERİYLE UYGULANAMAZ** (IMERG Late ~14 sa, GFS ~4 sa gecikmeli) |
| **12 saat** | Kısa vadeli ani/nehir seli | Yüksek frekanslı NWP + hızlı akış güncellemesi | **SINIRLI / VERİYE BAĞLI** (GFS 0,25° kaba, küçük havzada yetersiz) |
| **24 saat** | Orta-büyük nehir taşkını | NOAA GFS + GloFAS v4 günlük öngörü | **ARAŞTIRMAYA UYGUN ADAY** (orta-büyük havzalarda) |
| **48 saat** | Büyük nehir taşkını | NOAA GFS + GloFAS v4 topluluk | **ARAŞTIRMAYA UYGUN ADAY** |
| **72 saat** | Büyük nehir taşkını | NOAA GFS + GloFAS v4 topluluk | **ARAŞTIRMAYA UYGUN ADAY** |
| **5–15 gün (Uzun Hidrolojik)** | Geniş havza fluvial / kar erimesi (Meriç, Fırat–Dicle, Sakarya) | GloFAS v4 30 günlük topluluk öngörüsü | **KOŞULLU ARAŞTIRMA ADAYI** (yalnız geniş havzalarda, yüksek belirsizlik bandıyla) |

---

## 4. Bilimsel Sınırlamalar Sicili

| Kod | Sınırlama | Etki Alanı |
| --- | --- | --- |
| `FL-LIM-01` | DSİ AGİ günlük gözlem debisi ve MGM istasyon/radar yağışı açık erişimli değil | Yağış-akış yerel kalibrasyonu ve ani sel erken uyarısı kısıtlı |
| `FL-LIM-02` | Reanaliz (ERA5-Land) aşırı orografik yağışı yumuşatır (Bozkurt 2021-08-11: 63,2 mm vs. yerel >300 mm) | Ani sel pik büyüklüğü reanalizde düşük kalır |
| `FL-LIM-03` | Copernicus DEM GLO-30 bir DSM'dir (batimetri ve köprü/menfez yok) | Kentsel/vadi içi kesin su derinliği hesaplanamaz |
| `FL-LIM-04` | Sentinel-1 SAR 6–12 gün dönüş aralığı ve kentsel çift-yansıma/gölgeleme hatası | Kısa süreli ani seller ve kentsel taşkınlar uydudan kaçabilir |
| `FL-LIM-05` | Baraj regülasyonlu büyük havzalar (Kızılırmak, Fırat–Dicle, Seyhan, Ceyhan) | Doğal yağış-akış ilişkisi işletme kurallarıyla değişir |
| `FL-LIM-06` | Sınır aşan havzalar (Meriç, Asi) | Türkiye dışındaki memba verisi olmadan yerel model eksiktir |
| `FL-LIM-07` | Kıyı taşkını ve bileşik taşkın için yüksek hassasiyetli kıyı DEM / mareograf eksikliği | Yalnız `RESEARCH_SCENARIO_ONLY` |
