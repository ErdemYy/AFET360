# AFET360 — MET-9 Kalibrasyon Hazırlığı ve Sızıntı Koruması Raporu

**Model Durumu:** `MODEL_NOT_TRAINED`  
**Hazırlık Durumu:** `NOT_MODEL_READY`  
**Kalibrasyon Durumu:** `NOT_CALIBRATED`  
**Resmî Uyarı / Aktif Tahmin:** `official_warning = false`, `forecast_active = false`  
**Negatif Afet Etiketi:** `negative_label_count = 0`

## 1. Aday Kalibrasyon Yöntemleri (Yalnız Hazırlık Sözleşmesi — Eğitim Kapalı)

1. **EMOS (Ensemble Model Output Statistics — Normal / Truncated Normal):** Sıcaklık ve rüzgâr hızı için ham GEFS `Spread/Skill = 0,207` alt-yayılımını ve GFS rüzgâr `+1,59 m/s` yanlılığını gidermek üzere öncelikli adaydır.
2. **Ampirik Quantile Mapping:** Yağış ve ekstrem uçlar için.
3. **Isotonic / Platt / Beta Kalibrasyonu:** Eşik aşım olasılıkları için.

## 2. Açık Blokajlar (Neden `NOT_MODEL_READY`?)

1. **MET-3 ERA5 Klimatoloji (`0/105`):** `baseline_frozen = false`.
2. **Strict As-Of İleriye Dönük Arşiv (`0` gün):** Out-of-sample kalibrasyon ve kronolojik `Train < Validation < Holdout` (≥72 saat ambargo) için en az 90–365 günlük ileriye dönük doğrulama arşivi gereklidir.
3. **Çok Mevsimli Tam Ensemble Derinliği (`8` gün):** 8 günlük GEFS pilotu kalibrasyon parametre tahmini için yetersizdir.
4. **Fiziksel Afet Envanteri Eksikliği (`negative_label_count = 0`):** MGM, AFAD veya ESWD doğrulanmış afet olayı envanteri bulunmamaktadır.
5. **Kapsam Sınırı:** Gerçek ML/kalibrasyon eğitimi MET-9 kapsamı dışındadır.
