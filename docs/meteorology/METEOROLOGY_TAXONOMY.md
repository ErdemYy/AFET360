# AFET360 — Meteorolojik Afet Taksonomisi (MET-0)

**Sürüm:** `met0.taxonomy.v1`  
**Kod Karşılığı:** `apps/api/afet360_api/meteorology/taxonomy.py` (`GET /api/v1/meteorology/taxonomy`).  
**Referanslar:** WMO, MGM (MAbis / FEVK / MeteoUYARI), ESSL ESWD.

---

## 1. 19 Kanonik Meteorolojik Tehlike Sınıfı

| Hazard Type | Aile | Türkçe Ad | MGM Hizalaması | ESSL ESWD Hizalaması | MET-0 Yetenek Durumu | Bilimsel Sınır Notu |
| --- | --- | --- | --- | --- | --- | --- |
| `EXTREME_HEAT` | `THERMAL` | Aşırı Sıcak | Yüksek Sıcaklık | Çekirdek ESWD dışı | `RESEARCH_ONLY` | Doğrudan sağlık/ölüm tahmini değildir |
| `HEATWAVE` | `THERMAL` | Sıcak Hava Dalgası | Sıcak Hava Dalgası | Çekirdek ESWD dışı | `RESEARCH_ONLY` | Sabit eşik ile yerel yüzdelik ayrılır; eşik donmamıştır |
| `EXTREME_COLD` | `THERMAL` | Aşırı Soğuk | Aşırı Soğuk | Çekirdek ESWD dışı | `RESEARCH_ONLY` | Reanaliz Anadolu vadi soğumasını yumuşatır |
| `COLD_WAVE` | `THERMAL` | Soğuk Hava Dalgası | Soğuk Hava Dalgası | Çekirdek ESWD dışı | `RESEARCH_ONLY` | Tek ulusal sabit eşik bilimsel olarak geçersizdir |
| `EXTREME_PRECIPITATION` | `HYDRO_METEOROLOGICAL` | Aşırı / Şiddetli Yağış | Şiddetli Yağış / Sağanak | Heavy Rain | `RESEARCH_ONLY` | Gözlenmiş sel derinliği veya heyelan olasılığı değildir |
| `SEVERE_WIND` | `WIND_AND_SYNOPTIC` | Şiddetli Rüzgâr | Kuvvetli Rüzgâr / Fırtına | Severe Wind | `RESEARCH_ONLY` | Yüksek rüzgâr hızı doğrulanmış hasar kanıtı değildir |
| `STORM` | `WIND_AND_SYNOPTIC` | Fırtına (Sinoptik) | Fırtına | Severe Wind (sinoptik) | `RESEARCH_ONLY` | Çok ilçeli raporlar otomatik ayrı fırtına sayılmaz |
| `SEVERE_CONVECTIVE_STORM` | `CONVECTIVE` | Şiddetli Konvektif Fırtına | Gök Gürültülü Sağanak | Severe Convective Storm | `NOT_AVAILABLE` | Yüksek CAPE/shear fırtına oluşumunu kanıtlamaz |
| `TORNADO` | `CONVECTIVE` | Hortum (Kara) | Hortum | Tornado (land) | `NOT_AVAILABLE` | Ulusal Doppler radar ve doğrulanmış envanter yok |
| `WATERSPOUT` | `CONVECTIVE` | Su Hortumu | Su Hortumu | Tornado (water) | `NOT_AVAILABLE` | Kıyı raporlama yanlılığı yüksektir |
| `HAIL` | `CONVECTIVE` | Dolu | Dolu | Large Hail (`>=2 cm`) | `NOT_AVAILABLE` | CAPE/donma seviyesi dolu çapını kanıtlamaz |
| `LIGHTNING` | `CONVECTIVE` | Yıldırım / Şimşek | Yıldırım | Damaging Lightning | `NOT_AVAILABLE` | MGM yıldırım ağı / MTG-LI verisi edinilmedi |
| `HEAVY_SNOW` | `WINTER_AND_CRYOSPHERIC` | Yoğun Kar Yağışı | Yoğun Kar | Heavy Snowfall | `RESEARCH_ONLY` | Çığ modeli ayrı gelecek domain'dir |
| `BLIZZARD` | `WINTER_AND_CRYOSPHERIC` | Tipi / Kar Fırtınası | Tipi / Kar Fırtınası | Heavy Snow + Severe Wind | `RESEARCH_ONLY` | Yalnız kar değil rüzgâr + görüş koşulu zorunludur |
| `FREEZING_RAIN` | `WINTER_AND_CRYOSPHERIC` | Dondurucu Yağmur | Buzlanma / Dondurucu Yağış | Icing / Freezing Rain | `NOT_AVAILABLE` | Düşey sıcaklık profili (basınç seviyeleri) gerektirir |
| `FROST` | `WINTER_AND_CRYOSPHERIC` | Don / Zirai Don | Zirai Don | Çekirdek ESWD dışı | `RESEARCH_ONLY` | Mikro-ölçekli radyatif don 10–25 km grid'de çözülmez |
| `DUST_STORM` | `ATMOSPHERIC_PARTICULATE_AND_VISIBILITY` | Toz Fırtınası / Toz Taşınımı | Toz Taşınımı | Çekirdek ESWD dışı | `NOT_AVAILABLE` | Mineral toz ile genel kentsel aerosol kirliliği ayrıdır |
| `DENSE_FOG` | `ATMOSPHERIC_PARTICULATE_AND_VISIBILITY` | Yoğun Sis | Sis / Pus | Çekirdek ESWD dışı | `NOT_AVAILABLE` | Küresel NWP görüş parametrizasyonu boğaz/vadilerde yanlıdır |
| `UNKNOWN` | `UNCLASSIFIED` | Sınıflandırılmamış | Diğer / Belirtilmemiş | Unclassified | `ACTIVE_METADATA_ONLY` | Fail-closed belirsiz kayıt sınıfı |

---

## 2. Kapsam Dışı Ayrı Gelecek Afet Domain'leri

- **Kuraklık (Drought):** Çok aylık yağış/evapotranspirasyon dengesi (`SPI`/`SPEI`) ve hidrolojik depolama gerektirdiğinden ayrı domain olarak genişletilecektir.
- **Çığ (Avalanche):** Kar örtüsü stratigrafisi, bakı, eğim ve arazi dinamiği gerektirdiğinden ayrı domain olarak kalır.
- **Kıyı Taşkını (Coastal Flood):** Batimetri, gelgit ve dalga-kabarma hidrodinamiği gerektirdiğinden ayrı domain olarak kalır.
- **Flood, Landslide, Wildfire Tetikleyicileri:** Bu modüllerdeki meteorolojik tetikleyiciler yeniden bağımsız fiziksel olay olarak çoğaltılmaz; `CROSS_HAZARD_RELATIONS` sözleşmesi üzerinden ortak meteorolojik girdi paylaşılır.
