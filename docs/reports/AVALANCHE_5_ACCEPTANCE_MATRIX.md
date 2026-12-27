# AFET360 — AVALANCHE-5 Kabul Matrisi (`AVALANCHE_5_ACCEPTANCE_MATRIX`)

**Tarih:** 27 Aralık 2026 · **Nihai Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`**

| Kapı / Gereksinim | Hedef | Gerçek Kanıt | Durum |
| --- | --- | --- | --- |
| AV-4R Exact-Head Full CI | AV-5 öncesi `SUCCESS` | PR #48 HEAD `291dc9a00c4ce14e57c67ed11c42f426c657c0c3`, CI `52101327789` `SUCCESS` | `PASS` |
| Worktree & Branch İzolasyonu | `AFET360-Avalanche-AV5`, `antigravity/avalanche-av5-dynamic-triggers` | AV-4R final HEAD tabanlı, stacked Draft PR | `PASS` |
| MET-7 Arşiv Yeniden Kullanımı | `0 B` tekrar indirme | `59` GHCN + `14` ISD (`0 B` transfer) | `PASS` |
| Hedefli ERA5-Land Edinim Bütçesi | Smoke `<= 20 MiB`, Toplam `<= 250 MiB`, tek aktif CDS isteği | Smoke `0,223 MiB`, Toplam `48,2615 MiB` (`4/4 VERIFIED_COMPLETE`, `0 B` retry) | `PASS` |
| Zaman, Birim & MET-0R Deaccumulation | `0` kümülatif toplama, `0` negatif anomali | `4.320` saatlik adım `PASS`, `4.302` geçerli deaccumulate adım | `PASS` |
| `SF_WE` vs `HN` Ayrımı | Sabit `10:1` SLR yok | `SF_WE_6/12/24/48/72H` mm WE, `hn24_cm = NULL` | `PASS` |
| Rüzgâr & Winstral `Sx` Fail-Closed | `ACTUAL_WIND_LOADING_NOT_VALIDATED` | `9/18` destekli, `9/18` `SX_AZIMUTH_UNSUPPORTED` | `PASS` |
| Rain-on-Snow & Bileşik Eksiklik | Sıfır sessiz ağırlık dağıtımı | `3` RoS saati (Aladağlar 2020-02), `9/18` `COMPOUND_UNASSESSED` | `PASS` |
| Migration `av_0006_dynamic_triggers` | `0 BYTEA`, `afet360_app` yalnız `USAGE`+`SELECT` | `68` avalanche tablosu (`+12`), izole downgrade korumalı | `PASS` |
| Salt Okunur API | `73 + 20 = 93` GET, `0` yazma | OpenAPI doğrulandı: `93` GET, tümü `200`/`503` | `PASS` |
| Pytest / Ruff / Mypy | Sıfır hata | `66/66 PASS`, Ruff `0`, Mypy `0` (`14` dosya) | `PASS` |
| Frontend & Graphify | `apps/web/` `0` değişiklik, Graphify `NOT_RUN` | `apps/web/` = `0`, Graphify `NOT_RUN` | `PASS` |
| Yerel İzole PostGIS Import | Docker açıksa çalıştır, kapalıysa `NOT_RUN` | Yerel Docker daemon kapalı → `NOT_RUN` (CI PostGIS Full) | `NOT_RUN` |
| Değişmez Statüler | `MODEL_NOT_TRAINED`, `NOT_CALIBRATED`, `official_avalanche_warning=false` | Tümü korundu | `PASS` |
