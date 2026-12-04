# AFET360 — Deprem Backend → Codex Nihai Birleşik Frontend Entegrasyon Devri (EQ-BE1..EQ-BE4)

- **Tarih:** 4 Aralık 2026 · **Ajan:** Google Antigravity → Codex
- **Kapsam:** EQ-BE1 (`ACCEPTED/CLOSED`), EQ-BE2 (`ACCEPTED/CLOSED`), EQ-BE3 (`ACCEPTED/CLOSED — DOCUMENTED_PRODUCT_LIMITATION`), EQ-BE4 (`ACCEPTED/CLOSED — DOCUMENTED_LIMITATIONS`) — **son büyük backend tamamlama paketi**.
- **Alembic Head:** `eq_be4_advanced_scientific` (`58` science tablosu, **`34` deprem tablosu**, `143` tetikleyici, `17` SHA-256 içerik özeti)
- **Toplam API:** **`82` salt-okunur `GET` ucu** (`63` EQ-7 + `8` EQ-BE2 + `5` EQ-BE3 + `6` EQ-BE4) · Makine-okunur OpenAPI: [`docs/earthquake/contracts/earthquake_openapi_eq_be4.json`](contracts/earthquake_openapi_eq_be4.json)
- **Frontend Koruma:** `apps/web/` altında **`0` dosya değişikliği**; mevcut 8 araştırma yüzeyi korunmuştur. Bu devir backend teslimini anlatır. Codex EQ-FI arayüzü ve kabul durumu [frontend entegrasyon kaydında](EARTHQUAKE_FINAL_FRONTEND_INTEGRATION.md) izlenir.

---

## 1. Yüzey Bazlı Hazır Backend Yetenekleri

### 1.1 Atlas (`/earthquake/atlas`)
- **Tam Katalog Filtre & Keyset Cursor:** `GET /api/v1/earthquakes/canonical-events` (`bbox` antimeridyen `422`, `start`/`end` UTC `[start, end)`, `min/max_magnitude`, `magnitude_type`, `min/max_depth_km`, `unknown_depth`, `provider` + `provider_scope` JSONB containment, `cursor`, `total_filtered_count`, `SET LOCAL statement_timeout = '8000ms'`).
- **Tam Katalog UTC Histogram:** `GET /api/v1/earthquakes/canonical-events/temporal-aggregation` (`hour..year`, Muğla v2 `48.934` → `203` ay, `18.28 ms`, `reconciled=true`).
- **Atlas Yoğunluk Izgarası (EQ-BE4):** `GET /api/v1/earthquakes/canonical-events/density` (`cell_size_deg` `0.05..1.0`, Muğla v2 `144` hücre `p50=82.78 ms`, `reconciled=true`, `not_physical_hazard_map=true`).
- **Yerel PostGIS Vector Tile (EQ-BE4):** `GET /api/v1/earthquakes/canonical-events/tiles/{z}/{x}/{y}.mvt` (`4 <= z <= 14`, cap `500/1500/3000`, `p50=48–65 ms`, `Cache-Control: private, no-store`, `LOCAL_RESEARCH_ONLY`).
- **3B Arazi:** Copernicus DEM GLO-30 Terrarium (`DISPLAY_READY`, Muğla pilotu).

### 1.2 Sismisite (`/earthquake/seismicity`)
- Kurtarılan `3` analiz çalışması (`12` $M_c$, `15` mekânsal hücre) + `3` kalıcı **Tinti–Mulargia** ayrık MLE (`GET /analytics/tinti-mulargia`) + `30` örtüşmesiz UTC **zamansal $M_c(t)$** penceresi (`GET /analytics/temporal-completeness`).

### 1.3 Kümelendirme (`/earthquake/clustering`)
- `3` varsayılan çalışma (`ST-DBSCAN`, `DBSCAN`, `Exact Prim HDBSCAN N=2000`) + `?include_approximate=true` ile `11.026` Ege **Approximate HDBSCAN** (`ARI=0.9850`, `AMI=0.9897`) + `26.052` üye/gürültü GeoJSON (`GET /clustering/runs/{id}/members-geojson`, `GET /clustering/clusters/{id}/details`) + ikinci fay null modeli (`HOMOGENEOUS_SPATIAL_POISSON`, `p=0.005`).

