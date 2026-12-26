# AFET360 — DROUGHT-6 Hidrolojik Kuraklık Yayılımı ve Sabit Gecikme Raporu

- **Protokol:** 0–12 ay aday gecikme yalnız `1991–2020` referansında seçildi ve `2021–2025` döneminde sabit tutuldu (`exploratory_only = true`, ortak ECMWF zorlaması ve otokorelasyon nedeniyle nedensellik iddiası yoktur).

| Sürücü | Hedef | Referans Seçili Gecikme | Referans `r` (1991–2020) | Değerlendirme `r` (Sabit Gecikme, 2021–2025) |
|---|---|---|---|---|
| `SPI_3_V2` | `SRI_3` | `1 ay` | `0.6251` | `0.6056` |
| `SPI_6_V2` | `SRI_6` | `2 ay` | `0.7159` | `0.6226` |
| `SPI_12_V2` | `SRI_12` | `3 ay` | `0.822` | `0.7325` |
| `SPEI_6_V2` | `SRI_6` | `2 ay` | `0.7243` | `0.6017` |
| `SPEI_12_V2` | `SRI_12` | `3 ay` | `0.8111` | `0.689` |
| `SSMI_6_RZ_V2` | `SRI_6` | `0 ay` | `0.782` | `0.7732` |
| `SSMI_12_RZ_V2` | `SRI_12` | `2 ay` | `0.7948` | `0.7976` |
