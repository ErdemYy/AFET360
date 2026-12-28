# AFET360 — INTEGRATION-01 Model Hazırlık Matrisi (Model Readiness Matrix)

**Tarih:** 28 Aralık 2026  
**Kanonik API:** `GET /api/v1/integration/model-readiness`

> **Bilimsel Dürüstlük Beyanı:** Frontend görsel kabulü bilimsel model kabulü değildir. Bu aşamada hiçbir model eğitimi, kalibrasyon veya operasyonel tahmin aktivasyonu yapılmamıştır.

| Afet Modülü | Backend Entegrasyon Durumu | Model Readiness | Kalibrasyon Durumu | `forecast_active` | `official_warning` | İnceleme Durumu |
| --- | --- | --- | --- | --- | --- | --- |
| Earthquake | `CONSOLIDATED_FROZEN_PR7` | `LOCAL_RESEARCH_READY` | `NOT_CALIBRATED` | `false` | `false` | `REVIEW_REQUIRED_WITH_LIMITATIONS` |
| Flood | `CONSOLIDATED_PR12` | `MODEL_NOT_TRAINED` | `NOT_CALIBRATED` | `false` | `false` | `REVIEW_REQUIRED_WITH_LIMITATIONS` |
| Landslide | `CONSOLIDATED_PR18` | `MODEL_NOT_TRAINED` | `NOT_CALIBRATED` | `false` | `false` | `REVIEW_REQUIRED_WITH_LIMITATIONS` |
| Meteorology | `CONSOLIDATED_PR29` | `NOT_MODEL_READY` | `NOT_CALIBRATED` | `false` | `false` | `REVIEW_REQUIRED_WITH_LIMITATIONS` |
| Drought | `CONSOLIDATED_PR42` | `NOT_MODEL_READY` | `NOT_CALIBRATED` | `false` | `false` | `REVIEW_REQUIRED_WITH_LIMITATIONS` |
| Avalanche | `CONSOLIDATED_PR53` | `MODEL_NOT_TRAINED` | `NOT_CALIBRATED` | `false` | `false` | `REVIEW_REQUIRED_WITH_LIMITATIONS` |
| Tsunami | `CONSOLIDATED_PR64` | `NOT_MODEL_READY` | `NOT_CALIBRATED` | `false` | `false` | `REVIEW_REQUIRED_WITH_LIMITATIONS` |
| Wildfire | `ISOLATED_SEPARATE_KAGGLE_PIPELINE` | `NOT_MODEL_READY` | `NOT_CALIBRATED` | `false` | `false` | `IN_PROGRESS_WAITING_FOR_VIIRS` |
