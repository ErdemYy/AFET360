# AFET360 — FL-3 Model Hazırlık Raporu

**Tarih:** 14 Aralık 2026  
**Model Durumu:** **`MODEL_NOT_TRAINED`** (`EXPLORATORY_ONLY`)

---

## 1. Neden Model Eğitilmedi?

5 zorunlu yeterlilik kapısının 5'i de karşılanmadığından (`63 < 300` olay, `0` doğrulanmış negatif etiket, `%0` `EXACT_POLYGON`, `%0` çapraz-kaynak doğrulama, `NOT_ACQUIRED` hidrometeorolojik değişkenler) denetimli makine öğrenmesi modeli **eğitilmemiştir**.

## 2. İleride Model Eğitimi İçin Gerekenler

1. **Resmî Ulusal Olay & İstasyon Arşivleri:** AFAD TABB, DSİ AGİ akım gözlemleri ve MGM istasyon yağış verileri (kurumsal protokolle).
2. **Gözlem Kapsamı ve Negatif Etiket Maskesi:** Akım eşiği aşımı olmayan günler (DSİ AGİ) veya bulutsuz Sentinel-1/MODIS gözlem günleri üzerinden doğrulanmış negatif sınıf.
3. **Eşleştirilmiş Hidrometeorolojik Değişkenler:** ERA5-Land çok yıllı saatlik yağış/toprak nemi + FL-1 30 m HAND/TWI/eğim/akış birikimi.
4. **Uygun Gelecek Model Aileleri:** Önce yorumlanabilir baseline (Lojistik Regresyon / Poisson-Negative Binomial havza sayımı), ardından havza-holdout (P4 Lower Seyhan) ve kronolojik ayrımla Gradient Boosted Trees (LightGBM/XGBoost) — kesinlikle olay-sonrası değişken sızıntısı olmadan (`validate_feature_set_no_post_event_leakage`).


---

> [!IMPORTANT]
> **FL-3R Düzeltme Notu (2026-12-15):** Model hazırlık durumu **`MODEL_NOT_TRAINED`** olarak korunur; ek engelleyiciler arasında `dfo_global_flood_records_2026` lisans incelemesi (`LICENSE_REVIEW_REQUIRED`) ve çözülmemiş `DFO-4764 / EMSR364` `MANUAL_REVIEW` kanonik olay belirsizliği yer alır. Bkz. `docs/reports/FL_3R_API_AND_MODEL_READINESS_REPORT.md`.
