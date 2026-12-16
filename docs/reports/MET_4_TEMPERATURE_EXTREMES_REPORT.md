# AFET360 — MET-4 Sıcaklık Ekstremleri Araştırma Raporu

**Tarih:** 2026-12-16  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (Gerçek 59 istasyon GHCN-Daily tabanlı araştırma tamamlandı; ulusal 35 yıllık ERA5 edinimi `PARTIAL / PENDING_CDS_QUEUE` olduğundan kesintisiz ulusal grid sonuçları üretilmemiştir).  
**Korunan Sınırlar:** `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `baseline_frozen=false`, `provisional=true`, `forecast_active=false`, `official_warning=false`, `negative_label_count=0`.

---

## 1. Kavramsal Ayrım (13 Ayrı Kavram)

`apps/api/afet360_api/meteorology/temperature_extremes.py` içinde `MET4_CONCEPT_REGISTRY` ile 13 kavram kesin biçimde ayrılmıştır:
- **Gözlenen Ölçüm:** `OBSERVED_TEMPERATURE`.
- **Tek Gün / Dönem Ekstremleri:** `ABSOLUTE_TEMPERATURE_EXTREME`, `PERCENTILE_TEMPERATURE_EXTREME`, `TROPICAL_NIGHT`, `FROST_DAY`, `ICE_DAY`.
- **Türetilmiş Araştırma Epizotları:** `WARM_SPELL` (yıl-sınırlı WSDI), `COLD_SPELL` (yıl-sınırlı CSDI), `HEATWAVE_RESEARCH_EPISODE`, `COLD_WAVE_RESEARCH_EPISODE`, `COMPOUND_DAY_NIGHT_HEAT`, `DERIVED_METEOROLOGICAL_EPISODE`.
- **Resmî Uyarı:** `OFFICIAL_WARNING` (yalnızca yetkili ulusal otorite MGM tarafından yayımlanır; AFET360 hiçbir araştırma çıktısında `official_warning=true` üretmez).

---

## 2. Gerçek 59 İstasyon GHCN-Daily (1991–2025) Özet Bulguları

- **İstasyon Uygunluğu (`1991–2020` baz, `>=24/30` distinct baseline yılı, `>=300/365` DOY):**
  - `TX90p` (Sıcak Hava Dalgası): **`20 / 59`** istasyon.
  - `TN10p` (Soğuk Hava Dalgası): **`24 / 59`** istasyon.
  - Çift Uygun (`TX90p` + `TN90p`, Bileşik Gündüz/Gece Sıcaklığı): **`19 / 59`** istasyon.
- **2021–2025 Sıcak Hava Dalgası Epizotları:** `hw_tx90p_3d`: **398** · `hw_tx90p_5d`: **133** · `hw_tx90p_6d`: **85** · `hw_abs35c_3d`: **513**.
- **2021–2025 Soğuk Hava Dalgası Epizotları:** `cw_tn10p_3d`: **211** · `cw_tn10p_5d`: **42** · `cw_tn10p_6d`: **17** · `cw_abs0c_3d`: **1.300** (bunların **44** tanesi Aralık–Ocak yıl sınırını aşan gerçek cross-year epizottur).
- **2021–2025 Bileşik Gündüz/Gece Sıcaklığı (`19` çift-uygun istasyon):** `compound_tx90p_tn90p_3d`: **79** epizot · `compound_tx90p_tr20_3d`: **37** epizot.
- **EHF ve Isı Stresi Fizibilitesi:** EHF (Nairn & Fawcett, 2015) tam 30 günlük aklimatizasyon + 24/30 baz yılı olmayan istasyonlarda `NOT_VALIDATED` bırakılmıştır. Heat Index, Apparent Temperature ve UTCI için nem/rüzgâr/radyasyon GHCN-Daily'de bulunmadığından `NOT_AVAILABLE_MISSING_VARIABLES` olarak işaretlenmiştir (hiçbir değişken uydurulmamıştır).

---

## 3. Mekânsal ve Bilimsel Sınırlamalar

- İstasyon noktalarından Türkiye geneli kesintisiz sıcaklık tehlike haritası veya 10 km grid ataması yapılmamıştır (`national_continuous_grid_available=false`).
- İl içinde tek istasyon bulunması bütün ilin sıcaklık koşullarını temsil etmez (`single_station_represents_whole_province=false`).
- Yüksek epizot sayısı otomatik olarak yüksek afet riski veya sağlık/mortalite etkisi anlamına gelmez.
