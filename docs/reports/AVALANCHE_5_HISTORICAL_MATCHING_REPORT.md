# AFET360 — AVALANCHE-5 Tarihsel Çığ Olayları Eşleştirme Raporu

**Tarih:** 27 Aralık 2026 · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. AV-2R 11 Kanonik Olay ile Katı Pre-Event Eşleştirme

- AV-2R envanterindeki tüm **`11 / 11` kanonik çığ olayı** (`1850s`–`2009`, `4` il) `match_historical_events_strict()` ile denetlenmiştir.
- **Pre-event zorunluluğu:** `pre_event_only_enforced = true`, `post_event_leakage_used = false`.
- **Sonuçlar:**
  - `total_canonical_events = 11`
  - `insufficient_event_support_count = 11` (`11 / 11` → **`INSUFFICIENT_EVENT_SUPPORT`**)
  - `verified_positive_release_matches = 0`
  - **`negative_label_count = 0`**

## 2. Neden `INSUFFICIENT_EVENT_SUPPORT`?

1. AV-2R envanterinde doğrulanmış `RELEASE_POLYGON` geometrisi `0`'dır (yalnızca yerleşim merkezi koordinatları veya il düzeyi kayıtlar mevcuttur); yerleşim merkezi koordinatından başlangıç bölgesi meteorolojik koşulu iddia edilemez.
2. Kanonik olayların tümü `1850s`–`2009` dönemine ait olup edinilen 2020/2022/2024 saatlik ERA5-Land pencereleriyle örtüşmemektedir.
3. Doğrulanmış bağımsız negatif etiketler bulunmadığından `negative_label_count = 0` korunmuştur.
