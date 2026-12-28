# AFET360 — Tsunami Nihai Model Hazırlık Matrisi (`TSUNAMI_FINAL_MODEL_READINESS_MATRIX.md`)

**Genel Statü:** `MODEL_NOT_TRAINED` · `NOT_MODEL_READY` · `NOT_CALIBRATED` · `forecast_active=false` · `official_tsunami_warning=false`

| Alan | Durum | Gerekçe |
| --- | --- | --- |
| Analitik Kaynak Deformasyonu (Okada/Tanioka/Kajiura) | `RESEARCH_READY_ANALYTICAL` | `5/5` analitik benchmark PASS; üniform slip empirik yaklaşımdır |
| Açık Deniz / Şelf Lineer Yayılım (2B LSWE) | `PILOT_RESEARCH_ONLY_UNVALIDATED` | `7/7` benchmark + `5` pilot; nonlineer sığlaşma & sürtünme yok |
| Kıyı Su Basması (Nonlinear Wetting/Drying) | `INUNDATION_MODEL_BLOCKED_INPUTS` | Doğrulanmış datum dönüşümü, LiDAR DTM ve GeoClaw/AMR yok |
| Makine Öğrenmesi & Kalibrasyon | `MODEL_NOT_TRAINED / NOT_CALIBRATED` | `0` doğrulanmış negatif etiket, seyrek enstrümantal arşiv; ortak AFET360 fazına devredildi |
| Operasyonel Erken Uyarı / Canlı Tahmin | `PROHIBITED / CONTRACT_ONLY_NOT_ACTIVE` | Resmî yetki KOERI-RETMC / AFAD / NEAMTWS'tedir |
