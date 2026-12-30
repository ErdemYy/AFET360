# AFET360 — MODEL-01R Kabul Matrisi (Acceptance Matrix)

**Tarih:** 30 Aralık 2026  
**Dal / Worktree:** `antigravity/model01-national-shared-data` · `AFET360-Model-01` (PR #73)  
**Başlangıç Checkpoint:** `6c30d2caa5604067d4fa4d00dc45fd38a1a2435c` (Full CI `52543268338` SUCCESS)  
**Nihai Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`**

---

## 1. MODEL-01R Kabul Kapıları

| Kapı ID | Gereksinim | Gerçek Ölçüm ve Kanıt | Durum |
| :---: | --- | --- | :---: |
| **M01R-G1** | Mevcut branch & worktree (`antigravity/model01-national-shared-data`, PR #73) | Aynı branch ve worktree korundu; `main` merge = `0`, `apps/web/` = `0`, migration = `0` | **`PASS`** |
| **M01R-G2** | Mevcut CDS isteği `8b078231-...` (`era5_tr_tmax_1991`) yeniden gönderilmeden kontrol & kurtarma | `VERIFIED_COMPLETE` (`1.517.688 B`, SHA-256 `aea7c4b1...`) olarak indirildi ve doğrulandı | **`PASS`** |
| **M01R-G3** | ERA5 ulusal arşiv ilerletme + 13-kapılı QA (`Tmax>=Tmin`, known-issue guard, sonsuz bekleme=0) | `3/3` smoke + `2/105` ulusal (`era5_tr_tmax_1991`, `era5_tr_tmin_1991`, `Tmax>=Tmin` `778.545/778.545` `0` ihlal); `era5_tr_prcp_1991` (`27df0cb6-...`) `QUEUED`; `105/105` olmadan `COMPLETE` ilan edilmedi | **`PASS_WITH_LIMITATIONS`** |
| **M01R-G4** | Mevcut `63` DEM paftası SHA-256 doğrulaması & mükerrer tespiti | `63/63` QA PASS; `4` mükerrer kopya (`120,06 MiB`, `identical_sha256=true`) tespit edildi ve yeniden indirilmedi | **`PASS`** |
| **M01R-G5** | Eksik GLO-30 DEM edinimi (`DEM-BATCH-1..4`, smoke kapısı, kesin `1,6 GiB` tavanı, GLO-90 fallback yok) | Smoke `N37E031` PASS; `43` yeni pafta (`1,5990 GiB <= 1,6000 GiB`, `0 B` retry) indirildi ve doğrulandı; `106/118` (`%89,83`) pafta, `65/81` tam / `14` kısmi / `2` eksik il; kalan `12` pafta için bütçe artırılmadı | **`PASS_WITH_LIMITATIONS`** |
| **M01R-G6** | Ortak arazi özellikleri (`106` pafta, sınırlı bellek `<= 2 GiB`, halo & seam QA, `8` afet kaydı, Git/BYTEA dışı) | `106/106` 6-bantlı 30 m GeoTIFF (`8,57 GiB`), `358/424` halo kenarı, `0` kenar NoData, Peak RSS `1.686,46 MiB <= 2 GiB`, boş disk `47,38 GiB >= 5 GiB`, DSM/DTM & tsunami uyarısı kilitli | **`PASS`** |
| **M01R-G7** | Orman Yangını `WF-DATASET-R3` kullanıcı Kaggle kanıtı kaydı (Drive bağımsız doğrulandı iddiası yok, PR #69 dokunulmadı) | `MODEL_01R_WILDFIRE_DATASET_EVIDENCE_REPORT.md` + `WF_DATASET_R3_USER_EVIDENCE` test doğrulamalı; `0 B` VIIRS, `pr69_modified=false`, LightGBM güvenlik kapısı korundu | **`PASS`** |
| **M01R-G8** | Sekiz afetin ürün bazlı model hazırlığı (model türleri ayrı, deprem kesin tahmin hariç) | `MODEL_01R_EIGHT_HAZARD_READINESS_MATRIX.md` + `build_eight_hazard_readiness_matrix()` test doğrulamalı | **`PASS`** |
| **M01R-G9** | Tüm `10` zorunlu teslim belgesi + `PROJECT_STATUS.md` & `AGENT_HANDOFF.md` | `10/10` belge tamamlandı; `PROJECT_STATUS.md` ve `AGENT_HANDOFF.md` güncellendi | **`PASS`** |
| **M01R-G10** | Hedefli testler, regresyonlar, güvenlik kapıları ve Exact-Head Full CI | `pytest` + `ruff` + `mypy` + Exact-Head GitHub Full CI doğrulanacak | **`PENDING_CI`** |

---

## 2. Değişmez Bilimsel ve Operasyonel Sınırlar

- `MODEL_NOT_TRAINED` · `NOT_CALIBRATED` · `forecast_active=false` · `official_warning=false`
- `apps/web/` değişikliği = **`0`** · Main merge = **`YAPILMADI`** · Graphify = **`NOT_RUN`** · `MODEL-02` = **`NOT_STARTED`**
- Gerçek kapsam (ERA5 `2/105`, DEM `106/118`, Drive bağımsız denetim `false`) tam olmadığından **`REVIEW_REQUIRED_WITH_LIMITATIONS`** statüsü korunmuştur.
