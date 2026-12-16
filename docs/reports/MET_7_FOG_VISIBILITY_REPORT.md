# AFET360 — MET-7 Sis ve Yatay Görüş Mesafesi Araştırma Raporu

**Tarih:** 2026-12-16 | **Motor:** `normalize_isd_visibility()` + `classify_fog_and_visibility()` + `evaluate_irregular_fog_episode()` (`met7.visibility_fog_policy.v1`)

## 1. 7 ISD İstasyonu / 14 İstasyon-Yılı Gerçek Görüş Mesafesi QA (55.167 Satır)
- **Geçerli Ölçüm (`VALID_MEASURED`):** `53.792` satır
- **Sensör Üst Sınır Sansürü (`RIGHT_CENSORED_SENSOR_CAP`, $\ge 30.000$ m):** `672` satır (gerçek fiziksel maksimum görüş mesafesi değildir!)
- **Eksik Sentinel (`999999`):** `703` satır
- **Sürüm Kontrollü Düşük Görüş Eşikleri:** `< 1000 m`: **`715`**, `< 500 m`: **`419`**, `< 200 m`: **`107`**, `< 50 m`: **`11`**.

## 2. Sis vs Termodinamik Ortam vs Sis-Dışı Düşük Görüş Ayrımı
- **`OBSERVED_FOG_PRESENT_WEATHER`:** `684` gözlem
- **`OBSERVED_FREEZING_FOG`:** `104` gözlem (`70` MW + `34` AW)
- **`OBSERVED_MIST`:** `941` gözlem
- **`LOW_VISIBILITY_NON_FOG_CAUSE`:** `27` gözlem (kar/yağış/toz kaynaklı düşük görüş; asla sis sayılmaz!)
- **`LOW_VISIBILITY_UNKNOWN_CAUSE`:** `5` gözlem (present-weather kodu olmadan sis çıkarılmaz)
- **`THERMODYNAMIC_FOG_FAVORABLE_ENVIRONMENT` ($T - T_d \le 2\,^\circ\text{C}$):** `8.089` gözlem (yalnızca elverişli ortam, gerçek sis gözlemi değildir!)
- **`NO_FOG_EVIDENCE`:** `45.317` gözlem

## 3. Düzensiz Gözlem Sürekliliği (Irregular Episode Support)
SYNOP/METAR raporları düzensiz aralıklı olduğundan `evaluate_irregular_fog_episode()` `> 1,5` saatlik boşluk içeren rapor dizilerini `IRREGULAR_FOG_OBSERVATION_SEQUENCE` olarak işaretler ve kesintisiz sis süresi (`supported_continuous_duration_hours = NULL`) iddia etmez.
