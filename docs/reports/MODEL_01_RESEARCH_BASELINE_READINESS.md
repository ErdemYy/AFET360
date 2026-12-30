# AFET360 — MODEL-01C Mevcut Veri ile Bilimsel Referans Model Hazırlık Raporu

**Tarih:** 29 Aralık 2026  
**Eğitim Durumu:** **`MODEL_NOT_TRAINED`** · **`NOT_CALIBRATED`** · **`forecast_active=false`** (Bu görevde yeni makine öğrenmesi eğitimi başlatılmamıştır; tamamlanmış önceki araştırmalar gereksiz yere yeniden hesaplanmamıştır.)  
**Ek Veri Transferi:** **`0 B`** (Tüm `16/16` aktif temel artifact diskte streaming SHA-256 ile doğrulandı.)

---

## 1. Kuraklık — `DR-P1` (Ulusal 81 İl & 115 Havza — Öncelik #1)

- **Durum:** **`READY_FOR_RESEARCH_BASELINE`** (Veri hazırlığı tamamlandı; MODEL-02 eğitimi için hazır).
- **Kapsam:** `81` il ve `115` HydroBASINS EU L6 araştırma havzası (`8.613` kesişen / **`8.258`** geçerli `0,10°` kara hücresi, `%98,94` Türkiye alanı; `444` ay `1989-01..2025-12`).
- **Doğrulanan Aktif V2/V3 Artifact'lar (Superseded V1 dışlandı):**
  - `era5_land_turkiye_spi_v2_repaired_1989_2025.npz` (`73,351 MiB`, SHA-256 `2a6ab492c8c35905...`)
  - `era5_land_prcp_1991_2020_v2_fitted_parameters.npz` (`8,750 MiB`, SHA-256 `586c6d6062c140c7...`) *(Not: `artifact_registry.py` içindeki eski `drought_spi_national_v2_params_npz` yol hatası kayıt altına alındı)*
  - `era5_land_turkiye_spei_fao56_approx_v2_1989_2025.npz` (`72,544 MiB`, SHA-256 `52b6c33b2055bc6c...`)
  - `era5_land_turkiye_ssmi_rootzone_1989_2025.npz` (`8,407 MiB`, SHA-256 `6353702ac73270f3...`)
  - `drought7r_sri_full_spatial_v3_1989_2025.npz` (`75,114 MiB`, SHA-256 `85608587fa6c3048...`)
- **Referans Adaylar & Tahmin Vadeleri:** `Persistence`, `Seasonal Climatology`, `AR(p) / ARIMA` adayları; **`1`, `2`, `3` ve `6` aylık** tahmin vadeleri (`L ∈ {1, 2, 3, 6}`).
- **Fold-Specific Training-Only & Embargo Protokolü:**
  - Eğitim: `1991-01..2015-12` (dağılım/ölçekleme/AR parametreleri yalnızca eğitim katmanında fit edilir).
  - Doğrulama: `2016-01..2020-12` (embargo korunarak).
  - Bağımsız Değerlendirme: **`2021-01..2025-12`** (`0` refit sızıntısı).
  - Zorunlu Embargo: Ölçek $k \in \{1, 3, 6, 12\}$ ve vade $L \in \{1, 2, 3, 6\}$ için $\max(L, k - 1)$ ay (örn. `SPI-1` için `1/2/3/6` ay, `SPI-3` için `2/2/3/6` ay, `SPI-6` için `5/5/5/6` ay, `SPI-12` için `11` ay).

---

## 2. Deprem — `EQ-P1` & `EQ-P2`

- **Durum:** `EQ-P1`: **`READY_FOR_RESEARCH_BASELINE`** · `EQ-P2`: **`READY_FOR_LIMITED_PILOT_MODEL`**.
- **Doğrulanan Artifact'lar:**
  - `provider_records.ndjson` (`23,596 MiB`, SHA-256 `77f4fdd507f5a0e0...`, `103.832` kanonik olay — USGS/EMSC/ISC)
  - `gem_active_faults_harmonized.geojson` (`10,131 MiB`, SHA-256 `37babb516edfac22...`, `215` aktif fay)
  - `eshm20_numerical_bundle.json` (`2,663 MiB`, SHA-256 `b198e9f25eb7d7c0...`, `252` sayısal eğri)
- **Hazırlık Kapsamı:** Katalog tamlığı, tamlık büyüklüğü ($M_c$), bölgesel $b$-değeri (Tinti-Mulargia ayrık MLE), `15` bağımsız artçı dizisi (`6.656` üye), Homojen Poisson (null) → Omori-Utsu → Zamansal ETAS veri hazırlığı ve sabit başlangıçlı ileriye dönük zaman kesimleri `(t_0, t_0 + Δt]`.
- **Sınırlar:** Retrospektif katalog için `as_of_eligible=false` korunur; deterministik deprem tahmini (`EQ-P5`) yasaklı (`NOT_MODEL_READY`) ve resmî EEW (`EQ-P6`) kapsam dışıdır.

