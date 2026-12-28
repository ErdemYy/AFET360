# AFET360 — Tsunami Harita Katmanı Sözleşmesi (`TSUNAMI_FRONTEND_MAP_LAYER_CONTRACT.md`)

- **Harita API Koruma Limitleri:** `bbox` WGS84 doğrulaması, `simplify` (`0..0,1°`), `limit <= 200`, `5000 ms` statement timeout, `<= 2 MiB` geometri yanıt tavanı.
- **İzinli Katmanlar:**
  1. `coastal_segments` (`/coastal-segments?include_geometry=true`) — 8 sınıflı sınır renklendirmesi (`TRUE_MARINE_COASTLINE`, `STRAIT_COASTLINE`, `ISLAND_COASTLINE`, `AMBIGUOUS_COASTAL_SEGMENT`).
  2. `marine_systems` (`/marine-systems?include_geometry=true`) — `PROVISIONAL_RESEARCH_BOUNDARY` kesikli zarf etiketi + dar boğaz zarf uyarısı.
  3. `sea_level_stations` (`/sea-level/stations`) — IOC yüksek frekanslı vs PSMSL aylık/yıllık ayrı simge.
  4. `historical_events` & `seismic_sources` — hiposantr vs centroid ayrı işaretçi.
- **Yasaklı Katmanlar:** Resmî tsunami tehlike bölgesi, tahliye rotası/güvenli bölge, doğrulanmamış birleşik topo-batimetri veya fiziksel kıyı taşkını poligonu **çizilemez**.
