# AFET360 — LIVE-0 Ortak Canlı Veri Edinim Mimarisi

**Tarih:** 29 Aralık 2026  
**Faz / Durum:** `LIVE-0` · **`REVIEW_REQUIRED_WITH_LIMITATIONS`**  
**Çalışma Dalı:** `antigravity/integration-03-live0-foundation`  
**Değişmez Bilimsel & Güvenlik Sınırları:** `live_scheduler_active=false`, `forecast_active=false`, `official_warning=false`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`.

---

## 1. Mimari Amaç ve Kapsam

`apps/api/afet360_api/live/` paketi, AFET360'ın 7 birleşik afet modülü (Deprem, Meteoroloji, Sel, Heyelan, Kuraklık, Çığ, Tsunami) ile izole Orman Yangını (Wildfire) modülü için ortak, yeniden kullanılabilir, fail-closed canlı veri edinim temelini sağlar. Yeni üçüncü parti bağımlılık eklenmemiştir (`httpx` ve Python standart kütüphanesi kullanılır).

## 2. Modül Katmanları

| Modül | Sorumluluk | Güvenlik / Bilimsel Kural |
| --- | --- | --- |
| `live/source_registry.py` | 8 afet için 29 kanonik kaynak kaydı (`LIVE_SOURCE_REGISTRY`) | Kaynağın listelenmesi izin değildir; `ingestion_permitted` yalnız `APPROVED_OPEN`/`RESEARCH_ONLY` + `auth_required=False` + `official_warning_channel=False` + geçerli endpoint durumunda `True` olur |
| `live/temporal.py` | 8 zaman alanlı `TemporalScientificEnvelope` ve sızıntı denetimi | `retrieval_time` asla `publication_time` veya `forecast_reference_time` yerine geçmez; reanaliz asla operasyonel gelecek tahmini ilan edilemez |
| `live/ingestion.py` | `LiveHttpClient`, `LiveCheckpointStore`, `normalize_unit`, `run_live_source_pilot`, 3 açık adaptör | `verify_tls=True` zorunlu; `10 MiB`/pilot ve `30 MiB` toplam transfer kilidi; retry + exponential backoff; rate-limit; ETag/Last-Modified (`304 Not Modified`); watermark; duplicate koruması; karantina; immutable SHA-256 manifest |
| `live/scheduler.py` | LIVE-1 zamanlama politikaları, `SingleRunLease`, disk kapasite kapısı | `LIVE_SCHEDULER_ACTIVE = False` sabit kapalıdır; sürekli arka plan indirici çalıştırılmaz |
| `live/routes.py` | 6 eklemeli salt okunur `GET` endpoint'i (`/api/v1/live/*`) | Mevcut 742 GET sözleşmesine dokunmaz; edinilmemiş veri için uydurma zaman veya başarı durumu üretmez |

## 3. Veri Akışı ve İzolasyon

```text
[Upstream Open Source]
   │  (TLS verify=True, Timeout, Retry/Backoff, Rate-Limit, ETag/If-Modified-Since, <=10 MiB Cap)
   ▼
LiveHttpClient ──► SHA-256 + Raw Bytes
   │
   ▼
Source Adapter Parser (Schema Validation + Unit Normalization + Coordinate/Time QC)
   ├── Geçersiz / Bozuk Kayıt ──► live0_quarantine.jsonl (Fail-Closed)
   └── Geçerli Kayıt ──► Duplicate Key & Watermark Check (live0_checkpoint.json)
                             └── Immutable AcquisitionManifest ──► live0_audit_log.jsonl
```

- **Wildfire İzolasyonu:** Wildfire tarihsel Kaggle, Google Drive, Earthdata, production ledger, lease ve checkpoint dosyalarına hiçbir temas yoktur.
- **Kalıcı DB İzolasyonu:** LIVE-0 pilotları yalnızca `.local/live0/pilot_test/` geçici alanında çalışır; kullanıcıya ait kalıcı DB'lere yazılmaz.
