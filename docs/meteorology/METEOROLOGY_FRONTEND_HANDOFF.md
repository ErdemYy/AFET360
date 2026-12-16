# AFET360 — Meteoroloji Frontend Devir Teslim Belgesi (Codex Handoff — MET-0)

**Önemli Kural:** Antigravity bu aşamada frontend geliştirmesi yapmamıştır (`apps/web/` kaynak kodu değişikliği: **0**). Bu belge gelecekteki `MET-FE` aşamasında **Codex** tarafından kullanılacak bilgi mimarisi ve backend sözleşme özetidir.

---

## 1. Tasarım Referansları ve Bütünlük

Tüm afet modülleri aynı profesyonel AFET360 görsel tasarım dilini korumalıdır:
- `docs/FRONTEND_DESIGN_SYSTEM.md` (`.workspace` koyu/açık tema, sistem sans-serif + monospace, Lucide ikonlar, erişilebilirlik/WCAG AA, TR/EN).
- Earthquake PR #7 araştırma çalışma alanı kalıpları.
- Flood PR #13 (`77f5d85378033de4301f37698abc9d542a2d1814`, `USER_VISUAL_ACCEPTED`) çalışma alanı standartları.
- Codex tarafından bağımsız çalışma hattında geliştirilen Landslide (`LS-FE-01`) arayüzü.
- **Mevcut Weather modu (`/api/v1/weather/*`):** Phase 2B/3B Muğla pilot görünümü korunur ve sıfırdan yeniden yazılmaz; ulusal Meteorolojik Afetler çalışma alanı `/api/v1/meteorology/*` üzerine kurulur.

---

## 2. Aday Bilgi Mimarisi Rotaları ve Backend Eşleştirmesi

Aşağıdaki rotalar yalnız bilgi mimarisi adaylarıdır; gerçek ekranlar ilgili MET alt fazlarının backend yetenekleri tamamlandığında etkinleştirilir:

| Aday Rota | Birincil Amaç | MET-0 Hazır API | İleri Faz Bağımlılığı |
| --- | --- | --- | --- |
| `/meteorology` | Ulusal Meteorolojik Afetler genel bakış ve hazırlık kartları | `/api/v1/meteorology/capabilities`, `/scientific-readiness`, `/model-status` | MET-1+ |
| `/meteorology/atlas` | 81 il coğrafi kapsamı ve grid karşılaştırması | `/api/v1/meteorology/geography/overview` | MET-1 |
| `/meteorology/history` | Tarihsel şiddetli hava olayları envanteri ve bias notları | `/api/v1/meteorology/taxonomy` | MET-2 |
| `/meteorology/climatology` | 1991–2020 normalleri ve 16 ETCCDI göstergesi | `/api/v1/meteorology/climatology/definitions` | MET-3 |
| `/meteorology/temperature` | Aşırı sıcak, sıcak/soğuk hava dalgaları ve don araştırması | `/api/v1/meteorology/taxonomy`, `/variables` | MET-4 |
| `/meteorology/precipitation` | Aşırı yağış, IDF, EVT ve Flood/Landslide tetikleyici arayüzü | `/api/v1/meteorology/taxonomy`, `/variables` | MET-5 |
| `/meteorology/storms` | Fırtına ve konvektif ortam (CAPE/shear ≠ hortum uyarısı) | `/api/v1/meteorology/taxonomy`, `/scientific-readiness` | MET-6 |
| `/meteorology/winter` | Yoğun kar, tipi (kar+rüzgâr+görüş) ve don araştırması | `/api/v1/meteorology/taxonomy` | MET-7 |
| `/meteorology/atmosphere` | Toz taşınımı (CAMS) ve görüş araştırması | `/api/v1/meteorology/variables`, `/sources` | MET-7 |
| `/meteorology/forecasts` | NWP ve Ensemble durumu (`INACTIVE` / strict as-of rozeti) | `/api/v1/meteorology/forecast-status` | MET-8 |
| `/meteorology/analysis` | Doğrulama, kalibrasyon ve belirsizlik laboratuvarı | `/api/v1/meteorology/model-status`, `/scientific-readiness` | MET-9 |
| `/meteorology/sources` | Fail-closed kaynak sicili, lisans ve prob kanıtı | `/api/v1/meteorology/sources` | MET-0 (hazır) |

