# AFET360 — LIVE-2 Gerçek API Parite Raporu

**Tarih:** 29 Aralık 2026  
**OpenAPI Toplam GET:** **756** (`0` mutasyon endpoint'i, `14` `/api/v1/live/*` GET)  
**Test Edilen Canlı Ortam:** FastAPI `http://127.0.0.1:18084` + Next.js BFF `http://127.0.0.1:3184` + İzole PostGIS `afet360_research_postgis` (`127.0.0.1:54329`, `afet360_app` SELECT-only)

---

## 1. 14 LIVE API Parite Doğrulama Tablosu

| # | FastAPI Yolu | Next.js BFF Yolu | FastAPI HTTP | BFF HTTP | Gerçek Veri / Doğrulama Özeti |
| :---: | --- | --- | :---: | :---: | --- |
| 1 | `GET /api/v1/live/status` | `/api/live/status` | **200** | **200** | `30` kaynak (`14` açık, `16` kilitli), `scheduler_runtime.runtime_state=STOPPED_CONFIG_DISABLED` |
| 2 | `GET /api/v1/live/sources/health` | `/api/live/sources/health` | **200** | **200** | `30` kaynak, 3 ayrı eksen (`source_availability_status`, `data_freshness_status`, `data_coverage_status`) |
| 3 | `GET /api/v1/live/retrievals/latest` | `/api/live/retrievals/latest` | **200** | **200** | Son başarılı HTTP edinimleri (`eq_usgs_comcat`, `met_open_meteo_forecast`, `ts_ioc_slsmf_stations`) |
| 4 | `GET /api/v1/live/freshness` | `/api/live/freshness` | **200** | **200** | 8 ayrı zaman alanı + dinamik UTC `evaluated_at_utc` |
| 5 | `GET /api/v1/live/coverage` | `/api/live/coverage` | **200** | **200** | 8 afet modülü kapsam özeti + zamanlama politikaları |
| 6 | `GET /api/v1/live/audit` | `/api/live/audit` | **200** | **200** | `18` gerçek pilot edinim koşusu |
| 7 | `GET /api/v1/live/observations` | `/api/live/observations` | **200** | **200** | `1.491` toplam gözlem (`location_key` eklemeli filtresi doğrulandı) |
| 8 | `GET /api/v1/live/observations/{id}/revisions` | `/api/live/observations/1/revisions` | **200** | **200** | Append-only revizyon geçmişi (`404` bilinmeyen ID için korundu) |
| 9 | `GET /api/v1/live/earthquakes` | `/api/live/earthquakes` | **200** | **200** | `6` gerçek USGS ComCat olayı (`earthquake_prediction_active=false`, `official_warning=false`) |
| 10 | `GET /api/v1/live/meteorology/forecasts` | `/api/live/meteorology/forecasts` | **200** | **200** | `240` gerçek Open-Meteo tahmini (`5` pilot nokta × `48` saat, `strict_as_of_eligible=false`) |
| 11 | `GET /api/v1/live/sea-level/availability` | `/api/live/sea-level/availability` | **200** | **200** | `60` katalog istasyonu + `1.425` gerçek ölçüm (`bodr`: 711, `sino`: 714) ayrı raporlandı |
| 12 | `GET /api/v1/live/acquisitions/history` | `/api/live/acquisitions/history` | **200** | **200** | `18` koşu + `manifest_sha256` + wire/retry byte muhasebesi |
| 13 | `GET /api/v1/live/scheduler/jobs` | `/api/live/scheduler/jobs` | **200** | **200** | `30` iş + `4` lease + gerçek `scheduler_runtime` özeti |
| 14 | `GET /api/v1/live/adapters/readiness` | `/api/live/adapters/readiness` | **200** | **200** | `30` adaptör hazırlığı (`firms_map_key_requires_user_approval=true`) |

## 2. Hata ve Güvenlik Sözleşmeleri
- İzin dışı rota (`/api/live/admin/trigger`, `/api/live/not-a-route`): **HTTP 404**
- İzin dışı sorgu parametresi (`/api/live/status?inject=1`): **HTTP 422**
- Veritabanı kapalı / erişilemez durumu: DB tabanlı uç noktalarda gerçek **HTTP 503**, `/api/live/status` üzerinde `runtime_state = UNKNOWN_DB_UNAVAILABLE`.
- Özel alan temizliği (`raw_payload`, `file_path`, `token` vb.): BFF proxy birim testinde **PASS**.
