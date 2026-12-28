# AFET360 — TSUNAMI-0 Temel Kurulum ve Doğrulama Raporu (`TSUNAMI_0_FOUNDATION_REPORT.md`)

**Tarih:** 28 Aralık 2026 · **Ajan:** Google Antigravity
**Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · **TSUNAMI-1:** **`PLANNED_NOT_STARTED`**
**Başlangıç Checkpoint'i:** PR #53 (`antigravity/avalanche-av9-final-backend-review`), Exact HEAD `4167f9ebf00f963adbd51c4abee3fcfc800a15d9`, Full CI `52132446830` SUCCESS, `av_0009_model_verification`.
**Çalışma Dalı & İzole Worktree:** `antigravity/tsunami-ts0-foundation` · `AFET360-Tsunami-Foundation` (Stacked Draft PR → PR #53).

## 1. Teslimat Özeti

- **Backend Modülü (`apps/api/afet360_api/tsunami/`):**
  - `__init__.py` — Değişmez TSUNAMI-0 bilimsel sınır bayrakları (`MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `forecast_active=false`, `operational_tsunami_forecast=false`, `official_tsunami_warning=false`, `official_tsunami_hazard_zone=false`, `official_evacuation_zone=false`, `validated_wave_propagation=false`, `validated_arrival_time_prediction=false`, `validated_inundation_prediction=false`, `casualty_prediction_active=false`, `building_damage_prediction_active=false`, `economic_loss_prediction_active=false`).
  - `taxonomy.py` — **26** kanonik tsunami kavramı, **8** birbirinin yerine geçemeyen ürün sınıfı, **4** salt okunur çapraz afet handoff sözleşmesi (Earthquake, Landslide, Flood, Meteorology; diğer modüllerde 0 çalışma zamanı değişikliği).
  - `contracts.py` — 20 alanlı kanonik tarihsel tsunami olay sözleşmesi, zorunlu dikey datum ayrımı (`validate_vertical_datum_compatibility`), birim/koordinat/sonluluk doğrulaması (`NaN`/`Inf` reddi), dalga metrik ayrımı (`wave_height_m >= wave_amplitude_m`).
  - `source_registry.py` — **23** aday veri kaynağı (5 kategori), canlı TLS doğrulama sonuçları ve fail-closed `is_tsunami_source_eligible_for_acquisition` kapısı.
  - `variable_registry.py` — **28** dikey datum ve birim korumalı fiziksel değişken.
  - `method_registry.py` — **13** fiziksel model, sayısal yöntem ve açık kaynak çözücü (0 simülasyon çalıştırıldı).
  - `readiness.py` — 81 il (28 kıyı / 53 iç kesim, iç illere sıfır risk/güvenli ataması yok), 7 kıyı/kaynak sistemi ve 4 ayrı kapsama katmanı.
  - `routes.py` — **`11`** salt okunur `GET` endpoint'i (`/api/v1/tsunami/*`), `CONNECTED_EMPTY`, `503`, `422`, 5000 ms timeout ve OpenAPI paritesi.
- **PostgreSQL/PostGIS Migration (`ts_0001_foundation`):**
  - `down_revision = "av_0009_model_verification"`, ayrı `tsunami` şeması, **`13`** tablo, **`0`** `BYTEA` sütun, **`1`** GiST indeksi (`tsunami_coastal_units.geom`), `afet360_app` yalnızca **`SELECT`** yetkisi.
  - İzole PostGIS (`postgis/postgis:17-3.6`, `--rm`, kalıcı kullanıcı DB'sine dokunulmadı): `upgrade` (`13` tsunami tablosu + `104` avalanche tablosu korundu) → `downgrade` (`av_0009_model_verification`, `0` tsunami tablosu) → `re-upgrade` (`ts_0001_foundation`, `13` tsunami tablosu) **PASS** (`17,56 s`, Peak OS RSS `103,90 MiB`).

## 2. Veri, Donanım ve Kaynak Bütçesi Ölçümü

| Metrik | TSUNAMI-0 Tavanı | Gerçek Ölçüm | Durum |
| --- | --- | --- | --- |
| Yeni büyük ham veri edinimi | Yasak (`0 B`) | `0 B` | **PASS** |
| Küçük metadata prob transferi | `<= 20 MiB` | **`7.217 B` (`7,05 KiB`)** | **PASS** |
| İşlemci / Thread | CPU-only, `<= 2` thread | CPU-only, tek iş parçacığı | **PASS** |
| Peak OS RSS | `<= 2 GiB` (`2.048 MiB`) | **`103,90 MiB`** (izole PostGIS QA) | **PASS** |
| İşlem süresi | Kontrollü | `33,8 s` (problar) + `17,56 s` (PostGIS QA) + `16,42 s` (pytest) | **PASS** |
| Frontend (`apps/web/`) değişikliği | `0` | **`0`** | **PASS** |
| Yeni Python/Node bağımlılığı | `0` | **`0`** | **PASS** |

## 3. Test, Kalite Kapısı ve Graphify Durumu

- **Pytest (`33/33 PASS`):** `tests/tsunami/test_ts0_foundation.py` (`7/7`), `tests/avalanche/test_av0_foundation.py` (`6/6`), `tests/avalanche/test_av9_final_backend_review.py` (`3/3`), `tests/drought/test_dr0_foundation.py` (`7/7`), `tests/meteorology/test_met0_foundation.py` (`10/10`).
- **OpenAPI Paritesi:** `/api/v1/tsunami/*` altında tam **`11`** salt okunur `GET` endpoint'i (`0` yazma metodu); Avalanche `138/138` GET paritesi korundu.
- **Ruff & Mypy:** `0` lint hatası, `0` tip hatası (`9` dosya).
- **İzole PostGIS Migration & SELECT-only Rol QA:** **PASS** (`afet360_app` 13/13 `SELECT=true`, `INSERT/UPDATE/DELETE=false`).
- **Graphify:** Tek-graf politikası gereği kabul öncesi **`NOT_RUN`** olarak raporlandı.
- **Korunan Çalışma Hatları:** `main`, Earthquake PR #7, Flood PR #10–13, Landslide PR #14–18/#25, Meteorology PR #19–30, Drought PR #31–44, Avalanche PR #43–54 (PR #54 görsel kabul referansı olarak korundu), Wildfire Colab/Drive, ham veri arşivleri, kalıcı DB'ler ve Codex worktree'leri dokunulmadan korundu.
