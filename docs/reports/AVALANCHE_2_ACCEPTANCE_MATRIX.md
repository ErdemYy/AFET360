# AFET360 — AVALANCHE-2 Kabul ve Doğrulama Matrisi (`AVALANCHE_2_ACCEPTANCE_MATRIX`)

**Tarih:** 26 Aralık 2026 · **Faz:** `AVALANCHE-2` · **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (Kullanıcı onayı olmadan `ACCEPTED`/`CLOSED`/`FROZEN` ilan edilmez)

---

| Kapı / Gereksinim | Beklenen Ölçüt | Gerçekleşen Kanıt | Durum |
| --- | --- | --- | --- |
| AV-1R taban exact-head CI | Full CI `SUCCESS` | PR #45 HEAD `6664188b8d978ece94a237d9e79a03a65a7b6813`, CI `51976999424` `SUCCESS` | `PASS` |
| Git izolasyonu (stacked Draft PR) | Yeni worktree & branch, `main` korumalı | `AFET360-Avalanche-AV2` / `antigravity/avalanche-av2-historical-inventory` | `PASS` |
| Kaynak lisans kapısı & TLS | TLS açık, AFAD TABB `BLOCKED` | `1` CC-BY tam metin, `6` bibliyografik, `3` engelli; TLS=`True` | `PASS` |
| Transfer & donanım bütçeleri | `<= 50 MiB`, smoke `<= 10 MiB`, RSS `<= 1 GiB`, disk `<= 512 MiB` | `9,527 MiB`, smoke `0,054 MiB`, RSS `80,74 MiB`, disk `9,67 MiB` | `PASS` |
| 3 seviyeli envanter & uzlaştırma | Belirsiz auto-merge `0`, uydurma kayıt `0` | `13` source, `4` recon (`0` auto-merge), `11` canonical | `PASS` |
| Arazi eşleştirme & release/impact | `SETTLEMENT_CENTROID` -> `release_slope=NULL` | `7` site-context eşleşme (`release_slope=NULL`), `4` koordinatsız | `PASS` |
| Eğitim etiketi & negatif etiket | Hedefe özgü sayım, `negative_label_count = 0` | `0/11` pozitif aday (3 hedef), `negative_label_count = 0` | `PASS` |
| Migration `av_0003_historical_inventory` | `down_revision=av_0002`, `0 BYTEA`, SELECT-only | `32` toplam avalanche tablosu, `afet360_app` SELECT-only | `PASS` |
| Salt okunur API | `25 + 14 = 39` GET, boşta honest, DB kapalı `503` | OpenAPI `39` GET doğrulandı | `PASS` |
| Frontend & Graphify | `apps/web/` = `0`, Graphify `NOT_RUN` | `apps/web/` = `0`, Graphify `NOT_RUN` | `PASS` |
| Yerel Docker izole DB import | Docker kapalıysa `NOT_RUN` | Yerel Docker daemon kapalı (`NOT_RUN`); Full CI PostGIS recovery çalışır | `NOT_RUN_LOCAL / CI_VERIFIED` |
| Bilimsel statüler | `MODEL_NOT_TRAINED`, `official_avalanche_warning=false` | Tüm değişmez statüler korundu; AV-3 başlatılmadı | `PASS` |
