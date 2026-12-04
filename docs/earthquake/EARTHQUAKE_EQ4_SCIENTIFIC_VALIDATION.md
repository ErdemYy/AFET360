# AFET360 Deprem Modülü — EQ-4 Sentetik ve Gerçek Bilimsel Doğrulama Raporu

**Kural:** Sentetik doğrulama sonuçları gerçek deprem kataloglarından kesin olarak ayrı tutulur; sentetik olaylar gerçek arşivlere karıştırılmaz.

---

## 1. Sentetik Parametre Kurtarma Doğrulaması (Önceden Tanımlı Deneyler)

| Sentetik Senaryo | Gerçek Parametreler | Kestirilen Sonuç | Doğrulama |
| --- | --- | --- | --- |
| **Senaryo 1 (Standart GR + Roll-Off)** | `true_b = 1.0`, `true_mc = 3.0`, `ΔM = 0.1`, `N = 2.500 + 600` roll-off | `MAXC = 3.0`, `GFT90 = 3.0`, `GFT95 = 3.0`, `MBS = 3.0`; `b = 1,0247 ± 0,0209`, %95 CI `[0,9872, 1,0672]` | **PASS** (gerçek `b=1.0` %95 CI içinde, 4 $M_c$ yöntemi tam `3.0` kurtardı) |
| **Senaryo 2 (Geniş Bin `ΔM = 0.2`)** | `true_b = 0.8`, `true_mc = 2.5`, `ΔM = 0.2`, `N = 1.500` | Kök neden düzeltildi (ızgara hizalama + Tinti–Mulargia kesin ayrık MLE); 18 hücre × 200 tekrar = **3.600 sentetik katalog** Monte Carlo: `b=0.8, ΔM=0.2, N=2000` için TM yanlılık `-0,0017`, %95 CI kapsama `%95,5` (`0` başarısız tekrar) | **PASS** (kök neden çözüldü, Monte Carlo doğrulandı) |
| **Senaryo 3 (Sol Sansürleme)** | `acquisition_floor = 3.5`, `true_mc = 3.5` | `censoring_status = LEFT_CENSORED`, `method_validity = CENSORED_BOUND_ONLY` | **PASS** |
| **Senaryo 4 (Dejenere / Küçük Örneklem)** | Sabit magnitüd (`N=80`) ve küçük örneklem (`N=10`) | `DEGENERATE_VARIANCE` (`b=None`) ve `INSUFFICIENT_SAMPLE` (`b=None`) | **PASS** |

---

## 2. Gerçek Katalog Bilimsel Doğrulama Özeti

- `eq2-aegean-v1` (`11.026` canonical, `M >= 3.5`) ve `eq4-mugla-offshore-lowmag-v1` (`43.872` canonical, `M >= 2.0`) üzerinde 14 cohort, 9 zamansal pencere ve 35 mekânsal hücre (`90,08 s`, `594,84 MiB` tepe Python RAM < `2 GiB`) çalıştırıldı.
- **Hipotez Durumları:** `EQ-H1 = NOT_YET_PROVEN` (korundu), **`EQ-H2 = PARTIALLY_SUPPORTED`** (Muğla mekânsal $\Delta M_c \ge 1,1$ gözlendi; Ege zamansal genelleme `M >= 3.5` sansürü nedeniyle yapılmadı), `EQ-H3 = NOT_YET_PROVEN` (korundu).
