# AFET360 — AVALANCHE-3 Öncesi vs AVALANCHE-3R Sonrası Karşılaştırma Raporu

**Tarih:** 27 Aralık 2026 · **Yeni Revizyon:** `av3r_conservative_v2` · **Önceki AV-3 Artifact Korunumu:** `TRUE`  
**AV-3R Yeni Dış Transfer:** `0 B` · **Peak OS RSS:** `938.7 MiB` · **Süre:** `48.58 s`

| Metrik / Kontrol | AV-3 (Önce) | AV-3R (Sonra) | Açıklama |
| --- | --- | --- | --- |
| Ulusal ERA5-Land Geçerli Hücre | `9763` (dikdörtgen kutu) | **`8258`** (`8613` kesişen) | `1505` Türkiye dışı/deniz hücresi elendi |
| DJF 1991–2020 Ref SWE | `35.299 mm` | `36.868 mm` (gün ağ.) / `37.453 mm` (eşit ay) | Gerçek cross-year `Dec(Y-1)+Jan(Y)+Feb(Y)` + konservatif alan ağırlığı |
| DJF 2021–2025 Eval SWE | `20.894 mm` | `21.207 mm` (`-42.48%`) | Kısa 5 yıllık pencere iklim değişikliği atfı değildir |
| JFM 1991–2020 / 2021–2025 SWE | `48.020` / `29.955 mm` (`-37.62%`) | `50.668` / `31.156 mm` (`-38.51%`) | Konservatif Türkiye sınırı + gün ağırlığı |
| SWE Fiziksel Tutarlılık (Şubat 2024, `>=5 mm`) | `132.37` vs `111.94 mm` (`20.43 mm` karışık fark) | `E[sd]=134.32`, `E[sde*rsn]=135.14` (`-0.82 mm`), `E[sde]*E[rsn]=113.79` | Jensen kovaryansı (`+21.35 mm`) ayrıştırıldı |
| Hedef AOI Alanını Aşan Uydu Sahnesi | `32 / 36` | **`0 / 36`** | Konservatif piksel–AOI kesişimi; sessiz `min/max` kırpma yok |
| MODIS–S2 Eşdeğer Olmayan MAE/Bias | Üretildi | `NULL` (`NON_EQUIVALENT_EXPLORATORY_COMPARISON`) | Yalnız ortak destekte kategorik kar/karsız uyum + Cohen kappa |
| Tarihsel Eşleşme Sınıfları | `4 PRE_SATELLITE`, `7 NOT_AVAILABLE` | `8 PRE_SATELLITE_ERA_CONFIRMED`, `2 ARCHIVE_NOT_ACQUIRED`, `1 UNKNOWN_EVENT_TIME` | Fırlatma vs arşiv ayrımı + aynı gün zaman sırası koruması |
