# AFET360 — ML Özellik Grupları ve Veri Kaynağı Bağımlılık Matrisi

**Faz:** `WF-4A-PARALLEL-ACQUISITION-AUDIT`  
**Tarih:** 6 Aralık 2026  
**Uyumluluk Referansı:** `docs/research/WILDFIRE_RESEARCH_PROTOCOL.md`, `docs/research/FEATURE_REGISTRY.md`, `docs/WILDFIRE_LEAKAGE_PREVENTION.md` ve dondurulmuş Wildfire ML Hazırlık Kapsamı (`WF-4B-PREP`, `WF-4C-PREP`, `WF-4D-PREP` — `ML_PREPARATION_FREEZE`, salt okunur denetim).  
**Not:** `AFET360-WildfireML` çalışma ağacına dokunulmamış, gerçek model eğitimi başlatılmamıştır.

---

## 1. Dondurulmuş ML Hazırlık Çerçevesi ve Korunan Bilimsel Kısıtlar

- **Hazırlık Kapsamı:** `46` özellik · `7` özellik grubu · `24 / 48 / 72` saat tahmin ufukları · yalnızca eğitim setinde (train-only) ön işleme/ölçekleme · mekânsal ve zamansal dışarıda tutma (spatial & temporal holdout) · `model-selection / calibration / threshold / test` bölmeleri · bilimsel kapsama kapıları.
- **Zorunlu Bilimsel Kısıtlar (Değiştirilemez):**
  1. Muğla araştırma AOI (`mugla-research:v1`), `10 km` primary (`229` hücre) ve `5 km` sensitivity (`813` hücre) gridi (`EPSG:32635`).
  2. Kaynak bazlı zamansal geçerlilik (statik 2021 WorldCover 2018–2020'ye geriye dönük sızdırılmaz; `composite_end_utc > issue_time` olan NDVI kullanılmaz).
  3. Sıfır gelecek sızıntısı (no future leakage).
  4. `UNKNOWN` gözlem kapsamı asla negatif etiket (`0`) sayılmaz.
  5. FIRMS tespitleri tekil fiziksel yangın olayı değildir.
  6. Eksik VIIRS coverage gerçek negatif etiket üretimini engeller (`real_dataset_build = NOT_STARTED`).
  7. Sentetik fixture sonuçları bilimsel bulgu değildir.

---

## 2. Veri Kaynağı × ML Özellik Grubu Bağımlılık Matrisi

| Veri Kaynağı | İlişkili Özellik Grupları (7 Grup) ve Etiket / Hedef Rolü | Durum Sınıfı | Güncel Tamamlanma | Gerçek ML Dataset İçin Engel mi? |
| --- | --- | --- | --- | --- |
| **1. FIRMS VIIRS Standard (`SNPP/N20/N21`)** | **Hedef (Pozitif Küme)** + **Grup 6: Tarihsel Tespit Yoğunluğu** (`historical_detection_density`, lag/exposure) | **ALREADY_COMPLETED** (`MANDATORY_BEFORE_REAL_DATASET_BUILD`) | `1.360/1.360` (%100) | Hayır (hazır) |
| **2. VIIRS Observation Coverage (`14IMG` + `03IMG`)** | **Üçlü Etiketleme (`OBSERVED_NEGATIVE` vs `UNKNOWN`)** + **Grup 7: Gözlem Kapsamı & Kalite/Eksiklik Bayrakları** (geçmiş swath kapsamı) | **ACQUISITION_IN_PROGRESS** (`MANDATORY_BEFORE_REAL_DATASET_BUILD`) | Colab `USER_MANAGED` (yerel `14` pilot) | **EVET — Birincil engel** (negatif etiket üretimi kilitli) |
| **3. Open-Meteo ERA5 (`0,25°`, 11 değ.)** | **Grup 1: Atmosferik Meteoroloji & Kuraklık/FWI Tabanı** (`t2m`, `rh2m`, `d2m`, `precip`, `wind`, `gust`, `pressure`, `radiation`, FWI, VPD, drought lags) | **PARTIAL_NEAR_COMPLETE** (`MANDATORY_BEFORE_REAL_DATASET_BUILD`) | `37/40` batch (%92,5; 3 batch kaldı) | Kısa engel (~1–2 dk'da kapanır) |
| **4. CDS ERA5-Land (`0,1°`, 9 değ.)** | **Grup 1 & 2: Yüksek Çözünürlüklü Kara Meteorolojisi & Toprak Nemi/Sıcaklığı** (`swvl1`, `swvl2`, `stl1`, `0,1°` `t2m`/`d2m`/`u10`/`v10`/`tp`/`ssrd`) | **PARTIAL_RESUMABLE** (`MANDATORY_BEFORE_REAL_DATASET_BUILD` — 2021–2025 için; 2018–2020 bağlam) | `10/96` ay (`59` ay 2021–2025'te kaldı) | **EVET** (0,1° toprak nemi & kara meteorolojisi için gerekli) |
| **5. NOAA GFS `0.25°` (`f012/30/54/78`)** | **Grup 1B: Arşivlenmiş NWP Tahmin Özellikleri** (`24/48/72s` ufuk tahminleri — **H5 / Forecast-vs-Reanalysis Hipotezi**) | **PARTIAL_RESUMABLE + MISSING_PROVENANCE** (`MANDATORY_FOR_SPECIFIC_HYPOTHESIS`, `strict_as_of=0`) | `6/990` gün (`984` gün kaldı) | **H5 / retrospektif NWP deneyleri için zorunlu**; katı `as-of` kanıtı yok (`MISSING_PROVENANCE`) |
| **6. NASA VNP13A1 v002 NDVI/EVI** | **Grup 3: Dinamik Bitki Örtüsü Yeşilliği** (`ndvi`, `evi`, QA geçerli piksel oranı, mevsimsel anomali, freshness) | **PARTIAL_RESUMABLE** (`MANDATORY_BEFORE_REAL_DATASET_BUILD` — 2021–2025) | `20/240` granül (`220` kaldı) | **EVET** (2021–2025 zamanla değişen bitki örtüsü için zorunlu) |
| **7. Copernicus DEM GLO-30** | **Grup 4: Statik Topografya** (`elevation`, `slope`, `aspect` sin/cos, pürüzlülük) | **ALREADY_COMPLETED** (`MANDATORY_BEFORE_REAL_DATASET_BUILD`) | `1.042/1.042` hücre (%100) | Hayır (hazır) |
| **8. ESA WorldCover 2021 (`v200`)** | **Grup 5: Statik Arazi Örtüsü & Kara/Deniz Maskesi** (sınıf oranları, orman/çalı/tarım/yerleşim) | **ALREADY_COMPLETED** (`MANDATORY_BEFORE_REAL_DATASET_BUILD`, 2018–2020 için `SCIENTIFICALLY_INCOMPATIBLE` as-of) | `1.042/1.042` hücre (%100) | Hayır (2021+ hazır; 2018–2020 için statik sınırlama belgeli) |
| **9. Copernicus EFFIS Burned Areas** | **Bağımsız Çapraz Doğrulama** (model özelliği veya hedefi değildir) | **ALREADY_COMPLETED** (`OPTIONAL_SENSITIVITY_INPUT`) | `156/156` poligon (%100) | Hayır (hazır) |
| *(Türetilmiş)* **Takvim / Ufuk / Lineage** | **Grup 7: Mevsimsellik, Ufuk ve Tazelik** (`day_of_year` sin/cos, `forecast_horizon` 24/48/72, `data_freshness`, `missingness_flags`) | **DERIVED_DETERMINISTIC** | Kodda tanımlı | Ek indirme gerektirmez |

---

## 3. Gereksiz İndirmeleri Önleyen İzlenebilirlik Kuralları

1. **GEFS Ensemble (`noaa-gefs-pds`) Hariç:** Mevcut 46-özellikli sözleşme ve `pkg-02` kapsamı yalnızca deterministik GFS 0.25° (`Seçenek G1`, 990 gün) gerektirir; GEFS indirilmez.
2. **GFS Tüm Yıl (Seçenek G2, 1.826 gün / 24,50 GiB) Hariç:** Birincil yangın sezonu (Mayıs–Ekim, 920 gün) + kış kontrolü (Şubat 15–28, 70 gün) = `990` gün (`13,29 GiB <= 20 GiB`) VIIRS coverage kapsamıyla birebir hizalıdır; kapsam dışı günler indirilmez.
3. **VNP13A1 2018–2020 Hariç:** Birincil çok yıllı modelleme dönemi (`2021–2025`, GFS + VIIRS coverage ile hizalı) için `240` granül yeterlidir; 2018–2020 NDVI indirilmez.
4. **Tamamlanmış 4 Kaynak Tekrar İndirilmez:** FIRMS (`1.360`), EFFIS (`156`), ESA WorldCover 2021 ve Copernicus DEM GLO-30 `%100` tamamlanmıştır.
