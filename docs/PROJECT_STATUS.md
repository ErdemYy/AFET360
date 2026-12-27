# Proje durumu

Güncelleme 4 Aralık 2026.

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
| Phase 4 | NOT_STARTED | Aktif geliştirme ajanı Antigravity ile sürdürülecektir; kullanıcı başlangıç onayı beklenir. [Phase 4A hazırlığı](PHASE_4A_READINESS.md) |
| Phase 4A | IN_PROGRESS / REVIEW_REQUIRED | Orman yangını tarihsel veri edinimi (31 paket, PR #6) ayrı wildfire worktree'sinde sürdürülür. |
| Phase 4B | NOT_STARTED | Kullanıcı başlangıç onayı beklenir. |
| Earthquake EQ-0 | ACCEPTED / CLOSED | İzole worktree, araştırma protokolü ve mimari temel kabul edildi. |
| Earthquake EQ-1 | ACCEPTED / CLOSED | USGS/EMSC/ISC kaynak adaptörleri, `eq1_earthquake_source_foundation` ve 6 API uç noktası kabul edildi. |
| Earthquake EQ-2 | ACCEPTED / CLOSED | 56 yıllık Ege kataloğu (`19.582` kayıt -> `11.026` canonical), `eq2_earthquake_reconciliation`, 230/230 payda muhasebesi ve `371` hard-negative denetimiyle kapatıldı ([EQ_2_REVIEW_RESOLUTION.md](reports/EQ_2_REVIEW_RESOLUTION.md)). |
| Earthquake EQ-3 | ACCEPTED / CLOSED | GEM GAF-DB (`CC-BY-SA-4.0`, `215` tamponlu Ege / `47` Muğla segmenti), WGS84 nokta-doğru jeodezik yakınlık motoru, `eq3_earthquake_active_faults` ve 7 salt-okunur API uç noktası Review CI `46038494269` ile kapatıldı ([EQ_3_CLOSURE_REPORT.md](reports/EQ_3_CLOSURE_REPORT.md)). |
| Earthquake EQ-4 | ACCEPTED / CLOSED | `eq4-mugla-offshore-lowmag-v1` / `v2`, MAXC/GFT/MBS, Gutenberg–Richter MLE + bootstrap, zamansal/mekânsal $M_c$, 11 `/analytics/*` API ucu ([EQ_4_REPORT.md](reports/EQ_4_REPORT.md)). |
| Earthquake EQ-5 | ACCEPTED / CLOSED | DBSCAN, Exact Prim HDBSCAN, ST-DBSCAN, KDE, Moran's I ve fay-küme yakınlığı (`EQ-H3 = PARTIALLY_SUPPORTED`) kabul edildi. |
| Earthquake EQ-6 | ACCEPTED / CLOSED | 5 referans dizi/kohort, Gardner–Knopoff & Zaliapin–Ben-Zion, Omori–Utsu, Båth, Poisson, Temporal ETAS, 3 GMM senaryosu ve ESHM20 metadata kabul edildi. |
| Earthquake EQ-7 | ACCEPTED / CLOSED | Backend entegrasyonu, canlı izole PostGIS doğrulaması ve Review CI `46157906232` (`19/19 PASS`) ile kapatıldı. |
| Earthquake EQ-7R | ACCEPTED / CLOSED | Tam arşiv aktarımı (`40.710` izinli revizyon, `103.832` snapshot-bazlı kanonik üyelik, `11.026` Ege proximity), `63/63` canlı API, `28/28` idempotency, Review CI `46161331685` (`19/19 PASS`) ve [EARTHQUAKE_BACKEND_FREEZE.md](earthquake/EARTHQUAKE_BACKEND_FREEZE.md) ile donduruldu. |
| Earthquake EQ-8A | ACCEPTED / CLOSED | Kullanıcı görsel kabulü, Full 19/19 ve Review CI doğrulandı. [Kapanış raporu](reports/EQ_8A_CLOSURE_REPORT.md) |
| Earthquake EQ-8B | ACCEPTED / CLOSED — DOCUMENTED_LIMITATIONS | 2 Aralık 2026 kullanıcı kabulü. Muğla pilotu ve geniş katalog sınırı belgelendi. [Kapanış](reports/EQ_8B_CLOSURE_REPORT.md) |
| Earthquake EQ-8C | ACCEPTED / CLOSED — DOCUMENTED_LIMITATIONS | 2 Aralık 2026 kullanıcı kabulü. [Kapanış](reports/EQ_8C_CLOSURE_REPORT.md) · [Kabul matrisi](reports/EQ_8C_ACCEPTANCE_MATRIX.md) |
| Earthquake EQ-8D | ACCEPTED / CLOSED — TECHNICAL_RECOVERED_EQ_BE1 | Görsel kabul + EQ-BE1 ile Sisam (`2020_Samos_Izmir_M3.5_R70km_v2`) ve 5 retrospektif holdout kurtarıldı. [Kapanış](reports/EQ_8D_CLOSURE_REPORT.md) |
| Earthquake EQ-8E | ACCEPTED / CLOSED — TECHNICAL_RECOVERED_EQ_BE1 | Görsel kabul + EQ-BE1 ile 3 EQ-7R ASB14 GMM senaryosu ve kalıcı ESHM20 metadata kurtarıldı; sayısal ESHM20 EQ-BE3 kapsamındadır. [Kapanış](reports/EQ_8E_CLOSURE_REPORT.md) |
| Earthquake EQ-8F | ACCEPTED / CLOSED — DOCUMENTED_LIMITATIONS | Kullanıcı kabulü kaydedildi; teknik sınırlamalar korunur. [Teslim](reports/EQ_8F_REPORT.md) |
| Earthquake EQ-BE1 | ACCEPTED / CLOSED | Kapanış referansı `019234cc`, Review CI `47095329513` (`SUCCESS`), Push CI `47095322085` (`SUCCESS`), 36/36 matris, 276/276 CI Pytest, 28/28 Edge. [Kapanış](reports/EQ_BE1_CLOSURE_REPORT.md) · [Rapor](reports/EQ_BE1_REPORT.md) |
| Earthquake EQ-BE2 | ACCEPTED / CLOSED | Kapanış referansı `ee7c8770`, Review CI `47156452287` (`SUCCESS`), Push CI `47156438413` (`SUCCESS`), 21/21 matris, 282/282 CI Pytest, 28/28 Edge, `71` GET ucu, `statement_timeout=8000ms` (ağır rotalar) doğrulandı. [Kapanış](reports/EQ_BE2_CLOSURE_REPORT.md) · [Rapor](reports/EQ_BE2_REPORT.md) · [Kabul Matrisi](reports/EQ_BE2_ACCEPTANCE_MATRIX.md) |
| Earthquake EQ-BE3 | ACCEPTED / CLOSED — DOCUMENTED_PRODUCT_LIMITATION | Canlı yerel Docker/PostGIS (`afet360_eq_runtime_pgdata`) migrasyonu (`eq_be3_eshm20_numerical_hazard`), `252` eğri + `8` COG idempotent aktarımı, restart `33/33` tablo & `16/16` SHA-256, `5/5` canlı sayısal API (`76` GET), canlı `28/28` Edge PASS (`0` frontend değişikliği), Review CI `47298867189` & Push CI `47298855869` `SUCCESS`; `SA[1.00s]` harita engeli belgelenerek EQ-BE4'e aktarıldı. [Kapanış](reports/EQ_BE3_CLOSURE_REPORT.md) · [Rapor](reports/EQ_BE3_REPORT.md) · [Kabul Matrisi](reports/EQ_BE3_ACCEPTANCE_MATRIX.md) |
| Earthquake EQ-BE4 | ACCEPTED / CLOSED — DOCUMENTED_LIMITATIONS | [Kapanış](reports/EQ_BE4_CLOSURE_REPORT.md) ·  `SA[1.00s]` harita kurtarma denetimi (`0.5°×0.5°` ETH `HTTP 500` `BLOCKED_UPSTREAM`, `8` COG & `84` `SA[1.00s]` eğri korundu); MapLibre hazard PNG tile (`p50=19.61 ms`, `NoData` şeffaf); Atlas density (`reconciled=true`, `p50=82.78 ms`); yerel PostGIS `ST_AsMVT` vector tile (`p50=48–65 ms`, `LOCAL_RESEARCH_ONLY`); migrasyon `eq_be4_advanced_scientific` (`34` deprem tablosu, `82` GET ucu, `15` kalıcı STAI/Omori ortak NHPP belirsizlik/duyarlılık çalışması); restart `34/34` tablo & `17/17` SHA-256, `28/28` canlı Edge PASS (`0` frontend değişikliği) ve birleşik final Codex handoff. [Rapor](reports/EQ_BE4_REPORT.md) · [Kabul Matrisi](reports/EQ_BE4_ACCEPTANCE_MATRIX.md) · [Final Codex Devri](earthquake/EARTHQUAKE_FINAL_CODEX_INTEGRATION_HANDOFF.md) |
| Earthquake EQ-FI | ACCEPTED / CLOSED — DOCUMENTED_LIMITATIONS | [Kullanıcı görsel kabulü ve kapanış](reports/EQ_FI_CLOSURE_REPORT.md) · 19 yeni GET yolu ve mevcut araştırma sonuçları sekiz yüzeye bağlandı. [Entegrasyon](earthquake/EARTHQUAKE_FINAL_FRONTEND_INTEGRATION.md) · [Teslim](reports/EQ_FI_REPORT.md) |
| Earthquake EQ-9 | ACCEPTED / CLOSED — DOCUMENTED_LIMITATIONS | Deprem geliştirmesi `FROZEN`, yerel modül `LOCAL_RESEARCH_READY`. Açık yayın `NOT_AUTHORIZED`, main birleşimi `NOT_PERFORMED`. Wildfire entegrasyonu `WAITING_FOR_WILDFIRE_COMPLETION`. [Kapanış](reports/EQ_9_CLOSURE_REPORT.md) · [Kabul matrisi](reports/EQ_9_ACCEPTANCE_MATRIX.md) |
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
