# AFET360 — Tsunami Canlı Veri Entegrasyon Planı (`TSUNAMI_LIVE_DATA_INTEGRATION_PLAN.md`)

**Statü:** **`CONTRACT_ONLY_NOT_ACTIVE`** · **Aktif Worker/Scheduler:** **`0`**

| Adaptör | Akış | Lisans / İzin Durumu | Aktivasyon Ön Koşulu |
| --- | --- | --- | --- |
| `usgs_realtime_earthquakes_fdsn` | Deprem | Public Domain (`OPEN_LICENSE_CONTRACT_READY`) | Ortak AFET360 live phase onayı |
| `ioc_slsmf_realtime_sea_level` | Deniz seviyesi | IOC Open (`OPEN_METADATA_TERMS_CHECK_REQUIRED`) | İstasyon bazlı şart kontrolü |
| `afad_kandilli_seismic_streams` | Deprem | `BLOCKED_PERMISSION_REQUIRED` | Kurumsal protokol |
| `hgm_tudes_realtime_tide_gauges` | Mareograf | `BLOCKED_PERMISSION_REQUIRED` | HGM protokolü |
| `official_tsunami_bulletin_providers` | Resmî bülten | `BLOCKED_PERMISSION_REQUIRED` | KOERI-RETMC / AFAD protokolü |
| `unesco_ioc_neamtws_messages` | NEAMTWS | `BLOCKED_PERMISSION_REQUIRED` | Yetkili NEAMTWS akışı |

**Değişmez Kural:** AFET360 kendi araştırma çıktısını hiçbir zaman resmî tsunami uyarısı olarak yayımlamaz.
