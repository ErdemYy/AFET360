# AFET360 — ESHM20 Ürün Lisans ve Atıf Sicili (EQ-BE3)

- **Tarih:** 4 Aralık 2026 · **Faz:** EQ-BE3
- **İlke:** Metadata kaydının lisansı her sayısal ürün için otomatik varsayılmaz; her ürün kaynağından bağımsız doğrulanır.

| Ürün / Kaynak | Resmî URL / DOI | Doğrulanan Lisans | Atıf Zorunluluğu | Erişim Durumu |
| --- | --- | --- | --- | --- |
| ESHM20 Main Input Datasets (Metadata & Shapefiles) | `10.12686/eshm20-main-datasets` · `https://gitlab.seismo.ethz.ch/efehr/eshm20` | **`CC-BY-4.0`** (DataCite `rightsList` + GitLab `LICENSE` & `ESHM20_CITATION.cff`) | Danciu et al. (2021), EFEHR Technical Report 001 | `METADATA_VERIFIED_STRICT_TLS` |
| ESHM20 Output Datasets (DOI Kaydı) | `10.12686/eshm20-output` | **`CC-BY-4.0`** (DataCite `rightsList`) | Danciu et al. (2021), EFEHR ESHM20 | `METADATA_VERIFIED_STRICT_TLS` |
| EFEHR Seismic Hazard Services REST API (`model_id=81`, Curves & Maps) | `https://efehr-services.ethz.ch/hazard/api/v1` (OpenAPI `info`, DOI `10.12686/a15`) | **`CC-BY-4.0`** (`https://creativecommons.org/licenses/by/4.0/`) | Danciu, L., Nandan, S., Reyes, C. et al. (2021), `https://doi.org/10.12686/a15` (CC BY 4.0) | **`VERIFIED_PRODUCT_READY`** (Eğriler tam; haritalar `4/6` tam, `SA[1.00s]` harita sunucu 5xx engelli) |
| Legacy Web Portal (`hazard.efehr.org`) | `https://hazard.efehr.org/` | `CC-BY-4.0` | EFEHR | `BLOCKED_TLS_CHAIN` (Python OpenSSL) |

## Zorunlu Atıf Metni

> Danciu, L., Nandan, S., Reyes, C., Basili, R., Weatherill, G., Beauval, C., Rovida, A., Vilanova, S., Sesetyan, K., Bard, P.-Y., Cotton, F., Wiemer, S., & Giardini, D. (2021). *The 2020 update of the European Seismic Hazard Model: Model Overview.* EFEHR Technical Report 001, v1.0.0. https://doi.org/10.12686/a15 (CC BY 4.0)
