# AFET360 — MET-6 Kabul Matrisi

**Tarih:** 2026-12-16 | **Nihai Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` *(Kullanıcı açık kabulü olmadan `ACCEPTED` / `CLOSED` ilan edilmez.)*

| Alan | Kriter | Durum | Kanıt |
|---|---|---|---|
| MET-5R QA | PR #24 sertleştirme + exact-head CI | **PASS** | `e19017a33798874bae761a3913e9a224bbd37fcc`, CI `49846416438` SUCCESS |
| Taksonomi & Kayıt | 15 kavram + 21 atmosferik değişken | **PASS** | `convective_environments.py`, `test_met6_convective_environments.py` |
| Dikey Profil | $\Phi \to Z$ dönüşümü, yeraltı dışlama, AGL/MSL | **PASS** | 4 gerçek vakada 231 yeraltı seviyesi dışlandı |
| Shear & SRH | Gerçek `0-6/0-1 km` AGL vs `10m-500hPa` proxy; seyrek SRH reddi | **PASS** | Kütahya 33,62 vs 29,01 m/s; Çankırı 21/24h SRH reddi + sentetik hodograf PASS |
| Donma Seviyesi & Bileşikler | 5 durumlu $0\,^\circ\text{C}$, eksik girdisiz SCP/STP/EHI | **PASS** | `calibrated_for_turkiye=false`, `hail_size_cm=None`, `tornado_probability=None` |
| Kontrollü Pilot | ≤50 MiB, CDS tek eşzamanlılık korundu, SHA-256 | **PASS** | 4 vaka, `59.546 B` (%0,1136), `cds_parallel_request_submitted=false` |
| Migration & Recovery | `met_0006_convective_environments`, `afet360_app` SELECT-only | **PASS** | 10 tablo, `BYTEA` yok, `quality_recovery.py` güncellendi |
| Salt Okunur API | 15 yeni `/api/v1/meteorology/convection/*` (76→91) | **PASS** | 503/boş DB dürüstlüğü doğrulandı |
| Bilimsel Sınırlar | `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `negative_label_count=0` | **PASS** | MGM/ESWD/AFAD erişim kısıtları korundu |
| Frontend & Graphify | `apps/web/` = 0 değişiklik; Graphify tek-graf | **PASS / NOT_RUN** | `git diff --stat apps/web/` boş; Graphify `NOT_RUN` |
