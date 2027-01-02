# AFET360 — MODEL-02 Merkezi Kaggle Eğitim Mimarisi ve Devir Belgesi

**Tarih:** 30 Aralık 2026  
**Hazırlayan Aşama:** `MODEL-01R-FINAL` (`antigravity/model01-national-shared-data`, PR #73)  
**Hedef Faz:** **`MODEL-02`** (**`NOT_STARTED`** — Kullanıcı açık onayı olmadan hiçbir model eğitimi veya Kaggle oturumu başlatılmaz)  
**Değişmez Sınırlar:** `MODEL_NOT_TRAINED` · `NOT_CALIBRATED` · `forecast_active=false` · `official_warning=false` · Ham VIIRS `0 B` · Yeni GFS `0 B` · LightGBM güvenlik engeli korunur.

---

## 1. Sekiz Afet İçin Ortak ve Merkezi Eğitim Mimarisi

```mermaid
flowchart LR
    AG["Antigravity (Repo & Engine)\nKaynak kod, eğitim/doğrulama motoru,\ngüvenlik & sızıntı kapıları"] --> KG["Kaggle (CPU / GPU)\nİzole, tekrarlanabilir oturumlar\n& checkpoint yürütme"]
    GD["Google Drive (Arşiv)\nMevcut veri setleri (WF-R3),\ncheckpoint, model artifact & QA"] <--> KG
    KG --> QA["Bağımsız QA & Kalibrasyon\nSHA-256, Baseline Beat Gate,\nPR-AUC/Brier/CRPS"]
    QA --> AF["AFET360 Platformu\nSalt-okunur model sicili &\ngelecek kontrollü servis entegrasyonu"]
```

| Katman | Sorumluluk ve Sınır |
| --- | --- |
| **Antigravity** | Kanonik eğitim/değerlendirme motoru, sızıntısız split/embargo kuralları, bilimsel doğrulama kapıları, manifest şemaları, deterministik birim testleri ve güvenlik denetimi (`uv-audit`, `gitleaks`). |
| **Kaggle** | İzole CPU/GPU eğitim oturumları (`<= 12 s` / oturum), kilitli kütüphane sürümleri (zafiyetli LightGBM yok), kesintisiz checkpoint/resume. Bu fazda hiçbir Kaggle oturumu başlatılmamıştır. |
| **Google Drive** | Mevcut veri setlerinin (`WF-DATASET-R3` 227.168 örnekli Muğla arşivi değiştirilmeden), eğitim checkpoint'lerinin, eğitilmiş model artifact'larının ve QA/kalibrasyon raporlarının kalıcı arşivi. **MODEL-02 ön koşulu:** Drive üzerindeki her veri seti eğitimden önce gerçek SHA-256 ve şema doğrulamasından geçer. |
| **AFET360** | Gelecekteki onaylı entegrasyon aşamasında salt okunur model sicili, araştırma çıktısı servisleri ve belirsizlik/kalibrasyon metriklerinin sunumu (`official_warning=false`, `forecast_active=false` korunur). |

---

## 2. Model Türü Ayrımı (Kesin Kural)

Bu devir belgesinde aşağıdaki ürün sınıfları **asla** birbirine karıştırılmaz:
- **`STATISTICAL_BASELINE`** (`DR-P1`, `EQ-P1`, `EQ-P2`, `MET-P1`): İstatistiksel zaman serisi, katalog ve ekstrem değer modelleri — **makine öğrenmesi eğitimi olarak raporlanmaz**.
- **`PHYSICAL_MODEL`** (`TS-P1/P2`, `FL-P2/P3`, `TS-P3`): Fiziksel denklemler (Okada, 2B LSWE, hidrodinamik) — **makine öğrenmesi eğitimi olarak raporlanmaz**.
- **`PHYSICAL_RULE_BASED`** (`AV-P1`): Topografik kural tabanlı aday haritalama — **makine öğrenmesi eğitimi olarak raporlanmaz**.
- **`MACHINE_LEARNING`** (`LS-P1` PU-learning, `WF-P1` Muğla pilotu, ileride etiket sağlandığında `LS-P2`, `AV-P2`, `WF-P2`): Denetimli veya PU makine öğrenmesi.
- **`SCIENTIFICALLY_UNSUPPORTED`** (`EQ-P5/P6` kesin zaman/konum/büyüklük deprem tahmini): **Asla geliştirilmez**.

---

## 3. Sekiz Afet İçin Ayrı Notebook Planı, Veri Manifesti ve Doğrulama Kapıları

| Afet & Ürün | Notebook Planı (MODEL-02) | Ürün Türü | Veri Manifesti & Drive Ön Koşulu | Bilimsel Model Adayları | Donanım & Tahmini Maliyet | MODEL-02 Durumu | Zorunlu Doğrulama & Kalibrasyon Kapıları |
| --- | --- | --- | --- | --- | --- | :---: | --- |
| **1. Kuraklık — `DR-P1`** *(Öncelik #1)* | `AFET360_M02_Drought_DRP1_Baseline.ipynb` | `STATISTICAL_BASELINE` (+ opsiyonel hafif ML) | `era5_land_turkiye_spi_v2_repaired_1989_2025.npz` + `SPEI V2` + `SSMI V2` + `SRI V3` (`8.258` hücre, `444` ay, `81/81` il & `115` havza; `0 B` ek transfer) | `Persistence` → `Seasonal Climatology` → `AR/ARIMA` (isteğe bağlı güvenli `scikit-learn` HistGradientBoosting) | **Kaggle CPU** (`4 vCPU`, `16 GiB` RAM) · `~25–45 dk` · `$0` (ücretsiz kota) | **HAZIR (Ulusal)** | `1991–2015` train / `2016–2020` val / `2021–2025` test; embargo $\max(L, k-1)$; Baseline Beat Gate (`RMSE`, `MAE`, `CRPSS`, `Brier`). |
| **2. Deprem — `EQ-P1` & `EQ-P2`** *(Öncelik #2)* | `AFET360_M02_Earthquake_EQP12_Statistical.ipynb` | `STATISTICAL_BASELINE` *(ML değildir)* | `103.832` kanonik olay + `15` anaşok-artçı dizisi (`6.656` üye) + `114/118` GLO-30 DEM bağlamı (`76/81` il tam, `5/81` kısmi, `0/81` paftasız; `4` upstream 404 sınırlaması; `0 B` ek transfer) | `EQ-P1`: MaxC/MBS/Tinti-Mulargia MLE · `EQ-P2`: Homojen Poisson → Omori-Utsu → Zamansal ETAS (`EQ-P5/P6` **YASAKLI**) | **Kaggle CPU** (`2–4 vCPU`, `8 GiB` RAM) · `~15–25 dk` · `$0` | **HAZIR (`EQ-P1` Ulusal / `EQ-P2` Pilot)** | Sabit-başlangıçlı ileriye dönük pencereler, `N-test`, `S-test`, `IGPE`, olasılık kalibrasyonu. |
| **3. Heyelan — `LS-P1`** *(Öncelik #3)* | `AFET360_M02_Landslide_LSP1_Rize_PU.ipynb` | `MACHINE_LEARNING` (PU-Learning) | Rize `2.332,77 km²` yamaç birimleri + `1.211` Zenodo poligonu + GLO-30 DEM & arazi türevleri (`0 B` ek transfer; `LS-P2/P3` **ENGELLİ**) | `Slope-only` → `Frequency Ratio` → `PU Logistic Regression` → `Random Forest` (5-katlı `5 km` blok CV) | **Kaggle CPU** (`4 vCPU`, `16 GiB` RAM) · `~15–30 dk` · `$0` | **HAZIR (Yalnız Rize Pilotu)** | `negative_label_count=0` korunur; `5 km` mekânsal blok CV, PU recall/enrichment, olasılık kalibrasyonu; ulusal genelleme yasağı. |
| **4. Tsunami — `TS-P1` & `TS-P2`** *(Öncelik #4)* | `AFET360_M02_Tsunami_TSP12_Physical.ipynb` | `PHYSICAL_MODEL` *(ML değildir)* | `90` USGS $M\ge 6$, 2017/2020 MT, GEBCO `15s`, EMODnet `4` havza, `131` IOC/PSMSL, `28/28` kıyı ili DEM (`0 B`; `TS-P3` su basması **ENGELLİ**) | Okada (1985) + Tanioka-Satake + Kajiura + 2B LSWE açık deniz yayılımı | **Kaggle CPU** (`4 vCPU`, `16 GiB` RAM) · `~20–40 dk` · `$0` | **HAZIR (Açık Deniz Fiziksel Pilot)** | 2017 Bodrum-Kos & 2020 Samos-İzmir mareograf varış süresi ve polarite doğrulaması; kıyı su basması iddiası yasak. |
| **5. Çığ — `AV-P1`** *(Öncelik #5)* | `AFET360_M02_Avalanche_AVP1_PRA_Sensitivity.ipynb` | `PHYSICAL_RULE_BASED` *(ML değildir)* | `6` dağlık pilot (`643` PRA) + `114/118` kamu GLO-30 DEM (`76/81` tam, `5/81` kısmi, `0/81` paftasız; `4` upstream 404 sınırlaması; `0 B`; `AV-P2/P3` denetimli ML **ENGELLİ**) | Bühler et al. (2018) fuzzy PRA parametre duyarlılık analizi | **Kaggle CPU** (`4 vCPU`, `16 GiB` RAM) · `~15–25 dk` · `$0` | **HAZIR (Kural Tabanlı Pilot)** | Parametre duyarlılığı & mekânsal tutarlılık; empirik olasılık / uyarı iddiası yasak (`0/11` eğitilebilir olay). |
| **6. Orman Yangını — `WF-P1`** *(Koşullu)* | `AFET360_M02_Wildfire_WFP1_Mugla_Pilot.ipynb` | `MACHINE_LEARNING` | Mevcut Google Drive **`WF-DATASET-R3`** (`227.168` örnek, `595` pos / `156.835` neg / `69.738` hariç, `439` grup, `36/36` partisyon; **yeniden üretilmez, `0 B` VIIRS**). **Zorunlu ön koşul:** Drive Parquet/manifest bağımsız SHA-256 & şema doğrulaması. | `Logistic Regression` → `Random Forest` → `HistGradientBoosting` / zafiyetsiz güncel GBDT (**LightGBM güvenlik engeli kaldırılmaz**) | **Kaggle CPU veya T4 GPU** (`16 GiB` RAM, GPU opsiyonel) · `~30–60 dk` · `$0` | **KOŞULLU (`REVIEW_REQUIRED_WITH_LIMITATIONS`)** | `Train 123.372 / Val 40.986 / Test 40.986 / Spatial Holdout 21.824`, `0` temporal/event/spatial sızıntı, **`PR-AUC`**, Brier, reliability calibration (`%0,378` dengesizlik); Muğla pilot sınırı & eksik VCI/VHI/NWP korunur. |
| **7. Meteoroloji — `MET-P1` / `MET-P2`** | `AFET360_M02_Meteorology_METP1_Climatology.ipynb` | `STATISTICAL_BASELINE` / `FORECAST_POSTPROCESSING` | Günlük ERA5 ulusal arşiv (`2/105` tamamlandı, CDS `27df0cb6-2b05-4001-bacf-3d27020e20d7` kuyrukta; `105/105` tamamlanınca) + `59` GHCN + `114/118` DEM; `MET-P2` için çok yıllı ISD/GEFS gerekir | WMO/ETCCDI kantil, Zhang (2005) bootstrap, GEV/GPD (`MET-P2`: EMOS/NGR) | **Kaggle CPU** (`4 vCPU`) · `~20–30 dk` · `$0` | **HAZIR DEĞİL (ERA5 `105/105` beklenir)** | `1991–2020` fit / `2021–2025` eval, istasyon-grid sapma QA; reanaliz != operasyonel tahmin. |
| **8. Sel ve Taşkın — `FL-P1..P3`** | `AFET360_M02_Flood_Blocked_Until_Labels.ipynb` *(Şablon / Beklemede)* | `STATISTICAL_BASELINE` / `PHYSICAL_MODEL` | `114/118` kamu GLO-30 DEM mevcut (`76/81` tam, `5/81` kısmi, `4` upstream 404); **ancak** ulusal taşkın poligonları (CEMS), DSİ akım/debi ve çıplak zemin kent DTM eksiktir | Etiket ve hidrometri sağlanmadan eğitim başlatılmaz | — | **ENGELLİ (Veri & Lisans Yetersiz)** | DEM tek başına sel modeli için yeterli değildir (`DSM != DTM`). |

---

## 4. MODEL-02 Başlangıç Ön Koşulları (Kullanıcı Onayı Bekler)

1. **Kullanıcı açık onayı** (MODEL-02 fazı ve ilk çalıştırılacak notebook/ürün seçimi).
2. **`WF-P1` için Google Drive bağımsız doğrulaması:** `WF-DATASET-R3` dosyalarının gerçek SHA-256, şema, etiket toplamı (`227.168`) ve sızıntı (`0`) kontrolü (ham VIIRS `0 B`, PR #69 dokunulmaz).
3. **Güvenlik Kapısı Koruması:** LightGBM güvenlik engeli kaldırılmaz; Kaggle ve yerel ortamlarda zafiyetli paket kurulmaz.
4. **Sıfır Yanlış Sınıflandırma:** Fiziksel simülasyon (`TS-P1/P2`), kural tabanlı PRA (`AV-P1`) ve istatistiksel baseline (`DR-P1`, `EQ-P1/P2`) çıktıları hiçbir raporda veya UI'da ML eğitimi olarak etiketlenmez.
