# AFET360 — Sismisite Bilimsel Yöntem Genişletmeleri (EQ-BE2)

## 1. Tinti–Mulargia (1987) Ayrık MLE Kalıcılığı

- **Uç Nokta:** `GET /api/v1/earthquakes/analytics/tinti-mulargia`
- **Yöntem Sürümü:** `eq4.gutenberg_richter.tinti_mulargia.v1` (mevcut `eq4.gutenberg_richter.aki_utsu.v1` satırlarının üzerine yazmadan `science.earthquake_gr_estimates` tablosuna eklenir)
- **Kohort Eşitliği:** Her snapshot için Aki–Utsu ile birebir aynı snapshot, `ML_FAMILY`, örneklem, $M_c$ ve $\Delta M = 0.1$ kullanılır; bootstrap (`seed = 20261203`, `100` tekrar) ile %95 GA üretilir. Yetersiz örneklemde fail-closed `INSUFFICIENT_SAMPLE` döner.

| Snapshot | Örneklem ($N$) | $M_c$ | $b_{\text{Tinti–Mulargia}}$ | %95 GA | $b_{\text{Aki–Utsu}}$ (ref) | Durum |
| --- | ---: | ---: | ---: | --- | ---: | --- |
| `eq2-aegean-v1` | `2.371` | `3.5` | **`1.8508`** | `[1.7918, 1.9238]` | `1.8236` | `CENSORED_THRESHOLD_ONLY` |
| `eq4-mugla-offshore-lowmag-v1` | `35.197` | `2.0` | **`1.1436`** | `[1.1344, 1.1523]` | `1.1380` | `CENSORED_THRESHOLD_ONLY` |
| `eq4-mugla-offshore-lowmag-v2` | `39.418` | `2.0` | **`1.0765`** | `[1.0667, 1.0861]` | `1.0717` | `CENSORED_THRESHOLD_ONLY` |

## 2. Çok Pencereli Zamansal Tamlık ($M_c(t)$)

- **Tablo & Uç Nokta:** `science.earthquake_temporal_completeness_windows` · `GET /api/v1/earthquakes/analytics/temporal-completeness`
- **Kapsam:** `30` örtüşmeyen (`is_overlapping = false`) yarı-açık UTC `[start, end)` pencere kaydı (`15` Ege `2000–2027` + `15` Muğla v2 `2010–2027`; `MAXC`, `GFT_90`, `MBS`; minimum örneklem `50`).
- **Bilimsel Uyarı:** $M_c(t)$ değişimi sismik ağ geometrisi, magnitüd ölçeği değişimi ve ISC `2023–2026` bülten gecikmesini yansıtır; doğrudan fiziksel sismisite değişimi olarak yorumlanmaz ve `EQ-H2` statüsü otomatik yükseltilmez.
