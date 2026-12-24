# AFET360 — DROUGHT-5 SPI–SPEI–SSMI–MODIS Çapraz Gösterge Karşılaştırma Raporu

- **Protokol:** En iyi gecikme (`0..3` ay) yalnızca `2001–2020` referans döneminde seçilmiş ve `2021–2025` değerlendirme döneminde **sabit gecikme** ile test edilmiştir (`exploratory_only = true`, `attribution_claim = false`).
- **Yeni Dış Transfer:** `0 B` (DROUGHT-2R SPI V2, DROUGHT-3R SPEI V2, DROUGHT-4R SSMI V2 yerel salt okunur yeniden kullanım).

| Bölge | Takvim Ayı | Sürücü Gösterge | Seçilen Referans Gecikme | Referans `r` (2001–2020) | Değerlendirme `r` (Sabit Gecikme, 2021–2025) |
|---|---|---|---|---|---|
| `TR_KONYA_OVASI` | `M05` | `SPI_3_V2` | `1 ay` | 0.7767 (N=20) | 0.7589 (N=5) |
| `TR_KONYA_OVASI` | `M05` | `SPI_6_V2` | `0 ay` | 0.8405 (N=20) | 0.5272 (N=5) |
| `TR_KONYA_OVASI` | `M05` | `SPEI_3_V2` | `0 ay` | 0.7807 (N=20) | -0.0262 (N=5) |
| `TR_KONYA_OVASI` | `M05` | `SPEI_6_V2` | `0 ay` | 0.8680 (N=20) | 0.4796 (N=5) |
| `TR_KONYA_OVASI` | `M05` | `SSMI_3_RZ_V2` | `0 ay` | 0.6245 (N=20) | 0.7083 (N=5) |
| `TR_KONYA_OVASI` | `M05` | `SSMI_6_RZ_V2` | `0 ay` | 0.4696 (N=20) | 0.6766 (N=5) |
| `TR_KONYA_OVASI` | `M07` | `SPI_3_V2` | `0 ay` | 0.5602 (N=20) | 0.3233 (N=5) |
| `TR_KONYA_OVASI` | `M07` | `SPI_6_V2` | `1 ay` | 0.4952 (N=20) | 0.8106 (N=5) |
| `TR_KONYA_OVASI` | `M07` | `SPEI_3_V2` | `0 ay` | 0.4801 (N=20) | 0.4847 (N=5) |
| `TR_KONYA_OVASI` | `M07` | `SPEI_6_V2` | `1 ay` | 0.3595 (N=20) | 0.7557 (N=5) |
| `TR_KONYA_OVASI` | `M07` | `SSMI_3_RZ_V2` | `3 ay` | 0.1884 (N=20) | 0.5905 (N=5) |
| `TR_KONYA_OVASI` | `M07` | `SSMI_6_RZ_V2` | `0 ay` | 0.1817 (N=20) | 0.6518 (N=5) |
