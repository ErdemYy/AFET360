# AFET360 — DROUGHT-4 Dört Toprak Nemi Katmanı (L1–L4) ve QC Raporu

**Faz:** DROUGHT-4  
**Tarih:** 2026-12-24  
**Kaynak:** ERA5-Land aylık ortalama yeniden analiz (`swvl1`, `swvl2`, `swvl3`, `swvl4`, yardımcı `stl1` ve `snowc`; `1989–2025`, 444 ay)  
**Model/Gözlem Ayrımı:** `is_in_situ_observation = false` (H-TESSEL arazi yüzey modeli yeniden analizi; istasyon gözlemi değildir)  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. Katman Bazlı Kapsam, Fiziksel QC ve Bağlam Bayrakları

| Katman | Derinlik | Birim | 1989–2020 Ref. Geçerli Hücre / 8.613 | 2021–2025 Eval. Geçerli Hücre / 8.613 | Negatif Maskelenen | Porozite Dışı (`>1.0`) | Donmuş Toprak Bağlamı (`stl1 <= 273,15 K`) | Kar Örtüsü Bağlamı |
|---|---|---|---:|---:|---:|---:|---:|---:|
| **`swvl1` (L1)** | 0–7 cm | `m³/m³` | 8.258 | 8.258 | 1.935 | 0 | 250.733 | 1.121.012 |
| **`swvl2` (L2)** | 7–28 cm | `m³/m³` | 8.258 | 8.258 | 0 | 0 | 250.733 | 1.121.012 |
| **`swvl3` (L3)** | 28–100 cm | `m³/m³` | 8.258 | 8.258 | 0 | 0 | 250.733 | 1.121.012 |
| **`swvl4` (L4)** | 100–289 cm | `m³/m³` | 8.258 | 8.258 | 0 | 0 | 250.733 | 1.121.012 |

- **Gerçek Düşük Nem Uçlarının Korunması:** `genuine_low_extremes_preserved = true`; pozitif düşük toprak nemi değerleri aykırı değer gerekçesiyle silinmemiştir.
- **Sıvı + Buz Ayrımı:** ERA5-Land `swvl1..4` toplam (sıvı + donmuş buz) hacimsel su içeriğidir; donmuş toprak bağlamı (`stl1 <= 273,15 K`) ve kar örtüsü bağlamı (`snowc`) ayrı bayraklanmıştır.
