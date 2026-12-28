# AFET360 — TSUNAMI-1 Dikey Datum Uzlaştırma Raporu (`TSUNAMI_1_VERTICAL_DATUM_REPORT.md`)

**Genel Statü:** **`NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL`**  
**Doğrulanmış Dönüşüm Artifact Sayısı:** **`0`** · **Varsayımsal Sabit Yükseklik Farkı Uygulandı mı?** **`false`** · **Ham Katmanlar Ayrı Tutuldu mu?** **`true`**

## 1. İncelenen Altı Dikey Referans Sistemi

| Dikey Datum | İlgili Veri Seti | Uzlaştırma Durumu | Bilimsel Engel / Dönüşüm Gereksinimi |
| --- | --- | --- | --- |
| `MEAN_SEA_LEVEL_MSL` | GEBCO_2020 (15s) | `VERTICAL_DATUM_RECONCILIATION_REQUIRED` | EGM2008 jeoidinden Mean Dynamic Topography (MDT, Doğu Akdeniz/Karadeniz'de ~0,1–0,6 m) kadar ayrılır. |
| `CHART_DATUM_LAT` | EMODnet DTM 2024 (~3,75s) | `VERTICAL_DATUM_RECONCILIATION_REQUIRED` | En Düşük Astronomik Gelgit (`SDN:P01::HGHTALAT`); mekânsal değişken gelgit harmonik modeli gerektirir. |
| `EGM2008_ORTHOMETRIC` | Copernicus DEM GLO-30 (30 m DSM) | `VERTICAL_DATUM_RECONCILIATION_REQUIRED` | Jeoit ortometrik DSM; bina/bitki örtüsü etkisini taşır, çıplak arazi DTM değildir. |
| `WGS84_ELLIPSOIDAL` | GNSS / geometrik referans | `VERTICAL_DATUM_RECONCILIATION_REQUIRED` | Türkiye boyunca EGM2008'den ~20–40 m jeoit ondülasyonu (N) kadar farklıdır. |
| `TURKISH_NATIONAL_VERTICAL_DATUM_TUDKA99` | HGM TUDES Mareograf Ağı | `VERTICAL_DATUM_RECONCILIATION_REQUIRED` | HGM kurumsal dönüşüm grid/parametreleri açık erişimli değildir (`BLOCKED_PERMISSION_REQUIRED`). |
| `LOCAL_TIDE_GAUGE_ZERO` | IOC SLSMF / PSMSL / UHSLC | `VERTICAL_DATUM_RECONCILIATION_REQUIRED` | Her istasyon sıfırı ayrı yerel röper yüzeyidir; istasyonlar arası otomatik eşitlenemez. |

**Bilimsel Dürüstlük Kararı:** Geçerli 12 alanlı SHA-256 doğrulamalı dönüşüm artifact'ı bulunmadığından batimetri ve kıyı topografyası zorla birleştirilmemiştir; ham katmanlar ayrı saklanır ve bütün grid'lerde `NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL` statüsü korunur.
