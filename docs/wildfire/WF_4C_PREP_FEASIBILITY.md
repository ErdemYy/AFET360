# AFET360 — WF-4C-PREP ve WF-4D-PREP Fizibilite ve Sınır Belgesi (`WF_4C_PREP_FEASIBILITY`)

- **Durum:** `WF-4C-PREP` = **`NOT_STARTED`** · `WF-4D-PREP` = **`NOT_STARTED`** · Gerçek Model Eğitimi = **`NOT_STARTED`**
- **Amaç:** WF-4B-PREP incelemesi ve kullanıcı onayı sonrasında başlatılabilecek model eğitim altyapısı (`WF-4C-PREP`) ile bilimsel değerlendirme sözleşmelerinin (`WF-4D-PREP`) kapsam sınırlarını önceden belgelemek.

## 1. WF-4C-PREP Aday Model Aileleri (Bu Fazda Uygulanmadı / Kurulmadı)

- Climatology baseline (mevsimsel + hücre yaygınlığı)
- L2 Regularized Logistic Regression (doğrusal taban)
- Random Forest (CPU, `n_jobs <= 2`)
- XGBoost / LightGBM (CPU, kilitli bağımlılık ancak WF-4C-PREP onayından sonra eklenecek)

WF-4B-PREP içinde hiçbir yeni ML paketi kurulmamış, sentetik model eğitilmemiş ve gerçek model başarım metriği üretilmemiştir.

## 2. WF-4D-PREP Bilimsel Değerlendirme Sözleşmesi

Gelecek değerlendirme motoru aşağıdaki metrikleri yalnızca uygun (`POSITIVE` + `OBSERVED_NEGATIVE`) örnek paydası üzerinde hesaplayacak, `UNKNOWN` / `INSUFFICIENT_OBSERVATION` kayıtlarını asla paydaya sessizce dahil etmeyecektir:
- Ayrıştırma: `PR-AUC / Average Precision`, `ROC-AUC`, `Precision`, `Recall`, `F1`
- Kalibrasyon & Belirsizlik: `Brier Score`, `Reliability Diagram`, kalibrasyon eğrisi, eşleştirilmiş blok bootstrap güven aralıkları, kaçınma (`abstention`) risk-kapsama eğrisi
- Olay & Mekân-Zaman Analizi: `TargetClusterRecord` düzeyinde olay değerlendirmesi ve mekânsal-zamansal hata analizi

## 3. WF-4C-PREP Başlangıç Koşulları

1. WF-4B-PREP Draft PR incelemesinin kullanıcı tarafından kabul edilmesi.
2. Kullanıcı tarafından WF-4C-PREP (sentetik model boru hattı) için açık başlangıç onayı verilmesi.
3. Gerçek model eğitimi için ayrıca Phase 4A kapanışı, 13/13 readiness kapısının geçilmesi ve gerçek Phase 4B/4C kullanıcı onayı zorunludur.
