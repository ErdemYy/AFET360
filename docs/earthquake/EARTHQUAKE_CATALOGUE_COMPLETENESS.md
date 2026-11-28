# AFET360 Deprem Modülü — Katalog Tamlığı ($M_c$) Analiz Raporu (EQ-4)

**Algoritma:** `eq4.completeness.v1` (`MAXC`, `GFT_90`, `GFT_95`, `MBS`) · **Minimum Örneklem:** `N >= 50` (önceden sabitlenmiş)

---

## 1. Acquisition Censoring ve 5 Gerçek Cohort $M_c$ Sonuçları

| Cohort | Snapshot & AOI | Ölçek Ailesi | Edinim Alt Sınırı | Uygun Olay ($N$) | `MAXC` | `GFT_90` | `GFT_95` | `MBS` | Sansür Durumu (`MAXC`) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| **C1** | `eq2-aegean-v1` (2000–cutoff, Ege) | `ML_FAMILY` | `3.5` | 2.544 | `3.5` | `3.5` | `3.8` | `None` | `LEFT_CENSORED` |
| **C1** | `eq2-aegean-v1` (2000–cutoff, Ege) | `MB_FAMILY` | `3.5` | 2.530 | `3.6` | `4.3` | `None` | `None` | `LOWER_BOUND_LIMITED` |
| **C1** | `eq2-aegean-v1` (2000–cutoff, Ege) | `MW_FAMILY` | `3.5` | 2.786 | `3.6` | `3.5` | `None` | `3.9` | `LOWER_BOUND_LIMITED` |
| **C2** | `eq2-aegean-v1` (2010–cutoff, Ege) | `ML_FAMILY` | `3.5` | 1.708 | `3.5` | `3.5` | `3.5` | `None` | `LEFT_CENSORED` |
| **C3** | `eq2-aegean-v1` (2000–cutoff, Muğla) | `ML_FAMILY` | `3.5` | 604 | `3.5` | `3.5` | `3.5` | `None` | `LEFT_CENSORED` |
| **C4** | `eq4-mugla-offshore-lowmag-v1` (2010–cutoff) | `ML_FAMILY` | `2.0` | **35.686** | `2.0` | `2.0` | `3.1` | `3.1` | `LEFT_CENSORED` |
| **C4** | `eq4-mugla-offshore-lowmag-v1` (2010–cutoff) | `MB_FAMILY` | `2.0` | 493 | `3.5` | `None` | `None` | `None` | `UNCENSORED` |
| **C4** | `eq4-mugla-offshore-lowmag-v1` (2010–cutoff) | `MW_FAMILY` | `2.0` | 967 | `3.6` | `3.6` | `3.8` | `3.8` | `UNCENSORED` |
| **C5** | `eq2-aegean-v1` (1970–1999 bağlam, Ege) | `MB`/`MS`/`MW` | `5.0` | `58`/`32`/`53` | `5.0`/`None`/`5.4` | `None` | `None` | `None` | `INSUFFICIENT_SAMPLE` |

---

## 2. Zamansal ve Mekânsal Katalog Tamlığı & `EQ-H2` Değerlendirmesi

- **Zamansal $M_c$ (`eq2-aegean-v1` `ML_FAMILY`, 2000–2025):** Tüm alt dönemlerde (`2000–2009: n=836`, `2010–2014: n=642`, `2015–2019: n=385`, `2020–2025: n=678`) `MAXC = 3.5 (LEFT_CENSORED)`; `2026_partial` (`n=3`) `INSUFFICIENT_SAMPLE`.
- **Zamansal $M_c$ (`eq4-mugla-offshore-lowmag-v1` `ML_FAMILY`):** `2010–2014 (n=10.779): GFT90=2.1`, `2015–2019 (n=11.552): GFT90=2.0`, `2020–2025 (n=12.559): GFT90=2.0 / GFT95=2.9 / MBS=3.1`, `2026_partial (n=796): LEFT_CENSORED` (kısmi yıl tam yıl olarak kıyaslanmaz).
- **Mekânsal $M_c$ (`eq4-mugla-offshore-lowmag-v1`, `eq4.spatial_grid.wgs84_deg.v1`, `0.75°`, 15/15 hücre $N \ge 250$):**
  - Güneybatı derin açık deniz hücreleri (`26.5–27.25°E, 35.8–36.55°N`, `n=4.606`): **`Mc = 3.1 (UNCENSORED)`**; komşu `[27.25–28.0°E, 35.8–36.55°N]` (`n=1.543`): **`Mc = 2.7 (UNCENSORED)`**.
  - İç/kıyı yakını Gökova–Muğla hücreleri (`27.25–28.75°E, 36.55–38.0°N`, `n=7.691` ve `n=5.049`): **`Mc <= 2.0 (LEFT_CENSORED)`**.
  - Doğrulanmış kıyı çizgisi verisi alınmadığından sahte kara/deniz etiketi atanmamıştır (`UNCLASSIFIED_NO_VERIFIED_COASTLINE`).
- **`EQ-H2` Bilimsel Durumu:** **`PARTIALLY_SUPPORTED`** (`eq4-mugla-offshore-lowmag-v2` ile yeniden doğrulandı). Tam EMSC kurtarma sonrasında (`48.934` canonical olay, `39.907` `ML_FAMILY`) Muğla `0.75°` ızgarada (`UNCLASSIFIED_NO_VERIFIED_COASTLINE`) mekânsal $M_c$ aralığı `2.0–3.0` ($\Delta M_c = 1.0$) olarak korunmuştur. Muğla `ML_FAMILY` için yöntem ayrışması (`MAXC=2.0 LEFT_CENSORED`, `GFT_90=2.0 LEFT_CENSORED`, `GFT_95=3.2 UNCENSORED`, `MBS=3.3 UNCENSORED`) ve çoklu eşik $b$-değeri (`M>=2.0` koşullu sansürlü `b_TM=1,0772` vs `GFT_95=3.2` `b_TM=2,0524` ve `MBS=3.3` `b_TM=2,1492` — ISC'nin yüksek $M$'de `Mw`/`mb`'ye geçişinden kaynaklanan sağ-kuyruk dikleşmesi) açıkça belgelenmiştir. `eq2-aegean-v1` üzerindeki `M >= 3.5` sol-sansürleme nedeniyle 2000–2025 zamansal genelleme tüm Ege için kanıtlanmamıştır.
