# AFET360 — MET-7 Kar, Tipi, Donan Yağmur, Sis ve Atmosferik Toz Araştırma Planı

**Tarih:** 2026-12-16 | **Durum:** `PROPOSED_NOT_APPROVED` *(Kullanıcı onayı olmadan uygulama başlatılmaz)*

## 1. Kapsam ve Aday Açık Veri Kaynakları
1. **Kar ve Tipi (Snow & Blizzard):**
   - Mevcut **59 GHCN-Daily** arşivindeki `SNOW` (günlük kar yağışı) ve `SNWD` (kar derinliği) kayıtlarının yeniden kullanımı (0 ek transfer).
   - Mevcut **7 ISD Global Hourly** arşivindeki `present_weather`, `visibility`, `wind_speed_10m` ve `temperature_2m` kayıtlarıyla tipi (yüksek rüzgâr + düşük görüş + soğuk) araştırma adayları.
   - Gelecekteki onaylı ERA5/ERA5-Land (`snowfall`, `snow_depth`, `snow_density`) genişletme fizibilitesi (mevcut 105 paketlik MET-3 çekirdek manifesti kullanıcı onayı olmadan genişletilmez).
2. **Donan Yağmur (Freezing Rain):**
   - MET-6'da geliştirilen çoklu $0\,^\circ\text{C}$ geçiş (`MULTIPLE_CROSSINGS` — sıcak burun / warm nose + yüzey $< 0\,^\circ\text{C}$) dikey profil motorunun doğrudan yeniden kullanımı (ör. Kütahya `2024-11-26` soğuk-sezon donma seviyesi `35–234 m AGL` köprüsü).
3. **Sis ve Düşük Görüş (Fog / Low Visibility):**
   - ISD `visibility` + `2m T/Td` (çiy noktası açıklığı) + `present_weather` analizi.
4. **Atmosferik Toz (Mineral Dust / Sahra & Mezopotamya Toz Taşınımı):**
   - **CAMS Global / European Air Quality / Reanalysis (EAC4)** toz optik derinliği (`dust_aerosol_optical_depth_550nm`) ve yüzey `PM10` — ayrı ADS erişim/lisans ve küçük bütçe fizibilitesi.

## 2. Çığ (Avalanche) Modülü Çapraz Afet Handoff Sözleşmesi
- MET-7 yalnızca meteorolojik kar birikimi, hızlı ısınma/yağmur-üzeri-kar (rain-on-snow) ve rüzgârla kar taşınımı göstergeleri üretir; **kar paketi stratigrafisi veya fiziksel çığ tetiklenme olasılığı hesaplamaz**.

## 3. Önerilen MET-7 Bütçesi
- Mevcut GHCN/ISD yeniden işleme: **0 B** dış transfer.
- Küçük donan yağmur / toz vaka pilotu (onaylanırsa): **≤ 50 MiB** üst sınır, CPU-only, mevcut MET-3 bütçesinden ayrı muhasebe.
