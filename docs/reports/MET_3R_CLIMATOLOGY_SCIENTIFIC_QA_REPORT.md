# AFET360 — MET-3R Klimatoloji Bilimsel Kalite Güvencesi (QA) Raporu

**Tarih:** 2026-12-16  
**Kapsam:** MET-3 klimatoloji motoru (`climatology_engine.py`, `station_normalization.py`) bilimsel sertleştirme ve 59 gerçek Türkiye GHCN-Daily istasyonunun yeniden değerlendirmesi.  
**Korunan Sınırlar:** `baseline_frozen=false`, `homogenization_applied=false`, `MODEL_NOT_TRAINED`, `official_warning=false`.

---

## 1. Uygulanan Bilimsel Düzeltmeler

1. **Çift Yönlü Baseline Sızıntı ve Bütünlük Koruması (`assert_no_evaluation_leakage_in_baseline`, `validate_baseline_series`):**
   - Yalnız `> 2020-12-31` değil, `< 1991-01-01` (1991 öncesi) bütün tarihler reddedilir.
   - Mükerrer tarihler, çelişkili mükerrer değerler, sıralanmamış tarihler, geçersiz kaynak QC bayrakları (`scientific_eligible=False`) ve karışık istasyon/grid kimlikleri baseline fitting aşamasında hata fırlatarak engellenir.
2. **Takvim Günü Yüzdelik Eşikleri ve Distinct-Year Kapsamı (`compute_calendar_day_percentiles_detailed`):**
   - Eski `min_samples_per_doy = 30` havuz sayısı kuralı `>= 24/30` farklı baseline yılı (`distinct_baseline_years >= 24`) gereksinimiyle sertleştirildi.
   - Her DOY (`1..365`) için `distinct_baseline_years`, `center_day_distinct_years`, `expected_observations`, `valid_observations`, `pooled_sample_count`, `calendar_window_coverage`, `missingness_fraction`, `quantile_method` ve `leap_day_method_version` kaydedilir.
   - Varsayılan kuantil kestiricisi NumPy `linear` (Hyndman-Fan R7) yerine ETCCDI/RClimDex standardı olan `median_unbiased` (Hyndman-Fan R8) olarak güncellendi; `compare_quantile_estimators()` ile R7/R8/R6 farkları ölçülebilir hale getirildi.
3. **Zhang et al. (2005) Baz-İçi Bootstrap ve Parite Dürüstlüğü:**
   - `compute_in_base_zhang2005_bootstrap()` ile 1991–2020 baz-içi yıllar için leave-one-year-out yerine koymalı bootstrap uygulandı; durağan sentetik veri üzerinde baz-içi atlama yanlılığını azalttığı sayısal testle doğrulandı.
   - Baz-dışı (`OUT_OF_BASE_BASELINE_THRESHOLD`), baz-içi bootstrap (`IN_BASE_ZHANG2005_BOOTSTRAP`) ve bootstrap uygulanmamış keşifsel (`IN_BASE_NON_BOOTSTRAP_EXPLORATORY` → `BOOTSTRAP_REQUIRED_NOT_IMPLEMENTED`) durumları kesin biçimde ayrıldı.
   - Dış RClimDex/climdex.pcic bit-paritesi doğrulanmadığı için sicildeki hiçbir indeks `ETCCDI_EXACT` veya `ETCCDI_BOOTSTRAP_PARITY` olarak etiketlenmez; cebirsel indeksler `ETCCDI_SPEC_ALIGNED`, yüzdelik/seri indeksleri `AFET360_RESEARCH_VARIANT` olarak işaretlenir.
