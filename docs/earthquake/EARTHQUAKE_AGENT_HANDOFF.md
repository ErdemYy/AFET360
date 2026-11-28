# AFET360 Deprem Modülü — Ajanlar Arası Devir Teslim (EQ-6 Kapanış & EQ-7 → Codex EQ-8)

**Tarih:** 28 Kasım 2026 · **Aktif Geliştirme Ajanı:** Google Antigravity (Backend) → Codex (EQ-8 Frontend)
**İzole Branch:** `antigravity/earthquake-eq0-foundation` · **Draft PR:** https://github.com/ErdemYy/AFET360/pull/7

> **Merge Conflict Koruması:** Ana çalışma dizinindeki orman yangını Phase 4A (`antigravity/phase-4a-wildfire-historical-data`, PR #6) ile çakışma yaratmamak için ortak `docs/PROJECT_STATUS.md`, `docs/ROADMAP.md` ve `docs/AGENT_HANDOFF.md` dosyalarına dokunulmamıştır.

## 1. Güncel Durum Özeti

| Modül / Faz | Durum | Kanıt / Not |
| --- | --- | --- |
| Wildfire Phase 4A | `IN_PROGRESS / REVIEW_REQUIRED` | Ana worktree ve PR #6 izole ve dokunulmadı. |
| Wildfire Phase 4B | `NOT_STARTED` | Kullanıcı onayı bekler. |
| **Earthquake EQ-0 – EQ-5** | **`ACCEPTED / CLOSED`** | Tüm kapanış raporları ve CI kapıları tamamlandı (`EQ-5`: `50b32e73`, CI `46140559932`). |
| **Earthquake EQ-6** | **`ACCEPTED / CLOSED`** | `EQ_6_REVIEW_RESOLUTION.md`, commit `d2fdadc2`, CI `46153795686` (`19/19 PASS`, `253/253` Pytest), ETAS koşullu tek-adım + yarı-açık sınır, GMM `ILLUSTRATIVE_REFERENCE_ROCK_SCENARIO`, HDBSCAN `EXACT_PRIM_MST`. |
| **Earthquake EQ-7 / EQ-7R** | **`REVIEW_REQUIRED`** | `EQ-7` CI `46157906232` (`19/19 PASS`, `259/259` Pytest); `EQ-7R` tam 3-snapshot + `40.710` izinli EMSC+USGS sağlayıcı revizyonu + `11.026/11.026` Ege proximity + 5 EQ-6 dizi/kohort (`REJECTED_SUPERCRITICAL` & `INSUFFICIENT_SAMPLE` dahil) + 3 GMM + `63/63` canlı API (`61` `200` + `2` beklenen boş Faz 2D `404`) + içerik düzeyinde idempotency & `pg_restore` (`28/28` tablo, `10/10` SHA-256) + `scripts/earthquake_runtime.py` + Codex Handoff Freeze (`0` frontend değişikliği). |
| **Earthquake EQ-8** | **`NOT_STARTED — DEFERRED_UNTIL_USER_CODEX_APPROVAL`** | Kullanıcı açıkça Codex'e geçiş onayı verdiğinde başlatılacaktır (`docs/earthquake/EARTHQUAKE_CODEX_FRONTEND_HANDOFF.md`). |
| **Earthquake EQ-9** | **`NOT_STARTED`** | Başlatılmadı. |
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
