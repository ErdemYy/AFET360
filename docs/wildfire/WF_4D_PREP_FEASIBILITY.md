# AFET360 — WF-4D-PREP Değerlendirme ve Kalibrasyon Fizibilite Belgesi (`WF_4D_PREP_FEASIBILITY`)

- **Durum:** **`WF-4D-PREP = NOT_STARTED`** (yalnızca sözleşme ve fizibilite belgesi; değerlendirme/kalibrasyon motoru bu fazda geliştirilmemiştir)
- **Gerçek Model Eğitimi & Değerlendirme:** **`NOT_STARTED`** (`0` gerçek model, `0` gerçek tahmin)

## 1. WF-4D-PREP Planlanan Bilimsel Değerlendirme Başlıkları

1. **Ayrıştırma Metrikleri (Yalnızca Uygun `POSITIVE + OBSERVED_NEGATIVE` Paydası):**
   - `PR-AUC / Average Precision` (nadir olay sınıf dengesizliğinde birincil metrik; adım-fonksiyonu vs trapez ayrımı açıkça belgelenir)
   - `ROC-AUC`, `Precision`, `Recall`, `F1`, `Confusion Matrix` (`UNKNOWN`/`INSUFFICIENT` asla paydaya sessizce dahil edilmez)
2. **Kalibrasyon & Olasılık Kalitesi:**
   - `Brier Score`, `Brier Skill Score`, `Log Loss`, `Reliability Diagram`
   - Validation-only kalibrasyon (Platt scaling / Isotonic regression — test seti asla kalibrasyon fit'inde kullanılmaz)
   - Validation-only karar eşiği seçimi (`Threshold Selection`)
3. **Olay ve Belirsizlik Düzeyi Analizi:**
   - `TargetClusterRecord` düzeyinde olay tabanlı değerlendirme (`Event-level metrics`)
   - Mekânsal-zamansal blok bootstrap (`Spatial-temporal block bootstrap`) güven aralıkları
   - Eşleştirilmiş model karşılaştırma fark CI (`H1`, `H2`, `H5`)
   - Risk–kapsama eğrisi (`Risk-coverage curve`) ve seçici kaçınma (`abstention`, `H3`)
   - Kesin **Test-Set Freeze** protokolü (kör test seti model seçimi/ayarlama tamamlandıktan sonra yalnızca tek kez değerlendirilir)

## 2. WF-4D-PREP Başlangıç Koşulları

1. `WF-4C-PREP` tesliminin (Staged Draft PR `#8` + gerçek Review CI `PASS`) kullanıcı tarafından kabul edilmesi.
2. Kullanıcı tarafından sentetik değerlendirme ve kalibrasyon boru hattı (`WF-4D-PREP`) için açık başlangıç onayı verilmesi.
3. Gerçek bilimsel Muğla deneyleri için ayrıca Phase 4A kapanışı, 13/13 readiness kapısı ve gerçek Phase 4B/4C/4D onayları zorunludur.
