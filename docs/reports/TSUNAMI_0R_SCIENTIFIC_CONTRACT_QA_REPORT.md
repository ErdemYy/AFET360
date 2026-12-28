# AFET360 — TSUNAMI-0R Bilimsel Sözleşme QA Raporu (`TSUNAMI_0R_SCIENTIFIC_CONTRACT_QA_REPORT.md`)

**Tarih:** 2026-12-28 · **Faz:** `TSUNAMI-0R` (PR #55 üzerinde bilimsel sözleşme sertleştirmesi)  
**Başlangıç Checkpoint'i:** `f59ecc8d12c332b7a4847537dae3defeb527a4a4` (Exact-head Full CI `52277988679` SUCCESS)  
**Yeni Ham Veri Transferi:** **`0 B`** · **Frontend (`apps/web/`) Değişikliği:** **`0`**

## 1. Sertleştirilen Bilimsel Sözleşmeler

| Alan | TSUNAMI-0 Açığı | TSUNAMI-0R Düzeltmesi | Kanıt Modülü |
| --- | --- | --- | --- |
| Dikey Datum | `explicit_datum_transformation_applied=True` tek başına kanıt kabul ediliyordu; varsayılan `MEAN_SEA_LEVEL_MSL` vardı. | 12 zorunlu alanlı `VerticalDatumTransformationEvidence` + `VERIFIED` statüsü zorunlu; boolean kısayol `VERTICAL_DATUM_RECONCILIATION_REQUIRED` ile reddedilir; varsayılan `UNKNOWN`; yerel referans yüzeyi/epoch ayrımı eklendi. | `contracts.py` (`ts0r.contracts.v2`) |
| Tarihsel Olay | `observation_station_id` ve boolean `has_non_earthquake_wave_evidence=True` doğrulama sayılıyordu; `event_month`/`calendar_system` eksikti; model alan sayısı ile doküman uyuşmuyordu. | Benzersiz boş olmayan `source_record_ids`, `EXACT_*` için zorunlu `event_time_utc` + tarih uyum denetimi, `YEAR_ONLY`/`MONTH_ONLY` veri kaybı olmadan sahte saat yasağı, antik takvim/yıl numaralandırması, eşli büyüklük/tür, zorunlu yapısal `TsunamiVerificationEvidence`, ayrı kaynak/kıyı konumu, negatif anomali/çekilme koruması ve dinamik alan sayısı paritesi. | `contracts.py`, `readiness.py` |
| Kaynak Erişimi | Portal `HTTP 200` ile ürün erişimi/indirme ucu/lisans ayrımı tek alanda toplanmıştı; `HTTP 404` genel ürün yokluğu gibi okunabiliyordu. | 10 ayrı erişim statüsü (`PORTAL_REACHABLE`, `API_REACHABLE`, `PRODUCT_METADATA_VERIFIED`, `DOWNLOAD_ENDPOINT_VERIFIED`, `LICENSE_VERIFIED`, `AUTH_REQUIRED`, `PERMISSION_REQUIRED`, `NOT_ACQUIRED`, `VERIFIED_COMPLETE`, `TLS_OR_ACCESS_BLOCKED`) eklendi; kısıtlı kaynaklar fail-closed korundu. | `source_registry.py`, `routes.py` |
| Kıyı İli Hazırlığı | 28 kıyı ili listesi geometrik doğrulama öncesi kesin gibi görünüyordu. | `PROVISIONAL_COASTAL_PROVINCE_CLASSIFICATION` statüsü eklendi; TSUNAMI-1 gerçek kıyı kesişimiyle uzlaştırılacak. | `readiness.py` |

## 2. Geriye Dönük Uyumluluk ve Additive Migration

- **Mevcut 11 GET API sözleşmesi korundu:** Hiçbir yol silinmedi veya kırılmadı (`11/11` OpenAPI GET paritesi). Yalnızca additive alanlar eklendi (`access_status_counts`, `coastal_province_classification_status`, `canonical_field_count`, `canonical_fields`).
- **Additive Migration:** `ts_0001_foundation` geçmişi değiştirilmeden `ts_0002_ts0r_hardening` (`down_revision = ts_0001_foundation`) eklendi. Yeni tablo: `tsunami.tsunami_vertical_datum_transformations` (toplam **`14`** tsunami tablosu, `0 BYTEA`, `afet360_app` yalnız `SELECT`).

## 3. Değişmez Bilimsel Sınırlar

`MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `forecast_active=false`, `operational_tsunami_forecast=false`, `official_tsunami_warning=false`, `official_tsunami_hazard_zone=false`, `official_evacuation_zone=false`, `validated_wave_propagation=false`, `validated_arrival_time_prediction=false`, `validated_inundation_prediction=false`, `casualty_prediction_active=false`, `building_damage_prediction_active=false`, `economic_loss_prediction_active=false`.
