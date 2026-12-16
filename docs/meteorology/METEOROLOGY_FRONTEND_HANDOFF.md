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


## MET-7 Kış Meteorolojisi, Sis, Atmosferik Toz & Çığ Handoff Frontend Yetenekleri (2026-12-16)
- **`apps/web/` Değişikliği:** `0` dosya. Ortak tasarım referansları: Earthquake PR #7, Flood PR #13 (`77f5d853`), Landslide PR #25 (`e5b079a640feb6311c76dfbcde05b865a3ee0aa5`, CI `49843771905` SUCCESS, `USER_VISUAL_ACCEPTED`) ve `FRONTEND_DESIGN_SYSTEM.md`.
- **Gelecek Codex Meteoroloji Frontend'i için 16 Yeni Salt Okunur API Yeteneği:**
  1. Kış Meteorolojisi Genel Bakış & Hazırlık (`/winter/overview`, `/winter/definitions`)
  2. Kar Yağışı & Kar Derinliği İstasyon Atlası (`/winter/snowfall`, `/winter/snow-depth`, `/winter/snow-episodes`) — `SNOW=0/59` `NOT_AVAILABLE` dürüst gösterimi
  3. Tipi Araştırma Laboratuvarı (`/winter/blizzard`)
  4. Donan Yağmur & Yağış Fazı Dikey Profili (`/winter/freezing-rain`, `/winter/precipitation-phase`)
  5. Sis, Görüş Mesafesi & Present-Weather İnceleyici (`/atmosphere/visibility`, `/atmosphere/fog`, `/atmosphere/present-weather`)
  6. Atmosferik Mineral Toz Vaka Gezgini & CAMS Kapsamı (`/atmosphere/dust`, `/atmosphere/dust/cases`) — `AUTH_REQUIRED` / `METADATA_ONLY` rozeti
  7. Çığ Meteorolojik Hazırlık Paneli (`/winter/avalanche-readiness` — `avalanche_susceptibility_score = NULL`)
  8. Kapsam, Kaynak & Kalite Denetçisi (`/winter/coverage`, `/winter/quality`)


## MET-8 NWP & Ensemble Frontend Bilgi Mimarisi (2026-12-16)
- **`apps/web/` Değişikliği:** `0` dosya. Bağlayıcı ortak tasarım referansları: Earthquake PR #7, Flood PR #13 (`77f5d853`), Landslide PR #25 (`e5b079a640feb6311c76dfbcde05b865a3ee0aa5`, CI `49843771905`, `USER_VISUAL_ACCEPTED`) ve `FRONTEND_DESIGN_SYSTEM.md`.
- **Gelecek Codex NWP Araştırma Ekranı İçin 16 Yeni Salt Okunur API Yeteneği:**
  1. Model Kaynak Gezgini & Doğal Grid Atlası (`/forecasts/models`, `/forecasts/coverage`)
  2. Koşu & Vade Seçici, Zaman Çizelgesi (`/forecasts/runs`, `/forecasts/runs/{run_id}`, `/forecasts/deterministic`)
  3. Ensemble Spaghetti, Kuantil Yelpazesi (`P10..P90`) & Yayılım (`/forecasts/ensemble/members`, `/forecasts/ensemble/statistics`, `/forecasts/uncertainty`)
  4. Ham Eşik Aşım Paneli (`/forecasts/ensemble/exceedance` — kalibre olasılık değildir rozeti zorunlu!)
  5. Yayın Erişilebilirliği & Strict As-Of Denetçisi (`/forecasts/availability`, `/forecasts/strict-as-of`, `/forecasts/assets`)
  6. Hazırlık & Kalite Paneli (`/forecasts/overview`, `/forecasts/readiness`, `/forecasts/quality`) — MET-9 doğrulama grafikleri *gelecekteki yetenek* olarak işaretlenir.
