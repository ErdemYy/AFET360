# AFET360 — AVALANCHE-2 Veri Kalitesi Raporu (`AVALANCHE_2_DATA_QUALITY_REPORT`)

**Tarih:** 26 Aralık 2026 · **Faz:** `AVALANCHE-2` · **Özet SHA-256:** `ddcecedd9a52dc49cefb4a69d88a34328a867c3107d86b2feff26c4370b7963f`

---

## 1. Kalite Boyutları ve Doğrulama Sonuçları

| Kalite Boyutu | Durum | Kanıt / Açıklama |
| --- | --- | --- |
| Kaynak lisans ve SHA-256 bütünlüğü | `PASS` | `1` tam metin `CC-BY-3.0` PDF + `7` Crossref JSON SHA-256 doğrulamalı; `3` engellenen kaynak fail-closed |
| 3 seviyeli ayrım (`SOURCE -> RECON -> CANONICAL`) | `PASS` | `13` source record, `4` reconciliation candidate (`0` belirsiz auto-merge), `11` canonical event |
| Zamansal bütünlük | `PASS` | `EXACT_MINUTE` (`1`), `EXACT_HOUR` (`1`), `EXACT_DAY` (`4`), `YEAR_ONLY` (`4`), `UNKNOWN` (`1`); uydurma saat yok |
| Mekânsal belirsizlik bütünlüğü | `PASS` | `SETTLEMENT_CENTROID` (`7`), `ADMIN_PROVINCE_ONLY` (`4`); uydurma koordinat `0` |
| Release vs Impact arazi ayrımı | `PASS` | `7/7` DEM eşleşmesinde `release_slope_deg = NULL` (yerleşim merkezi başlangıç zonu yapılmadı) |
| Etki tekil / toplu ayrımı | `PASS` | `6` tekil, `1` iki-olay toplu, `5` `NULL` (sıfır değil), `1` ayrı GDDA 1951–2006 ulusal toplam |
| Sentetik veri dışlama | `PASS` | `is_synthetic = false` tüm envanterde; API varsayılan `include_synthetic = false` |
| Ulusal kapsama yeterliliği | `LIMITED` | AFAD TABB `BLOCKED_PERMISSION_REQUIRED`; yalnızca 4 ilde tam metin CC-BY olay kaydı mevcut |
