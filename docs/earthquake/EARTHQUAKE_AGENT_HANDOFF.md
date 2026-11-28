# AFET360 Deprem Modülü — Ajanlar Arası Devir Teslim (EQ-4 Kapanış & EQ-5)

**Tarih:** 28 Kasım 2026 · **Aktif Geliştirme Ajanı:** Google Antigravity
**İzole Branch:** `antigravity/earthquake-eq0-foundation` · **Draft PR:** https://github.com/ErdemYy/AFET360/pull/7

> **Merge Conflict Koruması:** Ana çalışma dizinindeki orman yangını Phase 4A (`antigravity/phase-4a-wildfire-historical-data`, PR #6) ile çakışma yaratmamak için ortak `docs/PROJECT_STATUS.md`, `docs/ROADMAP.md` ve `docs/AGENT_HANDOFF.md` dosyalarına dokunulmamıştır.

## 1. Güncel Durum Özeti

| Modül / Faz | Durum | Kanıt / Not |
| --- | --- | --- |
| Wildfire Phase 4A | `IN_PROGRESS / REVIEW_REQUIRED` | Ana worktree ve PR #6 izole ve dokunulmadı. |
| Wildfire Phase 4B | `NOT_STARTED` | Kullanıcı onayı bekler. |
| **Earthquake EQ-0 – EQ-3** | **`ACCEPTED / CLOSED`** | Tüm kapılar ve kapanış raporları tamamlandı. |
| **Earthquake EQ-4** | **`ACCEPTED / CLOSED`** | `EQ_4_REVIEW_RESOLUTION.md`, commit `ff92d52`, `eq4-mugla-offshore-lowmag-v2` (`48.934` canonical), 3.600 GR Monte Carlo, `EQ-H2 = PARTIALLY_SUPPORTED`. |
| **Earthquake EQ-5** | **`REVIEW_REQUIRED`** | `clustering.py` (DBSCAN/HDBSCAN/ST-DBSCAN/KDE/Moran's I/Zaliapin NN/EQ-H3), `eq5_earthquake_clustering` migration (`47` science tablo), 11 yeni salt-okunur `/clustering/*` API ucu (`48` toplam), `EQ-H3 = PARTIALLY_SUPPORTED`, `0` frontend değişikliği. |
| **Earthquake EQ-6** | **`NOT_STARTED`** | Kullanıcı açık onayı beklenir (ETAS / PSHA hazırlığı). |
| Otomatik dış veri toplama | `DISABLED` | Tüm sağlayıcılarda kapalı. |

## 2. Onaylı Araştırma Kapsamı (Kullanıcı Kararı — 27 Kasım 2026)

- **Birincil AOI:** `eq-aoi-aegean-v1` (`25.0–31.5°E, 35.0–40.5°N`, `EPSG:4326` + `WGS84_GEODESIC`).
- **İç İçe Odak Alt-Bölgesi:** `eq-aoi-mugla-offshore-v1` (`26.5–30.2°E, 35.8–38.0°N`, `parent=eq-aoi-aegean-v1`).
- **Tarihsel Dönemler:** Birincil `2000–günümüz`, alt pencere `2010–günümüz`, $M \ge 5.0$ `1970–günümüz` (`cutoff_at` ile sürümlü), `1900+` ISC-GEM sonraki fizibiliteye bağlı.
- **Sağlayıcılar:** USGS (`net=us`), EMSC (`CC BY 4.0`), ISC Bulletin (QuakeML XML), GEM GAF-DB (`EQ-3`). AFAD (`BLOCKED_RIGHTS_UNKNOWN`), KOERI (`BLOCKED_NO_HTTPS`), MTA (`BLOCKED_REDISTRIBUTION_RESTRICTED`), EFEHR (`BLOCKED_TLS_CHAIN`) kapıları korunur.
- **Hipotezler:** Birincil `EQ-H1, EQ-H2, EQ-H3, EQ-H5`; koşullu `EQ-H4`.

## 3. EQ-2 Başlangıç Koşulları

1. EQ-1 Review CI `19/19 PASS` ve kullanıcı `ACCEPTED` onayı.
2. Büyük tarihsel katalog edinimi (2000–`cutoff_at` ve 1970+ $M \ge 5.0$) için disk/ağ bütçesi onayı.
3. Çok kaynaklı uzlaştırma protokolü (`MATCHED` / `AMBIGUOUS_REVIEW_REQUIRED` / `UNMATCHED`) ve `main` birleştirmesinde Alembic migration head koordinasyonu.
