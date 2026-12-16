# AFET360 — MET-5R Şiddetli Yağış ve Rüzgâr Bilimsel QA Raporu

**Tarih:** 2026-12-16
**Branch:** `antigravity/meteorology-met5-precipitation-wind` (PR #24)
**Kapsam:** MET-5 bilimsel kalite sertleştirmesi (MET-5R) — 59 GHCN-Daily istasyon ve 7 ISD Global Hourly istasyon arşivlerinin yeni bilimsel sözleşmelerle yeniden doğrulanması.
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (`MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `baseline_frozen=false`, `official_warning=false`).

---

## 1. MET-5R Bilimsel Düzeltmeler Özeti

1. **Rx1day / Rx5day Karşılaştırılabilir Pencere Desteği (Bölüm 5):**
   - `AnnualDailyPrecipitationSummary` artık şu ayrı alanları taşır: `rx1day_mm`, `rx1day_date`, `strict_eligible_rx1day_mm`, `rx5day_mm`, `rx5day_window_start`, `rx5day_window_end`, `strict_eligible_rx5day_mm`, `valid_five_day_window_count`, `expected_five_day_window_count`, `five_day_window_coverage_fraction`, `daily_max_included_in_valid_five_day_window`.
   - Aynı tam veri kapsamındaki negatif olmayan yağışta `Rx5day >= Rx1day` fiziksel eşitsizliği daima geçerlidir; ancak eksik gün adalarında (`daily_max_included_in_valid_five_day_window = false`) günlük maksimum hiçbir tam 5 günlük pencereye giremediği için gözlenen `Rx1day`, en büyük tam 5 günlük pencereden (`Rx5day`) büyük olabilir.
2. **Yıllık Toplam ve Meteorolojik Kış Ayrımı (Bölüm 6):**
   - `strict_annual_total_mm` tek alanı yerine 4 ayrı bilimsel alan tanımlandı:
     - `observed_partial_total_mm` (ham gözlenen toplam — eksik günler sıfır yapılmaz),
     - `fully_observed_annual_total_mm` (yalnız 0 eksik gün),
     - `etccdi_eligible_research_total_mm` (yıllık ≤15 ve aylık ≤3 eksik gün),
     - `wmo_compliant_climatological_total_mm` (`None` — WMO-No.1203 tam klimatoloji kapısı sağlanmadıkça).
   - Aynı takvim yılındaki `Oca+Şub+Ara` yerine ardışık meteorolojik kış sözleşmesi **`DJF_cross_year`** (önceki yıl Aralık + mevcut yıl Ocak/Şubat) eklendi; aylık/mevsimlik eksiklik ve uygunluk ayrı tutuldu.
3. **Günlük Yağış Girdi Bütünlüğü (Bölüm 7):**
   - `validate_daily_precipitation_observations()` eklendi: mükerrer çatışan gözlem, karma istasyon kimliği, karma kaynak revizyonu, negatif veya sonlu olmayan (`NaN`/`Inf`) değerler sessizce ezilmez veya düşürülmez; açık `ValueError` veya red muhasebesi üretir.
4. **Çok Süreli Yağış Pencereleri (Bölüm 8):**
   - `compute_multi_duration_precipitation_windows()` artık tek istasyon kimliği, zaman dilimi, `start < end`, süre tutarlılığı ve birim doğrulaması uygular. 6 saatlik toplamları bölerek sahte 1h/3h üretmez; ISD pilotunda 1h ve 3h `NOT_AVAILABLE` kalır.
5. **Rüzgâr Sürekliliği Dürüstlüğü (Bölüm 9):**
   - İki noktasal SYNOP/METAR gözlemi arasındaki sürenin ≤1,5 saat olması artık `VERIFIED_CONTINUOUS_INTERVAL` olarak sayılmaz; **`CONTINUITY_UNKNOWN`** veya **`IRREGULAR_EXCEEDANCE_SEQUENCE`** olarak sınıflandırılır.
   - `VERIFIED_CONTINUOUS_INTERVAL` yalnızca bütün zaman aralığını kapsayan açık ölçüm kanıtı (`observation_interval_start_utc` / `end_utc`) varsa atanır.
6. **Dairesel Rüzgâr İstatistikleri ve Skaler Ortalama Ayrımı (Bölüm 10):**
   - `resultant_vector_length_r < 1e-3` olduğunda (ör. eşit ağırlıklı 0° ve 180° yönleri) ortalama yön `None` ve `circular_mean_defined = false` döndürülür.
   - `all_valid_scalar_mean_speed_ms` (tüm geçerli hız gözlemleri) ile `direction_paired_scalar_mean_speed_ms` (yalnız yönü bilinen eşleşmiş alt küme) ayrıldı.
   - Zaman damgası çakışmalarında sessiz overwrite kaldırıldı.
7. **Bileşik Rüzgâr–Yağış Zamansal Eşleşmesi (Bölüm 11):**
   - 5 durumlu `CompoundTemporalAlignment` eklendi: `VERIFIED_SIMULTANEOUS_OBSERVATION_SUPPORT` (≤1h), `COMPATIBLE_INTERVAL_OVERLAP`, `POINT_OBSERVATION_WITHIN_ACCUMULATION_WINDOW` (<24h), `DAILY_COOCCURRENCE_ONLY` (24h), `UNKNOWN_TEMPORAL_ALIGNMENT`.
   - Yağış birikim penceresi yarı-açık `(ws, we]` sınır kuralıyla değerlendirilir; çok günlük (>24h) birikimler bileşik aday analizine alınmaz; `verified_simultaneous_overlap_hours` çok saatlik birikimlerde `None` bırakılır.
   - `candidate_id` artık `entity_id`, `definition_version`, `source_revision`, eşik değerleri ve pencere sınırlarını içerir.
8. **EVT Yeterlilik Sözleşmesi (Bölüm 12):**
   - `criteria_classification = "AFET360_CANDIDATE_RESEARCH_CRITERIA"` açıkça işaretlendi; homojenizasyon, durağanlık, uyum iyiliği ve parametre belirsizliği ek kapılar olarak zorunlu kılındı. Gerçek veride 10/50/100 yıllık dönüş seviyeleri kapalı (`return_levels_computed = false`).

---

## 2. Giresun ve Kütahya `Rx1day > Rx5day` Kök Neden Bulgusu (Gerçek Kayıt Kanıtı)

59 GHCN istasyonunun 2021–2025 (295 istasyon-yılı) ham CSV kayıtlarında yapılan doğrulamada **`85 / 295`** istasyon-yılında `daily_max_included_in_valid_five_day_window = false` tespit edilmiştir:

| İstasyon | Yıl | `Rx1day` (mm) | `Rx1day` Tarihi | `Rx5day` (mm) | 5 Günlük Pencereye Dahil mi? | Kök Neden (Ham GHCN CSV) |
|---|---:|---:|---|---:|---|---|
| Finike (`TU000017375`) | 2022 | 200,2 | 2022 | 249,7 | `True` | Tam 5 günlük pencerede (`Rx5day >= Rx1day`) |
| Zonguldak (`TUM00017022`) | 2024 | 184,4 | 2024 | 189,9 | `True` | Tam 5 günlük pencerede (`Rx5day >= Rx1day`) |
| Rize (`TU000017040`) | 2024 | 169,4 | 2024 | 263,9 | `True` | Tam 5 günlük pencerede (`Rx5day >= Rx1day`) |
| Muğla (`TUM00017292`) | 2024 | 158,5 | 2024 | 240,8 | `True` | Tam 5 günlük pencerede (`Rx5day >= Rx1day`) |
| **Giresun (`TUM00017034`)** | **2023** | **156,0** | **2023-09-03** | **131,5** | **`False`** | `2023-08-29..09-02` ve `09-06` EKSİK — 3 günlük ada, 0 geçerli 5g pencere |
| **Kütahya (`TUM00017155`)** | **2021** | **150,1** | **2021-02-19** | **91,0** | **`False`** | `2021-02-18` ve `02-20..02-24` EKSİK — 1 günlük ada, 0 geçerli 5g pencere |
| Samsun (`TUM00017030`) | 2025 | 122,0 | 2025 | 88,4 | `False` | Eksik gün adası, 0 geçerli 5g pencere |
| Konya (`TUM00017244`) | 2021 | 119,9 | 2021 | 89,9 | `False` | Eksik gün adası, 0 geçerli 5g pencere |

---

## 3. MET-5 vs MET-5R Gerçek Arşiv Yeniden Hesaplama Karşılaştırması

| Metrik (Gerçek 59 GHCN + 7 ISD) | MET-5 Önceki | MET-5R Güncel | Değişim Nedeni |
|---|---:|---:|---|
| 2021–2025 `>= 50 mm` günlük yağış sayısı | 184 | **184** | Değişmedi |
| 2021–2025 `>= 100 mm` günlük yağış sayısı | 22 | **22** | Değişmedi |
| 2021–2025 `>= 25 mm` yağış epizodu | 1.594 | **1.594** | Değişmedi |
| 2021–2025 `>= 50 mm` yağış epizodu | 529 | **529** | Değişmedi |
| Tam gözlenen yıllık toplam (`0` eksik gün) | *(ayrılmamıştı)* | **0 / 295** | Yeni MET-5R ayrımı |
| ETCCDI araştırma uygun yıllık toplam | *(ayrılmamıştı)* | **8 / 295** | Yeni MET-5R ayrımı |
| Geçerli ISD rüzgâr gözlemi | 55.120 | **55.120** | Değişmedi |
| Geçerli ISD hamle (gust) gözlemi | 4.097 | **4.097** | Değişmedi |
| Maks. gözlenen sürekli rüzgâr / hamle | 14,4 / 24,7 m/s | **14,4 / 24,7 m/s** | Değişmedi |
| `VERIFIED_CONTINUOUS_INTERVAL` (≥15 m/s) | 0 | **0** | Noktasal raporlar artık asla sürekli sayılmaz |
| ISD çok süreli tam pencere (1h/3h/6h/12h/24h/48h/72h) | N/A, N/A, 46,0, 61,0, 100,0, 100,1, 118,6 mm | **Aynı** | Değişmedi |
| Bileşik rüzgâr–yağış adayı | 3 | **1** | Yarı-açık `(ws, we]` sınır + çok günlük pencere dışlaması; kalan 1 aday (`isd:17050099999`, `2023-11-04..05`, 10,6 mm / 15,4 m/s gust) artık `DAILY_COOCCURRENCE_ONLY` ve `verified_simultaneous_overlap_hours = null` |
| EVT uygunluğu (GHCN PRCP / ISD Wind) | 0/59 ve 0/7 | **0/59 ve 0/7** | Değişmedi; gerçek dönüş seviyesi kapalı |

---

## 4. Test ve Doğrulama

- `ruff format`, `ruff check`, `mypy --strict` (0 hata).
- `pytest tests/meteorology/test_met5_precipitation_wind.py`: 5/5 PASS (sentetik kenar durumları + MET-5R sertleştirme + API 503/boş DB dürüstlüğü).
- Gerçek 59 GHCN + 7 ISD yeniden doğrulama betiği çalıştırıldı ve yukarıdaki tablolar gerçek çıktıdan üretildi.
- `apps/web/` değişikliği: **0**.
