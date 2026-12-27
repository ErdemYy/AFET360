# AFET360 — AVALANCHE-6 Gerçek Olay Karşılaştırma ve Doğrulama Hazırlığı Raporu

**Tarih:** 27 Aralık 2026 · **Doğrulama Statüsü:** **`NOT_VALIDATED_NO_OBSERVED_FOOTPRINTS`**

## 1. AV-2R Tarihsel Çığ Envanteri Denetimi

- AV-2R kanonik envanterindeki **`11/11`** tarihsel çığ olayı yerleşim merkezi (`SETTLEMENT_CENTROID`) veya kaba il/ilçe konumudur; **`0/11`** olayda gerçek gözlenmiş çığ yayılım/enkaz poligonu (`OBSERVED_AVALANCHE_FOOTPRINT`) bulunmaktadır.
- Yalnız koordinat bilgisinin varlığı gerçek yayılım poligonunun doğrulandığı anlamına gelmez.

## 2. Yasaklı İddialar ve Korunan Kapılar

- `iou_computed = false` (IoU hesaplanmadı).
- `success_rate_pct_computed = false` (sahte başarı yüzdesi üretilmedi).
- `model_calibrated = false` (model kalibrasyonu yapılmadı).
- `historical_hindcast_claimed = false` (gerçek tarihsel yeniden tahmin iddiasında bulunulmadı).
- `validated_runout_prediction = false`.

## 3. SAR / Optik Uydu Enkaz Fizibilitesi

- **Durum:** `METADATA_ONLY_NO_VALIDATED_DEBRIS_INVENTORY` (`0 B` yeni uydu indirmesi).
- Sentinel-1 SAR geri saçılım enkaz tespiti ve Sentinel-2 optik enkaz haritalaması için saha doğrulamalı tarihsel enkaz envanteri olmadan doğrulama iddiası üretilmez.
