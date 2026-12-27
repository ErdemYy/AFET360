# AFET360 — AVALANCHE-8 Meteorolojik Tetikleyici Doğrulama Raporu

**Tarih:** 27 Aralık 2026 · **Durum:** **`NOT_VALIDATED_INSUFFICIENT_OBSERVED_TRIGGER_LABELS`**

## 1. AV-5R Gözlem ve Destek Muhasebesi

| Gösterge | Gerçek Değer | Not |
| --- | ---: | --- |
| Değerlendirilen pilot-epizot | `18` | 6 pilot × 3 retrospektif kış epizodu |
| Saatlik ERA5-Land gözlem sayısı | `4.320` | `RETROSPECTIVE_RESEARCH_ONLY` (`strict_as_of_eligible = false`) |
| Geometrik bağlı ERA5-Land hücresi | `26` | 643 PRA'nın tamamı için mekânsal crosswalk |
| Gerçekten saatlik serisi edinilmiş hücre | `6` | Pilot merkezleri |
| Gerçek saatlik desteğe sahip PRA | `379 / 643` | Kalan `264` PRA'da doğrudan saatlik seri yoktur |
| Yüksek irtifa MGM istasyonu / `HN24–72` / kar profili | `0` / `0` / `0` | `BLOCKED_PERMISSION_REQUIRED` |

## 2. Nedensellik Sınırı

Kar yağışı, rüzgârla kar taşınımı, yağmur-kar (RoS), ani ısınma ve kar erimesi göstergeleri gerçek doğrulanmış doğal çığ tetikleyici zaman damgaları bulunmadığından nedensel sonuç olarak sunulmaz (`causal_natural_trigger_claim = false`).
