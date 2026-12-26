# AFET360 — DROUGHT-6R Kuraklık Yayılımı ve Sabit Gecikme QA Raporu

- **Ortak Destek:** `8.258` ortak geçerli kara hücresi, doğrulanmış `cell_ids` ve `grid_fingerprint`, konservatif Türkiye kesişim alanı ağırlıkları (`exploratory_only = true`, nedensellik iddiası yok).

| Sürücü | Hedef | Referans Seçili Gecikme | Referans `r` (1991–2020) | Değerlendirme `r` (Sabit Gecikme, 2021–2025) |
|---|---|---|---|---|
| `SPI_6_V2` | `SRI_6_EMP_V2` | `2 ay` | `0.7143` | `0.6136` |
| `SPI_12_V2` | `SRI_12_EMP_V2` | `3 ay` | `0.8221` | `0.7349` |
| `SPEI_6_V2` | `SRI_6_EMP_V2` | `3 ay` | `0.6418` | `0.6751` |
| `SPEI_12_V2` | `SRI_12_EMP_V2` | `0 ay` | `-9.0` | `None` |
| `SSMI_6_RZ_V2` | `SRI_6_EMP_V2` | `0 ay` | `-9.0` | `None` |
| `SSMI_12_RZ_V2` | `SRI_12_EMP_V2` | `0 ay` | `-9.0` | `None` |