### 1.4 Artçı Deprem (`/earthquake/aftershocks`)
- `5` kohort (`4` fiziksel ana şok, çakışmasız `2020_Samos_Izmir_M3.5_R70km_v2` dahil), `6.656` aday (`3.898` uygun + `2.758` $M_c$ altı, `GET /aftershocks/sequences/{id}/members`), `15` gözlenen zaman serisi (`5/5 reconciled=true`, `GET /aftershocks/sequences/{id}/observed-series`), `5` retrospektif holdout (`as_of_eligible=false`).
- **EQ-BE4 STAI Tanı (`GET /aftershocks/sequences/{id}/stai`):** 4 kohort `EMPIRICAL_DIAGNOSTIC_ONLY`, Denizli `INSUFFICIENT_SAMPLE`; parametrik STAI düzeltmesi **`FEASIBILITY_ONLY`**.
- **EQ-BE4 Ortak Belirsizlik & Duyarlılık (`GET /aftershocks/sequences/{id}/uncertainty`):** 4 geçerli kohortta `60/60` NHPP bootstrap ortak `(K, c, p)` eğri bandı (`p05..p95`, `PARAMETER_UNCERTAINTY_BAND_NOT_FUTURE_PREDICTION_INTERVAL`) + `16` durumlu önceden tanımlı duyarlılık ızgarası; Denizli `INSUFFICIENT_SAMPLE`; Sisam/Midilli `REJECTED_SUPERCRITICAL` ETAS korunur.

### 1.5 Yer Hareketi ve Tehlike (`/earthquake/ground-motion`)
- `3` EQ-7R ASB14 GMM senaryosu (`2` örnekleyici + `1` fail-closed) — PSHA'dan kesin ayrı.
- **`252` doğrulanmış ESHM20 sayısal tehlike eğrisi** (`GET /hazard/numerical-curves`, `/{curve_id}`, `12` konum / `14` yerli düğüm × `PGA`/`SA_0_2S`/`SA_1_0S` × mean+5 epistemik kantil, `Vs30=800 m/s`, `CC-BY-4.0`, raw `poe_50yr` + ayrı `derived_poisson_points`).
- **3×2 Ürün Matrisi (`GET /hazard/products`):** `PGA` ve `SA_0_2S` (`475` / `2475` [gerçek `2499.51`] yıl) **`VERIFIED_AVAILABLE`** (`8` COG); `SA_1_0S` ızgara haritaları **`BLOCKED_UPSTREAM`** (eğriler `VERIFIED_AVAILABLE`).
- **MapLibre Tile & Nokta Örnekleme:** `GET /hazard/rasters`, `/{id}/tilejson`, `/{id}/tiles/{z}/{x}/{y}.png` (`p50=19.61 ms`, `NoData` %100 şeffaf), `/{id}/sample` (`NoData -> null`).

### 1.6 Kaynak Merkezi (`/earthquake/sources`)
- `GET /provenance/lineage` (`VERIFIED_FK_AND_MANIFEST_ONLY`), `GET /capabilities` (`9` korunan `source_gates` + `eq_be3_numerical_hazard_source`), legacy `hazard.efehr.org` `BLOCKED_TLS_CHAIN` açıklaması, `efehr-services.ethz.ch` strict TLS `CC-BY-4.0` (DOI `10.12686/a15`), ISC `LOCAL_RESEARCH_ONLY / PUBLIC_SERVING_FAIL_CLOSED_REQUIRED`.

---

## 2. Codex İçin Zorunlu Güvenlik & Regresyon Kuralları

- Tüm yeni yollar BFF allowlist'ine yalnızca `GET`, loopback, same-origin ve `Cache-Control: private, no-store` ile eklenmelidir.
- `research_only=true`, `official_warning=false`, `official_early_warning=false`, `as_of_eligible=false` ve `NoData != 0` semantiği korunmalıdır.
- Mevcut `28/28` Earthquake Edge, `31/31` Vitest, TypeScript, ESLint ve Next.js build regresyonu korunarak yeni UI testleri eklenmelidir.
