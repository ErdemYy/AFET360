# AFET360 Deprem Modülü — EQ-5 Faz Raporu (Mekânsal-Zamansal Kümelendirme ve Mekânsal İstatistik)

**Faz:** `EQ-5` · **Durum:** `REVIEW_REQUIRED` · **Tarih:** 2026-11-28  
**Branch:** `antigravity/earthquake-eq0-foundation` · **Draft PR:** `#7` · **Otomatik Toplama:** `DISABLED`

---

## 1. EQ-4 İnceleme Çözümü ve Kapanış Özeti

EQ-5 öncesinde EQ-4 incelemesindeki tüm bilimsel ve teknik eksikler giderilerek **EQ-4 -> `ACCEPTED / CLOSED`** konumuna alınmıştır ([EQ_4_REVIEW_RESOLUTION.md](EQ_4_REVIEW_RESOLUTION.md), commit `ff92d52`):
- **EMSC Tam Kurtarma & `eq4-mugla-offshore-lowmag-v2`:** `17/17` yıllık pencere `COVERAGE_COMPLETE` (`expected=30.386`, `returned=30.386`, `unique=30.350`, `+21.643` yeni EMSC kaydı, `15,82 MiB` ağ, `124,93 MiB` disk, `641,2 MiB` RAM) → `72.729` sağlayıcı kaydı → **`48.934` canonical olay** (`23.393` çok kaynaklı, `206` belirsiz kuyruk). Mevcut `v1`, `eq2-aegean-v1` ve `gem-gaf-db-harmonized-v1` korundu.
- **Gutenberg–Richter Kök Neden & Monte Carlo:** Yarım adım ızgara hizalama düzeltildi + Tinti–Mulargia (1987) kesin ayrık MLE eklendi; 18 hücre × 200 tekrar = **3.600 sentetik katalog** (`0` hata, 18/18 hücrede %95 CI kapsama `[%92,5, %97,5]`).
- **`EQ-H2` v2 Yeniden Değerlendirme:** Muğla `0.75°` ızgarada mekânsal $M_c \in [2.0, 3.0]$ ($\Delta M_c = 1.0$) doğrulandı → **`PARTIALLY_SUPPORTED`**.
- **Graphify Manifest Düzeltmesi:** `scripts/update_graphify_manifest.py` ile tam 64 karakterlik deterministik `manifest_sha256` sağlandı.

---

## 2. EQ-5 Bilimsel Sonuçlar (`eq5_scientific_studies_summary.json`)

### 2.1 Tam Cohort Kümelendirme (`109,56 s` toplam, tepe çalışma RAM `32,88 MiB < 2 GiB`)

| Cohort & Snapshot | Algoritma | Olay ($N$) | Küme | Gürültü (%) | En Büyük Küme | Süre (s) | Tepe RAM (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `eq2-aegean-v1` (`M >= 3.5`) | `DBSCAN` (`15 km, min=10`) | 11.026 | 17 | 354 (%3,2) | 6.356 | 2,94 | 14,78 |
| `eq2-aegean-v1` (`M >= 3.5`) | `ST_DBSCAN` (`15 km, 168 h, min=10`) | 11.026 | **58** | 7.767 (%70,4) | 908 | 2,30 | 12,58 |
| `eq2-aegean-v1` (`M >= 3.5`) | `HDBSCAN` (`mcs=20, ms=10`) | 11.026 | **70** | 3.911 (%35,5) | 1.074 | 7,89 | 32,88 |
| `eq4-mugla-offshore-lowmag-v2` (`M >= 2.0`) | `DBSCAN` (`8 km, min=15`) | 48.934 | 4 | 222 (%0,5) | 48.515 *(2B zincirleme)* | 16,14 | 15,82 |
| `eq4-mugla-offshore-lowmag-v2` (`M >= 2.0`) | `ST_DBSCAN` (`10 km, 72 h, min=15`) | 48.934 | **204** | 29.688 (%60,7) | **2.916** *(2017 Bodrum–Kos)* | 9,84 | 3,96 |
| `eq4-mugla-offshore-lowmag-v2` (`M >= 3.0`) | `ST_DBSCAN` (`12 km, 168 h, min=8`) | 4.922 | 38 | 3.082 (%62,6) | 423 | 0,95 | 5,55 |
| `eq4-mugla-offshore-lowmag-v2` (`M >= 3.0`) | `HDBSCAN` (`mcs=15, ms=8`) | 4.922 | **40** | 1.397 (%28,4) | 575 | 3,77 | 14,76 |

### 2.2 KDE, Moran's I, En Yakın Komşu Fizibilitesi ve `EQ-H3`

- **KDE (`events_per_km2_per_year`):** Ege (`0.25°, h=20 km`) maks `0,013524`, ort `0,001160`; Muğla `M>=3.0` (`0.20°, h=12 km`) maks `0,027350`, ort `0,003529`.
- **Moran's I (`499` permütasyon):** Ege Queen `I = 0,1581 (p = 0,006)`, Ege 75 km `I = 0,1581 (p = 0,006)`, Muğla `M>=3.0` Queen `I = 0,1397 (p = 0,016)` → tümü `VALID`.
- **Zaliapin–Ben-Zion Fizibilitesi:** Muğla v2 `MW_FAMILY` (`Mc=3.6`, sansürsüz): `FEASIBLE_RESEARCH_ONLY` (`%37,7` geçici kümeli); `ML_FAMILY` (`Mc=2.0`, `LEFT_CENSORED`): `LIMITED_BY_CENSORED_MC_OR_SCALE_MIX`.
- **Aktif Fay Yakınlığı & `EQ-H3`:** Gözlenen kümeli medyan `7,100 km` vs Homogeneous Poisson `11,713 km` (`-4,613 km, p = 0,002`) ve Spatially Restricted Randomization `8,887 km` (`-1,787 km, p = 0,002`) → **`EQ-H3 = PARTIALLY_SUPPORTED`** (`causal_attribution = NOT_ESTABLISHED`, `2D_SURFACE_TRACE_ONLY`).

---

## 3. Altyapı, API, Frontend Freeze & İzolasyon

- **Migration:** `eq5_earthquake_clustering` (`down_revision = eq4_earthquake_seismicity`), 6 yeni değişmez `science` tablosu (`47` science tablo, `107` science trigger, `121` toplam trigger), PostGIS GiST indeksi.
- **API:** 11 yeni salt-okunur `/api/v1/earthquakes/clustering/*` ucu (mevcut `37` uç korunarak toplam **`48`** uç).
- **Frontend Freeze:** `apps/web/` altında **`0`** değişiklik. **Wildfire İzolasyonu:** Ana worktree ve PR #6 dokunulmadı. **EQ-6:** `NOT_STARTED`.
