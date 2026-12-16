# AFET360 — MET-6 Konvektif Ortamlar Salt Okunur API Sözleşmesi (Codex Frontend Handoff)

**Tarih:** 2026-12-16 | **Toplam Meteoroloji Endpoint Sayısı:** 91 (MET-0..MET-5: 76 + MET-6: 15)

## 1. Yeni 15 Salt Okunur Endpoint (`/api/v1/meteorology/convection/*`)

| Endpoint | Mod | Amaç ve Boş DB / Sınır Davranışı |
|---|---|---|
| `GET /convection/overview` | DB | Canlı tablo sayıları (`CONNECTED_EMPTY` = `0`); `offline_research_status` ayrı alan; `MODEL_NOT_TRAINED`, `negative_label_count=0`, `calibrated_tornado_probability=null`, `predicted_hail_size_cm=null`. |
| `GET /convection/definitions` | Statik | 15 kavramlık taksonomi ve 21 değişkenlik kayıt (`official_warning=false`). |
| `GET /convection/cases` | DB (Sayfalı) | Vaka çalışmaları (`case_classification`, `include_synthetic=false` varsayılan). |
| `GET /convection/cases/{case_id}` | DB | Tekil vaka detayı (`404` bulunamazsa, `503` DB kapalıysa). |
| `GET /convection/profiles` | DB (Sayfalı) | Atmosferik profil varlıkları (SHA-256, bbox, lisans, transfer byte). |
| `GET /convection/profiles/{profile_id}` | DB (Sayfalı) | Yalnız yerüstü (`height_agl_m >= 0`) profil seviyeleri (`ORDER BY height_agl_m ASC`). |
| `GET /convection/instability` | DB (Sayfalı) | Parsel-açık `cape_j_kg`, `cin_magnitude_j_kg`, `cape_x_shear_m3_s3`. |
| `GET /convection/wind-shear` | DB (Sayfalı) | Gerçek `shear_0_6km_agl_ms`, `shear_0_1km_agl_ms` ve ayrı `proxy_10m_500hpa_ms`. |
| `GET /convection/freezing-level` | DB (Sayfalı) | `freezing_level_status`, `freezing_level_lowest_agl_m`, `predicted_hail_size_cm=null`. |
| `GET /convection/helicity` | DB (Sayfalı) | `srh_0_1km_m2_s2`, `srh_0_3km_m2_s2`, `srh_status`, araştırma SCP/STP/EHI (`calibrated_probability=null`). |
| `GET /convection/tornado-readiness` | DB + Sözleşme | Hortum bilimsel hazırlık boyutları (`ENVIRONMENT_RESEARCH_ONLY`). |
| `GET /convection/hail-readiness` | DB + Sözleşme | Dolu bilimsel hazırlık boyutları (`predicted_hail_size_cm=null`). |
| `GET /convection/lightning` | DB + Sözleşme | `METADATA_ONLY`, `observed_flash_count=null`, 6 uzaktan algılama kaynağı. |
| `GET /convection/coverage` | DB + Sözleşme | 4 tehlike hazırlığı + 6 uzaktan algılama kaynağı kapsama özeti. |
| `GET /convection/quality` | DB (Sayfalı) | Yeraltı dışlama sayıları, seyrek SRH retleri ve eksik CAPE saatleri. |

## 2. Gelecek Codex Frontend Görselleştirme Handoff Notu
- Aday bileşenler: Dikey profil (Skew-T / sıcaklık-nem), rüzgâr kesmesi / hodograf (yalnız `srh_status = COMPUTED_WITH_BUNKERS_ESTIMATE` ise), donma seviyesi şeridi, vaka zaman serisi ve yıldırım/radar kapsama matrisi.
- Deprem/Taşkın/Heyelan görsel kimliği korunur; hiçbir ekranda doğrulanmamış hortum/dolu olasılığı veya resmî uyarı rozeti gösterilmez.
