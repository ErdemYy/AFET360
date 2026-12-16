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
   - `insufficient_pixel_support = True` bayraklı footprint'lerde (`1.209/1.211` alan-ağırlıklı efektif piksel < 4) 30 m piksel çözünürlük uyarısı görünür olmalıdır.

---

## LS-3R + LS-4 Codex Frontend Handoff (Dinamik Tetikleyiciler ve Mekânsal-Zamansal Analiz)

> **Not:** LS-3R ve LS-4 kapsamında `apps/web/` altında **0 değişiklik** yapılmıştır. Earthquake PR #7 ve Flood PR #13 (`77f5d85378033de4301f37698abc9d542a2d1814`) ortak tasarım sistemi (`docs/FRONTEND_DESIGN_SYSTEM.md`) korunur; frontend geliştirmesi Codex sorumluluğundadır.

### 1. Güncel 7 Aday Ekran ve Toplam 45 Salt Okunur API Envanteri

| Aday Yüzey | Rota | Salt Okunur Backend Uç Noktaları | Zorunlu Bilimsel Rozet / Uyarı |
| --- | --- | --- | --- |
| **Genel Bakış** | `/landslide` | `/capabilities`, `/scientific-readiness`, `/model-status`, `/analysis/readiness` | `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `forecast_active=false`, `official_warning=false` |
| **Ulusal Heyelan Atlası** | `/landslide/atlas` | `/geography/{overview,provinces,coverage,pilot-areas,crs-zones,crosswalk}`, `/map/layers` | Envanter boşluğu heyelan yokluğu değildir |
| **Tarihsel Envanter** | `/landslide/history` | `/events`, `/events/{id}`, `/inventory`, `/inventory/{id}`, `/inventory/{id}/terrain`, `/data-quality` | `confirmed_independent_event_count=NULL`, `negative_label_count=0` |
| **Arazi ve Yamaç Birimleri** | `/landslide/terrain` | `/terrain/{overview,factors,assets,assets/{id},coverage,quality,slope-units,slope-units/{id}}` | DSM ≠ DTM; `CANDIDATE_RESEARCH_SLOPE_UNITS_ALTERNATIVE` (`3.998` parçalı çoklu poligon); `METADATA_ONLY` |
| **Yağış ve Tetikleyiciler** | `/landslide/triggers` | `/episodes`, `/episodes/{id}`, `/episodes/{id}/temporal-evidence`, `/episodes/{id}/weather`, `/episodes/{id}/antecedent-factors` | `0,25°` ERA5 yeniden analizi istasyon gözlemi değildir; `YEAR`-only 3 epizot bloklu; `as_of_eligible=false` |
| **Bilimsel Analiz Laboratuvarı** | `/landslide/analysis` | `/analysis/{spatiotemporal,episode-distribution,terrain-associations,trigger-associations,readiness,limitations}` | `N=8` epizot (pseudo-replication engeli); `Dogankent_2020=%58,37`; `EXPLORATORY` / `NOT_VALIDATED` |
| **Veri ve Kaynak Merkezi** | `/landslide/sources` | `/sources`, `/taxonomy` | Fail-closed (`PURCHASE_REQUIRED`, `LICENSE_REVIEW_REQUIRED`, `ACCESS_UNREACHABLE_BLOCKED`, `NO_TURKEY_COVERAGE`) |

### 2. LS-4 Arayüz Güvenlik ve Durum Semantiği
- **Bağlam ayrımı:** Çevrimdışı edinim manifesti (`OFFLINE_ACQUISITION_MANIFEST`) ile canlı DB (`LIVE_DATABASE_CONNECTED_EMPTY` / `503`) açıkça ayrılır.
- **Sızıntı ve zaman penceresi:** Öncül pencereler (`24h/72h/7d/30d`) yalnız `cutoff_utc` öncesi saatleri içerir; `event_period` ayrı seri olarak gösterilir.
- **Deprem çapraz afet sözleşmesi:** Kahramanmaraş (`LICENSE_REVIEW_REQUIRED`) ham envanterleri kapalıdır; geçerli sallantı ürünü olmadan PGA/PGV kartı çizilmez.
- **Tam sözleşme:** [LANDSLIDE_TRIGGER_API_CONTRACT.md](LANDSLIDE_TRIGGER_API_CONTRACT.md) · [LS-5 Modelleme Planı](LANDSLIDE_LS5_MODELING_PLAN.md).

## LS-FE-01 arayüz teslimi

PR #18 temelli yedi rota, 45 GET yolunun OpenAPI denetimi ile geliştirildi. PostGIS değeri, araştırma sicili ve çevrimdışı özet arayüzde kapsam etiketi taşır. Lisansa tabi havza çapraz bağlantı yolu tarayıcıya açılmaz. Tekil arazi kaydı için piksel desteğinin beş alanı eksik. Koşullandırılmış DEM, D8 ve SCA ayrı faktör tanımı olarak sunulmuyor. Aday bölge sınırları dondurulmadığından adaylar sicil metadata’sı olarak erişilir. [Teslim](../reports/LS_FE_01_FRONTEND_REPORT.md)

### Görsel kabul ve açık inceleme kapsamı

Erdem, 16 Aralık 2026 tarihinde yerel Heyelan frontend’ini inceleyerek “Bu da tamamdır inceledim güzel.” beyanıyla görsel kabul verdi. Görsel durum **`USER_VISUAL_ACCEPTED`**. Bilimsel ve teknik durum **`REVIEW_REQUIRED_WITH_LIMITATIONS`**. [Heyelan PR #25](https://github.com/ErdemYy/AFET360/pull/25) açık ve taslak. İncelenen commit `07c6f768015fbd85e3f1678522f093a440659709`, [CI 49837185460](https://github.com/ErdemYy/AFET360/actions/runs/49837185460) **SUCCESS (19/19)**.

Yedi ekran, ana harita bağlantısı ve 45 GET API sözleşmesi korunur. Gelecekteki modüller için ortak tasarım referansları [Deprem PR #7](https://github.com/ErdemYy/AFET360/pull/7), [Flood PR #13](https://github.com/ErdemYy/AFET360/pull/13) ve [Heyelan PR #25](https://github.com/ErdemYy/AFET360/pull/25). [Ortak tasarım sistemi](../FRONTEND_DESIGN_SYSTEM.md)

Dolu canlı PostGIS tarayıcı doğrulaması açık. Raster sunumu `METADATA_ONLY`. Üç hidrolojik faktörün ayrı API tanımı ve beş piksel desteği alanı eksik. Model durumu `MODEL_NOT_TRAINED` ve `NOT_MODEL_READY`. Bilimsel model doğrulaması ve tam WCAG AA denetimi açık. Graphify kapsam doğrulaması ve güncellemesi `NOT_RUN`. Tek-graf politikası korunur.