4. **Artık Gün Politikası ve Yıllık Eksik Veri Zorunlu Uygulaması:**
   - Varsayılan artık gün politikası `feb29_excluded_from_pool_uses_doy59_v2` olarak sürümle etiketlendi (29 Şubat baseline havuzuna eklenmez, eşiği 28 Şubat'tan alır).
   - Registry'de tanımlı `>15 eksik gün/yıl` veya `>3 eksik gün/ay` kuralı artık `compute_temperature_indices_detailed()` ve `compute_precipitation_indices_detailed()` içinde fiilen uygulanır: eksik yıllarda `completeness_status = PARTIAL` ve `value = None` döndürülür; ham keşifsel değer ayrı `raw_exploratory_value` alanında tutulur.
   - `WSDI` ve `CSDI` hesaplamasında takvim günü boşluklarının (`(dt - prev_dt).days != 1`) aktif seriyi kesmesi sağlandı (önceki MET-3'te eksik takvim günleri seriyi bölmüyordu).
5. **Değişkene Duyarlı WMO Hazırlık Semantiği (`evaluate_station_climatology_readiness`):**
   - Sıcaklık (`TMAX`/`TMIN`) için WMO-No.1203 11/5 kuralı (`<=10` eksik gün ve `<=4` ardışık eksik gün/ay) korunurken, aylık toplam yağış (`PRCP`) için sıfır eksik gün (`missing == 0`) kuralı uygulandı.
   - `valid_day_count` ile QC'den geçmiş `eligible_day_count` ayrıldı; homojenizasyon uygulanmadığı için kriter etiketi `WMO_INSPIRED_RESEARCH_CRITERIA` olarak sabitlendi.

---

## 2. Güncel 59 İstasyon / 177 Seri WMO Hazırlık Sonuçları

| Kriter | Önceki MET-3 | Güncel MET-3R | Değişim Nedeni |
| :--- | ---: | ---: | :--- |
| **WMO-No.1203 İlhamlı Uygunluk (`WMO_INSPIRED_RESEARCH_CRITERIA`)** | `9 / 177` (TMAX+TMIN+PRCP) | **`9 / 177` (`TMAX: 6`, `TMIN: 3`, `PRCP: 0`)** | Yağışta 0-eksik-gün kuralıyla Muğla/Oğuzeli `PRCP` düştü; geniş+dar GHCN otomatik okuyucu (`normalize_ghcn_auto_csv_with_accounting`) tüm 59 dosyayı eşit QC ile okudu |
| **AFET360 Konservatif Kriter (`>=350 gün/yıl & >=24/30 yıl`)** | `0 / 177` | **`0 / 177`** | Değişmedi |

**MET-3R Uygun 9 İstasyon-Değişken Serisi (Homojenizasyon Yok):**
`TU000017375` Finike (`TMIN`), `TUM00017056` Tekirdağ (`TMAX`), `TUM00017070` Bolu (`TMAX`), `TUM00017084` Çorum (`TMAX`), `TUM00017234` Aydın (`TMAX`), `TUM00017292` Muğla (`TMAX`, `TMIN`), `TUM00017370` İskenderun (`TMAX`, `TMIN`).

---

## 3. Gerçek 2024 İstasyon Örneklerinin Yeniden QA Sonuçları (Eski vs Yeni)

Tüm 5 örnek istasyonda 2024 yılı eksik gün sayısı `16..64` gün (`max_monthly_missing = 4..13` gün) olduğu için **strict ETCCDI yıllık çıktıları `None` (`PARTIAL`)** olarak etiketlenmiştir. Ham keşifsel değerlerdeki değişiklikler aşağıdadır:

| İstasyon | Gösterge | Eski MET-3 | Yeni MET-3R Strict | Yeni MET-3R Raw Exploratory | Değişim Nedeni |
| :--- | :--- | ---: | :--- | ---: | :--- |
| **Denizli (`TUM00017237`)** | `TXx / TNn / TR` | `43,2 / -1,4 / 93` | `None (PARTIAL)` | `43,2 / -1,4 / 93` | 2024'te 26 TMAX / 54 TMIN eksik gün |
| **Denizli (`TUM00017237`)** | `TX90p / WSDI` | `32,65% / 53` | `None (NOT_AVAILABLE)` | **`None / None`** | `>=24/30` distinct baseline yılı kuralıyla `0/365` uygun DOY |
| **Denizli (`TUM00017237`)** | `CDD` | `42` | `None (PARTIAL)` | `42` | 2024'te 16 PRCP eksik gün (`max_mo_miss=5`) |
| **Sinop (`TUM00017026`)** | `TXx / TR / Rx1 / Rx5 / R95p` | `34,2 / 95 / 45,0 / 124,3 / 357,5` | `None (PARTIAL)` | `34,2 / 95 / 45,0 / 124,3 / 357,5` | 2024'te 39 TMAX / 64 TMIN / 22 PRCP eksik gün |
| **Sinop (`TUM00017026`)** | `TX90p / WSDI` | `37,92% / 73` | `None (PARTIAL)` | **`32,10% / 34`** | 299/365 uygun DOY (`>=24/30` yıl), R8 vs R7 (`max |R8-R7|=0,64 °C`) ve **eksik günlerin WSDI serisini bölmesi** |
| **Bolu (`TUM00017070`)** | `TXx / TNn / FD / ID / R99p` | `36,3 / -9,5 / 49 / 1 / 37,1` | `None (PARTIAL)` | `36,3 / -9,5 / 49 / 1 / 37,1` | 2024'te 26 TMAX / 62 TMIN / 26 PRCP eksik gün |
| **Bolu (`TUM00017070`)** | `TX90p / WSDI` | `18,24% / 6` | `None (PARTIAL)` | **`16,76% / 6`** | 365/365 uygun DOY; Hyndman-Fan R8 (`max |R8-R7|=0,6533 °C`) ve Feb 29 v2 politikası |
| **Nevşehir (`TUM00017193`)** | `TXx / TNn / FD / ID` | `37,0 / -8,1 / 47 / 8` | `None (PARTIAL)` | `37,0 / -8,1 / 47 / 8` | 2024'te 22 TMAX / 47 TMIN eksik gün (`TX90p/WSDI = NOT_AVAILABLE`) |
