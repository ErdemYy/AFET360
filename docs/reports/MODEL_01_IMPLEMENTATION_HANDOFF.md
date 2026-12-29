# AFET360 — MODEL-01 Uygulama Devir Belgesi (Implementation Handoff)

**Tarih:** 29 Aralık 2026  
**Hazırlayan Aşama:** `MODEL-00` (`antigravity/model00-national-data-readiness`)  
**Hedef Sonraki Faz:** **`MODEL-01`** (**`NOT_STARTED`** — Kullanıcı açık onayı olmadan başlatılmaz)

---

## 1. MODEL-01 Önerilen Yürütme Sırası

### Aşama 1A — Sıfır Ek Transfer (`0 B`) İle Hemen Başlanabilir Araştırma Baseline'ları (Yerel CPU)
1. **Kuraklık (`DR-P1` — Öncelik #1, Ulusal 81 İl):**
   - Aktif onarılmış V2/V3 NPZ arşivi (`8.258` hücre, `444` ay `1989–2025`, `1991–2020` fit / `2021–2025` kronolojik test) üzerinde `1, 3, 6` ay lead-time için **Persistence**, **Seasonal Climatology**, **AR/ARIMA** ve hafif **LightGBM** baseline'ları.
   - Zorunlu embargo: $\max(L, k-1)$ ay.
2. **Deprem (`EQ-P1` & `EQ-P2` — Öncelik #2):**
   - `103.832` kanonik olay üzerinde ulusal $M_c$ ve $b$-değeri (Tinti-Mulargia MLE) + 15 artçı dizisinde sabit-başlangıçlı kronolojik **Homojen Poisson → Omori-Utsu → Zamansal ETAS** karşılaştırması.
3. **Heyelan (`LS-P1` — Öncelik #3, Sınırlı Rize Pilotu):**
   - `1.211` Doğu Karadeniz izi + Rize `2.332,77 km²` yamaç birimleri + `17` 30m COG üzerinde 5-katlı **mekânsal blok CV** ile **Eğim-only → Logistic Regression (PU) → Random Forest → LightGBM** pilotu (asla ulusal kapsam iddia edilmez).
4. **Tsunami (`TS-P1` — Öncelik #4, Analitik Kaynak):**
   - Okada/Tanioka-Satake/Kajiura sonlu-fay duyarlılık kütüphanesi genişletmesi ve 2017/2020 mareograf varış süresi doğrulama hazırlığı.

### Aşama 1B — WF-DATASET-R2 Tamamlandığında (Kaggle CPU)
5. **Orman Yangını (`WF-P1` — Muğla Pilotu):**
   - WF-DATASET-R2 kabul edildikten sonra olay-kümelemeli ve kronolojik yıl ayrımıyla (`2021–2023` train / `2024` val / `2025` test, `72s` embargo) **FWI Baseline → Logistic Regression → Random Forest → XGBoost / LightGBM**.

### Aşama 1C — Kullanıcı Edinim Onayıyla Ortak Veri Tamamlama (Colab / Kaggle CPU)
6. **Ortak 35 Yıllık Ulusal Günlük ERA5 (`1,1–1,25 GiB`)** → 6 afete ortak girdi (`MET-P1`, `DR-P3`, `FL-P2`, `LS-P3`, `AV`, `WF`).
7. **71 İl NOAA ISD + C3S SEAS5 Hindcast (`2,5–5,0 GiB`)** → `MET-P2` ve `DR-P2` ensemble kalibrasyonu.

---

## 2. MODEL-01 Başlangıç Ön Koşulları

1. Kullanıcı tarafından `MODEL-00` incelemesi ve `MODEL-01` için açık başlangıç onayı (hangi Aşama 1A/1B/1C paketinin açılacağı).
2. İzole Python ML araştırma ortamı (`scipy`, `pandas`, `scikit-learn`, `lightgbm`, `xgboost`, `statsmodels` — ana FastAPI `.venv`'i kirletmeden).
3. `artifact_registry.py`'deki `drought_spi_national_v2_params_npz` yol düzeltmesi ve 27 aktif yerel artifact için bağımsız manifest SHA-256 sabitlenmesi.
4. `MODEL_00_VALIDATION_PROTOCOL.md` kurallarının (sıfır random split, training-only fit, embargo, kalibrasyon, baseline beat gate) kod düzeyinde zorunlu kılınması.
