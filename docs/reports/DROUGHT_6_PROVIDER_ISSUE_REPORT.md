# AFET360 — DROUGHT-6 ECMWF Bilinen Sağlayıcı Hatası (Known-Issue Guard) Raporu

- **Incident ID:** `DR2_ERA5L_ACCUMULATION_202209_202402` (`2022-09..2024-02`, 18 ay).
- **Birikimli Akılar (`ro`, `sro`, `ssro`, `sf`, `smlt`):** 18 etkilenen ay doğrudan `monthly_averaged_reanalysis_by_hour_of_day` (`00:00` UTC) ürününden edinildi; etkilenmeyen aylar `monthly_averaged_reanalysis` ile alındı.
- **Durum Değişkenleri (`sd` SWE, `sde` fiziksel kar derinliği, `rsn` kar yoğunluğu):** Birikimli akı dönüşümü uygulanmadı; asla ay gün sayısıyla çarpılmadı.
