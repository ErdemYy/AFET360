# AFET360 Deprem Modülü — Sentetik ve Gerçek ETAS / Omori Doğrulama Raporu (EQ-6)

**Kural:** Sentetik doğrulama deneyleri gerçek katalog sonuçlarından kesin olarak ayrı tutulur.

---

## 1. Sentetik Doğrulama Özeti (`tests/api/test_earthquake_eq6.py`)

| Senaryo | Doğrulanan Özellik | Sonuç |
| --- | --- | --- |
| Known Poisson Rate | $\lambda = 2.0\text{ olay/gün}$ tam kurtarma, beklenen sayı `100.0` | **PASS** |
| Known Omori $K/c/p$ | `K=60, c=0.05, p=1.15` nokta süreci MLE kurtarması | **PASS** |
| $p \to 1$ Sayısal Kararlılık | `p = 1.0`, `1.0 + 1e-7`, `1.0 - 1e-7` analitik limit `< 1e-4` hata | **PASS** |
| Küçük Örneklem (`N < 15`) | `INSUFFICIENT_SAMPLE`, `converged = False` | **PASS** |
| STAI Erken Pencere Duyarlılığı | `t_start = 0.0 / 0.1 / 0.5 d` üzerinde `c` ve `p` değişimi belgelendi | **PASS** |
| Subcritical Temporal ETAS | Ogata thinning simülasyonu + MLE + $\eta_\infty < 1$ kararlılık | **PASS** |
| Supercritical ETAS Reddi | $\eta_\infty \ge 1$ simülasyonda `ValueError`, fit'te `REJECTED_SUPERCRITICAL` | **PASS** |
| Kronolojik Sızıntı Koruması | `train` içinde `t > split_day` olduğunda `ValueError` | **PASS** |
| Akkar et al. (2014) GMM & $R_{JB}$ Kapısı | `R_EPI_KM` reddi (`INSUFFICIENT_GROUND_MOTION_INPUTS`), fiziksel PGA aralığı | **PASS** |

---

## 2. Gerçek Tarihsel Sekans STAI Duyarlılığı (2017 Bodrum–Kos)

- `M >= 2.0`: `t_start = 0.0 d` (`n=3.187`) `c = 0,3324 d, p = 0,8694` → `t_start = 0.1 d` (`n=3.055`) `c = 0,8905 d, p = 0,9634` → `t_start = 0.5 d` (`n=2.782`) `c = 10,0 d (BOUNDARY), p = 1,6661`.
- `M >= 3.0` (`MAGNITUDE_THRESHOLD_FILTERED`): `t_start = 0.0 d` (`n=465`) `c = 0,0135 d, p = 0,8936` — düşük magnitüddeki STAI eksikliği nedeniyle `M >= 2.0`'daki yüksek `c` değerinin fiziksel değil gözlemsel olduğu kanıtlanmıştır.
