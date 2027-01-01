# AFET360 — MODEL-02R-FL: Sel/Taşkın Gerçek Veri Denetimi, Fiziksel Hidrolojik Araştırma ve 8-Afet Hazırlık Matrisi

- **Tarih:** 1 Ocak 2027
- **Dal / PR:** `antigravity/model02-multihazard-kaggle-training` (PR #74 · mevcut `AFET360-Model-02` worktree'si)
- **FL-P1..P4 Kapısı:** **`OPERATIONAL_BLOCKED`** *(denetimli ML eğitimi ve hidrolik su basması simülasyonu kesin olarak engellidir; `supervised_training_permitted=false`)*
- **Ayrıştırılmış Fiziksel/Morfometrik Araştırma Run ID:** `fl-hydro-research-20270101T122412Z-e6710f25` (`FL_HYDROLOGICAL_TERRAIN_RESEARCH_ARTIFACT` — `FL-P1` ML modeli değildir)
- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · `NOT_CALIBRATED` · `forecast_active=false` · `official_warning=false` · `validated_inundation_prediction=false` · `lightgbm_blocked=true`

---

## 1. Önceki Yedi Afet Çalışmasının Korunması

`DR-P1`, `WF-P1`, `EQ-P1/P2`, `LS-P1`, `TS-P1/P2`, `AV-P1` ve ayrıştırılmış meteoroloji istasyon pilotu (`met-station-pilot-20270101T120906Z-e733eb82`: 6 istasyon, AR Seasonal Ridge `TMAX RMSE=2.6259 °C`, `PRCP RMSE=5.3098 mm`, `CSI=0.3530`, `BSS=0.1567`, parity `0.0`) ile ulusal `MET-P1` engeli değiştirilmeden korunmuştur.

---

## 2. Salt Okunur Sel/Taşkın Arşiv Denetimi ve Bağımsız SHA-256 Kanıtları

| Arşiv Dosyası | Boyut (B) | Lisans / Kaynak | Bağımsız SHA-256 |
| --- | ---: | --- | --- |
| `fl1_summary.json` | 2.040 | HydroSHEDS Academic + geoBoundaries CC BY 4.0 + Copernicus DEM | `3485673dc1f37ca441d179f9bf6bdec5c032a52ccf2abbe0f74087cfdf12d3ae` |
| `hydrobasins_l6_index.json` | 118.759 | HydroSHEDS Academic/Research Licence | `e0f11926de8d6e74029d68b497d7ca33ba08e32a85d1c8eb304e44bc5575b9e0` |
| `terrain_assets_manifest.json` | 37.007 | Copernicus DEM Licence | `5ef7f3ee10715bad0b379f5d03ca7490fb2608c49622d2da2ebb572004ca1b7e` |
| `fl2b_real_catalog_summary.json` | 6.583 | DFO v0.9.0 (Lisans Belirsiz/Engelli) + CEMS Rapid Mapping | `638b46e4787861899bda6b8b55e8f48e4b4524db22f7f064a8a0803d488a9979` |
| `fl3r_analysis_output.json` | 10.427 | AFET360 FL-3R Bilimsel Yeterlilik Denetimi | `017df5496609146138d3cc68d5a68ea586c0838312814d8b7797efdaeb0a80fb` |

### Gerçek Sayı ve Kapsam Muhasebesi
- **HydroSHEDS Hidrografya (FL-1):** `81` il (`780.043,46 km²`), **`239` HydroBASINS L6** (`0` döngü, `0` eksik mansap, `121` sınır aşan bağlam, `33` kıyı, `46` kapalı havza), **`2.416` HydroBASINS L8**, **`49.900` HydroRIVERS akarsu kolu** (`12.425` Strahler ≥ 3, `226.429,07 km`), `4` FL-1 pilot havzasında `28` türetilmiş 30 m DSM arazi katmanı.
- **DFO & CEMS Tarihsel Envanter (FL-2B/2C, `1988–2023`):** `63` kaynak kaydı (`0` sentetik):
  - **`61` DFO kaydı:** Lisans belirsizliği (`Zenodo CC-BY-4.0` vs `LICENSE.txt CC0-1.0`) nedeniyle `dry_run_license_blocked = 61` / reddedilmiş ve tamamı `COARSE_REGION_POLYGON` (`%0` kesin ayak izi).
  - **`2` CEMS aktivasyonu (`6` ürün):** `APPROXIMATE_POINT`, olay başlangıç zamanı eksik (`cems_event_time_missing_count = 2`).
  - **`1` çözülmemiş çapraz kaynak mükerreri** (`DFO-4764 / EMSR364` → `UNRESOLVED_MANUAL_REVIEW`).
- **Eksik Hidrolojik Veriler:** `0` GloFAS akım serisi, `0` DSİ akım/debi gözlem istasyonu, `0` doğrulanmış negatif etiket, `0` çıplak zemin kentsel DTM (Copernicus GLO-30 30 m DSM'dir).
- **FL-3R Yeterlilik Kapısı:** **`5 / 5` engelleyici kriter karşılanmamıştır** (`FL3-ADEQ-01..05` FAIL; `supervised_training_permitted = false`).

---

## 3. Sel Ürünlerinin Ayrı Değerlendirmesi

| Ürün | Durum | Gerekçe |
| --- | --- | --- |
| **`FL-P1` Statik Taşkın Duyarlılığı (ML)** | **`OPERATIONAL_BLOCKED`** | `0` onaylı kanonik olay, `0` doğrulanmış negatif, `61` DFO lisans engelli & kaba poligon. |
| **`FL-P2` Dinamik Taşkın Oluşumu (ML)** | **`OPERATIONAL_BLOCKED`** | Olay zamanına hizalı günlük ERA5 (`4/105`) ve CEMS olay başlangıç saatleri eksik. |
| **`FL-P3` Akım / Debi Modeli** | **`OPERATIONAL_BLOCKED`** | `0` DSİ debi istasyonu, `0` GloFAS akım arşivi. |
| **`FL-P4` Fiziksel Su Basması Simülasyonu** | **`OPERATIONAL_BLOCKED`** | 30 m DSM ≠ çıplak zemin kentsel DTM; nehir kesitleri ve pürüzlülük yok. |
| **`FL_HYDROLOGICAL_TERRAIN_RESEARCH_ARTIFACT`** | **`COMPLETED_PHYSICAL_MORPHOMETRIC_RESEARCH_ONLY`** | Yalnızca mevcut `239` HydroBASINS L6 morfometrik drenaj yoğunlaşması + `4` FL-1 HAND/TWI pilot denetimi (`FL-P1` ML değildir). |

---

## 4. Ayrıştırılmış Fiziksel/Morfometrik Hidrolojik Araştırma (`fl-hydro-research-20270101T122412Z-e6710f25`)

- **239 HydroBASINS L6 Morfometrik Drenaj Analizi:** `78` benzersiz ana havza (`main_bas`) üzerinden 5-katlı havza-gruplu kararlılık (`mean = 0,2813..0,3285`, `std = 0,0171`, `min = 0,1239`, `p50 = 0,2580`, `max = 0,8188`).
- **4 FL-1 Pilot 30 m HAND / TWI Tanıları:**
  - `pilot-01-western-black-sea` (`EPSG:32636`): `HAND p50 = 125,60 m`, `TWI p50 = 5,96` (dik dağ vadisi)
  - `pilot-02-meric-ergene` (`EPSG:32635`): `HAND p50 = 10,66 m`, `TWI p50 = 8,01` (geniş ova havzası)
  - `pilot-03-western-mediterranean` (`EPSG:32636`): `HAND p50 = 3,49 m`, `TWI p50 = 8,06`
  - `pilot-04-lower-seyhan` (`EPSG:32636`): `HAND p50 = 0,76 m`, `TWI p50 = 9,53` (düz alüvyal delta)
- **Kaynak & Parite:** `0,328 s`, gerçek OS Peak RSS **`50,094 MiB`** (`<= 2 GiB`, `<= 2` CPU thread), pickle-free NPZ round-trip **`0.0`** (`<= 1e-6`), NPZ SHA-256 `3f473626bdaa3c67ffa3c01909b28c148ae28899e1f823e6c625c42acea09608`.

---

## 5. Sekiz Afetin Güncel Bilimsel Model Yeterlilik Matrisi

| # | Afet / Ürün | Model Sınıfı | Gerçek Çalışma / Durum | Kapsam | Temel Sınır |
| :-: | --- | --- | --- | --- | --- |
| 1 | **Kuraklık (`DR-P1`)** | İstatistiksel AR/ARIMA | `TRAINED_RESEARCH` (`dr-p1-20261230T113914Z-a872cc2f`) | Ulusal toplulaştırılmış SPI-3 | 81 il ayrı model değil; SEAS5 yok |
| 2 | **Orman Yangını (`WF-P1`)** | Denetimli ML (RF) | `TRAINED_RESEARCH` (`wf-p1-20261230T131038Z-33e26050`) | Muğla pilot AOI | Ciddi sınıf dengesizliği; `NOT_CALIBRATED`; NWP yok |
| 3 | **Deprem (`EQ-P1/P2`)** | İstatistiksel Sismoloji | `TRAINED_RESEARCH` (`eq-p1-p2-20261230T140924Z-7172faa3`) | Ege & Muğla açıkları (yerel) | ISC `LOCAL_RESEARCH_ONLY`; kesin tahmin yasak |
| 4 | **Heyelan (`LS-P1`)** | PU Learning (RF) | `TRAINED_RESEARCH` (`ls-p1-20261230T143047Z-b8db2e14`) | Rize pilotu | `negative_label_count=0`; yalnız 5 pozitif 5 km blok |
| 5 | **Tsunami (`TS-P1/P2`)** | Fiziksel Okada + 2B LSWE | `PHYSICAL_MODEL_RESEARCH_ARTIFACT` (`ts-p1-p2-20261230T144814Z-9ab282d7`) | Ege / Doğu Akdeniz açık deniz | `TS-P3` inundation engelli; 8. benchmark `NOT_APPLICABLE` |
| 6 | **Çığ (`AV-P1`)** | Fiziksel Kural Tabanlı | `PHYSICAL_RULE_BASED_RESEARCH_ARTIFACT` (`av-p1-20261230T151535Z-c47a86ca`) | 6 dağlık pilot (`643` PRA) | `AV-P2/P3/P4` engelli; kar stratigrafisi yok |
| 7 | **Meteoroloji (`MET-P1` / Pilot)** | İstatistiksel & GBR | `MET-P1`: **`BLOCKED`** (`4/105` ERA5) · Pilot: `met-station-pilot-20270101T120906Z-e733eb82` | 6 uzun kayıtlı GHCN istasyonu | `105/105` ERA5 gerekli; reanaliz ≠ NWP |
| 8 | **Sel / Taşkın (`FL-P1..P4` / Hidro)** | Fiziksel Morfometrik | `FL-P1..P4`: **`OPERATIONAL_BLOCKED`** · Hidro: `fl-hydro-research-20270101T122412Z-e6710f25` | 239 HydroBASINS L6 + 4 pilot | `0` onaylı olay, `0` negatif, DSİ/GloFAS/DTM eksik |

---

## 6. Yeni Veri Edinimi İhtiyaç Listesi (Açık Kullanıcı Onayı Gerektirir)

| İhtiyaç | Önerilen Kaynak | Lisans | Tahmini Hacim | Bilimsel Gerekçe |
| --- | --- | --- | --- | --- |
| Günlük ERA5 (`101` paket) | Copernicus CDS (mevcut `run-loop`) | `CC-BY-4.0` | `~155 MiB` (mevcut `1 GiB` bütçe içinde) | Ulusal `MET-P1` ve `FL-P2` olay zamanı yağış/sıcaklık kovaryatları |
| Akım / Debi Serileri | DSİ Akım Gözlem İstasyonları / EWDS GloFAS v4 | Kurumsal izin (DSİ) / `CC-BY-4.0` (GloFAS) | `50–250 MiB` | `FL-P3` akım/debi modelleme ve doğrulama |
| Doğrulanmış Taşkın Ayak İzleri | CEMS Rapid Mapping + AFAD/DSİ resmî envanteri | Açık (CEMS) / Kurumsal izin (AFAD/DSİ) | `20–100 MiB` | `FL-P1/P2` için yüksek çözünürlüklü pozitif & doğrulanmış gözlem kapsamı |
| Çıplak Zemin Kentsel DTM | HGM / Yerel LiDAR DTM | Kurumsal izin | Pilot başına `100–500 MiB` | `FL-P4` ve `TS-P3` fiziksel su basması simülasyonu |
| Günlük Kar Paketi / Gözlem | MGM Kar Gözlem Ağı + Sahada Kar Profili | Kurumsal izin | `< 50 MiB` | `AV-P2/P3` kar stabilitesi ve çığ doğrulaması |
