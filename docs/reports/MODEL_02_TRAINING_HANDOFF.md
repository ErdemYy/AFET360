# AFET360 — MODEL-02 Eğitim Devir Belgesi (Training Handoff)

**Tarih:** 29 Aralık 2026  
**Hazırlayan Aşama:** `MODEL-01` (`antigravity/model01-national-shared-data`)  
**Hedef Sonraki Faz:** **`MODEL-02`** (**`NOT_STARTED`** — Kullanıcı açık onayı olmadan hiçbir model eğitimi başlatılmaz)

---

## 1. MODEL-02 Eğitim Başlangıcına Hazır Bilimsel Ürünler (`0 B` Ek Transfer)

MODEL-01 kapsamında `16/16` aktif bilimsel artifact streaming SHA-256 ile doğrulanmış, sızıntısız kronolojik/mekânsal ayrım ve embargo kuralları kilitlenmiştir. Kullanıcı açık onayı verildiğinde MODEL-02 aşağıdaki sırayla başlatılabilir:

1. **`DR-P1` (Kuraklık — Ulusal 81 İl & 115 Havza, Öncelik #1):**
   - `SPI V2`, `SPEI V2`, `SSMI V2`, `SRI V3` (`8.258` hücre, `444` ay `1989–2025`) üzerinde `1, 2, 3, 6` aylık vadelerde `Persistence` → `Seasonal Climatology` → `AR/ARIMA` (yerel CPU) ve isteğe bağlı hafif `LightGBM` (güvenli sürüm, `CVE` kontrolü zorunlu).
   - Fold-specific training-only fit (`1991–2015` train / `2016–2020` val / `2021–2025` bağımsız test; embargo $\max(L, k-1)$).
2. **`EQ-P1` & `EQ-P2` (Deprem — Katalog Tamlığı & Artçı Olasılığı, Öncelik #2):**
   - `103.832` kanonik olayda $M_c$ & bölgesel $b$-değeri (Tinti-Mulargia MLE) + `15` artçı dizisinde (`6.656` üye) sabit-başlangıçlı ileriye dönük `Homojen Poisson → Omori-Utsu → Zamansal ETAS` değerlendirmesi (yerel CPU).
3. **`LS-P1` (Heyelan — Yalnızca Rize Pilotu, Öncelik #3):**
   - `2.332,77 km²` Rize yamaç birimleri + `1.211` Zenodo poligonu üzerinde 5-katlı `5 km` mekânsal blok CV ile **PU-learning** (`Eğim-only → Frequency Ratio → Logistic Regression (PU) → Random Forest`). `negative_label_count = 0` korunur; ulusal kapsam iddia edilmez.
4. **`TS-P1` & `TS-P2` (Tsunami — Analitik Kaynak & 2B LSWE Açık Deniz, Öncelik #4):**
   - `90` USGS $M\ge 6$ + 2017/2020 moment tensörleri ile Okada sonlu-fay duyarlılık kütüphanesi ve 2017/2020 çok-istasyonlu mareograf varış süresi doğrulaması.
5. **`AV-P1` (Çığ — Yalnızca Topografik PRA Duyarlılık Analizi, Kural Tabanlı):**
   - `643` PRA poligonunda parametre duyarlılık analizi (denetimli ML `AV-P2` hâlâ `LABEL_INSUFFICIENT`).

---

## 2. MODEL-02 İçin Beklemede / Engelli Olan Ürünler

- **Orman Yangını `WF-P1` (`PENDING_WILDFIRE_DATASET`):** Yalnızca bağımsız Kaggle `WF-DATASET-R2` QA çıktısı doğrulandığında açılır.
- **Meteoroloji `MET-P1` (`TEMPORAL_SUPPORT_INSUFFICIENT`):** `105/105` ulusal günlük ERA5 paketi tamamlanmadan ulusal klimatoloji baseline'ı dondurulmaz.
- **Meteoroloji `MET-P2` & Kuraklık `DR-P2` (`DATA_COMPLETION_REQUIRED`):** `71` il NOAA ISD + çok-mevsimli GEFS ve `C3S SEAS5/SEAS5.1` edinimi gerekir.
- **Ulusal DEM Bağımlı Ürünler (`FL-P1`, `LS-P2`, `AV-P1` ulusal):** Eksik `55` GLO-30 paftası (`~1,44 GiB`) için kullanıcı onayı beklenir.
- **Fiziksel / Etiket / Lisans Engelli Ürünler:** `FL-P2/P3/P4`, `LS-P3/P4`, `MET-P3/P4/P5`, `AV-P2/P3/P4`, `TS-P3/P4`, `EQ-P5/P6`, `WF-P2/P3`.

---

## 3. MODEL-02 Başlangıç Ön Koşulları & Güvenlik Kapıları

1. Kullanıcıdan **MODEL-02 açık başlangıç onayı** ve hangi ürünlerin eğitileceğinin seçimi.
2. Ana API `.venv`'ini kirletmeden izole ML araştırma ortamı (`scipy`, `scikit-learn`, `statsmodels`, güvenlik açığı olmayan güncel `lightgbm`/`xgboost`).
3. `artifact_registry.py` içindeki `drought_spi_national_v2_params_npz` yolunun `era5_land_prcp_1991_2020_v2_fitted_parameters.npz` olarak güncellenmesi.
4. `MODEL_00_VALIDATION_PROTOCOL.md` kapılarının (Baseline Beat Gate, Training-Only Fit, Strict As-Of, Kalibrasyon/Belirsizlik, `forecast_active=false`, `official_warning=false`) kod düzeyinde zorunlu tutulması.
