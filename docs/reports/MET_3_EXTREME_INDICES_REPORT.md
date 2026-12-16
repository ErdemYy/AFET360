# AFET360 — MET-3 ETCCDI Ekstrem İklim İndeksleri Raporu

**Kapsam:** 15 çekirdek ETCCDI/WMO göstergesi (`TXx`, `TNn`, `FD`, `ID`, `TR`, `TX90p`, `TN10p`, `WSDI`, `CSDI`, `Rx1day`, `Rx5day`, `R95p`, `R99p`, `CDD`, `CWD`).

## 1. Gerçek Türkiye GHCN-Daily 2024 Ekstrem İndeks Örnekleri (Baz-Dışı Değerlendirme, Sızıntı = 0)
| İstasyon | Ad | `TXx` (°C) | `TNn` (°C) | `FD` | `TR` | `TX90p` (%) | `WSDI` (gün) | `Rx1day` (mm) | `Rx5day` (mm) | `R95p` (mm) | `CDD` (gün) | `CWD` (gün) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `TUM00017237` | DENIZLI | `43,2` | `-1,4` | `1` | `93` | `32,65` | `53` | `36,3` | `53,3` | `90,1` | `42` | `4` |
| `TUM00017026` | SINOP | `34,2` | `1,4` | `0` | `95` | `37,92` | `73` | `45,0` | `124,3` | `357,5` | `27` | `7` |
| `TUM00017070` | BOLU | `36,3` | `-9,5` | `49` | `0` | `18,24` | `6` | `37,1` | `69,6` | `79,0` | `26` | `5` |
| `TUM00017084` | CORUM | `38,2` | `-7,8` | `52` | `0` | `14,49` | `6` | `37,1` | `54,4` | `89,6` | `24` | `9` |
| `TUM00017193` | NEVSEHIR | `37,0` | `-8,1` | `47` | `4` | `NULL` | `NULL` | `27,7` | `49,5` | `53,1` | `33` | `5` |

*Not: Nevşehir `1991–2020` baz gün sayısı yeterli olmadığından yüzdelik indeksler dürüst biçimde `NULL` döndürülmüştür. WSDI/CSDI sonuçları resmî MGM uyarısı değildir.*

## 2. ETCCDI Parite Sınırlamaları
- Mutlak eşikli ve yağış ekstrem indeksleri (`TXx`, `TNn`, `FD`, `ID`, `TR`, `Rx1day`, `Rx5day`, `R95p`, `R99p`, `CDD`, `CWD`) sentetik doğrulama testleriyle `ETCCDI_EXACT` olarak doğrulanmıştır.
- `TX90p`/`TN10p` baz-içi `1991–2020` için Zhang et al. (2005) bootstrap gerekir (`ETCCDI_BOOTSTRAP_PARITY`); `WSDI`/`CSDI` yıl-sınırlı araştırma varyantıdır (`AFET360_RESEARCH_VARIANT`).
