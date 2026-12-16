# AFET360 — MET-6R + MET-7 Kabul Matrisi

**Tarih:** 2026-12-16 | **Nihai Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` *(Kullanıcı açık kabulü olmadan `ACCEPTED` / `CLOSED` ilan edilmez)*

| Alan | Kapsam | Durum | Kanıt / Sınırlama |
|---|---|---|---|
| **MET-6R Scientific QA** | Provenance, terrain/AGL, dikey bütünlük, CIN işareti, shear alt/boşluk, SRH/Bunkers, donma seviyesi, bileşikler | `PASS` | PR #26 HEAD `0cb3ddf`, exact-head CI `49853709870` SUCCESS |
| **ERA5 CDS Checkpoint** | Salt okunur durum kontrolü (`5c1d87e1-...`) | `QUEUED_PRESERVED` | `accepted` (QUEUED), 1/3 smoke, 0/105 üretim, 75.273.766 B defter |
| **MET-7 Kar & Kar Derinliği** | 59 GHCN istasyonu (`0 B` transfer) | `PASS_WITH_LIMITATIONS` | `SNOW 0/59` (`NOT_AVAILABLE`), `SNWD 43/59` (`27.490` temiz) |
| **MET-7 Present-Weather & Sis/Görüş** | 7 ISD / 14 istasyon-yılı (`0 B` transfer) | `PASS` | WMO 4677/4680 ayrık; `684` sis, `104` donan sis, `3` MW66, `14` toz |
| **MET-7 Tipi & Donan Yağmur** | Kanıt sınıfları + Kütahya profili + Stull wet-bulb | `PASS_WITH_LIMITATIONS` | `0` tipi gözlemi; Kütahya `2` saat sıcak burun (`NOT_VALIDATED`) |
| **MET-7 CAMS Mineral Toz** | Kaynak/değişken sicili + ADS kontrolü | `AUTH_REQUIRED` | `~/.adsapirc` yok -> `METADATA_ONLY`, `0` sahte PM10 pilotu |
| **MET-7 Çığ Handoff** | 16 meteorolojik özellik + rain-on-snow/freeze-thaw | `PASS_CONTRACT_ONLY` | SWE/yoğunluk/duyarlılık `NULL`, stabilite `false` |
| **Migration & API** | `met_0007_winter_atmospheric_hazards` + 16 GET API | `PASS` | 10 tablo, no BYTEA, `afet360_app` SELECT-only, 107 toplam MET API |
| **Frontend & Graphify** | `apps/web/` 0 değişiklik, tek-graf | `PASS / NOT_RUN` | Frontend `0` dosya; Graphify `NOT_RUN` |