---

## 3. Heyelan — `LS-P1` (Yalnızca Rize Pilotu)

- **Durum:** **`READY_FOR_LIMITED_PILOT_MODEL`** (Ulusal genelleme yasaktır; `LS-P2` `SPATIAL_SUPPORT_INSUFFICIENT`).
- **Doğrulanan Artifact'lar:**
  - `rize_pilot_pipeline_manifest.json` (`0,028 MiB`, SHA-256 `f594813b65c65d38...`)
  - `rize_pilot_slope_units_v1.geojson` (`27,047 MiB`, SHA-256 `436a6ea04092aebb...`, `2.332,77 km²`, `EPSG:32637`)
  - `rize_pilot_footprint_enrichment_v1.json` (`2,194 MiB`, SHA-256 `67cb80e448e2ef28...`, `1.211` Zenodo poligonu)
- **PU-Learning & Mekânsal Blok Protokolü:** Doğrulanmış negatif etiket sayısı **`0`** (`verified_negative_labels=0`). Envanter dışındaki yamaç birimleri asla kesin `y = 0` olarak etiketlenmez; **Pozitif-Unlabeled (PU)** öğrenme protokolü ve yamaç birimini bölmeyen **5-katlı `5 km` mekânsal blok / alt-havza CV** zorunludur. Güvenli LightGBM sürüm kuralı korunur.

---

## 4. Çığ — `AV-P1` (Topografik PRA Pilotu)

- **Durum:** **`READY_FOR_LIMITED_PILOT_MODEL`** (`AV-P2` denetimli ML **`LABEL_INSUFFICIENT`**).
- **Doğrulanan Artifact'lar:**
  - `av4r_pra_susceptibility_summary.json` (`10,086 MiB`, SHA-256 `5dbc896b8795f212...`, `643` topografik PRA adayı, `6` dağlık pilot = `%14,48` TR)
  - `av8r_v2_model_verification_summary.json` (`0,053 MiB`, SHA-256 `ac9289d9f6dc6f9a...`)
- **Kritik Bilimsel Ayrım:** `643` PRA poligonu yalnızca topografik potansiyel başlangıç alanı adayıdır (`PRA_IS_RESEARCH_CANDIDATE_ONLY`). Gözlenen `11` tarihsel çığ olayından **`0/11`**'i denetimli ML eğitimi için uygundur. Empirik başlangıç/yayılım gözlemi olmadan duyarlılık/kalibrasyon iddiası yapılmaz.

---

## 5. Tsunami — `TS-P1` & `TS-P2`

- **Durum:** `TS-P1`: **`READY_FOR_RESEARCH_BASELINE`** · `TS-P2`: **`READY_FOR_LIMITED_PILOT_MODEL`** (`TS-P3` su basması **`PHYSICAL_INPUTS_INSUFFICIENT`**).
- **Doğrulanan Artifact'lar:**
  - `ts2_sea_level_stations.json` (`0,068 MiB`, SHA-256 `872d3f5d393760da...`, `131` IOC/PSMSL istasyonu)
  - `ts3_fault_scenarios.json` (`0,002 MiB`, SHA-256 `a36a13369c82e052...`, `90` USGS $M\ge 6$ + 2017/2020 moment tensörleri)
  - `ts4_pilot_propagation_runs.json` (`0,012 MiB`, SHA-256 `6271bcacfa3362a5...`, `5` GEBCO 2B LSWE açık deniz pilotu)
- **Doğrulama & Datum Engelleri:** 2020 Samos varış süresi karşılaştırması yalnızca `n=3` istasyonludur (`MAE = 16,33 dk`); 2017 Bodrum-Kos ve 2020 Samos için çok-istasyonlu bağımsız mareograf dalga formu doğrulaması gerekir. `TS-P3` kıyı su basması için `EGM2008`–`MSL/LAT` dikey datum uzlaştırması ve `<= 1–5 m` LiDAR DTM zorunludur.

---

## 6. Orman Yangını İzolasyonu — `WF-P1`

- **Durum:** **`PENDING_WILDFIRE_DATASET`** (değiştirilmedi).
- PR #69, Google Drive üretim arşivi, önceki audit kanıtları, checkpoint ve feature bundle dosyalarına **0 müdahale**; ham VIIRS yeniden indirme = **`0 B`**. Muğla (`TR-48`) pilotundan ulusal yeterlilik çıkarılmaz; `WF-P1` statüsü yalnızca doğrulanmış Kaggle `WF-DATASET-R2` QA sonucu geldiğinde güncellenir.
