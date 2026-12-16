# Proje durumu

Güncelleme 15 Aralık 2026 (LS-0 dalı).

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
| Phase 4 (PR #6 / #8 / #9) | IN_PROGRESS (diğer dallarda) | Wildfire Phase 4A yerel kurtarma, WF-4B/4C/4D-PREP ve Colab VIIRS bulut edinimi ayrı geliştirme dallarında sürdürülür; bu dalda değiştirilmedi. |
| Phase 6 — Flood (PR #10–#13) | REVIEW_REQUIRED (diğer dallarda) | Flood Foundation, Historical Events, Analysis ve görsel kabulü onaylı Frontend (`77f5d85378033de4301f37698abc9d542a2d1814`, CI `49587862180 SUCCESS`) ayrı geliştirme dallarındadır; bu dalda değiştirilmedi. |
| Phase 7 — Earthquake (PR #7) | ACCEPTED / CLOSED (FROZEN, ayrı dalda) | `LOCAL_RESEARCH_READY` (`0b73b71`); bu dalda değiştirilmedi. |
| Phase 8 — Landslide LS-0 / LS-0R | REVIEW_REQUIRED_WITH_LIMITATIONS (PR #14, CI 19/19 PASS) | LS-0 bilimsel temeli + LS-0R güvenlik kurtarma (`pnpm-audit` 0, `gitleaks` 0, `79631052`, CI `49593835636` 19/19 PASS). [LS-0 Raporu](reports/LS_0_FOUNDATION_REPORT.md) · [LS-0R QA](reports/LS_0R_SECURITY_AND_CONTRACT_QA_REPORT.md) |
| Phase 8 — Landslide LS-1 | REVIEW_REQUIRED_WITH_LIMITATIONS | 81 il ulusal referans sicili, `pyproj` geodezik CRS karşılaştırması, izole `ls_0001_landslide_foundation` migration'ı, 8 yeni salt okunur coğrafi API endpoint'i ve LS-2 Zenodo edinim planı (`apps/web/` 0 değişiklik). [LS-1 Raporu](reports/LS_1_NATIONAL_GEOGRAPHY_REPORT.md) · [Kabul Matrisi](reports/LS_1_ACCEPTANCE_MATRIX.md) |
| Phase 5, 9–14 | Planlandı | İlgili faz başlangıç onayı beklenir. |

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

## Heyelan Modülü Güncellemesi — LS-1R + LS-2 (2026-12-15)

- **PR #14 (LS-0R):** HEAD `26a52ca87d14001c722602581e98ebd9c0ada492` | CI `49642804472` (`19/19 PASS`) — Gitleaks SHA-256 tam satır sıkılaştırması ve güvenlik regresyon testi tamamlandı.
- **PR #15 (LS-1 + LS-1R):** HEAD `43e5848aca3729be6b5441609c6708d1edc93202` | CI `49643963971` (`19/19 PASS`) — PostGIS tabanlı coğrafi runtime, idempotent ingestion, `ls_0002_license_allowlist` ve sertleştirilmiş `CanonicalLandslideEvent` tamamlandı.
- **LS-2 (`antigravity/landslide-ls2-historical-inventory`):** Zenodo `15017591` (`10.206` poligon / `8` epizot) ve SoilGrids 2.0 Rize pilotu (`24` GeoTIFF) karantinada doğrulandı; `ls_0003_historical_inventory` (8 tablo) ve 11 yeni salt okunur tarihsel envanter API uç noktası geliştirildi (`apps/web/` değişikliği `0`, `MODEL_NOT_TRAINED`, `forecast_active=false`, `official_warning=false`). Durum: `REVIEW_REQUIRED_WITH_LIMITATIONS`.
- **Flood PR #13 Referansı:** `77f5d85378033de4301f37698abc9d542a2d1814` (`USER_VISUAL_ACCEPTED`, CI `49587862180 SUCCESS`) korunmuştur.

---

## Heyelan Modülü Güncellemesi — LS-2R + LS-3 / LS-3R + LS-4 (2026-12-16)

- **PR #16 (LS-2R — `antigravity/landslide-ls2-historical-inventory`):** HEAD `4e8fb480c15e8162089674d13ff46fccb09dcf0b` | CI `49734124826` (`19/19 SUCCESS`) — 5 bağımsız boyutlu kayıt muhasebesi, fail-closed geometri/arşiv/checksum sertleştirmesi, `ls_0004_inventory_hardening` ve lisans izolasyonu tamamlandı. Durum: `REVIEW_REQUIRED_WITH_LIMITATIONS`.
- **PR #17 (LS-3 + LS-3R — `antigravity/landslide-ls3-terrain-conditioning`):** HEAD `3afdf24ade43565e15deddb821be70ce0b8eb70b` | CI `49773110279` (`19/19 SUCCESS`) — Rize pilotu Copernicus DEM GLO-30 (`2` pafta, `17` COG, `EPSG:32637` `30 m`), resmi WBM su maskesi (`112,6 KiB`, `10.855` `verified_water` / `6.290` `verified_land_zero_coded`), 14 metrikli yamaç birimi QA (`4.430` aday birim, `3.998` parçalı çoklu poligon), 5 sınıflı hidrolojik kenar belirsizliği, 7 metrikli kesirli piksel desteği (`1.209/1.211 < 4` efektif piksel), ölçülmüş Peak RSS (`783,04 MiB`), `ls_0005_terrain_foundation` (`5` tablo) ve `9` yeni arazi API uç noktası (toplam `34`) tamamlandı. Durum: `REVIEW_REQUIRED_WITH_LIMITATIONS`.
- **LS-4 (`antigravity/landslide-ls4-spatiotemporal-triggers`):** `8` Doğu Karadeniz epizodu zaman kanıtı denetimi (`5` `EXACT_DATE`, `3` `YEAR`-only bloklu), Open-Meteo `models=era5` (`0,25°`, `CC BY 4.0`, `258,7 KiB`, `%100` saatlik doluluk) kontrollü edinimi, sıkı `< cutoff_utc` öncül pencereler (`24h/72h/7d/30d`), pseudo-replication korumalı mekânsal-zamansal analiz (`N=8`, `Dogankent_2020=%58,37`), Earthquake PR #7 salt okunur çapraz afet hazırlığı, 13 boyutlu fail-closed LS-5 hazırlık değerlendirmesi (`NOT_MODEL_READY`), `ls_0006_spatiotemporal_triggers` (`7` tablo) ve `11` yeni salt okunur uç nokta (toplam `45`) geliştirildi (`apps/web/` değişikliği `0`, `MODEL_NOT_TRAINED`, `negative_label_count=0`, `forecast_active=false`, `official_warning=false`). Durum: `REVIEW_REQUIRED_WITH_LIMITATIONS`.

- **LS-FE-01 ([Heyelan PR #25](https://github.com/ErdemYy/AFET360/pull/25))** PR #18 tabanlı yedi Heyelan araştırma ekranı, ana harita bağlantısı ve 45 GET API sözleşmesi. Görsel durum **`USER_VISUAL_ACCEPTED`**. Bilimsel ve teknik durum **`REVIEW_REQUIRED_WITH_LIMITATIONS`**. Erdem’in yerel görsel incelemesi 16 Aralık 2026 tarihinde tamamlandı. İncelenen commit `07c6f768015fbd85e3f1678522f093a440659709`, [CI 49837185460](https://github.com/ErdemYy/AFET360/actions/runs/49837185460) **SUCCESS (19/19)**. PR #25 açık ve taslak. Dolu canlı PostGIS tarayıcı doğrulaması açık. Raster sunumu `METADATA_ONLY`. Üç hidrolojik faktörün ayrı API tanımı ve beş piksel desteği alanı eksik. Model durumu `MODEL_NOT_TRAINED` ve `NOT_MODEL_READY`. Bilimsel model doğrulaması ve tam WCAG AA denetimi açık. Graphify kapsam doğrulaması ve güncellemesi `NOT_RUN`. Tek-graf politikası korunur. Deprem PR #7 `LOCAL_RESEARCH_READY / FROZEN`. Flood PR #13 `USER_VISUAL_ACCEPTED / OPEN / DRAFT`. [Teslim](reports/LS_FE_01_FRONTEND_REPORT.md) · [Ortak tasarım standardı](FRONTEND_DESIGN_SYSTEM.md)