---

## 3. Zorunlu Arayüz Güvenlik ve Bilimsel Etiket Kuralları

1. `MODEL_NOT_TRAINED`, `NOT_AVAILABLE` (radar/yıldırım/hortum/dolu), `INACTIVE` (resmî uyarı ve operasyonel tahmin) durumları UI'da kehribar/nötr bilimsel bağlam rozetleriyle açıkça gösterilmelidir.
2. Resmî MGM MeteoUYARI uyarısı ile AFET360 deneysel araştırma çıktısı asla aynı görsel kart veya renk kodu altında karıştırılmamalıdır.
3. Metadata-only yanıtlar gerçek canlı gözlem veya tahmin haritası gibi çizilmemelidir.


## MET-1 Canlı API Güncellemesi (Codex Handoff)
- MET-0'daki 9 metadata endpoint'ine ek olarak 15 canlı PostGIS/PostgreSQL salt okunur endpoint eklendi: `/geography/{provinces,provinces/{id},provinces/{id}/geometry,coverage}`, `/grids`, `/grids/{id}/cells`, `/grids/crosswalk`, `/stations`, `/stations/statistics`, `/stations/{id}`, `/stations/{id}/coverage`, `/stations/{id}/observations`, `/observations/coverage`, `/data-quality`, `/map/layers`.
- Ayrıntılı sözleşmeler: [METEOROLOGY_GEOGRAPHIC_API_CONTRACT.md](METEOROLOGY_GEOGRAPHIC_API_CONTRACT.md) · [METEOROLOGY_STATION_API_CONTRACT.md](METEOROLOGY_STATION_API_CONTRACT.md).
- `apps/web/` kaynak değişikliği: **`0`**.


## MET-2 Tarihsel Envanter API Güncellemesi (Codex Handoff)
- Toplam **37** salt okunur `/api/v1/meteorology/*` endpoint'i hazır (`9` MET-0 + `15` MET-1 + `13` MET-2: `/events`, `/events/{statistics,geojson,coverage,quality}`, `/events/{id}`, `/events/{id}/{sources,geometry,impacts,verification}`, `/inventory`, `/inventory/statistics`, `/aggregate-statistics`).
- Ayrıntılı sözleşme: [METEOROLOGY_HISTORICAL_API_CONTRACT.md](METEOROLOGY_HISTORICAL_API_CONTRACT.md) · `apps/web/` kaynak değişikliği: **`0`**.


## MET-3 Frontend Handoff Eki (Codex İçin — `apps/web/` = 0 Değişiklik)
- **Toplam Salt Okunur Meteorology API:** `50` endpoint (`9` MET-0 + `15` MET-1 + `13` MET-2 + `13` MET-3).
- **Yeni Aday Ekranlar:** Climate Normal Explorer (`/climatology/overview`, `/climatology/baselines`), Province Climate Summaries (`/extremes/provinces`), Extreme Index Laboratory (`/extremes/indices`, `/extremes/annual`, `/extremes/seasonal`), Station Climatology (`/climatology/stations`), Evaluation Anomaly Atlas (`/extremes/evaluation`), Coverage & Uncertainty (`/climatology/coverage`, `/climatology/quality`).
- **Sabit UI Uyarıları:** `baseline_frozen=false`, `provisional=true` (10 km grid), `MODEL_NOT_TRAINED`, `ERA5_REANALYSIS_CLIMATOLOGY != STATION_OBSERVED_CLIMATOLOGY`.
