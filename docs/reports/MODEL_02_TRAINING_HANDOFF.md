# AFET360 — MODEL-02 Eğitim Devir Belgesi (Training Handoff — MODEL-01R Güncel)

**Tarih:** 30 Aralık 2026  
**Hazırlayan Aşama:** `MODEL-01R` (`antigravity/model01-national-shared-data`, PR #73)  
**Hedef Sonraki Faz:** **`MODEL-02`** (**`NOT_STARTED`** — Kullanıcı açık onayı olmadan hiçbir model eğitimi başlatılmaz)

---

## 1. MODEL-02 Eğitim Başlangıcına Hazır Bilimsel Ürünler (`0 B` Ek Transfer)

Kullanıcı açık onayı verildiğinde MODEL-02 aşağıdaki sırayla, türler karıştırılmadan başlatılabilir:

1. **`DR-P1` (Kuraklık — Ulusal 81 İl & 115 Havza, `STATISTICAL_BASELINE`, Öncelik #1):**
   - `SPI V2`, `SPEI V2`, `SSMI V2`, `SRI V3` (`8.258` hücre, `444` ay `1989–2025`) üzerinde `1, 2, 3, 6` aylık vadelerde `Persistence` → `Seasonal Climatology` → `AR/ARIMA` (yerel CPU) ve isteğe bağlı güvenlik denetimli hafif ML.
   - Fold-specific training-only fit (`1991–2015` train / `2016–2020` val / `2021–2025` test; embargo $\max(L, k-1)$).
2. **`EQ-P1` & `EQ-P2` (Deprem — Katalog Tamlığı & Artçı Olasılığı, `STATISTICAL_BASELINE`, Öncelik #2):**
   - `103.832` kanonik olayda $M_c$ & bölgesel $b$-değeri (Tinti-Mulargia MLE) + `15` artçı dizisinde (`6.656` üye) sabit-başlangıçlı ileriye dönük `Homojen Poisson → Omori-Utsu → Zamansal ETAS` değerlendirmesi.
   - **Değişmez Sınır:** Kesin zaman/konum/büyüklük deprem tahmini (`EQ-P5/P6`) kesinlikle geliştirilmez.
3. **`LS-P1` (Heyelan — Yalnızca Rize Pilotu, `MACHINE_LEARNING` PU-Learning, Öncelik #3):**
   - `2.332,77 km²` Rize yamaç birimleri + `1.211` Zenodo poligonu üzerinde 5-katlı `5 km` mekânsal blok CV ile **PU-learning** (`Slope-only → Frequency Ratio → PU Logistic Regression → Random Forest`). `negative_label_count = 0` korunur.
4. **`TS-P1` & `TS-P2` (Tsunami — Analitik Kaynak & 2B LSWE Açık Deniz, `PHYSICAL_MODEL`, Öncelik #4):**
   - `90` USGS $M\ge 6$ + 2017/2020 moment tensörleri ile Okada sonlu-fay duyarlılık kütüphanesi ve 2017/2020 çok-istasyonlu mareograf varış süresi doğrulaması (`TS-P3` su basması engelli kalır).
5. **`AV-P1` (Çığ — Yalnızca Topografik PRA Duyarlılık Analizi, `PHYSICAL_RULE_BASED`, Öncelik #5):**
   - `643` PRA poligonunda parametre duyarlılık analizi (`AV-P2/P3` denetimli ML `LABEL_INSUFFICIENT`).

---

## 2. Koşullu Hazır / Veri Tamamlama Bekleyen Ürünler

- **Orman Yangını `WF-P1` (`REVIEW_REQUIRED_WITH_LIMITATIONS` — Muğla Pilotu):**
  - Kullanıcı tarafından sağlanan `WF-DATASET-R3` Kaggle çıktısı (`8.189/8.189` VIIRS çifti, `36/36` partisyon, `227.168` örnek, `595` pozitif / `156.835` negatif / `69.738` hariç, `439` olay grubu, `0` temporal/event/spatial sızıntı) envantere eklendi.
  - **MODEL-02 Eğitim Ön Koşulları:** (1) Drive dosyalarının bağımsız SHA-256 doğrulaması, (2) `%0,378` sınıf dengesizliğine uygun `PR-AUC`/kalibrasyon protokolü, (3) Muğla pilot sınırının, eksik VCI/VHI & çok yıllı NWP notlarının korunması, (4) LightGBM güvenlik engelinin kaldırılmaması (`scikit-learn` / güvenli sürümler).
- **Meteoroloji `MET-P1` (`PENDING_ERA5_COMPLETION`):**
  - `3/3` smoke + `2/105` ulusal ERA5 (`era5_tr_tmax_1991`, `era5_tr_tmin_1991`, `Tmax>=Tmin` `778.545/778.545` `0` ihlal) doğrulandı; `era5_tr_prcp_1991` (`27df0cb6-2b05-4001-bacf-3d27020e20d7`) CDS kuyruğunda. `105/105` tamamlanmadan `COMPLETE` veya ulusal baseline freeze yapılmaz.
- **Ulusal DEM Durumu (`MODEL-01R-FINAL` Güncel):**
  - `114/118` (`%96,61`) doğrulanmış kamu GLO-30 paftası (`76/81` tam kapsamlı il, `5/81` kısmi kapsamlı il, `0/81` paftasız il) tamamlandı; `4` sınır paftası (`N39E044`, `N40E043`, `N40E044`, `N41E043`) upstream `404` açık sınırlama olarak kaydedildi (GLO-90 fallback yok).
- **Diğer Engelli Ürünler:** `FL-P1..P3`, `LS-P2/P3`, `MET-P2`, `DR-P2/P3`, `AV-P2/P3`, `TS-P3`, `WF-P2/P3`.

---

## 3. MODEL-02 Başlangıç Ön Koşulları & Değişmez Güvenlik Kapıları

1. Kullanıcıdan **MODEL-02 açık başlangıç onayı** ve hedef ürün seçimi.
2. Ana API `.venv`'ini kirletmeden izole ML araştırma ortamı (`scipy`, `scikit-learn`, `statsmodels`, zafiyetsiz güncel kütüphaneler — LightGBM güvenlik engeli gevşetilmez).
3. `MODEL_00_VALIDATION_PROTOCOL.md` kapılarının (Baseline Beat Gate, Training-Only Fit, Strict As-Of, Kalibrasyon/Belirsizlik, `forecast_active=false`, `official_warning=false`) kod düzeyinde zorunlu tutulması.
4. Mevcut PR #69 (Wildfire), PR #73 (MODEL-01R), kalıcı kullanıcı DB'leri ve `apps/web/` bütünlüğünün korunması.
