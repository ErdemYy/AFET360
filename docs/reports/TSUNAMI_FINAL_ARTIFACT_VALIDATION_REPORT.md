# AFET360 — Tsunami Nihai Artifact Doğrulama Raporu (`TSUNAMI_FINAL_ARTIFACT_VALIDATION_REPORT.md`)

**Denetim Tarihi:** 28 Aralık 2026 · **Sonuç:** **`30 / 30` Artifact SHA-256 Eşleşti (`0` Eksik, `0` Bozuk)**

## 1. Aktif Master Manifest Revizyonları (Disk Üzerinde SHA-256 Doğrulamalı)

| Faz | Aktif Revizyon | Master Manifest SHA-256 | Superseded Revizyon |
| --- | --- | --- | --- |
| TSUNAMI-1R | `ts1r.master_manifest.v2` | `444ff1d04bf6e63a56fe192bb46651cbc10c4e09d2205079fd791103768c1ffc` | `ts1.master_manifest.v1` (bbox kapsama & 0 MiB RSS nedeniyle superseded) |
| TSUNAMI-2 | `ts2.master_manifest.v1` | `0ea2b078ed6c01e928df770e70bc5b1c5b8de2006c03daeda17f04b757740d59` | — |
| TSUNAMI-3 | `ts3.master_manifest.v1` | `c1e725cb8e359c5656f6c0ac60b8450c6b3f0b28d4ff6fd71cd1492b31f40539` | — |
| TSUNAMI-4 | `ts4.master_manifest.v1` | `55a758325b94c5e77a47ecd9437dffaca4c5b576a14b11b7fe73b8c34341e90d` | — |
| TSUNAMI-5 | `ts5.master_manifest.v1` | `49ae95d73572567fb761d83554e57b716c9f85967418930cefbad9a22d1b5888` | — |
| TSUNAMI-6 | `ts6.master_manifest.v1` | `76a1d971060b1370a3cbfa24bb7c170ba41592cf247b1088707f81b4218c27b0` | — |
| TSUNAMI-8 | `ts8.master_manifest.v1` | `c0f03fdc4c945cb04bfe4ca406495879760261cce11673633671bf2cd8017de2` | — |

## 2. Güvenlik ve Bütünlük Denetimi

- **Eksik dosya:** `0` · **Bozuk dosya:** `0` · **Git'e alınan ham raster/arşiv:** `0` · **Sentetik fixture gerçek veriye karışımı:** `0` (`is_synthetic=false`).
- **Datum uyuşmazlığı:** GEBCO (MSL), EMODnet (LAT), Copernicus GLO-30 (EGM2008) ayrı katmanlarda tutuldu; birleştirme yapılmadı.
- **Lisans belirsizliği:** Yayıncı telifli akademik yayınlar yalnız `METADATA_REFERENCE_ONLY`; kurumsal kısıtlı ağlar (TUDES/KOERI/AFAD/SHODB/HGM) fail-closed.
