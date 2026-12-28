# AFET360 — Codex Frontend Geliştirme Devir Sözleşmesi (`TS-FE-01` — `TSUNAMI_FRONTEND_HANDOFF.md`)

**Devir Statüsü:** **`READY_FOR_FRONTEND_IMPLEMENTATION_WITH_LIMITATIONS`**
**Backend Taban:** `antigravity/tsunami-ts9-final-backend-review` (`ts_0010_ts8_verification`, **`56`** tablo, **`60`** salt okunur GET API)
**Bağlayıcı Görsel Tasarım Referansları:** Earthquake PR #7, Flood PR #13, Landslide PR #25, Meteorology PR #30, Drought PR #44, Avalanche PR #54.
**Frontend Değişikliği (Antigravity):** **`0`** (`apps/web/` tamamen dokunulmadan korundu).

## 1. Codex İçin Temel Kurallar

1. Tüm veriler yalnızca gerçek 60 salt okunur `/api/v1/tsunami/*` OpenAPI GET uç noktalarından çekilir; uydurma hardcoded veri, sahte grafik veya sahte harita katmanı üretilmez.
2. Her ekranda değişmez bilimsel sınır rozetleri görünür olmalıdır (`MODEL_NOT_TRAINED`, `NOT_CALIBRATED`, `official_tsunami_warning=false`, `INUNDATION_MODEL_BLOCKED_INPUTS`, `CONTRACT_ONLY_NOT_ACTIVE`).
3. Fiziksel kıyı taşkını geometrisi olmadığından kıyı tamponları ve hidrolik bağlantılı DSM taramaları asla "tsunami tehlike bölgesi" veya "tahliye bölgesi" olarak etiketlenmez.
4. Ayrıntılı sözleşmeler:
   - [TSUNAMI_FRONTEND_ROUTE_MATRIX.md](TSUNAMI_FRONTEND_ROUTE_MATRIX.md) (12 önerilen ekran rotası)
   - [TSUNAMI_FRONTEND_API_PARITY_MATRIX.md](TSUNAMI_FRONTEND_API_PARITY_MATRIX.md) (60/60 OpenAPI GET paritesi)
   - [TSUNAMI_FRONTEND_DATA_STATE_MATRIX.md](TSUNAMI_FRONTEND_DATA_STATE_MATRIX.md)
   - [TSUNAMI_FRONTEND_MAP_LAYER_CONTRACT.md](TSUNAMI_FRONTEND_MAP_LAYER_CONTRACT.md)
   - [TSUNAMI_FRONTEND_CHART_CONTRACT.md](TSUNAMI_FRONTEND_CHART_CONTRACT.md)
   - [TSUNAMI_FRONTEND_SCIENTIFIC_DISCLOSURE_GUIDE.md](TSUNAMI_FRONTEND_SCIENTIFIC_DISCLOSURE_GUIDE.md)
