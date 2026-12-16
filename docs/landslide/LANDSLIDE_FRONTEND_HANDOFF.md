# AFET360 — Heyelan Modülü Frontend Handoff ve Bilgi Mimarisi Taslağı (Codex İçin)

**Tarih:** 15 Aralık 2026 · **Durum:** `DESIGN_HANDOFF_DRAFT` (`apps/web/` değişikliği LS-0'da **`0`** dosyadır.)  
**Sorumluluk Paylaşımı:** Görsel tasarım ve Next.js/MapLibre uygulaması **Codex** birincil sorumluluğundadır; Antigravity LS-0'da yalnızca salt okunur backend API sözleşmelerini sağlar.

## 1. Tasarım Sistemi ve Modüller Arası Tutarlılık

Gelecekteki Heyelan çalışma alanı mevcut AFET360 tasarım dilini birebir korur:
- **Referanslar:** `docs/FRONTEND_DESIGN_SYSTEM.md`, Earthquake PR #7, Flood PR #13 (`codex/flood-fl-fe-01-research-workspace`).
- **Görsel ilkeler:** `.workspace` kapsamlı koyu/açık tema, sistem sans-serif + sayısal monospace, Lucide SVG ikonları, TR/EN çift dil, WCAG AA klavye erişilebilirliği, hareket azaltma (`prefers-reduced-motion`).
- **Bilimsel etiketleme zorunluluğu:** Her ekranda `ARAŞTIRMA AMAÇLIDIR — RESMÎ UYARI DEĞİLDİR`, `MODEL_NOT_TRAINED` / `NOT_VALIDATED` durum rozetleri, kaynak atfı ve DSM/lisans uyarıları görünür kalır.

## 2. Aday Ekran Mimarisi (LS-FE — Henüz Geliştirilmedi)

| Rota | Amaç | Tüketeceği Salt Okunur API (LS-0 + Gelecek) | Zorunlu Bilimsel Uyarı |
| --- | --- | --- | --- |
| `/landslide` | Modül özeti, bilimsel hazır olma kartları, 81 il vs doğrulanmış kapsam ayrımı | `GET /api/v1/landslide/capabilities`, `scientific-readiness`, `model-status` | `MODEL_NOT_TRAINED`, `forecast_active=false`, `official_warning=false` |
| `/landslide/atlas` | Ulusal coğrafya, pilot adayları, yamaç birimleri ve ileride lisanslı envanter haritası | `GET /api/v1/landslide/geography/{overview,provinces,coverage,pilot-areas,crs-zones,crosswalk}`, `map/layers` | Envanter boşluğu heyelan yokluğu değildir; `NOT_AVAILABLE` durumları dürüstçe gösterilir |
| `/landslide/history` | Tarihli olay gözlemleri ile tarihsiz envanter poligonlarının ayrı incelemesi | LS-2 `/api/v1/landslide/events` (planlanan) | Tarihsiz MTA poligonlarında `occurrence_date = Bilinmiyor` |
| `/landslide/terrain` | 30 m/90 m Copernicus DEM DSM türevleri, eğim/bakı/TWI/yamaç birimleri | LS-3 `/api/v1/landslide/terrain/*` (planlanan) | Eğim haritası risk haritası değildir; DSM ≠ DTM |
| `/landslide/triggers` | Yağış I-D, öncül yağış, kar erimesi ve deprem tetikleyici araştırması | LS-6 `/api/v1/landslide/triggers/*` (planlanan) | Eşik aşımı kesin heyelan garantisi değildir; yakınlık nedensellik değildir |
| `/landslide/analysis` | LS-5/7 duyarlılık, spatial block CV, geographic holdout ve kalibrasyon | `GET /api/v1/landslide/model-status` (+ LS-5/7) | Duyarlılık ≠ zamansal olasılık; parsel/bina güvenliği üretilmez |
| `/landslide/sources` | Ulusal/uluslararası kaynak sicili, lisans, erişim ve prob kanıtları | `GET /api/v1/landslide/sources`, `taxonomy` | Fail-closed (`PURCHASE_REQUIRED`, `LICENSE_REVIEW_REQUIRED`, `NO_TURKEY_COVERAGE`) |

## 3. LS-0 Hazır API Zarfı (`LandslideEnvelope`)

Tüm `/api/v1/landslide/*` yanıtları standart `LandslideEnvelope` (`contract_version: "landslide-ls0.v1"`) ile döner:
`{ contract_version, module, phase, hazard_type, data_origin, concept_class, capability_state, research_only, official_warning, forecast_active, generated_at, limitations, record_count, data }`.


---

## LS-2 Tarihsel Envanter API Handoff Güncellemesi (Codex Referansı)

- `apps/web/` değişikliği **`0`** olarak korunmuştur.
- Codex'in `/landslide/history`, `/landslide/atlas` ve `/landslide/sources` ekranlarında kullanacağı 11 yeni salt okunur uç nokta [LANDSLIDE_HISTORICAL_API_CONTRACT.md](LANDSLIDE_HISTORICAL_API_CONTRACT.md) belgesinde tanımlanmıştır.
- Görsel tasarım, Earthquake PR #7, Flood PR #13 (`77f5d85378033de4301f37698abc9d542a2d1814`) ve `docs/FRONTEND_DESIGN_SYSTEM.md` ile uyumlu kalmalıdır.
- Arayüz, `/events` (tarihli olaylar) ile `/inventory` (tarihsiz ayak izleri dâhil kaynak kayıtları) ve `CONNECTED_EMPTY` ile `503` (DB erişilemez) durumlarını görsel olarak kesin biçimde ayırmalıdır.


---

## LS-3 Codex Frontend Handoff (Arazi Katmanları ve Yamaç Birimi Sözleşmesi)

> **Not:** LS-3 kapsamında `apps/web/` altında **0 değişiklik** yapılmıştır. Bu bölüm gelecekteki Codex görselleştirme fazı için sözleşme aktarımıdır.

1. **Veri Kaynağı Uç Noktaları:** `/api/v1/landslide/terrain/{overview,factors,assets,assets/{id},coverage,quality,slope-units,slope-units/{id}}` ve `/api/v1/landslide/inventory/{record_id}/terrain`.
2. **Raster Karo Durumu:** Şu aşamada `METADATA_ONLY_NO_LIVE_LANDSLIDE_TILE_SERVER`; sahte raster karo çizilmemelidir.
3. **Lejant ve Bilimsel Uyarı Semantiği:**
   - `elevation`: DSM (çıplak zemin DTM değil), birim `m` (`EGM2008`).
   - `aspect_deg`: Düzlük (`< 0,01°`) şeffaf/`Tanımsız` gösterilmeli; asla `0° (Kuzey)` ile boyanmamalıdır.
   - `plan_curvature` / `profile_curvature`: Çift kutuplu (diverging) renk skalası (`+` dışbükey/sırt, `-` içbükey/çukur).
   - `twi` / `spi`: Lejant başlığında açıkça **"Topografik İndeks — Gözlenmiş Toprak Nemi / Heyelan Olasılığı Değildir"** uyarısı yer almalıdır.
   - `slope-units`: `WATERSHED_DIVIDE_VALLEY_SIDE_HALF_BASIN` (`r.slopeunits` değil); seçilen birimde alan, eğim ort/std/maks ve dairesel bakı varyansı gösterilmelidir.
   - `insufficient_pixel_support = True` bayraklı footprint'lerde (`800/1.211`) 30 m piksel çözünürlük uyarısı görünür olmalıdır.
