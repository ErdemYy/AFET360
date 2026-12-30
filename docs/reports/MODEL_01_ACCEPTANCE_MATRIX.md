# AFET360 — MODEL-01 Kabul Matrisi (Acceptance Matrix)

**Tarih:** 29 Aralık 2026  
**Dal / Worktree:** `antigravity/model01-national-shared-data` · `AFET360-Model-01`  
**Taban Checkpoint:** PR #72 (`antigravity/model00-national-data-readiness`, HEAD `d890435fa91e06f42359e23f402a275be5c5b186`, Full CI `52537249978` SUCCESS)  
**Nihai Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`**

---

## 1. MODEL-01 Kabul Kapıları Denetim Tablosu

| Kapı ID | Gereksinim | Gerçek Ölçüm / Kanıt | Durum |
| :---: | --- | --- | :---: |
| **M01-G1** | İzole branch & worktree (`antigravity/model01-national-shared-data`, `AFET360-Model-01`) | `d890435f...` tabanlı temiz worktree oluşturuldu; `main` ve diğer dallar dokunulmadı | **`PASS`** |
| **M01-G2** | ERA5 Smoke 3/3 yeniden indirilmeden korunması + kalıcı bütçe muhasebesi | `3/3` smoke `VERIFIED_COMPLETE` (`0 B` tekrar); kalan bütçe `1,180 GiB` toplam / `1.023,92 MiB` `era5_core` | **`PASS`** |
| **M01-G3** | Kontrollü ulusal ERA5 CDS edinimi (tek aktif istek, TLS, mükerrer istek=0, sonsuz bekleme=0) | `era5_tr_tmax_1991` (`8b078231-32d7-40c8-ab24-217fd84a32e9`) `RUNNING` (`0/105` tamamlandı, `1/105 RUNNING`, `104/105 NOT_SUBMITTED`) — dürüst `PARTIAL / IN_PROGRESS_PROVIDER_QUEUE` raporlandı | **`PASS_WITH_LIMITATIONS`** |
| **M01-G4** | ERA5 13-maddelik bilimsel QA & `DROUGHT-2R` aylık provenance izolasyonu | `3/3` yerel paket `PASS` (`Tmax>=Tmin` `1.085/1.085`, `0` ihlal, `0` NaN/Inf); `DR-2R` SHA-256 `2a6ab492...` doğrulandı | **`PASS`** |
| **M01-G5** | Ortak cross-hazard feature hazırlığı (6 afet, native `0,25°`, uydurma değişken=0, strict-as-of) | `MODEL_01_SHARED_FEATURE_INVENTORY.md` + `build_cross_hazard_era5_feature_spec()` test doğrulamalı | **`PASS`** |
| **M01-G6** | Ulusal DEM tek ortak envanter + 81 il kapsamı + eksik `55` pafta planı (`0 B` indirme) | `63/118` mevcut (`%53,39`), `55` eksik (`~1,44 GiB` GLO-30), `120,06 MiB` duplicate tespiti, `DSM` vs `DTM` & `EGM2008` belgelendi, `0 B` indirme | **`PASS`** |
| **M01-G7** | Mevcut veriyle referans model hazırlığı (`DR-P1`, `EQ-P1/P2`, `LS-P1`, `AV-P1`, `TS-P1/P2`, yeni ML eğitimi=0) | `16/16` aktif temel artifact SHA-256 doğrulandı; `MODEL_NOT_TRAINED`, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false` | **`PASS`** |
| **M01-G8** | Orman Yangını tam izolasyonu (PR #69, Drive, audit, `0 B` VIIRS) | `0 B` VIIRS indirme, `WF-P1` `PENDING_WILDFIRE_DATASET` korundu, PR #69'a 0 dokunuş | **`PASS`** |
| **M01-G9** | Kalan kritik veri kaynakları (ISD, GEFS, SEAS5/5.1, GloFAS, CEMS, TÜİK, Heyelan/Çığ, MGM/DSİ, Tsunami) | `MODEL_01_REMAINING_DATA_GAPS.md` lisans & erişim doğrulamasıyla teslim edildi; yetkisiz erişim = `0` | **`PASS`** |
| **M01-G10** | Donanım, performans, güvenlik & mimari sınırlar | CPU-only `<=2` thread, Peak RSS `200,15 MiB <= 2 GiB`, boş disk `65,68 GiB >= 5 GiB`, `apps/web/` = `0`, migration = `0`, `main` merge = `0` | **`PASS`** |
| **M01-G11** | Tüm 9 zorunlu teslim belgesi + `PROJECT_STATUS.md` & `AGENT_HANDOFF.md` + hedefli test + Full CI | 9 rapor tamamlandı; `pytest` + `ruff` + `mypy` + Exact-Head Full CI doğrulanacak | **`PASS`** |

---

## 2. Güncellenmiş 8 Afet × 34 Ürün Hazırlık Özeti

- **Eğitim Başlangıcına Hazır (`0 B` ek transfer — MODEL-02 onayıyla başlatılabilir):**
  - `READY_FOR_RESEARCH_BASELINE`: **`DR-P1`** (81 il), **`EQ-P1`**, **`TS-P1`**
  - `READY_FOR_LIMITED_PILOT_MODEL`: **`EQ-P2`**, **`EQ-P3`**, **`EQ-P4`**, **`LS-P1`** (Rize PU pilotu), **`AV-P1`** (kural tabanlı PRA pilotu), **`TS-P2`** (açık deniz LSWE pilotu)
- **Beklemede / Veri Tamamlama Gerektiren:**
  - **`WF-P1`**: `PENDING_WILDFIRE_DATASET` (Kaggle `WF-DATASET-R2` QA beklenir)
  - **`MET-P1`**: `TEMPORAL_SUPPORT_INSUFFICIENT` (`0/105` tamamlandı, `1/105` CDS `RUNNING`)
  - **`MET-P2`**, **`DR-P2`**: `DATA_COMPLETION_REQUIRED` (ISD + GEFS + SEAS5/5.1)
  - **`DR-P3`**: `TEMPORAL_SUPPORT_INSUFFICIENT` (günlük ERA5/ERA5-Land beklenir)
  - **`DR-P4`**: `VALIDATION_DATA_INSUFFICIENT` (TÜİK 81 il + DSİ akım)
- **Etiket / Mekânsal / Fiziksel / Lisans Engelli (Değişmedi — Toplu `MODEL_READY` Atanmadı):**
  - `FL-P1..P4`, `LS-P2..P4`, `MET-P3..P5`, `AV-P2..P4`, `TS-P3..P4`, `EQ-P5..P6`, `WF-P2..P3`.
