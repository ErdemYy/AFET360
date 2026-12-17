# AFET360 Meteoroloji — MET-9R Frontend Handoff OpenAPI Parity Raporu

**Tarih:** 17 Aralık 2026  
**Kaynak Şema:** FastAPI `create_app().openapi()` (`/openapi.json`)  
**Denetlenen Endpoint Sayısı:** **140** salt okunur `GET /api/v1/meteorology/*` endpoint'i  
**Frontend Değişikliği:** `apps/web/` altında **0 dosya** (Codex `MET-FE-01` çalışma hattı korundu).  
**Sahte Alias Sayısı:** **0** (olmayan yollar için yapay alias oluşturulmadı).

## 1. Tespit Edilen ve Düzeltilen Rota Uyumsuzlukları

`docs/meteorology/METEOROLOGY_FRONTEND_HANDOFF.md` belgesindeki önerilen yollar canlı FastAPI `/openapi.json` şemasıyla karşılaştırılmış ve aşağıdaki uyumsuzluklar düzeltilmiştir:

| Eski (Hatalı) Handoff Yolu | OpenAPI Durumu | Gerçek Backend Endpoint'leri (`/api/v1/meteorology/...`) | Sınırlama / Not |
|---|---|---|---|
| `/overview` | YOK | `/capabilities`, `/taxonomy`, `/sources`, `/variables`, `/scientific-readiness`, `/data-quality`, `/model-status`, `/forecast-status`, `/geography/overview`, `/verification/overview`, `/verification/limitations` | Tekil üst-düzey `/overview` yoktur; sayfa birden fazla metadata/readiness endpoint'i birleştirir. |
| `/stations/quality` | YOK | `/stations`, `/stations/statistics`, `/stations/{station_id}`, `/stations/{station_id}/coverage`, `/stations/{station_id}/observations`, `/observations/coverage`, `/data-quality` | İstasyon kalite/kapsam metrikleri `/stations/{station_id}/coverage` ve `/data-quality` üzerinden sağlanır. |
| `/climatology/era5-status` | YOK | `/climatology/overview`, `/climatology/baselines`, `/climatology/assets`, `/climatology/assets/{asset_id}`, `/climatology/coverage`, `/climatology/quality` | ERA5 smoke/üretim durumu `/climatology/overview` ve `/climatology/assets` altındadır (`baseline_frozen=false`). |
| `/temperature/extremes`, `/temperature/coldwaves` | YOK | `/temperature/cold-waves` (tireli), `/temperature/overview`, `/temperature/heatwaves`, `/temperature/compound-heat`, `/temperature/frost`, `/temperature/tropical-nights`, `/extremes/annual`, `/extremes/seasonal`, `/extremes/indices` | Tireli `/cold-waves` yazımı zorunludur; ETCCDI indeksleri `/extremes/*` önekinde yer alır. |
| `/convective/overview`, `/convective/profiles`, `/convective/shear`, `/convective/srh`, `/convective/freezing-level` | YOK | `/convection/overview`, `/convection/profiles`, `/convection/wind-shear`, `/convection/helicity`, `/convection/freezing-level`, `/convection/instability`, `/convection/cases`, `/convection/lightning`, `/convection/hail-readiness`, `/convection/tornado-readiness` | Gerçek önek `/convection/*` şeklindedir; shear → `wind-shear`, SRH → `helicity`. |
| `/winter/snow`, `/winter/fog` | YOK | `/winter/snow-depth`, `/winter/snow-episodes`, `/winter/snowfall`, `/winter/blizzard`, `/winter/freezing-rain`, `/atmosphere/fog`, `/atmosphere/visibility`, `/atmosphere/present-weather` | Kar derinliği `/winter/snow-depth` altındadır; sis ve görüş `/atmosphere/*` altındadır. |
| `/dust/overview`, `/dust/observations`, `/dust/sources`, `/dust/limitations` | YOK | `/atmosphere/dust`, `/atmosphere/dust/cases`, `/sources`, `/data-quality` | Ayrı `/dust/*` öneki yoktur; toz verileri `/atmosphere/dust*` altındadır. |
| `/forecasts/ensemble`, `/forecasts/exceedance` | YOK | `/forecasts/ensemble/members`, `/forecasts/ensemble/statistics`, `/forecasts/ensemble/exceedance`, `/forecasts/overview`, `/forecasts/runs`, `/forecasts/readiness` | Ensemble çıktıları `/forecasts/ensemble/{members,statistics,exceedance}` altında ayrıştırılmıştır. |

## 2. Codex (`MET-FE-01`) Uyumluluk Beyanı

- **Breaking Change:** `0`. Mevcut 140 endpoint'in URL, HTTP durum kodu (`200`/`404`/`503`) ve JSON zarf sözleşmeleri korunmuştur.
- **Güncellenen Belge:** `docs/meteorology/METEOROLOGY_FRONTEND_HANDOFF.md` tüm 12 önerilen sayfa için gerçek OpenAPI yolları ve bilinen sınırlamalarla güncellenmiştir.
