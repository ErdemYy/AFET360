# AFET360 — AVALANCHE-3 Kar Depolama (SWE) ve Fiziksel Tutarlılık Raporu

**Tarih:** 27 Aralık 2026 · **Kaynak:** ERA5-Land `sd` (`m w.e.`), `sde` (`m`), `rsn` (`kg/m³`) — 444 ay (`0 B` ek transfer)

---

## 1. Fiziksel Tutarlılık Kontrolü (Şubat 2024 Kar Örtülü Hücreler)

- `mean(sd * 1000) = 132,3721 mm` (`kg/m²`)
- `mean(sde) = 0,4986 m`, `mean(rsn) = 224,52 kg/m³`
- `mean(sde) * mean(rsn) = 111,9412 mm` (fark: `20,4308 mm`, statü: `DIVERGENT_MONTHLY_MEAN_NONLINEARITY` — `E[depth · density] ≠ E[depth] · E[density]` aylık ve mekânsal ortalama kovaryans etkisinden kaynaklanır).
- **Sabit yoğunluk varsayımı kesinlikle yapılmamıştır (`constant_density_assumed=false`).**
- **Aylık kar depolaması hidrolojik ve klimatolojik bağlamdır; günlük çığ kararlılığı değildir (`monthly_context_is_daily_stability=false`).**

## 2. Çapraz Afet Handoff Bağlamı

- **Avalanche → Drought:** 2021–2025 DJF (`-40,81%`) ve JFM (`-37,62%`) ulusal SWE açığı salt okunur kar kuraklığı araştırma bağlamıdır.
- **Avalanche → Flood:** `sf` / `smlt` aylık akıları (2022-09..2024-02 `00:00` UTC onarımlı) kar erimesi araştırma girdisidir; taşkın uyarısı değildir.
