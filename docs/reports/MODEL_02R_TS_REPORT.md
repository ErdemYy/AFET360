# AFET360 — MODEL-02R-TS: Gerçek Tsunami Fiziksel Modelleme ve Bilimsel Doğrulama (TS-P1 / TS-P2)

- **Tarih:** 30 Aralık 2026
- **Ajan:** Google Antigravity
- **Dal / PR:** `antigravity/model02-multihazard-kaggle-training` (PR #74 · başlangıç checkpoint `19c2390aca2ac620614363deaef1cd3eeb1e5a59`)
- **Sınıflandırma:** **`PHYSICAL_MODEL_RESEARCH_ARTIFACT`** *(Makine öğrenmesi eğitimi DEĞİLDİR)*
- **Bilimsel & Operasyonel Sınırlar:** `forecast_active=false` · `official_warning=false` · `official_tsunami_warning=false` · `calibration_status=NOT_CALIBRATED` · `validated_wave_propagation=false` · `validated_arrival_time_prediction=false` · `validated_inundation_prediction=false` · `ts_p3_inundation_blocked=true` · `vertical_datum_reconciled=false` · `new_bulk_acquisition_bytes=0 B` · `new_dem_download_bytes=0 B` · `apps/web/=0` · `migration=0` · `main_merge=0`.
- **Korunan Önceki Dört Afet Çalışması (Değiştirilmedi, Tekrarlanmadı):**
  - `DR-P1`: Kaggle ulusal toplulaştırılmış SPI-3 AR/ARIMA araştırma modeli (`dr-p1-20261230T113914Z-a872cc2f`)
  - `WF-P1`: Kaggle Muğla Random Forest araştırma modeli (`wf-p1-20261230T131038Z-33e26050`)
  - `EQ-P1/P2`: Yerel istatistiksel araştırma çalışması (`eq-p1-p2-20261230T140924Z-7172faa3`)
  - `LS-P1`: Yerel Rize PU Random Forest (`ls-p1-20261230T143047Z-b8db2e14`) — **Sınırlamalar Sicili Güncellemesi:** `scripts/afet360_training/registry.py` içinde LS-P1 için yalnızca `5` pozitif `5 km` mekânsal blok bulunduğu (`32/43` pozitif tek Kaptanpaşa bloğunda) ve 6. bağımsız mekânsal holdout'un yetersiz olduğu (`INSUFFICIENT_SPATIAL_SUPPORT_ONLY_5_POSITIVE_5KM_BLOCKS`) kalıcı olarak kaydedildi.

---

## 1. Gerçek Tsunami Veri, Lisans, Dikey Datum ve SHA-256 Denetimi

Mevcut yerel TSUNAMI-1..8 arşivleri salt okunur denetlendi ve tüm aktif dosyaların bağımsız SHA-256 değerleri doğrulandı:

| Doğrulanan Arşiv | Boyut (Byte) | Lisans / Hak | Dikey Datum / Kapsam | Bağımsız SHA-256 |
| --- | ---: | --- | --- | --- |
| `gebco_2020_20E_43E_33N_45N_15s.tif` | — | GEBCO Public Domain / Açık Atıf | `MEAN_SEA_LEVEL_MSL` (`15 arc-sec`) | `316601361ea928c2106f91374a9ebe489505d3d9062c4926e2c4ac27233383eb` |
| `emodnet_dtm_2024_aegean_izmir_coasts.tif` | `13.650.298` | EMODnet `CC BY 4.0` | `CHART_DATUM_LAT` *(GEBCO MSL'den ayrı tutulur)* | `cfa14f530a9743cc4a886936f2d5c8bee4b814f0a3ec85c55f7cd22a8d41911c` |
| `emodnet_dtm_2024_eastern_mediterranean_coasts.tif` | `16.975.052` | EMODnet `CC BY 4.0` | `CHART_DATUM_LAT` | `6e62a37b4be6778ee878a8044dc12d3c1321194ef3d270ad91da6b03f2f99adc` |
| `emodnet_dtm_2024_marmara_and_straits.tif` | `4.349.622` | EMODnet `CC BY 4.0` | `CHART_DATUM_LAT` | `a1386fdd127e43c12408ea02cf2e644c1dd2b7de48a5dbfe8343d3801e5f4079` |
| `ts1_vertical_datum_manifest.json` | `2.124` | İç Provenance Manifesti | `NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL` | `2fdccb881add0aaefe3ee6d61f97621ebc754451ed12eb3f8473449c9ba17ffb` |
| `ts3_fault_scenarios.json` | `1.919` | USGS ComCat Public Domain | `4` tarihsel düğüm düzlemi (Samos NP1/NP2, Bodrum NP1/NP2) | `a36a13369c82e05264a7f1228c1a492e112cb884c957115a7693332f3ab539cc` |
| `ts4_pilot_propagation_runs.json` | `13.046` | İç Araştırma Artifact'ı | `MEAN_SEA_LEVEL_MSL` | `6271bcacfa3362a59c280a4d70fbcbe51e20db07aeb0b8f8042602c5bf6fb42a` |
| `ts8_verification_metrics.json` | — | Doğan et al. (2021) NHESS `CC BY 4.0` | `3` keşifsel 2020 Sisam varış gözlemi | Doğrulandı |

- **Dikey Datum & TS-P3 Engeli:** `MEAN_SEA_LEVEL_MSL` (GEBCO), `CHART_DATUM_LAT` (EMODnet), `EGM2008` (GLO-30 DSM) ve `TUDKA99` (HGM TUDES `BLOCKED_PERMISSION_REQUIRED`) dikey datumları uzlaştırılmamıştır; **TS-P3 kıyı su basması (inundation) modeli kesinlikle çalıştırılmadı ve engeli korundu.**
- **Yürütme Ortamı Kararı:** Tüm girdiler yerelde mevcut ve hesaplama maliyeti (`5.437 s`, `100.973 MiB` Peak RSS `<< 2 GiB`, `<= 2` CPU thread) yerel CPU için tamamen uygun olduğundan çalışma **izole yerel CPU ortamında (`0 B` bulut aktarımı, `0 B` yeni indirme)** tamamlandı.

---

## 2. TS-P1 — Fiziksel Kaynak Modeli (Okada 1985 + Kajiura 1963)

- **Sentetik Analitik Benchmarklar (`run_okada_analytical_benchmarks`):** **`5 / 5 PASS`** (gerçek tarihsel senaryolardan kesinlikle ayrı tutulur).
- **İşaret & Fiziksel Varsayım Sözleşmesi:** `uz > 0` yükselme (m), `uz < 0` çökme (m), `x=Doğu`, `y=Kuzey`, rijitlik $\mu = 3.0 \times 10^{10}\,\text{Pa}$. Ani koseismik deniz tabanı deformasyonu Kajiura (1963) su sütunu filtresi (`1 / cosh(k * H)`) ile başlangıç deniz yüzeyi deformasyonuna ($\eta_0$) dönüştürülür; ham `uz == eta0` uç değerleri ayrıca raporlanır.

| Tarihsel Senaryo | $M_w$ (Yeniden Hesaplanan) | Deniz Tabanı $u_z$ Max / Min (m) | Kajiura $\eta_0$ Max / Min (m) | Sonlu Sayı / Tutarlılık |
| --- | ---: | ---: | ---: | --- |
| `usgs_us7000c7y0_np1_nominal` (2020 Samos NP1) | `7.0000` | `+0.10137` / `-0.60064` | `+0.10102` / `-0.59712` | `all_finite=true`, $\Delta M_w = 0.0$ |
| `usgs_us7000c7y0_np2_nominal` (2020 Samos NP2) | `7.0000` | `+0.17525` / `-0.69652` | `+0.17427` / `-0.69003` | `all_finite=true`, $\Delta M_w = 0.0$ |
| `usgs_us20009ynd_np1_nominal` (2017 Bodrum NP1) | `6.6000` | `+0.02215` / `-0.28222` | `+0.02204` / `-0.28015` | `all_finite=true`, $\Delta M_w = 0.0$ |
| `usgs_us20009ynd_np2_nominal` (2017 Bodrum NP2) | `6.6000` | `+0.03491` / `-0.29718` | `+0.03469` / `-0.29470` | `all_finite=true`, $\Delta M_w = 0.0$ |

- Kaynak parametre duyarlılığı (2020 Samos NP1: derinlik $\pm 2\,\text{km}$, eğim $\pm 5^\circ$, kayma $\pm 20\%$) ve çözünürlük duyarlılığı (`dx = 2000 m, 1000 m, 500 m`) hesaplanıp çalışma JSON'una kaydedildi.

---

## 3. TS-P2 — Açık Deniz 2B LSWE Yayılımı, Yakınsama ve Keşifsel Gözlem Karşılaştırması

### 3.1 Sayısal Benchmarklar, Yakınsama ve Sınır Koşulu Denetimi (Sentetik)
- **TS-4 Yerleşik Sayısal Benchmarklar:** **`7 / 8 PASS`** (8. benchmark olan nonlineer kıyı ıslanma/kuruma yalnızca nonlineer çözücülere uygundur ve lineer LSWE için beklenen şekilde kapsam dışıdır).
- **Grid ve Zaman Adımı Yakınsama Analizi (`H = 1000 m`, `T = 180 s`, kapalı kutu `sponge=0`):**
  - `dx = 2000 m, CFL = 0.45`: `relative_mass_error = 0.0`, `peak_eta = 0.192128 m`
  - `dx = 1000 m, CFL = 0.45`: `relative_mass_error = 0.0`, `peak_eta = 0.193245 m`
  - `dx = 1000 m, CFL = 0.225`: `relative_mass_error = 0.0`, `peak_eta = 0.193979 m`
  - `dx = 500 m, CFL = 0.45`: `relative_mass_error = 0.0`, `peak_eta = 0.193935 m`
- **Yapay Yansıma (Sponge) Denetimi (`T = 600 s`):** 8-hücreli açık-sınır sünger katmanı yansıtıcı kapalı kutuya göre son durum dalga enerjisini **`%72,84`** sönümledi (`23.9418` → `6.5027`).

### 3.2 Gerçek GEBCO 2020 MSL Tarihsel Senaryo Sonuçları (`run_id = ts-p1-p2-20261230T144814Z-9ab282d7`)

| Senaryo | Grid (`ny × nx`) | `CFL_max` | Durum | Maks. Açık Deniz Genliği (m)* | Min. Anomali (m) |
| --- | --- | ---: | --- | ---: | ---: |
| `usgs_us7000c7y0_np1_nominal` (2020 Samos NP1) | `176 × 200` | `0.4064` | `CONVERGED_STABLE` | `+2.3099` | `-1.9977` |
| `usgs_us7000c7y0_np2_nominal` (2020 Samos NP2) | `176 × 200` | `0.4064` | `CONVERGED_STABLE` | `+2.5564` | `-2.4327` |
| `usgs_us20009ynd_np1_nominal` (2017 Bodrum NP1) | `112 × 160` | `0.4085` | `CONVERGED_STABLE` | `+0.5041` | `-0.5989` |
| `usgs_us20009ynd_np2_nominal` (2017 Bodrum NP2) | `112 × 160` | `0.4085` | `CONVERGED_STABLE` | `+0.6596` | `-0.7196` |

*\*Yalnızca açık deniz lineer SWE dalga genliğidir; kesinlikle kıyı run-up veya su basma derinliği değildir.*

### 3.3 Keşifsel Tarihsel Gözlem Karşılaştırması (`n = 3`, Genel Doğrulama İddia Edilmez)
- **Uyumlu varış gözlem çifti:** `3` (2020 Sisam: Sığacık `15.0 dk`, Akarca `14.0 dk`, Alaçatı `20.0 dk` — Doğan et al., 2021 görgü/CCTV).
- **Yakın-Alan Statik Deformasyon Bulgusu:** Sığacık (`eta0 = +0.0491 m`), Akarca (`eta0 = +0.0584 m`) ve Alaçatı (`eta0 = +0.0217 m`) sanal mareograf noktalarında başlangıç statik Okada deformasyonu `t=0` anında `0.01 m` eşiğini aştığından `1 cm` eşik varışı `0.0 dk` (`MAE = 16.3333 dk`) verir. Su-içi kinematik Dijkstra yolculuk süresi deniz-bağlantılı Sığacık (`12.65 dk`) ve Alaçatı (`18.72 dk`) için **`MAE = 1.815 dk`** verir (Akarca GEBCO kaba kıyı maskesinde ayrık hücre olarak dürüstçe `null` raporlanmıştır).
- **Uyumsuz Gözlemler:** Kıyı run-up (`compatible_runup_pairs = 0`) ve su basması (`compatible_inundation_pairs = 0`) açık deniz lineer LSWE çıktısıyla karşılaştırılmaz. **`n = 3` keşifsel gözlem genel bilimsel doğrulama oluşturmaz** (`validated_wave_propagation=false`, `validated_arrival_time_prediction=false`, `validated_inundation_prediction=false`).

---

## 4. Kaynak Kullanımı, Artifact SHA-256 ve Kalite Kapıları

- **Çalışma Ortamı:** İzole yerel CPU (`<= 2` thread) · **Duvar Süresi:** **`5.437 s`** · **Gerçek OS Peak RSS:** **`100.973 MiB`** (`<= 2 GiB`).
- **Kalıcı Yerel Artifact'lar (`.local/model02_work/`, `allow_pickle=False`, round-trip `max_abs_diff = 0.0`):**
  - `models/tsunami/ts-p1-p2-20261230T144814Z-9ab282d7/ts_p1_p2_physical_summary.npz` — SHA-256 `faa0241360823c65252c4965b7fae96ad6f72413607203ebf19155247b72e757`
  - `models/tsunami/ts-p1-p2-20261230T144814Z-9ab282d7/ts_p1_p2_study_results.json` — SHA-256 `30123ae5f003ac534aad9e29af0d17ceb9a00c8e28a880981c8381c533bcd9c2`
  - `experiments/ts-p1-p2-20261230T144814Z-9ab282d7/artifact_manifest.json` — SHA-256 `8b4603048b6a8729a1acfc4ea410626260e893dbc5691488bc8a74862f5e571a`
  - `experiments/ts-p1-p2-20261230T144814Z-9ab282d7/MODEL_CARD.md`
- **Kalite Kapıları:** `ruff=0`, `mypy --strict=0` (16 dosya), `pytest` `26 PASS, 3 SKIPPED` (`test_model02r_ts_physical.py` dahil), `apps/web/=0`, migration `0`, main merge yok.
