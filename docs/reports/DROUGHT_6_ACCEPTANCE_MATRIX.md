# AFET360 — DROUGHT-6 Kabul Matrisi

- **Nihai Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

| Kriter | Sonuç | Kanıt |
|---|---|---|
| DROUGHT-5R PR #37 Exact-Head CI | `PASS` | HEAD `273686ee6f8328ff819665b885648a3243ebd4d9`, CI `51618574944` |
| ERA5-Land Grup D Smoke (`<= 30 MiB`) | `PASS` | `0.2995 MiB`, `max partition diff = 2.98e-08 m` |
| Toplam Wire Transfer (`<= 250 MiB`) | `PASS` | `62.471 MiB` (`65,505,147 B`) |
| 18 Ay `2022-09..2024-02` `00:00` UTC Guard | `PASS` | 3 ayrı `00utc` paketi doğrulandı |
| JRC Global Surface Water 5-ROI 30m | `PASS` | `5/5` göl/baraj ROI native pixel area |
| Float64 Artifact Round-Trip | `PASS` | `max_sri12_abs_diff = 0.0` |
| Migration `dr_0007_hydrological_drought` | `PASS` | `28 <= 32` karakter, 14 additive tablo |
| OpenAPI Read-Only GET Sayısı | `PASS` | `126` (`104` + `22` yeni; `0` yazma) |
| `apps/web/` Değişikliği | `PASS (0)` | `git diff -- apps/web` boş |
| Graphify Güncellemesi | `NOT_RUN` | Kabul sonrası kural gereği |
