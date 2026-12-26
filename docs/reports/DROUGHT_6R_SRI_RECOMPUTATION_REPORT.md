# AFET360 — DROUGHT-6R Tam SRI (Empirical + Gamma-Zero) ve Mekânsal Ayrım Raporu

- **Kapsam:** Ulusal + **`81` il** + **`115` HydroBASINS EU L6** araştırma alt havzası.
- **Gerçek Persisted-Parameter Round-Trip QA:** **`PASS`** (`RECOMPUTED_FROM_PERSISTED_PARAMS_NOT_PRECOMPUTED_ARRAY`, `max_abs_diffs = {"emp_w1": 0.0, "gam_w1": 0.0, "emp_w3": 0.0, "gam_w3": 0.0, "emp_w6": 0.0, "gam_w6": 0.0, "emp_w12": 0.0, "gam_w12": 0.0, "emp_w24": 0.0, "gam_w24": 0.0}`).

| Pencere | Empirical Ara 2025 | Empirical 2021–2025 Ort | Gamma-Zero Ara 2025 | Gamma-Zero 2021–2025 Ort | Epizot (Emp / Gam) |
|---|---|---|---|---|---|
| `SRI_1` | `-0.9621` | `-0.7394` | `-1.0429` | `-0.7445` | `32` / `34` |
| `SRI_3` | `-1.8094` | `-0.8963` | `-1.5986` | `-0.8472` | `21` / `22` |
| `SRI_6` | `-2.8794` | `-1.0276` | `-2.7096` | `-0.9846` | `14` / `14` |
| `SRI_12` | `-1.8094` | `-1.097` | `-2.0176` | `-1.1181` | `12` / `14` |
| `SRI_24` | `-1.4879` | `-1.3854` | `-1.783` | `-1.4577` | `8` / `8` |

### Çift Mekânsal Yöntem Farkı Örneği (En Kurak 5 İl — Aralık 2025 SRI-12)

| İl Kodu | Geçerli Alan (km²) | `AGGREGATED_RUNOFF_SRI` | `CELL_SRI_AREA_WEIGHTED` | Fark |
|---|---|---|---|---|
| `TR-01` | `13245.43` | `-2.8794` | `-2.6408` | `-0.2386` |
| `TR-02` | `7435.19` | `-2.8794` | `-2.7641` | `-0.1153` |
| `TR-13` | `8352.21` | `-2.8794` | `-2.1818` | `-0.6976` |
| `TR-17` | `9190.23` | `-2.8794` | `-1.9872` | `-0.8922` |
| `TR-21` | `15156.73` | `-2.8794` | `-2.4179` | `-0.4615` |
