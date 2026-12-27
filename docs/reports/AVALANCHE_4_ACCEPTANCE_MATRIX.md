# AFET360 — AVALANCHE-4 Kabul Matrisi (`REVIEW_REQUIRED_WITH_LIMITATIONS`)

**Tarih:** 27 Aralık 2026 · **Nihai Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (Kullanıcı onayı olmadan ACCEPTED/CLOSED ilan edilmez)

| Kapı | Kriter | Gerçek Sonuç | Durum |
| --- | --- | --- | --- |
| G1 | AV-3R Exact-Head Full CI | PR #47 `6809b40f...`, CI `52090190259` SUCCESS | `PASS` |
| G2 | Gerçek Veri Yeniden Kullanımı (`0 B` DEM) | `19` DEM + `4` WorldCover 10m + AV-3R ERA5 + AV-2R envanter (`0 B`) | `PASS` |
| G3 | VRM (3B Normals) & Openness & Winstral Sx | 19 pafta VRM/Openness + 6 pilot 4-azimut statik Sx | `PASS` |
| G4 | 5 PRA Senaryosu & Sıfır Sessiz Ağırlık Dağıtımı | Senaryo A..E değerlendirildi; eksik WorldCover `UNASSESSED` | `PASS` |
| G5 | Aday Poligonlar (`POTENTIAL_RELEASE_AREA_CANDIDATE`) | `114` poligon, planimetrik vs yüzey alanı ayrımı | `PASS` |
| G6 | 81 İl Alan Muhasebesi | `81` il, 3 ayrı payda, `84.95%` `UNASSESSED` | `PASS` |
| G7 | Empirik Doğrulama Kapısı | `RELEASE_AREA_EMPIRICAL_VALIDATION_NOT_AVAILABLE` (`0` ROC-AUC) | `PASS` |
| G8 | Migration `av_0005_release_susceptibility` | `56` avalanche tablosu, `0 BYTEA`, `afet360_app` SELECT-only | `PASS` |
| G9 | OpenAPI Read-Only GET | **`73`** salt okunur GET endpoint (`+15`) | `PASS` |
| G10 | Frontend & Graphify Freeze | `apps/web/` = `0` değişiklik, Graphify `NOT_RUN` | `PASS` |
| G11 | Değişmez Statüler | `MODEL_NOT_TRAINED`, `NOT_CALIBRATED`, `official_avalanche_warning=false` | `PASS` |
