# AFET360 — AVALANCHE-2 Model Eğitimine Hazırlık ve Etiket Uygunluğu Raporu (`AVALANCHE_2_LABEL_READINESS_REPORT`)

**Tarih:** 26 Aralık 2026 · **Faz:** `AVALANCHE-2` · **Statü:** `MODEL_NOT_TRAINED` · `NOT_MODEL_READY` · `NOT_CALIBRATED`

---

## 1. Hedefe Özgü Pozitif Aday ve Negatif Etiket Muhasebesi

AV-0R hedefe özgü uygunluk sözleşmesi (`evaluate_event_training_eligibility()`) 11 kanonik olayın tamamına bağımsız olarak uygulanmıştır:

| Hedef Problem | Toplam Kanonik Olay | `eligible_positive_candidate_count` | Dışlanan Olay | `negative_label_count` | Başlıca Dışlama Nedenleri |
| --- | --- | --- | --- | --- | --- |
| `RELEASE_ZONE_SUSCEPTIBILITY` | `11` | **`0`** | `11` | **`0`** | `SETTLEMENT_CENTROID` (`5`), `ADMIN_PROVINCE_ONLY` (`4`), `UNVERIFIED_REPORT` (`1`), `UNKNOWN` tarih (`1`) |
| `DYNAMIC_HAZARD_TIMING` | `11` | **`0`** | `11` | **`0`** | `ADMIN_PROVINCE_ONLY` (`4`), `YEAR_ONLY` (`3`), `SETTLEMENT_CENTROID` (`2`), `UNVERIFIED_REPORT` (`1`), `UNKNOWN` (`1`) |
| `IMPACT_EXPOSURE_RUNOUT` | `11` | **`0`** | `11` | **`0`** | `SETTLEMENT_CENTROID` (`5`), `ADMIN_PROVINCE_ONLY` (`4`), `UNVERIFIED_REPORT` (`1`), `UNKNOWN` (`1`) |

## 2. Değişmez Bilimsel Kurallar

- **Negatif Etiket Yasağı:** Kayıt bulunmaması nedeniyle hiçbir il/hücre negatif etiket olarak üretilmemiştir (`negative_label_count = 0`, `absence_of_record_is_negative = false`).
- **Model Eğitimi Başlatılmadı:** Otomatik özellik seçimi, model eğitimi veya kalibrasyon başlatılmamıştır (`model_training_started = false`).
- **Gelecek İhtiyaç:** Eğitim etiketi üretilebilmesi için AFAD TABB kurumsal izni ve/veya yüksek çözünürlüklü doğrulanmış başlangıç/yayılım poligonları (`RELEASE_POLYGON` / `PATH_POLYGON`) gerekmektedir.
