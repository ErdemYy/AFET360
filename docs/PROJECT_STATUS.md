# Proje durumu

Güncelleme 9 Aralık 2026.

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
| Phase 4A / 4A-R / 4A-R2 / 4A-R3 | REVIEW_REQUIRED | Çok yıllı VIIRS (2018–2025: 10.412 AOI / 14.691 bbox), Open-Meteo ERA5 (**37/40 batch**, 2018–2024 tam + 2025 2/5 = `3.059.496` saatlik satır / `33.654.456` değer, `0` eksik; 3 batch kaldı), CDS ERA5-Land (**10/96 ay tamam** `2018-01..08`, `2020-02`, `2021-07` + `2018-09` `3/5` kısmi), NOAA GFS 0.25° (**6/990 gün** `82,45 MiB → 38,85 KiB`, `strict_as_of=0`), VNP13A1 NDVI (**20/240 granül** `1,141 GiB → 91,29 KiB`), ESA WorldCover 2021, Copernicus DEM ve EFFIS 156 poligon. VIIRS coverage (`pkg-04..31`) Google Colab üzerinde `IN_PROGRESS — USER_MANAGED`. `TRAINING_READINESS`: `NOT_TRAINING_READY`. |
| WF-4A-PARALLEL-ACQUISITION-AUDIT | ACCEPTED / CLOSED | 6 Aralık 2026: `65,72 KiB` prob, `21/21` pytest, Gitleaks false-positive kapısı (`rc=0, findings=0`), stale PID (`22680`) temizliği ve kanonik checkpoint uzlaştırmasıyla kapatıldı. [Kapanış Kaydı](reports/WF_4A_PARALLEL_ACQUISITION_AUDIT_CLOSURE.md) |
| WF-4A-PARALLEL-PRODUCTION-RECOVERY | ACCEPTED / CLOSED — PRIMARY_PERIOD_COMPLETED | 9 Aralık 2026: Yerel birincil 2021–2025 + 2020-Q4 warm-up kapanışı doğrulandı (`0` aktif süreç, `0 B` geçici kalıntı, `989,60 MiB` yerel arşiv): Open-Meteo `40/40`, CDS ERA5-Land `73/96` (`60/60` birincil + `3/3` warm-up + `10` tarihsel; `365/365` `.nc` geçerli; `23` ay `OPTIONAL`), NOAA GFS `990/990` (`990/990` SHA-256 TAM, `strict_as_of=0`), NASA VNP13A1 `v002` `232/232` benzersiz 16-günlük kompozit (8-günlük kayan adım; `230/230` 2021–2025 + `2` pre-2021; `232/232` SHA-256 TAM, 8 CMR yıl-sınırı tekrarı uzlaştırıldı), FIRMS `1.360/1.360`, EFFIS `156/156`, WorldCover `1.042/1.042`, DEM `1.042/1.042`, yerel VIIRS `14` pilot çifti. [Kapanış Raporu](reports/WF_4A_LOCAL_RECOVERY_CLOSURE_REPORT.md) · [Arşiv Manifesti](WILDFIRE_LOCAL_SCIENTIFIC_ARCHIVE_MANIFEST.md) · [NDVI Uzlaştırma](WILDFIRE_NDVI_COVERAGE_RECONCILIATION.md) |
| Global WF-4A | IN_PROGRESS — WAITING_FOR_VIIRS | Yerel kaynaklar donduruldu; Google Colab VIIRS `pkg-04..pkg-31` tamamlanıp yerel arşivle uzlaştırılana kadar `IN_PROGRESS` kalır. `TRAINING_READINESS = NOT_TRAINING_READY`, `negative_label_count = 0`. |
| WF-4B-PRE-ASSEMBLY-READINESS | READY — WAITING_FOR_VIIRS | 10 Aralık 2026: `46` donmuş özellikten `41` VIIRS-bağımsız özellik (`40` doğrudan staged + `1` split-fit erteli) için `7` doğrulanmış staging artefaktı (`is_model_ready_final_dataset=false`) üretildi; `5` VIIRS-bağımlı özellik ve etiket kapısı `BLOCKED_VIIRS`. `pnpm-audit` güvenlik kapısı `pnpm-workspace.yaml` scoped override + `pnpm-lock.yaml` ile kapatıldı. [Ön Hazırlık Raporu](reports/WF_4B_PRE_ASSEMBLY_READINESS_REPORT.md) · [46 Özellik Matrisi](WILDFIRE_FEATURE_READINESS_MATRIX.md) · [VIIRS İçe Aktarım Kılavuzu](WILDFIRE_FINAL_VIIRS_IMPORT_RUNBOOK.md) · [Dataset İnşa Kapısı](WILDFIRE_REAL_DATASET_BUILD_GATE.md) |
| Earthquake (EQ-9) | ACCEPTED / CLOSED (FROZEN) | `LOCAL_RESEARCH_READY` (`0b73b711016fd99483de24836abb0ea8c3161784`). Deprem geliştirmesi dondurulmuştur. |
| Wildfire ML Prep (WF-4B/4C/4D-PREP) | ACCEPTED / CLOSED (ML_PREPARATION_FREEZE) | 46 özellik / 7 grup / 24-48-72s hazırlık altyapısı donduruldu; gerçek dataset build ve model eğitimi `NOT_STARTED`. |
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
