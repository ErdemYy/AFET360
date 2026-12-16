# AFET360 — MET-7 Kış Meteorolojisi, Sis, Görüş ve Atmosferik Toz API Sözleşmesi

**Tarih:** 2026-12-16 | **Önek:** `/api/v1/meteorology/` | **Rol:** Salt okunur (`GET`), `afet360_app` `SELECT`-only

Mevcut **91** MET-0..MET-6 endpoint'i değiştirilmeden korunur; **16** yeni salt okunur endpoint eklenmiştir (toplam **107** meteoroloji endpoint'i).

| # | Endpoint | Amaç | Boş DB / Hata Davranışı |
|---:|---|---|---|
| 1 | `GET /winter/overview` | Canlı özet, CAMS ADS durumu, 6 tehlike hazırlığı | `503` (DB yok) / `200 CONNECTED_EMPTY` |
| 2 | `GET /winter/definitions` | 26 kavram, kar/görüş araştırma eşikleri, toz sicilleri | `200` (DB bağımsız) |
| 3 | `GET /winter/snowfall` | Lisans filtreli `SNOW` istasyon özetleri (`limit/offset`) | `503` / `200 CONNECTED_EMPTY` |
| 4 | `GET /winter/snow-depth` | Lisans filtreli `SNWD` istasyon özetleri | `503` / `200 CONNECTED_EMPTY` |
| 5 | `GET /winter/snow-episodes` | Yıl-geçişli kar araştırma epizotları | `503` / `200 CONNECTED_EMPTY` |
| 6 | `GET /winter/blizzard` | Tipi ve kar savrulması kanıt adayları | `503` / `200 CONNECTED_EMPTY` |
| 7 | `GET /winter/freezing-rain` | Donan yağmur istasyon adayları | `503` / `200 CONNECTED_EMPTY` |
| 8 | `GET /winter/precipitation-phase` | Dikey profil yağış fazı / sıcak burun kayıtları | `503` / `200 CONNECTED_EMPTY` |
| 9 | `GET /atmosphere/visibility` | Görüş mesafesi QA & eşik koşuları | `503` / `200 CONNECTED_EMPTY` |
| 10 | `GET /atmosphere/fog` | Gözlenen sis / donan sis adayları | `503` / `200 CONNECTED_EMPTY` |
| 11 | `GET /atmosphere/present-weather` | Kod-sistemi ayrık (`WMO_4677`/`WMO_4680`) kayıtlar | `503` / `200 CONNECTED_EMPTY` |
| 12 | `GET /atmosphere/dust` | CAMS ADS durumu, kaynak & değişken sicili | `503` / `200 METADATA_ONLY` |
| 13 | `GET /atmosphere/dust/cases` | Lisans filtreli toz vaka çalışmaları | `503` / `200 CONNECTED_EMPTY` |
| 14 | `GET /winter/avalanche-readiness` | Çığ meteorolojik handoff hazırlığı (`susceptibility=NULL`) | `503` / `200 CONNECTED_EMPTY` |
| 15 | `GET /winter/coverage` | Kar ve görüş gözlem kapsamı | `503` / `200 CONNECTED_EMPTY` |
| 16 | `GET /winter/quality` | MET-7 veri kalitesi kayıtları | `503` / `200 CONNECTED_EMPTY` |

**Zorunlu Garantiler:** `statement_timeout` koruması, `is_synthetic = FALSE` varsayılanı, lisans/yeniden dağıtım filtresi, çevrimdışı pilot sayıları asla canlı DB sayısı olarak sunulmaz, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `negative_label_count = 0`, `official_warning = false`.
