# AFET360 — AVALANCHE-8 Negatif Örnek ve Olay Görülmeyen Dönemler Raporu

**Tarih:** 27 Aralık 2026 · **Durum:** **`INSUFFICIENT_VERIFIED_NEGATIVE_LABELS`**

## 1. Bilimsel Koruma Kuralları

- `no_report_equals_no_event = false`: Bir gün veya bölgede çığ kaydı bulunmaması çığın gerçekleşmediğini kanıtlamaz.
- `missing_label_equals_negative_label = false`: Eksik etiket asla negatif etiket değildir.
- `unassessed_terrain_equals_safe_terrain = false`: Değerlendirilmemiş arazi güvenli arazi değildir.
- `synthetic_balanced_training_set_permitted = false`: Sahte dengeli eğitim seti üretimi yasaktır.

## 2. Mevcut Doğrulanmış Negatif Etiket Sayımı

| Metrik | Değer |
| --- | --- |
| Doğrulanmış negatif etiket sayısı (`verified_negative_label_count`) | **`0`** |
| Minimum yeterlilik eşiği (`min_required_verified_negatives`) | `30` |
| Kabul edilen doğrulama yöntemleri | `FIELD_PATROL_CONFIRMED_NO_AVALANCHE`, `CONTINUOUS_RADAR_OR_INFRASOUND_CLEAR`, `CLOUD_FREE_POST_STORM_OPTICAL_INSPECTION` |
| Mevcut Statü | **`INSUFFICIENT_VERIFIED_NEGATIVE_LABELS`** |
