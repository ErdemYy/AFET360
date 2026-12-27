# AFET360 — AVALANCHE-5 Rain-on-Snow (Yağmur-Kar) Araştırma Raporu

**Tarih:** 27 Aralık 2026 · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Fail-Closed Rain-on-Snow Sözleşmesi (`compute_rain_on_snow_context`)

- Zorunlu girdiler: geçerli deaccumulate `tp` (`mm`), geçerli deaccumulate `sf` (`mm WE`), aralık öncesi `SWE` (`mm`), `t2m` (`°C`), kaynak revizyonu ve zaman/birim paritesi.
- Eksik girdi → `INSUFFICIENT_INPUTS`.
- `SWE = 0` veya `< 5 mm` → `NO_SNOW_PACK_PRESENT` (`ros_research_flag = false`).
- Negatif sıvı yağış proxy'si (`tp - sf < -0,05 mm`) → fail-closed `PHYSICAL_INCONSISTENCY_NEGATIVE_RAIN_PROXY` (`rain_proxy_mm = NULL`; kontrolsüz sıfıra kırpılmaz).
- `ros_indicator_is_not_avalanche_trigger_proof = true`.

## 2. Gerçek 18 Pilot-Epizot Sonuçları

- Fiziksel tutarsızlık (`physical_inconsistency_count`): Tüm `18 / 18` pilot-epizotta **`0`**.
- Tespit edilen araştırma Rain-on-Snow epizodu: **`toroslar_aladaglar` / `ep_2020_02_winter_storm` (`3` saatlik RoS araştırma penceresi, `SWE > 200 mm`)**.
- Diğer `17 / 18` pilot-epizotta `ros_episode_hours = 0` (`NO_RAIN_ON_SNOW_EPISODE`).
