# AFET360 — DROUGHT-8 Kuraklık–Verim İlişkisi (Keşifsel) Raporu

- **Korelasyon Nedensellik Değildir (`correlation_is_not_causation=true`):** Sulama, gübreleme, tohum teknolojisi, fiyatlar ve hastalıklar karıştırıcı etkenlerdir.
- **Sulama Sınıfı:** `MIXED` (ulusal seri sulamalı ve yağmura bağlı tarımı birlikte içerir; `rainfed_sensitivity_label_allowed=false`).

| Gösterge (Sabit Pencere) | Ref N (1991–2020) | Ref Pearson `r` | Ref Spearman `rho` | Block Bootstrap %95 GA | Tüm Dönem `r` |
|---|---|---|---|---|---|
| `SPI3_JUN` | `30` | `0.4929` | `0.4518` | `[0.093, 0.7388]` | `0.5637` |
| `SPEI3_JUN` | `30` | `0.5057` | `0.422` | `[0.0835, 0.7675]` | `0.5559` |
| `SSMI3_JUN` | `30` | `0.5675` | `0.56` | `[0.3381, 0.7698]` | `0.6073` |
| `SRI6_JUN` | `30` | `0.399` | `0.3268` | `[0.0156, 0.6782]` | `0.4354` |
| `SPEI12_DEC` | `30` | `0.1678` | `0.1956` | `[-0.2777, 0.4776]` | `0.2405` |
