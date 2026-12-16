# AFET360 — MET-2R Tarihsel Envanter Bilimsel Sözleşme QA Raporu

**Tarih:** 2026-12-16  
**Branch / PR:** `antigravity/meteorology-met2-historical-inventory` (PR #21)  
**Kapsam:** MET-2 bilimsel sözleşme, coğrafi kanıt, kalite kapsam ayrımı, etki muhasebesi ve lisans tutarlılığı sertleştirmesi

## 1. Sertleştirilen Bilimsel Sözleşmeler
| Alan | Önceki Durum (MET-2) | MET-2R Sertleştirmesi |
| :--- | :--- | :--- |
| **Olay Zaman Sözleşmesi** | `TornadoEventContract` ve `HailEventContract` yalnızca `occurrence_date` kontrol ediyordu. | `EXACT_UTC` timezone-aware `occurrence_window_start_utc` zorunlu kılar; `YEAR`/`MONTH` kesin gün içeremez; `UNKNOWN` hiçbir tarih/pencere taşıyamaz; `end >= start` zorunlu. |
| **Hortum Şiddet & İz** | `intensity_rating` biçim doğrulaması yoktu; iz türü alanı yoktu. | `FUJITA` (`F0..F5`), `ENHANCED_FUJITA` (`EF0..EF5`), `IF_SCALE` (`IF0..IF5`, `.5` adımlı) regex doğrulaması ve `track_evidence_type` (`NONE`/`REPORTED_TRACK`/`OBSERVED_TRACK`) eklendi. |
| **Dolu Eşik Tutarlılığı** | `max_hail_diameter_cm` ile `exceeds_severe_threshold` çapraz doğrulanmıyordu. | `threshold_operator` (`>=` / `>`) ile tutarlılık doğrulaması, `measurement_uncertainty_cm` ve bilinmeyen çapta `verified_size_class_evidence=True` zorunluluğu eklendi. |
| **Coğrafi Kanıt** | `is_within_turkiye_boundary: bool = True` varsayılanı vardı. | `within_turkiye_boundary` (`YES`/`NO`/`UNKNOWN`, varsayılan `UNKNOWN`), `spatial_verification_status` (`NOT_ASSESSED`), `geometry_type`, `is_empty_geometry`, `srid`, `boundary_source_revision` zorunluluğu eklendi. |
| **Kalite Kapsam Ayrımı** | 0 B HEAD probları `asset_checksum=PASS` ve 0 gerçek olay varken `temporal_evidence=PASS` dönüyordu. | 5 `QualityAssessmentScope` eklendi (`CONTRACT_VALIDATION`, `SYNTHETIC_FIXTURE_VALIDATION`, `SOURCE_METADATA_ASSESSMENT`, `REAL_EVENT_INVENTORY_ASSESSMENT`, `LIVE_DATABASE_ASSESSMENT`). 0 gerçek olayda `asset_checksum=NOT_APPLICABLE`, gerçek olay boyutları `NOT_ASSESSED`. |
| **Etki Toplama & Lisans** | Aynı `(event_id, impact_scope)` çift raporları aynı para birimi/yılda toplanabiliyordu; API lisans filtresi eksikti. | `sum_economic_losses_strict()` mükerrer `(event_id, impact_scope)`, sentetik ve lisans engelli kayıtları reddeder; `/events/{event_id}/sources` ve `/events/{event_id}/impacts` lisans allowlist + `is_synthetic=FALSE` uygular. |
| **MGM Toplu Referansları** | Yalnız genel portal URL yer alıyordu. | `report_document_title`, `report_table_or_page_ref` ve `access_evidence` alanları eklendi (`2023: 1.475`, `2025: 1.011`, `is_aggregate_summary=True`). |

## 2. Doğrulama Sonucu
- `ruff format`, `ruff check`, `mypy`, `pytest tests/meteorology/ tests/api/test_weather.py tests/api/test_api.py` ve PR #21 exact-head CI ile doğrulanmıştır.
- `apps/web/` değişikliği: **0**.
