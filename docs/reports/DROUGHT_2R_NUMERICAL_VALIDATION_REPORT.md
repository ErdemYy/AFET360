# DROUGHT-2R — Bağımsız Harici Sayısal Referans QA Raporu (`scipy==1.15.2`)

- **Durum:** **`PASS`** (izole geçici `uv run --no-project --with scipy==1.15.2` ortamı; üretim `pyproject.toml`/`uv.lock`/`.venv` değiştirilmedi)
- **Referans Sürümler:** `scipy==1.15.2`, `numpy==2.4.6`

## 1. Özel Fonksiyonlar (`gammainc` ve `ndtri`)

| Fonksiyon | Test Kapsamı | Maks Mutlak Fark | Sonuç |
| --- | --- | ---: | --- |
| `_gammainc_lower_np` vs `scipy.special.gammainc` | 64 nokta (`shape ∈ [0.05..500]`, `x ∈ [1e-6..600]`) | `6,53 × 10⁻¹⁴` | `PASS` |
| `_norm_ppf_np` vs `scipy.special.ndtri` | 13 olasılık (`1e-6 .. 1 − 1e-6`) | `5,01 × 10⁻⁹` | `PASS` |

## 2. Sentetik Uç Durumlar (`is_synthetic=true`)

| Test Durumu | Bizim Motor (`shape`) | `scipy.stats.gamma.fit(floc=0)` | Mutlak Fark | Not |
| --- | ---: | ---: | ---: | --- |
| `small_shape_0p3` | `0.3983614280` | `0.3983614280` | `1,45 × 10⁻¹¹` | `PASS` |
| `large_shape_50` | `77.3865597623` | `77.3865597623` | `4,50 × 10⁻¹¹` | `PASS` |
| `mixed_q_30pct` | `2.1285366011` | `2.1285366012` | `8,22 × 10⁻¹¹` | `PASS` |
| `near_constant` | reddedildi (`converged=false`) | `3,34 × 10⁹` (patladı) | — | Güvenli koruma `alpha <= 1e6` |
| `all_zero` | `ALL_ZERO_SERIES` | — | — | Reddedildi |
| `insufficient_samples` | `INSUFFICIENT_REFERENCE_SAMPLES` | — | — | Reddedildi |

## 3. Gerçek ERA5-Land Türkiye Hücreleri (7 İklim Bölgesi × 12 Ay = 84 Fit, 2.520 SPI Değeri)
- **Yakınsama uyuşmazlığı:** `0 / 84`
- **Maksimum `shape_alpha` farkı:** `6,71 × 10⁻¹⁰`
- **Maksimum `scale_beta` farkı:** `2,01 × 10⁻⁹`
- **Maksimum CDF farkı:** `2,94 × 10⁻¹¹`
- **Maksimum SPI farkı:** **`1,05 × 10⁻¹⁰`**
- **Ulusal V2 Çalıştırmasında Gerçek Yakınsama Muhasebesi:** 6 pencere × `99.096` = `594.576` fitin tamamında `max_iter_reached_count = 0`, `max_final_residual_converged <= 2,66 × 10⁻¹⁵`, `nonfinite_cdf_rejected = 0`.
