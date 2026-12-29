# AFET360 — LIVE-1 Kalıcı Araştırma Veritabanı Raporu

**Tarih:** 29 Aralık 2026  
**Migration Head:** `live_0001_continuous_acquisition` (`down_revision = int_0002_permissions_and_audit`, toplam `70` Alembic revizyonu)  
**İzole DB:** `afet360_test_research` (`infrastructure/research-db/compose.research.yaml`, loopback `127.0.0.1:54329`, volume `afet360_research_pgdata`)

---

## 1. `live` Şeması Tabloları (10 Tablo, 0 `BYTEA`)

| Tablo | Tür / Amaç | Benzersiz Kısıt / İmmutability | Gerçek Pilot Satır Sayısı |
| --- | --- | --- | ---: |
| `live.source_registry_revisions` | 30 kaynak sicili sürüm anlık görüntüleri | `UNIQUE (source_id, registry_revision_hash)` | 30 |
| `live.acquisition_runs` | Tüm HTTP edinim koşuları ve byte muhasebesi | `UNIQUE (run_id)` | 18 |
| `live.normalized_observations` | Güncel normalize gözlem/olay/istasyon görünümü (upsert) | `UNIQUE (source_id, provider_event_id)` + GiST `geom` | 1.491 |
| `live.observation_revisions` | **Append-only** değişmez revizyon geçmişi | `UNIQUE (source_id, provider_event_id, revision_id)` + `BEFORE UPDATE OR DELETE` tetikleyici | 1.491 |
| `live.provider_forecasts` | Dış sağlayıcı tahminleri (`provider_forecast_not_afet360_model=TRUE`) | `UNIQUE (source_id, provider_event_id, revision_id)` + GiST `geom` | 240 |
| `live.source_health` | Kaynak sağlığı, ETag, watermark, 8 zaman alanı, rate-limit bütçesi | `PRIMARY KEY (source_id)` | 30 |
| `live.scheduler_job_state` | Kalıcı zamanlayıcı iş durumu, devre kesici, heartbeat | `PRIMARY KEY (source_id)` | 30 |
| `live.worker_leases` | Tekil worker ve kaynak kilitleri, stale kurtarma | `PRIMARY KEY (lease_key)` | 4 |
| `live.quarantine` | Hatalı/karantina kayıtları | Append-only | 0 |
| `live.acquisition_manifests` | **Append-only** değişmez SHA-256 manifestler | `UNIQUE (run_id)` + `BEFORE UPDATE OR DELETE` tetikleyici | 18 |

## 2. Birleşik İzole Araştırma DB Özeti

- Tarihsel 7-afet bilimsel verileri (`science`, `flood`, `landslide`, `meteorology`, `drought`, `avalanche`, `tsunami`, `integration`): **359.491** satır (`261,42 MiB`).
- Canlı edinim verileri (`live` şeması): **3.352** satır (`1.491` gözlem/olay/istasyon + `1.491` revizyon + `240` sağlayıcı tahmini + `130` sicil/sağlık/iş/manifest/koşu/lease satırı).
- Kullanıcıya ait mevcut kalıcı veritabanlarına **sıfır** temas.

## 3. RBAC ve Migration Doğrulaması

- `afet360_app`: `live.*` üzerinde yalnız `SELECT` (`INSERT/UPDATE/DELETE/TRUNCATE = 0`); negatif `INSERT` testi **ENGELLEDİ (PASS)**.
- `afet360_live_ingestor` (`afet360_live_worker`): `DELETE/TRUNCATE = 0`, append-only tablolarda `UPDATE = 0`; negatif `DELETE` ve immutability `UPDATE` testleri **ENGELLEDİ (PASS)**.
- İzole `afet360_test_live1_qa` veritabanında `upgrade (head) -> downgrade (int_0002_permissions_and_audit, 0 live tablo) -> re-upgrade (head, 10 live tablo)`: **PASS**.
- `scripts/quality_recovery.py`: `REQUIRED_HEAD = "live_0001_continuous_acquisition"` ve `live` şeması parmak izi kapsamına eklendi.
