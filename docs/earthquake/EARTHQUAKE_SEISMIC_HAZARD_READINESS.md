# AFET360 Deprem Modülü — Sismik Tehlike (PSHA / ESHM20) Hazırlık ve Lisans Raporu (EQ-6)

**Algoritma / Sürüm:** `eq6.hazard.eshm20_metadata.v1` · **PSHA Durumu:** `METADATA_AND_FEASIBILITY_ONLY`

---

## 1. EFEHR ve ESHM20 Katı-TLS Erişim Araştırması

Katı Python TLS doğrulaması (`ssl.CERT_REQUIRED`, `check_hostname = True`) asla kapatılmadan yürütülen canlı prob sonuçları:

| Hedef | Katı-TLS Durumu | Sonuç ve Bilimsel Karar |
| --- | --- | --- |
| `https://hazard.efehr.org/...` | `SSL: CERTIFICATE_VERIFY_FAILED` (`unable to get local issuer certificate`) | **`BLOCKED_TLS_CHAIN`** korundu; TLS doğrulaması kapatılmadı. |
| `https://api.datacite.org/dois/10.12686/eshm20-main-datasets` | **HTTP 200 (Katı TLS PASS, `20,3 KiB`)** | Resmî ESHM20 DOI metadata doğrulandı: *Main Datasets of the 2020 Update of the European Seismic Hazard Model (ESHM20)*, EFEHR (2021), lisans **`CC-BY-4.0`**, kaynak `gitlab.seismo.ethz.ch/efehr/eshm20`. |
| `https://doi.org/10.12686/ESHM20-MAIN-DATASETS` | **HTTP 200 (Katı TLS PASS)** | Resmî ETH Zurich SED GitLab `input_shapefiles` dizinine yönleniyor. |
| AFAD / KOERI / MTA | — | `AFAD: BLOCKED_RIGHTS_UNKNOWN`, `KOERI: BLOCKED_NO_HTTPS`, `MTA: BLOCKED_REDISTRIBUTION_RESTRICTED` korundu. |

---

## 2. PSHA Kavram Ayrımı ve Bilimsel Sınırlar

- **Deprem Oluşum Olasılığı** (zamansal/mekânsal olay hızı, ör. Poisson/ETAS) ≠ **Yer Hareketi Aşılma Olasılığı** ($P(\text{PGA} > y \text{ in } T\text{ yıl})$, ör. 475 yıl / 50 yılda %10, 2475 yıl / 50 yılda %2) ≠ **Maruziyet (Exposure)** ≠ **Kırılganlık (Vulnerability)** ≠ **Sismik Risk**.
- Katalog ve fay yakınlığı verilerinden gerekçesiz ulusal PSHA haritası **üretilmemiştir**; tam PSHA için kaynak tekrarlanma modelleri, 3B fay geometrisi, magnitüd dağılımı, GMM ve mantık ağacı (logic tree) doğrulaması gerekir.
