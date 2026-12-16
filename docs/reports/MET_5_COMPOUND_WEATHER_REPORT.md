# AFET360 — MET-5 Bileşik Rüzgâr–Yağış Adayları Raporu

**Tarih:** 2026-12-16  
**Yöntem:** Aynı ISD istasyonunda yağış birikim aralığı (`[interval_start_utc, interval_end_utc]`, `>=10,0 mm`) ile tam zaman örtüşmesine sahip rüzgâr/hamle (`>=15,0 m/s`) gözlemlerinin eşleştirilmesi (`detect_compound_wind_rainfall_candidates`).

## 1. Gerçek ISD Pilot Sonuçları (`2023–2024`, 7 İstasyon)
- **Toplam Bileşik Gözlem Adayı:** **`3`** aday (`17050099999`: `1` aday, `17238099999`: `2` aday; diğer 5 istasyonda `0`).
- **Sınıflandırma:** Tüm adaylar `verified_storm=false` ve `official_warning=false` olarak etiketlenmiştir; `TRUE_SUBDAILY_INTERVAL_OVERLAP` ile `DAILY_COOCCURRENCE_ONLY` kesin olarak ayrılır.
- **Bilimsel Sınır:** Günlük yağış toplamı ile günün farklı bir saatindeki rüzgâr hamlesinin birlikte bulunması eşzamanlı konvektif fırtına kanıtı değildir.
