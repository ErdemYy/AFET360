# AFET360 — Tsunami Bilimsel Açıklama (Disclosure) Rehberi (`TSUNAMI_FRONTEND_SCIENTIFIC_DISCLOSURE_GUIDE.md`)

Codex `TS-FE-01` arayüzünün her sayfasında aşağıdaki değişmez bilimsel sınırlar açık ve dürüst Türkçe metinlerle yer almalıdır:

1. **Erken Uyarı Sınırı:** AFET360 resmî tsunami erken uyarı sistemi değildir (`official_tsunami_warning=false`). Resmî yetki **KOERI-RETMC**, **AFAD** ve **UNESCO-IOC NEAMTWS** kurumlarındadır.
2. **Tahmin ve Model Durumu:** `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`, `forecast_active=false`. Gelecekteki bir depremin veya tsunaminin kesin zamanı/konumu tahmin edilmez.
3. **Kıyı Taşkını ve Dikey Datum Engeli:** `NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL` ve `INUNDATION_MODEL_BLOCKED_INPUTS`. Kıyı tamponları veya bağlantılı DSM taramaları resmî tehlike veya tahliye bölgesi değildir.
4. **Maruziyet Sınırı:** `casualty_prediction_active=false`, `building_damage_prediction_active=false`, `economic_loss_prediction_active=false`. WorldPop 2020 gece yerleşik nüfusudur; yaz turizmini içermez.
5. **Canlı Entegrasyon Sınırı:** `CONTRACT_ONLY_NOT_ACTIVE` (`0` canlı worker).
