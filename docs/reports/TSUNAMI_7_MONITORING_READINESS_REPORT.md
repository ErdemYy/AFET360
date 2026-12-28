# AFET360 — TSUNAMI-7 Deniz Seviyesi İzleme ve Erken Uyarı Entegrasyon Hazırlığı Raporu (`TSUNAMI_7_MONITORING_READINESS_REPORT.md`)

**Tarih:** 28 Aralık 2026 · **Faz:** `TSUNAMI-7` · **Canlı Entegrasyon Statüsü:** **`CONTRACT_ONLY_NOT_ACTIVE`**
**Bilimsel Statü:** `official_tsunami_warning=false` · `operational_tsunami_forecast=false` · `live_workers_active=false`

## 1. Canlı Veri Sağlayıcı Adaptör Sözleşmeleri (6 Akış — Kalıcı Worker = 0)

1. `usgs_realtime_earthquakes_fdsn`: `OPEN_LICENSE_CONTRACT_READY` (`CONTRACT_ONLY_NOT_ACTIVE`)
2. `afad_kandilli_seismic_streams`: `BLOCKED_PERMISSION_REQUIRED`
3. `ioc_slsmf_realtime_sea_level`: `OPEN_METADATA_TERMS_CHECK_REQUIRED`
4. `hgm_tudes_realtime_tide_gauges`: `BLOCKED_PERMISSION_REQUIRED`
5. `official_tsunami_bulletin_providers` (KOERI-RETMC / AFAD): `BLOCKED_PERMISSION_REQUIRED`
6. `unesco_ioc_neamtws_messages`: `BLOCKED_PERMISSION_REQUIRED`

Hiçbir kalıcı downloader, abonelik, worker veya scheduler başlatılmamıştır (`0 B` canlı akış transferi).

## 2. Çevrimdışı Deniz Seviyesi Sinyal Araştırması (`analyze_sea_level_signal_replay`)

- Lineer trend + M2/S2 harmonik gelgit çıkarma, örnekleme aralığı ve boşluk tespiti, MAD aykırı değer QC, pozitif ve **negatif dalga çekilmesi** korunumu (`negative_withdrawals_preserved=true`).
- Algoritmik aday sinyaller kesinlikle **`ALGORITHMIC_WAVE_CANDIDATE_UNCONFIRMED`** sınıfındadır (`algorithmic_candidate_is_confirmed_tsunami=false`, `false_alarm_rate_calibrated=false`).

## 3. Resmî Bülten Sözleşmesi (`OfficialTsunamiBulletinContract`)

- 11 zorunlu alan (`issuing_authority`, `message_id`, `issue_time_utc`, `event_time_utc`, `revision_version`, `update_or_cancellation`, `affected_region`, `official_status`, `source_provenance`, `expiry_utc`, `ingestion_latency_s`).
- AFET360'ın kendisini yetkili kurum olarak yayımlaması hem Pydantic doğrulayıcısı hem PostgreSQL `CHECK` kısıtı ile engellenmiştir. Süresi dolmuş veya iptal edilmiş bültenler asla aktif gösterilmez.
- **Migration:** `ts_0009_ts7_monitoring_ready` (`52` tablo, `0 BYTEA`, SELECT-only) · **API:** **`56`** GET (`+4`) · **Frontend (`apps/web/`):** `0`.
