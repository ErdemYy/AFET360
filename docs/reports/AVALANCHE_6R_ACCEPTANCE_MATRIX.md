# AFET360 — AVALANCHE-6R Kabul Kapıları Matrisi (R01–R16)

**Tarih:** 27 Aralık 2026 · **Revizyon:** `av6r.v2` · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

| Kapı | Kriter | Durum | Kanıt |
| --- | --- | --- | --- |
| **R01** | Girdi SHA-256 ve kaynak provenance bütünlüğü | **PASS** | `10/10` üst girdi SHA-256 (AV-4R, AV-5R, AV-2R, geoBoundaries, 6 DEM) önceki manifestle eşleşti |
| **R02** | Yatay mesafe ve güzergâh mesafesi ayrımı | **PASS** | 4 mesafe alanı ayrı (`along_track`, `horizontal_start_to_endpoint`, `vertical_drop`, `local_step`) |
| **R03** | Kıvrımlı güzergâh analitik testi | **PASS** | `test_av6r_curved_path_distance_separation_and_alpha_beta_analytical` PASS |
| **R04** | α–β yöntem doğrulaması ve kalibrasyon sınırı | **PASS** | Bakkehøi, Domaas & Lied (1983, n=206) `0,96β - 1,4°`, `FOREIGN_REFERENCE_NOT_CALIBRATED_FOR_TURKIYE` |
| **R05** | Eksik DEM ve maksimum adım fail-closed davranışı | **PASS** | 6 sonlanma statüsü, `uphill_tolerance_allowed=false`, `MAX_STEPS_REACHED_NON_PHYSICAL_TRUNCATION` |
| **R06** | AOI ve hesaplama sınırı ayrımı | **PASS** | `crossed_pilot_aoi=90`, `hit_compute_window=0`, `hit_dem_tile=0`, `535/108` PRA ayrımı |
| **R07** | Geometrik koridor varsayımlarının açıklanması | **PASS** | Tarafsız 4 kimlik, `0,0°` tolerans, `0/1/2 px` duyarlılık, `0` kopuk hücre, `0` monotonluk ihlali, overshoot ölçüldü |
| **R08** | PRA başlangıç pikseli ve duyarlılık QA | **PASS** | `643/643` en yüksek geçerli piksel (`0` fallback), `hakkari_cilo` çoklu tohum (`0,5574×` / `0,6721×`) |
| **R09** | Geodezik alan ve delik/parçalı poligon QA | **PASS** | `compute_geodesic_area_m2` ters yönlü delik/MultiPolygon ve sıfır alanlı temas testleri PASS |
| **R10** | Gerçek il sınırı kesişimleri | **PASS** | 81 gerçek il kesişimi (`9` kesişen il: 6 atanmış + Artvin, Kayseri, Trabzon taşmaları) |
| **R11** | Dört senaryonun tam geometri artifact'ları | **PASS** | 40 tam V2 artifact (`24` senaryo GeoJSON, `6` güzergâh, `6` profil, `4` ulusal birleşim); V1 korundu |
| **R12** | Deterministik bilimsel payload round-trip | **PASS** | İki bağımsız koşturmada `deterministic_core_sha256` bit-birebir eşleşti |
| **R13** | AV-5R crosswalk alan muhasebesi | **PASS** | `233,3564` vs `232,8547 km²` (`+0,5018 km²`), `20,47 m²` yuvarlama, `26` geometrik vs `6` serili hücre ayrıldı |
| **R14** | Mevcut 107 GET sözleşmesiyle geriye uyumluluk | **PASS** | OpenAPI tam `107` salt okunur GET; `LEGACY_SCENARIO_ID_MAP` ile eski/yeni ID uyumlu |
| **R15** | Kaynak bütçesi ve regresyon testleri | **PASS** | `0 B` transfer (`<=10 MiB`), `78,39 MiB` disk (`<=1 GiB`), `495,07 MiB` RSS (`<=2.048 MiB`), `78/78` pytest PASS |
| **R16** | Exact-head Full CI 19/19 PASS | **PENDING_PUSH** | PR #50 push sonrası exact-head CI ile doğrulanacak |
