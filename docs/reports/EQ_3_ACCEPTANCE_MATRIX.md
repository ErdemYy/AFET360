# AFET360 Deprem Modülü — EQ-3 Kabul Matrisi

**Faz:** `EQ-3` · **Tarih:** 2026-11-27 · **Durum:** `ACCEPTED / CLOSED` (Review CI `46038494269` + [EQ_3_CLOSURE_REPORT.md](EQ_3_CLOSURE_REPORT.md))

| # | Kabul Kriteri | Durum | Kanıt |
| ---: | --- | --- | --- |
| 1 | EQ-2 230/230 payda muhasebesi, ayrıştırılmış metrikler ve hard-negative denetimi tamamlandı | **PASS** | `docs/reports/EQ_2_REVIEW_RESOLUTION.md`, `81ae7f0` |
| 2 | Wildfire izolasyonu (ana worktree, `.venv`, `.env`, `.local/research/wildfire/`, PR #6) korundu | **PASS** | Başlangıç + final salt-okunur izolasyon denetimi |
| 3 | GEM GAF-DB `CC-BY-SA-4.0` veri lisansı, pinned commit ve DOI doğrulandı | **PASS** | `EARTHQUAKE_FAULT_LICENCE_MANIFEST.md` (`56816508ad92`) |
| 4 | Kontrollü indirme bütçeler içinde kaldı (`10,16 MiB` < `50 MiB` ağ, `< 250 MiB` disk) | **PASS** | `.local/research/earthquake/faults/gem-gaf-v1/download_manifest.json` |
| 5 | MTA, AFAD, KOERI ve EFEHR lisans/erişim engelleri fail-closed korundu | **PASS** | `faults.py::get_fault_readiness`, `test_earthquake_eq3.py` |
| 6 | Ham değişmez geometri (`RAW_IMMUTABLE`) ve kırpılmış türev (`DERIVED_AOI_CLIPPED`) ayrıldı | **PASS** | `faults.py`, `earthquake_fault_geometry_revisions` |
| 7 | `eq3.outer_buffer.v1` (`0.5°`) `outer_buffer_is_new_aoi = false` olarak uygulandı | **PASS** | `faults.py`, `eq3_earthquake_active_faults.sql` |
| 8 | Gerçek nokta-doğru WGS84 jeodezik mesafe (`< 1 m`, köşe-tabanlı değil, tek UTM değil) doğrulandı | **PASS** | `test_analytical_point_to_line_geodesic_not_vertex_only` |
| 9 | Sınır etkisi (`OK`, `BOUNDARY_LIMITED`, `INSUFFICIENT_FAULT_COVERAGE`) ve 2B/nedensellik sınırları uygulandı | **PASS** | `faults.py`, `test_proximity_edge_effects_and_scientific_boundaries` |
| 10 | Eklemeli değişmez PostGIS migration (`eq3_earthquake_active_faults`) + GiST indeksler + 8 trigger | **PASS** | `eq3_earthquake_active_faults.{py,sql}` + Review CI |
| 11 | 7 salt-okunur EQ-3 API uç noktası (mevcut 19 uç nokta korunarak) + sınırlı GeoJSON eklendi | **PASS** | `routes.py`, `test_earthquake_eq3.py` |
| 12 | Gerçek Ege pilotu (`215` segment, `47` Muğla offshore, `11.026` canonical olay) çalıştırıldı | **PASS** | `EARTHQUAKE_ACTIVE_FAULT_DATASET.md`, `EARTHQUAKE_FAULT_PROXIMITY_VALIDATION.md` |
| 13 | Frontend değişikliği `0`, otomatik toplama `DISABLED`, EQ-4+ kapsam dışı tutuldu | **PASS** | `git diff --stat main -- apps/web/` |
| 14 | İzole Graphify güncellendi ve gizli anahtar taraması `0` bulgu verdi | **PASS** | `AFET360-Earthquake/graphify-out/` + local `secret_scan` |
| 15 | Review CI tüm kapıları (`19/19`) yeşil geçti | **PASS** | Review CI `46038494269` (`6a58628`): 19/19 PASS (`222 passed, 1 skipped` — atlanan test EQ-3 kapanışında tespit edilip düzeltildi) |
