# AFET360 — MET-8R NWP ve Ensemble Bilimsel QA Raporu

**Tarih:** 2026-12-16 | **Dal / PR:** `antigravity/meteorology-met8-nwp-ensemble` (PR #28) | **Motor:** `met8r.nwp_ensemble.v2`

## 1. Sertleştirilen Bilimsel Kontroller (MET-8 v1 → MET-8R v2)
1. **Tiplenmiş Ensemble Üye Kimliği (`EnsembleMemberObservation` & `validate_ensemble_member_observations`):** Tek `forecast_run_id` / `model_id` / `lead_hours` / `variable_id` / `grid_id` / `units` zorunluluğu; mükerrer üyeler ve beklenen kadro dışındaki üyeler karantinaya alınır (`ROSTER_CONFLICT`).
2. **Ayrık Tamlık Muhasebesi & Kontrol Üyesi Sicili (`PROVIDER_CONTROL_MEMBER_IDS`):** `expected`, `selected`, `available`, `acquired`, `decoded`, `qc_eligible`, `duplicate`, `unexpected` ayrı sayılır; `"c00"` alt-dize tahmini kaldırılarak sağlayıcı-bazlı açık kontrol üyesi siciline geçildi.
3. **Sayısal Bütünlük (`compute_ensemble_statistics`):** `ddof=1` örneklem std için `n=1` artık `0,0` değil **`NULL`** döndürür; `n > expected_member_count` reddedilir.
4. **Ham Eşik Aşımı & Birikim Semantiği:** Sonlu eşik, açık operatör izin listesi ve `ACCUMULATED_PRECIP_VARIABLE_IDS` sicili zorunlu kılındı. `compute_interval_precip_from_cumulative()` model/üye/grid/revizyon uyumu ve `accumulation_origin` değişimini (yeni kova eski kovadan büyük olsa bile!) denetler.
5. **`.idx` Monotonluk & BBOX Alan Ağırlıklandırması:** `parse_grib2_idx()` monoton olmayan bayt ofsetlerini reddeder. `compute_spatial_ensemble_spread_comparison()` dikdörtgen BBOX ortalamasını, $\cos(\text{enlem})$ alan-ağırlıklı ortalamayı, hücre-düzeyi yayılımı ve üye bölgesel-ortalama yayılımını ayırır.

## 2. Mevcut 8/31 GEFS `2026-12-15 00Z` `f024` Yeniden QA Sonucu (`0 B` Ek Transfer)
- **Dikdörtgen BBOX Aritmetik Ortalaması (`494` hücre):** `2,5453 °C`
- **$\cos(\text{enlem})$ Alan-Ağırlıklı BBOX Ortalaması:** `2,6031 °C` (`+0,0578 °C` güney enlem ağırlık farkı; kesin Türkiye poligon maskesi uygulanmadığından `is_exact_turkiye_polygon_masked = false`)
- **Üye Bölgesel Ortalamaları Yayılımı (std):** `0,0794 °C`
- **Hücre-Düzeyi Ensemble Yayılımının Alan-Ağırlıklı Ortalaması:** **`0,3783 °C`** (**4,76 kat daha yüksek** — bölgesel ortalama yerel tahmin belirsizliğini maskelediğinden iki metrik asla karıştırılmaz!)
- **Strict As-Of:** MET-8 `0/24` ve Wildfire WF-4A `0` korundu. ERA5 CDS Tmin smoke (`5c1d87e1-...`) salt okunur kontrolde `successful` durumuna geçmiştir (MET-3 defterine müdahale edilmedi).
