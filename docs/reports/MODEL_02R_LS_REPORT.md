# AFET360 — MODEL-02R-LS: Gerçek Heyelan Duyarlılık Modeli (Rize Pilotu, Positive-Unlabeled)

- **Tarih:** 30 Aralık 2026
- **Ajan:** Google Antigravity
- **Dal / PR:** `antigravity/model02-multihazard-kaggle-training` (PR #74 · başlangıç checkpoint `f97f2c617efbac63aa8ce9ccdff8c51ad76a3a2b`)
- **Bilimsel & Operasyonel Sınırlar:** `forecast_active=false` · `official_warning=false` · `calibration_status=NOT_CALIBRATED` · `negative_label_count=0` · `lightgbm_blocked=true` · `new_bulk_acquisition_bytes=0 B` · `raw_viirs_redownload=0 B` · `new_dem_download_bytes=0 B` · `apps/web/=0` · `migration=0` · `main_merge=0` · Kapsam: **Yalnızca Rize pilotu** (ulusal Türkiye heyelan yeterliliği iddia edilmez).
- **Korunan Önceki Modeller (Değiştirilmedi, Tekrarlanmadı):**
  - `DR-P1`: Kaggle ulusal toplulaştırılmış SPI-3 araştırma modeli (`dr-p1-20261230T113914Z-a872cc2f`)
  - `WF-P1`: Kaggle Muğla Random Forest araştırma modeli (`wf-p1-20261230T131038Z-33e26050`)
  - `EQ-P1/P2`: Yerel istatistiksel araştırma çalışması (`eq-p1-p2-20261230T140924Z-7172faa3`)

---

## 1. Gerçek Heyelan Verisi Denetimi, Lisans ve CRS Doğrulaması

Mevcut yerel Rize LS-3/LS-4 pilot arşivleri (`AFET360/.local/landslide/`) salt okunur incelendi ve tüm kaynakların bağımsız streaming SHA-256 değerleri doğrulandı:

| Doğrulanan Kaynak | Boyut (Byte) | Lisans / Hak Durumu | Bağımsız SHA-256 |
| --- | ---: | --- | --- |
| `rize_pilot_slope_units_v1.geojson` | `28.360.467` | Copernicus DEM Lisansı (türetilmiş aday yamaç birimleri) | `436a6ea04092aebb7fa0e68bec1a973d06f3d13187ee2a815d8534f4a5c00144` |
| `rize_pilot_footprint_enrichment_v1.json` | `2.300.847` | CC BY 4.0 + Copernicus DEM Lisansı | `67cb80e448e2ef280984f3e222541f2d693473ab8115df17f8fc5a400020d89f` |
| `rize_pilot_pipeline_manifest.json` | `29.770` | Copernicus DEM Lisansı | `f594813b65c65d383a8e7caaa9cf97471c39089dc22dd3a2c0fb6ae0a637e623` |
| `Turkiye_Eastern_Black_Sea_LSE_Database.zip` (Zenodo `15017591`) | `5.677.777` | `CC BY 4.0` (Çömert et al., 2025) | `bfb098e9b6b5059320ae76c45bbf198132d8cbfe5c8a1b6b643ff2254d39239c` |
| `soilgrids_manifest.json` (ISRIC SoilGrids 2.0 250 m) | `5.193` | `CC BY 4.0` | `6a9e891c32ca54f365fa8bc189ab9fd3f9942dcfab5cfe8aeb981e096aad8983` |
| `ls4_meteorological_manifest.json` (Open-Meteo ERA5) | `21.581` | `CC BY 4.0` | `b514d1b0d78ec8546a51a1a9a3b8c32153d3a9ec22a646996a97b032e267157a` |

- **Kısıtlı Kaynaklar (Fail-Closed Dışlandı):** MTA, AFAD, MGM MEVBİS, Kahramanmaraş (`18532071`, `17662343`), NASA COOLR (`0 B` indirme).
- **Yürütme Ortamı Kararı:** Tüm aktif kaynaklar açık lisanslı (`CC BY 4.0` / Copernicus DEM) olmakla birlikte, veri boyutu (`718.853 B`, `4.430 × 29`) ve CPU maliyeti (`61,406 s`, **`59,875 MiB` Peak RSS `<< 2 GiB`**) yerel yürütme için tamamen uygun olduğundan gerçek LS-P1 çalışması **izole yerel CPU ortamında (`<= 2` CPU thread, `0 B` bulut aktarımı)** tamamlanmıştır.

### Benzersiz Yamaç Birimi, Heyelan İzleri, CRS ve Özellik Doluluk Denetimi

- **Yamaç Birimleri (`rize_pilot_slope_units_v1.geojson`):** **`4.430`** benzersiz `unit_id` (`0` tekrarlı kimlik, `0` geçersiz geometri; `3.998` `MultiPolygon` + `432` `Polygon`). Kaynak CRS `EPSG:4326`, analiz CRS **`EPSG:32637`** (`50,81 km × 44,26 km`).
- **Heyelan İzleri (`1.211` DEM kapsamındaki iz → `1.204` yamaç birimiyle kesişen iz):**
  - Epizot dağılımı: `Kaptanpasa_2015`: `67`, `Kaptanpasa_2017`: `1.135`, `Of`: `2` (toplam `1.204`; kalan `7` iz yarı-havza bölütlemesinde atanmamış `55.784` sınır/sliver pikseline düşer).
  - Tekilleştirme & geometri: `1.204` benzersiz WKB geometrisi (`0` birebir WKB kopyası; `10.206` toplam Zenodo poligonu içinde `11` geçersiz geometri `make_valid` ile onarıldı).
  - Çoklu yamaç birimi kesişimi: **`112`** heyelan poligonu birden fazla yamaç birimine taşar → `landslide_group_id` bağlı bileşen gruplamasıyla aynı heyelan geometrisinin birden fazla fold'a sızması kesinlikle engellendi.
- **Pozitif / Etiketsiz Ayrımı:** **`43` benzersiz pozitif yamaç birimi (`%0,97`)** + **`4.387` etiketsiz yamaç birimi** (`negative_label_count = 0`; heyelan kaydı olmayan birimler kesinlikle negatif etiketlenmedi).
- **Özellik Doluluk Oranları (`29` gerçek özellik, yerel paket `ls_p1_rize_slope_units_v1.npz` SHA-256 `03469ad36b4d49ce2eada0ee42402526bc118b275facc77f5ce3cbbfb0b66f00`):**
  - `9` yamaç birimi GeoJSON özelliği (`slope_mean/std/max`, `elevation_mean/min/max`, `relief_m`, `aspect_circular_variance`, `area_km2`): **`%100,00`** doluluk.
  - `12` 30 m arazi COG piksel-düzeyi zonal ortalaması (`tri`, `tpi`, `twi`, `spi`, `sca`, `plan_curvature`, `profile_curvature`, `relative_relief_5x5`, `drainage_distance`, `drainage_density`, `northness`, `eastness`): **`%100,00`** doluluk (`nodata=-9999` dışlandı).
  - `8` ISRIC SoilGrids 2.0 250 m toprak özelliği (`clay`, `sand`, `silt`, `bdod` `0–5 cm` & `30–60 cm`): **`%79,77`** doluluk (`<= 0` sıfır-kodlu su/eksik pikseller `NaN` kodlandı ve yalnızca eğitim fold'u içinde medyanla dolduruldu).

---

## 2. Positive-Unlabeled (PU) Varsayımları ve `5 km` Mekânsal Blok Doğrulaması

- **Sınıf Öncülü & Güvenilir Negatif Varsayımları:**
  - `negative_label_count = 0` — doğrulanmış negatif etiket yoktur; klasik negatif sınıf performansı (TNR/specificity) veya kalibre edilmiş olay olasılığı iddia edilmez.
  - Gerçek sınıf öncülü $\pi = P(y=1)$ haritalama gözlem kapsamı poligonları olmadan **bilinmemektedir** (`observed_labeled_fraction = 43 / 4430 = 0.009707`).
  - Güvenilir negatif (reliable negative) varsayımı: **`NONE_NO_PSEUDO_NEGATIVES_CREATED`** (sahte negatif üretilmez; saf P-vs-U ağırlıklı sıralama ve PU bagging kullanılır).
  - **SCAR Varsayımı İhlali (Dürüst Raporlama):** Pozitiflerin `32/43`'ü (`%74,4`, gruplama öncesi `37/43` `%86,0`) tek bir `5 km × 5 km` blokta (Kaptanpaşa vadisi) yoğunlaştığından SCAR (Selected Completely At Random) varsayımı ihlal edilmektedir; üretilen skorlar yalnızca göreli duyarlılık sıralamasıdır (`NOT_CALIBRATED`).
- **Mekânsal Blok Doğrulaması (`>= 5 km`, `80` atomik blok, `5` pozitif blok):**
  - `landslide_geometry_leakage_count = 0`, `spatial_block_leakage_count = 0`.
  - **Ayrı Mekânsal Holdout Durumu:** **`INSUFFICIENT_SPATIAL_SUPPORT_ONLY_5_POSITIVE_5KM_BLOCKS`** (yalnızca `5` pozitif `5 km` bloğu bulunduğundan `5`-katlı CV dışında 6. bir bağımsız pozitif mekânsal holdout bloğu yoktur — fail-closed raporlandı).
  - Fold pozitif dağılımı: `Fold 0: 32`, `Fold 1: 6`, `Fold 2: 2`, `Fold 3: 2`, `Fold 4: 1`. Preprocessing (`median imputation`, `z-score scaling`) yalnızca eğitim fold'unda fit edildi.

---

## 3. Resmi Yerel LS-P1 Sonuçları (`ls-p1-20261230T143047Z-b8db2e14`)

- **Durum:** `COMPLETED_RESEARCH_RUN` · **Lifecycle:** `TRAINED_RESEARCH` *(Rize pilotu araştırma artifact'ı; operasyonel veya ulusal yeterlilik iddiası yoktur)*
- **Seçilen Algoritma (5-katlı Mekânsal CV Top-%20 PU Enrichment):** **`pu_random_forest`** (`baseline_beat = true`)
- **Kaynak Kullanımı:** Duvar süresi **`61.406 s`** · Gerçek OS Peak RSS **`59.875 MiB`** (`<= 2 GiB`) · CPU thread tavanı **`2`** · `lightgbm_blocked = true`.

| Model | 5-Fold CV Top-%20 Enrichment ($\mu \pm \sigma$) | CV Top-%20 Recall | CV Top-%10 Enrichment | CV Lee–Liu Skoru | CV P-vs-U Rank AUC | Pooled OOF Top-%20 Enrichment (Recall) | Round-Trip Parity (`<=1e-6`) & SHA-256 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `slope_frequency_ratio` *(Referans)* | `1.1655 ± 1.9418` | `0.2333` | `2.3291` | `1.0278` | `0.4096` | `0.2326` (`0.0465`) | `PASS` (`0.0`) · `cdc1abb8...6278df6` |
| `pu_logistic_regression` | `1.4037 ± 1.9590` | `0.2813` | `1.9433` | `1.1650` | **`0.6995`** | `1.9767` (`0.3953`) | `PASS` (`0.0`) · `93f0bc22...20de8a2` |
| **`pu_random_forest` *(Seçilen)*** | **`1.4660 ± 1.9825`** | **`0.2938`** | **`2.4602`** | **`1.2197`** | `0.6319` | **`2.2093`** (`0.4419`) | `PASS` (`0.0`) · `ed92a776...13a1198e` |
| `pu_hist_gradient_boosting` | `1.2480 ± 1.9342` | `0.2500` | `1.6956` | `1.0625` | `0.5651` | `1.7442` (`0.3488`) | `PASS` (`0.0`) · `59ce99c3...692135` |

### Fold Bazlı Mekânsal Kararlılık (Top-%20 PU Enrichment / P-vs-U Rank AUC)

- **Fold 0 (`val_pos=32`, Kaptanpaşa çekirdeği):** FR `0.00 / 0.406` · LR `2.02 / 0.670` · **RF `2.34 / 0.687`** · HGB `1.25 / 0.572`
- **Fold 1 (`val_pos=6`, Kaptanpaşa güney/komşu):** FR `0.83 / 0.595` · **LR `4.99 / 0.946`** · **RF `4.99 / 0.957`** · HGB `4.99 / 0.946`
- **Fold 2 (`val_pos=2`, Of sınırı):** FR `0.00 / 0.051` · LR `0.00 / 0.404` · RF `0.00 / 0.532` · HGB `0.00 / 0.445`
- **Fold 3 (`val_pos=2`, Of sınırı):** FR `0.00 / 0.081` · LR `0.00 / 0.705` · RF `0.00 / 0.572` · HGB `0.00 / 0.652`
- **Fold 4 (`val_pos=1`, batı sınırı):** FR `5.00 / 0.914` · LR `0.00 / 0.772` · RF `0.00 / 0.411` · HGB `0.00 / 0.211`

> **Bilimsel Değerlendirme:** Yüksek fold-arası standart sapma (`± 1.98`), Kaptanpaşa vadisi içinde güçlü sıralama ayrışımı (`2.34×–4.99×` zenginleştirme) sağlanırken çok küçük dış-blok örneklerinde (`n=1..2`) kararlı mekânsal transferin henüz mümkün olmadığını dürüstçe kanıtlar.

### Kalıcı Yerel Artifact'lar (`.local/model02_work/`, Git Dışı)
- Seçilen Model NPZ (`pu_random_forest.model.npz`): SHA-256 `ed92a77667813373c08581a531963c710ddd60ef832f2a2b63e0928e13a1198e`
- Çalışma Raporu (`ls_p1_study_results.json`): SHA-256 `7e366d95483cfef00dfe238d28618b65eaa9dd804ca5a5d01fec0db7071243a8`
- Manifest (`artifact_manifest.json`): SHA-256 `4bd41dfd327faeed59c43760b1f90c45e53bce39c915351d5c4b9adc640c8785`
- Bilimsel Model Kartı: `.local/model02_work/experiments/ls-p1-20261230T143047Z-b8db2e14/MODEL_CARD.md`

---

## 4. Kalite Kapıları ve Test Sonuçları

| Kontrol | Sonuç | Not |
| --- | --- | --- |
| `pytest` (tüm MODEL-02 + yeni `test_model02r_ls_pu.py`) | **23 PASS, 3 SKIPPED** | Atlanan 3 test yalnızca yerel `.venv`'de `sklearn` olmaması kaynaklı WF parity testleridir. Tüm LS-P1 mekânsal blok, sıfır geometri sızıntısı, fail-closed, PU sınırları ve 4/4 round-trip testleri **PASS**. |
| `ruff check` | **PASS (`0` hata)** | Tüm MODEL-02R kodları ve testleri |
| `mypy --strict` | **PASS (`0` hata, 16 dosya)** | Tam tip güvenliği |
| Frontend (`apps/web/`) & Migration | **`0` değişiklik** | Korundu |
