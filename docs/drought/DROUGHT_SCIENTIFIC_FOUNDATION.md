# AFET360 Kuraklık Modülü — Bilimsel Temel ve 12 Kavramlı Taksonomi

**Kod Referansı:** `apps/api/afet360_api/drought/taxonomy.py`, `contracts.py`  
**Temel İlke:** Kuraklık yalnızca yağış düşüklüğü değildir; atmosferik, toprak, bitki örtüsü, yüzey suyu, kar depolaması, yeraltı suyu ve sosyoekonomik boyutları fiziksel olarak ayrıdır. **Bir kuraklık göstergesi doğrudan başka bir kuraklık türünün fiziksel kanıtı olarak kullanılamaz.**

## 1. 12 Ayrı Kuraklık Kavramı

| # | Kavram (`hazard_type`) | Fiziksel Tanım | Zaman Ölçeği | Temel Göstergeler | Doğrudan Kanıtlayamayacağı Türler | Resmî İlan Sınırı |
|---|---|---|---|---|---|---|
| 1 | `meteorological_drought` | Uzun dönemli klimatolojik referansa (1991–2020) göre yağış eksikliği | 1–24+ ay | SPI, SPEI, CDD | Tarımsal, hidrolojik, yeraltı suyu, sosyoekonomik | Yalnız MGM resmî beyan yetkisine sahiptir |
| 2 | `agricultural_drought` | Kök bölgesi toprak nemi eksikliği ve bitkisel su stresi | 5–16 gün, mevsim | SSMI, VCI/TCI/VHI, ESI | Hidrolojik, yeraltı suyu, sosyoekonomik | Tarım ve Orman Bakanlığı yetkisindedir |
| 3 | `hydrological_drought` | Akarsu debisi, yüzey akışı ve baraj/göl hacminde gecikmeli eksiklik | Aylık–çok yıllık | SSI, SRI, rezervuar hacmi | Meteorolojik, yeraltı suyu, sosyoekonomik | DSİ yetkisindedir |
| 4 | `ecological_drought` | Ekosistemleri kırılganlık eşiğinin ötesine iten epizodik su eksikliği | Hafta–çok yıllık | ESI, VPD+SM+EVI, sulak alan | Sosyoekonomik, yeraltı suyu | Araştırma göstergesi |
| 5 | `socioeconomic_drought` | Su arzı eksikliğinin kentsel/tarımsal/enerji talebini karşılayamaması | Mevsim–çok yıllık | Arz-talep açığı, kısıntı | Meteorolojik, flash drought | AFAD/Bakanlık/Cumhurbaşkanlığı |
| 6 | `flash_drought` | Düşük yağış + yüksek atmosferik su talebiyle 2–6 haftada hızlı şiddetlenen kuraklık | Pentad (5g)–6 hafta | Ford-Labosier SM, SESR, EDDI | Hidrolojik, yeraltı suyu, sosyoekonomik | Deneysel araştırma |
| 7 | `snow_storage_deficit` | Kış/ilkbahar kar su eşdeğeri (SWE) birikim eksikliği (kuru veya sıcak kar kuraklığı) | Kasım–Haziran | SWE anomalisi, SWEI (SNWD≠SWE) | Meteorolojik, tarımsal, yeraltı suyu | Araştırma hidroloji bağlamı |
| 8 | `compound_heat_drought` | Sıcak hava dalgası ile kuraklığın eşzamanlı/ardışık etkileşimi | Çok günlük–aylık | MET-4 HW + Kuraklık indeksi örtüşmesi | Flash drought, hidrolojik | Araştırma tanısı |
| 9 | `atmospheric_water_demand` | Yüksek T, düşük RH (yüksek VPD), radyasyon ve rüzgârla artan buharlaşma talebi | Saatlik–mevsimlik | FAO-56 ET0, VPD, EDDI | Toprak nemi, hidrolojik, yeraltı suyu | Atmosferik tanı |
| 10 | `soil_moisture_drought` | Yüzey (`0–7 cm`) ve/veya kök bölgesi (`0–100 cm`) hacimsel toprak nemi eksikliği | Günlük–aylık | SSMI (katman/derinlik etiketli) | Hidrolojik, yeraltı suyu | Toprak suyu göstergesi |
| 11 | `surface_water_drought` | Göl, sulak alan, akarsu ve barajlarda hacim/seviye/debi azalması | Aylık–çok yıllık | SSI, rezervuar hacmi (alan≠hacim) | Yeraltı suyu, meteorolojik | DSİ / belediye su idareleri |
| 12 | `groundwater_drought` | Akifer piyezometrik seviye ve taban akışı düşüşü (insan kaynaklı çekim ayrımı şart) | Mevsim–on yıllık | SGI (GRACE TWS≠yeraltı suyu) | Meteorolojik, flash drought | DSİ hidrojeoloji yetkisi |

## 2. Flash Drought ve Bileşik Sıcaklık–Kuraklık İlkeleri

- Literatürde tek bir evrensel flash drought tanımı yoktur (`single_universal_definition_exists=false`). DROUGHT-0, 3 ayrı literatür ailesini (`Ford & Labosier 2017`, `Christian et al. 2019 SESR`, `Pendergrass et al. 2020 EDDI`) birlikte sözleşmelendirir.
- Yağışın düşük, sıcaklığın yüksek olduğu tek bir gün asla doğrulanmış flash drought ilan edilmez (`hot_dry_day_alone_sufficient=false`).
- Bileşik sıcaklık–kuraklık (`CompoundHeatDroughtContract`), `heatwave_episode_id`, `drought_indicator_id`, zamansal/mekânsal örtüşme, baseline uyumu ve belirsizlik notunu zorunlu kılar.
