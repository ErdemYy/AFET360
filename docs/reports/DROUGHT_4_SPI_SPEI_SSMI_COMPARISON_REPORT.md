# AFET360 — DROUGHT-4 SPI–SPEI–SSMI Karşılaştırma ve Gecikme (Lag-Response) Raporu

**Faz:** DROUGHT-4  
**Tarih:** 2026-12-24  
**Kaynaklar:** DROUGHT-2R V2 SPI + DROUGHT-3R V2 SPEI + DROUGHT-4 SSMI (tam `ym` ve `cell_id` parity doğrulandı)  
**Nedensellik & Bağımsızlık Sınırı:** `attribution_claim = false` · `shared_ecmwf_forcing_not_independent_validation = true` (ortak ECMWF ERA5-Land kökenli değişkenler bağımsız yer doğrulaması değildir)  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. 0–12 Ay Keşifsel Lag-Response Sonuçları (`driver(t - lag) -> response_ssmi(t)`)

| Çift (Sürücü → Toprak Nemi Tepkisi) | 1991–2020 Referans En İyi Lag (Ay) | Ref. Pearson $r$ | 2021–2025 Değerlendirme En İyi Lag (Ay) | Eval. Pearson $r$ |
|---|---:|---:|---:|---:|
| **`SPI-1` → `L1 (0–7 cm) SSMI-1`** | **`0`** | `0,7700` | **`0`** | `0,7444` |
| **`SPI-3` → `Root-Zone (0–100 cm) SSMI-3`** | **`1`** | `0,7227` | **`1`** | `0,7645` |
| **`SPI-6` → `Root-Zone (0–100 cm) SSMI-6`** | **`1`** | `0,7849` | **`1`** | `0,8803` |
| **`SPEI-3` → `Root-Zone (0–100 cm) SSMI-3`** | **`1`** | `0,7489` | **`1`** | `0,7774` |
| **`SPEI-6` → `Root-Zone (0–100 cm) SSMI-6`** | **`1`** | `0,8218` | **`2`** | `0,8909` |
| **`SPEI-12` → `Root-Zone (0–100 cm) SSMI-12`** | **`1`** | `0,8647` | **`2`** | **`0,9265`** |
| **`SPEI-12` → `Deep L4 (100–289 cm) SSMI-12`** | **`7`** | `0,8040` | **`5`** | `0,8166` |

- **Derinlikle Artan Gecikme Yapısı:** Yüzey toprak nemi (`swvl1`) yağışa eşzamanlı (`lag = 0 ay`), 0–100 cm kök bölgesi 1–2 ay gecikmeli, 100–289 cm derin katman (`swvl4`) ise 5–7 ay gecikmeli tepki vermektedir.
- **SPEI > SPI Uyum Farkı:** Kök bölgesi toprak nemi tüm pencerelerde (3/6/12 ay) buharlaşma talebini içeren SPEI ile yalnızca yağışa bakan SPI'dan daha yüksek korelasyon sergilemektedir.
- **İstatistiksel Sınır:** Aylık kayan serilerdeki otokorelasyon ve çoklu lag testi nedeniyle bu korelasyonlar keşifseldir ve nedensellik kanıtı olarak sunulmaz.
