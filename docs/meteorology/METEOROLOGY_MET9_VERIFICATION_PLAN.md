# AFET360 — MET-9 Bilimsel Tahmin Doğrulama (Verification) ve Kalibrasyon Hazırlık Planı

**Tarih:** 2026-12-16 | **Durum:** `PROPOSED_NOT_APPROVED` *(Kullanıcı onayı olmadan uygulama başlatılmaz)*

## 1. Doğrulama Metrik Protokolü
- **Deterministik Metrikler:** MAE, RMSE, Bias, Median Absolute Error (MedAE), vade-bazlı hata (`f012/f024/f048/f072`), örneklem büyüklüğü ($N$) ve veri tamlığı.
- **Kategorik Olay Metrikleri:** $2\times 2$ kontenjans tablosu, POD, FAR, CSI (sürüm kontrollü sıcaklık/yağış/rüzgâr eşiklerinde).
- **Ensemble Metrikleri:** CRPS, Brier Score (BS), Brier Skill Score (BSS), Reliability, Resolution, Rank Histogram (Talagrand diyagramı) ve Spread–Skill ilişkisi.
- **Mekânsal Doğrulama:** Fractions Skill Score (FSS — yalnızca gerçek yüksek çözünürlüklü grid gözlemleri veya onaylı radar/reanaliz referansı mevcutsa).
- **Kalibrasyon & Referans Karşılaştırması:** Reliability diyagramı, Isotonic ve Logistic kalibrasyon fizibilitesi, kesin örneklem-dışı (out-of-sample / kronolojik blok) doğrulama; **klimatoloji (MET-3)** ve **kalıcılık (persistence)** referanslarına karşı beceri ölçümü.

## 2. Önerilen MET-9 Gerçek Edinim ve Bütçe Planı
- **Dönem & Örneklem:** 2023–2024 ISD 7 istasyon arşiviyle zamansal örtüşen en az **90 ardışık veya mevsimsel örneklemli gün** (`>= 630` istasyon-günü eşleşmesi, `00Z` koşuları, `f012/f024/f048/f072`).
- **Tahmini Transfer Bütçesi:** GFS `0,25°` (`90 gün × 4 lead × 4 değişken` $\approx 1,1$ GiB) + GEFS `0,50°` (`30 gün × 31 üye × 2 değişken` $\approx 0,45$ GiB) -> önerilen MET-9 bütçe kapısı **`2,0 GiB`** (ayrı kullanıcı onayı gerektirir).
- **Strict As-Of Notu:** 2023–2024 geriye dönük S3 arşivi `OBJECT_REVISION_LAST_MODIFIED` taşıdığından `strict_as_of_eligible = false` (exploratory archive verification) kalır; gerçek strict `as-of` doğrulaması için prospektif günlük yakalama protokolü gerekir.
