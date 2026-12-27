# AFET360 — Codex Frontend Entegrasyon Fizibilitesi (EQ-BE1..EQ-BE4 Sonrası)

- **Durum:** **`READY_FOR_USER_APPROVED_CODEX_HANDOFF`** (Codex frontend integration `NOT_STARTED`)
- **Ön Koşullar:** Tüm P0 ve P1 backend kalemleri + P2 Atlas density, yerel PostGIS MVT, MapLibre hazard tile, STAI tanı, Omori–Utsu ortak NHPP bootstrap belirsizlik ve duyarlılık ızgarası canlı kalıcı runtime ve 19/19 CI üzerinde doğrulanmıştır.
- **Kalan Bilimsel/Harici Sınırlar (UI'da Dürüstçe Gösterilecek):**
  - `SA[1.00s]` ızgara haritaları `BLOCKED_UPSTREAM` (eğrileri `READY`).
  - Parametrik STAI düzeltmesi ve Reasenberg ayrıştırması `FEASIBILITY_ONLY`.
  - Denizli kohortu `INSUFFICIENT_SAMPLE`; Sisam/Midilli ETAS `REJECTED_SUPERCRITICAL`.
  - ISC katkılı tüm katalog/MVT/density çıktıları `LOCAL_RESEARCH_ONLY; PUBLIC_SERVING_FAIL_CLOSED_REQUIRED`.
- **Önerilen Codex Entegrasyon Sırası:** (1) BFF allowlist (`+19` yeni salt-okunur GET yolu), (2) Ground Motion sayısal ESHM20 eğri + MapLibre COG tile katmanı, (3) Atlas tam katalog filtre/histogram/density/MVT, (4) Aftershocks gözlenen seri + Omori ortak belirsizlik bandı + STAI/duyarlılık, (5) Seismicity Tinti–Mulargia + zamansal $M_c(t)$, (6) Clustering Approximate HDBSCAN + üye GeoJSON + ikinci fay null, (7) Source Center FK/manifest lineage.
