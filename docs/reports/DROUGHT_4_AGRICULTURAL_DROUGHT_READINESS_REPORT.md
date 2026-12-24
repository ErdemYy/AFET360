# AFET360 — DROUGHT-4 Tarımsal Kuraklık Hazırlık ve Çapraz Afet Devir Raporu

**Faz:** DROUGHT-4  
**Tarih:** 2026-12-24  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. Tarımsal Kuraklık Bileşen Hazırlık Sicili

| Bileşen | Hazırlık Durumu | Sınırlama ve Bilimsel Sınır |
|---|---|---|
| ERA5-Land hacimsel toprak nemi (`swvl1..4`) | `READY_RESEARCH` | Model tabanlı yeniden analiz (H-TESSEL, doğrudan toprak nemi asimilasyonu yok); sıvı + buz toplam su. |
| 0–100 cm kök bölgesi toplam toprak suyu | `READY_RESEARCH` | Toplam toprak suyu eşdeğeri (mm); **bitki tarafından kullanılabilir su (PAW/RAW) değildir**. |
| Tarla kapasitesi (FC), solma noktası (PWP), PAW, REW | **`INSUFFICIENT_INPUTS`** | Doğrulanmış ulusal toprak hidrolik haritası edinilmedi; tüm Türkiye için tek FC/PWP sabiti yasaktır. |
| Tarım arazisi / arazi örtüsü maskesi | **`FEASIBILITY_ONLY`** | CORINE 2018 `FEASIBILITY_ONLY_NOT_ACQUIRED`; her kara hücresi tarım arazisi kabul edilmez. |
| Sulanan / sulanmayan (irrigated vs rainfed) ayrımı | **`NOT_AVAILABLE`** | Ulusal doğrulanmış sulama maskesi yok; ERA5-Land yerel sulama çekimlerini temsil etmez. |
| Ürün verimi / tarımsal zarar tahmini | **`NOT_STARTED`** | `crop_yield_prediction_active = false`, `crop_loss_estimation_active = false`, `official_agricultural_drought_declaration = false`. |

---

## 2. Çapraz Afet Devir Sözleşmeleri (6 Modül — Runtime Kod Değişikliği: `0`)

| Hedef Modül | Devir Konusu | Statü | Bilimsel Yasak |
|---|---|---|---|
| `wildfire` | Yakıt nemi araştırma bağlamı | `RESEARCH_CONTEXT_ONLY` | Toprak neminden doğrudan yangın olasılığı üretilmez. |
| `flood` | Öncül toprak ıslaklığı bağlamı | `RESEARCH_CONTEXT_ONLY` | Aylık toprak neminden doğrudan sel uyarısı üretilmez. |
| `landslide` | Öncül nem araştırma bağlamı | `RESEARCH_CONTEXT_ONLY` | 0,10° toprak neminden doğrudan şev duraysızlığı olasılığı üretilmez. |
| `meteorology` | Bileşik sıcaklık–kuraklık araştırması | `RESEARCH_CONTEXT_ONLY` | Zamansal hizalama DROUGHT-7 kapsamındadır. |
| `drought_dr5_vegetation` | Uydu bitki stresi (MODIS NDVI/VHI/ESI) | `PLANNED_NEXT_PHASE` | DROUGHT-5 (kullanıcı onayı olmadan başlatılmaz). |
| `drought_dr6_hydrological` | Hidrolojik kuraklık (GloFAS/GRACE) | `PLANNED_FUTURE_PHASE` | Derin toprak nemi (`swvl4`) yeraltı suyu veya akım değildir. |
