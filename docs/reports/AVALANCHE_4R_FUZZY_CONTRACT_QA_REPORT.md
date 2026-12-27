# AFET360 — AVALANCHE-4R Bulanık Parametre Bütünlüğü ve Sözleşme QA Raporu

**Tarih:** 27 Aralık 2026 · **Revizyon:** `av4r.v2r` (`av4r.pra_susceptibility.v2`) · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. `combine_fuzzy_memberships()` Fail-Closed Sertleştirmeleri

`apps/api/afet360_api/avalanche/pra_engine.py` içindeki `combine_fuzzy_memberships()` ve yeni `check_geospatial_grid_parity()` fonksiyonları şu koşullarda hata (`ValueError`) üretecek şekilde fail-closed sertleştirildi:

- **Sonlu üyelik değerleri:** `NaN` yalnızca eksik/değerlendirilmemiş (`UNASSESSED`) veri anlamına gelir; `+inf` veya `-inf` doğrudan `ValueError` fırlatır.
- **`[0, 1]` aralığı:** `< 0,0` veya `> 1,0` üyelik değerleri artık sessizce maskelenmez; doğrudan `ValueError` fırlatır.
- **Ağırlık bütünlüğü:** Tüm ağırlıkların sonlu, negatif olmayan (`>= 0`) ve toplamlarının `1,0 ± 1e-6` olması zorunludur.
- **Zorunlu değişkenler:** Eksik anahtar doğrudan reddedilir; piksel düzeyinde eksik girdi için ağırlıklar asla sessizce yeniden dağıtılmaz.
- **`gamma` ve `pra_candidate_threshold`:** Sonlu olmalı ve sırasıyla `[0, 1]` ve `(0, 1)` aralığında bulunmalıdır.
- **Mekânsal ızgara paritesi (`check_geospatial_grid_parity`):** Yalnızca dizi boyutunun (`shape`) eşitliği yeterli görülmez; CRS, afin dönüşüm (`transform`, tolerans `1e-9`) ve boyut eşitliği birlikte doğrulanır.

## 2. Senaryo E ile Senaryo D Ayrımı

- Dünya örtüsü (`WorldCover 10 m`) paftası bulunmayan `toroslar_aladaglar` (`N37E035`) pilotunda Senaryo E (`FULL_ELIGIBLE_PHYSICAL_RESEARCH_SCENARIO`) üretilmemiştir.
- Bunun yerine sonuç açıkça **`scenario_id = "TERRAIN_CLIMATOLOGICAL_SNOW_CONTEXT"`** (Senaryo D) ve **`is_full_physical_input_coverage = false`** bayrağıyla kaydedilmiştir.
- Ulusal tam fiziksel girdi kapsamı (`full_input_supported_area_km2 = 112.953,982 km²`, `%14,48`) içerisine Senaryo D alanları dahil edilmemiştir.

## 3. Bilimsel Sınırların Korunumu

- Tüm parametre setleri `RESEARCH_PARAMETER_SET_NOT_CALIBRATED` ve `is_calibrated_probability = false` statüsündedir.
- `membership_parameters_sha256` her AV-4R artifact'ının üst hash zincirine (`parent_hashes`) dahil edilmiştir.
