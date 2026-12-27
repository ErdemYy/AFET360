# AFET360 — Çığ Modülü Frontend Bilimsel Sınır ve Uyarı Rehberi (`AVALANCHE_FRONTEND_SCIENTIFIC_DISCLOSURE_GUIDE`)

**Tarih:** 27 Aralık 2026 · **Kapsam:** Tüm `/avalanche*` rotalarında değiştirilmeden gösterilecek zorunlu bilimsel statü ve sorumluluk metinleri.

## 1. Kalıcı Üst Şerit (Global Module Disclosure Banner)

- **TR:** *"Araştırma Modülü — Resmî Çığ Uyarısı Değildir. Model eğitilmemiştir (`MODEL_NOT_TRAINED`), Türkiye için kalibre edilmemiştir (`NOT_CALIBRATED`) ve operasyonel çığ tahmini aktif değildir (`forecast_active=false`). Resmî çığ uyarıları yalnızca AFAD, MGM ve Valilikler tarafından yayımlanır."*
- **EN:** *"Research Module — Not an Official Avalanche Warning. No model is trained (`MODEL_NOT_TRAINED`), thresholds are not calibrated for Turkiye (`NOT_CALIBRATED`), and operational avalanche forecasting is inactive (`forecast_active=false`). Official warnings are issued solely by AFAD, MGM, and Provincial Governorships."*

## 2. 14 Değişmez Bilimsel Bayrak (UI Tarafından Override Edilemez)

Frontend, API yanıtındaki şu 14 bayrağı doğrudan doğrular ve kullanıcıya şeffaf biçimde sunar:
`REVIEW_REQUIRED_WITH_LIMITATIONS`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `forecast_active=false`, `official_avalanche_warning=false`, `operational_avalanche_forecast=false`, `official_avalanche_hazard_zone=false`, `validated_runout_prediction=false`, `official_evacuation_zone=false`, `casualty_prediction_active=false`, `building_damage_prediction_active=false`, `economic_loss_prediction_active=false`, `attribution_claim=false`.

## 3. Yasak İfadeler ve Zorunlu Ayrım Kuralları

1. **Kapsam Dürüstlüğü:** `%14,48` arazi desteği, `%0,0886` pilot runout AOI alanı ve `%0,1718` OSM sorgu kapsamı asla aynı "ulusal kapsam" olarak sunulamaz. Değerlendirilmemiş `%85,52` alan (`71/81` il maruziyette) asla "güvenli" veya "düşük riskli" ilan edilemez.
2. **Negatif Etiket & Eksik Veri:** "Kayıt yok = çığ yok" ve "OSM'de bina yok = yapı yok" çıkarımları yasaktır.
3. **Retrospektif Reanalysis:** ERA5-Land saatlik serileri her zaman `RETROSPECTIVE_RESEARCH_ONLY` (`strict_as_of_eligible=false`) rozetiyle gösterilir; canlı veya operasyonel tahmin olarak sunulmaz.
4. **Doğrulama vs Yazılım Testi:** Yazılım birim/entegrasyon testlerinin geçmesi bilimsel doğrulama değildir; `0` gözlenmiş başlangıç poligonu, `0` gözlenmiş yayılım poligonu ve `0` doğrulanmış negatif etiket nedeniyle gerçek doğrulama metrikleri `NULL` olarak gösterilir.
5. **Maruziyet vs Hasar/Can Kaybı:** AV-7R V2 çıktıları yalnızca `EXPOSURE_RESEARCH_OVERLAY_ONLY` statüsündedir; yapısal hasar, can kaybı veya tahliye zonu tahmini değildir.
