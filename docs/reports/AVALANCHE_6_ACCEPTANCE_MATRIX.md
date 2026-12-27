# AFET360 — AVALANCHE-6 Kabul Matrisi (`AVALANCHE_6_ACCEPTANCE_MATRIX`)

**Tarih:** 27 Aralık 2026 · **Branch:** `antigravity/avalanche-av6-runout-modeling` · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

| Kapı | Gereksinim | Gerçek Kanıt | Durum |
| --- | --- | --- | --- |
| **A01** | AV-5R kritik kabul kapıları PASS | PR #49 HEAD `5e50fd1e5a8b6d1ba6185ddd7ef68ff9c4767a02`, Exact-Head CI `52111409169` `SUCCESS` (`19/19`), AV-4R Peak RSS `747,34 MiB` | **`PASS`** |
| **A02** | DEM ve PRA artifact SHA-256 | 6 pilot DEM paftası + AV-4R `v2r_memopt` + AV-5R + AV-2R SHA-256 zinciri doğrulandı | **`PASS`** |
| **A03** | Geometri geçerliliği | `643/643` PRA, `643/643` güzergâh, `2.572/2.572` zarf geçerli | **`PASS`** |
| **A04** | CRS, alan ve mesafe doğrulaması | WGS84 `EPSG:4326` + `pyproj.Geod` geodezik alan ve metrik adım mesafeleri | **`PASS`** |
| **A05** | Tile sınırı ve eksik DEM koruması | Eksik DEM → `INSUFFICIENT_TERRAIN_SUPPORT`, kenar → `BOUNDARY_CENSORED` (sentetik & gerçek testli) | **`PASS`** |
| **A06** | AOI sınırı sansürleme | `535` tam iç vs `108` AOI-sınır PRA ayrı gruplandı; `1` güzergâh kenar sansürü | **`PASS`** |
| **A07** | Sentetik topoğrafik profil regresyonları | `test_av6_synthetic_topographic_profile_beta_point_scenarios_and_censoring` PASS | **`PASS`** |
| **A08** | α–β yöntem ve kalibrasyon ayrımı | `616/643` β-noktası; Norveç regresyonu `FOREIGN_REFERENCE_NOT_CALIBRATED_FOR_TURKIYE` | **`PASS`** |
| **A09** | Senaryo duyarlılık analizi | 4 sabit ulaşım açısı senaryosu (`28°/24°/20°/18°`) monotonik duyarlılık doğrulandı | **`PASS`** |
| **A10** | Dinamik çözücü durumu dürüst raporlandı | `DYNAMIC_SOLVER_NOT_RUN` (AvaFrame 2.2.1 `numpy<2.0` / Cython / >30 MiB / GPL-3.0); `0` sahte çıktı | **`PASS`** |
| **A11** | Gerçek gözlem ve senaryo ayrımı | `0/11` footprint → `NOT_VALIDATED_NO_OBSERVED_FOOTPRINTS`, `iou_computed=false` | **`NOT_VALIDATED`** |
| **A12** | Mekânsal çift sayım koruması | `unary_union` ile `S4_ALPHA18`'de `11,3341 km²` çift sayım önlendi | **`PASS`** |
| **A13** | Artifact deterministik yeniden üretim | `av6_runout_modeling_summary.json` SHA-256 `45f413e1...` + 12 pilot GeoJSON SHA-256 | **`PASS`** |
| **A14** | Migration ve API sözleşmesi | `av_0007_runout_modeling` (`80` tablo, `0 BYTEA`, `afet360_app` SELECT-only) + `107` salt okunur GET | **`PASS`** |
| **A15** | Kaynak bütçeleri | `0 B` DEM, `0,91 MiB <= 180 MiB` transfer, `10,62 MiB <= 1,5 GiB` disk, `186,54 MiB <= 2.048 MiB` RSS | **`PASS`** |
| **A16** | Exact-head Full CI 19/19 PASS | Push ve Draft PR sonrası doğrulanacak (`PENDING_CI_RUN`) | `PENDING_CI_RUN` |
| — | Yerel İzole PostGIS Import | Yerel Docker Desktop daemon kapalı | `NOT_RUN` |
