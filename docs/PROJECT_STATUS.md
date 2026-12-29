# Proje durumu

Güncelleme 26 Kasım 2026.

| Faz | Durum | Açıklama |
| --- | --- | --- |
| Phase 0 | CLOSED | Kullanıcı 24 Kasım 2026'da Phase 0'ı ACCEPTED olarak onayladı. Kabul kaydedilerek kapatıldı. |
| Phase 0B | CLOSED | Kullanıcı 24 Kasım 2026 tarihinde ACCEPTED olarak onayladı. Python, Node, pnpm, uv, Graphify, WSL 2 ve Docker doğrulandı. Yerel Linux daemon ve hello-world smoke geçti. |
| Phase 1A | CLOSED | Teknik ve fonksiyonel ACCEPTED. Kullanıcının manuel QA sonucu 7/7 PASS. İlk yerel checkpoint `6f209f6777da` kaydedildi. |
| Phase 1A-R | CLOSED | 24 Kasım 2026 tarihinde ACCEPTED. Muğla, 10/5 km, 24/48/72 saat, H1/H2/H3/H5 önceliği ve H4/H6 koşullu kapsam onaylandı. |
| Phase 1B | CLOSED | 24 Kasım 2026 tarihinde kullanıcı teknik kapsamı ACCEPTED olarak onayladı. |
| Phase 1C | CLOSED | 24 Kasım 2026’da kabul koşulları doğrulandı ve ACCEPTED olarak kaydedildi. |
| Phase 1D | CLOSED | 24 Kasım 2026’da yerel kalite kayıtları doğrulandı ve ACCEPTED olarak kaydedildi. |
| Phase 1 genel | CLOSED | Yerel teknik temel ACCEPTED. Uzak CI sonucu GitHub kurulum raporunda izlenir. |
| Phase 2A | CLOSED | Kullanıcı talebindeki koşullara göre 24 Kasım 2026’da ACCEPTED olarak kaydedildi. Kaynak sicili, sınırlı erişim probları ve salt okunur provider readiness doğrulandı. |
| Phase 2B | CLOSED | 24 Kasım 2026'da ACCEPTED ve CLOSED olarak kaydedildi. Üç açıkça etiketlenmiş Muğla noktasında kontrollü Open-Meteo pilotu, 1.314 saatlik değer, çevrimdışı replay ve salt okunur meteoroloji API'si doğrulandı. `as_of_eligible=false` sınırlaması korunur. |
| Phase 2C | CLOSED | Bağımsız denetimle ACCEPTED. Üç canlı Muğla FIRMS yanıtı `EMPTY_VALID`. Pozitif gözlem saklama izole fixture ile doğrulandı. `coverage_status=UNKNOWN` ve `as_of_eligible=false` korunur. |
| Phase 2D | CLOSED | AFAD probu, izinli USGS pilotu ve salt okunur katalog. AFAD kalıcı saklama ve paylaşım hakkı açık. |
| Phase 2E | CLOSED | Kısıtlı tarihsel pilotlar, manifest ve karantina. Bilimsel as-of uygunluğu false. |
| Phase 2F | CLOSED | Bütünleşik doğrulama tamamlandı. |
| Phase 2 genel | CLOSED | Muğla OSM TR-48 sürüm 78 akademik pilot referansı onaylandı. |
| Phase 3 genel | CLOSED (PR #5 merge & Main CI koşuluyla) | Phase 3A, 3B/3B-R, 3C Backend ve 3C Frontend kullanıcı onayıyla tamamlandı. [Phase 3 nihai kabulü](reports/PHASE_3_FINAL_ACCEPTANCE.md) |
| Phase 3A | CLOSED | Onaylı matrise uygun review ve main CI, `aa89da497a88a20247d72dd03c6274320fe35a2c` merge checkpoint'inde doğrulandı. |
| Phase 3B | CLOSED | Kullanıcı 25 Kasım 2026'da Phase 3B ve 3B-R görsel teslimini onayladı. PR #3 merge (`dbb6b5bc`) ve Main CI (`45635620087`) 19/19 PASS ile kapatıldı. [Nihai kabul](reports/PHASE_3B_FINAL_ACCEPTANCE.md) · [Revizyon raporu](reports/PHASE_3B_R_REPORT.md) |
| Phase 3C Backend (3C.1–3C.4) | CLOSED | PR #4 merge (`b78ad1e7ce9139c68611b7054f07d4d8ae554795`) ve Main CI (`45658580522`) 19/19 PASS ile kapatıldı. Copernicus DEM GLO-30 (6 Muğla paftası), `EPSG:32635` 30 m 4 COG, 229+813=1.042 grid özeti, migration `0010_terrain_raster_foundation` ve salt okunur `/api/v1/terrain/*` API doğrulandı. [Rapor](reports/PHASE_3C_BACKEND_REPORT.md) · [80 maddelik matris](reports/PHASE_3C_BACKEND_ACCEPTANCE.md) |
| Phase 3C Frontend | CLOSED (PR #5 merge & Main CI koşuluyla) | Kullanıcı 25 Kasım 2026'da görsel teslimi onayladı. 3B Terrarium arazi, 5 topografya katmanı, Grid Topografya sekmesi, nokta örnekleme, SVG arazi profili, 19/19 kalite kapısı ve 20/20 canlı Muğla ekran görüntüsü doğrulandı. [Nihai kabul](reports/PHASE_3C_FINAL_ACCEPTANCE.md) · [Rapor](reports/PHASE_3C_FRONTEND_REPORT.md) · [45 maddelik matris](reports/PHASE_3C_FRONTEND_ACCEPTANCE_MATRIX.md) |
| Phase 3C genel | CLOSED (PR #5 merge & Main CI koşuluyla) | Backend ve Frontend kabul edildi. [Phase 3C nihai kabulü](reports/PHASE_3C_FINAL_ACCEPTANCE.md) |
| Phase 4 | IN_PROGRESS | Aktif geliştirme ajanı Google Antigravity ile yürütülmektedir. Phase 4A review aşamasındadır; Phase 4B başlatılmadı. |
| Phase 4A / 4A-R / 4A-R2 / 4A-R3 | REVIEW_REQUIRED | Çok yıllı VIIRS (2018–2025: 10.412 AOI / 14.691 bbox), Open-Meteo ERA5 (2018–2022 tam + 2023 3/5 batch = **2.322.528 saatlik satır / 25.547.808 değer**, `0` eksik; kalan batch'ler kota bekliyor), CDS ERA5-Land aylık üretim iş akışı (**`2020-02` artık yıl `%100` tamamlandı**, `4,66 MiB`, `375.840` satır / `3.382.560` skaler, `00:00→01:00 UTC` sıfırlama doğrulandı; `2021-07` `1/5` grupta checkpoint'li; 96 ay tahmini `0,437 GiB`), NOAA GFS 0.25° deterministik üretim (**2021–2025 `1.826/1.826` gün S3 erişimi**, Temmuz 2021 `6` gün `f012/f030/f054/f078` `82,45 MiB → 39 KiB`, `strict_as_of_eligible=0`; Mayıs–Ekim `12,35 GiB <= 20 GiB`, tüm yıl `24,50 GiB > 20 GiB`), VNP13A1 NDVI/EVI (**resmî v002 HDF5 QA rank-key düzeltmesi**: Mayıs `snow_ice=0`, `rank 2=Acceptable`; `h20v05` tek pafta `240` granül `13,812 GiB`, **`20/240` granül streaming tamamlandı** `1,141 GiB → 91 KiB`), VIIRS coverage (2021–2025 Mayıs–Ekim **kesin 1-to-1 `7.613` AOI çifti / `1,268 TiB`** + Şubat kontrol `580` çift; ön-kayıtlı ardışık `block_2021_fire_season_jul15_18` **`14` çift `2,396 GiB → 109,94 KiB`**, 24/48/72s pencere sürekliliği `194/193/191` nitelikli hücre, `0` geçici kalıntı), ESA WorldCover 2021 ve EFFIS 156 poligon tamamlandı. `TRAINING_READINESS`: `NOT_TRAINING_READY`. [Phase 4A-R3 raporu](reports/PHASE_4A_R3_REPORT.md) · [Çok yıllı edinim planı](WILDFIRE_MULTIYEAR_ACQUISITION_PLAN.md) · [Phase 4A-R2 raporu](reports/PHASE_4A_R2_REPORT.md) · [Phase 4A-R raporu](reports/PHASE_4A_R_REPORT.md) · [Phase 4A raporu](reports/PHASE_4A_REPORT.md) |
| Phase 4B | NOT_STARTED | Kullanıcı Phase 4A incelemesi ve açık başlangıç onayı beklenir. |
| Phase 5–14 | Planlandı | İlgili faz başlangıç onayı beklenir. |

Onaylanan kapsam Muğla pilotu ve orman yangını tehlikesi, Next.js/TypeScript, MapLibre, FastAPI modüler monolit ve bağımsız işçiler, PostgreSQL/PostGIS, Python 3.12, Node.js 24 LTS, Docker Compose ve WSL 2, CPU önceliği, 24/48/72 saat, TR/EN ve proje kapsamlı Graphify. Bilimsel eşikler adaydır. FIRMS erişimi ile meteorolojik arşiv, yayın zamanı ve bilimsel geçerleme riskleri açıktır. [Teslim raporu](reports/PHASE_0_REPORT.md) · [Risk kaydı](RISK_REGISTER.md)

[Ortam kurulumu](ENVIRONMENT_SETUP.md) · [Phase 0B teslim raporu](reports/PHASE_0B_REPORT.md)

[Phase 1A teslim raporu](reports/PHASE_1A_REPORT.md)

[Phase 1A-R teslim raporu](reports/PHASE_1A_R_REPORT.md) · [Araştırma dizini](research/README.md)

[Phase 1B teslim raporu](reports/PHASE_1B_REPORT.md) · [Nihai doğrulama](reports/PHASE_1B_FINAL_VERIFICATION.md) · [Kabul kaydı](reports/PHASE_1B_ACCEPTANCE.md)

[Phase 1C teslimi](reports/PHASE_1C_REPORT.md) · [Kabul kaydı](reports/PHASE_1C_ACCEPTANCE.md) · [Yerel operasyon komutları](OPERATIONAL_RUNBOOK.md)

[Phase 1D teslimi](reports/PHASE_1D_REPORT.md) · [Phase 1 nihai kabulü](reports/PHASE_1_FINAL_ACCEPTANCE_REPORT.md) · [Phase 2 hazırlığı](PHASE_2_READINESS.md)

[Phase 2A teslimi](reports/PHASE_2A_REPORT.md) · [Kabul kaydı](reports/PHASE_2A_ACCEPTANCE.md) · [Provider readiness](PROVIDER_READINESS.md)

[Phase 2B teslimi](reports/PHASE_2B_REPORT.md) · [Kabul kaydı](reports/PHASE_2B_ACCEPTANCE.md) · [Open-Meteo entegrasyonu](OPEN_METEO_INTEGRATION.md)

[Phase 2C teslimi](reports/PHASE_2C_REPORT.md) · [Bağımsız denetim](reports/PHASE_2C_CODEX_AUDIT.md) · [Kabul kaydı](reports/PHASE_2C_ACCEPTANCE.md) · [NASA FIRMS entegrasyonu](NASA_FIRMS_INTEGRATION.md) · [Gözlem modeli](WILDFIRE_OBSERVATION_MODEL.md) · [Devir teslim](AGENT_HANDOFF.md)

[Phase 2D](reports/PHASE_2D_REPORT.md) · [Phase 2E](reports/PHASE_2E_REPORT.md) · [Phase 2F](reports/PHASE_2F_REPORT.md) · [Phase 2 kabul matrisi](reports/PHASE_2_FINAL_ACCEPTANCE.md)

[Muğla pilot referansı kabulü](MUGLA_PILOT_BOUNDARY.md). Phase 2 kapanış kayıtları PR #1 merge ve main kalite koşusunun başarısıyla yürürlüğe girer.

[Phase 3A teslimi](reports/PHASE_3A_REPORT.md) · [90 maddelik kabul kaydı](reports/PHASE_3A_ACCEPTANCE.md) · [Phase 3B nihai kabulü](reports/PHASE_3B_FINAL_ACCEPTANCE.md) · [Phase 3C hazırlığı](PHASE_3_READINESS.md)


---

## WF-ARCHIVE-R + WF-DATASET-R + WF-DATASET-R2 Güncellemesi (2026-12-29)

- **Branch / Worktree:** `antigravity/wildfire-wf-archive-dataset` (PR `#69`, baz: `antigravity/wf-4b-prep-dataset-foundation` `b1e6f27`)
- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · **`MODEL_DATA_INSUFFICIENT`** (önceki canlı Kaggle v34 denetimi `8.184 PASS / 5 FAIL` ile tamamlandı; R2 uzlaştırma ve gerçek batch dataset üretimi henüz canlı Kaggle'da çalıştırılmadı: **`NOT_RUN`**)
- **WF-DATASET-R2 Teslimatları:**
  - Beş `pkg-04` legacy pilot kaydı için append-only `VERIFIED_LEGACY_PILOT_REUSE` uzlaştırma motoru (orijinal `commit_journal.jsonl` değiştirilmez, sahte `PAIR_COMMITTED` üretilmez).
  - `8.193 / 8.189 / 8.203` kesin küme kanıtı: 4 taşma çifti + `block_2021_fire_season_jul15_18` 14 çiftinin `14/14` `pkg-05` kesişimi kanıtlandı (`canonical_archive_integrity_status` vs `historical_cumulative_counter_status` ayrı raporlanır).
  - Checkpoint v34 güvenli geçiş (`APPROVED_PRIOR_BUNDLE_SHA256S`) + `verify_and_reuse_audit_evidence()` (`8.184` çift için `0 B` yeniden okuma) + `SpatialCoverageAccumulator` kalıcı state.
  - Gerçek `WildfireFeatureStore` (`feature_store.py`) + kompakt SHA-256 doğrulamalı Muğla Feature Bundle v1 (`4,316 MiB`, SHA-256 `bb25a4d859ce5b0a5501452ebbe39c6542ed16bd5d79b7ed46f0f0b1ece12952`) + güncellenmiş R2 Source Bundle (`68.710 B`, SHA-256 `dd807c95dd8092223e0ef36fd73af6a4ac34f4eb638ced998cb688bb9ec73cb7`).
  - Sınırlı RAM yıl-ay bölümlü çok oturumlu resumable `run_batch_dataset_production`, tüm oturumlar üzerinden toplu QA ve 3 çalışma modlu (`AUDIT_RECONCILIATION_ONLY`, `FEATURE_PREFLIGHT_ONLY`, `APPROVED_DATASET_PRODUCTION`), 3 ayrı Secret + `GDRIVE_OAUTH_JSON` destekli Private CPU-only Kaggle notebook.
  - Doğrulama: `15/15` WF-DATASET-R2 pytest PASS, `85/85` tüm wildfire pytest PASS, `ruff` `0`, strict `mypy` `0` (10 dosya), 9 Türkçe R2 raporu.
- **Korunan Sınırlar & Açık Güvenlik:** `raw_viirs_bytes_downloaded = 0 B`, `production/` salt okunur, `is_national_coverage = false`, `apps/web/` = `0` değişiklik, model eğitimi = `NOT_STARTED`, `lightgbm==4.7.0` (`CVE-2026-92786`, fix yok) eğitimde bloke, `main` merge = yapılmadı.
