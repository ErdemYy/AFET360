# AFET360 — AVALANCHE-0 Kabul Matrisi (`AVALANCHE_0_ACCEPTANCE_MATRIX`)

**Tarih:** 2026-12-26 · **Genel Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

| Kapı No | Kriter | Hedef / Gereksinim | Gerçekleşen Kanıt | Durum |
| --- | --- | --- | --- | --- |
| `AV0-G01` | İzole Worktree & Stacked Branch | `AFET360-Avalanche-Foundation` / `antigravity/avalanche-av0-foundation` (`6c1da321` tabanlı) | Doğrulandı; `main` ve diğer modül worktree'lerine dokunulmadı | `PASS` |
| `AV0-G02` | 17 Ayrı Bilimsel Kavram & Ürün Ayrımı | 17 kavram + duyarlılık / dinamik tehlike / aktif olasılık / olay tespiti / resmî uyarı ayrımı | `taxonomy.py` (17 kavram) + `contracts.py` (5 ürün sınıfı) + pytest doğrulaması | `PASS` |
| `AV0-G03` | Literatür & Yabancı Eşik Koruması | Hakemli Türkiye + kar bilimi + EAWS DOI/URL + yabancı eşik yasağı | `AVALANCHE_0_LITERATURE_REPORT.md` + `method_registry.py` (`foreign_threshold_prohibited_as_official_tr=True`) | `PASS` |
| `AV0-G04` | Veri Kaynağı Sicili & Lisans/Yeniden Dağıtım Ayrımı | 11+ öncelikli kaynak, fail-closed, açık erişim != yeniden dağıtım | `source_registry.py` (14 kaynak) + `AVALANCHE_DATA_SOURCE_REGISTRY.md` | `PASS` |
| `AV0-G05` | Mevcut AFET360 Yeniden Kullanımı & 0 Runtime Değişikliği | MET-7, DR-6R SWE, Heyelan DEM, 81 il/crosswalk denetimi; aylık SWE != günlük kararlılık | `AVALANCHE_0_SOURCE_FEASIBILITY_REPORT.md` + `taxonomy.py` + `variable_registry.py` | `PASS` |
| `AV0-G06` | Türkiye 81 İl & Düşük Risk vs Veri Yokluğu Ayrımı | 81 il korunur; 4 dağlık zon; `LOW_PHYSICAL_SUSCEPTIBILITY` != `DATA_INSUFFICIENT_UNASSESSED` | `readiness.py` + `AVALANCHE_SCIENTIFIC_SCOPE.md` | `PASS` |
| `AV0-G07` | Kanonik 10 Alanlı Tarihsel Olay Sözleşmesi | 10 zorunlu alan, eksik tarih/koordinat uydurulmaz, doğrulanmamış != eğitim etiketi, kayıt yokluğu != negatif örnek | `contracts.py` (`CanonicalAvalancheEventContract`) + `av_0001_foundation.sql` CHECK kısıtları | `PASS` |
| `AV0-G08` | Additive Migration & `afet360_app` SELECT-Only | `av_0001_foundation` (`down_revision = dr_0010_forecast_verification`), `0 BYTEA`, kalıcı DB'ye uygulanmaz | `av_0001_foundation.{py,sql}` + `quality_recovery.py` + test doğrulaması | `PASS` |
| `AV0-G09` | 11 Salt Okunur GET API | `/overview` .. `/cross-hazard-handoffs`, `CONNECTED_EMPTY`, HTTP 503, bounded pagination | `routes.py` + `test_av0_foundation.py` | `PASS` |
| `AV0-G10` | Kaynak Bütçesi & Güvenlik | `<= 20 MiB` transfer, `<= 2 GiB` RSS, CPU-only, TLS açık, frontend `0` değişiklik | `0 B` yeni transfer; `apps/web/` `0` değişiklik | `PASS` |
| `AV0-G11` | 12 Belge + Durum/Devir Güncellemesi | 12 zorunlu belge + `PROJECT_STATUS.md` + `AGENT_HANDOFF.md` | Tamamlandı | `PASS` |
| `AV0-G12` | Yerel QA & Exact-Head GitHub Full CI | `pytest`, `ruff`, `mypy` + Draft PR exact-head Full CI | Yerel kontroller tamamlanıp exact-head CI ile doğrulanacak | `IN_PROGRESS` |
| `AV0-G13` | Çalıştırılmayan / Kapsam Dışı Kontroller | Graphify, kalıcı DB migration, ML eğitimi, canlı tahmin, frontend | Graphify `NOT_RUN`; kalıcı DB migration `NOT_RUN` (tasarım gereği); AV-1 `NOT_STARTED` | `EXPLICIT_NOT_RUN` |
