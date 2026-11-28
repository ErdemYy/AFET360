# AFET360 — Etiket Uygunluğu ve Negatif Etiket Koruması (`WILDFIRE_LABEL_ELIGIBILITY`)

- **Kaynak Modül:** [`apps/api/afet360_api/wildfire_ml/labeling.py`](../../apps/api/afet360_api/wildfire_ml/labeling.py)
- **Politika Sürümü:** `wf-4b-prep.label-policy.v1`
- **Paylaşılan Enum'lar:** `afet360_api.science.observations.ObservationLabel` ve `CoverageStatus`

## 1. Etiket Atama Mantığı

| Koşul | Atanan `ObservationLabel` | Not |
| --- | --- | --- |
| `[outcome_start, outcome_end)` içinde uygun `TargetClusterRecord` var | `POSITIVE` | Hedef uydu sıcak nokta kümesidir; bağımsız fiziksel yangın iddiası yoktur |
| Tüm 8 negatif-etiket koruma kapısı `PASS` ve hedef küme yok | `OBSERVED_NEGATIVE` | "Gerçek dünyada kesin yangın yok" DEĞİL, doğrulanmış gözlem altında hedef yok |
| `CoverageStatus.UNKNOWN` veya `NO_OPPORTUNITY` | `UNKNOWN` | Asla negatif sınıfa çevrilmez |
| `CoverageStatus.INSUFFICIENT`, bulut, düşük piksel (`< 50`) veya kısmi pencere | `INSUFFICIENT_OBSERVATION` | Asla negatif sınıfa çevrilmez |

## 2. Negatif Etiket İçin 8 Zorunlu Fail-Closed Koşul

`OBSERVED_NEGATIVE` yalnızca aşağıdaki 8 koşulun tamamı birlikte sağlandığında üretilebilir:
1. `temporal_completeness_verified = True` ve `partial_window_block = False`
2. `pass_count > 0` (geçerli uydu geçişi)
3. `valid_pixel_count >= 50` ve `low_pixel_coastal_rejected = False` (Phase 4A-R3'teki 33 düşük pikselli kıyı hücresi reddi korunur)
4. `fire_mask_valid = True`
5. `cloud_fraction <= 0.25`
6. `spatial_coverage_fraction >= 0.70`
7. `len(target_cluster_ids) == 0`
8. `acquisition_complete = True`

Herhangi bir koşul eksikse `negative_label_generation_blocked = True` ayarlanır. Bu faz sonunda gerçek wildfire negatif eğitim etiketi sayısı **`0`**dır.
