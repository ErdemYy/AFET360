# AFET360 Deprem Modülü — EQ-6 Faz Raporu (Artçı Deprem Modelleme ve Sismik Tehlike Araştırması)

**Faz:** `EQ-6` · **Durum:** `REVIEW_REQUIRED` · **Tarih:** 2026-11-28  
**Branch:** `antigravity/earthquake-eq0-foundation` · **Draft PR:** `#7` · **Otomatik Toplama:** `DISABLED`

---

## 1. EQ-5 Bağımsız Kapanış Özeti (`50b32e73`)

EQ-6 öncesinde EQ-5 inceleme maddelerinin tamamı çözülmüş ve **EQ-5 -> `ACCEPTED / CLOSED`** konumuna alınmıştır ([EQ_5_REVIEW_RESOLUTION.md](EQ_5_REVIEW_RESOLUTION.md)):
- Review CI `46140559932` (`13e3f7aa`, 19/19 PASS, 244/244 Pytest, 0 skipped) doğrulandı.
- HDBSCAN $N \le 2500$ için $O(N)$-bellekli kesin Prim MST'ye yükseltildi (`ARI = 1,0000` tüm sentetik kıyaslamalarda).
- Muğla `M >= 3.0` (`4.922` olay) `MAGNITUDE_THRESHOLD_FILTERED` olarak yeniden sınıflandırıldı.
- GEM `215` vs `216` farkının ham snapshot değişiminden değil `PB_5446.0` bounding-box örtüşmesinden kaynaklandığı doğrulandı (`215` gerçek kesişim).
- Moran's I `120 km / KNN-8` ayrımı ve `EQ-H3` sekans düzeyi (`n=58`, Poisson `p=0,0080`, arka plan gürültü `p=0,0819`) şeffafça raporlandı.

---

## 2. EQ-6 Bilimsel Sonuçlar

- **Declustering (`74,19 s` toplam, OS çalışma RAM `<< 2 GiB`):** Ege GK `%67,1` / ZBZ `%50,6`; Muğla v2 GK `%80,9` / ZBZ `%52,4`; Reasenberg (1985) `FEASIBILITY_ONLY`.
- **Modified Omori–Utsu, STAI, Båth, Poisson ve Temporal ETAS:** 4/4 yeterli cohort'ta Omori–Utsu Poisson'u açıkça geçti (`IGPE = +5,77..+22,48`); 2017 Bodrum–Kos'ta Temporal ETAS alt-kritik (`η_∞ = 0,75–0,76`) en yüksek held-out LL verdi (`IGPE = +6,47` ve `+8,61`); seyrek Sisam–İzmir ve Midilli'de süperkritik ETAS fail-closed reddedildi; Denizli–Bozkurt `INSUFFICIENT_SAMPLE` (`N=7`). **`EQ-H4 = PARTIALLY_SUPPORTED`** (`as_of_eligible = false`). Spatiotemporal ETAS **`FEASIBILITY_ONLY`**.
- **ESHM20 & Akkar et al. (2014) GMM:** `hazard.efehr.org` `BLOCKED_TLS_CHAIN` korundu; ESHM20 DOI `10.12686/eshm20-main-datasets` (`CC-BY-4.0`) katı TLS altında DataCite üzerinden doğrulandı (`20,3 KiB`). Akkar et al. (2014) $R_{JB}$ modeli `R_EPI_KM` ikamesini fail-closed reddeder (`INSUFFICIENT_GROUND_MOTION_INPUTS`); 2017 Bodrum–Kos `Mw 6.6` (`R_JB=15 km: 0,2739 g`) ve 2020 Sisam–İzmir `Mw 7.0` (`R_JB=70 km: 0,0450 g`) referans kaya ($V_{S30}=800\text{ m/s}$) senaryoları üretildi.
- **Migration & API:** `eq6_earthquake_aftershock` (`52` science tablo, `117` science trigger, `131` toplam trigger) + **14 yeni salt-okunur API ucu** (mevcut `48` uç korunarak toplam **`62`** deprem API ucu). **Frontend Freeze:** `0` değişiklik. **EQ-7:** `NOT_STARTED`.
